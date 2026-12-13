import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsim as G, review as R
from scipy import ndimage as ndi
side=sys.argv[1]
d=json.load(open('review_cap_%s.json'%side)); p=d['parts'][0]
W,L,T=d['blank']
s=G.Sim(W,L,T)
hi=np.load('cap_%s_hi.npy'%side); lo=np.load('cap_%s_lo.npy'%side)
top,bot=G.raster(R.SF[('cap',p['matched'])],s,p['rotk'],p['tx'],p['ty'])
for (x,y) in p['overcut_bot_at']:
    i=int((x+s.pad)/s.px); j=int((y+s.pad)/s.px)
    print((x,y),'design top/bot',round(top[i,j],3),round(bot[i,j],3),'sim hi/lo',round(hi[i,j]+5,3),round(lo[i,j]+5,3))
dm=~np.isnan(top)
ob=dm&(lo>bot-5+0.03)
lab,n=ndi.label(ob)
for k in range(1,n+1):
    ii=np.argwhere(lab==k)
    print('blob',len(ii),'cells at',s.x[ii[:,0]].mean().round(2),s.y[ii[:,1]].mean().round(2),'design bot',np.round(np.unique(np.round(bot[lab==k],2)),2),'sim lo',np.round(np.unique(np.round(lo[lab==k]+5,2)),2))
