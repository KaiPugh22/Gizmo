"""
The two long band covers (plate1 R and L, the longer shape) on one oak blank: a top program (the backs), then the
whole blank turned over like a page, and the bottom side (the faces) in three files so the star chart can be skipped
without cutting it after the parts are free. Built on block1's pipeline the way block1/caps_72.py built the old
plate1 covers, with the holding of the newer oak jobs (tape plus clamps, no tabs: wing_oak). README.md beside this
file has the why of every choice.

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/band_plate1/prep.py [--stock X Y T]     first
    ~/.local/share/crown-cad/bin/python -I hardware/cnc/band_plate1/engrave.py                   then the star chart
    ~/.local/share/crown-cad/bin/python -I hardware/cnc/band_plate1/plate1_nc.py                 then this

Writes nc/1_TOP.cnc, nc/2a_BOTTOM_faces.cnc, nc/2b_BOTTOM_star_chart_T2.cnc, nc/2c_BOTTOM_outline_free.cnc,
nc/BOTTOM_all_in_one.cnc (2a + 2b + 2c, for checking and for one run) and nc/plate1.json.
"""
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
JOB = os.path.join(HERE, "job")
OUT = os.path.join(HERE, "nc")
B1 = os.path.normpath(os.path.join(HERE, "..", "block1"))
EBD = os.path.normpath(os.path.join(HERE, "..", "eye_back"))
os.environ["BLOCK1_LAYOUT"] = os.path.join(JOB, "layout.json")
for p in (B1, EBD):
    sys.path.insert(0, p)

REACH = 17.0                # T20's flutes below its tip (20 sticking out)
OVERLAP = 1.0               # each side's outline runs this far past the middle of the covers' thickness
FREE_STEP = 1.0             # the last 2 mm before the sides meet, in 1 mm steps (skill, 2026-12-04 "small steps only at cut-out")
FACE_T = 0.5                # faced off the top first
FACE_B = 0.5                # and off the bottom after the turn
LEVEL_TOP = 3.0             # roughing levels inside the outline: the backs (as caps_72: 4, 7, 9.56)
LEVEL_BOT = 1.5             # the faces: finer, so the one surface pass never meets more than 1.5 of terrace
ENGRAVE_DEEPER = 0.3        # the star chart 0.3 deeper than drawn, as the last plate1 covers (caps_72; skill 2026-12-04)
ENGRAVE_OVER = 0.3          # the chart's rapids stop this far over the faces' highest point
ENGRAVE_F, ENGRAVE_S, ENGRAVE_PLUNGE = 800, 12000, 300   # engrave_block1's: the hardwood engrave preset, feed down from 1000
SPOT_DEPTH, F_SPOT = 1.5, 100                           # T2 centre mark for a hole drilled by hand (skill, 2026-12-09)
CSK_STEP = 0.5              # T3 tip steps down the countersink cone
T3_FLUTE, T3_TIP_R = 1.54, 0.05
AIR_MIN = 0.05              # mm3 (wing_oak: block1's 0.5 dropped real passes)
MARK = "(=== FILE %s ===)"


def levels(depth, first, step):
    n = max(1, math.ceil((depth - first) / step - 1e-9))
    return [round(first + (depth - first) * (k + 1) / n, 3) for k in range(n)]


def countersink_moves(H, N, side, c, bot_env):
    """T3 (90 deg) on circles down the countersink's own cone, its 45 deg flank on the cone: tip at z_t (model), orbit
    rp = z_apex - z_t - tip radius. On these curved faces the rim spans about 2 mm of height, more than T3's 1.54 of
    flute, so the passes step from the cone's narrow end out toward the face; a pass is kept only if the shank (past
    the flute) stays 0.3 clear of the face round it (skill, 2026-12-06: never a cone bit deeper than its flutes)."""
    import numpy as np
    out, kept, dropped = [], [], []
    z_apex = c["z_narrow"] + c["r_hole"]                 # 45 deg: the cone meets the axis this far past the hole's mouth
    X, Y = np.meshgrid((np.arange(bot_env.shape[0]) + 0.5) * N.PX, (np.arange(bot_env.shape[1]) + 0.5) * N.PX, indexing="ij")
    z_t = c["z_narrow"] + 0.05
    while True:
        rp = z_apex - z_t - T3_TIP_R
        if rp < 0:
            break
        shank_z = z_t - T3_FLUTE                       # below this (toward the machine) the bit is a plain 3.175 shank
        near = np.hypot(X - c["x"], Y - c["y"]) <= rp + 3.175 / 2 + 0.3
        face = bot_env[near]
        face = face[np.isfinite(face)]
        ok = face.size == 0 or float(face.min()) > shank_z + 0.3
        (kept if ok else dropped).append(round(z_t, 3))
        if ok:
            x, y, zm = H.to_m(side, c["x"], c["y"], z_t)
            out += ["G0 X%.3f Y%.3f" % (x + rp, y), "G0 Z%.3f" % (zm - 1.0 if side == "top" else -c["z_face_low"] + 1.0),
                    "G1 Z%.3f F100" % zm, "G3 X%.3f Y%.3f I%.3f J0 F600" % (x + rp, y, -rp), "G0 Z%.3f" % (-c["z_face_low"] + 1.0)]
        if z_t <= c["z_face_low"] + 1e-6:
            break
        z_t = max(c["z_face_low"], z_t - CSK_STEP)
    return out, kept, dropped


