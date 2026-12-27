import urllib.parse,base64,datetime as dt,io,json,re,urllib.request,xml.etree.ElementTree as ET
import h5py,numpy as np
from PIL import Image
from pyproj import Transformer,CRS
S='https://s3.r1.cloud.eumetsat.int/openradar-24h/'
def get(u,h={}):
    r=urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'meteo-medulin',**h}),timeout=60);return r.read(),r.headers
now=dt.datetime.now(dt.timezone.utc);print('ORA',now.isoformat())
keys=[]
for d in(now-dt.timedelta(days=1),now):
    tok=''
    while True:
        x=get(S+'?list-type=2&prefix='+d.strftime('%Y/%m/%d/OPERA/COMP/')+tok)[0].decode();keys+=re.findall(r'<Key>(.*?)</Key><LastModified>(.*?)<.*?<Size>(\d+)<',x) or [(k,'','') for k in re.findall(r'<Key>(.*?)</Key>',x)]
        m=re.search(r'<NextContinuationToken>(.*?)<',x)
        if not m:break
        tok='&continuation-token='+urllib.parse.quote(m[1])
print('N',len(keys));[print('K',k) for k in keys[-8:]]
b,h=get(S+keys[-1][0],{'Origin':'https://iboikot.github.io','Range':'bytes=0-99'});print('CORS',h.get('Access-Control-Allow-Origin'),'len',len(b))
lon=np.linspace(7.5,20.5,650);lat=np.linspace(49.5,40.5,450);LO,LA=np.meshgrid(lon,lat);idx={}
def leggi(k):
    f=h5py.File(io.BytesIO(get(S+k)[0]),'r');w=f['where'].attrs;s=lambda v:v.decode() if isinstance(v,bytes) else v
    g=[n for n in f['dataset1'] if n.startswith('data')][0];D=f['dataset1'][g];wh={**dict(f['dataset1'].get('what',f['what']).attrs),**(dict(D['what'].attrs) if 'what' in D else {})};a=D['data'][()]
    if a.shape not in idx:
        T=Transformer.from_crs('EPSG:4326',CRS.from_proj4(s(w['projdef'])),always_xy=True);x0,y0=T.transform(float(w['UL_lon']),float(w['UL_lat']));x,y=T.transform(LO,LA)
        idx[a.shape]=(((y0-y)/float(w['yscale'])).astype(int).clip(0,a.shape[0]-1),((x-x0)/float(w['xscale'])).astype(int).clip(0,a.shape[1]-1));print('GEO',a.shape,a.dtype,s(w['projdef']),float(w['xscale']),{q:float(v) for q,v in wh.items() if q in('gain','offset','nodata','undetect')},s(wh.get('quantity','')))
    v=a[idx[a.shape]].astype(float);nd,un=float(wh['nodata']),float(wh['undetect']);out=v*float(wh['gain'])+float(wh['offset']);return out,v==nd,v==un
def manda(nome,im):
    o=io.BytesIO();Image.fromarray(im).save(o,'PNG',optimize=True);t=base64.b64encode(o.getvalue()).decode();print('LEN',nome,len(t))
    for i in range(0,len(t),4000):print(f'B64 {nome} {i//4000:04d} '+t[i:i+4000])
Z=[k[0] for k in keys if k[0].endswith('DBZH.h5')];R=[k[0] for k in keys if k[0].endswith('RATE.h5')];F=Z[::-1][:25:2][::-1]
fr=[]
for k in F:
    v,nd,un=leggi(k);fr.append(np.where(nd,255,np.where(un|(v<0),0,np.clip(v*3,1,254))).astype(np.uint8))
print('TEMPI',[re.search(r'@(\d+T\d+)',k)[1] for k in F]);manda('dbz',np.vstack(fr))
if R:
    v,nd,un=leggi(R[-1]);print('RATE',R[-1]);manda('rate',np.where(nd,255,np.where(un,0,np.clip(np.sqrt(np.maximum(v,0))*30,0,254))).astype(np.uint8))
r=ET.fromstring(get('https://vrijeme.hr/hrvatska1_n.xml')[0]);q=lambda e,t:(e.findtext('.//'+t) or '').strip();print('TERMIN',q(r,'Datum'),q(r,'Termin'))
print('STAZ',json.dumps([[q(g,t) for t in('GradIme','Lat','Lon','Temp','VjetarSmjer','VjetarBrzina','Vrijeme')]+[g.get('autom')] for g in r.iter('Grad') if 13<=float(q(g,'Lon') or 0)<=15.7 and float(q(g,'Lat') or 0)>43.9],ensure_ascii=False))
r=ET.fromstring(get('https://vrijeme.hr/more_n.xml')[0]);print('MARE',json.dumps([[c.text for c in p] for p in r.iter('Podatci')],ensure_ascii=False))
for g in('today','tomorrow'):
    r=ET.fromstring(get(f'https://meteo.hr/upozorenja/cap_hr_{g}.xml')[0]);n='{urn:oasis:names:tc:emergency:cap:1.2}'
    for i in r.iter(n+'info'):
        if i.findtext(n+'language')=='en':print('CAP',g,json.dumps([i.findtext(n+t) for t in('event','onset','expires','description')]+[a.findtext(n+'areaDesc') for a in i.iter(n+'area')]))
