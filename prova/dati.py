import subprocess,sys,re,datetime as dt,concurrent.futures as cf
subprocess.run([sys.executable,'-m','pip','install','-q','h5py'],check=True)
sys.path.insert(0,'prova');import grandine as g
A="https://s3.waw3-1.cloudferro.com/openradar-archive/";U=dt.timezone.utc
for nome,g0,a,b,zero,punto,rad in(('Medulin mag',(2025,5,6),'12:15','15:00',2.48,g.MED,None),('Rovigno',(2026,7,21),'05:30','07:30',3.94,(13.66,45.08),{'hrdeb':'Zara','hrpun':'Punt'}),('7 lug',(2025,7,7),'06:45','08:15',3.75,g.MED,None),('17 lug ?',(2025,7,17),'18:25','19:10',3.83,g.MED,None),('28 lug',(2025,7,28),'03:00','04:15',3.33,g.MED,None),('3 ago',(2025,8,3),'01:15','02:50',3.19,g.MED,None),('29 ago ?',(2025,8,29),'08:15','09:00',4.03,g.MED,None),('23 set',(2025,9,23),'07:15','08:20',3.51,g.MED,None),('24 set',(2025,9,24),'21:35','22:40',3.3,g.MED,None),('26 ott ?',(2025,10,26),'14:35','15:20',2.44,g.MED,None)):
    f=lambda s:dt.datetime(*g0,int(s[:2]),int(s[3:]),tzinfo=U);T=[f(a)+dt.timedelta(minutes=5*i) for i in range(int((f(b)-f(a)).total_seconds()//300)+1)]
    with cf.ThreadPoolExecutor(5) as p:F=[x for x in p.map(lambda t:g.immagine(t,A,rad or g.RADAR),T) if x]
    S=[g.stato(F[max(0,k-12):k+1],min(k,12),zero,punto) for k in range(len(F))]
    print('ESITO',nome,len(F),' '.join(f"{dt.datetime.fromtimestamp(s['t'],U):%H:%M}={s['livello']}{'!' if s['danni'] else ''}{'r' if s.get('resta') else ''}/{s['qui']}{'' if s['fra'] in(None,0) else '+'+str(s['fra'])}" for s in S if s['livello']),flush=True)
