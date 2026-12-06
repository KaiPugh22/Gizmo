"""
The eye's wooden front alone on a tongue-and-groove oak offcut, 108.2 (X) x
107.7 (Y, the solid board between the edge faces) x 20.5, turned 90 degrees so
its 104.3 length runs across X. The ring round it is one bit wide. The block is
turned END OVER END for the bottom side, so the same left edge stays against
the L bracket. README.md, "The front on the tongue-and-groove offcut", says why.

    ~/.local/share/crown-cad/bin/python -I mechanical/master/mill_block1/front_offcut.py

Writes front_108/ (layout, turned part model, holes) and nc/front_108/.
"""
import json, math, os, re, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import small_blank as SB      # noqa: E402  (export pieces, facing)

DIR = os.path.join(HERE, "front_108")
OUT = os.path.join(HERE, "nc", "front_108")
BLANK = (108.2, 107.7, 20.5)
PART = "eye_front"
RIGHT = None                  # centred across X: turned like a page (Kai, 2026-12-04), both side edges meet the bracket in turn
RING_HERE = 1.95              # tool centre at most this far out: a ring one bit wide (Kai, 2026-12-04)


def py(mode, env=None):
    e = dict(os.environ); e.update(env or {})
    subprocess.run([sys.executable, "-I", os.path.abspath(__file__), mode], check=True, env=e)


def export():
    SB.CANDIDATES[:] = [PART]
    SB.SMALL = DIR
    SB.export()


def placement(rec):
    """Turn +90 degrees about Z, (x, y) -> (-y, x), then move: the plate's
    0.2 off the right edge, centred front to back."""
    x0, y0, x1, y1 = rec["box"]
    W, L, T = BLANK
    width, depth = y1 - y0, x1 - x0                 # across X and Y once turned
    left = (W - width) / 2 if RIGHT is None else W - RIGHT - width
    dx = left + y1                                  # x' = -y + dx, from -y1 + dx = left
    dy = (L - depth) / 2 - x0                       # y' = x + dy
    return dx, dy


def turn(x, y, dx, dy):
    return -y + dx, x + dy


def write_blank():
    src = json.load(open(os.path.join(DIR, "pieces_from_152.json")))
    W, L, T = BLANK; dz = T - src["T"]
    rec = dict(src["parts"][PART]["record"])
    dx, dy = placement(rec)
    x0, y0, x1, y1 = rec["box"]
    (ax, ay), (bx, by) = turn(x0, y1, dx, dy), turn(x1, y0, dx, dy)
    rec["box"] = [min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)]
    rec["z_bottom"] += dz; rec["z_top"] += dz
    rec["turned_from_152"] = dict(rot_deg=90, dx=dx, dy=dy, dz=dz)
    os.makedirs(os.path.join(DIR, "parts"), exist_ok=True)
    b = bytearray(open(os.path.join(HERE, "parts", PART + ".stl"), "rb").read())
    n = struct.unpack("<I", b[80:84])[0]
    for k in range(n):
        o = 84 + 50 * k
        nx_, ny_, nz_ = struct.unpack_from("<3f", b, o)
        struct.pack_into("<3f", b, o, -ny_, nx_, nz_)
        for v in range(3):
            x, y, z = struct.unpack_from("<3f", b, o + 12 + 12 * v)
            tx, ty = turn(x, y, dx, dy)
            struct.pack_into("<3f", b, o + 12 + 12 * v, tx, ty, z + dz)
    open(os.path.join(DIR, "parts", PART + ".stl"), "wb").write(bytes(b))
    holes = []
    for h in json.load(open(os.path.join(HERE, "holes.json"))):
        if h["part"] == PART:
            hx, hy = turn(h["x"], h["y"], dx, dy)
            fs = []
            for f in h["faces"]:
                fx, fy = turn(f["x"], f["y"], dx, dy)
                fs.append(dict(f, x=fx, y=fy, z0=f["z0"] + dz, z1=f["z1"] + dz))
            holes.append(dict(h, x=hx, y=hy, faces=fs))
    json.dump(holes, open(os.path.join(DIR, "holes.json"), "w"), indent=1)
    eye = turn(52.0, 41.0, dx, dy)
    json.dump(dict(block=list(BLANK), parts={PART: rec}, parts_dir=os.path.join(DIR, "parts"),
                   holes_file=os.path.join(DIR, "holes.json"), flip="x", ring=RING_HERE, eye_near=list(eye),
                   shift_x=0.0, fusion_block_w=W,
                   frame="as block1_layout.json; the front turned +90 and moved; bottom side turned END OVER END"),
              open(os.path.join(DIR, "layout.json"), "w"), indent=1)
    json.dump(dict(dx=dx, dy=dy, dz=dz, W152=src["W"]), open(os.path.join(DIR, "placement.json"), "w"), indent=1)
    print("placed: box", [round(v, 2) for v in rec["box"]], "dx %.3f dy %.3f dz %.2f" % (dx, dy, dz))


