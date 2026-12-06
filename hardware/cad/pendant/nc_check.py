#!/usr/bin/env python3
"""
Read a posted pendant program back and say what each operation really cuts.

    python3 -I hardware/cad/pendant/nc_check.py <file.cnc> [--png out.png]

For every operation in the file: tool, spindle speed, feeds, how many cutting
moves, the box the tool's centre stays in while cutting, the lowest Z, and
the time at the programmed feeds. With --png it draws the cutting moves of
each operation in plan, coloured by depth, over the shell's outline.

It reads the numbers beside the STEP (step/pendant_front_machinable.json) so
that it can print each box in the shell's own coordinates as well as the
machine's. Standard library and PIL only.

    --expect front | back

tests the program against what that setup is meant to cut: every operation on
the right side of its line, inside its own area, no deeper than planned, and
within the Z1's feed and speed. It exits 1 on any failure. This is the test
that caught every 2D cut of the first version on the wrong side of its line;
run it on any program before it goes near the machine.
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
COLLET_CLEAR = 2.0     # least gap under the collet, taking the block's top as uncut everywhere
TRAVEL = 200.0         # the Z1's X and Y travel
TRAVEL_SLACK = 25.0    # travel to leave over, for where the block can sit on the bed
WORD = re.compile(r"([A-Z])(-?\d*\.?\d+)")


def parse(path):
    ops, cur = [], None
    pos = {"X": None, "Y": None, "Z": None}
    mode, feed, speed, tool = 0, None, None, None
    for raw in open(path):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("("):
            name = line.strip("()").strip()
            # operation names are the comments this project's builder wrote
            if re.match(r"^\d+ \S", name) and not name.startswith("@"):
                cur = dict(name=name, tool=tool, speed=speed, feeds=set(), moves=[], rapid=[])
                ops.append(cur)
            continue
        words = dict()
        for k, v in WORD.findall(line.split("(")[0]):
            words.setdefault(k, []).append(float(v))
        if "T" in words:
            tool = int(words["T"][0])
            if cur is not None and not cur["moves"]:
                cur["tool"] = tool
        if "S" in words:
            speed = words["S"][0]
            if cur is not None and not cur["moves"]:
                cur["speed"] = speed
        for gcode in words.get("G", []):
            if gcode in (0, 1, 2, 3):
                mode = int(gcode)
        if "F" in words:
            feed = words["F"][0]
        if not any(k in words for k in "XYZ"):
            continue
        new = dict(pos)
        for k in "XYZ":
            if k in words:
                new[k] = words[k][0]
        if cur is not None and None not in pos.values() and None not in new.values():
            a = (pos["X"], pos["Y"], pos["Z"])
            b = (new["X"], new["Y"], new["Z"])
            pts = [a, b]
            if mode in (2, 3) and ("I" in words or "J" in words):
                cx = a[0] + words.get("I", [0.0])[0]
                cy = a[1] + words.get("J", [0.0])[0]
                r = math.hypot(a[0] - cx, a[1] - cy)
                a0 = math.atan2(a[1] - cy, a[0] - cx)
                a1 = math.atan2(b[1] - cy, b[0] - cx)
                if mode == 2 and a1 >= a0:
                    a1 -= 2 * math.pi
                if mode == 3 and a1 <= a0:
                    a1 += 2 * math.pi
                steps = max(2, int(abs(a1 - a0) * r / 0.3))
                pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / steps),
                        cy + r * math.sin(a0 + (a1 - a0) * i / steps),
                        a[2] + (b[2] - a[2]) * i / steps) for i in range(steps + 1)]
            if mode == 0:
                cur["rapid"].append((a, b))
            else:
                cur["feeds"].add(feed)
                cur["moves"].append((pts, feed))
        pos = new
    return ops


def summarise(ops, n):
    """n: the numbers file. Machine X = shell x + ox, machine Y = oy - shell y."""
    out = []
    for op in ops:
        xs, ys, zs, t, length = [], [], [], 0.0, 0.0
        for pts, feed in op["moves"]:
            for p, q in zip(pts, pts[1:]):
                d = math.dist(p, q)
                length += d
                if feed:
                    t += d / feed
            xs += [p[0] for p in pts]
            ys += [p[1] for p in pts]
            zs += [p[2] for p in pts]
        if not xs:
            continue
        zmin = min(zs)
        # the box of everything cut within 0.5 mm of the operation's own floor
        deep = [(p[0], p[1]) for pts, _f in op["moves"] for p in pts if p[2] < zmin + 0.5]
        out.append(dict(name=op["name"], tool=op["tool"], speed=op["speed"],
                        feeds=sorted(f for f in op["feeds"] if f), n=len(op["moves"]),
                        box=(min(xs), max(xs), min(ys), max(ys)), zmin=zmin, zmax=max(zs),
                        deep=(min(p[0] for p in deep), max(p[0] for p in deep),
                              min(p[1] for p in deep), max(p[1] for p in deep)),
                        minutes=t, metres=length / 1000))
    return out


def plan_constants():
    """The plan's numbers, read from fusion_mill.py without importing it."""
    import ast
    out = {}
    for node in ast.parse(open(os.path.join(HERE, "fusion_mill.py")).read()).body:
        if isinstance(node, ast.Assign):
            try:
                value = ast.literal_eval(node.value)
            except Exception:
                continue
            target = node.targets[0]
            names = [e.id for e in target.elts] if isinstance(target, ast.Tuple) else [target.id]
            values = value if isinstance(target, ast.Tuple) else (value,)
            out.update(zip(names, values))
    return out


