"""Hub cover A's outline as lines and arcs, for fusion_master.py to draw.

    ~/.local/share/crown-gaze-venv/bin/python -I hub_outline.py

reads   ../caps_design.json (hub_cover: the traced outline, software/utilities/cap_shapes.py),
        ../ref/eye_v63_bodies.mesh.json (the eye's back cover: its half width),
        ../../engravings/design_A.json (the hub covers' crescent and star)
writes  ../hub_outline.json (read by fusion_master.py, stage hubcovers)

Why and what: ../docs/cap-shapes.md, "As built".
"""
import json
import math
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
CAPS = os.path.join(ROOT, 'caps_design.json')
BODIES = os.path.join(ROOT, 'ref', 'eye_v63_bodies.mesh.json')
ART = os.path.join(ROOT, '..', 'engravings', 'design_A.json')
OUT = os.path.join(ROOT, 'hub_outline.json')

NOSE_R = 33.7 + 0.6        # fusion_master.py EYE_DISC_R + HUB_EYE_GAP
FLANK_Y = 34.1 + 0.6       # EYE_SIDE_TOP + HUB_EYE_GAP
LEAN = (-3.0, -0.5)        # the 0.4 jog at x -0.5 leaned out over this run of x (cap-shapes.md)
EYE_GAP = 0.6              # to the eye's housing
HOUSING_Z = (-25.0, -2.0)  # the housing's half width is taken over this z (as software/utilities/cap_shapes.py does)
FILLET = {"eye": 1.5, "top": 1.9, "outer": 3.0}   # cap-shapes.md; fusion_master.py HUB_FILLET
POCKET_BACK_Y = 34.36 - 2.5 + 20.642   # the tab pocket's face at the cover's back (cap-shapes.md, hood back)
SLOT_SEAT_Y = 48.0         # SADDLE_XL + 0.5: where the seat on the ear stops and the slot starts
SLOT_INTO_SEAT_Y = 47.0
SLOT_PAST_ARC = 60.0


def caps_slot_roof(caps):
    """The slot's roof, native z, from cap_shapes.py's note ('cut from the back up to z -15.29 ...')."""
    note = caps['outboard_of_the_ear']['straight_arm_slot']
    return float(note.split('up to z ')[1].split(' ')[0])


def circle_fit(P):
    A = np.c_[2 * P, np.ones(len(P))]
    b = (P ** 2).sum(1)
    c = np.linalg.lstsq(A, b, rcond=None)[0]
    return c[:2], math.sqrt(c[2] + c[:2] @ c[:2])


def ang(p):
    """Angle from +y toward +x, the way the top and bottom edges are radii of the eye."""
    return math.atan2(p[0], p[1])


def on_ray(a, r):
    return np.array([r * math.sin(a), r * math.cos(a)])


def corner(a_line, r_arc, R, side):
    """A round of radius R tangent to the ray at angle a_line and inside the circle r_arc.
    side +1: the round lies at smaller angle than the ray (below the top edge); -1: larger (above the bottom edge)."""
    d = r_arc - R
    da = math.asin(R / d)
    ac = a_line - side * da
    c = on_ray(ac, d)
    t_line = on_ray(a_line, math.sqrt(d * d - R * R))
    t_arc = on_ray(ac, r_arc)
    return c, t_line, t_arc


def housing_half_width(xs):
    b = json.load(open(BODIES))['Back cover (PC)']
    V = np.array(b['xyz'], float).reshape(-1, 3)
    T = np.array(b['idx'], int).reshape(-1, 3)
    P = V[T]
    k = (P[:, :, 2].max(1) > HOUSING_Z[0]) & (P[:, :, 2].min(1) < HOUSING_Z[1])
    P = P[k]
    out = []
    for x in xs:
        s = P[(P[:, :, 0].min(1) <= x) & (P[:, :, 0].max(1) >= x)]
        best = 0.0
        for tri in s:
            for i in range(3):
                a, b2 = tri[i], tri[(i + 1) % 3]
                if (a[0] - x) * (b2[0] - x) <= 0 and a[0] != b2[0]:
                    t = (x - a[0]) / (b2[0] - a[0])
                    zz = a[2] + t * (b2[2] - a[2])
                    if HOUSING_Z[0] <= zz <= HOUSING_Z[1]:
                        best = max(best, abs(a[1] + t * (b2[1] - a[1])))
        out.append(best)
    return np.array(out)


def seg_points(seg, n=60):
    if seg["kind"] == "line":
        a, b = np.array(seg["pts"][0]), np.array(seg["pts"][1])
        return a + np.linspace(0, 1, n)[:, None] * (b - a)
    if seg["kind"] == "arc":
        c = np.array(seg["centre"])
        a0, a1 = seg["a0"], seg["a1"]
        t = np.linspace(a0, a1, n)
        return c + seg["r"] * np.c_[np.sin(t), np.cos(t)]
    return np.array(seg["pts"])


