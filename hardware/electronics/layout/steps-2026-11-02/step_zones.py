#!/usr/bin/env python3
"""BC-EYE: ground split on In1, In2 pours, NT1 vias, J1 straps, and the .kicad_dru.

Run it with KiCad's own Python on a copy, never on the live board:

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 \
        step_zones.py BOARD.kicad_pcb [--out OTHER.kicad_pcb] [--rules RULES.kicad_dru] [--dry-run] [--no-backup]

The integrated-board run is:

    step_zones.py int/s1.kicad_pcb --out int/s2.kicad_pcb --rules int/rules.kicad_dru

What it does, in board-local mm (board position 170, 20 is 0, 0):

  1. In1: one GND_MAIN region, priority 2, and GND_EEG over the rest of the outline, priority 1,
     0.5 mm apart. In2: GND_EEG under the electrode zone, and a second GND_EEG patch under the ADS
     lanes, stitched to In1 EEG at both ends. F.Cu and B.Cu get no pour.
  2. Two vias at NT1, one per pad, off the tie's copper strip, and four stitch vias for the patch.
  3. Two F.Cu straps that tie J1's north shell pads to the south ones. EEG has to pass under J1 to
     reach U11, so the north pads cannot have MAIN under them.
  4. Via guards at the narrow places in the EEG corridor, so routing cannot cut it.
  5. Writes the .kicad_dru beside the output and to --rules. The rules already there are kept. It adds
     the board-wide JLC numbers and via size, the split rules, the two area rules, and track widths by
     net: min is what DRC enforces, opt is what the router draws in "use net class width" mode.
  6. Fills, checks the result and reports. If the split is broken it refuses to write.

It moves no part. J5 and J24 are aligned by apply_moves.py, and U24 and R75 are placed there too.
No thermal vias are added: the audit found none needed.

Safe on a newer save:
  * it refuses, leaving the file alone, if the board is open in KiCad (lock file), if a part the split
    is drawn around has moved, if NT1 is not on B.Cu, or if the fill is not one MAIN and one EEG
  * it replaces only the zones it made (names start BCEYE_) and leaves tracks and other zones alone
  * vias and straps are added only if nothing is there already, so running it twice changes nothing
  * in place it writes a dated copy of the board and of the .kicad_dru first; --no-backup skips
    both, and --out never needs one because the source is not touched
"""
from __future__ import annotations

import argparse
import math
import os
import shutil
import sys
import tempfile
import time

import pcbnew

mm = pcbnew.ToMM
nm = pcbnew.FromMM

GRAVEYARD = []          # every removed item stays referenced until exit (KiCad 10 SWIG type table)
PREFIX = "BCEYE_"

# ---------------------------------------------------------------- decided numbers

# Pads the split cannot put over their own pour; each needs a track in routing. Anything else is news.
KNOWN_OFF_SIDE = {"D1.1", "R59.2", "C117.2", "J1.SH"}

ANCHOR_TOL = 0.02
ANCHORS = {"J1": (24.85, 2.85), "F1": (32.25, 8.325), "NT1": (32.9, 8.3), "U11": (39.625, 5.2998),
           "U24": (20.80, 8.60), "R75": (20.10, 10.05)}
ON_BACK = {"NT1"}       # the split and the NT1 vias assume these are on B.Cu

GAP = 0.5               # MAIN to EEG on In1
ZONE_CLEARANCE = 0.2    # either pour to every other net
MIN_WIDTH = 0.2
SPOKE_WIDTH = 0.4
SPOKE_GAP = 0.3

