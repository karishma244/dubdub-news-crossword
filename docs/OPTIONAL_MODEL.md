# Optional local-model editorial experiment

The submitted default experiment is fully offline after news collection and uses no language-model dependency. The local-model adapter is optional and **has not been used to produce the reported default scores**. Do not describe its potential benefits as measured improvements.

An existing local Ollama model can generate standalone English clues before a run. Source sentences are supplied as data, and each returned clue is checked for answer leakage, length, language script and an exact answer-bearing evidence span. These checks do not prove semantic entailment or editorial quality; a source-grounded human review remains necessary.

```sh
python scripts/prepare_model_clues.py --model YOUR_INSTALLED_LOCAL_MODEL
python -m news_crossword run --clue-pack .cache/model-clue-pack.json --out output-model --submission-date 2026-12-31
```

The adapter accepts only an explicit loopback Ollama endpoint. It does not read API keys, fall back to a hosted provider, or silently substitute failed edits. The prepared pack is tied to exact news snapshot hashes, and its hash is pinned in the run configuration. Do not edit it between rounds or tune it against final plays. A model-backed run needs its own report and evaluation.

The player remains the fixed answer-blind retrieval player in this optional experiment. The editor sees answers because it writes clues; the player never receives the editor's answer-bearing inputs or evidence pack.

References: [Ollama generation API](https://docs.ollama.com/api/generate) and [structured JSON outputs](https://docs.ollama.com/capabilities/structured-outputs).
