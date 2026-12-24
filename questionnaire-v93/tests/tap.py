"""The owner's tap test (taptest.js, taprun.html): every control of every step is tapped while the keyboard is open.
Usage: python3 tap.py <chromium|webkit> <WxHxVisibleHeightWithKeyboard,...>      e.g. 402x728x432
The page is served from the repository by the test itself on an invented address; nothing leaves the machine."""
import sys,json,os,mimetypes
from playwright.sync_api import sync_playwright
ENG=sys.argv[1];JOBS=sys.argv[2].split(',')
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(os.environ.get('V93_DIR',os.path.join(HERE,'..','..','questionnaire-v93')).rstrip('/'))
def serve(route):
    u=route.request.url
    if not u.startswith('http://v93.test/'):return route.abort()
    path=u.split('?')[0].split('/',3)[3]
    if path.endswith('/') or path=='':path+='index.html'
    fp=os.path.join(HERE if path in('taprun.html','taptest.js') else ROOT,path)
    if os.path.isfile(fp):route.fulfill(status=200,body=open(fp,'rb').read(),content_type=mimetypes.guess_type(fp)[0] or 'application/octet-stream')
    else:route.fulfill(status=404,body='')
with sync_playwright() as p:
    b=getattr(p,ENG).launch();c=b.new_context(viewport={'width':500,'height':1000},has_touch=True);c.route('**/*',serve)
    pg=c.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto('http://v93.test/taprun.html?j='+','.join('questionnaire-v93x'+j for j in JOBS))
    pg.wait_for_function('window.OUT.done',timeout=1500000)
    out=pg.evaluate('window.OUT');out['errors']=errs;b.close()
os.makedirs(os.path.join(HERE,'out'),exist_ok=True);json.dump(out,open(os.path.join(HERE,'out',f'tap-{ENG}-{JOBS[0]}.json'),'w'),indent=1,ensure_ascii=False)
for k,v in out.items():
    if isinstance(v,dict):print('tap',ENG,k,'ended',v['end'],'taps',v['taps'],'fields',v['fields'],'bugs',len(v['bugs']));[print('   ',x) for x in v['bugs'][:15]]
    elif k!='done':print('tap',ENG,k,str(v)[:500])
