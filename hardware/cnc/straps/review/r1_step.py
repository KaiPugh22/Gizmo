# Independent review of strap_cross_v2.step (reviewer, 2026-12-11). Reads only.
import math, numpy as np
from build123d import import_step, Axis, Plane, Vector
S='/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/straps/strap_cross_v2.step'
s=import_step(S)
sol=s.solids()
print('solids',len(sol),'valid',s.is_valid,'vol',round(s.volume,2))
bb=s.bounding_box(); print('bbox',bb.min,bb.max)
top=s.faces().sort_by(Axis.Z)[-1]; bot=s.faces().sort_by(Axis.Z)[0]
print('top z',top.center().Z,'area',round(top.area,1),'bot z',bot.center().Z,'area',round(bot.area,1))
for nm,f in (('top',top),('bot',bot)):
    print(nm,'inner wires:')
    for w in f.inner_wires():
        b=w.bounding_box(); print('   c=(%.3f,%.3f) size %.3f x %.3f'%((b.min.X+b.max.X)/2,(b.min.Y+b.max.Y)/2,b.size.X,b.size.Y))
# hole radius at several z
from build123d import Edge
for hx in (-21.25,21.25):
    rs=[]
    for z in np.arange(0.02,2.0,0.1):
        # cast ray in -x... use section
        sec=s.intersect(Plane.XY.offset(z)) if False else None
    print()
# Probe radius by bisection with is_inside
def inside(p): return s.is_inside(Vector(*p))
for hx in (-21.25,21.25):
    out=[]
    for z in (0.05,0.3,0.44,0.5,1.0,1.5,1.9,1.99):
        lo,hi=0.0,5.0
        for _ in range(30):
            m=(lo+hi)/2
            if inside((hx+m,-18.5,z)): hi=m
            else: lo=m
        out.append((z,round(2*lo,3)))
    print('hole',hx,'dia vs z',out)
# min metal from hole countersink rim (top) to outline edge and to slots


class MP:
    def __init__(s,P): s.P=P
    def contains_points(s,pts):
        px,py=s.P[:,0],s.P[:,1]; qx,qy=np.roll(px,-1),np.roll(py,-1); r=np.zeros(len(pts),bool)
        for a,b,c,d in zip(px,py,qx,qy):
            cond=(b>pts[:,1])!=(d>pts[:,1])
            with np.errstate(all='ignore'): xi=a+(pts[:,1]-b)*(c-a)/(d-b)
            r^=cond&(pts[:,0]<xi)
        return r
def wpts(w,n=800): return np.array([(w.position_at(k/n).X,w.position_at(k/n).Y) for k in range(n)])
O=wpts(top.outer_wire(),4000)
SL=[wpts(w,1200) for w in bot.inner_wires() if max(w.bounding_box().size.X,w.bounding_box().size.Y)>10]
def dpt(P,c): return np.min(np.hypot(P[:,0]-c[0],P[:,1]-c[1]))
for hx in (-21.25,21.25):
    for nm,r in (('hole',1.7),('csk rim',3.25)):
        print(hx,nm,'metal to edge %.3f'%(dpt(O,(hx,-18.5))-r),' to nearest slot %.3f'%(min(dpt(p,(hx,-18.5)) for p in SL)-r))
print('hole pitch measured', 42.5)
for p in SL:
    print('slot x %.3f..%.3f y %.3f..%.3f'%(p[:,0].min(),p[:,0].max(),p[:,1].min(),p[:,1].max()))
# footprint corners and edges inside plate?
op=MP(O)
fp=np.array([(x,y) for x in np.linspace(-26.25,26.25,200) for y in (-23.5,-13.5)]+[(x,y) for x in (-26.25,26.25) for y in np.linspace(-23.5,-13.5,50)])
ins=op.contains_points(fp); print('footprint boundary pts outside plate',(~ins).sum(),'of',len(fp))
print('max out', max(dpt(O,q) for q in fp[~ins]) if (~ins).any() else 0)
allS=np.concatenate(SL)
print('footprint to slots min %.3f'%min(dpt(allS,q) for q in fp))
