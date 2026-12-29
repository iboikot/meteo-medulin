import json,urllib.request,urllib.parse,time,base64,lzma,pathlib,sys
sys.path.insert(0,'prova')
def g(u,t=120):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"meteo-medulin"}),timeout=t) as f:return json.loads(f.read())
        except Exception as e:
            print('riprovo',str(e)[:120],getattr(e,'read',lambda:b'')()[:200]);time.sleep(8*(k+1))
O={}
H="https://historical-forecast-api.open-meteo.com/v1/forecast?"
for m in('icon_d2','icon_eu'):
    for y in(2024,2025,2026):
        O[f'{m}{y}']=g(H+urllib.parse.urlencode(dict(latitude=44.82,longitude=13.93,models=m,start_date=f"{y}-06-01",end_date=f"{y}-08-31",daily="temperature_2m_max,temperature_2m_min",timezone="Europe/Rome")))
P=dict(latitude=44.82,longitude=13.93,start_date="2026-07-30",end_date="2026-08-03",timezone="Europe/Rome")
for m in('icon_d2','icon_eu'):O['h_'+m]=g(H+urllib.parse.urlencode({**P,'models':m,'hourly':"temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,wind_direction_10m,wind_gusts_10m,cloud_cover,precipitation"}))
O['uv']=g("https://air-quality-api.open-meteo.com/v1/air-quality?"+urllib.parse.urlencode({**P,'hourly':"uv_index,uv_index_clear_sky"}))
print({k:bool(v) for k,v in O.items()})
S=pathlib.Path('/tmp/s');S.mkdir()
import aggiorna
try:aggiorna.main(S)
except SystemExit as e:print('FERMO',e)
O['f']={f.name:base64.b64encode(f.read_bytes()).decode() for f in S.iterdir()};print({k:len(v) for k,v in O['f'].items()})
z=base64.b64encode(lzma.compress(json.dumps(O).encode())).decode();print('LUNG',len(z))
for i in range(0,len(z),3000):print('B64 '+z[i:i+3000])
