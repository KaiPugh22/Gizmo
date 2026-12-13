"""
Proof of the posted rack programs: a height-map simulation of each .cnc file as written, against the STEPs.
README.md, "The checks". Run by rack_nc.py after every build, or alone:

    ~/.local/share/crown-cad/bin/python -I rack_check.py       # re-checks the last build (build reruns it anyway)

Two simulations per program:
  coarse (0.02 grid, the whole blank, every tool): overcut, through cuts, loose waste, rapids against the material
         there at that moment, travel inside the cut zone, the deepest reach of each bit against its flute and the
         20 mm it sticks out;
  fine   (0.005 grid, each tooth gap, every T4 move with the T1 tip channel cut before it): T4's engagement width at
         every 0.02 of travel, its removal per mm of travel (averaged over 0.1) times feed, which side of the travel
         the metric is taken on (climb or conventional), its depth of cut, and the finished gap against the STEP.
"""
import hashlib
import json
import math
import os
import re
import sys
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rack_nc as N                                 # noqa: E402
import rack_t4 as T4                                # noqa: E402

NUM = r'([-+]?(?:\d+\.?\d*|\.\d+))'
RADIUS = {1: N.R1, 4: T4.R}
FLUTE = {1: N.T1_FLUTE, 4: N.T4_FLUTE_LISTED}


# --------------------------------------------------------------------------------------------- parse
def parse(path):
    """Every move: dict(tool, g, p0, p1, c (arcs), ccw, f, line)."""
    out, tool, x, y, z, mode, f = [], None, None, None, None, 0, None
    for n, raw in enumerate(open(path).read().splitlines(), 1):
        s = re.sub(r'\(.*?\)', '', raw).strip().upper()
        if not s:
            continue
        m = re.match(r'T(\d+)M6', s)
        if m:
            tool = int(m.group(1))
            continue
        if re.match(r'G28\b', s):
            continue
        for gg in re.findall(r'\bG(\d+)', s):
            if int(gg) in (0, 1, 2, 3):
                mode = int(gg)
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZIJF])' + NUM, s))
        if 'F' in w:
            f = w['F']
        if not any(k in w for k in 'XYZ'):
            continue
        nx, ny, nz = w.get('X', x), w.get('Y', y), w.get('Z', z)
        mv = dict(tool=tool, g=mode, p0=(x, y, z), p1=(nx, ny, nz), f=f, line=n)
        if mode in (2, 3):
            mv['c'] = (x + w.get('I', 0.0), y + w.get('J', 0.0))
            mv['ccw'] = mode == 3
        out.append(mv)
        x, y, z = nx, ny, nz
    return out


def pieces(mv, step=0.05):
    """A move as straight 3D pieces (arcs sampled; a G2/G3 that returns to its start is a full circle, as on the
    machine)."""
    p0, p1 = mv['p0'], mv['p1']
    if p0[0] is None or p0[1] is None:
        return [((p1[0], p1[1], p0[2] if p0[2] is not None else p1[2]), p1)]
    if mv['g'] in (0, 1):
        return [(p0, p1)]
    c = mv['c']
    r = math.hypot(p0[0] - c[0], p0[1] - c[1])
    a0 = math.atan2(p0[1] - c[1], p0[0] - c[0])
    a1 = math.atan2(p1[1] - c[1], p1[0] - c[0])
    if mv['ccw']:
        while a1 <= a0 + 1e-12:
            a1 += 2 * math.pi
    else:
        while a1 >= a0 - 1e-12:
            a1 -= 2 * math.pi
    n = max(2, int(math.ceil(abs(a1 - a0) * r / step)))
    pts = [(c[0] + r * math.cos(a0 + (a1 - a0) * k / n), c[1] + r * math.sin(a0 + (a1 - a0) * k / n), p0[2] + (p1[2] - p0[2]) * k / n)
           for k in range(n + 1)]
    return list(zip(pts, pts[1:]))


