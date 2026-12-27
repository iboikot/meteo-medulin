import sys,os,time,json
from playwright.sync_api import sync_playwright
n=sys.argv[1]
with sync_playwright() as p:
    b=getattr(p,n).launch(**(dict(args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']) if n=='chromium' else {}))
    g=b.new_context(viewport={'width':390,'height':780},timezone_id='Europe/Rome',locale='it-IT').new_page()
    g.add_init_script('window.__n=0;window.requestAnimationFrame=f=>setTimeout(()=>{window.__n++;const t=performance.now();f(t);window.__ms=performance.now()-t},2500)')
    g.on('pageerror',lambda e:print(n,'E',e));g.on('console',lambda m:print(n,'C',m.text[:300]) if m.type in('error','warning') and 'GPU stall' not in m.text else 0)
    g.goto('https://iboikot.github.io/meteo-medulin/',wait_until='commit');g.wait_for_selector('#load',state='detached',timeout=150000)
    print(n,'CARICATA',g.inner_text('#cred')[:60],g.evaluate("[...document.querySelectorAll('#views button')].map(b=>b.textContent+(b.hidden?'(nascosto)':'')).join('|')"))
    print(n,'NUOVO',g.evaluate("(async()=>[document.querySelectorAll('#views section').length,document.querySelector('#mom').innerText||document.querySelector('#mom').textContent,document.querySelector('#over').textContent,document.querySelector('#tc').width,document.querySelectorAll('#alL button').length,(await Promise.all(['icona.svg','icona-32.png','icona-180.png'].map(f=>fetch(f).then(r=>r.status)))).join()])()"))
    g.evaluate("document.querySelector('#bO').click()");g.wait_for_function("document.querySelector('#rT').max>9&&!document.querySelector('#side').innerText.includes('Carico')",timeout=240000)
    print(n,'ADESSO',json.dumps(g.inner_text('#side'),ensure_ascii=False)[:420],g.inner_text('#over'),g.evaluate("document.querySelector('#rT').max"))
    g.evaluate("document.querySelector('#sx').click()");g.wait_for_timeout(6000);print(n,'FOTOGRAMMI',g.evaluate('[__n,Math.round(__ms)]'));print(n,'CHIUSO',g.evaluate("[document.body.className,document.querySelector('#side').hidden,document.querySelector('#bar').offsetHeight]"),g.inner_text('#over')[:60])
sys.stdout.flush();os._exit(0)
