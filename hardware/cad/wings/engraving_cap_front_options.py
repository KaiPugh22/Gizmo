"""
Front cap engraving: options after Kai turned down the feather (2026-12-11: "I dont like the wings front cap
engraving"). Depth maps first, borderless, nothing in CAD. Why each option is what it is: README, "Front cap engraving:
options (2026-12-11)".

    ~/.local/share/crown-cad/bin/python -I engraving_cap_front_options.py

engraving/cap_front_options/<name>.png (16-bit depth map, 0.05 mm a pixel, white untouched, black = 1.0 deep),
<name>_mask.png, <name>.json, and the sheet docs/engraving-cap-front-options.png. The face, frame and view are
engraving_caps.front_cap()'s: the top face seen from the front of the head, W x right, y up; the pivot column is at (0, 0).
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import engraving_caps as EC  # noqa: E402
import wings as W  # noqa: E402

DM = EC.DM
OUT = os.path.join(HERE, 'engraving', 'cap_front_options')
BLACK = 1.0
CLEAR = W.CAP_CHAMFER + 1.2        # every cut this far inside the outline: off the 1.0 chamfer with 1.2 of flat left
LAND = 0.35                        # metal between two cuts, at the surface
SEED = 11


# ------------------------------------------------------------------------------------------------ the face
def face():
    f = W.rounded(W.head_outline(0.0), 3.0)
    outer = EC.face_outline(f)
    cv, o, to = EC.canvas_for(outer)
    cv.chamfer = W.CAP_CHAMFER
    out, _, _ = cv.masks()
    dist = ndi.distance_transform_edt(np.pad(out, 1))[1:-1, 1:-1] * DM.PX
    return cv, o, to, dist


def edge_at(cv, dist, p):
    """Distance (mm) from canvas point p to the face's outline."""
    i, j = int((cv.h - p[1]) / DM.PX), int(p[0] / DM.PX)
    if not (0 <= i < cv.H and 0 <= j < cv.W):
        return -1.0
    return float(dist[i, j])


def fits(cv, dist, pts, depth):
    hw = DM.T2.width_at(depth) / 2
    return all(edge_at(cv, dist, p) >= CLEAR + hw for p in pts)


def poly_gap(a, b):
    return DM._poly_gap(a, b)


# ------------------------------------------------------------------------------------------------ A: star chart
def star_chart():
    """The band covers' star chart carried onto the cap: solid four-point stars in three sizes, scattered (no rows, no
    rings), and one small asterism of five joined by fine chords, rising from the pivot toward the servo end."""
    cv, o, to, dist = face()
    rng = np.random.default_rng(SEED)
    fills = []                                            # (poly in W frame, depth)
    lines = []
    # the asterism: five stars on a gentle arc from near the pivot up and back
    ast = [(-7.5, 3.5, 2.6), (-15.5, 9.5, 1.9), (-24.0, 12.0, 2.3), (-33.5, 10.2, 1.7), (-41.0, 5.0, 2.0)]
    stars = []
    for x, y, R in ast:
        P = DM.star4(x, y, R, 0.30, math.pi / 2 + rng.uniform(-0.15, 0.15))
        stars.append((P, 0.45, (x, y, R)))
    for (a, b) in zip(ast, ast[1:]):
        u = np.array(b[:2]) - np.array(a[:2])
        L = np.linalg.norm(u)
        u /= L
        p0 = np.array(a[:2]) + u * (a[2] * 0.45 + 0.9)
        p1 = np.array(b[:2]) - u * (b[2] * 0.45 + 0.9)
        lines.append(([tuple(p0), tuple(p1)], 0.12))
    # the field: small stars, drawn and refused if they crowd, sit in a row, or touch a chord
    tries = 0
    while tries < 4000 and len(stars) < 5 + 22:
        tries += 1
        x = rng.uniform(-50, 8)
        y = rng.uniform(-11.6, 21.9)
        R = float(rng.choice([0.7, 0.9, 1.2, 1.5], p=[0.4, 0.3, 0.2, 0.1]))
        P = DM.star4(x, y, R, 0.34, math.pi / 2 + rng.uniform(-0.3, 0.3))
        if not fits(cv, dist, to(P), 0.35):
            continue
        if any(math.dist((x, y), s[2][:2]) < s[2][2] + R + 2.2 for s in stars):
            continue
        if any(_seg_dist((x, y), l[0][0], l[0][1]) < R + 1.2 for l in lines):
            continue
        if _in_row((x, y), [s[2][:2] for s in stars]):
            continue
        stars.append((P, 0.25 + 0.12 * R, (x, y, R)))
    for P, d, _ in stars:
        cv.fill(to(P), DM.T2, round(min(d, 0.45), 3))
    for pts, d in lines:
        cv.line(to(pts), DM.T2, d)
    info = dict(design='star chart: %d solid four-point stars (an asterism of five, chords 0.12) as the band covers, '
                       'T2 0.3 to 0.45 deep' % len(stars),
                fills=[[[round(x, 3), round(y, 3)] for x, y in P] + [round(d, 3)] for P, d, _ in stars],
                lines=[[[round(x, 3), round(y, 3)] for x, y in pts] + [d] for pts, d in lines])
    return cv, o, info


