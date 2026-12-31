To: supan@godubdub.com

Subject: Crossword Assignment - Karishma Jethwani

Hi Supan,

Thank you for the opportunity. Please find my crossword-engine assignment below.

Code and run instructions: https://github.com/karishma244/dubdub-news-crossword

The creator runs five feedback-driven training rounds automatically. A fixed, answer-blind retrieval player plays each puzzle as all three personas. I then freeze the creator and evaluate it on three held-out news dates, with a paired initial-creator baseline.

On the included held-out run, target-band hits increased from 5/9 to 9/9 persona games; mean distance outside the 5–6 solve band decreased from 0.444 to 0.000. The one-page note describes the design choices, evidence and limitations, including the use of an extractive player rather than a human or LLM player.

Attached:
- final-1.json, final-2.json, final-3.json (each includes all persona attempts)
- improvement_log.json
- one_page.pdf

All three final puzzles pass the supplied check_puzzle.py validator. I would be happy to run the agents and walk through the implementation on the call.

Best,
Karishma Jethwani

---
Before sending: send a NEW email from the address used to apply. The included final run uses 28, 29 and 30 December 2026 and fits a 31 December submission. If you submit later, regenerate using news from the day before that actual submission date. If results change, update the metrics in this email from the regenerated evaluation.json. This file is a draft; no email has been sent.
