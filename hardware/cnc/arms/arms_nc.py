"""
The four LED sun-ray arms in 2 mm 6061 on the Z1, one side only, nested on one plate. One program per arm and one
per pair, all on the same nest, so any of them can be run on the same plate in any order. README.md has the why
and the run sheet.

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/arms/arms_nc.py [--sheet 137.5 180]

Reads step/arm_*.step (flat, engraved face +z, rear face z 0: exported from the crown master's arm components,
fusion_master.py build_arm) and the engraving strokes from graphics/engravings/depthmaps.py (design A, the same
strokes the CAD's engraving was traced from). Writes nc/*.cnc, nest.json, nest.png.
"""
import argparse, json, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
ARMS = ("arm_diagonal_R", "arm_diagonal_L", "arm_straight_R", "arm_straight_L")
PAIRS = {"diagonals": ("arm_diagonal_R", "arm_diagonal_L"), "straights": ("arm_straight_R", "arm_straight_L")}

T_PLATE = 2.0                   # Kai, 2026-12-09: "The plate that I'm using is 2 millimeters"
Z_THRU = -T_PLATE - 0.15        # through cuts end 0.15 into the tape
R = 3.175 / 2                   # T1, the single-flute O-flute (the aluminium bit; README "Tools")
STOCK = 0.15                    # left on every T1 wall for one finishing pass
GAP = 8.0                       # between parts: two cutter widths plus the stock, and a little
MARGIN_X = 6.0                  # sheet's left and right edges to the nearest part
CLAMP_BAND = 5.0                # clamps only within this of the front and back edges
CLEAR_BAND = 3.5                # no cut within this of a clamp band
Y_MAX_USE = 165.0               # parts stay below this: the plate is "around 180" in Y, not measured
Z_SAFE, Z_TOOL, Z_NEAR = 5.0, 20.0, 1.0
Z_ENTRY = 0.6                   # T1 starts its ramps and helices here: a zero 0.5 low still starts in air (review)
Z_HOP = 1.0                     # T2 between strokes, over the flat plate: a zero 0.5 low still clears
S_CUT, S_FIN = 12000, 10000
F_SLOT, F_FIN, F_HELIX = 500, 1200, 300
F_FIN_OUTLINE = 600             # the outline's finishing pass (review 2026-12-09: 0.9 wide at the ring's inside corner)
POCKET_LEVELS = (-0.5, -1.0, -1.5, -1.9, Z_THRU)   # the stone bore's pocket: 0.5 a level, the last into the tape
POCKET_STEP, POCKET_R0, F_POCKET = 1.0, 0.8, 600   # 31% stepover (the adaptive preset is 0.32 wide at F690)
HELIX_STEP_POCKET = 0.2         # down per turn on the 0.8 helix in the middle
BORE_ROUGH_TO = 1.75            # the bore's roughing stops here; its last lap cuts the wall and the skin and frees the slug
LAP_STEP = 0.3                  # T1 down per lap on a ramp, full width (preset 0.2; the back plate job used 0.5)
OUTLINE_LEVELS = (-0.3, -0.6, -0.9, -1.2, -1.5, -1.75, Z_THRU)   # small steps only for the last bit
HELIX_PITCH = 0.1               # Ø3.4 holes: barely wider than the bit, so gentle (back plate job)
T2_S, T2_F, T2_PLUNGE = 12000, 300, 150   # library "Aluminium - engrave" is F500 / plunge 200; taken down (Kai: small bits gently)
T2_STEPS = (0.15, 0.30, 0.45)   # the CAD's depth 0.45 (graphics/engravings/README.md), 0.15 a pass (preset 0.2)
FILL_STEP = 0.15                # fill rows: half the 0.3 tip
CHORD = 0.05                    # outline and circle points this far apart at most
OFFS = {}                       # name -> {offset: tool-centre path in the arm's frame}


