"""The eye's PETG click pins: six copies of ../../cad/master/eye_links/click_pin_print.stl (2 + 4 spares), as posed
there (head on the bed, shank up), each on a modelled 5 mm ring brim. Writes the parts, layout_pins.json, and pins.3mf.
Why this pose and these settings: README.md.      ~/.local/share/crown-gaze-venv/bin/python -I make_plate.py
"""
import json, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, '..', '..', 'cad', 'master', 'eye_links', 'click_pin_print.stl'))
PARTS = os.path.join(HERE, 'build', 'c2', 'print', 'parts')
N, PITCH = 6, 18.0      # the ring is r 6.8, so 4.4 between rings
OVR = {'brim_type': 'no_brim', 'enable_support': '0', 'wall_loops': '3'}
# The slit runs to the bed and an Orca brim dips into its mouth, so the brim is modelled instead (README.md):
# one 0.2 first layer, a ring 0.1 off the head's r 1.7 bed outline (Orca's brim_object_gap), 5 wide.
R0, W, T, SEG = 1.7 + 0.1, 5.0, 0.2, 96
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])


def ring():
    a = np.linspace(0, 2 * np.pi, SEG + 1)[:-1]; b = np.roll(a, -1); tris = []
    P = lambda r, t, z: (r * np.cos(t), r * np.sin(t), z)
    Ri, Ro = R0, R0 + W
    for t0, t1 in zip(a, b):
        tris += [(P(Ri, t0, 0), P(Ro, t1, 0), P(Ro, t0, 0)), (P(Ri, t0, 0), P(Ri, t1, 0), P(Ro, t1, 0)),      # bottom
                 (P(Ri, t0, T), P(Ro, t0, T), P(Ro, t1, T)), (P(Ri, t0, T), P(Ro, t1, T), P(Ri, t1, T)),      # top
                 (P(Ro, t0, 0), P(Ro, t1, 0), P(Ro, t1, T)), (P(Ro, t0, 0), P(Ro, t1, T), P(Ro, t0, T)),      # outer
                 (P(Ri, t0, 0), P(Ri, t1, T), P(Ri, t1, 0)), (P(Ri, t0, 0), P(Ri, t0, T), P(Ri, t1, T))]      # inner
    return np.array(tris, float)

os.makedirs(PARTS, exist_ok=True)
pos, ovr = {}, {}
for i in range(N):
    n = 'click_pin_%d' % (i + 1)
    b = open(SRC, 'rb').read(); k = int.from_bytes(b[80:84], 'little')
    pin = np.frombuffer(b, dt, count=k, offset=84)['v'].astype(float)
    v = np.concatenate([pin, ring()]); out = np.zeros(len(v), dt); out['v'] = v
    e = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); out['n'] = e / np.linalg.norm(e, axis=1)[:, None]
    open(os.path.join(PARTS, n + '.stl'), 'wb').write(b'click pin + ring brim'.ljust(80, b' ')
                                                       + len(v).to_bytes(4, 'little') + out.tobytes())
    pos[n] = [100 + PITCH * (i % 3), 110 + PITCH * (i // 3)]
    ovr[n] = dict(OVR)
json.dump({'POS': pos, 'OVR': ovr, 'title': 'Eye click pins 2026-12-11: 6 (2 + 4 spare), PETG, head down'},
          open(os.path.join(HERE, 'layout_pins.json'), 'w'), indent=1)
subprocess.run([sys.executable, '-I', os.path.join(HERE, 'build_plate_blockers.py'), os.path.join(HERE, 'pins.3mf'),
                os.path.join(HERE, 'layout_pins.json')], check=True,
               env=dict(os.environ, THIRDEYE_ROOT=os.path.join(HERE, 'build'), THIRDEYE_VER='c2'))
