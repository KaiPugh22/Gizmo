# Independent review of the strap cross placement (reviewer, 2026-12-11). Reads only.
import json, math, sys, numpy as np
from build123d import import_step, Axis, Vector
G='/Users/kai/Documents/SideProjects/Gizmo/hardware'
A,B,C,N,BZ=78.0,99.0,130.0,3.0,48.0      # fusion_master.py line 109-110
def cs(z): return np.maximum(0,1-np.minimum(1,(np.abs(z)/C)**N))**(1/N)
def g(zb): return cs(np.asarray(zb)+BZ)/cs(BZ)
def Fh(p): p=np.atleast_2d(p); s=g(p[:,2]); return (p[:,0]/(A*s))**2+(p[:,1]/(B*s))**2
# head surface cloud, fine
pts=[]
for zb in np.arange(-93,82,0.25):
    s=float(g(zb)); a,b=A*s,B*s
    t=np.linspace(0,2*np.pi,int(2*np.pi*max(a,b)/0.25)+8,endpoint=False)
    pts.append(np.c_[a*np.sin(t),b*np.cos(t),np.full(len(t),zb)])
from scipy.spatial import cKDTree
H=cKDTree(np.concatenate(pts))
def sd(p): p=np.atleast_2d(p); d=H.query(p)[0]; return np.where(Fh(p)<1,-d,d)
# Fusion's head is made of straight frustums between levels -45+6i (z_head); check its sag vs smooth at the back
levels=[-45+6*i for i in range(29)]
pl=json.load(open(G+'/cad/straps/placed/placed.json'))
R=np.array(pl['cross_pose']['R']); O=np.array(pl['cross_pose']['origin'])
print('det R',round(np.linalg.det(R),6),'plate z (head side normal, +z goes from z0 to z2) in band:',R[:,2])
s=import_step(G+'/cad/straps/placed/strap_cross_v2_placed.step')
print('placed valid',s.is_valid,'solids',len(s.solids()),'vol',round(s.volume,2))
bb=s.bounding_box(); print('placed bbox',bb.min,bb.max)
# sample the placed solid's vertices + faces
from build123d import Mesher
verts=[]
for f in s.faces():
    vs,_=f.tessellate(0.05)
    verts+= [(v.X,v.Y,v.Z) for v in vs]
V=np.array(verts); d=sd(V)
print('placed solid: min signed dist to head %.3f (neg = inside the head), points inside %d'%(d.min(),(d<0).sum()))
# which face of the placed plate has the countersinks: find faces that are cones
cones=[f for f in s.faces() if f.geom_type.name in ('CONE',)]
print('cone faces',len(cones))
for f in cones:
    c=f.center(); print('  cone face centre',[round(x,2) for x in (c.X,c.Y,c.Z)],'sd to head %.2f'%sd([c.X,c.Y,c.Z])[0])
# compare the two big flat faces' distance to the head
flat=sorted([f for f in s.faces() if f.geom_type.name=='PLANE'],key=lambda f:-f.area)[:2]
for f in flat:
    vs,_=f.tessellate(0.1); P=np.array([(v.X,v.Y,v.Z) for v in vs])
    print('  big flat face area %.0f  mean sd to head %.2f  min %.2f'%(f.area,sd(P).mean(),sd(P).min()))
# hole axes in band: plate (+-21.25,-18.5)
for hx in (-21.25,21.25):
    p=O+R@np.array([hx,-18.5,2.0]); print('hole mouth on head side',np.round(p,2),'sd %.2f'%sd(p)[0])
# band ends from headband.py
sys.path.insert(0,G+'/cad/headband')
import headband as Hb
_,end_s=Hb.v3_plan(True)
te=Hb.theta_at_arc(end_s,0,1); ts=Hb.theta_at_arc(end_s-Hb.END_BOSS_ARC/2,0,1)
print('end_s %.2f  end theta %.2f  slot theta %.2f'%(end_s,te,ts))
for t in (te,ts):
    p=np.array(Hb.ellipse_point(t)); n=np.array(Hb.ellipse_normal(t)); print('  theta %.2f inner'%t,np.round(p,2),'mid',np.round(p+2*n,2))
# first fishing eye: eye_back_split EYE_X 46, pitch 42.5, land z -28.573 native; scene.native_to_band
ebs=json.load(open(G+'/cad/master/eye_back_split/eye_back_split.json'))
lz=ebs['report']['cup_back']['land_z']
EYE_C=np.array([0,121.54,8.0])
for yy in (21.25,-21.25):
    nat=np.array([46.0,yy,lz]); band=np.array([nat[1],EYE_C[1]+nat[2],EYE_C[2]+nat[0]]); print('eye1 hole band',np.round(band,3),'sd %.2f'%sd(band)[0])
pz=np.load(G+'/cad/straps/placed/paths.npz')
print('paths.npz keys',list(pz.keys()))
for k in pz.keys():
    P=pz[k]
    if P.ndim==2 and P.shape[1]==3:
        L=np.linalg.norm(np.diff(P,axis=0),axis=1).sum()
        print('  %s n=%d start %s end %s length %.1f min sd %.2f'%(k,len(P),np.round(P[0],2),np.round(P[-1],2),L,sd(P).min()))
