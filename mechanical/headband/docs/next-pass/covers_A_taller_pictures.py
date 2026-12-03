"""The taller band covers A against A as first built: covers_A_taller_2026-12-01.png.

Top: the crown from the front, three-quarter from the wearer's right and from
the wearer's right side, with the master's hub covers (shape A) and the long
band, A as first built on the left and the taller A on the right. Drawn the
way covers_A_pictures.py draws it (master/tools/cap_shapes.py imported read
only; in the crown the saddle replaces the keystone, so it shows plate1 and
plate2). Then one row per cover (the _R side; _L is its mirror): A as first
built face-on, the taller A face-on with the first one's outline dashed over
it, and the taller A from three-quarters above. Face-on is from outside along
the cover's milling axis. Dotted levels: the top line, z 11.7, and each
outline's peak. docs/next-pass.md, "Built 2026-12-01: taller band covers".

Needs matplotlib, scipy and PIL, so the gaze venv:
    ~/.local/share/crown-gaze-venv/bin/python -I covers_A_taller_pictures.py [--a DIR] [--before DIR] [--out PNG]
"""
import argparse
import importlib.util
import io
import math
import os
import struct
import sys

sys.dont_write_bytecode = True
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PolyCollection
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
STL = os.path.normpath(os.path.join(HERE, "..", "..", "stl"))
CAPS_PY = os.path.normpath(os.path.join(HERE, "..", "..", "..", "master", "tools", "cap_shapes.py"))
ap = argparse.ArgumentParser()
ap.add_argument("--a", default=STL, help="the taller A cover STLs")
ap.add_argument("--before", default=os.path.join(STL, "before_cover_A_taller"), help="A as first built")
ap.add_argument("--out", default=os.path.join(HERE, "covers_A_taller_2026-12-01.png"))
ARGS = ap.parse_args()

sp = importlib.util.spec_from_file_location("cap_shapes_readonly", CAPS_PY)
cs = importlib.util.module_from_spec(sp)
sp.loader.exec_module(cs)          # read only: its main() is not run
HB = cs.HB                         # headband.py, exec'd headless by cap_shapes

ROWS = [("keystone", "wood_keystone.stl"), ("plate1", "wood_plate1_R.stl"),
        ("plate2", "wood_plate2_R.stl"), ("plate1_short", "wood_plate1_short_R.stl")]
OAK = np.array([0.80, 0.60, 0.38])
TOP = HB["BAND_H"] / 2 + HB["WOOD_GAP"] + HB["WOOD_FLANGE_T"]


