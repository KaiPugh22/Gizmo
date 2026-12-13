"""Places strap cross version 2, the second fishing eye and both straps in the master's band frame (x across, + the
wearer's right; y forward; z up, 0 on the band's centreline; mm), and checks the fit on the head. README.md, "In the
master". Usage:
    ~/.local/share/crown-cad/bin/python -I -B place_v2.py
writes placed/strap_cross_v2_placed.step, placed/fishing_eye_2_placed.stl, placed/strap_overhead_ref.stl,
placed/strap_round_ref.stl and placed/placed.json. The crown's parts come from hardware/cad/wings/tools/scene.py
(read only), cached outside the project in the system temp folder; --rescene rebuilds the cache.
"""
import json
import math
import os
import struct
import sys

import numpy as np
from scipy.spatial import ConvexHull, cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
OUT = os.path.join(HERE, 'placed')
sys.path.insert(0, HERE)
import strap_cross_v2 as X                          # noqa: E402

# --- the head: fusion_master.py stage_head / crown_scale; HEAD_* and BAND_Z from headband/stl/v4_params.json ------
V4 = json.load(open(os.path.join(GIZMO, 'hardware', 'cad', 'headband', 'stl', 'v4_params.json')))
HEAD_A, HEAD_B, HEAD_C, HEAD_N = V4['HEAD_A'], V4['HEAD_B'], 130.0, 3.0
BAND_Z = 48.0
BAND_T = V4['BAND_T']
END_BOSS_Z = V4['END_BOSS_Z']                       # the elastic slot's centre above the band's centreline (5.75)

# --- where the band's ends are: headband.py v3_plan / theta_at_arc (worked out by headband_ends(), checked against
#     headband/stl/placed_for_fusion/assembly_v4.stl below)
# --- the first fishing eye: eye_back_split.py EYE_X 46, EYE_HOLE_PITCH 42.5; the cup's land at native z -28.573
#     (eye_back_split.json report.cup_back.land_z); native -> band: wings/tools/scene.py native_to_band
EYE_C = np.array([0.0, 121.54, 8.0])
EYE1_X, EYE1_LAND_Z = 46.0, -28.573

GAP = 0.5                                           # ribbons and the plate's contact: 0.5 off the head
WEB_T = 1.5                                         # one layer of webbing under the plate where a strap weaves under it
WEB_UNDER = ((-5.0, 5.0, -10.0, 10.0),              # plate x0, x1, y0, y1: the elastic, between its two slots
             (-10.0, 10.0, 22.5, 32.5))             # the overhead strap, between its two slots (README, "the pose")
RIB_W, RIB_T = 20.0, 1.5
ELASTIC_Z = END_BOSS_Z                              # the elastic runs level at the band's slot height (README)


def _cs(zh):
    return np.maximum(0.0, 1.0 - np.minimum(1.0, (np.abs(zh) / HEAD_C) ** HEAD_N)) ** (1.0 / HEAD_N)


def g(zb):
    """The head's plan scale at band height zb (1 at the band): fusion_master.crown_scale(z) / crown_scale(BAND_Z)."""
    return _cs(np.asarray(zb, float) + BAND_Z) / _cs(BAND_Z)


def F(p):
    p = np.atleast_2d(p)
    s = g(p[:, 2])
    return (p[:, 0] / (HEAD_A * s)) ** 2 + (p[:, 1] / (HEAD_B * s)) ** 2


def normal(p, h=1e-4):
    p = np.asarray(p, float)
    n = np.array([(F(p + e) - F(p - e))[0] for e in np.eye(3) * h])
    return n / np.linalg.norm(n)


def head_cloud(step=0.3):
    pts = []
    for zb in np.arange(-45.0 - BAND_Z + 0.01, HEAD_C - BAND_Z - 0.05, step):
        s = float(g(zb))
        a, b = HEAD_A * s, HEAD_B * s
        per = math.pi * (3 * (a + b) - math.sqrt((3 * a + b) * (a + 3 * b)))
        n = max(8, int(per / step))
        t = np.linspace(0, 2 * math.pi, n, endpoint=False)
        pts.append(np.c_[a * np.sin(t), b * np.cos(t), np.full(n, zb)])
    return np.concatenate(pts)


