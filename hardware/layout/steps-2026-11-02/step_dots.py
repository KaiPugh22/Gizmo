#!/usr/bin/env python3
"""Add pin 1 / polarity dots to BC-EYE parts whose F.SilkS mark is missing or hidden.

    python3 step_dots.py BOARD.kicad_pcb [--out OTHER.kicad_pcb] [--dry-run] [--no-backup]
                         [--ignore-ref-text] [--json OUT]

Run with KiCad's Python, on a closed copy of the board, after step_front_silk.py.
Works from wherever the parts are in that file, so it is safe on a newer save:

  * pin 1 comes from the pad, never from the footprint's default rotation;
  * the dot goes in the footprint, so it moves and turns with the part;
  * a dot that is still good is left exactly where it is, so a second run changes
    nothing and does not write the file;
  * one of our dots that a move has made bad is replaced, never doubled. If no spot is
    left it comes off and the part reports no room, so a dot never stays on a pad;
  * the footprint's own triangle comes off a TRIANGLE_OFF part once that part has a good dot,
    and only then, so a part never ends up with no mark. Marked "triangle": "removed" in its row.

--ignore-ref-text leaves other parts' Reference and Value text out of the obstacles.
Use it only on a board that has not had the silk clean yet.

Those triangles are the one thing here that removes silk the footprint came with; other
footprint graphics are left alone. Nothing here moves a part or touches copper, and the saved copy is reloaded and compared
before it replaces the board. It refuses any path under the owner's PCB folder and a board open
in KiCad unless KICAD_LIVE_EDIT=1, as apply_moves.py does. Overwriting a board keeps a copy
beside it as <name>.before-dots-<time>.kicad_pcb, unless --no-backup. Exit code 0, or 1 if a
part has no room, or 2 if the board was refused, could not be read or the run failed, and then
the board file is untouched. Temp folders stay in the system temp area.
"""
import argparse, json, math, os, shutil, sys, tempfile, time

import pcbnew

LIVE_DIR = "/Users/kai/Documents/SideProjects/Gizmo/PCB/"   # compared as text, never opened

# Local origin of the board, only used for the report.
OX, OY = 170.0, 20.0

DOT_STROKE = 0.12          # mm
DOT_RADII = (0.19, 0.165)  # circle centre line: 0.50 mm dot, then 0.45 mm where 0.50 cannot fit
SILK_TO_PAD = 0.15         # JLC minimum; the board's own min_silk_clearance is 0
PLACE_TO_PAD = 0.155       # what a new dot aims for, so rounding cannot land under 0.15
SILK_TO_SILK = 0.05        # DRC only flags touching, this keeps a visible gap
SILK_TO_TEXT = 0.10        # the silk clean's own gap, so it never needs to move a label
PIN1_MARGIN = 0.12         # a dot must be this much nearer pad 1 than any other pad of the part
SILK_TO_BODY = 0.0         # body outlines already carry F.Fab's 0.05 mm half stroke
SILK_TO_EDGE = 0.20
REACH = 0.90               # furthest the dot's edge may sit from pad 1's edge
GRID = 0.05                # coarse search, then 0.01 around whatever survived

NAMED = ("U4 U5 U6 U10 U11 U16 U21 U22 U23 U24 U25 U26 Q1 Q2 D1 D22 C16 "
         "J5 J6 J18 J22 J24").split()
# The parts that get a dot. Everything else is only reported, so a weak mark on another part
# shows up as "mark weak" and is for a person to judge.
DOTTED = ("U22", "U24", "U25", "U26", "Q1", "Q2")
# Dotted parts whose footprint triangle has to go: U22's sits on H2's ring, U25's on R69.2, and
# U26's is 0.02 mm from R16's pads, so normal silk misalignment would put it on them. Q1, Q2 and
# U24 keep theirs: near a pad, not on one.
TRIANGLE_OFF = ("U22", "U25", "U26")
KEPT = []                  # removed pcbnew items stay referenced until exit


def mm(v):
    return v / pcbnew.PCB_IU_PER_MM


def iu(v):
    return int(round(v * pcbnew.PCB_IU_PER_MM))


def loc(p):
    return (round(p[0] - OX, 3), round(p[1] - OY, 3))


# ---------------------------------------------------------------- plain geometry

