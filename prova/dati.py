import json,urllib.request,urllib.parse,time,base64,lzma,io
def g(u,d=None,t=120):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,data=d,headers={"User-Agent":"meteo-medulin"}),timeout=t) as f:return f.read()
        except Exception as e:
            print('riprovo',str(e)[:120],getattr(e,'read',lambda:b'')()[:200]);time.sleep(8*(k+1))
    return None
O={}
for m in('era5_land','era5'):
    r=g("https://archive-api.open-meteo.com/v1/archive?"+urllib.parse.urlencode(dict(latitude=44.82,longitude=13.93,start_date="1991-01-01",end_date="2026-10-31",models=m,daily="temperature_2m_max,temperature_2m_min,precipitation_sum",timezone="Europe/Rome",cell_selection="land"),safe=",:"))
    O[m]=json.loads(r) if r else None;print(m,bool(r))
r=g("https://tiles.maps.eox.at/wms?service=WMS&request=GetMap&version=1.1.1&layers=s2cloudless&styles=&format=image/jpeg&srs=EPSG:4326&bbox=13.80,44.74,14.02,44.90&width=2048&height=2100")
print('sat',r and len(r),r and r[:20]);O['sat']=base64.b64encode(r).decode() if r else None
z=base64.b64encode(lzma.compress(json.dumps(O).encode())).decode();print('LUNG',len(z))
for i in range(0,len(z),3000):print('B64 '+z[i:i+3000])
