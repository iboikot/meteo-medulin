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
O={}
for g,h0_,h1,R in(("2025/05/06",12,16,('hrgol','hrdeb')),("2026/07/21",5,9.5,('hrgol','hrdeb','hrpun','hrbil'))):
    t0=dt.datetime.strptime(g,"%Y/%m/%d").replace(tzinfo=dt.timezone.utc);T=[t0+dt.timedelta(hours=h0_,minutes=5*i) for i in range(int((h1-h0_)*12)+1)]
    for r in R:
        K={k.split('@')[1]:k for k in el(f"{g}/HR/{r}/PVOL/") if 'DBZH' in k}
        def una(t):
            k=K.get(t.strftime("%Y%m%dT%H%M"));b=k and get(k)
            if not b:return None
            try:return (*volume(b),len(b))
            except Exception as e:print('errore',k,repr(e)[:200]);return None
        with cf.ThreadPoolExecutor(5) as p:F=list(p.map(una,T))
        ok=[i for i,f in enumerate(F) if f];print('VOLUMI',g,r,len(K),len(ok),ok and F[ok[0]][2])
        if ok:O[f'{g} {r}']=dict(t=[int(T[i].timestamp()) for i in ok],mx=base64.b64encode(lzma.compress(np.clip(np.nan_to_num(np.stack([F[i][0] for i in ok]),nan=0)*3,0,255).astype('u1').tobytes(),preset=3)).decode(),top=base64.b64encode(lzma.compress(np.clip(np.stack([F[i][1] for i in ok])*12,0,255).astype('u1').tobytes(),preset=3)).decode())
print('INFO',sorted(info)[:12],len(info))
# composito del 21 luglio 2026, solo in h5
X,Y=a.griglia();T=[dt.datetime(2026,7,21,4,0,tzinfo=dt.timezone.utc)+dt.timedelta(minutes=10*i) for i in range(37)]
def comp(t):
    b=get(t.strftime("%Y/%m/%d/OPERA/COMP/OPERA@%Y%m%dT%H%M@0@DBZH.h5"))
    if not b:return None
    h=h5py.File(io.BytesIO(b));D=h['dataset1/data1'];q=dict(h['dataset1'].get('what',h['what']).attrs)|dict(D['what'].attrs);v=D['data'][()].astype(float)
    if t==T[0]:print('COMP',{k:S(x) for k,x in h['where'].attrs.items()},v.shape,q)
    ps=3800000/v.shape[1];z=v[np.clip((Y/ps).astype(int),0,v.shape[0]-1),np.clip((X/ps).astype(int),0,v.shape[1]-1)]
    no=z==float(q['nodata']);r=z*float(q['gain'])+float(q['offset']);r[z==float(q['undetect'])]=0;o=np.clip(r/2,0,250).round().astype('u1');o[no]=255;return o
with cf.ThreadPoolExecutor(4) as p:F=list(p.map(comp,T))
ok=[i for i,f in enumerate(F) if f is not None];print('COMPOSITI',len(ok));O['comp']=dict(t=[int(T[i].timestamp()) for i in ok],z=base64.b64encode(lzma.compress(np.stack([F[i] for i in ok]).tobytes(),preset=3)).decode())
z=base64.b64encode(lzma.compress(json.dumps(O).encode())).decode();print('LUNG',len(z))
for i in range(0,len(z),3000):print('B64 '+z[i:i+3000])
