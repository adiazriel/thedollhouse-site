/* every control in every step, tapped while the keyboard is open, the way a browser does it:
   press -> focus moves unless prevented -> keyboard closes -> release 110ms later: is the control still under the finger? */
window.runTap=async H=>{const W=ms=>new Promise(r=>setTimeout(r,ms)),q=s=>document.querySelector(s),V=visualViewport,T='input:not([type=radio],[type=checkbox],[type=file]),textarea',bugs=[],n={taps:0,fields:0};let open=false;
 Object.defineProperty(V,'height',{configurable:true,get:()=>open?H:innerHeight});
 const key=on=>{if(on===open)return;open=on;V.dispatchEvent(new Event('resize'))};
 const foc=x=>{const p=document.activeElement;let h=false;const l=()=>h=true;document.addEventListener('focusin',l,true);x.focus({preventScroll:true});document.removeEventListener('focusin',l,true);if(!h&&document.activeElement===x)x.dispatchEvent(new FocusEvent('focusin',{bubbles:true}))};
 const id=()=>{const s=q('section.on');return s.dataset.ch+'.'+(s.dataset.s||1)};
 const bar=()=>{const v=q('#nav');return !open&&getComputedStyle(v).position==='fixed'?v.getBoundingClientRect().top-20:(open?H:innerHeight)};
 const name=c=>(c.id||c.dataset.mood||c.textContent).trim().slice(0,28);
 const controls=()=>[...document.querySelectorAll('section.on button,section.on label:has(input[type=radio],input[type=checkbox]),section.on a[href],section.on select')].filter(x=>x.offsetParent);
 const enter=async f=>{if(document.activeElement!==f||!open){foc(f);await W(150);key(true);await W(900)}};
 const tap=async(f,c)=>{await enter(f);let r=c.getBoundingClientRect();if(r.bottom>H-4||r.top<4)return;n.taps++;const y0=r.top,wh=id();
  const ev=new MouseEvent('mousedown',{bubbles:true,cancelable:true});c.dispatchEvent(ev);
  if(!ev.defaultPrevented){const t=c.matches('label')?null:c.matches('button,a,select')?c:null;if(t)foc(t);else document.activeElement.blur()}
  await W(60);if(!document.activeElement.matches(T))key(false);await W(50);
  r=c.getBoundingClientRect();if(!c.matches('select')&&Math.abs(r.top-y0)>r.height/2)bugs.push(wh+' ['+f.id+'] '+name(c)+': moved '+Math.round(r.top-y0)+'px under the finger');
  if(!c.matches('select,a'))c.click();await W(1100);
  const box=(c.closest('.q')||c),b=box.getBoundingClientRect(),end=bar();if(c.offsetParent&&b.height<end-20&&(b.top<-1||b.bottom>end+1))bugs.push(wh+' ['+f.id+'] after '+name(c)+': question cut '+Math.round(b.top)+'-'+Math.round(b.bottom)+' of '+Math.round(end)+(open?' kb':''))};
 q('#nav [data-next]').click();await W(1000);
 for(let k=0;k<25;k++){const s=q('section.on'),ch=s.dataset.ch;if(ch==='8')break;
  for(const v of ['Yes','Other'])for(const i of [...s.querySelectorAll(`input[value="${v}"]`)].filter(i=>i.closest('label')?.offsetParent&&!i.checked)){i.click();await W(150)}
  const a=q('#area');if(a.offsetParent){a.value='Outside Israel';a.dispatchEvent(new Event('input',{bubbles:true}));a.dispatchEvent(new Event('change',{bubbles:true}));await W(150)}
  await W(900);const fs=[...s.querySelectorAll(T)].filter(x=>x.offsetParent);
  for(const f of fs){n.fields++;await enter(f);const Q=f.closest('.q').getBoundingClientRect();if(Q.height<=H-40&&(Q.top<0||Q.bottom>H-6))bugs.push(id()+' '+f.id+': part of its question is hidden '+Math.round(Q.top)+'-'+Math.round(Q.bottom)+' of '+H);
   for(const c of controls()){if(!f.offsetParent||!c.offsetParent)continue;await tap(f,c)}
   if(f.offsetParent){await enter(f);document.activeElement.blur();key(false);await W(900);const Z=f.closest('.q').getBoundingClientRect(),e=bar();if(Z.height<e-20&&(Z.top<-1||Z.bottom>e+1))bugs.push(id()+' '+f.id+': cut after keyboard closes '+Math.round(Z.top)+'-'+Math.round(Z.bottom)+' of '+Math.round(e))}}
  const live=fs.filter(x=>x.offsetParent);if(live.length){/* Continue, with the keyboard open */
   await enter(live[live.length-1]);const g=q('#nav [data-next]'),w=id();let r=g.getBoundingClientRect();if(r.bottom>H){dispatchEvent(new Event('touchmove'));scrollBy({top:r.bottom-H+8,behavior:'instant'})}await W(60);const y=g.getBoundingClientRect().top;
   const ev=new MouseEvent('mousedown',{bubbles:true,cancelable:true});g.dispatchEvent(ev);if(!ev.defaultPrevented)foc(g);await W(60);if(!document.activeElement.matches(T))key(false);await W(50);n.taps++;
   if(Math.abs(g.getBoundingClientRect().top-y)>28)bugs.push(w+' Continue: moved '+Math.round(g.getBoundingClientRect().top-y)+'px, tap lost');g.click()}
  else q('#nav [data-next]').click();
  await W(1000);if(!document.activeElement.matches(T))key(false);await W(200)}
 delete V.height;localStorage.clear();return{end:id(),...n,bugs}}
