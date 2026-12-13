# Is the second eye model on the outside face of the placed plate, over its holes (reviewer)?
import json, struct, numpy as np
G='/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/straps/placed/'
pl=json.load(open(G+'placed.json')); R=np.array(pl['cross_pose']['R']); O=np.array(pl['cross_pose']['origin'])
b=open(G+'fishing_eye_2_placed.stl','rb').read(); n=struct.unpack('<I',b[80:84])[0]
a=np.frombuffer(b[84:84+n*50],dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]))['v'].reshape(-1,3).astype(float)
loc=(a-O)@R           # back to plate coords
print('eye 2 in plate coords: x %.2f..%.2f  y %.2f..%.2f  z %.2f..%.2f'%(loc[:,0].min(),loc[:,0].max(),loc[:,1].min(),loc[:,1].max(),loc[:,2].min(),loc[:,2].max()))
print('(plate is z 0..2, z 2 = head side; the eye must be at z <= 0)')