def seg_dist(p, a, b):
    ax, ay = a
    dx, dy = b[0] - ax, b[1] - ay
    d2 = dx * dx + dy * dy
    if d2 == 0:
        return math.hypot(p[0] - ax, p[1] - ay)
    t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / d2))
    return math.hypot(p[0] - ax - t * dx, p[1] - ay - t * dy)


def inside(p, poly):
    x, y = p
    hit = False
    for i in range(len(poly)):
        (x1, y1), (x2, y2) = poly[i], poly[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def poly_dist(p, poly):
    if len(poly) > 2 and inside(p, poly):
        return 0.0
    return min(seg_dist(p, poly[i], poly[i - 1]) for i in range(len(poly)))


def rim_dist(p, poly):
    """Distance to the polygon's boundary, whichever side of it p is on."""
    return min(seg_dist(p, poly[i], poly[i - 1]) for i in range(len(poly)))


def bbox(poly):
    xs = [q[0] for q in poly]
    ys = [q[1] for q in poly]
    return min(xs), min(ys), max(xs), max(ys)


def hull(points):
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts

    def half(seq):
        out = []
        for q in seq:
            while len(out) > 1:
                a, b = out[-2], out[-1]
                if (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0]) > 0:
                    break
                out.pop()
            out.append(q)
        return out[:-1]

    return half(pts) + half(pts[::-1])


class Ob:
    """One obstacle: a list of polygons with a label and an owning reference."""

    def __init__(self, polys, label, owner):
        self.polys = [p for p in polys if len(p) > 1]
        self.label = label
        self.owner = owner
        self.text = False
        boxes = [bbox(p) for p in self.polys]
        if boxes:
            self.box = (min(b[0] for b in boxes), min(b[1] for b in boxes),
                        max(b[2] for b in boxes), max(b[3] for b in boxes))
        else:                      # nothing to measure, so near() is always False
            self.box = (math.inf, math.inf, -math.inf, -math.inf)

    def near(self, p, reach):
        b = self.box
        return (b[0] - reach <= p[0] <= b[2] + reach and
                b[1] - reach <= p[1] <= b[3] + reach)

    def dist(self, p):
        return min(poly_dist(p, q) for q in self.polys)


def outlines(ps):
    out = []
    for i in range(ps.OutlineCount()):
        o = ps.COutline(i) if hasattr(ps, "COutline") else ps.Outline(i)
        v = o.CPoint
        out.append([(mm(v(j).x), mm(v(j).y)) for j in range(o.PointCount())])
    return out


def item_polys(item, layer):
    ps = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(ps, layer, 0, iu(0.005), pcbnew.ERROR_INSIDE)
    return outlines(ps)


def text_polys(item):
    ps = pcbnew.SHAPE_POLY_SET()
    try:
        item.TransformTextToPolySet(ps, 0, iu(0.01), pcbnew.ERROR_INSIDE)
    except AttributeError:         # an image or a table on the silk: its box will do
        return [box_poly(item)]
    return outlines(ps) or [box_poly(item)]


def ink_box(polys):
    """Box round the strokes. GetBoundingBox() runs well taller than the ink."""
    pts = [q for poly in polys for q in poly]
    x0, y0, x1, y1 = bbox(pts)
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def box_poly(item):
    b = item.GetBoundingBox()
    x0, y0, x1, y1 = mm(b.GetLeft()), mm(b.GetTop()), mm(b.GetRight()), mm(b.GetBottom())
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


# ---------------------------------------------------------------- board reading

