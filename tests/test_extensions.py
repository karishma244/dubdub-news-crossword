import copy
import json
from pathlib import Path
import tempfile
import unittest
from dataclasses import replace
from news_crossword.creator import Candidate,CreatorState
from news_crossword.events import EventWriter,public_puzzle
from news_crossword.independent_player import BM25Player
from news_crossword.optional_model import LocalClueEditor,validate_edit
from news_crossword.player import allowed_news,play_all,public_slots
from news_crossword.text import split_sentences

class ExtensionTests(unittest.TestCase):
    def test_abbreviations_do_not_truncate_clues(self):
        text='A.R. Rahman met U.S. officials. No. 19 won at 2:45 p.m. on Thursday. Dr. Reed spoke.'
        self.assertEqual(split_sentences(text),['A.R. Rahman met U.S. officials.','No. 19 won at 2:45 p.m. on Thursday.','Dr. Reed spoke.'])
    def test_sentence_boundaries_follow_actual_terminal_punctuation(self):
        self.assertEqual(split_sentences('Prices rose 2.5%. "We won!" Teams celebrated.'),['Prices rose 2.5%.','"We won!"','Teams celebrated.'])
    def setUp(self):
        self.day={'articles':[{'title':'Falcons win final','body':'Falcons lifted a silver trophy.','topic':'sports'},
                              {'title':'Singer plans tour','body':'The unreleased album is AMBER.','topic':'entertainment'}]}
        self.puzzle={'puzzle_id':'test','news_date':'2026-12-01','grid':['FALCONS##']+['#########']*8,
                     'words':[{'id':'1A','answer':'FALCONS','clue':'____ win final','row':1,'col':1,'direction':'across','topic':'sports'}],'plays':[]}
    def test_public_event_has_no_solution(self):
        public=public_puzzle(self.puzzle)
        self.assertEqual(public['grid'][0],'_______##')
        self.assertNotIn('answer',public['words'][0]); self.assertNotIn('FALCONS',json.dumps(public))
        self.assertEqual(public['words'][0]['length'],7)
    def test_telemetry_does_not_change_gameplay(self):
        original=copy.deepcopy(self.puzzle); observed=copy.deepcopy(self.puzzle); events=[]
        play_all(original,self.day); play_all(observed,self.day,events.append)
        self.assertEqual(original,observed)
        attempts=[e for e in events if e['type']=='attempt']
        self.assertEqual(len(attempts),sum(len(p['attempts']) for p in observed['plays']))
        self.assertEqual(len([e for e in events if e['type']=='persona_completed']),3)
    def test_event_writer_assigns_monotonic_cursors(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'events.jsonl'; writer=EventWriter(path)
            writer({'type':'start'}); writer({'type':'end'})
            values=[json.loads(s) for s in path.read_text().splitlines()]
            self.assertEqual([v['sequence'] for v in values],[1,2])
    def test_second_player_is_answer_blind(self):
        view=allowed_news(self.day,'sports_fan'); slot=public_slots(self.puzzle)[0]
        guess=BM25Player(view).propose(slot,'_______')
        self.puzzle['words'][0]['answer']='ZZZZZZZ'
        self.assertEqual(guess,BM25Player(view).propose(public_slots(self.puzzle)[0],'_______'))
        self.assertEqual(guess[0],'FALCONS')
    def test_no_news_control_has_no_guesses(self):
        for factory in (BM25Player,):
            player=factory(({'headline':'','text':''},))
            self.assertEqual(player.propose(public_slots(self.puzzle)[0],'_______'),('',0.0))
    def test_optional_model_editor_rejects_leaks_and_invented_evidence(self):
        item=Candidate('FALCONS','____ win final','sports',{},'headline','Falcons win final',1.0)
        good={'clue':'Team celebrating victory in the final','evidence':'Falcons win final'}
        self.assertEqual(validate_edit(item,good).clue,good['clue'])
        with self.assertRaisesRegex(ValueError,'leaks'): validate_edit(item,dict(good,clue='Falcons won the final game'))
        with self.assertRaisesRegex(ValueError,'Evidence'): validate_edit(item,dict(good,evidence='Falcons won an invented title'))
        with self.assertRaisesRegex(ValueError,'standalone'): validate_edit(item,dict(good,clue='____ won the final game'))
    def test_optional_editor_does_not_accept_hosted_endpoints(self):
        with self.assertRaisesRegex(ValueError,'local loopback'): LocalClueEditor('test','https://unrelated.example')
    def test_creator_assessments_match_observed_scores(self):
        state=CreatorState(); metadata={'1A':{'feature':'sports|headline'}}
        play_all(self.puzzle,self.day)
        update=state.update('2026-12-01',self.puzzle,metadata)
        self.assertEqual(len(update['assessments']),3)
        self.assertTrue(all(a['status']=='too_hard' for a in update['assessments']))
    def test_reviewer_materials_do_not_contain_hindi_instructions(self):
        root=Path(__file__).resolve().parents[1]
        paths=list((root/'docs').glob('*.md'))+list((root/'demo').glob('*.html'))+list((root/'demo').glob('*.js'))+[root/'README.md']
        import re
        for path in paths:
            text=path.read_text(encoding='utf-8')
            with self.subTest(path=path.name):
                self.assertFalse(re.search(r'[\u0900-\u097f]',text))
        self.assertFalse(list((root/'docs').glob('*HINGLISH*')))
        self.assertIn('Try a puzzle',(root/'demo/index.html').read_text(encoding='utf-8'))

if __name__=='__main__': unittest.main()
