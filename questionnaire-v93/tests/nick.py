"""v93: helper buttons of a field (the star, the styles, "Or go back to...") never close the keyboard or move the page,
never open a closed keyboard, and the question is checked again when the keyboard closes.
Usage: python3 nick.py <chromium|webkit> <WxH>"""
import sys,json,os
from playwright.sync_api import sync_playwright
ENG,SIZE=sys.argv[1],sys.argv[2];W,H=map(int,SIZE.split('x'))
U=os.environ.get('V93_URL','http://127.0.0.1:8093/questionnaire-v93/')
KB_ON="(k)=>{const vv=visualViewport;window.__k=k;if(!window.__vvh){window.__vvh=1;if(/iPhone|iPod/.test(navigator.userAgent)){window.__ios=1;Object.defineProperty(vv,'offsetTop',{configurable:true,get:()=>window.__k?Math.min(scrollY,window.__k):0})}Object.defineProperty(vv,'height',{configurable:true,get:()=>innerHeight-(window.__k||0)})}vv.dispatchEvent(new Event('resize'))}"
STATE="""()=>{const vv=visualViewport,nav=document.querySelector('#nav'),q=document.querySelector('.q.name'),r=x=>x.getBoundingClientRect();
 const fixed=!nav.hidden&&nav.getClientRects().length>0&&getComputedStyle(nav).position==='fixed',vb=(window.__ios?0:vv.offsetTop)+vv.height,top=(window.__ios?0:vv.offsetTop)+20,end=fixed?Math.min(r(nav).top-24,vb-12):vb-12;
 const moods=[...document.querySelectorAll('.moods button')],st=document.querySelector('#styles');
 return{focus:document.activeElement.id||document.activeElement.tagName,kb:document.body.classList.contains('kb'),y:Math.round(scrollY),top,end,room:end-top,
  qTop:r(q).top,qBottom:r(q).bottom,title:r(q.querySelector('label')).top,field:[r(nick).top,r(nick).bottom],open:!st.hidden,
  moods:st.hidden?null:[Math.min(...moods.map(x=>r(x).top)),Math.max(...moods.map(x=>r(x).bottom))],styles:st.hidden?null:r(st).bottom,value:nick.value}}"""
out={'engine':ENG,'size':SIZE,'fail':[],'notes':[]}
def bad(w,s=None):out['fail'].append({'why':w,'state':s})
if W>=720:print('nick',ENG,SIZE,'phones only: from 720px there is no keyboard, and a button takes the focus as in v92');sys.exit(0)
with sync_playwright() as p:
    b=getattr(p,ENG).launch();kw={'viewport':{'width':W,'height':H},'has_touch':W<720}
    if ENG=='chromium' and W<720:kw['is_mobile']=True
    c=b.new_context(**kw);c.route('**/script.google.com/**',lambda r:r.abort());pg=c.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    def tap(sel):
        bx=pg.locator(sel).bounding_box();x,y=bx['x']+bx['width']/2,bx['y']+bx['height']/2
        pg.mouse.move(x,y);pg.mouse.down();pg.mouse.up()
    def fresh():
        pg.goto(U);pg.evaluate("localStorage.clear()");pg.goto(U);pg.wait_for_timeout(400);pg.click('[data-next]:visible');pg.wait_for_timeout(900)
    S=lambda:pg.evaluate(STATE)
    KH=round(H*.42);phone=W<720
    # A. the field has the focus and the keyboard is open
    fresh();pg.locator('#nick').click();pg.keyboard.type('Vel');pg.evaluate(KB_ON,KH);pg.wait_for_timeout(1300);a=S()
    tap('#magic');pg.wait_for_timeout(1400);s=S()
    if s['focus']!='nick':bad('star: the field lost the focus',s)
    if phone and not s['kb']:bad('star: the keyboard closed',s)
    if not s['open']:bad('star: the styles did not open',s)
    fits=s['qBottom']-s['qTop']<=s['room']+.5
    if fits:
        if not(s['title']>=s['top']-1 and s['styles']<=s['end']+1):bad('styles open: title, field and styles are not all visible',s)
    else:
        out['notes'].append(f"the whole name question ({round(s['qBottom']-s['qTop'])}px) is taller than the space above the keyboard ({round(s['room'])}px): field and styles first")
        if not(s['field'][0]>=s['top']-1 and s['moods'][1]<=s['end']+1):bad('styles open: field and style buttons are not all visible',s)
    y=s['y'];tap('.moods button:nth-child(2)');pg.wait_for_timeout(1400);s=S()
    if s['focus']!='nick' or (phone and not s['kb']):bad('style button: focus or keyboard lost',s)
    if abs(s['y']-y)>1:bad('style button: the page moved',s)
    tap('#wh-back');pg.wait_for_timeout(1400);s=S()
    if s['focus']!='nick' or (phone and not s['kb']):bad('go back: focus or keyboard lost',s)
    if s['value']!='Vel':bad('go back: the own name did not return',s)
    if abs(s['y']-y)>1:bad('go back: the page moved',s)
    # the keyboard closes (iOS Done blurs the field): the question is looked at again and ends 24px clear of the bar
    tap('#magic');pg.wait_for_timeout(1400);pg.evaluate("document.activeElement.blur()");pg.evaluate(KB_ON,0);pg.wait_for_timeout(1500);s=S()
    if s['kb']:bad('keyboard close: still marked open',s)
    if s['qBottom']-s['qTop']<=s['room']+.5 and not(s['qTop']>=s['top']-1 and s['qBottom']<=s['end']+1):bad('keyboard closed: the question is not whole inside the visible area',s)
    if s['styles']>s['end']+1:bad('keyboard closed: the styles end less than 24px above the bar',s)
    out['after_close']={'styles_to_limit':round(s['end']-s['styles'],1)}
    # B. the keyboard is closed and the field has no focus: the buttons do not open it
    fresh();pg.evaluate("nick.value='Vel';nick.dispatchEvent(new InputEvent('input',{bubbles:true,inputType:'insertText'}));document.activeElement.blur()");pg.wait_for_timeout(300)
    for sel,nm in (('#magic','star'),('.moods button:nth-child(3)','style button'),('#wh-back','go back')):
        tap(sel);pg.wait_for_timeout(1300);s=S()
        if s['focus']=='nick':bad(nm+': took the focus, the keyboard would open',s)
        if nm=='star' and s['qBottom']-s['qTop']<=s['room']+.5 and not(s['qTop']>=s['top']-1 and s['qBottom']<=s['end']+1):bad('star, keyboard closed: the question is not whole inside the visible area',s)
    if s['value']!='Vel':bad('go back (closed): the own name did not return',s)
    out['errors']=errs;b.close()
os.makedirs('out',exist_ok=True);json.dump(out,open(f'out/nick-{ENG}-{SIZE}.json','w'),indent=1)
print('nick',ENG,SIZE,'fail',len(out['fail']),'errors',len(errs),out.get('after_close'),out['notes'])
for x in out['fail']:print('  FAIL',json.dumps(x)[:500])
