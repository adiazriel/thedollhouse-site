"""v93: the iPhone autofill bar and the one smooth glide.
iPhones float a bar of about 64px over the page just above the keyboard; the page treats that strip as covered (Android: nothing changes).
Every move of the page is one glide of about 0.3s: the scroll position is read on every frame.
Usage: python3 bar.py <chromium|webkit> <WxH>      (phones only; view.py <engine> <WxH> iphone walks every question the same way)"""
import sys,json,os
from playwright.sync_api import sync_playwright
ENG,SIZE=sys.argv[1],sys.argv[2];W,H=map(int,SIZE.split('x'));KH=round(H*.42)
U=os.environ.get('V93_URL','http://127.0.0.1:8093/questionnaire-v93/')
IPHONE='Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1'
ANDROID='Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36'
KB_ON="(k)=>{const vv=visualViewport;window.__k=k;if(!window.__vvh){window.__vvh=1;if(/iPhone|iPod/.test(navigator.userAgent)){window.__ios=1;Object.defineProperty(vv,'offsetTop',{configurable:true,get:()=>window.__k?Math.min(scrollY,window.__k):0})}Object.defineProperty(vv,'height',{configurable:true,get:()=>innerHeight-(window.__k||0)})}vv.dispatchEvent(new Event('resize'))}"
FRAMES="(()=>{window.__ys=[];const f=t=>{window.__ys.push([t,scrollY]);requestAnimationFrame(f)};requestAnimationFrame(f)})()"
out={'engine':ENG,'size':SIZE,'checks':0,'fail':[]}
def ok(c,what,info=None):
    out['checks']+=1
    if not c:out['fail'].append({'what':what,'info':info})
def moves(ys):return [(t1-t0,y1-y0,t1-ys[0][0]) for (t0,y0),(t1,y1) in zip(ys,ys[1:]) if abs(y1-y0)>=.5]
def one_glide(pg,what,least=0):
    """the frames since the last look: one direction, no jump, slowing down once, over within about 0.3s"""
    ys=pg.evaluate("window.__ys.splice(0)");mv=moves(ys);total=abs(ys[-1][1]-ys[0][1]) if ys else 0
    up=sum(d for _,d,_ in mv if d>0);down=-sum(d for _,d,_ in mv if d<0);big=max([abs(d) for _,d,_ in mv] or [0])
    v=[sum(abs(d) for _,d,_ in mv[i:i+3])/max(sum(dt for dt,_,_ in mv[i:i+3]),24) for i in range(max(1,len(mv)-2))] if mv else [0]
    peak=v.index(max(v));low=1e9;again=False
    for x in v[peak:]:
        low=min(low,x);again=again or (x>low*2.5 and x-low>.4)
    took=mv[-1][2]-mv[0][2] if mv else 0
    info={'moved':round(total),'frames':len(mv),'took_ms':round(took),'biggest_frame':round(big)}
    ok(total>=least,what+': the page moved',info);ok(min(up,down)<3,what+': never turns round',info)
    ok(not(big>40 and big>.6*max(total,1)),what+': no jump',info);ok(not again,what+': not started again',info)
    ok(took<=520,what+': over in about 0.3s',info)
    if total>60:ok(len(mv)>=8,what+': a glide over many frames',info)
    return info
