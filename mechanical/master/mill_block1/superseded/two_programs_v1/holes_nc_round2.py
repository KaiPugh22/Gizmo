"""
Pilot holes (PCB corn-cob bits used as drills, slow pecks) and countersinks
(T3, 90 degrees, circles stepped down) for block 1, from holes.json, as G-code
sections in each setup's frame, and the step that joins every section into one
program per side. README.md, "Pilot holes and countersinks" and "Two programs".

    ~/.local/share/crown-cad/bin/python -I mechanical/master/mill_block1/holes_nc.py
"""
import json, math, os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nc_sim as N          # noqa: E402  (envelopes(): the parts' top and bottom surfaces)

W, L, T = N.W, N.L, N.T
SAFE = 20.0                 # the post's own clearance over the block's top
NEAR = 1.0                  # fast down to this far over a hole's mouth
REACH = 17.0                # deepest below either face of the block
PILOTS = [(3.0, 12, 3.0, 11.0), (2.0, 9, 2.0, 9.5), (0.9, 5, 1.0, 6.0)]   # (smallest hole, T, bit dia, deepest per side)
PECK, F_DRILL, S_DRILL = 0.5, 60, 12000
CSK_D, CSK_TIPS, F_CSK, S_CSK = 6.3, (0.5, 1.0, 1.45), 300, 12000          # T3's flutes are 1.54 long


def open_ends(top, bot, x, y, r, z0, z1):
    """Whether a hole's top and bottom mouths can be seen from above and below."""
    PX = N.PX
    a = np.linspace(0, 2 * math.pi, 24, endpoint=False)
    # Just outside the mouth, most of the way round: a groove or slot that
    # passes one side of a hole must not hide its mouth (plate1's 1.0 holes).
    ring = [(int((x + (r + 0.2) * math.cos(t)) / PX), int((y + (r + 0.2) * math.sin(t)) / PX)) for t in a]
    tv = np.array([top[i, j] for i, j in ring]); bv = np.array([bot[i, j] for i, j in ring])
    up = np.nanpercentile(tv, 80) <= z1 + 0.15 if not np.all(np.isnan(tv)) else False
    down = np.nanpercentile(bv, 20) >= z0 - 0.15 if not np.all(np.isnan(bv)) else False
    return bool(up), bool(down)


def plan():
    holes = json.load(open(os.path.join(HERE, "holes.json")))
    top, bot = N.envelopes()
    drills = {"top": [], "bottom": []}; csks = []; skipped = []
    # merge faces that share an axis (two half-cylinders, or the same hole split)
    groups = {}
    for h in holes:
        for f in h["faces"]:
            key = (h["part"], round(f["x"] / 0.3), round(f["y"] / 0.3), f["kind"], f.get("d"))
            g = groups.setdefault(key, dict(part=h["part"], x=f["x"], y=f["y"], kind=f["kind"], d=f.get("d"),
                                            d_top=f.get("d_top"), z0=f["z0"], z1=f["z1"]))
            g["z0"], g["z1"] = min(g["z0"], f["z0"]), max(g["z1"], f["z1"])
    for g in groups.values():
        if g["kind"] == "cone":
            if g["d_top"] and g["d_top"] < 8.0:
                csks.append(g)
            continue
        d = g["d"]
        pick = next((p for p in PILOTS if d >= p[0] - 1e-6), None)
        if d > 3.7 or pick is None:
            continue          # the 3.175 bit cuts the bigger ones
        _, tn, bd, cap = pick
        up, down = open_ends(top, bot, g["x"], g["y"], d / 2, g["z0"], g["z1"])
        length = g["z1"] - g["z0"]
        rec = dict(part=g["part"], x=g["x"], y=g["y"], d=d, T=tn, bit=bd, z0=g["z0"], z1=g["z1"], open_top=up, open_bottom=down)
        if up:
            stop = max(g["z0"], g["z1"] - cap, T - REACH)          # to the hole's own floor, no further
            drills["top"].append(dict(rec, start=g["z1"], stop=stop))
        if down:
            stop = min(g["z1"], g["z0"] + cap, REACH)
            if up and stop <= max(g["z0"] - 0.3, g["z1"] - cap):
                pass
            drills["bottom"].append(dict(rec, start=g["z0"], stop=stop))
        if not up and not down:
            skipped.append(rec)
    for g in csks:
        up, down = open_ends(top, bot, g["x"], g["y"], g["d_top"] / 2, g["z0"], g["z1"])
        g["open_bottom"] = down
    return drills, csks, skipped


