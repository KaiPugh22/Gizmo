from build123d import import_step
G='/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/step/'
for side, fn in [('R', G+'base_frame.step'), ('L', G+'left/base_frame_L.step')]:
    s=import_step(fn)
    bot=[f for f in s.faces() if abs(f.normal_at().Z)>0.99 and abs(f.center().Z)<1e-6][0]
    w=bot.outer_wire()
    print(side, 'outer wire edges', len(w.edges()))
    for e in w.order_edges():
        if e.geom_type.name=='CIRCLE':
            c=e.arc_center; m=e.position_at(0.5)
            print('  arc r=%.4f centre (%.3f,%.3f) mid (%.3f,%.3f) len %.3f' % (e.radius, c.X, c.Y, m.X, m.Y, e.length))
        else:
            print('  %s len %.3f from (%.3f,%.3f) to (%.3f,%.3f)' % (e.geom_type.name, e.length, e.position_at(0).X, e.position_at(0).Y, e.position_at(1).X, e.position_at(1).Y))
