import sys,datetime as dt
sys.path.insert(0,'prova');import onde,numpy as np
t=dt.datetime.now(dt.timezone.utc).replace(minute=0,second=0,microsecond=0)
for n,g in(('GEN',onde.GEN),('IST',onde.IST)):
    D,la,lo=onde.scarica(g,t,3,lambda a,b:True)
    print('MASCHERA',n,''.join('0' if np.isnan(v) else '1' for v in D[:,0].sum(0)))
