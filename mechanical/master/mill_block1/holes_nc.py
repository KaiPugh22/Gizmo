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
PECK, F_DRILL, S_DRILL = 1.0, 150, 10000     # pecks 0.5 for bits under 2 mm (drill_section)
CSK_D, CSK_TIPS, F_CSK, S_CSK = 6.3, (0.5, 1.0, 1.45), 600, 10000          # T3's flutes are 1.54 long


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
    holes = json.load(open(N.LAY.get("holes_file") or os.path.join(HERE, "holes.json")))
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
    bx, by = N.bottom_xy(x, y)
    return bx, by, -z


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
        z = z_start; peck = PECK if h["bit"] >= 2.0 else 0.5
        while z > z_stop + 1e-6:
            z = max(z - peck, z_stop)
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


F_PLUNGE = 360              # no straight move down into wood faster than this (the adaptive preset's plunge)
PECK_T20 = 1.5              # and no more than this at a time, then back up to clear the chips
LIFT_OVER = 0.5             # rapids stop this far over the highest wood under the bit


def analyse(lines, to_model, surf=None):
    """Cut the program into a plain block (z 0 on its top) as it runs, and
    find every move down onto wood. For each, the highest wood under the whole
    bit is read before the move, so a plunge is judged by its full depth.
    Returns {line: (z_before, z_target, wood_top, mode, feed, tool)} for the
    straight moves down that go more than 0.5 into wood (or a rapid that stops
    within LIFT_OVER of it), and the set of other rapids that meet wood."""
    nx, ny = int(round(W / N.PX)), int(round(L / N.PX))
    surf = np.zeros((nx, ny)) if surf is None else surf.copy(); kern = {}     # surf: the block as already cut, if not plain
    mode, tool, feed = 0, 20, 1000.0; x = y = z = None
    plunges, other, slow = {}, set(), {}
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
        w = dict((k, float(v)) for k, v in re.findall(r"([XYZIJF])([-+]?\d*\.?\d+)", s))
        if "F" in w:
            feed = w["F"]
        if not any(k in w for k in "XYZ"):
            continue
        nx_, ny_, nz_ = w.get("X", x), w.get("Y", y), w.get("Z", z)
        if None in (x, y, z, nx_, ny_, nz_):
            x, y, z = nx_, ny_, nz_; continue
        if tool not in kern:
            kern[tool] = N.kernel(tool if tool in N.TOOLS else 20)
        r, kk = kern[tool]

        def window(sx, sy):
            mx, my = to_model(sx, sy)
            ci, cj = int(mx / N.PX), int(my / N.PX)
            i0, i1, j0, j1 = ci - r, ci + r + 1, cj - r, cj + r + 1
            a0_, b0_, a1_, b1_ = max(i0, 0), max(j0, 0), min(i1, nx), min(j1, ny)
            if a1_ <= a0_ or b1_ <= b0_:
                return None, None
            return surf[a0_:a1_, b0_:b1_], kk[a0_ - i0:a1_ - i0, b0_ - j0:b1_ - j0]

        straight_down = abs(nx_ - x) < 1e-6 and abs(ny_ - y) < 1e-6 and nz_ < z - 1e-6
        if straight_down and min(z, nz_) < 0.5:
            sub, dk = window(x, y)
            if sub is not None:
                inside = np.isfinite(dk)
                over = (sub - (nz_ + dk))[inside]          # wood above the bit's own profile at the target
                wood_top = float((sub - dk)[inside].max())  # where the bit's tip first touches wood
                deep = float(over.max()) if over.size else 0.0
                if (mode == 1 and deep > 0.5 and (feed > F_PLUNGE or deep > PECK_T20 + 1e-6)) or \
                        (mode == 0 and nz_ < wood_top + LIFT_OVER - 0.01):
                    plunges[i] = (z, nz_, wood_top, mode, feed, tool)
        if mode == 1 and not straight_down and nz_ < z - 1e-6 and min(z, nz_) < 0.5 and feed > F_PLUNGE:
            dxy = math.hypot(nx_ - x, ny_ - y)
            steep = dxy < N.TOOLS.get(tool, (3.175,))[0] / 2 or math.degrees(math.atan2(z - nz_, dxy)) > 20.0
            if steep:
                sub, dk = window(x, y)
                if sub is not None:
                    over = (sub - (nz_ + dk))[np.isfinite(dk)]
                    if over.size and float(over.max()) > 0.5:
                        slow[i] = feed
        if min(z, nz_) < 0.5:
            pts = []
            if mode in (2, 3) and ("I" in w or "J" in w):
                cx, cy = x + w.get("I", 0.0), y + w.get("J", 0.0); rr = math.hypot(x - cx, y - cy)
                a0 = math.atan2(y - cy, x - cx); a1 = math.atan2(ny_ - cy, nx_ - cx)
                if mode == 2:
                    while a1 >= a0 - 1e-9: a1 -= 2 * math.pi
                else:
                    while a1 <= a0 + 1e-9: a1 += 2 * math.pi
                n = max(2, int(abs(a1 - a0) * rr / 0.2))
                pts = [(cx + rr * math.cos(a0 + (a1 - a0) * k / n), cy + rr * math.sin(a0 + (a1 - a0) * k / n), z + (nz_ - z) * k / n) for k in range(1, n + 1)]
            else:
                d = math.hypot(nx_ - x, ny_ - y)
                n = max(1, int(max(d, abs(nz_ - z)) / (N.PX * 0.7)))
                pts = [(x + (nx_ - x) * k / n, y + (ny_ - y) * k / n, z + (nz_ - z) * k / n) for k in range(1, n + 1)]
            for sx, sy, sz in pts:
                sub, dk = window(sx, sy)
                if sub is None:
                    continue
                if mode == 0 and not straight_down and np.any(sub > sz + dk + 0.05):
                    other.add(i)
                np.minimum(sub, sz + dk, out=sub)
        x, y, z = nx_, ny_, nz_
    return plunges, other, slow


