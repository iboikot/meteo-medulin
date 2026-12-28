import sys,os,time,json
from playwright.sync_api import sync_playwright
n=sys.argv[1]
with sync_playwright() as p:
    b=getattr(p,n).launch(**(dict(args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']) if n=='chromium' else {}))
    g=b.new_context(viewport={'width':390,'height':780},timezone_id='Europe/Rome',locale='it-IT').new_page()
    g.add_init_script('window.__n=0;window.requestAnimationFrame=f=>setTimeout(()=>{window.__n++;const t=performance.now();f(t);window.__ms=performance.now()-t},2500)')
    g.on('pageerror',lambda e:print(n,'E',e));g.on('console',lambda m:print(n,'C',m.text[:300]) if m.type in('error','warning') and 'GPU stall' not in m.text else 0)
    U='https://iboikot.github.io/meteo-medulin/'
    def apri(q):
        g.goto(U+q,wait_until='commit');g.wait_for_selector('#load',state='detached',timeout=170000)
    J=g.evaluate
    apri('')
    print(n,'OGGI',J("[document.querySelector('#when').textContent,document.querySelector('#over').textContent,document.querySelector('#bE').hidden,document.querySelector('#bM').hidden]"))
    J("document.querySelector('#bE').click()");g.wait_for_timeout(6000);print(n,'MARE',J("[document.querySelector('#side').textContent.slice(0,260),document.querySelectorAll('#seaL span').length,[...document.querySelectorAll('#seaL span')].filter(e=>e.style.opacity==1).map(e=>e.textContent).join()]"))
    J("document.querySelector('#sx').click()");J("document.querySelector('#bM').click()");print(n,'ELENCO',J("[...document.querySelectorAll('.gg')].map(e=>e.textContent)"))
    J("[...document.querySelectorAll('.gg')].pop().click()");g.wait_for_url('**giorno=**');g.wait_for_selector('#load',state='detached',timeout=170000);g.wait_for_timeout(6000)
    print(n,'PASSATO',g.url[-20:],J("[document.body.className,document.title,document.querySelector('#mom').textContent,document.querySelector('#over').textContent,document.querySelector('#leg').textContent,document.querySelector('#leg').className,document.querySelector('#cap').textContent,document.querySelector('#ora0').textContent]"))
sys.stdout.flush();os._exit(0)