def load(path):
    data = open(path, "rb").read()
    n = struct.unpack("<I", data[80:84])[0]
    rec = np.frombuffer(data[84:84 + 50 * n], dtype=np.dtype(
        [("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return rec["v"].astype(float)


# --- the crown -------------------------------------------------------------
BAND = load(os.path.join(STL, "band_v3_long.stl"))


def crown(stl_dir, u0, u1, z0, z1, px, az, hub):
    v = cs.scene_base(u0, u1, z0, z1, px, az)
    cs.put_mesh(v, (BAND.reshape(-1, 3), np.arange(len(BAND) * 3).reshape(-1, 3)), cs.COL["band"], frame="band")
    cs.put_solid(v, *hub, cs.OAK, mirror=True)
    for f in ("wood_plate1_R.stl", "wood_plate1_L.stl", "wood_plate2_R.stl", "wood_plate2_L.stl"):
        T = load(os.path.join(stl_dir, f))
        cs.put_mesh(v, (T.reshape(-1, 3), np.arange(len(T) * 3).reshape(-1, 3)), cs.OAK, frame="band")
    return cs.trim(v.image(), 4)


hub = cs.hub_body("A", cs.DIALS, 0.1, engrave=True)[:4]
views = []
for (u0, u1, z0, z1, px, az, what) in ((-96.0, 96.0, -34.0, 26.0, 0.1, 0.0, "from the front"),
                                       (-25.0, 120.0, -26.0, 28.0, 0.12, 58.0, "three-quarter, from the wearer's right"),
                                       (-76.0, 132.0, -26.0, 30.0, 0.12, 90.0, "from the wearer's right side")):
    for tag, d in (("A as first built", ARGS.before), ("A taller by 2 mm", ARGS.a)):
        views.append(("crown %s - band covers %s, hub covers A" % (what, tag), crown(d, u0, u1, z0, z1, px, az, hub)))
        print("crown", what, tag)


# --- each cover --------------------------------------------------------------
def render(ax, T, R, light=(0.35, 0.55, 0.75)):
    """Painter's-algorithm render; R's rows are screen x, screen y, toward the viewer."""
    V = T @ R.T
    nrm = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1), 1e-12)[:, None]
    front = nrm[:, 2] > 0
    V, nrm = V[front], nrm[front]
    Lv = np.array(light) / np.linalg.norm(light)
    shade = 0.30 + 0.70 * np.clip(nrm @ Lv, 0, 1)
    order = np.argsort(V[:, :, 2].mean(1))
    col = np.clip(OAK[None, :] * shade[order, None] + 0.06, 0, 1)
    ax.add_collection(PolyCollection(V[order][:, :, :2], facecolors=col, edgecolors=col, linewidths=0.15))
    lo, hi = V[:, :, :2].reshape(-1, 2).min(0), V[:, :, :2].reshape(-1, 2).max(0)
    return lo, hi


def outside_view(e, d, sgn=+1):
    v = np.array([d[0], d[1], 0.0]) * sgn
    sx = np.cross([0.0, 0.0, 1.0], v)
    return np.array([sx, [0.0, 0.0, 1.0], v]), float(sx[0] * e[0] + sx[1] * e[1])


def three_quarter(e, d, az=-35.0, el=28.0):
    x, y, v = np.array([e[0], e[1], 0.0]), np.array([0.0, 0.0, 1.0]), np.array([d[0], d[1], 0.0])
    a, b = math.radians(az), math.radians(el)
    view = math.cos(b) * (math.cos(a) * v + math.sin(a) * x) + math.sin(b) * y
    sx = np.cross(y, view)
    sx /= np.linalg.norm(sx)
    sy = np.cross(view, sx)
    return np.array([sx, sy, view])


def silhouette_loops(T, e, h=0.05):
    """The outline seen along d (holes filled), as (u, z) loops."""
    U = T[:, :, 0] * e[0] + T[:, :, 1] * e[1]
    Z = T[:, :, 2]
    u0, z0 = U.min() - 2.0, Z.min() - 2.0
    img = Image.new("L", (int((U.max() - u0 + 2) / h) + 1, int((Z.max() - z0 + 2) / h) + 1), 0)
    dr = ImageDraw.Draw(img)
    for uu, zz in zip((U - u0) / h, (Z - z0) / h):
        dr.polygon(list(zip(uu, zz)), fill=1)
    m = ndi.binary_fill_holes(np.asarray(img, bool).T).astype(float)
    fig_ = plt.figure()
    cs_ = plt.contour(u0 + (np.arange(m.shape[0]) + 0.5) * h, z0 + (np.arange(m.shape[1]) + 0.5) * h, m.T, [0.5])
    loops = [p for p in cs_.allsegs[0]]
    plt.close(fig_)
    return loops


n_cov = len(ROWS)
fig = plt.figure(figsize=(24, 4.1 * n_cov))
gs = fig.add_gridspec(n_cov, 6)
for r, (nm, fn) in enumerate(ROWS):
    t0, t1, ts = next((a, b, c) for keep in (True, False) for a, b, c, n_, _m in HB["wood_covers"](keep)
                      if n_ + ("" if keep or nm == "keystone" else "_short") == nm)
    e, d = HB["cover_axes"](t0, t1)
    TA, TB = load(os.path.join(ARGS.a, fn)), load(os.path.join(ARGS.before, fn))
    R_out, sgn = outside_view(e, d)
    peak = {k: float(T[:, :, 2].max()) for k, T in (("A", TA), ("B", TB))}
    for c, (label, T, Rm) in enumerate((("A as first built, face-on (rise %.2f, peak z %.2f)"
                                         % (peak["B"] - TOP, peak["B"]), TB, R_out),
                                        ("taller, face-on, first A dashed (rise %.2f, peak z %.2f)"
                                         % (peak["A"] - TOP, peak["A"]), TA, R_out),
                                        ("taller, three-quarter", TA, three_quarter(e, d)))):
        ax = fig.add_subplot(gs[r, c * 2:c * 2 + 2])
        lo, hi = render(ax, T, Rm)
        if c < 2:
            if c == 1:
                for P in silhouette_loops(TB, e):
                    ax.plot(sgn * P[:, 0], P[:, 1], color="#1f4e79", lw=0.9, ls="--")
            for z, col in ((TOP, "0.55"), (peak["B"], "#1f4e79"), (peak["A"], "#8b2500")):
                ax.plot([lo[0] - 1.0, hi[0] + 1.0], [z, z], color=col, lw=0.9, ls=":", zorder=5)
            lo, hi = lo - [1.0, 1.0], np.maximum(hi, [hi[0], 18.0]) + [1.0, 1.0]
        ax.set_xlim(lo[0] - 1, hi[0] + 1)
        ax.set_ylim(lo[1] - 1, hi[1] + 1)
        ax.set_aspect("equal")
        ax.set_title("%s - %s" % (nm, label), fontsize=10)
        ax.set_axis_off()
fig.suptitle("Each cover (_R; _L is the mirror) seen face-on along its milling axis (u along the chord, band z up),"
             " A as first built then the taller A over its dashed outline, then the taller A three-quarter."
             " Dotted levels: grey the top line z %.1f, blue the first peak, red the taller peak." % TOP,
             fontsize=12)
fig.tight_layout(rect=(0, 0, 1, 0.97))
buf = io.BytesIO()
fig.savefig(buf, dpi=100)
buf.seek(0)
covers_im = Image.open(buf).convert("RGB")

# the crown block: one row per view, first A left and taller A right, each captioned
W = covers_im.width
rows = []
for k in range(0, len(views), 2):
    half = (W - 16) // 2
    pair = [cs.caption(im.resize((half, int(im.height * half / im.width)), Image.LANCZOS), t, size=19)
            for t, im in views[k:k + 2]]
    rows.append(cs.side_by_side(pair, gap=16))
head = Image.new("RGB", (W, 64), cs.PAPER)
ImageDraw.Draw(head).text((14, 8), "Taller band covers A (2026-12-01): the crown with the master's hub covers A,"
                          " A as first built on the left and 2 mm taller on the right (plate1 and plate2;"
                          " the saddle replaces the keystone)", font=cs.font(22), fill=(235, 220, 170))
crown_im = cs.stacked([head] + rows, gap=8)
out = Image.new("RGB", (W, crown_im.height + covers_im.height), (255, 255, 255))
out.paste(crown_im, (0, 0))
out.paste(covers_im, (0, crown_im.height))
out.save(ARGS.out)
print("wrote", ARGS.out, out.size)