# GND_MAIN on In1. EEG is everything else on the layer, at lower priority.
MAIN_IN1 = [
    (20.03, 4.93), (29.67, 4.93),               # north edge: tops of J1's south shell pads
    (29.67, 7.25), (33.00, 7.25),               # past the SE shell pad, south of F1.1
    (33.00, 9.70), (34.10, 9.70),               # the split passes under NT1, then F1.2's corner
    (34.10, 10.35), (35.45, 10.35),             # between C52.2 and C64.2
    (35.45, 15.90), (46.00, 15.90),             # east of the VACT lane beside U21, then above J22
    (46.00, 36.00), (21.20, 36.00),             # east and south edges, past the outline
    (21.20, 26.30), (22.90, 24.90),             # H2 all on MAIN, between J5.8 and J24.6
    (22.90, 19.45), (28.35, 19.45),             # EEG keeps U10's east pins and U4
    (28.35, 16.60), (25.10, 16.60),             # the pocket that reaches C5.2
    (25.10, 12.80), (26.10, 12.80),             # C12.2 on MAIN
    (26.10, 9.00), (22.30, 9.00),               # under R53, R56; U5 stays EEG
    (22.30, 9.55), (20.90, 9.55),               # U24's USB and ground pads on MAIN
    (20.90, 7.20), (20.03, 7.20),               # R75, and U24's unused west pads, stay EEG
]

# GND_EEG on In2, under J6, the electrode resistors and clamps, up to U10's west pins.
EEG_IN2 = [(-1.0, 5.60), (10.40, 5.60), (10.40, 27.60), (-1.0, 27.60)]

# GND_EEG on In2 under the ADS lanes, which run on B.Cu over In1 MAIN between the two EEG lobes.
EEG_IN2_ADS = [(24.00, 10.70), (36.50, 10.70), (36.50, 19.00), (24.00, 19.00)]

# No vias where one via would cut the EEG corridor. The rule ground_neck_no_vias reports them.
GUARDS = {
    "BCEYE_NECK_EAST": [(28.50, 2.75), (30.60, 2.75), (30.60, 6.85),
                        (29.72, 6.85), (29.72, 4.85), (28.50, 4.85)],
    "BCEYE_NECK_WEST": [(19.95, 2.75), (21.15, 2.75), (21.15, 4.85), (19.95, 4.85)],
}

VIA_SIZE, VIA_DRILL = 0.45, 0.30
NT1_VIAS = {"1": ("GND_EEG", 34.40, 7.90), "2": ("GND_MAIN", 30.90, 8.90)}
ADS_STITCH = [(24.30, 16.40), (25.50, 18.20), (36.20, 11.00), (36.20, 14.90)]

SHELL_STRAPS = [((20.53, 1.80), (20.53, 5.98)), ((29.17, 1.80), (29.17, 5.98))]
STRAP_WIDTH = 0.5

# Width by net: name, min, opt. Min is low on purpose: necks at small pads and the VACT lane beside
# U21 are not errors. Opt is the width meant, and the router draws it.
NET_WIDTHS = [
    ("VBUS_RAW", 0.2, 0.8),
    ("VBUS", 0.2, 1.0),
    ("VACT", 0.2, 0.5),
    ("V5", 0.15, 0.3),
    ("3V3_MCU", 0.1, 0.25),
    ("AVDD_P2V5", 0.15, 0.25),
    ("AVSS_N2V5", 0.15, 0.25),
    ("DVDD_ADS", 0.15, 0.2),
    ("VREFP", 0.15, 0.2),
]

# ---------------------------------------------------------------- .kicad_dru

ANTENNA_AREA = "ISP1807 antenna keep-out (DS1807 s4.3): no metal any layer"
BLOCK_START = "# --- ground split and widths, written by step_zones.py ---"
BLOCK_END = "# --- end of step_zones.py block ---"


def width_rules():
    out = []
    for net, low, opt in NET_WIDTHS:
        out.append(f'(rule "width_{net}"\n\t(constraint track_width (min {low}mm) (opt {opt}mm))\n'
                   f'\t(condition "A.NetName == \'{net}\'"))\n')
    return "\n".join(out)