def _seg_dist(p, a, b):
    p, a, b = np.array(p), np.array(a), np.array(b)
    t = np.clip(np.dot(p - a, b - a) / np.dot(b - a, b - a), 0, 1)
    return float(np.linalg.norm(p - (a + t * (b - a))))


def _in_row(p, others, tol=0.6):
    """True if p lines up with two other stars closer than 9 mm (the dotted-rule look Kai turned down)."""
    near = [q for q in others if math.dist(p, q) < 9.0]
    for i in range(len(near)):
        for j in range(i + 1, len(near)):
            if _seg_dist(p, near[i], near[j]) < tol or _seg_dist(near[i], p, near[j]) < tol \
                    or _seg_dist(near[j], p, near[i]) < tol:
                return True
    return False


# ------------------------------------------------------------------------------------------------ B: the fan
def fan_rays():
    """Rays fanning from a star on the pivot, the way the three blades fan from it: tapered V lines, deep at the star
    and running out toward the servo end, alternating long and short."""
    cv, o, to, dist = face()
    c = np.array([0.0, 0.0])
    Rs = 3.4
    star = DM.star4(c[0], c[1], Rs, 0.30, math.pi / 2)
    cv.fill(to(star), DM.T2, 0.45)
    a0, a1 = math.radians(146), math.radians(214)
    n = 9
    rays = []
    for k in range(n):
        a = a0 + (a1 - a0) * k / (n - 1)
        u = np.array([math.cos(a), math.sin(a)])
        r0 = Rs + 3.2
        # run out to the clear line, short rays stop at 60 %
        r = r0
        while fits(cv, dist, to([tuple(c + u * (r + 0.25))]), 0.1) and r < 80:
            r += 0.25
        r = r0 + (0.95 if k % 2 == 0 else 0.6) * (r - r0)
        if r - r0 < 2.0:
            continue
        ts = np.linspace(0, 1, 40)
        pts = [tuple(c + u * (r0 + (r - r0) * t)) for t in ts]
        ds = [0.55 - 0.47 * t for t in ts]
        EC.tapered(cv, to(pts), ds, DM.T2)
        rays.append([[round(x, 3), round(y, 3), round(d, 3)] for (x, y), d in zip(pts, ds)])
    info = dict(design='a fan of %d tapered rays from a four-point star on the pivot, T2 0.55 running out to 0.08'
                       % len(rays),
                fills=[[[round(x, 3), round(y, 3)] for x, y in star] + [0.45]], strokes=rays)
    return cv, o, info


