import json,urllib.request,urllib.parse,time,base64,lzma,io
def g(u,d=None,t=120):
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,data=d,headers={"User-Agent":"meteo-medulin"}),timeout=t) as f:return f.read()
        except Exception as e:
            print('riprovo',str(e)[:120],getattr(e,'read',lambda:b'')()[:200]);time.sleep(8*(k+1))
    return None
O={}
r=g("https://archive-api.open-meteo.com/v1/archive?"+urllib.parse.urlencode(dict(latitude=44.82,longitude=13.93,start_date="1991-01-01",end_date="2026-10-31",daily="temperature_2m_max,temperature_2m_min,apparent_temperature_max,precipitation_sum",timezone="Europe/Rome",cell_selection="land"),safe=",:"))
O['clima']=json.loads(r) if r else None
b="44.735,13.78,44.90,14.06"
q=f'[out:json][timeout:90];(way[natural=coastline]({b});nwr[natural=beach]({b});nwr[natural=bay]({b});nwr[leisure=swimming_area]({b}););out geom;'
r=None
for h in("https://overpass-api.de/api/interpreter","https://overpass.kumi.systems/api/interpreter"):
    r=r or g(h,urllib.parse.urlencode({'data':q}).encode())
O['osm']=json.loads(r) if r else None
print('clima',bool(O['clima']),'osm',O['osm'] and len(O['osm']['elements']))
z=base64.b64encode(lzma.compress(json.dumps(O).encode())).decode();print('LUNG',len(z))
for i in range(0,len(z),3000):print('B64 '+z[i:i+3000])
