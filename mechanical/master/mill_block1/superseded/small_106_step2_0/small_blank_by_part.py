"""
Some of block 1's parts on a small oak offcut, 106 x 106 x 20, one part at a
time as by_part_nc.py does, for Kai to run the evening of 2026-12-03 while the
first block settles. The parts keep their orientation and only move (and drop
1.5, the blank being 20 thick, not 21.5), so Fusion's passes, the holes and the
star chart are the 152 block's, moved. README.md, "The small offcut".

    ~/.local/share/crown-cad/bin/python -I mechanical/master/mill_block1/small_blank.py

Writes small_106/ (layout, moved part models, holes) and nc/small_106/.
"""
import itertools, json, math, os, re, struct, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SMALL = os.path.join(HERE, "small_106")
OUT = os.path.join(HERE, "nc", "small_106")
BLANK = (106.0, 106.0, 20.0)
CANDIDATES = ["hub_cover_L", "hub_cover_R", "plate2_L", "plate2_R", "plate1_L", "plate1_R"]
SIDE, FRONT, BACK, GAP = 9.25, 9.6, 5.0, 7.0      # as block1_parts.py: wood for the bracket and clamp, 7 between parts
NP = 0.2                                          # nesting grid


def py(mode, env=None):
    e = dict(os.environ); e.update(env or {})
    subprocess.run([sys.executable, "-I", os.path.abspath(__file__), mode], check=True, env=e)


# ------------------------------------------------------------ 1. the 152 block's passes, per part
def export():
    import numpy as np
    sys.path.insert(0, HERE)
    import by_part_nc as BP, holes_nc as H, nc_sim as N
    LAY = json.load(open(os.path.join(HERE, "block1_layout.json")))
    W = N.W
    parts_dir = os.path.join(HERE, "nc", "parts")
    top_body = H.moved_x(H.body(os.path.join(parts_dir, "block1_1_top.cnc")), LAY.get("shift_x", 0.0))
    turned = H.moved_x(H.body(os.path.join(parts_dir, "block1_2_turned.cnc")), (W - LAY.get("fusion_block_w", W)) - LAY.get("shift_x", 0.0))
    eng = open(os.path.join(parts_dir, "block1_3_engrave.cnc")).read().splitlines()
    names = list(LAY["parts"])
    boxes = {n: LAY["parts"][n]["box"] for n in names}
    lab = BP.near_map(names)
    it = BP.by_part(top_body, BP.TOP_OPS, lambda x, y: (x, y), boxes, names, lab)
    ib = BP.by_part(turned, BP.BOT_OPS, lambda x, y: (W - x, y), boxes, names, lab)
    out = dict(W=W, L=N.L, T=N.T, parts={})
    masks = {}
    for n in CANDIDATES:
        t, _ = N.envelopes([n]); m = np.isfinite(t)
        I, J = np.nonzero(m)
        masks[n] = m[I.min():I.max() + 1, J.min():J.max() + 1]
        out["parts"][n] = dict(top=[BP.piece_code(c) for c in it[n]], bottom=[BP.piece_code(c) for c in ib[n]],
                               engrave=BP.engrave_for(eng, n) if any(s.startswith("(%s:" % n) for s in eng) else [],
                               i0=int(I.min()), j0=int(J.min()), record=LAY["parts"][n])
    os.makedirs(SMALL, exist_ok=True)
    json.dump(out, open(os.path.join(SMALL, "pieces_from_152.json"), "w"))
    np.savez_compressed(os.path.join(SMALL, "masks_152.npz"), **masks)


# ------------------------------------------------------------ 2. nest
def nest():
    import numpy as np
    from scipy.ndimage import distance_transform_edt, zoom
    from scipy.signal import fftconvolve
    src = json.load(open(os.path.join(SMALL, "pieces_from_152.json")))
    mk = np.load(os.path.join(SMALL, "masks_152.npz"))
    W, L, T = BLANK
    gx, gy = int(round(W / NP)), int(round(L / NP))
    f = 0.1 / NP
    masks = {n: zoom(mk[n].astype(float), f, order=1) > 0.05 for n in CANDIDATES}

    def place(order):
        occ = np.zeros((gx, gy), bool); placed = {}
        for n in order:
            m = masks[n]; mw, mh = m.shape
            keep_out = distance_transform_edt(~occ) * NP < GAP if occ.any() else occ
            hit = fftconvolve(keep_out.astype(float), m[::-1, ::-1].astype(float), mode="valid") > 0.5
            # hit[i, j]: the mask's corner at (i, j) overlaps the keep-out
            i_lo, j_lo = int(math.ceil(SIDE / NP)), int(math.ceil(FRONT / NP))
            i_hi, j_hi = int((W - SIDE) / NP) - mw, int((L - BACK) / NP) - mh
            if i_hi < i_lo or j_hi < j_lo:
                return None
            ok = ~hit[i_lo:i_hi + 1, j_lo:j_hi + 1]
            if not ok.any():
                return None
            jj, ii = np.nonzero(ok.T)              # lowest y first, then lowest x
            i, j = int(ii[0]) + i_lo, int(jj[0]) + j_lo
            occ[i:i + mw, j:j + mh] |= m
            placed[n] = (i * NP, j * NP)
        return placed
    best = None
    for size in range(len(CANDIDATES), 0, -1):
        for subset in itertools.combinations(CANDIDATES, size):
            for order in itertools.permutations(subset):
                p = place(order)
                if p:
                    best = p; break
            if best:
                break
        if best:
            break
    # moves, from each part's corner in the 152 block to its corner here
    moves = {}
    for n, (x, y) in best.items():
        r = src["parts"][n]
        moves[n] = (round(x - r["i0"] * 0.1, 3), round(y - r["j0"] * 0.1, 3))
    json.dump(dict(blank=BLANK, moves=moves), open(os.path.join(SMALL, "nest.json"), "w"), indent=1)
    print("fits:", moves)
    return moves