def restore(line, mode, feed):
    """The line after an inserted sequence, given back the mode and the feed the
    program had: the feed only if the line is itself a feed move."""
    nxt = re.sub(r"\(.*?\)", "", line)
    g = re.findall(r"G([0-3])\b", nxt)
    eff = int(g[-1]) if g else mode
    if not g:
        line = ("G%d " % mode) + line
    if eff in (1, 2, 3) and "F" not in nxt:
        line = line.rstrip() + " F%g" % feed
    return line


def make_safe(lines, plunges, other, slow=None):
    """Each flagged move down becomes: a rapid to LIFT_OVER over the wood, then
    pecks of PECK_T20 at F_PLUNGE, each followed by a lift back to the start.
    Other rapids into wood become feeds. The line after keeps its own mode and feed."""
    out = []
    for i, line in enumerate(lines):
        if i in plunges:
            z0, z1, top, mode, feed, tool = plunges[i]
            start = min(z0, top + LIFT_OVER)
            seq = ["(safe entry, %s: %.2f into wood)" % ("rapid" if mode == 0 else "plunge", max(0.0, top - z1))]
            if start < z0 - 1e-6:
                seq.append("G0 Z%.3f" % start)
            zz = start
            while zz > z1 + 1e-6:
                zz = max(z1, zz - PECK_T20)
                seq.append("G1 Z%.3f F%d" % (zz, F_PLUNGE))
                if zz > z1 + 1e-6:
                    seq.append("G0 Z%.3f" % start)
                    seq.append("G1 Z%.3f F%d" % (zz + 0.1, F_PLUNGE))
            out += seq
            # restore the mode and feed the program had for the line that follows
            j = i + 1
            while j < len(lines) and not re.search(r"[XYZ]", re.sub(r"\(.*?\)", "", lines[j])):
                j += 1
            if j < len(lines):
                plunges.setdefault("_patch", {})[j] = restore(lines[j], mode, feed)
            continue
        patch = plunges.get("_patch", {})
        if i in patch:
            line = patch[i]
        if slow and i in slow:
            line = re.sub(r"\s*F[-+]?\d*\.?\d+", "", line).rstrip() + " F%d" % F_PLUNGE
            j = i + 1
            while j < len(lines) and not re.search(r"[XYZ]", re.sub(r"\(.*?\)", "", lines[j])):
                j += 1
            if j < len(lines) and j not in plunges and j not in slow:
                plunges.setdefault("_patch", {})[j] = restore(plunges.get("_patch", {}).get(j, lines[j]), 1, slow[i])
        if i in other:
            line = "G1 " + re.sub(r"G0\s*", "", line).strip() + " F%d" % F_PLUNGE
        out.append(line)
    return out


