"""
Engraving on the blades: Kai chose the feather (2026-12-09: "I like the kind of feathering look ... bit thicker, bit
deeper, bit more obvious"). Depth maps first (docs/engraving-feather.png); the strokes are written as data for the
V-bit CAM, in each blade's own frame (step/blade_*.step: pivot at the origin, plate z 0..3, the visible face z 3).

    ~/.local/share/crown-cad/bin/python -I engraving.py

engraving/feather_<blade>.json: polylines [[x, y, depth], ...], depth in mm below the visible face, for a 30 deg
V-bit (T2): the groove's half-width is depth x tan 15. The left wing's blades are the mirror images: *_L.json has x
negated, as step/left/blade_*_L.step. The other two ideas (stars, flow lines) are kept as pictures only.
"""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import wings as W
from PIL import Image, ImageDraw, ImageFont
PX = 12.0                       # pixels per mm
TAN = math.tan(math.radians(15))  # 30 deg V-bit: half-width = depth * tan(15)
DMAX = 1.0
SHAFT = (1.0, 0.35)              # depth at the root and at the tip
BARB = (0.65, 0.08)               # depth where a barb leaves the shaft, and at its end
STROKES = []
CLIP = 0.6                        # every groove's edge stays this far inside the blade's outline
CUR = {}                          # the blade being drawn: its outline tree and inside mask, for clipping
FONT = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 22)
SMALL = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 16)

def outline(i):
    _, f = W.blade_outline(i)
    f = f.faces()[0] if hasattr(f, "faces") else f
    return np.array(W.wire_points(f.outer_wire(), 0.2))

def grid(pts, pad=2.0):
    x0, y0 = pts.min(0) - pad; x1, y1 = pts.max(0) + pad
    xs = np.arange(x0, x1, 1 / PX); ys = np.arange(y1, y0, -1 / PX)
    X, Y = np.meshgrid(xs, ys)
    from PIL import Image as _I, ImageDraw as _D
    im = _I.new('L', (X.shape[1], X.shape[0]), 0)
    _D.Draw(im).polygon([((x - x0) * PX, (y1 - y) * PX) for x, y in pts], fill=1)
    inside = np.array(im, bool)
    return X, Y, inside

def edge_dist(X, Y, pts):
    from scipy.spatial import cKDTree
    d, _ = cKDTree(pts).query(np.c_[X.ravel(), Y.ravel()])
    return d.reshape(X.shape)

def clip(poly, depths):
    """Cut a stroke where its groove's edge (edge distance minus depth x tan 15) comes within CLIP of the outline.
    Strokes start inside (the shaft, a barb's root), so the part kept is the run from the start."""
    P, Dp = [poly[0]], [depths[0]]
    for a, b, da, db in zip(poly[:-1], poly[1:], depths[:-1], depths[1:]):
        n = max(1, int(np.linalg.norm(b - a) / 0.05))
        for k in range(1, n + 1):
            P.append(a + (b - a) * k / n)
            Dp.append(da + (db - da) * k / n)
    P, Dp = np.array(P), np.array(Dp)
    d, _ = CUR['tree'].query(P)
    i = np.clip(((CUR['y1'] - P[:, 1]) * PX).astype(int), 0, CUR['inside'].shape[0] - 1)
    j = np.clip(((P[:, 0] - CUR['x0']) * PX).astype(int), 0, CUR['inside'].shape[1] - 1)
    signed = np.where(CUR['inside'][i, j], d, -d)
    bad = np.where(signed - Dp * TAN < CLIP)[0]
    if len(bad):
        P, Dp = P[:bad[0]], Dp[:bad[0]]
    if len(P) < 2:
        return None, None
    keep = np.unique(np.r_[0, np.arange(0, len(P), 10), len(P) - 1])   # thin back to about 0.5 mm steps
    return P[keep], Dp[keep]


