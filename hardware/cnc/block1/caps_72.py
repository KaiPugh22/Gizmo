"""
The two big band covers, plate1_L and plate1_R, on a 72.6 x 105 x ~21.5 oak offcut, as one top and one
bottom program, turned over like a page between them. Built with everything learnt on the front
(README.md, "The two big caps on the 72.6 offcut"):

- Z0 on the top of the stock, both sides. (Built first with Z0 on the bed; Kai: "change that back".) The
  bottom is built for the block 21.0 thick after the top's facing: measure it.
- The parts in the front (lower) part of the offcut, the back left free.
- Thin tabs (1.2) centred on the parts' thickness, so the compression bit reaches its down-cut flutes on
  both faces; the two sides' slots overlap 1 mm past each other elsewhere.
- Carve inside first, the outline last on each side; on the bottom a 2 mm skin while carving, then
  the free cut, the very last thing, held by the tabs.
- 3D finish ordered and linked low (link_order, relink), ramped entries, holes bored with a smaller
  corn bit, the star chart deeper (0.3 more), T3 rest at 12000.

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/block1/caps_72.py [layout|build|all]
"""
import json, math, os, re, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, "caps_72")
OUT = os.path.join(HERE, "nc", "caps_72")
BLOCK = (72.6, 105.0, 21.5)        # nominal; only the faced 21.0 matters (Z0 on the bed)
FACED = 21.0                       # the top is faced to this height over the bed
PARTS = ["plate1_L", "plate1_R"]
FRONT, GAP = 8.0, 10.0             # wood in front of the parts; between them (X margins share the rest)
RING_HERE = 1.95                   # one bit wide slot round each part
TAB_T = 1.0                        # thin tabs (Kai, 2026-12-06: "tabbed pretty thinly, so I can very easily cut it out")
OVERLAP = 1.0                      # each side's slot runs this far past the other's
ENGRAVE_DEEPER = 0.3               # star chart 0.3 deeper than the 152 block's (SKILL.md, 2026-12-04 "engrave deeper")
ENGRAVE_OVER = 0.3                 # the star chart's rapids stop this far over the face's highest point (was 1.0)


def py(mode, env=None):
    e = dict(os.environ); e.update(env or {})
    subprocess.run([sys.executable, "-I", os.path.abspath(__file__), mode], check=True, env=e)


def stl_box(path):
    import numpy as np
    d = open(path, "rb").read(); n = struct.unpack("<I", d[80:84])[0]
    a = np.frombuffer(d[84:84 + n * 50], dtype=np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))["v"].reshape(-1, 3)
    return a.min(axis=0), a.max(axis=0)


def layout():
    """Move each cover (orientation kept) into the offcut; write its layout, models and holes."""
    sys.path.insert(0, HERE)
    import small_blank as SB
    W, L, T = BLOCK
    src = json.load(open(os.path.join(HERE, "small_106", "pieces_from_152.json")))
    boxes = {n: stl_box(os.path.join(HERE, "parts", n + ".stl")) for n in PARTS}
    widths = [float(boxes[n][1][0] - boxes[n][0][0]) for n in PARTS]
    side = (W - sum(widths) - GAP) / 2
    os.makedirs(os.path.join(DIR, "parts"), exist_ok=True)
    parts = {}; moves = {}; x = side
    for n, w in zip(PARTS, widths):
        lo, hi = boxes[n]
        dx, dy = round(float(x - lo[0]), 3), round(float(FRONT - lo[1]), 3)
        moves[n] = (dx, dy)
        r = dict(src["parts"][n]["record"])
        x0, y0, x1, y1 = r["box"]
        r["box"] = [x0 + dx, y0 + dy, x1 + dx, y1 + dy]; r["moved_from_152"] = [dx, dy, 0.0]
        parts[n] = r
        SB.stl_moved(os.path.join(HERE, "parts", n + ".stl"), os.path.join(DIR, "parts", n + ".stl"), dx, dy, 0.0)
        x += w + GAP
    holes = []
    for h in json.load(open(os.path.join(HERE, "holes.json"))):
        if h["part"] in moves:
            dx, dy = moves[h["part"]]
            holes.append(dict(h, x=h["x"] + dx, y=h["y"] + dy, faces=[dict(f, x=f["x"] + dx, y=f["y"] + dy) for f in h["faces"]]))
    json.dump(holes, open(os.path.join(DIR, "holes.json"), "w"), indent=1)
    json.dump(dict(block=list(BLOCK), parts=parts, parts_dir=os.path.join(DIR, "parts"), holes_file=os.path.join(DIR, "holes.json"),
                   flip="x", ring=RING_HERE, shift_x=0.0, fusion_block_w=W, moves=moves,
                   frame="as block1_layout.json; the two plate1 covers moved from the 152 block, orientation kept; turned like a page"),
              open(os.path.join(DIR, "layout.json"), "w"), indent=1)
    print("moves:", moves, "side margins %.2f" % side)