TRAVEL_PAST = 2.5           # mm past the block's left and right edges any move may go: the facing's reach
TRAVEL_PAST_Y = 4.5         # and past the front and back (the facing runs on past them in Y)
Z_TOP, Z_BOTTOM = 20.0, -(REACH + 0.05)


class TravelError(RuntimeError):
    pass


def check_travel(lines, name, W_=None, L_=None):
    """Every point a program moves through, arcs swept in full, must lie over
    the block plus the facing's margin, and between Z_TOP and Z_BOTTOM. The
    work zero sits wherever the block sits, so the block is the only travel
    this program can count on: README, "Travel check". Raises TravelError
    naming the first move outside, so no file is written with one."""
    W_ = W if W_ is None else W_; L_ = L if L_ is None else L_
    x0, x1, y0, y1 = -TRAVEL_PAST, W_ + TRAVEL_PAST, -TRAVEL_PAST_Y, L_ + TRAVEL_PAST_Y
    x = y = z = None; mode = 0; absolute = None
    for i, raw in enumerate(lines, 1):
        s = re.sub(r"\(.*?\)", "", raw).strip().upper()
        if not s:
            continue
        if re.search(r"\bG91\b", s):
            raise TravelError("%s line %d: relative mode (G91): %s" % (name, i, raw))
        if re.search(r"\bG90\b", s):
            absolute = True
        if re.match(r"G28\b", s) or re.match(r"G53\b", s):
            continue                                   # machine home / machine coordinates: not work travel
        for g in re.findall(r"G(\d+)", s):
            if int(g) in (0, 1, 2, 3):
                mode = int(g)
        w = dict((k, float(v)) for k, v in re.findall(r"([XYZIJ])([-+]?(?:\d+\.?\d*|\.\d+))", s))
        if not any(k in w for k in "XYZ"):
            continue
        if absolute is None:
            raise TravelError("%s line %d: a move before G90: %s" % (name, i, raw))
        nx_, ny_, nz_ = w.get("X", x), w.get("Y", y), w.get("Z", z)
        pts = [(nx_, ny_, nz_)]
        if mode in (2, 3) and ("I" in w or "J" in w) and x is not None:
            cx, cy = x + w.get("I", 0.0), y + w.get("J", 0.0); rr = math.hypot(x - cx, y - cy)
            a0 = math.atan2(y - cy, x - cx); a1 = math.atan2(ny_ - cy, nx_ - cx)
            if mode == 2:
                while a1 >= a0 - 1e-9: a1 -= 2 * math.pi
            else:
                while a1 <= a0 + 1e-9: a1 += 2 * math.pi
            n = max(4, int(abs(a1 - a0) * rr / 0.5))
            pts = [(cx + rr * math.cos(a0 + (a1 - a0) * k / n), cy + rr * math.sin(a0 + (a1 - a0) * k / n), nz_) for k in range(n + 1)]
        for px, py, pz in pts:
            if (px is not None and not x0 <= px <= x1) or (py is not None and not y0 <= py <= y1) \
                    or (pz is not None and not Z_BOTTOM <= pz <= Z_TOP):
                raise TravelError("%s line %d goes to X %s Y %s Z %s, outside X %.1f..%.1f Y %.1f..%.1f Z %.2f..%.1f: %s"
                                  % (name, i, px, py, pz, x0, x1, y0, y1, Z_BOTTOM, Z_TOP, raw.strip()))
        x, y, z = nx_, ny_, nz_


def write_program(path, lines, W_=None, L_=None):
    """The only way the scripts write a program: checked first."""
    check_travel(lines, os.path.basename(path), W_, L_)
    open(path, "w").write("\n".join(lines))


def body(path):
    """A posted program's moves without its header comments and its ending."""
    lines = open(path).read().splitlines()
    start = next(i for i, s in enumerate(lines) if s.startswith("G90"))
    end = max(i for i, s in enumerate(lines) if s.strip() == "M852")
    return lines[start:end + 1]


