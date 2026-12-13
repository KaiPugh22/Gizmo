import json
from build123d import import_step
d=json.load(open('step_sections.json'))
D='/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/step/'
files={'R_top':D+'base_plate_top3.step','R_mid':D+'base_plate_mid2.step','R_bot':D+'base_plate_bot2.step',
       'L_top':D+'left/base_plate_top3_L.step','L_mid':D+'left/base_plate_mid2_L.step','L_bot':D+'left/base_plate_bot2_L.step'}
for k,f in files.items():
    s=import_step(f); cs=set()
    for e in s.edges():
        if e.geom_type.name=='CIRCLE':
            c=e.arc_center; cs.add((round(c.X,4),round(c.Y,4),round(2*e.radius,3)))
    d[k]['cyl']=[[x,y,dd,0,0] for x,y,dd in sorted(cs)]
json.dump(d,open('step_sections.json','w'))
