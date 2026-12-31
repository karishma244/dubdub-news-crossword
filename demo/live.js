'use strict';
// This is a human-facing event viewer, never an input to the engine player.
document.querySelector('#run .consolehead').insertAdjacentHTML('beforebegin',`
<article class="live-experiment"><div class="sectionhead"><div><p class="eyebrow">ACTUAL ENGINE EVENTS</p><h2 id="live-round">Ready for a fresh experiment</h2><p id="live-stage">The three boards share the same clues. Each persona receives a different news view.</p></div><span id="live-badge" class="tag">NOT STARTED</span></div><div id="live-players" class="live-players"></div><p class="fineprint">Events come from the actual engine and are paced for readability. These are fixed retrieval personas, not human or language-model players. Correct guesses reveal crossing letters only to that persona.</p></article>
<article class="reflection-card"><p class="eyebrow">AUTOMATIC CREATOR UPDATE</p><h2>What changes for the next puzzle?</h2><div id="live-reflection"><p>After each training round, the creator updates observed successes and misses. Unattempted clues remain separate.</p></div><details><summary>Inspect exact count changes</summary><pre id="live-counts">No update yet.</pre></details></article>`);
const live={cursor:0,queue:[],puzzle:null,phase:'',round:0,players:{},completedFinal:null};
function resetLive(){live.cursor=0;live.queue=[];live.puzzle=null;live.players={};live.completedFinal=null;$('#live-round').textContent='Starting a fresh experiment';$('#live-reflection').textContent='Waiting for the first training round.';$('#live-counts').textContent='No update yet.';renderLive();}
function liveCells(slot){return Array.from({length:slot.length},(_,i)=>[slot.row-1+(slot.direction==='down'?i:0),slot.col-1+(slot.direction==='across'?i:0)]);}
function renderLive(){
 $('#live-players').innerHTML=Object.keys(labels).map(persona=>{
  const state=live.players[persona]||{known:{},score:0,misses:0,status:'Waiting',last:null};
  const rows=live.puzzle?live.puzzle.grid:Array(9).fill('#########');
  const board=rows.map((row,r)=>[...row].map((ch,c)=>`<span class="mini-cell ${ch==='#'?'block':''}">${ch==='#'?'':h(state.known[`${r},${c}`]||'')}</span>`).join('')).join('');
  const last=state.last;
  return `<section class="persona-live"><div class="persona-head"><strong>${h(labels[persona])} fan</strong><span class="persona-score">${state.score}/8</span></div><p class="access">${h(state.access||'Full specialty stories · other headlines only')}</p><div class="mini-grid">${board}</div><div class="persona-status">${h(state.status)} · miss streak ${state.misses}/${limits[persona]}</div>${last?`<p class="latest-clue"><b>${h(last.word)}</b> ${h(last.clue)}</p><div class="latest-guess ${last.correct?'correct-guess':'missed-guess'}">${h(last.guess||'No answer')} · ${last.correct?'Correct':'Miss'}</div>`:'<p class="latest-clue">No attempt yet.</p>'}</section>`;
 }).join('');
}
function handleLiveEvent(event){
 if(event.type==='round_started'){
  live.phase=event.phase;live.round=event.round;
  live.puzzle=null;live.players={};renderLive();
  $('#live-round').textContent=`${event.phase==='training'?'Training round':'Evaluation puzzle'} ${event.round} · ${event.news_date}`;
  $('#live-badge').textContent=event.phase.toUpperCase();
  $('#live-stage').textContent=event.phase==='training'?'A new puzzle is generated, played, and used to update creator estimates.':'Creator estimates remain frozen. Final plays are never used for learning.';
 }
 if(event.type==='building')$('#live-stage').textContent=`Searching connected grids from ${event.candidate_count} source-grounded candidates.`;
 if(event.type==='puzzle_created'){
  live.puzzle=event.puzzle;live.players={};
  Object.keys(labels).forEach(p=>live.players[p]={known:{},score:0,misses:0,status:'Waiting',last:null});
  $('#live-stage').textContent=`${event.puzzle.puzzle_id}: three personas play the same valid 9×9 puzzle.`;renderLive();
 }
 if(event.type==='persona_started'){
  const state=live.players[event.persona];if(!state)return;
  state.status='Playing';state.access=`${event.full_stories} full specialty stories · ${event.headline_count} total headlines`;renderLive();
 }
 if(event.type==='attempt'){
  const state=live.players[event.persona];if(!state||!live.puzzle)return;
  state.last=event;state.score=event.words_solved;state.misses=event.miss_streak;
  const slot=live.puzzle.words.find(w=>w.id===event.word);
  if(event.correct&&slot)liveCells(slot).forEach(([r,c],i)=>state.known[`${r},${c}`]=event.guess[i]);
  renderLive();
 }
 if(event.type==='persona_completed'){
  const state=live.players[event.persona];if(!state)return;
  state.status=event.gave_up?'Gave up at miss limit':'Finished';state.score=event.words_solved;renderLive();
 }
 if(event.type==='creator_updated'){
  const assessments=event.update.assessments||[];
  $('#live-reflection').innerHTML=`<p><strong>Round ${event.round}: ${event.update.changes.length} estimate buckets updated.</strong> Only observed attempts change these counts.</p><div class="assessment-grid">${assessments.map(a=>`<section class="assessment ${a.status==='in_target'?'on-target':''}"><b>${h(labels[a.persona])}: ${a.words_solved}/8</b><span>${h(a.status.replaceAll('_',' '))}</span><p>${h(a.next_selection_goal)}</p><small>${a.unattempted_censored} unattempted clues remain censored.</small></section>`).join('')}</div>`;
  $('#live-counts').textContent=JSON.stringify(event.update.changes,null,2);
 }
 if(event.type==='puzzle_completed'&&live.phase==='frozen final')live.completedFinal=JSON.parse(JSON.stringify({puzzle:live.puzzle,players:live.players}));
 if(event.type==='run_completed'){
  if(live.completedFinal){live.puzzle=live.completedFinal.puzzle;live.players=live.completedFinal.players;renderLive();$('#live-round').textContent=`Completed frozen final · ${live.puzzle.news_date}`;}
  $('#live-badge').textContent='EXPERIMENT COMPLETE';
  $('#live-stage').textContent=`Final target hits: ${event.evaluation.trained_target_hits}/9. Mean target distance: ${event.evaluation.baseline_mean_distance.toFixed(3)} initial → ${event.evaluation.trained_mean_distance.toFixed(3)} trained. Outcomes are measured, not guaranteed.`;
 }
}
async function fetchLiveEvents(){const response=await fetch('/api/events?after='+live.cursor),data=await response.json();for(const event of data.events){live.cursor=Math.max(live.cursor,event.sequence);live.queue.push(event);}}
setInterval(()=>{if(live.queue.length)handleLiveEvent(live.queue.shift());},130);
renderLive();
