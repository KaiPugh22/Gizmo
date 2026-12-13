"""
Checks one part's two programs, top then bottom, in a height map against the part as designed (real/, holes and
all): overcut, wood left, rapids into wood, T3's shank against wood (its flutes are 1.54), whether the part ends
held only by its tabs, and the same run again with the zero off by 0.5 (skill, 2026-12-06). README.md, "Checks".

    BLOCK1_LAYOUT=.../eye_back/<part>/layout.json ~/.local/share/crown-cad/bin/python -I eye_back_check.py <part> [suffix]
"""
import json, math, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
B1 = os.path.normpath(os.path.join(HERE, "..", "block1"))
sys.path.insert(0, B1)
import nc_sim as N                                   # noqa: E402
import numpy as np                                   # noqa: E402
from scipy.ndimage import minimum_filter, maximum_filter, label, distance_transform_edt   # noqa: E402

T3_FLUTE, T3_R = 1.54, 3.175 / 2
STICKOUT, NUT_R = 20.0, 10.0      # every bit sticks out 20; the collet nut taken as 20 across (crash review, 2026-12-08)


def simulate(lines, to_model, shift=(0.0, 0.0, 0.0), surf=None):
    """Cut the program into a fresh height map (setup frame, block top 0). Returns the map, the rapids that cut,
    and T3 moves whose shank meets wood."""
    surf = np.zeros((int(round(N.W / N.PX)), int(round(N.L / N.PX)))) if surf is None else surf
    pts, _, _ = N.moves(lines)
    dx, dy, dz = shift
    pts = [(None if p[0] is None else p[0] + dx, None if p[1] is None else p[1] + dy,
            None if p[2] is None else p[2] + dz, p[3], p[4]) for p in pts]
    N.RAPID_CUTS.clear()
    rub = []
    nut = [99.0, 0]                   # the least clearance under the collet nut, and moves under 1.0
    rn = int(math.ceil(NUT_R / N.PX))
    yn, xn = np.mgrid[-rn:rn + 1, -rn:rn + 1]
    ndisk = np.hypot(xn, yn) * N.PX <= NUT_R
    r = int(math.ceil((T3_R + 0.3) / N.PX))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    disk = np.hypot(xx, yy) * N.PX <= T3_R + 0.3
    run, tool = [], None
    def flush():
        if len(run) > 1:
            N.cut(surf, run, 0, to_model)
    for p in pts:
        if p[3] != tool:
            flush(); run, tool = ([run[-1]] if run else []), p[3]
        if p[0] is not None and p[2] < 3.0 - STICKOUT:      # only this deep can the nut come near the block's top
            flush(); run = run[-1:]
            mx, my = to_model(p[0], p[1]); ci, cj = int(mx / N.PX), int(my / N.PX)
            i0, i1, j0, j1 = max(0, ci - rn), min(surf.shape[0], ci + rn + 1), max(0, cj - rn), min(surf.shape[1], cj + rn + 1)
            if i0 < i1 and j0 < j1:
                win = surf[i0:i1, j0:j1][ndisk[i0 - ci + rn:i1 - ci + rn, j0 - cj + rn:j1 - cj + rn]]
                c = p[2] + STICKOUT - float(win.max())
                nut[0] = min(nut[0], c); nut[1] += c < 1.0
        if p[3] == 3 and p[0] is not None and p[2] < 0.5 and run:
            flush(); run = [run[-1]]
            mx, my = to_model(p[0], p[1]); ci, cj = int(mx / N.PX), int(my / N.PX)
            if r <= ci < surf.shape[0] - r and r <= cj < surf.shape[1] - r:
                sub = surf[ci - r:ci + r + 1, cj - r:cj + r + 1][disk]
                if np.any(sub > p[2] + T3_FLUTE + 0.05):
                    rub.append((round(p[0], 2), round(p[1], 2), round(p[2], 2), round(float(sub.max() - p[2] - T3_FLUTE), 2)))
        run.append(p)
    flush()
    simulate.nut = nut
    return surf, list(N.RAPID_CUTS), rub


def spots(mask, val, n=8, min_cells=4):
    lab, k = label(mask)
    out = []
    for i in range(1, k + 1):
        m = lab == i
        if m.sum() < min_cells:
            continue
        ii, jj = np.nonzero(m)
        out.append(dict(mm2=round(float(m.sum() * N.PX ** 2), 2), worst=round(float(val[m].max()), 3),
                        x=round(float(ii.mean() * N.PX), 1), y=round(float(jj.mean() * N.PX), 1)))
    return sorted(out, key=lambda s: -s["mm2"])[:n]