def seg_zmin(X, Y, a, b, r):
    """For cells X, Y (broadcast), the lowest tip Z a flat bit of radius r reaches over them moving a -> b (3D, Z
    linear along the move); +inf where it does not reach."""
    ax, ay, az = a
    bx, by, bz = b
    vx, vy = bx - ax, by - ay
    L = math.hypot(vx, vy)
    if L < 1e-9:
        d2 = (X - bx) ** 2 + (Y - by) ** 2
        return np.where(d2 <= r * r, min(az, bz), np.inf)
    ux, uy = vx / L, vy / L
    s0 = (X - ax) * ux + (Y - ay) * uy
    dp = np.abs(-(X - ax) * uy + (Y - ay) * ux)
    w = np.sqrt(np.clip(r * r - dp * dp, 0, None))
    lo, hi = np.clip(s0 - w, 0, L), np.clip(s0 + w, 0, L)
    zl = az + (bz - az) * lo / L
    zh = az + (bz - az) * hi / L
    z = np.minimum(zl, zh)
    inside = (dp <= r) & (s0 - w <= L) & (s0 + w >= 0)
    return np.where(inside, z, np.inf)


class Map:
    def __init__(self, x0, y0, x1, y1, px, h0):
        self.x0, self.y0, self.px = x0, y0, px
        self.nx, self.ny = int(math.ceil((x1 - x0) / px)) + 1, int(math.ceil((y1 - y0) / px)) + 1
        self.X = x0 + np.arange(self.nx) * px
        self.Y = y0 + np.arange(self.ny) * px
        self.h = np.full((self.nx, self.ny), h0, np.float64)

    def window(self, a, b, r):
        xs = (min(a[0], b[0]) - r, max(a[0], b[0]) + r)
        ys = (min(a[1], b[1]) - r, max(a[1], b[1]) + r)
        i0 = max(0, int(math.floor((xs[0] - self.x0) / self.px)))
        i1 = min(self.nx, int(math.ceil((xs[1] - self.x0) / self.px)) + 1)
        j0 = max(0, int(math.floor((ys[0] - self.y0) / self.px)))
        j1 = min(self.ny, int(math.ceil((ys[1] - self.y0) / self.px)) + 1)
        return i0, i1, j0, j1

    def zmin(self, a, b, r):
        i0, i1, j0, j1 = self.window(a, b, r)
        if i1 <= i0 or j1 <= j0:
            return None
        return (i0, i1, j0, j1), seg_zmin(self.X[i0:i1, None], self.Y[None, j0:j1], a, b, r)

    def cut(self, a, b, r, centre=False):
        """Carve; return the deepest material over the tip (axial reach) before the cut, and, if asked, on a move that
        takes metal right across the bit (a full slot), the deepest cut near its centre line (0 for a side cut)."""
        w = self.zmin(a, b, r)
        if w is None:
            return (0.0, 0.0) if centre else 0.0
        (i0, i1, j0, j1), z = w
        hw = self.h[i0:i1, j0:j1]
        m = np.isfinite(z) & (hw > z + 1e-9)
        reach = float((hw - z)[m].max()) if m.any() else 0.0
        cd = 0.0
        if centre and m.any() and math.hypot(b[0] - a[0], b[1] - a[1]) > 1e-9:
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            X, Y = self.X[i0:i1, None], self.Y[None, j0:j1]
            lat = -(X - a[0]) * uy + (Y - a[1]) * ux
            dp = np.abs(lat)
            s0 = (X - a[0]) * ux + (Y - a[1]) * uy
            new = m & ((hw - z) > 0.05)
            latn = np.broadcast_to(lat, m.shape)[new]
            if new.any() and latn.max() - latn.min() > 1.8 * r:          # metal taken right across: a full slot
                c = new & (dp <= 0.2 * r) & (s0 >= 0) & (s0 <= L + r)
                cd = float((hw - z)[c].max()) if c.any() else 0.0
        hw[m] = z[m]
        return (reach, cd) if centre else reach

    def hits(self, a, b, r, clear=0.0):
        """Material within the bit's reach above its tip along a rapid (by more than `clear`)."""
        w = self.zmin(a, b, r)
        if w is None:
            return 0.0
        (i0, i1, j0, j1), z = w
        hw = self.h[i0:i1, j0:j1]
        m = np.isfinite(z) & (hw > z + clear)
        return float((hw - z)[m].max()) if m.any() else 0.0


