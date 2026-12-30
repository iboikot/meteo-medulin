import subprocess,sys,json,re,io,datetime as dt,concurrent.futures as cf,urllib.request,urllib.parse
subprocess.run([sys.executable,'-m','pip','install','-q','h5py'],check=True)
sys.path.insert(0,'prova');import grandine as g,archivia as a,numpy as np,h5py
U=dt.timezone.utc;n=dt.datetime.now(U);X,Y=a.griglia();ny,nx=X.shape;V=g.VIVO
glo,gla=np.meshgrid(np.linspace(7.5,20.5,nx),np.linspace(49.5,40.5,ny));I=(glo>13.45)&(glo<14.3)&(gla>44.75)&(gla<45.5);Q=np.hypot((glo-13.93)*78.9,(gla-44.82)*111.2)<=10
gi=(g.GLO>13.45)&(g.GLO<14.3)&(g.GLA>44.75)&(g.GLA<45.5);gq=np.hypot((g.GLO-13.93)*g.KX,(g.GLA-44.82)*g.KY)<=10
print('ESITO ora',n)
b=g.scarica(V+"?list-type=2&max-keys=1000&prefix="+n.strftime("%Y/%m/%d/OPERA/COMP/")+"OPERA@"+(n-dt.timedelta(minutes=25)).strftime("%Y%m%dT%H")).decode()
print('ESITO file',re.findall(r"<Key>[^<]*/(OPERA@[^<]+)</Key>",b)[:12])
def h5(t):
    k=t.strftime("%Y/%m/%d/OPERA/COMP/OPERA@%Y%m%dT%H%M@0@DBZH.h5");b=g.scarica(V+urllib.parse.quote(k),1)
    if not b:return None
    h=h5py.File(io.BytesIO(b));K=h['dataset1/data1'];o={**dict(h['what'].attrs),**(dict(h['dataset1/what'].attrs) if 'what' in h['dataset1'] else {}),**dict(K['what'].attrs)};D=K['data'][()];ps=3800000/D.shape[1]
    v=D[np.clip((Y/ps).astype(int),0,D.shape[0]-1),np.clip((X/ps).astype(int),0,D.shape[1]-1)].astype(float);z=v*float(o['gain'])+float(o['offset']);z[(v==float(o['nodata']))|(v==float(o['undetect']))]=-40
    if t==T[-1]:
        w=dict(h['how'].attrs) if 'how' in h else {};d=dict(h['dataset1/how'].attrs) if 'how' in h['dataset1'] else {}
        print('ESITO nodi',[str(x)[:1500] for k,x in {**w,**d}.items() if 'node' in k.lower()])
        for k in h['dataset1']:print('ESITO gruppo',k)
    return z
b0=n.replace(second=0,microsecond=0)-dt.timedelta(minutes=n.minute%5+10);T=[b0-dt.timedelta(minutes=15*k) for k in range(9,-1,-1)]
st=lambda z,q:f"{(z[q]>=8).mean()*100:3.0f}% max {max(0,z[q].max()):.0f}"
for t in T:
    r=[t.astimezone(a.dt.timezone(dt.timedelta(hours=1))).strftime('%H:%M')]
    try:z=a.immagine(t.strftime("%Y/%m/%d/OPERA/COMP/OPERA@%Y%m%dT%H%M@0@DBZH.tiff"),X,Y).astype(float);no=(z==255)&I;z=np.where(z==255,-40,z*2);r.append(f"TIFF Istria {st(z,I)} Medulin {st(z,Q)} senza dati {no.sum()/I.sum()*100:.0f}%")
    except Exception as e:r.append('TIFF '+repr(e)[:60])
    try:z=h5(t);r.append('H5 no' if z is None else f"H5 Istria {st(z,I)} Medulin {st(z,Q)}")
    except Exception as e:r.append('H5 '+repr(e)[:60])
    for k,nm in g.RADAR.items():
        f=g.immagine(t,radar={k:nm});r.append(f"{nm} Istria {st(f['mx'],gi)} Medulin {st(f['mx'],gq)}" if f else nm+' -')
    print('ESITO',' | '.join(r),flush=True)
for m in('icon_d2','icon_eu','ecmwf_ifs025'):
    q=dict(latitude=44.82,longitude=13.93,models=m,timezone="Europe/Rome",start_date="2026-12-30",end_date="2026-12-31",hourly="precipitation,precipitation_previous_day1,precipitation_previous_day2,precipitation_previous_day3")
    try:
        h=json.loads(g.scarica("https://previous-runs-api.open-meteo.com/v1/forecast?"+urllib.parse.urlencode(q,safe=",")))["hourly"]
        for k in h:
            if k!='time':print('ESITO',m,k.replace('precipitation','oggi' if k=='precipitation' else ''),{h['time'][i][8:13]:h[k][i] for i in range(14,34) if h[k][i]})
    except Exception as e:print('ESITO',m,repr(e)[:150])
