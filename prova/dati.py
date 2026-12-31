import json,urllib.request,urllib.parse,base64,lzma
def g(u):
    try:return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"meteo-medulin"}),timeout=120).read().decode()
    except Exception as e:print("ESITO ERR",u[:90],repr(e)[:150])
R={}
q=lambda **k:urllib.parse.urlencode(k)
V="temperature_2m,dew_point_2m,precipitation,snowfall,wind_gusts_10m,wind_direction_10m,cloud_cover"
R["metar"]=g("https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=LDPL&data=tmpc&data=dwpc&data=sknt&data=drct&data=wxcodes&year1=2025&month1=11&day1=1&year2=2026&month2=12&day2=31&tz=UTC&format=onlycomma&latlon=no&missing=M&trace=T&direct=no&report_type=3&report_type=4")
R["d2"]=g("https://historical-forecast-api.open-meteo.com/v1/forecast?"+q(latitude=44.82,longitude=13.93,start_date="2025-11-01",end_date="2026-04-15",hourly=V,models="icon_d2",timezone="Europe/Rome"))
R["pula"]=g("https://historical-forecast-api.open-meteo.com/v1/forecast?"+q(latitude=44.894,longitude=13.922,start_date="2025-11-01",end_date="2026-04-15",hourly="temperature_2m",models="icon_d2",timezone="Europe/Rome"))
R["oggi"]=g("https://api.open-meteo.com/v1/forecast?"+q(latitude=44.82,longitude=13.93,past_days=14,forecast_days=7,hourly=V,daily="precipitation_sum,et0_fao_evapotranspiration,temperature_2m_min,temperature_2m_max,snowfall_sum",timezone="Europe/Rome"))
R["estate"]=g("https://archive-api.open-meteo.com/v1/archive?"+q(latitude=44.82,longitude=13.93,start_date="2026-05-01",end_date="2026-09-30",daily="precipitation_sum,et0_fao_evapotranspiration,temperature_2m_max",timezone="Europe/Rome"))
print("ESITO",{k:len(v or"") for k,v in R.items()})
z=base64.b64encode(lzma.compress(json.dumps(R).encode())).decode()
for i in range(0,len(z),3000):print("B64",z[i:i+3000])
