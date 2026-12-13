import sys
from build123d import import_step
from collections import Counter
for fn in ['/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/step/rack_plate.step','/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/step/left/rack_plate_L.step']:
    s=import_step(fn); bb=s.bounding_box()
    print(fn.split('/')[-1], 'solids',len(s.solids()),'bb',bb.min,bb.max,'vol',round(s.volume,4))
    zs=Counter(); 
    for f in s.faces():
        n=f.normal_at(); 
        if abs(n.Z)>0.99: zs[(round(f.center().Z,3),round(n.Z))]+=1
    print(' horizontal faces',zs)
    nonvert=[f for f in s.faces() if 0.01<abs(f.normal_at().Z)<0.99]
    print(' sloped faces',len(nonvert))
    top=[f for f in s.faces() if f.normal_at().Z>0.99][0]
    print(' top area',round(top.area,4),'vol/area',round(s.volume/top.area,4))
    for w in top.inner_wires():
        e=w.edges()[0]; print(' hole',[round(v,4) for v in (e.arc_center.X,e.arc_center.Y)],round(e.radius,4),len(w.edges()))
    ys=[];
    for e in top.outer_wire().edges():
        if e.geom_type.name=='CIRCLE': ys.append((round(e.arc_center.X,3),round(e.arc_center.Y,3),round(e.radius,3)))
    print(' arcs',ys)
