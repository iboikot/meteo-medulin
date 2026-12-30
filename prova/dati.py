import sys,json,re,datetime as dt,urllib.parse,time,urllib.request
import numpy as np
def sc(u):
    for k in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"meteo-medulin"}),timeout=120) as f:return f.read()
        except Exception as e:print('riprovo',str(e)[:100],getattr(e,'read',lambda:b'')()[:200]);time.sleep(10*(k+1))
D0,D1=dt.datetime(2025,1,1),dt.datetime(2026,12,30,16)
l=sc("https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=LDPL&data=metar&year1=2025&month1=1&day1=1&year2=2026&month2=12&day2=31&tz=Etc/UTC&format=onlycomma&latlon=no&missing=M&trace=T&direct=no&report_type=3&report_type=4").decode().splitlines()[1:]
N=int((D1-D0).total_seconds()//3600);oss=np.zeros(N);pio=np.zeros(N);forte=np.zeros(N)
for r in l:
    p=r.split(',',2);t=dt.datetime.strptime(p[1],'%Y-%m-%d %H:%M');h=int(np.ceil((t-D0).total_seconds()/3600))   # ora che finisce in h
    if not 0<=h<N:continue
    c=p[2].split(' RMK')[0]+' ';c=re.split(r' (TEMPO|BECMG|NOSIG)',c)[0]+' ';w=re.search(r'\s(\+|-|)(SH|TS|FZ|VCSH)?(DZ|RA|SN|TSRA|SHRA)\S*(?=\s)',c);oss[h]+=1
    if w:pio[h]+=1;forte[h]+=w.group(1)!='-'
ok=oss>=2;R=pio>0;print('ESITO ore',int(ok.sum()),'con pioggia',int((R&ok).sum()))
P={}
for m in('icon_d2','icon_eu','ecmwf_ifs025','ecmwf_ifs','meteofrance_arome_france','meteofrance_arpege_europe','gfs_global','ukmo_global_deterministic_10km'):
    for L in(1,2):
        o=np.full(N,np.nan)
        for y in(2025,2026):
            b=sc("https://previous-runs-api.open-meteo.com/v1/forecast?"+urllib.parse.urlencode(dict(latitude=44.894,longitude=13.922,models=m,timezone="GMT",start_date=f"{y}-01-01",end_date=f"{y}-12-{'31' if y==2025 else '30'}",hourly=f"precipitation_previous_day{L}"),safe=","))
            if not b:continue
            j=json.loads(b)["hourly"]
            for t,v in zip(j['time'],j[f'precipitation_previous_day{L}']):
                h=int((dt.datetime.fromisoformat(t)-D0).total_seconds()//3600)
                if 0<=h<N and v is not None:o[h]=v
            time.sleep(1)
        P[m,L]=o;print('ESITO dati',m,L,f"{np.isfinite(o).mean()*100:.0f}%")
def riga(n,f,q,osv,fin):
    h=(f&osv&q).sum();m=(~f&osv&q).sum();a=(f&~osv&q).sum();print(f"ESITO {n:44s} {fin} viste {100*h/(h+m):3.0f}% a vuoto {100*a/max(1,a+h):3.0f}% CSI {h/(h+m+a):.3f} ore {int(q.sum())}")
def larga(x,k=1):
    o=x.copy()
    for i in range(1,k+1):o[i:]|=x[:-i];o[:-i]|=x[i:]
    return o
S6=lambda x:np.array([x[i:i+6].any() for i in range(0,N//6*6,6)])
M3=('icon_d2','icon_eu','ecmwf_ifs025')
for L in(1,2):
    U=[m for m in dict.fromkeys(k[0] for k in P) if np.isfinite(P[m,L]).mean()>.7]
    q=ok.copy()
    for m in U:q&=np.isfinite(P[m,L])
    q6=np.array([q[i:i+6].all() for i in range(0,N//6*6,6)]);o6=S6(R)
    print('ESITO === anticipo giorni',L,U,'ore comuni',int(q.sum()),'pioggia',int((R&q).sum()))
    B={}
    for m in U:
        for s in(.1,.2,.3,.5):
            f=np.nan_to_num(P[m,L])>=s-1e-6;riga(f'{m} >={s}',f,q,R,'1h');
            if s in(.1,.3):riga(f'{m} >={s}',S6(f),q6,o6,'6h')
        B[m]=np.nan_to_num(P[m,L])>=.1-1e-6
    for nome,G in(('D2+EU+IFS025',[m for m in M3 if m in B]),('D2+EU+IFS9',[m for m in('icon_d2','icon_eu','ecmwf_ifs') if m in B]),('tutti',U)):
        V=sum(B[m].astype(int) for m in G)
        for k in range(1,len(G)+1):
            riga(f'{nome} almeno {k} su {len(G)}',V>=k,q,R,'1h');W=sum(S6(B[m]).astype(int) for m in G);riga(f'{nome} almeno {k} su {len(G)}',W>=k,q6,o6,'6h')
        for k in range(len(G)+1):
            z=(V==k)&q;print('ESITO   probabilita',nome,k,'modelli:',f"{100*(R&z).sum()/max(1,z.sum()):.0f}% (n={int(z.sum())})",'entro 1h',f"{100*(larga(R)&z).sum()/max(1,z.sum()):.0f}%")
# mezza verifica: 2025 contro 2026
    for y,a,b in((2025,0,8760),(2026,8760,N)):
        qq=q.copy();qq[:a]=False;qq[b:]=False
        for m in U:riga(f'{y} {m}',B[m],qq,R,'1h')
        G=[m for m in M3 if m in B];riga(f'{y} 2 su 3',sum(B[m].astype(int) for m in G)>=2,qq,R,'1h')
