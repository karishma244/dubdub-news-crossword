"""Official format checks plus stricter application invariants."""
import importlib.util
from pathlib import Path
import re

_spec=importlib.util.spec_from_file_location('official_check',Path(__file__).resolve().parents[1]/'assignment'/'check_puzzle.py')
_official=importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_official)

def validate(puzzle, day=None):
    errors=_official.check(puzzle)
    words=puzzle['words']; occupied=set()
    if puzzle['puzzle_id'].startswith('final-') and puzzle['puzzle_id'] not in {'final-1','final-2','final-3'}: errors.append('Invalid final ID')
    for w in words:
        if not re.fullmatch('[A-Z]{3,9}',w['answer']): errors.append('Answer must be 3-9 ASCII letters')
        if not w['clue'].strip() or not w['source']['title'].strip(): errors.append('Empty clue/source title')
        dr,dc=(0,1) if w['direction']=='across' else (1,0)
        for i in range(len(w['answer'])): occupied.add((w['row']-1+dr*i,w['col']-1+dc*i))
        if day:
            sources=[a for a in day['articles'] if a['source']['url']==w['source']['url'] and a['topic']==w['topic']]
            if not any(re.search(r'\b'+w['answer']+r'\b',a['title']+' '+a['body'],re.I) for a in sources): errors.append(f"{w['id']}: answer lacks source evidence")
    gridcells={(r,c) for r,row in enumerate(puzzle['grid']) for c,ch in enumerate(row) if ch!='#'}
    if occupied!=gridcells: errors.append('Orphan or missing grid cells')
    for p in puzzle['plays']:
        ids=[a['word'] for a in p['attempts']]
        if len(ids)!=len(set(ids)): errors.append('Player retried a word')
        if not p['gave_up'] and set(ids)!={w['id'] for w in words}: errors.append('Unexplained early stop')
    if errors: raise ValueError('\n'.join(errors))
    return True
