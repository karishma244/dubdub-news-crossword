import copy
import json
from pathlib import Path
import tempfile
import unittest
from news_crossword.creator import Candidate,CreatorState,candidates,PERSONAS
from news_crossword.grid import Layout,add,build,serialize
from news_crossword.news import validate_day,extract
from news_crossword.player import allowed_news,public_slots,RetrievalPlayer,play_all,Referee
from news_crossword.runner import final,fingerprint
from news_crossword.validation import validate

def item(answer,topic='sports'):
    return Candidate(answer,'A sufficiently informative clue',topic,{'title':'Test source','url':'https://example.org/news','published_date':'2026-12-01'},'headline','evidence',1)

class GridTests(unittest.TestCase):
    def test_crossing_and_illegal_adjacency(self):
        root=Layout({}, {},[])
        a=add(root,item('CRICKET'),(4,1,0,1)); self.assertIsNotNone(a)
        b=add(a,item('RACE'),(4,2,1,0)); self.assertIsNotNone(b)
        self.assertIsNone(add(a,item('CRICKET'),(4,1,0,1)))
        self.assertIsNone(add(a,item('CRICKET'),(3,1,0,1)))
        self.assertIsNone(add(a,item('TEAM'),(8,0,1,0)))
        self.assertIsNone(add(a,item('TEAM'),(0,0,0,1)))
    def test_conflicting_crossing(self):
        a=add(Layout({}, {},[]),item('CRICKET'),(4,1,0,1))
        self.assertIsNone(add(a,item('TEAM'),(4,2,1,0)))

class IsolationTests(unittest.TestCase):
    def setUp(self):
        self.day={'articles':[{'title':'Falcons win final','body':'Falcons lifted a silver trophy.','topic':'sports'},
                              {'title':'Singer plans tour','body':'The unreleased album is AMBER.','topic':'entertainment'}]}
        self.puzzle={'words':[{'id':'1A','answer':'FALCONS','clue':'____ win final','row':1,'col':1,'direction':'across'}]}
    def test_specialty_access_and_no_answers_in_public_slots(self):
        sports=allowed_news(self.day,'sports_fan'); entertainment=allowed_news(self.day,'entertainment_fan')
        self.assertEqual(sports[1]['text'],''); self.assertEqual(entertainment[0]['text'],'')
        slot=public_slots(self.puzzle)[0]
        self.assertFalse(hasattr(slot,'answer')); self.assertFalse(hasattr(slot,'source'))
        self.assertNotIn('AMBER',str(sports))
    def test_guesses_independent_of_hidden_answer(self):
        slot=public_slots(self.puzzle)[0]; p=RetrievalPlayer(allowed_news(self.day,'sports_fan'))
        first=p.propose(slot,'_'*7)
        self.puzzle['words'][0]['answer']='ZZZZZZZ'
        second=RetrievalPlayer(allowed_news(self.day,'sports_fan')).propose(public_slots(self.puzzle)[0],'_'*7)
        self.assertEqual(first,second); self.assertEqual(first[0],'FALCONS')
    def test_referee_reveals_only_correct_letters(self):
        r=Referee(self.puzzle); slot=r.slots[0]
        self.assertFalse(r.submit(slot,'XXXXXXX')); self.assertEqual(r.pattern(slot),'_______')
        self.assertTrue(r.submit(slot,'FALCONS')); self.assertEqual(r.pattern(slot),'FALCONS')
    def test_give_up_exact_streak(self):
        words=[dict(self.puzzle['words'][0],id=f'{i+1}A',answer='ZZZZZZZ',clue='Completely unknowable clue',row=i+1) for i in range(8)]
        p={'words':words,'plays':[]}; play_all(p,self.day)
        self.assertEqual([len(x['attempts']) for x in p['plays']],[3,4,6])
        self.assertTrue(all(x['gave_up'] for x in p['plays']))

class LearningTests(unittest.TestCase):
    def test_only_attempted_words_update_and_state_changes(self):
        state=CreatorState(); before=fingerprint(state.export())
        p={'words':[{'id':'1A','answer':'TEAM'},{'id':'2D','answer':'NEWS'}],
           'plays':[{'persona':'sports_fan','attempts':[{'word':'1A','guess':'TEAM'}]}]}
        meta={'1A':{'feature':'sports|headline'},'2D':{'feature':'current_affairs|detail'}}
        change=state.update('2026-12-01',p,meta)
        self.assertNotEqual(before,fingerprint(state.export()))
        self.assertEqual(state.observations,{'sports_fan|sports|headline':[1,0]})
        self.assertEqual(change['unattempted_censored']['sports_fan'],1)
    def test_held_out_overlap_and_submission_date_rejected(self):
        state=CreatorState({'rounds':5,'training_dates':['2026-12-01','2026-12-02','2026-12-03','2026-12-04','2026-12-05']})
        with tempfile.TemporaryDirectory() as out:
            with self.assertRaisesRegex(ValueError,'overlap'): final(['2026-12-01','2026-12-07','2026-12-08'],'missing',out,state)
            with self.assertRaisesRegex(ValueError,'day before'): final(['2026-12-06','2026-12-07','2026-12-08'],'missing',out,state,submission_date='2026-12-10')

class IngestionTests(unittest.TestCase):
    def test_publisher_date_not_overwritten(self):
        html='<script type="application/ld+json">{"@type":"NewsArticle","datePublished":"2026-12-01","headline":"Real title","articleBody":"'+('news '*50)+'"}</script>'
        with self.assertRaisesRegex(ValueError,'Publication-date'): extract({'date':'2026-12-02','url':'https://example.org','topic':'sports'},html)
        self.assertEqual(extract({'date':'2026-12-01','url':'https://example.org','topic':'sports'},html)[0]['title'],'Real title')
    def test_cross_date_article_rejected(self):
        day={'date':'2026-12-01','articles':[{'title':'News','body':'Story','topic':'sports','source':{'url':'https://example.org','published_date':'2026-12-02'}}]}
        with self.assertRaisesRegex(ValueError,'Cross-date'): validate_day(day)

if __name__=='__main__': unittest.main()
