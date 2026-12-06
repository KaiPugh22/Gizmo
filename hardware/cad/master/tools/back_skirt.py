"""The back cover's skirt: where the wooden front overhangs the eye's printed back cover, how deep the
cover's own side wall runs, so a skirt can follow it.

    ~/.local/share/crown-gaze-venv/bin/python -I back_skirt.py

reads   ../ref/eye_v63_bodies.mesh.json (the eye's back cover), ../ref/eye_front_built.mesh.json (the front)
writes  ../back_skirt.json (read by fusion_master.py, stage backcover)

Why and what: ../README.md, "The back cover matches the front".
"""
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
BODIES = os.path.join(ROOT, 'ref', 'eye_v63_bodies.mesh.json')
FRONT = os.path.join(ROOT, 'ref', 'eye_front_built.mesh.json')
OUT = os.path.join(ROOT, 'back_skirt.json')

X_FROM, X_TO, STEP = 12.0, 74.0, 1.0   # the skirt is wanted from x 22 (where the front starts to overhang)
NEAR_SIDE = 3.0                        # a vertex this close to the cover's widest |y| at its x is "the side wall"
WINDOW = 1.5                           # +- x window for each sample
ENVELOPE = 4.0                         # +- x over which the shallowest edge is taken


def mesh(d):
    return np.array(d['xyz'], float).reshape(-1, 3), np.array(d['idx'], int).reshape(-1, 3)


def section(v, t, z):
    P = v[t]
    s = P[:, :, 2] - z
    segs = []
    for tri, sv in zip(P, s):
        pts = [tri[i] + sv[i] / (sv[i] - sv[(i + 1) % 3]) * (tri[(i + 1) % 3] - tri[i])
               for i in range(3) if (sv[i] < 0) != (sv[(i + 1) % 3] < 0)]
        if len(pts) == 2:
            segs.append(pts)
    return np.array(segs)


def halfwidth(segs, x):
    best = 0.0
    for a, b in segs:
        if (a[0] - x) * (b[0] - x) <= 0 and a[0] != b[0]:
            best = max(best, abs(a[1] + (x - a[0]) / (b[0] - a[0]) * (b[1] - a[1])))
    return best


def main():
    cv, ct = mesh(json.load(open(BODIES))['Back cover (PC)'])
    fv, ft = mesh(json.load(open(FRONT))['front (proposal, wood)'])
    cs, fs = section(cv, ct, -0.5), section(fv, ft, 2.0)
    xs = np.arange(X_FROM, X_TO + 1e-9, STEP)
    raw = []
    for x in xs:
        m = np.abs(cv[:, 0] - x) < WINDOW
        if not m.any():
            raw.append(np.nan)
            continue
        w = np.abs(cv[m, 1]).max()
        side = m & (np.abs(cv[:, 1]) > w - NEAR_SIDE)
        raw.append(cv[side, 2].min())
    raw = np.array(raw)
    # past the cover's top end there is no wall: carry its last value on
    last = np.where(np.isfinite(raw))[0].max()
    raw[last + 1:] = raw[last]
    # the wall's own edge is a steady ramp; bosses on it reach deeper. Take the shallowest value within
    # +-ENVELOPE, then let it only descend along x, so the skirt's back edge is one clean line
    k = int(round(ENVELOPE / STEP))
    env = np.array([np.nanmax(raw[max(0, i - k):i + k + 1]) for i in range(len(raw))])
    z = np.minimum.accumulate(env)
    over = [(float(x), round(halfwidth(fs, x) - halfwidth(cs, x), 2)) for x in np.arange(14, 72, 2.0)]
    out = {
        "source": "software/utilities/back_skirt.py",
        "frame": "eye native: x up the module, y across, z out of the face; split face z = 0; mm",
        "profile_xz": [[float(x), round(float(v), 3)] for x, v in zip(xs, z)],
        "note": "z of the cover's side wall's back edge at x: the skirt runs from z 0 back to here",
        "front_overhang_by_x": over,
    }
    json.dump(out, open(OUT, 'w'), indent=1)
    print('side wall back edge: %s' % ', '.join('x %.0f: %.1f' % (x, v) for x, v in zip(xs[::6], z[::6])))
    print('front past the cover, per side: %s' % ', '.join('x %.0f: %.1f' % o for o in over if o[1] > 0.2))
    print('wrote', os.path.normpath(OUT))


if __name__ == '__main__':
    main()