def to_m(side, x, y, z):
    """Model -> machine, as fusion_block1.py's two setups put the zero."""
    if side == "top":
        return x, y, z - T
    return W - x, y, -z


def tool_block(tn, s, comment):
    return ["", "(%s)" % comment, "M400", "M9", "T%dM6 " % tn, "M400", "M851 S100", "S%d M3" % s, "G54", "M400", "M7"]


def end_block():
    return ["G0 Z%.1f" % SAFE, "M400", "M9", "M5", "M400", "M852"]


def drill_section(side, items, tn):
    out = tool_block(tn, S_DRILL, "Pilot holes, T%d used as a drill, %d mm pecks at F%d" % (tn, int(PECK * 10) / 10 if PECK >= 1 else 0, F_DRILL))
    out[1] = "(Pilot holes - T%d as a drill - %.1f mm pecks at F%d)" % (tn, PECK, F_DRILL)
    out.append("G0 Z%.1f" % SAFE)
    for h in sorted(items, key=lambda h: (round(h["y"] / 20), h["x"])):
        x, y, z_start = to_m(side, h["x"], h["y"], h["start"])
        _, _, z_stop = to_m(side, h["x"], h["y"], h["stop"])
        out += ["(%s, hole %.1f)" % (h["part"], h["d"]), "G0 X%.3f Y%.3f" % (x, y), "G0 Z%.3f" % (z_start + NEAR)]
        z = z_start
        while z > z_stop + 1e-6:
            z = max(z - PECK, z_stop)
            out.append("G1 Z%.3f F%d" % (z, F_DRILL))
            out.append("G0 Z%.3f" % (z_start + 0.5))
            if z > z_stop + 1e-6:
                out.append("G0 Z%.3f" % (z + 0.2))
        out.append("G0 Z%.1f" % SAFE)          # all the way up before moving on: the frame and the parts stand tall
    return out + end_block()


def csk_section(items):
    out = tool_block(3, S_CSK, "Countersinks - T3 90 deg - circles stepped down")
    out.append("G0 Z%.1f" % SAFE)
    R = CSK_D / 2
    for c in items:
        x, y, z_face = to_m("bottom", c["x"], c["y"], c["z0"])
        out += ["(%s countersink)" % c["part"], "G0 X%.3f Y%.3f" % (x, y), "G0 Z%.3f" % (z_face + NEAR)]
        for d in CSK_TIPS:
            rp = R - d
            out += ["G1 X%.3f Y%.3f F%d" % (x + rp, y, F_CSK), "G1 Z%.3f F%d" % (z_face - d, 100),
                    "G3 X%.3f Y%.3f I%.3f J0. F%d" % (x + rp, y, -rp, F_CSK), "G1 X%.3f Y%.3f" % (x, y)]
        out.append("G0 Z%.1f" % SAFE)
    return out + end_block()


F_SAFE_PLUNGE = 300         # a Fusion rapid that would meet wood is made a feed move at this