def moved_x(lines, dx):
    """Fusion's posted moves, made on the block width it was given, moved dx in
    X for the block as it is: README, "Block width"."""
    def one(line):
        parts = re.split(r"(\(.*?\))", line)
        return "".join(q if q.startswith("(") else re.sub(r"X([-+]?(?:\d+\.?\d*|\.\d+))", lambda m: "X" + (("%.3f" % (float(m.group(1)) + dx)).rstrip("0").rstrip(".") or "0"), q) for q in parts)
    return [one(l) for l in lines] if abs(dx) > 1e-9 else lines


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
    import eye_pocket
    eye_top, eye_bottom = eye_pocket.sections()
    LAY = json.load(open(os.path.join(HERE, "block1_layout.json")))
    dx_top = LAY.get("shift_x", 0.0)                                       # setup 1: x as the model
    dx_bottom = (W - LAY.get("fusion_block_w", W)) - LAY.get("shift_x", 0.0)   # setup 2: W - x
    top_body = moved_x(body(os.path.join(parts_dir, "block1_1_top.cnc")), dx_top)
    turned = moved_x(body(os.path.join(parts_dir, "block1_2_turned.cnc")), dx_bottom)
    # Round the parts: ring_nc.py's contours, part by part, each followed by
    # Fusion's own passes inside that part (README, "Part by part").
    import ring_nc as RN
    top_env, bot_env = N.envelopes()
    P = {n: RN.Part(n, top_env, bot_env) for n in LAY["parts"]}
    boxes = {n: LAY["parts"][n]["box"] for n in LAY["parts"]}
    spans = []

    def by_part(body_lines, titles, to_model):
        got = {n: [] for n in P}
        for t in titles:
            for c in RN.chunks(RN.op_lines(body_lines, t), to_model, boxes):
                if c["part"] is None:
                    continue
                if c.get("spans", 1) > 1:
                    spans.append((t, c["part"], c["spans"]))
                got[c["part"]].append(c)
        return got
    k = top_body.index("(2 Rough round the parts)")          # the facing, then the eye's bore
    A += top_body[:k] + eye_top + [""]
    inside = by_part(top_body, ["3 Rough inside the parts", "5 Finish walls inside the parts", "6 Finish tops and floors"], lambda x, y: (x, y))
    for n in RN.order({n: P[n].centre for n in P}, (0.0, 0.0)):
        A += RN.ring_section(P[n], "top", RN.TOP_ROUGH, RN.TOP_FINISH, "Round the part, contours 12 deep")
        A += ["", "(Inside the part - %s - Fusion's passes 3, 5, 6)" % n]
        for c in inside[n]:
            A += RN.chunk_code(c)
    A += end_block()
    for _, tn, _, _ in PILOTS:
        items = [h for h in drills["top"] if h["T"] == tn]
        if items:
            A += drill_section("top", items, tn)
    A += ["G28", "M30", ""]
    # Bottom side: the eye's bore, then part by part as on the top; pilots,
    # countersinks, the star chart; then the cut that frees the parts, level by level over all of them.
    B = header(os.path.join(parts_dir, "block1_2_turned.cnc"),
               "block 1 BOTTOM SIDE - turned over like a page, zero front-left corner again, Z on the new top")
    k = turned.index("M7") + 1
    B += turned[:k] + eye_bottom + [""]
    inside = by_part(turned, ["2 Rough inside the parts", "3 Finish walls inside the parts", "4 Finish tops and floors"], lambda x, y: (W - x, y))
    for n in RN.order({n: P[n].centre for n in P}, (W, 0.0)):
        B += RN.ring_section(P[n], "bottom", RN.BOT_ROUGH, RN.BOT_FINISH, "Round the part, contours 9 deep")
        B += ["", "(Inside the part - %s - Fusion's passes 2, 3, 4)" % n]
        for c in inside[n]:
            B += RN.chunk_code(c)
    B += end_block()
    for _, tn, _, _ in PILOTS:
        items = [h for h in drills["bottom"] if h["T"] == tn]
        if items:
            B += drill_section("bottom", items, tn)
    B += csk_section([c for c in csks if c.get("open_bottom")])
    eng = open(os.path.join(parts_dir, "block1_3_engrave.cnc")).read().splitlines()
    s0 = eng.index("(Star chart)"); s1 = max(i for i, s in enumerate(eng) if s.strip() == "M852")
    B += [""] + ["M400", "M9"] + eng[s0 + 1:s1 + 1]
    B += tool_block(20, 12000, "Free the parts - T20 contours 9 to 17 deep, level by level over every part")
    B += RN.through_section([P[n] for n in RN.order({n: P[n].centre for n in P}, (W, 0.0))], "bottom",
                            RN.THRU_ROUGH, RN.THRU_FINISH, RN.BOT_DEPTH, "Free the parts - level by level, all parts free only at the last")
    B += end_block()
    B += ["G28", "M30", ""]
    print("Fusion pieces touching more than one part:", len(spans), spans[:10])
    plA, otA, slA = analyse(A, lambda x, y: (x, y))
    plB, otB, slB = analyse(B, lambda x, y: (W - x, y))
    deepA = sorted(((v[2] - v[1], k) for k, v in plA.items() if k != "_patch"), reverse=True)[:5]
    deepB = sorted(((v[2] - v[1], k) for k, v in plB.items() if k != "_patch"), reverse=True)[:5]
    A, B = make_safe(A, plA, otA, slA), make_safe(B, plB, otB, slB)
    print("steep moves down into wood slowed to F%d: top %d, bottom %d" % (F_PLUNGE, len(slA), len(slB)))
    print("moves down onto wood made safe (rapid over, pecks at F%d): top %d, bottom %d; other rapids into wood: %d, %d"
          % (F_PLUNGE, len([k for k in plA if k != "_patch"]), len([k for k in plB if k != "_patch"]), len(otA), len(otB)))
    print("   deepest top", [(round(d, 2), k + 1) for d, k in deepA], "bottom", [(round(d, 2), k + 1) for d, k in deepB])
    write_program(os.path.join(nc, "block1_TOP.cnc"), A)
    write_program(os.path.join(nc, "block1_BOTTOM.cnc"), B)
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


