import subprocess,http.server,threading,functools,base64,json,sys,time
from playwright.sync_api import sync_playwright
subprocess.run([sys.executable,'strumenti/adesso.py','sito'],check=True);print('ADESSO',open('sito/adesso.json').read())
for f in 'meteo.png istria-meteo.png nuvole.png istria-nuvole.png quota.png neve.png meta.json verifica.json'.split():subprocess.run(['curl','-sfo','sito/'+f,'https://iboikot.github.io/meteo-medulin/'+f],check=True)
subprocess.run(['cp','prova/pagina.html','sito/index.html'])
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a):pass
sv=http.server.ThreadingHTTPServer(('127.0.0.1',8126),functools.partial(Q,directory='sito'));threading.Thread(target=sv.serve_forever,daemon=True).start()
with sync_playwright() as p:
    for nome in sys.argv[1:]:
        try:
            b=getattr(p,nome).launch(**(dict(args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']) if nome=='chromium' else {}))
            c=b.new_context(viewport={'width':390,'height':780},device_scale_factor=1.5,timezone_id='Europe/Rome',locale='it-IT');g=c.new_page()
            peso=[0,0]
            def risp(r):
                if 'eumetsat' in r.url:peso[0]+=1;peso[1]+=int(r.headers.get('content-length') or 0)
            g.on('response',risp);g.on('pageerror',lambda e:print(nome,'E',e));g.on('console',lambda m:print(nome,'C',m.text[:500]) if m.type in('error','warning') and 'GPU stall' not in m.text else 0)
            g.goto('http://127.0.0.1:8126/index.html',wait_until='commit');g.wait_for_selector('#load',state='detached',timeout=150000)
            t=time.time();g.evaluate("document.querySelector('#bO').click()");g.wait_for_function("__m.RQ.length>0",timeout=90000);print(nome,'primo radar s',round(time.time()-t,1))
            g.wait_for_function("__m.RQ.length>9",timeout=120000);print(nome,'tutti s',round(time.time()-t,1),'richieste,byte',peso)
            g.evaluate("()=>{__m.ora.p=false;__m.ora.f=__m.RQ.length-1;__m.oraFrame();__m.panel();__m.draw();}")
            print(nome,'PANNELLO',json.dumps(g.inner_text('#side'),ensure_ascii=False),g.inner_text('#over'),g.evaluate("[__m.RQ.length,__m.RQ.map(r=>new Date(r.ms).toISOString().slice(11,16)).join()]"))
            g.screenshot(path=nome+'.jpg',type='jpeg',quality=60,timeout=120000);t=base64.b64encode(open(nome+'.jpg','rb').read()).decode()
            for i in range(0,len(t),4000):print(f'B64 {nome} {i//4000:04d} '+t[i:i+4000])
            if nome=='chromium':
                d=g.evaluate("(()=>{const r=__m.RQ[__m.RQ.length-1],u=r.d;let s='';for(let i=0;i<u.length;i+=4)s+=String.fromCharCode(u[i+1]?255:Math.min(254,u[i]));return [new Date(r.ms).toISOString(),btoa(s)]})()")
                import io,datetime as dt,urllib.request,h5py,numpy as np;from pyproj import Transformer
                T=dt.datetime.fromisoformat(d[0].replace('Z','+00:00'));f=h5py.File(io.BytesIO(urllib.request.urlopen(T.strftime('https://s3.r1.cloud.eumetsat.int/openradar-24h/%Y/%m/%d/OPERA/COMP/OPERA@%Y%m%dT%H%M@0@DBZH.h5')).read()));a=f['dataset1/data1/data'][()]
                X,Y=Transformer.from_crs('EPSG:4326','+proj=laea +lat_0=55 +lon_0=10 +x_0=1950000 +y_0=-2100000 +ellps=WGS84',always_xy=True).transform(*np.meshgrid(np.linspace(7.5,20.5,650),np.linspace(49.5,40.5,450)))
                v=a[(-Y/1000).astype(int).clip(0,4399),(X/1000).astype(int).clip(0,3799)];h=np.where(v==-9999000,255,np.where(v<0,0,np.clip(v*3,0,254)))
                m=np.frombuffer(base64.b64decode(d[1]),np.uint8).reshape(450,650).astype(float);k=(m<255)&(h<255)
                for dy in(-2,-1,0,1,2):print('SFAS',dy,[round(float(np.corrcoef(np.roll(m,(dy,dx),(0,1))[k],h[k])[0,1]),3) for dx in(-2,-1,0,1,2)])
                print('COPERTURA uguale',float(((m==255)==(h==255)).mean()))
            g.evaluate("document.querySelector('#rP').click()");f0=g.evaluate("__m.ora.f");g.evaluate("()=>{for(let i=0;i<60;i++)__m.oraStep(.033)}");print(nome,'ANIMA',f0,g.evaluate("__m.ora.f"))
            g.evaluate("document.querySelector('#bV').click()");g.wait_for_timeout(1500);g.evaluate("__m.panel();__m.draw()");g.screenshot(path='x.jpg',type='jpeg',quality=60,timeout=120000);X=base64.b64encode(open('x.jpg','rb').read()).decode();[print(f'B64 {nome}x {i//4000:04d} '+X[i:i+4000]) for i in range(0,len(X),4000)];print(nome,'USCITA',g.evaluate("[__m.ora===null,document.body.className,document.querySelector('#side').innerText.slice(0,18),document.querySelector('#bar').offsetHeight]"))
            b.close()
        except Exception as e:print(nome,'FALLITO',str(e)[:900])

import os;sys.stdout.flush();os._exit(0)