DRU_BLOCK = f"""{BLOCK_START}
# JLC numbers for the whole board. Same values as the U11 rules above; the pour and split rules below still win.
(rule "jlc_clearance"
\t(constraint clearance (min 0.1mm)))

(rule "jlc_hole_clearance"
\t(constraint hole_clearance (min 0.2mm)))

(rule "jlc_hole_to_hole"
\t(constraint hole_to_hole (min 0.2mm)))

# The via size the fan-out and the trials use. Opt only: the router draws it, DRC ignores it.
(rule "via_040_020"
\t(constraint via_diameter (opt 0.4mm))
\t(constraint hole_size (opt 0.2mm))
\t(condition "A.Type == 'Via'"))

# The U11 rules above match any item that touches the module's courtyard, and In1 EEG does. That
# would drop that whole pour to 0.1 mm from every pad on the board, so the pours get their 0.2 mm
# back everywhere outside the courtyard. Under the module they keep the 0.1 mm the fan-out needs.
(rule "pour_clearance"
\t(constraint clearance (min {ZONE_CLEARANCE}mm))
\t(condition "A.Type == 'Zone' && !B.intersectsCourtyard('U11')"))

(rule "ground_split_gap"
\t(constraint clearance (min 0.2mm))
\t(condition "A.Type == 'Zone' && B.Type == 'Zone' && A.NetName != B.NetName"))

# The real split on In1 is wider. It holds for the pours and for any pad or via of the other ground
# on that layer, so J1's shell pads keep it too. After the rule above, so it wins there.
(rule "ground_split_gap_in1"
\t(layer "In1.Cu")
\t(constraint clearance (min {GAP}mm))
\t(condition "(A.Type == 'Zone' || B.Type == 'Zone') && ((A.NetName == 'GND_EEG' && B.NetName == 'GND_MAIN') || (A.NetName == 'GND_MAIN' && B.NetName == 'GND_EEG'))"))

# U6's thermal vias are its heat path, so they connect solid. Every other through pad on GND_EEG
# keeps its thermal relief for the iron; the GND_MAIN pour is solid throughout for the servo current.
(rule "solid_u6_ep"
\t(constraint zone_connection solid)
\t(condition "A.Type == 'Pad' && A.memberOfFootprint('U6')"))

# kicad-cli 10.0.0 reports nothing for a track or via inside a rule area, the antenna keep-out
# included (tested). These two rules name the areas, and those do report.
(rule "antenna_keepout_no_copper"
\t(constraint disallow track via)
\t(condition "A.intersectsArea('{ANTENNA_AREA}')"))

(rule "ground_neck_no_vias"
\t(constraint disallow via)
\t(condition "A.intersectsArea('BCEYE_NECK_EAST') || A.intersectsArea('BCEYE_NECK_WEST')"))

# Track width by net. Min is what DRC enforces and is low on purpose, so necks at small pads and the
# VACT lane beside U21 raise nothing. Opt is the intended width: the router uses it in
# "use net class width" mode. These live here, not in the .kicad_pro, because KiCad holds the .pro in
# memory and overwrites it on save while the board stays open.
{width_rules()}{BLOCK_END}
"""


def patch_dru(text):
    """Return the new .kicad_dru. Applying it to its own output changes nothing."""
    if not text.strip():
        raise Refused("no .kicad_dru beside the board: it must keep the U11 rules")
    head = text
    if BLOCK_START in text:
        a, b = text.index(BLOCK_START), text.index(BLOCK_END) + len(BLOCK_END)
        head = text[:a] + text[b:]
    return head.rstrip() + "\n\n" + DRU_BLOCK


# ---------------------------------------------------------------- helpers


class Refused(Exception):
    """Something on this save makes the change unsafe. Nothing has been written."""