def rapids_into_wood(lines, to_model):
    """Line numbers of rapid moves that would meet wood, found by cutting the
    program into a plain block (z 0 on its top) as it runs."""
    nx, ny = int(round(W / N.PX)), int(round(L / N.PX))
    surf = np.zeros((nx, ny)); kern = {}
    mode, tool, feed = 0, 20, 1000.0; x = y = z = None; bad = set(); plunges = {}
    for i, raw in enumerate(lines):
        s = re.sub(r"\(.*?\)", "", raw).strip().upper()
        if not s:
            continue
        m = re.match(r"T(\d+)M6", s)
        if m:
            tool = int(m.group(1)); continue
        for g in re.findall(r"G(\d+)", s):
            if int(g) in (0, 1, 2, 3):
                mode = int(g)
        w = dict((a, float(b)) for a, b in re.findall(r"([XYZIJF])([-+]?\d*\.?\d+)", s))
        if "F" in w:
            feed = w["F"]
        if not any(k in w for k in "XYZ"):
            continue
        nx_, ny_, nz_ = w.get("X", x), w.get("Y", y), w.get("Z", z)
        straight_down = None not in (x, y, z, nx_, ny_, nz_) and abs(nx_ - x) < 1e-6 and abs(ny_ - y) < 1e-6 and nz_ < z
        if None not in (x, y, z, nx_, ny_, nz_) and min(z, nz_) < 0.5:
            pts = []
            if mode in (2, 3) and ("I" in w or "J" in w):
                cx, cy = x + w.get("I", 0.0), y + w.get("J", 0.0); r = math.hypot(x - cx, y - cy)
                a0 = math.atan2(y - cy, x - cx); a1 = math.atan2(ny_ - cy, nx_ - cx)
                if mode == 2:
                    while a1 >= a0 - 1e-9: a1 -= 2 * math.pi
                else:
                    while a1 <= a0 + 1e-9: a1 += 2 * math.pi
                n = max(2, int(abs(a1 - a0) * r / 0.2))
                pts = [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n), z + (nz_ - z) * k / n) for k in range(1, n + 1)]
            else:
                d = math.hypot(nx_ - x, ny_ - y)
                n = max(1, int(max(d, abs(nz_ - z)) / (N.PX * 0.7)))
                pts = [(x + (nx_ - x) * k / n, y + (ny_ - y) * k / n, z + (nz_ - z) * k / n) for k in range(1, n + 1)]
            if tool not in kern:
                kern[tool] = N.kernel(tool if tool in N.TOOLS else 20)
            r, kk = kern[tool]
            for sx, sy, sz in pts:
                mx, my = to_model(sx, sy)
                ci, cj = int(mx / N.PX), int(my / N.PX)
                i0, i1, j0, j1 = ci - r, ci + r + 1, cj - r, cj + r + 1
                a0_, b0_, a1_, b1_ = max(i0, 0), max(j0, 0), min(i1, nx), min(j1, ny)
                if a1_ <= a0_ or b1_ <= b0_:
                    continue
                sub = surf[a0_:a1_, b0_:b1_]; dk = kk[a0_ - i0:a1_ - i0, b0_ - j0:b1_ - j0]
                if mode == 0 and np.any(sub > sz + dk + 0.05):
                    bad.add(i)
                # a rapid straight down that stops within 0.5 of wood: a bit
                # re-measured after a tool change may be that far out
                if mode == 0 and straight_down and np.any(sub > sz + dk - NEAR_MISS):
                    bad.add(i)
                # a feed straight down into more than 0.5 of wood at a cutting feed
                if mode == 1 and straight_down and feed > F_PLUNGE and np.max(sub - (sz + dk)) > 0.5:
                    plunges[i] = feed
                np.minimum(sub, sz + dk, out=sub)
        x, y, z = nx_, ny_, nz_
    return bad, plunges


NEAR_MISS = 0.5
F_PLUNGE = 250              # a straight plunge into wood never faster than this


def slow_down(lines, bad, plunges=None):
    """Each rapid into (or just over) wood becomes a feed move, and each fast
    straight plunge into wood is slowed; the next line keeps its own mode and feed."""
    out = list(lines)
    for i in sorted(bad):
        s = out[i]
        out[i] = "G1 " + re.sub(r"G0\s*", "", s).strip() + " F%d" % F_SAFE_PLUNGE
        if i + 1 < len(out) and not re.search(r"G[0-3]\b", out[i + 1]) and re.search(r"[XYZ]", out[i + 1]):
            out[i + 1] = "G0 " + out[i + 1]
    for i, f in sorted((plunges or {}).items()):
        s = re.sub(r"\s*F[-+]?\d*\.?\d+", "", out[i]).strip()
        out[i] = s + " F%d" % F_PLUNGE
        j = i + 1
        while j < len(out) and not re.search(r"[XYZ]", re.sub(r"\(.*?\)", "", out[j])):
            j += 1
        if j < len(out) and "F" not in re.sub(r"\(.*?\)", "", out[j]):
            out[j] = out[j].rstrip() + " F%g" % f
    return out


