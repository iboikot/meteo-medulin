import sys,json,urllib.parse,datetime as dt
sys.path.insert(0,'prova');import aggiorna as a,numpy as np
n=dt.datetime.now(a.ROMA).replace(hour=0,minute=0,second=0,microsecond=0).astimezone(dt.timezone.utc)
print('ESITO OGGI '+json.dumps(a.accordo(n)).replace(' ',''))
q=dict(latitude=a.MEDULIN[0],longitude=a.MEDULIN[1],models=",".join(a.MODELLI),hourly="precipitation_previous_day1",timezone="Europe/Rome",start_date="2026-12-30",end_date="2026-12-30")
h=json.loads(a.pagina("https://previous-runs-api.open-meteo.com/v1/forecast?"+urllib.parse.urlencode(q,safe=",")))["hourly"]
for t in range(12,24):print('ESITO ieri',t,[h[f'precipitation_previous_day1_{m}'][t] for m in a.MODELLI])
