"""v93, section 3: nothing relevant to the active question is ever hidden.
Walks every step, every question and every follow-up, keyboard closed, open and closed again, and measures positions.
Usage: python3 view.py <chromium|webkit> <WxH>      (writes out/view-<engine>-<WxH>.json)
The page is opened on 127.0.0.1, where Send is a rehearsal; the receiver's address is blocked as well."""
import sys,json,os
from playwright.sync_api import sync_playwright
ENG,SIZE=sys.argv[1],sys.argv[2];W,H=map(int,SIZE.split('x'))
# a third word "iphone" opens the page as an iPhone: its autofill bar covers the last 64px above the keyboard
IPHONE=len(sys.argv)>3 and sys.argv[3]=='iphone';TAG=f'{ENG}{"-iphone" if IPHONE else ""}'
UA='Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1'
# the scroll position on every frame: each move must be one glide, never a jump, never turning round, never started again
FRAMES="(()=>{window.__ys=[];const f=t=>{window.__ys.push([t,scrollY]);requestAnimationFrame(f)};requestAnimationFrame(f)})()"
def rough(ys):
    mv=[(t1-t0,y1-y0) for (t0,y0),(t1,y1) in zip(ys,ys[1:]) if abs(y1-y0)>=.5]
    if not mv:return None
    up=sum(d for _,d in mv if d>0);down=-sum(d for _,d in mv if d<0);total=abs(ys[-1][1]-ys[0][1])
    if min(up,down)>=3:return f'turned round: {round(up)}px down the page and {round(down)}px back'
    big=max(abs(d) for _,d in mv)
    if big>40 and big>.6*max(total,1):return f'jumped {round(big)}px in one frame of {round(total)}px'
    # speed over three frames at a time (single frames arrive unevenly): once it has slowed down it never picks up again
    v=[sum(abs(d) for _,d in mv[i:i+3])/max(sum(dt for dt,_ in mv[i:i+3]),24) for i in range(max(1,len(mv)-2))];peak=v.index(max(v));low=1e9
    for x in v[peak:]:
        low=min(low,x)
        if x>low*2.5 and x-low>.4:return f'started again: speed fell to {low:.2f}px/ms and rose to {x:.2f}px/ms'
    return None
