#!/usr/bin/env python3
"""
Can the milled pendant shell actually be cut on the Z1, and does the module
still fit in what the cutters leave?

    ~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/mill_check.py

Builds the milled front and its back plate from pendant.py (nothing is
exported), then:

    1  tests the parts against each other and against the board and glass
    2  looks for anything a cutter cannot see from straight above or below
    3  sweeps each cutter in the plan over the part and reports what it
       cannot remove
    4  tests the board and glass against what the cutters leave, not against
       the drawing
    5  reports what there is to sand: face, floors, walls

The cutters come from the Z1 tool library by tool number. README.md,
"Machining the front shell", explains the plan this checks.

Options: --res 0.05 (grid, mm)   --png milled-shell.png   --printed (test the
printed shell with the same cutters, to see why it is not the one to mill)
"""
import json
import math
import os
import runpy
import sys

import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
# The Z1 machine setup is not project data: it lives in the opencamlib-cam skill.
LIBRARY = os.path.expanduser(
    "~/.claude/skills/opencamlib-cam/carvera-z1/Carvera Z1.json")

# Tool numbers in the Z1 library, per side. The first does nearly everything;
# the second from behind is for the four pilot holes only.
PLAN = {"back": (1, 7), "front": (1,)}
CHAMFER_TOOL = 3
SPECK = 0.06          # mm2. Smaller than this is the grid, not the part
STOCK_T = 20.0
THROUGH = 0.3         # how far the through cuts go into the spoilboard, as in fusion_mill.py


