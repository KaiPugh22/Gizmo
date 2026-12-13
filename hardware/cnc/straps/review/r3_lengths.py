# Independent strap lengths (reviewer). Taut string = convex hull of the head's section offset 1.25 (ribbon centre).
import json, numpy as np
from scipy.spatial import ConvexHull
A,B,C,N,BZ=78.0,99.0,130.0,3.0,48.0
def cs(z): return np.maximum(0,1-np.minimum(1,(np.abs(z)/C)**N))**(1/N)
def g(zb): return cs(np.asarray(zb)+BZ)/cs(BZ)
pl=json.load(open('/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/straps/placed/placed.json'))
R=np.array(pl['cross_pose']['R']); O=np.array(pl['cross_pose']['origin'])
def pb(p): return O+R@np.array(p,float)
off=1.25
# elastic, plane z=5.75: offset ellipse section
z=5.75; s=float(g(z)); a,b=A*s,B*s
t=np.linspace(0,2*np.pi,20000,endpoint=False)
P=np.c_[a*np.sin(t),b*np.cos(t)]; n=np.c_[b*np.sin(t),a*np.cos(t)]; n/=np.linalg.norm(n,axis=1)[:,None]
Q=P+off*n
band_slot=np.array([74.25,-37.61]); cross_slot=pb([-5,0,1.0])[:2]  # plate x -5 -> band +5 (right side)
print('cross right elastic slot (band)',np.round(pb([-5,0,1]),2))
def taut(p0,p1,Q):
    pts=np.vstack([Q,p0,p1]); h=ConvexHull(pts); v=list(h.vertices)
    i0,i1=len(Q),len(Q)+1
    if i0 not in v or i1 not in v: return None
    a_,b_=v.index(i0),v.index(i1)
    fwd=[v[(a_+k)%len(v)] for k in range((b_-a_)%len(v)+1)]
    back=[v[(a_-k)%len(v)] for k in range((a_-b_)%len(v)+1)]
    best=None
    for ch in (fwd,back):
        C_=pts[ch]; ymax=C_[:,1].max()
        if ymax<0:  # stays at the back
            L=np.linalg.norm(np.diff(C_,axis=0),axis=1).sum(); best=L if best is None else min(best,L)
    return best
print('elastic band slot -> cross slot, one side: %.1f'%taut(band_slot,cross_slot,Q))
print('cross elastic slots 10 apart -> band slot to band slot ~ %.1f'%(2*taut(band_slot,cross_slot,Q)+10))
# overhead, plane x=0: section of the head (y,z)
zz=np.linspace(-93,82,6000); yy=B*g(zz)
prof=np.r_[np.c_[yy,zz],np.c_[-yy[::-1],zz[::-1]]]
# offset outward numerically
from scipy.spatial import cKDTree
# use normals by finite differences of closed polygon
d=np.roll(prof,-1,0)-np.roll(prof,1,0); nn=np.c_[d[:,1],-d[:,0]]; nn/=np.linalg.norm(nn,axis=1)[:,None]
c=prof.mean(0); sgn=np.sign(((prof-c)*nn).sum(1)); nn*=sgn[:,None]
Qo=prof+off*nn
up=pb([0,32.5,1.0]); print('cross upper overhead slot (band)',np.round(up,2))
p0=np.array([up[1],up[2]]); p1=np.array([92.22,54.0])
pts=np.vstack([Qo,p0,p1]); h=ConvexHull(pts); v=list(h.vertices); i0,i1=len(Qo),len(Qo)+1
print('both on hull',i0 in v,i1 in v)
a_,b_=v.index(i0),v.index(i1)
for ch in ([v[(a_+k)%len(v)] for k in range((b_-a_)%len(v)+1)],[v[(a_-k)%len(v)] for k in range((a_-b_)%len(v)+1)]):
    C_=pts[ch]; print('  chain zmax %.1f  length %.1f'%(C_[:,1].max(),np.linalg.norm(np.diff(C_,axis=0),axis=1).sum()))
# cross position sanity: height of its bar above the canthus line; occipital level
print('cross bar centre z_band %.2f = %.1f above canthus; plate spans z_band %.1f..%.1f'%(O[2],O[2]+BZ,pl['cross_pose']['placed_bbox_step'][0][2],pl['cross_pose']['placed_bbox_step'][1][2]))
