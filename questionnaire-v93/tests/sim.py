"""v93: the owner's iPhone simulation (iphone-sim.html), which includes the phone's own scroll when a covered field is focused.
Usage: python3 sim.py <chromium|webkit> <WxH> <keyboard-visible height> <bar: 64 iPhone, 0 Android> <part: n name, c country, or chapters e.g. 1234567>
Serve the repo root first: python3 -m http.server 8093. A line ending in problems 0, or OK on every line, passes."""
import sys,json,os,urllib.parse
from playwright.sync_api import sync_playwright
ENG,SIZE,K,BAR,PART=sys.argv[1:6];W,H=SIZE.split('x')
BASE=os.environ.get('V93_URL','http://127.0.0.1:8093/questionnaire-v93/').rstrip('/')
ROOT=BASE.rsplit('/',1)[0]
IPHONE='Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1'
ANDROID='Mozilla/5.0 (Linux; Android 15; Pixel 9) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36'
with sync_playwright() as p:
    b=getattr(p,ENG).launch();c=b.new_context(viewport={'width':1000,'height':1000},has_touch=True,user_agent=IPHONE if BAR!='0' else ANDROID)
    c.route('**/script.google.com/**',lambda r:r.abort());got=[]
    def result(r):got.append(json.loads(urllib.parse.unquote(r.request.url.split('/RESULT/',1)[1])));r.fulfill(status=204)
    c.route('**/RESULT/**',result)
    pg=c.new_page();pg.goto(f'{BASE}/tests/iphone-sim.html?d={BASE[len(ROOT)+1:]}&w={W}&h={H}&k={K}&bar={BAR}&part={PART}')
    for _ in range(1500):
        if got:break
        pg.wait_for_timeout(100)
    b.close()
out=got[0] if got else ['timed out']
bad=[l for l in out if 'HIDDEN' in l or 'WRONG' in l or 'ERRORS' in l or 'timed out' in l or ('problems' in l and not l.rstrip().endswith('problems 0')) or '    at ' in l]
for l in out:
    if '"turns"' in l and 'problems' not in l:
        m=json.loads(l[l.index('{'):l.index('}')+1])
        if m['turns'] or m['starts']>1 or m['phoneMoved']:bad.append('NOT ONE MOVE: '+l)
print('sim',ENG,SIZE,'k',K,'bar',BAR,'part',PART,'lines',len(out),'fail',len(bad))
for l in (out if os.environ.get('V93_ALL') else bad):print('  ',l[:400])
