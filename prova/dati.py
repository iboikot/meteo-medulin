import json,urllib.request,urllib.parse
q=lambda **k:urllib.parse.urlencode(k)
for m in("ecmwf_ifs025","icon_eu","icon_global","gfs_global","meteofrance_arpege_europe","ukmo_global_deterministic_10km","gem_global"):
    try:
        j=json.load(urllib.request.urlopen("https://api.open-meteo.com/v1/forecast?"+q(latitude=44.82,longitude=13.93,forecast_days=9,daily="temperature_2m_min,wind_gusts_10m_max",models=m,timezone="Europe/Rome"),timeout=60))["daily"]
        print("ESITO",m,[(t[5:],a) for t,a in zip(j["time"],j["temperature_2m_min"])][4:])
    except Exception as e:print("ESITO",m,repr(e)[:80])
for m in("ecmwf_ifs025","gfs05"):
    try:
        j=json.load(urllib.request.urlopen("https://ensemble-api.open-meteo.com/v1/ensemble?"+q(latitude=44.82,longitude=13.93,forecast_days=9,hourly="temperature_2m",models=m,timezone="Europe/Rome"),timeout=60))["hourly"]
        T=j.pop("time");o={}
        for v in j.values():
            d={}
            for t,x in zip(T,v):
                if x is not None:d.setdefault(t[:10],[]).append(x)
            for k,x in d.items():o.setdefault(k,[]).append(min(x))
        print("ESITO ens",m,{k[5:]:(len(x),round(sorted(x)[len(x)//10],1),round(sorted(x)[len(x)//2],1),round(sorted(x)[len(x)*9//10],1),sum(y<0 for y in x)) for k,x in o.items()})
    except Exception as e:print("ESITO",m,repr(e)[:80])
