import sys,json,pathlib,base64,io,tarfile
sys.path.insert(0,'prova');import archivia as a,onde,datetime as dt
s=pathlib.Path('sito');s.mkdir(exist_ok=True)
F='meteo.png istria-meteo.png nuvole.png istria-nuvole.png quota.png neve.png meta.json verifica.json adesso.json'.split()
for f in F:(s/f).write_bytes(a.prendi('https://iboikot.github.io/meteo-medulin/'+f))
m=json.loads((s/'meta.json').read_text())[0]
onde.crea(s,dt.datetime.fromisoformat(m['inizio']),m['ore'])
a.main('sito')
b=io.BytesIO();t=tarfile.open(fileobj=b,mode='w:gz');t.add('sito');t.close();z=base64.b64encode(b.getvalue()).decode()
print('ELENCO',(s/'archivio/elenco.json').read_text(),len(z))
for i in range(0,len(z),3000):print('B64 '+z[i:i+3000])