def turned_words(lines, cx, cy, dz):
    """Fusion's moves turned +90: X' = -Y + cx, Y' = X + cy, I' = -J, J' = I,
    Z + dz. Every move gets both X and Y, from the modal position, since a
    turned move needs both."""
    out = []; x = y = None
    for raw in lines:
        parts = re.split(r"(\(.*?\))", raw)
        code = "".join(q for q in parts if not q.startswith("("))
        w = dict((k, float(v)) for k, v in re.findall(r"([XYZIJ])([-+]?(?:\d+\.?\d*|\.\d+))", code.upper()))
        if not any(k in w for k in "XYZIJ"):
            out.append(raw); continue
        nx_, ny_ = w.get("X", x), w.get("Y", y)
        rest = re.sub(r"[XYZIJ][-+]?(?:\d+\.?\d*|\.\d+)", "", code).strip()
        words = []
        if "X" in w or "Y" in w:
            if nx_ is None or ny_ is None:
                raise RuntimeError("a move with no known start: %s" % raw)
            words += ["X%.3f" % (-ny_ + cx), "Y%.3f" % (nx_ + cy)]
        if "Z" in w:
            words.append("Z%.3f" % (w["Z"] + dz))
        if "I" in w or "J" in w:
            words += ["I%.3f" % (-w.get("J", 0.0)), "J%.3f" % w.get("I", 0.0)]
        f = re.search(r"F[-+]?\d*\.?\d+", rest)
        others = re.sub(r"F[-+]?\d*\.?\d+", "", rest).split()       # G words and anything else, kept in front
        line = " ".join(others + words + ([f.group(0)] if f else []))
        comments = "".join(q for q in parts if q.startswith("("))
        out.append(line + (" " + comments if comments else ""))
        x, y = nx_, ny_
    return out


