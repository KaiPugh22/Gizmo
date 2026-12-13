from build123d import import_step
D='/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/step/'
for f in ['base_plate_top3.step','base_plate_mid2.step','left/base_plate_top3_L.step','left/base_plate_mid2_L.step','left/base_plate_bot2_L.step','base_plate_bot2.step']:
    s=import_step(D+f)
    cs=set()
    for e in s.edges():
        if e.geom_type.name=='CIRCLE':
            c=e.arc_center; cs.add((round(c.X,4),round(c.Y,4),round(2*e.radius,3)))
    print(f, sorted(cs))
