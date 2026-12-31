"""Five autonomous rounds, frozen held-out evaluation, and auditable artifacts."""
from __future__ import annotations
import copy
from datetime import date, timedelta, datetime, timezone
import hashlib
import json
from pathlib import Path
import time
from .creator import CreatorState,candidates,PERSONAS
from .grid import build,serialize
from .news import load_day
from .player import play_all,RetrievalPlayer
from .validation import validate
from .events import public_puzzle

def dump(path,data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); temp.replace(path)

def fingerprint(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def loss(scores):
    return sum(max(5-s,0,s-6) for s in scores.values())/len(scores)

def make_puzzle(day,state,puzzle_id,seed,on_event=None,clue_pack=None):
    started=time.perf_counter(); pool=candidates(day)
    if clue_pack is not None:
        from .optional_model import apply_clue_pack
        pool=apply_clue_pack(pool,day,clue_pack)
    if on_event: on_event({'type':'building','puzzle_id':puzzle_id,'news_date':day['date'],'candidate_count':len(pool)})
    puzzle,metadata=serialize(build(pool,state,seed=seed),puzzle_id,day['date'])
    if on_event: on_event({'type':'puzzle_created','puzzle':public_puzzle(puzzle)})
    traces=play_all(puzzle,day,on_event); validate(puzzle,day)
    scores={p['persona']:p['words_solved'] for p in puzzle['plays']}
    audit={'news_sha256':fingerprint(day),'creator_state_sha256':fingerprint(state.export()),
           'player_version':RetrievalPlayer.VERSION,'candidate_count':len(pool),'words':metadata,
           'traces':traces,'scores':scores,'target_distance':loss(scores),
           'seconds':round(time.perf_counter()-started,3),'seed':seed}
    if on_event: on_event({'type':'puzzle_completed','puzzle_id':puzzle_id,'scores':scores,'target_distance':loss(scores)})
    return puzzle,audit

def train(dates,cache,out,seed=42,on_event=None,clue_pack=None):
    if len(dates)!=5 or len(set(dates))!=5: raise ValueError('Training requires exactly five different dates')
    if dates!=sorted(dates): raise ValueError('Training dates must be chronological')
    state=CreatorState(); rows=[]; out=Path(out); out.mkdir(parents=True,exist_ok=True)
    for i,news_date in enumerate(dates,1):
        day=load_day(cache,news_date)
        before=copy.deepcopy(state.export())
        if on_event: on_event({'type':'round_started','phase':'training','round':i,'news_date':news_date})
        puzzle,audit=make_puzzle(day,state,f'train-{i}',seed,on_event,clue_pack)
        changes=state.update(news_date,puzzle,audit['words'])
        row={'round':i,'news_date':news_date,'words_solved':audit['scores'],'target_distance':audit['target_distance'],
             'creator_update':changes,'state_before_sha256':fingerprint(before),'state_after_sha256':fingerprint(state.export()),
             'selected_features':{w:info['feature'] for w,info in audit['words'].items()},
             'player_version':RetrievalPlayer.VERSION}
        rows.append(row)
        dump(out/'training'/f'round-{i}.json',puzzle); dump(out/'audit'/f'train-{i}.json',audit)
        dump(out/'checkpoints'/f'round-{i}.json',state.export()); dump(out/'creator_state.json',state.export())
        dump(out/'improvement_log.json',rows)
        if on_event: on_event({'type':'creator_updated','round':i,'scores':audit['scores'],'update':changes})
        print(f"round {i} {news_date}: {audit['scores']}; distance={audit['target_distance']:.3f}",flush=True)
    lines=['# Improvement log','','Generated from actual plays. Target: 5–6 / 8. Unattempted clues are censored, not labeled incorrect.','',
           '| Round | Date | Sports | Entertainment | Current affairs | Distance to target | Updated feature estimates |',
           '|---|---|---:|---:|---:|---:|---:|']
    for r in rows:
        s=r['words_solved']; lines.append(f"| {r['round']} | {r['news_date']} | {s['sports_fan']} | {s['entertainment_fan']} | {s['current_affairs_fan']} | {r['target_distance']:.3f} | {len(r['creator_update']['changes'])} |")
    lines+=['','Each update is a Beta success/miss count change; the next round selects a grid using the updated expected persona scores. See the JSON log for every exact change.']
    (out/'improvement_log.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return state

def final(dates,cache,out,state,seed=42,submission_date=None,on_event=None,clue_pack=None):
    if len(dates)!=3 or len(set(dates))!=3: raise ValueError('Final run requires three distinct dates')
    if set(dates)&set(state.training_dates): raise ValueError('Final dates overlap training: held-out leakage')
    if state.rounds!=5: raise ValueError('Final creator must have completed five rounds')
    if any(d<=max(state.training_dates) for d in dates): raise ValueError('Final dates must follow training dates')
    if submission_date:
        yesterday=(date.fromisoformat(submission_date)-timedelta(days=1)).isoformat()
        if yesterday not in dates: raise ValueError(f'Final dates must include {yesterday}, the day before submission')
        if any(d>=submission_date for d in dates): raise ValueError('Final news must precede submission date')
    out=Path(out); frozen=fingerprint(state.export()); comparisons=[]
    baseline=CreatorState()
    # Paired evaluation: identical held-out news, seed, player, search budget and validator.
    for i,news_date in enumerate(dates,1):
        day=load_day(cache,news_date)
        if on_event: on_event({'type':'round_started','phase':'frozen final','round':i,'news_date':news_date})
        puzzle,audit=make_puzzle(day,state,f'final-{i}',seed,on_event,clue_pack)
        if on_event: on_event({'type':'round_started','phase':'initial-creator control','round':i,'news_date':news_date})
        original,base_audit=make_puzzle(day,baseline,f'baseline-{i}',seed,on_event,clue_pack)
        dump(out/'final'/f'final-{i}.json',puzzle); dump(out/'audit'/f'final-{i}.json',audit)
        dump(out/'baseline'/f'baseline-{i}.json',original); dump(out/'audit'/f'baseline-{i}.json',base_audit)
        comparisons.append({'date':news_date,'baseline':base_audit['scores'],'trained':audit['scores'],
                            'baseline_distance':base_audit['target_distance'],'trained_distance':audit['target_distance']})
        print(f"final {i} {news_date}: {audit['scores']}; baseline={base_audit['scores']}",flush=True)
    if fingerprint(state.export())!=frozen: raise AssertionError('Creator changed during frozen evaluation')
    avg=lambda key:sum(r[key] for r in comparisons)/len(comparisons)
    report={'training_dates':state.training_dates,'final_dates':dates,'paired_comparison':comparisons,
            'baseline_mean_distance':avg('baseline_distance'),'trained_mean_distance':avg('trained_distance'),
            'improved_on_held_out':avg('trained_distance')<avg('baseline_distance'),
            'trained_target_hits':sum(5<=v<=6 for r in comparisons for v in r['trained'].values()),
            'total_persona_games':9,'creator_frozen_sha256':frozen,'seed':seed,
            'submission_date':submission_date,'previous_day_requirement_checked':submission_date is not None,
            'limitations':['Only three held-out days; no statistical significance claim.',
                            'Fixed lexical retrieval player is easier to exploit than a human or independent semantic model.',
                            'Extractive fill-in-the-blank clues prioritize groundedness over editorial elegance.',
                            'Digest sections are treated as separate stories; source diversity is limited.']}
    dump(out/'evaluation.json',report)
    (out/'one_page.md').write_text(one_page(report),encoding='utf-8')
    if on_event: on_event({'type':'run_completed','evaluation':report})
    return report

def one_page(r,robustness=None):
    rows='\n'.join(f"| {x['date']} | {' / '.join(str(x['baseline'][p]) for p in PERSONAS)} | {' / '.join(str(x['trained'][p]) for p in PERSONAS)} |" for x in r['paired_comparison'])
    verdict='improved' if r['improved_on_held_out'] else 'did not improve'
    extra=''
    if robustness:
        independent=[x for x in robustness['controls'] if x['control']=='independent_bm25']
        hits=sum(5<=v<=6 for x in independent for v in x['scores'].values())
        extra=f" Offline controls repeat three fixed search seeds on the same dates as a reproducibility check, use a second BM25-style retriever ({hits}/9 target hits), and remove all news (all-zero control: {robustness['negative_control_all_zero']}). Seed repeats are not independent games. Reused dates and lexical controls do not establish human realism."
    return f'''# News Crossword Engine — Karishma Jethwani

**Design.** A creator extracts 3–9 letter answers and sentence-completion clues from dated publisher articles. A bounded beam search places exactly eight unique answers on a connected 9×9 grid, with standard numbering and no accidental adjacent entries. Every word retains its source. A separate referee alone holds solutions.

**Player.** Three newly instantiated fixed retrieval agents receive all headlines and full text only for their specialty. Weighted context overlap proposes answers from allowed text; confirmed crossing letters constrain later guesses. Players attempt high-confidence slots first and stop after 3/4/6 consecutive misses. Public slots contain no answers, filled grid, creator evidence, or candidate pool.

**Learning.** Following each of five distinct training days, the creator updates Beta success/miss estimates per persona × topic × headline/detail. Unattempted words are censored. Sparse categories borrow observed headline/detail evidence. The next search scores layouts by expected distance from 5.5 solves for each persona, topic coverage, clue quality and crossings. Only gameplay changes these estimates; no prompts, player thresholds or code change between rounds.

**Choices and rejected options.** Python standard library makes runs inspectable, inexpensive and reproducible. Search enforces grid constraints. Small feedback counts favour an auditable statistical learner over unmeasured fine-tuning. Answer-aware scoring, player changes, tuning against final plays, fake dates and manual round edits were rejected. The default is an extractive baseline; optional local-model clue editing is separate and unmeasured. Abbreviation-aware segmentation preserves complete source contexts. Live boards display actual engine events and automatic feedback assessments.

**Evidence.** Initial and trained creator use the same held-out dates, seed, player and search budget. Scores below are sports / entertainment / current affairs.

| Held-out date | Initial creator | Trained creator |
|---|---|---|
{rows}

Mean distance outside the 5–6 band: **{r['baseline_mean_distance']:.3f} → {r['trained_mean_distance']:.3f}**. The creator **{verdict}** on these held-out days; **{r['trained_target_hits']}/9** trained persona games hit the target. This small comparison is descriptive, not proof of generalization. Exact count changes, guesses, source hashes and checkpoints are machine-written.{extra}

**What it learned and limitations.** It estimates which topic/exposure combinations are actually accessible to each fixed persona and changes the selected mix. A lexical player remembers exact context better than a human, lacks common knowledge and semantic inference, and cannot reason about paraphrases. Extractive clues can sound mechanical; one main digest publisher limits geographic diversity. An independent fixed semantic player and wider publisher set are the next evaluation, not an unmeasured claim. Final date compliance is {'checked against '+str(r['submission_date']) if r['previous_day_requirement_checked'] else 'NOT certified: supply the actual submission date to the final command'}.
'''
