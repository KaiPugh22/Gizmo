"""One sheet of the star chart without a border (Kai's pick, 2026-12-02):
the four R covers hill-shaded on their own outlines and the long band from
the front of the crown. It reads the band_stars maps and the cover STLs and
changes neither; the drawing and the wood-left measure are
band_covers_sheet.py's own, imported. Run:

    ~/.local/share/crown-gaze-venv/bin/python -I -B graphics/engravings/band_stars_sheet.py [--out DIR]

Writes band_stars_borderless_sheet.png next to this file. README.md,
"Band covers: stars", says what is on it.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)                     # python -I leaves this folder off the path
import band_covers_sheet as S                # noqa: E402  (also puts matplotlib on Agg)
import matplotlib.pyplot as plt              # noqa: E402

OUT_NAME = "band_stars_borderless_sheet.png"
SC_CROWN = 9.0                               # px/mm, the long band from the front


def cover_size(cv):
    """The cover's own length along its outer face and its height, mm, from the STL."""
    P = cv["V"].reshape(-1, 3)
    t, _w = S.foot(P[:, 0], P[:, 1])
    s = S.s_of(t)
    return float(s.max() - s.min()), float(P[:, 2].max() - P[:, 2].min())


def skin_left_all(cv, D):
    """skin_left with every surface that faces the head at all counted, not
    only those facing it by more than 0.3: the steep walls at the ends of the
    pockets in the back count too (README, "Band covers: stars", "Skin")."""
    P = cv["V"].reshape(-1, 3)
    t, w = S.foot(P[:, 0], P[:, 1])
    t, w = t.reshape(-1, 3), w.reshape(-1, 3)
    cx = (cv["X0"] - S.s_of(t)) / S.PX - 0.5
    cy = (cv["yt"] - cv["V"][:, :, 2]) / S.PX - 0.5
    _, _, Nx, Ny = S._ell(t.mean(1))
    dot = cv["nrm"][:, 0] * Nx + cv["nrm"][:, 1] * Ny
    inn = dot < -0.01
    h_in = S.raster(cx[inn], cy[inn], w[inn], cv["nx"], cv["ny"])
    cut = cv["face"] & (D > 0.02)
    blind = int((cut & ~np.isfinite(h_in)).sum())
    return float((cv["h_out"] - D - h_in)[cut & np.isfinite(h_in)].min()), blind


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=HERE)
    args = ap.parse_args()

    names = sorted(set(S.ROW_COVERS) | set(S.LONG_BAND))
    covers = {c: S.load_cover(c) for c in names}
    ref = {c: np.asarray(Image.open(os.path.join(HERE, "band_rays_%s_mask.png" % c))) > 127 for c in names}
    depth, info, rows = {}, {}, {}
    for c in names:
        D, inf = S.design_depth("stars", covers[c], ref[c])
        off = np.array(inf["off_px"]) - np.array(inf["guess_px"])
        assert inf["iou"] > 0.95 and np.abs(off).max() <= 1.0, (c, inf["iou"], inf["off_px"], inf["guess_px"])
        depth[c], info[c] = D, inf
        L, Hh = cover_size(covers[c])
        old = S.skin_left(covers[c], D)
        new, blind = skin_left_all(covers[c], D)
        rows[c] = dict(size=(L, Hh), deepest=float(D.max()), left=min(old, new), left_old=old, left_all=new,
                       ok=inf["json"]["checks"]["all_pass"], minutes=inf["json"]["cut_time_min"])
        print("%-15s mask IoU %.4f  %.1f x %.1f mm  deepest %.2f  least wood left %.3f as on 12-01, %.3f with every "
              "inward surface (%d cut px with none found); the map's own check %.3f  %s" % (
                  c, inf["iou"], L, Hh, rows[c]["deepest"], old, new, blind, inf["json"]["checks"]["least_wood_left_mm"],
                  "pass" if rows[c]["ok"] else "FAIL"))

    # ---- the detail tiles, 12 px/mm, as the 2026-12-01 sheet
    tiles = {}
    for c in S.ROW_COVERS:
        cv = covers[c]
        im = Image.fromarray(S.shade_flat(cv, depth[c]))
        tiles[c] = np.asarray(im.resize((int(round(cv["nx"] * S.PX * S.SC_ROW)), int(round(cv["ny"] * S.PX * S.SC_ROW))),
                                        Image.LANCZOS))

    # ---- the long band from the front
    band_V = S.read_stl(os.path.join(S.STL_DIR, "band.stl"))
    lb = [covers[c] for c in S.LONG_BAND]
    allP = np.concatenate([band_V.reshape(-1, 3)] + [cv["V"].reshape(-1, 3) for cv in lb])
    ss = 2
    U, Vv = S.View(1.0, (0, 0), (1, 1)).uv(allP)
    view = S.View(1.0 / (SC_CROWN * ss), (U.min() - 2, Vv.min() - 2), (U.max() + 2, Vv.max() + 2))
    base_img, base_z = S.base_render(view, lb, band_V)
    crown = np.clip(S.down(S.splat_faces(view, base_img, base_z, lb, [depth[c] for c in S.LONG_BAND]), ss), 0, 255)
    m = np.abs(crown - np.array(S.BG, float)).sum(2) > 6
    r, cc = np.nonzero(m)
    crown = crown[max(r.min() - 4, 0):r.max() + 5, max(cc.min() - 4, 0):cc.max() + 5].astype(np.uint8)

    # ---- layout, in pixels
    M, GAP_MM, SPLIT_MM = 44, 5.0, 14.0
    z_top = max(covers[c]["yt"] for c in S.ROW_COVERS)
    z_bot = min(covers[c]["yt"] - covers[c]["ny"] * S.PX for c in S.ROW_COVERS)
    tile_h = int(round((z_top - z_bot) * S.SC_ROW))
    xs, x = {}, M
    for c in S.ROW_COVERS:
        if c == "plate1_short_R":
            x += int(round((SPLIT_MM - GAP_MM) * S.SC_ROW))
        xs[c] = x
        x += tiles[c].shape[1] + int(round(GAP_MM * S.SC_ROW))
    SW = max(x - int(round(GAP_MM * S.SC_ROW)) + M, crown.shape[1] + 2 * M)
    top = 150
    ty = top + 30
    table_y = ty + tile_h + 44
    crown_y = table_y + 4 * 30 + 60
    SH = crown_y + 44 + crown.shape[0] + 70

    canvas = np.zeros((SH, SW, 3), np.uint8)
    canvas[:] = S.BG
    texts = []

    def T(x, y, s, size, col=S.INK, weight="normal"):
        texts.append((x, y, s, size, col, weight))

    T(M, 30, "Band covers: the star chart without a border", 36, S.GOLD)
    T(M, 84, "No frame, no beads, no ticks round the bolts: the constellations, the chords between them, a four-point star "
             "over each bolt and the small stars, out to the edge of the area the rules leave clear.", 19, S.DIM)
    T(M, 112, "The R covers unrolled and seen from outside (forehead end on the right), the keystone from the front, hill-shaded "
              "on each cover's own outline, 12 px/mm. The long groove near the bottom is the fabric kerf, already in the cover, "
              "not engraving. Nothing is cut yet.", 19, S.DIM)
    T(xs["plate2_R"], ty - 26, "long band, back  →  forehead centre", 15, S.DIM)
    T(xs["plate1_short_R"], ty - 26, "short band", 15, S.DIM)
    for c in S.ROW_COVERS:
        t = tiles[c]
        yy = ty + int(round((z_top - covers[c]["yt"]) * S.SC_ROW))
        canvas[yy:yy + t.shape[0], xs[c]:xs[c] + t.shape[1]] = t
        T(xs[c], ty + tile_h + 6, c, 17, S.INK)
    xm = xs["plate1_short_R"] - int(round(SPLIT_MM / 2 * S.SC_ROW))
    canvas[ty:ty + tile_h, xm:xm + 2] = (60, 62, 70)
    cols = (M, M + 200, M + 400, M + 640)
    for i, c in enumerate(S.ROW_COVERS):
        R = rows[c]
        y = table_y + i * 30
        T(cols[0], y, c, 19, S.INK)
        T(cols[1], y, "%.1f × %.1f mm" % R["size"], 19, S.INK)
        T(cols[2], y, "deepest cut %.2f mm" % R["deepest"], 19, S.INK)
        T(cols[3], y, "least wood left under a cut %.2f mm (1.2 needed)" % round(R["left"], 3), 19,   # as the preview: 3 places, then 2
          S.INK if R["left"] >= 1.2 - 1e-9 else S.RED)
    T(M, crown_y, "The long band from the front of the crown, %d° above, at %.0f px/mm: plate2 R, plate1 R, the keystone, "
                  "plate1 L, plate2 L (the wearer's right on the left; plate2 is seen edge on), from hardware/cad/headband/stl/ "
                  "with the new maps on the flat faces." % (S.ELEV, SC_CROWN),
      21, S.GOLD)
    cy0 = crown_y + 44
    cx0 = (SW - crown.shape[1]) // 2
    canvas[cy0:cy0 + crown.shape[0], cx0:cx0 + crown.shape[1]] = crown
    T(M, SH - 40, "Made by band_stars_sheet.py from the band_stars maps and the cover STLs (neither changed). Size is the cover's "
                  "length along its outer face by its height (each depth map adds 0.5 on every side). Least wood left is measured as on the 2026-12-01 sheet (the outer face "
                  "less the cut, along the band's normal, down to the first inward-facing surface of the STL), and again counting the "
                  "steep walls at the ends of the pockets in the back; the lower is shown.", 14, S.DIM)

    plt.rcParams["font.family"] = ["Helvetica", "Arial", "DejaVu Sans"]
    dpi = 100
    fig = plt.figure(figsize=(SW / dpi, SH / dpi), dpi=dpi)
    fig.figimage(canvas, 0, 0, origin="upper")
    for (x, y, s, size, col, weight) in texts:
        fig.text(x / SW, 1.0 - y / SH, s, fontsize=size * 72.0 / dpi, color=col, weight=weight, va="top", ha="left")
    out = os.path.join(args.out, OUT_NAME)
    fig.savefig(out, dpi=dpi, facecolor=np.array(S.BG) / 255.0)
    plt.close(fig)
    print("wrote", out, "(%d x %d)" % (SW, SH))
    json.dump({c: dict(size_mm=[round(v, 1) for v in rows[c]["size"]], deepest_mm=round(rows[c]["deepest"], 3),
                       least_wood_left_mm=round(rows[c]["left"], 3), as_on_12_01=round(rows[c]["left_old"], 3),
                       every_inward_surface=round(rows[c]["left_all"], 3)) for c in names},
              sys.stdout, indent=None)
    print()


if __name__ == "__main__":
    main()
