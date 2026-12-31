import json,urllib.request,urllib.parse,time,datetime as dt
def g(u,n=3):
    for k in range(n):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"meteo-medulin"}),timeout=90) as f:return f.read()
        except Exception as e:er=repr(e)[:200];time.sleep(4)
    print("ESITO ERR",u[:110],er)
R={}
b=g("https://www.ioc-sealevelmonitoring.org/service.php?query=stationlist&showall=a&format=json")
st=[]
if b:
    try:
        L=json.loads(b);print("ESITO stazioni",len(L),str(L[0])[:300])
        for s in L:
            try:la,lo=float(s.get("Lat",s.get("lat"))),float(s.get("Lon",s.get("lon")))
            except:continue
            if 43<la<46 and 12<lo<16.6:st.append(s);print("ESITO st",json.dumps(s)[:400])
    except Exception as e:print("ESITO lista",e,b[:300])
T=dt.datetime.utcnow()
for s in {(x.get("Code") or x.get("code")) for x in st}:
    D=[]
    for k in range(3):
        a=T-dt.timedelta(days=30*(k+1));z=T-dt.timedelta(days=30*k)
        b=g(f"https://www.ioc-sealevelmonitoring.org/service.php?query=data&code={s}&timestart={a:%Y-%m-%d}&timestop={z:%Y-%m-%dT%H:%M}&format=json",2)
        try:D+=json.loads(b)
        except Exception as e:print("ESITO dati",s,k,repr(e)[:80],(b or b'')[:120])
        time.sleep(1)
    H={}
    for r in D:
        t=r["stime"].strip();
        H.setdefault((r["sensor"],t[:13]),[]).append((abs(int(t[14:16])),r["slevel"]))
    # valore vicino all'ora esatta (primi 6 minuti)
    o={}
    for (se,t),v in H.items():
        q=sorted(x[1] for x in v if x[0]<=6)
        if q:o.setdefault(se,{})[t]=round(q[len(q)//2],3)
    R[s]=o;print("ESITO mis",s,len(D),{k:len(v) for k,v in o.items()},sorted({r["stime"][:16] for r in D})[-1:] )
P={"medulin":(44.75,13.9),"rovigno":(45.08,13.6),"venezia":(45.4,12.5),"trieste":(45.6,13.7),"ancona":(43.65,13.55),"kamenjak":(44.7,13.8)}
for n,(la,lo) in P.items():
    b=g("https://marine-api.open-meteo.com/v1/marine?"+urllib.parse.urlencode(dict(latitude=la,longitude=lo,hourly="sea_level_height_msl",past_days=92,forecast_days=8,timezone="GMT",cell_selection="sea")))
    if b:
        j=json.loads(b);v=j["hourly"]["sea_level_height_msl"];R["om_"+n]=[j["hourly"]["time"][0],v];print("ESITO om",n,j["latitude"],j["longitude"],sum(x is not None for x in v),len(v),v[-60:-36])
b=g("https://api.open-meteo.com/v1/forecast?latitude=44.82&longitude=13.93&hourly=pressure_msl,wind_speed_10m,wind_direction_10m&past_days=92&forecast_days=8&timezone=GMT&models=icon_eu")
if b:R["met"]=json.loads(b)["hourly"]
import base64,gzip
z=base64.b64encode(gzip.compress(json.dumps(R).encode())).decode()
for i in range(0,len(z),3000):print("B64",z[i:i+3000])