# --------------------------------------------------------------------------------------------- the stock and the parts
def stock_h0(M, W, Lb, T, cut, bands):
    """Program Z of the material's top: the plate 0, the clamp bands `bands` over it, the spoilboard -T off the blank."""
    X, Y = np.meshgrid(M.X, M.Y, indexing='ij')
    onb = (X >= 0) & (X <= W) & (Y >= 0) & (Y <= Lb)
    h = np.where(onb, 0.0, -T)
    if bands:
        h = np.where(onb & ((Y < cut[1]) | (Y > cut[3])), bands, h)
    return h


def raster(M, poly):
    from PIL import Image, ImageDraw
    img = Image.new('1', (M.ny, M.nx), 0)
    pts = [((y - M.y0) / M.px, (x - M.x0) / M.px) for x, y in poly]
    ImageDraw.Draw(img).polygon(pts, fill=1)
    return np.array(img, bool)


def part_masks(M, parts):
    part = np.zeros((M.nx, M.ny), bool)
    holes = np.zeros_like(part)
    X, Y = np.meshgrid(M.X, M.Y, indexing='ij')
    for p in parts:
        part |= raster(M, p.outline)
        for x, y, r in p.holes:
            holes |= np.hypot(X - x, Y - y) < r
    return part & ~holes, holes


