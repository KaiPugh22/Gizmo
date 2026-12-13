"""
Checks the long covers' programs in block1's height map (0.1 mm), as wing_oak/oak_check.py does, with the star chart:
1_TOP.cnc, then BOTTOM_all_in_one.cnc (2a + 2b + 2c) turned like a page, compared with the covers as designed AND
with the engraved covers (hardware/cad/headband/stl/engraved/wood_plate1_*.stl, placed the same way). README.md,
"What was checked".

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/band_plate1/check.py      exits 1 on any problem

Writes nc/check.json, nc/sim.png and job/engraved/<cover>.stl (the engraved covers in the blank's frame).
"""
import json
import math
import os
import struct
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
JOB = os.path.join(HERE, "job")
OUT = os.path.join(HERE, "nc")
GIZMO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
ENGRAVED = os.path.join(GIZMO, "hardware", "cad", "headband", "stl", "engraved")
B1 = os.path.normpath(os.path.join(HERE, "..", "block1"))
EBD = os.path.normpath(os.path.join(HERE, "..", "eye_back"))
os.environ["BLOCK1_LAYOUT"] = os.path.join(JOB, "layout.json")
for p in (B1, EBD):
    sys.path.insert(0, p)

import numpy as np                                                   # noqa: E402
import nc_sim as N                                                   # noqa: E402
import eye_back_check as EC                                          # noqa: E402
from scipy.ndimage import minimum_filter, maximum_filter, label, distance_transform_edt, binary_erosion, binary_dilation, binary_fill_holes   # noqa: E402
sys.path.insert(0, HERE)


def place_engraved():
    """The engraved covers, from the headband's band frame into the blank's frame, as prep.py placed the plain ones."""
    d = os.path.join(JOB, "engraved")
    os.makedirs(d, exist_ok=True)
    for name, r in N.LAY["parts"].items():
        src = os.path.join(ENGRAVED, "wood_%s.stl" % name)
        V = N.stl_tris(src).reshape(-1, 3)
        R = np.array(r["frame_rows"]); c = np.array(r["centre_in_frame"])
        a = math.radians(r["rot_deg"])
        Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
        t = np.array([r["offset_xy"][0], r["offset_xy"][1], (r["z_top"] + r["z_bottom"]) / 2])
        P = (Rz @ ((R @ V.T).T - c).T).T + t
        T = P.reshape(-1, 3, 3).astype("<f4")
        rec = np.zeros(len(T), dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("x", "<u2")]))
        rec["v"] = T
        with open(os.path.join(d, name + ".stl"), "wb") as fh:
            fh.write(b"engraved cover, blank frame".ljust(80, b" ") + struct.pack("<I", len(T)) + rec.tobytes())
        lo, hi = P.min(0), P.max(0)
        assert abs(lo[2] - r["z_bottom"]) < 0.05 and abs(hi[2] - r["z_top"]) < 0.05, (name, lo, hi, r["z_bottom"], r["z_top"])
    return d


def held(z_top, z_bot, band, PN):
    """Is each cover joined to the frame by wood? z_top, z_bot: the blank's top and underside after the cuts so far."""
    mat = (z_top - z_bot) > 0.02
    lab, _ = label(mat)
    fr = lab[2, 2]
    out = {}
    for name, r in N.LAY["parts"].items():
        cx, cy = r["offset_xy"]
        i, j = int(cx / N.PX), int(cy / N.PX)
        win = lab[i - 30:i + 30, j - 30:j + 30]
        out[name] = "held" if fr and fr in set(np.unique(win[win > 0]).tolist()) else "FREE"
    sk = (z_top - z_bot)[band & mat]
    out["outline_skin_mm"] = dict(min=round(float(sk.min()), 3) if sk.size else 0.0, p50=round(float(np.median(sk)), 3) if sk.size else 0.0)
    return out


def stats(a, mask):
    v = a[mask]
    return dict(p50=round(float(np.percentile(v, 50)), 3), p95=round(float(np.percentile(v, 95)), 3),
                max=round(float(v.max()), 3), min=round(float(v.min()), 3), mm2_over_0_3=round(float((v > 0.3).sum() * N.PX ** 2), 1))


