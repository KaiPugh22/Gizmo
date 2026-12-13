import numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
R='/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/whatif/arm_metal_2026-12-13/'
def stl(p):
    b=open(p,'rb').read()
    if b[:5]==b'solid' and b'facet' in b[:300]:
        v=[list(map(float,l.split()[1:])) for l in b.decode().splitlines() if l.strip().startswith('vertex')]
        return np.array(v).reshape(-1,3,3)
    n=int.from_bytes(b[80:84],'little'); a=np.frombuffer(b[84:84+n*50],dtype=np.dtype([('n','<3f4'),('v','<9f4'),('a','<u2')]))
    return a['v'].reshape(-1,3,3).astype(float)
sets={'A  alu arm + printed gear':[('A_alu_arm_printed_gear/stl/arm_alu_W.stl','#9aa3ad'),('A_alu_arm_printed_gear/stl/gear_print_W.stl','#e0a040'),('A_alu_arm_printed_gear/stl/packer_print_W.stl','#e0c070')],
 'B  thin plate on printed gear':[('B_thin_stock_stack/stl/arm_alu_5mm_W.stl','#9aa3ad'),('B_thin_stock_stack/stl/gear_pla_W.stl','#e0a040')],
 'C  fully machined':[]}
fig=plt.figure(figsize=(15,5.5))
allv=np.concatenate([stl(R+p).reshape(-1,3) for v in sets.values() for p,_ in v]); c=(allv.max(0)+allv.min(0))/2; h=(allv.max(0)-allv.min(0)).max()/2+2
for i,(t,parts) in enumerate(sets.items()):
    ax=fig.add_subplot(1,3,i+1,projection='3d')
    for p,col in parts:
        T=stl(R+p); ax.add_collection3d(Poly3DCollection(T,facecolors=col,edgecolors=(0,0,0,0.15),linewidths=0.2))
    for f,cc in zip((ax.set_xlim,ax.set_ylim,ax.set_zlim),c): f(cc-h,cc+h)
    ax.set_box_aspect((1,1,1)); ax.view_init(elev=20,azim=-60); ax.set_title(t,fontsize=12)
    ax.set_xlabel('W x'); ax.set_ylabel('W y'); ax.set_zlabel('W z')
    if not parts: ax.text2D(0.5,0.5,'not designed\n(the agent stopped: off-request)',ha='center',transform=ax.transAxes,fontsize=12,color='0.4')
fig.suptitle('Wing swing arm in metal, placed in W, same scale (grey 6061, orange PLA). B shown as built: two T-slots, nuts clash 4.6 mm3',fontsize=11)
fig.tight_layout(); fig.savefig(R+'compare.png',dpi=110)
print('ok')
