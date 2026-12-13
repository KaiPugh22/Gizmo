"""Write layout_lids.json for build_plate_blockers.py: positions, per-object settings and support-blocker boxes.

Blockers: thin boxes along both edges of each lid (the leading edge, which shows, and the trailing edge), in the
posed part STL's own coordinates (min corner at 0). Each box covers the edge face plus 1 mm of inner face next to it,
so no support lands on or at the corner of an edge. The inner face there slopes 26-34 deg from horizontal, so it
prints unsupported. See README.md."""
import os, sys, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import stl_io, check_gcode as cg
BIN, MY, ZLO, ZHI = 2.5, 1.0, 1.0, 0.3
OVR = dict(enable_support='1', support_type='normal(auto)', support_style='snug', support_on_build_plate_only='1', support_threshold_angle='30',
           brim_type='no_brim', support_top_z_distance='0.16', support_interface_top_layers='3', support_interface_spacing='0.2',
           support_interface_pattern='rectilinear', support_object_xy_distance='0.5', seam_position='back')
blk = {}
for n in ['upper_lid', 'lower_lid']:
    V = stl_io.read(os.path.join(HERE, 'build', 'c2', 'print', 'parts', n + '.stl'))
    cls = cg.classify(n); E = V[:len(cls)]; boxes = []
    for edge in ('lead', 'trail'):
        P = E[cls == edge].reshape(-1, 3)
        for x0 in np.arange(P[:, 0].min(), P[:, 0].max() + 1e-6, BIN):
            q = P[(P[:, 0] >= x0 - 1e-6) & (P[:, 0] <= x0 + BIN + 1e-6)]
            if len(q) == 0: continue
            boxes.append([round(float(v), 3) for v in (q[:, 0].min() - 0.2, q[:, 0].max() + 0.2, q[:, 1].min() - MY, q[:, 1].max() + MY,
                                                         max(0.0, q[:, 2].min() - ZLO), q[:, 2].max() + ZHI)])
    blk[n] = boxes; print(n, len(boxes), 'blocker boxes')
json.dump({'title': 'Eyelids clean reprint 2026-12-10', 'AT': [128, 128], 'POS': {'upper_lid': [0, 0], 'lower_lid': [0, 44]},
           # lower lid: Z gap 0.24, not 0.16. At 0.16 the flanks of 2-3 interface lines sat 0.17-0.24 under the inner corner
           # of its leading edge (independent check, 2026-12-10; README.md). Wider edge blockers did not move them.
           'OVR': {'upper_lid': dict(OVR), 'lower_lid': dict(OVR, support_top_z_distance='0.24')}, 'BLOCKERS': blk}, open(os.path.join(HERE, 'layout_lids.json'), 'w'), indent=1)
