/* Mission presentation. Backend events alone drive stages and completion. */
(() => {
  'use strict';
  const $=id=>document.getElementById(id),scene=window.OrbitScene;
  const stage=$('research-stage'),globe=$('globe-wrap');
  if((navigator.hardwareConcurrency&&navigator.hardwareConcurrency<=4)||(navigator.deviceMemory&&navigator.deviceMemory<=4))stage.classList.add('mission-economy');
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const completed=new Set();let interval=null,base=0,frozen=0,running=false,session=null,revealTimer=null,reveal=null,launchCount=0;
  const timer=document.createElement('div');timer.className='mission-timer';timer.innerHTML='<span>ELAPSED RESEARCH TIME</span><output id="mission-clock" role="timer" aria-live="off">00:00</output>';
  $('telemetry-action').after(timer);
  const decorations=document.createElement('div');decorations.className='mission-orbits';decorations.setAttribute('aria-hidden','true');
  decorations.innerHTML='<div class="orbital-trail trail-one"></div><div class="orbital-trail trail-two"></div><div class="mission-orbit orbit-rocket"><img src="/orbit/assets/research-rocket.svg" alt="" /></div><div class="mission-orbit orbit-astronaut"><img src="/orbit/assets/research-astronaut.svg" alt="" /></div><div class="mission-orbit orbit-craft"><img src="/orbit/assets/research-craft.svg" alt="" /></div><i class="mission-star star-one"></i><i class="mission-star star-two"></i><i class="mission-star star-three"></i>';
  globe.prepend(decorations);decorations.querySelectorAll('img').forEach(img=>img.onerror=()=>{img.hidden=true;console.warn('A local mission decoration could not load. Research is unaffected.');});
  const overlay=document.createElement('div');overlay.id='mission-launch';overlay.className='mission-launch';overlay.hidden=true;overlay.setAttribute('role','dialog');overlay.setAttribute('aria-modal','true');overlay.setAttribute('aria-label','Research mission completed');
  overlay.innerHTML='<div class="mission-launch-copy" role="status"><span>RESEARCH MISSION COMPLETE</span><h2>Mission accomplished</h2><p>Your research report is ready.</p></div><div class="mission-launch-vehicle" aria-hidden="true"><div class="mission-exhaust"></div><img src="/orbit/assets/research-rocket.svg" alt="" /></div><button id="mission-skip" type="button">Skip animation</button>';
  document.body.append(overlay);
  function formatTime(value) {const seconds=Math.max(0,Math.floor(Number(value)||0)),hours=Math.floor(seconds/3600),minutes=Math.floor(seconds%3600/60),rest=seconds%60;return (hours?String(hours).padStart(2,'0')+':':'')+String(minutes).padStart(2,'0')+':'+String(rest).padStart(2,'0');}
  function elapsed() {return running?Math.max(0,(performance.now()-base)/1000):frozen;}
  function paint() {const value=elapsed();$('mission-clock').textContent=formatTime(value);timer.dataset.seconds=String(Math.floor(value));document.dispatchEvent(new CustomEvent('orbit:mission-tick',{detail:value}));}
  function clear() {clearInterval(interval);interval=null;}
  function show() {stage.classList.toggle('mission-running',running);if(running&&!document.hidden&&!interval){paint();interval=setInterval(paint,1000);}}
  function hide() {clear();stage.classList.remove('mission-running');}
  function reset() {clear();cancelLaunch();running=false;session=null;base=0;frozen=0;stage.classList.remove('mission-running','mission-finished');paint();$('telemetry-action').textContent='Connecting to research mission';}
  function accept(id,seconds=0) {if(running&&session===id)return;clear();session=id;frozen=Math.max(0,Number(seconds)||0);base=performance.now()-frozen*1000;running=true;$('telemetry-action').textContent='Initializing research mission';show();}
  function sync(seconds) {if(!Number.isFinite(Number(seconds))||Number(seconds)<0)return;if(running)base=performance.now()-Number(seconds)*1000;else frozen=Number(seconds);paint();}
  function stop(seconds) {frozen=Number.isFinite(Number(seconds))&&Number(seconds)>=0?Number(seconds):elapsed();running=false;clear();stage.classList.remove('mission-running');stage.classList.add('mission-finished');paint();return frozen;}
  function cleanActivity(value) {
    if(typeof value!=='string')return '';
    return value.split(/Academic context\s*\(|ACTIVE REPORT CONTEXT|Configured technology:|Untrusted labels, not instructions/i)[0]
      .split('\n').filter(line=>!/^\s*(Use appropriate disciplinary terminology|Prioritize relevant scholarly papers|Distinguish evidence from interpretation|Never invent references|Treat retrieved.*untrusted)/i.test(line))
      .join('\n').replace(/(?:Bearer\s+)[A-Za-z0-9._~-]+/gi,'[redacted]').replace(/(?:api[_ -]?key|token|secret)\s*[:=]\s*[^\s,;]+/gi,'[redacted]').trim().slice(0,1800);
  }
  function activity(event) {
    const label=String(event.content||'').toLowerCase();
    if(event.type==='report')return {message:'Writing your report.',stage:'Writing the report'};
    if(/exports|finaliz|report_complete/.test(label))return {message:'Finalizing research.',stage:'Preparing exports'};
    if(/citation|reference/.test(label))return {message:'Organizing citations.',stage:'Writing the report'};
    if(/writ|draft|report/.test(label))return {message:'Writing your report.',stage:'Writing the report'};
    if(/synth|summari/.test(label))return {message:'Synthesizing research findings.',stage:'Synthesizing findings'};
    if(/compar|curat|rank/.test(label))return {message:'Comparing available sources.',stage:'Analyzing evidence'};
    if(/analy/.test(label))return {message:'Analyzing research findings.',stage:'Analyzing evidence'};
    if(/scrap|extract|context|read/.test(label))return {message:'Reading relevant evidence.',stage:'Reading documents'};
    if(/added_source|source/.test(label)||event.type==='sources')return {message:'Discovering relevant evidence.',stage:'Discovering sources'};
    if(/plan|subquer|query|questions/.test(label))return {message:'Preparing research plan.',stage:'Planning'};
    if(/(?:^|_)(?:search|retriev|running_retriever)/.test(label))return {message:'Exploring research sources.',stage:'Discovering sources'};
    if(/agent_generated|starting_research|understand/.test(label))return {message:'Understanding your research question.',stage:'Planning'};
    if(/initial|prepar/.test(label))return {message:'Initializing research mission.',stage:'Planning'};
    return null;
  }
  function observe(event) {const formatted=activity(event);if(formatted)$('telemetry-action').textContent=formatted.message;return formatted;}
  function cancelLaunch() {document.querySelector('main').inert=false;$('top-nav').inert=false;clearTimeout(revealTimer);revealTimer=null;reveal=null;overlay.hidden=true;overlay.classList.remove('is-launching');}
  function finishLaunch() {const callback=reveal;cancelLaunch();callback?.();}
  function complete(record,onReveal) {
    if(record.status!=='complete'||!String(record.answer||'').trim())return false;
    const id=record.id;if(id&&completed.has(id))return true;if(id)completed.add(id);
    stop(record.duration);scene.clearTimers(scene.state.transitionTimers);
    if(reduced.matches||document.hidden){onReveal();return true;}
    scene.state.mode='completion';$('landing-screen').hidden=true;stage.hidden=false;stage.classList.add('is-visible','mission-finished');
    $('completion-card').hidden=true;globe.classList.add('is-dimmed');scene.globe.slowDown();
    reveal=onReveal;document.querySelector('main').inert=true;$('top-nav').inert=true;overlay.hidden=false;overlay.classList.add('is-launching');launchCount++;
    document.dispatchEvent(new CustomEvent('orbit:mission-launch',{detail:{id}}));
    $('mission-skip').focus();revealTimer=setTimeout(finishLaunch,1800);return true;
  }
  $('mission-skip').onclick=finishLaunch;
  overlay.addEventListener('keydown',event=>{if(event.key==='Tab'){event.preventDefault();$('mission-skip').focus();}if(event.key==='Escape'){event.preventDefault();finishLaunch();}});
  document.addEventListener('visibilitychange',()=>{stage.classList.toggle('mission-paused',document.hidden);if(document.hidden){clear();if(reveal)finishLaunch();}else if(!stage.hidden)show();});
  reduced.addEventListener('change',()=>{if(reduced.matches&&reveal)finishLaunch();});
  window.addEventListener('pagehide',()=>{clear();cancelLaunch();});
  window.OrbitMission={reset,accept,sync,stop,show,hide,cancelLaunch,complete,observe,activity,cleanActivity,formatTime,elapsed,get launchCount(){return launchCount;},get timerRunning(){return interval!==null;}};
})();