def main():
    fa = os.path.join(OUT, "1_TOP.cnc")
    fb = os.path.join(OUT, "BOTTOM_all_in_one.cnc")
    f2a, f2b, f2c = (os.path.join(OUT, n) for n in ("2a_BOTTOM_faces.cnc", "2b_BOTTOM_star_chart_T2.cnc", "2c_BOTTOM_outline_free.cnc"))
    A, B = open(fa).read().splitlines(), open(fb).read().splitlines()
    # the split files are the all-in-one, line for line
    parts_lines = [open(f).read().splitlines() for f in (f2a, f2b, f2c)]
    joined = [l for l in parts_lines[0] if l not in ("G28", "M30")] + [l for l in parts_lines[1] if l not in ("G28", "M30")] + parts_lines[2]
    import plate1_nc as PN
    joined, _ = PN.same_tool_loads(joined)               # the all-in-one skips the T2 load 2b makes on its own
    rep = dict(split_files_match_all_in_one=[l for l in joined if l.strip()] == [l for l in B if l.strip() and l not in ()])
    plain_top, plain_bot = N.envelopes()
    inside = np.isfinite(plain_top)
    N.LAY["parts_dir"] = place_engraved()
    eng_top, eng_bot = N.envelopes()
    m_top, m_bot = (lambda x, y: (x, y)), N.bottom_xy
    s1, rapA, rubA = EC.simulate(A, m_top); nutA = EC.simulate.nut
    s2, rapB, rubB = EC.simulate(B, m_bot); nutB = EC.simulate.nut
    z_top, z_bot = N.T + s1, -s2
    # held until 2c: 2a and 2b alone must leave every cover joined to the frame all round
    s2ab, _, _ = EC.simulate([l for l in parts_lines[0] + parts_lines[1] if l not in ("G28", "M30")], m_bot)
    sil = binary_fill_holes(inside)                           # the outer outline only: the bolt holes are through by design
    dist = distance_transform_edt(~sil) * N.PX
    band = (dist > 0.3) & (dist < 1.5)
    early = band & (z_top <= -s2ab + 1e-6)
    rep["outline_through_before_2c_pct"] = round(100.0 * float(early.sum()) / max(1, band.sum()), 2)
    rep["outline_through_before_2c_spots"] = EC.spots(early, np.ones_like(z_top))
    # held through 2c's outline too (review 2026-12-11): everything up to the free cut, then each cover must still be
    # joined to the frame by wood, with the skin under the top's slot about SKIN thick. Cutting only removes wood, so
    # held at the start of the free cut means held at every line before it.
    c2 = parts_lines[2]
    k_free = next(i for i, l in enumerate(c2) if l.startswith("(Free the covers"))
    pre = [l for l in parts_lines[0] + parts_lines[1] if l not in ("G28", "M30")] + c2[:k_free] + ["G0 Z20.0"]
    s_pre, _, _ = EC.simulate(pre, m_bot)
    rep["held_before_free_cut"] = held(z_top, -s_pre, band, PN)
    s_all, _, _ = EC.simulate(B, m_bot)
    rep["held_after_free_cut"] = held(z_top, -s_all, band, PN)
    # overcut against the engraved covers (the engraving is designed), and how much of the engraving is cut
    # judged against the plain covers (built fresh from headband.py, meshed to 0.005), and inside the star chart against
    # the engraved covers: the engraved meshes stand up to 0.09 proud of the plain ones in strips off the chart (README)
    top_ok = minimum_filter(np.where(inside, plain_top, -1e9), size=5)
    bot_ok = maximum_filter(np.where(inside, plain_bot, 1e9), size=5)
    g1 = inside & (z_top < top_ok - 0.05)
    # the star chart runs ENGRAVE_DEEPER under the drawn grooves, and so a little wider (30 deg V): allowed there
    groove_d = binary_dilation(inside & (eng_bot - plain_bot > 0.02), iterations=4)   # the V 0.3 deeper is 0.16 wider, plus the grid
    eng_ok = maximum_filter(np.where(inside, eng_bot, 1e9), size=5)
    bot_ok = np.where(groove_d, np.maximum(bot_ok, eng_ok) + PN.ENGRAVE_DEEPER, bot_ok)
    g2 = inside & (z_bot > bot_ok + 0.05)
    for nm, g, err in (("from_top", g1, top_ok - z_top), ("from_bottom", g2, z_bot - bot_ok)):
        rep["overcut_" + nm] = dict(cells=int(g.sum()), worst=round(float(np.max(np.where(g, err, 0))), 3), spots=EC.spots(g, err))
    core = binary_erosion(inside, iterations=4)               # 0.4 in from every edge: a wall's own cells are the grid
    def flat(z):
        zz = np.where(inside, z, np.nan)
        return (maximum_filter(np.nan_to_num(zz, nan=-1e3), size=5) - minimum_filter(np.nan_to_num(zz, nan=1e3), size=5)) < 0.3
    core_t, core_b = core & flat(plain_top), core & flat(plain_bot)
    rep["residual_backs_vs_mesh_mm"] = stats(np.where(inside, z_top - plain_top, 0), core_t)
    groove = core & (eng_bot - plain_bot > 0.15)               # the star chart as designed (deeper than 0.15 on the grid)
    flat_b = core_b & ~binary_dilation(groove, iterations=3)
    rep["residual_faces_vs_mesh_mm"] = stats(np.where(inside, plain_bot - z_bot, 0), flat_b)
    rep["left_over_0_3_backs"] = EC.spots(core_t & (z_top - plain_top > 0.3), z_top - plain_top)
    rep["left_over_0_3_faces"] = EC.spots(flat_b & (plain_bot - z_bot > 0.3), plain_bot - z_bot)
    np.savez_compressed(os.path.join(JOB, "sim.npz"), z_top=z_top, z_bot=z_bot, z_bot_before_2c=-s2ab, plain_top=plain_top,
                        plain_bot=plain_bot, eng_top=eng_top, eng_bot=eng_bot)
    if os.environ.get("CHECK_FAST"):
        print(json.dumps(rep, indent=1, default=str)); return dict(problems=["fast"])
    rep["star_chart"] = dict(designed_mm2=round(float(groove.sum() * N.PX ** 2), 1),
                             cut_to_within_0_1_mm2=round(float((groove & (z_bot >= eng_bot - 0.1)).sum() * N.PX ** 2), 1),
                             cut_any_mm2=round(float((core & (z_bot > plain_bot + 0.1)).sum() * N.PX ** 2), 1),
                             depth_into_face_p50=round(float(np.percentile((z_bot - plain_bot)[core & (z_bot > plain_bot + 0.1)], 50)), 3),
                             depth_into_face_max=round(float(np.max((z_bot - plain_bot)[core & (z_bot > plain_bot + 0.1)])), 3))
    through = z_top <= z_bot + 1e-6
    rep["outline_band_cut_through_pct"] = round(100.0 * float((band & through).sum()) / max(1, band.sum()), 2)
    lab, k = label(band & ~through)
    rep["outline_band_bridges"] = int(k)
    holes = json.load(open(N.LAY["holes_file"]))
    X, Y = np.meshgrid((np.arange(s1.shape[0]) + 0.5) * N.PX, (np.arange(s1.shape[1]) + 0.5) * N.PX, indexing="ij")
    hole_m = np.zeros_like(inside)
    for h in holes:
        hole_m |= np.hypot(X - h["x"], Y - h["y"]) <= 2.0
    rep["cut_through_inside_part_cells"] = int((binary_erosion(inside, iterations=2) & through & ~hole_m).sum())
    rep["bolt_holes_open"] = []
    for h in holes:
        d = [f.get("d") for f in h["faces"] if f["kind"] == "cyl"][0]
        m = np.hypot(X - h["x"], Y - h["y"]) <= d / 2 - 0.4
        rep["bolt_holes_open"].append(dict(part=h["part"], d=d, x=h["x"], y=h["y"], through_pct=round(100.0 * float((m & through).sum()) / max(1, m.sum()), 1)))
    rep["rapids_into_wood"] = [len(rapA), len(rapB)]
    rep["t3_shank_rubs"] = [len(rubA), len(rubB)]
    rep["collet_nut_least_clearance"] = [round(nutA[0], 2), round(nutB[0], 2)]
    audit = {}
    for lbl, sh in (("X+0.5", (0.5, 0, 0)), ("X-0.5", (-0.5, 0, 0)), ("Y+0.5", (0, 0.5, 0)), ("Y-0.5", (0, -0.5, 0)), ("Z-0.5", (0, 0, -0.5))):
        _, ra, ua = EC.simulate(A, m_top, sh)
        _, rb, ub = EC.simulate(B, m_bot, sh)
        bad = [c for c in ra + rb if c[4] > 0.1]
        audit[lbl] = dict(rapids_over_0_1=len(bad), worst_rapid=round(max([c[4] for c in ra + rb] or [0]), 3), t3_rubs=len(ua) + len(ub))
    rep["zero_off_audit"] = audit
    # comments (review, 2026-12-11): a bracket inside a comment ends it early on some readers and the rest of the line
    # is read as code, so every comment is one plain (...) at the end of its line
    import re
    nested = []
    for f in (fa, f2a, f2b, f2c, fb):
        for i, l in enumerate(open(f).read().splitlines(), 1):
            if ("(" in l or ")" in l) and not re.match(r"^[^()]*\([^()]*\)\s*$", l):
                nested.append("%s line %d" % (os.path.basename(f), i))
    rep["comments_with_a_bracket_inside"] = nested[:10]
    rep["times"] = {}
    for f in (fa, f2a, f2b, f2c):
        r = subprocess.run([sys.executable, "-I", os.path.join(B1, "nc_time.py"), f], capture_output=True, text=True)
        rep["times"][os.path.basename(f)] = r.stdout.strip().splitlines()[0] if r.stdout else r.stderr[-300:]
    rep["tool_changes"] = {os.path.basename(f): sum(1 for l in open(f) if "M6" in l and l.strip().startswith("T")) for f in (fa, f2a, f2b, f2c)}
    problems = []
    if not rep["split_files_match_all_in_one"]:
        problems.append("the split bottom files differ from the all-in-one")
    if any(v == "FREE" for k, v in rep["held_before_free_cut"].items() if k != "outline_skin_mm"):
        problems.append("a cover comes free before the free cut: %s" % rep["held_before_free_cut"])
    if rep["held_before_free_cut"]["outline_skin_mm"]["min"] < PN.SKIN - 0.5:   # 1.7 at the covers' ends: 2a's face cut (README)
        problems.append("skin under the slot only %s before the free cut" % rep["held_before_free_cut"]["outline_skin_mm"])
    if any(v == "held" for k, v in rep["held_after_free_cut"].items() if k != "outline_skin_mm"):
        problems.append("a cover still held after the free cut: %s" % rep["held_after_free_cut"])
    if rep["outline_through_before_2c_pct"] > 0.5:
        problems.append("covers already cut free before 2c: %.1f%%" % rep["outline_through_before_2c_pct"])
    for nm in ("from_top", "from_bottom"):
        if rep["overcut_" + nm]["cells"] and rep["overcut_" + nm]["worst"] > 0.1:
            problems.append("overcut %s: %d cells, worst %.2f" % (nm, rep["overcut_" + nm]["cells"], rep["overcut_" + nm]["worst"]))
    if rep["outline_band_cut_through_pct"] < 99.5 or rep["outline_band_bridges"]:
        problems.append("outline not through all round: %.1f%%, %d bridges" % (rep["outline_band_cut_through_pct"], rep["outline_band_bridges"]))
    if rep["cut_through_inside_part_cells"] > 20:
        problems.append("%d cells cut right through inside a cover" % rep["cut_through_inside_part_cells"])
    if any(h["through_pct"] < 95 and h["d"] >= 3.3 for h in rep["bolt_holes_open"]):
        problems.append("a bolt hole not through")
    if sum(rep["rapids_into_wood"]):
        problems.append("rapids into wood: %s" % rep["rapids_into_wood"])
    if sum(rep["t3_shank_rubs"]):
        problems.append("T3 shank rubs: %s" % rep["t3_shank_rubs"])
    if min(rep["collet_nut_least_clearance"]) < 1.0:
        problems.append("collet nut within %.2f of the wood" % min(rep["collet_nut_least_clearance"]))
    for lbl, a in audit.items():
        if a["rapids_over_0_1"] or a["t3_rubs"]:   # (the bracket rule is added just below this loop)
            problems.append("zero %s: %d rapids into wood, %d T3 rubs" % (lbl, a["rapids_over_0_1"], a["t3_rubs"]))
    if rep["comments_with_a_bracket_inside"]:
        problems.append("comments with a bracket inside: %s" % rep["comments_with_a_bracket_inside"])
    rep["problems"] = problems
    json.dump(rep, open(os.path.join(OUT, "check.json"), "w"), indent=1)
    from PIL import Image
    def shade(z, lo, hi):
        a = np.clip((z - lo) / (hi - lo), 0, 1)
        return (np.stack([a * 0.8 + 0.1, a * 0.6 + 0.1, a * 0.4 + 0.1], -1) * 255).astype(np.uint8)
    im1 = shade(np.rot90(z_top), 0, N.T)
    im2 = shade(np.rot90(-z_bot[::-1, :]), -N.T, 0)
    Image.fromarray(np.concatenate([im1, np.full((im1.shape[0], 20, 3), 255, np.uint8), im2], axis=1)).save(os.path.join(OUT, "sim.png"))
    print(json.dumps(rep, indent=1, default=str))
    return rep


if __name__ == "__main__":
    sys.exit(1 if main()["problems"] else 0)
