"""Date-checked news ingestion. No API key or third-party dependency required."""
from __future__ import annotations
import hashlib
import json
import re
import time
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

TOPICS = {"sports", "entertainment", "current_affairs", "other"}

class ArticleHTML(HTMLParser):
    def __init__(self):
        super().__init__(); self.parts = []; self.skip = 0; self.in_script = False
        self.scripts = []; self.script = ""; self.heading = None; self.title = ""
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script":
            self.in_script = attrs.get("type") == "application/ld+json"; self.script = ""
        if tag in {"script", "style", "nav", "footer"}: self.skip += 1
        if tag in {"h1", "h2", "h3", "p"} and not self.skip:
            self.parts.append([tag, ""]); self.heading = len(self.parts)-1
    def handle_endtag(self, tag):
        if tag == "script" and self.in_script:
            self.scripts.append(self.script); self.in_script = False
        if tag in {"script", "style", "nav", "footer"}: self.skip = max(0, self.skip-1)
        if tag in {"h1", "h2", "h3", "p"}: self.heading = None
    def handle_data(self, data):
        if self.in_script: self.script += data
        if not self.skip and self.heading is not None: self.parts[self.heading][1] += data

def clean(text):
    return re.sub(r"\s+", " ", text).strip()

def _json_nodes(value):
    if isinstance(value, dict):
        yield value
        for child in value.values(): yield from _json_nodes(child)
    elif isinstance(value, list):
        for child in value: yield from _json_nodes(child)

def read_url(url):
    error = None
    for attempt in range(3):
        try:
            request = Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; NewsCrossword/1.0)"})
            with urlopen(request, timeout=35) as response:
                return response.read(8_000_000).decode("utf-8", errors="replace")
        except (OSError, ValueError) as exc:
            error = exc
            if attempt < 2: time.sleep(attempt+1)
    raise RuntimeError(f"Could not fetch {url}: {error}")

def extract(spec, html):
    parser = ArticleHTML(); parser.feed(html)
    nodes = []
    for script in parser.scripts:
        try: nodes.extend(_json_nodes(json.loads(script)))
        except (ValueError, TypeError): pass
    articles = [n for n in nodes if any(t in str(n.get("@type", "")) for t in ("NewsArticle", "Article", "BlogPosting"))]
    dates = {str(n["datePublished"])[:10] for n in articles if n.get("datePublished")}
    # Date is verified from publisher metadata, never silently overwritten by a requested date.
    if spec["date"] not in dates:
        raise ValueError(f"Publication-date verification failed for {spec['url']}: {sorted(dates)}")
    parts = [(t, clean(s)) for t,s in parser.parts if clean(s)]
    root_title = next((s for t,s in parts if t == "h1"), next((clean(n.get("headline", "")) for n in articles if n.get("headline")), spec.get("title", "")))
    source = {"url": spec["url"], "published_date": spec["date"], "title": root_title}
    if spec.get("parser") == "magnolia_digest":
        result = []; topic = None; headline = None; body = []
        def flush():
            if headline and body and topic:
                result.append({"title": headline, "body": " ".join(body), "topic": topic,
                               "source": dict(source), "input_kind": "full_digest_section"})
        for tag, text in parts:
            if tag == "h2":
                flush(); headline = None; body = []
                topic = "sports" if text == "Sports" else ("current_affairs" if text in {"National News & Foreign Policy", "Markets & Business", "In Mississippi"} else None)
            elif tag == "h3":
                flush(); body = []; headline = re.sub(r"^\d+\.\s*", "", text) if topic else None
                if text in {"News", "Business", "Culture", "Opinion"}: headline = None; topic = None
            elif tag == "p" and headline and len(text.split()) > 8 and not text.startswith(("(Photo", "FILE", "Share", "This article")):
                body.append(text)
        flush()
        return result
    article = next((n for n in articles if n.get("articleBody")), {})
    body = clean(article.get("articleBody", ""))
    if len(body) < 150:
        body = " ".join(s for t,s in parts if t == "p" and len(s.split()) > 12)
    if len(body) < 150: raise ValueError(f"No usable full article text: {spec['url']}")
    return [{"title": root_title, "body": body, "topic": spec["topic"], "source": source, "input_kind": "full_article"}]

def validate_day(day, expected=None):
    date.fromisoformat(day["date"])
    if expected and day["date"] != expected: raise ValueError("News date mismatch")
    if not day.get("articles"): raise ValueError("News day has no articles")
    for a in day["articles"]:
        if a["topic"] not in TOPICS: raise ValueError("Unknown news topic")
        if a["source"]["published_date"] != day["date"]: raise ValueError("Cross-date news leakage")
        if not a["body"].strip() or not a["title"].strip(): raise ValueError("Empty article")
        if not a["source"]["url"].startswith("https://"): raise ValueError("Expected HTTPS source")
    return day

def collect(manifest_path, cache_dir):
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    target = Path(cache_dir); target.mkdir(parents=True, exist_ok=True)
    for day in manifest["days"]:
        path = target / (day["date"] + ".json")
        if path.exists():
            validate_day(json.loads(path.read_text(encoding="utf-8")), day["date"])
            print(f"cached {day['date']}", flush=True); continue
        articles = []; hashes = {}
        for spec in day["sources"]:
            spec = dict(spec, date=day["date"])
            raw = read_url(spec["url"])
            articles.extend(extract(spec, raw)); hashes[spec["url"]] = hashlib.sha256(raw.encode()).hexdigest()
        found = {a["topic"] for a in articles}
        if not {"sports", "entertainment", "current_affairs"} <= found:
            raise ValueError(f"Missing required topic coverage on {day['date']}: {found}")
        data = validate_day({"date": day["date"], "articles": articles, "source_html_sha256": hashes})
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"collected {day['date']}: {len(articles)} news sections", flush=True)
    return manifest

def load_day(cache_dir, news_date):
    return validate_day(json.loads((Path(cache_dir)/(news_date+".json")).read_text(encoding="utf-8")), news_date)
