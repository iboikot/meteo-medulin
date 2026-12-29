import sys,io,base64,lzma,json,re,urllib.request,datetime as dt,concurrent.futures as cf,numpy as np
sys.path.insert(0,'prova');import archivia as a
B="https://s3.waw3-1.cloudferro.com/openradar-archive/";a.RADAR=B
X,Y=a.griglia();O={};U=dt.timezone.utc
def el(p):
    try:
        with urllib.request.urlopen(B+"?list-type=2&max-keys=1000&prefix="+p,timeout=60) as f:return re.findall(r"<Key>([^<]+)</Key><.*?<Size>(\d+)",f.read().decode())
    except Exception as e:print('ELENCO',p,e);return []
for g,h0,h1 in(("2024/07/22",11,16),("2025/05/06",11,16),("2026/07/21",4,10)):
    K=el(g+"/OPERA/");print('ELENCO',g,len(K),K[:3],sorted({re.sub(r'\d{8}T\d{4}','T',k.split('/')[-1]) for k,_ in K})[:20])
    t0=dt.datetime.strptime(g,"%Y/%m/%d").replace(tzinfo=U);T=[t0+dt.timedelta(hours=h0,minutes=10*i) for i in range((h1-h0)*6+1)]
    def una(t):
        try:return a.immagine(t.strftime("%Y/%m/%d/OPERA/COMP/OPERA@%Y%m%dT%H%M@0@DBZH.tiff"),X,Y)
        except Exception as e:print('manca',t,str(e)[:100]);return None
    with cf.ThreadPoolExecutor(6) as p:F=list(p.map(una,T))
    ok=[i for i,f in enumerate(F) if f is not None]
    if ok:
        A=np.stack([F[i] for i in ok]);print('RADAR',g,A.shape,A[A<255].max()/2);O[g]=dict(t=[int(T[i].timestamp()) for i in ok],z=base64.b64encode(lzma.compress(A.tobytes(),preset=3)).decode())
z=base64.b64encode(lzma.compress(json.dumps(O).encode())).decode();print('LUNG',len(z))
for i in range(0,len(z),3000):print('B64 '+z[i:i+3000])
