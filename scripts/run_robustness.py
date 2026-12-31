from pathlib import Path
import argparse
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from news_crossword.robustness import evaluate

if __name__=='__main__':
    p=argparse.ArgumentParser(description='Run fixed offline robustness controls without updating the creator')
    p.add_argument('--cache',default='.cache/news'); p.add_argument('--out',default='output')
    args=p.parse_args(); evaluate(args.cache,args.out)