def rounded_box_distance(x, y, x0, y0, x1, y1, r):
    """Distance from (x, y) to a rounded rectangle; negative inside."""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    qx = abs(x - cx) - ((x1 - x0) / 2 - r)
    qy = abs(y - cy) - ((y1 - y0) / 2 - r)
    return math.hypot(max(qx, 0), max(qy, 0)) + min(max(qx, qy), 0) - r


def frame(kind, n, c):
    """Machine X, Y of one setup -> the shell's own x, y.

    Both setups zero on the front-left corner of the block's top, with X
    along the block's X edge, which runs at BLOCK_ANGLE to the shell's x.
    Turned over left to right (setup 2) the block's X runs the other way and
    its Y stays. This is worked out here from the plan's numbers alone, not
    from Fusion, so it is an independent check that the flip was set up right."""
    a = math.radians(c["BLOCK_ANGLE"])
    ax, ay = math.cos(a), math.sin(a)
    bx, by = -ay, ax
    if kind == "back":
        ax, ay = -ax, -ay
    W, D = c["BLOCK_X"], c["BLOCK_Y"]
    cy = n["case_l"] / 2

    def to(X, Y):
        u, v = X - W / 2, Y - D / 2
        return (u * ax + v * bx, cy + u * ay + v * by)
    return to


def picture(ops, n, to, path):
    """Each operation's cutting moves in the shell's own plan, coloured by depth."""
    from PIL import Image, ImageDraw
    s = 4
    used = [o for o in ops if o["moves"]]
    c = plan_constants()
    W, D = c["BLOCK_X"], c["BLOCK_Y"]
    box = [to(X, Y) for X, Y in ((0, 0), (W, 0), (W, D), (0, D))]
    x0, x1 = min(p[0] for p in box) - 6, max(p[0] for p in box) + 6
    y0, y1 = min(p[1] for p in box) - 6, max(p[1] for p in box) + 6
    w, h = int((x1 - x0) * s), int((y1 - y0) * s)
    sheet = Image.new("RGB", (w * len(used), h + 30), (16, 18, 26))
    px = lambda x, y: ((x - x0) * s, h - (y - y0) * s)
    for k, op in enumerate(used):
        im = Image.new("RGB", (w, h), (16, 18, 26))
        d = ImageDraw.Draw(im)
        corners = [to(X, Y) for X, Y in ((0, 0), (W, 0), (W, D), (0, D))]
        d.polygon([px(*p) for p in corners], outline=(70, 74, 92))
        fl = to(0, 0)                          # the corner zero is on
        d.ellipse([px(*fl)[0] - 5, px(*fl)[1] - 5, px(*fl)[0] + 5, px(*fl)[1] + 5], outline=(232, 226, 205))
        half, length, r = n["case_w"] / 2, n["case_l"], n["corner_r"]
        outline = []
        for i in range(181):
            t = 2 * math.pi * i / 180
            cx = (half - r) * (1 if math.cos(t) >= 0 else -1)
            cyy = length / 2 + (length / 2 - r) * (1 if math.sin(t) >= 0 else -1)
            outline.append(px(cx + r * math.cos(t), cyy + r * math.sin(t)))
        d.line(outline + outline[:1], fill=(90, 96, 120))
        zs = [p[2] for pts, _f in op["moves"] for p in pts]
        z0, z1 = min(zs), max(zs)
        for pts, _f in op["moves"]:
            for p, q in zip(pts, pts[1:]):
                t = 0.0 if z1 - z0 < 1e-6 else (0.5 * (p[2] + q[2]) - z0) / (z1 - z0)
                col = (int(232 - 150 * t), int(120 + 80 * t), int(60 + 170 * t))
                d.line([px(*to(p[0], p[1])), px(*to(q[0], q[1]))], fill=col, width=1)
        sheet.paste(im, (k * w, 30))
        ImageDraw.Draw(sheet).text((k * w + 6, 8), "%s  T%s  Z %.1f..%.1f" % (op["name"], op["tool"], z0, z1),
                                   fill=(232, 226, 205))
    sheet.save(path)


