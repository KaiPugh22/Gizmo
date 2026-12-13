# Independent parse of the strap cross v2 program (reviewer, 2026-12-11). Reads only.
import re, math, numpy as np
P='/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/straps/nc/strap_cross_v2_blank56x66_T3_T1.cnc'
W,L,T=56.0,66.0,2.0
x=y=z=None; mode=None; F=None; S=None; tool=None; spin=False
segs=[]; issues=[]; tools=[]; order=[]
comment=''
for ln,raw in enumerate(open(P),1):
    s=raw.strip()
    m=re.match(r'^\((.*)\)$',s)
    if m: comment=m.group(1); order.append((ln,comment[:40])); continue
    s=re.sub(r'\(.*?\)','',s)
    if not s: continue
    w=dict((k,float(v)) for k,v in re.findall(r'([A-Z])([-+]?\d*\.?\d+)',s))
    if 'T' in w and 'M' in w and w['M']==6: tool=int(w['T']); tools.append((ln,tool)); spin=False
    if 'M' in w and w['M']==3: spin=True
    if 'M' in w and w['M']==5: spin=False
    if 'S' in w: S=w['S']
    if 'F' in w: F=w['F']
    if 'G' in w and int(w['G']) in (0,1,2,3): mode=int(w['G'])
    if s.startswith('G28') or s.startswith('M30'): continue
    if not any(k in w for k in 'XYZ'): continue
    nx,ny,nz=w.get('X',x),w.get('Y',y),w.get('Z',z)
    if mode in (2,3):
        cx,cy=x+w.get('I',0),y+w.get('J',0); r0=math.hypot(x-cx,y-cy); r1=math.hypot(nx-cx,ny-cy)
        if abs(r0-r1)>0.002: issues.append((ln,'arc radius mismatch %.4f %.4f'%(r0,r1)))
        a0=math.atan2(y-cy,x-cx); a1=math.atan2(ny-cy,nx-cx)
        if mode==3:
            da=(a1-a0)%(2*math.pi); da=da if da>1e-9 else 2*math.pi
        else:
            da=-((a0-a1)%(2*math.pi)); da=da if abs(da)>1e-9 else -2*math.pi
        n=max(2,int(abs(da)*r0/0.05)+1)
        pts=[(cx+r0*math.cos(a0+da*k/n),cy+r0*math.sin(a0+da*k/n),z+(nz-z)*k/n) for k in range(n+1)]
        xylen=abs(da)*r0
    else:
        pts=[(x,y,z),(nx,ny,nz)] if x is not None and y is not None and z is not None else [(nx,ny,nz)]
        xylen=math.hypot(nx-x,ny-y) if x is not None and y is not None and nx is not None else 0
    segs.append(dict(ln=ln,mode=mode,F=F,S=S,tool=tool,spin=spin,pts=pts,dz=(nz-z) if (z is not None and nz is not None) else 0,xy=xylen,c=comment))
    x,y,z=nx,ny,nz
print('tool changes',tools)
# 1 rapids: never below Z0.5 except straight up retracts; XY rapids only at z>=1
bad=[]
for sg in segs:
    if sg['mode']==0:
        zs=[p[2] for p in sg['pts'] if p[2] is not None]
        if sg['xy']>1e-6 and min(zs)<1.0: bad.append((sg['ln'],'XY rapid at z %.2f'%min(zs)))
        if sg['dz']<0 and min(zs)<0.5: bad.append((sg['ln'],'rapid down to %.2f'%min(zs)))
print('rapid problems',bad)
# 2 feed limits
mxF=max(sg['F'] for sg in segs if sg['mode']!=0)
zrate=[]
for sg in segs:
    if sg['mode']==0 or sg['F'] is None: continue
    L3=math.hypot(sg['xy'],sg['dz'])
    if L3<1e-9: continue
    zr=sg['F']*abs(sg['dz'])/L3
    zrate.append((zr,sg['ln']))
print('max programmed F',mxF,' max Z component of a feed move %.1f (line %d)'%max(zrate))
# cutting while spindle off?
print('cutting moves with spindle off:',[sg['ln'] for sg in segs if not sg['spin'] and sg['mode']!=0 and min(p[2] for p in sg['pts'])<0])
# 3 extents
allp=np.array([p for sg in segs for p in sg['pts'] if None not in p])
cut=allp[allp[:,2]<0]
print('all XY extent',allp[:,0].min(),allp[:,0].max(),allp[:,1].min(),allp[:,1].max(),' Z',allp[:,2].min(),allp[:,2].max())
print('cutting XY extent X %.3f..%.3f Y %.3f..%.3f'%(cut[:,0].min(),cut[:,0].max(),cut[:,1].min(),cut[:,1].max()))
# 4 per-feature: max depth step per lap (z drop between passes over the same xy), by section
from collections import defaultdict
sec=defaultdict(list)
for sg in segs:
    if sg['mode']!=0: sec[(sg['tool'],sg['c'])].append(sg)
for k,v in sec.items():
    zs=[p[2] for sg in v for p in sg['pts']]
    fs=sorted(set(sg['F'] for sg in v)); ss=sorted(set(sg['S'] for sg in v))
    # lap depth: total descent divided by xy length / perimeter approximations
    print('T%s %-58s zmin %.2f F%s S%s'%(k[0],k[1][:58],min(zs),fs,ss))
# 5 slot laps: track z at each pass through the same start point for each slot
for k,v in sec.items():
    if 'slot' in k[1] or 'Outline' in k[1]:
        start=v[0]['pts'][-1]
        hits=[]
        for sg in v:
            p=sg['pts'][-1]
            if abs(p[0]-start[0])<1e-3 and abs(p[1]-start[1])<1e-3: hits.append(round(p[2],3))
        print('  laps at entry point of',k[1][:30],hits)
# 6 issues
print('arc issues',issues[:5])
# 7 countersink check: each T3 circle radius vs depth; cone fit
for sg in segs:
    if sg['tool']==3 and sg['mode']==3:
        pass
csk=[(sg['ln'],round(sg['pts'][0][2],3)) for sg in segs if sg['tool']==3 and sg['mode']==3]
print('T3 arcs',len(csk),'deepest',min(c[1] for c in csk))
# T1 hole positions: helix centres
