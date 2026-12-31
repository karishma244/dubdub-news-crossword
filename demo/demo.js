'use strict';
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const h=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const labels={sports_fan:'Sports',entertainment_fan:'Entertainment',current_affairs_fan:'Current affairs'};
const specialty={sports_fan:'sports',entertainment_fan:'entertainment',current_affairs_fan:'politics, business and technology'};
const limits={sports_fan:3,entertainment_fan:4,current_affairs_fan:6};
let data,puzzle,selected,replayStep=0,polling;
function coords(word){return Array.from({length:word.answer.length},(_,i)=>[word.row-1+(word.direction==='down'?i:0),word.col-1+(word.direction==='across'?i:0)]);}
function inputAt(r,c){return document.querySelector(`input[data-r="${r}"][data-c="${c}"]`);}
function pick(word,focus=true){selected=word;$$('.cell').forEach(e=>e.classList.remove('selected'));coords(word).forEach(([r,c])=>inputAt(r,c).parentElement.classList.add('selected'));$$('.clue').forEach(e=>e.classList.toggle('chosen',e.dataset.id===word.id));if(focus){const positions=coords(word);const [r,c]=positions.find(([r,c])=>!inputAt(r,c).value)||positions[0];inputAt(r,c).focus();}}
function board(){
 puzzle=data.puzzles[Number($('#day').value)];selected=null;$('#puzzleid').textContent=`${puzzle.puzzle_id.toUpperCase()} · ${puzzle.news_date}`;
 const starts={};puzzle.words.forEach(w=>starts[`${w.row-1},${w.col-1}`]=w.id.replace(/[AD]/g,''));
 $('#grid').innerHTML=puzzle.grid.map((row,r)=>[...row].map((ch,c)=>ch==='#'?'<div class="cell block"></div>':`<div class="cell"><small>${h(starts[`${r},${c}`]||'')}</small><input maxlength="1" data-r="${r}" data-c="${c}" aria-label="Row ${r+1}, column ${c+1}" autocomplete="off" spellcheck="false"></div>`).join('')).join('');
 $('#clues').innerHTML=puzzle.words.map(w=>`<div class="clue" role="button" tabindex="0" data-id="${h(w.id)}"><b>${h(w.id)}</b><div><p>${h(w.clue)}</p><span>${h(w.topic.replace('_',' '))} · ${w.answer.length} letters · ${h(w.direction)}</span></div></div>`).join('');
 $$('.clue').forEach(e=>{const choose=()=>pick(puzzle.words.find(w=>w.id===e.dataset.id));e.onclick=choose;e.onkeydown=event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();choose();}};});
 $$('#grid input').forEach(input=>{input.onfocus=()=>{const r=Number(input.dataset.r),c=Number(input.dataset.c);if(!selected||!coords(selected).some(p=>p[0]===r&&p[1]===c))pick(puzzle.words.find(w=>coords(w).some(p=>p[0]===r&&p[1]===c)),false);};input.oninput=()=>{input.value=input.value.toUpperCase().replace(/[^A-Z]/g,'').slice(-1);input.parentElement.classList.remove('correct','incorrect');if(input.value&&selected){const cells=coords(selected),i=cells.findIndex(p=>p[0]===Number(input.dataset.r)&&p[1]===Number(input.dataset.c));if(i+1<cells.length)inputAt(...cells[i+1]).focus();}};});
 $('#feedback').textContent='Select a clue, then type its answer into the highlighted cells.';replayStep=0;replay();
}
function replay(){
 const persona=$('#persona').value,play=puzzle.plays.find(p=>p.persona===persona),attempts=play.attempts.slice(0,replayStep);
 $('#personanote').textContent=`The ${labels[persona].toLowerCase()} fan reads full ${specialty[persona]} stories and only headlines for other topics. It gives up after ${limits[persona]} consecutive misses and starts fresh for every puzzle.`;
 let solved=0;$('#attempts').innerHTML=attempts.map((a,i)=>{const w=puzzle.words.find(w=>w.id===a.word),correct=a.guess===w.answer;if(correct)solved++;return `<div class="attempt ${correct?'':'wrong'}"><span>Attempt ${i+1} · ${h(a.word)}</span><b>${h(a.guess||'(blank)')}</b><span class="verdict">${correct?'Correct':'Miss'}</span></div>`;}).join('');
 $('#score').textContent=`${solved}/8 solved · ${attempts.length}/${play.attempts.length} attempts shown${replayStep>=play.attempts.length?(play.gave_up?' · Gave up':' · Finished'):''}`;$('#next').disabled=replayStep>=play.attempts.length;
}
function learn(){
 $('#training').innerHTML='<table><thead><tr><th>Round / news day</th><th>Sports</th><th>Entertainment</th><th>Current affairs</th><th>Updated buckets</th></tr></thead><tbody>'+data.training.map(r=>`<tr><td>${r.round} · ${h(r.news_date)}</td>${Object.keys(labels).map(p=>`<td class="${r.words_solved[p]>=5&&r.words_solved[p]<=6?'good':'bad'}">${r.words_solved[p]}/8</td>`).join('')}<td>${r.creator_update.changes.length}</td></tr>`).join('')+'</tbody></table>';
 const format=s=>Object.keys(labels).map(p=>s[p]).join(' / ');
 $('#comparison').innerHTML='<table><thead><tr><th>Unseen news day</th><th>Initial creator</th><th>Trained creator</th></tr></thead><tbody>'+data.evaluation.paired_comparison.map(r=>`<tr><td>${h(r.date)}</td><td>${format(r.baseline)}</td><td class="good">${format(r.trained)}</td></tr>`).join('')+'</tbody></table>';
 $('#metrics').textContent=`Order: sports / entertainment / current affairs. Target-band distance: ${data.evaluation.baseline_mean_distance.toFixed(3)} → ${data.evaluation.trained_mean_distance.toFixed(3)}. Trained target hits: ${data.evaluation.trained_target_hits}/9.`;
}
async function status(){const r=await fetch('/api/status'),j=await r.json();$('#console').textContent=j.log||'Ready';$('#jobstatus').textContent=j.running?'Running…':j.exit_code===null?'Ready':j.exit_code===0?'PASS · completed':'Stopped · see error below';$('#runtests').disabled=$('#runengine').disabled=j.running;$('#console').scrollTop=$('#console').scrollHeight;if(j.kind==='run'&&typeof fetchLiveEvents==='function')await fetchLiveEvents();if(!j.running){clearInterval(polling);polling=null;}}
async function job(kind){try{const r=await fetch('/api/'+kind,{method:'POST',headers:{'X-Demo-Token':$('meta[name="demo-token"]').content}}),j=await r.json();if(!r.ok){$('#console').textContent=j.error||'A job is already running.';return;}if(kind==='run'&&typeof resetLive==='function')resetLive();await status();if(!polling)polling=setInterval(()=>status().catch(console.error),1000);}catch(e){$('#console').textContent=String(e);}}
$$('.tab').forEach(b=>b.onclick=()=>{$$('.tab').forEach(x=>x.classList.toggle('active',x===b));$$('.panel').forEach(p=>p.hidden=p.id!==b.dataset.panel);});
$('#day').onchange=board;$('#persona').onchange=()=>{replayStep=0;replay();};$('#next').onclick=()=>{replayStep++;replay();};$('#all').onclick=()=>{replayStep=99;replay();};$('#replayreset').onclick=()=>{replayStep=0;replay();};
$('#reset').onclick=board;$('#reveal').onclick=()=>{puzzle.grid.forEach((row,r)=>[...row].forEach((ch,c)=>{if(ch!=='#')inputAt(r,c).value=ch;}));$('#feedback').textContent='The solution is revealed. Select Reset to try the puzzle again.';};
$('#check').onclick=()=>{let solved=0;puzzle.words.forEach(w=>{if(coords(w).map(([r,c])=>inputAt(r,c).value).join('')===w.answer)solved++;});puzzle.grid.forEach((row,r)=>[...row].forEach((ch,c)=>{if(ch!=='#'){const input=inputAt(r,c);input.parentElement.classList.toggle('correct',input.value===ch);input.parentElement.classList.toggle('incorrect',!!input.value&&input.value!==ch);}}));$('#feedback').textContent=`You solved ${solved}/8 words. Green letters are correct; peach letters are incorrect. Empty cells are unanswered.`;};
$('#runtests').onclick=()=>job('test');$('#runengine').onclick=()=>job('run');
fetch('/api/data').then(r=>r.json()).then(j=>{data=j;$('#day').innerHTML=data.puzzles.map((p,i)=>`<option value="${i}" ${i===2?'selected':''}>${h(p.news_date)}</option>`).join('');board();learn();}).catch(e=>{$('#feedback').textContent='Could not load demo: '+e;});
