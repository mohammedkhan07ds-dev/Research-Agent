/* Compact academic controls and browser speech; no provider or research logic. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const icons = {
    cap:'<path d="m2 8 10-5 10 5-10 5L2 8Zm4 3v6c4 3 8 3 12 0v-6M22 8v8"/>',
    book:'<path d="M12 5c-3-2-6-2-10-1v15c4-1 7-1 10 1 3-2 6-2 10-1V4c-4-1-7-1-10 1Zm0 0v15"/>',
    mic:'<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10v2a7 7 0 0 0 14 0v-2M12 19v3m-4 0h8"/>',
    stop:'<rect x="6" y="6" width="12" height="12" rx="2"/>',
    send:'<path d="m12 4 7 7m-7-7-7 7m7-7v16"/>',
    spark:'<path d="m12 2 3 7 7 3-7 3-3 7-3-7-7-3 7-3Z"/>',
    more:'<circle cx="5" cy="12" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="19" cy="12" r="1"/>'
  };
  const svg = name => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${icons[name]}</svg>`;
  const el = (tag, cls, value) => {const node=document.createElement(tag);if(cls)node.className=cls;if(value!==undefined)node.textContent=value;return node;};
  const toolbar=$('research-form').querySelector('.terminal-tech');
  const controls=el('div','academic-toolbar');
  const hidden = id => {const input=el('input');input.type='hidden';input.id=id;controls.append(input);return input;};
  const department=hidden('academic-department'), subject=hidden('academic-subject'), custom=hidden('academic-custom-department');
  let groups=[], catalog={}, loaded=false, failure=false, popup=null, owner=null, closeTimer,redraw=null;
  const status=el('span','composer-notice');status.id='academic-status';status.setAttribute('role','status');toolbar.closest('form').after(status);
  function announce(message) {clearTimeout(closeTimer);status.textContent=message;closeTimer=setTimeout(()=>status.textContent='',5500);}
  function chip(id, icon, label) {const b=el('button','academic-chip');b.id=id;b.type='button';b.innerHTML=svg(icon);b.append(el('span','chip-value',label));b.setAttribute('aria-haspopup','dialog');b.setAttribute('aria-expanded','false');controls.append(b);return b;}
  const departmentButton=chip('department-trigger','cap','Department');
  const subjectButton=chip('subject-trigger','book','Subject');
  toolbar.append(controls);
  function label(button, value, title) {button.querySelector('.chip-value').textContent=value;button.title=title;button.setAttribute('aria-description','Dictation may be processed by your browser speech service.');button.setAttribute('aria-label',title);}
  function sync() {
    const entry=groups.flatMap(g=>g.departments).find(d=>d.name===department.value);
    label(departmentButton,custom.value || entry?.short || 'Department',custom.value || department.value || 'Department: optional, general research');
    label(subjectButton,subject.value || 'Subject',subject.value || 'Subject: optional');
    departmentButton.classList.toggle('has-value',!!department.value);subjectButton.classList.toggle('has-value',!!subject.value);
  }
  function close(restore=false) {if(!popup)return;const old=popup,trigger=owner;popup=null;owner=null;redraw=null;trigger.setAttribute('aria-expanded','false');old.classList.add('is-closing');old.inert=true;old.setAttribute('aria-hidden','true');old.querySelectorAll('[id]').forEach(n=>n.removeAttribute('id'));old.removeAttribute('id');setTimeout(()=>old.remove(),140);if(restore)trigger.focus();}
  function position() {
    if(!popup||!owner)return;
    const rect=owner.getBoundingClientRect(), width=Math.min(360,innerWidth-24);
    const below=Math.max(0,innerHeight-rect.bottom-12),above=Math.max(0,rect.top-12),down=below>=220 || below>=above;
    const height=Math.min(390,down?below:above,innerHeight-24);
    popup.style.width=width+'px';popup.style.maxHeight=Math.max(120,height)+'px';
    const measured=Math.min(popup.scrollHeight,Math.max(120,height));
    const top=down?rect.bottom+8:rect.top-measured-8;
    popup.style.left=Math.max(12,Math.min(rect.left,innerWidth-width-12))+'px';popup.style.top=Math.max(12,top)+'px';
  }
  function selectDepartment(entry, customName='') {
    const next=entry.name==='General Research'?'':entry.name;
    if(next!==department.value || custom.value!==customName)subject.value='';
    department.value=next;custom.value=customName;sync();close(true);
  }
  function open(kind) {
    const trigger=kind==='department'?departmentButton:subjectButton;
    if(owner===trigger){close(true);return;}
    close();document.querySelectorAll('.academic-popover.is-closing').forEach(n=>n.remove());document.dispatchEvent(new CustomEvent('orbit:popover-open',{detail:'academic'}));
    owner=trigger;popup=el('section','academic-popover');popup.id='academic-popover';popup.setAttribute('role','dialog');popup.setAttribute('aria-label',kind==='department'?'Choose department':'Choose subject');
    trigger.setAttribute('aria-controls',popup.id);trigger.setAttribute('aria-expanded','true');
    const search=el('input','academic-search');search.type='search';search.placeholder=kind==='department'?'Search departments':'Search or enter a custom subject';search.maxLength=kind==='department'?100:120;
    search.setAttribute('aria-label',search.placeholder);search.setAttribute('role','combobox');search.setAttribute('aria-autocomplete','list');search.setAttribute('aria-expanded','true');search.setAttribute('aria-controls','academic-options');
    const list=el('div','academic-options');list.id='academic-options';list.setAttribute('role','listbox');list.setAttribute('aria-label',kind==='department'?'Departments':'Subjects');
    popup.append(el('div','academic-popover-title',kind==='department'?'Academic department':'Research subject'),search,list);
    document.body.append(popup);
    function option(name, selected, action, hint='') {
      const item=el('button','academic-option');item.type='button';item.setAttribute('role','option');item.setAttribute('aria-selected',String(selected));item.tabIndex=-1;
      const title=el('span','option-name',name);if(hint)title.append(el('small','option-hint',hint));item.append(title,el('span','option-check',selected?'\u2713':''));item.onclick=action;
      item.onkeydown=event=>{const items=[...list.querySelectorAll('[role=option]')];const index=items.indexOf(item);if(['ArrowDown','ArrowUp','Home','End'].includes(event.key)){event.preventDefault();const next=event.key==='Home'?0:event.key==='End'?items.length-1:(index+(event.key==='ArrowDown'?1:-1)+items.length)%items.length;items[next]?.focus();}if(event.key==='Backspace'){search.focus();}};
      list.append(item);
    }
    function customDepartment() {
      search.value='';search.placeholder='Enter your department name';search.setAttribute('aria-label','Custom department name');
      search.oninput=()=>{list.replaceChildren();const name=search.value.trim();if(name)option('Use '+name,false,()=>selectDepartment({name:'Custom Department'},name));else list.append(el('p','academic-empty','Enter a department name to continue.'));position();};search.oninput();search.focus();
    }
    function draw() {
      list.replaceChildren();const query=search.value.trim().toLowerCase();
      if(!loaded){list.append(el('p','academic-empty',failure?'Catalog unavailable. General research remains available.':'Loading departments...'));if(failure){option('General Research',!department.value,()=>selectDepartment({name:'General Research'}));option('Retry catalog',false,()=>{load().then(()=>{if(popup)draw();});});}position();return;}
      if(kind==='department') {
        groups.forEach(group=>{const entries=group.departments.filter(d=>(d.name+' '+d.short).toLowerCase().includes(query));if(!entries.length)return;const heading=el('div','academic-category',group.name);heading.setAttribute('role','presentation');list.append(heading);entries.forEach(entry=>option(entry.name,entry.name===(department.value||'General Research'),()=>entry.name==='Custom Department'?customDepartment():selectDepartment(entry),entry.short));});
      } else {
        const available=catalog[department.value] || [...new Set(Object.values(catalog).flat())];option('No subject',!subject.value,()=>{subject.value='';sync();close(true);});
        available.filter(name=>name.toLowerCase().includes(query)).forEach(name=>option(name,subject.value===name,()=>{subject.value=name;sync();close(true);}));
        if(query && !available.some(name=>name.toLowerCase()===query) && (!department.value || department.value==='Custom Department' || !Object.values(catalog).flat().some(name=>name.toLowerCase()===query)))option('Use custom subject: '+search.value.trim(),false,()=>{subject.value=search.value.trim();sync();close(true);});
        if(query && list.children.length===1)list.append(el('p','academic-empty','No matching subjects. Use a subject from this department or enter a new custom subject.'));
        if(!query && !available.length)list.append(el('p','academic-empty','Optional: type a subject to make it your own.'));
      }
      if(!list.children.length)list.append(el('p','academic-empty','No matching departments. Try a shorter search.'));
      position();
    }
    search.oninput=draw;
    search.onkeydown=event=>{if(event.key==='ArrowDown'){event.preventDefault();list.querySelector('[role=option]')?.focus();}if(event.key==='Enter'){event.preventDefault();const choices=[...list.querySelectorAll('[role=option]')];(kind==='subject' && search.value.trim()?choices.at(-1):choices[0])?.click();}};
    popup.onkeydown=event=>{if(event.key==='Escape'){event.preventDefault();close(true);}if(event.key==='Tab'){const focusable=[search,...list.querySelectorAll('[role=option]')];const first=focusable[0],last=focusable.at(-1);if(!event.shiftKey&&document.activeElement===search){event.preventDefault();(focusable[1]||search).focus();}else if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus();}else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}}};
    redraw=draw;draw();search.focus();
  }
  async function load() {try{failure=false;const response=await fetch('/api/orbit/config',{signal:AbortSignal.timeout(10000)});if(!response.ok)throw new Error();const config=await response.json();groups=config.academic_groups || [];catalog=config.academic_catalog || {};loaded=groups.length>0;if(!loaded)throw new Error();}catch{failure=true;loaded=false;announce('Academic catalog unavailable. You can still run general research.');}finally{redraw?.();}}
  departmentButton.onclick=()=>open('department');subjectButton.onclick=()=>open('subject');
  document.addEventListener('pointerdown',event=>{if(popup&&!popup.contains(event.target)&&!controls.contains(event.target))close();});
  document.addEventListener('click',event=>{if(event.target.closest('.brief-trigger'))close();});
  window.addEventListener('resize',position);window.addEventListener('scroll',position,true);
  document.addEventListener('orbit:popover-open',event=>{if(event.detail!=='academic')close();});
  sync();load();

  const Recognition=window.SpeechRecognition||window.webkitSpeechRecognition;
  let active=null;
  function microphone(input,container,before=null) {
    const button=el('button','voice-control icon-control');button.type='button';button.innerHTML=svg('mic');button.dataset.state='idle';
    const feedback=el('span','voice-status');feedback.setAttribute('role','status');
    container.insertBefore(button,before);container.append(feedback);
    let session=null,timer,resetTimer,errorTimer,ended=false,failed=false,heard=false;
    const title=Recognition?'Voice input':'Speech recognition is unavailable in this browser. Type instead.';
    button.title=title;button.setAttribute('aria-description','Dictation may be processed by your browser speech service.');button.setAttribute('aria-label',Recognition?'Start voice input':title);button.setAttribute('aria-pressed','false');
    const tell=message=>{clearTimeout(resetTimer);feedback.textContent=message;button.title=message;resetTimer=setTimeout(()=>{feedback.textContent='';button.title=title;},5500);};
    function state(value) {if(value!=='error')clearTimeout(errorTimer);button.querySelector('.voice-recording-dot')?.remove();button.dataset.state=value;button.innerHTML=svg(value==='listening'?'stop':'mic');button.setAttribute('aria-label',value==='listening'?'Stop voice input':value==='processing'?'Processing speech':'Start voice input');button.setAttribute('aria-pressed',String(value==='listening'));if(value==='listening'){const dot=el('span','voice-recording-dot');dot.setAttribute('aria-hidden','true');button.append(dot);}if(value==='processing')button.setAttribute('aria-label','Processing speech');}
    function finish(abort=false) {const current=session;session=null;clearTimeout(timer);if(active?.button===button)active=null;state('idle');if(current){current.onstart=current.onend=current.onerror=current.onresult=null;try{abort?current.abort():current.stop();}catch{}}}
    if(!Recognition){button.disabled=true;button.dataset.state='unsupported';return;}
    button.onclick=()=>{
      if(session){state('processing');try{session.stop();}catch{finish(true);}clearTimeout(timer);timer=setTimeout(()=>{finish(true);tell('Recording stopped. You can type or try again.');},5000);return;}
      active?.stop();clearTimeout(errorTimer);ended=false;failed=false;heard=false;
      try {
        const current=new Recognition();session=current;active={button,stop:()=>finish(true)};current.lang=navigator.language||'en-US';current.interimResults=false;current.continuous=false;
        current.onstart=()=>{if(session!==current)return;state('listening');};
        current.onresult=event=>{if(session!==current)return;const results=Array.from(event.results).slice(event.resultIndex||0).filter(r=>r.isFinal!==false);const transcript=results.map(r=>r[0]?.transcript||'').join(' ').trim();if(transcript){heard=true;const max=input.maxLength>0?input.maxLength:4000;input.value=(input.value+' '+transcript).trim().slice(0,max);input.dispatchEvent(new Event('input',{bubbles:true}));tell('Speech added.');finish();}};
        current.onerror=event=>{if(session!==current)return;failed=true;const messages={'not-allowed':'Microphone access denied. Allow access in browser settings or type instead.','service-not-allowed':'Speech service unavailable. Type instead.','audio-capture':'No microphone is available. Check your device or type instead.','no-speech':'No speech detected. Try again.','network':'Speech service connection interrupted. Try again.','aborted':'Recording stopped.'};finish(true);state('error');tell(messages[event.error]||'Voice input failed. Type or try again.');errorTimer=setTimeout(()=>{if(!session)state('idle');},1200);};
        current.onend=()=>{if(session!==current)return;ended=true;if(!heard&&!failed)tell('No speech detected. Try again.');finish();};
        state('processing');timer=setTimeout(()=>{if(!ended){finish(true);if(!failed)tell('Recording ended. You can type or try again.');}},45000);current.start();
      }catch{finish(true);tell('Could not start microphone. Type or try again.');}
    };
    return ()=>finish(true);
  }
  const submit=$('research-submit'),actions=el('div','terminal-submit-actions');submit.before(actions);actions.append(submit);
  microphone($('topic-input'),actions,submit);
  microphone($('chat-input'),$('chat-composer-actions'),$('chat-send'));
  $('chat-send').innerHTML=svg('send');$('chat-send').setAttribute('aria-label','Send message');$('chat-send').title='Send message';
  $('assistant-emblem').innerHTML=svg('spark');$('assistant-menu-trigger').innerHTML=svg('more');
  const chat=$('chat-input');chat.addEventListener('input',()=>{chat.style.height='auto';chat.style.height=Math.min(chat.scrollHeight,160)+'px';});
  chat.addEventListener('keydown',event=>{if(event.key==='Enter'&&!event.shiftKey&&!event.isComposing){event.preventDefault();$('chat-form').requestSubmit();}});
  document.addEventListener('visibilitychange',()=>{if(document.hidden)active?.stop();});
  window.addEventListener('pagehide',()=>{active?.stop();close();});
  window.OrbitAcademic={context:()=>({department:department.value||null,subject:subject.value||null,custom_department:custom.value||null}),close,stopRecording:()=>active?.stop()};
})();
