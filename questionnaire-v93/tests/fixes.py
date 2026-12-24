"""v93: the fixes that are not about position. Fonts and privacy, photos, the two-minute wait, Back and the House Code,
Hebrew direction, the request id, blocked storage, and what is sent compared with v92.
Usage: python3 fixes.py <chromium|webkit> [WxH]
The page runs on an invented address (http://v93.test) with its real rules and its real fetch; the receiver's address is answered
by a stand-in inside the test, and every other outside address is refused and reported. Nothing leaves the machine."""
import sys,json,os,io,re,mimetypes
from playwright.sync_api import sync_playwright
from PIL import Image
ENG=sys.argv[1];SIZE=sys.argv[2] if len(sys.argv)>2 else '1280x800';W,H=map(int,SIZE.split('x'))
ROOT=os.environ.get('V93_DIR',os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','questionnaire-v93'))
V92=os.environ.get('V92_FILE','')
out={'engine':ENG,'size':SIZE,'checks':0,'fail':[],'info':{}}
def ok(c,why,got=None):
    out['checks']+=1
    if not c:out['fail'].append({'why':why,'got':got})
def pic(w,h,fmt='JPEG',noise=False,exif=None,q=95):
    im=Image.effect_noise((w,h),90).convert('RGB') if noise else Image.new('RGB',(w,h),(120,40,60))
    if not noise:
        for x in range(0,w,max(1,w//8)):im.paste((230,180,110),(x,0,min(w,x+max(1,w//16)),h))
    b=io.BytesIO();kw={'quality':q} if fmt=='JPEG' else {'compress_level':1}
    if exif:
        e=Image.Exif();e[0x0112]=exif;kw['exif']=e
    im.save(b,fmt,**kw);return b.getvalue()
def padded(mb,w=3000,h=2000):
    """a real JPEG of exactly this size: picture data, then filler inside a comment block decoders skip"""
    d=pic(w,h);need=int(mb*1024*1024)-len(d);assert need>0;fill=b''
    while need>0:
        n=min(need,65533+4);n=max(n,4);fill+=b'\xff\xfe'+(n-2).to_bytes(2,'big')+b'\0'*(n-4);need-=n
    return d[:2]+fill+d[2:]
F=lambda name,data,mime='image/jpeg':{'name':name,'mimeType':mime,'buffer':data}
SMALL=[F(f'p{i}.jpg',pic(900,1200)) for i in range(4)]
FILL="""async(o)=>{const $=s=>document.querySelector(s),set=(s,v)=>{const e=$(s);e.value=v;e.dispatchEvent(new InputEvent('input',{bubbles:true,inputType:'insertText'}));e.dispatchEvent(new Event('change',{bubbles:true}))},
 pick=(n,v)=>{const x=$(`[name="${n}"][value="${v}"]`);if(!x.checked)x.click()},next=async()=>{document.activeElement.blur();$('#nav [data-next]').click();await new Promise(r=>setTimeout(r,900))};
 const ch=()=>+$('section.on').dataset.ch;
 const steps={1:()=>{pick('gender','Other');set('#own','Myself');set('#nick',o.nick||'Velvet');set('#dob-d','3');set('#dob-m','4');set('#dob-y','1990');set('#area','Outside Israel');
   if($('#abroad').tagName==='SELECT')set('#abroad','Portugal');else{set('#abroad','Portugal');$('#abroad').dispatchEvent(new Event('blur'));$('#abroad').dispatchEvent(new FocusEvent('focusout',{bubbles:true}))}},
  2:()=>{set('#email','guest@example.com');set('#phone','+972 50 000 0000');set('#tg','@guest');set('#social','https://example.com/guest')},
  3:()=>{pick('with','Yes');set('#w-email','friend@example.com');pick('w-who','Other');set('#w-own','A muse')},
  4:()=>{set('#about',o.about||'I am an invented guest, written only to test this form from end to end.');set('#past','Some, a while ago.')},
  5:()=>{pick('conn','Couples');pick('conn','Individuals');pick('content','Open chat');pick('content','Other');set('#content-own','Quiet corners');pick('events','Cocktails');pick('events','Workshops')},
  6:()=>{pick('warn','Yes');set('#warn-d','An invented story, long enough to pass the fifty character rule of this field.');set('#comfort','Clear words, kind people and time. Long enough to pass the fifty character rule.');set('#bounds','None to add.');set('#more','Nothing else.')},
  7:()=>{},8:()=>{}};
 for(let i=0;i<40&&ch()<o.to;i++){const c=ch();if(c>0)steps[c]();await new Promise(r=>setTimeout(r,60));if(c===7)return 7;await next();if(ch()===c&&document.querySelector('section.on .err:not(:empty)')&&!matchMedia('(width < 720px)').matches)return 'stuck '+c+': '+[...document.querySelectorAll('section.on .err')].map(x=>x.textContent).filter(Boolean).join(' | ')}
 return ch()}"""
with sync_playwright() as p:
    b=getattr(p,ENG).launch()
    def serve(route,root):
        u=route.request.url.split('?')[0];path=u.split('/',3)[3] if u.count('/')>=3 else ''
        if path.endswith('/') or path=='':path+='index.html'
        fp=os.path.join(root,path)
        if os.path.isfile(fp):route.fulfill(status=200,body=open(fp,'rb').read(),content_type=mimetypes.guess_type(fp)[0] or 'application/octet-stream')
        else:route.fulfill(status=404,body='')
    def ctx(mode='ok',storage=True,root=ROOT,v92=False):
        kw={'viewport':{'width':W,'height':H},'has_touch':W<720}
        if ENG=='chromium' and W<720:kw['is_mobile']=True
        c=b.new_context(**kw);c.sent=[];c.outside=[];c.mode=mode
        def recv(route):
            c.sent.append(route.request.post_data or '')
            m=c.mode
            if m=='never':return
            if m=='fail':return route.fulfill(status=200,headers={'Access-Control-Allow-Origin':'*'},content_type='application/json',body='{"ok":false}')
            route.fulfill(status=200,headers={'Access-Control-Allow-Origin':'*'},content_type='application/json',body='{"ok":true}')
        def other(route):
            u=route.request.url
            if u.startswith('http://v93.test/'):return serve(route,root)
            if u.startswith(('data:','blob:')):return route.continue_()
            c.outside.append(u);route.abort()
        c.route('**/*',other);c.route('**/script.google.com/**',recv)
        if not storage:c.add_init_script("for(const k of ['localStorage','sessionStorage'])Object.defineProperty(window,k,{get(){throw new DOMException('blocked','SecurityError')}})")
        pg=c.new_page();pg.errs=[];pg.on('pageerror',lambda e:pg.errs.append(str(e)));return c,pg
    BEGIN="[...document.querySelectorAll('[data-next]')].find(x=>x.getClientRects().length).click()"
    def start(pg):pg.goto('http://v93.test/');pg.wait_for_timeout(500);pg.evaluate(BEGIN);pg.wait_for_timeout(900)
    def to_photos(pg,**o):
        r=pg.evaluate(FILL,{'to':7,**o});ok(r==7,'filling reaches the photographs',r);pg.wait_for_timeout(300)
    def photos(pg,files=SMALL,wait=True):
        pg.set_input_files('[name=ph1]',files)
        if wait:pg.wait_for_function("document.querySelectorAll('.slot.has').length===4",timeout=60000)
    def to_send(pg):
        pg.evaluate("document.querySelector('#nav [data-next]').click()");pg.wait_for_timeout(1000)
        pg.evaluate("""()=>{const d=document.querySelector('#code');document.querySelector('.lnk').click();d.scrollTop=d.scrollHeight;d.dispatchEvent(new Event('scroll'))}""");pg.wait_for_timeout(300)
        pg.evaluate("document.querySelector('#code-ok').click()");pg.wait_for_timeout(500)
        pg.evaluate("for(const n of ['ok1','ok3']){const x=document.querySelector(`[name=${n}]`);if(!x.checked)x.click()}");pg.wait_for_timeout(200)
    send=lambda pg:pg.evaluate("document.querySelector('#nav [data-next]').click()")
    stepid=lambda pg:pg.evaluate("document.querySelector('section.on').dataset.ch")
    FAILT='Your request could not be sent just now. Your answers are kept here, so please try again in a moment.'

    # 1. a whole request: privacy, fonts, the id, what is sent
    c,pg=ctx();start(pg)
    fam=pg.evaluate("document.fonts.ready.then(()=>[...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family.replace(/\"/g,'')+' '+f.style+' '+f.weight))")
    ok(any(x.startswith('Bodoni Moda') for x in fam) and any(x.startswith('Instrument Sans') for x in fam),'both typefaces load from the site',fam)
    faces=pg.evaluate("[...document.fonts].map(f=>f.family.replace(/\"/g,'')+'|'+f.style+'|'+f.weight).filter((x,i,a)=>a.indexOf(x)===i).sort()")
    ok(faces==sorted(['Bodoni Moda|italic|400','Bodoni Moda|normal|400','Bodoni Moda|normal|500','Instrument Sans|normal|400','Instrument Sans|normal|500','Instrument Sans|normal|600']),'same weights and styles as v92',faces)
    ok(pg.evaluate("getComputedStyle(document.querySelector('section.on h2')).fontVariationSettings").replace("'",'"')=='"opsz" 11','optical size still set',None)
    src=open(os.path.join(ROOT,'index.html')).read();ok(not re.search(r'googleapis|gstatic|google-analytics|gtag|sentry',src),'no Google address in the page')
    to_photos(pg);photos(pg)
    ok(pg.evaluate("[...document.querySelectorAll('.slot input')].every(i=>i.files.length===0)"),'the file inputs keep no copy of the originals')
    ok(pg.evaluate("[...document.querySelectorAll('.slot img')].every(i=>i.src.startsWith('blob:'))"),'previews are shown from the reduced copies')
    d0=json.loads(pg.evaluate("localStorage.getItem('dh-questionnaire-v2')"));ok(isinstance(d0.get('id'),str) and len(d0['id'])>=32,'the draft holds a request id',d0.get('id'))
    ok(not any('data:image' in str(v) for v in d0.values()),'no photo in the draft')
    to_send(pg);ok(not c.sent and not c.outside,'nothing asked of any outside address before Send',c.outside[:3])
    c.mode='fail';send(pg);pg.wait_for_timeout(1500)
    ok(pg.evaluate("document.querySelector('#send-e').textContent")==FAILT and stepid(pg)=='8','a refused request shows the failure text')
    pg.reload();pg.wait_for_timeout(600)
    ok(json.loads(pg.evaluate("localStorage.getItem('dh-questionnaire-v2')")).get('id')==d0['id'],'the id survives a reload')
    pg.evaluate(BEGIN);pg.wait_for_timeout(900)
    for _ in range(12):
        if stepid(pg)=='7':break
        pg.evaluate("document.querySelector('#nav [data-next]').click()");pg.wait_for_timeout(900)
    ok(stepid(pg)=='7','after a reload the photographs are asked for again',stepid(pg));photos(pg);to_send(pg)
    c.mode='ok';send(pg);pg.wait_for_timeout(3000);pg.wait_for_function("document.querySelector('section.on').dataset.ch==='9'",timeout=15000)
    ok(len(c.sent)==2,'one request per Send',len(c.sent))
    a,bb=[json.loads(x) for x in c.sent]
    ok(a['id']==bb['id']==d0['id'],'the retry carries the same id, also after a reload',[a.get('id'),bb.get('id')])
    ok(list(bb.keys())==['id','nick','answers','photos'],'top-level fields',list(bb.keys()))
    ok(len(bb['photos'])==4 and all(x['data'].startswith('data:image/jpeg;base64,') for x in bb['photos']),'four JPEG photos are sent')
    area=[x for x in bb['answers'] if x['q']=='Where do you live?'];ok(len(area)==1 and area[0]['a']=='Outside Israel, Portugal' and not any('world' in x['q'] for x in bb['answers']),'the country travels inside the area answer',area)
    ok(pg.evaluate("localStorage.getItem('dh-questionnaire-v2')") is None,'the draft is gone after the request arrived')
    ok(not c.outside and not pg.errs,'no outside request, no page error',[c.outside[:3],pg.errs[:3]])
    out['info']['sent_bytes']=len(c.sent[1])
    # a new request gets a new id
    pg.goto('http://v93.test/');pg.wait_for_timeout(500);pg.evaluate(BEGIN);pg.wait_for_timeout(900);pg.evaluate("{const e=document.querySelector('#nick');e.value='Silk';e.dispatchEvent(new InputEvent('input',{bubbles:true}))}");pg.wait_for_timeout(200)
    d1=json.loads(pg.evaluate("localStorage.getItem('dh-questionnaire-v2')"));ok(d1.get('id') and d1['id']!=d0['id'],'a new request gets a new id',[d0['id'],d1.get('id')])
    v93sent=bb;c.close()
    # compared with v92: same chapters, same question titles, same answers
    if V92 and os.path.isfile(V92):
        import tempfile,shutil
        t=tempfile.mkdtemp();shutil.copy(V92,os.path.join(t,'index.html'))
        c,pg=ctx(root=t);start(pg);to_photos(pg);pg.set_input_files('[name=ph1]',SMALL);pg.wait_for_function("document.querySelectorAll('.slot.has').length===4");to_send(pg);send(pg)
        pg.wait_for_function("document.querySelector('section.on').dataset.ch==='9'",timeout=15000);old=json.loads(c.sent[0]);c.close()
        ok([(x['ch'],x['q']) for x in old['answers']]==[(x['ch'],x['q']) for x in v93sent['answers']],'chapter and question titles sent are the same as v92',None)
        ok(old['answers']==v93sent['answers'] and old['nick']==v93sent['nick'] and [x['label'] for x in old['photos']]==[x['label'] for x in v93sent['photos']],'answers and photo labels sent are the same as v92')
        ok(set(v93sent)-set(old)=={'id'},'the only new field is id',sorted(set(v93sent)^set(old)));out['info']['v92_compared']=True

    # 2. photos
    c,pg=ctx();start(pg);to_photos(pg)
    ok(pg.evaluate("document.querySelector('#ph-n').firstChild.textContent")=='JPEG or PNG, up to 20 MB each.','the size line',pg.evaluate("document.querySelector('#ph-n').firstChild.textContent"))
    err=lambda:pg.evaluate("document.querySelector('#ph-e').textContent")
    has=lambda:pg.evaluate("document.querySelectorAll('.slot.has').length")
    def choose(sel,files,n=None,t=90000):
        pg.evaluate("document.querySelector('#ph-e').dataset.t='';window.__m=new MutationObserver(()=>document.querySelector('#ph-e').dataset.t=1);window.__m.observe(document.querySelector('#ph-e'),{childList:true,characterData:true,subtree:true})")
        pg.set_input_files(sel,files)
        if n is not None:pg.wait_for_function(f"document.querySelectorAll('.slot.has').length==={n}",timeout=t)
        pg.wait_for_timeout(700)
    bad=F('note.jpg',b'this is a text file, renamed');choose('[name=ph1]',[bad])
    ok(err()=='Face: please choose a JPEG or PNG photo.' and has()==0,'a file that cannot be read is refused when chosen',[err(),has()])
    choose('[name=ph1]',[F('g.gif',b'GIF89a','image/gif')]);ok(err()=='Face: please choose a JPEG or PNG photo.' and has()==0,'a GIF is refused',err())
    choose('[name=ph1]',[SMALL[0]],1);first=pg.evaluate("document.querySelector('.slot img').src")
    choose('[name=ph1]',[bad]);ok(err()=='Face: please choose a JPEG or PNG photo.' and has()==1 and pg.evaluate("document.querySelector('.slot img').src")==first,'the frame keeps what it had',[err(),has()])
    choose('[name=ph1]',[F('big.jpg',padded(20.05))]);ok(err()=='Face: this photo is over 20 MB. Please choose a smaller one.' and has()==1,'just over 20 MB is refused with the new text',err())
    pg.evaluate("document.querySelector('#nav [data-next]').click()");pg.wait_for_timeout(900);ok(stepid(pg)=='7' and err()=='Please add all four photographs.','Continue is refused with fewer than four',[stepid(pg),err()])
    sizes={}
    for mb in (3,8,12,20):
        choose('[name=ph2]',[F(f'{mb}.jpg',padded(mb if mb<20 else 19.99))]);pg.wait_for_function("document.querySelectorAll('.slot')[1].classList.contains('has')",timeout=60000)
        r=pg.evaluate("(async()=>{const s=document.querySelectorAll('.slot')[1],i=s.querySelector('img');await i.decode();const b=await (await fetch(i.src)).blob();return[i.naturalWidth,i.naturalHeight,b.size,b.type,s.querySelector('input').files.length]})()")
        sizes[f'{mb} MB']=r[2];ok(max(r[0],r[1])==2000 and r[2]<=1.5*1024*1024 and r[3]=='image/jpeg' and r[4]==0 and err()=='',f'{mb} MB photo is accepted and reduced',r)
    # 48 megapixels, full of detail, so the first copy is over 1.5 MB and the quality has to come down
    big=next(d for d in (pic(8000,6000,noise=True,q=q) for q in (70,50,35,20)) if len(d)<20*1024*1024);choose('[name=ph3]',[F('48mp.jpg',big)]);pg.wait_for_function("document.querySelectorAll('.slot')[2].classList.contains('has')",timeout=120000)
    r=pg.evaluate("(async()=>{const i=document.querySelectorAll('.slot')[2].querySelector('img');await i.decode();const b=await (await fetch(i.src)).blob();return[i.naturalWidth,i.naturalHeight,b.size]})()")
    sizes['48 megapixels, noise (%.1f MB)'%(len(big)/1048576)]=r[2];ok(r[:2]==[2000,1500] and r[2]<=1.5*1024*1024,'48 megapixel photo is reduced to 2000px and under 1.5 MB',r)
    # upright: a JPEG stored on its side with the camera's turn mark
    side=pic(1200,800,exif=6);choose('[name=ph4]',[F('turned.jpg',side)]);pg.wait_for_function("document.querySelectorAll('.slot.has').length===4",timeout=60000)
    r=pg.evaluate("(async()=>{const i=document.querySelectorAll('.slot')[3].querySelector('img');await i.decode();return[i.naturalWidth,i.naturalHeight]})()")
    ok(r==[800,1200],'a turned photo stays upright',r)
    c.close()
    # four large ones at once: one at a time, Continue waits, nothing looks stuck for long
    c,pg=ctx();start(pg);to_photos(pg)
    pg.evaluate("window.__n=0;window.__max=0;const o=createImageBitmap;window.createImageBitmap=function(...a){__n++;__max=Math.max(__max,__n);return o.apply(this,a).finally(()=>__n--)};0")
    four=[F(f'l{i}.jpg',padded(12,4000,3000)) for i in range(4)]
    import time;t0=time.time();pg.set_input_files('[name=ph1]',four)
    pg.evaluate("document.querySelector('#nav [data-next]').click()");early=stepid(pg)
    ok(pg.evaluate("document.querySelectorAll('.slot.busy[aria-busy=true]').length")>=1,'frames being filled are marked while their photo is reduced')
    pg.wait_for_function("document.querySelector('section.on').dataset.ch==='8'",timeout=120000);dt=time.time()-t0
    ok(early=='7' and pg.evaluate("document.querySelectorAll('.slot.has').length")==4,'Continue waits for the copies, then moves on by itself',[early])
    ok(pg.evaluate("document.querySelectorAll('.slot.busy,.slot[aria-busy]').length")==0,'no frame stays marked')
    ok(pg.evaluate("window.__max")==1,'one photo is processed at a time',pg.evaluate("window.__max"));out['info']['four_12MB_seconds']=round(dt,1);out['info']['reduced_bytes']=sizes
    ok(not pg.errs,'no page error with photos',pg.errs[:3]);c.close()

    # 3. the receiver never answers
    c,pg=ctx(mode='never');start(pg);to_photos(pg);photos(pg);to_send(pg);pg.clock.install();send(pg);pg.wait_for_timeout(500)
    ok(pg.evaluate("document.querySelector('#next-t').textContent")=='Sending…' and pg.evaluate("document.querySelector('#nav [data-next]').disabled"),'Sending… while waiting')
    pg.clock.fast_forward(119000);pg.wait_for_timeout(300);ok(pg.evaluate("document.querySelector('#next-t').textContent")=='Sending…','still waiting just before two minutes')
    pg.clock.fast_forward(1500);pg.wait_for_timeout(500)
    s=pg.evaluate("[document.querySelector('#next-t').textContent,document.querySelector('#send-e').textContent,document.querySelector('#nav [data-next]').disabled,document.querySelectorAll('.slot.has').length,document.querySelector('#nick').value,!!localStorage.getItem('dh-questionnaire-v2')]")
    ok(s==['Send my request',FAILT,False,4,'Velvet',True],'after two minutes: failure text, the button wakes, answers and photos stay',s)
    c.mode='ok';send(pg);pg.clock.run_for(3000);pg.wait_for_function("document.querySelector('section.on').dataset.ch==='9'",timeout=15000)
    ok(len(c.sent)==2 and json.loads(c.sent[0])['id']==json.loads(c.sent[1])['id'] and len(json.loads(c.sent[1])['photos'])==4,'the second try is sent once, with the photos and the same id');c.close()

    # 4. Back while the House Code is open
    c,pg=ctx();start(pg);to_photos(pg);photos(pg);pg.evaluate("document.querySelector('#nav [data-next]').click()");pg.wait_for_timeout(1000)
    pg.evaluate("document.querySelector('.lnk').click()");pg.wait_for_timeout(400);ok(pg.evaluate("document.querySelector('#code').open"),'the House Code opens')
    pg.go_back();pg.wait_for_timeout(900);ok(not pg.evaluate("document.querySelector('#code').open") and stepid(pg)=='8','Back closes the House Code and chapter 8 stays',[stepid(pg)])
    n=pg.evaluate("history.length");pg.evaluate("document.querySelector('.lnk').click()");pg.wait_for_timeout(300);pg.evaluate("document.querySelector('#code [data-close]').click()");pg.wait_for_timeout(700)
    ok(not pg.evaluate("document.querySelector('#code').open") and stepid(pg)=='8' and not pg.evaluate("!!history.state?.code"),'closing it by its cross leaves no extra entry behind',[stepid(pg)])
    pg.evaluate("document.querySelector('.lnk').click()");pg.wait_for_timeout(300);pg.keyboard.press('Escape');pg.wait_for_timeout(700);ok(not pg.evaluate("document.querySelector('#code').open") and stepid(pg)=='8','Escape still closes it')
    if W<720:
        pg.go_back();pg.wait_for_timeout(1200);ok(stepid(pg)=='7','with the House Code closed, Back goes one step back as before',stepid(pg))
    ok(not pg.errs,'no page error',pg.errs[:3]);c.close()

    # 5. Hebrew runs right to left in the free-text fields; English is untouched
    c,pg=ctx();start(pg)
    ids=pg.evaluate("[...document.querySelectorAll('#f [dir=auto]')].map(x=>x.id).sort()");ok(ids==sorted(['nick','own','w-own','content-own','about','past','warn-d','comfort','bounds','more']),'dir=auto on the name, the own-words fields and the long texts',ids)
    r=pg.evaluate("""()=>[...document.querySelectorAll('#f [dir=auto]')].map(x=>{const g=()=>{const s=getComputedStyle(x);return s.direction+' '+s.textAlign};const e=g();x.value='Hello there.';const en=g();x.value='שלום לכולם.';const he=g();x.value='';return[x.id,e,en,he,x.matches(':dir(rtl)')]})""")
    ok(all(x[1].startswith('ltr') and x[2].startswith('ltr') and x[3].startswith('rtl') for x in r),'empty and English: left to right; Hebrew: right to left',r[:3])
    ok(pg.evaluate("[...document.querySelectorAll('#email,#phone,#social,#tg,#w-email,#abroad,#dob-d')].every(x=>!x.hasAttribute('dir'))"),'other fields are untouched');c.close()

    # 6. site storage is blocked: the form works to the end
    c,pg=ctx(storage=False);start(pg)
    pg.evaluate("{const e=document.querySelector('#nick');e.value='Silk';e.dispatchEvent(new InputEvent('input',{bubbles:true}))}");pg.wait_for_timeout(150)
    ok(not pg.evaluate("document.querySelector('#save').classList.contains('on')"),'with storage blocked nothing says the answers were saved')
    to_photos(pg);photos(pg);to_send(pg)
    ok(pg.evaluate("document.querySelector('[name=ok2]').checked"),'the House Code can be accepted without storage')
    send(pg);pg.wait_for_function("document.querySelector('section.on').dataset.ch==='9'",timeout=15000)
    ok(len(c.sent)==1 and len(json.loads(c.sent[0])['id'])>=32 and len(json.loads(c.sent[0])['answers'])>10 and not pg.errs,'with storage blocked the request is sent whole and no page error appears',pg.errs[:3]);c.close()
    # 7. a photo removed while its replacement is still being reduced stays removed
    c,pg=ctx();start(pg);to_photos(pg);photos(pg)
    pg.set_input_files('[name=ph1]',[F('late.jpg',padded(12,4000,3000))]);pg.evaluate("document.querySelector('.slot .del').click()")
    pg.wait_for_function("!document.querySelector('.slot.busy')",timeout=60000);pg.wait_for_timeout(300)
    r=pg.evaluate("(()=>{const s=document.querySelector('.slot');return[s.classList.contains('has'),!!s.ready,!!s.querySelector('img')]})()")
    ok(r==[False,False,False],'a frame emptied during the reduction stays empty',r);c.close()
    b.close()
os.makedirs('out',exist_ok=True);json.dump(out,open(f'out/fixes-{ENG}-{SIZE}.json','w'),indent=1,ensure_ascii=False)
print('fixes',ENG,SIZE,'checks',out['checks'],'fail',len(out['fail']),out['info'])
for x in out['fail']:print('  FAIL',json.dumps(x,ensure_ascii=False)[:500])