U=os.environ.get('V93_URL','http://127.0.0.1:8093/questionnaire-v93/')
MEASURE="""([q,touched,opened,isErr])=>{const vv=visualViewport,nav=document.querySelector('#nav'),typed='input:not([type=radio],[type=checkbox],[type=file],[type=hidden]),textarea';
 const fixed=!nav.hidden&&nav.getClientRects().length>0&&getComputedStyle(nav).position==='fixed',vb=(window.__ios?0:vv.offsetTop)+vv.height-(document.body.classList.contains('kb')&&/iPhone|iPod/.test(navigator.userAgent)?64:0);
 const top=(window.__ios?0:vv.offsetTop)+20,end=fixed?Math.min(nav.getBoundingClientRect().top-24,vb-12):vb-12,room=end-top;
 const vis=x=>x&&!x.hidden&&x.getClientRects().length>0,un=l=>{const r=l.filter(vis).map(x=>x.getBoundingClientRect());return r.length?{top:Math.min(...r.map(x=>x.top)),bottom:Math.max(...r.map(x=>x.bottom))}:null};
 const fol=[...document.querySelectorAll('section.on .q[data-if]')].filter(x=>x!==q&&!x.hidden&&x.dataset.if.split('&').some(c=>q.querySelector('[name="'+c.split('=')[0]+'"]')));
 const all=un([q,...fol]),a=document.activeElement,field=a&&a.matches(typed)&&q.contains(a)?a:null,errs=[...q.querySelectorAll('.err')].filter(x=>x.textContent);
 const r={top,end,room:Math.round(room),fixed,kb:document.body.classList.contains('kb'),h:Math.round(all.bottom-all.top),allTop:all.top,allBottom:all.bottom,active:a&&(a.id||a.name||a.tagName),sx:document.documentElement.scrollWidth-innerWidth,scrollY};
 r.fits=all.bottom-all.top<=room+.5;
 if(r.fits){r.kind='whole';r.ok=all.top>=top-1&&all.bottom<=end+1;return r}
 let core=null;
 if(field){r.kind='field';core=un([field,field.closest('.cs'),field.closest('.q')===q?q.querySelector('.under'):null,...errs,field.id==='nick'?document.querySelector('#styles'):null])}
 else if(touched&&touched.closest('.slot')){r.kind='photo';core=un([touched.closest('.slot'),...errs])}
 else if(opened&&opened.filter(vis).length){r.kind='opened';const own=q.getBoundingClientRect(); /* the question just answered first, if it fits */
  if(own.height<=room+.5){r.kind='answered';r.coreTop=own.top;r.ok=Math.abs(own.top-top)<=1.5;return r}core=un(opened)}
 else if(isErr&&errs.length){r.kind='error';core=un(errs)}
 if(core){r.coreTop=core.top;r.coreBottom=core.bottom;const ch=core.bottom-core.top;
  if(ch>room+.5){r.kind+='-tall';/* a frame and its message that do not fit together (320x568): the message stays in view */
  r.ok=r.kind==='field-tall'||r.kind==='photo-tall'?Math.abs(core.bottom-end)<=1.5:Math.abs(core.top-top)<=1.5;return r}
  /* the core is inside, and as much of the title as fits: the title is inside too, or the core already sits on the bottom line */
  r.ok=core.top>=top-1&&core.bottom<=end+1&&(all.top>=top-1||core.bottom>=end-1.5);return r}
 r.kind='choices';const t=touched&&touched.closest('label,button,select,input'),tr=t&&vis(t)?t.getBoundingClientRect():null;
 r.ok=!!(tr&&tr.top>=top-1&&tr.bottom<=end+1)||Math.abs(all.top-top)<=1.5;return r}"""