# --------------------------------------------------------------------------------------------- coarse
def coarse(path, W, Lb, T, cut, parts, bands, kind):
    mv = parse(path)
    px = 0.02
    margin = N.FACE_OVER + 1.0
    M = Map(-margin, -1.0, W + margin, Lb + 1.0, px, 0.0)
    M.h = stock_h0(M, W, Lb, T, cut, bands)
    rep = dict(rapid_in_material=0, rapid_down_below_Z1=0, xy_rapid_below_Z2=0, outside_cut_zone=0, outside_blank_plus_facing=0)
    bad, deepest, reach = [], {}, {}
    slot, plunge = (0.0, None), 0.0
    xlo, xhi = (-N.FACE_OVER - 1e-6, W + N.FACE_OVER + 1e-6) if kind == 'face' else (cut[0] - 1e-6, cut[2] + 1e-6)
    ylo, yhi = cut[1] - 1e-6, cut[3] + 1e-6
    for m in mv:
        t = m['tool']
        if t is None:
            continue
        r = RADIUS[t]
        for a, b in pieces(m):
            if b[0] is None or b[1] is None:
                continue                            # Z alone before any X Y: straight after the tool change, at Z20
            if a[2] is None:
                a = (a[0], a[1], b[2])
            if m['g'] == 0:
                hit = M.hits(a, b, r - px, 0.0)
                if hit > 1e-6:
                    rep['rapid_in_material'] += 1
                    bad.append('rapid into material %.3f deep, line %d' % (hit, m['line']))
                if b[2] < a[2] - 1e-9 and b[2] < N.Z_NEAR - 1e-6:
                    rep['rapid_down_below_Z1'] += 1
                    bad.append('rapid down below Z1, line %d' % m['line'])
                if (abs(a[0] - b[0]) > 1e-9 or abs(a[1] - b[1]) > 1e-9) and min(a[2], b[2]) < N.Z_TRAV - 1e-6:
                    rep['xy_rapid_below_Z2'] += 1
                    bad.append('XY rapid below Z2, line %d' % m['line'])
                continue
            for q in (a, b):
                if q[2] >= 0:
                    continue
                if kind == 'face':
                    ok = xlo <= q[0] <= xhi and ylo <= q[1] - r and q[1] + r <= yhi
                else:
                    ok = xlo <= q[0] - r and q[0] + r <= xhi and ylo <= q[1] - r and q[1] + r <= yhi
                if not ok:
                    rep['outside_cut_zone'] += 1
            rc, cd = M.cut(a, b, r, centre=True)
            deepest[t] = min(deepest.get(t, 0.0), b[2], a[2])
            reach[t] = max(reach.get(t, 0.0), rc)
            if t == 1:
                if math.hypot(b[0] - a[0], b[1] - a[1]) > 1e-9:
                    if cd > slot[0]:
                        slot = (cd, m['line'])
                elif rc > plunge:
                    plunge = rc
    if rep['outside_cut_zone']:
        bad.append('%d moves put the bit edge outside the cut zone' % rep['outside_cut_zone'])
    rep['deepest_Z'] = {('T%d' % k): round(v, 4) for k, v in deepest.items()}
    rep['deepest_material_over_the_tip'] = {('T%d' % k): round(v, 4) for k, v in reach.items()}
    rep['flute'] = {('T%d' % k): FLUTE[k] for k in deepest}
    rep['collet_lowest_Z'] = round(min(deepest.values()) + N.STICKOUT, 3) if deepest else None
    rep['T1_full_slot_depth_max'] = [round(slot[0], 4), slot[1]]
    rep['T1_plunge_depth_max'] = round(plunge, 4)
    if slot[0] > N.SLOT_DZ + 0.03:
        bad.append('T1 slots %.3f deep at line %s, over the 0.2 preset' % slot)
    if plunge > N.PECK + 0.03:
        bad.append('T1 plunges %.3f deep at once' % plunge)
    for k, v in deepest.items():
        top = bands if bands else 0.0
        if -v > FLUTE[k] - 1e-9 and k == 4:
            bad.append('T4 deeper than its flute')
        if reach[k] > FLUTE[k] + 1e-9:
            bad.append('T%d meets material %.2f over its tip, past its %.1f flute' % (k, reach[k], FLUTE[k]))
    X, Y = np.meshgrid(M.X, M.Y, indexing='ij')
    if parts:
        from scipy.ndimage import binary_dilation, binary_erosion, label
        part, holes = part_masks(M, parts)
        core = binary_erosion(part, iterations=2)
        over = core & (M.h < -0.02)
        rep['overcut_cells_0.02'] = int(over.sum())
        if over.any():
            i, j = np.argwhere(over)[0]
            bad.append('overcut %d cells, worst %.3f, e.g. X%.2f Y%.2f' % (over.sum(), -M.h[over].min(), M.X[i], M.Y[j]))
        z_thru = -(T + N.UNDER)
        ring = binary_dilation(part | holes, iterations=6) & ~binary_dilation(part | holes, iterations=2)   # 0.04-0.12 out
        hole_in = binary_erosion(holes, iterations=3)
        nthru = (ring | hole_in) & (M.h > z_thru + 0.02)
        rep['not_through_cells'] = int(nthru.sum())
        if nthru.any():
            i, j = np.argwhere(nthru)[0]
            bad.append('not through: %d cells, e.g. X%.2f Y%.2f at Z%.3f' % (nthru.sum(), M.X[i], M.Y[j], M.h[i, j]))
        # loose waste: material still standing (over the spoilboard) that is neither a part nor joined to the frame
        stand = (M.h > -T + 0.01) & (X >= 0) & (X <= W) & (Y >= 0) & (Y <= Lb)
        lab, n = label(stand)
        frame = set(np.unique(lab[stand & ((X <= 0.05) | (X >= W - 0.05) | (Y <= 0.05) | (Y >= Lb - 0.05))]).tolist()) - {0}
        partlab = set(np.unique(lab[core]).tolist()) - {0}
        loose = [k for k in range(1, n + 1) if k not in frame and k not in partlab and (lab == k).sum() > 4]
        rep['parts_free'] = int(len(partlab - frame)) == len(parts) and not (partlab & frame)
        rep['loose_waste_pieces'] = len(loose)
        if not rep['parts_free']:
            bad.append('a part is still joined to the frame')
        if loose:
            bad.append('%d loose pieces of waste' % len(loose))
    else:
        band = (Y >= cut[1] + 0.05) & (Y <= cut[3] - 0.05) & (X >= 0) & (X <= W)
        top = M.h[band]
        rep['faced_band_top'] = [round(float(top.min()), 4), round(float(top.max()), 4)]
    return rep, bad, M


