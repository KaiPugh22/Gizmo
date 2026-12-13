"""
The wing mount's geometry for the CAM, read from the STEPs on every build (mount_nc.py uses it). Why each step is what
it is: README.md beside this file.

A mount STEP is laid flat as cut: the stock's rear face at z 0, the web's top at z 2, the rail block and hanger (the
stock's front face) at z 10. Its bottom face's outer wire is the through-outline, T-slot included; the T-slot is found
as the stretch of that wire whose ends are 3.6 apart but whose length is over 25 (its mouth at the foot).
"""
import math

import numpy as np
from build123d import Axis, Edge, Kind, Location, Wire, import_step
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepTools import BRepTools_WireExplorer
from OCP.GeomAbs import GeomAbs_Circle, GeomAbs_Line
from OCP.TopAbs import TopAbs_REVERSED

R1 = 3.175 / 2


# ---------------------------------------------------------------- wires as ordered point loops -------------------
def wire_edges(wire):
    """The wire's edges in order, each as (build123d Edge, p0, p1, kind, centre, ccw) oriented along the wire."""
    out = []
    ex = BRepTools_WireExplorer(wire.wrapped)
    while ex.More():
        e = ex.Current()
        c = BRepAdaptor_Curve(e)
        a, b = c.FirstParameter(), c.LastParameter()
        rev = e.Orientation() == TopAbs_REVERSED
        pa, pb, pm = c.Value(a), c.Value(b), c.Value((a + b) / 2)
        p0, p1 = ((pb.X(), pb.Y()), (pa.X(), pa.Y())) if rev else ((pa.X(), pa.Y()), (pb.X(), pb.Y()))
        if c.GetType() == GeomAbs_Line:
            out.append(dict(edge=Edge(e), p0=p0, p1=p1, kind='L'))
        elif c.GetType() == GeomAbs_Circle:
            ctr = c.Circle().Location()
            cx, cy = ctr.X(), ctr.Y()
            cr = (p0[0] - cx) * (pm.Y() - cy) - (p0[1] - cy) * (pm.X() - cx)
            out.append(dict(edge=Edge(e), p0=p0, p1=p1, kind='A', c=(cx, cy), ccw=cr > 0,
                            r=math.hypot(p0[0] - cx, p0[1] - cy)))
        else:
            raise ValueError('edge type %s in a toolpath wire' % c.GetType())
        ex.Next()
    return [d for d in out if math.dist(d['p0'], d['p1']) > 1e-7 or d['kind'] == 'A']


def edge_points(d, chord=0.002):
    """Points along one oriented edge, p0 included, p1 not: arcs to a 0.002 chord error."""
    if d['kind'] == 'L':
        return [d['p0']]
    cx, cy = d['c']
    r = d['r']
    a0 = math.atan2(d['p0'][1] - cy, d['p0'][0] - cx)
    a1 = math.atan2(d['p1'][1] - cy, d['p1'][0] - cx)
    sw = (a1 - a0) % (2 * math.pi) if d['ccw'] else -((a0 - a1) % (2 * math.pi))
    if abs(sw) < 1e-9:
        sw = 2 * math.pi if d['ccw'] else -2 * math.pi
    step = 2 * math.acos(max(-1.0, 1 - chord / r)) if r > chord else math.pi / 8
    n = max(2, int(math.ceil(abs(sw) / step)))
    return [(cx + r * math.cos(a0 + sw * k / n), cy + r * math.sin(a0 + sw * k / n)) for k in range(n)]


def loop_points(wire, chord=0.002):
    """A closed wire as an ordered point loop (first point not repeated)."""
    pts = []
    for d in wire_edges(wire):
        pts += edge_points(d, chord)
    P = np.array(pts)
    keep = np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]
    return P[keep]


def area(P):
    return 0.5 * float(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]))


def ccw(P, want=True):
    return P if (area(P) > 0) == want else P[::-1]


def offset_loop(wire, d, outward):
    """The closed wire offset by d to its outside (outward) or inside, as a point loop: OCC's offset with round joins,
    whichever sign gives the larger (outside) or smaller (inside) area."""
    cands = []
    for sd in (d, -d):
        try:
            w = wire.offset_2d(sd, kind=Kind.ARC)
        except Exception:                                    # noqa: BLE001  one sign can fail on a narrow neck
            continue
        ws = w if isinstance(w, list) else [w]
        if len(ws) != 1:
            continue
        P = loop_points(ws[0])
        cands.append((abs(area(P)), P))
    assert len(cands) >= 1, ('offset failed', d)
    cands.sort(key=lambda t: t[0])
    return cands[-1][1] if outward else cands[0][1]