def main(part, suffix=""):
    name = "eye_back_" + part
    d = os.path.join(HERE, "nc", part)
    fa, fb = os.path.join(d, name + "_TOP%s.cnc" % suffix), os.path.join(d, name + "_BOTTOM_page%s.cnc" % suffix)
    A, B = open(fa).read().splitlines(), open(fb).read().splitlines()
    ops = json.load(open(os.path.join(HERE, part, "ops.json")))["ops"]
    N.LAY["parts_dir"] = os.path.join(HERE, part, "real")
    top, bot = N.envelopes()
    inside = np.isfinite(top)
    m_top, m_bot = (lambda x, y: (x, y)), N.bottom_xy
    s1, rapA, rubA = simulate(A, m_top)
    nutA = simulate.nut
    s2, rapB, rubB = simulate(B, m_bot)
    nutB = simulate.nut
    z_top, z_bot = N.T + s1, -s2
    top_ok = minimum_filter(np.where(inside, top, -1e9), size=5)     # a wall's own edge cell is not an overcut
    bot_ok = maximum_filter(np.where(inside, bot, 1e9), size=5)
    # where the programs cut on purpose past the model: the counterbores and the 5.9 nut pockets (README)
    X, Y = np.meshgrid((np.arange(s1.shape[0]) + 0.5) * N.PX, (np.arange(s1.shape[1]) + 0.5) * N.PX, indexing="ij")
    planned = np.zeros_like(inside)
    for o in ops:
        if o["kind"] in ("through", "nut"):
            planned |= np.hypot(X - o["x"], Y - o["y"]) <= (3.65 if o["kind"] == "nut" else 0.3)   # the 5.9 hex (README)
    g1 = inside & (z_top < top_ok - 0.05); g2 = inside & (z_bot > bot_ok + 0.05)
    rep = {"program": [os.path.basename(fa), os.path.basename(fb)]}
    for nm, g, err in (("from_top", g1, top_ok - z_top), ("from_bottom", g2, z_bot - bot_ok)):
        rep["overcut_" + nm] = dict(cells=int((g & ~planned).sum()), worst=round(float(np.max(np.where(g & ~planned, err, 0))), 3),
                                    spots=spots(g & ~planned, err))
        rep["planned_past_model_" + nm] = round(float(np.max(np.where(g & planned, err, 0))), 3)
    left = np.where(inside, np.minimum(np.nan_to_num(z_top - top, nan=0), np.nan_to_num(bot - z_bot, nan=0)), 0)
    lt = np.where(inside, z_top - top, 0); lb = np.where(inside, bot - z_bot, 0)
    rep["left_on_top_p95"] = round(float(np.percentile(lt[inside], 95)), 3)
    rep["left_below_p95"] = round(float(np.percentile(lb[inside], 95)), 3)
    rep["left_over_0.5_top"] = spots(inside & (lt > 0.5), lt)
    rep["left_over_0.5_below"] = spots(inside & (lb > 0.5), lb)
    # held only by the tabs: round the outline, how much of the waste is cut right through
    sil = inside
    dist = distance_transform_edt(~sil) * N.PX
    band = (dist > 0.3) & (dist < 1.5)
    through = z_top <= z_bot + 1e-6
    rep["outline_band_cut_through_pct"] = round(100.0 * float((band & through).sum()) / max(1, band.sum()), 1)
    lab, k = label(band & ~through)
    rep["outline_band_bridges"] = int(k)
    # the part's material: every cell inside must still have wood (no hole through the part that is not designed)
    hole_thru = sil & through & np.isfinite(top)
    rep["cut_through_inside_part_cells"] = int(hole_thru.sum())
    # every opening through the part cut right through (the part's own cells are judged above; openings are not part)
    from scipy.ndimage import binary_fill_holes, binary_erosion
    opening = binary_erosion(binary_fill_holes(sil) & ~sil, iterations=3)          # 0.3 in from each edge
    stuck = opening & (z_top > z_bot + 0.05)
    rep["openings_not_through_mm2"] = round(float(stuck.sum() * N.PX ** 2), 2)
    rep["openings_not_through"] = spots(stuck, z_top - z_bot)
    rep["rapids_into_wood"] = [len(rapA), len(rapB)]
    rep["t3_shank_rubs"] = [len(rubA), len(rubB)]
    rep["collet_nut_least_clearance"] = [round(nutA[0], 2), round(nutB[0], 2)]   # 99 = never deep enough to matter
    rep["collet_nut_moves_under_1mm"] = [int(nutA[1]), int(nutB[1])]
    # the zero off by 0.5
    audit = {}
    for lbl, sh in (("X+0.5", (0.5, 0, 0)), ("X-0.5", (-0.5, 0, 0)), ("Y+0.5", (0, 0.5, 0)), ("Y-0.5", (0, -0.5, 0)), ("Z-0.5", (0, 0, -0.5))):
        _, ra, ua = simulate(A, m_top, sh)
        _, rb, ub = simulate(B, m_bot, sh)
        bad = [c for c in ra + rb if c[4] > 0.1]
        audit[lbl] = dict(rapids_over_0_1=len(bad), worst_rapid=max([c[4] for c in ra + rb] or [0]), t3_rubs=len(ua) + len(ub),
                          worst=sorted(bad, key=lambda c: -c[4])[:3])
    rep["zero_off_audit"] = audit
    # time
    for f in (fa, fb):
        r = subprocess.run([sys.executable, "-I", os.path.join(B1, "nc_time.py"), f], capture_output=True, text=True)
        rep["time_" + os.path.basename(f)] = r.stdout.strip().splitlines()[-3:] if r.stdout else r.stderr[-300:]
    np.savez_compressed(os.path.join(d, name + "_sim%s.npz" % suffix), z_top=z_top, z_bot=z_bot, top=top, bot=bot)
    json.dump(rep, open(os.path.join(d, name + "_check%s.json" % suffix), "w"), indent=1)
    print(json.dumps(rep, indent=1, default=str))
    # a picture of what is left, both faces, depth shaded
    try:
        from PIL import Image
        def shade(z, lo, hi):
            a = np.clip((z - lo) / (hi - lo), 0, 1)
            return (np.stack([a * 0.8 + 0.1, a * 0.6 + 0.1, a * 0.4 + 0.1], -1) * 255).astype(np.uint8)
        im1 = shade(np.rot90(z_top), 0, N.T); im2 = shade(np.rot90(-z_bot[::-1, :]), -N.T, 0)
        img = np.concatenate([im1, np.full((im1.shape[0], 20, 3), 255, np.uint8), im2], axis=1)
        Image.fromarray(img).save(os.path.join(d, name + "_sim%s.png" % suffix))
    except Exception as e:
        print("picture skipped:", e)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "")
