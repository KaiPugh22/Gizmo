"""
The eye's aluminium drive parts, two sets, in 2 mm 6061 on the Z1: per set the two lid links, the two horn sockets and
the yaw crank. One setup, one program, tape only. README.md has the why and the run sheet.

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/eye_links/links_nc.py

Reads ../../cad/master/eye_links/*_flat.step (outline in XY, z 0..2) and eye_links_alu.json, both written by
hardware/cad/master/tools/eye_links_alu.py. Writes nc/eye_links.cnc and nest.json.

Order: T2 spots the 2.2 holes (the links' M2 holes and the sockets' click-pin holes; Kai drills them by hand). Then T1,
part by part: each round bore (a helix: the links' seats, the hub windows, the crank's ball hole), each slot (a zigzag
ramp along its middle, then one lap at its width: the links' open slots, the blade windows), the outline roughed to
the last 0.55. Last, the cut that frees them: part by part, the last levels into the tape and one finishing lap.
"""
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CAD = os.path.normpath(os.path.join(HERE, "..", "..", "cad", "master", "eye_links"))
SETS = 2                         # one to fit, one spare, each set a column
COLUMN = ("link_upper", "link_lower", "socket", "socket", "yaw_crank")   # one set, front to back
FLAT = {"link_upper": "link_upper_flat.step", "link_lower": "link_lower_flat.step", "socket": "socket_flat.step",
        "yaw_crank": "yaw_crank_flat.step"}
COL_GAP = 4.0                    # between the columns' outlines, as GAP

T_PLATE = 2.0
Z_THRU = -T_PLATE - 0.15         # 0.15 into the tape (as the arms)
R = 3.175 / 2                    # T1, the 3.175 single-flute O-flute
STOCK = 0.15                     # left on the outline for one finishing lap
GAP = 4.0                        # outline to outline, end to end: the two channels overlap, so no strip is left loose
EDGE = 0.5                       # the cuts stay this far inside the footprint (Kai, 2026-12-09, thinnest strip)
Z_SAFE, Z_TOOL, Z_NEAR, Z_ENTRY = 3.0, 20.0, 1.0, 0.6
S_CUT, S_FIN = 12000, 10000
F_SLOT, F_HELIX, F_FIN = 500, 300, 600
LAP_STEP = 0.3                   # the arms' ramp, full width
OUTLINE_LEVELS = (-0.3, -0.6, -0.9, -1.2, -1.6)   # roughing, part by part; the last 0.55 is the freeing cut
FREE_LEVELS = (-1.85, Z_THRU)    # small steps at the cut-out (Kai, 2026-12-04)
HELIX_PITCH = 0.1                # the seat: 0.19 orbit, gentle (the arms' 3.4 holes)
SLOT_STEP = 0.2                  # down per stroke on the slot's zigzag (full width, short strokes)
T2_S, T2_PLUNGE, T2_DEPTH, T2_PECK = 12000, 150, 1.5, 0.5   # centre marks: T2, 1.5 deep (Kai, 2026-12-09)
CHORD = 0.05


def pts(wire):
    from OCP.BRepTools import BRepTools_WireExplorer
    from OCP.BRepAdaptor import BRepAdaptor_Curve
    from OCP.GCPnts import GCPnts_AbscissaPoint
    from OCP.TopAbs import TopAbs_REVERSED
    out = []
    ex = BRepTools_WireExplorer(wire.wrapped)
    while ex.More():
        e = ex.Current(); c = BRepAdaptor_Curve(e)
        ln = GCPnts_AbscissaPoint.Length_s(c)
        n = max(2, int(math.ceil(ln / CHORD)) + 1)
        us = np.array([GCPnts_AbscissaPoint(c, ln * k / (n - 1), c.FirstParameter()).Parameter() for k in range(n)])
        if e.Orientation() == TopAbs_REVERSED:
            us = us[::-1]
        seg = [(c.Value(u).X(), c.Value(u).Y()) for u in us]
        out += seg if not out else seg[1:]
        ex.Next()
    P = np.array(out)
    return P[:-1] if np.hypot(*(P[0] - P[-1])) < 1e-6 else P


def signed_area(P):
    x, y = P[:, 0], P[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(np.roll(x, -1), y))


def dense(P, step=0.01):
    seg = np.vstack([P, P[:1]]); out = []
    for a, b in zip(seg[:-1], seg[1:]):
        k = max(1, int(np.hypot(*(b - a)) / step))
        out += [a + (b - a) * t for t in np.linspace(0, 1, k, endpoint=False)]
    return np.array(out)


