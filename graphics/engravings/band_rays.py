"""Ray frieze for the headband's wooden band covers, as depth maps only
(nothing here talks to CAD). Run:

    ~/.local/share/crown-cad/bin/python -I graphics/engravings/band_rays.py [--out DIR]

Writes band_rays_<cover>.png, _mask.png and .json for the keystone and plate1,
plate2 and plate1_short, R and L, and band_rays_preview.png, next to this file
unless --out names a folder. README.md, "Band covers: rays", has the design and
why; each .json has the numbers and the checks.

The faces are read from the cover STLs in ../headband/stl/, not rebuilt: the
flat outer face is every triangle whose corners all lie on the swept face
(BAND_T + WOOD_T out from the skin line), unrolled along the band arc.
"""
import importlib.util
import json
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)              # python -I leaves this folder off the path
import contours as C                  # noqa: E402  (marching squares, simplify)
import depthmaps as DM                # noqa: E402  (cutter numbers, shading, font)

_sp = importlib.util.spec_from_file_location("headband", os.path.join(HERE, "..", "..", "hardware", "cad", "headband", "headband.py"))
HB = importlib.util.module_from_spec(_sp)
_sp.loader.exec_module(HB)
STL_DIR = os.path.join(HERE, "..", "..", "hardware", "cad", "headband", "stl")

# ------------------------------------------------------------------ frame of the maps
PX = DM.PX                    # 0.05 mm a pixel, as every map here
FINE = PX / 2                 # the fields the layout is drawn on
BLACK = DM.MAX_DEPTH_WOOD     # 1.0 mm is black, as the plate maps
W_FACE = HB.BAND_T + HB.WOOD_T
FACE_TOL = 0.003              # a corner this close to W_FACE is on the face
MARGIN = 0.6                  # image past the cover's silhouette

# ------------------------------------------------------------------ the rules
ROLL_CLEAR = 0.8              # cut to where a roll starts
CSK_CLEAR = 1.5               # cut to a countersink's rim: 1.5 on every cover (1.0 would do on keystone and plate2)
KERF_CLEAR = 1.0              # cut above the kerf's top edge
LAND_MIN = 0.30               # wood between cuts at the surface
MAX_D, MAX_D_FRAME = 0.60, 0.80
SLACK = 0.05

TAN = math.tan(DM.V_HALF)
TIP = DM.V_TIP


def hw(d):
    """Half the T2 groove's width at the surface at depth d."""
    return DM.T2.width_at(d) / 2.0


# ------------------------------------------------------------------ the design
FRAME_D = (0.70, 0.35)        # outer rule, inner rule
FRAME_LAND = 0.45             # wood between the two rules
FRAME_ROUND = 2.0             # least radius of the outer rule's corners
INNER_ROUND = 1.2             # ... of the inner rule's; a neck under twice this splits it into panels
PANEL_MIN = 6.0               # mm2: smaller panels are left out
GAP = 0.50                    # inner rule to any ray or star
RAY_STEP = 7.5                # degrees between rays at a sun
RAY_ELEV_MIN = 10.0           # no ray starts lower than this over the horizon
RAY_D = (0.12, 0.50, 0.03)    # straight ray: depth at the root, the peak, the tip
RAY_PEAK = 0.6                # ... the peak, as a fraction of the ray's length
WAVE_D = 0.30                 # wavy ray depth
WAVE_AMP, WAVE_LEN, WAVE_GROW = 0.22, 2.4, 2.0   # its amplitude, wavelength, and the run it grows over
WAVE_LATE = 0.6               # a wavy ray starts this much further out than its straight neighbours
WAVE_FRAC = 0.62              # and runs this fraction of the shorter one
RAY_MIN = 1.6                 # shorter rays are left out
ENV_R = {"keystone": 12.5}    # rays end inside this circle round the sun...
ENV_R_SIDE = 12.5
ENV_BACK = 2.5                # ... whose centre sits this far toward the back on a side cover
SWEEP = 0.0005                # rad per mm of ray, per degree of the bolt's theta: rays bend toward the back
BEND_FROM = 6.5               # ... from this far out from the sun's centre
STAR_D = 0.50                 # four-point star: depth at its centre, 0.02 at the points
STAR_R = (0.8, 1.45)          # arm length range
STAR_ASPECT = 0.8             # cross arm against the upright one
STAR_LAND = 0.50              # wood round a star
STAR_SPACING = 2.6            # least distance between two stars' centres
STAR_SEED = 20261201

# ------------------------------------------------------------------ the machine (~/.claude/skills/opencamlib-cam/carvera-z1/docs/feeds-and-speeds.md, T2 hardwood)
FEED = 1000.0                 # mm/min, T2 "Hardwood - engrave / V-carve"
RAPID = 1200.0                # mm/min, the Z1's travel ceiling
PLUNGE = 300.0                # mm/min, down into each groove
LIFT = 3.0                    # mm up and down again between grooves, on average over a curved face

DESIGN_NOTES = (
    "Each countersunk bolt is a sun on the horizon: the double rule, inset from the face, arches round it, and "
    "its rays fan out over the face, straight ones (ramped deeper outward, pointed at the tip) between shorter "
    "wavy ones. The keystone's sun stands upright and its fan is symmetric. On the side covers every ray bends "
    "toward the back, more the further the bolt is round the head (SWEEP x theta), and the fan reaches further "
    "back than forward, so the band reads as rays streaming away from the eye. Four-point stars, crossed V "
    "strokes deepest at the centre, fill the empty ground. Where a neck is too narrow for both rules (the anchor "
    "end of plate1_short) the inner rule splits into panels inside the one outer rule.")

COVERS = [                    # name, STL stem, symmetric
    ("keystone", "wood_keystone", True),
    ("plate1", "wood_plate1", False),
    ("plate2", "wood_plate2", False),
    ("plate1_short", "wood_plate1_short", False),
]


# ================================================================== the band
def _offset_xy(t, w):
    r = np.radians(t)
    nx, ny = HB.HEAD_B * np.sin(r), HB.HEAD_A * np.cos(r)
    n = np.hypot(nx, ny)
    return HB.HEAD_A * np.sin(r) + w * nx / n, HB.HEAD_B * np.cos(r) + w * ny / n


_TT = np.linspace(-150.0, 150.0, 300001)
_ox, _oy = _offset_xy(_TT, W_FACE)
_SS = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(_ox), np.diff(_oy)))])
_SS -= np.interp(0.0, _TT, _SS)


