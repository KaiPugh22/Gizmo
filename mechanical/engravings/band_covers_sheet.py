"""One comparison sheet of the three band-cover proposals of 2026-12-01
(rays, stars, lattice), so Kai can pick one. It reads the depth maps and the
cover STLs and changes neither. Run:

    ~/.local/share/crown-gaze-venv/bin/python -I -B mechanical/engravings/band_covers_sheet.py [--out DIR]

Writes band_covers_sheet_2026-12-01.png next to this file (about 10 s).
README.md, "Band covers, 2026-12-01: three proposals", says what is on it.
"""
import argparse
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt          # noqa: E402

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
STL_DIR = os.path.join(HERE, "..", "headband", "stl")
OUT_NAME = "band_covers_sheet_2026-12-01.png"

_HB = open(os.path.join(HERE, "..", "headband", "headband.py")).read()


def _hb(name):
    return float(re.search(r"^%s\s*=\s*([0-9.]+)" % name, _HB, re.M).group(1))


HEAD_A, HEAD_B = _hb("HEAD_A"), _hb("HEAD_B")
W_FACE = _hb("BAND_T") + _hb("WOOD_T")       # the flat outer face, out from the skin line
PX = 0.05                                    # mm a pixel, as every depth map here
DESIGNS = ("rays", "stars", "lattice")
ROW_COVERS = ("plate2_R", "plate1_R", "keystone", "plate1_short_R")   # band order, then the short band's
LONG_BAND = ("plate2_L", "plate1_L", "keystone", "plate1_R", "plate2_R")
SC_ROW = 12.0                                # px/mm, the detail rows
SC_CROWN = 5.5                               # px/mm, the crown-scale views
ELEV = 10.0                                  # degrees above the front, crown-scale views

BG = (13, 14, 18)
WOOD = np.array((212, 160, 104), float)      # as depthmaps.shade
PLA = np.array((70, 72, 78), float)
INK, DIM, GOLD, AMBER, RED = "#e6e6eb", "#9aa0ae", "#ebdcaa", "#f0b45a", "#ff7a6a"

# The designers' and checkers' words, cut down (README, "Band covers, 2026-12-01").
ROWS = {
    "rays": dict(
        verdict="checker: minor defects", vcol=AMBER,
        idea="Each bolt is a sun on the horizon under an arched double rule. Straight and wavy rays fan out "
             "and bend toward the back; four-point stars fill the ground.",
        fix="Before cutting: over the lead groove the outer rule leaves 1.00 mm of wood and the rays 1.16 "
            "(skin 1.64): cut shallower there. Also: the lines taper (STYLE.md asks one weight); plate2's sun "
            "has a 75° gap."),
    "stars": dict(
        verdict="checker: blocking defects", vcol=RED,
        idea="A star chart: constellations by the deck's rule joined by fine chords, a beaded frame arched "
             "over each bolt with planisphere ticks, small stars of four sizes between.",
        fix="Before cutting, rerun with two fixes: the beads come 0.70 from the rolls (rule 0.8), and the "
            "pixel opening takes 0.07 to 0.13 mm off every star's depth. The beads also leave the least wood "
            "over the lead groove: {stars_skin:.2f} mm (measured here)."),
    "lattice": dict(
        verdict="checker: minor defects, nothing blocking", vcol=AMBER,
        idea="Four interlaced wave lines (engine turning) under a ruled border that arches over each bolt "
             "like a bezel; rosette medallions between bolts, V-carved stars in the corners.",
        fix="Before cutting: the medallion rim leaves 1.04 mm over the lead groove on plate1 (0.45 deep "
            "would leave 1.2). Also: plate1's border sits off-centre over the ribbon; the strand ends are "
            "mixed; the README's numbers need correcting."),
}