def deepen(lines, dz):
    """Every feed move with a Z word goes dz deeper (the rapids and lifts stay)."""
    out = []; mode = 0
    for raw in lines:
        s = re.sub(r"\(.*?\)", "", raw).upper()
        g = [int(v) for v in re.findall(r"\bG(\d+)", s) if int(v) in (0, 1, 2, 3)]
        if g:
            mode = g[-1]
        if mode == 1 and re.search(r"Z[-+]?\d", s):
            raw = re.sub(r"Z([-+]?(?:\d+\.?\d*|\.\d+))", lambda m: "Z%.3f" % (float(m.group(1)) - dz), raw)
        out.append(raw)
    return out


def closer(lines, z_over):
    """The star chart's strokes and dots start and lift 1.0 over the face on the first block; bring every
    such rapid (a G0 with only a Z, below the block's top, above z_over) down to z_over: the face's highest
    point plus ENGRAVE_OVER. Its 630-odd dots each came down 1 mm through air at F300."""
    out = []
    for raw in lines:
        s = re.sub(r"\(.*?\)", "", raw).strip().upper()
        m = re.fullmatch(r"G0\s*Z([-+]?(?:\d+\.?\d*|\.\d+))", s)
        if m and z_over < float(m.group(1)) < 0:
            raw = "G0 Z%.3f" % z_over
        out.append(raw)
    return out


def bed_zero(lines, dz):
    """Every Z word + dz, outside comments: the program's zero moves from the block's top to the bed."""
    out = []
    for line in lines:
        parts = re.split(r"(\(.*?\))", line)
        out.append("".join(q if q.startswith("(") else re.sub(r"Z([-+]?(?:\d+\.?\d*|\.\d+))", lambda m: "Z%.3f" % (float(m.group(1)) + dz), q) for q in parts))
    return out


TABS_PER_PART = 3
TAB_WALL = 0.5                     # wood the wall must have over and under a tab


def pick_tabs(TB, parts, tab_top, tab_bot):
    """TABS_PER_PART tabs per part, spread round it, only where the part's wall spans the tab's band with
    TAB_WALL to spare (the covers' right edges are 6.1 to 9.6: a tab at 12.9 to 14.1 would hang over them,
    and the top side, held above it, would leave a lump on the back). tabs.place gives evenly spaced
    candidates with the back's height at the edge; the face's height is read from the model."""
    import numpy as np
    keep = TB.per_part
    TB.per_part = lambda perimeter: 36
    try:
        cand = TB.place(parts)
    finally:
        TB.per_part = keep
    out = []
    for p in parts:
        ok = []
        for name, q, nv, z_edge in cand:
            if name != p.name or z_edge < tab_top + TAB_WALL:
                continue
            zs = []
            for d in np.arange(0.15, 0.8, 0.1):
                r = q - nv * d
                i, j = int(r[0] / 0.1 - p.i0), int(r[1] / 0.1 - p.j0)
                if 0 <= i < p.bot.shape[0] and 0 <= j < p.bot.shape[1] and np.isfinite(p.bot[i, j]):
                    zs.append(p.bot[i, j])
            if zs and max(zs) <= tab_bot - TAB_WALL:
                ok.append((name, q, nv))
        if len(ok) < TABS_PER_PART:
            raise SystemExit("%s: only %d places with wall enough for a tab" % (p.name, len(ok)))
        pts = np.array([o[1] for o in ok]); pick = [0]
        while len(pick) < TABS_PER_PART:                       # farthest from the ones picked: spread round the part
            d = np.min(np.hypot(*(pts[:, None, :] - pts[pick][None, :, :]).transpose(2, 0, 1)), axis=1)
            pick.append(int(np.argmax(d)))
        out += [(ok[k][0], ok[k][1], ok[k][2], tab_top) for k in pick]
    return out