def expect(kind, ops, n, tools):
    """Each operation of one program against what it is meant to cut, in the
    shell's own x, y and in depth below that setup's top."""
    c = plan_constants()
    to = frame(kind, n, c)
    tol = 0.06
    half, length = n["case_w"] / 2, n["case_l"]
    skim, through = c["SKIM"], c["THROUGH"]
    # setup 2's top, in the model: the skimmed block, its bottom the front
    top2 = n["z_front"] - (c["BLOCK_T"] - skim)
    lvl = lambda z: z - top2                 # depth below setup 2's top of model height z
    fails = []
    shell = lambda x, y: rounded_box_distance(x, y, -half, 0, half, length, n["corner_r"])

    def pts_of(op, deeper=None, step=None):
        """The cutting moves' points in the shell's frame, as (x, y, depth).
        With step, long straight moves are filled in every `step` mm."""
        out = []
        for pts, _f in op["moves"]:
            if step:
                fine = [pts[0]]
                for a, b in zip(pts, pts[1:]):
                    k = max(1, int(math.dist(a, b) / step))
                    fine += [tuple(a[j] + (b[j] - a[j]) * i / k for j in range(3)) for i in range(1, k + 1)]
                pts = fine
            for X, Y, Z in pts:
                if deeper is not None and -Z < deeper:
                    continue
                x, y = to(X, Y)
                out.append((x, y, -Z))
        return out

    def check(op, what, ok, detail=""):
        print("     %-4s %s%s" % ("ok" if ok else "FAIL", what, ("  " + detail) if detail else ""))
        if not ok:
            fails.append("%s: %s %s" % (op["name"] if op else "-", what, detail))

    def op_named(word):
        for op in ops:
            if word.lower() in op["name"].lower():
                return op
        fails.append("no operation named '%s'" % word)
        print("     FAIL no operation with '%s' in its name" % word)
        return None

    def common(op, tool, depth):
        p = pts_of(op)
        lo = max(q[2] for q in p)
        r = tools[tool]["dia"] / 2
        print("%s" % op["name"])
        check(op, "tool T%d" % tool, op["tool"] == tool, "got T%s" % op["tool"])
        check(op, "deepest %.2f below the top" % depth, abs(lo - depth) <= 0.03, "got %.2f" % lo)
        check(op, "feeds within 1200 mm/min", max(f for f in op["feeds"] if f) <= 1200.0,
              "top feed %g" % max(f for f in op["feeds"] if f))
        check(op, "spindle within 13000", (op["speed"] or 0) <= 13000, "S%g" % (op["speed"] or 0))
        reach = tools[tool]["out"] - COLLET_CLEAR
        check(op, "collet clears the block: %.2f deep, the bit sticks out %.1f" % (lo, tools[tool]["out"]),
              lo <= reach, "%.2f gap under the collet, %.1f wanted" % (tools[tool]["out"] - lo, COLLET_CLEAR))
        return p, r

    order = {"front": ("Face the top", "panels", "chamfer"),
             "back": ("Thin", "Rough", "scallops", "slots", "Window edge", "Outline", "Pilot")}[kind]
    got = [op["name"] for op in ops if op["moves"]]
    same = len(got) == len(order) and all(w.lower() in g.lower() for w, g in zip(order, got))
    print("     %-4s %d operations, in the planned order" % ("ok" if same else "FAIL", len(order)))
    if not same:
        fails.append("operations are %s" % got)

    print("the machine")
    for axis, k in (("X", 0), ("Y", 1)):
        vals = [p[k] for op in ops for pts, _f in op["moves"] for p in pts]
        vals += [p[k] for op in ops for seg in op["rapid"] for p in seg]
        need = max(vals) - min(vals)
        check(None, "needs %.1f mm of %s travel, of the Z1's %.0f" % (need, axis, TRAVEL),
              need <= TRAVEL - TRAVEL_SLACK, "leaves %.1f for placing the block" % (TRAVEL - need))
    print("the shell in the block")
    # least distance from the shell's outline to the block's edges, sampled round the outline
    least = 1e9
    for i in range(720):
        t = 2 * math.pi * i / 720
        r = n["corner_r"]
        cx = (half - r) * (1 if math.cos(t) >= 0 else -1)
        cyy = length / 2 + (length / 2 - r) * (1 if math.sin(t) >= 0 else -1)
        x, y = cx + r * math.cos(t), cyy + r * math.sin(t)
        # back to the block's own X, Y: the inverse of frame()
        a = math.radians(c["BLOCK_ANGLE"])
        ax, ay = math.cos(a), math.sin(a)
        if kind == "back":
            ax, ay = -ax, -ay
        bx, by = -math.sin(a), math.cos(a)
        u = x * ax + (y - length / 2) * ay
        v = x * bx + (y - length / 2) * by
        X, Y = u + c["BLOCK_X"] / 2, v + c["BLOCK_Y"] / 2
        least = min(least, X, c["BLOCK_X"] - X, Y, c["BLOCK_Y"] - Y)
    check(None, "the shell is inside the block", least > 0, "%.2f mm to the nearest edge" % least)

    if kind == "front":
        op = op_named("Face the top")
        if op:
            p, r = common(op, c["T_MAIN"], skim)
            raw = [(X, Y) for pts, _f in op["moves"] for X, Y, Z in pts if -Z > skim - 0.03]
            cover = (min(X for X, Y in raw) <= r, max(X for X, Y in raw) >= c["BLOCK_X"] - r,
                     min(Y for X, Y in raw) <= r, max(Y for X, Y in raw) >= c["BLOCK_Y"] - r)
            check(op, "covers the whole top of the block", all(cover),
                  "X %.1f..%.1f  Y %.1f..%.1f" % (min(X for X, Y in raw), max(X for X, Y in raw),
                                                min(Y for X, Y in raw), max(Y for X, Y in raw)))
        op = op_named("panels")
        if op:
            p, r = common(op, c["T_MAIN"], skim + n["panel_d"])
            cut = pts_of(op, deeper=skim + 0.05)
            worst = max(min(rounded_box_distance(x, y, *box, n["panel_r"]) for box in n["panels"]) + r for x, y, _ in cut)
            check(op, "stays inside the two panels", worst <= tol, "%.2f outside" % worst)
            reach = min(max(rounded_box_distance(x, y, *box, n["panel_r"]) + r for x, y, _ in cut
                            if box[1] - 1 <= y <= box[3] + 1) for box in n["panels"])
            check(op, "and cuts both to their edges", reach >= -tol, "%.2f short" % -reach)
        op = op_named("chamfer")
        if op:
            depth = skim + n["edge"] + c["CHAMFER_TIP"]
            p, r = common(op, c["T_CHAMFER"], depth)
            cut = pts_of(op, deeper=depth - 0.05, step=0.5)
            d = [shell(x, y) for x, y, _ in cut]
            # the path is that of the bit's 0.1 mm flat, so 0.05 further out, plus a lead-in
            check(op, "the bit's point runs just outside the edge",
                  min(d) >= c["CHAMFER_TIP"] - 0.02 and max(d) <= c["CHAMFER_TIP"] + 0.5,
                  "%.2f to %.2f outside, planned %.2f" % (min(d), max(d), c["CHAMFER_TIP"]))
            check(op, "all the way round", coverage(cut, length) == 1.0, "%.0f%%" % (100 * coverage(cut, length)))
            check(op, "%.2f into the wood is within the bit's %.2f" % (depth - skim, tools[c["T_CHAMFER"]]["flute"]),
                  depth - skim <= tools[c["T_CHAMFER"]]["flute"])

    if kind == "back":
        w = c["WELL"]
        op = op_named("Thin")
        if op:
            p, r = common(op, c["T_MAIN"], lvl(n["z_part"]))
            worst = max(rounded_box_distance(x, y, -half - w, -w, half + w, length + w, n["corner_r"] + w) + r for x, y, _ in p)
            check(op, "stays inside the well", worst <= tol, "%.2f outside" % worst)
            check(op, "clears the middle of the well", any(abs(x) < 4 and abs(y - length / 2) < 4 for x, y, _ in p))
        op = op_named("Rough")
        if op:
            p, r = common(op, c["T_MAIN"], lvl(n["z_front"]) + through)
            worst = max(shell(x, y) + r for x, y, _ in p)
            check(op, "stays inside the shell's outline", worst <= tol, "%.2f outside" % worst)
            aw, al, ayc = n["aperture"]
            deep = [q for q in p if q[2] > lvl(n["z_front"]) - 0.2]
            worst = max(max(abs(x) - (aw / 2 - r), abs(y - ayc) - (al / 2 - r)) for x, y, _ in deep)
            check(op, "goes through only inside the window", worst <= tol, "%.2f outside" % worst)
        flare_r = n["cord_d"] / 2 + n["cord_flare"]
        y_out = length + flare_r - n["cord_flare"]
        op = op_named("scallops")
        if op:
            p, r = common(op, c["T_MAIN"], lvl(n["z_scallop"]))
            worst = max(min(math.hypot(x - sx * n["cord_x"], y - y_out) for sx in (-1, 1)) - (flare_r - r)
                        for x, y, _ in pts_of(op, deeper=lvl(n["z_part"]) + 0.05))
            check(op, "stays inside the two scallops, at the cord end", worst <= tol, "%.2f outside" % worst)
        op = op_named("slots")
        if op:
            p, r = common(op, c["T_MAIN"], lvl(n["z_slot"]))
            cut = pts_of(op, deeper=lvl(n["z_part"]) + 0.05)
            worst = max(max(min(abs(x - sx * n["cord_x"]) for sx in (-1, 1)) - (n["cord_d"] / 2 - r),
                            (n["pocket_y1"] - 1.5 + r) - y, y - (y_out - r)) for x, y, _ in cut)
            check(op, "stays inside the two slots, at the cord end", worst <= tol, "%.2f outside" % worst)
        op = op_named("Window edge")
        if op:
            p, r = common(op, c["T_MAIN"], lvl(n["z_front"]) + through)
            aw, al, ayc = n["aperture"]
            worst = max(max(abs(x) - (aw / 2 - r), abs(y - ayc) - (al / 2 - r)) for x, y, _ in p)
            check(op, "tool is inside the window", worst <= 0.05 + tol, "%.2f past the edge" % worst)
            reach = max(abs(x) for x, y, _ in p) - (aw / 2 - r)
            check(op, "and reaches its edge", reach >= -tol, "%.2f short" % -reach)
        op = op_named("Outline")
        if op:
            bottom = lvl(n["z_front"]) + through
            p, r = common(op, c["T_MAIN"], bottom)
            cut = pts_of(op, deeper=lvl(n["z_part"]) + 0.05)
            least = min(shell(x, y) for x, y, _ in cut)
            check(op, "tool is outside the shell", least >= r - tol, "closest %.2f, needs %.2f" % (least, r))
            far = max(shell(x, y) for x, y, _ in cut)
            check(op, "and no more than a lead-in away from it", far <= r + 1.0, "farthest %.2f" % far)
            last = [q for q in pts_of(op, deeper=bottom - 0.03, step=0.5) if shell(q[0], q[1]) < r + 0.1]
            check(op, "no tabs: the last pass goes all the way round", coverage(last, length) == 1.0,
                  "%.0f%% of the way" % (100 * coverage(last, length)))
            levels = sorted({round(-pts[0][2], 2) for pts, _f in op["moves"]
                             if len({q[2] for q in pts}) == 1 and -pts[0][2] > lvl(n["z_part"])})
            tail = levels[-(c["FINISH_STEPS"] + 1):]
            steps = [b - a for a, b in zip(tail, tail[1:])]
            check(op, "last %d step-downs %.2f or less" % (c["FINISH_STEPS"], c["FINISH_DOWN"]),
                  len(steps) == c["FINISH_STEPS"] and max(steps) <= c["FINISH_DOWN"] + 0.02,
                  "levels %s" % ", ".join("%.2f" % v for v in levels[-6:]))
        op = op_named("Pilot")
        if op:
            p, r = common(op, c["T_PILOT"], lvl(n["z_pilot"]))
            cut = pts_of(op, deeper=lvl(n["z_board"]) + 0.05)
            worst = max(min(math.hypot(x - hx, y - hy) for hx, hy in n["holes"]) for x, y, _ in cut)
            check(op, "plunges on the four pilot centres", worst <= n["pilot_d"] / 2 - r + tol, "%.2f off" % worst)
            check(op, "four holes", len({min(range(4), key=lambda i: math.hypot(x - n["holes"][i][0], y - n["holes"][i][1])) for x, y, _ in cut}) == 4)
    return fails


