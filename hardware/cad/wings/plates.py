"""
The 6061 plates of one wing nested on one sheet of 6061 (W.PLATE_T thick, 2.0 since 2026-12-09) (Kai, 2026-12-09: "What size stock ... are the plates
built at? What's the length of each one? And are the cams set up for them?").

    ~/.local/share/crown-cad/bin/python -I plates.py        writes step/plates_{R,L}.step, docs/plate-nest-{R,L}.png,
                                                            and the nest into wings.json ("plates")

Each wing's six plates (three blades, three cam plates) go on one sheet, all cut from the top in one setup:
  - blades visible face up: the feather engraving, the through M3 follower holes (thread-milled) and the 4.1 bore
    are all from the top;
  - cam plates: her slot, the guide slots and the bolt holes, all through; cam plate 0's two carriage-bolt holes are
    2.5 pilots, thread-milled M3 like the followers.
Gaps: 9.2 between parts: each part's own 3.175 channel, twice, plus a 2.85 web left standing, so the waste stays
joined to the frame for the freeing cut (Kai's rule). 10 to the sheet's edge (tape and clamps). The Z1's travel limits a program
to about 175 x 175 (memory: carvera-z1-machine), checked below. Rationale: README "Plates".
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tools'))
import wings as W  # noqa: E402
from build123d import Axis, Compound, Location, export_step  # noqa: E402

GAP, EDGE, BIT, TRAVEL = 9.2, 10.0, 3.175, 175.0   # GAP: each part's own 3.175 channel, twice, plus a 2.85 web


def dist(a, b):
    """Exact B-rep distance, used once on the finished layout."""
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    d = BRepExtrema_DistShapeShape(a.wrapped, b.wrapped)
    d.Perform()
    return d.Value()


def outline2d(shape):
    """The plate's outer outline as 2D points every 0.1 mm (its biggest flat face)."""
    f = max([f for f in shape.faces() if abs(f.normal_at().Z) > 0.999], key=lambda f: f.area)
    return np.array(W.wire_points(f.outer_wire(), 0.1))


def plates(side):
    """The six plates as cut, top face up (no plate has a feature on its underside)."""
    out = {}
    for i, n in enumerate(W.RIB_NAMES):
        out['blade_' + n] = W.blade_part(i)
        out['cam_' + n] = W.cam_plate(i).moved(Location((0, 0, -W.CAM_Z[i])))
    if side == 'L':
        from build123d import Plane
        out = {k: v.mirror(Plane.YZ) for k, v in out.items()}
    return out


def rot2(p, deg):
    c, s_ = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return p @ np.array([[c, s_], [-s_, c]])


