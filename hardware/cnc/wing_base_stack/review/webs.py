import sys, itertools, numpy as np
sys.path.insert(0,'.')
import rsim
from scipy import ndimage as ndi
f,W,L,T=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),float(sys.argv[4])
G,rep,_,_,_,_=rsim.run(f,W,L,T,px=0.02)
metal=G.H>-T+0.005
lab,n=ndi.label(metal)
X=G.xs[:,None];Y=G.ys[None,:]
frame=set(np.unique(lab[G.inb&metal&((X<0.5)|(Y<0.5))]).tolist())-{0}
sz=ndi.sum(metal,lab,range(1,n+1))*G.px**2
parts=[i+1 for i,s in enumerate(sz) if (i+1) not in frame and s>300]
# each part grown to include its channel: cut cells within 4.7 of the part
cut=(G.H<-0.01)&G.inb
fr=np.isin(lab,list(frame))
out=[]
dts={}
for p in parts:
    pm=ndi.binary_fill_holes(lab==p)
    d=ndi.distance_transform_edt(~pm)*G.px
    ch=cut&(d>0)&(d<5.0)&~pm
    dts[p]=(pm,ch)
for a,b in itertools.combinations(parts,2):
    da=ndi.distance_transform_edt(~dts[a][1])*G.px
    w=float(da[dts[b][1]].min())-G.px
    out.append((a,b,round(w,3)))
# frame thickness to the blank edges
allch=np.zeros_like(cut)
for p in parts: allch|=dts[p][1]
ii,jj=np.nonzero(allch)
print('channels X %.3f..%.3f Y %.3f..%.3f'%(G.xs[ii].min()-G.px/2,G.xs[ii].max()+G.px/2,G.ys[jj].min()-G.px/2,G.ys[jj].max()+G.px/2))
print('webs between parts channels', out)
# thinnest frame: erode frame metal by 0.74 and check connectivity
fm=fr
e=ndi.binary_erosion(fm,iterations=int(0.74/G.px))
print('frame pieces after eroding 0.74:', ndi.label(e)[1])