def coverage(pts, length, bins=72):
    """Fraction of the way round the shell's centre that these points reach."""
    hit = {int((math.atan2(y - length / 2, x) + math.pi) / (2 * math.pi) * bins) % bins for x, y, _z in pts}
    return len(hit) / bins


def main():
    path = sys.argv[1]
    n = json.load(open(os.path.join(HERE, "step", "pendant_front_machinable.json")))
    ops = parse(path)
    head = open(path).read(4000)
    m = re.search(r"STOCK\|id=box\|width=([\d.]+)\|depth=([\d.]+)\|height=([\d.]+)", head)
    stock = tuple(float(v) for v in m.groups()) if m else None
    kind = sys.argv[sys.argv.index("--expect") + 1] if "--expect" in sys.argv else (
        "front" if "front" in os.path.basename(path) else "back")
    print("%s: %d operations%s; read as the %s setup" % (
        os.path.basename(path), len(ops), ", stock %.1f x %.1f x %.1f" % stock if stock else "", kind))
    c = plan_constants()
    to = frame(kind, n, c)
    total = 0.0
    for r in summarise(ops, n):
        b, dp = r["box"], r["deep"]
        total += r["minutes"]
        print("%-36s T%-2s S%-6.0f F%s" % (r["name"], r["tool"], r["speed"] or 0, "/".join("%g" % f for f in r["feeds"])))
        print("     %5d cutting moves, %.1f m, %.1f min at the programmed feeds; Z %.2f..%.2f" % (
            r["n"], r["metres"], r["minutes"], r["zmin"], r["zmax"]))
        print("     tool centre, all cutting:   X %.2f..%.2f  Y %.2f..%.2f" % b)
        print("     tool centre, at the floor:  X %.2f..%.2f  Y %.2f..%.2f" % dp)
    print("cutting time in all: %.1f min" % total)
    if "--png" in sys.argv:
        out = sys.argv[sys.argv.index("--png") + 1]
        picture(ops, n, to, out)
        print("wrote", out)
    if "--expect" in sys.argv:
        # The Z1 machine setup lives in the opencamlib-cam skill, not the project.
        lib = json.load(open(os.path.expanduser(
            "~/.claude/skills/opencamlib-cam/carvera-z1/Carvera Z1.json")))["data"]
        tools = {int(t["post-process"]["number"]): dict(dia=t["geometry"]["DC"], flute=t["geometry"]["LCF"],
                                                       out=t["geometry"]["LB"]) for t in lib}
        print()
        print("AGAINST THE PLAN (%s)" % kind)
        fails = expect(kind, ops, n, tools)
        print()
        if fails:
            for f in fails:
                print("FAIL", f)
            raise SystemExit(1)
        print("all as planned")


if __name__ == "__main__":
    main()