def nest(side):
    from scipy.spatial import cKDTree
    P = plates(side)
    O = {k: outline2d(v) for k, v in P.items()}
    placed = []                                            # (name, rot, offset, points)

    def gap(pts):
        return min(cKDTree(q).query(pts)[0].min() for _, _, _, q in placed) if placed else 99.0

    def slide(pts, axis, hi, lo):
        def at_(v):
            d = np.zeros(2)
            d[axis] = v - pts[:, axis].min()
            return pts + d
        if gap(at_(lo)) >= GAP:
            return at_(lo)
        for _ in range(30):
            mid = 0.5 * (hi + lo)
            if gap(at_(mid)) >= GAP:
                hi = mid
            else:
                lo = mid
        return at_(hi)

    top = EDGE
    for n in W.RIB_NAMES:                                  # blades in rows, each slid down onto the ones below
        k = 'blade_' + n
        best = None
        for rot in (0, 180):
            q = rot2(O[k], rot)
            q = q + np.array([EDGE - q[:, 0].min(), 0.0])
            q = slide(q, 1, top + 40.0, EDGE) if placed else q + np.array([0, EDGE - q[:, 1].min()])
            if best is None or q[:, 1].max() < best[0][:, 1].max():
                best = (q, rot)
        q, rot = best
        placed.append((k, rot, None, q))
        top = max(top, q[:, 1].max())
    xr = EDGE
    for n in W.RIB_NAMES:                                  # cam plates in a row above, slid left, then down
        k = 'cam_' + n
        q = O[k] + np.array([0.0, top + 30.0 - O[k][:, 1].min()])
        q = slide(q, 0, xr + 60.0, EDGE)
        q = slide(q, 1, q[:, 1].min(), EDGE)
        placed.append((k, 0, None, q))
        xr = q[:, 0].max()
    parts, layout = {}, {}
    for k, rot, _, q in placed:
        o = rot2(O[k], rot)
        d = q[0] - o[0]                                    # the translation that took the rotated outline there
        parts[k] = P[k].rotate(Axis.Z, rot).moved(Location((float(d[0]), float(d[1]), 0)))
        bb = parts[k].bounding_box()
        layout[k] = dict(rot_deg=rot, at=[round(bb.min.X, 2), round(bb.min.Y, 2)],
                         size=[round(bb.max.X - bb.min.X, 1), round(bb.max.Y - bb.min.Y, 1)])
    xs = [p.bounding_box().max.X for p in parts.values()]
    ys = [p.bounding_box().max.Y for p in parts.values()]
    env = (max(xs) - EDGE, max(ys) - EDGE)
    sheet = tuple(float(5 * np.ceil((e + 2 * EDGE) / 5)) for e in env)
    vals = list(parts.values())
    gaps = min(dist(a, b) for i, a in enumerate(vals) for b in vals[i + 1:])
    return parts, dict(side=side, sheet_mm=[sheet[0], sheet[1], W.PLATE_T], parts_envelope_mm=[round(e, 1) for e in env],
                       program_range_mm=[round(e + BIT, 1) for e in env], fits_z1_travel=bool(max(env) + BIT <= TRAVEL),
                       least_gap_mm=round(gaps, 2), gap=GAP, edge=EDGE, layout=layout)


def picture(parts, info, fn):
    from PIL import Image, ImageDraw, ImageFont
    from mesh import triangles
    s = 5.0
    Wd, Hd = info['sheet_mm'][0], info['sheet_mm'][1]
    img = Image.new('RGB', (int(Wd * s) + 260, int(Hd * s) + 90), (255, 255, 255))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 18)
    fs = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 13)
    ox, oy = 20, 50

    def px(x, y):
        return ox + x * s, oy + (Hd - y) * s
    d.rectangle([px(0, Hd), px(Wd, 0)], fill=(232, 233, 236), outline=(120, 120, 120))
    for k, p in parts.items():
        t, _ = triangles(p, 0.05)
        top = t[(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2] > 1e-9) & (t[:, :, 2].min(1) > W.PLATE_T - 0.1)]
        for tri in top:
            d.polygon([px(*v[:2]) for v in tri], fill=(170, 175, 185))
        bb = p.bounding_box()
        cx, cy = px(0.5 * (bb.min.X + bb.max.X), 0.5 * (bb.min.Y + bb.max.Y))
        lab = '%s  %.0f x %.0f' % (k.replace('_', ' '), bb.max.X - bb.min.X, bb.max.Y - bb.min.Y)
        w = d.textlength(lab, font=fs)
        d.rectangle([cx - w / 2 - 3, cy - 9, cx + w / 2 + 3, cy + 9], fill=(255, 255, 255))
        d.text((cx - w / 2, cy - 8), lab, fill=(20, 20, 20), font=fs)
    d.text((20, 12), 'Wing %s plates on %g x %g x %.1f 6061: one setup, top face up; gaps %g, edges %g; least gap %.1f'
           % (info['side'], Wd, Hd, W.PLATE_T, GAP, EDGE, info['least_gap_mm']), fill=(0, 0, 0), font=f)
    img.save(fn)
    return fn


if __name__ == '__main__':
    rep = {}
    for side in ('R', 'L'):
        parts, info = nest(side)
        export_step(W.named(parts, 'plates %s (%.1f 6061)' % (side, W.PLATE_T)), os.path.join(HERE, 'step', 'plates_%s.step' % side))
        info['picture'] = picture(parts, info, os.path.join(HERE, 'docs', 'plate-nest-%s.png' % side))
        rep[side] = info
        print(json.dumps({k: v for k, v in info.items() if k != 'layout'}, indent=1))
    path = os.path.join(HERE, 'wings.json')
    j = json.load(open(path)) if os.path.exists(path) else {}
    j['plates'] = rep
    json.dump(j, open(path, 'w'), indent=1)
