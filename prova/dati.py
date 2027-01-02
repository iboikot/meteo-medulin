import json,time,urllib.request
B="https://iboikot.github.io/meteo-medulin/"
g=lambda f: json.load(urllib.request.urlopen(B+f+f"?t={time.time()}"))
m=g("meta.json")[0]
print("ESITO",m["scaricato"],m["inizio"],json.dumps(m.get("cambi")))
for k in ("si","su"): print("ESITO",k,json.dumps(m["pioggia"][k][:48]))
print("ESITO",json.dumps(m["giardino"]["notti"])); print("ESITO",json.dumps(m["giardino"]["vento"]))
for f in ("adesso.json","avvisi.json"):
    try: print("ESITO",f,json.dumps(g(f),ensure_ascii=False)[:3500])
    except Exception as e: print("ESITO",f,e)
