"""Static moments of each wing at the mount (the ear-bolt line, crown x 40, z -5.5) for WINGS_OUT amounts: the wing's
weight and its centre of mass, folded and across the eye. The web's weak-axis moment (the forward lean, about x) does
not change with an outward shift; the in-plane one (about y) grows by the shift times the weight."""
import os, subprocess, json, sys
PY = os.path.expanduser('~/.local/share/crown-cad/bin/python')
CODE = r'''
import sys, json, numpy as np
sys.path.insert(0, %r); import wings as W
A = W.Parts()
rho = lambda k: 2.7 if k.startswith(('blade','cam_','rack_plate','base_frame')) or k in ('cap', 'leaf', 'cassette_clamp') else 0.75 if k.startswith(('block','cap')) else \
    7.85 if k.startswith(('follower','column','carriage','head_screws','turntable_screw','turntable_washer','leaf_screws','hanger_','pivot_washers')) else \
    8.5 if ('sleeve' in k or 'bearings' in k) else 1.24
out = {}
for t, tag in ((0.0, 'folded'), (1.0, 'in')):
    m = 0; mc = np.zeros(3)
    for k, v in A.crown(t).items():
        if k in ('pad_plate', 'side_plate'): continue
        mm = 13.4 if k.endswith('servo') else v.volume / 1000 * rho(k)
        c = v.center(); m += mm; mc += mm * np.array([c.X, c.Y, c.Z])
    cg = mc / m; g = m / 1000 * 9.81
    out[tag] = dict(mass_g=round(m, 1), cg=[round(x, 1) for x in cg], My_Nmm=round(g * (cg[0] - 40.0), 1), Mx_Nmm=round(g * (cg[1] - 105.65), 1))
mt = W.mount('R'); out['mount_g'] = round(mt.volume / 1000 * 2.7, 1)
b = W.mount_flat('R').bounding_box(); out['mount_blank'] = [round(b.size.X, 1), round(b.size.Y, 1), 10]
print(json.dumps(out))
''' % os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
res = {}
for d in (0, 4, 8, 12):
    r = subprocess.run([PY, '-I', '-c', CODE], capture_output=True, text=True, env=dict(os.environ, WINGS_OUT=str(d)))
    res[d] = json.loads(r.stdout.strip().splitlines()[-1]); print(d, res[d])
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'strength.json'), 'w'), indent=1)
