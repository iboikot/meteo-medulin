import urllib.request,urllib.error,re,datetime as dt,io,tifffile
S='https://s3.r1.cloud.eumetsat.int/openradar-24h/'
def req(u,m='GET',**h):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,method=m,headers={'User-Agent':'Mozilla/5.0','Origin':'https://iboikot.github.io',**h}),timeout=60);return r.status,dict(r.headers),r.read()
    except urllib.error.HTTPError as e:return e.code,dict(e.headers),b''
c=lambda h:{k:v for k,v in h.items() if k.lower().startswith('access-control') or k.lower() in('cache-control','age','last-modified','content-length','content-range')}
now=dt.datetime.now(dt.timezone.utc);print('ORA',now)
for u in('https://vrijeme.hr/hrvatska1_n.xml','https://vrijeme.hr/more_n.xml','https://meteo.hr/upozorenja/cap_hr_today.xml'):
    s,h,b=req(u);print('DHMZ',u,s,c(h))
p=now.strftime('%Y/%m/%d/OPERA/COMP/');s,h,b=req(S+'?list-type=2&prefix='+p+'&start-after='+p+'OPERA@'+(now-dt.timedelta(minutes=130)).strftime('%Y%m%dT%H%M'));print('LISTA',s,c(h))
k=[x for x in re.findall(r'<Key>(.*?)</Key>',b.decode()) if x.endswith('DBZH.tiff')];print(len(k),k[-1]);u=S+k[-1]
for a in(u,u.replace('@','%40')):print('GET',req(a,Range='bytes=0-99')[:2] and c(req(a,Range='bytes=0-99')[1]))
s,h,_=req(u,'OPTIONS',**{'Access-Control-Request-Method':'GET','Access-Control-Request-Headers':'range'});print('PREFLIGHT',s,c(h))
print('404?',req(S+p+'OPERA@20301227T1200@0@DBZH.tiff')[0:2])
s,h,b=req(u);t=tifffile.TiffFile(io.BytesIO(b))
for i,g in enumerate(t.pages):print('IFD',i,g.shape,g.dtype,g.compression,g.predictor,g.tilewidth,g.tilelength,g.planarconfig,sum(g.databytecounts))
for q in t.pages[0].tags.values():print('TAG',q.name,str(q.value)[:400])