with sync_playwright() as p:
    b=getattr(p,ENG).launch()
    def ctx(ua,calm=False):
        kw={'viewport':{'width':W,'height':H},'has_touch':True,'user_agent':ua}
        if ENG=='chromium':kw['is_mobile']=True
        if calm:kw['reduced_motion']='reduce'
        c=b.new_context(**kw);c.route('**/script.google.com/**',lambda r:r.abort());c.add_init_script(FRAMES);pg=c.new_page();pg.goto(U);pg.wait_for_timeout(500);return c,pg
    def to(pg,sel):
        for _ in range(20):
            if pg.evaluate("s=>{const x=document.querySelector(s);return !!x&&x.getClientRects().length>0}",sel):return
            pg.evaluate("document.activeElement.blur()");pg.click('[data-next]:visible');pg.wait_for_timeout(900)
        raise Exception('not reached '+sel)
    EDGE="s=>{const x=document.querySelector(s),vv=visualViewport;return[x.getBoundingClientRect().bottom,(window.__ios?0:vv.offsetTop)+vv.height,document.body.classList.contains('kb'),scrollY]}"
    for name,ua,bar in (('iPhone',IPHONE,64),('Android',ANDROID,0)):
        c,pg=ctx(ua)
        # the nickname: no real name offered
        to(pg,'#nick');ok(pg.get_attribute('#nick','autocomplete')=='house-nickname','nickname autocomplete is house-nickname')
        # the country search with its list
        to(pg,'#area');pg.select_option('#area','Outside Israel');pg.wait_for_timeout(1300);pg.evaluate("window.__ys.splice(0)")
        pg.locator('#abroad').click();pg.evaluate(KB_ON,KH);pg.wait_for_timeout(1400);one_glide(pg,name+' country field, keyboard opens')
        s=pg.evaluate(EDGE,'#abroad');ok(s[2] and s[0]<=s[1]-bar-12+1,f'{name}: the country field ends above the covered strip ({bar}px)',s)
        pg.keyboard.type('por');pg.wait_for_timeout(1400);s=pg.evaluate(EDGE,'#abroad-b')
        ok(s[0]<=s[1]-bar-12+1,f'{name}: the list of countries ends above the covered strip ({bar}px)',s)
        if bar:ok(s[0]>s[1]-bar-12-90 or pg.evaluate("document.querySelector('#abroad').closest('.q').getBoundingClientRect().top")>=19,name+': and no higher than it needs',s)
        pg.keyboard.press('Enter');pg.wait_for_timeout(300);pg.evaluate(KB_ON,0);pg.wait_for_timeout(1400);pg.evaluate("window.__ys.splice(0)")
        # a long text that grows while typing: the line being written stays above the strip, and the page follows it gently
        to(pg,'#about');pg.locator('#about').click();pg.evaluate(KB_ON,KH);pg.wait_for_timeout(1400);pg.evaluate("window.__ys.splice(0)")
        worst=-1e9
        for i in range(16):
            pg.keyboard.type('Another line of the answer, written as a person would.');pg.keyboard.press('Enter');pg.wait_for_timeout(450)
            s=pg.evaluate(EDGE,'#about');worst=max(worst,s[0]-(s[1]-bar-12))
            ys=pg.evaluate("window.__ys.splice(0)");mv=moves(ys);big=max([abs(d) for _,d,_ in mv] or [0])
            ok(big<=40,f'{name}: line {i+1} of a growing text moves the page gently',round(big))
        ok(worst<=1,f'{name}: every new line of a growing text stays above the covered strip ({bar}px)',round(worst))
        # one more look at 1250ms: a push that comes late (the phone settling) is still put right
        y=pg.evaluate("scrollY");pg.evaluate("document.querySelector('#about').dispatchEvent(new InputEvent('input',{bubbles:true}))");pg.wait_for_timeout(1130)
        pg.evaluate("scrollBy({top:-70,behavior:'instant'})");pg.wait_for_timeout(500);ok(abs(pg.evaluate("scrollY")-y)<=2,name+': the check at 1250ms puts a late push right',[y,pg.evaluate("scrollY")])
        pg.evaluate("window.__ys.splice(0)")
        # the keyboard closes: the page is shorter, and glides to its place instead of dropping
        pg.evaluate("document.activeElement.blur()");pg.evaluate(KB_ON,0);pg.wait_for_timeout(1500);one_glide(pg,name+' keyboard closes after a long text',least=40)
        s=pg.evaluate("(()=>{const q=document.querySelector('#about').closest('.q').getBoundingClientRect(),n=document.querySelector('#nav').getBoundingClientRect();return[q.bottom,n.top,q.top,q.height,innerHeight,document.body.style.getPropertyValue('--hold')]})()")
        ok(s[0]<=s[1]-24+1 or s[3]>s[1]-24-20,name+': the question rests 24px clear of the Continue bar',s);ok(s[5]=='',name+': the lent length is given back',s)
        # chapter 8: the last step, with the keyboard of the step before it closed
        to(pg,'[name=ok2]');pg.wait_for_timeout(600)
        # a finger can only tap what is on the screen: the agreement is scrolled to by hand first
        pg.evaluate("dispatchEvent(new Event('touchmove'));document.querySelector('[name=ok2]').closest('label').scrollIntoView({block:'center',behavior:'instant'})");pg.wait_for_timeout(1400);pg.evaluate("window.__ys.splice(0)")
        pg.evaluate("document.querySelector('[name=ok2]').closest('label').click()");pg.wait_for_timeout(1400);one_glide(pg,name+' chapter 8, the last agreement')
        pg.evaluate("document.querySelector('[name=ok2]').closest('label').click()");pg.wait_for_timeout(1400);one_glide(pg,name+' chapter 8, the agreement taken back')
        c.close()
    # reduced motion: the move is instant
    c,pg=ctx(IPHONE,calm=True);to(pg,'#about');pg.evaluate("window.__ys.splice(0)");pg.locator('#about').click();pg.evaluate(KB_ON,KH);pg.wait_for_timeout(1400)
    mv=moves(pg.evaluate("window.__ys.splice(0)"));ok(len(mv)<=2,'reduced motion: the page is placed at once, not animated',len(mv));c.close()
    b.close()
os.makedirs('out',exist_ok=True);json.dump(out,open(f'out/bar-{ENG}-{SIZE}.json','w'),indent=1,ensure_ascii=False)
print('bar',ENG,SIZE,'checks',out['checks'],'fail',len(out['fail']))
for x in out['fail'][:14]:print('  FAIL',json.dumps(x,ensure_ascii=False)[:380])
