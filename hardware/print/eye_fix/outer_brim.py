"""A brim on the OUTSIDE of the print-in-place gimbal only (Kai, 2026-12-09: the A1 has bed adhesion issues; "a brim on
the outside of the gimbal, but not ... where it is print in place").

    <python with trimesh, shapely> -I outer_brim.py

Orca's brim (even "outer only") also rings the yaw member inside the ring, which would fuse the print-in-place gap.
So the brim is modelled: a one-layer flange (0.2 mm, the first layer) round the outside of the core's first-layer
outline, 0.1 mm off it (a slicer brim's object gap), 5 mm wide. The outline's holes are filled first, so nothing
lands inside the ring. Writes build_master_brim/c2/print/parts/core_pip.stl (core plus flange, one object).
"""
import os
import numpy as np, trimesh
from shapely.geometry import Polygon
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'build_master/c2/print/parts/core_pip.stl')
OUT = os.path.join(HERE, 'build_master_brim/c2/print/parts'); os.makedirs(OUT, exist_ok=True)
WIDTH, GAP, T = 5.0, 0.1, 0.2

core = trimesh.load(SRC, process=False)
s = core.section(plane_origin=(0, 0, 0.1), plane_normal=(0, 0, 1))
p, _ = s.to_2D(to_2D=np.eye(4))
outline = unary_union([Polygon(q.exterior) for q in p.polygons_full]).buffer(0)      # holes filled
outer = unary_union([Polygon(q.exterior) for q in ([outline] if outline.geom_type == 'Polygon' else outline.geoms)])
flange = outer.buffer(WIDTH, 64).difference(outer.buffer(GAP, 64))
parts = [flange] if flange.geom_type == 'Polygon' else list(flange.geoms)
meshes = [trimesh.creation.extrude_polygon(q, T) for q in parts if q.area > 0.5]
out = trimesh.util.concatenate([core] + meshes)
out.export(os.path.join(OUT, 'core_pip.stl'))
print('first-layer outline %.0f mm2; flange %.0f mm2 in %d piece(s), inner edge %.1f off the outline; wrote %s'
      % (outer.area, flange.area, len(meshes), GAP, out.extents.round(2).tolist()))