def arg(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


RES = arg("--res", 0.05)
PNG = arg("--png", "")
PRINTED = "--printed" in sys.argv


def load_parts():
    old = sys.argv
    path = os.path.join(HERE, "pendant.py")
    sys.argv = [path] + ([] if PRINTED else ["--machinable"])
    try:
        return runpy.run_path(path, run_name="pendant")
    finally:
        sys.argv = old


def load_tools():
    tools = {}
    for t in json.load(open(LIBRARY))["data"]:
        n = int(t["post-process"]["number"])
        geo = t["geometry"]
        tools[n] = dict(dia=geo["DC"], flute=geo["LCF"], out=geo["LB"],
                        name=t["description"].split(" - ")[0])
    return tools


def overlap(name, a, b, problems, fatal=True):
    common = a & b
    v = getattr(common, "volume", 0.0) or 0.0
    if v > 1e-6:
        bb = common.bounding_box()
        print("  %-16s %7.2f mm3 in common, x %.1f..%.1f  y %.1f..%.1f  z %.2f..%.2f" % (
            name, v, bb.min.X, bb.max.X, bb.min.Y, bb.max.Y, bb.min.Z, bb.max.Z))
        if fatal:
            problems.append("%s overlap by %.2f mm3" % (name, v))
    else:
        print("  %-16s clear" % name)


def raster(solid):
    """Lowest and highest material in every column of a grid, and how many
    surfaces the column crosses. The grid is shifted off round numbers so that
    no wall of the part lies along a row of sample points."""
    bb = solid.bounding_box()
    verts, tris = solid.tessellate(0.01, 0.05)
    xyz = np.array([[v.X, v.Y, v.Z] for v in verts])
    pad = 4.0
    x0, y0 = bb.min.X - pad + 0.0137, bb.min.Y - pad + 0.0171
    xs = np.arange(x0, bb.max.X + pad, RES)
    ys = np.arange(y0, bb.max.Y + pad, RES)
    zmax = np.full((len(ys), len(xs)), -np.inf)
    zmin = np.full((len(ys), len(xs)), np.inf)
    hits = np.zeros((len(ys), len(xs)), dtype=np.int16)
    for a, b, c in xyz[np.array(tris)]:
        lo = np.minimum(np.minimum(a, b), c)
        hi = np.maximum(np.maximum(a, b), c)
        i0 = max(int(np.ceil((lo[0] - x0) / RES)), 0)
        i1 = min(int(np.floor((hi[0] - x0) / RES)), len(xs) - 1)
        j0 = max(int(np.ceil((lo[1] - y0) / RES)), 0)
        j1 = min(int(np.floor((hi[1] - y0) / RES)), len(ys) - 1)
        if i1 < i0 or j1 < j0:
            continue
        dd = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(dd) < 1e-12:
            continue
        X, Y = np.meshgrid(xs[i0:i1 + 1], ys[j0:j1 + 1])
        w0 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / dd
        w1 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / dd
        m = (w0 >= 0) & (w1 >= 0) & (w0 + w1 <= 1)
        z = w0 * a[2] + w1 * b[2] + (1 - w0 - w1) * c[2]
        sub = zmax[j0:j1 + 1, i0:i1 + 1]
        sub[m] = np.maximum(sub[m], z[m])
        sub = zmin[j0:j1 + 1, i0:i1 + 1]
        sub[m] = np.minimum(sub[m], z[m])
        hits[j0:j1 + 1, i0:i1 + 1][m] += 1
    return xs, ys, zmin, zmax, hits, bb


def disc(r):
    n = int(math.floor(r / RES))
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    return (xx * xx + yy * yy) * RES * RES <= r * r + 1e-9


def reach(depth, tool):
    """How deep a flat cutter gets at every point, given how deep the part
    lets anything go there. It cannot go deeper than the shallowest thing
    under its whole face, nor deeper than its own flutes."""
    fp = disc(tool["dia"] / 2)
    got = ndi.grey_dilation(ndi.grey_erosion(depth, footprint=fp), footprint=fp)
    return np.minimum(got, tool["flute"])


def places(mask, xs, ys, limit=6):
    lab, n = ndi.label(mask)
    if not n:
        return []
    sizes = ndi.sum(mask, lab, range(1, n + 1)) * RES * RES
    out = []
    for o in np.argsort(-sizes)[:limit]:
        if sizes[o] < SPECK:
            break
        sl = ndi.find_objects(lab)[o]
        out.append((sizes[o], xs[sl[1].start], xs[sl[1].stop - 1], ys[sl[0].start],
                    ys[sl[0].stop - 1], lab[sl] == o + 1, sl))
    return out


def main():
    g = load_parts()
    tools = load_tools()
    problems = []
    front = g["PARTS"]["pendant_front"][0]()
    back = g["back_plate"]()
    from build123d import Align, Box, Pos
    lo = (Align.CENTER, Align.MIN, Align.MIN)
    board = Pos(0, g["Y_PCB_BOT"], g["Z_PCB_BACK"]) * Box(g["PCB_W"], g["PCB_L"], g["PCB_T"], align=lo)
    glass = Pos(0, g["Y_GLASS_BOT"], g["Z_PCB_FRONT"]) * Box(g["GLASS_W"], g["GLASS_L"], g["GLASS_T"], align=lo)

    fb = front.bounding_box()
    print("%s front shell: %.1f x %.1f x %.1f mm, %.2f cm3" % (
        "PRINTED" if PRINTED else "milled", fb.size.X, fb.size.Y, fb.size.Z, front.volume / 1000))

    print("1  the parts as drawn")
    overlap("front x back", front, back, problems)
    overlap("front x board", front, board, problems)
    overlap("front x glass", front, glass, problems)
    overlap("back x board", back, board, problems)

    xs, ys, zmin, zmax, hits, bb = raster(front)
    mat = np.isfinite(zmax)
    zlo, zhi = bb.min.Z, bb.max.Z
    XX, YY = np.meshgrid(xs, ys)

    print("2  hidden from straight above and straight below")
    under = mat & (hits > 2)
    spots = places(under, xs, ys)
    if spots:
        for a, xa, xb, ya, yb, _m, _s in spots:
            print("  %.2f mm2 at x %.1f..%.1f  y %.1f..%.1f" % (a, xa, xb, ya, yb))
        problems.append("undercut: %.2f mm2" % (under.sum() * RES * RES))
    else:
        print("  nothing")

    print("3  what the cutters cannot remove")
    BIG = 50.0
    opened = {}
    for side in ("back", "front"):
        depth = np.where(mat, (zmin - zlo) if side == "back" else (zhi - zmax), BIG)
        deepest = depth[mat].max()
        cut = np.zeros_like(depth)
        used = [tools[n] for n in PLAN[side]]
        for t in used:
            cut = np.maximum(cut, reach(depth, t))
        cut = np.minimum(cut, depth)
        opened[side] = cut
        left = (depth - cut > 0.03) & mat
        spots = places(left, xs, ys)
        names = " + ".join("T%d %.4g mm" % (n, tools[n]["dia"]) for n in PLAN[side])
        print("  from the %s, %s: deepest floor %.2f mm; %s" % (
            "back " if side == "back" else "front", names, deepest,
            "nothing left" if not spots else "%d places left standing" % len(spots)))
        for a, xa, xb, ya, yb, m, sl in spots:
            tall = (depth - cut)[sl][m].max()
            print("     %.2f mm2 at x %.1f..%.1f  y %.1f..%.1f, up to %.2f mm of it" % (a, xa, xb, ya, yb, tall))
        if spots and not PRINTED:
            problems.append("%d places the cutters cannot reach from the %s" % (len(spots), side))

    print("4  the module against what the cutters leave")
    zcut = zlo + opened["back"]
    pcb = (np.abs(XX) <= g["PCB_W"] / 2 + 0.3) & (YY >= g["Y_PCB_BOT"] - 0.3) & (YY <= g["Y_PCB_TOP"] + 0.3)
    gm = g.get("GLASS_MARGIN", 0.25)
    gl = (np.abs(XX) <= g["GLASS_W"] / 2 + gm) & (YY >= g["Y_GLASS_BOT"] - gm) & (YY <= g["Y_GLASS_TOP"] + gm)
    low = zcut[pcb].min()
    ok = low >= g["Z_PCB_FRONT"] - 0.011
    print("  board, 0.3 bigger all round: opened to z %.2f at the least; its face is at %.2f -> %s" % (
        low, g["Z_PCB_FRONT"], "seats" if ok else "FOULS by %.2f" % (g["Z_PCB_FRONT"] - low)))
    if not ok:
        problems.append("board fouls by %.2f" % (g["Z_PCB_FRONT"] - low))
    low = zcut[gl].min()
    ok = low >= g["Z_GLASS_FRONT"]
    foul = gl & (zcut < g["Z_GLASS_FRONT"])
    print("  glass, %.2f bigger all round: opened to z %.2f at the least; its face is at %.2f -> %s" % (
        gm, low, g["Z_GLASS_FRONT"],
        "clear by %.2f" % (low - g["Z_GLASS_FRONT"]) if ok else
        "FOULS by %.2f over %.1f mm2" % (g["Z_GLASS_FRONT"] - low, foul.sum() * RES * RES)))
    if not ok:
        problems.append("glass fouls by %.2f" % (g["Z_GLASS_FRONT"] - low))
    posts = np.zeros_like(pcb)
    post_r = (g["BOSS_D"] if PRINTED else g["MILL_BOSS_D"]) / 2
    for bx, by in g["MHOLES"]:
        posts |= (XX - bx) ** 2 + (YY - by) ** 2 <= (post_r + 0.05) ** 2
    strips = pcb & ~((YY >= g["Y_GLASS_BOT"]) & (YY <= g["Y_GLASS_TOP"])) & ~posts
    short = strips & (zcut < g["Z_INNER"] - 0.02)
    print("  board ends, where its tall parts are: %.1f of %.1f mm2 is opened to less than the full %.2f over the board" % (
        short.sum() * RES * RES, strips.sum() * RES * RES, g["Z_INNER"] - g["Z_PCB_FRONT"]))
    for a, xa, xb, ya, yb, m, sl in places(short, xs, ys, 8):
        print("     %.2f mm2 at x %.1f..%.1f  y %.1f..%.1f: %.2f over the board" % (
            a, xa, xb, ya, yb, zcut[sl][m].min() - g["Z_PCB_FRONT"]))

    print("5  what there is to sand")
    thick = np.where(mat, zmax - zmin, np.nan)
    vals, counts = np.unique(np.round(thick[mat], 2), return_counts=True)
    for v, c in zip(vals, counts):
        if c * RES * RES > 3.0 and v < g["FRONT_T"] + 0.01:
            print("  %.2f mm front to back over %.0f mm2" % (v, c * RES * RES))
    worst = (9.0, 0, 0, 0)
    for z in np.arange(zlo + 0.25, zhi, 0.5):
        sec = mat & (zmin <= z) & (zmax >= z)
        edt = ndi.distance_transform_edt(sec) * RES
        ridge = sec & (edt >= ndi.maximum_filter(edt, size=3) - 1e-9) & (edt > 2 * RES)
        if ridge.any():
            jj, ii = np.nonzero(ridge)
            k = np.argmin(edt[ridge])
            w = 2 * edt[ridge][k]
            print("  z %5.2f: thinnest wall %.2f mm, at (%.1f, %.1f)" % (z, w, xs[ii[k]], ys[jj[k]]))
            if w < worst[0]:
                worst = (w, z, xs[ii[k]], ys[jj[k]])
    print("  inset panels %.2f deep in a %.2f face; edge chamfer %.2f (T%d cuts up to %.2f)" % (
        g["INLAY_D"], g["FRONT_T"], g["EDGE_R"], CHAMFER_TOOL, tools[CHAMFER_TOOL]["flute"]))

    part_h = zhi - zlo
    print("6  out of %.0f mm stock" % STOCK_T)
    print("  the shell is %.2f tall, so %.2f comes off the block first" % (part_h, STOCK_T - part_h))
    # T1 cuts the outline and the window right through; T7 only reaches the pilots.
    goes = {PLAN["back"][0]: STOCK_T + THROUGH, PLAN["back"][1]: STOCK_T - part_h + opened["back"][mat].max()}
    for n in PLAN["back"]:
        t = tools[n]
        deep = goes[n]
        note = "ok" if t["out"] > deep + 2 else "needs to stick out %.0f mm or more" % math.ceil(deep + 2.5)
        print("  T%d goes %.1f mm below the top of the block and is set %.1f mm out in the library -> %s" % (
            n, deep, t["out"], note))

    if PNG:
        picture(g, xs, ys, zmin, zmax, mat, zlo, zhi, os.path.join(HERE, PNG))
        print("wrote", PNG)

    print()
    if problems:
        for p in problems:
            print("FAIL", p)
        raise SystemExit(1)
    print("all clear" if not PRINTED else "no failures counted for the printed shell; read section 3")


def picture(g, xs, ys, zmin, zmax, mat, zlo, zhi, path):
    """Two height pictures: the inside, seen from behind, and the face."""
    from PIL import Image, ImageDraw
    s = max(1, int(round(0.125 / RES)))            # about 8 px per mm
    ramp = np.array([(24, 28, 40), (52, 78, 120), (86, 132, 170), (150, 190, 205), (232, 226, 205)], float)

    def shade(depth, top):
        t = np.clip(1 - depth / top, 0, 1)
        idx = t * (len(ramp) - 1)
        i0 = np.clip(np.floor(idx).astype(int), 0, len(ramp) - 2)
        f = (idx - i0)[..., None]
        rgb = ramp[i0] * (1 - f) + ramp[i0 + 1] * f
        gy, gx = np.gradient(np.where(np.isfinite(depth), depth, top))
        edge = np.clip(np.hypot(gx, gy) / RES * 0.5, 0, 1)[..., None]
        rgb = rgb * (1 - 0.55 * edge)
        return rgb

    views = []
    d_back = np.where(mat, zmin - zlo, np.nan)
    d_front = np.where(mat, zhi - zmax, np.nan)
    for depth, flip in ((d_back, True), (d_front, False)):
        rgb = shade(np.where(np.isfinite(depth), depth, zhi - zlo), zhi - zlo)
        rgb[~mat] = (16, 18, 26)
        img = rgb[::-1, ::-1] if flip else rgb[::-1, :]
        views.append(Image.fromarray(img.astype(np.uint8)).resize(
            (img.shape[1] // s, img.shape[0] // s), Image.LANCZOS))
    w = sum(v.width for v in views) + 60
    h = max(v.height for v in views) + 70
    out = Image.new("RGB", (w, h), (16, 18, 26))
    d = ImageDraw.Draw(out)
    x = 20
    for v, title in zip(views, ("inside, seen from behind", "face")):
        out.paste(v, (x, 50))
        d.text((x + 8, 18), title, fill=(232, 226, 205))
        x += v.width + 20
    d.text((20, h - 18), "lighter is nearer the cutter; milled shell %.1f x %.1f x %.1f mm" % (
        g["CASE_W"], g["CASE_L"], zhi - zlo), fill=(150, 190, 205))
    out.save(path)


if __name__ == "__main__":
    main()