def build():
    import numpy as np
    import holes_nc as H, ring_nc as RN, nc_sim as N, by_part_nc as BP, ocl_finish as OF
    import eye_back_nc as EB
    import front2 as F2
    OF.CACHE = os.path.join(JOB, "ocl_cache")
    W, L, T = N.W, N.L, N.T
    lay = N.LAY
    names = list(lay["parts"])
    os.makedirs(OUT, exist_ok=True)
    top_env, bot_env = N.envelopes()
    sil = np.isfinite(top_env)
    P = {n: RN.Part(n, top_env, bot_env) for n in names}
    order = RN.order({n: P[n].centre for n in P}, (0.0, 0.0))
    PL = [P[n] for n in order]
    z_lo = min(r["z_bottom"] for r in lay["parts"].values())
    z_hi = max(r["z_top"] for r in lay["parts"].values())
    zc = (z_lo + z_hi) / 2
    top_floor = zc - OVERLAP                       # model z the top's outline reaches
    meet = zc + OVERLAP                            # model z the bottom's outline reaches (from below)
    d_top = round(T - top_floor, 3)
    top_deep = round(T - float(np.nanmin(top_env)) + 0.1, 2)
    bot_deep = round(float(np.nanmax(bot_env)) + 0.1, 2)
    if max(d_top, top_deep) > REACH or meet > REACH:
        raise SystemExit("deeper than T20 reaches: top %.2f / %.2f, bottom %.2f" % (d_top, top_deep, meet))
    TOP_IN = levels(min(top_deep, REACH), FACE_T, LEVEL_TOP)
    TOP_OUT = sorted({round((FACE_T + d_top) / 2, 3), d_top})
    SK = round(meet - 2.0, 3)
    BOT_IN = levels(min(bot_deep, SK), FACE_B, LEVEL_BOT)
    BOT_OUT = [round((FACE_B + SK) / 2, 3), SK]
    FREE = [round(SK + FREE_STEP, 3), round(meet, 3)]
    print("covers z %.3f..%.3f, middle %.3f; top: inside %s, outline %s; bottom: inside %s, outline %s, free %s" % (
        z_lo, z_hi, zc, TOP_IN, TOP_OUT, BOT_IN, BOT_OUT, FREE))
    # ---------------------------------------------------------------- the holes
    drills, csks, skipped = H.plan()
    holes = json.load(open(lay["holes_file"]))
    bores, spots, cs = [], [], []
    for h in holes:
        cyl = [f for f in h["faces"] if f["kind"] == "cyl"]
        cone = [f for f in h["faces"] if f["kind"] == "cone"]
        d = cyl[0]["d"]
        z_top_m, z_bot_m = max(f["z1"] for f in h["faces"]), min(f["z0"] for f in h["faces"])
        if d >= EB.T20_BORE_MIN - 1e-6:
            bores.append(dict(what=h["part"], x=h["x"], y=h["y"], d=d, kind="through", z_top_mouth=cyl[0]["z1"], z_bot_mouth=z_bot_m))
        else:
            dr = [q for q in drills["bottom"] + drills["top"] if abs(q["x"] - h["x"]) < 0.3 and abs(q["y"] - h["y"]) < 0.3]
            side = "bottom" if any(q in drills["bottom"] for q in dr) else "top"
            spots.append(dict(what=h["part"], x=h["x"], y=h["y"], d=d, kind="spot", side=side, depth=round(z_top_m - z_bot_m, 2),
                              z_top_mouth=z_top_m, z_bot_mouth=z_bot_m))
        if cone:
            cs.append(dict(part=h["part"], x=h["x"], y=h["y"], r_hole=d / 2, z_narrow=cone[0]["z1"], z_face_low=cone[0]["z0"],
                           d_top=cone[0]["d_top"], half=cone[0].get("half_angle_deg")))
    if any(abs(c["half"] - 45.0) > 0.5 for c in cs if c["half"]):
        raise SystemExit("a countersink that is not 90 deg: %s" % [c["half"] for c in cs])
    spot_top = [s for s in spots if s["side"] == "top"]
    spot_bot = [s for s in spots if s["side"] == "bottom"]
    m_top, m_bot = (lambda x, y: (x, y)), N.bottom_xy
    z0 = np.zeros((int(round(W / N.PX)), int(round(L / N.PX))))
    fin_top, fin_bot = OF.sections(PL, "top"), OF.sections(PL, "bottom")
    boxes = "; ".join("%s at X%.0f..%.0f Y%.0f..%.0f" % ((n,) + tuple(round(v) for v in (lay["parts"][n]["box"][0], lay["parts"][n]["box"][2],
                                                                                       lay["parts"][n]["box"][1], lay["parts"][n]["box"][3]))) for n in names)
    hold_h = T - 1.0
    # ---------------------------------------------------------------- the top side: the backs
    def t20_bores(side):
        out, items = EB.t20_bores(H, side, bores)
        return out, items
    b_top, bt = t20_bores("top")
    tools_top = ["T20"] + (["T2"] if spot_top else []) + ["T20 again"]
    RN.surface_z = lambda side: -FACE_T if side == "top" else -FACE_B
    A = ["(LONG BAND COVERS plate1 R and L - 1 TOP SIDE: the backs. Blank %g x %g x %g, LONG SIDE ALONG Y. XY zero front-left corner, "
         "Z0 on the raw top. Tools: %s (%d tool loads))" % (W, L, T, ", ".join(tools_top), len(tools_top)),
         "(PARTS - %s; the covers' backs touch the faced top)" % boxes,
         "(HOLDING: X-Fasten tape under the whole blank on a flat board, plus clamps. The facing takes the cutter %.1f past the left and "
         "right faces and %.1f past the front and back at Z-0.5, so clamps and the L bracket within 6 mm of the blank must stand lower "
         "than %.1f over the bed; further out, below Z+9 (the collet nut). No tabs)" % (EB.FACE_SIDE, EB.FACE_END, hold_h),
         "(ORDER: face 0.5; per cover the back inside the outline, %s deep, and its 3D finish; the bolt holes bored with T20 from this side; "
         "%sthe outline LAST, %.2f deep, past the middle. THEN TURN THE BLANK OVER LIKE A PAGE and run 2a, 2b (the star chart, can be "
         "skipped), 2c)" % (TOP_IN[-1], "T2 marks for the 1.0 holes; " if spot_top else "", d_top)]
    A += BP.START + H.tool_block(20, 12000, "T20")[1:] + EB.facing_deep(W, L, -FACE_T, "Face the top 0.5, passes along Y past every edge")
    for n in order:
        A += RN.ring_section(P[n], "top", TOP_IN, TOP_IN, "Back, inside the outline", which="inside")
        A += fin_top[n]
    A += b_top + H.end_block()
    if spot_top:
        A += H.tool_block(2, 12000, "T2, the 30 deg V-bit: centre marks for the 1.0 holes, drill them by hand") + ["G0 Z15.0"]
        A += EB.spot_moves(H, "top", spot_top) + H.end_block()
    A += H.tool_block(20, 12000, "The outline last - T20, one bit wide, %.2f deep: past the covers' middle" % d_top)
    for n in order:
        A += F2.outline_sel(RN, P[n], "top", TOP_OUT, [TOP_OUT[-1]], "The outline, %.2f deep" % d_top, False)
    A += H.end_block() + ["G28", "M30", ""]
    # ---------------------------------------------------------------- the bottom side: the faces
    b_bot, bb = t20_bores("bottom")
    for hb in bb:
        ht = [q for q in bt if abs(q["x"] - hb["x"]) < 0.05 and abs(q["y"] - hb["y"]) < 0.05]
        if ht and hb.get("bored_to", hb["start"]) < ht[0].get("bored_to", ht[0]["start"]) + 0.5:
            raise SystemExit("hole at %.2f %.2f: the two bores do not meet" % (hb["x"], hb["y"]))
    csk_lines, csk_rep = [], []
    for c in cs:
        mv, kept, dropped = countersink_moves(H, N, "bottom", c, bot_env)
        csk_lines += ["(%s countersink at %.2f %.2f: T3 tip steps %s; dropped for the shank: %s)" % (c["part"], c["x"], c["y"], kept, dropped)] + mv
        csk_rep.append(dict(part=c["part"], x=c["x"], y=c["y"], tips_model_z=kept, dropped=dropped))
    eng = json.load(open(os.path.join(JOB, "engrave.json")))
    star = []
    for n in order:
        e = eng["covers"][n]
        star += ["(%s: the star chart, %d paths, %.1f deeper than drawn)" % (n, e["paths"], ENGRAVE_DEEPER)] + e["lines"] + ["G0 Z5.000"]
    tools_bot = ["T20"] + (["T3"] if cs else []) + (["T2"] if spot_bot else []) + ["T2 (2b)", "T20 (2c)"]
    FACED = T - FACE_T
    B = [MARK % "2a",
         "(LONG BAND COVERS - 2a BOTTOM SIDE, the faces. Turned over LIKE A PAGE: the front edge stays at the front, the RIGHT edge goes to the "
         "LEFT. Then run 2b (T2 star chart; skip it for plain covers) and 2c (T20 outline and free cut) WITHOUT moving the blank or re-zeroing)",
         "(Z0 ON THE TOP AS IT NOW SITS. XY zero: X on the left edge as it now sits, Y on the front edge. Built for the blank %.2f thick "
         "after the top's facing: measure it, and say if it is off by more than 0.2)" % FACED,
         "(HOLDING: tape under the whole blank, the faced back down on it, plus clamps LOW at the edges: the facing takes the cutter %.1f past "
         "the sides and %.1f past the front and back at Z-%.2f. No tabs: 2c's last cut frees the covers onto the tape. Tools in 2a: %s)"
         % (EB.FACE_SIDE, EB.FACE_END, FACE_B, ", ".join(tools_bot[:len(tools_bot) - 2])),
         "(ORDER: face %.2f; per cover the face inside the outline, %.2f deep, and its 3D finish; the bolt holes' other half (T20); T3 "
         "countersinks%s)" % (FACE_B, BOT_IN[-1], "; T2 marks for the 1.0 holes" if spot_bot else "")]
    B += BP.START + H.tool_block(20, 12000, "T20")[1:] + EB.facing_deep(W, L, -FACE_B, "Face this side %.2f, passes along Y past every edge" % FACE_B)
    for n in order:
        B += RN.ring_section(P[n], "bottom", BOT_IN, BOT_IN, "Face, inside the outline", z_start=FACE_B, which="inside")
        B += fin_bot[n]
    B += b_bot + H.end_block()
    if csk_lines:
        B += H.tool_block(3, 10000, "T3, the 90 deg chamfer: the countersinks, circles down the cone") + ["G0 Z15.0"] + csk_lines + H.end_block()
    if spot_bot:
        B += H.tool_block(2, 12000, "T2, the 30 deg V-bit: centre marks for the 1.0 holes, drill them by hand") + ["G0 Z15.0"]
        B += EB.spot_moves(H, "bottom", spot_bot) + H.end_block()
    B += [MARK % "2b",
          "(LONG BAND COVERS - 2b BOTTOM SIDE: THE STAR CHART, T2 only. Can be skipped. Same blank, same zero as 2a: do not move it)",
          "(Z0 on the top as it sits, as 2a. The grooves are 0.5 to 0.9 deep: the T2 tip length is measured at the tool change, as usual)"]
    B += BP.START + H.tool_block(2, ENGRAVE_S, "Star chart - T2, %.1f deeper than drawn" % ENGRAVE_DEEPER) + ["G0 Z5.000"] + star + H.end_block()
    B += [MARK % "2c",
          "(LONG BAND COVERS - 2c BOTTOM SIDE: THE OUTLINE AND THE FREE CUT, T20. Same blank, same zero as 2a. The last level frees both "
          "covers onto the tape: no tabs)",
          "(Z0 on the top as it sits, as 2a)"]
    B += BP.START + H.tool_block(20, 12000, "The outline last, %.2f deep (2 mm left), then free the covers - T20" % SK)
    for n in order:
        B += F2.outline_sel(RN, P[n], "bottom", BOT_OUT, [BOT_OUT[-1]], "The outline, part by part", False, z_start=FACE_B)
    B += RN.through_section(PL, "bottom", FREE, FREE, SK, "Free the covers - the very last cut, 1 mm steps until the two sides meet; the tape holds them")
    B += H.end_block() + ["G28", "M30", ""]
    # ---------------------------------------------------------------- air, links, entries, travel (as wing_oak)
    A, airA = H.drop_air(A, m_top, z0.copy(), min_mm3=AIR_MIN)
    B, airB = H.drop_air(B, m_bot, z0.copy(), min_mm3=AIR_MIN)
    H.LIFT_OVER = EB.CLEAR
    A, la, sa = H.relink(A, m_top, z0.copy(), margin=EB.CLEAR)
    B, lb, sb = H.relink(B, m_bot, z0.copy(), margin=EB.CLEAR)
    A = EB.clear_entries(A, -FACE_T)
    B = EB.clear_entries(B, -FACE_B)
    plA, otA, slA = H.analyse(A, m_top, surf=z0)
    A = H.make_safe(A, plA, otA, slA)
    plB, otB, slB = H.analyse(B, m_bot, surf=z0)
    B = H.make_safe(B, plB, otB, slB)
    A = EB.high_after_tool_change(A)
    B = EB.high_after_tool_change(B)
    H.check_travel(A, "1_TOP")
    H.Z_BOTTOM = -(REACH + FACE_B + 0.05)
    H.check_travel(B, "BOTTOM")
    fa = os.path.join(OUT, "1_TOP.cnc")
    fb = os.path.join(OUT, "BOTTOM_all_in_one.cnc")
    open(fa, "w").write("\n".join(A) + "\n")
    open(fb, "w").write("\n".join([l for l in B if not l.startswith("(=== FILE")]) + "\n")
    rep = dict(blank=[W, L, T], parts=names, order=order, covers_z=[z_lo, z_hi], middle=zc, top_inside=TOP_IN, top_outline=TOP_OUT,
               bottom_inside=BOT_IN, bottom_outline=BOT_OUT, free=FREE, faced_bottom=FACE_B, built_for_thickness_after_facing=FACED,
               bores=[dict(part=b["part"], x=b["x"], y=b["y"], d=b["d"]) for b in bt], spots=spots, countersinks=csk_rep,
               rapids_into_wood=[len(otA), len(otB)], air_dropped=[airA, airB], links_lowered=[la, lb], tool_loads_top=tools_top,
               tool_loads_bottom=tools_bot, holes_neither_side_reaches=skipped)
    # every program through feed_by_load (skill, 2026-12-06): F words only; the bottom as one, so 2b and 2c know what 2a cut
    for f, side in ((fa, "top"), (fb, "bottom")):
        r = subprocess.run([sys.executable, "-I", os.path.join(B1, "feed_by_load.py"), f, "--side", side, "--out", f],
                           capture_output=True, text=True, env=dict(os.environ))
        rep["feed_by_load_" + side] = (r.stdout.strip().splitlines() or [r.stderr.strip()[-300:]])[-1]
        if r.returncode:
            raise SystemExit("feed_by_load failed on %s: %s" % (f, r.stderr[-500:]))
    # split the bottom at the file marks: the same lines (feeds included) as the all-in-one
    allb = open(fb).read().splitlines()
    marked = [l for l in B]
    body = [l for l in marked if not l.startswith("(=== FILE")]
    assert len(body) == len(allb)
    cut, k = {}, 0
    cur = None
    for l in marked:
        if l.startswith("(=== FILE"):
            cur = l[10:12]
            cut[cur] = []
            continue
        cut[cur].append(allb[k]); k += 1
    names_out = {"2a": "2a_BOTTOM_faces.cnc", "2b": "2b_BOTTOM_star_chart_T2.cnc", "2c": "2c_BOTTOM_outline_free.cnc"}
    for key, lines in cut.items():
        if key != "2c":
            lines = lines + ["G28", "M30", ""]
        H.check_travel(lines, key)
        open(os.path.join(OUT, names_out[key]), "w").write("\n".join(lines).rstrip("\n") + "\n")
    rep["files"] = ["1_TOP.cnc"] + [names_out[k] for k in ("2a", "2b", "2c")] + ["BOTTOM_all_in_one.cnc"]
    json.dump(rep, open(os.path.join(OUT, "plate1.json"), "w"), indent=1)
    print(json.dumps(rep, indent=1, default=str))


if __name__ == "__main__":
    build()