# ================================================================== the band
def _ell(t):
    r = np.radians(t)
    nx, ny = HEAD_B * np.sin(r), HEAD_A * np.cos(r)
    n = np.hypot(nx, ny)
    return HEAD_A * np.sin(r), HEAD_B * np.cos(r), nx / n, ny / n


_TT = np.linspace(-150.0, 150.0, 300001)
_px, _py, _nx, _ny = _ell(_TT)
_ox, _oy = _px + W_FACE * _nx, _py + W_FACE * _ny
_SS = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(_ox), np.diff(_oy)))])
_SS -= np.interp(0.0, _TT, _SS)


def s_of(t):
    return np.interp(t, _TT, _SS)


def theta_of(s):
    return np.interp(s, _SS, _TT)


def foot(x, y):
    """theta of the skin-line point whose normal passes through (x, y), and how far out (x, y) is."""
    A, B = HEAD_A, HEAD_B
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
    ex, ey, nx, ny = _ell(t)
    return t, (x - ex) * nx + (y - ey) * ny


def read_stl(path):
    raw = open(path, "rb").read()
    n = int.from_bytes(raw[80:84], "little")
    a = np.frombuffer(raw, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]),
                      count=n, offset=84)
    return a["v"].astype(np.float64)


def tri_normals(V):
    n = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
    return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]


# ================================================================== rasterising
def raster(cx, cy, val, nx, ny, zbuf=None, col=None, img=None):
    """Triangles in pixel coordinates (pixel centres on integers). Without
    img: the largest val at each pixel. With img and col: a z-buffer pass,
    val the depth (larger is nearer), col the triangle's colour."""
    out = np.full((ny, nx), -np.inf) if zbuf is None else zbuf
    for i, ((x0, x1, x2), (y0, y1, y2), (v0, v1, v2)) in enumerate(zip(cx.tolist(), cy.tolist(), val.tolist())):
        ix0, ix1 = max(math.ceil(min(x0, x1, x2)), 0), min(math.floor(max(x0, x1, x2)), nx - 1)
        iy0, iy1 = max(math.ceil(min(y0, y1, y2)), 0), min(math.floor(max(y0, y1, y2)), ny - 1)
        if ix1 < ix0 or iy1 < iy0:
            continue
        det = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(det) < 1e-12:
            continue
        X, Y = np.meshgrid(np.arange(ix0, ix1 + 1), np.arange(iy0, iy1 + 1))
        l0 = ((y1 - y2) * (X - x2) + (x2 - x1) * (Y - y2)) / det
        l1 = ((y2 - y0) * (X - x2) + (x0 - x2) * (Y - y2)) / det
        l2 = 1.0 - l0 - l1
        ins = (l0 >= -1e-7) & (l1 >= -1e-7) & (l2 >= -1e-7)
        if not ins.any():
            continue
        z = l0 * v0 + l1 * v1 + l2 * v2
        sub = out[iy0:iy1 + 1, ix0:ix1 + 1]
        if img is None:
            np.maximum(sub, np.where(ins, z, -np.inf), out=sub)
        else:
            m = ins & (z > sub)
            sub[m] = z[m]
            img[iy0:iy1 + 1, ix0:ix1 + 1][m] = col[i]
    return out


# ================================================================== one cover
def rays_frame(cover):
    """Every cover is drawn on the rays map's grid: x = X0 - s, row 0 at z y_top."""
    j = json.load(open(os.path.join(HERE, "band_rays_%s.json" % cover)))
    X0 = float(re.search(r"x_mm = (-?[0-9.]+) - s", j["frame"]).group(1))
    yt = float(re.search(r"row 0 is z (-?[0-9.]+)", j["frame"]).group(1))
    return X0, yt, j["pixels"][0], j["pixels"][1]


