"""A separately implemented BM25-style retrieval control, not a human model."""
import math
import re
from collections import Counter
from .creator import content,tokens
from .text import split_sentences

class BM25Player:
    VERSION='bm25-evidence-control-v1'
    def __init__(self,view):
        self.documents=[]
        for article in view:
            self.documents.append(article['headline'])
            self.documents.extend(split_sentences(article['text']))
        self.documents=[s for s in self.documents if s.strip()]
        self.terms=[Counter(t.lower() for t in tokens(s) if t.lower() in content(s)) for s in self.documents]
        self.df=Counter(term for row in self.terms for term in row)
        self.average=sum(sum(r.values()) for r in self.terms)/max(len(self.terms),1)
    def propose(self,slot,pattern):
        query=content(slot.clue); ranked={}
        if not query: return '',0.0
        def weight(term): return math.log(1+(len(self.terms)-self.df.get(term,0)+0.5)/(self.df.get(term,0)+0.5))
        ideal=sum(weight(t) for t in sorted(query))
        for sentence,row in zip(self.documents,self.terms):
            for word in tokens(sentence):
                guess=word.upper()
                if len(guess)!=slot.length or any(p!='_' and p!=c for p,c in zip(pattern,guess)): continue
                context=dict(row); context.pop(word.lower(),None)
                length=sum(context.values()); score=0.0
                for term in sorted(query):
                    frequency=context.get(term,0)
                    score+=weight(term)*frequency*2.2/(frequency+1.2*(0.25+0.75*length/max(self.average,1)))
                coverage=len(query&context.keys())/len(query)
                value=0.75*min(score/max(ideal,1e-12),1)+0.25*coverage
                ranked[guess]=max(ranked.get(guess,0),value)
        choices=sorted(ranked.items(),key=lambda v:(-v[1],v[0]))
        if not choices: return '',0.0
        guess,score=choices[0]; next_score=choices[1][1] if len(choices)>1 else 0
        if score<0.64 or (score-next_score<0.015 and '_' in pattern): return '',score*0.4
        return guess,score-0.2*next_score