class Side:
    """Everything a dot on one side of the board has to stay clear of."""

    def __init__(self, board, back, ignore_ref_text):
        self.silk = pcbnew.B_SilkS if back else pcbnew.F_SilkS
        self.fab = pcbnew.B_Fab if back else pcbnew.F_Fab
        self.crt = pcbnew.B_CrtYd if back else pcbnew.F_CrtYd
        self.cu = pcbnew.B_Cu if back else pcbnew.F_Cu
        self.mask = pcbnew.B_Mask if back else pcbnew.F_Mask
        self.pads, self.bodies, self.silks, self.glyphs, self.vias = [], [], [], [], []
        for f in board.GetFootprints():
            ref = f.GetReference()
            if f.IsFlipped() == back:
                self.bodies.append(self._body(f, ref))
            for pad in f.Pads():
                polys = []
                grow = 0.0
                if pad.IsOnLayer(self.cu):
                    polys = item_polys(pad, self.cu)
                    grow = max(0.0, mm(pad.GetSolderMaskExpansion(self.mask)))
                if pad.HasHole():
                    ps = pcbnew.SHAPE_POLY_SET()
                    pad.TransformHoleToPolygon(ps, 0, iu(0.005), pcbnew.ERROR_INSIDE)
                    polys += outlines(ps)
                if polys:
                    ob = Ob(polys, "pad %s of %s" % (pad.GetNumber(), ref), ref)
                    ob.grow = grow
                    ob.num = pad.GetNumber()
                    self.pads.append(ob)
            for g in f.GraphicalItems():
                if g.GetLayer() == self.silk:
                    polys = (item_polys(g, self.silk) if g.GetClass() == "PCB_SHAPE"
                             else [box_poly(g)])
                    self.silks.append(Ob(polys, "silk of " + ref, ref))
            for fld in f.GetFields():
                if not fld.IsVisible() or fld.GetLayer() != self.silk:
                    continue
                if ignore_ref_text:
                    continue
                label = "%s text of %s" % (fld.GetName(), ref)
                ink = text_polys(fld)
                self.silks.append(Ob([ink_box(ink)], label, "text:" + ref))
                self.silks[-1].text = True
                self.glyphs.append(Ob(ink, label, "text:" + ref))
        for d in board.GetDrawings():
            if d.GetLayer() != self.silk:
                continue
            if d.GetClass() == "PCB_SHAPE":
                self.silks.append(Ob(item_polys(d, self.silk), "board silk", ""))
            else:
                name = d.GetShownText(False) if hasattr(d, "GetShownText") else ""
                ink = text_polys(d)
                self.silks.append(Ob([ink_box(ink)], "board text '%s'" % name, ""))
                self.silks[-1].text = True
                self.glyphs.append(Ob(ink, "board text '%s'" % name, ""))
        for t in board.GetTracks():
            if t.GetClass() == "PCB_VIA":
                c = (mm(t.GetPosition().x), mm(t.GetPosition().y))
                r = mm(t.GetWidth(self.cu)) / 2
                self.vias.append(Ob([[(c[0] + r * math.cos(a * math.pi / 8),
                                       c[1] + r * math.sin(a * math.pi / 8)) for a in range(16)]],
                                    "via", ""))

    def lines_and_glyphs(self):
        return [o for o in self.silks if not o.text] + self.glyphs

    def _body(self, f, ref):
        # F.Fab can hold more than the body (U11 draws its antenna keep-out there), so
        # the courtyard's box limits what counts.
        def points(layer):
            out = []
            for g in f.GraphicalItems():
                if g.GetLayer() == layer and g.GetClass() == "PCB_SHAPE":
                    for q in item_polys(g, layer):
                        out += q
            return out

        crt = points(self.crt)
        pts = points(self.fab)
        if crt:
            x0, y0, x1, y1 = bbox(crt)
            pts = [q for q in pts if x0 <= q[0] <= x1 and y0 <= q[1] <= y1] or crt
        if not pts:
            for pad in f.Pads():
                pts.append((mm(pad.GetPosition().x), mm(pad.GetPosition().y)))
        return Ob([hull(pts)], "body of " + ref, ref)


def edge_polys(board):
    ps = pcbnew.SHAPE_POLY_SET()
    try:
        if board.GetBoardPolygonOutlines(ps, False) and ps.OutlineCount():
            return outlines(ps)
    except Exception:
        pass
    pts = []
    for d in board.GetDrawings():
        if d.GetLayer() == pcbnew.Edge_Cuts:
            for q in item_polys(d, pcbnew.Edge_Cuts):
                pts += q
    return [hull(pts)] if pts else []


def pin_one(f):
    """Pad 1 of the footprint, or None. Duplicates: the one furthest from the centre."""
    pads = [p for p in f.Pads() if p.GetNumber() == "1"]
    if not pads:
        return None
    c = f.GetPosition()
    return max(pads, key=lambda p: (p.GetPosition().x - c.x) ** 2 + (p.GetPosition().y - c.y) ** 2)