def body(path):
    """A posted program's moves without its header comments and its ending."""
    lines = open(path).read().splitlines()
    start = next(i for i, s in enumerate(lines) if s.startswith("G90"))
    end = max(i for i, s in enumerate(lines) if s.strip() == "M852")
    return lines[start:end + 1]


def header(path, title):
    lines = open(path).read().splitlines()
    start = next(i for i, s in enumerate(lines) if s.startswith("G90"))
    head = [s for s in lines[:start] if s.startswith("(")]
    return ["(%s)" % title] + head[1:]


def main():
    drills, csks, skipped = plan()
    nc = os.path.join(HERE, "nc")
    parts_dir = os.path.join(HERE, "nc", "parts")
    # Top side: Fusion's setup 1, then its pilot holes.
    A = header(os.path.join(parts_dir, "block1_1_top.cnc"), "block 1 TOP SIDE - as it comes, zero front-left corner, Z on the top")
    A += body(os.path.join(parts_dir, "block1_1_top.cnc"))
    for _, tn, _, _ in PILOTS:
        items = [h for h in drills["top"] if h["T"] == tn]
        if items:
            A += drill_section("top", items, tn)
    A += ["G28", "M30", ""]
    # Bottom side: setup 2 up to its finishing, pilots, countersinks, the star chart, then the edges that free the parts.
    B = header(os.path.join(parts_dir, "block1_2_turned.cnc"),
               "block 1 BOTTOM SIDE - turned over like a page, zero front-left corner again, Z on the new top")
    B += body(os.path.join(parts_dir, "block1_2_turned.cnc"))
    for _, tn, _, _ in PILOTS:
        items = [h for h in drills["bottom"] if h["T"] == tn]
        if items:
            B += drill_section("bottom", items, tn)
    B += csk_section([c for c in csks if c.get("open_bottom")])
    eng = open(os.path.join(parts_dir, "block1_3_engrave.cnc")).read().splitlines()
    s0 = eng.index("(Star chart)"); s1 = max(i for i, s in enumerate(eng) if s.strip() == "M852")
    B += [""] + ["M400", "M9"] + eng[s0 + 1:s1 + 1]
    edges = body(os.path.join(parts_dir, "block1_4_edges_free.cnc"))
    B += [s for s in edges if not s.startswith(("G90", "G17", "G21"))]
    B += ["G28", "M30", ""]
    badA, plA = rapids_into_wood(A, lambda x, y: (x, y))
    badB, plB = rapids_into_wood(B, lambda x, y: (W - x, y))
    A, B = slow_down(A, badA, plA), slow_down(B, badB, plB)
    print("rapids into or just over wood made feed moves: top %d, bottom %d" % (len(badA), len(badB)))
    print("fast plunges into wood slowed to F%d: top %d, bottom %d" % (F_PLUNGE, len(plA), len(plB)))
    for i in sorted(badA): print("   top line %d: %s" % (i + 1, A[i]))
    for i in sorted(badB): print("   bottom line %d: %s" % (i + 1, B[i]))
    open(os.path.join(nc, "block1_TOP.cnc"), "w").write("\n".join(A))
    open(os.path.join(nc, "block1_BOTTOM.cnc"), "w").write("\n".join(B))
    rep = dict(pilots_top=len(drills["top"]), pilots_bottom=len(drills["bottom"]),
               countersinks=len([c for c in csks if c.get("open_bottom")]), countersinks_not_open=len([c for c in csks if not c.get("open_bottom")]),
               holes_closed_both_ends=skipped, drills=drills, countersinks_list=csks)
    json.dump(rep, open(os.path.join(HERE, "holes_nc.json"), "w"), indent=1)
    for side in ("top", "bottom"):
        for h in drills[side]:
            print(side, h["part"], "T%d" % h["T"], "hole %.1f" % h["d"], "z %.2f -> %.2f" % (h["start"], h["stop"]))
    print("countersinks", rep["countersinks"], "not open", rep["countersinks_not_open"], "closed holes", len(skipped))
    for c in csks:
        print("  csk", c["part"], c["x"], c["y"], "face z %.3f" % c["z0"], "open below", c.get("open_bottom"))


if __name__ == "__main__":
    main()
