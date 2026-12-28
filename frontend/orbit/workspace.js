/* Transport/workspace adapter. Cinematic rendering remains in the original app.js. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const scene = window.OrbitScene, state = scene.state;
  const mission=window.OrbitMission || {
    reset(){},accept(){},sync(){},show(){},hide(){},cancelLaunch(){},observe(){return null;},
    stop(value){return Math.max(0,Number(value)||0);},
    cleanActivity(value){return typeof value==='string'?value.split(/Academic context\s*\(|ACTIVE REPORT CONTEXT|Configured technology:/i)[0]:'';},
    formatTime(value){const seconds=Math.max(0,Math.floor(Number(value)||0));return String(Math.floor(seconds/60)).padStart(2,'0')+':'+String(seconds%60).padStart(2,'0');},
    complete(result,reveal){if(result.status==='complete'&&result.answer){reveal();return true;}return false;}
  };
  state.lifecycle='idle';
  const converter = new showdown.Converter({tables:true, strikethrough:true, tasklists:true, ghCodeBlocks:true, simplifiedAutoLink:true, parseImgDimensions:true, ghCompatibleHeaderId:true});
  let socket, watchdog, lastMessage = 0, record = null, config = null, sources = [], renderTimer;
  const lensState = {query:'', filter:'all'};
  let preferences;
  try { preferences = JSON.parse(localStorage.getItem('nexus-gptr-preferences') || '{}'); } catch { preferences = {}; }
  if(!preferences || typeof preferences!=='object' || Array.isArray(preferences)) preferences={};
  preferences = {mode:'quick', report_source:'web', tone:'Objective', domains:[], source_preference:'any', mcp_names:[], mcp_enabled:false, mcp_strategy:'fast', light:false, theme:'dark', ...preferences};
  if(!Array.isArray(preferences.domains)) preferences.domains=[];
  if(!Array.isArray(preferences.mcp_names)) preferences.mcp_names=[];
  if(!['quick','deep','professional','multi_agent'].includes(preferences.mode)) preferences.mode='quick';
  if(!['web','local','hybrid'].includes(preferences.report_source)) preferences.report_source='web';
  if(!['any','academic','government','specific'].includes(preferences.source_preference)) preferences.source_preference='any';
  if(!['dark','light','system'].includes(preferences.theme)) preferences.theme=preferences.light?'light':'dark';
  if(preferences.theme==='dark' && preferences.light) preferences.theme='light';
  const savePreferences = () => {window.dispatchEvent(new CustomEvent('orbit:save-preferences',{detail:{...preferences}})); try { localStorage.setItem('nexus-gptr-preferences', JSON.stringify(preferences)); } catch (error) { console.warn('Could not save TZ Orbit preferences.', error); } };
  const text = (tag, value, className='') => Object.assign(document.createElement(tag), {textContent:String(value ?? ''), className});
  const notificationKeys=new Set();
  if(!window.OrbitMission)console.warn('Mission presentation unavailable. Research will use an immediate report transition.');
  function notify(kind,message,{key=message,actionLabel,action}={}) {
    if(notificationKeys.has(key)) return;
    notificationKeys.add(key);
    const item=text('article','',`nexus-toast ${kind}`);item.setAttribute('role',kind==='error'?'alert':'status');
    item.append(text('p',message,'toast-message'));
    if(action && actionLabel) {const button=text('button',actionLabel,'toast-action');button.onclick=()=>{dismiss();action();};item.append(button);}
    const close=text('button','×','toast-close');close.type='button';close.setAttribute('aria-label','Dismiss notification');item.append(close);
    const host=$('nexus-notifications');
    host.append(item);
    const dismiss=()=>{if(!item.isConnected)return;item.classList.add('is-leaving');window.setTimeout(()=>item.remove(),180);notificationKeys.delete(key);};
    close.onclick=dismiss;
    window.setTimeout(dismiss,kind==='error'?9000:5500);
    return dismiss;
  }
  const safeURL = value => { try { const u = new URL(value); return /^https?:$/.test(u.protocol) && !u.username && !u.password ? u.href : ''; } catch { return ''; } };
  const words = value => (typeof value==='string'?value:'').trim().split(/\s+/).filter(Boolean).length;
  async function api(path, options={}) {
    const response = await fetch(path, {...options, signal: options.signal || AbortSignal.timeout(150000)});
    if (!response.ok) {
      let detail = `Request failed (${response.status}).`;
      let payload={};
      try { payload=await response.json();if(typeof payload.detail==='string')detail=payload.detail; } catch {}
      const error=new Error(detail);error.status=response.status;error.code=payload.error?.code;error.retryable=payload.error?.retryable===true;
      throw error;
    }
    return response.json();
  }
  function markdown(container, value) {
    container.innerHTML = DOMPurify.sanitize(converter.makeHtml(value || ''), {USE_PROFILES:{html:true}, FORBID_TAGS:['style','form','input','button','iframe'], FORBID_ATTR:['style']});
    container.querySelectorAll('a').forEach(a => {
      const href = a.getAttribute('href') || '';
      if (href.startsWith('#')) return;
      const url = safeURL(href);
      if (!url) a.removeAttribute('href');
      else { a.href = url; a.target = '_blank'; a.rel = 'noopener noreferrer'; }
    });
    container.querySelectorAll('img').forEach(img => {
      if (!safeURL(img.getAttribute('src'))) img.remove();
      else { img.loading = 'lazy'; img.referrerPolicy = 'no-referrer'; }
    });
  }
  const modeDescription = {quick:'Fast answers and focused research.', deep:'Detailed analysis with recursive research questions.', professional:'A detailed report researched and written by section.', multi_agent:'A planner, researcher, reviewer and writer workflow.'};
  const modeLabels = {quick:'quick summary', deep:'deep research report', professional:'professional report', multi_agent:'multi-agent report'};
  const sourceLabels = {web:'the web', local:'my documents', hybrid:'the web and my documents'};
  const preferenceLabels = {any:'any website', academic:'academic sources', government:'government sources', specific:'specific domains'};
  const academicDomains = ['arxiv.org','pubmed.ncbi.nlm.nih.gov','scholar.google.com','jstor.org','nature.com','science.org','springer.com','sciencedirect.com','wiley.com'];
  const governmentDomains = ['usa.gov','nih.gov','cdc.gov','nasa.gov','noaa.gov','census.gov','congress.gov','whitehouse.gov','europa.eu'];
  const briefMenus = {
    mode: Object.entries(modeLabels).map(([value,label])=>({value,label,detail:modeDescription[value]})),
    source: [['web','the web'],['local','my documents'],['hybrid','the web and my documents']].map(([value,label])=>({value,label})),
    tone: [],
    preference: Object.entries(preferenceLabels).map(([value,label])=>({value,label}))
  };
  const preferredTones = ['Objective','Formal','Analytical','Informative','Critical','Comparative','Explanatory'];
  const saveTheme = () => {
    const theme=preferences.theme || (preferences.light?'light':'dark');
    const resolved=theme==='system'?(matchMedia('(prefers-color-scheme: light)').matches?'light':'dark'):theme;
    document.documentElement.dataset.theme=resolved;
    document.querySelector('.brand-icon img').src=`/orbit/tz-orbit-icon${resolved==='light'?'-light':''}.svg`;
  };
  function selectedLabel(key) {
    if(key==='mode') return modeLabels[preferences.mode] || modeLabels.quick;
    if(key==='source') return sourceLabels[preferences.report_source] || sourceLabels.web;
    if(key==='tone') return String(preferences.tone || 'Objective').toLowerCase();
    return preferenceLabels[preferences.source_preference] || preferenceLabels.any;
  }
  function updateBrief() {
    document.querySelectorAll('[data-brief]').forEach(button=>button.textContent=selectedLabel(button.dataset.brief));
    $('domain-control').hidden=preferences.source_preference!=='specific';
    $('domain-input').value=(preferences.domains || []).join(', ');
    $('mode-description').textContent=modeDescription[preferences.mode] || modeDescription.quick;
  }
  let menuCloseTimers=new WeakMap();
  function closeBriefMenus(except=null,immediate=false) {
    document.querySelectorAll('.brief-menu').forEach(menu=>{
      if(menu===except || menu.hidden)return;
      const trigger=menu.closest('.brief-control').querySelector('.brief-trigger');
      trigger.setAttribute('aria-expanded','false');menu.classList.remove('is-open');menu.classList.add('is-closing');
      clearTimeout(menuCloseTimers.get(menu));
      const hide=()=>{menu.hidden=true;menu.classList.remove('is-closing');};
      if(immediate)hide();else menuCloseTimers.set(menu,setTimeout(hide,180));
    });
  }
  function positionBriefMenu(trigger,menu) {
    const rect=trigger.getBoundingClientRect();
    const width=Math.min(menu.dataset.width==='wide'?340:270,window.innerWidth-24);
    const below=window.innerHeight-rect.bottom-12, above=rect.top-12;
    const idealHeight=Math.min(380,Math.floor(window.innerHeight*.58));
    const opensUp=below<Math.min(210,idealHeight) && above>below;
    const maxHeight=Math.min(idealHeight,Math.max(40,(opensUp?above:below)-9));
    menu.style.width=`${width}px`;menu.style.maxHeight=`${maxHeight}px`;
    menu.dataset.placement=opensUp?'top':'bottom';
    const idealLeft=rect.left+rect.width/2-width/2;
    menu.style.left=`${Math.max(12,Math.min(window.innerWidth-width-12,idealLeft))}px`;
    menu.style.top=opensUp?`${Math.max(12,rect.top-menu.offsetHeight-9)}px`:`${rect.bottom+9}px`;
  }
  function chooseBrief(key,value) {
    const incompatible=preferences.mode==='multi_agent' && (
      (key==='source' && value!=='web') ||
      (key==='preference' && value!=='any')
    );
    if(incompatible) {
      $('form-error').textContent='Multi-agent research currently supports web sources without domain filters. Choose those settings before starting, or use another report type.';
      closeBriefMenus();return;
    }
    $('form-error').textContent='';
    if(key==='mode') {
      preferences.mode=value;
      if(value==='multi_agent') {
        preferences.report_source='web';
        preferences.source_preference='any';
      }
      scene.setMode(value);
    }
    if(key==='source') preferences.report_source=value;
    if(key==='tone') preferences.tone=value;
    if(key==='preference') preferences.source_preference=value;
    savePreferences(); updateBrief();
    const trigger=document.querySelector(`[data-brief="${key}"]`);
    trigger?.classList.add('brief-value-changed');
    setTimeout(()=>trigger?.classList.remove('brief-value-changed'),240);
    closeBriefMenus(null,false);trigger?.focus();
  }
  document.querySelectorAll('[data-brief]').forEach(trigger=>{
    const key=trigger.dataset.brief, menu=trigger.parentElement.querySelector('.brief-menu');
    const entries=key==='tone' ? [] : briefMenus[key];
    const populate=()=>{
      const options=key==='tone' ? briefMenus.tone : entries;
      menu.replaceChildren(...options.map(option=>{
        const index=options.indexOf(option);
        const selectedValue=key==='mode'?preferences.mode:key==='source'?preferences.report_source:key==='tone'?preferences.tone:preferences.source_preference;
        const button=text('button','','brief-option');button.type='button';button.setAttribute('role','option');button.setAttribute('aria-selected',String(selectedValue===option.value));button.style.setProperty('--option-index',index);
        if(preferences.mode==='multi_agent' && ((key==='source' && option.value!=='web') ||
          (key==='preference' && option.value!=='any'))) {
          button.disabled=true;
          button.title='Multi-Agent reports currently use unfiltered web research.';
        }
        const icon=key==='mode'?'◈':key==='source'?'⊕':key==='tone'?'Aa':'⌕';
        button.append(text('span',icon,'brief-option-icon'),text('span',option.label,'brief-option-label'));
        if(option.detail) button.append(text('small',option.detail,'brief-option-detail'));
        button.append(text('span','✓','brief-option-check'));
        button.onclick=()=>chooseBrief(key,option.value);return button;
      }));
    };
    trigger.onclick=()=>{
      document.dispatchEvent(new CustomEvent('orbit:popover-open',{detail:'brief'}));
      if(!menu.hidden && menu.classList.contains('is-open')){closeBriefMenus();return;}
      closeBriefMenus(menu);
      clearTimeout(menuCloseTimers.get(menu));menu.hidden=true;menu.classList.remove('is-closing');
      if(key==='tone') {
        const supported=config?.tones || preferredTones;
        briefMenus.tone=[...preferredTones.filter(t=>supported.includes(t)),...supported.filter(t=>!preferredTones.includes(t))]
          .map(t=>({value:t,label:t}));
      }
      populate();menu.dataset.width=key==='mode'?'wide':'compact';menu.hidden=false;positionBriefMenu(trigger,menu);void menu.offsetWidth;
      menu.classList.add('is-open');trigger.setAttribute('aria-expanded','true');
      (menu.querySelector('[role=option][aria-selected="true"]') || menu.querySelector('[role=option]'))?.focus();
    };
    trigger.onkeydown=event=>{if(['ArrowDown','Enter',' '].includes(event.key)){event.preventDefault();trigger.click();}};
    menu.onkeydown=event=>{
      const options=[...menu.querySelectorAll('[role=option]:not(:disabled)')], index=options.indexOf(document.activeElement);
      if(!options.length) return;
      if(event.key==='Escape'){event.preventDefault();closeBriefMenus();trigger.focus();}
      else if(event.key==='ArrowDown'||event.key==='ArrowUp'){event.preventDefault();options[(index+(event.key==='ArrowDown'?1:options.length-1))%options.length]?.focus();}
      else if(event.key==='Home'||event.key==='End'){event.preventDefault();options[event.key==='Home'?0:options.length-1]?.focus();}
    };
  });
  document.addEventListener('click',event=>{if(!event.target.closest('.brief-control'))closeBriefMenus();if(!event.target.closest('#assistant-overflow'))$('assistant-overflow').open=false;});
  document.addEventListener('orbit:popover-open',event=>{if(event.detail==='academic')closeBriefMenus(null,true);});
  document.addEventListener('keydown',event=>{if(event.key==='Escape')closeBriefMenus(null,true);});
  window.addEventListener('resize',()=>document.querySelectorAll('.brief-menu.is-open').forEach(menu=>positionBriefMenu(menu.closest('.brief-control').querySelector('.brief-trigger'),menu)));
  window.addEventListener('scroll',()=>document.querySelectorAll('.brief-menu.is-open').forEach(menu=>positionBriefMenu(menu.closest('.brief-control').querySelector('.brief-trigger'),menu)),true);
  $('domain-input').addEventListener('change',()=>{
    preferences.domains=$('domain-input').value.split(',').map(value=>value.trim().toLowerCase()).filter(Boolean);
    savePreferences();
  });
  window.addEventListener('orbit:preferences',event=>{preferences={...preferences,...event.detail};saveTheme();updateBrief();try{localStorage.setItem('nexus-gptr-preferences',JSON.stringify(preferences));}catch{}});
  scene.setMode(preferences.mode); saveTheme(); updateBrief();
  function setBusy(value) { state.isSubmitting = value; $('research-submit').disabled = value; $('cancel-research').disabled = !value; }
  function stopTimers() { clearInterval(watchdog); }
  function closeSocket() { if(socket) { const old=socket; socket=null; old.onclose=null;old.onmessage=null;old.onerror=null;old.onopen=null; old.close(); } stopTimers(); }
  function errorResult(message,details={}) {
    if(details.code==='provider_rate_limited'||/quota|rate limit|429/i.test(message))message='The research provider has temporarily reached its usage limit. Saved work remains available; retry after the limit recovers.';
    else if(details.code==='research_timeout')message='The research provider took too long to respond. Available findings have been saved; you can retry.';
    else if(/Traceback|api[_ -]?key|Bearer\s|Academic context/i.test(message))message='The research provider could not finish. Available work is saved; check configuration and retry when ready.';
    if (!record) record = {question:state.currentTopic, answer:'', sources:{}, events:[], status:'failed', mode:scene.selectedMode()};
    record.status = record.answer ? 'partial' : 'failed'; record.error = message;
    record.error_code=details.code || 'connection_error';record.retryable=details.retryable!==false;
    record.partial_preserved=!!record.answer;record.stage=record.status;
    state.lifecycle=record.status;
    finish(record); closeSocket();
  }
  function completionResult(r) {
    return {...r, topic:r.question, report:r.answer, logs:r.events || [], sources:Object.keys(r.sources || {}), success:!!r.answer,
      complete:r.status === 'complete', word_count:words(r.answer), export_status:Object.fromEntries(Object.keys(r.exports || {}).map(k=>[k,'ready']))};
  }
  const terminalSessions=new Set();
  function finish(r) {
    if(!r||typeof r!=='object'){errorResult('Research ended without a readable result. Check Archive and retry.');return;}
    if(r.id && terminalSessions.has(r.id))return;
    if(r.id)terminalSessions.add(r.id);
    if(r.status==='complete' && !String(r.answer||'').trim()){r={...r,status:'failed',error:'Research ended without a report. Try a more specific question.'};}
    r.duration=mission.stop(r.duration);
    record=r; state.sessionId=r.id; state.result=completionResult(r); setBusy(false); stopTimers();
    state.lifecycle=r.stage || ({complete:'completed',partial:'partial',cancelled:'cancelled',failed:'failed'}[r.status] || 'completed');
    if(r.error) {
      const kind=r.status==='failed'?'error':r.status==='partial'?'warning':'info';
      const retryable=r.retryable!==false;
      notify(kind,r.error,{key:`research:${r.id || r.error_code || 'request'}:${r.error_code || r.status}`,
        ...(retryable?{actionLabel:'Retry',action:()=>startResearch(r.question || state.currentTopic)}:{})});
    }
    $('live-detail').hidden=true;
    if(state.mode==='report') { renderReport(); updateExports(); return; }
    if(mission.complete(r,()=>{if(record?.id===r.id){openReport();$('report-topic').setAttribute('tabindex','-1');$('report-topic').focus({preventScroll:true});}}))return;
    scene.finish({status:r.status === 'cancelled' ? 'failed' : r.status, execution_state:r.status === 'cancelled' ? 'CANCELLED' : '', error:r.error,
      source_count:Object.keys(r.sources || {}).length, result:state.result, hasReport:!!r.answer,
      retryable:r.retryable !== false, reference:r.request_id});

  }
  function updateExports() {
    document.querySelectorAll('[data-export]').forEach(button => {
      const inCompletion = !!button.closest('.completion-actions');
      const ready = !!record?.exports?.[button.dataset.export];
      const onDemand=document.body.dataset.orbitMode==='guest';
      const available=!!record?.answer && record.status !== 'running' && (onDemand || ready || (!inCompletion && !Object.keys(record.exports || {}).length));
      if (inCompletion) {
        button.hidden = !available;
        button.textContent = `Download ${record?.status === 'partial' || record?.status === 'cancelled' ? 'partial ' : ''}${button.dataset.export === 'pdf' ? 'PDF' : 'Word'}`;
      }
      button.disabled=!available; button.title=available?'Download current report including added follow-ups':'This export is unavailable.';
    });
    $('download-report-btn').disabled=!record?.answer;
  }
  window.OrbitWorkspace={updateExports};
  async function startResearch(topic) {
    if(state.isSubmitting || state.isPreflighting) return;
    state.isPreflighting=true;
    try{
      await window.OrbitAuth?.beforeResearch();
      if(['guest','supabase'].includes(document.body.dataset.orbitMode)){
        await api('/api/orbit/research-ready',{signal:AbortSignal.timeout(15000)});
      }
    }catch(error){state.isPreflighting=false;$('form-error').textContent=error.message;return;}
    window.OrbitAcademic?.stopRecording();window.OrbitAcademic?.close();
    topic=topic.trim();
    const department=document.getElementById('academic-department')?.value;
    if(department && config?.academic_catalog && !Object.hasOwn(config.academic_catalog,department)) {state.isPreflighting=false;$('form-error').textContent='Choose a department from the suggestions, or clear the field for general research.';return;}
    if(topic.length<5 || topic.length>500 || !/\p{L}/u.test(topic)) { state.isPreflighting=false; $('form-error').textContent='Enter a meaningful research topic of 5 to 500 characters.'; return; }
    const domainPattern=/^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/;
    const customDomains=preferences.domains || [];
    if(preferences.source_preference==='specific' && (!customDomains.length || customDomains.some(domain=>!domainPattern.test(domain)))) {
      state.isPreflighting=false; $('form-error').textContent='Enter one or more valid domains, such as nature.com or nasa.gov.'; $('domain-input').focus(); return;
    }
    if(preferences.report_source!=='web') {
      try {
        const docs=await api('/api/orbit/documents',{signal:AbortSignal.timeout(10000)});
        if(!docs.length) { state.isPreflighting=false; $('form-error').textContent='Add a research document before choosing document-based research.'; showDocuments(); return; }
      } catch(error) {
        state.isPreflighting=false; $('form-error').textContent='Could not check research documents. Check the backend connection and try again.'; return;
      }
    }
    state.isPreflighting=false;
    closeSocket();mission.reset(); $('form-error').textContent=''; state.currentTopic=topic; state.result=null; state.sessionId=null;
    state.lifecycle='connecting';
    record={question:topic, answer:'', status:'running', stage:'connecting', mode:scene.selectedMode(), sources:{}, events:[], figures:[], chatMessages:[], followups:[], duration:0};
    $('live-activity').replaceChildren(); $('live-plan').textContent=''; $('live-events').replaceChildren(); $('live-detail').hidden=false;
    $('workflow-stages').replaceChildren(...['Planning','Discovering sources','Reading documents','Analyzing evidence','Synthesizing findings','Writing the report','Preparing exports'].map(label=>text('span',label)));
    $('report-screen').hidden=true; $('report-screen').classList.remove('is-visible'); setBusy(true); scene.start();
    try { socket = new WebSocket(`${location.protocol==='https:'?'wss':'ws'}://${location.host}/ws/orbit`); }
    catch(error) { errorResult('Could not open a research connection. Check the backend and retry.',{code:'connection_failed',retryable:true}); return; }
    lastMessage=Date.now();
    const requestId = globalThis.crypto?.randomUUID?.();
    const domains=preferences.source_preference==='academic'?academicDomains:preferences.source_preference==='government'?governmentDomains:preferences.source_preference==='specific'?customDomains:[];
    socket.onopen=() => {
      state.lifecycle='preparing';record.stage='preparing';
      try {socket.send(JSON.stringify({request_id:requestId, task:topic, mode:record.mode, report_source:preferences.report_source, tone:preferences.tone || 'Objective', domains, mcp_names:preferences.mcp_enabled&&record.mode!=='multi_agent'?preferences.mcp_names:[], mcp_strategy:preferences.mcp_strategy, department:document.getElementById('academic-department')?.value || null, subject:document.getElementById('academic-subject')?.value.trim() || null, custom_department:document.getElementById('academic-custom-department')?.value.trim() || null}));}
      catch(error) {errorResult('Could not send the research request. Check the connection and retry.',{code:'request_send_failed',retryable:true});}
    };
    socket.onmessage=event => {
      lastMessage=Date.now();
      try { handleEvent(JSON.parse(event.data)); } catch { errorResult('The backend sent an unreadable event. Available work remains in Archive.'); }
    };
    socket.onerror=() => {
      if(!state.isSubmitting)return;
      const failedSocket=socket;
      if(record?.id){errorResult('The research connection was interrupted. Check Archive for saved work.',{code:'connection_failed',retryable:true});return;}
      failedSocket.onclose=null;
      api('/api/orbit/research-ready',{signal:AbortSignal.timeout(8000)}).then(
        ()=>{if(socket===failedSocket&&state.isSubmitting)errorResult('The server is reachable, but the research connection could not open. Reload the workspace and retry.',{code:'websocket_handshake_failed',retryable:true});},
        error=>{if(socket===failedSocket&&state.isSubmitting)errorResult(error.message,{code:'connection_failed',retryable:true});}
      );
    };
    socket.onclose=() => { if(state.isSubmitting) errorResult('Research connection closed. Available work is saved in Archive; reopen it before retrying.',{code:'connection_closed',retryable:true}); };
    let lastPing=Date.now();
    watchdog=setInterval(()=>{
      const now=Date.now();
      if(now-lastMessage>25000){errorResult('The backend stopped responding. Research was disconnected; check Archive for saved work.');return;}
      if(socket?.readyState===WebSocket.OPEN&&now-lastPing>30000){
        lastPing=now;
        try{socket.send('ping');}catch{errorResult('The research connection was interrupted. Check Archive for saved work.');}
      }
    },3000);
    updateTelemetry();
  }
  function updateTelemetry() {
    $('telemetry-step').textContent=state.isSubmitting?(record?.id?'Research mission active':'Connecting to backend'):'Research mission ended';
    $('telemetry-coverage').textContent=`${words(record?.answer)} words · ${Object.keys(record?.sources || {}).length} sources`;
    $('progress-track').removeAttribute('aria-valuenow'); $('progress-track').setAttribute('aria-valuetext','Research in progress; total work is unknown');
  }
  document.addEventListener('orbit:mission-tick',event=>{if(record?.status==='running'){record.duration=event.detail;updateTelemetry();}});
  function captureSources(value) {
    if(Array.isArray(value)) return value.forEach(captureSources);
    if(!value || typeof value!=='object') return;
    const previousCount=Object.keys(record.sources || {}).length;
    const url=safeURL(value.url || value.href);
    if(url) record.sources[url]={title:value.title || '', content:value.content || value.description || ''};
    Object.values(value).filter(v=>v && typeof v==='object').forEach(captureSources);
    if(Object.keys(record.sources || {}).length>previousCount)pulseSourceDiscovery();
  }
  function pulseSourceDiscovery() {
    const globe=$('globe-wrap');globe.classList.remove('source-discovered');void globe.offsetWidth;globe.classList.add('source-discovered');
  }
  function handleEvent(event) {
    if(event.type==='started') { mission.accept(event.id,event.elapsed || 0);record.id=event.id;record.stage='researching';state.lifecycle='researching'; state.sessionId=event.id; sessionStorage.setItem('nexus-gptr-report',event.id); document.dispatchEvent(new Event('orbit:research-started')); }
    if(event.content==='added_source_url' && safeURL(event.metadata) && !record.sources[event.metadata]) {
      record.sources[event.metadata]={retrieved:false};pulseSourceDiscovery();
    }
    if(event.elapsed!=null && Number.isFinite(Number(event.elapsed)) && Number(event.elapsed)>=0){record.duration=Number(event.elapsed);mission.sync(event.elapsed);}
    if(event.type==='heartbeat' || event.type==='pong') { updateTelemetry(); return; }
    if(event.type==='done') { finish(event.record); closeSocket(); document.dispatchEvent(new Event('orbit:research-ended')); return; }
    if(event.type==='error') {
      const details=event.error || {};
      if(event.terminal===false && record) {
        record.error=details.message || event.output || 'Research failed.';
        record.error_code=details.code;record.retryable=details.retryable;record.partial_preserved=details.partial_preserved;
        return;
      }
      errorResult(details.message || event.output || 'Research failed.',details);if(details.code==='session_expired')window.OrbitAuth?.expired();return;
    }
    if(event.type==='report') {
      record.answer+=typeof event.output==='string'?event.output:'';
      record.stage='writing';state.lifecycle='writing';
      mission.observe(event);markStage('Writing the report');
      if(state.mode==='report') scheduleRender();
    } else if(event.type==='images') {
      let figures=event.metadata || event.output || [];
      if(typeof figures==='string') { try {figures=JSON.parse(figures);} catch {figures=[];} }
      record.figures=Array.isArray(figures)?figures:[];
    } else if(event.type==='logs' || event.type==='research' || event.type==='sources') {
      event={...event,output:mission.cleanActivity(event.output)};record.events.push(event); captureSources(event.metadata);
      const output=typeof event.output==='string'?event.output:JSON.stringify(mission.cleanActivity(event.output) || event.content || '');
      const label=event.content || '';
      const formatted=mission.observe(event);if(formatted)markStage(formatted.stage);
      const row=text('li',`${mission.formatTime(record.duration)} / ${output || formatted?.message || 'Research activity'}`); $('live-activity').append(row);
      while($('live-activity').children.length>150) $('live-activity').firstChild.remove();
      if(/plan|subqueries|questions/.test(label))$('live-plan').textContent=mission.cleanActivity(output);
      if(/human_feedback/.test(event.type+' '+label)) showPlanFeedback(output);
    }
    updateTelemetry();
  }
  function markStage(label) {
    const stages=[...$('workflow-stages').children],index=stages.findIndex(e=>e.textContent===label);
    if(index>=0){stages[index].classList.add('observed');stages.forEach((stage,i)=>stage.classList.toggle('is-current',i===index));}
    if(label==='Initialization')state.lifecycle='preparing';
    else if(label==='Writing the report')state.lifecycle='writing';
    else if(label==='Preparing exports')state.lifecycle='finalizing';
    else if(['Planning','Discovering sources','Reading documents','Analyzing evidence','Synthesizing findings'].includes(label))state.lifecycle='researching';
    if(record && ['preparing','researching','writing','finalizing'].includes(state.lifecycle))record.stage=state.lifecycle;
  }
  function showPlanFeedback(plan) {
    const field=document.createElement('textarea'); field.placeholder='Feedback on the research plan (leave blank to accept)';
    const accept=text('button','Continue research','secondary-pill-btn'); accept.onclick=()=>{socket?.send('human_feedback '+JSON.stringify({type:'human_feedback',content:field.value})); field.remove();accept.remove();};
    $('live-plan').append(field,accept);
  }
  function scheduleRender() { clearTimeout(renderTimer); renderTimer=setTimeout(renderReport,250); }
  function openReport() {
    if(!record) return;
    mission.hide();mission.cancelLaunch();
    state.mode='report'; $('landing-screen').hidden=true; $('planetary-horizon').classList.remove('is-visible');
    $('research-stage').hidden=true; $('research-stage').classList.remove('is-visible'); scene.globe.stop();
    $('report-screen').hidden=false; $('report-screen').classList.add('is-visible'); setSidebar(innerWidth>760);
    $('assistant-panel').hidden=true; $('report-screen').classList.add('side-closed');
    renderReport(); selectTab('report'); selectSide('chat'); setSidebar(false); window.scrollTo({top:0});
  }
  function reset() {
    if(state.isSubmitting) { socket?.send('cancel'); return; }
    mission.stop();mission.cancelLaunch();mobilePanel(false);closeSocket(); scene.clearTimers(state.transitionTimers); scene.globe.stop();
    ['research-stage','report-screen','completion-card'].forEach(id=>{$(id).hidden=true;$(id).classList.remove('is-visible');});
    $('live-detail').hidden=true; state.lifecycle='idle';state.result=null; record=null; state.sessionId=null; sessionStorage.removeItem('nexus-gptr-report');
    $('topic-input').value=''; $('form-error').textContent=''; setBusy(false); scene.landing();
  }
  function setSidebar(open) { document.querySelector('.report-shell').classList.toggle('nav-collapsed',!open); $('sidebar-toggle').setAttribute('aria-expanded',String(open)); }
  function selectTab(name) {
    document.querySelector('.report-shell').dataset.activePanel=name;
    document.querySelectorAll('.report-tab').forEach(b=>{const active=b.dataset.tab===name; b.classList.toggle('is-active',active); b.setAttribute('aria-selected',String(active));});
    document.querySelectorAll('.report-panel').forEach(p=>{const active=p.id==='panel-'+name;p.hidden=!active;p.classList.toggle('is-active',active);});
  }
  function mobilePanel(open) {
    const modal=open && innerWidth<=760;
    document.body.classList.toggle('mobile-side-open',modal);
    $('top-nav').inert=modal;document.querySelector('.report-shell').inert=modal;
  }
  let sideCloseTimer;
  function selectSide(name) {
    clearTimeout(sideCloseTimer);$('assistant-panel').inert=false;$('assistant-panel').classList.remove('is-closing');
    if(name==='chat')setSidebar(false);
    $('assistant-overflow').open=false;
    ['sources','chat'].forEach(key=>{$('side-'+key).hidden=key!==name;});
    document.querySelectorAll('[data-side]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.side===name)));
    $('assistant-panel').hidden=false; $('report-screen').classList.remove('side-closed'); $('toggle-assistant').setAttribute('aria-expanded','true');
    mobilePanel(true);
    if(innerWidth<=760){$('assistant-panel').setAttribute('role','dialog');$('assistant-panel').setAttribute('aria-modal','true');$('close-assistant').focus();}
    else{$('assistant-panel').removeAttribute('role');$('assistant-panel').removeAttribute('aria-modal');}
  }
  function renderReport() {
    if(!record) return;
    const body=record.answer || '';
    $('workspace-stop').hidden=record.status!=='running';$('workspace-live').hidden=record.status!=='running';
    $('report-topic').textContent=(body.match(/^#\s+(.+)$/m)?.[1] || record.question || 'Research report').replace(/\*\*/g,'');
    $('workspace-meta').textContent=`${record.mode || 'Upstream'} research · ${words(body)} words · ${Object.keys(record.sources || {}).length} sources · ${Math.floor(record.duration || 0)}s · ${record.timestamp ? new Date(record.timestamp).toLocaleString() : 'Live session'}`;
    $('report-banner').textContent=record.status==='running'?'Live draft — text is arriving from the research engine.':record.error || 'Research report saved. Source links are citations, not independent fact checks.';
    $('report-banner').classList.toggle('is-failed',record.status==='failed');
    $('stat-findings').textContent=words(body); $('stat-coverage').textContent=record.status || 'saved'; $('stat-steps').textContent=(record.events || []).length;
    $('stat-sources').textContent=Object.keys(record.sources || {}).length; $('stat-retries').textContent=record.mode || '—'; $('stat-duration').textContent=`${Number(record.duration || 0).toFixed(0)}s`;
    markdown($('report-markdown'),body || '_Waiting for the report draft._');
    const reportTitle=$('report-topic').textContent.trim();
    const firstHeading=$('report-markdown').querySelector('h1');
    if(firstHeading && firstHeading.textContent.trim()===reportTitle) firstHeading.remove();
    $('report-screen').classList.toggle('light-document',preferences.light); $('toggle-reader').textContent=preferences.light?'Dark reading':'Light reading';
    const headings=[...$('report-markdown').querySelectorAll('h1,h2,h3')]; $('report-outline').replaceChildren();
    headings.forEach((heading,i)=>{heading.id='section-'+i; const a=text('a',heading.textContent);a.href='#'+heading.id;a.onclick=()=>selectTab('report');$('report-outline').append(a);});
    const summary=body.split(/\n#{1,2}\s/).slice(0,2).join('\n## '); markdown($('panel-summary'),summary || '_No overview has been generated._');
    $('activity-list').replaceChildren(...(record.events || []).map(e=>text('div',mission.cleanActivity(typeof e.output==='string'?e.output:JSON.stringify(e.output || e.content)),'activity-item')));
    $('findings-list').replaceChildren(...(record.events || []).filter(e=>/plan|quer|question/.test(e.content || '')).map(e=>text('article',mission.cleanActivity(typeof e.output==='string'?e.output:JSON.stringify(e.output)),'finding-question-card')));
    if(!$('findings-list').children.length) $('findings-list').append(text('p','No structured research plan was emitted for this run.'));
    buildSources(); renderFigures(); renderChat(); updateExports();
    const existing=$('followup-controls'); existing?.remove();
    if(record.followups?.length) { const controls=text('div','Added follow-ups: '); controls.id='followup-controls'; record.followups.forEach(item=>{const b=text('button','Remove: '+item.question.slice(0,45),'secondary-pill-btn'); b.onclick=()=>changeFollowup(item.id,false); controls.append(b);}); $('report-markdown').append(controls); }
    // Future editor boundary: immutable original + explicit addenda, never DOM as source of truth.
    window.dispatchEvent(new CustomEvent('orbit:report-rendered',{detail:{id:record.id,revision:record.revision,markdown:body}}));
  }
  function buildSources() {
    const map=new Map(Object.entries(record.sources || {}).map(([url,value])=>[safeURL(url),{url:safeURL(url),retrieved:false,...value,count:0}]).filter(([url])=>url));
    const links=[...$('report-markdown').querySelectorAll('a[href^="http"]')];
    links.forEach(link=>{const url=safeURL(link.href);if(!map.has(url))map.set(url,{url,title:link.textContent,retrieved:false,count:0});map.get(url).count++;});
    sources=[...map.values()];
    function sourceCard(source,index) {
      const card=text('article','', 'source-card');card.id='source-'+index;
      const a=text('a',`${index+1}. ${source.title || new URL(source.url).hostname}`);a.href=source.url;a.target='_blank';a.rel='noopener noreferrer';
      const date=source.published_date || source.publication_date || source.date;
      card.append(a,text('div',`${new URL(source.url).hostname} · ${source.retrieved?'Retrieved':record.sources?.[source.url]?'Discovered / visited':'Linked in report'} · ${source.count} citation${source.count===1?'':'s'}${date?' · '+date:''}`,'source-meta'));
      if(source.content)card.append(text('p',source.content.slice(0,300)));
      if(source.count) {const b=text('button','Find in report');b.onclick=()=>{selectTab('report');const anchor=links.find(a=>a.href===source.url);anchor?.scrollIntoView({block:'center',behavior:'smooth'});anchor?.focus();};card.append(b);}
      return card;
    }
    const sourceSearch=document.createElement('input');sourceSearch.type='search';sourceSearch.value=lensState.query;sourceSearch.className='source-search';sourceSearch.placeholder='Search sources';sourceSearch.setAttribute('aria-label','Search report sources');
    const sourceCards=sources.map(sourceCard);
    const filter=document.createElement('select');filter.className='source-search';filter.setAttribute('aria-label','Filter evidence sources');
    [['all','All sources'],['cited','Cited in report'],['retrieved','Retrieved sources'],['academic','Scholarly / university domains'],['government','Government domains'],['pdf','PDF documents']].forEach(([value,label])=>filter.append(new Option(label,value)));
    filter.value=lensState.filter;
    const apply=()=>{lensState.query=sourceSearch.value;lensState.filter=filter.value;sourceCards.forEach((card,i)=>{const source=sources[i],host=new URL(source.url).hostname;const match=filter.value==='all' || filter.value==='cited'&&source.count>0 || filter.value==='retrieved'&&source.retrieved || filter.value==='academic'&&/(\.edu$|\.ac\.|arxiv\.org$|pubmed\.|openalex\.)/.test(host) || filter.value==='government'&&/(\.gov$|\.gov\.)/.test(host) || filter.value==='pdf'&&/\.pdf(?:$|[?#])/i.test(source.url);card.hidden=!match || !card.textContent.toLowerCase().includes(sourceSearch.value.toLowerCase());});};
    sourceSearch.oninput=apply;filter.onchange=apply;apply();
    $('side-sources').replaceChildren(text('p','Retrieved and cited links. Inclusion does not establish factual accuracy.'),sourceSearch,filter,...sourceCards);
    $('sources-list').replaceChildren(...sources.map((source,i)=>{const li=document.createElement('li');const card=sourceCard(source,i);card.removeAttribute('id');li.append(card);return li;}));
    if(!sources.length)$('side-sources').append(text('p','No source URLs were provided.'));
    links.forEach(link=>{
      const index=sources.findIndex(s=>s.url===link.href);const source=sources[index]; if(!source)return;
      link.title=`${source.title || new URL(source.url).hostname}\n${source.url}\n${source.retrieved?'Retrieved source':'Report link; retrieval metadata unavailable'}`;
      link.onmouseenter=e=>showCitation(e,source);link.onmouseleave=hideCitation;link.onfocus=e=>showCitation(e,source);link.onblur=hideCitation;
      link.onclick=e=>{if(e.ctrlKey || e.metaKey)return;e.preventDefault();selectSide('sources');document.querySelectorAll('.source-card').forEach(c=>c.classList.remove('highlighted'));$('source-'+index)?.classList.add('highlighted');$('source-'+index)?.scrollIntoView({block:'center'});};
    });
  }
  function hideCitation() {$('citation-preview')?.remove();}
  function showCitation(event,source) {hideCitation();const p=text('div',`${source.title || new URL(source.url).hostname}\n${source.url}\n${(source.content || 'Source excerpt not supplied.').slice(0,220)}`,'citation-preview');p.id='citation-preview';const box=event.target.getBoundingClientRect();p.style.left=Math.min(box.left,innerWidth-320)+'px';p.style.top=Math.min(box.bottom+8,innerHeight-180)+'px';document.body.append(p);}
  function renderFigures() {
    const seen=new Set(), figures=[];
    (record.figures || []).forEach(value=>{
      const figure=typeof value==='string'?{image_url:value}:value;
      const url=safeURL(figure.image_url || figure.url || figure.src);
      if(!url || /\b(advert|promotion|banner|logo|favicon|tracking|pixel|avatar)\b/i.test(`${figure.title || ''} ${figure.description || ''} ${url}`))return;
      const normalized=new URL(url);normalized.hash='';
      if(seen.has(normalized.href))return;seen.add(normalized.href);
      figures.push({...figure,url,source:safeURL(figure.source_url || figure.source) || url,
        caption:figure.description || figure.title || `Figure ${figures.length+1}`});
    });
    const gallery=$('panel-analytics');gallery.classList.add('figure-gallery');
    gallery.replaceChildren();
    if(!figures.length){gallery.append(text('p','No relevant source figures were returned for this report.'));return;}
    figures.forEach((figure,index)=>{
      const card=text('article','','figure-gallery-card');
      const preview=text('button',`Figure ${index+1}: ${figure.caption}`,'figure-preview');preview.type='button';preview.setAttribute('aria-label',`Open figure ${index+1}: ${figure.caption}`);
      const img=document.createElement('img');img.src=figure.url;img.alt=figure.caption;img.loading='lazy';img.referrerPolicy='no-referrer';
      img.onerror=()=>{img.hidden=true;preview.append(text('span','Preview unavailable. Open the source image instead.','figure-error'));};
      preview.append(img);preview.onclick=()=>openFigure(index);card.append(preview);
      card.append(text('h3',`Figure ${index+1}`),text('p',figure.caption));
      const kind=figure.generated || figure.type==='generated'?'Generated chart':'Source-extracted figure';
      card.append(text('small',kind));
      const source=text('a',figure.publisher || (figure.source===figure.url?'Open original image':'View source'));source.href=figure.source;source.target='_blank';source.rel='noopener noreferrer';card.append(source);
      const download=text('a','Download image');download.href=figure.url;download.download='';download.rel='noopener noreferrer';download.title='Download availability depends on the source publisher.';card.append(download);
      gallery.append(card);
    });
    function openFigure(index) {
      state.figureIndex=index;state.figureScale=1;displayFigure();
      $('figure-viewer').showModal();$('figure-close').focus();
    }
    function displayFigure() {
      const figure=figures[state.figureIndex];if(!figure)return;
      $('viewer-image').src=figure.url;$('viewer-image').alt=figure.caption;
      $('viewer-image').style.transform=`scale(${state.figureScale || 1})`;
      $('viewer-caption').textContent=`Figure ${state.figureIndex+1} of ${figures.length}: ${figure.caption}`;
      $('viewer-source').href=figure.source;$('viewer-source').textContent=figure.publisher || 'Open original source';
      $('viewer-download').href=figure.url;
      $('figure-previous').disabled=figures.length<2;$('figure-next').disabled=figures.length<2;
    }
    $('figure-previous').onclick=()=>{state.figureIndex=(state.figureIndex+figures.length-1)%figures.length;state.figureScale=1;displayFigure();};
    $('figure-next').onclick=()=>{state.figureIndex=(state.figureIndex+1)%figures.length;state.figureScale=1;displayFigure();};
    $('figure-zoom-in').onclick=()=>{state.figureScale=Math.min(4,(state.figureScale || 1)+.25);displayFigure();};
    $('figure-zoom-out').onclick=()=>{state.figureScale=Math.max(.5,(state.figureScale || 1)-.25);displayFigure();};
    $('figure-close').onclick=()=>$('figure-viewer').close();
    $('figure-viewer').onkeydown=event=>{
      if(event.key==='ArrowRight')$('figure-next').click();
      if(event.key==='ArrowLeft')$('figure-previous').click();
      if(event.key==='+'||event.key==='=')$('figure-zoom-in').click();
      if(event.key==='-')$('figure-zoom-out').click();
    };
  }
  const chatViews=new Map();
  function chatView() {const key=record?.id || 'none';if(!chatViews.has(key))chatViews.set(key,{started:false,expanded:false,follow:true});return chatViews.get(key);}
  function followConversation() {if(chatView().follow)requestAnimationFrame(()=>{$('assistant-conversation').scrollTop=$('assistant-conversation').scrollHeight;});}
  $('assistant-conversation').addEventListener('scroll',()=>{const box=$('assistant-conversation');chatView().follow=box.scrollHeight-box.scrollTop-box.clientHeight<70;},{passive:true});
  function beginConversation(message) {
    const view=chatView();view.started=true;$('side-chat').classList.remove('conversation-empty');$('assistant-suggestions').hidden=true;
    $('chat-messages').querySelector('[data-pending-user]')?.remove();const article=text('article','','chat-message user');article.dataset.pendingUser='true';article.append(text('strong','You'),text('p',message));$('chat-messages').append(article);followConversation();
  }
  function renderChat() {
    const messages=Array.isArray(record.chatMessages)?record.chatMessages:[];
    const view=chatView(),box=$('assistant-conversation'),previousScroll=box.scrollTop;
    if(messages.length)view.started=true;
    const empty=!view.started&&!messages.length;$('side-chat').classList.toggle('conversation-empty',empty);
    $('chat-messages').replaceChildren(...messages.map(message=>{
      const article=text('article','', 'chat-message '+message.role);article.append(text('strong',message.role==='assistant'?'Orbit Assistant':'You'));
      const content=text('div','','markdown-body');markdown(content,message.content);article.append(content);
      if(message.role==='assistant') {
        const copy=text('button','Copy');copy.onclick=async()=>{try {await navigator.clipboard.writeText(message.content);copy.textContent='Copied';}catch{$('chat-status').textContent='Clipboard unavailable. Select the response text to copy.';}};
        const pinned=record.followups?.some(f=>f.id===message.id);const add=text('button',pinned?'Remove from report':'Add to report');add.onclick=()=>changeFollowup(message.id,!pinned);article.append(copy,add);
        if(message.metadata?.length) article.append(text('p','This answer used web search; inspect its linked sources.'));
      }
      return article;
    }));
    const suggestions=$('assistant-suggestions');
    suggestions.replaceChildren();suggestions.hidden=!empty;
    if(empty) {
      const actions=['Summarize this report','Explain the key findings','Identify research gaps','Compare research findings','Generate teaching notes','Suggest future research directions','Explain the methodology','Which sources support the key findings?'];
      suggestions.append(...actions.slice(0,view.expanded?actions.length:4).map(question=>{
        const button=text('button',question,'suggestion-button');button.type='button';
        button.onclick=()=>{$('chat-input').value=question;$('chat-input').dispatchEvent(new Event('input'));$('chat-input').focus();};
        return button;
      }));
      const more=text('button',view.expanded?'Show fewer questions':'Show more questions','suggestions-more');more.type='button';more.setAttribute('aria-expanded',String(view.expanded));more.onclick=()=>{view.expanded=!view.expanded;renderChat();};suggestions.append(more);
    }
    if(!empty){if(view.follow)followConversation();else box.scrollTop=previousScroll;}
  }
  async function changeFollowup(id,add) {
    try {record=await api(`/api/orbit/reports/${record.id}/followups${add?'':'/'+id}`,{method:add?'POST':'DELETE',headers:{'Content-Type':'application/json'},body:add?JSON.stringify({message_id:id}):undefined});renderReport();}
    catch(error){$('chat-status').textContent=error.message;}
  }
  let assistantSession=null;
  async function streamAssistant(reportID,message) {
    const controller=new AbortController();assistantSession={reportID,controller};
    const response=await fetch(`/api/orbit/reports/${reportID}/chat/stream`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message}),signal:AbortSignal.any([controller.signal,AbortSignal.timeout(150000)])});
    if(!response.ok){let payload={};try{payload=await response.json();}catch{}const error=new Error(payload.error?.message || (typeof payload.detail==='string'?payload.detail:'Assistant is unavailable. Check the connection and retry.'));error.code=payload.error?.code;throw error;}
    if(!response.body)throw new Error('Streaming is unavailable in this browser. Try a current browser.');
    const reader=response.body.getReader(),decoder=new TextDecoder();
    let buffer='',content='',done=false;
    const article=text('article','','chat-message assistant');article.append(text('strong','Orbit Assistant'));
    const body=text('div','','markdown-body');article.append(body);$('chat-messages').append(article);followConversation();
    try {
      while(true) {
        const chunk=await reader.read();buffer+=decoder.decode(chunk.value || new Uint8Array(),{stream:!chunk.done});if(chunk.done && buffer && !buffer.endsWith('\n'))buffer+='\n';
        const lines=buffer.split('\n');buffer=lines.pop();
        for(const line of lines) {
          if(!line.trim())continue;
          const event=JSON.parse(line);
          if(event.type==='delta') {content+=event.content;if(record?.id===reportID){markdown(body,content);followConversation();}}
          if(event.type==='error'){const error=new Error(event.message);error.code=event.code;throw error;}
          if(event.type==='done'){done=true;if(!content && event.answer?.content)markdown(body,event.answer.content);}
        }
        if(chunk.done)break;
      }
      if(!done)throw new Error('Assistant connection interrupted. Retry your question.');
    } finally {reader.releaseLock();article.remove();}
  }
  $('chat-form').onsubmit=async event=>{
    event.preventDefault();if(!record?.id || $('chat-send').disabled)return;const reportID=record.id;const message=$('chat-input').value.trim();window.OrbitAcademic?.stopRecording();if(!message){$('chat-status').textContent='Enter a question about this report.';$('chat-input').focus();return;}if(message.length>4000){$('chat-status').textContent='Keep your question within 4,000 characters.';return;}
    beginConversation(message);$('chat-stop').hidden=false;$('chat-retry').hidden=true;
    $('chat-send').disabled=true;$('clear-chat').disabled=true;$('chat-status').textContent='Orbit Assistant is responding…';
    try {await streamAssistant(reportID,message);
      if(record?.id===reportID){record=await api(`/api/orbit/reports/${reportID}`);if($('chat-input').value.trim()===message)$('chat-input').value='';$('chat-input').dispatchEvent(new Event('input'));renderChat();$('chat-status').textContent='';}}
    catch(error){if(error.name==='AbortError'){error.code='assistant_cancelled';error.message='Generation stopped.';}else if(error.name==='TimeoutError')error.message='Assistant response timed out. Please retry.';else if(error instanceof TypeError)error.message='Assistant connection interrupted. Check your connection and retry.';$('chat-retry').hidden=error.code==='assistant_cancelled';$('chat-status').textContent=error.message;}finally{assistantSession=null;$('chat-send').disabled=false;$('clear-chat').disabled=false;$('chat-stop').hidden=true;}
  };
  $('chat-retry').onclick=()=>{$('chat-form').requestSubmit();};
  $('chat-stop').onclick=async()=>{const reportID=assistantSession?.reportID;if(!reportID)return;assistantSession.controller.abort();try{await api(`/api/orbit/reports/${reportID}/chat/cancel`,{method:'POST'});$('chat-status').textContent='Generation stopped.';}catch(error){$('chat-status').textContent=error.message;}};
  $('clear-chat').onclick=async()=>{
    $('assistant-overflow').open=false;
    if(!record?.id)return;
    const hasFollowups=!!record.followups?.length;
    if(!confirm(`Clear this report's conversation?${hasFollowups?' Added report follow-ups will remain and can still be removed.':''}`))return;
    $('clear-chat').disabled=true;
    try {await api(`/api/orbit/reports/${record.id}/chat`,{method:'DELETE'});record=await api(`/api/orbit/reports/${record.id}`);chatViews.set(record.id,{started:false,expanded:false,follow:true});renderChat();$('chat-status').textContent='Conversation cleared.';}
    catch(error){$('chat-status').textContent='Could not clear the conversation. Retry.';}
    finally{$('clear-chat').disabled=false;}
  };
  async function download(kind,reportId=record?.id,onError=null) {
    if(!reportId)return;
    try {
      const response=await fetch(`/api/orbit/reports/${reportId}/export/${kind}`,{signal:AbortSignal.timeout(150000)});
      if(!response.ok){let payload={};try{payload=await response.json();}catch{}const error=new Error(payload.detail || `Export failed (${response.status}).`);error.code=payload.error?.code;throw error;}
      const url=URL.createObjectURL(await response.blob());const a=document.createElement('a');a.href=url;a.download=`tz-orbit-report.${kind}`;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
      notify('success',`${kind.toUpperCase()} export downloaded.`,{key:`export:${reportId}:${kind}`});
    } catch(error) {
      onError?.(error.message || 'The report export failed.');
      notify('error',error.message || 'The report export failed.',{key:`export-error:${reportId}:${kind}:${error.code || 'failed'}`,actionLabel:'Retry',action:()=>download(kind,reportId,onError)});
    }
  }
  function dialog(title) { $('dialog-body').classList.remove('research-library');$('dialog-title').textContent=title;$('dialog-body').replaceChildren();if(!$('utility-dialog').open)$('utility-dialog').showModal();return $('dialog-body'); }
  async function openArchive() {
    const body=dialog('Research library');body.classList.add('research-library');body.append(text('p','Loading your research library...'));
    try {
      const response=await api('/api/orbit/reports');if(!Array.isArray(response))throw new Error('The research library is unavailable. Please retry.');
      const reports=response.filter(r=>r&&typeof r==='object'&&typeof r.id==='string');body.replaceChildren();
      const controls=text('div','','library-controls'),search=document.createElement('input');search.type='search';search.placeholder='Search your research';search.setAttribute('aria-label','Search saved reports');
      const filter=document.createElement('details');filter.className='library-filter';const filterLabel=text('summary','All research modes');filterLabel.setAttribute('aria-label','Filter by research mode');const modes=text('div','','library-filter-options');modes.setAttribute('role','menu');let selectedMode='';
      const list=text('div','','library-list');
      [['All research modes',''],...Object.keys(modeDescription).map(mode=>[mode.replaceAll('_',' '),mode])].forEach(([label,value])=>{const button=text('button',label);button.type='button';button.setAttribute('role','menuitemradio');button.setAttribute('aria-checked',String(value===''));button.onclick=()=>{selectedMode=value;filterLabel.textContent=label;filter.open=false;modes.querySelectorAll('button').forEach(b=>b.setAttribute('aria-checked',String(b===button)));draw();filterLabel.focus();};modes.append(button);});
      filter.append(filterLabel,modes);controls.append(search,filter);body.append(controls,list);
      filter.onkeydown=event=>{const buttons=[...modes.querySelectorAll('button')];if(['ArrowDown','ArrowUp','Home','End'].includes(event.key)){event.preventDefault();filter.open=true;const index=buttons.indexOf(document.activeElement),next=event.key==='Home'?0:event.key==='End'?buttons.length-1:(index+(event.key==='ArrowDown'?1:-1)+buttons.length)%buttons.length;buttons[next]?.focus();}if(event.key==='Escape'&&filter.open){event.preventDefault();event.stopPropagation();filter.open=false;filterLabel.focus();}};
      function reportTitle(r){return (typeof r.answer==='string'?r.answer.match(/^#\s+(.+)$/m)?.[1]:null)||r.question||'Untitled research';}
      function draw() {
        list.replaceChildren();const query=search.value.trim().toLowerCase();
        const matches=reports.filter(r=>{const settings=r.settings&&typeof r.settings==='object'?r.settings:{};return (!selectedMode||r.mode===selectedMode)&&[reportTitle(r),r.question,settings.department,settings.custom_department,settings.subject].filter(Boolean).join(' ').toLowerCase().includes(query);});
        matches.forEach(r=>{
          const card=text('article','','archive-row library-row'),settings=r.settings&&typeof r.settings==='object'?r.settings:{},title=reportTitle(r);
          const heading=text('div','','library-heading'),status=['complete','partial','failed','cancelled','running'].includes(r.status)?r.status:'saved';
          heading.append(text('h3',title),text('span',status==='partial'?'Incomplete':status,'library-status'));
          heading.lastChild.dataset.status=status;card.append(heading);
          const context=[settings.custom_department||settings.department,settings.subject].filter(Boolean);if(context.length)card.append(text('p',context.join(' / '),'library-context'));
          const date=new Date(r.timestamp),dateText=r.timestamp&&Number.isFinite(date.getTime())?date.toLocaleDateString(undefined,{year:'numeric',month:'short',day:'numeric'}):'Date unavailable';
          const duration=Number.isFinite(Number(r.duration))&&r.duration!=null?mission.formatTime(r.duration):'Duration unavailable';
          const sourceCount=r.sources&&typeof r.sources==='object'?Object.keys(r.sources).length:0;
          card.append(text('p',`${dateText} / ${String(r.mode||'Research').replaceAll('_',' ')} / ${words(r.answer)} words / ${sourceCount} sources / ${duration}`,'library-metadata'));
          const actions=text('div','','library-actions'),open=text('button','Open report','library-open');open.type='button';
          const error=text('p','','library-error');error.setAttribute('role','status');
          open.onclick=async()=>{if(state.isSubmitting){error.textContent='Stop the current research before opening another report.';return;}open.disabled=true;try{record=await api('/api/orbit/reports/'+encodeURIComponent(r.id));state.sessionId=r.id;state.result=completionResult(record);$('utility-dialog').close();openReport();}catch(exc){error.textContent=exc.message;}finally{open.disabled=false;}};
          const overflow=document.createElement('details');overflow.className='library-overflow';const summary=text('summary','...');summary.setAttribute('aria-label','Report actions: '+title);const menu=text('div','','library-overflow-menu');
          ['pdf','docx','md'].forEach(kind=>{const button=text('button','Download '+({pdf:'PDF',docx:'Word',md:'Markdown'}[kind]));button.type='button';button.onclick=async()=>{overflow.open=false;button.disabled=true;error.textContent='Preparing '+kind.toUpperCase()+' download...';let failed=false;try{await download(kind,r.id,message=>{failed=true;error.textContent=message;});if(!failed)error.textContent='Download ready.';}finally{button.disabled=false;}};menu.append(button);});
          const remove=text('button','Delete report','library-delete');remove.type='button';remove.onclick=async()=>{overflow.open=false;if(!confirm('Delete this saved report and its conversation? Existing exported files will remain.'))return;remove.disabled=true;try{await api('/api/orbit/reports/'+encodeURIComponent(r.id),{method:'DELETE'});reports.splice(reports.indexOf(r),1);draw();}catch(exc){error.textContent=exc.message;}finally{remove.disabled=false;}};
          menu.append(remove);overflow.append(summary,menu);overflow.addEventListener('toggle',()=>{if(overflow.open)list.querySelectorAll('details').forEach(d=>{if(d!==overflow)d.open=false;});});actions.append(open,overflow);card.append(actions,error);list.append(card);
        });
        if(!matches.length){const empty=text('div','','library-empty');empty.append(text('h3',reports.length?'No matching research':'Your research library is ready'),text('p',reports.length?'Try a different title, department or subject.':'Completed and interrupted research will appear here. Start a research mission to add your first report.'));list.append(empty);}
      }
      search.oninput=draw;draw();
      body.addEventListener('click',event=>{if(!filter.contains(event.target))filter.open=false;if(!event.target.closest('.library-overflow'))list.querySelectorAll('details').forEach(d=>d.open=false);});
    }catch(error){body.replaceChildren(text('p',error.message || 'Could not load your research library.'));const retry=text('button','Retry loading library','secondary-pill-btn');retry.type='button';retry.onclick=openArchive;body.append(retry);}
  }

  async function openSettings() {
    const body=dialog('TZ Orbit Settings');body.append(text('p','Loading backend configuration…'));
    try {
      config=await api('/api/orbit/config');body.replaceChildren();body.append(text('h3','Research'));
      const grid=text('div','','settings-grid');
      function select(label,key,options) {const wrap=text('label',label);const input=document.createElement('select');input.id='setting-'+key;options.forEach(([name,value])=>input.append(new Option(name,value)));input.value=preferences[key];input.onchange=()=>{preferences[key]=input.value;savePreferences();if(key==='mode')setMode(input.value);};wrap.append(input);grid.append(wrap);return input;}
      select('Default research mode','mode',Object.keys(config.modes).map(m=>[m.replace('_',' '),m]));
      select('Research sources','report_source',[['Web','web'],['Local documents','local'],['Web + documents','hybrid']]);
      select('Writing tone','tone',config.tones.map(t=>[t,t]));
      const label=text('label','Public domains (comma separated)');const domains=document.createElement('input');domains.id='setting-domains';domains.value=preferences.domains.join(', ');domains.placeholder='nature.com, nasa.gov';domains.onchange=()=>{preferences.domains=domains.value.split(',').map(s=>s.trim()).filter(Boolean);savePreferences();};label.append(domains);grid.append(label);body.append(grid);
      body.append(text('p','Quick uses a focused report. Deep recursively explores questions. Professional researches individual sections. Multi-Agent runs the upstream planner/reviewer workflow. Word targets are prompts, not guarantees; provider quotas may interrupt any mode.'));
      body.append(text('h3','Documents'),text('p','TXT, Markdown, PDF and DOCX; maximum 10 MB. Local and hybrid research use available documents in this installation.'));
      const upload=document.createElement('input');upload.type='file';upload.id='document-upload';upload.accept='.txt,.md,.pdf,.docx';upload.setAttribute('aria-label','Upload research document');const status=text('p','');status.setAttribute('role','status');const list=document.createElement('div');list.id='document-list';
      async function refreshDocs(){const docs=await api('/api/orbit/documents');list.replaceChildren(...docs.map(d=>{const row=text('div',`${d.name} · ${d.size} bytes`,'document-row');const remove=text('button','Remove','secondary-pill-btn');remove.onclick=async()=>{if(!confirm('Remove '+d.name+' from research documents?'))return;try{await api('/api/orbit/documents/'+encodeURIComponent(d.name),{method:'DELETE'});await refreshDocs();}catch(error){status.textContent=error.message;}};row.append(remove);return row;}));if(!docs.length)list.append(text('p','No documents uploaded. Web research is available.'));}
      upload.onchange=async()=>{if(!upload.files[0])return;const data=new FormData();data.append('file',upload.files[0]);try{await api('/api/orbit/documents',{method:'POST',body:data});status.textContent='Document uploaded.';await refreshDocs();}catch(error){status.textContent=error.message;}upload.value='';};body.append(upload,status,list);await refreshDocs();
      body.append(text('h3','MCP servers'),text('p','Only server-side trusted network presets are selectable. Local commands and browser-supplied server definitions are not accepted.'));
      if(!config.mcp_servers.length)body.append(text('p','No trusted MCP presets configured. Research uses Tavily directly.'));
      config.mcp_servers.forEach(name=>{const l=text('label',name);const checkbox=document.createElement('input');checkbox.type='checkbox';checkbox.style.width='auto';checkbox.checked=preferences.mcp_names.includes(name);checkbox.onchange=()=>{preferences.mcp_names=checkbox.checked?[...preferences.mcp_names,name]:preferences.mcp_names.filter(n=>n!==name);savePreferences();};l.prepend(checkbox);body.append(l);});
      const strategy=text('label','MCP query frequency ');const strategyInput=document.createElement('select');[['Once per research (fast)','fast'],['Per query (deep)','deep']].forEach(([name,value])=>strategyInput.append(new Option(name,value)));strategyInput.value=preferences.mcp_strategy;strategyInput.onchange=()=>{preferences.mcp_strategy=strategyInput.value;savePreferences();};strategy.append(strategyInput);body.append(strategy);
      body.append(text('h3','Appearance'),text('p','TZ Orbit dark shell. Report reading can use a light or dark document surface. Animations respect the operating system reduced-motion preference.'));
      const theme=text('button',preferences.light?'Use dark report surface':'Use light report surface','secondary-pill-btn');theme.onclick=()=>{preferences.light=!preferences.light;savePreferences();theme.textContent=preferences.light?'Use dark report surface':'Use light report surface';if(record)renderReport();};body.append(theme);
      body.append(text('h3','Backend'),text('pre',JSON.stringify({connection:config.status,configured:config.configured,models:config.models,context_filter:config.context_filter,providers:config.providers},null,2)),text('p','Readiness means credentials are present, not that a live provider request has succeeded. Keys stay on the server.'));
    }catch(error){body.replaceChildren(text('p',error.message));}
  }
  function openDocs() {const body=dialog('TZ Orbit Documentation');body.append(text('p','TZ Orbit uses GPT Researcher for planning, search, extraction, synthesis and report-context chat. The original cinematic frontend is retained.'),text('h3','Research'),text('p','Choose Quick, Deep or Professional, enter a question, then press Enter. Options · Files opens source, tone, domain, document and Multi-Agent settings. Progress reflects backend events; there is no coverage score. Stop Research preserves streamed work in Archive.'),text('h3','Reports and Assistant'),text('p','Use the outline to navigate the report, Orbit Lens to inspect sources, and Assistant to ask follow-up questions. Add to report appends a separately labelled answer; Remove restores the original body without that follow-up. Exports include currently added follow-ups.'),text('h3','Storage and limitations'),text('p','Reports and chat are stored locally in data/reports.json. Exported files remain in outputs. Closing a research connection cancels its run; saved drafts can be reopened but cannot resume the same computation. There is no secure public sharing or Canvas editor.'),text('h3','About and upstream attribution'));const link=text('a','GPT Researcher — Apache License 2.0');link.href='https://github.com/assafelovic/gpt-researcher';link.target='_blank';link.rel='noopener noreferrer';body.append(link,text('p','Upstream LICENSE and vendor copyright notices remain in this repository. See README.md, ARCHITECTURE.md and PROJECT_STATUS.md for exact implementation and test results.'));}
  function uploadFile(file,onProgress) {
    return new Promise((resolve,reject)=>{
      const request=new XMLHttpRequest();
      request.open('POST','/api/orbit/documents');request.timeout=90000;
      request.upload.onprogress=event=>{if(event.lengthComputable)onProgress(Math.round(event.loaded/event.total*100));};
      request.onload=()=>{
        let payload={};try{payload=JSON.parse(request.responseText || '{}');}catch{}
        if(request.status>=200 && request.status<300) resolve(payload);
        else {const error=new Error(payload.detail || `Upload failed (${request.status}).`);error.status=request.status;reject(error);}
      };
      request.onerror=()=>reject(new Error('Upload connection failed. Check the backend and retry.'));
      request.ontimeout=()=>reject(new Error('Upload timed out. Check your connection and retry.'));
      const form=new FormData();form.append('file',file);Promise.resolve(window.OrbitAuth?.ready).then(()=>{if(window.OrbitAuth?.csrf())request.setRequestHeader('X-Orbit-CSRF',window.OrbitAuth.csrf());request.send(form);}).catch(()=>reject(new Error('Sign in again before uploading.')));
    });
  }
  async function showDocuments(initialFiles=[]) {
    const body=dialog('Research documents');
    body.append(text('p','Add TXT, Markdown, PDF or DOCX files up to 10 MB each. Files stay in this installation.'));
    const dropzone=text('div','Drop files here or choose files','document-dropzone');dropzone.tabIndex=0;dropzone.setAttribute('role','button');dropzone.setAttribute('aria-label','Choose or drop research documents');
    const add=text('button','Browse files','secondary-pill-btn');add.type='button';add.onclick=()=> $('document-upload').click();
    const status=text('p','','document-status');status.setAttribute('role','status');
    const uploads=text('div','','document-uploads');const list=text('div','','document-list');body.append(dropzone,add,status,uploads,list);
    const fileInput=$('document-upload');
    const validExtension=/\.(txt|md|pdf|docx)$/i;
    function updateCount(count) {
      const badge=$('document-count');badge.textContent=String(count);badge.hidden=count===0;
      badge.setAttribute('aria-label',`${count} uploaded research file${count===1?'':'s'}`);
    }
    async function refresh() {
      try {
        const docs=await api('/api/orbit/documents');
        updateCount(docs.length);
        list.replaceChildren(...docs.map(doc=>{
          const row=text('article',`${doc.name} · ${doc.size.toLocaleString()} bytes`,'document-row');
          const remove=text('button','Remove','secondary-pill-btn');
          remove.onclick=async()=>{if(!confirm(`Remove ${doc.name} from research documents?`))return;remove.disabled=true;try{await api('/api/orbit/documents/'+encodeURIComponent(doc.name),{method:'DELETE'});status.textContent=`${doc.name} removed.`;await refresh();}catch(error){remove.disabled=false;status.textContent='Could not remove this file. Retry.';notify('error',error.message,{key:`remove:${doc.name}`});}};
          row.append(remove);return row;
        }));
        if(!docs.length) list.append(text('p','No documents uploaded yet.'));
      } catch(error) { status.textContent='Could not load documents. Check the backend connection and retry.';notify('error',status.textContent,{key:'documents-load'}); }
    }
    async function uploadFiles(files) {
      for(const file of files) {
        const row=text('article','', 'upload-row');const name=text('span',file.name,'upload-name');
        const progress=document.createElement('progress');progress.max=100;progress.value=0;progress.setAttribute('aria-label',`Upload progress for ${file.name}`);
        const message=text('span','','upload-message');row.append(name,progress,message);uploads.prepend(row);
        if(!validExtension.test(file.name) || file.name.startsWith('.') || file.size===0 || file.size>10*1024*1024) {
          message.textContent=!validExtension.test(file.name)?'Unsupported format. Use TXT, MD, PDF or DOCX.':file.size===0?'This file is empty.':'Files must be 10 MB or smaller.';
          row.classList.add('upload-failed');continue;
        }
        try {
          await uploadFile(file,value=>{progress.value=value;message.textContent=`Uploading ${value}%`;});
          progress.value=100;message.textContent='Uploaded';status.textContent=`${file.name} uploaded.`;
          notify('success',`${file.name} is ready. Choose “the web and my documents” in the research brief to use it.`,{key:`uploaded:${file.name}`});
          await refresh();
        } catch(error) {
          row.classList.add('upload-failed');message.textContent=error.message;
          if(error.status===409) notify('warning',`${file.name} already exists in your research documents.`,{key:`duplicate:${file.name}`});
          else {
            notify('error',`${file.name} could not be uploaded.`,{key:`upload:${file.name}`,actionLabel:'Retry',action:()=>{row.remove();uploadFiles([file]);}});
          }
        }
      }
    }
    const onFiles=files=>{if(files.length)uploadFiles([...files]);};
    fileInput.onchange=()=>{onFiles(fileInput.files);fileInput.value='';};
    dropzone.onclick=()=>fileInput.click();
    dropzone.onkeydown=event=>{if(event.key==='Enter'||event.key===' '){event.preventDefault();fileInput.click();}};
    dropzone.ondragover=event=>{event.preventDefault();dropzone.classList.add('is-dragging');};
    dropzone.ondragleave=()=>dropzone.classList.remove('is-dragging');
    dropzone.ondrop=event=>{event.preventDefault();dropzone.classList.remove('is-dragging');onFiles(event.dataTransfer.files);};
    const form=$('research-form');
    form.ondragover=event=>{if(event.dataTransfer?.types.includes('Files')){event.preventDefault();form.classList.add('has-file-drag');}};
    form.ondragleave=event=>{if(!form.contains(event.relatedTarget))form.classList.remove('has-file-drag');};
    form.ondrop=event=>{if(event.dataTransfer?.files.length){event.preventDefault();form.classList.remove('has-file-drag');showDocuments(event.dataTransfer.files);}};
    await refresh();
    if(initialFiles.length)uploadFiles(initialFiles);
  }
  async function showSettings() {
    const body=dialog('Settings');
    try {
      config=await api('/api/orbit/config');body.replaceChildren();
      body.append(text('h3','Appearance'),text('p','Choose how TZ Orbit looks across the workspace. Your preference is saved in this browser.'));
      const themeSelect=document.createElement('select');themeSelect.setAttribute('aria-label','Appearance theme');
      [['Dark','dark'],['Light','light'],['System','system']].forEach(([label,value])=>themeSelect.append(new Option(label,value)));
      themeSelect.value=preferences.theme || (preferences.light?'light':'dark');
      themeSelect.onchange=()=>{preferences.theme=themeSelect.value;preferences.light=themeSelect.value==='light';savePreferences();saveTheme();if(record)renderReport();};
      const themeLabel=text('label','Theme');themeLabel.append(themeSelect);body.append(themeLabel);
      body.append(text('h3','MCP integrations'),text('p','Only administrator-configured network servers are available. Browser settings cannot add commands, environment variables or secrets.'));
      const enabledLabel=text('label','Enable MCP integrations');const enabled=document.createElement('input');enabled.type='checkbox';enabled.checked=preferences.mcp_enabled;
      const serverInputs=[];
      enabled.onchange=()=>{preferences.mcp_enabled=enabled.checked;savePreferences();serverInputs.forEach(input=>input.disabled=!enabled.checked);strategyInput.disabled=!enabled.checked;};
      enabledLabel.prepend(enabled);body.append(enabledLabel);
      if(!config.mcp_servers.length)body.append(text('p','No approved MCP servers are configured. Web research remains available.'));
      config.mcp_servers.forEach(name=>{const test=text('button','Test connection','secondary-pill-btn');test.type='button';const status=text('span','Not tested this session');test.onclick=async()=>{test.disabled=true;status.textContent='Connecting...';try{const result=await api('/api/orbit/mcp/'+encodeURIComponent(name)+'/test',{method:'POST'});status.textContent=result.status+' / '+result.tool_count+' tools';}catch(error){status.textContent=error.message;}finally{test.disabled=false;}};body.append(test,status);const label=text('label',name);const checkbox=document.createElement('input');checkbox.type='checkbox';checkbox.style.width='auto';checkbox.checked=preferences.mcp_names.includes(name);checkbox.disabled=!preferences.mcp_enabled;checkbox.onchange=()=>{preferences.mcp_names=checkbox.checked?[...preferences.mcp_names,name]:preferences.mcp_names.filter(n=>n!==name);savePreferences();};serverInputs.push(checkbox);label.prepend(checkbox);body.append(label);});
      const strategy=text('label','When to use MCP');const strategyInput=document.createElement('select');[['Once per research','fast'],['For each research question','deep']].forEach(([label,value])=>strategyInput.append(new Option(label,value)));strategyInput.value=preferences.mcp_strategy;strategyInput.disabled=!preferences.mcp_enabled;strategyInput.onchange=()=>{preferences.mcp_strategy=strategyInput.value;savePreferences();};strategy.append(strategyInput);body.append(strategy);
      body.append(text('p',`Backend ${config.status==='online'?'connected':'unavailable'}. MCP secrets and server definitions stay on the backend; ask an administrator to configure a server using SUPABASE_SETUP.md in the project folder. Use Test connection to check its current availability.`));
    } catch(error) { body.replaceChildren(text('p','Could not load settings. Check the backend connection and retry.')); }
  }
  $('research-form').onsubmit=e=>{e.preventDefault();startResearch($('topic-input').value);};
  $('cancel-research').onclick=()=>{if(socket?.readyState===WebSocket.OPEN){socket.send('cancel');$('cancel-research').disabled=true;$('telemetry-action').textContent='Stopping research and saving available work…';}};
  $('new-research-btn').onclick=reset;$('sidebar-new').onclick=reset;$('nav-research').onclick=()=>state.mode==='landing'?$('topic-input').focus():reset();
  $('brand-home').onclick=e=>{e.preventDefault();if(!state.isSubmitting)reset();};
  $('retry-research-btn').onclick=()=>startResearch(state.currentTopic || record?.question || $('topic-input').value);
  $('view-report-btn').onclick=openReport;$('live-draft').onclick=openReport;
  $('nav-intelligence').onclick=openArchive;$('nav-settings').onclick=showSettings;$('research-options').onclick=showDocuments;
  $('dialog-close').onclick=()=>$('utility-dialog').close();
  $('sidebar-toggle').onclick=()=>setSidebar($('sidebar-toggle').getAttribute('aria-expanded')!=='true');
  $('toggle-assistant').onclick=()=>{selectSide('chat');setSidebar(false);};
  $('open-lens').onclick=()=>selectSide('sources');
  $('assistant-panel').addEventListener('keydown',event=>{
    if(event.key==='Escape'){event.preventDefault();if($('assistant-overflow').open){$('assistant-overflow').open=false;$('assistant-menu-trigger').focus();}else $('close-assistant').click();return;}
    if(event.key==='Tab' && innerWidth<=760){const focusable=[...$('assistant-panel').querySelectorAll('button:not(:disabled),a[href],input,select,textarea')].filter(e=>e.getClientRects().length);const first=focusable[0],last=focusable.at(-1);if(event.shiftKey && document.activeElement===first){event.preventDefault();last?.focus();}else if(!event.shiftKey && document.activeElement===last){event.preventDefault();first?.focus();}}
  });
  $('close-assistant').onclick=()=>{clearTimeout(sideCloseTimer);mobilePanel(false);$('assistant-panel').inert=true;$('assistant-panel').classList.add('is-closing');sideCloseTimer=setTimeout(()=>{$('assistant-panel').hidden=true;$('assistant-panel').classList.remove('is-closing');$('report-screen').classList.add('side-closed');},140);$('toggle-assistant').setAttribute('aria-expanded','false');$('toggle-assistant').focus();};
  $('workspace-stop').onclick=()=>$('cancel-research').click();
  $('workspace-live').onclick=()=>{if(!state.isSubmitting)return;state.mode='active';$('report-screen').hidden=true;$('report-screen').classList.remove('is-visible');$('research-stage').hidden=false;$('research-stage').classList.add('is-visible');scene.globe.start();mission.show();};
  $('toggle-reader').onclick=()=>{preferences.light=!preferences.light;savePreferences();renderReport();};
  document.querySelectorAll('[data-side]').forEach(b=>b.onclick=()=>selectSide(b.dataset.side));
  document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>selectTab(b.dataset.tab));
  document.querySelectorAll('[data-export]').forEach(b=>b.onclick=()=>download(b.dataset.export));$('download-report-btn').onclick=()=>download('md');
  $('evidence-search').oninput=()=>{const term=$('evidence-search').value.toLowerCase();document.querySelectorAll('#findings-list article').forEach(el=>el.hidden=!el.textContent.toLowerCase().includes(term));};
  document.addEventListener('keydown',e=>{if(e.key==='Escape'){hideCitation();$('export-menu').open=false;}});
  window.matchMedia('(max-width:760px)').addEventListener('change',e=>{clearTimeout(sideCloseTimer);mobilePanel(false);$('assistant-panel').inert=false;$('assistant-panel').classList.remove('is-closing');if(e.matches){setSidebar(false);$('assistant-panel').hidden=true;$('report-screen').classList.add('side-closed');}else{$('assistant-panel').removeAttribute('aria-modal');$('assistant-panel').removeAttribute('role');}});
  api('/api/orbit/config',{signal:AbortSignal.timeout(10000)}).then(data=>{config=data;briefMenus.tone=[...preferredTones,...(data.tones || []).filter(t=>!preferredTones.includes(t))].map(t=>({value:t,label:t}));}).catch(()=>{});
  api('/api/orbit/documents',{signal:AbortSignal.timeout(10000)}).then(files=>{const badge=$('document-count');badge.textContent=String(files.length);badge.hidden=!files.length;}).catch(()=>{});
  matchMedia('(prefers-color-scheme: light)').addEventListener('change',()=>{if(preferences.theme==='system')saveTheme();});
  api('/api/health',{signal:AbortSignal.timeout(10000)}).then(data=>{$('status-label').textContent=data.configured?'Online':'Setup required';}).catch(()=>{$('status-label').textContent='Offline';$('status-indicator').classList.add('is-offline');});
  document.addEventListener('visibilitychange',()=>{
    if(document.hidden)scene.pauseAnimations?.();
    else scene.resumeAnimations?.();
  });
  window.addEventListener('beforeunload',event=>{
    if(state.isSubmitting){event.preventDefault();event.returnValue='Research is active. Leaving will stop the live run; saved work will remain in Archive.';}
  });
})();