def s_of(t):
    """Arc length along the outer face from the forehead centre, + toward +theta."""
    return np.interp(t, _TT, _SS)


def theta_of(s):
    return np.interp(s, _SS, _TT)


def foot(x, y):
    """theta of the skin-line point whose normal passes through (x, y), and
    how far out along that normal (x, y) is."""
    A, B = HB.HEAD_A, HB.HEAD_B
    tg = np.degrees(np.arctan2(x / A, y / B))
    lo, hi = tg - 20.0, tg + 20.0

    def g(t):
        r = np.radians(t)
        return (x - A * np.sin(r)) * A * np.cos(r) - (y - B * np.cos(r)) * B * np.sin(r)
    glo = g(lo)
    for _ in range(56):
        m = (lo + hi) / 2.0
        gm = g(m)
        same = np.sign(gm) == np.sign(glo)
        lo, glo, hi = np.where(same, m, lo), np.where(same, gm, glo), np.where(same, hi, m)
    t = (lo + hi) / 2.0
    r = np.radians(t)
    nx, ny = B * np.sin(r), A * np.cos(r)
    n = np.hypot(nx, ny)
    return t, ((x - A * np.sin(r)) * nx + (y - B * np.cos(r)) * ny) / n


def read_stl(path):
    raw = open(path, "rb").read()
    n = int.from_bytes(raw[80:84], "little")
    a = np.frombuffer(raw, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), count=n, offset=84)
    return a["v"].astype(np.float64)


# ================================================================== the face
def _raster(polys, nx, ny, k=2):
    """Union of polygons given in fine pixel units, as a bool image."""
    img = Image.new("L", (nx * k, ny * k), 0)
    dr = ImageDraw.Draw(img)
    for p in polys:
        dr.polygon([(x * k, y * k) for (x, y) in p], fill=255)
    return np.asarray(img.resize((nx, ny), Image.BOX)) > 127


def edt(m):
    return ndi.distance_transform_edt(m) * FINE


