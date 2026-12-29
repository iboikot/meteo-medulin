import subprocess,sys,datetime as dt,concurrent.futures as cf
subprocess.run([sys.executable,'-m','pip','install','-q','h5py'],check=True)
sys.path.insert(0,'prova');import grandine as g,numpy as np
A="https://s3.waw3-1.cloudferro.com/openradar-archive/";U=dt.timezone.utc
for nome,g0,a,b,zero,rad in(('Rovigno',(2026,7,21),'05:35','06:50',3.94,{'hrdeb':'Zara','hrpun':'Punt'}),('28 lug',(2025,7,28),'02:40','03:40',3.33,None),('3 ago',(2025,8,3),'01:15','02:30',3.19,None),('24 set',(2025,9,24),'21:35','22:20',3.3,None),('7 lug',(2025,7,7),'06:25','07:25',3.75,None),('Medulin',(2025,5,6),'12:30','13:55',2.48,None),('20 ago',(2025,8,20),'18:50','20:10',3.92,None),('17 ago',(2025,8,17),'10:20','11:20',3.77,None),('16 giu',(2025,6,16),'03:20','05:00',3.89,None)):
    f=lambda s:dt.datetime(*g0,int(s[:2]),int(s[3:]),tzinfo=U);T=[f(a)+dt.timedelta(minutes=5*i) for i in range(int((f(b)-f(a)).total_seconds()//300)+1)]
    with cf.ThreadPoolExecutor(5) as p:F=[x for x in p.map(lambda t:g.immagine(t,A,rad or g.RADAR),T) if x]
    o=[]
    for x in F:
        P=g.poh(x['top'],zero);d=np.hypot((g.GLO-13.7)*g.KX,(g.GLA-45.0)*g.KY)<70;P=P*d;o.append(f"{dt.datetime.fromtimestamp(x['t'],U):%H:%M} max{P.max():.0f} n30={int((P>=30).sum())} n60={int((P>=60).sum())} n80={int((P>=80).sum())}")
    print('ESITO',nome,' | '.join(o),flush=True)