HEAD = None


def head_gap(pts):
    """Signed distance to the head surface (negative inside), to about 0.05."""
    global HEAD
    if HEAD is None:
        HEAD = cKDTree(head_cloud())
    pts = np.atleast_2d(pts)
    d = HEAD.query(pts)[0]
    return np.where(F(pts) < 1.0, -d, d)


def back_point(zb):
    return np.array([0.0, -HEAD_B * float(g(zb)), zb])


def headband_ends():
    sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cad', 'headband'))
    import headband as Hb
    _, end_s = Hb.v3_plan(True)
    t_end = Hb.theta_at_arc(end_s, 0.0, 1.0)
    t_slot = Hb.theta_at_arc(end_s - Hb.END_BOSS_ARC / 2.0, 0.0, 1.0)
    out = {}
    for nm, t in (('end', t_end), ('slot', t_slot)):
        p, n = np.array(Hb.ellipse_point(t)), np.array(Hb.ellipse_normal(t))
        out[nm] = dict(theta=t, mid=np.r_[p + n * BAND_T / 2, END_BOSS_Z], inner=np.r_[p, END_BOSS_Z], n=np.r_[n, 0.0])
    out['end_s'] = end_s
    return out


# --- the plate's pose ---------------------------------------------------------------------------------------------
def plate_frame(zq, yq):
    """The plate tangent to the head at height zq on the back's centre line, its head side GAP off, touching at plate
    point (0, yq). Columns: plate x -> band -x, plate y -> up the head, plate z -> into the head (the head side is z T)."""
    P = back_point(zq)
    n = normal(P)
    t = np.array([0.0, n[2], -n[1]])
    O = P + (GAP + X.T) * n - yq * t
    R = np.c_[np.array([-1.0, 0.0, 0.0]), t, -n]
    return R, O


def to_band(R, O, p):
    return O + np.atleast_2d(p) @ R.T


FZ = None                                           # the head side's sample points (plate frame), set in main()


def need():
    """How far each head-side sample must stay off the head: GAP, plus one webbing layer where a strap lies under it."""
    w = np.zeros(len(FZ), bool)
    for x0, x1, y0, y1 in WEB_UNDER:
        w |= (FZ[:, 0] >= x0) & (FZ[:, 0] <= x1) & (FZ[:, 1] >= y0) & (FZ[:, 1] <= y1)
    return np.where(w, GAP + WEB_T, GAP), w


def lifted(R, O):
    """Move the plate straight out from the head until every sample keeps its need (the webbing under it)."""
    req = need()[0]
    for _ in range(4):
        d = float((req - head_gap(to_band(R, O, FZ))).max())
        if d <= 1e-3:
            break
        O = O - R[:, 2] * d                                 # plate z points into the head
    return O


def pose_for(yq):
    lo, hi = -40.0, 50.0
    for _ in range(40):
        m = (lo + hi) / 2
        R, O = plate_frame(m, yq)
        O = lifted(R, O)
        if O[2] < ELASTIC_Z:
            lo = m
        else:
            hi = m
    R, O = plate_frame((lo + hi) / 2, yq)
    return R, lifted(R, O), (lo + hi) / 2


def face_samples(step=1.0):
    from build123d import Axis
    p = X.part()
    top = p.faces().sort_by(Axis.Z)[-1]
    bb = top.bounding_box()
    xs, ys = np.arange(bb.min.X, bb.max.X + 1e-9, step), np.arange(bb.min.Y, bb.max.Y + 1e-9, step)
    from build123d import Vector
    pts = [(x, y) for x in xs for y in ys if top.is_inside(Vector(x, y, X.T))]
    w = top.outer_wire()
    edge = [(v.X, v.Y) for v in [w.position_at(k / 400) for k in range(400)]]
    return np.array(pts), np.array(edge)


