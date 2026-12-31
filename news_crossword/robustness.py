"""Predeclared offline controls. Scores are reported, never used to tune the creator."""
import copy
import json
from pathlib import Path
from .creator import CreatorState,PERSONAS
from .independent_player import BM25Player
from .news import load_day
from .player import play_all
from .runner import dump,fingerprint,loss,make_puzzle
from .validation import validate

SEEDS=(11,42,99)

def evaluate(cache,out,events=None):
    out=Path(out); report=json.loads((out/'evaluation.json').read_text(encoding='utf-8'))
    config_path=out/'run_configuration.json'
    if config_path.exists() and json.loads(config_path.read_text(encoding='utf-8')).get('clue_pack_sha256'):
        raise ValueError('This offline robustness protocol supports the default extractive profile only; evaluate model-edited clues separately')
    state=CreatorState(json.loads((out/'creator_state.json').read_text(encoding='utf-8')))
    frozen=fingerprint(state.export()); rows=[]; controls=[]
    for news_date in report['final_dates']:
        day=load_day(cache,news_date)
        for seed in SEEDS:
            # No prompt, threshold or seed selection is changed in response to these results.
            trained,_=make_puzzle(day,state,'stress-trained',seed)
            initial,_=make_puzzle(day,CreatorState(),'stress-initial',seed)
            score=lambda p:{x['persona']:x['words_solved'] for x in p['plays']}
            rows.append({'date':news_date,'seed':seed,'initial':score(initial),'trained':score(trained),
                         'initial_distance':loss(score(initial)),'trained_distance':loss(score(trained))})
            print(f"robustness {news_date} seed {seed}: initial={score(initial)}, trained={score(trained)}",flush=True)
        shipped=json.loads((out/'final'/f"final-{report['final_dates'].index(news_date)+1}.json").read_text(encoding='utf-8'))
        for label,factory,mask in [('independent_bm25',BM25Player,None),('headlines_only',None,'body'),('no_news_negative_control',None,'all')]:
            puzzle=copy.deepcopy(shipped); puzzle['plays']=[]; view=copy.deepcopy(day)
            if mask:
                for a in view['articles']:
                    a['body']=''
                    if mask=='all': a['title']=''
            if factory: play_all(puzzle,view,player_factory=factory)
            else: play_all(puzzle,view)
            validate(puzzle)
            controls.append({'date':news_date,'control':label,'scores':score(puzzle),'target_distance':loss(score(puzzle))})
    if fingerprint(state.export())!=frozen: raise AssertionError('Robustness controls changed creator state')
    mean=lambda key:sum(r[key] for r in rows)/len(rows)
    result={'protocol':{'seeds':list(SEEDS),'dates':report['final_dates'],'creator_frozen':True,
                        'seed_check_purpose':'Deterministic search reproducibility; repeated outcomes are not independent games.',
                        'not_used_for_tuning':True,'fresh_unseen_benchmark':False},
            'multi_seed':rows,'controls':controls,
            'mean_initial_distance':mean('initial_distance'),'mean_trained_distance':mean('trained_distance'),
            'initial_target_hits':sum(5<=v<=6 for r in rows for v in r['initial'].values()),
            'trained_target_hits':sum(5<=v<=6 for r in rows for v in r['trained'].values()),
            'persona_games_per_creator':len(rows)*3,
            'negative_control_all_zero':all(v==0 for r in controls if r['control']=='no_news_negative_control' for v in r['scores'].values()),
            'limitations':['The BM25 control is another lexical retriever, not a semantic or human player.',
                           'Seeds reuse the same three dates and do not represent independent news samples.',
                           'These dates were used during development; this is a robustness audit, not a new untouched benchmark.',
                           'No claim of improved clue naturalness or human playability is inferred from retrieval scores.']}
    dump(out/'robustness_report.json',result)
    lines=['# Offline robustness audit','','Protocol fixed before execution: seeds 11, 42 and 99; the same three final dates; frozen creator and fixed player rules. These seed repeats check deterministic search reproducibility and are not independent games. This audit is not used to tune the creator.','',
           '| Date | Seed | Initial scores | Trained scores |','|---|---:|---|---|']
    for r in rows:
        fmt=lambda key:' / '.join(str(r[key][p]) for p in PERSONAS)
        lines.append(f"| {r['date']} | {r['seed']} | {fmt('initial')} | {fmt('trained')} |")
    lines+=['',f"Target hits: {result['initial_target_hits']}/{result['persona_games_per_creator']} initial; {result['trained_target_hits']}/{result['persona_games_per_creator']} trained.",
            f"Mean distance outside target: {result['mean_initial_distance']:.3f} initial; {result['mean_trained_distance']:.3f} trained.",'',
            '| Date | Control | Sports / entertainment / current affairs |','|---|---|---|']
    for r in controls: lines.append(f"| {r['date']} | {r['control']} | {' / '.join(str(r['scores'][p]) for p in PERSONAS)} |")
    lines+=['','The no-news negative control should solve zero words. The BM25 control tests a second retrieval implementation. It does not establish human realism.','',*['- '+s for s in result['limitations']]]
    (out/'robustness_report.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return result
