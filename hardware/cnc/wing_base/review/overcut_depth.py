import sys, math, numpy as np
sys.path.insert(0,'.'); import rsim
side,W,L,T=sys.argv[1],*map(float,sys.argv[2:5]); pm=np.array([float(v) for v in sys.argv[5:7]]); rotk=int(sys.argv[7])
tag = sys.argv[8] if len(sys.argv)>8 else ''
M=rsim.Map(W,L,T)
h=np.load('h_%s%s_after_1.npy'%(side,tag)); tg=np.load('tg_%s%s.npy'%(side,tag))
mesh=np.load('mesh_%s.npz'%side); V,Tr=mesh['V'],mesh['T']
a=rotk*math.pi/2; P=V[:,:2]@np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]]); P=P-P.min(0)+pm
segs=[]
for t in Tr:
    A=np.c_[P[t],V[t,2]]
    n=np.cross(A[1]-A[0],A[2]-A[0])
    if np.linalg.norm(n)>0 and abs(n[2])/np.linalg.norm(n)<0.1:
        for i in range(3):
            p,q=P[t[i]],P[t[(i+1)%3]]
            if np.linalg.norm(p-q)>1e-6: segs.append((p,q))
S=np.array([np.r_[p,q] for p,q in segs])
def dseg(x,y):
    a=S[:,:2]; b=S[:,2:]; d=b-a; L2=(d*d).sum(1); t=np.clip(((x-a[:,0])*d[:,0]+(y-a[:,1])*d[:,1])/np.maximum(L2,1e-12),0,1)
    return np.hypot(x-a[:,0]-t*d[:,0], y-a[:,1]-t*d[:,1]).min()
foot=np.isfinite(tg)
for nm,m in [('over',foot&(h<tg-0.01)),('left',foot&(h>tg+0.01))]:
    ix,iy=np.where(m)
    ds=np.array([dseg(M.xs[i],M.ys[j]) for i,j in zip(ix,iy)])
    print(nm, len(ds), 'max dist from a wall: %.4f' % (ds.max() if len(ds) else 0), 'n>0.01:', int((ds>0.01).sum()), 'n>0.02:', int((ds>0.02).sum()))
    for i,j,d in sorted(zip(ix,iy,ds), key=lambda r:-r[2])[:8]:
        print('   %.3f %.3f  dist %.4f  sim %.3f step %.3f' % (M.xs[i],M.ys[j],d,h[i,j],tg[i,j]))
