"""Bounded beam search. All added words intersect; side adjacency is forbidden."""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
import random
from .creator import PERSONAS

SIZE = 9

@dataclass
class Layout:
    cells: dict
    directions: dict
    placed: list

def placements(layout, answer):
    if not layout.placed:
        for r in (3,4,5):
            yield r,(SIZE-len(answer))//2,0,1
        return
    seen = set()
    for (r,c),letter in layout.cells.items():
        for i,ch in enumerate(answer):
            if ch != letter: continue
            for dr,dc in ((0,1),(1,0)):
                pos = (r-dr*i,c-dc*i,dr,dc)
                if pos not in seen: seen.add(pos); yield pos

def add(layout, candidate, pos):
    r,c,dr,dc = pos; text = candidate.answer; cells = layout.cells
    end = (r+dr*(len(text)-1),c+dc*(len(text)-1))
    if min(r,c,*end)<0 or max(r,c,*end)>=SIZE: return None
    if (r-dr,c-dc) in cells or (end[0]+dr,end[1]+dc) in cells: return None
    overlaps = 0; orientation = "A" if dc else "D"
    for i,ch in enumerate(text):
        point = (r+i*dr,c+i*dc); y,x = point
        if point in cells:
            if cells[point] != ch or orientation in layout.directions[point]: return None
            overlaps += 1
        elif (y+dc,x+dr) in cells or (y-dc,x-dr) in cells: return None
    if layout.placed and not overlaps: return None
    newcells = dict(cells); directions = {p:set(d) for p,d in layout.directions.items()}
    for i,ch in enumerate(text):
        point=(r+i*dr,c+i*dc); newcells[point]=ch; directions.setdefault(point,set()).add(orientation)
    return Layout(newcells,directions,layout.placed+[(candidate,pos)])

def signature(layout):
    return tuple(sorted((c.answer,*p) for c,p in layout.placed))

def layout_score(layout, state):
    n=len(layout.placed); expected=[sum(state.probability(c,p) for c,_ in layout.placed) for p in PERSONAS]
    target=5.5*n/8
    difficulty=sum((v-target)**2 for v in expected)
    counts={t:sum(c.topic==t for c,_ in layout.placed) for t in ("sports","entertainment","current_affairs")}
    diversity=sum(min(v,2) for v in counts.values())
    quality=sum(c.quality for c,_ in layout.placed)
    crossings=sum(len(d)==2 for d in layout.directions.values())
    return -4*difficulty + 0.65*diversity + 0.15*quality + 0.12*crossings

def build(pool, state, seed=42, beam_width=32):
    if len({c.answer for c in pool})<8: raise ValueError("Not enough distinct grounded candidates")
    rng=random.Random(seed); ranked=list(pool); rng.shuffle(ranked)
    beam=[Layout({}, {}, [])]
    for depth in range(8):
        options=[]; seen=set()
        for layout in beam:
            used={c.answer for c,_ in layout.placed}
            for candidate in ranked:
                if candidate.answer in used: continue
                for pos in placements(layout,candidate.answer):
                    child=add(layout,candidate,pos)
                    if child is None: continue
                    sig=signature(child)
                    if sig in seen: continue
                    seen.add(sig)
                    # Tiny deterministic tie break, independent of Python's randomized hash().
                    tie=int(hashlib.sha256(repr(sig).encode()).hexdigest()[:8],16)/2**32
                    options.append((layout_score(child,state)+tie*0.002,child))
        if not options: raise ValueError(f"No connected layout at depth {depth+1}; add more news sources")
        options.sort(key=lambda x:x[0],reverse=True)
        beam=[child for _,child in options[:beam_width]]
    eligible=[l for l in beam if {c.topic for c,_ in l.placed}>={"sports","entertainment","current_affairs"}]
    if not eligible: raise ValueError("No layout with all three required topics; expand the news pool")
    best=max(eligible,key=lambda l:layout_score(l,state))
    return best

def serialize(layout, puzzle_id, news_date):
    grid=[''.join(layout.cells.get((r,c),'#') for c in range(SIZE)) for r in range(SIZE)]
    starts=sorted({(r,c) for _,(r,c,dr,dc) in layout.placed})
    numbers={p:i+1 for i,p in enumerate(starts)}; words=[]; metadata={}
    for item,(r,c,dr,dc) in sorted(layout.placed,key=lambda x:(x[1][0],x[1][1],-x[1][3])):
        wid=str(numbers[(r,c)])+("A" if dc else "D")
        words.append({"id":wid,"direction":"across" if dc else "down","row":r+1,"col":c+1,
                      "answer":item.answer,"clue":item.clue,"topic":item.topic,"source":item.source})
        metadata[wid]={"feature":item.feature(),"exposure":item.exposure,"evidence":item.evidence}
    return {"puzzle_id":puzzle_id,"news_date":news_date,"grid":grid,"words":words,"plays":[]},metadata