# ----------------------------------------------------------------------------------------------- geometry in
def arm_geometry(name):
    """Outer outline (points, CCW) and the round holes (cx, cy, r) of one arm, in its own flat frame (mm)."""
    from build123d import import_step, Plane, section
    from OCP.BRepTools import BRepTools_WireExplorer
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GCPnts import GCPnts_AbscissaPoint
    from OCP.GeomAbs import GeomAbs_Circle
    from OCP.TopAbs import TopAbs_REVERSED
    s = import_step(os.path.join(HERE, "step", name + ".step"))
    face = max(section(s, Plane.XY.offset(T_PLATE / 2)).faces(), key=lambda f: f.area)

    def pts(wire):
        out = []
        ex = BRepTools_WireExplorer(wire.wrapped)
        while ex.More():
            e = ex.Current(); c = BRepAdaptor_Curve(e)
            ln = GCPnts_AbscissaPoint.Length_s(c)            # true length: a spline's parameter is not mm
            n = max(2, int(math.ceil(ln / CHORD)) + 1)
            us = [GCPnts_AbscissaPoint(c, ln * k / (n - 1), c.FirstParameter()).Parameter() for k in range(n)]
            us = np.array(us)
            if e.Orientation() == TopAbs_REVERSED:
                us = us[::-1]
            seg = [(c.Value(u).X(), c.Value(u).Y()) for u in us]
            out += seg if not out else seg[1:]
            ex.Next()
        P = np.array(out)
        return P[:-1] if np.hypot(*(P[0] - P[-1])) < 1e-6 else P

    from build123d import Kind
    ow = face.outer_wire()
    outer = pts(ow)
    if signed_area(outer) < 0:
        outer = outer[::-1]
    offs = {}
    from scipy.spatial import cKDTree
    seg = np.vstack([outer, outer[:1]]); dense = []
    for a, b in zip(seg[:-1], seg[1:]):
        k = max(1, int(np.hypot(*(b - a)) / 0.01)); dense += [a + (b - a) * t for t in np.linspace(0, 1, k, endpoint=False)]
    tree = cKDTree(np.array(dense))
    for d in (R + STOCK, R):                         # OCCT's own offset (round joins): the tool-centre paths outside
        Q = pts(ow.offset_2d(d, kind=Kind.ARC))
        Q = Q if signed_area(Q) > 0 else Q[::-1]
        # where the ray meets the ring there is a sharp inside corner, and OCCT's offset leaves a swallowtail there
        # (two tails crossing, inside the cutter's reach): drop every point nearer the outline than d, then check
        # that no chord between the points kept dips inside it (README, "The ring's inside corner")
        dist, _ = tree.query(Q)
        Q = Q[dist >= d - 0.003]
        mid = (Q + np.roll(Q, -1, axis=0)) / 2
        dm, _ = tree.query(mid)
        if dm.min() < d - 0.01:
            raise SystemExit("%s: offset %.3f still dips to %.3f after the swallowtail cleanup" % (name, d, dm.min()))
        offs[round(d, 4)] = Q
    holes = []
    for w in face.inner_wires():
        P = pts(w); c = P.mean(axis=0); r = float(np.hypot(*(P - c).T).mean())
        holes.append((float(c[0]), float(c[1]), r))
    return outer, holes, offs


def engraving(name):
    """Design A's strokes for this arm in its flat frame: (lines, fills), each a list of point arrays."""
    sys.path.insert(0, os.path.join(GIZMO, "graphics", "engravings"))
    import depthmaps as DM
    kind = "straight" if "straight" in name else "diagonal"
    side = +1 if name.endswith("_R") else -1
    _tab, _holes, start, ang, _s_ring, _ring = DM.FM["arm_layout"](kind)
    sgn = -side; ca, sa = math.cos(ang), math.sin(ang)
    tp = lambda p: (start[0] + p[0] * ca - p[1] * sa, sgn * (start[1] + p[0] * sa + p[1] * ca))
    _cv, info = DM.build_arm(name, "A")
    lines = [np.array([tp(p) for p in ln]) for pr in info["prims"] for ln in pr["lines"]]
    fills = [np.array([tp(p) for p in fl]) for pr in info["prims"] for fl in pr["fills"]]
    return lines, fills