# ------------------------------------------------------------ 3. the small blank's layout, models and holes
def stl_moved(src, dst, dx, dy, dz):
    b = bytearray(open(src, "rb").read())
    n = struct.unpack("<I", b[80:84])[0]
    for k in range(n):
        o = 84 + 50 * k + 12
        for v in range(3):
            x, y, z = struct.unpack_from("<3f", b, o + 12 * v)
            struct.pack_into("<3f", b, o + 12 * v, x + dx, y + dy, z + dz)
    open(dst, "wb").write(bytes(b))


def write_blank(moves):
    src = json.load(open(os.path.join(SMALL, "pieces_from_152.json")))
    W, L, T = BLANK; dz = T - src["T"]
    os.makedirs(os.path.join(SMALL, "parts"), exist_ok=True)
    parts = {}
    for n, (dx, dy) in moves.items():
        r = dict(src["parts"][n]["record"])
        x0, y0, x1, y1 = r["box"]
        r["box"] = [x0 + dx, y0 + dy, x1 + dx, y1 + dy]
        r["z_bottom"] += dz; r["z_top"] += dz
        r["moved_from_152"] = [dx, dy, dz]
        parts[n] = r
        stl_moved(os.path.join(HERE, "parts", n + ".stl"), os.path.join(SMALL, "parts", n + ".stl"), dx, dy, dz)
    holes = []
    for h in json.load(open(os.path.join(HERE, "holes.json"))):
        if h["part"] in moves:
            dx, dy = moves[h["part"]]
            h = dict(h, x=h["x"] + dx, y=h["y"] + dy,
                     faces=[dict(f, x=f["x"] + dx, y=f["y"] + dy, z0=f["z0"] + dz, z1=f["z1"] + dz) for f in h["faces"]])
            holes.append(h)
    json.dump(holes, open(os.path.join(SMALL, "holes.json"), "w"), indent=1)
    json.dump(dict(block=list(BLANK), parts=parts, parts_dir=os.path.join(SMALL, "parts"),
                   holes_file=os.path.join(SMALL, "holes.json"), shift_x=0.0, fusion_block_w=W,
                   frame="as block1_layout.json; parts moved from the 152 block, orientation kept"),
              open(os.path.join(SMALL, "layout.json"), "w"), indent=1)


# ------------------------------------------------------------ 4. programs, in the small blank's world
def moved_words(lines, fx, dy, dz):
    """X -> fx(X), Y + dy, Z + dz, outside comments; I and J (relative) stay."""
    def one(line):
        parts = re.split(r"(\(.*?\))", line)
        out = []
        for q in parts:
            if q.startswith("("):
                out.append(q); continue
            q = re.sub(r"X([-+]?(?:\d+\.?\d*|\.\d+))", lambda m: "X%.3f" % fx(float(m.group(1))), q)
            q = re.sub(r"Y([-+]?(?:\d+\.?\d*|\.\d+))", lambda m: "Y%.3f" % (float(m.group(1)) + dy), q)
            if dz:
                q = re.sub(r"Z([-+]?(?:\d+\.?\d*|\.\d+))", lambda m: "Z%.3f" % (float(m.group(1)) + dz), q)
            out.append(q)
        return "".join(out)
    return [one(s) for s in lines]


def facing(W, L):
    """0.5 off the top, passes along Y past the front and back, as the big block's."""
    D = 3.175; step = 0.75 * D
    out = ["", "(Face the top - 0.5, passes along Y past every edge)", "G0 Z15.0"]
    x = -D / 2 - 0.5; up = True
    out += ["G0 X%.3f Y%.3f" % (x, -4.0), "G0 Z1.0", "G1 Z-0.500 F280"]
    while x < W + D / 2 + 0.5:
        out.append("G1 Y%.3f F940" % (L + 4.0 if up else -4.0))
        up = not up
        x = min(x + step, W + D / 2 + 0.5)
        out.append("G1 X%.3f" % x)
    out.append("G1 Y%.3f" % (L + 4.0 if up else -4.0))
    out.append("G0 Z15.0")
    return out