class Local:
    """Board-local coordinates: the top-left corner of the outline is 0,0."""

    def __init__(self, board):
        # Edge.Cuts lines have width, so take the mid-line from the shapes themselves
        xs, ys = [], []
        for g in board.GetDrawings():
            if g.GetLayer() == pcbnew.Edge_Cuts:
                b = g.GetBoundingBox()
                w = g.GetWidth() if hasattr(g, "GetWidth") else 0
                xs += [b.GetLeft() + w // 2, b.GetRight() - w // 2]
                ys += [b.GetTop() + w // 2, b.GetBottom() - w // 2]
        if not xs:
            raise Refused("no outline on Edge.Cuts")
        self.x0, self.y0 = mm(min(xs)), mm(min(ys))
        self.w, self.h = mm(max(xs)) - self.x0, mm(max(ys)) - self.y0

    def V(self, x, y):
        return pcbnew.VECTOR2I(nm(x + self.x0), nm(y + self.y0))

    def of(self, item):
        p = item.GetPosition()
        return mm(p.x) - self.x0, mm(p.y) - self.y0


def footprints(board):
    return {f.GetReference(): f for f in board.GetFootprints()}


def pad(fp, number):
    for p in fp.Pads():
        if p.GetNumber() == number:
            return p
    raise Refused(f"{fp.GetReference()} has no pad {number}")


def open_copy(path, dru_text):
    """Load through a fresh temp folder: pcbnew caches a project per path. The new rules go in first."""
    folder = tempfile.mkdtemp(prefix="bc_eye_zones_")
    stem = os.path.splitext(os.path.basename(path))[0]
    src = os.path.dirname(os.path.abspath(path))
    for name in (stem + ".kicad_pcb", stem + ".kicad_pro", "fp-lib-table"):
        if os.path.exists(os.path.join(src, name)):
            shutil.copyfile(os.path.join(src, name), os.path.join(folder, name))
    with open(os.path.join(folder, stem + ".kicad_dru"), "w") as f:
        f.write(dru_text)
    work = os.path.join(folder, stem + ".kicad_pcb")
    return pcbnew.LoadBoard(work), work


# ---------------------------------------------------------------- steps


def check_anchors(board, loc):
    fps = footprints(board)
    missing = [r for r in ANCHORS if r not in fps]
    if missing:
        raise Refused("missing on this board: " + ", ".join(missing))
    for ref, (x, y) in ANCHORS.items():
        px, py = loc.of(fps[ref])
        if math.hypot(px - x, py - y) > ANCHOR_TOL:
            raise Refused(f"{ref} is at ({px:.3f}, {py:.3f}), the split is drawn for ({x}, {y}): redraw it")
    for ref in ON_BACK:
        if fps[ref].GetLayer() != pcbnew.B_Cu:
            raise Refused(f"{ref} is not on B.Cu")
    for num, want in (("1", "GND_EEG"), ("2", "GND_MAIN")):
        if pad(fps["NT1"], num).GetNetname() != want:
            raise Refused(f"NT1 pad {num} is not on {want}")
    for net in ("GND_EEG", "GND_MAIN"):
        if board.FindNet(net) is None:
            raise Refused(f"net {net} is not on this board")


def outline(zone, loc, pts):
    o = zone.Outline()
    o.RemoveAllContours()
    o.NewOutline()
    for x, y in pts:
        v = loc.V(x, y)
        o.Append(v.x, v.y)


def same_outline(zone, loc, pts):
    o = zone.Outline()
    if o.TotalVertices() != len(pts):
        return False
    for i, (x, y) in enumerate(pts):
        v = o.CVertex(i)
        if abs(mm(v.x) - loc.x0 - x) > 1e-4 or abs(mm(v.y) - loc.y0 - y) > 1e-4:
            return False
    return True


def wanted_zones(loc):
    x1, y1 = loc.w + 1, loc.h + 1
    return {
        PREFIX + "GND_MAIN_In1": dict(net="GND_MAIN", layer=pcbnew.In1_Cu, prio=2, pts=MAIN_IN1,
                                      conn=pcbnew.ZONE_CONNECTION_FULL),
        PREFIX + "GND_EEG_In1": dict(net="GND_EEG", layer=pcbnew.In1_Cu, prio=1,
                                     pts=[(-1, -1), (x1, -1), (x1, y1), (-1, y1)],
                                     conn=pcbnew.ZONE_CONNECTION_THERMAL),
        PREFIX + "GND_EEG_In2": dict(net="GND_EEG", layer=pcbnew.In2_Cu, prio=1, pts=EEG_IN2,
                                     conn=pcbnew.ZONE_CONNECTION_THERMAL),
        PREFIX + "GND_EEG_In2_ADS": dict(net="GND_EEG", layer=pcbnew.In2_Cu, prio=1, pts=EEG_IN2_ADS,
                                         conn=pcbnew.ZONE_CONNECTION_THERMAL),
    }


def set_zones(board, loc, say):
    """Make the pours and the guards. Zones of ours that are already right are kept as they are."""
    want = wanted_zones(loc)
    ours = {}
    for z in list(board.Zones()):
        name = z.GetZoneName()
        if not name.startswith(PREFIX):
            continue
        if name in want and not z.GetIsRuleArea() and same_outline(z, loc, want[name]["pts"]):
            ours[name] = z
        elif name in GUARDS and z.GetIsRuleArea() and same_outline(z, loc, GUARDS[name]):
            ours[name] = z
        else:
            board.Remove(z)
            GRAVEYARD.append(z)
            say(f"zone {name}: replaced")
    for z in board.Zones():
        if z.GetIsRuleArea() or z.GetZoneName().startswith(PREFIX):
            continue
        if z.GetNetname() in ("GND_EEG", "GND_MAIN") and z.IsOnLayer(pcbnew.In1_Cu):
            raise Refused(f"a ground zone that is not ours is on In1 ({z.GetZoneName() or 'no name'}); "
                          "remove it or rename it first")
    made = {}
    for name, w in want.items():
        z = ours.get(name)
        if z is None:
            z = pcbnew.ZONE(board)
            z.SetZoneName(name)
            board.Add(z)
            outline(z, loc, w["pts"])
            say(f"zone {name}: added")
        ls = pcbnew.LSET()
        ls.AddLayer(w["layer"])
        z.SetLayerSet(ls)
        z.SetNetCode(board.FindNet(w["net"]).GetNetCode())
        z.SetAssignedPriority(w["prio"])
        z.SetLocalClearance(nm(ZONE_CLEARANCE))
        z.SetMinThickness(nm(MIN_WIDTH))
        z.SetPadConnection(w["conn"])
        z.SetThermalReliefGap(nm(SPOKE_GAP))
        z.SetThermalReliefSpokeWidth(nm(SPOKE_WIDTH))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetFillMode(pcbnew.ZONE_FILL_MODE_POLYGONS)
        made[name] = z
    for name, pts in GUARDS.items():
        z = ours.get(name)
        if z is None:
            z = pcbnew.ZONE(board)
            z.SetZoneName(name)
            z.SetIsRuleArea(True)
            board.Add(z)
            outline(z, loc, pts)
            say(f"via guard {name}: added")
        ls = pcbnew.LSET()
        for layer in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
            ls.AddLayer(layer)
        z.SetLayerSet(ls)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowTracks(False)
        z.SetDoNotAllowZoneFills(False)
        z.SetDoNotAllowPads(False)
        z.SetDoNotAllowFootprints(False)
    return made


def add_via(board, loc, net, x, y, what, say):
    """A through via at this exact spot. Other vias of the net nearby, such as U11's, do not count."""
    at = loc.V(x, y)
    for t in board.GetTracks():
        if t.Type() != pcbnew.PCB_VIA_T:
            continue
        gap = math.hypot(mm(t.GetPosition().x - at.x), mm(t.GetPosition().y - at.y))
        if gap < 0.02 and t.GetNetname() == net:
            say(f"{what}: already has its via on {net}")
            return
        if gap < 0.02:
            raise Refused(f"{what}: a via on {t.GetNetname()} is already at ({x}, {y})")
    for fp in board.GetFootprints():
        for q in fp.Pads():
            if q.GetNetname() != net and (q.IsOnLayer(pcbnew.F_Cu) or q.IsOnLayer(pcbnew.B_Cu)):
                bb = q.GetBoundingBox()
                gap = math.hypot(max(bb.GetLeft() - at.x, 0, at.x - bb.GetRight()),
                                 max(bb.GetTop() - at.y, 0, at.y - bb.GetBottom()))
                if mm(gap) - VIA_SIZE / 2 < 0.127:
                    raise Refused(f"{what}: via at ({x}, {y}) would hit {fp.GetReference()} pad {q.GetNumber()}")
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(at)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetWidth(nm(VIA_SIZE))
    v.SetDrill(nm(VIA_DRILL))
    v.SetNetCode(board.FindNet(net).GetNetCode())
    board.Add(v)
    say(f"{what}: via at ({x}, {y}) on {net}")


def add_vias(board, loc, say):
    for num, (net, x, y) in NT1_VIAS.items():
        add_via(board, loc, net, x, y, f"NT1 pad {num}", say)
    for x, y in ADS_STITCH:
        add_via(board, loc, "GND_EEG", x, y, "ADS patch stitch", say)


def add_straps(board, loc, say):
    net = board.FindNet("GND_MAIN")
    for (x1, y1), (x2, y2) in SHELL_STRAPS:
        a, b = loc.V(x1, y1), loc.V(x2, y2)
        taken = False
        for t in board.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T or t.GetNetname() != "GND_MAIN":
                continue
            ends = (t.GetStart(), t.GetEnd())
            if any(abs(e.x - a.x) < nm(0.6) and abs(e.y - a.y) < nm(0.9) for e in ends):
                taken = True
        if taken:
            say(f"J1 shell strap at x = {x1}: copper already on the north pad, nothing added")
            continue
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(a)
        t.SetEnd(b)
        t.SetLayer(pcbnew.F_Cu)
        t.SetWidth(nm(STRAP_WIDTH))
        t.SetNetCode(net.GetNetCode())
        board.Add(t)
        say(f"J1 shell strap: F.Cu {STRAP_WIDTH} mm at x = {x1}, north pad to south pad")


# ---------------------------------------------------------------- checks and report


def filled(zone, layer):
    ps = zone.GetFilledPolysList(layer)
    return ps, [ps.Outline(i) for i in range(ps.OutlineCount())]


def chain_area(c):
    n, s = c.PointCount(), 0.0
    for i in range(n):
        a, b = c.CPoint(i), c.CPoint((i + 1) % n)
        s += mm(a.x) * mm(b.y) - mm(b.x) * mm(a.y)
    return abs(s) / 2


def side_of(x, y):
    """Which side of the split a point is on: 'MAIN', 'EEG', or None inside the gap.

    Taken from the polygon, not the fill, because a through pad sits in its own relief."""
    hit, near = False, 1e9
    n = len(MAIN_IN1)
    for i in range(n):
        (ax, ay), (bx, by) = MAIN_IN1[i], MAIN_IN1[(i + 1) % n]
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            hit = not hit
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        near = min(near, math.hypot(x - ax - t * dx, y - ay - t * dy))
    if hit:
        return "MAIN"
    return "EEG" if near >= GAP else None


def corridor(fill, a, b):
    """Widest copper strip that still joins points a and b, to 0.01 mm, or 0 if they are not joined."""

    def joined(width):
        ps = fill.CloneDropTriangulation()
        ps.Unfracture()         # fills come as one outline with slits; deflating would open the slits
        if width:
            ps.Inflate(-nm(width / 2), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.002))
        for i in range(ps.OutlineCount()):
            if ps.Contains(a, i) and ps.Contains(b, i):
                return True
        return False

    low, high = 0.0, 3.0
    if not joined(0.0):
        return 0.0
    while high - low > 0.01:
        mid = (low + high) / 2
        low, high = (mid, high) if joined(mid) else (low, mid)
    return low


def keepout_box(board):
    for fp in board.GetFootprints():
        for z in fp.Zones():
            if z.GetIsRuleArea():
                o = z.Outline()
                xs = [mm(o.CVertex(i).x) for i in range(o.TotalVertices())]
                ys = [mm(o.CVertex(i).y) for i in range(o.TotalVertices())]
                return min(xs), min(ys), max(xs), max(ys)
    return None


def report(board, loc, zones, say):
    """Returns a list of reasons the result must not be written."""
    bad = []
    say("fill results:")
    layers = {PREFIX + "GND_MAIN_In1": pcbnew.In1_Cu, PREFIX + "GND_EEG_In1": pcbnew.In1_Cu,
              PREFIX + "GND_EEG_In2": pcbnew.In2_Cu, PREFIX + "GND_EEG_In2_ADS": pcbnew.In2_Cu}
    for name, layer in layers.items():
        _, chains = filled(zones[name], layer)
        areas = sorted((chain_area(c) for c in chains), reverse=True)
        say(f"  {name}: {len(chains)} region(s), outer areas " + ", ".join(f"{a:.1f}" for a in areas[:4]) + " mm2")
        if not name.endswith("In2") and len(chains) != 1:
            bad.append(f"{name} filled as {len(chains)} regions, not one")

    main_ps = zones[PREFIX + "GND_MAIN_In1"].GetFilledPolysList(pcbnew.In1_Cu)
    eeg_ps = zones[PREFIX + "GND_EEG_In1"].GetFilledPolysList(pcbnew.In1_Cu)
    grown = main_ps.CloneDropTriangulation()
    grown.Inflate(nm(GAP - 0.01), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, nm(0.002))
    grown.BooleanIntersection(eeg_ps)
    if grown.OutlineCount():
        bad.append("MAIN and EEG fills are closer than the 0.5 mm gap")
    else:
        say(f"  gap: no EEG copper within {GAP - 0.01:.2f} mm of MAIN copper on In1")
    say(f"  EEG corridor, U10 to U11: {corridor(eeg_ps, loc.V(15, 8), loc.V(37, 12)):.2f} mm at its narrowest")
    say(f"  MAIN corridor, J1 to J22: {corridor(main_ps, loc.V(25, 7), loc.V(33, 24)):.2f} mm at its narrowest")

    box = keepout_box(board)
    if box is None:
        bad.append("the antenna keep-out is not on this board")
    else:
        for name, layer in layers.items():
            for c in filled(zones[name], layer)[1]:
                inside = any(box[0] + 0.001 < mm(c.CPoint(i).x) < box[2] - 0.001
                             and box[1] + 0.001 < mm(c.CPoint(i).y) < box[3] - 0.001
                             for i in range(c.PointCount()))
                if inside:
                    bad.append(f"{name} has copper inside the antenna keep-out")
        for t in board.GetTracks():
            ends = [t.GetPosition()] if t.Type() == pcbnew.PCB_VIA_T else [t.GetStart(), t.GetEnd()]
            if any(box[0] < mm(e.x) < box[2] and box[1] < mm(e.y) < box[3] for e in ends):
                bad.append(f"{t.GetNetname()} copper inside the antenna keep-out")

    # the test pad row and the J6 group, both moved since the polygons were drawn
    row = []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref.startswith("TP"):
            x, y = loc.of(fp)
            row.append(side_of(x, y))
            if side_of(x, y) != "EEG":
                bad.append(f"{ref} at ({x:.2f}, {y:.2f}) is not over In1 EEG")
    say(f"test pads: {len(row)} of {len(row)} over In1 EEG; the In2 pour stops at x = {EEG_IN2[1][0]}, "
        f"west of the pads, so none of them has In2 copper under it")
    group = ["J6"] + [f"R{i}" for i in list(range(16, 24)) + list(range(41, 47))] + [f"C{i}" for i in range(89, 96)]
    xs = [loc.of(p) for r in group for p in footprints(board)[r].Pads()]
    x_east, y_lo, y_hi = EEG_IN2[1][0], EEG_IN2[0][1], EEG_IN2[2][1]
    if max(x for x, _ in xs) > x_east or min(y for _, y in xs) < y_lo or max(y for _, y in xs) > y_hi:
        bad.append("the J6 group is not inside the In2 pour")
    say(f"J6 group, {len(group)} parts: pads x {min(x for x, _ in xs):.2f} to {max(x for x, _ in xs):.2f}, "
        f"y {min(y for _, y in xs):.2f} to {max(y for _, y in xs):.2f}, inside the In2 pour")

    # every ground pad: which pour is under it
    wrong, smd = [], {"GND_EEG": [], "GND_MAIN": []}
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        for p in fp.Pads():
            net = p.GetNetname()
            if net not in ("GND_EEG", "GND_MAIN"):
                continue
            x, y = loc.of(p)
            where = side_of(x, y)
            want = net.split("_")[1]
            if where != want:
                name = f"{ref}.{p.GetNumber() or '?'}"
                flag = "" if name in KNOWN_OFF_SIDE else "  WARNING: not expected, check this pad"
                wrong.append(f"{name} {net} at ({x:.2f}, {y:.2f}) is over {where or 'the gap'}{flag}")
            own_hole = any(q.HasHole() and q.GetNumber() == p.GetNumber() for q in fp.Pads())
            if not own_hole and ref != "NT1":
                smd[net].append(f"{ref}.{p.GetNumber()}")
    say(f"ground pads not over their own pour: {len(wrong)}")
    for w in wrong:
        say("  " + w)
    for net, v in smd.items():
        v = sorted(set(v))
        say(f"SMD pads on {net} that need a via in routing: {len(v)}")
        say("  " + " ".join(v))

    # nets that have pads over both pours
    seen = {}
    for fp in board.GetFootprints():
        for p in fp.Pads():
            net = p.GetNetname()
            if not net or net in ("GND_EEG", "GND_MAIN"):
                continue
            where = side_of(*loc.of(p))
            if where:
                seen.setdefault(net, set()).add(where)
    both = sorted(n for n, s in seen.items() if len(s) == 2)
    say(f"nets with pads over both grounds: {len(both)}")
    say("  " + " ".join(both))

    c = board.GetConnectivity()
    board.BuildConnectivity()
    say(f"unconnected, all nets: {c.GetUnconnectedCount(False)}")
    return bad


def write_if_changed(path, text):
    old = open(path).read() if os.path.exists(path) else None
    if old == text:
        return False
    with open(path, "w") as f:
        f.write(text)
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("board")
    ap.add_argument("--out", help="write here instead of over BOARD; a .kicad_pro goes beside it too")
    ap.add_argument("--rules", help="also write the .kicad_dru text to this path")
    ap.add_argument("--dry-run", action="store_true", help="report only, write nothing")
    ap.add_argument("--no-backup", action="store_true", help="in place: skip the dated copies")
    args = ap.parse_args()

    path = os.path.abspath(args.board)
    target = os.path.abspath(args.out) if args.out else path
    folder, name = os.path.split(path)
    if not os.path.exists(path):
        raise Refused(f"no such board: {path}")
    if os.path.exists(os.path.join(folder, "~" + name + ".lck")) and target == path and not args.dry_run:
        raise Refused(f"{name} is open in KiCad (lock file present). Work on a copy, or use --out")

    stem = os.path.splitext(name)[0]
    tstem = os.path.splitext(target)[0]
    src_dru = os.path.join(folder, stem + ".kicad_dru")
    old_dru = open(src_dru).read() if os.path.exists(src_dru) else ""
    new_dru = patch_dru(old_dru)

    board, work = open_copy(path, new_dru)
    loc = Local(board)

    def say(s):
        print(s)

    check_anchors(board, loc)
    say(f"board {loc.w:.2f} x {loc.h:.2f} mm, origin ({loc.x0:.3f}, {loc.y0:.3f})")
    zones = set_zones(board, loc, say)
    add_vias(board, loc, say)
    add_straps(board, loc, say)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    problems = report(board, loc, zones, say)
    if problems:
        raise Refused("; ".join(problems))
    if args.dry_run:
        say("dry run: nothing written")
        return 0

    if not pcbnew.SaveBoard(work, board, True):
        raise Refused("pcbnew could not save the board")
    if target == path and not args.no_backup:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        shutil.copyfile(path, os.path.join(folder, f"{stem}.before-zones-{stamp}.kicad_pcb"))
        if old_dru and old_dru != new_dru:
            shutil.copyfile(src_dru, os.path.join(folder, f"{stem}.before-zones-{stamp}.kicad_dru"))
    shutil.copyfile(work, target)
    print("wrote", target)
    if target != path and os.path.exists(os.path.join(folder, stem + ".kicad_pro")):
        shutil.copyfile(os.path.join(folder, stem + ".kicad_pro"), tstem + ".kicad_pro")
    print("wrote" if write_if_changed(tstem + ".kicad_dru", new_dru) else "unchanged", tstem + ".kicad_dru")
    if args.rules:
        print("wrote" if write_if_changed(os.path.abspath(args.rules), new_dru) else "unchanged", args.rules)
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except Refused as e:
        print("REFUSED, nothing written:", e)
        code = 2
    sys.stdout.flush()
    os._exit(code)      # no teardown: removed items must not be collected
