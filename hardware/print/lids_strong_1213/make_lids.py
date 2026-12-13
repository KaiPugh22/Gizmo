"""Build both new lids (strong_lids.build), check them, write STEP + STL in the eye frame and a build log."""
import sys, os, json, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, strong_lids as D, lidgeo as g
from build123d import export_step, export_stl
out = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
os.makedirs(out, exist_ok=True)
rep = {}
for lid in ('upper', 'lower'):
    log = {}
    L, N, adds = D.build(lid, log=log)
    export_step(N, os.path.join(out, '%s_lid_strong.step' % lid))
    export_stl(N, os.path.join(out, '%s_lid_strong.stl' % lid), tolerance=0.005, angular_tolerance=0.1)
    bb = N.bounding_box()
    rep[lid] = dict(volume_v66=round(L.volume, 2), volume_new=round(g.vol(N), 2), added=round(g.vol(N) - L.volume, 2),
                    mass_pla_g=round(g.vol(N) * 1.24e-3, 2), mass_v66_g=round(L.volume * 1.24e-3, 2),
                    bbox=[round(v, 2) for v in (bb.min.X, bb.min.Y, bb.min.Z, bb.max.X, bb.max.Y, bb.max.Z)],
                    valid=bool(N.is_valid), solids=len(N.solids()),
                    clips={k: dict(params={kk: vv for kk, vv in v['params'].items()}, blocks=[[round(float(x), 3) for x in b] for b in v['blocks']])
                           for k, v in log.items() if k != 'assemble'}, checks=log.get('assemble'))
    print(lid, rep[lid]['volume_v66'], '->', rep[lid]['volume_new'], 'valid', N.is_valid, log.get('assemble'), flush=True)
json.dump(rep, open(os.path.join(out, 'build_log.json'), 'w'), indent=1, default=str)