# --------------------------------------------------------------------------------------------- fine, per gap
_MV = None
BAND = math.pi / 2          # half a pitch: each gap's window judges only its own half-teeth; its moves stay inside it


def _fine_gap(args):
    gap, T, idx = args
    gf = T4.GapFrame(gap)
    o = gf.o
    x0, x1 = o[0] - 3.5, gf.x_root + o[0] - 0.0 + 0.6
    y0, y1 = o[1] - 2.6, o[1] + 2.6
    G = T4.Grid(x0, y0, x1, y1, 0.0)
    M = Map(x0, y0, x1, y1, T4.PX, 0.0)
    M.h = G.h.astype(np.float64)
    z_thru = -(T + N.UNDER)
    steps = []          # width, depth, feed, x, y, z, cells, step length, side, counted
    rapid_hits = 0
    for m in _MV:
        if m['tool'] is None:
            continue
        p0, p1 = m['p0'], m['p1']
        if p0[0] is None:
            continue
        xs = (min(p0[0], p1[0]) - 2, max(p0[0], p1[0]) + 2)
        ys = (min(p0[1], p1[1]) - 2, max(p0[1], p1[1]) + 2)
        if m['g'] in (2, 3):
            rr = math.hypot(p0[0] - m['c'][0], p0[1] - m['c'][1])
            xs, ys = (m['c'][0] - rr - 2, m['c'][0] + rr + 2), (m['c'][1] - rr - 2, m['c'][1] + rr + 2)
        if xs[1] < x0 or xs[0] > x1 or ys[1] < y0 or ys[0] > y1:
            continue
        r = RADIUS[m['tool']]
        if m['g'] == 0:
            for a, b in pieces(m):
                if M.hits(a, b, r - 2 * T4.PX, 0.0) > 1e-6:
                    rapid_hits += 1
            continue
        if m['tool'] != 4:
            for a, b in pieces(m, 0.05):
                M.cut(a, b, r)
            continue
        # T4: step it, measuring
        G.h = M.h
        if m['g'] == 1:
            tm = ('L', np.array(p0[:2]), np.array(p1[:2]))
        else:
            tm = ('A', np.array(p0[:2]), np.array(p1[:2]), np.array(m['c']), m['ccw'])
        P, D = T4.samples(tm) if T4.mv_len(tm) > 1e-9 else (np.array([p1[:2]]), np.array([[0.0, 0.0]]))
        n = len(P)
        sl = max(T4.mv_len(tm) / n, 1e-3)
        for k, (p, d) in enumerate(zip(P, D)):
            z = p0[2] + (p1[2] - p0[2]) * (k + 1) / n
            G.last_side = 0.0
            if T4.mv_len(tm) <= 1e-9:
                # a straight plunge or lift: what it meets is under the whole disc
                w, dep, nc = G.step(p, np.array([1.0, 0.0]), z)
                if nc:
                    w = 2 * T4.R
            else:
                w, dep, nc = G.step(p, d, z)
            steps.append((w, dep, m['f'], p[0], p[1], z, nc, sl, G.last_side if nc else 0.0,
                          1.0 if (nc and abs(p[1] - o[1]) <= BAND) else 0.0))
        M.h = G.h
    S = np.array(steps) if steps else np.zeros((0, 10))
    raw_ae = S[:, 6] * T4.PX * T4.PX / S[:, 7] if len(S) else np.zeros(0)
    sm_ae = T4.rolling_ae(S[:, 6], S[:, 7]) if len(S) else np.zeros(0)
    keep = S[:, 9] > 0
    real = keep & (S[:, 0] > 0.01)                  # a real cut, not a grid cell or two
    conv = real & (S[:, 8] > 0)
    S, raw_ae, sm_ae = S[keep], raw_ae[keep], sm_ae[keep]
    S[:, 6] = raw_ae
    X, Y = np.meshgrid(M.X, M.Y, indexing='ij')
    lx, ly = X - o[0], Y - o[1]
    own = np.abs(ly) <= BAND
    inside = gf.inside(lx, ly) & own
    solid = gf.solid(lx, ly) & (lx <= gf.x_root - 0.0 + 0.5) & own
    from scipy.ndimage import distance_transform_edt as edt
    d_in_solid = edt(solid) * T4.PX
    d_in_gap = edt(inside) * T4.PX
    over = solid & (M.h < -1e-6)
    left = inside & (M.h > z_thru + 1e-6)
    near = np.minimum(np.hypot(S[:, 3] - gap['cA'][0], S[:, 4] - gap['cA'][1]),
                      np.hypot(S[:, 3] - gap['cB'][0], S[:, 4] - gap['cB'][1])) if len(S) else np.zeros(0)
    wide = S[:, 0] > T4.LIMIT + 1e-9
    corner = near < 0.45
    load = S[:, 0] * S[:, 2] / T4.F_CUT if len(S) else np.zeros(0)
    k = int(np.argmax(S[:, 0])) if len(S) else 0
    kn = np.where(~corner)[0]
    k2 = int(kn[np.argmax(S[kn, 0])]) if len(kn) else 0
    return dict(gap=idx, y=round(float(o[1]), 3), steps=len(S),
                width_max=round(float(S[:, 0].max()), 4) if len(S) else 0,
                width_max_at=[round(float(v), 3) for v in S[k, 3:6]] if len(S) else None,
                width_max_away_from_root_corners=round(float(S[kn, 0].max()), 4) if len(kn) else 0,
                width_max_away_at=[round(float(v), 3) for v in S[k2, 3:6]] if len(kn) else None,
                steps_over_0p08=int(wide.sum()), steps_over_0p08_away_from_root_corners=int((wide & ~corner).sum()),
                feed_at_wide_steps=[int(S[wide, 2].min()), int(S[wide, 2].max())] if wide.any() else None,
                material_per_mm_at_wide_steps_max=round(float(S[wide, 6].max()), 4) if wide.any() else None,
                material_per_mm_max_mm2=round(float(S[:, 6].max()), 4) if len(S) else 0,
                load_max_width_x_feed_over_260=round(float(load.max()), 4) if len(S) else 0,
                load_max_removal_per_mm_x_feed_over_260=round(float((sm_ae * S[:, 2] / T4.F_CUT).max()), 4) if len(S) else 0,
                load_max_removal_per_mm_x_feed_over_260_unaveraged=round(float((raw_ae * S[:, 2] / T4.F_CUT).max()), 4) if len(S) else 0,
                steps_real_cut=int(real.sum()), steps_conventional=int(conv.sum()),
                conventional_fraction=round(float(conv.sum() / max(1, real.sum())), 4),
                axial_depth_max=round(float(S[:, 1].max()), 4) if len(S) else 0,
                deepest_Z=round(float(S[:, 5].min()), 4) if len(S) else 0,
                rapid_in_material=rapid_hits,
                overcut_cells=int(over.sum()), overcut_max_mm=round(float(d_in_solid[over].max()), 4) if over.any() else 0.0,
                left_cells=int(left.sum()), left_max_mm=round(float(d_in_gap[left].max()), 4) if left.any() else 0.0,
                hist=np.histogram(S[:, 0], bins=[0, 0.02, 0.04, 0.06, 0.07, 0.075, 0.08, 0.1, 0.2, 0.4, 1.0])[0].tolist() if len(S) else [])


