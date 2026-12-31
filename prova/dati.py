import subprocess,sys,json,re,datetime as dt,concurrent.futures as cf,urllib.request,urllib.parse,time
subprocess.run([sys.executable,'-m','pip','install','-q','h5py'],check=True)
sys.path.insert(0,'prova');import archivia as a,grandine as g,aggiorna as ag,numpy as np
U=dt.timezone.utc;R=dt.timezone(dt.timedelta(hours=1));X,Y=a.griglia();ny,nx=X.shape;n=dt.datetime.now(U)
glo,gla=np.meshgrid(np.linspace(7.5,20.5,nx),np.linspace(49.5,40.5,ny));q=np.hypot((glo-13.93)*78.9,(gla-44.82)*111.2)<=4;gq=np.hypot((g.GLO-13.93)*g.KX,(g.GLA-44.82)*g.KY)<=3
b=n.replace(second=0,microsecond=0)-dt.timedelta(minutes=n.minute%5+5);T=[t for t in(b-dt.timedelta(minutes=20*k) for k in range(40,-1,-1))]
def una(t):
    try:z=a.immagine(t.strftime("%Y/%m/%d/OPERA/COMP/OPERA@%Y%m%dT%H%M@0@DBZH.tiff"),X,Y).astype(float);z=np.where(z==255,-1,z*2);c=f"{np.median(z[q]):3.0f}/{z[q].max():3.0f}"
    except Exception:c='  -'
    f=g.immagine(t,radar={'hrgol':'Goli'});return f"{t.astimezone(R):%H:%M} mosaico {c} Goli "+(f"{np.median(f['mx'][gq]):.0f}/{f['mx'][gq].max():.0f}" if f else '-')
with cf.ThreadPoolExecutor(5) as p:
    for r in p.map(una,T):print('ESITO',r)
m=json.loads(urllib.request.urlopen(f"https://iboikot.github.io/meteo-medulin/meta.json?t={time.time():.0f}").read())[0];print('ESITO meta',m['scaricato'],m['inizio'],m.get('pioggia',{}).get('si'))
u="https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=LDPL&data=metar&year1=2026&month1=12&day1=30&year2=2027&month2=1&day2=1&tz=Etc/UTC&format=onlycomma&latlon=no&missing=M&trace=T&direct=no&report_type=3&report_type=4"
for l in g.scarica(u).decode().splitlines()[1:]:
    p=l.split(',',2)
    if p[1]>='2026-12-30 15':print('ESITO metar',p[1][11:],' '.join(x for x in p[2].split() if re.match(r'^(\+|-|VC)?(SH|TS)?(RA|DZ|SH)',x)))
h=json.loads(g.scarica("https://api.open-meteo.com/v1/forecast?"+urllib.parse.urlencode(dict(latitude=44.82,longitude=13.93,models=",".join(ag.MODELLI),hourly="precipitation",timezone="Europe/Rome",start_date="2026-12-30",end_date="2026-12-31"),safe=",")))["hourly"]
for i in range(18,48):print('ESITO mod',h['time'][i][8:13],[h[f'precipitation_{k}'][i] for k in ag.MODELLI])
