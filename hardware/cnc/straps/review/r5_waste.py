# Which pieces of the 56 x 66 blank are left loose after the outline (reviewer). Raster of the T1 cuts at full depth.
import re, math, numpy as np
from scipy.ndimage import label
P='/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/straps/nc/strap_cross_v2_blank56x66_T3_T1.cnc'
px=0.05; W,L=56.0,66.0; R=3.175/2
nx,ny=int(W/px),int(L/px); cut=np.zeros((nx,ny),bool)
X,Y=np.meshgrid((np.arange(nx)+.5)*px,(np.arange(ny)+.5)*px,indexing='ij')
x=y=z=None; mode=None; tool=None
def stamp(a,b):
    global cut
    i0=max(0,int((a-R)/px)-1); i1=min(nx,int((a+R)/px)+2); j0=max(0,int((b-R)/px)-1); j1=min(ny,int((b+R)/px)+2)
    if i1>i0 and j1>j0: cut[i0:i1,j0:j1]|=(X[i0:i1,j0:j1]-a)**2+(Y[i0:i1,j0:j1]-b)**2<=R*R
for raw in open(P):
    s=re.sub(r'\(.*?\)','',raw).strip()
    if not s: continue
    w=dict((k,float(v)) for k,v in re.findall(r'([A-Z])([-+]?\d*\.?\d+)',s))
    if w.get('M')==6: tool=int(w['T'])
    if 'G' in w and int(w['G']) in (0,1,2,3): mode=int(w['G'])
    if not any(k in w for k in 'XYZ') or s.startswith('G28'): continue
    nx_,ny_,nz=w.get('X',x),w.get('Y',y),w.get('Z',z)
    if tool==1 and mode in (1,2,3) and z is not None and nz is not None and min(z,nz)<=-2.0:
        if mode in (2,3):
            cx,cy=x+w.get('I',0),y+w.get('J',0); r0=math.hypot(x-cx,y-cy)
            a0=math.atan2(y-cy,x-cx); a1=math.atan2(ny_-cy,nx_-cx)
            da=(a1-a0)%(2*math.pi) if mode==3 else -((a0-a1)%(2*math.pi))
            if abs(da)<1e-9: da=2*math.pi if mode==3 else -2*math.pi
            n=max(2,int(abs(da)*r0/0.03)+1)
            for k in range(n+1): stamp(cx+r0*math.cos(a0+da*k/n),cy+r0*math.sin(a0+da*k/n))
        else:
            n=max(2,int(math.hypot(nx_-x,ny_-y)/0.03)+1)
            for k in range(n+1): stamp(x+(nx_-x)*k/n,y+(ny_-y)*k/n)
    x,y,z=nx_,ny_,nz
lab,n=label(~cut)
sizes=[(lab==k).sum()*px*px for k in range(1,n+1)]
print('pieces left on the tape after the job:',n)
for k,a in enumerate(sizes,1):
    ii,jj=np.where(lab==k)
    print('  piece %d area %.1f mm2  x %.1f..%.1f  y %.1f..%.1f'%(k,a,ii.min()*px,ii.max()*px,jj.min()*px,jj.max()*px))
