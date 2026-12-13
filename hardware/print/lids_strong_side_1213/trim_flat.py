"""Strong lids in plate_1212's exact side pose, the added clip material that hung under the old bed line cut off flat
(Kai 2026-12-13, "have them printed more normally"; the untrimmed lids rested on points). Why: README.md.
reads  ../lids_strong_1213/*_lid_strong.step, pose.json (the fit onto ../plate_1212/lids_side/*_lid_side.stl)
writes build/c2/print/parts/*_lid_strong_side.stl (old side frame, z >= 0 kept, min corner at 0), trim.json"""
import os, json, numpy as np
from build123d import import_step, Box, Location, Pos, export_stl
from OCP.gp import gp_Trsf
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from build123d import Solid, Shape
H = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(os.path.join(H, 'pose.json')))
cfg = json.load(open(os.path.join(H, '..', 'plate_1212', 'lids_side', 'settings.json')))
out = {}
for lid in ('upper', 'lower'):
    s = import_step(os.path.join(H, '..', 'lids_strong_1213', '%s_lid_strong.step' % lid))
    R, t = np.array(P[lid]['R']), np.array(P[lid]['t'])
    T = gp_Trsf(); T.SetValues(*R[0], t[0], *R[1], t[1], *R[2], t[2])
    w = Shape.cast(BRepBuilderAPI_Transform(s.wrapped, T, True).Shape())
    v0 = w.volume
    keep = w & Pos(0, 0, 50) * Box(400, 400, 100)            # z >= 0 in the old side frame: the old bed line
    bb = keep.bounding_box()
    mn = np.array([bb.min.X, bb.min.Y, bb.min.Z])
    keep = Pos(*(-mn)) * keep
    export_stl(keep, os.path.join(H, 'build/c2/print/parts/%s_lid_strong_side.stl' % lid), tolerance=0.005, angular_tolerance=0.1)
    blk = [[b[0] - mn[0], b[1] - mn[0], b[2] - mn[1], b[3] - mn[1], b[4] - mn[2], b[5] - mn[2]]
           for b in cfg['BLOCKERS']['%s_lid_side' % lid]]
    out[lid] = dict(volume_before=round(v0, 2), volume_after=round(keep.volume, 2), cut_off_mm3=round(v0 - keep.volume, 2),
                    min_corner_in_old_frame=mn.round(4).tolist(), blockers=[[round(x, 3) for x in b] for b in blk],
                    solids=len(keep.solids()))
json.dump(out, open(os.path.join(H, 'trim.json'), 'w'), indent=1)
print(json.dumps(out, indent=1))
