# News Crossword Engine

**Karishma Jethwani · dubdub AI Engineer Intern assignment**

A source-grounded crossword creator that learns from a fixed, answer-blind player. Five autonomous training rounds; three unseen final days; paired initial-versus-trained evaluation. Python 3.10+, standard library only for the engine. No API key, GPU, framework or paid model.

## Quick start

For the easiest local walkthrough, open a terminal in this folder and run:

```sh
python demo.py --open
```

This opens **http://127.0.0.1:8765**. Three tabs let you try a crossword yourself, replay recorded persona guesses, and launch real tests or the complete engine. The run view displays three live persona boards, actual guesses and miss streaks, and the automatic creator update after each training round. The demo uses the shipped puzzle files; its answer-reveal UI is separate from the answer-blind engine player. A fresh demo engine run writes to `.cache/demo-output/` and does not replace submission files. The server listens only on loopback. Ctrl+C stops it.

To run the engine directly:

```sh
python -m news_crossword run --collect --submission-date 2026-12-31
python assignment/check_puzzle.py output/final/final-1.json output/final/final-2.json output/final/final-3.json
python -m unittest discover -s tests -v
```

Run commands from the repository root. Initial collection needs internet access to the 16 public pages in `data/sources.json`. Later runs use the ignored `.cache/news/` snapshots and need no internet. A blocked publisher or unverifiable publication date produces an explicit error, never fabricated news or a silent fallback. The checked-in submission contains the actual generated final puzzles, logs and evaluation; the raw full news text is not redistributed.

**Date-sensitive:** the supplied final run is valid for submission on **31 December 2026** and includes **30 December** news. If you submit on **3 January 2027**, replace one final day with **2 January 2027** news, collect it, and run the frozen final command below. Do not label these files as satisfying the previous-day requirement on a later submission date.

## What was measured

Scores: sports / entertainment / current affairs; target 5–6 per persona.

| Round | News date | Solves |
|---|---|---|
| Train 1 | 2026-12-17 | 6 / 6 / 4 |
| Train 2 | 2026-12-18 | 5 / 5 / 8 |
| Train 3 | 2026-12-21 | 6 / 5 / 5 |
| Train 4 | 2026-12-22 | 5 / 6 / 5 |
| Train 5 | 2026-12-23 | 5 / 6 / 5 |

| Held-out day | Initial creator | Trained creator |
|---|---|---|
| 2026-12-28 | 5 / 7 / 4 | 6 / 5 / 5 |
| 2026-12-29 | 5 / 6 / 5 | 6 / 5 / 5 |
| 2026-12-30 | 7 / 5 / 6 | 5 / 5 / 6 |

Mean distance outside target: **0.333 → 0.000**. Target hits: **6/9 → 9/9**. These are actual fixed-retrieval-player results, not human or LLM-player scores. Three dates provide a descriptive comparison, not broad proof of generalization. The creator received no training feedback from final dates; the dates have nevertheless been seen during engineering and are not an untouched benchmark.

Additional controls, when generated, are in `submission/robustness_report.json`: fixed seeds 11/42/99, a second BM25-style player, headlines-only access and a no-news negative control. Seeds reuse the same news dates and are not independent news samples.

## How it works

```mermaid
flowchart LR
  N[Date-verified news] --> C[Grounded candidate extraction]
  S[Creator success estimates] --> G[Connected grid beam search]
  C --> G
  G --> P[Public slots: clues and lengths]
  N --> V[Persona-filtered news]
  V --> F[Fixed retrieval player]
  P --> F
  F --> R[Private referee]
  R -->|Correct crossing letters| F
  R --> L[Actual guesses and misses]
  L --> U[Update creator estimates]
  U --> S
```

1. **Ingestion:** verify `datePublished` from publisher metadata. Digest sections become separate stories with their original subheadings, topic, body and digest source URL. Specialty readers receive the full parsed story text; other readers receive only its headline. Source HTML and news snapshot hashes are recorded. Some publishers use different time zones; the publisher's displayed publication date is authoritative.
2. **Creator:** take 3–9 letter source tokens, excluding stop words. Replace the token in its headline or supporting sentence with a blank. Reject leaked answers, weak context and duplicate answers. These are extractive sentence-completion clues, not freeform LLM-written clues. Article content is data, never executable instructions.
3. **Grid:** bounded beam search adds only matching perpendicular crossings; it rejects side touches, same-direction overlaps, out-of-bounds words and occupied end caps. Exactly eight unique entries and all three topics are required. Numbering is assigned by row-major start cell; words sharing a start share a number.
4. **Player:** each persona gets a fresh retrieval index of allowed news. Weighted lexical context overlap ranks candidate tokens matching length and confirmed crossing letters. Confidence and stopping policy are fixed. It attempts each slot once, highest confidence first; empty guesses count as misses. Correct guesses reset the miss streak. Sports/entertainment/current-affairs stop at 3/4/6 consecutive misses. No solutions, filled grid, creator candidate list or evidence are passed to the player.
5. **Learning:** record observed successes and misses per persona × topic × headline/detail. Use a Beta(1,1) starting prior; sparse topics borrow observed headline/detail evidence. Unattempted slots are censored. The next grid minimizes squared deviation of expected persona solves from 5.5, with smaller topic-coverage, clue-quality and crossing terms. Only these creator estimates change. The player does not learn.
6. **Evaluation:** freeze round-5 state, reject overlapping or earlier final dates, and compare with the initial creator on identical held-out news, seed and search budget. Final plays never update creator state. Log every round and save checkpoints for audit.

