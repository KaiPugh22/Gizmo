"""Seat the star and the two moons in pockets on the eye's front plate, and
draw the plate that goes round them.

    python -I crest_layout.py <traces.json> <front frame mesh .json> <out .json> <out .png>

    traces.json   the eye project's claude_code/stones/traces.json: each stone's
                  outline as photographed, in mm
    mesh          the eye's front frame as triangles, written by the master's
                  stage 'framemesh' (ref/eye_front_frame_v63.mesh.json)

Dials: the numbers below that are set with dial(...) can each be set for one run with an
environment variable of the same name, CREST_GAP=0.8 and so on (the smoothing
widths as CREST_SMOOTH_MOON_GREEN).  The defaults are the design.  What the smoothing
is and why, and what the dials do to the plate, is in ../docs/crest-smoothing.md.

Frame: the eye's native one - x up the module, y across (+y is the wearer's
right, so the LEFT of a picture taken from the front), z out of the face.

A stone outline is (right, up) as photographed. On the plate it is turned, never
mirrored: these stones have one polished face and a flat back. Why the pockets
and the plate are what they are is in ../README.md, "The star and the moons".
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # -I leaves this folder off the path

import numpy as np

from crest_geom import Canvas, Field, area, dims, extend_horns, field_of, grow, load, resample, rot, smooth_outward, zbuffer

TRACES, MESH, OUT_JSON, OUT_PNG = sys.argv[1:5]


def dial(name, default):
    return float(os.environ.get('CREST_' + name, default))


# --- the stones, by the eye project's own pocket rule (stones.py) -----------------
GAP = dial('GAP', 0.6)    # clearance all round a carved stone
STAR_OVER = 1.02          # the star's pocket is cut 2% over as well
DEPTH_F, DEPTH_MIN = dial('DEPTH_F', 0.35), 2.0     # pocket depth: a fraction of the stone's thickness
STAR_ROOF = 11.95         # z of the cavity roof under the star's pocket, at (40.2, 0), from the README
SPEC = (('star', 0.8, STAR_OVER, 10.2), ('moon_green', 1.2, 1.0, 7.65), ('moon_white', 1.2, 1.0, 5.80))
# notch width (mm) smoothed out of each stone's outline, 0 for none; why these, in ../docs/crest-smoothing.md
SMOOTH = {n: dial('SMOOTH_' + n.upper(), w) for n, w in (('star', 0.0), ('moon_green', 4.0), ('moon_white', 0.0))}
# the star's trace scaled to the real stone, and how far a moon's pocket reaches past its horn tips;
# both read off the second test plate on 2026-11-27 (../../test_plate/README.md, "What it showed")
STAR_SCALE = dial('STAR_SCALE', 1.07)
HORN = {n: dial('HORN_' + n.upper(), d) for n, d in (('star', 0.0), ('moon_green', 1.0), ('moon_white', 0.0))}

# --- the plate ---------------------------------------------------------------------
FACE_Z = 17.0
FLAT_X0 = 23.5            # the frame's face is flat at FACE_Z from here up to x 40.3
# the six M2.5 that hold the wooden front to the back cover: top corners, shoulders, rim.  The same
# six are FRONT_SCREWS in ../fusion_master.py, and stage('frontplate', 'screws') stops if they differ.
# Why these and not v63's (26, +-31) and (59, +-32): ../README.md, "The screws".
SCREWS = ((62.0, 32.0), (62.0, -32.0), (19.5, 28.5), (19.5, -28.5), (-19.3, 23.0), (-19.3, -23.0))
SCREW_R = 2.6             # their counterbores
SCREW_LAND = dial('SCREW_LAND', 1.5)   # wood left between a counterbore and a pocket
WALL = dial('WALL', 1.5)               # metal left between two pockets
RIM = dial('RIM', 3.0)                 # metal left between a pocket and the plate's edge
CY_MAX = dial('CY_MAX', 42.0)          # how far out a moon's centre is searched
TURN = dial('TURN', 30.0)             # how far either way from its photographed turn a moon is tried
SLIDE = dial('SLIDE', 0)               # 1: a moon stopped by a screw is slid on out past it, not given up on
STAR_X0 = dial("STAR_X0", 25.5)   # the star pocket's lowest point: 2.0 above the plate's lower edge (docs/front-milling.md)
CHEEK_R = dial('CHEEK_R', 45.0)        # radius of each side of the plate; must be at least half the width
TOP_R = 160.0             # radius of its top edge
TOP_RISE = 2.5            # how far the middle of the top stands above the frame's
CORNER_R = 9.0            # top corners
NECK_R = 10.0             # the flare where each side leaves the frame
CUTTER_R = 1.5875         # a 1/8 in end mill, the Z1's collet


def place(loop, theta, c):
    """Photograph (right, up), turned theta anticlockwise as seen, onto the plate at c."""
    q = rot(np.asarray(loop, float), theta)
    return np.column_stack([q[:, 1] + c[0], -q[:, 0] + c[1]])


def inside(poly, pt):
    x, y = pt
    x0, y0 = poly[:, 0], poly[:, 1]
    x1, y1 = np.roll(x0, -1), np.roll(y0, -1)
    cond = (y0 > y) != (y1 > y)
    with np.errstate(divide='ignore', invalid='ignore'):
        xi = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
    return int(np.sum(cond & (x < xi))) % 2 == 1


def like(f, mask):
    g = Field.__new__(Field)
    g.res, g.lo, g.nx, g.ny = f.res, f.lo, f.nx, f.ny
    return g.from_mask(mask)


def morph(f, mask, r, grow_first):
    a = like(f, mask)
    b = like(f, a.sd <= r if grow_first else a.sd <= -r)
    return like(f, b.sd <= -r if grow_first else b.sd <= r).sd <= 0


# --- stones and pockets --------------------------------------------------------------
T = json.load(open(TRACES))
S = {}
for name, close_r, over, thick in SPEC:
    trace = np.array(T[name]['loop'], float) * (STAR_SCALE if name == 'star' else 1.0)
    stone = grow(trace, 0.0, n=360, close=close_r)
    mid = 0.5 * (stone.min(0) + stone.max(0))
    stone = stone - mid
    trace = trace - mid
    if SMOOTH[name] > 0:
        stone = resample(smooth_outward(stone, SMOOTH[name]), 360)
    pocket = grow(extend_horns(stone, HORN[name]) * over, GAP, n=360)
    f = field_of([pocket], pad=3.0)
    # can a 1/8 in cutter make it?  What it leaves is the pocket opened by its radius.
    reach = morph(f, f.sd <= 0, CUTTER_R, False)
    cut = like(f, reach)
    S[name] = dict(stone=stone, trace=trace, pocket=pocket, thick=thick, depth=round(max(DEPTH_F * thick, DEPTH_MIN), 2))
    print('%-10s stone %5.2f x %5.2f  pocket %5.2f x %5.2f, %.2f deep; the stone clears it by %.2f, '
          'and by %.2f in what a %.2f mm cutter leaves' % (
              name, *dims(stone), *dims(pocket), S[name]['depth'], float(-f.at(stone).max()),
              float(-cut.at(stone).max()), 2 * CUTTER_R))
    print('           the traced outline itself (smoothing %.1f mm) clears the pocket by %.2f, and by %.2f in what the cutter leaves' % (
        SMOOTH[name], float(-f.at(trace).max()), float(-cut.at(trace).max())))
    S[name]['clear'] = (float(-f.at(trace).max()), float(-cut.at(trace).max()))

# --- the frame as it is ---------------------------------------------------------------
ZX0, ZX1, ZY0, ZY1, ZRES = -36.0, 72.0, -42.0, 42.0, 0.2
_, _, Z = zbuffer(*load(MESH), ZX0, ZX1, ZY0, ZY1, ZRES)
ff = Field.__new__(Field)
ff.res, ff.lo, ff.ny, ff.nx = ZRES, np.array([ZX0, ZY0]), Z.shape[0], Z.shape[1]
ff.from_mask(~np.isnan(Z))
silhouette, aperture = ff.contour(0.0)[:2]
flat = np.abs(Z - FACE_Z) < 0.02
print('frame: x %.1f..%.1f, half width %.1f; flat at z %.1f over %.0f mm2' % (
    silhouette[:, 0].min(), silhouette[:, 0].max(), np.abs(silhouette[:, 1]).max(), FACE_Z, flat.sum() * ZRES ** 2))

# --- the star --------------------------------------------------------------------------
P, St, TH, C = {}, {}, {}, {}
C['star'] = (STAR_X0 - place(S['star']['pocket'], 0.0, (0, 0))[:, 0].min(), 0.0)
TH['star'] = 0.0
P['star'] = place(S['star']['pocket'], 0.0, C['star'])
f_star = Field(np.array([10.0, -60.0]), np.array([85.0, 60.0])).from_polys([P['star']])
print('star       pocket x %.1f..%.1f  y %+.1f..%+.1f; %.1f of frame between it and the eye\'s opening' % (
    P['star'][:, 0].min(), P['star'][:, 0].max(), P['star'][:, 1].min(), P['star'][:, 1].max(),
    float(-ff.at(P['star']).max())))
print('star       floor left under the pocket %.2f (cavity roof at z %.2f)' % (FACE_Z - S['star']['depth'] - STAR_ROOF, STAR_ROOF))


def screw_clear(p):
    """Metal between a pocket and the nearest counterbore; negative if a screw is under it."""
    if any(inside(p, s) for s in SCREWS):
        return -1.0
    return min(float(np.hypot(p[:, 0] - sx, p[:, 1] - sy).min()) - SCREW_R for sx, sy in SCREWS)


def search(name, side, th0):
    """side +1 is the wearer's right.  The moon cups the star: at each height and turn,
    slide it in until it is WALL from the star's pocket, skip it if a screw is under it or
    nearer than SCREW_LAND, and keep the turn that reaches least far out.
    Returns {height: (reach, turn, cy, pocket, screw land)}."""
    pk = S[name]['pocket']
    out = {}
    for cx in np.arange(38.0, 50.01, 0.5):
        best = None
        for th in np.arange(th0 - TURN, th0 + TURN + 0.01, 2.5):
            for cy in np.arange(14.0, CY_MAX, 0.25):
                q = place(pk, th, (cx, side * cy))
                if q[:, 0].min() < FLAT_X0 + 0.5:
                    break
                if float(f_star.at(q).min()) >= WALL:
                    sc = screw_clear(q)
                    if sc >= SCREW_LAND:
                        reach = float(np.abs(q[:, 1]).max())
                        score = reach + 0.03 * abs(th - th0)
                        if best is None or score < best[0]:
                            best = (score, reach, th, side * cy, q, sc)
                    elif SLIDE:
                        continue   # a screw is in the way: keep going out until it is not
                    break      # further out only reaches further
        if best:
            out[float(cx)] = best[1:]
    return out


# as photographed the green crescent opens to the left and the white one downward
found = {name: search(name, side, th0) for name, side, th0 in (('moon_green', -1, 0.0), ('moon_white', +1, 90.0))}
common = sorted(set(found['moon_green']) & set(found['moon_white']))
if not common:
    raise SystemExit('no height suits both moons inside the screws')
cx = min(common, key=lambda c: max(found['moon_green'][c][0], found['moon_white'][c][0]) + 0.02 * abs(c - 44.0))
for name in ('moon_green', 'moon_white'):
    reach, th, cy, q, sc = found[name][cx]
    P[name], TH[name], C[name] = q, float(th), (cx, float(cy))
    print('%-10s centre (%.1f, %+.2f) turned %+.1f: pocket x %.1f..%.1f  y %+.1f..%+.1f; '
          '%.2f from the star\'s pocket, %.2f from a counterbore' % (
              name, cx, cy, th, q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max(),
              float(f_star.at(q).min()), sc))
Tr = {}
for name in P:
    St[name] = place(S[name]['stone'], TH[name], C[name])
    Tr[name] = place(S[name]['trace'], TH[name], C[name])

# --- the plate round them ----------------------------------------------------------------
# A cushion: each side one arc that bulges just far enough to leave RIM outside the moon
# that reaches furthest, the top one flatter arc, the corners rounded, and a flare where
# it leaves the frame's neck.  Symmetric, whatever the stones do.
cheek_y = max(float(np.abs(P[n][:, 1]).max()) for n in P) + RIM
cheek_x = cx
top_x = float(silhouette[:, 0].max()) + TOP_RISE
PAD = 40.0
plate = Field(np.array([-40.0 - PAD, -60.0 - PAD]), np.array([85.0 + PAD, 60.0 + PAD]), 0.1)
X, Y = np.meshgrid(plate.lo[0] + np.arange(plate.nx) * plate.res, plate.lo[1] + np.arange(plate.ny) * plate.res)
whole = plate.mask_of([silhouette])
blk = whole & (X >= FLAT_X0)
cushion = ((np.hypot(X - cheek_x, Y + (CHEEK_R - cheek_y)) <= CHEEK_R)
           & (np.hypot(X - cheek_x, Y - (CHEEK_R - cheek_y)) <= CHEEK_R)
           & (np.hypot(X - (top_x - TOP_R), Y) <= TOP_R) & (X >= FLAT_X0))
cushion = morph(plate, cushion | blk, CORNER_R, False)       # opening: round the corners
full = morph(plate, cushion | whole, NECK_R, True)           # closing: flare out of the neck
er = like(plate, full & (X >= FLAT_X0))
outline = er.contour(0.0, 400)[0]
fw = like(plate, whole)
up = outline[outline[:, 0] > FLAT_X0 + 0.3]
ov = fw.at(up)
print('plate: sides R%.0f through |y| %.1f at x %.1f, top R%.0f through x %.1f' % (CHEEK_R, cheek_y, cheek_x, TOP_R, top_x))
print('plate: x %.1f..%.1f, half width %.1f so %.1f across (the frame is %.1f); %.0f mm2 against %.0f' % (
    outline[:, 0].min(), outline[:, 0].max(), np.abs(outline[:, 1]).max(), np.ptp(outline[:, 1]), np.abs(silhouette[:, 1]).max(),
    abs(area(outline)), blk.sum() * plate.res ** 2))
print('   it stands out past the frame by up to %.2f (at x %.1f), and by %.2f where it starts' % (
    float(ov.max()), float(up[np.argmax(ov), 0]), float(fw.at(outline[np.abs(outline[:, 0] - FLAT_X0) < 0.2]).max())))
if float(ov.min()) < -0.15:
    raise SystemExit('the plate dips %.2f inside the frame' % float(-ov.min()))
for name in ('moon_green', 'moon_white'):
    print('   %-10s pocket to the plate\'s edge %.2f' % (name, float(-er.at(P[name]).max())))
print('   star       pocket to the plate\'s top %.2f' % (float(outline[:, 0].max() - P['star'][:, 0].max())))
for sx, sy in SCREWS:
    edge = float(-er.at(np.array([[sx, sy]]))[0]) - SCREW_R
    print('   counterbore (%g, %+g) %s' % (sx, sy, 'to the plate\'s edge %.2f' % edge if edge > -SCREW_R
                                         else 'is on the ring, off the plate'))

json.dump({
    'source': 'software/utilities/crest_layout.py, from the eye project\'s claude_code/stones/traces.json and the front frame of Eye Mechanism Small v63',
    'frame': 'eye native: x up the module, y across (+y the wearer\'s right), z out of the face',
    'face_z': FACE_Z, 'flat_from_x': FLAT_X0,
    'screws': [list(s) for s in SCREWS], 'screw_cbore_r': SCREW_R,
    'outline': np.round(outline, 3).tolist(),
    'parts': [dict(name=n, centre=[round(C[n][0], 2), round(C[n][1], 2)], turned=TH[n], thick=S[n]['thick'],
                   depth=S[n]['depth'], pocket=np.round(P[n], 3).tolist(), stone=np.round(St[n], 3).tolist(),
                   smooth_mm=SMOOTH[n], horn_mm=HORN[n], scale=STAR_SCALE if n == 'star' else 1.0,
                   trace=np.round(Tr[n], 3).tolist())
              for n in ('star', 'moon_green', 'moon_white')],
}, open(OUT_JSON, 'w'))
print('wrote', OUT_JSON)

cv = Canvas(-36, 76, -50, 50, scale=9)
cv.background(Z, ZX0, ZY0, ZRES)
cv.poly(outline, fill=(186, 190, 198, 255), outline=(240, 240, 245), width=3)
for sx, sy in SCREWS:
    cv.circle((sx, sy), SCREW_R, fill=(40, 42, 50, 255))
col = {'star': (214, 170, 80, 255), 'moon_green': (110, 165, 120, 255), 'moon_white': (236, 236, 232, 255)}
for n in P:
    cv.poly(P[n], fill=(90, 94, 104, 255))
    cv.poly(St[n], fill=col[n])
cv.poly(silhouette, outline=(255, 90, 90), width=1)
cv.save(OUT_PNG)
print('wrote', OUT_PNG)
