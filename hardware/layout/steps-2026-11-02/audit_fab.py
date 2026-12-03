#!/usr/bin/env python3
"""BC-EYE: read-only audit of a board against JLC 4-layer limits, measured from the geometry.

    KiCad's python3 audit_fab.py BOARD.kicad_pcb

DRC checks the rules in the project; this checks the fab numbers themselves, and a few things DRC
has no rule for: silk sizes on footprint items, hole to the filled pours, slot widths. It copies the
board to a temp folder first and writes nothing else. Local mm: (170, 20) is the origin.

Limits: via 0.25/0.15, track and gap 0.09, hole to other copper 0.2, hole to hole 0.2, silk line
0.15, silk text 1.0 tall. Exit 0 clean, 1 if anything is under a limit.
"""
import collections
import math
import os
import shutil
import sys
import tempfile

import pcbnew

OX, OY = 170.0, 20.0
LIM = dict(via=0.25, drill=0.15, track=0.09, hole_copper=0.2, hole_hole=0.2, silk_line=0.15, silk_text=1.0, stroke=0.15)
keep = []
hold = lambda x: (keep.append(x), x)[1]
mm = pcbnew.ToMM


def load(path):
    src, name = os.path.split(os.path.abspath(path))
    tmp = tempfile.mkdtemp(prefix="bc_eye_audit_")
    stem = os.path.splitext(name)[0]
    for f in (name, stem + ".kicad_pro", stem + ".kicad_dru", "fp-lib-table"):
        if os.path.exists(os.path.join(src, f)):
            shutil.copyfile(os.path.join(src, f), os.path.join(tmp, f))
    return hold(pcbnew.LoadBoard(os.path.join(tmp, name)))


def loc(p):
    return round(mm(p.x) - OX, 3), round(mm(p.y) - OY, 3)


def dseg(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]
    L = vx * vx + vy * vy
    t = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy) / L))
    return math.hypot(p[0] - a[0] - t * vx, p[1] - a[1] - t * vy)


