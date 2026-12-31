"""Extractive clue writer + a small, interpretable online learner."""
from __future__ import annotations
from dataclasses import dataclass
import re
from .news import clean
from .text import split_sentences

PERSONAS = ("sports_fan", "entertainment_fan", "current_affairs_fan")
STOP = set('the and for that with from this have has had were was are will would could should their there they them than then into over after before been being which when where what while also some more most first last next new said says against through between under about only each both very much just its his her our out not but all any can may who you your one two three four five six seven eight nine ten year years day days time week month today monday tuesday wednesday thursday friday saturday sunday december january report reports according found make made take takes getting gets get set back now yet still since such these those other another many well does did down off onto upon'.split())

def tokens(text): return re.findall(r"[A-Za-z]+", text)
def normal(text): return re.sub("[^a-z]", "", text.lower())
def content(text): return {t.lower() for t in tokens(text) if t.lower() not in STOP and len(t)>2}

@dataclass(frozen=True)
class Candidate:
    answer: str
    clue: str
    topic: str
    source: dict
    exposure: str
    evidence: str
    quality: float
    def feature(self): return f"{self.topic}|{self.exposure}"

def candidates(day):
    headline_vocab = {t.upper() for a in day["articles"] for t in tokens(a["title"])}
    result = {}; index = {}
    for a in day["articles"]:
        for text in [a["title"], *split_sentences(a["body"])]:
            text = clean(text)
            if not 5 <= len(text.split()) <= 38: continue
            # Avoid photo captions and quoted attribution fragments.
            if text.startswith(("FILE", "Photo", "Copyright", "Subscribe", "Click", "Read more")): continue
            for word in tokens(text):
                answer = word.upper()
                if not 3 <= len(answer) <= 9 or word.lower() in STOP: continue
                if word.isupper() and len(word) == 3: continue
                # A clue cannot leak the answer even across punctuation/word boundaries.
                clue = re.sub(r"\b" + re.escape(word) + r"\b", "____", text, flags=re.I).strip(' "“”')
                if answer.lower() in normal(clue) or len(content(clue)) < 3: continue
                exposure = "headline" if answer in headline_vocab else "detail"
                # A title-backed item must actually use headline context, not unavailable body details.
                if exposure == "headline" and text != a["title"]: continue
                quality = (1.0 if word[0].isupper() else 0.45) + min(len(answer),7)/14 - len(text.split())/100
                item = Candidate(answer, clue, a["topic"], a["source"], exposure, text, quality)
                key = (answer, exposure)
                if key not in result or quality > result[key].quality: result[key] = item
    pool = sorted(result.values(), key=lambda c:(-c.quality,c.answer,c.clue))
    # Diversity before search: avoid a long article crowding out another topic/exposure.
    for c in pool: index.setdefault(c.feature(), []).append(c)
    return [c for group in index.values() for c in group[:24]]

class CreatorState:
    """Beta-Bernoulli success estimates. No player internals or hidden future data."""
    def __init__(self, data=None):
        data = data or {}; self.observations = data.get("observations", {}); self.rounds = data.get("rounds",0)
        self.training_dates = list(data.get("training_dates", []))
    def export(self):
        return {"schema_version":1,"rounds":self.rounds,"training_dates":self.training_dates,
                "observations":self.observations,"prior":{"alpha":1,"beta":1}}
    def probability(self, candidate, persona):
        key = persona+"|"+candidate.feature()
        wins, losses = self.observations.get(key,[0,0])
        # Pool sparse topic evidence with observed headline/detail behavior across topics.
        pooled = [v for k,v in self.observations.items() if k.startswith(persona+"|") and k.endswith("|"+candidate.exposure)]
        pw,pl = map(sum,zip(*pooled)) if pooled else (0,0)
        prior_mean = (pw+1)/(pw+pl+2)
        return (wins + 2*prior_mean)/(wins+losses+2)
    def update(self, day, puzzle, metadata):
        before = self.export(); before = __import__('copy').deepcopy(before)
        words = {w["id"]: w for w in puzzle["words"]}; changes = []; censored = {}
        for play in puzzle["plays"]:
            attempted = set()
            for attempt in play["attempts"]:
                wid = attempt["word"]
                if wid in attempted: continue
                attempted.add(wid); info = metadata[wid]
                key = play["persona"]+"|"+info["feature"]
                values = self.observations.setdefault(key,[0,0])
                values[0 if attempt["guess"] == words[wid]["answer"] else 1] += 1
            censored[play["persona"]] = len(words)-len(attempted)
        self.rounds += 1; self.training_dates.append(day)
        for key,values in sorted(self.observations.items()):
            old = before["observations"].get(key,[0,0])
            if old != values:
                changes.append({"feature":key,"before":{"success":old[0],"miss":old[1]},
                                "after":{"success":values[0],"miss":values[1]}})
        assessments=[]
        for play in puzzle['plays']:
            score=play.get('words_solved',sum(a['guess']==words[a['word']]['answer'] for a in play['attempts']))
            status='too_hard' if score<5 else ('too_easy' if score>6 else 'in_target')
            action={'too_hard':'Increase predicted accessibility in the next selected mix.',
                    'too_easy':'Reduce predicted accessibility in the next selected mix.',
                    'in_target':'Preserve calibrated difficulty while incorporating the new observations.'}[status]
            assessments.append({'persona':play['persona'],'words_solved':score,'status':status,
                                'next_selection_goal':action,'unattempted_censored':censored[play['persona']]})
        return {"rule":"Update success estimates from observed guesses only; optimize next grid toward 5.5 per persona.",
                "changes":changes,"unattempted_censored":censored,'assessments':assessments}