def fine(path, parts, T):
    global _MV
    _MV = parse(path)
    jobs = []
    for p in parts:
        for i, g in enumerate(p.gaps):
            jobs.append((g, T, '%s gap %d' % (p.name, i + 1)))
    import multiprocessing as mp
    with mp.get_context("fork").Pool(min(10, len(jobs))) as pool:
        res = pool.map(_fine_gap, jobs)
    return res


# --------------------------------------------------------------------------------------------- picture
def picture(M, W, Lb, cut, parts, bands, title, sub, fn):
    from PIL import Image, ImageDraw, ImageFont
    s = 9.0 if Lb > 60 else 14.0
    ox, oy = 60, 70
    img = Image.new('RGB', (int(W * s) + 470, int(Lb * s) + 120), 'white')
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 15)
    fs = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 12)
    P = lambda x, y: (ox + x * s, oy + (Lb - y) * s)
    # material height as grey: plate top light, through black
    i0 = int(round((0 - M.x0) / M.px))
    i1 = int(round((W - M.x0) / M.px))
    j0 = int(round((0 - M.y0) / M.px))
    j1 = int(round((Lb - M.y0) / M.px))
    hm = M.h[i0:i1 + 1, j0:j1 + 1]
    lo = -abs(hm.min()) if hm.min() < 0 else -1
    g = np.clip((hm - lo) / (max(hm.max(), 0) - lo + 1e-9), 0, 1)
    g = (60 + 175 * g).astype(np.uint8)
    im = Image.fromarray(g.T[::-1]).resize((int(W * s), int(Lb * s)))
    img.paste(Image.merge('RGB', (im, im, im)), (ox, oy))
    d.rectangle([P(0, Lb), P(W, 0)], outline=(30, 30, 30), width=2)
    for y0, y1 in ((0, cut[1]), (cut[3], Lb)):
        a, b = P(0, y1), P(W, y0)
        d.rectangle([a, b], outline=(210, 110, 20), width=3)
        d.text((P(W, 0)[0] + 12, (a[1] + b[1]) / 2 - 8), 'clamps only here (%s mm band%s)' % (N.f4(y1 - y0), ', 5 over the faced top' if bands else ''),
               fill=(170, 90, 20), font=fs)
    for p in parts:
        d.line([P(*q) for q in np.vstack([p.outline, p.outline[:1]])[::2]], fill=(20, 60, 200), width=2)
        for x, y, r in p.holes:
            d.ellipse([P(x - r, y + r), P(x + r, y - r)], outline=(200, 0, 0), width=2)
        cy = (p.lo[1] + p.hi[1]) / 2
        d.text((P(W, 0)[0] + 12, P(0, cy)[1] - 18), '<- %s' % p.name, fill=(20, 60, 200), font=f)
        d.text((P(W, 0)[0] + 12, P(0, cy)[1] + 2), 'teeth on the left (-X), tips at X%s' % N.f4(p.x_tip), fill=(60, 60, 60), font=fs)
    x0, y0 = P(0, 0)
    d.ellipse([x0 - 6, y0 - 6, x0 + 6, y0 + 6], fill=(220, 0, 0))
    d.text((x0 - 50, y0 + 8), 'XY0, Z0 on top', fill=(220, 0, 0), font=fs)
    d.text((10, 10), title, fill='black', font=f)
    d.text((10, 32), sub, fill=(70, 70, 70), font=fs)
    d.text((10, 48), 'Grey: simulated material height after the program (light = plate top, black = cut through).', fill=(70, 70, 70), font=fs)
    img.save(fn)
    return fn


