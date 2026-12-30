import subprocess,sys,json,datetime as dt,concurrent.futures as cf,urllib.request,io,time
subprocess.run([sys.executable,'-m','pip','install','-q','h5py'],check=True)
sys.path.insert(0,'prova');import archivia as a,grandine as g,numpy as np
from PIL import Image
U=dt.timezone.utc;R=dt.timezone(dt.timedelta(hours=1));X,Y=a.griglia();n=dt.datetime.now(U);print('ESITO ora',n)
i=lambda lo:round((lo-7.5)/13*(X.shape[1]-1));j=lambda la:round((49.5-la)/9*(X.shape[0]-1))
def una(t):
    try:z=a.immagine(t.strftime("%Y/%m/%d/OPERA/COMP/OPERA@%Y%m%dT%H%M@0@DBZH.tiff"),X,Y).astype(int)
    except Exception as e:return None
    y,x=j(44.82),i(13.93);z=np.where(z==255,-1,z*2);v=lambda r:int(z[y-r:y+r+1,x-r:x+r+1].max());w=lambda la,lo:int(z[j(la)-1:j(la)+2,i(lo)-1:i(lo)+2].max());return f"{t.astimezone(R):%H:%M} qui {int(z[y,x])} 3km {v(1)} 10km {v(5)} | mare O {w(44.8,13.5)} SO {w(44.55,13.6)} S {w(44.4,13.9)} Rov {w(45.08,13.64)}"
b=n.replace(second=0,microsecond=0)-dt.timedelta(minutes=n.minute%5+5)
with cf.ThreadPoolExecutor(6) as p:
    for r in p.map(una,[b-dt.timedelta(minutes=5*k) for k in range(36,-1,-1)]):print('ESITO',r)
S="https://iboikot.github.io/meteo-medulin/"
q=lambda f:urllib.request.urlopen(S+f+f"?t={time.time():.0f}",timeout=40).read()
m=json.loads(q("meta.json"))[0];print('ESITO meta',m['scaricato'],m['inizio'])
for f,nx,ny,lo,la,c in(('istria-meteo.png',36,36,(13.93-13)/2*35,(45.7-44.82)/1.5*35,1),('meteo.png',27,19,(13.93-7.5)*2,(49.5-44.82)*2,1)):
    A=np.asarray(Image.open(io.BytesIO(q(f))));A=A if A.ndim==2 else A[...,0];y,x=round(la),round(lo);print('ESITO',f,A.shape,[int(A[t*ny+y,c*nx+x]) for t in range(8,24)])
d=json.loads(q("adesso.json"))[0];print('ESITO adesso',d['misure'],[s for s in d['stazioni'] if s[0] in('Monte Kope','Faro di Porer','Pola aeroporto')])