def build():
    sys.path.insert(0, HERE)
    import holes_nc as H, ring_nc as RN, nc_sim as N, by_part_nc as BP
    src = json.load(open(os.path.join(SMALL, "pieces_from_152.json")))
    moves = json.load(open(os.path.join(SMALL, "nest.json")))["moves"]
    W, L, T = N.W, N.L, N.T
    dW, dz = src["W"] - W, T - src["T"]
    top_env, bot_env = N.envelopes()
    P = {n: RN.Part(n, top_env, bot_env) for n in moves}
    drills, csks, _ = H.plan()
    m_top, m_bot = (lambda x, y: (x, y)), (lambda x, y: (W - x, y))
    order = RN.order({n: P[n].centre for n in P}, (0.0, 0.0))
    os.makedirs(OUT, exist_ok=True)
    s_top = N.np.zeros((int(round(W / N.PX)), int(round(L / N.PX)))); s_bot = s_top.copy()
    report = []
    for k, n in enumerate(order, 1):
        dx, dy = moves[n]
        fx_top = lambda X, dx=dx: X + dx
        fx_bot = lambda X, dx=dx: X - dW - dx
        A = ["(small offcut, part %d of %d: %s - TOP SIDE, %s, zero front-left corner, Z on the top)"
             % (k, len(order), n, "face it first" if k == 1 else "faced already, back on the tape"),
             "(oak %g x %g x %g; T20 compression bit first)" % (W, L, T)]
        A += BP.START + H.tool_block(20, 12000, "T20")[1:]
        if k == 1:
            A += facing(W, L)
        A += RN.ring_section(P[n], "top", RN.TOP_ROUGH, RN.TOP_FINISH, "Round the part, contours 12 deep")
        A += ["", "(Inside the part - %s - Fusion's passes, moved here)" % n]
        for piece in src["parts"][n]["top"]:
            A += moved_words(piece, fx_top, dy, 0.0)
        A += H.end_block()
        for _, tn, _, _ in H.PILOTS:
            items = [h for h in drills["top"] if h["T"] == tn and h["part"] == n]
            if items:
                A += H.drill_section("top", items, tn)
        A += ["G28", "M30", ""]
        B = ["(small offcut, part %d of %d: %s - BOTTOM SIDE, turned over like a page, zero front-left corner again, Z on the new top)"
             % (k, len(order), n), "(oak %g x %g x %g)" % (W, L, T)]
        B += BP.START + H.tool_block(20, 12000, "T20")[1:]
        B += RN.ring_section(P[n], "bottom", RN.BOT_ROUGH, RN.BOT_FINISH, "Round the part, contours %g deep" % RN.BOT_DEPTH)
        B += ["", "(Inside the part - %s - Fusion's passes, moved here)" % n]
        for piece in src["parts"][n]["bottom"]:
            B += moved_words(piece, fx_bot, dy, -dz)
        B += H.end_block()
        for _, tn, _, _ in H.PILOTS:
            items = [h for h in drills["bottom"] if h["T"] == tn and h["part"] == n]
            if items:
                B += H.drill_section("bottom", items, tn)
        mine = [c for c in csks if c.get("open_bottom") and c["part"] == n]
        if mine:
            B += H.csk_section(mine)
        if src["parts"][n]["engrave"]:
            B += H.tool_block(2, 12000, "Star chart - T2")
            B += ["G0 Z5.000"] + moved_words(src["parts"][n]["engrave"], fx_bot, dy, -dz) + ["G0 Z5.000"] + H.end_block()
        B += H.tool_block(20, 12000, "Free the part - T20, a slot round it %g to %g deep" % (RN.BOT_DEPTH, RN.DEEPEST))
        B += RN.through_section([P[n]], "bottom", RN.THRU_ROUGH, RN.THRU_FINISH, RN.BOT_DEPTH, "Free the part - %s" % n)
        B += H.end_block() + ["G28", "M30", ""]
        plA, otA, slA = H.analyse(A, m_top, surf=s_top); A = H.make_safe(A, plA, otA, slA); BP.cut_lines(s_top, A, m_top)
        plB, otB, slB = H.analyse(B, m_bot, surf=s_bot); B = H.make_safe(B, plB, otB, slB); BP.cut_lines(s_bot, B, m_bot)
        fa = os.path.join(OUT, "%02d_%s_TOP.cnc" % (k, n)); fb = os.path.join(OUT, "%02d_%s_BOTTOM.cnc" % (k, n))
        open(fa, "w").write("\n".join(A)); open(fb, "w").write("\n".join(B))
        r = dict(part=n, top=os.path.basename(fa), bottom=os.path.basename(fb),
                 safe_entries=[len([q for q in plA if q != "_patch"]), len([q for q in plB if q != "_patch"])],
                 slowed=[len(slA), len(slB)], other_rapids_into_wood=[len(otA), len(otB)])
        report.append(r); print(r)
    json.dump(dict(order=order, block=[W, L, T], programs=report), open(os.path.join(OUT, "by_part.json"), "w"), indent=1)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode == "export":
        export()
    elif mode == "build":
        build()
    else:
        py("export")
        write_blank(nest())
        py("build", {"BLOCK1_LAYOUT": os.path.join(SMALL, "layout.json")})
