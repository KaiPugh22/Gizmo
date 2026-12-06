#!/usr/bin/env python3
"""Front silkscreen pass for BC-EYE. KiCad's Python.

    step_front_silk.py BOARD.kicad_pcb [--out OTHER.kicad_pcb] [--dry-run] [--no-backup]

Touches F.Silkscreen items, the reference fields of top-side footprints, and silk outline
segments that cross a pad. Nothing else: no copper, no positions, no B.Silkscreen. Every spot
is worked out from where the parts are now, so it runs after any move. An item that is already
clean and beside its part stays put, and text an owner has made bigger stays bigger, so
hand-placed labels survive and a second run changes nothing and writes nothing.

Rules it enforces:
  * Every visible silk text is at least 1.0 mm tall with a 0.15 mm stroke, JLC's minimum.
  * A connector's name is never hidden. Any J part, on any run. If no clean spot exists within
    12 mm its name stays visible where it is and the run exits 1.
  * The notes that say what a connector is (E-INK, SWD, DATA: J6 OUT, 5 V ONLY) are recreated
    if missing, with a warning, because a board without them is wrong. So a note the owner
    deleted on purpose comes back on the next run.
  * SWD means J18. It always sits nearer J18 than J24; the back silk's J24 pin 3 is SRD.
  * J1's name and the DATA note are set as one group, J1 first, so "J6" never lands directly
    above "J1" and reads as a second name for the USB connector.
  * Designators in places they cannot be read are hidden; the F.Fab reference stays. Reference
    fields of parts not named below are hidden on every run, so a reference the owner turned
    on by hand goes off again. Add it to PARTS instead.
  * Outline segments that cross a pad are removed. Pin 1 and polarity marks are filled shapes
    and are never touched. This is the only footprint graphic the script changes.
  * A two-line note is saved as one text per line, because the plotter ignores line_spacing and
    the Gerber would not match the screen. See TWO_LINE. The lines join up again at the start of
    a run, so the notes are still placed as one.

It refuses, writing nothing, any path under the owner's PCB folder unless KICAD_LIVE_EDIT=1, and
a board open in KiCad (lock file) unless KICAD_LIVE_EDIT=1. Overwriting a board keeps a copy
beside it as <name>.before-silk-<time>.kicad_pcb, unless --no-backup. The board loads from a
fresh folder in the system temp area, the save is reloaded and compared with the original, and
only then does it replace the file. Temp folders stay behind since nothing here deletes files.

Exit code: 0 fine, 1 written or not but something below needs a person (see PROBLEMS),
2 refused or failed with the board file untouched.
"""
import argparse, math, os, shutil, sys, tempfile, time
import pcbnew

LIVE_DIR = '/Users/kai/Documents/SideProjects/Gizmo/PCB/'   # compared as text, never opened
OX, OY = 170.0, 20.0           # local origin, for the report only

TEXT_H, TEXT_T = 1.0, 0.15     # JLC's minimum, and the size of every kept label
PAD_GAPS = (0.15, 0.10)        # silk to pad: JLC's 0.15 first, 0.10 where nothing else fits
PAD_FLOOR = 0.095              # what a text already in place must keep
SILK_GAP = 0.10                # silk to silk
SILK_FLOOR = 0.095
EDGE_GAP = 0.25                # silk to board edge
WORD_GAP = 0.8                 # between two labels on one line, so they read as two words
STEP = 0.05                    # search grid
LINE_SPACING = 0.8             # two-line labels: 1.29 mm pitch, 0.14 mm of air between lines
LINE_PITCH = 1.29              # the same, in mm, for the lines once they are split
CONNECTOR_REACH = (1.5, 3.0, 6.0, 12.0)
PART_REACH = 2.0
COLUMN = 0.2                   # a SIG or GND label covers its pin's centre line by this much
APART = 0.6                    # SIG to GND, so they do not read as one word

# Parts worth a designator when a clean spot exists beside them.
PARTS = ('U11', 'U21', 'U23', 'U4', 'U5', 'U6', 'U16', 'U24', 'U25', 'U26', 'Q1', 'Q2', 'D22',
         'U10', 'U22', 'F1')
# These may carry the name on their own land when nothing beside them is free: U22 and F1 are
# hand fitted so the land is open, and U10's outline is 10 mm across with nothing inside it.
ON_BODY = ('U10', 'U22', 'F1')
DIVIDER_UUID = '9b1ed1ac-b520-4151-8c2c-06133ecd8388'

mm = pcbnew.ToMM
iu = pcbnew.FromMM
keep_alive = []                # removed items and pcbnew wrappers stay referenced until exit
log = {'moved': [], 'hidden': [], 'shown': [], 'removed': [], 'added': [], 'resized': [],
       'stayed': [], 'warn': [], 'problem': []}
changes = [0]
always = lambda q: True


def hold(x):
    keep_alive.append(x)
    return x


def rect_of(box, grow=0.0):
    return (mm(box.GetLeft()) - grow, mm(box.GetTop()) - grow,
            mm(box.GetRight()) + grow, mm(box.GetBottom()) + grow)