def stroke(D, X, Y, poly, depths):
    """V-bit stroke along a polyline with depth per vertex: depth(r) = d - r / tan(15). Clipped to CLIP first, so
    the picture is exactly what the CAM gets."""
    poly = np.asarray(poly, float); depths = np.asarray(depths, float)
    if CUR:
        poly, depths = clip(poly, depths)
        if poly is None:
            return
    STROKES.append([[round(float(p[0]), 3), round(float(p[1]), 3), round(float(d), 3)] for p, d in zip(poly, depths)])
    for (a, b, da, db) in zip(poly[:-1], poly[1:], depths[:-1], depths[1:]):
        dmax = max(da, db); r = dmax * TAN + 0.05
        xmin, xmax = min(a[0], b[0]) - r, max(a[0], b[0]) + r
        ymin, ymax = min(a[1], b[1]) - r, max(a[1], b[1]) + r
        m = (X >= xmin) & (X <= xmax) & (Y >= ymin) & (Y <= ymax)
        if not m.any(): continue
        P = np.c_[X[m], Y[m]]; ab = b - a; L2 = max(ab @ ab, 1e-9)
        t = np.clip(((P - a) @ ab) / L2, 0, 1)
        dist = np.linalg.norm(P - (a + t[:, None] * ab), axis=1)
        d = da + (db - da) * t
        D[m] = np.maximum(D[m], d - dist / TAN)

def midline(pts, x):
    """Blade centre and half-width at station x."""
    sel = np.abs(pts[:, 0] - x) < 0.6
    if sel.sum() < 2: return None
    ys = pts[sel, 1]; return 0.5 * (ys.min() + ys.max()), 0.5 * (ys.max() - ys.min())

def feather(i, pts, X, Y, inside, ed, rng):
    D = np.zeros(X.shape)
    xt = pts[:, 0].max()
    xs = np.arange(9.0, xt - 6, 0.5)
    mids = [(x,) + midline(pts, x) for x in xs if midline(pts, x)]
    mids = np.array(mids)
    rach = mids[:, :2]; n = len(rach)
    stroke(D, X, Y, rach, np.linspace(SHAFT[0], SHAFT[1], n))
    s = 0.0; k = 0
    while k < n - 3:
        x, yc, hw = mids[k]
        tang = rach[min(k + 1, n - 1)] - rach[max(k - 1, 0)]; tang /= np.linalg.norm(tang)
        for side in (1, -1):
            nrm = np.array([-tang[1], tang[0]]) * side
            ang = math.radians(30 + rng.uniform(-3, 3))
            dirv = math.cos(ang) * tang + math.sin(ang) * nrm
            L = max(0.5, (hw - 1.3) / math.sin(ang))
            pts_b = [rach[k] + dirv * L * u + tang * 0.12 * L * u * u for u in np.linspace(0, 1, 8)]
            fade = 1 - k / n
            stroke(D, X, Y, pts_b, np.linspace(BARB[0] * (0.55 + 0.45 * fade), BARB[1], 8))
        step = 2.7 + rng.uniform(-0.3, 0.5)
        if rng.random() < 0.07: step += 2.0           # a split in the vane, as real feathers have
        k += max(1, int(round(step / 0.5)))
    return D

def stars(i, pts, X, Y, inside, ed, rng):
    """Sparkles: each star is tapered V-bit rays from a deep centre (4 rays, the bright ones 8), joined by a faint
    dotted constellation line."""
    D = np.zeros(X.shape)
    xt = pts[:, 0].max()
    keep = []
    for _ in range(600):
        x = rng.uniform(11, xt - 6); m = midline(pts, x)
        if m is None or m[1] < 3.0: continue
        p = np.array([x, m[0] + rng.uniform(-1, 1) * (m[1] - 2.6)])
        if all(np.hypot(*(p - q)) > 6.5 for q in keep): keep.append(p)
        if len(keep) >= 11: break
    keep = np.array(sorted(keep, key=lambda p: p[0]))
    mags = rng.choice([1.0, 1.6, 2.4, 3.2], size=len(keep), p=[0.35, 0.3, 0.22, 0.13])
    for a, b in zip(keep[:-1], keep[1:]):
        if rng.random() < 0.7 and np.hypot(*(a - b)) < 16:
            L = np.hypot(*(b - a)); n = int(L / 1.2)
            for k in range(1, n):                       # dotted: short dashes
                u0, u1 = k / n, min(1, k / n + 0.35 / L)
                stroke(D, X, Y, [a + (b - a) * u0, a + (b - a) * u1], [0.07, 0.07])
    for p, r in zip(keep, mags):
        rot = rng.uniform(0, 45)
        rays = [(ang, r) for ang in (0, 90, 180, 270)]
        if r >= 2.4:
            rays += [(ang, r * 0.45) for ang in (45, 135, 225, 315)]
        for ang, L in rays:
            v = np.array([math.cos(math.radians(ang + rot)), math.sin(math.radians(ang + rot))])
            stroke(D, X, Y, [p, p + v * L], [0.12 + 0.11 * r, 0.0])
    return D


