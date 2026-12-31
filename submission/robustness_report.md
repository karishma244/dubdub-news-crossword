# Offline robustness audit

Protocol fixed before execution: seeds 11, 42 and 99; the same three final dates; frozen creator and fixed player rules. These seed repeats check deterministic search reproducibility and are not independent games. This audit is not used to tune the creator.

| Date | Seed | Initial scores | Trained scores |
|---|---:|---|---|
| 2026-12-28 | 11 | 5 / 7 / 4 | 6 / 5 / 5 |
| 2026-12-28 | 42 | 5 / 7 / 4 | 6 / 5 / 5 |
| 2026-12-28 | 99 | 5 / 7 / 4 | 6 / 5 / 5 |
| 2026-12-29 | 11 | 5 / 6 / 5 | 6 / 5 / 5 |
| 2026-12-29 | 42 | 5 / 6 / 5 | 6 / 5 / 5 |
| 2026-12-29 | 99 | 5 / 6 / 5 | 6 / 5 / 5 |
| 2026-12-30 | 11 | 7 / 5 / 6 | 5 / 5 / 6 |
| 2026-12-30 | 42 | 7 / 5 / 6 | 5 / 5 / 6 |
| 2026-12-30 | 99 | 7 / 5 / 6 | 5 / 5 / 6 |

Target hits: 18/27 initial; 27/27 trained.
Mean distance outside target: 0.333 initial; 0.000 trained.

| Date | Control | Sports / entertainment / current affairs |
|---|---|---|
| 2026-12-28 | independent_bm25 | 6 / 5 / 5 |
| 2026-12-28 | headlines_only | 4 / 4 / 4 |
| 2026-12-28 | no_news_negative_control | 0 / 0 / 0 |
| 2026-12-29 | independent_bm25 | 6 / 5 / 5 |
| 2026-12-29 | headlines_only | 4 / 4 / 4 |
| 2026-12-29 | no_news_negative_control | 0 / 0 / 0 |
| 2026-12-30 | independent_bm25 | 5 / 5 / 6 |
| 2026-12-30 | headlines_only | 4 / 4 / 4 |
| 2026-12-30 | no_news_negative_control | 0 / 0 / 0 |

The no-news negative control should solve zero words. The BM25 control tests a second retrieval implementation. It does not establish human realism.

- The BM25 control is another lexical retriever, not a semantic or human player.
- Seeds reuse the same three dates and do not represent independent news samples.
- These dates were used during development; this is a robustness audit, not a new untouched benchmark.
- No claim of improved clue naturalness or human playability is inferred from retrieval scores.