def hits(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def gap(a, b):
    dx = max(a[0] - b[2], b[0] - a[2], 0.0)
    dy = max(a[1] - b[3], b[1] - a[3], 0.0)
    return math.hypot(dx, dy)


def grown(q, by):
    return (q[0] - by, q[1] - by, q[2] + by, q[3] + by)


def merge(rects):
    return (min(r[0] for r in rects), min(r[1] for r in rects),
            max(r[2] for r in rects), max(r[3] for r in rects))


def local(q):
    return '(%.2f, %.2f)-(%.2f, %.2f)' % (q[0] - OX, q[1] - OY, q[2] - OX, q[3] - OY)


def glyphs(t):
    """Real stroke extents. GetBoundingBox() is about 0.4 mm taller than the ink."""
    ps = pcbnew.SHAPE_POLY_SET()
    t.TransformTextToPolySet(ps, 0, 5000, pcbnew.ERROR_INSIDE)
    return rect_of(ps.BBox())


def pad_is_round(p):
    try:
        return p.GetShape(pcbnew.F_Cu) == pcbnew.PAD_SHAPE_CIRCLE
    except TypeError:
        return p.GetShape() == pcbnew.PAD_SHAPE_CIRCLE


def fingerprint(board):
    """Everything this script must not change, as a set of rows."""
    rows = set()
    for f in map(hold, board.GetFootprints()):
        p = f.GetPosition()
        rows.add(('fp', f.GetReference(), str(f.m_Uuid.AsString()), p.x, p.y,
                  round(f.GetOrientationDegrees(), 3), f.GetLayer(), f.GetValue()))
        for q in map(hold, f.Pads()):
            c = q.GetPosition()
            rows.add(('pad', f.GetReference(), q.GetNumber(), c.x, c.y, q.GetNetname()))
        for g in map(hold, f.GraphicalItems()):
            b = g.GetBoundingBox()
            rows.add(('gfx', str(g.m_Uuid.AsString()), f.GetReference(), g.GetLayer(), g.GetClass(),
                      b.GetLeft(), b.GetTop(), b.GetRight(), b.GetBottom()))
    for t in map(hold, board.GetTracks()):
        s = t.GetStart(); e = t.GetEnd()
        w = t.GetWidth(pcbnew.F_Cu) if t.GetClass() == 'PCB_VIA' else t.GetWidth()
        rows.add(('trk', t.GetClass(), s.x, s.y, e.x, e.y, t.GetLayer(), t.GetNetname(), w))
    for z in map(hold, board.Zones()):
        rows.add(('zone', z.GetNetname(), z.GetLayer(), z.Outline().TotalVertices(),
                  z.GetAssignedPriority()))
    for d in map(hold, board.GetDrawings()):
        if d.GetLayer() == pcbnew.F_SilkS:
            continue
        b = d.GetBoundingBox()
        rows.add(('draw', d.GetClass(), d.GetLayer(), b.GetLeft(), b.GetTop(),
                  b.GetRight(), b.GetBottom()))
    for f in map(hold, board.GetFootprints()):   # the back: fields of bottom parts stay as they were
        if f.GetLayer() != pcbnew.F_Cu:
            r = hold(f.Reference())
            rows.add(('backref', f.GetReference(), r.IsVisible(), r.GetPosition().x,
                      r.GetPosition().y))
    return rows


class View:
    """The obstacles near one search, so it stays quick."""
    def __init__(self, s, w):
        w = grown(w, 0.3)
        self.rpads = [o for o in s.rpads if hits(o, w)]
        self.cpads = [o for o in s.cpads if hits((o[0] - o[2], o[1] - o[2], o[0] + o[2], o[1] + o[2]), w)]
        self.marks = [o for o in s.marks + s.settled if hits(o, w)]
        self.bodies = [o for o in s.fixed_bodies if hits(o, w)]
        self.lands = {k: o for k, o in s.lands.items() if hits(o, w)}


class Silk:
    def __init__(self, board):
        self.b = board
        self.F = {f.GetReference(): f for f in map(hold, board.GetFootprints())}
        self.rpads, self.cpads = [], []   # pads and vias: rectangles, and round pads as circles
        self.marks = []            # footprint silk and foreign board silk
        self.settled = []          # text and marks this run has placed
        self.fixed_bodies = []
        self.bodies = {}
        self.outline = pcbnew.SHAPE_POLY_SET()
        if not board.GetBoardPolygonOutlines(self.outline, False) or not self.outline.OutlineCount():
            raise SystemExit('no closed board outline, nothing changed')
        self.inner = self.outline.CloneDropTriangulation()
        self.inner.Deflate(iu(EDGE_GAP), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, 5000)
        self.loose = self.outline.CloneDropTriangulation()
        self.loose.Deflate(iu(EDGE_GAP - 0.01), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, 5000)
        self.connectors = sorted(r for r, f in self.F.items()
                                 if r[0] == 'J' and r[1:].isdigit() and f.GetLayer() == pcbnew.F_Cu)
        for r, f in self.F.items():
            top = f.GetLayer() == pcbnew.F_Cu
            for p in map(hold, f.Pads()):
                through = p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
                if through or top:
                    if pad_is_round(p):
                        c = p.GetPosition()
                        self.cpads.append((mm(c.x), mm(c.y), mm(p.GetBoundingBox().GetWidth()) / 2))
                    else:
                        self.rpads.append(rect_of(p.GetBoundingBox()))
            if not top:
                continue
            gfx = list(map(hold, f.GraphicalItems()))
            for g in gfx:
                if g.GetLayer() == pcbnew.F_SilkS:
                    self.marks.append(rect_of(g.GetBoundingBox()))
            # A mounting hole is its round pad. A square body round it would hide real room.
            if r[0] == 'H' and r[1:].isdigit():
                continue
            fab = [rect_of(g.GetBoundingBox()) for g in gfx
                   if g.GetLayer() == pcbnew.F_Fab and g.GetClass() == 'PCB_SHAPE']
            yard = [rect_of(g.GetBoundingBox()) for g in gfx if g.GetLayer() == pcbnew.F_CrtYd]
            # U11's fab layer also draws its antenna keep-out: the courtyard trims that.
            if fab and yard:
                a, c = merge(fab), merge(yard)
                self.bodies[r] = (max(a[0], c[0]), max(a[1], c[1]), min(a[2], c[2]), min(a[3], c[3]))
            elif fab or yard:
                self.bodies[r] = merge(fab or yard)
        self.pad_rects = list(self.rpads)     # pads alone: an outline may cross a via, not a pad
        self.lands = {}
        for r, q in self.bodies.items():
            if r in ON_BODY:
                self.lands[r] = q
            else:
                self.fixed_bodies.append(q)
        for t in map(hold, board.GetTracks()):
            if t.GetClass() == 'PCB_VIA':     # tented or not, ink on a via prints badly
                self.rpads.append(rect_of(t.GetBoundingBox()))

    def on_board(self, q, poly=None):
        poly = poly or self.inner
        for x, y in ((q[0], q[1]), (q[2], q[1]), (q[2], q[3]), (q[0], q[3])):
            if not poly.Contains(pcbnew.VECTOR2I(iu(x), iu(y))):
                return False
        return True

    def clean(self, q, own=None, pad_gap=PAD_GAPS[0], silk_gap=SILK_GAP, v=None, poly=None):
        v = v or View(self, q)
        x0, y0, x1, y1 = q
        for o in v.bodies:
            if x0 < o[2] and o[0] < x1 and y0 < o[3] and o[1] < y1:
                return False
        for k, o in v.lands.items():
            if k != own and hits(q, o):
                return False
        for o in v.rpads:           # the box test first: this loop is the whole run time
            if x0 - pad_gap < o[2] and o[0] - pad_gap < x1 and y0 - pad_gap < o[3] and \
                    o[1] - pad_gap < y1 and gap(q, o) < pad_gap:
                return False
        for o in v.marks:
            if x0 - silk_gap < o[2] and o[0] - silk_gap < x1 and y0 - silk_gap < o[3] and \
                    o[1] - silk_gap < y1 and gap(q, o) < silk_gap:
                return False
        for cx, cy, r in v.cpads:
            if x0 - r - pad_gap < cx < x1 + r + pad_gap and y0 - r - pad_gap < cy < y1 + r + pad_gap:
                dx = max(x0 - cx, cx - x1, 0.0)
                dy = max(y0 - cy, cy - y1, 0.0)
                if math.hypot(dx, dy) - r < pad_gap:
                    return False
        return self.on_board(q, poly)

    def stays(self, q, own=None):
        """A text already in place: looser than a search, so rounding never moves it."""
        return self.clean(q, own, PAD_FLOOR, SILK_FLOOR, poly=self.loose)

    def candidates(self, box, targets, reach, penalty=0.0):
        """Spots for a box given at the origin, nearest a target rectangle first. A spot in
        the middle of a side beats one at the corner: a name belongs to the whole part."""
        x0 = min(t[0] for t in targets) - reach - box[2]
        x1 = max(t[2] for t in targets) + reach - box[0]
        y0 = min(t[1] for t in targets) - reach - box[3]
        y1 = max(t[3] for t in targets) + reach - box[1]
        mid = ((targets[0][0] + targets[0][2]) / 2, (targets[0][1] + targets[0][3]) / 2)
        out = []
        for i in range(int(x0 / STEP), int(x1 / STEP) + 2):
            x = i * STEP
            for j in range(int(y0 / STEP), int(y1 / STEP) + 2):
                y = j * STEP
                q = (box[0] + x, box[1] + y, box[2] + x, box[3] + y)
                d = min(gap(q, t) for t in targets)
                if d <= reach:
                    c = math.hypot((q[0] + q[2]) / 2 - mid[0], (q[1] + q[3]) / 2 - mid[1])
                    out.append((d + penalty + 0.05 * c, x, y))
        return out

    def search(self, t, targets, angles, reach, keep=always, own=None):
        """Nearest clean spot to any target. Returns (x, y, angle) or None."""
        for ang in angles:
            t.SetTextAngleDegrees(ang)
            t.SetPosition(pcbnew.VECTOR2I(0, 0))
        g = glyphs(t)
        v = View(self, grown(merge(targets), reach + max(g[2] - g[0], g[3] - g[1]) + 0.5))
        for pad_gap in PAD_GAPS:
            found = []
            for ang in angles:
                t.SetTextAngleDegrees(ang)
                t.SetPosition(pcbnew.VECTOR2I(0, 0))
                g = glyphs(t)
                found += [(c[0], c[1], c[2], ang, g)
                          for c in self.candidates(g, targets, reach, 0.3 if ang else 0.0)]
            found.sort(key=lambda c: c[:3])
            for _, x, y, ang, g in found:
                q = (g[0] + x, g[1] + y, g[2] + x, g[3] + y)
                if keep(q) and self.clean(q, own, pad_gap, v=v):
                    return x, y, ang
        return None

    def style(self, t, h=TEXT_H, thick=TEXT_T, exact=False):
        """Bring a text up to the minimum. A bigger text stays bigger unless exact."""
        now = mm(t.GetTextHeight()), mm(t.GetTextThickness()), mm(t.GetTextWidth())
        want_h = h if exact else max(h, now[0])
        want_t = max(thick, now[1])
        if max(abs(now[0] - want_h), abs(now[2] - want_h), abs(now[1] - want_t)) > 1e-4:
            t.SetTextSize(pcbnew.VECTOR2I(iu(want_h), iu(want_h)))
            t.SetTextThickness(iu(want_t))
            changes[0] += 1
            log['resized'].append('%r %.2f/%.2f to %.2f/%.2f' % (t.GetText(), now[0], now[1], want_h, want_t))
        if '\n' in t.GetText() and abs(t.GetLineSpacing() - LINE_SPACING) > 1e-4:
            t.SetLineSpacing(LINE_SPACING)
            changes[0] += 1

    def place(self, t, name, targets, angles, reach, near=None, h=TEXT_H, keep=always, own=None,
              exact=False):
        """Leave t alone if it is already clean and close to `near`, else move it."""
        near = near or merge(targets)
        was = (t.GetPosition().x, t.GetPosition().y, t.GetTextAngleDegrees(),
               t.GetHorizJustify(), t.GetVertJustify())
        self.style(t, h, exact=exact)
        q = glyphs(t)
        if self.stays(q, own) and gap(q, near) <= reach + 1.0 and keep(q):
            self.settled.append(q)
            log['stayed'].append(name)
            return True
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        spot = self.search(t, targets, angles, reach, keep, own)
        if spot is None:
            t.SetPosition(pcbnew.VECTOR2I(was[0], was[1]))
            t.SetTextAngleDegrees(was[2])
            t.SetHorizJustify(was[3])
            t.SetVertJustify(was[4])
            return False
        t.SetTextAngleDegrees(spot[2])
        t.SetPosition(pcbnew.VECTOR2I(iu(spot[0]), iu(spot[1])))
        self.settled.append(glyphs(t))
        changes[0] += 1
        log['moved'].append('%s to %s %d deg' % (name, local(self.settled[-1]), spot[2]))
        return True

    def holds(self, items, target, reach):
        """True, with nothing moved, if every item of a group is already fine where it is."""
        start = len(self.settled)
        for t, name in items:
            self.style(t)
            q = glyphs(t)
            if not self.stays(q) or gap(q, target) > reach + 1.0:
                del self.settled[start:]
                return False
            self.settled.append(q)
        log['stayed'] += [name for _, name in items]
        return True

    def block(self, rows, target, reach, keep=always, word_gap=WORD_GAP):
        """Set a group of texts as one: rows run down, the items of a row run across, all
        left aligned. So one name cannot take the room the next one needs. Each text is tested
        where it would land, not the group's rectangle, which a board corner would clip."""
        measured, width, height = [], 0.0, 0.0
        was = [(t, t.GetPosition().x, t.GetPosition().y, t.GetTextAngleDegrees(),
                t.GetHorizJustify(), t.GetVertJustify()) for row in rows for t, _ in row]
        for row in rows:
            cells, x, tall = [], 0.0, 0.0
            for t, name in row:
                self.style(t)
                t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
                t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
                t.SetTextAngleDegrees(0)
                t.SetPosition(pcbnew.VECTOR2I(0, 0))
                g = glyphs(t)
                cells.append((t, name, g, x))
                x += g[2] - g[0] + word_gap
                tall = max(tall, g[3] - g[1])
            measured.append((cells, tall, height))
            width = max(width, x - word_gap)
            height += tall + SILK_GAP + 0.02
        height -= SILK_GAP + 0.02
        box = (0.0, 0.0, width, height)
        v = View(self, grown(target, reach + max(width, height) + 0.5))
        for pad_gap in PAD_GAPS:
            for _, x, y in sorted(self.candidates(box, [target], reach)):
                if not keep((x, y, x + width, y + height)):
                    continue
                spots = []
                for cells, tall, top in measured:
                    for t, name, g, dx in cells:
                        ax, ay = x + dx - g[0], y + top + tall / 2 - (g[1] + g[3]) / 2
                        spots.append((t, name, ax, ay, (g[0] + ax, g[1] + ay, g[2] + ax, g[3] + ay)))
                if not all(self.clean(c[4], None, pad_gap, v=v) for c in spots):
                    continue
                for t, name, ax, ay, _ in spots:
                    t.SetPosition(pcbnew.VECTOR2I(iu(ax), iu(ay)))
                    self.settled.append(glyphs(t))
                    changes[0] += 1
                    log['moved'].append('%s to %s' % (name, local(self.settled[-1])))
                return True
        for t, x, y, ang, hj, vj in was:   # measuring moved them: put them back
            t.SetPosition(pcbnew.VECTOR2I(x, y))
            t.SetTextAngleDegrees(ang)
            t.SetHorizJustify(hj)
            t.SetVertJustify(vj)
        return False


def pad(f, n):
    for p in map(hold, f.Pads()):
        if p.GetNumber() == n:
            c = p.GetPosition()
            return mm(c.x), mm(c.y)
    return None


def texts(board):
    return [d for d in map(hold, board.GetDrawings())
            if d.GetClass() == 'PCB_TEXT' and d.GetLayer() == pcbnew.F_SilkS]


def find(board, wanted):
    key = ' '.join(wanted.split())
    for t in texts(board):
        if ' '.join(t.GetText().split()) == key:
            return t
    return None


# KiCad draws a two-line text one way on screen and another in the Gerber. The canvas, DRC and
# TransformTextToPolySet, so this script too, honour line_spacing: 1.29 mm pitch. The plotter does
# not: it steps by the font's own 1.62 mm whatever the file says, so the label grows 0.33 mm. Seen
# on the Gerber on 2026-11-02: the two notes in J1's pocket measured 0.12 mm apart here and were
# printed 0.15 mm into each other. One text per line plots exactly where it is drawn.
TWO_LINE = ('5 V\nONLY', 'DATA:\nJ6 OUT')


def join_lines(board):
    """Put back together what split_lines took apart, for this run only: it writes the same lines
    again at the end, so it is not a change. Returns the notes it joined."""
    joined = set()
    for both in TWO_LINE:
        lines = both.split('\n')
        parts = sorted((t for t in texts(board) if t.GetText() in lines), key=lambda t: lines.index(t.GetText()))
        if not parts:
            continue
        first = parts[0]
        if len(parts) > 1:
            a, b = first.GetPosition(), parts[1].GetPosition()
            first.SetPosition(pcbnew.VECTOR2I((a.x + b.x) // 2, (a.y + b.y) // 2))
        for extra in parts[1:]:
            keep_alive.append(extra)
            board.Remove(extra)
        first.SetText(both)
        first.SetLineSpacing(LINE_SPACING)
        joined.add(both)
    return joined


def split_lines(board, joined):
    """One text per line, on the same centre as the note. Only a note that arrived in one piece
    counts as a change, so a clean board still writes nothing."""
    for t in texts(board):
        if t.GetText() not in TWO_LINE:
            continue
        if t.GetText() not in joined:
            changes[0] += 1
        angle = t.GetTextAngleDegrees()
        across = math.sin(math.radians(angle)), math.cos(math.radians(angle))    # line 1 to line 2
        centre = t.GetPosition()       # placed texts are centred, so join_lines gets this back
        top, bottom = t.GetText().split('\n')
        low = new_text(board, bottom)
        low.SetTextSize(t.GetTextSize())
        low.SetTextThickness(t.GetTextThickness())
        low.SetTextAngleDegrees(angle)
        board.Add(low)
        t.SetText(top)
        t.SetLineSpacing(1.0)
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        for part, sign in ((t, -0.5), (low, 0.5)):
            part.SetPosition(pcbnew.VECTOR2I(centre.x + iu(sign * LINE_PITCH * across[0]),
                                             centre.y + iu(sign * LINE_PITCH * across[1])))


def new_text(board, string):
    t = hold(pcbnew.PCB_TEXT(board))
    t.SetText(string)
    t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(iu(TEXT_H), iu(TEXT_H)))
    t.SetTextThickness(iu(TEXT_T))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    return t


def note(s, names, string, required=True):
    """The text with any of these names, made if it is missing. Missing means someone deleted
    it or it never existed, and a kept note must not go quietly, so that warns."""
    for name in names:
        t = find(s.b, name)
        if t is not None:
            return t
    if not required:
        return None
    t = new_text(s.b, string)
    s.b.Add(t)
    changes[0] += 1
    log['added'].append(string.replace('\n', ' '))
    log['warn'].append('%r was missing, recreated' % string.replace('\n', ' '))
    return t


def remove(board, t, why):
    keep_alive.append(t)
    board.Remove(t)
    changes[0] += 1
    log['removed'].append('%r: %s' % (t.GetText(), why))


def retext(t, string):
    if t.GetText() != string:
        t.SetText(string)
        changes[0] += 1


def show(s, r, field):
    if not field.IsVisible():
        field.SetVisible(True)
        changes[0] += 1
        log['shown'].append(r)


def divider(s):
    """Wing and eye groups on J22: netlist says to check this line before power. A fitted
    header's plastic covers the space between its rows, so the mark sits outside the outline,
    on the odd-pin side."""
    f = s.F.get('J22')
    if f is None:
        log['warn'].append('J22 missing, divider left alone')
        return
    p5, p6, p7 = pad(f, '5'), pad(f, '6'), pad(f, '7')
    if not (p5 and p6 and p7):
        log['warn'].append('J22 pads 5 to 7 missing, divider left alone')
        return
    L = math.hypot(p6[0] - p5[0], p6[1] - p5[1])
    u = ((p6[0] - p5[0]) / L, (p6[1] - p5[1]) / L)
    m = ((p5[0] + p7[0]) / 2, (p5[1] + p7[1]) / 2)
    # Start just clear of the footprint's own outline, on the side away from the board edge.
    ink = [rect_of(g.GetBoundingBox()) for g in map(hold, f.GraphicalItems())
           if g.GetLayer() == pcbnew.F_SilkS]
    out = max(-((c[0] - m[0]) * u[0] + (c[1] - m[1]) * u[1])
              for q in ink for c in ((q[0], q[1]), (q[2], q[3]), (q[0], q[3]), (q[2], q[1])))
    start = out + 0.075 + SILK_GAP
    best = None
    for length in (0.8, 0.7, 0.6, 0.5, 0.4):
        a = (m[0] - u[0] * start, m[1] - u[1] * start)
        e = (a[0] - u[0] * length, a[1] - u[1] * length)
        q = (min(a[0], e[0]) - .075, min(a[1], e[1]) - .075,
             max(a[0], e[0]) + .075, max(a[1], e[1]) + .075)
        if s.clean(q, None, PAD_GAPS[1]):
            best = (a, e, q)
            break
    line = None
    for d in map(hold, s.b.GetDrawings()):
        if d.GetClass() == 'PCB_SHAPE' and d.GetLayer() == pcbnew.F_SilkS and \
                d.m_Uuid.AsString() == DIVIDER_UUID:
            line = d
    if best is None:
        log['problem'].append('no room for the J22 wing and eye divider, line left where it was')
        return
    a, e, q = best
    if line is None:
        line = hold(pcbnew.PCB_SHAPE(s.b))
        line.SetShape(pcbnew.SHAPE_T_SEGMENT)
        line.SetLayer(pcbnew.F_SilkS)
        line.SetWidth(iu(0.15))
        s.b.Add(line)
        log['added'].append('J22 divider')
    A = pcbnew.VECTOR2I(iu(a[0]), iu(a[1]))
    E = pcbnew.VECTOR2I(iu(e[0]), iu(e[1]))
    if line.GetStart() != A or line.GetEnd() != E:
        line.SetStart(A)
        line.SetEnd(E)
        changes[0] += 1
        log['moved'].append('J22 divider to %s' % local(q))
    else:
        log['stayed'].append('J22 divider')
    s.settled.append(q)


def column_labels(s):
    f = s.F.get('J6')
    if f is None:
        log['warn'].append('J6 missing, SIG and GND left alone')
        return
    p1, p2, p15, p16 = pad(f, '1'), pad(f, '2'), pad(f, '15'), pad(f, '16')
    if not (p1 and p2 and p15 and p16):
        log['warn'].append('J6 pads missing, SIG and GND left alone')
        return
    L = math.hypot(p15[0] - p1[0], p15[1] - p1[1])
    along = ((p15[0] - p1[0]) / L, (p15[1] - p1[1]) / L)
    off = 1.33 + 0.75
    pair = [note(s, [w], w) for w in ('GND', 'SIG')]
    near = s.bodies.get('J6', p1 + p1)

    def column(c):
        if abs(along[1]) > .5:
            return lambda q: q[0] + COLUMN <= c[0] <= q[2] - COLUMN
        return lambda q: q[1] + COLUMN <= c[1] <= q[3] - COLUMN
    # Both words go on the same end of the socket, pin 1 end first. They are read at the plug,
    # so each sits in line with its own row; turned on end if that is what fits.
    for sign, gnd, sig in ((-1, p2, p1), (1, p16, p15)):
        mark = [(t.GetPosition().x, t.GetPosition().y, t.GetTextAngleDegrees()) for t in pair]
        held = len(s.settled), len(log['moved']), len(log['stayed']), changes[0]
        done = True
        for t, word, c in zip(pair, ('GND', 'SIG'), (gnd, sig)):
            x, y = c[0] + sign * along[0] * off, c[1] + sign * along[1] * off
            first = s.settled[held[0]:]
            ok = lambda q, c=c: column(c)(q) and all(gap(q, o) >= APART for o in first)
            done = done and s.place(t, word, [(x, y, x, y)], (0, 90), 1.2, near, keep=ok)
        if done:
            return
        for t, w in zip(pair, mark):
            t.SetPosition(pcbnew.VECTOR2I(w[0], w[1]))
            t.SetTextAngleDegrees(w[2])
        del s.settled[held[0]:], log['moved'][held[1]:], log['stayed'][held[2]:]
        changes[0] = held[3]
    log['problem'].append('no clean spot for SIG and GND at either end of J6, left where they were')


def single(s, t, name, target, reach, angles=(0, 90), keep=always):
    """One text that must stay: a connector's name, or a note whose group did not fit."""
    for r in reach if isinstance(reach, tuple) else (reach,):
        if s.place(t, name, [target], angles, r, target, keep=keep):
            return True
    return False


def connector_name(s, r):
    """A connector's reference field, visible whatever happens."""
    f = s.F[r]
    field = hold(f.Reference())
    field.SetKeepUpright(True)
    show(s, r, field)
    return field


def must_place(s, t, name, target, keep=always):
    if not single(s, t, name, target, CONNECTOR_REACH, keep=keep):
        log['problem'].append('no clean spot for %s within 12 mm, left where it was' % name)


def j1_group(s):
    """J1, 5 V ONLY and the DATA note all go in the one free pocket beside the receptacle. J1
    comes first: below it the note starts with DATA:, so J6 is not stacked on J1."""
    j1 = s.bodies.get('J1')
    if not j1:
        log['problem'].append('J1 missing: 5 V ONLY and the DATA note have nowhere to go')
        return
    field = connector_name(s, 'J1')
    five = note(s, ['5 V ONLY'], '5 V ONLY')
    data = note(s, ['DATA: J6 OUT'], 'DATA: J6 OUT')
    items = [(field, 'J1'), (five, '5 V ONLY'), (data, 'DATA: J6 OUT')]
    if s.holds(items, j1, 3.0):
        return
    start = changes[0]
    plans = (('5 V ONLY', 'DATA: J6 OUT', lambda a, b, c: [[a], [b], [c]]),
             ('5 V ONLY', 'DATA:\nJ6 OUT', lambda a, b, c: [[a], [b], [c]]),
             ('5 V\nONLY', 'DATA:\nJ6 OUT', lambda a, b, c: [[a, b], [c]]))
    for word5, worddata, shape in plans:
        retext(five, word5)
        retext(data, worddata)
        if s.block(shape(items[0], items[1], items[2]), j1, 3.0, word_gap=0.3):
            return
    log['warn'].append('J1, 5 V ONLY and the DATA note do not fit as a group, placing them apart')
    for t, name in items:
        must_place(s, t, name, j1)


def named_group(s, r, words, sole=False):
    """A connector's reference and the note saying what it is. On one line if that fits,
    stacked if not, then apart. `words`, longest first, are the note's accepted spellings.
    `sole` keeps the group nearer this connector than any other, which is what stops SWD
    sitting by J24, where it would read as a name for the Swords pin."""
    body = s.bodies.get(r)
    if body is None:
        return
    field = connector_name(s, r)
    t = note(s, words, words[-1])
    others = [s.bodies[k] for k in s.connectors if k != r and k in s.bodies]
    mine = (lambda q: all(gap(q, body) <= gap(q, o) for o in others)) if sole else always
    if s.holds([(field, r), (t, words[-1])], body, 3.0):
        return
    for reach in CONNECTOR_REACH[:2]:         # the nearest layout wins, not the first one tried
        for word in words:
            retext(t, word)
            for rows in ([[(field, r), (t, word)]], [[(field, r)], [(t, word)]],
                         [[(t, word)], [(field, r)]]):
                if s.block(rows, body, reach, mine):
                    return
    log['warn'].append('%s and its note do not fit as a group, placing them apart' % r)
    must_place(s, field, r, body)
    must_place(s, t, words[-1], body, mine)


def other_connectors(s):
    for r in s.connectors:
        if r in ('J1', 'J5', 'J18', 'J22') or r not in s.bodies:
            continue
        must_place(s, connector_name(s, r), r, s.bodies[r])


def references(s):
    listed = {r: s.bodies[r] for r in tuple(s.connectors) + PARTS if r in s.bodies}
    for r in PARTS:
        f = s.F.get(r)
        if f is None or r not in s.bodies:
            continue
        field = hold(f.Reference())
        if field.GetLayer() != pcbnew.F_SilkS:
            continue
        body = s.bodies[r]

        def mine(q, me=r, b=body):
            own = gap(q, b)
            return all(gap(q, o) >= own for k, o in listed.items() if k != me)
        if not field.IsVisible():
            continue                   # hidden stays hidden: this pass never adds a designator
        field.SetKeepUpright(True)
        ok = s.place(field, r, [body], (0, 90), PART_REACH, body, keep=mine)
        if not ok and r in ON_BODY:
            cx, cy = (body[0] + body[2]) / 2, (body[1] + body[3]) / 2
            wide = body[2] - body[0] > body[3] - body[1]
            ok = s.place(field, r, [(cx, cy, cx, cy)], (0, 90) if wide else (90, 0), 1.0, body, own=r)
        if not ok:
            field.SetVisible(False)
            changes[0] += 1
            log['hidden'].append(r + ' (no clean spot beside the part)')


def hide_the_rest(s):
    named = set(tuple(s.connectors) + PARTS)
    for r, f in sorted(s.F.items()):
        if r in named or f.GetLayer() != pcbnew.F_Cu:
            continue
        field = hold(f.Reference())
        if field.IsVisible() and field.GetLayer() == pcbnew.F_SilkS:
            field.SetVisible(False)
            changes[0] += 1
            log['hidden'].append(r)


def touches_pad(a, b, half, pad_rect, pad_round):
    n = max(1, int(math.dist(a, b) / 0.05))
    for i in range(n + 1):
        x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
        q = (x - half, y - half, x + half, y + half)
        if any(hits(q, o) for o in pad_rect):
            return True
        if any(math.hypot(x - c[0], y - c[1]) < c[2] + half for c in pad_round):
            return True
    return False


def drop_crossing_outlines(s):
    """An outline segment on a pad does nothing but get clipped. Only plain segments: pin 1
    triangles and dots are filled shapes and stay, even when a neighbour's pad clips them."""
    gone = []
    for r, f in sorted(s.F.items()):
        if f.GetLayer() != pcbnew.F_Cu:
            continue
        for g in list(map(hold, f.GraphicalItems())):
            if g.GetLayer() != pcbnew.F_SilkS or g.GetClass() != 'PCB_SHAPE' or \
                    g.GetShape() != pcbnew.SHAPE_T_SEGMENT:
                continue
            a, b = g.GetStart(), g.GetEnd()
            ends = (mm(a.x), mm(a.y)), (mm(b.x), mm(b.y))
            q = grown((min(ends[0][0], ends[1][0]), min(ends[0][1], ends[1][1]),
                       max(ends[0][0], ends[1][0]), max(ends[0][1], ends[1][1])), 0.1)
            rect = [o for o in s.pad_rects if hits(o, q)]
            rnd = [o for o in s.cpads if hits((o[0] - o[2], o[1] - o[2], o[0] + o[2], o[1] + o[2]), q)]
            if rect or rnd:
                if touches_pad(ends[0], ends[1], mm(g.GetWidth()) / 2, rect, rnd):
                    gone.append(str(g.m_Uuid.AsString()))
                    keep_alive.append(g)
                    f.Remove(g)
                    changes[0] += 1
                    log['removed'].append('%s outline segment %s: crosses a pad' % (
                        r, local((ends[0][0], ends[0][1], ends[1][0], ends[1][1]))))
    return gone


MANAGED = ('BC-EYE', 'SIG', 'GND', 'E-INK', 'SWD+I2C', 'SWD', 'SERVOS', 'DATA: J6 OUT', 'ELECTRODES',
           'PWR', '5 V ONLY')
# Note, the connector it belongs to, and how far off is still next to it. Checked on every run.
NOTES = (('5 V ONLY', 'J1', 3.0), ('DATA: J6 OUT', 'J1', 3.0), ('E-INK', 'J5', 3.0),
         ('SWD', 'J18', 3.0), ('SERVOS', 'J22', 3.0), ('SIG', 'J6', 3.5), ('GND', 'J6', 3.5))


def audit(s):
    """What a person would ask of the finished silk, on the board as it now stands."""
    b, seen = s.b, []
    for d in map(hold, b.GetDrawings()):
        if d.GetClass() == 'PCB_TEXT' and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            seen.append((d.GetText(), d))
    for r, f in s.F.items():
        for x in list(map(hold, f.GetFields())) + [g for g in map(hold, f.GraphicalItems())
                                                  if g.GetClass() == 'PCB_TEXT']:
            if x.IsVisible() and x.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                seen.append((r + ' ' + x.GetText(), x))
    for name, t in seen:
        h, th = mm(t.GetTextHeight()), mm(t.GetTextThickness())
        if h < TEXT_H - 1e-6 or th < TEXT_T - 1e-6:
            log['problem'].append('%r is %.2f tall with a %.2f stroke' % (name, h, th))
        if not s.on_board(glyphs(t), s.loose) and s.on_board(glyphs(t), s.outline):
            log['warn'].append('%r is within %.2f of the board edge' % (name, EDGE_GAP))
        elif not s.on_board(glyphs(t), s.outline):
            log['problem'].append('%r is off the board: %s' % (name, local(glyphs(t))))
    for r in s.connectors:
        if not hold(s.F[r].Reference()).IsVisible():
            log['problem'].append('connector %s has no visible name' % r)
    rows = []
    for word, owner, reach in NOTES:
        t = find(b, word) or (find(b, 'SWD+I2C') if word == 'SWD' else None)
        if t is None:
            log['problem'].append('note %r is missing' % word)
        elif owner in s.bodies:
            rows.append('%-13s %-3s %.2f %s' % (word, owner, gap(glyphs(t), s.bodies[owner]), local(glyphs(t))))
            if gap(glyphs(t), s.bodies[owner]) > reach:
                log['problem'].append('note %r is %.2f from %s' % (word, gap(glyphs(t), s.bodies[owner]), owner))
    swd = find(b, 'SWD') or find(b, 'SWD+I2C')
    if swd is not None and 'J24' in s.bodies and 'J18' in s.bodies and \
            gap(glyphs(swd), s.bodies['J24']) <= gap(glyphs(swd), s.bodies['J18']):
        log['problem'].append('SWD sits nearer J24 than J18')
    for d in map(hold, b.GetDrawings()):
        if d.GetClass() == 'PCB_TEXT' and d.GetLayer() == pcbnew.B_SilkS and d.GetText() == 'SWD':
            log['warn'].append('back silk says SWD at %s: J24 pin 3 should read SRD' % local(glyphs(d)))
    for r in s.connectors:
        rows.append('%-13s %-3s %.2f %s' % (r, r, gap(glyphs(hold(s.F[r].Reference())), s.bodies[r]),
                                           local(glyphs(hold(s.F[r].Reference())))))
    for r in PARTS:
        fld = hold(s.F[r].Reference()) if r in s.F else None
        if fld is not None and fld.IsVisible() and r in s.bodies:
            rows.append('%-13s %-3s %.2f %s' % (r, r, gap(glyphs(fld), s.bodies[r]), local(glyphs(fld))))
    return rows


def run(board):
    joined = join_lines(board)
    s = Silk(board)
    gone = drop_crossing_outlines(s)
    s = Silk(board)                    # outlines changed: read the obstacles again
    names = [' '.join(k.split()) for k in MANAGED]
    for t in texts(board):
        if ' '.join(t.GetText().split()) not in names:
            s.marks.append(glyphs(t))
            log['stayed'].append('unmanaged text %r' % t.GetText())
    for d in map(hold, board.GetDrawings()):
        if d.GetClass() == 'PCB_SHAPE' and d.GetLayer() == pcbnew.F_SilkS and \
                d.m_Uuid.AsString() != DIVIDER_UUID:
            s.marks.append(rect_of(d.GetBoundingBox(), 0.08))
    hide_the_rest(s)
    divider(s)
    b = s.bodies
    j1_group(s)
    named_group(s, 'J18', ('SWD+I2C', 'SWD'), sole=True)
    named_group(s, 'J22', ('SERVOS',))
    named_group(s, 'J5', ('E-INK',))
    column_labels(s)
    other_connectors(s)
    j5, j24 = b.get('J5'), b.get('J24')
    title = note(s, ['BC-EYE'], 'BC-EYE')
    q = glyphs(title)
    if not (s.stays(q) and mm(title.GetTextHeight()) >= TEXT_H and mm(title.GetTextThickness()) >= TEXT_T):
        spots = [(0, 0, 45, 35)]
        if j5 and j24:
            y = j5[3] + 0.75
            spots = [((j5[2] + j24[0]) / 2, y, (j5[2] + j24[0]) / 2, y)]
        placed = False
        for h in (1.6, 1.2, 1.0):
            title.SetVisible(True)
            if s.place(title, 'BC-EYE', spots, (0,), 9.0, spots[0], h, exact=True):
                placed = True
                break
        if not placed:
            log['problem'].append('no clean spot for BC-EYE')
    else:
        s.style(title)
        s.settled.append(q)
        log['stayed'].append('BC-EYE')
    references(s)
    for word, owner, reach, why in (
            ('ELECTRODES', 'J6', 1.5, 'no clean spot beside J6; J6, SIG and GND still identify the socket'),
            ('PWR', 'D1', 1.5, 'no clean spot beside D1')):
        t = find(board, word)
        if t is None:
            continue
        if owner not in b or not s.place(t, word, [b[owner]], (0, 90), reach, b[owner]):
            remove(board, t, why)
    rows = audit(s)
    split_lines(board, joined)
    return s, gone, rows


def is_live(p):
    """Text only, as in apply_moves.py: nothing under LIVE_DIR is opened or even looked at."""
    return p.startswith(LIVE_DIR) or os.path.realpath(p).startswith(LIVE_DIR)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('board')
    ap.add_argument('--out', help='write here instead of over BOARD')
    ap.add_argument('--dry-run', action='store_true', help='report only, write nothing')
    ap.add_argument('--no-backup', action='store_true')
    a = ap.parse_args()

    path = os.path.abspath(a.board)
    target = os.path.abspath(a.out) if a.out else path
    live = os.environ.get('KICAD_LIVE_EDIT') == '1'
    if (is_live(path) or is_live(target)) and not live:
        print('REFUSED: that is the live project folder. Copy the board out, or use kicad_live.py run')
        return 2
    if not path.endswith('.kicad_pcb') or not os.path.isfile(path):
        print('REFUSED: no such board: ' + path)
        return 2
    lock = os.path.join(os.path.dirname(target), '~' + os.path.basename(target) + '.lck')
    if os.path.exists(lock) and not live:
        print('REFUSED: %s is open in KiCad (lock file present)' % os.path.basename(target))
        return 2

    tmp = tempfile.mkdtemp(prefix='silkload.')
    work = os.path.join(tmp, os.path.basename(path))
    shutil.copyfile(path, work)
    for ext in ('.kicad_pro', '.kicad_dru'):
        side = path[:-len('.kicad_pcb')] + ext
        if os.path.isfile(side):
            shutil.copyfile(side, os.path.join(tmp, os.path.basename(side)))
    board = hold(pcbnew.LoadBoard(work))
    before = fingerprint(board)
    s, gone, rows = run(board)
    for k in ('moved', 'resized', 'shown', 'hidden', 'removed', 'added', 'stayed', 'warn', 'problem'):
        print(k.upper(), len(log[k]))
        if k != 'stayed':
            for row in log[k]:
                print('  ', row)
    print('NAMES AND NOTES: name, owner, gap to the owner, ink box in local mm')
    for row in rows:
        print('  ', row)
    print('changes', changes[0], 'temp', tmp)
    code = 1 if log['problem'] else 0
    if a.dry_run or (not changes[0] and target == path):
        print('board file not written')
        return code
    if changes[0]:
        pcbnew.SaveBoard(work, board, True)
        check = hold(pcbnew.LoadBoard(work))
        now = fingerprint(check)
        lost = before - now
        if now - before or any(r[0] != 'gfx' or r[1] not in gone for r in lost):
            print('REFUSED: copper, placement or back side changed on save, board file not written')
            return 2
    if target == path and not a.no_backup:
        stamp = time.strftime('%Y%m%d-%H%M%S')
        shutil.copyfile(path, '%s.before-silk-%s.kicad_pcb' % (path[:-len('.kicad_pcb')], stamp))
    side = target + '.silk-new'
    shutil.copyfile(work, side)
    os.replace(side, target)
    print('wrote', target)
    return code


if __name__ == '__main__':
    code = 2
    try:
        code = main()
    except SystemExit as err:
        print(err)
    except Exception as err:       # a traceback would exit 1, which means look at the report
        print('failed, board file not written: %r' % (err,))
    sys.stdout.flush()
    os._exit(code)