def fill_mask(P, x0, y0, h, W, H):
    """Scanline fill of a closed polygon on a grid (cell centres)."""
    m = np.zeros((H, W), bool)
    A = P; B = np.roll(P, -1, axis=0)
    ys = y0 + (np.arange(H) + 0.5) * h
    for j, y in enumerate(ys):
        c = (A[:, 1] > y) != (B[:, 1] > y)
        if not c.any():
            continue
        a, b = A[c], B[c]
        xs = np.sort(a[:, 0] + (y - a[:, 1]) * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1]))
        for x1, x2 in zip(xs[0::2], xs[1::2]):
            i1, i2 = int(np.ceil((x1 - x0) / h - 0.5)), int(np.floor((x2 - x0) / h - 0.5))
            if i2 >= i1:
                m[j, max(i1, 0):min(i2, W - 1) + 1] = True
    return m


def offset_path(P, d, h=0.01):
    """The tool-centre path a distance d outside polygon P: the d level of the distance field (scipy's EDT on a
    0.01 grid), traced by marching squares, longest loop, CCW. OCCT's offset_2d gives up on these outlines (the slot
    and the seat fold it)."""
    from scipy.ndimage import distance_transform_edt
    pad = d + 0.5
    x0, y0 = P.min(0) - pad
    W, H = [int(np.ceil(v / h)) + 1 for v in (P.max(0) - P.min(0) + 2 * pad)]
    inside = fill_mask(P, x0, y0, h, W, H)
    F = distance_transform_edt(~inside) * h - distance_transform_edt(inside) * h - d   # <0 inside the offset
    segs = {}
    def interp(j1, i1, j2, i2):
        a, b = F[j1, i1], F[j2, i2]
        t = a / (a - b)
        return (x0 + (i1 + 0.5 + t * (i2 - i1)) * h, y0 + (j1 + 0.5 + t * (j2 - j1)) * h)
    neg = F < 0
    edges = []
    for j in range(H - 1):
        row = neg[j:j + 2]
        code = row[0, :-1] * 1 + row[0, 1:] * 2 + row[1, 1:] * 4 + row[1, :-1] * 8
        for i in np.nonzero((code > 0) & (code < 15))[0]:
            # cell corners: 0 (j,i) 1 (j,i+1) 2 (j+1,i+1) 3 (j+1,i); edges e0 0-1, e1 1-2, e2 2-3, e3 3-0
            cs = [(j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i)]
            sgn = [neg[c] for c in cs]
            cut = [k for k in range(4) if sgn[k] != sgn[(k + 1) % 4]]
            ids = [((min(cs[k], cs[(k + 1) % 4]), max(cs[k], cs[(k + 1) % 4]))) for k in cut]
            if len(ids) == 2:
                edges.append((ids[0], ids[1]))
            else:                                    # saddle: pair by the centre's sign
                cen = F[j:j + 2, i:i + 2].mean() < 0
                if cen == sgn[0]:
                    edges += [(ids[0], ids[1]), (ids[2], ids[3])]
                else:
                    edges += [(ids[0], ids[3]), (ids[1], ids[2])]
    adj = {}
    for a, b in edges:
        adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    seen = set(); loops = []
    for start in adj:
        if start in seen:
            continue
        loop = [start]; seen.add(start); prev, cur = None, start
        while True:
            nxt = [n for n in adj[cur] if n != prev and n not in seen]
            if not nxt:
                break
            prev, cur = cur, nxt[0]; seen.add(cur); loop.append(cur)
        loops.append(loop)
    best = max(loops, key=len)
    Q = np.array([interp(e[0][0], e[0][1], e[1][0], e[1][1]) for e in best])
    if signed_area(Q) < 0:
        Q = Q[::-1]
    return rdp_closed(Q, 0.003)


def rdp(P, tol):
    """Douglas-Peucker on an open polyline (iterative)."""
    keep = np.zeros(len(P), bool); keep[0] = keep[-1] = True
    stack = [(0, len(P) - 1)]
    while stack:
        a, b = stack.pop()
        if b <= a + 1:
            continue
        ab = P[b] - P[a]; L = np.hypot(*ab)
        seg = P[a + 1:b] - P[a]
        dd = np.abs(seg[:, 0] * ab[1] - seg[:, 1] * ab[0]) / L if L > 1e-12 else np.hypot(*seg.T)
        k = int(np.argmax(dd))
        if dd[k] > tol:
            m = a + 1 + k; keep[m] = True
            stack += [(a, m), (m, b)]
    return P[keep]