def is_target(f):
    ref = f.GetReference()
    if ref in NAMED:
        return True
    lib = str(f.GetFPID().GetUniStringLibId())
    pre = "".join(ch for ch in ref if ch.isalpha())
    if pre in ("U", "Q", "D", "J", "BT", "LED"):
        return True
    return pre == "C" and ("CP_" in lib or "Tantalum" in lib or "Polarized" in lib)


# ---------------------------------------------------------------- existing marks

def is_filled(g):
    return g.IsSolidFill()


def our_dot(g):
    return (g.GetShape() == pcbnew.SHAPE_T_CIRCLE and is_filled(g) and
            any(abs(mm(g.GetRadius()) - r) < 0.002 for r in DOT_RADII) and
            abs(mm(g.GetWidth()) - DOT_STROKE) < 0.002)


def filled_marks(f, side):
    return [g for g in f.GraphicalItems()
            if g.GetLayer() == side.silk and g.GetClass() == "PCB_SHAPE" and is_filled(g)]


def line_ends(g):
    s, e = g.GetStart(), g.GetEnd()
    return (mm(s.x), mm(s.y)), (mm(e.x), mm(e.y))


def line_marks(f, side, pad1):
    """Return (kind, [lines]) for the L corner of a header or the closed end of a bracket."""
    lines = [g for g in f.GraphicalItems()
             if g.GetLayer() == side.silk and g.GetClass() == "PCB_SHAPE"
             and g.GetShape() == pcbnew.SHAPE_T_SEGMENT]
    p1 = (mm(pad1.GetPosition().x), mm(pad1.GetPosition().y))
    ends = {}
    for g in lines:
        for q in line_ends(g):
            ends.setdefault((round(q[0], 2), round(q[1], 2)), []).append(g)
    found = []
    corners = []
    for key, gs in ends.items():            # L corner: two short lines, both far ends free
        if len(gs) != 2:
            continue
        a, b = gs
        la = math.dist(*line_ends(a))
        lb = math.dist(*line_ends(b))
        if la > 1.6 or lb > 1.6 or la < 0.5 or lb < 0.5:
            continue
        free = True
        for g in gs:
            for q in line_ends(g):
                k = (round(q[0], 2), round(q[1], 2))
                if k != key and len(ends[k]) != 1:
                    free = False
        if free:
            corners.append((key, gs))
    # A QFP draws the same L at all four corners, which marks nothing. Pads 1 and 64 are
    # mirror images about that corner, so asking which is nearer only reads rounding.
    if len(corners) == 1 and math.dist(corners[0][0], p1) < 2.6:
        found.append(("L corner", corners[0][1]))
    pads = list(f.Pads())
    real = [p for p in pads if p.GetNumber()]
    if len(real) == 2:                      # bracket: a closing bar beyond pad 1 only
        p2 = [p for p in real if p is not pad1 and p.GetNumber() != "1"]
        if p2:
            q2 = (mm(p2[0].GetPosition().x), mm(p2[0].GetPosition().y))
            ax = (q2[0] - p1[0], q2[1] - p1[1])
            n = math.hypot(*ax) or 1.0
            ax = (ax[0] / n, ax[1] / n)
            bars = []
            for g in lines:
                a, b = line_ends(g)
                d = (b[0] - a[0], b[1] - a[1])
                if abs(d[0] * ax[0] + d[1] * ax[1]) > 0.05:
                    continue
                t = ((a[0] + b[0]) / 2 - p1[0]) * ax[0] + ((a[1] + b[1]) / 2 - p1[1]) * ax[1]
                bars.append((t, g))
            if len(bars) == 1 and bars[0][0] < 0:
                found.append(("bracket end", [bars[0][1]]))
    return found


def sample_lines(gs):
    pts = []
    for g in gs:
        a, b = line_ends(g)
        n = max(1, int(math.dist(a, b) / 0.05))
        pts += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n + 1)]
    return pts


def sample_poly(polys):
    pts = []
    for q in polys:
        for i in range(len(q)):
            a, b = q[i - 1], q[i]
            n = max(1, int(math.dist(a, b) / 0.05))
            pts += [(a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n) for j in range(n)]
        x0, y0, x1, y1 = bbox(q)
        pts += [((x0 + x1) / 2, (y0 + y1) / 2)]
    return pts