def flow(i, pts, X, Y, inside, ed, rng):
    """Lines that follow the blade's edge, inset 1.0, 2.0, 3.0..., tapering toward the tip."""
    D = np.zeros(X.shape)
    xt = pts[:, 0].max()
    for off in (1.1, 2.2, 3.3, 4.4):
        lev = np.abs(ed - off) < 0.5 / PX * 2
        # trace as dense points: use level set directly as a depth band
        d = np.clip(0.28 - 0.18 * (X - 8) / (xt - 8), 0.05, 0.28)
        band = (np.abs(ed - off) * 1.0)
        D = np.maximum(D, np.where((X > 10) & inside, d - band / TAN, 0))
    return D

def save_strokes(i):
    os.makedirs(os.path.join(HERE, 'engraving'), exist_ok=True)
    nm = W.RIB_NAMES[i]
    json.dump(dict(blade=nm, face='visible face, z %.1f in the blade frame' % W.PLATE_T, depths='design depths: on 2.0 plate the CAM cuts 0.65 of each (blades_nc ENG_SCALE)', bit='30 deg V-bit (T2)', strokes=STROKES),
              open(os.path.join(HERE, 'engraving', 'feather_%s.json' % nm), 'w'))
    mir = [[[-x, y, d] for x, y, d in s] for s in STROKES]
    json.dump(dict(blade=nm + ' (left wing, mirrored)', face='visible face', bit='30 deg V-bit (T2)', strokes=mir),
              open(os.path.join(HERE, 'engraving', 'feather_%s_L.json' % nm), 'w'))
    STROKES.clear()


def image(name, fn, title, seed):
    rng = np.random.default_rng(seed)
    tiles = []
    from scipy.spatial import cKDTree
    for i in range(3):
        STROKES.clear()
        pts = outline(i)
        X, Y, inside = grid(pts)
        ed = edge_dist(X, Y, pts)
        CUR.update(tree=cKDTree(pts), inside=inside, x0=X[0, 0], y1=Y[0, 0])
        D = fn(i, pts, X, Y, inside, ed, rng)
        D = np.clip(D, 0, DMAX)
        D[~inside] = 0
        D[inside & (ed < 0.6)] = 0                    # keep 0.6 of untouched edge
        if name == 'feather':
            save_strokes(i)
        hole = np.hypot(X, Y) < W.BEARING_BORE / 2
        img = np.full(X.shape + (3,), 238, np.uint8)  # page outside the blade
        g = (255 - (D / DMAX) * 235).astype(np.uint8)
        for c in range(3): img[..., c] = np.where(inside & ~hole, g, img[..., c])
        tiles.append((W.RIB_NAMES[i], Image.fromarray(img)))
    W_ = max(t.size[0] for _, t in tiles) + 40
    H_ = sum(t.size[1] for _, t in tiles) + 40 * 3 + 70
    sheet = Image.new('RGB', (W_, H_), (238, 238, 238))
    d = ImageDraw.Draw(sheet)
    d.text((20, 15), title, fill=(0, 0, 0), font=FONT)
    y = 60
    for nm, t in tiles:
        d.text((20, y), '%s blade (100 mm; pivot at the left)' % nm, fill=(60, 60, 60), font=SMALL)
        sheet.paste(t, (20, y + 22)); y += t.size[1] + 40
    d.text((20, H_ - 28), 'depth map: white = untouched 6061, black = %.1f deep (30 deg V-bit: %.2f wide); the visible face, as cut' % (DMAX, 2 * DMAX * TAN), fill=(60, 60, 60), font=SMALL)
    out = os.path.join(HERE, 'docs', 'engraving-%s.png' % name)
    sheet.save(out); print(out)

if __name__ == '__main__':
    image('feather', feather, 'Engraving: feather veining (chosen) - shaft 1.0 deep, barbs 0.65 tapering out, the odd split', 3)
# image('stars', stars, 'Engraving B: star chart - tapered sparkles (bigger = deeper), a faint dotted constellation line', 7)
#image('flow', flow, 'Engraving C: flow lines - four lines following the blade edge, fading toward the tip', 1)
