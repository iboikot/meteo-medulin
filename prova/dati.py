import json,time,urllib.request
r=urllib.request.urlopen(f"https://iboikot.github.io/meteo-medulin/meta.json?t={time.time()}")
m=json.load(r)[0]
print("ESITO",r.headers.get("Age"),r.headers.get("Last-Modified"),m["scaricato"],json.dumps(m.get("cambi")))
print("ESITO",json.dumps(m["pioggia"]["si"]))
print("ESITO",json.dumps(m["giardino"]["notti"]))
print("ESITO",json.dumps(m["giardino"]["vento"]))
