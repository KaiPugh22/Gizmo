"""
The eye's wooden front again, on a fresh offcut, as one complete top and one complete bottom program,
turned over like a page between them, built with everything learnt on the first front and the caps
(README.md, "The front again: front2.py"):

- Z0 on the top of the stock, both sides (Kai: "change that back"; caps_72.py's bed zero dropped). The
  bottom is built for the block's thickness after the top's facing, so measure it.
- The block wide enough that the slot stays inside it (the first front's broke out of both side faces
  and hit a clamp): at least 115 across X.
- The bore and its edge are cut early on each side (inner contours with the carving); only the outside
  outline waits for the end. The bore's two halves meet in the middle with 1 mm of overlap, so the
  compression bit's down-cut flutes cut both faces (SKILL.md, 2026-12-06).
- Thin tabs, 1.0, centred in the wall, only where the wall spans them, both sides cutting down to them.
- The bottom keeps a 2 mm skin while carving; the free cut is the very last thing.
- 3D finish ordered and linked low, ramped entries, holes bored where a smaller bit fits, T3 at 12000.

    FRONT2_BLOCK=W,L,T ~/.local/share/crown-cad/bin/python -I hardware/cnc/block1/front2.py [layout|build|all]
"""
import json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "front2")
OUT = os.path.join(HERE, "nc", "front2")
SRC = os.path.join(HERE, "front_108")       # the front as turned for the first offcut: its model, holes, bore centre
PART = "eye_front"
RING_HERE = 1.95
TAB_T = 1.0                                 # Kai, 2026-12-06: the tabs "could do with being a little bit thinner again"
TABS = 6
OVERLAP = 1.0
MIN_EDGE = 2.0                              # wood between the slot's outer edge and every face of the block


def block():
    w, l, t = (float(v) for v in os.environ.get("FRONT2_BLOCK", "116,107.7,20.5").split(","))
    return w, l, t


def py(mode, env=None):
    e = dict(os.environ); e.update(env or {})
    subprocess.run([sys.executable, "-I", os.path.abspath(__file__), mode], check=True, env=e)


def layout():
    """The first offcut's turned front, centred on this block, its top flush with the faced top."""
    sys.path.insert(0, HERE)
    import small_blank as SB
    W, L, T = block()
    lay = json.load(open(os.path.join(SRC, "layout.json")))
    rec = dict(lay["parts"][PART])
    x0, y0, x1, y1 = rec["box"]
    need_w = (x1 - x0) + 2 * (RING_HERE + 3.175 / 2 + MIN_EDGE)
    need_l = (y1 - y0) + 2 * (RING_HERE + 3.175 / 2 + MIN_EDGE)
    if W < need_w - 1e-6 or L < need_l - 1e-6:
        raise SystemExit("block %.1f x %.1f is too small: the slot needs %.1f x %.1f" % (W, L, need_w, need_l))
    dx, dy = round((W - (x1 - x0)) / 2 - x0, 3), round((L - (y1 - y0)) / 2 - y0, 3)
    dz = round((T - 0.5) - rec["z_top"], 3)
    rec["box"] = [x0 + dx, y0 + dy, x1 + dx, y1 + dy]
    rec["z_bottom"] += dz; rec["z_top"] += dz
    rec["moved_from_front_108"] = [dx, dy, dz]
    os.makedirs(os.path.join(DIR, "parts"), exist_ok=True)
    SB.stl_moved(os.path.join(SRC, "parts", PART + ".stl"), os.path.join(DIR, "parts", PART + ".stl"), dx, dy, dz)
    holes = []
    for h in json.load(open(os.path.join(SRC, "holes.json"))):
        holes.append(dict(h, x=h["x"] + dx, y=h["y"] + dy,
                          faces=[dict(f, x=f["x"] + dx, y=f["y"] + dy, z0=f["z0"] + dz, z1=f["z1"] + dz) for f in h["faces"]]))
    json.dump(holes, open(os.path.join(DIR, "holes.json"), "w"), indent=1)
    eye = [lay["eye_near"][0] + dx, lay["eye_near"][1] + dy]
    json.dump(dict(block=[W, L, T], parts={PART: rec}, parts_dir=os.path.join(DIR, "parts"), holes_file=os.path.join(DIR, "holes.json"),
                   flip="x", ring=RING_HERE, eye_near=eye, shift_x=0.0, fusion_block_w=W, moved=[dx, dy, dz],
                   frame="front_108's turned front, centred and moved; bottom side turned like a page"),
              open(os.path.join(DIR, "layout.json"), "w"), indent=1)
    print("block %g x %g x %g; part box %s; moved %s" % (W, L, T, [round(v, 2) for v in rec["box"]], (dx, dy, dz)))


