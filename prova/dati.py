import sys,json,base64,lzma,urllib.request,time,datetime as dt
sys.path.insert(0,'prova');import aggiorna as a
O={}
for f in("meta.json","meteo.png","quota.png","nuvole.png","neve.png","onde.png","istria-meteo.png","istria-nuvole.png","istria-onde.png","verifica.json","adesso.json"):
    O[f]=base64.b64encode(urllib.request.urlopen(f"https://iboikot.github.io/meteo-medulin/{f}?t={time.time():.0f}").read()).decode()
m=json.loads(base64.b64decode(O["meta.json"]));m[0]["pioggia"]=a.accordo(dt.datetime.fromisoformat(m[0]["inizio"]).astimezone(dt.timezone.utc));O["meta.json"]=base64.b64encode(json.dumps(m).encode()).decode()
z=base64.b64encode(lzma.compress(json.dumps(O).encode())).decode();print('LUNG',len(z))
for i in range(0,len(z),3000):print('B64 '+z[i:i+3000])
