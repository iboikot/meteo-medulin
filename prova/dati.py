import subprocess,sys,json,re,io,math,datetime as dt,concurrent.futures as cf,urllib.request,urllib.parse,collections,time
subprocess.run([sys.executable,'-m','pip','install','-q','h5py'],check=True)
sys.path.insert(0,'prova');import grandine as g,archivia as a,numpy as np,h5py
U=dt.timezone.utc;AR="https://s3.waw3-1.cloudferro.com/openradar-archive/";APT=(13.922,44.894)
X,Y=a.griglia();ny,nx=X.shape;ix=round((APT[0]-7.5)/13*(nx-1));iy=round((49.5-APT[1])/9*(ny-1))
u="https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=LDPL&data=metar&year1=2026&month1=9&day1=1&year2=2026&month2=12&day2=31&tz=Etc/UTC&format=onlycomma&latlon=no&missing=M&trace=T&direct=no&report_type=3&report_type=4"
r=g.scarica(u).decode().splitlines();print('ESITO metar',len(r),r[1][:120])
M={}
for l in r[1:]:
    p=l.split(',',2)
    try:t=dt.datetime.strptime(p[1],'%Y-%m-%d %H:%M').replace(tzinfo=U)
    except Exception:continue
    c=p[2].split(' RMK')[0];pi=re.search(r'\s(\+|-|)(SH|TS|FZ)?(RA|DZ|RADZ|DZRA|TSRA|SHRA)\S*(?=\s)',c+' ');M[t]=0 if not pi else 2 if pi.group(1)!='-' else 1
D=collections.Counter(t.date() for t,v in M.items() if v);print('ESITO giorni di pioggia',len(D))
def el(p):
    try:return re.findall(r"<Key>([^<]+)</Key>",g.scarica(AR+"?list-type=2&max-keys=1000&prefix="+urllib.parse.quote(p)).decode())
    except Exception:return []
def basso(b):  # massimo sotto i 2,5 km e su tutta la colonna, vicino all'aeroporto
    h=h5py.File(io.BytesIO(b));w=h['where'].attrs;lo0,la0,h0=float(w['lon']),float(w['lat']),float(w['height'])/1000
    x=(g.GLO-lo0)*111.32*np.cos(np.radians((g.GLA+la0)/2));y=(g.GLA-la0)*111.2;d=np.hypot(x,y);az=np.degrees(np.arctan2(x,y))%360;L=np.full(d.shape,-40.);C=L.copy()
    for n in h:
        if not n.startswith('dataset'):continue
        G=h[n];e=np.radians(float(G['where'].attrs['elangle']))
        for m in G:
            if not m.startswith('data'):continue
            q={**dict(h['what'].attrs),**(dict(G['what'].attrs) if 'what' in G else {}),**dict(G[m]['what'].attrs)}
            if q.get('quantity') not in(b'DBZH','DBZH'):continue
            v=G[m]['data'][()].astype(float);z=v*float(q['gain'])+float(q['offset']);z[(v==float(q['nodata']))|(v==float(q['undetect']))]=-40
            s=d/np.cos(e);i=(s/(float(G['where'].attrs['rscale'])/1000)).astype(int);j=(az/360*z.shape[0]).astype(int)%z.shape[0];f=np.where(i<z.shape[1],z[j,np.clip(i,0,z.shape[1]-1)],-40)
            hh=np.sqrt(s**2+g.R43**2+2*s*g.R43*np.sin(e))-g.R43+h0;C=np.maximum(C,f);L=np.where(hh<2.5,np.maximum(L,f),L)
    return L,C
q=np.hypot((g.GLO-APT[0])*g.KX,(g.GLA-APT[1])*g.KY)<=2
def comp(t):
    s=t.strftime("%Y/%m/%d/OPERA/COMP/OPERA@%Y%m%dT%H%M@0@DBZH.h5");b=g.scarica(AR+urllib.parse.quote(s))
    if not b:return None
    h=h5py.File(io.BytesIO(b));K=h['dataset1/data1'];o={**dict(h['what'].attrs),**(dict(h['dataset1/what'].attrs) if 'what' in h['dataset1'] else {}),**dict(K['what'].attrs)};D_=K['data'];ps=3800000/D_.shape[1]
    v=D_[()][int(Y[iy,ix]/ps)-1:int(Y[iy,ix]/ps)+2,int(X[iy,ix]/ps)-1:int(X[iy,ix]/ps)+2].astype(float);z=v*float(o['gain'])+float(o['offset']);z[(v==float(o['nodata']))|(v==float(o['undetect']))]=-40;return float(z.max()),float(np.median(z))
def uno(t):
    t5=t.replace(second=0)-dt.timedelta(minutes=t.minute%5);K=GK.get(t5.strftime('%Y%m%dT%H%M'))
    try:
        b=K and g.scarica(AR+urllib.parse.quote(K));L,C=basso(b) if b else (None,None);c=comp(t5)
        return dict(t=t.isoformat(),m=M[t],g=None if L is None else [round(float(x),1) for x in(np.median(L[q]),L[q].max(),np.median(C[q]),C[q].max())],c=c)
    except Exception as e:print('  err',t,repr(e)[:120]);return None
O=[];t0=time.time()
for giorno,n in sorted(D.items(),key=lambda x:-x[1]):
    if n<3 or time.time()-t0>1500 or len({o['t'][:10] for o in O})>=25:break
    KK=[k for k in el(f"{giorno:%Y/%m/%d}/HR/hrgol/PVOL/") if 'DBZH' in k];GK={k.split('@')[1]:k for k in KK}
    if len(KK)<100:continue
    with cf.ThreadPoolExecutor(6) as p:F=[x for x in p.map(uno,sorted(t for t in M if t.date()==giorno)) if x and x['g']]
    O+=F;print('ESITO',giorno,'metar pioggia',n,'letti',len(F),'con mosaico',sum(x['c'] is not None for x in F),flush=True)
for nome,f in(('Goli basso mediana',lambda o:o['g'][0]),('Goli basso max',lambda o:o['g'][1]),('Goli colonna mediana',lambda o:o['g'][2]),('mosaico max',lambda o:o['c'][0]),('mosaico mediana',lambda o:o['c'][1])):
    S=[o for o in O if o['c'] is not None]
    for s in(5,8,10,12,15,18,20):
        h=sum(f(o)>=s and o['m']>0 for o in S);m=sum(f(o)<s and o['m']>0 for o in S);fa=sum(f(o)>=s and o['m']==0 for o in S);print('ESITO',nome,s,'dBZ viste %d/%d = %.0f%%'%(h,h+m,100*h/max(1,h+m)),'a vuoto %.0f%%'%(100*fa/max(1,fa+h)),'CSI %.2f'%(h/max(1,h+m+fa)))
J=json.dumps(O)
for i in range(0,len(J),3000):print('PEZZO '+J[i:i+3000].replace(' ','~'))
