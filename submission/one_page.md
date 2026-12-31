# News Crossword Engine — Karishma Jethwani

**Design.** A creator extracts 3–9 letter answers and sentence-completion clues from dated publisher articles. A bounded beam search places exactly eight unique answers on a connected 9×9 grid, with standard numbering and no accidental adjacent entries. Every word retains its source. A separate referee alone holds solutions.

**Player.** Three newly instantiated fixed retrieval agents receive all headlines and full text only for their specialty. Weighted context overlap proposes answers from allowed text; confirmed crossing letters constrain later guesses. Players attempt high-confidence slots first and stop after 3/4/6 consecutive misses. Public slots contain no answers, filled grid, creator evidence, or candidate pool.

**Learning.** Following each of five distinct training days, the creator updates Beta success/miss estimates per persona × topic × headline/detail. Unattempted words are censored. Sparse categories borrow observed headline/detail evidence. The next search scores layouts by expected distance from 5.5 solves for each persona, topic coverage, clue quality and crossings. Only gameplay changes these estimates; no prompts, player thresholds or code change between rounds.

**Choices and rejected options.** Python standard library makes runs inspectable, inexpensive and reproducible. Search enforces grid constraints. Small feedback counts favour an auditable statistical learner over unmeasured fine-tuning. Answer-aware scoring, player changes, tuning against final plays, fake dates and manual round edits were rejected. The default is an extractive baseline; optional local-model clue editing is separate and unmeasured. Abbreviation-aware segmentation preserves complete source contexts. Live boards display actual engine events and automatic feedback assessments.

**Evidence.** Initial and trained creator use the same held-out dates, seed, player and search budget. Scores below are sports / entertainment / current affairs.

| Held-out date | Initial creator | Trained creator |
|---|---|---|
| 2026-12-28 | 5 / 7 / 4 | 6 / 5 / 5 |
| 2026-12-29 | 5 / 6 / 5 | 6 / 5 / 5 |
| 2026-12-30 | 7 / 5 / 6 | 5 / 5 / 6 |

Mean distance outside the 5–6 band: **0.333 → 0.000**. The creator **improved** on these held-out days; **9/9** trained persona games hit the target. This small comparison is descriptive, not proof of generalization. Exact count changes, guesses, source hashes and checkpoints are machine-written. Offline controls repeat three fixed search seeds on the same dates as a reproducibility check, use a second BM25-style retriever (9/9 target hits), and remove all news (all-zero control: True). Seed repeats are not independent games. Reused dates and lexical controls do not establish human realism.

**What it learned and limitations.** It estimates which topic/exposure combinations are actually accessible to each fixed persona and changes the selected mix. A lexical player remembers exact context better than a human, lacks common knowledge and semantic inference, and cannot reason about paraphrases. Extractive clues can sound mechanical; one main digest publisher limits geographic diversity. An independent fixed semantic player and wider publisher set are the next evaluation, not an unmeasured claim. Final date compliance is checked against 2026-12-31.