def signed_area(P):
    x, y = P[:, 0], P[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(np.roll(x, -1), y))


def min_rect_angle(P):
    """The rotation that lays the outline's smallest bounding rectangle along X (long side)."""
    from scipy.spatial import ConvexHull
    H = P[ConvexHull(P).vertices]; best = None
    for k in range(len(H)):
        d = H[(k + 1) % len(H)] - H[k]; a = math.atan2(d[1], d[0])
        c, s = math.cos(-a), math.sin(-a)
        Q = H @ np.array([[c, s], [-s, c]])
        w, h = np.ptp(Q[:, 0]), np.ptp(Q[:, 1])
        if best is None or w * h < best[0]:
            best = (w * h, -a if w >= h else -a + math.pi / 2)
    return best[1]


def offset_closed(P, d):
    """Outward offset (d > 0) of a CCW polygon by d, with round joins: the tool-centre path of a cutter of radius d
    round the outside. Built as the outer boundary of the swept disc (Minkowski) on a fine grid would be slow, so
    this offsets each vertex along its averaged normal and inserts arcs at convex corners; good for these smooth
    outlines (no inside corner tighter than the cutter: checked after)."""
    n = len(P); out = []
    for i in range(n):
        p0, p1, p2 = P[i - 1], P[i], P[(i + 1) % n]
        e0, e1 = p1 - p0, p2 - p1
        if np.hypot(*e0) < 1e-9 or np.hypot(*e1) < 1e-9:
            continue
        n0 = np.array([e0[1], -e0[0]]) / np.hypot(*e0); n1 = np.array([e1[1], -e1[0]]) / np.hypot(*e1)
        turn = e0[0] * e1[1] - e0[1] * e1[0]
        a0, a1 = math.atan2(n0[1], n0[0]), math.atan2(n1[1], n1[0])
        if turn > 0:                                   # convex (CCW turn left): arc round the corner
            da = (a1 - a0) % (2 * math.pi)
            if da > math.pi:
                da -= 2 * math.pi
            k = max(1, int(abs(da) * d / CHORD))
            for j in range(k + 1):
                a = a0 + da * j / k
                out.append(p1 + d * np.array([math.cos(a), math.sin(a)]))
        else:                                          # concave: the bisector point
            nb = n0 + n1; nb /= max(np.hypot(*nb), 1e-12)
            cosh = max(0.2, float(np.dot(nb, n1)))
            out.append(p1 + nb * d / cosh)
    return np.array(out)


# ----------------------------------------------------------------------------------------------- nesting
def nest(geo, sheet):
    W, L = sheet
    place = {}; y = CLAMP_BAND + CLEAR_BAND + 2 * R + STOCK + 0.5      # front edge of the first row: the cutter's
                                                                        # far edge stays CLEAR_BAND off the front band
    for name in ARMS:
        outer, holes, lines, fills = geo[name]
        a = min_rect_angle(outer)
        c, s = math.cos(a), math.sin(a); Rm = np.array([[c, -s], [s, c]])
        Q = outer @ Rm.T
        dx = MARGIN_X + R + STOCK + 0.5 - Q[:, 0].min(); dy = y - Q[:, 1].min()
        place[name] = dict(angle=a, dx=float(dx), dy=float(dy))
        y = float((Q[:, 1] + dy).max()) + GAP
    top = y - GAP
    if top > min(Y_MAX_USE, L - CLAMP_BAND - CLEAR_BAND - R - STOCK - 1.0):
        raise SystemExit("the nest needs %.1f of Y; the plate allows %.1f" % (top, min(Y_MAX_USE, L - CLAMP_BAND - CLEAR_BAND)))
    right = max(float((geo[n][0] @ np.array([[math.cos(p["angle"]), -math.sin(p["angle"])], [math.sin(p["angle"]), math.cos(p["angle"])]]).T)[:, 0].max() + p["dx"]) for n, p in place.items())
    if right + R + STOCK + 1.0 > W - MARGIN_X + R + 1:
        raise SystemExit("the nest needs %.1f of X; the plate is %.1f" % (right, W))
    return place, top, right


