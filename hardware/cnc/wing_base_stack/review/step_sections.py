# Review: read the six STEPs, write cross-sections as polygons, in the STEP's own frame.
import json, sys
from build123d import import_step, Plane, Box, Location, Axis
import numpy as np
D='/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/step/'
files={'R_top':D+'base_plate_top3.step','R_mid':D+'base_plate_mid2.step','R_bot':D+'base_plate_bot2.step',
       'L_top':D+'left/base_plate_top3_L.step','L_mid':D+'left/base_plate_mid2_L.step','L_bot':D+'left/base_plate_bot2_L.step'}
out={}
for k,f in files.items():
    s=import_step(f)
    bb=s.bounding_box()
    z0,z1=bb.min.Z,bb.max.Z
    rec={'bbox':[bb.min.X,bb.min.Y,bb.min.Z,bb.max.X,bb.max.Y,bb.max.Z],'sections':{}}
    T=z1-z0
    levels=[0.05,0.5,0.85,0.95,1.5,2.15,2.25,T-0.05]
    for d in levels:
        if d>=T: continue
        z=z1-d
        from build123d import Rectangle, Face, Pos
        big=Pos(0,0,z)*Face.make_rect(400,400)
        sec=s & big
        loops=[]
        for face in sec.faces():
            for w in [face.outer_wire()]+list(face.inner_wires()):
                pts=[]
                for e in w.order_edges() if hasattr(w,'order_edges') else w.edges():
                    n=max(4,int(e.length/0.02))
                    for i in range(n):
                        p=e.position_at(i/n); pts.append([p.X,p.Y])
                loops.append({'outer': w is face.outer_wire() or False,'pts':pts})
        rec['sections'][f'{d:.2f}']=loops
    # cylinders: holes
    circ=[]
    for fa in s.faces():
        if fa.geom_type.name=='CYLINDER' if hasattr(fa.geom_type,'name') else str(fa.geom_type)=='CYLINDER':
            try:
                r=fa.radius
            except Exception:
                continue
            c=fa.center()
            fb=fa.bounding_box()
            circ.append([round(c.X,4),round(c.Y,4),round(2*r,4),round(fb.min.Z,3),round(fb.max.Z,3)])
    rec['cyl']=circ
    out[k]=rec
    print(k,rec['bbox'],len(circ))
json.dump(out,open('step_sections.json','w'))