# --- taut strings -------------------------------------------------------------------------------------------------
def hull_chain(pts2, i_from, i_to, via):
    """The convex hull's boundary from vertex i_from to i_to, the way that passes vertex `via`."""
    h = ConvexHull(pts2)
    v = list(h.vertices)
    for i in (i_from, i_to, via):
        assert i in v, 'point %d is not on the hull' % i
    a, b = v.index(i_from), v.index(i_to)
    fwd = [v[(a + k) % len(v)] for k in range((b - a) % len(v) + 1)]
    back = [v[(a - k) % len(v)] for k in range((a - b) % len(v) + 1)]
    return fwd if via in fwd else back


def densify(P, step=0.5):
    out = [P[0]]
    for a, b in zip(P[:-1], P[1:]):
        n = max(1, int(np.linalg.norm(b - a) / step))
        out += [a + (b - a) * k / n for k in range(1, n + 1)]
    return np.array(out)


def length(P):
    return float(np.linalg.norm(np.diff(P, axis=0), axis=1).sum())


def ribbon_tris(C, W, Tn, w=RIB_W, t=RIB_T):
    """A closed ribbon: centre line C, width direction W, thickness direction Tn (per station)."""
    corners = np.stack([C - W * w / 2 - Tn * t / 2, C + W * w / 2 - Tn * t / 2,
                        C + W * w / 2 + Tn * t / 2, C - W * w / 2 + Tn * t / 2], 1)   # (n, 4, 3)
    tris = []
    for i in range(len(C) - 1):
        a, b = corners[i], corners[i + 1]
        for k in range(4):
            k2 = (k + 1) % 4
            tris += [(a[k], b[k], b[k2]), (a[k], b[k2], a[k2])]
    for c, flip in ((corners[0], True), (corners[-1], False)):
        q = [(c[0], c[2], c[1]), (c[0], c[3], c[2])]
        tris += [(x, z, y) for x, y, z in q] if not flip else q
    return np.array(tris)


def write_stl(fn, tris, name):
    tris = np.asarray(tris, np.float32)
    with open(fn, 'wb') as f:
        f.write(name.encode()[:80].ljust(80, b' '))
        f.write(struct.pack('<I', len(tris)))
        for tr in tris:
            n = np.cross(tr[1] - tr[0], tr[2] - tr[0])
            n = n / (np.linalg.norm(n) or 1.0)
            f.write(struct.pack('<12fH', *n, *tr[0], *tr[1], *tr[2], 0))


def tess(shape, tol=0.02):
    v, t = shape.tessellate(tol, 0.2)
    V = np.array([[q.X, q.Y, q.Z] for q in v])
    return V[np.array(t)]


# --- the second eye, a simple model (README, "The second eye": every size but the hole pitch and length assumed) ---
EYE_FOOT_T, EYE_RISE, EYE_BAR_T, EYE_POST = 2.0, 8.0, 2.0, 2.0     # assumed: foot thickness, bridge height, ...


def eye2_shape():
    from build123d import Box, Cylinder, Location
    x0, x1 = X.EYE_LEN / 2 - X.EYE_W, X.EYE_LEN / 2        # feet 10 long, holes at their middles
    y = X.EYE_Y
    s = None
    for sg in (1, -1):
        foot = Box(x1 - x0, X.EYE_W, EYE_FOOT_T).moved(Location((sg * (x0 + x1) / 2, y, -EYE_FOOT_T / 2)))
        post = Box(EYE_POST, X.EYE_W, EYE_RISE).moved(Location((sg * (x0 - EYE_POST / 2), y, -EYE_RISE / 2)))
        part = foot + post - Cylinder(X.HOLE_D / 2, 10).moved(Location((sg * X.EYE_PITCH / 2, y, 0)))
        s = part if s is None else s + part
    s = s + Box(2 * x0, X.EYE_W, EYE_BAR_T).moved(Location((0, y, -EYE_RISE + EYE_BAR_T / 2)))
    return s


