import json,urllib.request,urllib.parse,time,base64,lzma
def g(b,n=4,**k):
    u=b+"?"+urllib.parse.urlencode(k)
    for i in range(n):
        try:return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"meteo-medulin"}),timeout=120))
        except Exception as e:er=repr(e)[:150]+(e.read()[:200].decode() if hasattr(e,"read") else "");time.sleep(12*(i+1))
    print("ESITO ERR",u[:140],er)
R={}
AQ="https://air-quality-api.open-meteo.com/v1/air-quality";V="pm10,pm2_5,dust,aerosol_optical_depth,european_aqi"
R["aq"]=g(AQ,latitude=44.82,longitude=13.93,hourly=V,start_date="2025-10-01",end_date="2026-12-31",timezone="GMT")
R["aq24"]=g(AQ,latitude=44.82,longitude=13.93,hourly=V,start_date="2024-03-15",end_date="2024-07-10",timezone="GMT")
R["aqf"]=g(AQ,latitude=44.82,longitude=13.93,hourly=V,past_days=2,forecast_days=5,timezone="GMT")
W="relative_humidity_2m,cloud_cover,cloud_cover_low,cloud_cover_mid,cloud_cover_high,precipitation,wind_direction_10m,wind_speed_10m,visibility"
R["wx"]=g("https://historical-forecast-api.open-meteo.com/v1/forecast",latitude=44.82,longitude=13.93,hourly=W,start_date="2025-10-01",end_date="2026-12-31",timezone="GMT")
R["vel"]=g("https://historical-forecast-api.open-meteo.com/v1/forecast",latitude="44.81,44.70",longitude="14.97,14.40",hourly="cloud_cover_low,relative_humidity_2m,snow_depth,temperature_2m",start_date="2025-10-01",end_date="2026-12-31",timezone="GMT")
R["for"]=g("https://api.open-meteo.com/v1/forecast",latitude="44.82,44.70,44.81",longitude="13.93,14.40,14.97",hourly=W+",snow_depth,snowfall",past_days=1,forecast_days=5,timezone="GMT")
print("ESITO",{k:(list(v) if isinstance(v,dict) else type(v).__name__) for k,v in R.items()})
try:
    m=urllib.request.urlopen("https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=LDPL&data=vsby&data=wxcodes&year1=2025&month1=10&day1=1&year2=2027&month2=1&day2=1&tz=UTC&format=onlycomma&latlon=no&missing=M&trace=T&direct=no&report_type=3&report_type=4",timeout=120).read().decode();R["metar"]=m
except Exception as e:print("ESITO metar",e)
z=base64.b64encode(lzma.compress(json.dumps(R).encode())).decode()
for i in range(0,len(z),3000):print("B64",z[i:i+3000])
