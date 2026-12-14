"""
Engravings on the wing's oak caps (Kai's list, 2026-12-10: "The boat caps needs to be engraved as well, and also the
kind of back cap"): read as both caps, the front cap (`cap`) and the servo cap (`cap_servo`), and the back cap, the oak
block's back (the servo boss's floor). Depth maps first, as always (graphics/engravings/README.md, "Depth maps:
convention"); nothing here goes into the STEPs yet. Borderless, like every engraving on the crown.

- front cap (5 mm 6061 since 2026-12-11; the oak cap is the fallback): a fan of nine tapered rays from a four-point star
  on the pivot (option B, Kai 2026-12-11; the line feather is in superseded/front_cap_feather_2026-12-11/). T2, 30 deg V.
- servo cap: the crescent and star of the hub covers above it (design A, filled with T2, 0.35 deep: its floor is 1.2),
  so the base belongs to the crown's front.
- back cap (the block's back; the whole block is 20 deep since 2026-12-13): seven four-point stars of the band
  covers' star chart, T2 filled.

    ~/.local/share/crown-cad/bin/python -I engraving_caps.py

engraving/cap_<name>.png (16-bit depth map, 0.05 mm a pixel, white untouched, black = black_means_depth_mm),
_mask.png, cap_<name>.json (the strokes and fills in the face's own frame, the view, the checks), and the contact
sheet docs/engraving-caps.png. Why each one is what it is: README "Engraving on the caps".
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'graphics', 'engravings'))
import wings as W  # noqa: E402
import depthmaps as DM  # noqa: E402

OUT = os.path.join(HERE, 'engraving')
EDGE = 0.8                       # every groove's edge stays this far inside the face (oak edges chip)
KEEP = 0.8                       # and this far from a hole or slot
FEATHER = dict(shaft=(0.9, 0.3), barb=(0.55, 0.1), pitch=2.4, angle=38.0)   # T2 depths, barb spacing and lean
BLACK = 1.0                      # black means 1.0 deep
SERVO_DEPTH = 0.35               # the servo cap's floor under its pocket is 1.2 (cut to 19.5 for a 20 offcut): 0.85 stays


def face_outline(face, step=0.25):
    f = face.faces()[0] if hasattr(face, 'faces') else face
    return np.array(W.wire_points(f.outer_wire(), step))


def inset_ok(cv, pts, hw):
    """True for each point whose groove (half width hw) stays EDGE inside the outline and KEEP off the holes."""
    out, hol, _ = cv.masks()
    from scipy import ndimage as ndi
    de = ndi.distance_transform_edt(out) * DM.PX
    dh = ndi.distance_transform_edt(~hol) * DM.PX
    ok = []
    for x, y in pts:
        i = int((cv.h - y) / DM.PX)
        j = int(x / DM.PX)
        if not (0 <= i < cv.H and 0 <= j < cv.W):
            ok.append(False)
            continue
        ok.append(de[i, j] >= EDGE + hw and dh[i, j] >= KEEP + hw)
    return np.array(ok)


def clip_stroke(cv, pts, depths, cutter):
    """Split a polyline where its groove would come too near the edge or a hole; drops pieces under 0.6 long."""
    pts = np.asarray(pts, float)
    hw = np.array([cutter.width_at(d) / 2 for d in depths])
    ok = np.array([inset_ok(cv, [p], h)[0] for p, h in zip(pts, hw)])
    pieces, cur = [], []
    for p, d, k in zip(pts, depths, ok):
        if k:
            cur.append((float(p[0]), float(p[1]), float(d)))
        elif cur:
            pieces.append(cur)
            cur = []
    if cur:
        pieces.append(cur)
    return [q for q in pieces if len(q) > 1 and sum(math.dist(a[:2], b[:2]) for a, b in zip(q, q[1:])) >= 0.6]


def tapered(cv, pts, depths, cutter):
    """Draw a polyline whose depth varies: short pieces, each at its own depth."""
    for a, b, da, db in zip(pts, pts[1:], depths, depths[1:]):
        cv.line([a, b], cutter, round(0.5 * (da + db), 3))


def canvas_for(outline, holes=(), pad=1.0):
    x0, y0 = outline.min(0) - pad
    x1, y1 = outline.max(0) + pad
    cv = DM.Canvas(x1 - x0, y1 - y0)
    to = lambda P: [(x - x0, y - y0) for x, y in P]
    cv.add_outline(to(outline))
    for h in holes:
        cv.add_hole_poly(to(h))
    return cv, (x0, y0), to


def feather_on(cv, to, root, tip, bend, vane, length_cap):
    """A feather: shaft from root to tip bowed by `bend` (mm, + to the left of root->tip), barbs either side leaning
    toward the tip, their lengths following `vane(f)` (f 0..1 along the shaft), clipped to the face."""
    root, tip = np.array(root, float), np.array(tip, float)
    d = tip - root
    L = np.linalg.norm(d)
    u = d / L
    nrm = np.array([-u[1], u[0]])
    ctrl = root + 0.5 * d + bend * nrm
    ts = np.linspace(0, 1, 80)
    shaft = [(1 - t) ** 2 * root + 2 * t * (1 - t) * ctrl + t * t * tip for t in ts]
    s0, s1 = FEATHER['shaft']
    sd = [s0 + (s1 - s0) * t for t in ts]
    strokes = []
    for piece in clip_stroke(cv, to(shaft), sd, DM.T2):
        tapered(cv, [p[:2] for p in piece], [p[2] for p in piece], DM.T2)
        strokes.append(piece)
    arc = np.r_[0, np.cumsum([np.linalg.norm(b - a) for a, b in zip(shaft, shaft[1:])])]
    b0, b1 = FEATHER['barb']
    lean = math.radians(FEATHER['angle'])
    for sgn in (1, -1):
        s = 2.0 + (0.6 if sgn < 0 else 0.0)              # the two vanes' barbs alternate
        while s < arc[-1] - 1.5:
            k = int(np.searchsorted(arc, s))
            p = shaft[k]
            tng = shaft[min(k + 1, len(shaft) - 1)] - shaft[max(k - 1, 0)]
            tng /= np.linalg.norm(tng)
            side = np.array([-tng[1], tng[0]]) * sgn
            f = s / arc[-1]
            ln = min(vane(f), length_cap)
            dirn = side * math.cos(lean) + tng * math.sin(lean)
            n = max(2, int(ln / 0.25))
            bp = [p + dirn * ln * (j / n) + side * 0.25 * ln * (j / n) ** 2 * 0.0 for j in range(n + 1)]
            bd = [b0 + (b1 - b0) * (j / n) for j in range(n + 1)]
            for piece in clip_stroke(cv, to(bp[1:]), bd[1:], DM.T2):
                tapered(cv, [q[:2] for q in piece], [q[2] for q in piece], DM.T2)
                strokes.append(piece)
            s += FEATHER['pitch'] * (1.0 if (int(s * 7) % 9) else 1.6)   # the odd split in the vane
    return strokes


def write(stem, cv, origin, info):
    dmap, mat = cv.depth()
    assert float(dmap.max()) <= BLACK + 1e-6
    v = np.where(mat, np.round(65535 * (1 - dmap / BLACK)), 65535).astype(np.uint16)
    Image.fromarray(v).save(os.path.join(OUT, stem + '.png'))
    Image.fromarray((mat * 255).astype(np.uint8)).save(os.path.join(OUT, stem + '_mask.png'))
    from scipy import ndimage as ndi
    out, hol, _ = cv.masks()
    cut = cv.eng > 1e-4                                    # the engraving alone, not the chamfer
    de = (ndi.distance_transform_edt(out) * DM.PX)[cut]
    dh = (ndi.distance_transform_edt(~hol) * DM.PX)[cut]
    meta = dict(info, part=stem, mm_per_pixel=DM.PX, pixels=[cv.W, cv.H], size_mm=[round(cv.w, 2), round(cv.h, 2)],
                origin_in_part_frame=[round(origin[0], 3), round(origin[1], 3)],
                black_means_depth_mm=BLACK, white_means='untouched surface (and everything outside the part)',
                mask_file=stem + '_mask.png (255 = material, 0 = outside or a hole)',
                checks=dict(nearest_cut_to_edge_mm=round(float(de.min()), 3) if de.size else None,
                            nearest_cut_to_hole_mm=round(float(dh.min()), 3) if dh.size else None,
                            required_mm=EDGE, deepest_mm=round(float(dmap.max()), 3),
                            cut_area_mm2=round(float(cut.sum()) * DM.PX ** 2, 1)))
    json.dump(meta, open(os.path.join(OUT, stem + '.json'), 'w'), indent=1)
    print('%-16s %5.1f x %5.1f  edge %.2f  hole %s  deepest %.2f  %s' % (
        stem, cv.w, cv.h, meta['checks']['nearest_cut_to_edge_mm'] or -1, meta['checks']['nearest_cut_to_hole_mm'],
        meta['checks']['deepest_mm'], info['design']))
    return dmap, mat, meta


def front_cap():
    """The front cap's top face (W z CAP_Z + CAP_T), seen from the front of the head (her +z): W x right, y up. Kai picked
    option B, the fan from the pivot, on 2026-12-11 after turning down the line feather (README, "Front cap engraving:
    options"); the drawing is engraving_cap_front_options.fan_rays(), so the sheet of options and the part agree. The
    cap is 5 mm 6061: its columns' blind holes stop 2.0 under the face and the underside pocket leaves 3.0."""
    import engraving_cap_front_options as OPT
    cv, o, info = OPT.fan_rays()
    info.update(tool='T2 30 degree V-bit, 0.3 tip, in 6061 (aluminium feeds, lubricant); optional',
                part_file='step/cap.step (5 mm 6061, as made: its underside at z 0, top at 5.0; cap_oak.step, the oak fallback, top at 7.0)',
                view='the top face seen from the front of the head (her +z), W x right, y up: x = canvas x + origin x',
                chamfer_mm=W.CAP_CHAMFER, chosen='Kai, 2026-12-11: "i like b"')
    return write('cap_front', cv, o, info)


def servo_cap():
    """The servo cap's flat underside, seen from below (the leaf's -z): canvas x = -local x, y = local y. Only the
    flat part under the servo (local x -37.5 .. -14); the ramp is a 3D surface. The lead slot is a keep-out."""
    y0, y1 = W.FRAME_BLOCK['y']
    flat = np.array(W.round_rect(W.CAP_SERVO_X[0], y0, W.CAP_SERVO_X[1], y1, W.CAP_R))
    flat[:, 0] *= -1                                       # seen from below
    sx0, sy0, _, sx1, _, _ = W.servo_box_local()
    cx = -0.5 * (sx0 + sx1)
    sy1, sg = W.servo_box_local()[4], W._swing_lead_local()[2]        # the lead slot at the lead's end (2026-12-14)
    slot = W.stadium_pts((cx, (sy1 if sg > 0 else sy0) - sg * 2.0), (cx, W.FRAME_BLOCK['y'][1 if sg > 0 else 0] + sg * 1.5),
                         W.LEAD_SLOT['w'] / 2)
    cv, o, to = canvas_for(flat, [slot])
    r1n, r2n, dn, rsn, offn = DM.HUB_A_SHAPE
    k = 1.55
    while k > 0.6:                                         # as large as fits, crescent above, star below
        R1, R2, d, Rs = r1n * k, r2n * k, dn * k, rsn * k
        ccx, ccy = 0.5 * (-W.CAP_SERVO_X[0] - W.CAP_SERVO_X[1]), CAP_SERVO_CCY[1 if sg > 0 else 0]
        cres = DM.crescent(ccx, ccy, R1, R2, d)
        star = DM.star4(ccx, ccy - offn * k, Rs, 0.38)
        pts = np.vstack([np.array(to(cres)), np.array(to(star))])
        hw = DM.T2.width_at(SERVO_DEPTH) / 2
        if inset_ok(cv, pts, hw).all() and DM._poly_gap(cres, star) >= DM.HUB_A_WALL + 2 * hw:
            break
        k -= 0.02
    cv.fill(to(cres), DM.T2, SERVO_DEPTH)
    cv.fill(to(star), DM.T2, SERVO_DEPTH)
    info = dict(design='the hub covers\' crescent and star (design A), filled, T2 %.2f deep, scale %.2f of theirs'
                % (SERVO_DEPTH, k), tool='T2 30 degree V-bit, 0.3 tip (T14, the tapered ball, is not confirmed on hand)',
                part_file='step/cap_servo.step (leaf-local: the flat underside is at its lowest z)',
                view='the flat underside seen from below: canvas x = -(local x) - origin x, y = local y',
                fills=[[[round(x, 3), round(y, 3)] for x, y in P] for P in (cres, star)])
    return write('cap_servo', cv, o, info)


CAP_SERVO_CCY = (3.5, -7.0)   # the crescent's centre (local y): lead slot at the far end, at the shaft end (2026-12-14)


BACK_STARS = ((4.4, 80), (3.4, 95), (3.0, 70), (2.2, 100), (1.7, 85), (1.4, 75), (1.2, 95))   # R, turn (deg)


def back_cap():
    """The oak block's back (W z BLOCK_BOSS), seen from behind (her -z): canvas x = -W x, y = W y. Since 2026-12-13
    the whole block is 20 deep (wings.BLOCK_FULL), so the back is the flat face the CAD leaves: the outline inside the
    45 deg bevel, less the arm's pocket and the 24T's relief (its outer wire) and the two column counterbores (holes).
    Seven four-point stars of the band covers' star chart, largest first, each shrunk until it keeps EDGE and KEEP."""
    blk = W.block_part()
    fs = [f for f in blk.faces() if abs(f.bounding_box().max.Z - W.BLOCK_BOSS) < 1e-3
          and abs(f.bounding_box().min.Z - W.BLOCK_BOSS) < 1e-3]
    f = max(fs, key=lambda q: q.area)
    flip = lambda P: np.array([(-x, y) for x, y in P])
    outer = flip(W.wire_points(f.outer_wire(), 0.25))
    holes = [flip(W.wire_points(w, 0.25)) for w in f.inner_wires()]
    cv, o, to = canvas_for(outer, holes)
    hw = DM.T2.width_at(0.45) / 2
    from scipy import ndimage as ndi
    out, hol, _ = cv.masks()
    room = np.minimum(ndi.distance_transform_edt(out) * DM.PX - EDGE, ndi.distance_transform_edt(~hol) * DM.PX - KEEP) - hw
    taken = np.full(room.shape, np.inf)
    ii, jj = np.mgrid[0:cv.H, 0:cv.W]
    stars = []
    for R, rot in BACK_STARS:                              # largest first: each where it fits, farthest from the rest
        ok = np.minimum(room, taken) >= R
        if not ok.any():
            continue
        score = np.where(ok, np.minimum(taken, 1e3) if stars else room, -1)
        i, j = np.unravel_index(np.argmax(score), score.shape)
        cx, cy = j * DM.PX, cv.h - i * DM.PX
        P = [(x + o[0], y + o[1]) for x, y in DM.star4(cx, cy, R, 0.34, math.radians(rot))]
        stars.append(P)
        cv.fill(to(P), DM.T2, 0.45)
        taken = np.minimum(taken, np.hypot(ii - i, jj - j) * DM.PX - R - 1.5)
    pts = np.vstack([np.array(to(P)) for P in stars])
    info = dict(design='seven four-point stars from the band covers\' star chart, T2 filled 0.45 deep',
                tool='T2 30 degree V-bit, 0.3 tip', part_file='step/block.step (as made: the back at z 0)',
                view='the back seen from behind the head (her -z): canvas x = -(W x) - origin x, y = W y',
                face_area_mm2=round(f.area, 1), points_inside=bool(inset_ok(cv, pts, 0.0).all()),
                fills=[[[round(x, 3), round(y, 3)] for x, y in P] for P in stars])
    return write('cap_back', cv, o, info)


def sheet(rows, fn):
    F = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 22)
    S = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 16)
    k = 12.0                                               # px per mm
    tiles = []
    for title, (dmap, mat, meta) in rows:
        base = (200, 204, 210) if title.startswith('front cap') else (196, 152, 104)   # the front cap is 6061 now
        sh = DM.shade(dmap, mat, BLACK, base)
        sh = sh.resize((int(sh.width * DM.PX * k), int(sh.height * DM.PX * k)), Image.LANCZOS)
        g = DM.grey(dmap, mat, BLACK)
        g = g.resize(sh.size, Image.LANCZOS)
        tiles.append((title, meta, g, sh))
    Wd = sum(max(t[2].width, 380) for t in tiles) + 60 * len(tiles) + 40
    Hd = max(t[2].height for t in tiles) * 2 + 200
    img = Image.new('RGB', (int(Wd), int(Hd)), (255, 255, 255))
    d = ImageDraw.Draw(img)
    d.text((20, 12), 'Wing caps: engraving depth maps (white untouched, black 1.0 deep) and a shaded preview, 12 px/mm. All optional, T2, a separate last pass',
           fill=(0, 0, 0), font=F)
    x = 30
    for title, meta, g, sh in tiles:
        d.text((x, 50), title, fill=(0, 0, 0), font=F)
        d.text((x, 78), meta['design'][:48] + ('...' if len(meta['design']) > 48 else ''), fill=(60, 60, 60), font=S)
        img.paste(g, (x, 110))
        img.paste(sh, (x, 130 + g.height))
        x += max(g.width, 380) + 60
    img.save(fn)


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = [('front cap, 5 mm 6061 (top face, from the front)', front_cap()),
            ('servo cap (underside, from below)', servo_cap()),
            ('back cap (the full-depth block\'s back, from behind)', back_cap())]
    sheet(rows, os.path.join(HERE, 'docs', 'engraving-caps.png'))


if __name__ == '__main__':
    main()
