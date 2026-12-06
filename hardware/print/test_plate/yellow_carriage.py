"""The yellow stone's prong carriage again, with its seat narrowed to the stone's calipered width.

    ~/.local/share/crown-gaze-venv/bin/python -I hardware/print/test_plate/yellow_carriage.py

Builds with the eye project's own stones.py (read, never edited), so it is the same carriage
as the v12 plate's in every respect but two: the traced outline is squeezed along its short
axis to WIDTH, and both ears sit flat on the bed so it prints without support.  Why, in
README.md.  Needs matplotlib, which the crown-cad python lacks; the gaze venv has it.
"""
import math
import os
import sys

STONES_DIR = os.path.expanduser('~/Downloads/ThirdEye_v6_STL/claude_code/stones')
sys.path.insert(0, STONES_DIR)

import numpy as np
import stones as S

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'stl', 'carriage_yellow_v2.stl')
WIDTH = 19.35      # the stone's short side: calipered 19.0, traced 20.1 (README)


def min_box(p):
    """Angle (deg) and extents (long, short) of the smallest-area box round p."""
    best = None
    for deg in np.arange(0.0, 180.0, 0.1):
        a = math.radians(deg)
        q = p @ np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        w, h = np.ptp(q[:, 0]), np.ptp(q[:, 1])
        if best is None or w * h < best[0]:
            best = (w * h, deg, w, h)
    _, deg, w, h = best
    return deg, max(w, h), min(w, h), (w >= h)


def squeeze(p, width):
    """Scale p along its min-box short axis, about its centre, so that side becomes `width`."""
    deg, long_, short, x_is_long = min_box(p)
    a = math.radians(deg)
    u = np.array([math.cos(a), math.sin(a)])            # the box's first axis in p's frame
    v = np.array([-math.sin(a), math.cos(a)])
    s_ax = v if x_is_long else u                        # the short one
    c = 0.5 * (p.min(0) + p.max(0))
    t = (p - c) @ s_ax
    return p + np.outer(t * (width / short - 1.0), s_ax), long_, short


T = S._traces()
real = np.array(T['tum_yellow']['loop'], float)
real -= 0.5 * (real.min(0) + real.max(0))
narrow, long_, short = squeeze(real, WIDTH)
_, long2, short2, _ = min_box(narrow)
print('yellow as traced %.2f x %.2f (smallest box)  ->  %.2f x %.2f' % (long_, short, long2, short2))

flat = S.mount_for('carriage_yellow')
flat['ear_dz'] = (0.0, 0.0)
S.mount_for = lambda name: dict(flat)                   # both ears on the bed, no support

# v12's carriage, then the same pipeline with the narrowed outline put in the trace's place
old_tris, old = S.carriage('yellow', S.angular(S.traced('tum_yellow', close_r=2.0)), 11.0)
T['tum_yellow']['loop'] = narrow.tolist()
tris, info = S.carriage('yellow', S.angular(S.traced('tum_yellow', close_r=2.0)), 11.0)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
n = S.write_stl(OUT, tris)
v = S.verify(OUT)
print('seat %s (v12 %s)  outer %s  prong top %.1f  LED %s  holes %s' % (
    info['seat'], old['seat'], info['outer'], info['prong_h'], info['led'], info['holes']))
print('%s: %d triangles, %s, %.2f cm3, bb %s' % (os.path.basename(OUT), n,
      'closed' if v['ok'] else 'UNPAIRED %d' % v['unpaired'], v['vol'], v['bb']))
print('room for the stone, best placement:  the stone at %.2f wide %+.2f (v12: the trace in its seat %+.2f);'
      '  the trace in the new seat %+.2f' % (
          WIDTH, S.fits(narrow, info['pocket']), S.fits(real, old['pocket']), S.fits(real, info['pocket'])))
