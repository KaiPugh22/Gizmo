"""
Star-chart engravings for the 2.0 aluminium parts on the LED-backs plate: the four LED backs, the four spacer rings and
the strap cross (Kai, 2026-12-10: "add engravings to all of them"). The band covers' style (the star chart without a
border, chosen 2026-12-02): constellations of stars joined by fine chords, a tapered four-point star or two, and
scattered small stars. No frames or border lines (memory: Kai dislikes them). Depth-map preview first (memory:
"engravings as depth maps first").

    ~/.local/share/crown-cad/bin/python -I engrave_led.py      # engraving_led.json and engraving_led_preview.png

Every stroke is [x, y, depth] in its part's own frame (discs and rings centred on 0, 0; the cross as its STEP lies),
cut with T2, the 30 deg V-bit with its 0.3 tip, by blades_nc's engrave_op (depth first, one entry a stroke). Each
groove's edge, the tip plus its cone at that depth, stays CLEAR from every edge of its part (outline, holes, slots).
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
TIP_R, TAN15 = 0.15, math.tan(math.radians(15))
CLEAR = 0.45                        # groove edge to a part's edge, as the blades' feathers (0.45 there)
D_STAR, D_LINE, D_DOT, D_RING = 0.65, 0.32, 0.45, 0.25   # bolder (Kai: "Make it bolder"): 0.65 is the 2.0 plate's max, as the blades
OUT_JSON = os.path.join(HERE, 'engraving_led.json')
OUT_PNG = os.path.join(HERE, 'engraving_led_preview.png')


def width(d):
    return TIP_R + d * TAN15


# ---------------------------------------------------------------- the parts' edges, as distance functions
def disc_edges():
    import led_backs_nc as LB
    e, r = (LB.SLOT_L - LB.SLOT_W) / 2, LB.SLOT_W / 2

    def dist(p):
        x, y = p
        d_out = LB.D / 2 - math.hypot(x, y)
        d_slot = math.hypot(max(abs(x) - e, 0.0), y) - r
        d_holes = min(math.hypot(x, y - s * LB.HOLE_Y) - LB.HOLE_D / 2 for s in (1, -1))
        return min(d_out, d_slot, d_holes)
    return dist


def ring_edges():
    import led_backs_nc as LB

    def dist(p):
        rr = math.hypot(*p)
        return min(LB.RING_OD / 2 - rr, rr - LB.RING_ID / 2)
    return dist


def cross_edges():
    import led_backs_nc as LB
    from scipy.spatial import cKDTree
    import blades_nc as B
    F = LB.cross_face()
    out = np.array(B.W.wire_points(F.outer_wire(), 0.05))
    slots = [np.array(B.W.wire_points(w, 0.05)) for w in F.inner_wires()]
    tree = cKDTree(np.concatenate([out] + slots))

    def dist(p):
        p = np.asarray(p, float)
        d = tree.query(p)[0]
        inside = B.inside(out, p[None])[0] and not any(B.inside(s, p[None])[0] for s in slots)
        return d if inside else -d
    return dist, out, slots


# ---------------------------------------------------------------- drawing elements as strokes
def star4(c, size, rot=0.0, d=D_STAR):
    """A tapered four-point star: each ray a stroke from its tip (shallow) in to the centre (deep) and out again."""
    out = []
    for k in range(2):
        a = rot + k * math.pi / 2
        u = np.array([math.cos(a), math.sin(a)])
        p0, p1 = np.array(c) - u * size, np.array(c) + u * size
        n = 9
        pts = []
        for t in np.linspace(0, 1, n):
            depth = 0.06 + (d - 0.06) * (1 - abs(2 * t - 1)) ** 1.15
            q = p0 + (p1 - p0) * t
            pts.append([float(q[0]), float(q[1]), round(depth, 3)])
        out.append(pts)
    return out


def dot(c, d=D_DOT):
    return [[float(c[0]), float(c[1]), d]]


def line(a, b, d=D_LINE, gap=0.0):
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a)
    if L < 2 * gap + 0.4:
        return None
    u = (b - a) / L
    a2, b2 = a + u * gap, b - u * gap
    return [[float(a2[0]), float(a2[1]), d], [float(b2[0]), float(b2[1]), d]]


def ok_stroke(st, dist):
    for (x0, y0, d0), (x1, y1, d1) in zip(st, st[1:] or st):
        n = max(2, int(math.hypot(x1 - x0, y1 - y0) / 0.1) + 1)
        for t in np.linspace(0, 1, n):
            p = (x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
            if dist(p) < width(d0 + (d1 - d0) * t) + CLEAR:
                return False
    return True


def star_chart(dist, region, seed, n_const=2, n_dots=12, big=()):
    """Constellations: 3-4 stars each (dots), chords between them, plus scattered dots and the four-point stars `big`
    ((x, y, size)), all inside region (x0, y0, x1, y1) and clear of every edge."""
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = region
    strokes, stars = [], []
    for bx, by, bs in big:
        st = star4((bx, by), bs, rot=math.radians(45 * (seed % 2)))
        if all(ok_stroke(s, dist) for s in st):
            strokes += st
            stars.append((bx, by, bs + 0.6))

    def free(p, r):
        return dist(p) >= width(D_DOT) + CLEAR and all(math.hypot(p[0] - q[0], p[1] - q[1]) >= r + q[2] for q in stars)
    for _ in range(n_const):
        for attempt in range(200):
            pts = []
            p = (rng.uniform(x0, x1), rng.uniform(y0, y1))
            if not free(p, 1.2):
                continue
            pts.append(p)
            for k in range(int(rng.integers(4, 6)) - 1):
                for _try in range(60):
                    a = rng.uniform(0, 2 * math.pi)
                    L = rng.uniform(3.2, 5.2)
                    q = (pts[-1][0] + L * math.cos(a), pts[-1][1] + L * math.sin(a))
                    if x0 <= q[0] <= x1 and y0 <= q[1] <= y1 and free(q, 1.2):
                        ln = line(pts[-1], q, gap=0.55)
                        if ln and ok_stroke(ln, dist):
                            pts.append(q)
                            break
            if len(pts) >= 3:
                for a_, b_ in zip(pts, pts[1:]):
                    strokes.append(line(a_, b_, gap=0.55))
                for q in pts:
                    strokes.append(dot(q, D_DOT + 0.15))
                    stars.append((q[0], q[1], 0.5))
                break
    for _ in range(n_dots * 20):
        if sum(1 for s in strokes if len(s) == 1) >= n_dots + 4 * n_const:
            break
        p = (rng.uniform(x0, x1), rng.uniform(y0, y1))
        if free(p, 0.9):
            d = float(rng.choice([0.3, 0.38, 0.45]))
            strokes.append(dot(p, d))
            stars.append((p[0], p[1], 0.35))
    return [s for s in strokes if s]


def ring_dots(dist, r_mid, n):
    return [dot((r_mid * math.cos(2 * math.pi * k / n), r_mid * math.sin(2 * math.pi * k / n)), D_RING) for k in range(n)]


# ---------------------------------------------------------------- depth map preview
def depth_map(strokes, box, px):
    x0, y0, x1, y1 = box
    nx, ny = int((x1 - x0) * px) + 1, int((y1 - y0) * px) + 1
    X, Y = np.meshgrid(x0 + np.arange(nx) / px, y0 + np.arange(ny) / px, indexing='ij')
    Dm = np.zeros((nx, ny))
    for st in strokes:
        segs = list(zip(st, st[1:])) if len(st) > 1 else [(st[0], st[0])]
        for (ax, ay, ad), (bx, by, bd) in segs:
            vx, vy = bx - ax, by - ay
            L2 = vx * vx + vy * vy
            t = np.clip(((X - ax) * vx + (Y - ay) * vy) / L2, 0, 1) if L2 > 1e-12 else np.zeros_like(X)
            dd = ad + (bd - ad) * t
            dist = np.hypot(X - (ax + vx * t), Y - (ay + vy * t))
            cut = dd - np.maximum(dist - TIP_R, 0) / TAN15
            Dm = np.maximum(Dm, cut)
    return Dm


def render(parts, fn):
    from PIL import Image, ImageDraw, ImageFont
    px = 16
    f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 22)
    fs = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 15)
    tiles = []
    for name, (inside, strokes, box) in parts.items():
        Dm = depth_map(strokes, box, px)
        x0, y0, x1, y1 = box
        nx, ny = Dm.shape
        X, Y = np.meshgrid(x0 + np.arange(nx) / px, y0 + np.arange(ny) / px, indexing='ij')
        mask = np.vectorize(lambda a, b: inside((a, b)) >= 0)(X, Y)
        z = -Dm
        gx, gy = np.gradient(z, 1 / px)
        shade = np.clip(0.75 + 0.9 * (-gx * 0.6 + gy * 0.6), 0.25, 1.15)
        base = np.array([200, 196, 188], float)
        rgb = np.where(mask[..., None], (base * shade[..., None]).clip(0, 255), np.array([22, 24, 30], float))
        img = Image.fromarray(np.transpose(rgb[:, ::-1], (1, 0, 2)).astype(np.uint8))
        tiles.append((name, img, float(Dm.max()), len(strokes)))
    W = sum(t[1].width for t in tiles) + 40 * (len(tiles) + 1)
    H = max(t[1].height for t in tiles) + 170
    sheet = Image.new('RGB', (W, H), (14, 16, 22))
    d = ImageDraw.Draw(sheet)
    d.text((40, 20), 'The four LED back caps: the star chart, no border (depth map, 16 px/mm, hill-shaded)',
           fill=(240, 220, 160), font=f)
    d.text((40, 52), 'Bolder: T2, the 30 deg V-bit: the big star 0.65 deep, chords 0.32, stars 0.30-0.60; every groove 0.45 or more '
           'from every edge. Nothing cut yet.', fill=(190, 190, 200), font=fs)
    x = 40
    for name, img, dmax, n in tiles:
        sheet.paste(img, (x, 100))
        d.text((x, 100 + img.height + 10), '%s  (deepest %.2f, %d strokes)' % (name, dmax, n), fill=(220, 220, 230), font=fs)
        x += img.width + 40
    sheet.save(fn)
    return fn


def main():
    import blades_nc as B                           # noqa: F401 (paths for led_backs_nc)
    disc = disc_edges()
    out, parts = {}, {}
    for k in range(4):
        sx = -8.0 if k % 2 == 0 else 8.0
        st = star_chart(disc, (-11.0, -11.0, 11.0, 11.0), seed=11 + k, n_const=1, n_dots=7,
                        big=((sx, 0.0, 2.75), (-sx * 0.55, 8.4, 1.35), (-sx * 0.55, -8.4, 1.35)))
        out['led_back_%d' % (k + 1)] = st
        parts['LED back %d' % (k + 1)] = (disc, st, (-12.5, -12.5, 12.5, 12.5))
    # Kai, 2026-12-10: "I meant the circle caps": the four LED backs only, not the rings or the cross
    for k, st in out.items():
        dist = disc
        assert all(ok_stroke(s, dist) for s in st), k
    json.dump(dict(tool='T2, 30 deg V, 0.3 tip', clear=CLEAR, frames='each disc centred on 0,0, its slot along x',
                   strokes=out), open(OUT_JSON, 'w'), indent=0)
    print(render(parts, OUT_PNG))
    print({k: len(v) for k, v in out.items()})


if __name__ == '__main__':
    main()
