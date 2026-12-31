"""Operational progress events; never model reasoning or hidden player inputs."""
import json
from pathlib import Path
import threading

class EventWriter:
    def __init__(self,path):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
        self.path.write_text('',encoding='utf-8'); self.sequence=0; self.lock=threading.Lock()
    def __call__(self,event):
        with self.lock:
            self.sequence+=1
            row=dict(event,sequence=self.sequence)
            with self.path.open('a',encoding='utf-8',newline='\n') as stream:
                stream.write(json.dumps(row,ensure_ascii=False)+'\n'); stream.flush()

def public_puzzle(puzzle):
    return {'puzzle_id':puzzle['puzzle_id'],'news_date':puzzle['news_date'],
            'grid':[''.join('#' if ch=='#' else '_' for ch in row) for row in puzzle['grid']],
            'words':[{k:w[k] for k in ('id','clue','row','col','direction','topic')}|{'length':len(w['answer'])} for w in puzzle['words']]}
