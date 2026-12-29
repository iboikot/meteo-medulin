import io,re,json,math,base64,lzma,subprocess,sys,time,datetime as dt,urllib.request,urllib.parse,concurrent.futures as cf
subprocess.run([sys.executable,'-m','pip','install','-q','h5py'],check=True)
import h5py,numpy as np
sys.path.insert(0,'prova');import archivia as a
from PIL import Image
B="https://s3.waw3-1.cloudferro.com/openradar-archive/"
def get(k,n=3):
    for i in range(n):
        try:
            with urllib.request.urlopen(B+urllib.parse.quote(k),timeout=60) as f:return f.read()
        except Exception as e:
            if getattr(e,'code',0)==404:return None
            time.sleep(3)
def el(p):
    with urllib.request.urlopen(B+"?list-type=2&max-keys=1000&prefix="+p,timeout=60) as f:return re.findall(r"<Key>([^<]+)</Key>",f.read().decode())
S=lambda x:x.decode() if isinstance(x,bytes) else x
LO=np.linspace(13,15,161);LA=np.linspace(45.7,44.2,168)   # circa 1 km
GLO,GLA=np.meshgrid(LO,LA);RE=6371.*4/3
info=set()
def volume(b):
    h=h5py.File(io.BytesIO(b));w=h['where'].attrs;lo0,la0,h0=float(w['lon']),float(w['lat']),float(w['height'])/1000
    x=(GLO-lo0)*111.32*np.cos(np.radians((GLA+la0)/2));y=(GLA-la0)*111.2;d=np.hypot(x,y);az=np.degrees(np.arctan2(x,y))%360
    Z=[]
    for n in h:
        if not n.startswith('dataset'):continue
        D=h[n];e=float(D['where'].attrs['elangle'])
        for m in D:
            if not m.startswith('data'):continue
            q=dict(h['what'].attrs)|dict(D['what'].attrs if 'what' in D else {})|dict(D[m]['what'].attrs)
            if S(q.get('quantity'))!='DBZH':continue
            v=D[m]['data'][()].astype(float);r=v*float(q['gain'])+float(q['offset']);r[(v==float(q['nodata']))|(v==float(q['undetect']))]=-40
            ww=D['where'].attrs;rs=float(ww['rscale'])/1000;r0=float(ww.get('rstart',0));sl=d/np.cos(np.radians(e));i=((sl-r0)/rs).astype(int);j=(az/360*r.shape[0]).astype(int)%r.shape[0]
            f=np.where(i<r.shape[1],r[j,np.minimum(i,r.shape[1]-1)],np.nan);hh=np.sqrt(sl**2+RE**2+2*sl*RE*np.sin(np.radians(e)))-RE+h0;Z.append((e,f,hh))
            info.add((round(lo0,3),round(la0,3),round(h0,2),e,r.shape,rs))
    Z.sort(key=lambda t:t[0]);mx=np.nanmax([f for _,f,_ in Z],0);top=np.zeros_like(mx)
    for k,(e,f,hh) in enumerate(Z):
        ok=np.nan_to_num(f,nan=-40)>=45;t=hh.copy()
        if k+1<len(Z):
            f2=np.nan_to_num(Z[k+1][1],nan=-40);t=np.where(f2<45,hh+(Z[k+1][2]-hh)*np.clip((f-45)/np.maximum(f-f2,1),0,.5),hh)
        top=np.where(ok,np.maximum(top,t),top)
    return mx,top
