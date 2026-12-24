"""v93, section 2: the country search. Usage: python3 country.py <chromium|webkit> <WxH> [shots]"""
import sys,json,os
from playwright.sync_api import sync_playwright
ENG,SIZE=sys.argv[1],sys.argv[2];W,H=map(int,SIZE.split('x'));SHOTS=len(sys.argv)>3
U=os.environ.get('V93_URL','http://127.0.0.1:8093/questionnaire-v93/')
KB_ON="(k)=>{const vv=visualViewport;window.__k=k;if(!window.__vvh){window.__vvh=1;if(/iPhone|iPod/.test(navigator.userAgent)){window.__ios=1;Object.defineProperty(vv,'offsetTop',{configurable:true,get:()=>window.__k?Math.min(scrollY,window.__k):0})}Object.defineProperty(vv,'height',{configurable:true,get:()=>innerHeight-(window.__k||0)})}vv.dispatchEvent(new Event('resize'))}"
ROWS="()=>[...document.querySelectorAll('#abroad-l li')].map(x=>x.textContent)"
out={'engine':ENG,'size':SIZE,'fail':[],'checks':0}
def ok(cond,why,got=None):
    out['checks']+=1
    if not cond:out['fail'].append({'why':why,'got':got})
with sync_playwright() as p:
    b=getattr(p,ENG).launch();errs=[]
    def ctx(tz):
        kw={'viewport':{'width':W,'height':H},'has_touch':W<720,'timezone_id':tz,'device_scale_factor':2}
        if ENG=='chromium' and W<720:kw['is_mobile']=True
        c=b.new_context(**kw);c.route('**/script.google.com/**',lambda r:r.abort());pg=c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)));return c,pg
    def to_area(pg):
        pg.goto(U);pg.wait_for_timeout(400);pg.click('[data-next]:visible');pg.wait_for_timeout(900)
        if W<720:pg.click('[data-next]:visible');pg.wait_for_timeout(900)
    def typ(pg,q):
        pg.fill('#abroad','');pg.type('#abroad',q);pg.wait_for_timeout(120);return pg.evaluate(ROWS)
    def shot(pg,n):
        if SHOTS:pg.wait_for_timeout(900);pg.screenshot(path=f'out/country-{W}-{n}.png')
    os.makedirs('out',exist_ok=True)
    c,pg=ctx('Europe/Lisbon');to_area(pg)
    ok(pg.evaluate("document.querySelector('.q.abroad').hidden"),'the country question shows before Outside Israel is chosen')
    pg.select_option('#area','Outside Israel');pg.wait_for_timeout(900)
    ok(pg.evaluate("!document.querySelector('.q.abroad').hidden&&document.activeElement.id!=='abroad'"),'Outside Israel: the search did not open quietly')
    a=pg.evaluate("(()=>{const i=document.querySelector('#abroad');return[i.getAttribute('role'),i.autocomplete,i.getAttribute('enterkeyhint'),i.getAttribute('autocorrect'),i.spellcheck,getComputedStyle(i).fontSize,i.placeholder,i.required]})()")
    ok(a==['combobox','country-name','done','off',False,'16px' if W<720 else '17px','Start typing a country',True],'field attributes (16px on phones, the size of the other fields from 720px)',a)
    pg.locator('#abroad').click();pg.wait_for_timeout(300)
    ok(pg.evaluate(ROWS)==['Portugal'],'Lisbon time zone suggests Portugal',pg.evaluate(ROWS));shot(pg,'1-empty')
    r=typ(pg,'por');ok(r==['Portugal','Singapore'],'por',r)
    ok(pg.evaluate("document.querySelector('#abroad-l mark').textContent")=='Por' and pg.evaluate("getComputedStyle(document.querySelector('#abroad-l mark')).color")==pg.evaluate("(()=>{const d=document.createElement('i');d.style.color='var(--brass)';document.body.append(d);const c=getComputedStyle(d).color;d.remove();return c})()"),'matching letters are brass')
    r=typ(pg,'uk');ok(r[:2]==['United Kingdom','Ukraine'],'uk',r)
    r=typ(pg,'פורטוגל');ok(r==['Portugal'],'Hebrew',r)
    r=typ(pg,'holland');ok(r==['Netherlands'],'holland',r)
    r=typ(pg,'curacao');ok(r==['Curaçao'],'curacao',r)
    r=typ(pg,'guinea bissau');ok(r==['Guinea-Bissau'],'hyphen ignored',r)
    r=typ(pg,'cote divoire');ok(len(r)==1,'apostrophe and accent ignored',r)
    for q,want in (('usa','United States'),('UAE','United Arab Emirates'),('england','United Kingdom'),('dubai','United Arab Emirates'),('america','United States')):
        r=typ(pg,q);ok(want in r[:1] or (q=='america' and want in r),'alias '+q,r[:3])
    r=typ(pg,'israel');ok(r==[] and not pg.evaluate("document.querySelector('#abroad-n').hidden"),'Israel gives no result',r)
    r=typ(pg,'xyz');ok(r==[] and pg.evaluate("document.querySelector('#abroad-n').textContent.trim()")=='No country by that name. Try another spelling.','xyz',r);shot(pg,'3-no-match')
    r=typ(pg,'a');n=len(r)
    g=pg.evaluate("(()=>{const u=document.querySelector('#abroad-l'),l=u.children[0].getBoundingClientRect();return[u.clientHeight,l.height,u.scrollHeight>u.clientHeight,getComputedStyle(u).overflowY,u.scrollTop]})()")
    ok(g[1]==48 and g[0]%48==0 and 3<=g[0]/48<=6 and g[2] and g[3]=='auto' and g[4]==0,'48px rows, three to six whole rows, own scroll',g)
    grp=pg.evaluate("(()=>{const f=s=>s.normalize('NFD').replace(/\\p{M}/gu,'').toLowerCase();return [...document.querySelectorAll('#abroad-l li')].map(x=>{const t=f(x.textContent);return t.startsWith('a')?0:/[ \\-.(]a/.test(t)||['United Arab Emirates','United States'].includes(x.textContent)?1:2})})()")
    ok(grp==sorted(grp),'order: start of name, start of a word (or of another name: Abu Dhabi, America), anywhere',grp[:40])
    r=typ(pg,'st');shot(pg,'2-typing')
    # keyboard and screen reader
    typ(pg,'por');pg.keyboard.press('ArrowDown');pg.keyboard.press('ArrowDown')
    s=pg.evaluate("(()=>{const i=document.querySelector('#abroad'),o=document.getElementById(i.getAttribute('aria-activedescendant'));return[i.getAttribute('aria-expanded'),i.getAttribute('aria-controls'),document.querySelector('#abroad-l').getAttribute('role'),o&&o.getAttribute('role'),o&&o.textContent,o&&o.getAttribute('aria-selected')]})()")
    ok(s[0]=='true' and s[1]=='abroad-l' and s[2]=='listbox' and s[3]=='option' and s[5]=='true','combobox state while open',s)
    pg.keyboard.press('Escape');ok(pg.evaluate("document.querySelector('#abroad-b').hidden&&document.querySelector('#abroad').getAttribute('aria-expanded')==='false'&&document.activeElement.id==='abroad'"),'Escape closes the list')
    typ(pg,'por');pg.keyboard.press('Enter');pg.wait_for_timeout(300)
    s=pg.evaluate("[document.querySelector('#abroad').value,document.querySelector('#abroad-v').value,document.querySelector('#abroad-b').hidden,document.activeElement.id]")
    ok(s[:3]==['Portugal','Portugal',True] and (s[3]!='abroad')==(W<720),'Enter chooses the top row and closes the list; on phones the keyboard too',s);shot(pg,'4-chosen')
    ok(pg.evaluate("document.querySelector('#abroad-x').getAttribute('aria-label')")=='Clear country' and not pg.evaluate("document.querySelector('#abroad-x').hidden"),'clear button')
    # the clear button with the keyboard open: focus stays, page still
    pg.locator('#abroad').click();pg.evaluate(KB_ON,round(H*.42) if W<720 else 0);pg.wait_for_timeout(1300);y=pg.evaluate("scrollY")
    bx=pg.locator('#abroad-x').bounding_box();pg.mouse.move(bx['x']+22,bx['y']+22);pg.mouse.down();pg.mouse.up();pg.wait_for_timeout(1300)
    s=pg.evaluate("(()=>{const b=document.querySelector('#abroad-b');return[document.activeElement.id,document.querySelector('#abroad').value,document.querySelector('#abroad-v').value,scrollY,b.hidden?null:b.getBoundingClientRect().bottom,(window.__ios?0:visualViewport.offsetTop)+visualViewport.height-12,document.body.classList.contains('kb')]})()")
    # the page stays still, unless the list that opens again would be cut off: then it moves just enough to show it
    ok(s[:3]==['abroad','',''] and (W>=720 or s[6]) and (abs(s[3]-y)<=1 or (s[4] is not None and abs(s[4]-s[5])<=1.5)),'clear: empties the field, keeps the focus and the keyboard, the page moves no more than the list needs',s+[y])
    # tap a row
    typ(pg,'neth');bx=pg.locator('#abroad-l li').first.bounding_box();pg.mouse.move(bx['x']+30,bx['y']+24);pg.mouse.down();pg.mouse.up();pg.wait_for_timeout(300)
    s=pg.evaluate("[document.querySelector('#abroad-v').value,document.querySelector('#abroad-b').hidden,document.activeElement.id]")
    ok(s[0]=='Netherlands' and s[1] and (s[2]!='abroad')==(W<720),'tap chooses and closes the list; on phones the keyboard too',s);pg.evaluate(KB_ON,0)
    # leaving the field: an exact name or a known other name is accepted, anything else is not
    for q,want in (('portugal','Portugal'),('Holland','Netherlands'),('UK','United Kingdom')):
        pg.locator('#abroad').click();pg.fill('#abroad',q);pg.evaluate("document.activeElement.blur()");pg.wait_for_timeout(200)
        s=pg.evaluate("[document.querySelector('#abroad').value,document.querySelector('#abroad-v').value]");ok(s==[want,want],'leaving with '+q,s)
    pg.locator('#abroad').click();pg.fill('#abroad','Portu');pg.evaluate("document.activeElement.blur()");pg.wait_for_timeout(300)
    s=pg.evaluate("[document.querySelector('#abroad').value,document.querySelector('#abroad-v').value,document.querySelector('#abroad-e').textContent]")
    ok(s==['Portu','','Please choose a country from the list.'],'unlisted text stays, is not saved, and the error shows',s)
    ok('Portu' not in (pg.evaluate("localStorage.getItem('dh-questionnaire-v2')") or ''),'unlisted text is not in the draft')
    # every code is the country's current two-letter code: the browser knows a name for each
    import re;codes=[x[:2] for x in re.search(r"const LANDS='([^']+)'",open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','index.html'),encoding='utf-8').read()).group(1).split('|')]
    bad=pg.evaluate("l=>{const d=new Intl.DisplayNames('en',{type:'region'});return l.filter(c=>{try{return d.of(c)===c}catch(_){return true}})}",codes)+([] if len(set(codes))==242 else ['count'])
    ok(not bad,'every country carries its current two-letter code',bad)
    # autofill: a name or a two-letter code, with no typing
    for q,want in (('Portugal','Portugal'),('PT','Portugal'),('us','United States'),('DE','Germany'),('vn','Vietnam'),('IL','')):
        pg.evaluate("v=>{const i=document.querySelector('#abroad');i.value=v;i.dispatchEvent(new Event('input',{bubbles:true}));i.dispatchEvent(new Event('change',{bubbles:true}))}",q);pg.wait_for_timeout(200)
        s=pg.evaluate("document.querySelector('#abroad-v').value");ok(s==want,'autofill '+q,s)
    pg.evaluate("v=>{const i=document.querySelector('#abroad');i.value=v;i.dispatchEvent(new Event('input',{bubbles:true}));i.dispatchEvent(new Event('change',{bubbles:true}))}",'Portugal')
    d=json.loads(pg.evaluate("localStorage.getItem('dh-questionnaire-v2')"));ok(d.get('abroad')=='Portugal' and d.get('area')=='Outside Israel','the draft keeps the listed name',{k:d.get(k) for k in('area','abroad')})
    pg.reload();pg.wait_for_timeout(600)
    s=pg.evaluate("[document.querySelector('#abroad').value,document.querySelector('#abroad-v').value,document.querySelector('#area').value]");ok(s==['Portugal','Portugal','Outside Israel'],'a saved draft loads',s)
    c.close()
    for tz,want in (('Asia/Jerusalem',[]),('UTC',[]),('America/New_York',['United States']),('Europe/London',['United Kingdom'])):
        c,pg=ctx(tz);to_area(pg);pg.select_option('#area','Outside Israel');pg.wait_for_timeout(500);pg.locator('#abroad').click();pg.wait_for_timeout(300)
        r=pg.evaluate(ROWS);ok(r==want,'time zone '+tz,r);c.close()
    out['errors']=errs;ok(not errs,'page errors',errs);b.close()
json.dump(out,open(f'out/country-{ENG}-{SIZE}.json','w'),indent=1,ensure_ascii=False)
print('country',ENG,SIZE,'checks',out['checks'],'fail',len(out['fail']))
for x in out['fail']:print('  FAIL',json.dumps(x,ensure_ascii=False)[:400])