def main():
    caps = json.load(open(CAPS))['hub_cover']
    O = np.array(caps['outline'])
    r = np.hypot(O[:, 0], O[:, 1])
    # the traced outline, read back as what cap_shapes.py drew it as
    r_out = float(np.median(r[(O[:, 1] > 50) & (O[:, 0] > -24) & (O[:, 0] < 3.7)]))
    top = O[(O[:, 0] > 5.1) & (O[:, 1] > 36.5) & (O[:, 1] < 53.0)]
    a_top = float(np.median([ang(p) for p in top]))
    bot = O[(O[:, 0] < -17.3) & (O[:, 1] < 46.0) & (O[:, 1] > 30.7)]
    a_bot = float(np.median([ang(p) for p in bot]))
    _, R_top = circle_fit(O[(O[:, 0] > 4.0) & (O[:, 1] > 54.3)])
    _, R_bot = circle_fit(O[(O[:, 0] < -24.5) & (O[:, 1] > 46.4) & (O[:, 1] < 52.6)])
    R_top, R_bot = round(R_top * 4) / 4, round(R_bot * 4) / 4
    # the housing's own corner above x 3.7, 0.6 off it, till it meets the top edge
    xs = np.round(np.arange(-20.0, 6.01, 0.1), 3)
    hw = housing_half_width(xs) + EYE_GAP
    eye_y = np.maximum(hw, FLANK_Y)
    top_y = xs / math.tan(a_top)              # the top edge's y at x
    j = int(np.argmax((eye_y <= top_y + 1e-9) & (xs > 0)))
    # where the eye side leaves the flank, and where it meets the top edge (interpolated)
    i0 = int(np.argmax((hw > FLANK_Y) & (xs > 0)))
    x_h0 = float(xs[i0 - 1] + (FLANK_Y - hw[i0 - 1]) / (hw[i0] - hw[i0 - 1]) * 0.1)
    f = (eye_y - top_y)
    x_j = float(xs[j - 1] + f[j - 1] / (f[j - 1] - f[j]) * 0.1)
    hx = np.r_[x_h0, xs[(xs > x_h0 + 0.05) & (xs < x_j - 0.05)], x_j]
    hy = np.r_[FLANK_Y, np.interp(hx[1:-1], xs, eye_y), x_j / math.tan(a_top)]
    house = [[float(a), float(b)] for a, b in zip(hx, hy)]
    # the corners
    c_t, t_top, t_arc_top = corner(a_top, r_out, R_top, +1)
    c_b, t_bot, t_arc_bot = corner(a_bot, r_out, R_bot, -1)
    n_pt = on_ray(a_bot, NOSE_R)              # the bottom edge meets the nose square
    l0 = np.array([LEAN[0], math.sqrt(NOSE_R ** 2 - LEAN[0] ** 2)])
    l1 = np.array([LEAN[1], FLANK_Y])
    segs = [
        {"name": "nose", "group": "eye", "kind": "arc", "centre": [0.0, 0.0], "r": NOSE_R,
         "a0": ang(n_pt), "a1": ang(l0)},
        {"name": "lean", "group": "eye", "kind": "line", "pts": [l0.tolist(), l1.tolist()]},
        {"name": "flank", "group": "eye", "kind": "line", "pts": [l1.tolist(), [x_h0, FLANK_Y]]},
        {"name": "housing", "group": "eye", "kind": "spline", "pts": house},
        {"name": "top edge", "group": "top", "kind": "line", "pts": [house[-1], t_top.tolist()]},
        {"name": "top corner", "group": "outer", "kind": "arc", "centre": c_t.tolist(), "r": R_top,
         "a0": ang(t_top - c_t), "a1": ang(t_arc_top - c_t)},
        {"name": "outer arc", "group": "outer", "kind": "arc", "centre": [0.0, 0.0], "r": r_out,
         "a0": ang(t_arc_top), "a1": ang(t_arc_bot)},
        {"name": "bottom corner", "group": "outer", "kind": "arc", "centre": c_b.tolist(), "r": R_bot,
         "a0": ang(t_arc_bot - c_b), "a1": ang(t_bot - c_b)},
        {"name": "bottom edge", "group": "outer", "kind": "line", "pts": [t_bot.tolist(), n_pt.tolist()]},
    ]
    # every arc also as three points, which is how Fusion draws it
    for s in segs:
        if s["kind"] == "arc":
            p = seg_points(s, 3)
            s["three"] = p.tolist()
    loop = np.vstack([seg_points(s)[:-1] for s in segs])

    # checks: against the traced outline, the eye, the engraving
    def dist_to_poly(P, Q):
        """Each point of P to the closed polyline Q."""
        A, B = Q, np.roll(Q, -1, axis=0)
        AB = B - A
        t = np.clip(((P[:, None, :] - A[None]) * AB[None]).sum(2) / (AB ** 2).sum(1)[None], 0, 1)
        C = A[None] + t[..., None] * AB[None]
        return np.linalg.norm(P[:, None, :] - C, axis=2).min(1)
    dev = dist_to_poly(O, loop)
    rl = np.hypot(loop[:, 0], loop[:, 1])
    nose_in = float((rl[loop[:, 1] < 34.6] - NOSE_R).min())
    eye_pts = loop[(loop[:, 0] > -20.0) & (loop[:, 0] < x_j) & (loop[:, 1] < 37)]
    house_gap = float((eye_pts[:, 1] - np.interp(eye_pts[:, 0], xs, hw - EYE_GAP)).min())
    art = json.load(open(ART))['hub_covers']['hub_cover_R']
    E = np.vstack([np.array(p) for p in art['polys']])
    margins = {}
    for g in ("eye", "top", "outer"):
        G = np.vstack([seg_points(s, 400) for s in segs if s["group"] == g])
        d = np.linalg.norm(E[:, None, :] - G[None], axis=2).min()
        margins[g] = {"to_edge": round(float(d), 3), "fillet": FILLET[g], "to_flat": round(float(d - FILLET[g]), 3)}
    # the hood's back: the wall left outside the tab pocket where the pocket reaches the outline
    fine = np.vstack([seg_points(s, 2000)[:-1] for s in segs])
    A, B = fine, np.roll(fine, -1, axis=0)
    thin = []
    for x in np.arange(5.0, fine[:, 0].max(), 0.01):
        m = (A[:, 0] - x) * (B[:, 0] - x) <= 0
        m &= A[:, 0] != B[:, 0]
        ys = A[m, 1] + (x - A[m, 0]) / (B[m, 0] - A[m, 0]) * (B[m, 1] - A[m, 1])
        if len(ys) < 2:
            continue
        y_in, y_end = ys.min(), ys.max()
        if y_in > POCKET_BACK_Y:
            continue                      # the pocket does not reach the outline in this row
        wall = y_end - POCKET_BACK_Y
        if wall < 2.5:
            thin.append((round(float(x), 2), round(float(wall), 3)))
    big = np.argsort(-dev)[:6]
    print('traced points furthest off:', [(O[i].round(2).tolist(), round(float(dev[i]), 3)) for i in big])
    area = 0.5 * abs(np.dot(loop[:, 0], np.roll(loop[:, 1], -1)) - np.dot(loop[:, 1], np.roll(loop[:, 0], -1)))
    # the straight arm's slot: where it runs along the outer arc it is pushed out past it, and where
    # it meets the seat at y 48 it is run on into the seat, so it cuts through both instead of
    # leaving faces that coincide with them
    S = np.array(caps['outboard_of_the_ear']['slot_outline'], float)
    rs = np.hypot(S[:, 0], S[:, 1])
    on_arc = (np.abs(rs - r_out) < 0.03) & (S[:, 1] > 50)
    S[on_arc] *= (SLOT_PAST_ARC / rs[on_arc])[:, None]
    S[S[:, 1] < SLOT_SEAT_Y + 0.05, 1] = SLOT_INTO_SEAT_Y
    cr = lambda u, v: u[0] * v[1] - u[1] * v[0]
    for i in range(len(S)):
        for j in range(i + 2, len(S)):
            if i == 0 and j == len(S) - 1:
                continue
            a, b, c, d2 = S[i], S[(i + 1) % len(S)], S[j], S[(j + 1) % len(S)]
            if cr(b - a, c - a) * cr(b - a, d2 - a) < 0 and cr(d2 - c, a - c) * cr(d2 - c, b - c) < 0:
                raise SystemExit('the arm slot crosses itself between points %d and %d' % (i, j))
    out = {
        "source": "software/utilities/hub_outline.py, from caps_design.json's traced outline",
        "frame": "the eye's native frame: x up the module, y across (+y the wearer's right), mm; hub_cover_R, the L cover is y -> -y",
        "angles_note": "arc angles a0 -> a1 are measured from +y toward +x about the arc's centre",
        "read_back": {"outer_r": round(r_out, 3), "top_edge_deg": round(math.degrees(a_top), 3),
                      "bottom_edge_deg": round(math.degrees(a_bot), 3), "top_corner_r": R_top, "bottom_corner_r": R_bot,
                      "housing_from_x": round(x_h0, 3), "housing_to_x": round(x_j, 3)},
        "segments": segs,
        "fillet": FILLET,
        "arm_slot": {"roof_z": caps_slot_roof(caps), "outline": S.round(4).tolist(),
                     "note": "cut from the cover's back up to roof_z; %d points pushed out to r %.1f past the outer arc, "
                             "the y %.1f edge run on to y %.1f into the seat" % (int(on_arc.sum()), SLOT_PAST_ARC, SLOT_SEAT_Y, SLOT_INTO_SEAT_Y)},
        "checks": {
            "traced_outline_off_by_max": round(float(dev.max()), 3),
            "traced_outline_off_by_p95": round(float(np.percentile(dev, 95)), 3),
            "nose_r_least_minus_wanted": round(nose_in, 4),
            "housing_gap_least": round(house_gap, 3),
            "engraving": margins,
            "hood_back_wall_under_2.5": thin,
            "area_mm2": round(float(area), 1),
        },
    }
    json.dump(out, open(OUT, 'w'), indent=1)
    print(json.dumps(out["read_back"]))
    print(json.dumps(out["checks"], indent=1))
    print('wrote', os.path.normpath(OUT))


if __name__ == '__main__':
    main()