def inner_mask(part):
    """Openings through the part (the eye's bore): inside the outline, not part."""
    from scipy.ndimage import binary_fill_holes
    return binary_fill_holes(part.sil) & ~part.sil


def is_inner(part, inner, pts):
    import numpy as np
    ii = (np.asarray(pts)[:, 0] / 0.1 - part.i0).astype(int).clip(0, inner.shape[0] - 1)
    jj = (np.asarray(pts)[:, 1] / 0.1 - part.j0).astype(int).clip(0, inner.shape[1] - 1)
    return bool(np.median(inner[ii, jj]) > 0.5)


def outline_sel(RN, part, side, rough, finish, title, want_inner, z_start=None):
    """ring_nc.ring_section(which="outline"), but only the inner loops (round openings) or only the outer
    ones (round the outside): the inner ones go early with the carving, the outer one last (Kai, 2026-12-06)."""
    import numpy as np
    from scipy.ndimage import label
    inner = inner_mask(part)
    out = ["", "(%s - %s)" % (title, part.name), "G0 Z%.1f" % RN.SAFE, "S%d M3" % RN.S_ROUGH]
    pos = None
    top = RN.surface_z(side) if z_start is None else -z_start
    regions, _ = label(part.rough_area(side, RN.model_z(side, rough[0])))
    items = []
    for k, d in enumerate(rough):
        z_from = top if k == 0 else -rough[k - 1]
        for lp, slot in part.rough_loops(side, RN.model_z(side, d)):
            ii = (lp[:, 0] / RN.PX - part.i0).astype(int).clip(0, part.d_sil.shape[0] - 1)
            jj = (lp[:, 1] / RN.PX - part.j0).astype(int).clip(0, part.d_sil.shape[1] - 1)
            if not np.median(part.d_sil[ii, jj]) > 0.3 or is_inner(part, inner, lp) != want_inner:
                continue
            items.append((part.region_of(lp, regions), k, z_from, d, lp, slot))
    seen = []
    for it in items:
        if it[0] not in seen:
            seen.append(it[0])
    for reg in seen:
        for _, k, z_from, d, lp, slot in sorted((it for it in items if it[0] == reg), key=lambda it: it[1]):
            lines, pos = RN.loop_code(side, lp, z_from, -d, RN.F_SLOT if slot else RN.F_ROUGH, pos, RN.SPIRAL_LAP if slot else None)
            out += lines
    fin = [it for it in part.finish_paths(side, 0.0, finish[-1], finish) if is_inner(part, inner, it[1]) == want_inner]
    lines, pos = RN.finish_code(side, fin, RN.surface_z(side), pos)
    out += ["S%d M3" % RN.S_FINISH] + lines + ["G0 Z%.1f" % RN.SAFE]
    return out


def bore_pockets(EP, N, z_top_floor, z_bot_reach):
    """The bore cleared from each side to meet in the middle: top down to z_top_floor, bottom up to
    z_bot_reach (model z), in levels no deeper than 6 (eye_pocket.py's circles from a helix)."""
    import numpy as np
    top, bot = N.envelopes()
    open_top = np.isnan(top) | (top < z_top_floor - 0.05)
    open_bot = np.isnan(bot) | (bot > z_bot_reach + 0.05)
    c, d_top = EP.centre_and_radius(open_top)
    _, d_bot = EP.centre_and_radius(open_bot, c)
    r_top, r_bot = d_top - EP.R - EP.WALL, d_bot - EP.R - EP.WALL
    dt = N.T - z_top_floor
    lv_t = [-(dt * (k + 1) / math.ceil(dt / 6.0)) for k in range(math.ceil(dt / 6.0))]
    a = EP.pocket(c[0], c[1], r_top, 0.0, lv_t, "Eye bore from the top - %.2f deep, to meet the bottom's in the middle" % dt,
                  "centre %.2f %.2f, tool centre out to r %.2f" % (c[0], c[1], r_top))
    bx, by = N.bottom_xy(c[0], c[1])
    db = z_bot_reach
    lv_b = [-(db * (k + 1) / math.ceil(db / 6.0)) for k in range(math.ceil(db / 6.0))]
    b = EP.pocket(bx, by, r_bot, 0.0, lv_b, "Eye bore from the bottom - %.2f deep, 1 mm past the top's floor" % db,
                  "centre %.2f %.2f, tool centre out to r %.2f" % (bx, by, r_bot))
    return a, b