def judge_points(pts, halfw, f, side, edges):
    """Why these silk points are not usable, worst first. Empty list means clear."""
    ref = f.GetReference()
    probs = {}

    def note(key, gap, text):
        if key not in probs or gap < probs[key][0]:
            probs[key] = (gap, text)

    box = (min(q[0] for q in pts), min(q[1] for q in pts), max(q[0] for q in pts), max(q[1] for q in pts))
    mid = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    reach = math.hypot(box[2] - box[0], box[3] - box[1]) / 2 + 0.5
    for ob in side.pads:
        if not ob.near(mid, reach):
            continue
        gap = min(ob.dist(q) for q in pts) - halfw - ob.grow
        if gap < SILK_TO_PAD:
            note(ob.label, gap, "%s (%.2f mm)" % (ob.label, gap))
    for ob in side.bodies:
        if not ob.near(mid, reach):
            continue
        n = sum(1 for q in pts if ob.dist(q) == 0.0)
        if n:
            who = "own body" if ob.owner == ref else ob.label
            note(ob.label, -1.0, "under %s" % who)
    for ob in side.lines_and_glyphs():
        if ob.owner == ref or not ob.near(mid, reach):
            continue
        gap = min(ob.dist(q) for q in pts) - halfw
        if gap < 0.0:
            note(ob.label, gap, "overlaps %s" % ob.label)
    for poly in edges:
        for q in pts:
            if not inside(q, poly):
                note("edge", -1.0, "off the board")
                break
        else:
            gap = min(seg_dist(q, poly[i], poly[i - 1]) for q in pts for i in range(len(poly))) - halfw
            if gap < 0.1:
                note("edge", gap, "board edge (%.2f mm)" % gap)
    return [v[1] for v in sorted(probs.values(), key=lambda v: v[0])]


def pad_gap(pts, halfw, side):
    box = bbox(pts)
    mid = ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2)
    reach = math.hypot(box[2] - box[0], box[3] - box[1]) / 2 + 1.5
    best = None
    for ob in side.pads:
        if ob.near(mid, reach):
            gap = min(ob.dist(q) for q in pts) - halfw - ob.grow
            if best is None or gap < best[0]:
                best = (gap, ob.label)
    return best


def judge_marks(f, pad1, side, edges):
    """Return ((name of a good mark, nearest pad to it) or None, problems of the failed marks)."""
    marks = []
    for g in filled_marks(f, side):
        if our_dot(g):
            continue
        polys = item_polys(g, side.silk)
        kind = "dot" if g.GetShape() == pcbnew.SHAPE_T_CIRCLE else "triangle"
        marks.append((kind, sample_poly(polys), 0.0, g))
    for kind, gs in line_marks(f, side, pad1):
        marks.append((kind, sample_lines(gs), mm(gs[0].GetWidth()) / 2, gs[0]))
    fails = []
    good = None
    for kind, pts, hw, g in marks:
        # The mark has to belong to pad 1, not just to the part.
        mid = (sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts))
        own = [o for o in side.pads if o.owner == f.GetReference()]
        nearest = min(own, key=lambda o: o.dist(mid))
        if nearest.num != "1" and kind != "bracket end":
            if kind == "triangle" or kind == "dot":
                fails.append((kind, ["nearest pad is %s, not 1" % nearest.num]))
            continue                # a QFP's other corners are outline, not marks
        probs = judge_points(pts, hw, f, side, edges)
        if probs:
            fails.append((kind, probs))
        elif good is None:
            good = (kind, pad_gap(pts, hw, side))
    return good, fails


# ---------------------------------------------------------------- dot placement

class View:
    """The obstacles close enough to pad 1 to matter, so the search stays quick."""

    def __init__(self, side, c, reach):
        self.pads = [o for o in side.pads if o.near(c, reach)]
        self.bodies = [o for o in side.bodies if o.near(c, reach)]
        self.silks = [o for o in side.silks if o.near(c, reach)]
        self.vias = [o for o in side.vias if o.near(c, reach)]