def load_cover(cover):
    stem = "wood_" + cover
    X0, yt, nx, ny = rays_frame(cover)
    V = read_stl(os.path.join(STL_DIR, stem + ".stl"))
    P = V.reshape(-1, 3)
    t, w = foot(P[:, 0], P[:, 1])
    t, w = t.reshape(-1, 3), w.reshape(-1, 3)
    cx = (X0 - s_of(t)) / PX - 0.5
    cy = (yt - V[:, :, 2]) / PX - 0.5
    nrm = tri_normals(V)
    _, _, Nx, Ny = _ell(t.mean(1))
    dot = nrm[:, 0] * Nx + nrm[:, 1] * Ny
    on_face = (np.abs(w - W_FACE) < 0.003).all(1) & (dot > 0.99)
    out, inn = dot > 0.05, dot < -0.3
    h_out = raster(cx[out], cy[out], w[out], nx, ny)
    h_in = raster(cx[inn], cy[inn], w[inn], nx, ny)
    face = raster(cx[on_face], cy[on_face], np.ones((on_face.sum(), 3)), nx, ny) > 0
    return dict(cover=cover, X0=X0, yt=yt, nx=nx, ny=ny, V=V, nrm=nrm, on_face=on_face,
                h_out=np.where(np.isfinite(h_out), h_out, np.nan),
                h_in=np.where(np.isfinite(h_in), h_in, np.nan), face=face)


def _offset_guess(design, cover, j, cv):
    """Columns and rows to add to a design map's pixel to land on the rays grid."""
    if design == "rays":
        X0, yt = cv["X0"], cv["yt"]
    elif design == "stars":
        th0 = float(re.search(r"theta (-?[0-9.]+)", j["x_axis"]).group(1))
        z0 = float(re.search(r"y = 0 is band z (-?[0-9.]+)", j["y_axis"]).group(1))
        X0, yt = float(s_of(th0)), j["size_mm"][1] + z0
    else:
        f = j["frame"]
        X0 = f["s_hi_mm"] if not cover.endswith("_L") else j["size_mm"][0] - f["s_hi_mm"]
        yt = f["z_top_mm"]
    return (cv["X0"] - X0) / PX, (cv["yt"] - yt) / PX


def _paste(src, dc, dr, ny, nx):
    out = np.zeros((ny, nx), src.dtype)
    h, w = src.shape
    r0, c0 = max(dr, 0), max(dc, 0)
    r1, c1 = min(dr + h, ny), min(dc + w, nx)
    if r1 > r0 and c1 > c0:
        out[r0:r1, c0:c1] = src[r0 - dr:r1 - dr, c0 - dc:c1 - dc]
    return out


def design_depth(design, cv, ref_mask):
    """A design's depth map (mm) on the cover's rays grid, registered by its mask."""
    base = os.path.join(HERE, "band_%s_%s" % (design, cv["cover"]))
    j = json.load(open(base + ".json"))
    v = np.asarray(Image.open(base + ".png")).astype(np.float64)
    d = (65535.0 - v) / 65535.0 * j["black_means_depth_mm"]
    m = np.asarray(Image.open(base + "_mask.png")) > 127
    gc, gr = _offset_guess(design, cv["cover"], j, cv)
    best = None
    for dc in range(int(round(gc)) - 4, int(round(gc)) + 5):
        for dr in range(int(round(gr)) - 4, int(round(gr)) + 5):
            mm = _paste(m, dc, dr, cv["ny"], cv["nx"])
            iou = (mm & ref_mask).sum() / max((mm | ref_mask).sum(), 1)
            if best is None or iou > best[0]:
                best = (iou, dc, dr)
    iou, dc, dr = best
    D = _paste(np.where(m, d, 0.0), dc, dr, cv["ny"], cv["nx"])
    return D, dict(iou=float(iou), off_px=(dc, dr), guess_px=(round(gc, 2), round(gr, 2)), json=j)


# ================================================================== shading
def _fill(h, valid):
    idx = ndi.distance_transform_edt(~valid, return_distances=False, return_indices=True)
    return h[tuple(idx)]


