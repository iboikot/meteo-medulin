import re,urllib.request,datetime as dt
def g(h,b,p,x="&delimiter=/"):
    try:
        with urllib.request.urlopen(f"{h}/{b}/?list-type=2&max-keys=1000&prefix={p}{x}",timeout=40) as f:return f.read().decode()
    except Exception as e:return 'ERR '+str(e)
P=lambda r:re.findall(r"<Prefix>([^<]+)</Prefix>",r)[1:]
H=("https://s3.r1.cloud.eumetsat.int","https://s3.waw3-1.cloudferro.com");n=dt.datetime.now(dt.timezone.utc);print('QUI ora',n)
for h in H:
    for d in(n,n-dt.timedelta(days=1)):
        r=g(h,'openradar-24h',d.strftime("%Y/%m/%d/"));print('QUI 24h',h[11:20],d.date(),P(r) or r[:120])
        for z in('HR','SI','IT','OPERA'):
            for q in P(g(h,'openradar-24h',d.strftime("%Y/%m/%d/")+z+'/')):
                r=g(h,'openradar-24h',q,'');k=re.findall(r"<Key>([^<]+)</Key><LastModified>([^<]+)",r);print('QUI   ',q,len(k),k[-1:])
for y in('2026/','2026/12/','2026/11/','2026/10/','2026/09/','2026/08/'):print('QUI arch',y,P(g(H[1],'openradar-archive',y))[-3:])
for m in range(5,13):
    for d in(5,20):
        r=P(g(H[1],'openradar-archive',f"2026/{m:02d}/{d:02d}/HR/"));print('QUI HR',m,d,[x.split('/')[-2] for x in r])