def rdp_closed(Q, tol):
    far = int(np.argmax(np.hypot(*(Q - Q[0]).T)))
    A = rdp(Q[:far + 1], tol); B = rdp(np.vstack([Q[far:], Q[:1]]), tol)
    return np.vstack([A, B[1:-1]])


def features(name, rec):
    """Spots (x, y), bores (x, y, r) and slots (start, end, half width, open) in the part's flat frame."""
    hw = rec["SLOT_W"] / 2
    if name.startswith("link_"):
        hy = rec["HY"][name[5:]]
        return dict(spots=[(0.0, 0.0)], bores=[(hy, 0.0, rec["SEAT_D"] / 2)],
                    slots=[((hy, -rec["FORK"][1] - R - 0.6), (hy, 0.0), hw, True)])
    W = rec["WIN"]
    if name == "socket":
        return dict(spots=[(rec["CRANK_R"], 0.0)], bores=[(0.0, 0.0, W["hub_r"])],
                    slots=[((0.0, 0.0), (W["sock_end"] - W["hw"], 0.0), W["hw"], False)])
    return dict(spots=[], bores=[(0.0, 0.0, W["hub_r"]), (rec["YAW_CRANK_R"], 0.0, rec["CRANK_BALL_D"] / 2)],
                slots=[((0.0, 0.0), (W["crank_end"] + W["hw"], 0.0), W["hw"], False)])


def part_geometry(name, rec):
    """Outline (CCW), its windows (inner polygons that are milled), the tool-centre paths round it, the features."""
    from build123d import import_step, Plane, section
    from scipy.spatial import cKDTree
    s = import_step(os.path.join(CAD, FLAT[name]))
    face = max(section(s, Plane.XY.offset(T_PLATE / 2)).faces(), key=lambda f: f.area)
    outer = pts(face.outer_wire())
    if signed_area(outer) < 0:
        outer = outer[::-1]
    tree = cKDTree(dense(outer))
    offs = {}
    for d in (R + STOCK, R):
        Q = offset_path(outer, d + 0.012)
        dist, _ = tree.query(dense(Q, 0.005))
        if dist.min() < d - 0.003:
            raise SystemExit("%s: offset %.3f dips to %.4f" % (name, d, dist.min()))
        offs[round(d, 4)] = Q
    windows, drilled = [], []
    for w in face.inner_wires():
        P = pts(w)
        (drilled if abs(signed_area(P)) < 5.0 else windows).append(P)   # the 2.2 holes are drilled by hand
    return dict(outer=outer, offs=offs, windows=windows, drilled=drilled, **features(name, rec))


# ------------------------------------------------------------------------------------------------- the nest
def nest(geo):
    """SETS columns side by side, each a set front to back along Y (Y the long axis, Kai 2026-12-09); every part turned
    so its flat X runs along +Y. XY0 is the footprint's front-left corner; the cuts stay EDGE inside it."""
    reach = R + STOCK + R                                  # the roughing channel's edge, past the outline
    place = []; x = EDGE + reach; L = 0.0
    for col in range(SETS):
        y = EDGE + reach; xs = []; rows = []
        for name in COLUMN:
            Q = np.c_[-geo[name]["outer"][:, 1], geo[name]["outer"][:, 0]]
            dy = y - Q[:, 1].min()
            rows.append(dict(name=name, set=col + 1, dy=float(dy)))
            xs.append((Q[:, 0].min(), Q[:, 0].max()))
            y = float(Q[:, 1].max() + dy) + GAP
        x_lo, x_hi = min(a for a, b in xs), max(b for a, b in xs)
        for r_ in rows:
            r_["dx"] = float(x - x_lo)
        place += rows
        L = max(L, y - GAP + reach + EDGE)
        x = x + (x_hi - x_lo) + COL_GAP
    W = x - COL_GAP + reach + EDGE
    return place, (round(W, 2), round(L, 2))


def to_sheet(P, pl):
    P = np.asarray(P, float)
    return np.c_[-P[:, 1] + pl["dx"], P[:, 0] + pl["dy"]]