# --------------------------------------------------------------------------------------------- run
def body_hash(path):
    return hashlib.sha1('\n'.join(s for s in open(path).read().splitlines() if not s.startswith('(')).encode()).hexdigest()


def run_all(made, cache, args):
    fine_done = {}
    summary = []
    for mk in made:
        path = mk['path']
        rel = os.path.relpath(path, N.GIZMO)
        W, Lb, T = mk['blank']
        cut = mk['cut']
        parts = mk.get('parts', [])
        kind = 'face' if 'parts' not in mk else 'rack'
        bands = 0.0
        if mk['route'] == 'plate10' and mk['step'].startswith('B'):
            bands = round(args.stock10 - args.faced, 4)
        if mk['route'] == 'plate10' and mk['step'].startswith('C'):
            bands = round(args.stock10 - N.T_PART, 4)
        rep, bad, M = coarse(path, W, Lb, T, cut, parts, bands, kind)
        res = dict(program=rel, route=mk['route'], step=mk['step'], blank_mm=[W, Lb, T], cut_zone=[round(v, 3) for v in cut],
                   estimate=mk['estimate'], coarse=rep)
        if parts:
            h = body_hash(path)
            if h not in fine_done:
                fine_done[h] = fine(path, parts, T)
            fr = fine_done[h]
            res['fine_T4_per_gap'] = fr
            agg = dict(gaps=len(fr), width_max=max(r['width_max'] for r in fr),
                       width_max_away_from_root_corners=max(r['width_max_away_from_root_corners'] for r in fr),
                       steps=sum(r['steps'] for r in fr), steps_over_0p08=sum(r['steps_over_0p08'] for r in fr),
                       steps_over_0p08_away_from_root_corners=sum(r['steps_over_0p08_away_from_root_corners'] for r in fr),
                       load_max=max(r['load_max_width_x_feed_over_260'] for r in fr),
                       load_max_removal=max(r['load_max_removal_per_mm_x_feed_over_260'] for r in fr),
                       load_max_removal_unaveraged=max(r['load_max_removal_per_mm_x_feed_over_260_unaveraged'] for r in fr),
                       conventional_fraction_max=max(r['conventional_fraction'] for r in fr),
                       axial_depth_max=max(r['axial_depth_max'] for r in fr), deepest_Z=min(r['deepest_Z'] for r in fr),
                       rapid_in_material=sum(r['rapid_in_material'] for r in fr),
                       overcut_max_mm=max(r['overcut_max_mm'] for r in fr), left_max_mm=max(r['left_max_mm'] for r in fr))
            res['fine_T4'] = agg
            if agg['steps_over_0p08_away_from_root_corners']:
                bad.append('T4 wider than 0.08 away from the root corners: %d steps' % agg['steps_over_0p08_away_from_root_corners'])
            if agg['load_max'] > T4.LIMIT + 1e-9:
                bad.append('T4 width x feed over the preset: %.3f' % agg['load_max'])
            if agg['load_max_removal'] > T4.LIMIT + 1e-9:
                bad.append('T4 removal per mm x feed over the preset: %.3f' % agg['load_max_removal'])
            if agg['conventional_fraction_max'] > 0.05:
                bad.append('T4 cuts conventional on %.0f%% of its steps' % (100 * agg['conventional_fraction_max']))
            if agg['axial_depth_max'] > N.AP_T4 + 1e-6:
                bad.append('T4 deeper than 0.48 a level: %.3f' % agg['axial_depth_max'])
            if -agg['deepest_Z'] > N.T4_FLUTE_LISTED + 1e-9:
                bad.append('T4 past its flute')
            if agg['rapid_in_material']:
                bad.append('T4 window: %d rapids in material' % agg['rapid_in_material'])
            if agg['overcut_max_mm'] > 0.012:
                bad.append('a tooth is cut into by %.3f' % agg['overcut_max_mm'])
            if agg['left_max_mm'] > 0.012:
                bad.append('a gap has %.3f left' % agg['left_max_mm'])
        res['problems'] = bad
        stem = os.path.splitext(os.path.basename(path))[0]
        tag = '%s_%s' % (mk['route'], stem)
        res['picture'] = os.path.relpath(picture(M, W, Lb, cut, parts, bands, 'Wing rack: %s' % stem,
                                                 'Blank %s x %s x %s, X x Y; %s' % (N.f4(W), N.f4(Lb), N.f4(T), mk['estimate']),
                                                 os.path.join(HERE, 'sheet_%s.png' % tag)), N.GIZMO)
        json.dump(res, open(os.path.join(HERE, 'check_%s.json' % tag), 'w'), indent=1)
        summary.append(dict(program=rel, problems=bad, estimate=mk['estimate'], check='check_%s.json' % tag,
                            fine=res.get('fine_T4')))
        print(rel, 'PROBLEMS' if bad else 'ok', bad[:5])
    json.dump(summary, open(os.path.join(HERE, 'check_summary.json'), 'w'), indent=1)
    return summary


if __name__ == '__main__':
    sys.argv = [sys.argv[0]]
    N.main()