# ------------------------------------------------------------------------------------------------ C: solid feather
def solid_feather():
    """One feather as a solid shape, not lines: the two vanes cut flat 0.35 deep, the shaft left standing between
    them, three splits in the vane left standing too. Reads from across a room, where the line feather did not."""
    cv, o, to, dist = face()
    root, tip = np.array([-4.0, -2.5]), np.array([-46.0, 9.5])
    d = tip - root
    L = np.linalg.norm(d)
    u = d / L
    nrm = np.array([-u[1], u[0]])
    ctrl = root + 0.5 * d - 4.5 * nrm
    ts = np.linspace(0, 1, 160)
    shaft = np.array([(1 - t) ** 2 * root + 2 * t * (1 - t) * ctrl + t * t * tip for t in ts])
    tg = np.gradient(shaft, axis=0)
    tg /= np.linalg.norm(tg, axis=1)[:, None]
    side = np.stack([-tg[:, 1], tg[:, 0]], 1)
    quill = 0.16                                          # the bare quill at the root
    def width(t, s):
        if t < quill:
            return 0.0
        f = (t - quill) / (1 - quill)
        w = (5.6 if s > 0 else 4.4) * math.sin(math.pi * f ** 0.85) ** 0.75
        return w * (1 - 0.15 * f)
    gap = 0.45                                            # the shaft stands this wide each side
    splits = {1: [0.42, 0.71], -1: [0.56]}
    fills = []
    for s in (1, -1):
        edge = [shaft[k] + side[k] * s * (gap + width(t, s)) for k, t in enumerate(ts)]
        inner = [shaft[k] + side[k] * s * gap for k, t in enumerate(ts)]
        # cut the vane into pieces at the splits: each split a sloping land, leaning toward the tip
        n = len(ts) - 1
        lean, g = 16, 6                                   # a split's outer end runs 16 samples (4.5 mm) toward the tip
        bounds = [quill + 0.01] + splits[s] + [0.985]
        for m, (a, b) in enumerate(zip(bounds, bounds[1:])):
            ka, kb = int(a * n), int(b * n)
            first, last = m == 0, b > 0.98
            i0, i1 = (ka if first else ka + g), kb         # along the shaft
            o0, o1 = (ka if first else min(ka + g + lean, n)), (kb if last else min(kb + lean, n))
            P = [tuple(p) for p in edge[o0:o1 + 1] + inner[i0:i1 + 1][::-1]]
            fills.append(P)
    depth = 0.35
    for P in fills:
        assert fits(cv, dist, to(P), depth), 'feather off the face'
        cv.fill(to(P), DM.T2, depth)
    # the quill: one tapered line from the root into the shaft
    q = shaft[:int(quill * len(ts)) + 6]
    EC.tapered(cv, to([tuple(p) for p in q]), list(np.linspace(0.12, 0.3, len(q))), DM.T2)
    info = dict(design='one feather cut solid: vanes flat 0.35 deep, the shaft and three splits left standing, T2',
                fills=[[[round(x, 3), round(y, 3)] for x, y in P] + [depth] for P in fills])
    return cv, o, info


# ------------------------------------------------------------------------------------------------ D: moon and stars
def moon_trail():
    """A crescent on the pivot, horns toward the servo end, and a short trail of small stars thinning out behind it:
    the hub covers' moon, so the head carries the crown's front out to the wing, without repeating the servo cap's
    crescent-over-star."""
    cv, o, to, dist = face()
    r1, r2, dd = 5.2, 4.4, 1.5
    cres = DM.crescent(0.0, 0.0, r1, r2, dd)                # (x, u), horns toward -u
    ang = math.radians(90 - 12)                           # turn so the horns point back toward the servo end
    ca, sa = math.cos(ang), math.sin(ang)
    MX, MY = -1.0, 0.0                                     # as near the pivot as the edge allows
    cres = [(MX + x * ca - y * sa, MY + x * sa + y * ca) for x, y in cres]
    assert fits(cv, dist, to(cres), 0.45)
    cv.fill(to(cres), DM.T2, 0.45)
    trail = [(-10.8, 5.6, 1.9), (-16.9, 11.4, 1.0), (-21.0, 7.4, 1.4), (-28.6, 12.6, 0.8), (-31.4, 6.0, 1.1),
             (-38.8, 9.6, 0.65)]
    stars = []
    for x, y, R in trail:
        P = DM.star4(x, y, R, 0.32, math.pi / 2)
        assert fits(cv, dist, to(P), 0.4)
        d = round(0.22 + 0.11 * R, 3)
        cv.fill(to(P), DM.T2, d)
        stars.append([[round(a, 3), round(b, 3)] for a, b in P] + [d])
    info = dict(design='the hub covers\' crescent on the pivot with a trail of six stars thinning toward the servo end, '
                       'T2 filled 0.29 to 0.45',
                fills=[[[round(x, 3), round(y, 3)] for x, y in cres] + [0.45]] + stars)
    return cv, o, info


# ------------------------------------------------------------------------------------------------ E: plain
def plain():
    """No engraving: the 1.0 chamfer on bare 6061."""
    cv, o, to, dist = face()
    return cv, o, dict(design='plain: no engraving, the chamfer only')


