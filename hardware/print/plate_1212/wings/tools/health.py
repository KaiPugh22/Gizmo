import sys, numpy as np, hashlib, json
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
def tris(p):
    b=open(p,'rb').read(); n=int.from_bytes(b[80:84],'little'); assert len(b)==84+50*n; return np.frombuffer(b,dt,count=n,offset=84)['v'].astype(float)
def health(p):
    T=tris(p); fin=bool(np.isfinite(T).all())
    V,inv=np.unique(np.round(T.reshape(-1,3),5),axis=0,return_inverse=True); F=inv.reshape(-1,3)
    E=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1)
    _,c=np.unique(E,axis=0,return_counts=True)
    degen=int((np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)<1e-12).sum())
    vol=float(np.einsum('ij,ij->i',T[:,0],np.cross(T[:,1],T[:,2])).sum()/6)
    area=float(0.5*np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1).sum())
    lo,hi=T.reshape(-1,3).min(0),T.reshape(-1,3).max(0)
    # footprint area of the first layer is hard without shapely; report bbox and the part's bed-touching face area
    flat=(T[...,2].max(1)<0.02); bed=float(0.5*np.linalg.norm(np.cross(T[flat,1]-T[flat,0],T[flat,2]-T[flat,0]),axis=1).sum())
    return dict(tris=len(T),finite=fin,closed=bool((c==2).all()),bad_edges=int((c!=2).sum()),degenerate=degen,
                volume=round(vol,1),area=round(area,1),zmin=round(float(lo[2]),4),min=[round(x,3) for x in lo],
                size=[round(float(x),2) for x in hi-lo],bed_face=round(bed,1),md5=hashlib.md5(open(p,'rb').read()).hexdigest())
for p in sys.argv[1:]: print(p.split('/')[-3] if 'repose' in p else p.split('/')[-6], p.split('/')[-1], json.dumps(health(p)))