AIR_MM3 = 0.5               # a pass between two lifts that removes less wood than this is dropped


def drop_air(lines, to_model, surf, min_mm3=AIR_MM3):
    """Cut the program into surf (the block as it stands, this side's frame)
    pass by pass and drop every pass between two lifts to LINK that removes
    less than min_mm3: on the Z1 an air move costs as much time as a cut.
    README, "Chip load". Returns the kept lines and (passes dropped, passes)."""
    import ring_nc as RN
    link = "G0 Z%.1f" % RN.LINK
    out = []; state = {"tool": 20}; dropped = total = 0
    marks = [i for i, s in enumerate(lines) if s.strip() == link]

    def cut_all(seg):
        pts, _, _ = N.moves(seg, state)
        if pts:
            N.cut(surf, pts, 0, to_model)
    prev = 0
    for a, b in zip(marks[:-1], marks[1:]):
        body = lines[a + 1:b]
        out_seg = lines[prev:a + 1]
        cut_all(out_seg); out += out_seg
        prev = b
        plain = body and all(re.match(r"^G[01]\b", s.strip()) and not re.search(r"[MST]\d", re.sub(r"\(.*?\)", "", s)) for s in body if s.strip())
        if not plain:
            cut_all(body); out += body; continue
        total += 1
        st0 = dict(state)
        pts, _, _ = N.moves([link] + body, dict(st0))
        xy = [to_model(p[0], p[1]) for p in pts if p[0] is not None]
        if not xy:
            N.moves([link] + body, state); out += body; continue
        mx = np.array(xy)
        r = int(2.0 / N.PX) + 2
        i0, j0 = max(int(mx[:, 0].min() / N.PX) - r, 0), max(int(mx[:, 1].min() / N.PX) - r, 0)
        i1, j1 = min(int(mx[:, 0].max() / N.PX) + r, surf.shape[0]), min(int(mx[:, 1].max() / N.PX) + r, surf.shape[1])
        if i1 <= i0 or j1 <= j0:
            dropped += 1; N.moves([link] + body, state); continue
        before = surf[i0:i1, j0:j1].copy()
        N.cut(surf, pts, 0, to_model)                     # cut the real map (exact cells), put it back if dropped
        vol = float((before - surf[i0:i1, j0:j1]).sum()) * N.PX * N.PX
        N.moves([link] + body, state)                     # the modal position moves on either way
        if vol < min_mm3:
            surf[i0:i1, j0:j1] = before
            dropped += 1
            continue
        out += body
    tail = lines[prev:]
    cut_all(tail); out += tail
    return out, (dropped, total)


