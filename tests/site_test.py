"""Browser checks for sparacioalessandro.com. Usage: python3 tests/site_test.py SITE_FOLDER OUTPUT_FOLDER
Outside addresses are blocked, so external links are listed but not opened."""
import sys,os,threading,http.server,functools
from playwright.sync_api import sync_playwright
ROOT,OUT=sys.argv[1],sys.argv[2]; os.makedirs(OUT,exist_ok=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=ROOT)); threading.Thread(target=srv.serve_forever,daemon=True).start()
U=f'http://127.0.0.1:{srv.server_port}/index.html'; ok=0; bad=[]
def t(n,c):
    global ok
    if c: ok+=1
    else: bad.append(n)
SHOW='()=>{document.querySelectorAll(".reveal").forEach(e=>{e.style.transition="none";e.classList.add("visible","active","in-view");e.style.opacity=1;e.style.transform="none"});document.querySelectorAll("img").forEach(i=>i.loading="eager")}'
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=['--no-sandbox'])
    for name,opt in {'d':dict(viewport={'width':1280,'height':900}),'m':dict(viewport={'width':375,'height':780},is_mobile=True,device_scale_factor=2)}.items():
        c=b.new_context(**opt); size=[0]; errs=[]; miss=[]
        c.route('**/*',lambda r:r.continue_() if '127.0.0.1' in r.request.url else r.abort())
        g=c.new_page(); g.on('pageerror',lambda e:errs.append(str(e)))
        def resp(r):
            if r.status>=400: miss.append(r.url)
            elif '127.0.0.1' in r.url:
                size[0]+=int(r.headers.get('content-length',0))
        g.on('response',resp); g.goto(U); g.wait_for_timeout(700)
        g.screenshot(path=f'{OUT}/{name}_top.jpg',type='jpeg',quality=75)
        g.evaluate(SHOW); g.wait_for_timeout(1500)
        t(name+' no script errors '+str(errs[:2]),not errs); t(name+' no missing files '+str(miss[:4]),not miss)
        w=g.evaluate('document.documentElement.scrollWidth'); t(f'{name} no sideways scroll ({w})',w<=opt['viewport']['width']+1)
        broken=g.evaluate('()=>[...document.images].filter(i=>i.src.includes("127.0.0.1")&&!(i.complete&&i.naturalWidth)).map(i=>i.src)'); t(name+' images load '+str(broken),not broken)
        for s in ('research','publications'):
            g.locator('#'+s).screenshot(path=f'{OUT}/{name}_{s}.jpg',type='jpeg',quality=70)
        print(name,'page weight KB',size[0]//1024)
        if name=='d':
            ids=g.evaluate('()=>{const a=[...document.querySelectorAll("[id]")].map(e=>e.id);return a.filter((x,i)=>a.indexOf(x)!==i)}'); t('no duplicate ids '+str(ids),not ids)
            dead=g.evaluate('()=>[...document.querySelectorAll("a[href^=\'#\']")].map(a=>a.getAttribute("href")).filter(h=>h.length>1&&!document.querySelector(h))'); t('in-page links have targets '+str(dead),not dead)
            loc=g.evaluate('()=>[...document.querySelectorAll("a[href^=\'/\']")].map(a=>a.getAttribute("href"))'); t('local files exist '+str(loc),all(os.path.exists(ROOT+h) for h in loc if h!='/'))
            nm=g.evaluate('()=>[...document.querySelectorAll("a,button,select,input")].filter(e=>!(e.getAttribute("aria-label")||e.innerText||e.textContent||(e.labels&&e.labels.length?"x":"")||"").trim()).map(e=>e.outerHTML.slice(0,90))'); t('controls have names '+str(nm[:3]),not nm)
            alt=g.evaluate('()=>[...document.images].filter(i=>!i.hasAttribute("alt")).length'); t('images have alt text',alt==0)
    b.close()
print(ok,'passed;',len(bad),'failed'); [print('  FAIL',x) for x in bad]; sys.exit(bool(bad))
