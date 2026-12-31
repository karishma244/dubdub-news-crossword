"""Fixed, answer-blind extractive player. Public input has no solution or evidence fields."""
from __future__ import annotations
from dataclasses import dataclass
import math
import re
from .creator import content, tokens, PERSONAS
from .text import split_sentences

LIMITS = {"sports_fan":3,"entertainment_fan":4,"current_affairs_fan":6}
SPECIALTY = {"sports_fan":"sports","entertainment_fan":"entertainment","current_affairs_fan":"current_affairs"}

@dataclass(frozen=True)
class Slot:
    id: str
    clue: str
    row: int
    col: int
    direction: str
    length: int

def public_slots(puzzle):
    return tuple(Slot(w['id'],w['clue'],w['row'],w['col'],w['direction'],len(w['answer'])) for w in puzzle['words'])

def allowed_news(day, persona):
    # A newly allocated view each game; no mutable memory crosses puzzles/personas.
    return tuple({"headline":a['title'],"text":a['body'] if a['topic']==SPECIALTY[persona] else ""} for a in day['articles'])

class RetrievalPlayer:
    VERSION = "extractive-context-v2"
    def __init__(self, view):
        self.sentences=[]
        for article in view:
            self.sentences.append(article['headline'])
            self.sentences.extend(split_sentences(article['text']))
        self.sentences=[s for s in self.sentences if s.strip()]
        self.frequency={}
        for s in self.sentences:
            for word in content(s): self.frequency[word]=self.frequency.get(word,0)+1
    def propose(self, slot, pattern):
        query=content(slot.clue); ranked={}
        for sentence in self.sentences:
            context=content(sentence)
            if not query & context: continue
            for token in tokens(sentence):
                guess=token.upper()
                if len(guess)!=slot.length: continue
                if any(a!='_' and a!=b for a,b in zip(pattern,guess)): continue
                remaining=context-{token.lower()}
                weights=lambda words:sum(1+math.log((len(self.sentences)+1)/(self.frequency.get(w,0)+1)) for w in sorted(words))
                union=query|remaining
                score=weights(query & remaining)/max(weights(union),1)
                ranked[guess]=max(ranked.get(guess,0),score)
        choices=sorted(ranked.items(),key=lambda x:(-x[1],x[0]))
        if not choices: return '',0.0
        first,score=choices[0]; second=choices[1][1] if len(choices)>1 else 0
        confidence=score-0.2*second
        # Fixed threshold; no score/threshold changes during training.
        if score<0.62 or (score-second<0.015 and '_' in pattern): return '',confidence*0.4
        return first,confidence

class Referee:
    """Only component that compares a proposed guess against a solution."""
    def __init__(self,puzzle):
        self.solutions={w['id']:w['answer'] for w in puzzle['words']}; self.slots=public_slots(puzzle)
        self.known={}
    @staticmethod
    def cells(slot):
        dr,dc=(0,1) if slot.direction=='across' else (1,0)
        return [(slot.row-1+i*dr,slot.col-1+i*dc) for i in range(slot.length)]
    def pattern(self,slot): return ''.join(self.known.get(p,'_') for p in self.cells(slot))
    def submit(self,slot,guess):
        correct=guess==self.solutions[slot.id]
        if correct: self.known.update(zip(self.cells(slot),guess))
        return correct

def play(puzzle, day, persona, on_event=None, player_factory=RetrievalPlayer):
    if persona not in LIMITS: raise ValueError('Unknown persona')
    referee=Referee(puzzle)
    view=allowed_news(day,persona)
    player=player_factory(view)
    if on_event:
        on_event({'type':'persona_started','persona':persona,'miss_limit':LIMITS[persona],
                  'full_stories':sum(bool(a['text']) for a in view),'headline_count':len(view)})
    pending=list(public_slots(puzzle)); attempts=[]; streak=solved=0; trace=[]
    while pending and streak<LIMITS[persona]:
        options=[]
        for slot in pending:
            pattern=referee.pattern(slot); guess,confidence=player.propose(slot,pattern)
            options.append((confidence,slot.id,slot,pattern,guess))
        confidence,_,slot,pattern,guess=max(options,key=lambda x:(x[0],x[1]))
        pending.remove(slot); correct=referee.submit(slot,guess)
        streak=0 if correct else streak+1; solved+=int(correct)
        attempts.append({'word':slot.id,'guess':guess})
        trace.append({'word':slot.id,'pattern_before':pattern,'confidence':round(confidence,4),
                      'correct':correct,'miss_streak_after':streak})
        if on_event:
            on_event({'type':'attempt','persona':persona,'word':slot.id,'guess':guess,'clue':slot.clue,
                      'pattern_before':pattern,'confidence':round(confidence,4),'correct':correct,
                      'miss_streak':streak,'words_solved':solved})
    result={'persona':persona,'attempts':attempts,'gave_up':streak>=LIMITS[persona],'words_solved':solved}
    if on_event: on_event({'type':'persona_completed',**result})
    return result,trace

def play_all(puzzle,day,on_event=None,player_factory=RetrievalPlayer):
    traces={}
    for persona in PERSONAS:
        result,trace=play(puzzle,day,persona,on_event,player_factory); puzzle['plays'].append(result); traces[persona]=trace
    return traces
