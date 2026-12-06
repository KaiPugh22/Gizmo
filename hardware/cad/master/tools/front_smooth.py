"""The smoothing of the wooden front where the plate meets the eye's ring.

    ~/.local/share/crown-gaze-venv/bin/python -I front_smooth.py

reads   ../ref/eye_v63_bodies.mesh.json (v63's front frame: the ring's face and side),
        ../crest_layout.json (the plate's outline)
writes  ../front_smooth.json (read by fusion_master.py, frontplate 'smooth'),
        ../front-smooth.png

Why and what: ../README.md, "The eye's front: one wooden piece", "Smooth".
"""
import json
import os

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
BODIES = os.path.join(ROOT, 'ref', 'eye_v63_bodies.mesh.json')
LAYOUT = os.path.join(ROOT, 'crest_layout.json')
OUT = os.path.join(ROOT, 'front_smooth.json')
PNG = os.path.join(ROOT, 'front-smooth.png')

FACE_Z = 19.5          # the plate's face (fusion_master.py CREST_FACE_Z)
EDGE_X = 23.5          # the plate's lower edge (crest_layout.json flat_from_x)
RAMP_X0 = 15.0         # the ramp leaves the ring's face here, tangent to it
RAMP_OVER = 6.5        # and runs on flat over the plate this far, past CORNER_X1, so the shoulder curves get their full height
BASE_Z = 13.0          # the ramp body starts here: above every cavity roof under it (13.05 under the block, x > 24)
CORNER_X0 = 17.0       # the shoulder curve leaves the ring's side here, tangent to it
CORNER_X1 = 28.5       # and meets the plate's flared side here, tangent to it
INSET = 0.25           # the corner loop's inner edge runs this far inside the ring and plate, so it overlaps them
SAMPLE = 0.25          # spacing of the ramp's profile points along x


def frame_mesh():
    b = json.load(open(BODIES))['Front frame (6082)']
    return np.array(b['xyz'], float).reshape(-1, 3), np.array(b['idx'], int).reshape(-1, 3)


def face_z(V, T, x, ys=(24.5, 26.0, 31.5, 33.0, 34.0)):
    """The ring's face at x: the top of the frame, the median over a few y (it is the same across)."""
    out = []
    for y in ys:
        best = -np.inf
        for t in T:
            p = V[t]
            if p[:, 0].min() > x or p[:, 0].max() < x or p[:, 1].min() > y or p[:, 1].max() < y:
                continue
            a, b, c = p
            d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(d) < 1e-12:
                continue
            l1 = ((b[1] - c[1]) * (x - c[0]) + (c[0] - b[0]) * (y - c[1])) / d
            l2 = ((c[1] - a[1]) * (x - c[0]) + (a[0] - c[0]) * (y - c[1])) / d
            l3 = 1 - l1 - l2
            if min(l1, l2, l3) < -1e-9:
                continue
            best = max(best, l1 * a[2] + l2 * b[2] + l3 * c[2])
        out.append(best)
    return float(np.median(out))


def side_y(V, T, x, z=5.0):
    """The frame's outer side at x, on the +y side, from its section at z (where its walls are square)."""
    best = 0.0
    for t in T:
        p = V[t]
        s = p[:, 2] - z
        pts = []
        for i in range(3):
            a, b, sa, sb = p[i], p[(i + 1) % 3], s[i], s[(i + 1) % 3]
            if (sa < 0) != (sb < 0):
                pts.append(a + sa / (sa - sb) * (b - a))
        if len(pts) == 2:
            (ax, ay, _), (bx, by, _) = pts
            if (ax - x) * (bx - x) <= 0 and ax != bx:
                y = ay + (x - ax) / (bx - ax) * (by - ay)
                best = max(best, y)
    return best


def hermite(x0, z0, s0, x1, z1, s1, x):
    h = x1 - x0
    t = (x - x0) / h
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * z0 + (t ** 3 - 2 * t ** 2 + t) * h * s0
            + (-2 * t ** 3 + 3 * t ** 2) * z1 + (t ** 3 - t ** 2) * h * s1)


def plate_side(O, x, sign):
    """The plate outline's side at x (above its lower edge), interpolated."""
    s = O[(np.sign(O[:, 1]) == sign) & (O[:, 0] > EDGE_X - 0.1) & (np.abs(O[:, 1]) > 30)]
    s = s[np.argsort(s[:, 0])]
    return float(np.interp(x, s[:, 0], np.abs(s[:, 1])))