def dot_problems(p, outer, f, pad1_ob, side, edges, skip=None, relax=0.0, to_pad=SILK_TO_PAD):
    """Hard rules for a dot of radius outer at p. Returns a reason string, or None if good."""
    ref = f.GetReference()
    for ob in side.pads:
        need = outer + to_pad + ob.grow - relax
        if ob.near(p, need) and ob.dist(p) < need:
            return ob.label
    need = outer + SILK_TO_BODY - relax
    for ob in side.bodies:
        if ob.near(p, need) and ob.dist(p) < need:
            return ob.label
    for ob in side.silks:
        need = outer + (SILK_TO_TEXT if ob.text else SILK_TO_SILK) - relax
        if ob is not skip and ob.near(p, need) and ob.dist(p) < need:
            return ob.label
    for poly in edges:
        if not inside(p, poly) or rim_dist(p, poly) < outer + SILK_TO_EDGE - relax:
            return "board edge"
    d1 = pad1_ob.dist(p)
    for ob in side.pads:
        if ob.owner == ref and ob is not pad1_ob and ob.num != "1" and ob.num:
            if ob.dist(p) < d1 + PIN1_MARGIN - relax:
                return "closer to pad %s than pad 1" % ob.num
    if d1 - outer > REACH + relax:
        return "too far from pad 1"
    return None


def find_spot(outer, f, pad1, pad1_ob, side, edges):
    """Best free spot around pad 1, in the footprint's own axes. (None, tally) if none."""
    ref = f.GetReference()
    c = (mm(pad1.GetPosition().x), mm(pad1.GetPosition().y))
    ang = math.radians(f.GetOrientationDegrees())
    cs, sn = math.cos(ang), math.sin(ang)
    x0, y0, x1, y1 = pad1_ob.box
    span = max(x1 - x0, y1 - y0) / 2 + REACH + outer + 0.05
    view = View(side, c, span + outer + 0.3)

    def at(u, v):
        # KiCad's rotation is clockwise on screen with y down.
        return (c[0] + u * cs + v * sn, c[1] - u * sn + v * cs)

    n = int(span / GRID) + 1
    tally = {}
    fine = set()
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            why = dot_problems(at(i * GRID, j * GRID), outer, f, pad1_ob, view, edges,
                               relax=0.04, to_pad=PLACE_TO_PAD)
            if why:
                tally[why] = tally.get(why, 0) + 1
                continue
            for a in range(-3, 4):
                for b in range(-3, 4):
                    fine.add((i * 5 + a, j * 5 + b))
    best = None
    for fi, fj in fine:
        u, v = fi * 0.01, fj * 0.01
        p = at(u, v)
        if dot_problems(p, outer, f, pad1_ob, view, edges, to_pad=PLACE_TO_PAD):
            continue
        d1 = pad1_ob.dist(p)
        score = d1 + 0.4 * min(abs(u), abs(v))
        for ob in view.pads:
            if ob.owner != ref and ob.near(p, d1) and ob.dist(p) < d1 - 0.01:
                score += 0.3
                break
        for ob in view.vias:
            if ob.near(p, outer) and ob.dist(p) < outer:
                score += 0.2
                break
        key = (round(score, 3), abs(fi) + abs(fj), fi, fj)
        if best is None or key < best[0]:
            best = (key, p)
    return (best[1] if best else None), tally


def bearing(a, b):
    """Which way b lies from a on screen, for the report."""
    names = ("right", "down-right", "down", "down-left", "left", "up-left", "up", "up-right")
    return names[int(round(math.atan2(b[1] - a[1], b[0] - a[0]) / (math.pi / 4))) % 8]


def add_dot(f, p, radius, side):
    g = pcbnew.PCB_SHAPE(f, pcbnew.SHAPE_T_CIRCLE)
    g.SetLayer(side.silk)
    g.SetCenter(pcbnew.VECTOR2I(iu(p[0]), iu(p[1])))
    g.SetRadius(iu(radius))
    g.SetWidth(iu(DOT_STROKE))
    g.SetFilled(True)
    f.Add(g)
    return g


def drop_triangle(f, side, row):
    """Take the footprint's filled triangle off a TRIANGLE_OFF part. Call with a good dot on it."""
    ref = f.GetReference()
    gone = 0
    if ref not in TRIANGLE_OFF:
        return gone
    for g in filled_marks(f, side):
        if g.GetShape() != pcbnew.SHAPE_T_POLY:
            continue
        polys = [p for p in item_polys(g, side.silk) if len(p) > 1]
        side.silks = [o for o in side.silks if not (o.owner == ref and o.polys == polys)]
        f.Remove(g)
        KEPT.append(g)
        gone += 1
    if gone:
        row["triangle"] = "removed"
    return gone