def shade_flat(cv, D):
    """The cover unrolled, hill-shaded from its STL surface less the engraving (light from top left)."""
    valid = np.isfinite(cv["h_out"])
    h = _fill(np.where(valid, cv["h_out"], 0.0), valid) - D
    h = ndi.gaussian_filter(h, 0.8)
    gy, gx = np.gradient(h, PX)
    nx, ny, nz = -gx * 0.55, gy * 0.55, np.ones_like(gx)
    n = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    L = np.array([-0.55, 0.60, 0.58])
    L /= np.linalg.norm(L)
    s = np.clip(np.clip((nx * L[0] + ny * L[1] + nz * L[2]) / n, 0, 1) / L[2], 0, 1.25)
    occl = 1.0 - 0.45 * np.clip(D / 0.8, 0, 1)
    col = WOOD[None, None, :] * (0.30 + 0.70 * s[..., None]) * occl[..., None]
    img = np.where(valid[..., None], np.clip(col, 0, 255), np.array(BG, float))
    return img.astype(np.uint8)


LIGHT3 = np.array([0.30, 0.85, 0.45])         # from the viewer's left (+x is the wearer's right), front, above
LIGHT3 /= np.linalg.norm(LIGHT3)


def lambert(n, base, occl=None):
    s = 0.28 + 0.80 * np.clip(n @ LIGHT3, 0, 1)
    if occl is not None:
        s = s * occl
    return np.clip(base[None, :] * s[:, None], 0, 255)


# ================================================================== crown-scale view
class View:
    """Orthographic, from the front of the crown, ELEV above; the wearer's right on the left."""

    def __init__(self, res, lo, hi):
        e = math.radians(ELEV)
        self.c = np.array([0.0, math.cos(e), math.sin(e)])     # toward the viewer
        self.r = np.array([-1.0, 0.0, 0.0])
        self.u = np.array([0.0, -math.sin(e), math.cos(e)])
        self.res = res
        self.u0, self.v1 = lo[0], hi[1]
        self.W = int(math.ceil((hi[0] - lo[0]) / res)) + 1
        self.H = int(math.ceil((hi[1] - lo[1]) / res)) + 1

    def uv(self, P):
        return P @ self.r, P @ self.u

    def pix(self, P):
        U, Vv = self.uv(P)
        return (U - self.u0) / self.res, (self.v1 - Vv) / self.res, P @ self.c


def base_render(view, covers, band_V):
    """The STL triangles (band, and the covers less their flat faces), flat shaded, z-buffered."""
    img = np.zeros((view.H, view.W, 3))
    img[:] = BG
    zbuf = np.full((view.H, view.W), -np.inf)
    parts = [(band_V, tri_normals(band_V), PLA, None)]
    for cv in covers:
        parts.append((cv["V"], cv["nrm"], WOOD, ~cv["on_face"]))
    for V, nrm, base, keep in parts:
        front = nrm @ view.c > 0.0
        if keep is not None:
            front &= keep
        Vf, nf = V[front], nrm[front]
        cx, cy, dz = view.pix(Vf.reshape(-1, 3))
        col = lambert(nf, base)
        raster(cx.reshape(-1, 3), cy.reshape(-1, 3), dz.reshape(-1, 3), view.W, view.H,
               zbuf=zbuf, col=col, img=img)
    return img, zbuf