def to_sheet(P, pl):
    c, s = math.cos(pl["angle"]), math.sin(pl["angle"])
    P = np.asarray(P, float)
    return np.column_stack([c * P[:, 0] - s * P[:, 1] + pl["dx"], s * P[:, 0] + c * P[:, 1] + pl["dy"]])


# ----------------------------------------------------------------------------------------------- G-code
class G:
    def __init__(self):
        self.L = []; self.f = None; self.z = None

    def add(self, *s):
        self.L += list(s)

    def rapid_xy(self, x, y):
        if self.z is None or self.z < Z_SAFE - 1e-9:
            self.L.append("G0 Z%.3f" % Z_SAFE); self.z = Z_SAFE
        self.L.append("G0 X%.3f Y%.3f" % (x, y))

    def rapid_z(self, z):
        self.L.append("G0 Z%.3f" % z); self.z = z

    def feed(self, x=None, y=None, z=None, f=None):
        w = "G1"
        if x is not None: w += " X%.3f" % x
        if y is not None: w += " Y%.3f" % y
        if z is not None: w += " Z%.3f" % z; self.z = z
        if f is not None and f != self.f: w += " F%d" % f; self.f = f
        self.L.append(w)

    def tool(self, tn, s, title):
        self.L += ["", "(%s)" % title, "M400", "M9", "T%dM6 " % tn, "M400", "M851 S100", "S%d M3" % s, "G54", "M400", "M7",
                   "G0 Z%.1f" % Z_TOOL]
        self.z = Z_TOOL; self.f = None

    def end_tool(self):
        self.L += ["G0 Z%.1f" % Z_TOOL, "M400", "M9", "M5", "M400", "M852"]; self.z = Z_TOOL


def ramp_loop(g, path, levels, f, title):
    """Laps round a closed tool-centre path, ramping down each level over one lap, then one flat lap at the bottom."""
    g.add("(%s)" % title)
    g.rapid_xy(*path[0]); g.rapid_z(Z_NEAR); g.feed(z=Z_ENTRY, f=F_HELIX)
    seg = np.hypot(*np.diff(np.vstack([path, path[:1]]), axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)]); per = cum[-1]
    z = Z_ENTRY
    for zl in levels:
        for k in range(1, len(path) + 1):
            p = path[k % len(path)]
            g.feed(p[0], p[1], z + (zl - z) * cum[k] / per, f)
        z = zl
    for k in range(1, len(path) + 1):
        p = path[k % len(path)]; g.feed(p[0], p[1], z, f)
    g.rapid_z(Z_SAFE)


def circle_path(cx, cy, r, ccw):
    n = max(24, int(2 * math.pi * r / CHORD))
    a = np.linspace(0, 2 * math.pi, n, endpoint=False) * (1 if ccw else -1)
    return np.column_stack([cx + r * np.cos(a), cy + r * np.sin(a)])