def bezier(p0, d0, p1, d1, n=24, k=0.36):
    """A cubic from p0 leaving along d0 to p1 arriving along d1."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    c0 = p0 + k * L * np.asarray(d0) / np.linalg.norm(d0)
    c1 = p1 - k * L * np.asarray(d1) / np.linalg.norm(d1)
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c0 + 3 * (1 - t) * t ** 2 * c1 + t ** 3 * p1


def main():
    V, T = frame_mesh()
    O = np.array(json.load(open(LAYOUT))['outline'], float)
    # the ramp: tangent to the ring's face at RAMP_X0, flat into the plate's face at EDGE_X
    eps = 0.25
    z0 = face_z(V, T, RAMP_X0)
    s0 = (face_z(V, T, RAMP_X0 + eps) - face_z(V, T, RAMP_X0 - eps)) / (2 * eps)
    xs = np.arange(RAMP_X0, EDGE_X + 1e-9, SAMPLE)
    zs = hermite(RAMP_X0, z0, s0, EDGE_X, FACE_Z, 0.0, xs)
    ring = np.array([face_z(V, T, x) for x in xs])
    added = zs - ring
    if added.min() < -0.005:
        raise SystemExit('the ramp dips under the ring face by %.3f at x %.2f' % (-added.min(), xs[added.argmin()]))
    prof = [(float(x), float(z)) for x, z in zip(xs, zs)] + [(EDGE_X + RAMP_OVER, FACE_Z)]
    # the shoulder curves, one each side, as closed loops in the frame's xy plane
    corners = []
    for sign in (1, -1):
        p0 = (CORNER_X0, side_y(V, T, CORNER_X0))
        d0 = (1.0, (side_y(V, T, CORNER_X0 + 0.5) - side_y(V, T, CORNER_X0 - 0.5)) / 1.0)
        p1 = (CORNER_X1, plate_side(O, CORNER_X1, sign))
        d1 = (1.0, (plate_side(O, CORNER_X1 + 0.4, sign) - plate_side(O, CORNER_X1 - 0.4, sign)) / 0.8)
        curve = bezier(p0, d0, p1, d1)
        # it must stand outside both the ring and the plate all the way along
        for x, y in curve[1:-1]:
            inner = side_y(V, T, x) if x < EDGE_X else max(side_y(V, T, x), plate_side(O, x, sign))
            if y < inner - 0.005:
                raise SystemExit('the shoulder curve cuts in at x %.2f: %.3f < %.3f' % (x, y, inner))
        back = [(CORNER_X1, plate_side(O, CORNER_X1, sign) - INSET),
                (EDGE_X - 0.5, side_y(V, T, EDGE_X - 0.5) - INSET),
                (CORNER_X0, side_y(V, T, CORNER_X0) - INSET)]
        loop = [(float(x), float(sign * y)) for x, y in curve] + [(float(x), float(sign * y)) for x, y in back]
        widest = max(y - (side_y(V, T, x) if x < EDGE_X else max(side_y(V, T, x), plate_side(O, x, sign)))
                     for x, y in curve)
        corners.append({"side": "+y" if sign > 0 else "-y", "loop": loop, "widest": round(float(widest), 3)})
    out = {
        "source": "software/utilities/front_smooth.py",
        "frame": "eye native: x up the module, y across, z out of the face; split face z = 0",
        "ramp": {"profile_xz": prof, "base_z": BASE_Z, "x0": RAMP_X0, "edge_x": EDGE_X,
                 "ring_z_at_x0": round(z0, 3), "ring_slope_at_x0": round(float(s0), 4),
                 "added_max": round(float(added.max()), 3), "added_at_edge": round(float(added[-1]), 3)},
        "corners": corners,
        "through_z0": 1.15,
    }
    json.dump(out, open(OUT, 'w'), indent=1)
    print('ramp: ring face %.3f slope %.3f at x %.1f -> %.1f at x %.1f; adds up to %.2f mm (at the plate edge %.2f)' % (
        z0, s0, RAMP_X0, FACE_Z, EDGE_X, added.max(), added[-1]))
    for c in corners:
        print('shoulder %s: up to %.2f mm outside the ring and plate' % (c['side'], c['widest']))
    print('wrote', os.path.normpath(OUT))
    # picture: the section and the plan
    fig, ax = plt.subplots(1, 2, figsize=(13, 5.2))
    xr = np.arange(4, 32, 0.25)
    ax[0].plot(xr, [face_z(V, T, x) if x < EDGE_X else FACE_Z for x in xr], color='0.45', lw=2, label='today: the ring, then the plate')
    ax[0].plot(*np.array(prof).T, color='saddlebrown', lw=2.5, label='smoothed')
    ax[0].fill_between(xs, ring, zs, color='burlywood', alpha=0.6, label='wood added')
    ax[0].set_xlabel('x, up the module (mm)'); ax[0].set_ylabel('z, out of the face (mm)')
    ax[0].set_title('the face along the module, at the shoulders (the same all the way across)')
    ax[0].set_aspect('equal'); ax[0].grid(alpha=0.3); ax[0].legend(loc='lower right', fontsize=8)
    xx = np.arange(8, 34, 0.25)
    for sign in (1, -1):
        ax[1].plot([sign * side_y(V, T, x) for x in xx], xx, color='0.45', lw=1.5)
    s = O[O[:, 0] < 34]
    ax[1].plot(O[:, 1], O[:, 0], '.', color='0.45', ms=1.5)
    for c in corners:
        L = np.array(c['loop'])
        ax[1].fill(L[:, 1], L[:, 0], color='burlywood', alpha=0.7)
        ax[1].plot(L[:24, 1], L[:24, 0], color='saddlebrown', lw=2)
    ax[1].set_xlim(44, -44); ax[1].set_ylim(8, 34); ax[1].set_aspect('equal'); ax[1].grid(alpha=0.3)
    ax[1].set_xlabel('y across (mm), seen from the front'); ax[1].set_title('the outline at the shoulders: grey today, brown smoothed')
    plt.tight_layout(); plt.savefig(PNG, dpi=90)
    print('wrote', os.path.normpath(PNG))


if __name__ == '__main__':
    main()
