"""Rebuild one final puzzle in fresh processes with different hash randomization."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from news_crossword.runner import fingerprint

code='''
import json
from news_crossword.news import load_day
from news_crossword.creator import CreatorState
from news_crossword.runner import make_puzzle, fingerprint
state=CreatorState(json.load(open('submission/creator_state.json',encoding='utf-8')))
shipped=json.load(open('submission/final-3.json',encoding='utf-8'))
puzzle,audit=make_puzzle(load_day('.cache/news',shipped['news_date']),state,'final-3',42)
print(fingerprint(puzzle))
'''

if __name__=='__main__':
    values=[subprocess.check_output([sys.executable,'-c',code],env=dict(os.environ,PYTHONHASHSEED=str(seed)),cwd=ROOT,text=True).strip() for seed in (1,77)]
    expected=fingerprint(json.loads((ROOT/'submission/final-3.json').read_text(encoding='utf-8')))
    if len(set(values+[expected]))!=1: raise AssertionError({'fresh_processes':values,'shipped':expected})
    print('PASS: two fresh processes and shipped final-3 are byte-content equivalent.')
    print('Canonical puzzle SHA-256:',expected)
