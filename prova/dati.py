import sys,io,base64,lzma,datetime as dt,concurrent.futures as cf,numpy as np
sys.path.insert(0,'prova');import archivia as a
X,Y=a.griglia();now=dt.datetime.now(dt.timezone.utc);t=now-dt.timedelta(minutes=now.minute%5+15,seconds=now.second,microseconds=now.microsecond)
T=[t-dt.timedelta(minutes=5*i) for i in range(280)][::-1]
def una(t):
    try:return a.immagine(t.strftime("%Y/%m/%d/OPERA/COMP/OPERA@%Y%m%dT%H%M@0@DBZH.tiff"),X,Y)
    except Exception as e:print('manca',t,e);return None
with cf.ThreadPoolExecutor(8) as p:F=list(p.map(una,T))
ok=[i for i,f in enumerate(F) if f is not None];A=np.stack([F[i] for i in ok]);print('RADAR',len(ok),T[0],T[-1])
z=base64.b64encode(lzma.compress(np.array([int(T[i].timestamp()) for i in ok],'<i8').tobytes()+A.tobytes(),preset=3)).decode();print('LUNG',len(z))
for i in range(0,len(z),3000):print('B64 '+z[i:i+3000])