# ------------------------------------------------------------------------------------------------ out
def save(stem, cv, o, info):
    dmap, mat = cv.depth()
    v = np.where(mat, np.round(65535 * (1 - np.clip(dmap, 0, BLACK) / BLACK)), 65535).astype(np.uint16)
    Image.fromarray(v).save(os.path.join(OUT, stem + '.png'))
    Image.fromarray((mat * 255).astype(np.uint8)).save(os.path.join(OUT, stem + '_mask.png'))
    out, _, _ = cv.masks()
    cut = cv.eng > 1e-4
    de = (ndi.distance_transform_edt(np.pad(out, 1))[1:-1, 1:-1] * DM.PX)[cut]
    # lands: material between two separate cuts at the surface
    lab, n = ndi.label(cut)
    land = None
    if n > 1:
        dts = [ndi.distance_transform_edt(lab != k) for k in range(1, n + 1)]
        both = np.partition(np.stack(dts), 1, axis=0)[:2].sum(0) * DM.PX
        land = float(both[~cut & out].min())
    meta = dict(info, part=stem, face='front cap top, the frame of engraving_caps.front_cap()', mm_per_pixel=DM.PX,
                pixels=[cv.W, cv.H], origin_in_part_frame=[round(o[0], 3), round(o[1], 3)], black_means_depth_mm=BLACK,
                tool='T2 30 degree V-bit, 0.3 tip, in 6061 (aluminium feeds, lubricant)',
                checks=dict(nearest_cut_to_edge_mm=round(float(de.min()), 3) if de.size else None,
                            required_mm=round(CLEAR, 2), least_land_mm=round(land, 3) if land is not None else None,
                            deepest_mm=round(float(cv.eng.max()), 3), cut_area_mm2=round(float(cut.sum()) * DM.PX ** 2, 1)))
    json.dump(meta, open(os.path.join(OUT, stem + '.json'), 'w'), indent=1)
    print('%-14s edge %s  land %s  deepest %.2f  area %.0f' % (
        stem, meta['checks']['nearest_cut_to_edge_mm'], meta['checks']['least_land_mm'],
        meta['checks']['deepest_mm'], meta['checks']['cut_area_mm2']))
    return dmap, mat, meta


def sheet(rows, fn):
    F = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 26)
    S = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 17)
    k = 10.0
    tiles = []
    for title, (dmap, mat, meta) in rows:
        sh = DM.shade(dmap, mat, BLACK, (200, 204, 210))
        size = (int(sh.width * DM.PX * k), int(sh.height * DM.PX * k))
        tiles.append((title, meta, DM.grey(dmap, mat, BLACK).resize(size, Image.LANCZOS), sh.resize(size, Image.LANCZOS)))
    tw, th = tiles[0][2].size
    cols = 3
    rws = math.ceil(len(tiles) / cols)
    cell_w, cell_h = tw + 50, 2 * th + 120
    img = Image.new('RGB', (cols * cell_w + 40, rws * cell_h + 70), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.text((20, 14), 'Front cap engraving, options (5 mm 6061, top face from the front, pivot on the right). '
                     'Depth map (white untouched, black 1.0 deep) over a shaded preview.', fill=(0, 0, 0), font=F)
    for n, (title, meta, g, sh) in enumerate(tiles):
        x = 20 + (n % cols) * cell_w
        y = 60 + (n // cols) * cell_h
        d.text((x, y), title, fill=(0, 0, 0), font=F)
        txt = meta['design']
        d.text((x, y + 34), txt[:70] + ('...' if len(txt) > 70 else ''), fill=(70, 70, 70), font=S)
        img.paste(g, (x, y + 62))
        img.paste(sh, (x, y + 72 + th))
    img.save(fn)


def main():
    os.makedirs(OUT, exist_ok=True)
    opts = [('A  star chart', 'star_chart', star_chart), ('B  fan from the pivot', 'fan_rays', fan_rays),
            ('C  solid feather', 'solid_feather', solid_feather), ('D  moon and a trail of stars', 'moon_trail', moon_trail),
            ('E  plain', 'plain', plain)]
    rows = [(t, save(stem, *fn())) for t, stem, fn in opts]
    sheet(rows, os.path.join(HERE, 'docs', 'engraving-cap-front-options.png'))


if __name__ == '__main__':
    main()