# ------------------------------------------------------------------------------------------------- G-code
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
        self.L += ["", "(%s)" % title, "M400", "M9", "T%dM6 " % tn, "M400", "M851 S100", "S%d M3" % s, "G54", "M400",
                   "M7", "G0 Z%.1f" % Z_TOOL]
        self.z = Z_TOOL; self.f = None

    def end_tool(self):
        self.L += ["G0 Z%.1f" % Z_TOOL, "M400", "M9", "M5", "M400", "M852"]; self.z = Z_TOOL


def first_xy_high(g, x, y):
    """After a tool change the spindle is over the setter at the back right: cross the bed at Z_TOOL, then drop."""
    g.add("G0 X%.3f Y%.3f" % (x, y))


def ramp_loop(g, path, z_from, levels, f):
    seg = np.hypot(*np.diff(np.vstack([path, path[:1]]), axis=0).T); cum = np.concatenate([[0], np.cumsum(seg)])
    per = cum[-1]; z = z_from
    for zl in levels:
        for k in range(1, len(path) + 1):
            p = path[k % len(path)]
            g.feed(p[0], p[1], z + (zl - z) * cum[k] / per, f)
        z = zl
    for k in range(1, len(path) + 1):
        p = path[k % len(path)]; g.feed(p[0], p[1], z, f)
    return z


def label(pl):
    return "%s, set %d" % (pl["name"].replace("_", " "), pl["set"])


def helix_bore(g, sx, sy, r, n, first):
    orb = r - R
    g.add("(%s: bore %.2f, helix r %.4f, %.1f a turn)" % (n, 2 * r, orb, HELIX_PITCH))
    if first:
        first_xy_high(g, sx + orb, sy)
    else:
        g.rapid_xy(sx + orb, sy)
    g.rapid_z(Z_NEAR); g.feed(z=Z_ENTRY, f=F_HELIX)
    z = Z_ENTRY
    while z > Z_THRU + 1e-9:
        z = max(Z_THRU, z - HELIX_PITCH)
        g.add("G3 X%.3f Y%.3f Z%.3f I%.4f J0" % (sx + orb, sy, z, -orb)); g.z = z
    g.add("G3 X%.3f Y%.3f I%.4f J0" % (sx + orb, sy, -orb))
    g.feed(sx, sy); g.rapid_z(Z_SAFE)


def slot(g, b, a, hw, is_open, n):
    """b: the end the cutter starts at (outside the mouth, or the middle of an already bored hub); a: the far end's
    centre. Zigzag ramp along b-a, then one lap 0.0625 either side, rounding the far end."""
    g.add("(%s: %s slot %.2f wide, zigzag ramp %.1f a stroke, then a lap at its width)"
          % (n, "open" if is_open else "window", 2 * hw, SLOT_STEP))
    g.rapid_xy(*b); g.rapid_z(Z_NEAR); g.feed(z=Z_ENTRY, f=F_HELIX)
    z = Z_ENTRY; at_b = True
    while z > Z_THRU + 1e-9:
        z = max(Z_THRU, z - SLOT_STEP)
        p = a if at_b else b
        g.feed(p[0], p[1], z, F_HELIX); at_b = not at_b
    if not at_b:
        g.feed(b[0], b[1], z, F_HELIX)
    e = hw - R
    u = (a - b) / np.hypot(*(a - b)); v = np.array([-u[1], u[0]])
    g.feed(*(b + v * e), f=F_FIN)
    g.feed(*(a + v * e)); g.feed(*(a + u * e)); g.feed(*(a - v * e)); g.feed(*(b - v * e)); g.feed(*b)
    g.rapid_z(Z_SAFE)


