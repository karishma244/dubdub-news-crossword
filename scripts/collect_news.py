from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from news_crossword.news import collect
if __name__ == "__main__":
    collect(sys.argv[1] if len(sys.argv)>1 else "data/sources.json", ".cache/news")