def t2_engrave(g, lines, fills):
    """Each line, then each fill as one path: its outline, then zigzag rows across it at depth (the fills are small
    convex shapes - dots, spikes - so the step between rows stays inside the cut). Hops between paths at Z_HOP."""
    g.add("(Engraving - design A strokes, %s deep in %d passes, F%d)" % (T2_STEPS[-1], len(T2_STEPS), T2_F))
    paths = [ln for ln in lines]
    for fl in fills:
        P = fl if signed_area(fl) > 0 else fl[::-1]
        path = [p for p in P] + [P[0]]
        y0, y1 = P[:, 1].min() + FILL_STEP / 2, P[:, 1].max() - FILL_STEP / 2
        flip = False
        for yy in np.arange(y0, y1 + 1e-9, FILL_STEP):
            xs = sorted(a[0] + (yy - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
                        for a, b in zip(P, np.roll(P, -1, axis=0)) if (a[1] - yy) * (b[1] - yy) < 0)
            if len(xs) >= 2 and xs[-1] - xs[0] > 1e-3:
                row = [np.array([xs[0], yy]), np.array([xs[-1], yy])]
                path += row[::-1] if flip else row
                flip = not flip
        paths.append(np.array(path))
    # no drop before the first XY: after the tool change the spindle is over the setter at the back right, and the
    # move to the plate must cross the back clamp band at Z_TOOL (review 2026-12-09: it crossed at Z5)
    for d in T2_STEPS:
        for P in paths:
            if g.z is None or g.z < Z_HOP - 1e-9:
                g.rapid_z(Z_HOP)
            g.add("G0 X%.3f Y%.3f" % tuple(P[0]))
            if g.z > Z_HOP + 1e-9:
                g.rapid_z(Z_HOP)
            g.feed(z=-d, f=T2_PLUNGE)
            for p in P[1:]:
                g.feed(p[0], p[1], f=T2_F)
            g.rapid_z(Z_HOP)
    g.rapid_z(Z_SAFE)
    return paths


def pocket_bore(g, cx, cy, r, n):
    """The stone bore cleared as a pocket, so no slug is left (Kai, 2026-12-09: "make it so that that's pocketed rather
    than contoured"). Each level: a helix down at the middle, then climb circles (CCW) stepping out POCKET_STEP to the
    roughing radius; then one finishing lap on the wall at full depth."""
    r_rough, r_fin = r - R - STOCK, r - R
    radii = list(np.arange(POCKET_R0, r_rough, POCKET_STEP)) + [r_rough]
    g.add("(%s: stone bore %.1f pocketed, levels %s, stepover %.1f, F%d)" % (n, 2 * r, POCKET_LEVELS, POCKET_STEP, F_POCKET))
    g.rapid_xy(cx + POCKET_R0, cy); g.rapid_z(Z_NEAR); g.feed(z=Z_ENTRY, f=F_HELIX)
    z = Z_ENTRY
    for zl in POCKET_LEVELS:
        g.feed(cx + POCKET_R0, cy, f=F_HELIX)
        while z > zl + 1e-9:                           # helix down on the first circle
            z = max(zl, z - HELIX_STEP_POCKET)
            g.add("G3 X%.3f Y%.3f Z%.3f I%.4f J0 F%d" % (cx + POCKET_R0, cy, z, -POCKET_R0, F_HELIX)); g.z = z; g.f = F_HELIX
        for rr in radii:                               # out in full circles
            g.feed(cx + rr, cy, f=F_POCKET)
            g.add("G3 X%.3f Y%.3f I%.4f J0" % (cx + rr, cy, -rr))
        g.feed(cx + POCKET_R0, cy, f=F_POCKET)          # back in to the middle circle for the next level
    g.add("S%d M3" % S_FIN, "(%s: stone bore finishing lap)" % n)
    g.feed(cx + r_fin, cy, f=F_FIN)
    g.add("G3 X%.3f Y%.3f I%.4f J0" % (cx + r_fin, cy, -r_fin))
    g.feed(cx + r_fin - 0.5, cy)
    g.add("S%d M3" % S_CUT)
    g.rapid_z(Z_SAFE)


def program(names, geo, place, sheet, label):
    g = G()
    W, L = sheet
    g.add("(LED sun-ray arms - %s - 2 mm 6061 on tape, ONE SIDE, engraved face up; plate %.1f x ~%.0f)" % (label, W, L),
          "(Z0 on the top of the plate; XY zero on the front-left corner as it sits. Clamps only in the front and back %g mm, no taller than 15)" % CLAMP_BAND,
          "(tools: T2 the 30 deg V-bit (engraving), then T1 the 3.175 single-flute O-flute (holes, stone bores, outlines last))",
          "G90 G94", "G17", "G21")
    g.tool(2, T2_S, "T2 - engraving, %s" % ", ".join(names))
    for n in names:
        outer, holes, lines, fills = geo[n]; pl = place[n]
        g.add("(%s)" % n)
        t2_engrave(g, [to_sheet(P, pl) for P in lines], [to_sheet(P, pl) for P in fills])
    g.end_tool()
    g.tool(1, S_CUT, "T1 - holes, stone bores, then each outline last")
    for n in names:
        outer, holes, lines, fills = geo[n]; pl = place[n]
        for (cx, cy, r) in sorted(holes, key=lambda h: h[2]):
            (sx, sy), = to_sheet([(cx, cy)], pl)
            if r < 2.5:                                # Ø3.4: a climb helix on a tiny orbit
                hr = r - R
                g.add("(%s: hole %.1f, helix r %.4f, %.1f a turn)" % (n, 2 * r, hr, HELIX_PITCH))
                g.rapid_xy(sx + hr, sy); g.rapid_z(Z_NEAR); g.feed(z=Z_ENTRY, f=F_HELIX)
                z = Z_ENTRY
                while z > Z_THRU + 1e-9:
                    z = max(Z_THRU, z - HELIX_PITCH)
                    g.add("G3 X%.3f Y%.3f Z%.3f I%.4f J0" % (sx + hr, sy, z, -hr)); g.z = z
                g.add("G3 X%.3f Y%.3f Z%.3f I%.4f J0" % (sx + hr, sy, Z_THRU, -hr))
                g.feed(sx, sy); g.rapid_z(Z_SAFE)
            else:                                      # the stone bore: pocketed, no slug (Kai, 2026-12-09)
                pocket_bore(g, sx, sy, r, n)
    for n in names:                                    # the outlines last, after every hole on the plate
        outer, holes, lines, fills = geo[n]; pl = place[n]
        P = to_sheet(outer, pl)
        rough = to_sheet(OFFS[n][round(R + STOCK, 4)], pl)[::-1]   # outside: CW for climb
        fin = to_sheet(OFFS[n][round(R, 4)], pl)[::-1]
        ramp_loop(g, rough, list(OUTLINE_LEVELS), F_SLOT, "%s: outline, %.2f left, small steps near the cut-out" % (n, STOCK))
        g.add("S%d M3" % S_FIN)
        ramp_loop(g, fin, [Z_THRU], F_FIN_OUTLINE, "%s: outline finishing pass, climb, F%d (0.9 wide at the ring's inside corner)" % (n, F_FIN_OUTLINE))
        g.add("S%d M3" % S_CUT)
    g.end_tool()
    g.add("G28", "M30", "")
    return g.L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", nargs=2, type=float, default=(137.5, 180.0))
    a = ap.parse_args()
    sheet = tuple(a.sheet)
    geo = {}
    for n in ARMS:
        outer, holes, offs = arm_geometry(n)
        lines, fills = engraving(n)
        geo[n] = (outer, holes, lines, fills)
        OFFS[n] = offs
        print("%-15s outline %d pts, holes %s, engraving %d lines %d fills" % (n, len(outer), [round(2 * h[2], 2) for h in holes], len(lines), len(fills)))
    place, top, right = nest(geo, sheet)
    os.makedirs(os.path.join(HERE, "nc"), exist_ok=True)
    jobs = [(n, (n,)) for n in ARMS] + [("pair_" + k, v) for k, v in PAIRS.items()]
    jobs.append(("three_after_diagonal_R", ("arm_diagonal_L", "arm_straight_R", "arm_straight_L")))   # Kai, 2026-12-09: "run them all at once, the other 3"
    for label, names in jobs:
        L = program(names, geo, place, sheet, label)
        open(os.path.join(HERE, "nc", "%s.cnc" % label), "w").write("\n".join(L))
    rec = dict(sheet=sheet, plate_t=T_PLATE, used_y=top, used_x=right, place=place,
               jobs={label: list(names) for label, names in jobs})
    json.dump(rec, open(os.path.join(HERE, "nest.json"), "w"), indent=1)
    print("nest: parts up to Y %.1f and X %.1f on %.1f x %.1f" % (top, right, *sheet))


if __name__ == "__main__":
    main()