def build(check_dir=None):
    sys.path.insert(0, HERE)
    import holes_nc as H, ring_nc as RN, nc_sim as N, by_part_nc as BP, ocl_finish as OF, small_blank as SB, tabs as TB
    LAY = N.LAY
    W, L, T = N.W, N.L, N.T
    assert N.FLIP == "x" and abs(RN.RING - RING_HERE) < 1e-9 and abs(T - BLOCK[2]) < 1e-9
    src = json.load(open(os.path.join(HERE, "small_106", "pieces_from_152.json")))
    moves = LAY["moves"]
    top_env, bot_env = N.envelopes()
    P = {n: RN.Part(n, top_env, bot_env) for n in PARTS}
    order = RN.order({n: P[n].centre for n in P}, (0.0, 0.0))
    PL = [P[n] for n in order]
    m_top, m_bot = (lambda x, y: (x, y)), N.bottom_xy
    z_lo = min(LAY["parts"][n]["z_bottom"] for n in PARTS); z_hi = max(LAY["parts"][n]["z_top"] for n in PARTS)
    zc = (z_lo + z_hi) / 2                       # the parts' mid-thickness: the tabs' centre
    tab_top, tab_bot = zc + TAB_T / 2, zc - TAB_T / 2
    top_floor = tab_bot - OVERLAP                # the top side's slot floor (model z)
    bot_reach = tab_bot                          # the bottom side's slot reaches up to here (model z) = depth from the bottom face
    d_top = lambda zm: T - zm                    # depth from the top's nominal surface (ring_nc's frame)
    TOP_IN = [4.0, 7.0, round(d_top(top_floor), 3)]
    TOP_OUT = [round((0.5 + d_top(top_floor)) / 2, 3), round(d_top(top_floor), 3)]
    BOT_IN = [3.0, round(z_lo - 0.1, 3)]
    SK = round(top_floor - 2.0, 3)               # the bottom's outline stops 2 mm short of the top's slot while carving
    BOT_OUT = [round(SK / 2, 3), SK]
    FREE = [round(SK + 1.0, 3), round(SK + 2.0, 3), round(bot_reach, 3)]
    print("parts z %.3f..%.3f, tab %.3f..%.3f, top slot floor %.3f (%.2f deep), bottom skin %.2f, free %s" % (z_lo, z_hi, tab_bot, tab_top, top_floor, d_top(top_floor), SK, FREE))
    drills, csks, skipped = H.plan()
    if skipped:
        print("holes neither side reaches:", skipped)
    fin_top, fin_bot = OF.sections(PL, "top"), OF.sections(PL, "bottom")
    z0 = N.np.zeros((int(round(W / N.PX)), int(round(L / N.PX))))
    hdr = "(Z0 ON THE TOP OF THE STOCK: top side on the raw top before facing; bottom side on the new top after turning)"
    # ---------------- top side: the covers' backs
    A = ["(two big band covers, plate1_L and plate1_R, on the 72.6 x 105 offcut - TOP SIDE: the backs; XY zero front-left corner)",
         hdr, "(faces 0.5 off the top first; built for a block %.2f thick; L bracket front and left)" % T,
         "(CLAMPS BELOW THE TOP: the facing runs 4 mm past every edge at Z-0.5. The block must be exactly %.1f across X for the turn: measure it)" % W]
    A += BP.START + H.tool_block(20, 12000, "T20")[1:] + SB.facing(W, L) + [""]
    for n in order:
        A += RN.ring_section(P[n], "top", TOP_IN, TOP_IN, "Back, inside the outline", which="inside")
        A += fin_top[n]
    after = z0.copy(); BP.cut_lines(after, A, m_top)
    rest = OF.cone_rest(PL, "top", after)
    A += H.end_block() + BP.t3_block(H, [c for c in csks if not c.get("open_bottom")], sum((rest.get(n, []) for n in order), []))
    A += H.hole_sections("top", drills)
    A += H.tool_block(20, 12000, "The outline last - T20, one bit wide, %.2f below the faced top (thin tabs left)" % (d_top(top_floor) - 0.5))
    for n in order:
        A += RN.ring_section(P[n], "top", TOP_OUT, [TOP_OUT[-1]], "The outline, %.2f below the faced top" % (d_top(top_floor) - 0.5), which="outline")
    A += H.end_block() + ["G28", "M30", ""]
    # ---------------- bottom side: the faces, star chart, then the outline, the free cut last
    dW = src["W"] - W
    B = ["(two big band covers - BOTTOM SIDE: the faces. Turned over LIKE A PAGE: the front edge stays at the front, the RIGHT edge goes to the bracket's left leg)",
         hdr, "(XY zero: X on the left edge as it now sits, Y on the front edge. Built for the block %.2f thick after the top's facing: measure it, and tell me if it is off by more than 0.2)" % FACED,
         "(2 mm skin while carving, the free cut last, %.1f mm tabs)" % TAB_T]
    B += BP.START + H.tool_block(20, 12000, "T20")[1:]
    for n in order:
        B += RN.ring_section(P[n], "bottom", BOT_IN, BOT_IN, "Face, inside the outline", which="inside")
        B += fin_bot[n]
    after = z0.copy(); BP.cut_lines(after, B, m_bot)
    rest_b = OF.cone_rest(PL, "bottom", after)
    B += H.end_block()
    B += H.hole_sections("bottom", drills)
    for h in drills["bottom"]:
        tops = [t for t in drills["top"] if abs(t["x"] - h["x"]) < 0.05 and abs(t["y"] - h["y"]) < 0.05]
        if "bored_to" in h and tops and h["bored_to"] < tops[0]["stop"] + 0.5:
            raise SystemExit("hole at %.2f %.2f: bored to %.2f, the top side only reached %.2f" % (h["x"], h["y"], h["bored_to"], tops[0]["stop"]))
    B += BP.t3_block(H, [c for c in csks if c.get("open_bottom")], sum((rest_b.get(n, []) for n in order), []))
    eng = [n for n in order if src["parts"][n]["engrave"]]
    if eng:
        B += H.tool_block(2, 12000, "Star chart - T2, %.1f deeper than on the first block" % ENGRAVE_DEEPER) + ["G0 Z5.000"]
        for n in eng:
            dx, dy = moves[n]
            e = deepen(SB.moved_words(src["parts"][n]["engrave"], lambda X, dx=dx: X - dW - dx, dy, 0.0), ENGRAVE_DEEPER)
            B += closer(e, -z_lo + ENGRAVE_OVER) + ["G0 Z5.000"]
        B += H.end_block()
    B += H.tool_block(20, 12000, "The outline last, %.2f deep (2 mm skin left), then free the parts on their tabs - T20" % SK)
    for n in order:
        B += RN.ring_section(P[n], "bottom", BOT_OUT, [SK], "The outline, %.2f deep" % SK, which="outline")
    B += RN.through_section(PL, "bottom", FREE, FREE, SK, "Free the parts - the very last cut, 1 mm steps through the skin, the tabs hold them")
    B += H.end_block() + ["G28", "M30", ""]
    # ---------------- tabs, air, links, entries
    TB.TAB_T = TAB_T
    tab_list = pick_tabs(TB, PL, tab_top, tab_bot)
    zones = TB.zones(tab_list)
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
    for X in (A, B):                                     # the rest pass at 12000 (Kai, 2026-12-04)
        for i, l in enumerate(X):
            if l.startswith("T3M6"):
                j = next(k for k in range(i, len(X)) if X[k].startswith("S") and "M3" in X[k]); X[j] = "S12000 M3"
    H.check_travel(A, "caps_TOP"); H.check_travel(B, "caps_BOTTOM")
    if check_dir:                                        # block-top zero copies, for the simulator
        os.makedirs(check_dir, exist_ok=True)
        open(os.path.join(check_dir, "caps_TOP_blockzero.cnc"), "w").write("\n".join(A) + "\n")
        open(os.path.join(check_dir, "caps_BOTTOM_blockzero.cnc"), "w").write("\n".join(B) + "\n")
    open(os.path.join(OUT, "caps_TOP.cnc"), "w").write("\n".join(A) + "\n")          # Z0 on the stock's top (Kai: "change that back")
    open(os.path.join(OUT, "caps_BOTTOM_page.cnc"), "w").write("\n".join(B) + "\n")
    rep = dict(order=order, block=[W, L, T], faced=FACED, tab=[tab_bot, tab_top], top_slot_floor=top_floor, bottom_skin=SK, free=FREE,
               safe_entries=[len([q for q in plA if isinstance(q, int)]), len([q for q in plB if isinstance(q, int)])],
               other_rapids_into_wood=[len(otA), len(otB)], zero="top of the stock")
    json.dump(rep, open(os.path.join(OUT, "caps.json"), "w"), indent=1); print(rep)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    env = {"BLOCK1_LAYOUT": os.path.join(DIR, "layout.json")}
    if mode == "layout":
        layout()
    elif mode == "build":
        build(os.environ.get("CAPS_CHECK_DIR"))
    else:
        py("layout")
        py("build", env)