def build():
    import holes_nc as H, ring_nc as RN, nc_sim as N, by_part_nc as BP, eye_pocket
    src = json.load(open(os.path.join(DIR, "pieces_from_152.json")))
    pl = json.load(open(os.path.join(DIR, "placement.json")))
    W, L, T = N.W, N.L, N.T
    assert N.FLIP == "x" and abs(RN.RING - RING_HERE) < 1e-9
    top_env, bot_env = N.envelopes()
    P = RN.Part(PART, top_env, bot_env)
    drills, csks, _ = H.plan()
    eye_top, eye_bottom = eye_pocket.sections()
    m_top = lambda x, y: (x, y)
    m_bot = N.bottom_xy
    os.makedirs(OUT, exist_ok=True)
    dx, dy, dz, W152 = pl["dx"], pl["dy"], pl["dz"], pl["W152"]
    A = ["(eye front on the 108.2 x 107.7 x 20.5 offcut - TOP SIDE, zero front-left corner, Z on the top)",
         "(the front turned on its side, centred; L bracket front and left WITH A 5 MM SPACER ON THE LEFT LEG, clamp at the back)"]
    A += BP.START + H.tool_block(20, 12000, "T20")[1:] + SB.facing(W, L) + eye_top + [""]
    import ocl_finish as OF
    fin_top, fin_bot = OF.sections([P], "top"), OF.sections([P], "bottom")    # OpenCAMLib, in place of Fusion's finishing
    z0 = N.np.zeros((int(round(W / N.PX)), int(round(L / N.PX))))
    # outline last (Kai, 2026-12-04): carve inside the outline while the part is held all round
    A += RN.ring_section(P, "top", RN.TOP_ROUGH, RN.TOP_FINISH, "Inside the outline, 12 deep", which="inside")
    A += fin_top[PART]
    after = z0.copy(); BP.cut_lines(after, A, m_top)
    A += H.end_block() + BP.t3_block(H, [], OF.cone_rest([P], "top", after).get(PART, []))
    for _, tn, _, _ in H.PILOTS:
        items = [h for h in drills["top"] if h["T"] == tn]
        if items:
            A += H.drill_section("top", items, tn)
    A += H.tool_block(20, 12000, "The outline last - T20, the ring round the part 12 deep, one bit wide")
    A += RN.ring_section(P, "top", RN.TOP_ROUGH, RN.TOP_FINISH, "The outline, contours 12 deep, one bit wide", which="outline")
    A += H.end_block() + ["G28", "M30", ""]
    B = ["(eye front on the offcut - BOTTOM SIDE: turned over LIKE A PAGE (front edge stays at the front), 5 mm spacer on the bracket's left leg)",
         "(zero front-left corner again, Z on the new top)"]
    B += BP.START + H.tool_block(20, 12000, "T20")[1:] + eye_bottom + [""]
    B += RN.ring_section(P, "bottom", RN.BOT_ROUGH, RN.BOT_FINISH, "Inside the outline, %g deep" % RN.BOT_DEPTH, which="inside")
    B += fin_bot[PART]
    after = z0.copy(); BP.cut_lines(after, B, m_bot)
    rest_b = OF.cone_rest([P], "bottom", after).get(PART, [])
    B += H.end_block()
    for _, tn, _, _ in H.PILOTS:
        items = [h for h in drills["bottom"] if h["T"] == tn]
        if items:
            B += H.drill_section("bottom", items, tn)
    mine = [c for c in csks if c.get("open_bottom")]
    B += BP.t3_block(H, mine, rest_b)
    B += H.tool_block(20, 12000, "The outline last, then free the part - T20")
    B += RN.ring_section(P, "bottom", RN.BOT_ROUGH, RN.BOT_FINISH, "The outline, contours %g deep, one bit wide" % RN.BOT_DEPTH, which="outline")
    B += RN.through_section([P], "bottom", RN.THRU_ROUGH, RN.THRU_FINISH, RN.BOT_DEPTH, "Free the part")
    B += H.end_block() + ["G28", "M30", ""]
    z0 = N.np.zeros((int(round(W / N.PX)), int(round(L / N.PX))))
    import tabs as TB                                            # README, "Tabs"
    tab_list = TB.place([P]); tab_zones = TB.zones(tab_list)
    json.dump([(t[0], list(map(float, t[1])), list(map(float, t[2])), t[3]) for t in tab_list], open(os.path.join(OUT, "tabs.json"), "w"), indent=1)
    A, tabbed = TB.clamp(A, tab_zones, [P], "top")
    B, tabbed_b = TB.clamp(B, tab_zones, [P], "bottom")
    print("tabs:", len(tab_list), "moves held over them:", tabbed, tabbed_b, "edge heights", [round(t[3], 2) for t in tab_list])
    A, airA = H.drop_air(A, m_top, z0.copy()); B, airB = H.drop_air(B, m_bot, z0.copy())
    print("air passes dropped (dropped, passes): top", airA, "bottom", airB)
    plA, otA, slA = H.analyse(A, m_top, surf=z0); A = H.make_safe(A, plA, otA, slA)
    plB, otB, slB = H.analyse(B, m_bot, surf=z0); B = H.make_safe(B, plB, otB, slB)
    H.write_program(os.path.join(OUT, "front_TOP.cnc"), A)
    H.write_program(os.path.join(OUT, "front_BOTTOM.cnc"), B)
    rep = dict(block=[W, L, T], top="front_TOP.cnc", bottom="front_BOTTOM.cnc",
               safe_entries=[len([q for q in plA if q != "_patch"]), len([q for q in plB if q != "_patch"])],
               slowed=[len(slA), len(slB)], other_rapids_into_wood=[len(otA), len(otB)])
    json.dump(rep, open(os.path.join(OUT, "front.json"), "w"), indent=1); print(rep)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode == "export":
        export()
    elif mode == "build":
        build()
    else:
        py("export")
        write_blank()
        py("build", {"BLOCK1_LAYOUT": os.path.join(DIR, "layout.json")})
