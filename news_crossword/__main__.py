import argparse
import json
from pathlib import Path
from .news import collect
from .creator import CreatorState
from .runner import train,final
from .validation import validate

def main():
    parser=argparse.ArgumentParser(description='Feedback-trained, source-grounded news crossword engine')
    sub=parser.add_subparsers(dest='command',required=True)
    for name in ('collect','run','train','final'):
        p=sub.add_parser(name); p.add_argument('--manifest',default='data/sources.json'); p.add_argument('--cache',default='.cache/news')
        if name!='collect': p.add_argument('--out',default='output'); p.add_argument('--seed',type=int,default=42)
        if name in ('run','final'): p.add_argument('--submission-date',help='YYYY-MM-DD; requires previous-day news in final split')
        if name=='final': p.add_argument('--state',default='output/creator_state.json')
        if name in ('run','train'): p.add_argument('--collect',action='store_true',help='Fetch/cache verified source articles first')
    p=sub.add_parser('validate'); p.add_argument('files',nargs='+')
    args=parser.parse_args()
    if args.command=='validate':
        for f in args.files: validate(json.loads(Path(f).read_text(encoding='utf-8'))); print('PASS',f)
        return
    if args.command=='collect' or getattr(args,'collect',False): collect(args.manifest,args.cache)
    if args.command=='collect': return
    manifest=json.loads(Path(args.manifest).read_text(encoding='utf-8'))
    dates=lambda split:[d['date'] for d in manifest['days'] if d['split']==split]
    if args.command in ('train','run'): state=train(dates('train'),args.cache,args.out,args.seed)
    else: state=CreatorState(json.loads(Path(args.state).read_text(encoding='utf-8')))
    if args.command in ('final','run'): final(dates('final'),args.cache,args.out,state,args.seed,args.submission_date)

if __name__=='__main__': main()