def fingerprint(board):
    """Placement and copper, which is everything this script has to leave alone."""
    rows = []
    for f in board.GetFootprints():
        p = f.GetPosition()
        rows.append(("fp", f.GetReference(), p.x, p.y, round(f.GetOrientationDegrees(), 3),
                     f.GetLayer(), f.GetValue()))
        for q in f.Pads():
            c = q.GetPosition()
            rows.append(("pad", f.GetReference(), q.GetNumber(), c.x, c.y, q.GetNetname()))
    for t in board.GetTracks():
        s, e = t.GetStart(), t.GetEnd()
        w = t.GetWidth(pcbnew.F_Cu) if t.GetClass() == "PCB_VIA" else t.GetWidth()
        rows.append(("trk", t.GetClass(), s.x, s.y, e.x, e.y, t.GetLayer(), t.GetNetname(), w))
    for z in board.Zones():
        rows.append(("zone", z.GetNetname(), z.GetLayer(), z.Outline().TotalVertices()))
    return sorted(rows, key=repr)


# ---------------------------------------------------------------- main pass

def process(board, ignore_ref_text):
    sides = {}
    edges = edge_polys(board)
    rows = []
    changed = 0
    parts = sorted((f for f in board.GetFootprints() if is_target(f)),
                   key=lambda f: (f.GetReference()[0], int("".join(c for c in f.GetReference() if c.isdigit()) or 0)))
    for name in NAMED:
        if board.FindFootprintByReference(name) is None:
            rows.append({"ref": name, "state": "missing", "note": "not on this board"})
    for f in parts:
        ref = f.GetReference()
        back = f.IsFlipped()
        if back not in sides:
            sides[back] = Side(board, back, ignore_ref_text)
        side = sides[back]
        pad1 = pin_one(f)
        if pad1 is None:
            rows.append({"ref": ref, "state": "skipped", "note": "no pad 1, keyed part"})
            continue
        own = [o for o in side.pads if o.owner == ref and o.num == "1"]
        if not own:
            rows.append({"ref": ref, "state": "skipped", "note": "pad 1 is not on this side"})
            continue
        pc = (mm(pad1.GetPosition().x), mm(pad1.GetPosition().y))
        pad1_ob = min(own, key=lambda o: o.dist(pc))
        rot = round(f.GetOrientationDegrees(), 1)
        row = {"ref": ref, "rot": rot, "pad1": loc(pc)}

        mine = [g for g in filled_marks(f, side) if our_dot(g)]
        good_mine = []
        for g in mine:
            q = (mm(g.GetCenter().x), mm(g.GetCenter().y))
            # This dot is in the silk obstacles as "silk of REF"; judge it against the rest.
            skip = None
            for ob in side.silks:
                if ob.owner == ref and ob.near(q, 0.0) and ob.dist(q) == 0.0:
                    skip = ob
                    break
            outer = mm(g.GetRadius()) + DOT_STROKE / 2
            why = dot_problems(q, outer, f, pad1_ob, side, edges, skip)
            if why is None and not good_mine:
                good_mine.append(g)
            else:
                f.Remove(g)
                KEPT.append(g)
                if skip is not None:
                    side.silks.remove(skip)
                changed += 1
                row["replaced"] = why or "duplicate dot"
        if good_mine:
            g = good_mine[0]
            q = (mm(g.GetCenter().x), mm(g.GetCenter().y))
            outer = mm(g.GetRadius()) + DOT_STROKE / 2
            row.update(state="dot present", dot=loc(q), size=round(2 * outer, 2),
                       side=bearing(pc, q),
                       gap=round(pad1_ob.dist(q) - outer, 3))
            changed += drop_triangle(f, side, row)
            rows.append(row)
            continue

        good, fails = judge_marks(f, pad1, side, edges)
        if good:
            row.update(state="fine", mark=good[0], gap=round(good[1][0], 2), nearest=good[1][1],
                       note="; ".join("%s: %s" % (k, ", ".join(v[:2])) for k, v in fails))
            rows.append(row)
            continue

        why = "; ".join("%s: %s" % (k, ", ".join(v[:3])) for k, v in fails) or "no mark at all"
        if ref not in DOTTED:
            row.update(state="mark weak", note=why)
            rows.append(row)
            continue
        for radius in DOT_RADII:
            outer = radius + DOT_STROKE / 2
            p, tally = find_spot(outer, f, pad1, pad1_ob, side, edges)
            if p is not None:
                break
        if p is None:
            top = sorted(tally.items(), key=lambda kv: -kv[1])[:4]
            row.update(state="no room", note=why, blocked=[k for k, _ in top])
        else:
            g = add_dot(f, p, radius, side)
            side.silks.append(Ob(item_polys(g, side.silk), "silk of " + ref, ref))
            changed += 1
            row.update(state="dot added", dot=loc(p), size=round(2 * outer, 2), note=why,
                       side=bearing(pc, p),
                       gap=round(pad1_ob.dist(p) - outer, 3))
            changed += drop_triangle(f, side, row)
        rows.append(row)
    return rows, changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("board")
    ap.add_argument("--out", help="write here instead of over BOARD")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-backup", action="store_true")
    ap.add_argument("--ignore-ref-text", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args()

    path = os.path.abspath(a.board)
    target = os.path.abspath(a.out) if a.out else path
    live = os.environ.get("KICAD_LIVE_EDIT") == "1"
    for p in (path, target):
        if (p.startswith(LIVE_DIR) or os.path.realpath(p).startswith(LIVE_DIR)) and not live:
            print("refusing the live project folder: copy the board out first", file=sys.stderr)
            return 2
    if not os.path.isfile(path):
        print("no such board: " + path, file=sys.stderr)
        return 2
    lock = os.path.join(os.path.dirname(target), "~%s.lck" % os.path.basename(target))
    if os.path.exists(lock) and not live:
        print("refusing a board that is open in KiCad: " + lock, file=sys.stderr)
        return 2

    # Load through a fresh folder, so nothing beside the board is opened or locked.
    work = tempfile.mkdtemp(prefix="dots.")
    stem = os.path.splitext(os.path.basename(path))[0]
    for ext in (".kicad_pcb", ".kicad_pro", ".kicad_dru"):
        src = os.path.join(os.path.dirname(path), stem + ext)
        if os.path.isfile(src):
            shutil.copyfile(src, os.path.join(work, os.path.basename(src)))
    board = pcbnew.LoadBoard(os.path.join(work, stem + ".kicad_pcb"))
    if board is None:
        print("could not load " + path, file=sys.stderr)
        return 2

    before = fingerprint(board)
    rows, changed = process(board, a.ignore_ref_text)
    for r in rows:
        print(json.dumps(r))
    if a.json:
        with open(a.json, "w") as fh:
            json.dump(rows, fh, indent=1)

    wrote = False
    if a.dry_run:
        pass
    elif changed:
        out = os.path.join(work, "out.kicad_pcb")
        if not pcbnew.SaveBoard(out, board, True):
            print("save failed", file=sys.stderr)
            return 2
        if fingerprint(pcbnew.LoadBoard(out)) != before:
            print("placement or copper changed, board file not written", file=sys.stderr)
            return 2
        if target == path and not a.no_backup:
            stem = path[:-len(".kicad_pcb")]
            shutil.copyfile(path, "%s.before-dots-%s.kicad_pcb" % (stem, time.strftime("%Y%m%d-%H%M%S")))
        tmp = target + ".dots-new"
        shutil.copyfile(out, tmp)
        os.replace(tmp, target)
        wrote = True
    elif target != path:
        tmp = target + ".dots-new"
        shutil.copyfile(path, tmp)
        os.replace(tmp, target)
        wrote = True
    print("changes %d, written %s" % (changed, wrote))
    return 1 if any(r.get("state") == "no room" for r in rows) else 0


if __name__ == "__main__":
    code = 2
    try:
        code = main()
    except Exception as err:       # a traceback would exit 1, which means no room
        print("failed, board file not written: %r" % (err,), file=sys.stderr)
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)                 # KiCad 10: never let collection order reach SWIG's type table