def tri_dist(p, tri):
    """Distance from points p (n,3) to triangles tri (n,3,3), pairwise (Ericson)."""
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = p - b
    d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = p - c
    d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    den = va + vb + vc
    den = np.where(np.abs(den) < 1e-18, 1e-18, den)
    v_, w_ = vb / den, vc / den
    q = a + ab * v_[:, None] + ac * w_[:, None]
    with np.errstate(divide='ignore', invalid='ignore'):
        m = (d1 <= 0) & (d2 <= 0); q[m] = a[m]
        m = (d3 >= 0) & (d4 <= d3); q[m] = b[m]
        m = (d6 >= 0) & (d5 <= d6); q[m] = c[m]
        m = (vc <= 0) & (d1 >= 0) & (d3 <= 0); t_ = d1 / (d1 - d3); q[m] = (a + ab * t_[:, None])[m]
        m = (vb <= 0) & (d2 >= 0) & (d6 <= 0); t_ = d2 / (d2 - d6); q[m] = (a + ac * t_[:, None])[m]
        m = (va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0); t_ = (d4 - d3) / ((d4 - d3) + (d5 - d6))
        q[m] = (b + (c - b) * t_[:, None])[m]
    return np.linalg.norm(p - q, axis=1)


def nearest_parts(pts, scene, reach=40.0, k=24):
    lo, hi = pts.min(0) - reach, pts.max(0) + reach
    out = []
    for name, T in scene.items():
        c = T.mean(1)
        m = ((c > lo) & (c < hi)).all(1)
        if not m.any():
            continue
        T = T[m].astype(float)
        tree = cKDTree(T.mean(1))
        kk = min(k, len(T))
        _, idx = tree.query(pts, kk)
        idx = np.atleast_2d(idx.reshape(len(pts), -1))
        best = np.full(len(pts), np.inf)
        for j in range(idx.shape[1]):
            best = np.minimum(best, tri_dist(pts, T[idx[:, j]]))
        i = int(np.argmin(best))
        out.append((float(best[i]), name, pts[i]))
    return sorted(out)[:6]


