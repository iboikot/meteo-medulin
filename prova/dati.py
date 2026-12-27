import sys,json,pathlib,urllib.request,urllib.parse,time,traceback
import numpy as np
sys.path.insert(0,'prova');import archivia as a
s=pathlib.Path('sito');s.mkdir(exist_ok=True)
for f in 'meteo.png istria-meteo.png nuvole.png istria-nuvole.png quota.png neve.png meta.json verifica.json adesso.json'.split():
    (s/f).write_bytes(a.prendi('https://iboikot.github.io/meteo-medulin/'+f))
def mar(lat,lon,**k):
    out=[]
    for i in range(0,len(lat),45):
        q=dict(latitude=','.join('%.4f'%x for x in lat[i:i+45]),longitude=','.join('%.4f'%x for x in lon[i:i+45]),hourly='wave_height,wave_direction,wave_period,sea_surface_temperature',timezone='GMT',**k)
        try:r=json.loads(a.prendi('https://marine-api.open-meteo.com/v1/marine?'+urllib.parse.urlencode(q,safe=',:'),prove=5))
        except urllib.error.HTTPError as e:print('MARE errore',k,e.code,e.read()[:300]);return []
        out+=r if isinstance(r,list) else [r]
        if len(lat)>45:time.sleep(5)
    return out
m=json.loads((s/'meta.json').read_text())[0];g0=m['inizio'][:10]
import datetime as dt
t0=dt.datetime.fromisoformat(m['inizio']).astimezone(dt.timezone.utc);F=lambda t:t.strftime('%Y-%m-%dT%H:%M')
rng=dict(start_hour=F(t0),end_hour=F(t0+dt.timedelta(hours=119)))
print('META',m['inizio'],m['scaricato'])
for mod in (None,'ewam','dwd_ewam','meteofrance_wave','ecmwf_wam'):
    r=mar([44.78,44.6,45.3,43.5],[13.9,13.4,14.35,15.0],**rng,**({'models':mod} if mod else {}))
    for x in r:
        h=x['hourly'];w=h['wave_height'];print('MARE',mod,x['latitude'],x['longitude'],'valide',sum(v is not None for v in w),'max',max([v for v in w if v is not None] or [None]),w[14:26],h['wave_direction'][18:20],h['wave_period'][18:20],h['sea_surface_temperature'][18])
la,lo=np.meshgrid(np.linspace(40.5,49.5,19),np.linspace(7.5,20.5,27),indexing='ij')
la2,lo2=np.meshgrid(np.linspace(44.2,45.7,11),np.linspace(13,15,13),indexing='ij')
R={}
for n,(p,q) in dict(gen=(la.ravel(),lo.ravel()),ist=(la2.ravel(),lo2.ravel())).items():
    try:R[n]=[[x['latitude'],x['longitude'],x['hourly']] for x in mar(p,q,**rng,cell_selection='nearest')]
    except Exception:traceback.print_exc()
    print('GRIGLIA',n,len(R.get(n,[])),'mare',sum(x[2]['wave_height'][5] is not None for x in R.get(n,[])))
(s/'onde.json').write_text(json.dumps(R))
a.main('sito')
print('ELENCO',(s/'archivio/elenco.json').read_text())
for p in (s/'archivio').rglob('*.*'):print(p.stat().st_size,p)