LINK_MARGIN = 0.5           # links clear the highest wood under the bit's footprint by this much
FIXTURE_Z = -3.5            # off the block, links stay this high: bracket and clamps sit 4 mm or more under the top


def _plain_rapid(s):
    c = re.sub(r"\(.*?\)", "", s).strip().upper()
    return bool(re.match(r"^G0\b", c)) and not re.search(r"[MSTF]\d", c) and not re.search(r"[IJ]", c)


def relink(lines, to_model, surf, margin=LINK_MARGIN):
    """Replace each run of rapids between two passes by: up only as far as the
    wood under the bit's path needs (plus margin), across, down. The wood is the
    block as cut so far, simulated line by line. Off the block the link stays
    at FIXTURE_Z or higher. README, "Links at local clearance".
    Returns (lines, links rewritten, mm of Z travel saved)."""
    import ring_nc as RN
    out = []; state = {"tool": 20}; i = 0; n = len(lines); done = 0; saved = 0.0
    nx, ny = surf.shape
    rc = int((RN.R + 0.05) / N.PX) + 1                          # the bit's own round footprint, plus 0.05
    yy, xx = np.mgrid[-rc:rc + 1, -rc:rc + 1]
    disc = np.hypot(xx * N.PX, yy * N.PX) <= RN.R + 0.05

    def wood_top(sx, sy):
        mx, my = to_model(sx, sy)
        top = FIXTURE_Z if (mx < RN.R or my < RN.R or mx > N.W - RN.R or my > N.L - RN.R) else -1e9
        ci, cj = int(mx / N.PX), int(my / N.PX)
        a0, a1 = max(ci - rc, 0), min(ci + rc + 1, nx)
        b0, b1 = max(cj - rc, 0), min(cj + rc + 1, ny)
        if a1 > a0 and b1 > b0:
            d = disc[a0 - (ci - rc):a1 - (ci - rc), b0 - (cj - rc):b1 - (cj - rc)]
            if d.any():
                top = max(top, float(surf[a0:a1, b0:b1][d].max()))
        return top

    def cut(seg):
        if not seg:
            return
        x0, y0, z0 = state.get("x"), state.get("y"), state.get("z")
        pts, _, _ = N.moves(seg, state)
        if pts:
            if None not in (x0, y0, z0):
                pts = [(x0, y0, z0, state.get("tool"), False)] + pts
            N.cut(surf, pts, 0, to_model)
    pending = []
    while i < n:
        if not _plain_rapid(lines[i]):
            pending.append(lines[i]); i += 1; continue
        j = i
        while j < n and _plain_rapid(lines[j]):
            j += 1
        seq = lines[i:j]
        cut(pending); out += pending; pending = []
        x0, y0, z0 = state.get("x"), state.get("y"), state.get("z")
        st = dict(state); N.moves(seq, st)
        x1, y1, z1 = st.get("x"), st.get("y"), st.get("z")
        if None in (x0, y0, z0, x1, y1, z1) or (abs(x1 - x0) < 1e-6 and abs(y1 - y0) < 1e-6):
            out += seq; N.moves(seq, state); i = j; continue
        L = math.hypot(x1 - x0, y1 - y0); k = max(1, int(L / 0.25))
        clear = max(wood_top(x0 + (x1 - x0) * t / k, y0 + (y1 - y0) * t / k) for t in range(k + 1)) + margin
        h = max(z0, z1, clear)
        old_up = max([z0] + [float(m) for s in seq for m in re.findall(r"Z([-+]?\d*\.?\d+)", re.sub(r"\(.*?\)", "", s))])
        new = []
        if h > z0 + 1e-6:
            new.append("G0 Z%.3f" % h)
        new.append("G0 X%.3f Y%.3f" % (x1, y1))
        if z1 < h - 1e-6:
            new.append("G0 Z%.3f" % z1)
        out += new; N.moves(seq, state)
        saved += 2 * max(0.0, old_up - h); done += 1
        i = j
    cut(pending); out += pending
    return out, done, saved