def program(geo, place, foot):
    g = G()
    W, L = foot
    n_spot = sum(len(geo[p["name"]]["spots"]) for p in place)
    g.add("(Eye drive, aluminium - %d sets of: 2 lid links, 2 horn sockets, 1 yaw crank - 2 mm 6061 on tape, ONE SIDE)" % SETS,
          "(Footprint %.1f x %.1f, Y the long axis. XY0 = the footprint's front-left corner; Z0 = the plate's top)" % (W, L),
          "(Tape only, no clamps within 5 mm of the footprint. T2 the 30 deg V-bit, then T1 the 3.175 single-flute O-flute)",
          "(After: drill the %d centre marks 2.2 by hand: the links' M2 crank screws, the sockets' click pins)" % n_spot,
          "G90 G94", "G17", "G21")
    g.tool(2, T2_S, "T2 - %d centre marks, %.1f deep, pecked %.1f" % (n_spot, T2_DEPTH, T2_PECK))
    first = True
    for pl in place:
        for (cx, cy) in geo[pl["name"]]["spots"]:
            (sx, sy), = to_sheet([(cx, cy)], pl)
            g.add("(%s: 2.2 hole, centre mark)" % label(pl))
            if first:
                first_xy_high(g, sx, sy); first = False
            else:
                g.rapid_xy(sx, sy)
            g.rapid_z(Z_NEAR)
            z = 0.0
            while z > -T2_DEPTH + 1e-9:
                z = max(-T2_DEPTH, z - T2_PECK)
                g.feed(z=z, f=T2_PLUNGE)
                g.rapid_z(Z_NEAR)
    g.end_tool()
    g.tool(1, S_CUT, "T1 - part by part: bores, slots, outline roughed; then the freeing cut over all parts")
    first = True
    for pl in place:
        gg = geo[pl["name"]]; n = label(pl)
        for (cx, cy, r) in gg["bores"]:
            (sx, sy), = to_sheet([(cx, cy)], pl)
            helix_bore(g, sx, sy, r, n, first); first = False
        for (b, a, hw, is_open) in gg["slots"]:
            bb, aa = to_sheet([b, a], pl)
            slot(g, bb, aa, hw, is_open, n)
        rough = to_sheet(gg["offs"][round(R + STOCK, 4)], pl)
        rough = rough if signed_area(rough) < 0 else rough[::-1]
        g.add("(%s: outline roughed to Z%.2f, %.2f left on the wall)" % (n, OUTLINE_LEVELS[-1], STOCK))
        g.rapid_xy(*rough[0]); g.rapid_z(Z_NEAR); g.feed(z=Z_ENTRY, f=F_HELIX)
        ramp_loop(g, rough, Z_ENTRY, OUTLINE_LEVELS, F_SLOT)
        g.rapid_z(Z_SAFE)
    g.add("(The freeing cut, last: each part's last %.2f in small steps, then its finishing lap)" % (OUTLINE_LEVELS[-1] - Z_THRU))
    for pl in place:
        gg = geo[pl["name"]]; n = label(pl)
        rough = to_sheet(gg["offs"][round(R + STOCK, 4)], pl)
        rough = rough if signed_area(rough) < 0 else rough[::-1]
        fin = to_sheet(gg["offs"][round(R, 4)], pl)
        fin = fin if signed_area(fin) < 0 else fin[::-1]
        g.add("(%s: freed)" % n)
        g.rapid_xy(*rough[0]); g.rapid_z(Z_NEAR); g.feed(z=OUTLINE_LEVELS[-1], f=F_HELIX)   # down the cut channel at feed
        ramp_loop(g, rough, OUTLINE_LEVELS[-1], FREE_LEVELS, F_SLOT)
        g.rapid_z(Z_SAFE)
        g.add("S%d M3" % S_FIN, "(%s: finishing lap, climb, F%d)" % (n, F_FIN))
        g.rapid_xy(*fin[0]); g.rapid_z(Z_NEAR); g.feed(z=Z_ENTRY, f=F_HELIX)
        ramp_loop(g, fin, Z_ENTRY, [Z_THRU], F_FIN)
        g.rapid_z(Z_SAFE)
        g.add("S%d M3" % S_CUT)
    g.end_tool()
    g.add("G28", "M30", "")
    return g.L


def main():
    rec = json.load(open(os.path.join(CAD, "eye_links_alu.json")))
    if abs(rec["T"] - T_PLATE) > 1e-9:
        raise SystemExit("the parts are drawn %.2f thick, the program cuts %.2f" % (rec["T"], T_PLATE))
    geo = {n: part_geometry(n, rec) for n in FLAT}
    place, foot = nest(geo)
    os.makedirs(os.path.join(HERE, "nc"), exist_ok=True)
    L = program(geo, place, foot)
    open(os.path.join(HERE, "nc", "eye_links.cnc"), "w").write("\n".join(L))
    json.dump(dict(footprint=foot, plate_t=T_PLATE, sets=SETS, place=place), open(os.path.join(HERE, "nest.json"), "w"), indent=1)
    print("footprint %.2f x %.2f (X x Y), %d parts, %d lines" % (foot[0], foot[1], len(place), len(L)))


if __name__ == "__main__":
    main()
