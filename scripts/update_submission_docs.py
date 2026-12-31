"""Refresh human-facing result summaries only from measured output files."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from news_crossword.creator import PERSONAS

def refresh(out='output'):
    directory=ROOT/out
    report=json.loads((directory/'evaluation.json').read_text(encoding='utf-8'))
    log=json.loads((directory/'improvement_log.json').read_text(encoding='utf-8'))
    fmt=lambda values:' / '.join(str(values[p]) for p in PERSONAS)
    rows=['## What was measured','','Scores: sports / entertainment / current affairs; target 5–6 per persona.','',
          '| Round | News date | Solves |','|---|---|---|']
    rows += [f"| Train {r['round']} | {r['news_date']} | {fmt(r['words_solved'])} |" for r in log]
    rows += ['','| Held-out day | Initial creator | Trained creator |','|---|---|---|']
    rows += [f"| {r['date']} | {fmt(r['baseline'])} | {fmt(r['trained'])} |" for r in report['paired_comparison']]
    initial_hits=sum(5<=v<=6 for r in report['paired_comparison'] for v in r['baseline'].values())
    rows += ['',f"Mean distance outside target: **{report['baseline_mean_distance']:.3f} → {report['trained_mean_distance']:.3f}**. Target hits: **{initial_hits}/9 → {report['trained_target_hits']}/9**. These are actual fixed-retrieval-player results, not human or LLM-player scores. Three dates provide a descriptive comparison, not broad proof of generalization. The creator received no training feedback from final dates; the dates have nevertheless been seen during engineering and are not an untouched benchmark.",'',
             'Additional controls, when generated, are in `submission/robustness_report.json`: fixed seeds 11/42/99, a second BM25-style player, headlines-only access and a no-news negative control. Seeds reuse the same news dates and are not independent news samples.','']
    path=ROOT/'README.md'; text=path.read_text(encoding='utf-8')
    start=text.index('## What was measured'); end=text.index('## How it works')
    path.write_text(text[:start]+'\n'.join(rows)+'\n'+text[end:],encoding='utf-8',newline='\n')
    email=f'''To: supan@godubdub.com

Subject: Crossword Assignment - Karishma Jethwani

Hi Supan,

Thank you for the opportunity. My crossword-engine assignment is available here:
https://github.com/karishma244/dubdub-news-crossword

The creator runs five autonomous feedback rounds, then freezes for three final news days. The fixed, answer-blind retrieval player uses the specified persona access and stopping rules. The local interface shows actual round-by-round boards, guesses and creator updates. The default experiment requires no model API key.

In the included paired final evaluation, target-band hits changed from {initial_hits}/9 to {report['trained_target_hits']}/9 persona games, and mean distance outside the 5–6 solve band changed from {report['baseline_mean_distance']:.3f} to {report['trained_mean_distance']:.3f}. The one-page note describes the design choices and limitations; additional offline controls are included in the repository.

Attached: final-1.json, final-2.json, final-3.json, improvement_log.json and one_page.pdf. All final files pass the supplied checker.

I would be happy to run the agents and walk through the implementation on the call.

Best,
Karishma Jethwani

---
Draft only; no email has been sent. This run checks the previous-day requirement for {report['submission_date']}. Before submitting on a later date, regenerate the final news dates and update this summary from the new evaluation. Send a NEW email from the address used to apply.
'''
    (ROOT/'docs/SUBMISSION_EMAIL.md').write_text(email,encoding='utf-8',newline='\n')
    print('Updated English README results and email draft from measured evaluation.')

if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--out',default='output'); refresh(parser.parse_args().out)