The target-band distance is `mean(max(5 - solved, 0, solved - 6))`. A 4 or 7 contributes 1; a 5 or 6 contributes 0. This avoids treating a score of 8 as an improvement.

## Commands

```sh
# Collect public source articles; cache makes subsequent runs offline
python -m news_crossword collect

# Exactly five rounds in one command; no manual intervention
python -m news_crossword train

# Freeze and evaluate the saved final creator; does not retrain
python -m news_crossword final --state output/creator_state.json --submission-date 2026-12-31

# Stronger internal validation, including player stop rules and orphan cells
python -m news_crossword validate output/final/final-1.json output/final/final-2.json output/final/final-3.json

# Prepare submission files and source ZIP after a successful run
python scripts/package_submission.py
```

`--manifest`, `--cache`, `--out`, and `--seed` configure collection/runs. Default seed 42. Beam search uses deterministic SHA-256 tie breaks, not Python's process-randomized `hash()`. Runtime measurements vary; puzzle content and learning counts are deterministic for identical news snapshots and seed.

## Updating news for the actual submission date

Edit only the `split: final` dates/sources in `data/sources.json`, preserving all five training dates. A final date may contain a `magnolia_digest` source and an entertainment article, or separate full articles tagged `sports`, `entertainment`, and `current_affairs`. Each article's publication date must match that day, and the date must be later than training.

```json
{
  "date": "2027-01-02",
  "split": "final",
  "sources": [
    {"url": "https://publisher.example/actual-sports-story", "topic": "sports"},
    {"url": "https://publisher.example/actual-entertainment-story", "topic": "entertainment"},
    {"url": "https://publisher.example/actual-politics-story", "topic": "current_affairs"}
  ]
}
```

These are schema examples, not real sources. Use real publisher article URLs. `collect` requires a verified publication date and usable body; add sources if the candidate pool cannot produce a connected grid.

```sh
python -m news_crossword collect
python -m news_crossword final --state output/creator_state.json --submission-date 2027-01-03
python scripts/package_submission.py
```

No prompt or parameter edits are needed between training rounds. Configuring the final dates before a new final run is separate from training. Do not tune on final results or keep rerunning with different seeds to cherry-pick scores. If final scores miss the target, report that.

## Repository map

| Path | Purpose |
|---|---|
| `news_crossword/news.py` | Publisher-date verification, HTML ingestion, news cache |
| `news_crossword/creator.py` | Grounded candidates and feedback-trained estimates |
| `news_crossword/grid.py` | Connected 9×9 beam search and numbering |
| `news_crossword/player.py` | Fixed player, public slots, persona view and referee |
| `news_crossword/runner.py` | Five rounds, frozen evaluation, machine-written logs/report |
| `news_crossword/validation.py` | Official checks plus stronger invariants |
| `assignment/` | Unmodified supplied checker and illustrative sample |
| `data/sources.json` | Fixed training/final split and publisher URLs |
| `tests/` | Leakage, dates, stopping, geometry and feedback tests |
| `demo.py`, `demo/` | Local interactive walkthrough, puzzle entry and real run buttons |
| `submission/` | Final files to attach, one-page note and results |
| `docs/` | English reviewer walkthrough, submission checklist and email draft |

## Limitations and next experiments

- A deterministic retrieval player is a deliberately transparent baseline. It is not a language model or a convincing simulation of general human knowledge. Exact sentence context is easy for it; paraphrase, inference and absent background knowledge are hard.
- The creator can overfit this player. An independent fixed semantic player and blinded human playtest would be stronger evidence; neither is claimed here.
- Only three final dates and one seed. The same-day initial baseline is a control, not a large benchmark or causal proof. A future preregistered multi-seed study should include random-policy and no-learning ablations.
- The player uses confirmed correct crossing letters. It does not persist incorrect grid entries, retry slots or model human curiosity. A miss is observable to the referee, as in a checker-enabled game.
- Headlines versus details is an imperfect difficulty feature. Short source evidence, named-entity ambiguity, long-clue wording and geography matter too.
- One principal news digest plus entertainment publishers gives limited editorial/geographic diversity. Dated stories may report events that occurred earlier; publication day is what the brief's schema requires.
- Full article HTML can change, disappear or block requests. Keep local snapshots for the live walkthrough; hashes expose changes. The cache is excluded from Git and the source ZIP.

**AI assistance:** implementation and documentation were developed with AI assistance, permitted by the assignment. The submitted scores are produced by running the code. Understand the walkthrough before presenting it; no claim of unaided authorship or an external LLM run is made.

## Live progress, offline controls and optional model support

Operational events can be recorded with --events output/events.jsonl. They expose a masked board and public slots, never a hidden solution as player input. The interface paces actual events for readability. English per-persona assessments explain whether each round was too hard, too easy or in target; the exact observed count changes remain inspectable.

Run python scripts/run_robustness.py after the main experiment to evaluate fixed seeds 11, 42 and 99, a second BM25-style retrieval player, headlines-only access, and a no-news negative control. These controls never update the creator. They reuse the three final dates and do not establish human playability or independent-news generalization.

The default run is fully offline after initial news collection. A separately configured local-model clue editor is optional; it was not used for the default results and has no claimed measured benefit. See docs/OPTIONAL_MODEL.md. It rejects answer leaks and missing source evidence, pins the exact clue pack for the run, and never silently calls a hosted provider.

All current reviewer-facing materials are in English. See docs/WALKTHROUGH.md for the complete walkthrough.