def splat_faces(view, img, zbuf, covers, depths):
    """Each cover's flat face, with its engraving, as points at the depth map's 0.05 mm spacing."""
    img, zbuf = img.copy(), zbuf.copy()
    for cv, D in zip(covers, depths):
        rows, cols = np.nonzero(cv["face"])
        Ds = ndi.gaussian_filter(D, 0.6)
        h = W_FACE - Ds
        gr, gc = np.gradient(h, PX)                 # per mm down the rows (z falling), along x (s falling)
        dh_ds, dh_dz = -gc[rows, cols], -gr[rows, cols]
        s = cv["X0"] - (cols + 0.5) * PX
        z = cv["yt"] - (rows + 0.5) * PX
        t = theta_of(s)
        ex, ey, nx, ny = _ell(t)
        hh = h[rows, cols]
        P = np.stack([ex + hh * nx, ey + hh * ny, z], 1)
        N = np.stack([nx, ny, np.zeros_like(nx)], 1)
        T = np.stack([ny, -nx, np.zeros_like(nx)], 1)              # along +theta, so +s
        Z = np.array([0.0, 0.0, 1.0])
        n = N - dh_ds[:, None] * T - dh_dz[:, None] * Z
        n /= np.linalg.norm(n, axis=1)[:, None]
        occl = 1.0 - 0.45 * np.clip(D[rows, cols] / 0.8, 0, 1)
        col = lambert(n, WOOD, occl)
        cx, cy, dz = view.pix(P)
        iu, iv = np.rint(cx).astype(int), np.rint(cy).astype(int)
        ok = (iu >= 0) & (iu < view.W) & (iv >= 0) & (iv < view.H) & (n @ view.c > 0)
        k = iv[ok] * view.W + iu[ok]
        dz, col = dz[ok], col[ok]
        order = np.lexsort((dz, k))
        k, dz, col = k[order], dz[order], col[order]
        last = np.r_[k[1:] != k[:-1], True]
        k, dz, col = k[last], dz[last], col[last]
        win = dz > zbuf.reshape(-1)[k]
        zbuf.reshape(-1)[k[win]] = dz[win]
        img.reshape(-1, 3)[k[win]] = col[win]
    return img


