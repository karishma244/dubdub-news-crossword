# Reviewer walkthrough

## Goal

The creator makes a daily news crossword and improves from the behaviour of a fixed player. Each of three personas should solve five or six of the eight answers. Eight correct answers is too easy: the objective is calibrated difficulty.

## Run on a new computer

Install Python 3.10 or later. Download and extract the whole repository, or clone it, and open a terminal in its root folder.

```sh
git clone https://github.com/karishma244/dubdub-news-crossword.git
cd dubdub-news-crossword
python demo.py --open
```

The interface displays shipped puzzles without downloading news. To reproduce the complete recorded experiment:

```sh
python -m news_crossword run --collect --submission-date 2026-12-31
python -m unittest discover -s tests -v
python assignment/check_puzzle.py output/final/final-1.json output/final/final-2.json output/final/final-3.json
```

The date above reproduces the existing experiment. Later actual submissions require their own previous-day news. Initial collection needs internet access; later runs use the local cache. Publisher changes and missing dates produce explicit errors.

## Interface

1. **Try a puzzle:** select a date and clue, then type into highlighted cells. Use **Check my answers**, **Reveal answers**, and **Reset**. The clue list gives the answer length and direction for each entry.
2. **Player replay:** select a persona and advance through its actual recorded attempts. Saved replay is distinct from a fresh inference run.
3. **Explore the learning:** inspect training scores, updated estimates and held-out comparisons.
4. **Run locally:** launch actual tests or the complete experiment. Demo runs write to `.cache/demo-output` and preserve submission files.

Human entry is a demonstration, not creator training. In the automated experiment, three simulated players generate the feedback used for the next puzzle.

## Architecture

The loader verifies source dates and prepares stories. The creator extracts grounded candidates. Bounded beam search places eight unique answers in a connected 9x9 grid. Players receive public slots and persona-filtered news. A separate referee checks guesses and exposes confirmed crossing letters. After the round, creator estimates update from observed successes and misses.

Each player starts fresh. Public slots contain no answer key, solution grid, creator evidence or hidden candidate list. The creator stores aggregate observations and training dates, not memorized news or answer lists. Final evaluation uses a frozen creator and disjoint later news dates.

## Baseline learning and limitations

Success/miss counts are grouped by persona, topic and headline/detail exposure. Unattempted clues are censored. Sparse categories borrow observed evidence from the same exposure class. Grid scoring targets expected solves near 5.5 with smaller coverage, quality and crossing terms.

This is online statistical adaptation, not neural-network fine-tuning. The exact smoothing is in `CreatorState.probability`. The fixed retrieval baseline uses weighted lexical context matching, so it is unlike a human: exact text is easy, while paraphrase and general knowledge are difficult. A model-backed extension must be measured separately before claiming a benefit.

Sports, entertainment and current-affairs players stop after three, four and six consecutive misses. Correct guesses reset the streak. Player thresholds and rules never change during the five-round run.

The creator can learn the fixed player's habits. Paired held-out evaluation helps, but three dates do not establish broad generalization. Independent player evaluation, natural clues and wider source coverage remain important quality checks.

## Call demonstration

Explain the target and news-access rules; run tests; execute five rounds with cached news; inspect a before/after estimate in the improvement log; show final persona attempts; run the supplied checker; discuss the paired baseline and limitations.

AI assistance was used as permitted by the assignment. Results come from actual code execution. No claim of unaided authorship or unexecuted model experiments is made.