def rdp(P, eps=0.002):
    """Douglas-Peucker on an open polyline."""
    P = np.asarray(P)
    if len(P) < 3:
        return P
    keep = np.zeros(len(P), bool)
    keep[0] = keep[-1] = True
    st = [(0, len(P) - 1)]
    while st:
        i, j = st.pop()
        if j <= i + 1:
            continue
        a, b = P[i], P[j]
        v = b - a
        L = np.linalg.norm(v)
        seg = P[i + 1:j]
        if L > 1e-12:
            dd = np.abs(v[0] * (seg[:, 1] - a[1]) - v[1] * (seg[:, 0] - a[0])) / L
        else:
            dd = np.linalg.norm(seg - a, axis=1)
        k = int(np.argmax(dd))
        if dd[k] > eps:
            keep[i + 1 + k] = True
            st += [(i, i + 1 + k), (i + 1 + k, j)]
    return P[keep]


def rdp_loop(P, eps=0.002):
    return rdp(np.vstack([P, P[:1]]), eps)[:-1]


def resample(P, step=0.02, closed=False):
    Q = np.vstack([P, P[:1]]) if closed else np.asarray(P)
    out = [Q[0]]
    for a, b in zip(Q, Q[1:]):
        n = max(1, int(np.linalg.norm(b - a) / step))
        out += list(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    out = np.array(out)
    return out[:-1] if closed else out


def start_near(P, q):
    k = int(np.argmin(np.hypot(P[:, 0] - q[0], P[:, 1] - q[1])))
    return np.vstack([P[k:], P[:k]])


def inside(poly, pts):
    """Even-odd point in polygon, vectorised over points."""
    x, y = pts[:, 0], pts[:, 1]
    res = np.zeros(len(pts), bool)
    px, py = poly[:, 0], poly[:, 1]
    qx, qy = np.roll(px, -1), np.roll(py, -1)
    for a, b, c, d in zip(px, py, qx, qy):
        cond = (b > y) != (d > y)
        with np.errstate(divide='ignore', invalid='ignore'):
            xi = a + (y - b) * (c - a) / (d - b)
        res ^= cond & (x < xi)
    return res


# ---------------------------------------------------------------- the part --------------------------------------
def load(fn, T_design=10.0):
    """The mount from its STEP, moved so its bounding box starts at 0, 0, 0. Faces by height: the foot (z 0, the
    outline), the web's top (z 2) and the block's top (z 10)."""
    s = import_step(fn)
    bb = s.bounding_box()
    assert abs(bb.size.Z - T_design) < 0.02, (fn, bb.size)
    s = s.moved(Location((-bb.min.X, -bb.min.Y, -bb.min.Z)))
    lv = {}
    for f in s.faces():
        n = f.normal_at()
        if abs(n.Z) > 0.99:
            lv.setdefault(round(f.center().Z, 2), []).append(f)
    assert sorted(lv) == [0.0, 2.0, 10.0], (fn, sorted(lv))
    foot = [f for f in lv[0.0] if f.normal_at().Z < 0]
    assert len(foot) == 1 and len(lv[2.0]) == 1 and len(lv[10.0]) == 1
    return dict(src=fn, solid=s, size=(bb.size.X, bb.size.Y), foot=foot[0], web=lv[2.0][0], blk=lv[10.0][0])


def placed(p, rot, dx, dy):
    """A copy of the part's faces turned rot deg about its bounding-box centre, then moved by dx, dy."""
    W_, L_ = p['size']
    q = dict(p)
    for k in ('foot', 'web', 'blk'):
        f = p[k].moved(Location((-W_ / 2, -L_ / 2, 0)))
        if rot:
            f = f.rotate(Axis.Z, rot)
        bw, bl = (W_, L_) if rot % 180 == 0 else (L_, W_)
        q[k] = f.moved(Location((dx + bw / 2, dy + bl / 2, 0)))
    q['rot'], q['dx'], q['dy'] = rot, dx, dy
    return q


def fit_circle(P):
    A = np.c_[2 * P, np.ones(len(P))]
    sol = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)[0]
    return float(sol[0]), float(sol[1]), float(math.sqrt(sol[2] + sol[0] ** 2 + sol[1] ** 2))