def down(img, f):
    h, w = (img.shape[0] // f) * f, (img.shape[1] // f) * f
    return img[:h, :w].reshape(h // f, f, w // f, f, 3).mean((1, 3))


# ================================================================== checks for the sheet
def skin_left(cv, D):
    """Least wood under a cut: outer face less the cut, down to the first inward-facing surface."""
    cut = cv["face"] & (D > 0.02) & np.isfinite(cv["h_in"])
    if not cut.any():
        return None
    left = (cv["h_out"] - D - cv["h_in"])[cut]
    return float(left.min())


def cut_minutes(design, j):
    if design == "rays":
        return j["cut_time_estimate"]["minutes"]
    if design == "stars":
        return j["cut_time_min"]
    return j["cut_time"]["total_min"]


# ================================================================== the sheet
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=HERE)
    args = ap.parse_args()

    names = sorted(set(ROW_COVERS) | set(LONG_BAND))
    covers = {c: load_cover(c) for c in names}
    for c in names:
        cv = covers[c]
        print("%-15s face %6d px, skin under the bare face %.2f" % (
            c, cv["face"].sum(), np.nanmin((cv["h_out"] - cv["h_in"])[cv["face"]])))

    ref = {c: np.asarray(Image.open(os.path.join(HERE, "band_rays_%s_mask.png" % c))) > 127 for c in names}
    depth, meta = {}, {}
    for d in DESIGNS:
        for c in names:
            D, info = design_depth(d, covers[c], ref[c])
            depth[d, c], meta[d, c] = D, info
            off = np.array(info["off_px"]) - np.array(info["guess_px"])
            print("%-8s %-15s mask IoU %.4f, offset %s px (frame says %s)" % (
                d, c, info["iou"], info["off_px"], info["guess_px"]))
            assert info["iou"] > 0.95 and np.abs(off).max() <= 1.0, (d, c, info)

    skins, least = {}, {}
    for d in DESIGNS:
        for c in names:
            skins[d, c] = skin_left(covers[c], depth[d, c])
        least[d] = min((v, c) for (dd, c), v in skins.items() if dd == d and v is not None)
        print("%-8s least wood under a cut %.2f on %s" % (d, least[d][0], least[d][1]))
    bare = min(float(np.nanmin((covers[c]["h_out"] - covers[c]["h_in"])[covers[c]["face"]])) for c in names)

    # ---- the detail tiles
    tiles = {}
    for d in DESIGNS:
        for c in ROW_COVERS:
            im = Image.fromarray(shade_flat(covers[c], depth[d, c]))
            cv = covers[c]
            w, h = int(round(cv["nx"] * PX * SC_ROW)), int(round(cv["ny"] * PX * SC_ROW))
            tiles[d, c] = np.asarray(im.resize((w, h), Image.LANCZOS))

    # ---- the crown-scale views
    band_V = read_stl(os.path.join(STL_DIR, "band.stl"))
    lb = [covers[c] for c in LONG_BAND]
    allP = np.concatenate([band_V.reshape(-1, 3)] + [cv["V"].reshape(-1, 3) for cv in lb])
    ss = 2
    tmp = View(1.0, (0, 0), (1, 1))
    U, Vv = tmp.uv(allP)
    view = View(1.0 / (SC_CROWN * ss), (U.min() - 2, Vv.min() - 2), (U.max() + 2, Vv.max() + 2))
    print("crown view %d x %d px before downsampling" % (view.W, view.H))
    base_img, base_z = base_render(view, lb, band_V)
    crowns = {}
    for d in DESIGNS:
        im = splat_faces(view, base_img, base_z, lb, [depth[d, c] for c in LONG_BAND])
        crowns[d] = np.clip(down(im, ss), 0, 255)
    m = np.zeros(crowns["rays"].shape[:2], bool)       # one crop for all three
    for d in DESIGNS:
        m |= np.abs(crowns[d] - np.array(BG, float)).sum(2) > 6
    r, c = np.nonzero(m)
    for d in DESIGNS:
        crowns[d] = crowns[d][max(r.min() - 4, 0):r.max() + 5, max(c.min() - 4, 0):c.max() + 5].astype(np.uint8)

    # ---- layout, in pixels
    M, GAP_MM, SPLIT_MM = 44, 5.0, 14.0
    SW = 3200
    z_top = max(covers[c]["yt"] for c in ROW_COVERS)
    z_bot = min(covers[c]["yt"] - covers[c]["ny"] * PX for c in ROW_COVERS)
    tile_h = int(round((z_top - z_bot) * SC_ROW))
    xs, x = {}, M
    for c in ROW_COVERS:
        if c == "plate1_short_R":
            x += int(round((SPLIT_MM - GAP_MM) * SC_ROW))
        xs[c] = x
        x += tiles["rays", c].shape[1] + int(round(GAP_MM * SC_ROW))
    head_h, cap_h, row_gap = 136, 52, 30
    top = 182
    row_h = head_h + tile_h + cap_h + row_gap
    crown_top = top + 3 * row_h + 20
    cw = crowns["rays"].shape[1]
    cgap = (SW - 2 * M - 3 * cw) // 2
    SH = crown_top + 96 + crowns["rays"].shape[0] + 48 + 40

    canvas = np.zeros((SH, SW, 3), np.uint8)
    canvas[:] = BG
    texts = []                                     # (x, y_top, text, size_px, colour, weight)

    def T(x, y, s, size, col=INK, weight="normal"):
        texts.append((x, y, s, size, col, weight))

    T(M, 34, "Band covers, 2026-12-01: three proposals.  Depth maps only: nothing is cut until Kai picks one.",
      34, GOLD)
    T(M, 84, "Each row: the R covers unrolled and seen from outside (forehead end on the right) and the keystone "
             "from the front, hill-shaded on the cover's own outline from the STLs, all at 12 px/mm. plate2_R, "
             "plate1_R and the keystone are in band order; plate1_short_R is the short band's cover (that band "
             "has no plate2).", 18, DIM)
    T(M, 112, "All three use T2 only. All three cut into the %.2f mm skin over the lead groove (z 3.9 to 8.7): "
              "least wood left under a cut %.2f (rays), %.2f (stars), %.2f (lattice). A least skin, about 1.2, "
              "needs agreeing whichever is picked." % ((bare,) + tuple(least[d][0] for d in DESIGNS)), 18, AMBER)
    for i, d in enumerate(DESIGNS):
        y0 = top + i * row_h
        R = ROWS[d]
        T(M, y0, d.upper(), 32, GOLD, "bold")
        T(M + 175, y0 + 9, R["verdict"], 20, R["vcol"])
        T(M, y0 + 46, R["idea"], 19, INK)
        T(M, y0 + 76, R["fix"].format(stars_skin=least["stars"][0]), 19, AMBER if R["vcol"] == AMBER else RED)
        ty = y0 + head_h
        for c in ROW_COVERS:
            t = tiles[d, c]
            yy = ty + int(round((z_top - covers[c]["yt"]) * SC_ROW))
            canvas[yy:yy + t.shape[0], xs[c]:xs[c] + t.shape[1]] = t
            j = meta[d, c]["json"]
            w_mm, h_mm = j["size_mm"]
            sk = skins[d, c]
            T(xs[c], ty + tile_h + 6, "%s   %.1f x %.1f mm" % (c, w_mm, h_mm), 16, INK)
            T(xs[c], ty + tile_h + 28, "cut about %.1f min (lower bound)   deepest %.2f   least wood under a cut %s" % (
                cut_minutes(d, j), float(depth[d, c].max()), "%.2f" % sk if sk is not None else "-"), 14, DIM)
        xm = xs["plate1_short_R"] - int(round(SPLIT_MM / 2 * SC_ROW))
        canvas[ty:ty + tile_h, xm:xm + 2] = (60, 62, 70)
        if i == 0:
            T(xs["plate1_short_R"], ty - 4, "short band", 15, DIM)
            T(xs["plate2_R"], ty - 4, "long band, back  →  forehead centre", 15, DIM)

    T(M, crown_top, "Crown scale (%.1f px/mm): the plain long band from the front of the crown, %d° above, "
                    "rendered from mechanical/headband/stl/ with each design's maps on the flat faces." % (SC_CROWN, ELEV),
      22, GOLD)
    T(M, crown_top + 34, "The wearer's right is on the left. The keystone faces you, plate1 L and R turn away round "
                         "the temples, plate2 is round the side and out of sight. In the crown the saddle takes the "
                         "keystone's place.", 17, DIM)
    cy0 = crown_top + 96
    for i, d in enumerate(DESIGNS):
        cx0 = M + i * (cw + cgap)
        im = crowns[d]
        canvas[cy0:cy0 + im.shape[0], cx0:cx0 + im.shape[1]] = im
        T(cx0, cy0 + im.shape[0] + 8, d, 22, GOLD, "bold")
    T(M, SH - 34, "Made by band_covers_sheet.py from the band_<design>_<cover> maps and the cover STLs "
                  "(neither changed). \"Least wood under a cut\" is measured here the same way for all three: the outer "
                  "face less the cut, along the band's normal, down to the first inward-facing surface of the STL "
                  "(the lead groove's roof or the back).",
      14, DIM)

    # ---- matplotlib puts the text on
    plt.rcParams["font.family"] = ["Helvetica", "Arial", "DejaVu Sans"]
    dpi = 100
    fig = plt.figure(figsize=(SW / dpi, SH / dpi), dpi=dpi)
    fig.figimage(canvas, 0, 0, origin="upper")
    for (x, y, s, size, col, weight) in texts:
        fig.text(x / SW, 1.0 - y / SH, s, fontsize=size * 72.0 / dpi, color=col, weight=weight,
                 va="top", ha="left")
    out = os.path.join(args.out, OUT_NAME)
    fig.savefig(out, dpi=dpi, facecolor=np.array(BG) / 255.0)
    plt.close(fig)
    print("wrote", out, "(%d x %d)" % (SW, SH))


if __name__ == "__main__":
    main()