TAB_MID_MAX = 16.5          # a tab's centre no higher than this over the bottom face: its underside within the bit's 17 reach
TAB_WALL = 0.5


def pick_tabs_local(TB, part, n_tabs, zc):
    """n_tabs tabs spread round the part, each centred in the wall where it is (between the face's and
    the back's heights at the edge there), so tabs go all the way round even where the part is thin and
    its face meets the edge high up (independent review, 2026-12-06: all six landed on the left half and
    the right half hung free). Each sits at the part's mid-height zc where its wall spans that, else as
    near it as the wall allows (a tab low down would drag the top's slot down with it).
    Returns tabs.place-style tuples whose fourth field is the tab's top."""
    import numpy as np
    keep = TB.per_part
    TB.per_part = lambda perimeter: 48
    try:
        cand = TB.place([part])
    finally:
        TB.per_part = keep
    ok = []
    for name, q, nv, z_back in cand:
        zs = []
        for d in np.arange(0.15, 0.8, 0.1):
            r = q - nv * d
            i, j = int(r[0] / 0.1 - part.i0), int(r[1] / 0.1 - part.j0)
            if 0 <= i < part.bot.shape[0] and 0 <= j < part.bot.shape[1] and np.isfinite(part.bot[i, j]):
                zs.append(part.bot[i, j])
        if not zs:
            continue
        z_face = max(zs)
        lo, hi = z_face + TAB_WALL + TAB_T / 2, min(z_back - TAB_WALL - TAB_T / 2, TAB_MID_MAX)
        if lo > hi:
            continue
        mid = min(max(zc, lo), hi)          # at the part's mid-height where the wall allows, else as near as it can
        ok.append((name, q, nv, mid + TAB_T / 2))
    high = [o for o in ok if o[3] - TAB_T / 2 >= zc - 1e-6]          # never below mid-height, if there are enough places
    if len(high) >= n_tabs:
        ok = high
    if len(ok) < n_tabs:
        raise SystemExit("only %d places with wall enough for a tab" % len(ok))
    pts = np.array([o[1] for o in ok]); pick = [0]
    while len(pick) < n_tabs:
        d = np.min(np.hypot(*(pts[:, None, :] - pts[pick][None, :, :]).transpose(2, 0, 1)), axis=1)
        pick.append(int(np.argmax(d)))
    return [ok[k] for k in pick]