GG=[('2025-04-23', 2.77), ('2025-04-25', 2.32), ('2025-05-05', 2.76), ('2025-05-06', 2.48), ('2025-05-07', 2.4), ('2025-05-08', 2.12), ('2025-05-15', 2.78), ('2025-05-17', 1.93), ('2025-05-18', 2.31), ('2025-05-21', 2.87), ('2025-05-22', 2.87), ('2025-05-23', 2.31), ('2025-05-28', 3.05), ('2025-06-16', 3.89), ('2025-06-17', 3.56), ('2025-06-20', 3.9), ('2025-06-27', 4.31), ('2025-07-06', 4.12), ('2025-07-07', 3.75), ('2025-07-08', 3.27), ('2025-07-10', 2.79), ('2025-07-11', 3.0), ('2025-07-12', 3.33), ('2025-07-13', 3.77), ('2025-07-16', 3.97), ('2025-07-17', 3.83), ('2025-07-26', 3.85), ('2025-07-27', 3.65), ('2025-07-28', 3.33), ('2025-08-01', 3.47), ('2025-08-02', 3.52), ('2025-08-03', 3.19), ('2025-08-17', 3.77), ('2025-08-20', 3.92), ('2025-08-21', 3.79), ('2025-08-22', 3.47), ('2025-08-23', 3.33), ('2025-08-24', 3.24), ('2025-08-28', 4.28), ('2025-08-29', 4.03), ('2025-08-30', 3.21), ('2025-09-02', 3.74), ('2025-09-09', 3.87), ('2025-09-10', 3.95), ('2025-09-11', 3.54), ('2025-09-14', 3.53), ('2025-09-16', 3.79), ('2025-09-17', 3.42), ('2025-09-23', 3.51), ('2025-09-24', 3.3), ('2025-09-25', 2.72), ('2025-09-27', 2.84), ('2025-09-28', 2.72), ('2025-10-05', 2.58), ('2025-10-21', 2.71), ('2025-10-23', 3.06), ('2025-10-24', 2.28), ('2025-10-25', 2.36), ('2025-10-26', 2.44)]

import collections
B0=B
for z in("https://s3.waw3-1.cloudferro.com/openradar-24h/",):
    B=z;now=dt.datetime.now(dt.timezone.utc);print('ORA',now)
    for r in('hrgol','hrdeb','hrpun'):
        for d in(now,now-dt.timedelta(days=1)):
            K=el(d.strftime("%Y/%m/%d")+f"/HR/{r}/PVOL/");print('VIVO',d.date(),r,len(K),K[-1:] )
    with urllib.request.urlopen(B+"?list-type=2&max-keys=1000&prefix="+now.strftime("%Y/%m/%d")+"/HR/hrdeb/PVOL/") as f:
        L=re.findall(r"<Key>[^<]*@(\d{8}T\d{4})@[^<]*</Key><LastModified>([^<]+)",f.read().decode());print('RITARDO',L[-6:])
B=B0
POSTI=[('Medulin',13.93,44.82),('Pola',13.85,44.87),('Rovigno',13.66,45.08),('Pisino',13.94,45.24),('Parenzo',13.60,45.23),('Umago',13.53,45.43)]
def poh(d):return np.clip(-1.20231+1.00184*d-.17018*d*d+.01086*d**3,0,1)*(d>=1.65)*100
Q=[np.hypot((GLO-lo)*78.9,(GLA-la)*111.2)<=4 for _,lo,la in POSTI]
O={};t00=time.time()
for g,z0 in GG:
    if time.time()-t00>2300:print('TEMPO finito a',g);break
    try:K=[k for k in el(g.replace('-','/')+"/HR/hrgol/PVOL/") if 'DBZH' in k and k.split('@')[1][-1]=='0']
    except Exception as e:print('GIORNO',g,e);continue
    def una(k):
        b=get(k)
        try:mx,top=volume(b);p=poh(top-z0);return [k.split('@')[1][9:]]+[(round(float(p[q].max())),round(float(np.nanmax(mx[q])))) for q in Q]
        except Exception as e:return None
    with cf.ThreadPoolExecutor(8) as p:F=[f for f in p.map(una,K) if f]
    O[g]=F;print('GIORNO',g,z0,len(F),[(n,max((f[i+1][0],f[0]) for f in F),max(f[i+1][1] for f in F)) for i,(n,_,_) in enumerate(POSTI)] if F else '',flush=True)
z=base64.b64encode(lzma.compress(json.dumps(O).encode())).decode();print('LUNG',len(z))
for i in range(0,len(z),3000):print('B64 '+z[i:i+3000])
