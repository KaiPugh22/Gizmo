"""Sections through the swing pinion's axis, old hub and new (2026-12-13, README "Swing pinion hub"), with the leaf,
the base plate and the servo round it, in the pinion's own frame (z up the spline; x toward the turntable axis).
Writes docs/.pinion_hub_section.json for pinion_hub_picture.py.
    ~/.local/share/crown-cad/bin/python -I tools/pinion_hub_section.py
"""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import wings as Wg  # noqa: E402
from build123d import Box, Location, import_step  # noqa: E402

A = Wg.Parts()
Minv = Wg.loc(np.linalg.inv(Wg.pinion24_mat(0.0, phase=0.0)))
old = import_step(os.path.join(HERE, 'superseded', 'pinion_hub_2026-12-13', 'step', 'pinion24.step'))
base = A.base(0.0)
shapes = {'pinion (old)': old, 'pinion (new)': A.pinion24,
          'leaf': base['leaf'].moved(Minv), 'base plate': base['base_frame'].moved(Minv),
          'swing servo': base['swing_servo'].moved(Minv), 'leaf screws': base['leaf_screws'].moved(Minv)}
slab = Box(40, 0.01, 30, align=None).moved(Location((-20, -0.005, -15)))
out = {}
for k, s in shapes.items():
    c = s & slab
    polys = []
    for f in (c.faces() if c is not None else []):
        n = f.normal_at()
        if abs(n.Y) < 0.99 or f.center().Y > 0:
            continue
        for w in f.wires():
            pts = []
            for e in w.order_edges() if hasattr(w, 'order_edges') else w.edges():
                pts += [(p.X, p.Z) for p in e.positions(np.linspace(0, 1, 12))]
            polys.append([[round(x, 4), round(z, 4)] for x, z in pts])
    out[k] = polys
out['hub'] = Wg.PINION_HUB
json.dump(out, open(os.path.join(HERE, 'docs', '.pinion_hub_section.json'), 'w'))
print({k: len(v) for k, v in out.items() if k != 'hub'})