def build(check_dir=None):
    sys.path.insert(0, HERE)
    import holes_nc as H, ring_nc as RN, nc_sim as N, by_part_nc as BP, ocl_finish as OF, small_blank as SB, tabs as TB
    import eye_pocket as EP, caps_72 as CP
    W, L, T = N.W, N.L, N.T
    assert N.FLIP == "x" and abs(RN.RING - RING_HERE) < 1e-9
    FACED = T - 0.5
    P = RN.Part(PART, *N.envelopes()); PL = [P]
    rec = N.LAY["parts"][PART]
    z_lo, z_hi = rec["z_bottom"], rec["z_top"]
    zc = (z_lo + z_hi) / 2
    TB.TAB_T = TAB_T
    tab_list = pick_tabs_local(TB, P, TABS, zc)
    tab_tops = [t[3] for t in tab_list]
    tab_top, tab_bot = min(tab_tops), min(tab_tops) - TAB_T          # the lowest tab
    top_floor = tab_bot - OVERLAP                       # outer slot from the top (model z)
    deep_to = max(tab_tops) - TAB_T                     # the highest tab's underside: the bottom reaches up to here
    bore_top, bore_bot = zc - OVERLAP / 2, zc + OVERLAP / 2
    d_top = lambda zm: T - zm
    SK = round(top_floor - 2.0, 3)
    FREE = [round(SK + 1.0, 3), round(SK + 2.0, 3), round(tab_bot, 3)]
    while FREE[-1] < deep_to - 1e-6:                    # on up under the higher tabs: passes in air are dropped
        FREE.append(round(min(deep_to, FREE[-1] + 1.75), 3))
    TOP_OUT = [round((0.5 + d_top(top_floor)) / 2, 3), round(d_top(top_floor), 3)]
    BORE_T = [round((0.5 + d_top(bore_top)) / 2, 3), round(d_top(bore_top), 3)]
    BORE_B = [round(bore_bot / 2, 3), round(bore_bot, 3)]
    print("part z %.2f..%.2f, tab %.2f..%.2f, outer slot from the top to %.2f (%.2f below the faced top), bore meets at %.2f..%.2f, skin %.2f, free %s"
          % (z_lo, z_hi, tab_bot, tab_top, top_floor, d_top(top_floor) - 0.5, bore_top, bore_bot, SK, FREE))
    drills, csks, skipped = H.plan()
    if skipped:
        print("holes neither side reaches:", skipped)
    eye_top, eye_bot = bore_pockets(EP, N, bore_top, bore_bot)
    fin_top, fin_bot = OF.sections(PL, "top"), OF.sections(PL, "bottom")
    z0 = N.np.zeros((int(round(W / N.PX)), int(round(L / N.PX))))
    m_top, m_bot = (lambda x, y: (x, y)), N.bottom_xy
    hdr = "(Z0 ON THE TOP OF THE STOCK: top side on the raw top before facing; bottom side on the new top after turning)"
    A = ["(eye front, complete - TOP SIDE on the %g x %g offcut; XY zero front-left corner)" % (W, L), hdr,
         "(faces 0.5 off the top first; built for a block %.2f thick; L bracket front and left)" % T,
         "(CLAMPS BELOW THE TOP: the facing runs 4 mm past every edge at Z-0.5. The block must be exactly %.2f across X for the turn: measure it)" % W]
    A += BP.START + H.tool_block(20, 12000, "T20")[1:] + SB.facing(W, L) + eye_top + [""]
    A += outline_sel(RN, P, "top", BORE_T, [BORE_T[-1]], "The bore's edge, %.2f below the faced top (early: inner contour)" % (d_top(bore_top) - 0.5), True)
    A += RN.ring_section(P, "top", RN.TOP_ROUGH, RN.TOP_FINISH, "Inside the outline, 12 deep", which="inside")
    A += fin_top[PART]
    after = z0.copy(); BP.cut_lines(after, A, m_top)
    A += H.end_block() + BP.t3_block(H, [c for c in csks if not c.get("open_bottom")], OF.cone_rest(PL, "top", after).get(PART, []))
    A += H.hole_sections("top", drills)
    A += H.tool_block(20, 12000, "The outline last - T20, one bit wide, %.2f below the faced top (thin tabs)" % (d_top(top_floor) - 0.5))
    A += outline_sel(RN, P, "top", TOP_OUT, [TOP_OUT[-1]], "The outline, %.2f below the faced top" % (d_top(top_floor) - 0.5), False)
    A += H.end_block() + ["G28", "M30", ""]
    B = ["(eye front, complete - BOTTOM SIDE. Turned over LIKE A PAGE: the front edge stays at the front, the RIGHT edge goes to the bracket's left leg)", hdr,
         "(XY zero: X on the left edge as it now sits, Y on the front edge. Built for the block %.2f thick after the top's facing: measure it, and tell me if it is off by more than 0.2)" % FACED,
         "(%.1f mm tabs, the free cut last)" % TAB_T]
    B += BP.START + H.tool_block(20, 12000, "T20")[1:] + eye_bot + [""]
    B += outline_sel(RN, P, "bottom", BORE_B, [BORE_B[-1]], "The bore's edge, %.2f deep (early: inner contour)" % bore_bot, True)
    B += RN.ring_section(P, "bottom", RN.BOT_ROUGH, RN.BOT_FINISH, "Inside the outline, %g deep" % RN.BOT_DEPTH, which="inside")
    B += fin_bot[PART]
    after = z0.copy(); BP.cut_lines(after, B, m_bot)
    rest_b = OF.cone_rest(PL, "bottom", after).get(PART, [])
    B += H.end_block()
    B += H.hole_sections("bottom", drills)
    for h in drills["bottom"]:
        tops = [t for t in drills["top"] if abs(t["x"] - h["x"]) < 0.05 and abs(t["y"] - h["y"]) < 0.05]
        if "bored_to" in h and tops and h["bored_to"] < tops[0]["stop"] + 0.5:
            raise SystemExit("hole at %.2f %.2f: bored to %.2f, the top side only reached %.2f" % (h["x"], h["y"], h["bored_to"], tops[0]["stop"]))
    B += BP.t3_block(H, [c for c in csks if c.get("open_bottom")], rest_b)
    B += H.tool_block(20, 12000, "The outline last, %.2f deep (2 mm skin left), then free the part on its tabs - T20" % SK)
    B += outline_sel(RN, P, "bottom", [round(SK / 2, 3), SK], [SK], "The outline, %.2f deep" % SK, False)
    B += RN.through_section(PL, "bottom", FREE, FREE, SK, "Free the part - the very last cut, 1 mm steps through the skin, the tabs hold it")
    B += H.end_block() + ["G28", "M30", ""]
    zones = TB.zones(tab_list)
    print("tabs (x, y, underside..top):", [(round(float(t[1][0]), 1), round(float(t[1][1]), 1), round(t[3] - TAB_T, 2), round(t[3], 2)) for t in tab_list])
    os.makedirs(OUT, exist_ok=True)
    json.dump([(t[0], list(map(float, t[1])), list(map(float, t[2])), t[3]) for t in tab_list], open(os.path.join(OUT, "tabs.json"), "w"), indent=1)
    A, na = TB.clamp(A, zones, PL, "top"); B, nb = TB.clamp(B, zones, PL, "bottom")
    print("tabs:", len(tab_list), "moves held over them: top %d bottom %d" % (na, nb))
    A, airA = H.drop_air(A, m_top, z0.copy()); B, airB = H.drop_air(B, m_bot, z0.copy())
    print("air passes dropped:", airA, airB)
    A, la, sa = H.relink(A, m_top, z0.copy()); B, lb, sb = H.relink(B, m_bot, z0.copy())
    print("links lowered: top %d (%.0f mm Z saved), bottom %d (%.0f mm)" % (la, sa, lb, sb))
    plA, otA, slA = H.analyse(A, m_top, surf=z0); A = H.make_safe(A, plA, otA, slA)
    plB, otB, slB = H.analyse(B, m_bot, surf=z0); B = H.make_safe(B, plB, otB, slB)
    for X in (A, B):
        for i, l in enumerate(X):
            if l.startswith("T3M6"):
                j = next(k for k in range(i, len(X)) if X[k].startswith("S") and "M3" in X[k]); X[j] = "S12000 M3"
    H.check_travel(A, "front2_TOP"); H.check_travel(B, "front2_BOTTOM")
    if check_dir:
        os.makedirs(check_dir, exist_ok=True)
        open(os.path.join(check_dir, "front2_TOP_blockzero.cnc"), "w").write("\n".join(A) + "\n")
        open(os.path.join(check_dir, "front2_BOTTOM_blockzero.cnc"), "w").write("\n".join(B) + "\n")
    open(os.path.join(OUT, "front2_TOP.cnc"), "w").write("\n".join(A) + "\n")            # Z0 on the stock's top
    open(os.path.join(OUT, "front2_BOTTOM_page.cnc"), "w").write("\n".join(B) + "\n")
    rep = dict(block=[W, L, T], faced=FACED, tab=[tab_bot, tab_top], outer_slot_top=top_floor, bore=[bore_top, bore_bot], skin=SK, free=FREE,
               safe_entries=[len([q for q in plA if isinstance(q, int)]), len([q for q in plB if isinstance(q, int)])],
               other_rapids_into_wood=[len(otA), len(otB)], zero="top of the stock")
    json.dump(rep, open(os.path.join(OUT, "front2.json"), "w"), indent=1); print(rep)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode == "layout":
        layout()
    elif mode == "build":
        build(os.environ.get("FRONT2_CHECK_DIR"))
    else:
        py("layout")
        py("build", {"BLOCK1_LAYOUT": os.path.join(DIR, "layout.json")})