def main():
    os.makedirs(OUT, exist_ok=True)
    rep = dict(frame='master band frame: x across the head (+ the wearer\'s right), y forward, z up, 0 on the band\'s '
                     'centre line (48 above the canthus line); millimetres. The same frame as fusion_master.py and '
                     'hardware/cad/wings/tools/scene.py',
               head=dict(A=HEAD_A, B=HEAD_B, C=HEAD_C, N=HEAD_N, band_z=BAND_Z))
    # --- the band's ends, and a check against the placed band
    E = headband_ends()
    sys.path.insert(0, os.path.join(GIZMO, 'hardware', 'cad', 'wings', 'tools'))
    import scene as S
    band = S.load_stl(os.path.join(GIZMO, 'hardware', 'cad', 'headband', 'stl', 'placed_for_fusion', 'assembly_v4.stl'))
    bv = band.reshape(-1, 3)
    i = np.argmin(bv[:, 1] + 1e-3 * bv[:, 0])        # the band's rearmost point
    rep['band_ends'] = dict(source='headband.py v3_plan (end_s %.2f mm of arc from the forehead centre each way)' % E['end_s'],
                            end_theta_deg=round(E['end']['theta'], 2), slot_theta_deg=round(E['slot']['theta'], 2),
                            slot_centre_R=np.round(E['slot']['mid'], 2).tolist(),
                            end_mid_R=np.round(E['end']['mid'], 2).tolist(),
                            check_rearmost_band_point_in_assembly_v4=np.round(bv[i], 2).tolist(),
                            check_expected_outer_corner=np.round(E['end']['inner'][:2] + E['end']['n'][:2] * BAND_T, 2).tolist())
    # --- the plate's pose: tangent to the head, the elastic's bar level with the band's slots, touching where the
    #     largest gap under the plate is least
    global FZ
    fs, fe = face_samples(1.0)
    fz = np.c_[fs, np.full(len(fs), X.T)]
    FZ = fz
    best = None
    for yq in np.arange(-12.0, 30.01, 1.0):
        R, O, zq = pose_for(yq)
        gp = head_gap(to_band(R, O, fz))
        if best is None or gp.max() < best[0] - 1e-6:
            best = (gp.max(), yq, R, O, zq, gp)
    _, yq, R, O, zq, gp = best
    req, under = need()
    ic = int(np.argmin(gp - req))                       # where it bears: on the webbing, or bare metal on the head
    cpt = fz[ic, :2]
    rep['cross_pose'] = dict(
        rotation_columns='plate x -> band, plate y -> band, plate z -> band (the columns of R)',
        R=np.round(R, 6).tolist(), origin=np.round(O, 3).tolist(),
        matrix_4x4_plate_to_band=np.round(np.r_[np.c_[R, O], [[0, 0, 0, 1]]], 6).tolist(),
        plate_frame='strap_cross_v2.step as written: x across, y up the head, z 0..2.0 with z 2.0 the head side; '
                    'origin = the middle of the elastic slots',
        touches_at_plate_point=np.round(cpt, 1).tolist(), touches_at_band_height=round(zq, 2),
        bears_on='the webbing (%.1f thick, under the plate between a pair of slots), %.1f off the head' % (WEB_T, GAP)
                 if under[ic] else 'the head itself, %.1f off' % GAP,
        webbing_under_the_plate=dict(thickness=WEB_T, plate_regions_x0_x1_y0_y1=[list(r) for r in WEB_UNDER],
                                     note='over, under, over: the middle of each weave lies between the plate and the '
                                          'head. The plate keeps GAP + WEB_T off the head there, GAP elsewhere'),
        leans_forward_from_vertical_deg=round(math.degrees(math.atan2(R[1, 1], R[2, 1])), 2),
        why='its head side at least 0.5 off the head, and 0.5 + %.1f where a strap\'s middle runs under it; its bar (the '
            'elastic) level with the band\'s elastic slots at z %.2f; of those poses, the one whose largest gap under '
            'the plate is least' % (WEB_T, ELASTIC_Z))
    # gaps under the plate and how far it rocks
    def gap_at(px, py):
        return float(head_gap(to_band(R, O, [[px, py, X.T]]))[0])
    pts = {'bar end, left': (-21.0, 0.0), 'bar end, right': (21.0, 0.0), 'lobe corner, low left': (-26.0, -23.0),
           'lobe corner, low right': (26.0, -23.0), 'bottom edge, middle': (0.0, -24.5), 'upright top corner': (15.0, 39.0),
           'upright top, middle': (0.0, 40.0), 'eye hole': (X.EYE_PITCH / 2, X.EYE_Y)}
    rock = {}
    for k, (px, py) in pts.items():
        d = math.hypot(px - cpt[0], py - cpt[1])
        gk = gap_at(px, py) - GAP
        rock[k] = dict(gap_mm=round(gk + GAP, 2), off_the_contact_mm=round(d, 1),
                       rocks_before_it_touches_deg=round(math.degrees(math.atan2(gk, d)), 1) if d > 1 else None)
    rep['plate_on_head'] = dict(head_side_gap_min=round(float(gp.min()), 2), head_side_gap_max=round(float(gp.max()), 2),
                                note='gaps of the head side to the head model (bare head, no webbing). It bears at plate point (%.1f, %.1f); '
                                     'the tilt is how far it turns about that point before this spot comes 0.5 off the '
                                     'head' % (cpt[0], cpt[1]),
                                points=rock)
    # --- the second eye's loop: where the cables pass
    # --- the overhead strap: a taut string in the centre plane x 0, from just above the plate's top edge over the
    #     crown to the first fishing eye's loop
    land_y = EYE_C[1] + EYE1_LAND_Z
    eye1 = np.array([0.0, land_y - RIB_T / 2, EYE_C[2] + EYE1_X])      # the strap on the land, under the eye's bridge
    U = to_band(R, O, [[0.0, 40.5, X.T + RIB_T / 2]])[0]
    prof = []
    for zb in np.arange(-30.0, HEAD_C - BAND_Z - 0.01, 0.25):
        for sg in (1, -1):
            p = np.array([0.0, sg * HEAD_B * float(g(zb)), zb])
            prof.append(p + normal(p) * (GAP + RIB_T / 2))
    prof = np.array(prof)
    pts2 = np.vstack([U[1:], eye1[1:], prof[:, 1:]])
    top = 2 + int(np.argmax(prof[:, 2]))
    ch = hull_chain(pts2, 0, 1, top)
    C2 = densify(pts2[ch], 0.5)
    Co = np.c_[np.zeros(len(C2)), C2]
    tg = np.gradient(Co, axis=0)
    tg /= np.linalg.norm(tg, axis=1)[:, None]
    Wd = np.tile([1.0, 0.0, 0.0], (len(Co), 1))
    Tn = np.cross(tg, Wd)
    Tn *= np.sign((Tn * (Co - np.array([0, 0, 0]))).sum(1))[:, None]            # outward
    over_tris = ribbon_tris(Co, Wd, Tn)
    over_C = Co
    write_stl(os.path.join(OUT, 'strap_overhead_ref.stl'), over_tris, 'strap_overhead_ref band frame mm 20 x 1.5')
    L_over = length(Co)
    slot_to_edge = 40.5 - (X.BAR[1] / 2 + X.ARM[1] / 2 + X.SLOT_PITCH / 2)
    # --- the elastic round the head: a taut string at the band's slot height, from just past each band end round the
    #     back to just past the plate's bar end
    ring = []
    s0 = float(g(ELASTIC_Z))
    for t in np.linspace(0, 2 * math.pi, 3600, endpoint=False):
        p = np.array([HEAD_A * s0 * math.sin(t), HEAD_B * s0 * math.cos(t), ELASTIC_Z])
        ring.append(p + normal(p) * (GAP + RIB_T / 2))
    ring = np.array(ring)
    sides, round_tris, L_round = {}, [], {}
    for sg, nm in ((1, 'right'), (-1, 'left')):
        th = E['end']['theta'] + 0.0
        # just past the band's end: 0.5 of arc further round, the ribbon at the band's mid thickness
        import headband as Hb
        tp = Hb.theta_at_arc(E['end_s'] + 0.5, 0.0, 1.0)
        p, n = np.array(Hb.ellipse_point(tp)), np.array(Hb.ellipse_normal(tp))
        Sx = np.r_[p + n * BAND_T / 2, ELASTIC_Z] * np.array([sg, 1, 1])
        Ex = to_band(R, O, [[-sg * (X.BAR[0] / 2 + 0.5), 0.0, X.T + RIB_T / 2]])[0]
        keep = ring[(ring[:, 1] < max(Sx[1], Ex[1])) & (sg * ring[:, 0] > sg * Ex[0])]     # the arc between them
        P2 = np.vstack([Sx[:2], Ex[:2], keep[:, :2]])
        d = Ex[:2] - Sx[:2]
        side = (keep[:, 0] - Sx[0]) * d[1] - (keep[:, 1] - Sx[1]) * d[0]                  # off the chord S-E
        via = 2 + int(np.argmax(np.abs(side)))
        ch = hull_chain(P2, 0, 1, via)
        C2 = densify(P2[ch], 0.5)
        f = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C2, axis=0), axis=1))]
        f /= f[-1]
        Co = np.c_[C2, Sx[2] + (Ex[2] - Sx[2]) * f]
        tg = np.gradient(Co, axis=0)
        tg /= np.linalg.norm(tg, axis=1)[:, None]
        Tn = np.array([normal(q) for q in Co])                 # the ribbon lies flat on the head: its thickness
        Tn -= tg * (Tn * tg).sum(1)[:, None]                    # along the head's normal, its width across that
        Tn /= np.linalg.norm(Tn, axis=1)[:, None]
        Wd = np.cross(Tn, tg)
        Wd *= np.sign(Wd[:, 2])[:, None]
        round_tris.append(ribbon_tris(Co, Wd, Tn))
        sides[nm] = Co
        arc_slot_to_end = E['end_s'] + 0.5 - (E['end_s'] - 6.0)          # the slot's centre is 6.0 of arc from the end
        inside = X.BAR[0] / 2 + 0.5 - X.SLOT_PITCH / 2
        L_round[nm] = dict(ribbon=round(length(Co), 1), band_slot_to_ribbon=round(arc_slot_to_end, 1),
                           plate_edge_to_cross_slot=round(inside, 1),
                           band_slot_to_cross_slot=round(length(Co) + arc_slot_to_end + inside, 1))
    write_stl(os.path.join(OUT, 'strap_round_ref.stl'), np.concatenate(round_tris),
              'strap_round_ref band frame mm 20 x 1.5, both sides')
    # --- the cross, placed (STEP) and the second eye (STL)
    from build123d import Location, Plane, export_step, import_step
    loc = Location(Plane(origin=tuple(O), x_dir=tuple(R[:, 0]), z_dir=tuple(R[:, 2])))
    cross = import_step(os.path.join(HERE, 'strap_cross_v2.step'))
    cross_p = cross.moved(loc)
    export_step(cross_p, os.path.join(OUT, 'strap_cross_v2_placed.step'))
    eye = eye2_shape()
    eye_p = eye.moved(loc)
    eye_tris = tess(eye_p)
    write_stl(os.path.join(OUT, 'fishing_eye_2_placed.stl'), eye_tris, 'fishing_eye_2_placed band frame mm (simple model)')
    # check the STEP's placement against the transform
    cb = cross_p.bounding_box()
    corners = to_band(R, O, np.array([[x, y, z] for x in (-27.25, 27.25) for y in (-24.5, 40) for z in (0, 2)]))
    rep['cross_pose']['placed_bbox_step'] = [[round(cb.min.X, 2), round(cb.min.Y, 2), round(cb.min.Z, 2)],
                                             [round(cb.max.X, 2), round(cb.max.Y, 2), round(cb.max.Z, 2)]]
    rep['cross_pose']['placed_bbox_from_R'] = [np.round(corners.min(0), 2).tolist(), np.round(corners.max(0), 2).tolist()]
    # where the cables run: through the second eye's loop, along the plate's y (down the neck)
    loop_c = to_band(R, O, [[0.0, X.EYE_Y, -(EYE_RISE - EYE_BAR_T) / 2]])[0]
    rep['fishing_eye_2'] = dict(model='simple: feet %.0f x %.0f x %.1f at the holes, posts, a bridge %.1f thick standing %.1f '
                                      'off the plate: opening %.1f wide x %.1f high (ASSUMED, measure the real eye)'
                                      % (X.EYE_W, X.EYE_W, EYE_FOOT_T, EYE_BAR_T, EYE_RISE,
                                         X.EYE_LEN - 2 * X.EYE_W - 2 * EYE_POST, EYE_RISE - EYE_BAR_T),
                                loop_centre=np.round(loop_c, 2).tolist(),
                                cables_run_along=np.round(R[:, 1], 4).tolist(), hole_centres=np.round(to_band(
                                    R, O, [[h[0], h[1], 0] for h in X.holes()]), 2).tolist())
    # --- lengths
    rep['lengths'] = dict(
        overhead=dict(ribbon_plate_top_to_eye1=round(L_over, 1), cross_upper_slot_to_plate_top=round(slot_to_edge, 1),
                      cross_upper_slot_to_eye1_loop=round(L_over + slot_to_edge, 1),
                      eye1_loop=np.round(eye1, 2).tolist(),
                      note='worn length, centre line; add about 60 for the fold through the eye and the weave tail'),
        round=dict(sides=L_round, total_band_slot_to_band_slot=round(sum(v['band_slot_to_cross_slot'] for v in L_round.values())
                                                                     + X.SLOT_PITCH, 1),
                   note='worn length, centre line, through the cross\'s two slots; the elastic is cut shorter by its '
                        'stretch, plus a loop through each band slot'))
    # --- clearances
    cv = tess(cross_p, 0.05).reshape(-1, 3)
    ev = eye_tris.reshape(-1, 3)
    ov = over_tris.reshape(-1, 3)
    rv = np.concatenate(round_tris).reshape(-1, 3)
    def fine(T, step=1.0):
        """Points over a ribbon's surface, not only its corners."""
        out = [T.reshape(-1, 3)]
        for tr in T:
            e = max(np.linalg.norm(tr[1] - tr[0]), np.linalg.norm(tr[2] - tr[0]))
            n = int(e / step)
            if n > 1:
                u = np.linspace(0, 1, n + 1)
                for a in u:
                    for b in u:
                        if a + b <= 1:
                            out.append((tr[0] + (tr[1] - tr[0]) * a + (tr[2] - tr[0]) * b)[None])
        return np.concatenate(out)
    ovf, rvf = fine(over_tris), fine(np.concatenate(round_tris))
    rep['clearance_to_head'] = dict(cross_min=round(float(head_gap(cv).min()), 2),
                                    fishing_eye_2_min=round(float(head_gap(ev).min()), 2),
                                    overhead_ribbon_min=round(float(head_gap(ovf).min()), 2),
                                    round_ribbon_min=round(float(head_gap(rvf).min()), 2))
    import tempfile
    cache = os.path.join(tempfile.gettempdir(), 'gizmo_strap_cross_scene_cache.npz')     # about 6 MB, rebuilt in ~75 s
    if '--rescene' in sys.argv or not os.path.exists(cache):
        sc = S.build_current()
        np.savez_compressed(cache, **{k: v.astype(np.float32) for k, v in sc.items()})
    sc = dict(np.load(cache))
    near = {}
    for nm, pts_ in (('cross', cv), ('fishing_eye_2', ev), ('overhead_ribbon', ovf), ('round_ribbon', rvf)):
        near[nm] = [dict(part=p, gap_mm=round(d, 2), at=np.round(q, 1).tolist()) for d, p, q in nearest_parts(pts_, sc)] \
            or 'no crown part within 40 mm'
    rep['clearance_to_crown_parts'] = near
    rep['files'] = {
        'strap_cross_v2_placed.step': 'the strap cross v2 solid (2.0 6061), placed on the back of the head',
        'fishing_eye_2_placed.stl': 'a simple model of the second fishing eye on the cross\'s outside face (sizes assumed)',
        'strap_overhead_ref.stl': 'reference ribbon 20 x 1.5: the overhead strap, from just above the cross over the '
                                  'crown to the first fishing eye on the eye cup',
        'strap_round_ref.stl': 'reference ribbon 20 x 1.5: the elastic round the head, both sides, from just past each '
                               'band end to just past the cross\'s bar ends',
        'frame': 'all four in the master band frame, millimetres: insert at identity'}
    json.dump(rep, open(os.path.join(OUT, 'placed.json'), 'w'), indent=1, default=float)
    np.savez_compressed(os.path.join(OUT, 'paths.npz'), overhead=over_C, right=sides['right'], left=sides['left'])
    print(json.dumps({k: rep[k] for k in ('band_ends', 'cross_pose', 'plate_on_head', 'lengths', 'clearance_to_head',
                                          'clearance_to_crown_parts', 'fishing_eye_2')}, indent=1, default=float))


if __name__ == '__main__':
    main()
