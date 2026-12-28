import sys,json,pathlib,base64,io,tarfile,urllib.parse,time,re,datetime as dt
sys.path.insert(0,'prova');import archivia as a
s=pathlib.Path('sito');s.mkdir(exist_ok=True)
for f in 'meteo.png istria-meteo.png nuvole.png istria-nuvole.png quota.png neve.png meta.json verifica.json adesso.json onde.png istria-onde.png'.split():
    (s/f).write_bytes(a.prendi('https://iboikot.github.io/meteo-medulin/'+f))
m=json.loads((s/'meta.json').read_text())[0];t0=dt.datetime.fromisoformat(m['inizio']).astimezone(dt.timezone.utc);F=lambda t:t.strftime('%Y-%m-%dT%H:%M')
P=[(40.5+j,7.5+i) for j in range(10) for i in range(14)];out=[]
for i in range(0,140,70):
    q=P[i:i+70];r=json.loads(a.prendi('https://api.open-meteo.com/v1/forecast?'+urllib.parse.urlencode(dict(latitude=','.join(str(x) for x,_ in q),longitude=','.join(str(y) for _,y in q),hourly='pressure_msl',models='icon_eu',timezone='GMT',start_hour=F(t0),end_hour=F(t0+dt.timedelta(hours=119))),safe=',:')))
    out+=[x['hourly']['pressure_msl'] for x in r];time.sleep(3)
(s/'press.json').write_text(json.dumps(out))
met=a.prendi('https://aviationweather.gov/api/data/metar?ids=LDPL&format=raw&hours=30').decode();(s/'metar.txt').write_text(met);print('METAR',met[:200])
x=a.prendi('https://vrijeme.hr/hrvatska1_n.xml').decode();i=x.find('Pula-aer');i=i if i>0 else x.find('Pula');print('DHMZ',x[i-100:i+700].replace('\n',' '))
b=io.BytesIO();t=tarfile.open(fileobj=b,mode='w:gz');t.add('sito');t.close();z=base64.b64encode(b.getvalue()).decode()
for i in range(0,len(z),3000):print('B64 '+z[i:i+3000])
