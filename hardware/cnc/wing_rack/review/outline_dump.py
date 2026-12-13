from build123d import import_step
s=import_step('/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/step/rack_plate.step')
top=[f for f in s.faces() if f.normal_at().Z>0.99][0]
for e in top.outer_wire().edges():
    a,b=e.start_point(),e.end_point()
    extra=''
    if e.geom_type.name=='CIRCLE': extra=f' c=({e.arc_center.X:.4f},{e.arc_center.Y:.4f}) r={e.radius:.3f} mid=({e.position_at(.5).X:.4f},{e.position_at(.5).Y:.4f})'
    print(e.geom_type.name[:4], f'({a.X:.4f},{a.Y:.4f})->({b.X:.4f},{b.Y:.4f})',extra)