KB_ON="(k)=>{const vv=visualViewport;window.__k=k;if(!window.__vvh){window.__vvh=1;if(/iPhone|iPod/.test(navigator.userAgent)){window.__ios=1;Object.defineProperty(vv,'offsetTop',{configurable:true,get:()=>window.__k?Math.min(scrollY,window.__k):0})}Object.defineProperty(vv,'height',{configurable:true,get:()=>innerHeight-(window.__k||0)})}vv.dispatchEvent(new Event('resize'))}"
res={'engine':TAG,'rough':[],'moves':0,'size':SIZE,'checks':0,'fail':[],'tall':[],'errors':[],'steps':[]}
with sync_playwright() as p:
    b=getattr(p,ENG).launch();kw={'viewport':{'width':W,'height':H},'has_touch':W<720}
    if ENG=='chromium' and W<720:kw['is_mobile']=True
    if IPHONE:kw['user_agent']=UA
    c=b.new_context(**kw);c.route('**/script.google.com/**',lambda r:r.abort());c.add_init_script(FRAMES)
    pg=c.new_page();pg.on('pageerror',lambda e:res['errors'].append(str(e)));pg.on('console',lambda m:m.type=='error' and res['errors'].append(m.text))
    pg.goto(U);pg.wait_for_timeout(500)
    KH=round(H*.42) if W<720 else 0  # from 720px the page has no keyboard handling of its own, as in v92: checked with the keyboard closed
    def kbd(on):pg.evaluate(KB_ON,KH if on else 0)
    def settle(ms=1250):pg.wait_for_timeout(ms)
    def smooth(label):
        ys=pg.evaluate("window.__ys.splice(0)");why=rough(ys);res['moves']+=1
        if why:res['rough'].append({'at':label,'why':why,'frames':[[round(t-ys[0][0]),round(y)] for (t,y),(_,y0) in zip(ys[1:],ys) if abs(y-y0)>=.5]})
    def check(q,label,touched=None,opened=None,err=False):
        r=pg.evaluate(MEASURE,[q,touched,opened,err]);res['checks']+=1;r['at']=label
        smooth(label)
        if r['sx']>0:res['fail'].append({'at':label,'why':'sideways scroll','sx':r['sx']})
        if not r['ok']:res['fail'].append(r)
        elif not r['fits']:res['tall'].append({'at':label,'kind':r['kind'],'h':r['h'],'room':r['room']})
        return r
    def step():return pg.evaluate("(()=>{const s=document.querySelector('section.on');return s.dataset.ch+'.'+(matchMedia('(width < 720px)').matches?s.dataset.s:'all')})()")
    def qs():return pg.query_selector_all("section.on .q")
    def shown(e):return e.evaluate("x=>!x.hidden&&x.getClientRects().length>0")
    def name(q):return q.evaluate("q=>(q.querySelector(':scope>legend,:scope>label,:scope>.lab')||q).textContent.trim().slice(0,40)")
    def typed_cycle(q,f,lab):
        """a text field: focus with the keyboard closed, the keyboard opens, the keyboard closes (iOS Done blurs the field)"""
        f.evaluate("x=>x.focus({preventScroll:true})");settle();check(q,lab+' focus, keyboard closed',f)
        kbd(True);settle();check(q,lab+' keyboard open',f)
        if f.evaluate("x=>x.tagName==='TEXTAREA'"):
            f.evaluate("x=>{x.value=Array(14).fill('A long answer, line after line, to make the field grow well past the screen.').join('\\n');x.setSelectionRange(x.value.length,x.value.length);x.dispatchEvent(new InputEvent('input',{bubbles:true,inputType:'insertText'}))}")
            settle();check(q,lab+' long text, keyboard open',f)
            f.evaluate("x=>{x.value='';x.dispatchEvent(new InputEvent('input',{bubbles:true,inputType:'deleteContentBackward'}))}");settle(400);pg.evaluate("window.__ys.splice(0)")  # fourteen lines deleted at once: not a move of the page
        f.evaluate("x=>x.blur()");kbd(False);settle();check(q,lab+' keyboard closed again',f)
    def choice(q,inp,lab,with_kb):
        hidden=pg.evaluate_handle("()=>[...document.querySelectorAll('section.on .q[data-if],#styles')].filter(x=>x.hidden)")
        before=pg.evaluate("document.activeElement&&(document.activeElement.id||document.activeElement.tagName)")
        if with_kb:kbd(True);settle(700);smooth(lab+' keyboard opens')
        # a finger can only tap what is on the screen: bring the choice there first, as a scroll by hand would
        if inp.evaluate("x=>{const r=x.closest('label').getBoundingClientRect(),v=visualViewport,n=document.querySelector('#nav'),e=Math.min(v.height,n&&!n.hidden&&getComputedStyle(n).position==='fixed'?n.getBoundingClientRect().top:1e9);if(r.top>=0&&r.bottom<=e)return 0;dispatchEvent(new Event('touchmove'));scrollBy({top:r.bottom>e?r.bottom-e+8:r.top-8,behavior:'instant'});return 1}"):
            pg.wait_for_timeout(1400);pg.evaluate("window.__ys.splice(0)")
        inp.evaluate("x=>x.closest('label').click()");settle()
        opened=pg.evaluate_handle("l=>l.filter(x=>!x.hidden)",hidden)
        n=opened.evaluate("l=>l.length")
        r=check(q,lab+(' keyboard open' if with_kb else ''),inp,opened if n else None)
        if n and pg.evaluate("document.activeElement.matches('input:not([type=radio],[type=checkbox],[type=file]),textarea')"):
            res['fail'].append({'at':lab,'why':'a follow-up took the focus'})
        if with_kb:kbd(False);settle();check(q,lab+' keyboard closed again',inp,opened if n else None)
        return n
    seen=set()
    for _ in range(40):
        s=step()
        if s.startswith('9'):break
        res['steps'].append(s)
        if not s.startswith('0'):
            i=0
            while True:
                L=[q for q in qs() if shown(q)]
                L=[q for q in L if q.evaluate("q=>q.dataset.t93||''")==''];
                if not L:break
                q=L[0];q.evaluate("q=>q.dataset.t93=1");lab=f"{s} “{name(q)}”"
                fields=[f for f in q.query_selector_all("input:not([type=radio]):not([type=checkbox]):not([type=file]):not([type=hidden]),textarea") if shown(f) and f.evaluate("(f,q)=>f.closest('.q')===q",q)]
                for f in fields:typed_cycle(q,f,lab+(' '+(f.get_attribute('id') or '') if len(fields)>1 else ''))
                sel=q.query_selector(":scope>select")
                if sel:
                    sel.evaluate("x=>x.focus()");settle();check(q,lab+' focus',sel)
                    sel.select_option(index=sel.evaluate("x=>x.options.length-1"));settle();check(q,lab+' answered',sel)
                    sel.select_option(index=1);settle(700);smooth(lab+' follow-up closed');
                    hidden=pg.evaluate_handle("()=>[...document.querySelectorAll('section.on .q[data-if]')].filter(x=>x.hidden)")
                    sel.select_option(index=sel.evaluate("x=>x.options.length-1"));settle();check(q,lab+' follow-up opened',sel,pg.evaluate_handle("l=>l.filter(x=>!x.hidden)",hidden))
                boxes=[x for x in q.query_selector_all("input[type=radio],input[type=checkbox]") if shown(x) and x.evaluate("(f,q)=>f.closest('.q')===q",q)]
                if q.query_selector("[name=ok2]"):boxes=[x for x in boxes if x.get_attribute('name')!='ok2']
                for k,x in enumerate(boxes):
                    choice(q,x,lab+' › '+x.evaluate("x=>x.closest('label').textContent.trim().slice(0,24)"),with_kb=(k==len(boxes)-1))
                # leave every follow-up open: the answer that opens one is chosen last
                for x in boxes:
                    v=x.get_attribute('value') or ''
                    if x.evaluate("x=>!!document.querySelector('section.on [data-if*=\"'+x.name+'='+x.value+'\"]')") and not x.is_checked():
                        choice(q,x,lab+' › '+v+' (opens a follow-up)',with_kb=False);choice_kb=True
                files=[x for x in q.query_selector_all("input[type=file]")]
                for k,x in enumerate(files):
                    x.evaluate("x=>{dispatchEvent(new Event('touchmove'));x.scrollIntoView({block:'nearest',behavior:'instant'})}");pg.wait_for_timeout(1400);pg.evaluate("window.__ys.splice(0)");x.evaluate("x=>x.focus()");settle(700);check(q,lab+f' photo {k+1} focus',x)
                    if k==0:
                        x.set_input_files({'name':'note.txt','mimeType':'text/plain','buffer':b'x'});settle();check(q,lab+' wrong file, error shown',x,None,True)
                i+=1
        pg.evaluate("document.activeElement.blur()");pg.click('[data-next]:visible');pg.wait_for_timeout(900);pg.evaluate("window.__ys.splice(0)")  # a new step opens at its top: a change of page, not a move
        if step()==s:pg.wait_for_timeout(4000)
        if step()==s:
            if not s.startswith('8'):res['fail'].append({'at':s,'why':'could not continue'})
            break  # the last step: Send keeps its real checks, payload.py goes through it
    res['last']=step();b.close()
os.makedirs('out',exist_ok=True);json.dump(res,open(f'out/view-{TAG}-{SIZE}.json','w'),indent=1,ensure_ascii=False)
print(TAG,SIZE,'checks',res['checks'],'fail',len(res['fail']),'rough moves',len(res['rough']),'taller than the screen',len(res['tall']),'page errors',len(res['errors']),'steps',len(res['steps']),'ended on',res['last'])
for x in res['fail'][:12]+res['rough'][:12]:print('  FAIL',json.dumps(x,ensure_ascii=False)[:420])
