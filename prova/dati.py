import re,urllib.request
B="https://s3.waw3-1.cloudferro.com/openradar-archive/"
def g(p,extra="&delimiter=/"):
    with urllib.request.urlopen(B+"?list-type=2&max-keys=400&prefix="+p+extra,timeout=60) as f:return f.read().decode()
for d in("2024/07/22/","2025/05/06/","2026/07/21/","2026/12/20/"):
    r=g(d);P=re.findall(r"<Prefix>([^<]+)</Prefix>",r)[1:];print('ZONE',d,[x.split('/')[-2] for x in P])
    for z in('OPERA','HR','SI','IT'):
        r=g(d+z+'/');Q=re.findall(r"<Prefix>([^<]+)</Prefix>",r)[1:];print('  ',z,Q)
        for q in Q[:6]:
            k=re.findall(r"<Key>([^<]+)</Key>",g(q,""));print('    ',q,len(k),k[:2],k[-1:]); 