def seg_seg(a, b, c, d):
    def cr(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    if cr(a, b, c) * cr(a, b, d) < 0 and cr(c, d, a) * cr(c, d, b) < 0:
        return 0.0
    return min(dseg(a, c, d), dseg(b, c, d), dseg(c, a, b), dseg(d, a, b))


def holes(board):
    """(label, net, a, b, r, plated): a hole as a capsule from a to b, radius r."""
    out = []
    for t in map(hold, board.GetTracks()):
        if t.Type() == pcbnew.PCB_VIA_T:
            c = (mm(t.GetPosition().x), mm(t.GetPosition().y))
            out.append((f"via {t.GetNetname()} {loc(t.GetPosition())}", t.GetNetname(), c, c, mm(t.GetDrillValue()) / 2, True))
    for f in map(hold, board.GetFootprints()):
        for p in map(hold, f.Pads()):
            d = p.GetDrillSize()
            if d.x <= 0:
                continue
            c = p.GetPosition()
            w, h = mm(d.x), mm(d.y)
            r = min(w, h) / 2
            L = (max(w, h) - 2 * r) / 2
            ang = math.radians(p.GetOrientationDegrees())
            ux, uy = (math.cos(ang), -math.sin(ang)) if w >= h else (math.sin(ang), math.cos(ang))
            cx, cy = mm(c.x), mm(c.y)
            a, b = (cx - ux * L, cy - uy * L), (cx + ux * L, cy + uy * L)
            plated = p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
            out.append((f"{f.GetReference()}.{p.GetNumber()} {loc(c)}", p.GetNetname(), a, b, r, plated))
    return out


def main():
    board = load(sys.argv[1])
    bad = []
    print("== vias, tracks")
    tr = list(map(hold, board.GetTracks()))
    vias = [t for t in tr if t.Type() == pcbnew.PCB_VIA_T]
    segs = [t for t in tr if t.Type() != pcbnew.PCB_VIA_T]
    c = collections.Counter((mm(v.GetWidth(pcbnew.F_Cu)), mm(v.GetDrillValue())) for v in vias)
    print("vias by size:", dict(c))
    for (w, d), n in c.items():
        if w < LIM["via"] or d < LIM["drill"]:
            bad.append(f"via {w}/{d} x{n}")
    if c:
        print("min annular", min((w - d) / 2 for w, d in c))
    if segs:
        w = min(mm(t.GetWidth()) for t in segs)
        print("tracks", len(segs), "min width", w)
        if w < LIM["track"]:
            bad.append(f"track {w}")

    print("== holes")
    hs = holes(board)
    kinds = collections.Counter()
    for label, net, a, b, r, plated in hs:
        slot = a != b
        kinds[("PTH" if plated else "NPTH", round(2 * r, 3), round(dseg(a, b, b) + 2 * r, 3) if slot else None)] += 1
    for k, n in sorted(kinds.items(), key=str):
        print(" ", k, n)
    best = (9e9, "")
    for i in range(len(hs)):
        for j in range(i + 1, len(hs)):
            x, y = hs[i], hs[j]
            g = seg_seg(x[2], x[3], y[2], y[3]) - x[4] - y[4]
            if g < best[0]:
                best = (g, x[0] + " / " + y[0])
            if g < LIM["hole_hole"]:
                bad.append(f"hole to hole {g:.3f}: {x[0]} / {y[0]}")
    print("hole to hole min %.3f  %s" % best)

    print("== hole to other-net copper")
    # Pads, on every copper layer they sit on, and the filled pours.
    rows = []
    pads = [(f, q) for f in map(hold, board.GetFootprints()) for q in map(hold, f.Pads())]
    for label, net, a, b, r, plated in hs:
        for f, q in pads:
            if q.GetNetname() == net and net:
                continue
            if q.GetDrillSize().x > 0 and q.GetPosition() == pcbnew.VECTOR2I(pcbnew.FromMM(a[0]), pcbnew.FromMM(a[1])):
                continue
            if not q.IsOnCopperLayer():     # paste-only apertures have no copper
                continue
            own = f"{f.GetReference()}.{q.GetNumber()}"
            if label.startswith(own + " "):
                continue
            s = hold(q.GetEffectivePolygon(pcbnew.F_Cu if q.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu))
            o = hold(s.COutline(0))
            n = o.PointCount()
            d = min(seg_seg(a, b, (mm(o.CPoint(k).x), mm(o.CPoint(k).y)), (mm(o.CPoint((k + 1) % n).x), mm(o.CPoint((k + 1) % n).y))) for k in range(n))
            rows.append((d - r, f"{label} to pad {own} [{q.GetNetname()}]"))
    fills = []
    for z in map(hold, board.Zones()):
        if z.GetIsRuleArea():
            continue
        for layer in map(int, z.GetLayerSet().Seq()):
            fp = hold(z.GetFilledPolysList(layer))
            for i in range(fp.OutlineCount()):
                for ring in [hold(fp.COutline(i))] + [hold(fp.CHole(i, h)) for h in range(fp.HoleCount(i))]:
                    pts = [(mm(ring.CPoint(k).x), mm(ring.CPoint(k).y)) for k in range(ring.PointCount())]
                    fills.append((z.GetNetname(), board.GetLayerName(layer), pts))
    for label, net, a, b, r, plated in hs:
        for znet, layer, pts in fills:
            if znet == net:
                continue
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            if min(xs) - 1 > a[0] or max(xs) + 1 < a[0] or min(ys) - 1 > a[1] or max(ys) + 1 < a[1]:
                continue
            d = min(seg_seg(a, b, pts[k], pts[(k + 1) % len(pts)]) for k in range(len(pts)))
            rows.append((d - r, f"{label} to {layer} pour [{znet}]"))
    rows.sort(key=lambda x: x[0])
    for d, why in rows[:6]:
        print("  %.3f %s" % (d, why))
    for d, why in rows:
        if d < LIM["hole_copper"]:
            bad.append("hole to copper %.3f: %s" % (d, why))

    print("== copper gap, different nets")
    rings = []
    for f, q in pads:
        if not q.IsOnCopperLayer():
            continue
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            if q.IsOnLayer(layer):
                o = hold(hold(q.GetEffectivePolygon(layer)).COutline(0))
                pts = [(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]
                rings.append((f"{f.GetReference()}.{q.GetNumber()}", q.GetNetname(), layer, pts, 0.0))
    for v in vias:
        c = (mm(v.GetPosition().x), mm(v.GetPosition().y))
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            rings.append((f"via {loc(v.GetPosition())}", v.GetNetname(), layer, [c, c], mm(v.GetWidth(pcbnew.F_Cu)) / 2))
    for s in segs:
        a, e = s.GetStart(), s.GetEnd()
        rings.append((f"track {loc(a)}", s.GetNetname(), s.GetLayer(), [(mm(a.x), mm(a.y)), (mm(e.x), mm(e.y))], mm(s.GetWidth()) / 2))
    box = [(min(p[0] for p in r[3]) - r[4], min(p[1] for p in r[3]) - r[4], max(p[0] for p in r[3]) + r[4], max(p[1] for p in r[3]) + r[4]) for r in rings]
    gaps = []
    for i in range(len(rings)):
        a = rings[i]
        for j in range(i + 1, len(rings)):
            b = rings[j]
            if a[2] != b[2] or a[1] == b[1] or a[0].split(".")[0] == b[0].split(".")[0] and not a[1] and not b[1]:
                continue
            if box[i][0] - 0.5 > box[j][2] or box[j][0] - 0.5 > box[i][2] or box[i][1] - 0.5 > box[j][3] or box[j][1] - 0.5 > box[i][3]:
                continue
            A, B = a[3], b[3]
            d = min(seg_seg(A[k], A[(k + 1) % len(A)], B[m], B[(m + 1) % len(B)]) for k in range(len(A)) for m in range(len(B))) - a[4] - b[4]
            gaps.append((d, f"{a[0]} [{a[1]}] / {b[0]} [{b[1]}]"))
    gaps.sort(key=lambda x: x[0])
    for d, why in gaps[:5]:
        print("  %.3f %s" % (d, why))
    for d, why in gaps:
        if d < LIM["track"]:
            bad.append("copper gap %.3f: %s" % (d, why))

    print("== silk")
    lines, texts = [], []
    def item(owner, it):
        ln = it.GetLayer()
        if ln not in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            return
        if isinstance(it, (pcbnew.PCB_TEXT, pcbnew.PCB_FIELD)) or it.Type() in (pcbnew.PCB_TEXT_T, pcbnew.PCB_FIELD_T):
            if hasattr(it, "IsVisible") and not it.IsVisible():
                return
            texts.append((owner, board.GetLayerName(ln), it.GetText(), mm(it.GetTextHeight()), mm(it.GetTextThickness()), loc(it.GetPosition())))
        elif it.Type() == pcbnew.PCB_SHAPE_T:
            w = mm(it.GetWidth())
            if w > 0 or not it.IsFilled():
                lines.append((owner, board.GetLayerName(ln), w))
    for d in map(hold, board.GetDrawings()):
        item("board", d)
    for f in map(hold, board.GetFootprints()):
        for d in map(hold, f.GraphicalItems()):
            item(f.GetReference(), d)
        for t in map(hold, f.GetFields()):
            item(f.GetReference(), t)
    c = collections.Counter((s, w) for _, s, w in lines)
    print("line widths:", sorted(c.items()))
    thin = collections.Counter(o for o, s, w in lines if w < LIM["silk_line"])
    print("parts with lines under %.2f: %d, %s" % (LIM["silk_line"], len(thin), " ".join(sorted(thin))))
    c = collections.Counter((s, h, t) for _, s, _, h, t, _ in texts)
    print("text height, stroke:", sorted(c.items()))
    for o, s, tx, h, t, p in texts:
        if h < LIM["silk_text"]:
            print("  short text", o, s, repr(tx), h, t, p)
    if lines and min(w for _, _, w in lines) < LIM["silk_line"]:
        bad.append("silk lines under limit: %d" % sum(thin.values()))
    short = [x for x in texts if x[3] < LIM["silk_text"]]
    if short:
        bad.append("silk text under limit: %d" % len(short))

    print("== outline")
    ed = [hold(d) for d in map(hold, board.GetDrawings()) if d.GetLayer() == pcbnew.Edge_Cuts]
    print(len(ed), "edge items; extents", [round(mm(v), 3) for v in (board.GetBoardEdgesBoundingBox().GetWidth(), board.GetBoardEdgesBoundingBox().GetHeight())])

    print("\nUNDER LIMIT %d" % len(bad))
    for b in bad:
        print("  " + b)
    sys.stdout.flush()
    os._exit(1 if bad else 0)


main()
