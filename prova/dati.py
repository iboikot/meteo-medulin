import json,urllib.request,base64
R={}
for f in ["meta.json","meteo.png","quota.png","nuvole.png","neve.png","onde.png","istria-meteo.png","istria-nuvole.png","istria-onde.png","verifica.json","adesso.json"]:
    b=urllib.request.urlopen("https://iboikot.github.io/meteo-medulin/"+f,timeout=60).read();R[f]=base64.b64encode(b).decode();print("ESITO",f,len(b))
z=base64.b64encode(json.dumps(R).encode()).decode()
for i in range(0,len(z),3000):print("B64",z[i:i+3000])
