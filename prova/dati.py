import json,urllib.request,urllib.parse,time,base64,lzma,re
def g(u,t=120,n=4,raw=False):
    for k in range(n):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"meteo-medulin"}),timeout=t) as f:
                b=f.read();return b if raw else json.loads(b)
        except Exception as e:
            print('riprovo',u[:90],str(e)[:120],getattr(e,'read',lambda:b'')()[:200])
            if getattr(e,'code',0) in(400,403,404):return None
            time.sleep(8*(k+1))
for h in("https://s3.r1.cloud.eumetsat.int","https://s3.waw3-1.cloudferro.com"):
    for b in("openradar-24h","openradar-archive"):
        r=g(f"{h}/{b}/?list-type=2&max-keys=6&prefix=2026/07/21/",20,1,True);print('RADAR',h,b,r and r[:900])
        r=g(f"{h}/{b}/?list-type=2&max-keys=30&delimiter=/",20,1,True);print('RADAR radice',h,b,r and r[:1500])
P=[('Medulin',44.82,13.93),('Rovigno',45.08,13.70),('Pisino',45.24,13.94),('Parenzo',45.23,13.65),('Umago',45.43,13.57),('Mare SO',44.65,13.55)]
V="cape,lightning_potential,precipitation,weather_code,freezing_level_height,wind_gusts_10m,wind_speed_925hPa,wind_direction_925hPa,wind_speed_500hPa,wind_direction_500hPa"
O={}
for m in('icon_d2','icon_eu'):
    for y in(2023,2024,2025,2026):
        O[f'{m}{y}']=g("https://historical-forecast-api.open-meteo.com/v1/forecast?"+urllib.parse.urlencode(dict(latitude=",".join(str(p[1]) for p in P),longitude=",".join(str(p[2]) for p in P),models=m,start_date=f"{y}-04-01",end_date=f"{y}-10-31",hourly=V,timezone="Europe/Rome",wind_speed_unit="ms"),safe=",:"));print(m,y,bool(O[f'{m}{y}']));time.sleep(20)
V2=",".join(f"{v}_previous_day1" for v in("cape","precipitation","weather_code","lightning_potential"))
for y in(2024,2025,2026):
    O[f'p{y}']=g("https://previous-runs-api.open-meteo.com/v1/forecast?"+urllib.parse.urlencode(dict(latitude=",".join(str(p[1]) for p in P),longitude=",".join(str(p[2]) for p in P),models='icon_d2',start_date=f"{y}-04-01",end_date=f"{y}-10-31",hourly=V2,timezone="Europe/Rome"),safe=",:"));print('prec',y,bool(O[f'p{y}']));time.sleep(20)
z=base64.b64encode(lzma.compress(json.dumps(O).encode())).decode();print('LUNG',len(z))
for i in range(0,len(z),3000):print('B64 '+z[i:i+3000])