def load_face(stem, symmetric, frame=None):
    """The flat outer face of one cover, unrolled: x = X0 - s, y = band z.
    frame=(X0, y_top, nx, ny) puts it on a given grid (fine pixels)."""
    V = read_stl(os.path.join(STL_DIR, stem + ".stl"))
    P = V.reshape(-1, 3)
    t, w = foot(P[:, 0], P[:, 1])
    t, w = t.reshape(-1, 3), w.reshape(-1, 3)
    s = s_of(t)
    nrm = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
    r = np.radians(t.mean(1))
    Nx, Ny = HB.HEAD_B * np.sin(r), HB.HEAD_A * np.cos(r)
    Nn = np.hypot(Nx, Ny)
    Nx, Ny = Nx / Nn, Ny / Nn
    Tx, Ty = Ny, -Nx                      # along +theta
    dot = nrm[:, 0] * Nx + nrm[:, 1] * Ny
    on = (np.abs(w - W_FACE) < FACE_TOL).all(1) & (dot > 0.99)
    outer = (dot > 0.02) & (w.max(1) > HB.BAND_T + 0.5)
    if frame is None:
        s_lo, s_hi = s[outer].min(), s[outer].max()
        if symmetric:
            X0 = math.ceil((max(s_hi, -s_lo) + MARGIN) / PX) * PX
            width = 2 * X0
        else:
            X0 = math.ceil((s_hi + MARGIN) / PX) * PX
            width = math.ceil((X0 - s_lo + MARGIN) / PX) * PX
        zs = V[outer][:, :, 2]
        y_top = math.ceil((zs.max() + MARGIN) / PX) * PX
        y_bot = math.floor((zs.min() - MARGIN) / PX) * PX
        nx, ny = 2 * int(round(width / PX)), 2 * int(round((y_top - y_bot) / PX))
    else:
        X0, y_top, nx, ny = frame
    X = X0 - s
    tri = [[((X[i, j]) / FINE, (y_top - V[i, j, 2]) / FINE) for j in range(3)] for i in np.where(on)[0]]
    F = _raster(tri, nx, ny)
    lab, n = ndi.label(F)
    main = lab == (1 + int(np.argmax(ndi.sum(F, lab, range(1, n + 1)))))
    filled = ndi.binary_fill_holes(main)
    holes = filled & ~main
    xs = (np.arange(nx) + 0.5) * FINE
    ys = y_top - (np.arange(ny) + 0.5) * FINE
    XX, YY = np.meshgrid(xs, ys)
    hl, hn = ndi.label(holes)
    csk = []
    for h in range(1, hn + 1):
        m = hl == h
        if m.sum() * FINE * FINE < 2.0:
            holes &= ~m
            continue
        cx, cy = XX[m].mean(), YY[m].mean()
        e = m & ~ndi.binary_erosion(m)
        csk.append(dict(x=float(cx), y=float(cy), rim_r=float(np.hypot(XX[e] - cx, YY[e] - cy).max() + FINE / 2),
                        s=float(X0 - cx), theta=float(theta_of(X0 - cx))))
    csk.sort(key=lambda c: c["x"])
    # the kerf's top edge: highest uncovered point under the face's middle, below z -4
    cols = np.where(filled.any(0))[0]
    mid = cols[len(cols) // 5: 4 * len(cols) // 5]
    gap = (~F[:, mid]) & (YY[:, mid] < -4.0) & (YY[:, mid] > -8.0) & filled.any(0)[mid][None, :]
    kerf_top = float(YY[:, mid][gap].max() + FINE / 2) if gap.any() else None
    # the cover's outward surfaces, for the preview
    lt = np.stack([-(nrm[:, 0] * Tx + nrm[:, 1] * Ty), nrm[:, 2], dot], 1)    # x, y, out of the page
    sil = dict(poly=np.stack([X / FINE, (y_top - V[:, :, 2]) / FINE], 2)[outer], n=lt[outer], w=w[outer].mean(1))
    return dict(stem=stem, X0=X0, y_top=y_top, nx=nx, ny=ny, XX=XX, YY=YY, F=F, main=main, filled=filled,
                holes=holes, csk=csk, kerf_top=kerf_top, sil=sil, n_face_tris=int(on.sum()),
                w_spread=(float((w[on] - W_FACE).min()), float((w[on] - W_FACE).max())),
                s_range=(float(s[on].min()), float(s[on].max())))


def canvas_of(face, symmetric):
    kt = face["kerf_top"] if face["kerf_top"] is not None else HB._cover_tb()[1] + HB.WOOD_KERF_LIP + HB.WOOD_KERF_W
    d_face = edt(face["filled"])
    d_csk = edt(~face["holes"])
    cv = (d_face >= ROLL_CLEAR + FINE / 2) & (d_csk >= CSK_CLEAR + FINE / 2) & (face["YY"] >= kt + KERF_CLEAR)
    if symmetric:
        cv &= cv[:, ::-1]
    lab, n = ndi.label(cv)
    cv = lab == (1 + int(np.argmax(ndi.sum(cv, lab, range(1, n + 1)))))
    return cv, d_face, d_csk, kt


# ================================================================== layout
def sample(field, face, x, y):
    i = np.asarray(x) / FINE - 0.5
    j = (face["y_top"] - np.asarray(y)) / FINE - 0.5
    return ndi.map_coordinates(field, [np.atleast_1d(j), np.atleast_1d(i)], order=1, mode="nearest")


def smooth(m, r):
    """m opened by r (convex corners rounded to r, necks under 2r cut), then
    closed by r/2 inside m (the cusps an opening leaves at a neck filled)."""
    o = edt(~(edt(m) > r)) <= r
    return (edt(edt(~o) <= r / 2) > r / 2) & m


def signed(m):
    return np.where(m, edt(m) - FINE / 2, -(edt(~m) - FINE / 2))


def loops_at(face, sd, level):
    """The closed curves sd == level (sd > level inside), largest first, each
    resampled every 0.1 mm and lightly smoothed."""
    g = C.Grid(FINE / 2, FINE / 2 + (face["nx"] - 1) * FINE, face["y_top"] - (face["ny"] - 0.5) * FINE,
               face["y_top"] - FINE / 2, FINE)
    F = -sd[::-1]
    out = []
    for lp in sorted(C.contour(F, g, -level), key=lambda l: -abs(C.area(l))):
        if abs(C.area(lp)) < 0.5:
            continue
        if C.area(lp) < 0:
            lp = lp[::-1]
        lp = C.simplify(lp, 0.003)
        seg = np.hypot(*(np.roll(lp, -1, 0) - lp).T)
        cum = np.concatenate([[0], np.cumsum(seg)])
        n = int(cum[-1] / 0.1)
        u = np.linspace(0, cum[-1], n, endpoint=False)
        P = np.stack([np.interp(u, cum, np.append(lp[:, 0], lp[0, 0])),
                      np.interp(u, cum, np.append(lp[:, 1], lp[0, 1]))], 1)
        k = np.array([1, 2, 3, 2, 1], float) / 9.0
        out.append(sum(np.roll(P, i - 2, 0) * k[i] for i in range(5)))
    return out


def mirror_half(P, xa):
    """A closed loop made exactly symmetric about x = xa: its run on the right
    of the axis, and that run mirrored. The loop must cross the axis twice."""
    pts, on = [], []
    n = len(P)
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        pts.append(a)
        on.append(False)
        if (a[0] - xa) * (b[0] - xa) < 0:
            t = (xa - a[0]) / (b[0] - a[0])
            pts.append(np.array([xa, a[1] + t * (b[1] - a[1])]))
            on.append(True)
    pts = np.array(pts)
    idx = np.where(on)[0]
    assert len(idx) == 2, "a symmetric rule should cross its axis twice, not %d times" % len(idx)
    i0, i1 = idx
    arc1, arc2 = pts[i0:i1 + 1], np.vstack([pts[i1:], pts[:i0 + 1]])
    half = arc1 if arc1[:, 0].mean() > xa else arc2
    mir = np.stack([2 * xa - half[::-1, 0], half[::-1, 1]], 1)
    full = np.vstack([half, mir[1:-1]])
    return full if C.area(full) > 0 else full[::-1]


def ray_depths(L, wavy):
    u = np.array([0.0, 0.6, L - 0.8, L]) if wavy else np.array([0.0, RAY_PEAK * L, L])
    d = np.array([0.10, WAVE_D, WAVE_D, 0.03]) if wavy else np.array(RAY_D)
    if wavy and L < 1.6:
        u, d = np.array([0.0, L / 2, L]), np.array([0.10, WAVE_D, 0.03])
    return u, d


def design(name, face, cv, symmetric):
    """Strokes for one cover in its R view: list of dict(P, d, kind, group)."""
    Dc = edt(cv)
    d_o = hw(FRAME_D[0]) + SLACK + FINE / 2
    E = Dc >= d_o
    Ro = smooth(E, FRAME_ROUND)
    sd = signed(Ro)
    d_io = hw(FRAME_D[0]) + FRAME_LAND + hw(FRAME_D[1])
    # the inner rule: d_io in from the outer one, opened so that a neck too narrow
    # to hold it splits it into panels inside the one outer rule
    I0 = sd >= d_io
    Ri = smooth(I0, INNER_ROUND)
    sdi = signed(Ri)
    plab, _n = ndi.label(Ri)

    def panel(x, y):
        i = min(max(int(x / FINE), 0), face["nx"] - 1)
        j = min(max(int((face["y_top"] - y) / FINE), 0), face["ny"] - 1)
        return int(plab[j, i])
    thr = hw(FRAME_D[1]) + GAP                                 # on sdi, + the ray's own half width
    strokes = []
    xa = face["nx"] * FINE / 2
    outer = loops_at(face, sd, 0.0)[:1]
    inner = [l for l in loops_at(face, sdi, 0.0) if abs(C.area(l)) >= PANEL_MIN]
    if symmetric:
        outer = [mirror_half(outer[0], xa)]
        inner_s = []
        for l in inner:
            if l[:, 0].min() < xa < l[:, 0].max():
                inner_s.append(mirror_half(l, xa))
            elif l[:, 0].mean() > xa:
                inner_s += [l, np.stack([2 * xa - l[::-1, 0], l[::-1, 1]], 1)]
        inner = inner_s
    for loops, D, k in ((outer, FRAME_D[0], "frame_outer"), (inner, FRAME_D[1], "frame_inner")):
        for n, P in enumerate(loops):
            strokes.append(dict(P=np.vstack([P, P[:1]]), d=np.full(len(P) + 1, D), kind=k, group="%s%d" % (k, n), closed=True))
    sd = sdi

    suns = face["csk"]
    xm = [(a["x"] + b["x"]) / 2 for a, b in zip(suns[:-1], suns[1:])]
    rays = []
    for i, sun in enumerate(suns):
        c = (face["nx"] * FINE / 2 if symmetric else sun["x"], sun["y"])
        lo = xm[i - 1] if i > 0 else -1e9
        hi = xm[i] if i < len(xm) else 1e9
        kappa = 0.0 if symmetric else SWEEP * sun["theta"]
        home = next(panel(c[0], c[1] + r) for r in np.arange(0, 20, 0.05) if panel(c[0], c[1] + r))   # the panel over the sun
        env_r = ENV_R.get(name, ENV_R_SIDE)
        env_c = (c[0] + (0.0 if symmetric else -ENV_BACK), c[1])
        n_half = int(90.0 / RAY_STEP)
        if symmetric:                  # the right half and the upright; mirrored below
            ks = [k for k in range(n_half + 1) if 90.0 - k * RAY_STEP >= RAY_ELEV_MIN]
            phis = [90.0 - k * RAY_STEP for k in ks]
        else:
            ks = [k for k in range(int(180 / RAY_STEP)) if RAY_ELEV_MIN <= RAY_STEP / 2 + k * RAY_STEP <= 180 - RAY_ELEV_MIN]
            phis = [RAY_STEP / 2 + k * RAY_STEP for k in ks]
        kinds = [k % 2 == 1 for k in ks]
        avail = []
        for phi0, wavy in zip(phis, kinds):
            ph = math.radians(phi0)
            r = np.arange(0.0, 40.0, 0.05)
            pp = np.stack([c[0] + r * np.cos(ph + kappa * np.maximum(r - BEND_FROM, 0)),
                           c[1] + r * np.sin(ph + kappa * np.maximum(r - BEND_FROM, 0))], 1)
            need = thr + (hw(WAVE_D) + WAVE_AMP if wavy else hw(RAY_D[1]))
            ok = sample(sd, face, pp[:, 0], pp[:, 1]) >= need
            ok &= (pp[:, 0] - lo >= GAP / 2 + need - thr) & (hi - pp[:, 0] >= GAP / 2 + need - thr)
            ok &= np.hypot(pp[:, 0] - env_c[0], pp[:, 1] - env_c[1]) <= env_r
            idx = np.where(ok)[0]
            if len(idx) == 0:
                avail.append(None)
                continue
            a = idx[0]
            b = a
            while b + 1 < len(ok) and ok[b + 1]:
                b += 1
            avail.append((r[a], r[b]))
        r_ring = min(v[0] for v in avail if v is not None)
        for k, (phi0, wavy, v) in enumerate(zip(phis, kinds, avail)):
            if v is None or v[0] > r_ring + 1.5:
                continue
            ph = math.radians(phi0) + kappa * max(v[0] - BEND_FROM, 0)
            if panel(c[0] + (v[0] + 0.3) * math.cos(ph), c[1] + (v[0] + 0.3) * math.sin(ph)) != home:
                continue                   # rays stay in the panel over their sun
            r0, r1 = v
            if wavy:
                nb = [avail[j][1] - avail[j][0] for j in (k - 1, k + 1)
                      if 0 <= j < len(avail) and avail[j] is not None]
                r0 = max(r0, r_ring + WAVE_LATE)
                L = min(r1 - r0, WAVE_FRAC * min(nb)) if nb else r1 - r0
            else:
                L = r1 - r0
            if L < RAY_MIN:
                continue
            P, d = make_ray(c, math.radians(phi0), kappa, r0, L, wavy)
            rays.append(dict(P=P, d=d, kind="wavy" if wavy else "ray", group="ray%d_%d" % (i, k), closed=False,
                             sun=i, phi0=phi0))
    if symmetric:
        xa = face["nx"] * FINE / 2
        mir = []
        for rr in rays:
            if abs(rr["phi0"] - 90.0) > 1e-9:
                mir.append(dict(rr, P=np.stack([2 * xa - rr["P"][:, 0], rr["P"][:, 1]], 1)[::-1].copy(),
                                d=rr["d"][::-1].copy(), group=rr["group"] + "m", phi0=180 - rr["phi0"]))
        rays += mir
    strokes += rays
    stars = place_stars(face, sd, thr, strokes, symmetric)
    strokes += stars
    lay = dict(outer_rule_in_from_canvas_edge=round(d_o - FINE / 2, 3), rule_spacing=round(d_io, 3),
               ray_and_star_edge_to_inner_rule_centre=round(thr, 3), inner_panels=len(inner),
               sweep_rad_per_mm=[round(0.0 if symmetric else SWEEP * s_["theta"], 4) for s_ in suns],
               ray_envelope=dict(r=ENV_R.get(name, ENV_R_SIDE), shifted_back=0.0 if symmetric else ENV_BACK),
               cells_split_at_x=[round(v, 3) for v in xm])
    return strokes, sd, lay


def make_ray(c, phi0, kappa, r0, L, wavy, step=0.05):
    """One ray from r0 to r0 + L round sun c: direction phi0, bending by kappa
    rad a mm from r BEND_FROM out (as the march that found it), wavy or straight."""
    r = np.arange(r0, r0 + L + 1e-9, step)
    if r[-1] < r0 + L - 1e-6:
        r = np.append(r, r0 + L)
    phi = phi0 + kappa * np.maximum(r - BEND_FROM, 0)
    P = np.stack([c[0] + r * np.cos(phi), c[1] + r * np.sin(phi)], 1)
    u = r - r0
    if wavy:
        tng = np.gradient(P, axis=0)
        tng /= np.linalg.norm(tng, axis=1)[:, None]
        nrm = np.stack([-tng[:, 1], tng[:, 0]], 1)
        a = WAVE_AMP * np.clip(u / WAVE_GROW, 0, 1) * np.clip((L - u) / 0.6, 0, 1)
        P = P + nrm * (a * np.sin(2 * math.pi * u / WAVE_LEN))[:, None]
    uu, dd = ray_depths(L, wavy)
    return P, np.interp(u, uu, dd)


def star(cx, cy, R):
    out = []
    for (dx, dy), Rk in (((0, 1), R), ((1, 0), R * STAR_ASPECT)):
        P = np.array([[cx - dx * Rk, cy - dy * Rk], [cx, cy], [cx + dx * Rk, cy + dy * Rk]])
        out.append((P, np.array([0.02, STAR_D, 0.02])))
    return out


def footprint_dist(face, strokes):
    """Distance (mm) from every fine pixel to the nearest groove's edge at the surface."""
    m = render(face, strokes, FINE) > 0
    return edt(~m)


def place_stars(face, sd, thr, strokes, symmetric):
    """Four-point stars wherever the ground is empty: seeded, largest that fits,
    no two closer than STAR_SPACING. On the keystone, the right half mirrored."""
    dist = footprint_dist(face, strokes)
    rng = np.random.default_rng(STAR_SEED + len(face["stem"]))
    xa = face["nx"] * FINE / 2
    ok = sd >= thr + hw(0.02)
    if symmetric:
        ok &= face["XX"] > xa + 0.8
    # candidates: a jittered grid, shuffled
    xs = np.arange(1.0, face["nx"] * FINE, 0.7)
    ys = np.arange(face["y_top"] - 1.0, face["y_top"] - face["ny"] * FINE, -0.7)
    cand = np.array([(x + rng.uniform(-0.3, 0.3), y + rng.uniform(-0.3, 0.3)) for x in xs for y in ys])
    rng.shuffle(cand)
    okf = ok.astype(float)
    placed = []
    sizes = rng.choice([STAR_R[1], 1.15, 0.95], size=len(cand), p=[0.35, 0.35, 0.3])
    for (x, y), want in zip(cand, sizes):
        if not sample(okf, face, x, y)[0] > 0.999:
            continue
        room = sample(dist, face, x, y)[0] - STAR_LAND - hw(0.02)
        # the arms must stay inside the inner rule's ray zone
        for (px, py) in ((x, y + want), (x, y - want), (x + want * STAR_ASPECT, y), (x - want * STAR_ASPECT, y)):
            room = min(room, want if sample(sd, face, px, py)[0] >= thr + hw(0.02) else 0.0)
        for (qx, qy, qr) in placed:
            dd = math.hypot(x - qx, y - qy)
            if dd < STAR_SPACING:
                room = -1
                break
            room = min(room, dd - qr - 2 * hw(0.3) - STAR_LAND)
        if symmetric:                  # clear of its own mirror image
            room = min(room, (x - xa - hw(0.02) - STAR_LAND / 2) / STAR_ASPECT)
        R = min(want, room)
        if R < STAR_R[0]:
            continue
        # arms: the upright one is R; re-check its tips against the ray zone
        if min(sample(sd, face, [x, x, x + R * STAR_ASPECT, x - R * STAR_ASPECT], [y + R, y - R, y, y])) < thr + hw(0.02):
            continue
        placed.append((x, y, R))
    out = []
    for n, (x, y, R) in enumerate(placed):
        for k, (P, d) in enumerate(star(x, y, R)):
            out.append(dict(P=P, d=d, kind="star", group="star%d" % n, closed=False, R=R))
        if symmetric:
            for k, (P, d) in enumerate(star(2 * xa - x, y, R)):
                out.append(dict(P=P, d=d, kind="star", group="star%dm" % n, closed=False, R=R))
    return out


# ================================================================== rendering
def render(face, strokes, h):
    """Depth below the surface (mm) at pixel centres of an h grid: each stroke
    is the T2's tip run along it at its depth, linear between points."""
    nx, ny = int(round(face["nx"] * FINE / h)), int(round(face["ny"] * FINE / h))
    D = np.zeros((ny, nx))
    xs = (np.arange(nx) + 0.5) * h
    ys = face["y_top"] - (np.arange(ny) + 0.5) * h
    for st in strokes:
        P, d = st["P"], st["d"]
        for k in range(len(P) - 1):
            a, b, da, db = P[k], P[k + 1], d[k], d[k + 1]
            reach = hw(max(da, db)) + h
            i0 = max(int((min(a[0], b[0]) - reach) / h), 0)
            i1 = min(int((max(a[0], b[0]) + reach) / h) + 2, nx)
            j0 = max(int((face["y_top"] - max(a[1], b[1]) - reach) / h), 0)
            j1 = min(int((face["y_top"] - min(a[1], b[1]) + reach) / h) + 2, ny)
            if i0 >= i1 or j0 >= j1:
                continue
            X, Y = np.meshgrid(xs[i0:i1], ys[j0:j1])
            ab = b - a
            ll = ab @ ab
            t = np.clip(((X - a[0]) * ab[0] + (Y - a[1]) * ab[1]) / ll, 0, 1) if ll > 1e-18 else np.zeros_like(X)
            dist = np.hypot(X - a[0] - t * ab[0], Y - a[1] - t * ab[1])
            z = da + t * (db - da) - np.maximum(dist - TIP / 2, 0) / TAN
            np.maximum(D[j0:j1, i0:i1], z, out=D[j0:j1, i0:i1])
    D[D < 1e-4] = 0.0
    return D


# ================================================================== checks
def dense(strokes, step=0.05):
    pts, dep, sid, grp, arc = [], [], [], [], []
    gid = {}
    for n, st in enumerate(strokes):
        P, d = st["P"], st["d"]
        seg = np.hypot(*np.diff(P, axis=0).T)
        cum = np.concatenate([[0], np.cumsum(seg)])
        u = np.linspace(0, cum[-1], max(2, int(math.ceil(cum[-1] / step)) + 1))
        pts.append(np.stack([np.interp(u, cum, P[:, 0]), np.interp(u, cum, P[:, 1])], 1))
        dep.append(np.interp(u, cum, d))
        sid.append(np.full(len(u), n))
        grp.append(np.full(len(u), gid.setdefault(st["group"], len(gid))))
        arc.append(u)
    return np.vstack(pts), np.concatenate(dep), np.concatenate(sid), np.concatenate(grp), np.concatenate(arc)


def land_check(strokes):
    """Least wood at the surface between two different grooves (or two parts
    of one groove more than 3 mm apart along it), from the strokes themselves."""
    P, d, sid, grp, arc = dense(strokes)
    tree = cKDTree(P)
    rmax = 2 * hw(MAX_D_FRAME) + LAND_MIN + 0.3
    pr = tree.query_pairs(rmax, output_type="ndarray")
    i, j = pr[:, 0], pr[:, 1]
    tot = np.array([float(np.hypot(*np.diff(st["P"], axis=0).T).sum()) for st in strokes])
    closed = np.array([bool(st.get("closed")) for st in strokes])
    da = np.abs(arc[i] - arc[j])
    da = np.where(closed[sid[i]], np.minimum(da, tot[sid[i]] - da), da)
    keep = (grp[i] != grp[j]) | ((sid[i] == sid[j]) & (da > 3.0))
    i, j = i[keep], j[keep]
    if len(i) == 0:
        return dict(least_land_mm=None)
    land = np.hypot(*(P[i] - P[j]).T) - hw(d[i]) - hw(d[j])
    k = int(np.argmin(land))
    kinds = [strokes[sid[i[k]]]["kind"], strokes[sid[j[k]]]["kind"]]
    kind = np.array([strokes[n]["kind"] for n in range(len(strokes))])
    art = ~(np.char.startswith(kind[sid[i]], "frame") & np.char.startswith(kind[sid[j]], "frame"))
    return dict(least_land_mm=round(float(land[k]), 3), at_xy=[round(float(v), 2) for v in (P[i[k]] + P[j[k]]) / 2],
                between=kinds, pairs_under_rule=int((land < LAND_MIN).sum()),
                least_land_not_between_the_two_rules_mm=round(float(land[art].min()), 3) if art.any() else None)


def margin_check(face, cv, d_face, d_csk, kt, strokes):
    """Least distance from any groove's edge to the canvas's limits."""
    P, d, sid, grp, arc = dense(strokes)
    h = hw(d)
    e_face = sample(d_face, face, P[:, 0], P[:, 1]) - FINE / 2 - h
    e_csk = sample(d_csk, face, P[:, 0], P[:, 1]) - FINE / 2 - h
    e_kerf = P[:, 1] - h - kt
    return dict(to_roll_or_face_edge_mm=round(float(e_face.min()), 3), required_roll=ROLL_CLEAR,
                to_countersink_rim_mm=round(float(e_csk.min()), 3), required_countersink=CSK_CLEAR,
                above_kerf_top_mm=round(float(e_kerf.min()), 3), required_kerf=KERF_CLEAR, kerf_top_z=round(kt, 3))


def raster_lands(D, mat):
    """Thin wood in the map itself: surface left between cuts that a 0.3 disc
    cannot reach, and how far each thin bit runs from where it can."""
    land = mat & (D <= 0.002)
    er = ndi.distance_transform_edt(land) * PX > LAND_MIN / 2
    opened = ndi.distance_transform_edt(~er) * PX <= LAND_MIN / 2
    thin = land & ~opened
    if not thin.any():
        return dict(thin_mm2=0.0, reach_mm=0.0)
    rch = ndi.distance_transform_edt(~opened) * PX
    return dict(thin_mm2=round(float(thin.sum() * PX * PX), 4), reach_mm=round(float(rch[thin].max()), 3))


def tool_check(D):
    """D against its opening by the T2's own shape: what the cutter cannot
    reach without cutting past the map. Pixel noise on the 75 degree walls is
    up to about 0.13 (half a diagonal pixel times the wall's slope)."""
    k = int(math.ceil(hw(MAX_D_FRAME) / PX)) + 1
    yy, xx = np.mgrid[-k:k + 1, -k:k + 1] * PX
    g = np.maximum(np.hypot(xx, yy) - TIP / 2, 0) / TAN
    op = ndi.grey_opening(D, structure=-g)
    diff = D - op
    cut = D > 0.002
    return dict(max_mm=round(float(diff[cut].max()), 3), p99_mm=round(float(np.percentile(diff[cut], 99)), 3),
                pixels_over_0_15=int((diff > 0.15).sum()))


def cut_time(strokes):
    order, left = [], list(range(len(strokes)))
    pos = np.array([0.0, 0.0])
    hops = 0.0
    while left:
        best = None
        for n in left:
            P = strokes[n]["P"]
            for rev in (False, True):
                q = P[-1] if rev else P[0]
                dd = float(np.hypot(*(q - pos)))
                if best is None or dd < best[0]:
                    best = (dd, n, rev)
        dd, n, rev = best
        hops += dd
        P = strokes[n]["P"]
        pos = P[0] if rev else P[-1]
        left.remove(n)
        order.append(n)
    length = sum(float(np.hypot(*np.diff(s["P"], axis=0).T).sum()) for s in strokes)
    n = len(strokes)
    t = length / FEED + hops / RAPID + n * (LIFT / PLUNGE + LIFT / RAPID)
    return dict(minutes=round(t, 1), groove_length_mm=round(length), grooves=n, travel_mm=round(hops),
                assumed="cut %d mm/min (T2 hardwood preset), travel %d, plunge %d, %.0f mm up and down per groove; "
                        "one T2 pass at full depth (the preset's stepdown is 1.0)" % (FEED, RAPID, PLUNGE, LIFT))


# ================================================================== output
def write_maps(out, stem, D, mat):
    v = np.where(mat, np.round(65535 * (1 - D / BLACK)), 65535).astype(np.uint16)
    Image.fromarray(v).save(os.path.join(out, stem + ".png"))
    Image.fromarray((mat * 255).astype(np.uint8)).save(os.path.join(out, stem + "_mask.png"))


def down(m):
    """A fine bool image to the map's pixels: true only where all four are."""
    ny, nx = m.shape
    return m.reshape(ny // 2, 2, nx // 2, 2).all(axis=(1, 3))


def main():
    out = HERE
    if "--out" in sys.argv:
        out = sys.argv[sys.argv.index("--out") + 1]
        os.makedirs(out, exist_ok=True)
    t_start = time.time()
    tiles = []
    allok = True
    for name, stem, sym in COVERS:
        stl_r = stem if sym else stem + "_R"
        face = load_face(stl_r, sym)
        cv, d_face, d_csk, kt = canvas_of(face, sym)
        strokes, sd, lay = design(name, face, cv, sym)
        D = render(face, strokes, PX)
        mat = down(face["main"])
        cvp = down(cv)
        cut = D > 0.002
        land = land_check(strokes)
        marg = margin_check(face, cv, d_face, d_csk, kt, strokes)
        rl = raster_lands(D, mat)
        tc = tool_check(D)
        ct = cut_time(strokes)
        depth_by = {}
        for st in strokes:
            depth_by[st["kind"]] = round(max(depth_by.get(st["kind"], 0.0), float(st["d"].max())), 3)
        non_frame = max(v for k, v in depth_by.items() if not k.startswith("frame"))
        frame_max = max(v for k, v in depth_by.items() if k.startswith("frame"))
        checks = dict(
            inside_canvas=bool((cut & ~cvp).sum() == 0), cut_pixels_outside_canvas=int((cut & ~cvp).sum()),
            margins=marg, land=land, land_in_map=rl, tool_opening=tc,
            deepest_mm=round(float(D.max()), 3), deepest_not_frame_mm=non_frame, deepest_frame_mm=frame_max,
            depth_limits_ok=bool(non_frame <= MAX_D + 1e-9 and frame_max <= MAX_D_FRAME + 1e-9),
        )
        if sym:
            checks["symmetry_max_diff_mm"] = round(float(np.abs(D - D[:, ::-1]).max()), 6)
            checks["face_asymmetry_mm2"] = round(float((mat ^ mat[:, ::-1]).sum() * PX * PX), 1)   # the kerf: open at one end only
        ok = (checks["inside_canvas"] and checks["depth_limits_ok"] and land["least_land_mm"] >= LAND_MIN
              and marg["to_roll_or_face_edge_mm"] >= ROLL_CLEAR - 0.03 and marg["to_countersink_rim_mm"] >= CSK_CLEAR - 0.03
              and marg["above_kerf_top_mm"] >= KERF_CLEAR - 0.03 and tc["pixels_over_0_15"] == 0)
        if sym:
            ok = ok and checks["symmetry_max_diff_mm"] < 1e-6
        sides = [("", D, mat)] if sym else [("_R", D, mat), ("_L", D[:, ::-1], mat[:, ::-1])]
        for suf, Dm, mm in sides:
            part = "band_rays_" + name + suf
            ch = dict(checks)
            if suf == "_L":
                # the L cover's own STL, on the mirrored grid
                # x_L = X0_L - s_L with s_L = -s_R: X0_L = width - X0_R puts it on R's grid, flipped
                fl = load_face(stem + "_L", False, frame=(face["nx"] * FINE - face["X0"], face["y_top"], face["nx"], face["ny"]))
                cvl, dfl, dcl, ktl = canvas_of(fl, False)
                mir = [dict(s_, P=np.stack([face["nx"] * FINE - s_["P"][:, 0], s_["P"][:, 1]], 1)) for s_ in strokes]
                ch["margins"] = margin_check(fl, cvl, dfl, dcl, ktl, mir)
                ml = down(fl["main"])
                ch["L_face_vs_mirrored_R_face"] = dict(pixels_differ=int((ml ^ mm).sum()), of=int(mm.sum()),
                                                       iou=round(float((ml & mm).sum() / (ml | mm).sum()), 5))
                ch["L_is_mirror_of_R"] = bool(np.array_equal(Dm, D[:, ::-1]))
                ch["inside_canvas"] = bool(((Dm > 0.002) & ~down(cvl)).sum() == 0)
                ch["cut_pixels_outside_canvas"] = int(((Dm > 0.002) & ~down(cvl)).sum())
                lok = (ch["inside_canvas"] and ch["margins"]["to_roll_or_face_edge_mm"] >= ROLL_CLEAR - 0.03
                       and ch["margins"]["to_countersink_rim_mm"] >= CSK_CLEAR - 0.03
                       and ch["margins"]["above_kerf_top_mm"] >= KERF_CLEAR - 0.03)
                ok_part = ok and lok
            else:
                ok_part = ok
            ch["all_pass"] = bool(ok_part)
            allok &= ok_part
            write_maps(out, part, Dm, mm)
            nray = sum(1 for s_ in strokes if s_["kind"] == "ray")
            nwav = sum(1 for s_ in strokes if s_["kind"] == "wavy")
            nst = len({s_["group"] for s_ in strokes if s_["kind"] == "star"})
            Xr = face["X0"] if suf != "_L" else face["nx"] * FINE - face["X0"]
            meta = {
                "part": part, "cover": name + suf, "family": "band_cover", "design": "rays",
                "stl": os.path.relpath(os.path.join(STL_DIR, (stem if sym else stem + suf) + ".stl"), HERE),
                "mm_per_pixel": PX, "pixels": [int(Dm.shape[1]), int(Dm.shape[0])],
                "size_mm": [round(Dm.shape[1] * PX, 2), round(Dm.shape[0] * PX, 2)],
                "black_means_depth_mm": BLACK, "white_means": "untouched surface (and everything outside the flat face)",
                "frame": "x_mm = %.2f - s, y_mm = band z; s = arc length along the outer face (%.1f out from the skin line) "
                         "from the forehead centre, + toward the wearer's right; image row 0 is z %.2f"
                         % (Xr, W_FACE, face["y_top"]),
                "view": ("outer face unrolled, seen from the front of the head (wearer's right on the left)" if sym else
                         "outer face unrolled, seen from outside the head; forehead end on the %s" % ("right" if suf == "_R" else "left")),
                "mask_file": part + "_mask.png (255 = the flat outer face; 0 = the rolls, countersinks, kerf and outside)",
                "tools": "T2 30 degree V, 0.3 flat tip, only: groove width at the surface = 0.3 + 0.536 x depth",
                "design_notes": DESIGN_NOTES,
                "depths_mm": {"outer rule": FRAME_D[0], "inner rule": FRAME_D[1],
                              "straight ray": "%.2f at the root to %.2f at %.0f%% of its length to %.2f at the point" % (
                                  RAY_D[0], RAY_D[1], 100 * RAY_PEAK, RAY_D[2]),
                              "wavy ray": WAVE_D, "star": "%.2f at the centre to 0.02 at the points" % STAR_D},
                "canvas_rules_mm": {"to a roll's start or the face's edge": ROLL_CLEAR, "to a countersink rim": CSK_CLEAR,
                                    "above the kerf's top": KERF_CLEAR, "land": LAND_MIN,
                                    "max depth": MAX_D, "max depth, a rule": MAX_D_FRAME},
                "counts": {"straight rays": nray, "wavy rays": nwav, "stars": nst, "suns (bolts)": len(face["csk"])},
                "suns": [dict(x=round((c["x"] if suf != "_L" else face["nx"] * FINE - c["x"]), 3), z=round(c["y"], 3),
                              theta=round(c["theta"] * (1 if suf != "_L" else -1), 2), rim_r=round(c["rim_r"], 3))
                         for c in face["csk"]],
                "layout": lay if suf != "_L" else dict(lay, cells_split_at_x=[round(face["nx"] * FINE - v, 3) for v in lay["cells_split_at_x"]]),
                "cut_time_estimate": ct,
                "face": {"triangles_on_face": face["n_face_tris"], "w_spread_mm": [round(v, 4) for v in face["w_spread"]],
                         "flat_face_area_mm2": round(float(mm.sum() * PX * PX), 1),
                         "canvas_area_mm2": round(float(down(cv).sum() * PX * PX), 1)},
                "checks": ch,
            }
            json.dump(meta, open(os.path.join(out, part + ".json"), "w"), indent=1)
            tiles.append(dict(part=part, cover=name + suf, D=Dm, mat=mm, face=face, mirror=(suf == "_L"), meta=meta))
            print("%-26s %5.1f x %4.1f  rays %2d+%2d stars %2d  land %.2f  roll %.2f csk %.2f kerf %.2f  tool %.2f  %4.1f min  %s"
                  % (part, Dm.shape[1] * PX, Dm.shape[0] * PX, nray, nwav, nst, land["least_land_mm"],
                     ch["margins"]["to_roll_or_face_edge_mm"], ch["margins"]["to_countersink_rim_mm"],
                     ch["margins"]["above_kerf_top_mm"], tc["max_mm"], ct["minutes"], "OK" if ok_part else "**FAIL**"))
    preview(out, tiles)
    print("ALL OK" if allok else "SOME CHECKS FAILED", "%.0f s" % (time.time() - t_start))


# ================================================================== preview
LIGHT = np.array([-0.50, 0.62, 0.60])
LIGHT = LIGHT / np.linalg.norm(LIGHT)
WOOD = np.array([212, 160, 104], float)
GROUND = (22, 24, 30)


def cover_picture(tile):
    """The cover's outward surfaces from the STL, shaded, with the map on its
    flat face, at 1/PX pixels a mm."""
    face, D, mat = tile["face"], tile["D"], tile["mat"]
    ny, nx = D.shape
    sil = face["sil"]
    img = Image.new("RGB", (nx, ny), GROUND)
    dr = ImageDraw.Draw(img)
    order = np.argsort(sil["w"])
    for k in order:
        n = sil["n"][k]
        sh = 0.30 + 0.70 * max(0.0, float(n @ LIGHT)) / LIGHT[2]
        col = tuple(int(v) for v in np.clip(WOOD * min(sh, 1.25), 0, 255))
        poly = [(x / 2.0, y / 2.0) for (x, y) in sil["poly"][k]]
        dr.polygon(poly, fill=col)
    base = np.asarray(img).astype(float)
    if tile["mirror"]:
        base = base[:, ::-1]
    h = -ndi.gaussian_filter(D, 0.7)
    gy, gx = np.gradient(h, PX)
    nrm = np.stack([-gx, gy, np.ones_like(gx)], -1)
    nrm /= np.linalg.norm(nrm, axis=-1)[..., None]
    s = np.clip(nrm @ LIGHT, 0, 1) / LIGHT[2]
    occl = 1.0 - 0.55 * np.clip(D / 0.5, 0, 1)
    eng = WOOD[None, None, :] * (0.30 + 0.70 * np.clip(s, 0, 1.25))[..., None] * occl[..., None]
    base = np.where(mat[..., None], np.clip(eng, 0, 255), base)
    return Image.fromarray(base.astype(np.uint8))


def preview(out, tiles):
    f1, f2, f3 = DM.font(30), DM.font(19), DM.font(16)
    pics = {t["part"]: cover_picture(t) for t in tiles}
    big = [t for t in tiles if t["part"].endswith("_R") or t["cover"] == "keystone"]
    pad = 30
    colw = max(pics[t["part"]].width for t in big)
    W = 2 * colw + 3 * pad
    rows = []
    y = 70
    for i in range(0, len(big), 2):
        hh = max(pics[t["part"]].height for t in big[i:i + 2])
        rows.append((y, big[i:i + 2]))
        y += hh + 80
    # the band strips, each part at its own s, at a third of the scale
    k = 3
    strip_y = y + 40
    strips = [["plate2_R", "plate1_R", "keystone", "plate1_L", "plate2_L"],
              ["plate1_short_R", "keystone", "plate1_short_L"]]
    sw = []
    for st in strips:
        lo, hi = [], []
        for c in st:
            t = next(t for t in tiles if t["cover"] == c)
            sx0 = -(t["face"]["X0"] if not t["mirror"] else t["face"]["nx"] * FINE - t["face"]["X0"])
            lo.append(sx0)
            hi.append(sx0 + t["D"].shape[1] * PX)
        sw.append((min(lo), max(hi)))
    sh_ = max(t["D"].shape[0] for t in tiles) * PX
    H = strip_y + 2 * (int(sh_ * 1 / PX / k) + 70) + 120
    W = max(W, int(max(b - a for a, b in sw) / PX / k) + 2 * pad)
    sheet = Image.new("RGB", (W, H), (10, 11, 14))
    dr = ImageDraw.Draw(sheet)
    dr.text((pad, 18), "Band covers: rays (proposal, depth maps only, nothing cut). Each R cover seen from outside, "
                       "forehead end on the right; the keystone from the front. 20 px/mm.", font=f1, fill=(235, 220, 170))
    for (yy, grp) in rows:
        for c, t in enumerate(grp):
            p = pics[t["part"]]
            x = pad + c * (colw + pad)
            sheet.paste(p, (x, yy))
            m = t["meta"]
            dr.text((x, yy + p.height + 6), "%s   %.1f x %.1f mm   %d straight + %d wavy rays, %d stars" % (
                t["cover"], m["size_mm"][0], m["size_mm"][1], m["counts"]["straight rays"], m["counts"]["wavy rays"],
                m["counts"]["stars"]), font=f2, fill=(230, 230, 235))
            ch = m["checks"]
            dr.text((x, yy + p.height + 32), "T2 only; rules %.2f / %.2f deep, rays to %.2f, stars %.2f; least land %.2f; "
                    "about %.0f min" % (FRAME_D[0], FRAME_D[1], RAY_D[1], STAR_D, ch["land"]["least_land_mm"],
                                        m["cut_time_estimate"]["minutes"]), font=f3, fill=(150, 156, 170))
    for n, (st, (a, b)) in enumerate(zip(strips, sw)):
        yy = strip_y + n * (int(sh_ / PX / k) + 70)
        dr.text((pad, yy - 28), ("long band" if n == 0 else "short band") + ", seen from outside, unrolled along the band "
                "and laid at true arc positions (wearer's right on the left), 6.7 px/mm", font=f2, fill=(235, 220, 170))
        for c in st:
            t = next(t for t in tiles if t["cover"] == c)
            p = pics[t["part"]]
            p = p.resize((p.width // k, p.height // k), Image.LANCZOS)
            if not t["mirror"]:
                sx0 = -t["face"]["X0"]
            else:
                sx0 = -(t["face"]["nx"] * FINE - t["face"]["X0"])
            # strip coordinate grows with -s: the R parts' x = X0 - s already does; L: x = X0_L - s too
            x = pad + int((sx0 - a) / PX / k)
            ytop = yy + int((max(tt["face"]["y_top"] for tt in tiles) - t["face"]["y_top"]) / PX / k)
            sheet.paste(p, (x, ytop))
    sheet.save(os.path.join(out, "band_rays_preview.png"))


if __name__ == "__main__":
    main()
