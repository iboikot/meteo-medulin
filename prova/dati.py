import subprocess,sys,json,base64,lzma,pathlib,datetime as dt,concurrent.futures as cf
subprocess.run([sys.executable,'-m','pip','install','-q','h5py'],check=True)
sys.path.insert(0,'prova');import aggiorna,grandine as g,adesso
S=pathlib.Path('/tmp/s');S.mkdir();O={}
n=dt.datetime.now(aggiorna.ROMA).replace(hour=0,minute=0,second=0,microsecond=0).astimezone(dt.timezone.utc)
try:e=aggiorna.estate(n);print('ESTATE',{k:(v if not isinstance(v,list) or len(v)<9 else [len(v),v[:14]]) for k,v in e.items()})
except Exception as x:import traceback;traceback.print_exc();print('ESTATE errore',repr(x))
aggiorna.main(S);m=json.loads((S/'meta.json').read_text())[0];print('META',m['grandine']['codice'],m['grandine']['zero'][::12],m.keys())
subprocess.run([sys.executable,'prova/adesso.py',str(S)])
G=S/'g';G.mkdir();print('ECHI',g.echi());a=dt.datetime.now(dt.timezone.utc);u=a.replace(second=0,microsecond=0)-dt.timedelta(minutes=a.minute%5+5)
t0=dt.datetime.now()
with cf.ThreadPoolExecutor(4) as p:F=[f for f in p.map(g.immagine,[u-dt.timedelta(minutes=5*k) for k in range(12,-1,-1)]) if f]
print('VIVO',u,len(F),(dt.datetime.now()-t0).total_seconds(),F and (F[-1]['radar'],F[-1]['mx'].max(),dt.datetime.fromtimestamp(F[-1]['t'],dt.timezone.utc)));print('STATO',g.scrivi(G,F,1.5,False))
O={str(f.relative_to(S)):base64.b64encode(f.read_bytes()).decode() for f in S.rglob('*') if f.is_file()};print({k:len(v) for k,v in O.items()})
z=base64.b64encode(lzma.compress(json.dumps(O).encode())).decode();print('LUNG',len(z))
for i in range(0,len(z),3000):print('B64 '+z[i:i+3000])
