import json,urllib.request,urllib.parse,time
def g(u,n=4):
    for k in range(n):
        try:return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"meteo-medulin"}),timeout=120).read().decode()
        except Exception as e:er=repr(e)[:150];time.sleep(15*(k+1))
    print("ESITO ERR",u[:90],er)
import datetime as dt
for y in(2023,2024,2025):
    R=json.loads(g("https://historical-forecast-api.open-meteo.com/v1/forecast?"+urllib.parse.urlencode(dict(latitude=44.82,longitude=13.93,start_date=f"{y}-11-15",end_date=f"{y+1}-04-10",hourly="temperature_2m,snowfall,precipitation,wind_gusts_10m,wind_direction_10m",models="icon_d2",timezone="GMT"))))["hourly"]
    S={};G={}
    for t,s,p,v,d in zip(R["time"],R["snowfall"],R["precipitation"],R["wind_gusts_10m"],R["wind_direction_10m"]):
        k=t[:10]
        if s:S[k]=round(S.get(k,0)+s,2)
        if v and d is not None and not 200<=d<=335:G[k]=max(G.get(k,0),v)
    print("ESITO",y,"modello neve",{k:v for k,v in S.items() if v>=.1},"giorni raffica >=50,55,60,65:",[sum(x>=q for x in G.values()) for q in(50,55,60,65)],"su",len(R["time"])//24)
    m=g(f"https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=LDPL&data=tmpc&data=wxcodes&year1={y}&month1=11&day1=15&year2={y+1}&month2=4&day2=10&tz=UTC&format=onlycomma&latlon=no&missing=M&trace=T&direct=no&report_type=3&report_type=4")
    O={}
    for l in(m or"").splitlines()[1:]:
        q=l.split(",")
        if len(q)>3 and("SN" in q[3] or "SG" in q[3]):O.setdefault(q[1][:10],[]).append(q[3])
    print("ESITO",y,"Pola neve",{k:(len(v),sorted(set(v))) for k,v in O.items()});time.sleep(20)