def analyse(q, mouth_max=4.0, slot_min=25.0):
    """Everything the toolpaths need, in the placed frame:
    outline   the through-outline as a point loop (T-slot included)
    noslot    the wire with the T-slot's stretch replaced by the chord across its mouth (the outline channel's path)
    slotw     the T-slot closed by an extension out past its mouth, so its offset runs on out into the channel
    axis      (mouth middle, unit vector into the slot, unit normal), the slot's width
    ears      the web's two holes, (x, y, r)
    wall      the block's wall over the web, as a polyline from one outline edge to the other
    """
    E = wire_edges(q['foot'].outer_wire())
    V = np.array([d['p0'] for d in E])
    n = len(E)
    seglen = np.array([d['edge'].length for d in E])
    cum = np.r_[0, np.cumsum(seglen)]
    best = None
    for i in range(n):
        dv = np.hypot(V[:, 0] - V[i, 0], V[:, 1] - V[i, 1])
        for j in np.nonzero((dv < mouth_max) & (np.arange(n) > i))[0]:
            path = cum[j] - cum[i]
            other = cum[-1] - path
            run = min(path, other)
            if run > slot_min and (best is None or run > best[0]):
                best = (run, i, j, path <= other)
    assert best is not None, 'no T-slot mouth found'
    _, i, j, fwd = best
    if fwd:
        slot_e, rest_e, m0, m1 = E[i:j], E[j:] + E[:i], V[i], V[j]       # the slot runs m0 -> m1 along the wire
    else:
        slot_e, rest_e, m0, m1 = E[j:] + E[:i], E[i:j], V[j], V[i]
    noslot = Wire([d['edge'] for d in rest_e] + [Edge.make_line((m0[0], m0[1], 0), (m1[0], m1[1], 0))])   # rest: m1 -> m0
    # the slot's axis: from the mouth's middle to the far end of the slot
    sp = np.array([pt for d in slot_e for pt in edge_points(d)])
    mid = (m0 + m1) / 2
    far = sp[np.argmax(np.hypot(sp[:, 0] - mid[0], sp[:, 1] - mid[1]))]
    # the axis is the neck walls' direction: the two longest straight edges touching the mouth
    w0 = [d for d in slot_e if d['kind'] == 'L'][0]
    ax = np.array(w0['p1']) - np.array(w0['p0'])
    ax /= np.linalg.norm(ax)
    if np.dot(ax, far - mid) < 0:
        ax = -ax
    nrm = np.array([-ax[1], ax[0]])
    width = abs(float(np.dot(m1 - m0, nrm)))
    # the slot closed by an extension EXT out past its mouth, along the neck walls
    EXT = 2 * R1 + 0.6
    a0 = m1 - ax * EXT
    a1 = m0 - ax * EXT
    slotw = Wire([d['edge'] for d in slot_e] + [Edge.make_line((m1[0], m1[1], 0), (a0[0], a0[1], 0)),
                                                 Edge.make_line((a0[0], a0[1], 0), (a1[0], a1[1], 0)),
                                                 Edge.make_line((a1[0], a1[1], 0), (m0[0], m0[1], 0))])
    # the web's holes
    ears = []
    for w in q['web'].inner_wires():
        P = loop_points(w, 0.001)
        ears.append(fit_circle(P))
    # the block's wall over the web: the block face's outline where it is not on the through-outline
    outline = loop_points(q['foot'].outer_wire(), 0.002)
    from scipy.spatial import cKDTree
    tr = cKDTree(resample(outline, 0.005, closed=True))
    B = resample(loop_points(q['blk'].outer_wire(), 0.002), 0.02, closed=True)
    off = tr.query(B)[0] > 0.01
    wall = B[off]
    # order the wall along its own length: it is one open stretch of the block's loop
    first = int(np.nonzero(off & ~np.roll(off, 1))[0][0])
    seq = [ii for ii in np.roll(np.arange(len(B)), -first) if off[ii]]
    wall = B[seq]
    return dict(outline=outline, noslot=noslot, slotw=slotw, mouth=(m0, m1), axis=(mid, ax, nrm), width=width,
                slot_pts=sp, ears=ears, wall=wall,
                web_pts=loop_points(q['web'].outer_wire(), 0.002), blk_pts=loop_points(q['blk'].outer_wire(), 0.002))
