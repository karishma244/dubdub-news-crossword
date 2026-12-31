"""Optional local-model experiment; not used for the default offline submission."""
from pathlib import Path
import argparse
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from news_crossword.creator import candidates
from news_crossword.news import load_day
from news_crossword.optional_model import LocalClueEditor,candidate_key
from news_crossword.runner import dump,fingerprint
import json

if __name__=='__main__':
    p=argparse.ArgumentParser(description='Prepare validated English clues using an explicitly configured local model')
    p.add_argument('--model',required=True); p.add_argument('--endpoint',default='http://127.0.0.1:11434')
    p.add_argument('--manifest',default='data/sources.json'); p.add_argument('--cache',default='.cache/news')
    p.add_argument('--out',default='.cache/model-clue-pack.json'); args=p.parse_args()
    editor=LocalClueEditor(args.model,args.endpoint); pack={'schema_version':1,'model':args.model,'days':{}}
    for record in json.loads(Path(args.manifest).read_text(encoding='utf-8'))['days']:
        day=load_day(args.cache,record['date']); pool=candidates(day); edits={}
        for start in range(0,len(pool),6):
            batch=pool[start:start+6]; changed=editor.edit(batch)
            for original,edited in zip(batch,changed):
                edits[candidate_key(original)]={'clue':edited.clue,'evidence':original.evidence}
        pack['days'][day['date']]={'news_sha256':fingerprint(day),'edits':edits}
        dump(args.out,pack); print('Prepared optional editorial clues for',day['date'],flush=True)
