import urllib.request
r=urllib.request.urlopen(urllib.request.Request("https://api.open-meteo.com/v1/forecast?latitude=44.82&longitude=13.93&hourly=visibility",headers={"Origin":"https://iboikot.github.io"}),timeout=60)
print("ESITO cors",r.headers.get("access-control-allow-origin"))
