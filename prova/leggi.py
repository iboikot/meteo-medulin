import urllib.request,re,datetime as dt,io,tifffile,numpy as np,h5py
S='https://s3.r1.cloud.eumetsat.int/openradar-24h/';g=lambda u:urllib.request.urlopen(u,timeout=60).read()
now=dt.datetime.now(dt.timezone.utc)-dt.timedelta(minutes=15);now=now.replace(minute=now.minute//5*5);u=now.strftime(S+'%Y/%m/%d/OPERA/COMP/OPERA@%Y%m%dT%H%M@0@DBZH')
t=tifffile.TiffFile(io.BytesIO(g(u+'.tiff')));h=h5py.File(io.BytesIO(g(u+'.h5')))
def v(a):
    x,n=np.unique(np.where(a<-1000,a,np.where(np.isnan(a),-12345,0)),return_counts=True);return dict(zip(map(float,x),map(int,n)))
for i in(0,1):
    a=t.pages[i].asarray();print('TIFF',i,a.shape,'b0',v(a[...,0]),'nan',int(np.isnan(a[...,0]).sum()),'b1',v(a[...,1]),np.nanmin(a[...,1]),np.nanmax(a[...,1]))
print('H5',list(h['dataset1']),v(h['dataset1/data1/data'][()]))
for k in h['dataset1']:
    if k.startswith('data') or k.startswith('qual'):print(k,{q:str(z)[:80] for q,z in h['dataset1'][k].get('what',h['dataset1/data1/what']).attrs.items()})
