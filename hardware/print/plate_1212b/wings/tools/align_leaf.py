# turn the re-posed current leaf_L about z to its minimum-area bounding rectangle (pose only, shape untouched), re-zero
import sys, numpy as np
from scipy.spatial import ConvexHull
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
b=open(sys.argv[1],'rb').read(); n=int.from_bytes(b[80:84],'little'); A=np.frombuffer(b,dt,count=n,offset=84)
T=A['v'].astype(float); P=T.reshape(-1,3)[:,:2]; H=P[ConvexHull(P).vertices]
best=None
for i in range(len(H)):
    e=H[(i+1)%len(H)]-H[i]; a=-np.arctan2(e[1],e[0]); c,s=np.cos(a),np.sin(a); R=np.array([[c,-s],[s,c]])
    Q=H@R.T; ar=np.ptp(Q[:,0])*np.ptp(Q[:,1])
    if best is None or ar<best[0]: best=(ar,a)
a=best[1]; c,s=np.cos(a),np.sin(a); R=np.array([[c,-s,0],[s,c,0],[0,0,1.0]])
V=T@R.T; V-=np.array([*V.reshape(-1,3).min(0)[:2],0])
if np.ptp(V[...,0])<np.ptp(V[...,1]):  # long side along x
    V=V@np.array([[0,-1,0],[1,0,0],[0,0,1.0]]).T; V-=np.array([*V.reshape(-1,3).min(0)[:2],0])
out=np.zeros(n,dt); e=np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]); out['n']=e/np.maximum(np.linalg.norm(e,axis=1),1e-12)[:,None]; out['v']=V
with open(sys.argv[2],'wb') as f: f.write(b'plate_1212 wings leaf_L posed (current)'.ljust(80,b' ')); f.write(np.uint32(n).tobytes()); f.write(out.tobytes())
print('turned %.3f deg, size %.2f x %.2f x %.2f'%(np.degrees(a),*np.ptp(V.reshape(-1,3),0)))
