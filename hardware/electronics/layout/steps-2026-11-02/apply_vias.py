#!/usr/bin/env python3
"""BC-EYE: the U11 fan-out as filled and capped via-in-pad, on the 2026-11-02 pins.

Run it with KiCad's own Python, on a board that is NOT open in KiCad:

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 \
        apply_vias.py BOARD.kicad_pcb [--netlist crown.net | --set-nets crown.net]
                      [--out OTHER.kicad_pcb] [--dry-run] [--no-backup] [--reapply]
                      [--u11-moved] [--report]

Coordinates are local mm: board position (170, 20) is the origin.

What goes on, all locked:
  * through vias F.Cu to B.Cu, 0.40/0.20, inside their pads, as on the Main Board and in DS1807
    section 4.2: "nominal 0.4mm catch pads with 0.2mm vias"
  * F.Cu ties between ground pads that share a via
  * F.Cu exit stubs for the two interior pads that can leave without a via
  * (filling yes) and (capping yes) in the board's setup, so the file states the process

0.20 and not 0.15: JLC's capabilities page lists filled and capped from 0.15 to 0.55 and its POFV
note says 0.2 to 0.5, so 0.20 is inside both; the page calls 0.2 the preferred minimum hole, and
the module's datasheet asks for it. It also fits: every net exits at once, and a route trial at
0.35/0.15 finished no more nets. The catch pad stays 0.40 because the hole rule, not the ring,
sets the lanes: a track edge must stay 0.30 from a via's centre either way (ring 0.20 + 0.10
clearance = hole 0.10 + 0.20 hole to track), so a smaller ring buys no routing and costs ring.

It takes the board's nets as they are and refuses a wrong one. The plan was drawn for one pin
allocation, so PINS below is that allocation, and a pad that differs stops the run. --netlist
also checks the whole board against a netlist; --set-nets does that and first brings U11's pads
up to it, in the same single write. The netlist must match PINS.

It refuses, with nothing written, if:
  * the file it would write is open in KiCad (lock file), unless kicad_live.py is handling that
    (KICAD_LIVE_EDIT=1)
  * the file it would write sits in the live PCB folder and KICAD_LIVE_EDIT is not set
  * U11 is missing, flipped, turned, not Crown's LGA-78, or not where the plan was drawn. Small
    moves are --u11-moved: the plan then follows the pads and every clearance is checked again
  * U11 has no antenna keep-out on all four copper layers
  * a U11 pad's net is not the one in PINS. Without --set-nets that is the whole check
  * with either netlist option: the netlist differs from PINS; a part is missing, extra or on
    another footprint (NT1 may be absent, BACK_ART footprints may be extra); or a pad outside U11
    differs from it. With --set-nets: a pad that must change already has copper on it
  * any part of the plan does not land: via, tie or stub. There is no partial install
  * a via stands at a planned spot with another size or net, or the old gap vias are still here
  * a via would come within 0.20 of other-net copper by its hole on any layer, 0.10 by its ring,
    0.25 of another hole, or 0.10 of the keep-out line
  * after the changes, any footprint moved, any pad outside U11 changed, or the saved file does
    not read back as written

Idempotent, and one shot. When the plan lands the board's property BC_EYE_VIAS records it. From
then on a planned item that is missing was taken off by hand and is left off, so the owner's
edits survive a rerun; --reapply puts them back. A run with nothing to do writes nothing, so the
file keeps its hash and its modified time.

It never touches project files. It warns if the .kicad_dru beside the board allows less than 0.2.

The file is written once, at the end, from a working copy in a fresh temp folder. Every pcbnew
wrapper stays referenced until exit and the process leaves through os._exit, so collection order
cannot corrupt SWIG's type table on KiCad 10. Temp folders stay behind in the system temp area,
since nothing here deletes files.
"""
from __future__ import annotations

import argparse
import hashlib
import math
import os
import re
import shutil
import sys
import tempfile
import time

import pcbnew

OX, OY = 170.0, 20.0        # board position of the local origin
U11_FPID = "Crown:Insight_ISP1807-LR_LGA-78_8x8mm"
U11_XY = (39.625, 5.2998)   # local, U11's anchor on the save the plan was drawn on
U11_ROT = 180.0
U11_PADS = 78
POS_TOL = 0.005

VIA_D, VIA_H = 0.40, 0.20
CLR = 0.10                  # copper to copper near U11, the .kicad_dru rule
HOLE_CLR = 0.20             # via hole to other-net copper, any layer, JLC
HOLE_TO_HOLE = 0.25         # .kicad_pro min_hole_to_hole; JLC lists 0.2
KEEPOUT_GAP = 0.10          # via ring to the antenna keep-out line, on every layer
TIE_W, STUB_W = 0.20, 0.10
SAME = 0.05                 # within this an existing via or stub counts as the planned one
MARK = "BC_EYE_VIAS"
PLAN_ID = "v2"              # goes in the record; a new plan is a new id
LIVE_DIR = "/Users/kai/Documents/SideProjects/Gizmo/PCB/"   # compared as text, never opened
MAY_BE_ABSENT = {"NT1"}     # the only join of the grounds; the owner may place it last
ART_PREFIX = "BACK_ART"     # hardware/electronics/art/import_art.py adds these; they are not in crown.net

# The pin allocation this plan is for: gpio_alloc.json of 2026-11-02. A pad not listed has no net.
PINS = {
    "1": "GND_EEG", "7": "GND_EEG", "8": "USB_DP", "10": "USB_DN", "11": "QSPI_IO1",
    "12": "VBUS_MCU", "13": "NRESET", "14": "GND_EEG", "15": "QSPI_IO0", "16": "GND_EEG",
    "17": "QSPI_IO2", "18": "GND_EEG", "20": "MCU_RF", "21": "GND_EEG", "22": "MCU_RF",
    "23": "GND_EEG", "24": "GND_EEG", "25": "GND_EEG", "26": "3V3_MCU", "27": "QSPI_CS",
    "28": "SWDIO", "29": "ADS_SCLK", "30": "SWCLK", "31": "GND_EEG", "32": "EPD_MOSI",
    "33": "ADS_MOSI", "34": "EPD_SCK", "35": "VBUS_SENSE", "36": "EPD_CS", "37": "I2C_SDA",
    "38": "BRK_P0_03", "39": "I2C_SCL", "40": "BRK_P0_02", "41": "EPD_DC", "42": "EPD_RST",
    "44": "EPD_BUSY", "45": "QSPI_SCK", "46": "ACT_EN", "47": "QSPI_IO3", "48": "PWM_OE",
    "49": "ADS_RESET", "50": "ADS_PWDN", "53": "ACC_INT1", "57": "ADS_MISO", "58": "ADS_DRDY",
    "59": "ADS_CS", "60": "ADS_START",
}

# Rows, north to south: A y=5.50 against the keep-out line at 5.30, B 6.15, C 6.925, D 7.575,
# E 8.35, F 9.00. Pads are 0.40 square at 0.65 pitch, so a via at a pad's centre sits inside it
# and a neighbouring pad is 0.35 from the hole. Adjacent vias leave no lane at the hole rule, so
# lanes come from where there is no via: the spare pads, and pads 21 and 23.
ROW_A = 0.10        # row A south of centre: ring 0.10 off the keep-out, hole just inside the pad
EAST = 0.10         # vias 8 and 10 east of centre: this and the shift of via 11 are VBUS_MCU's lane
# name: (pad, dx, dy). Offsets from the pad's centre. The hole stays inside its pad.
PLAN = {
    # row A signals
    "V8": ("8", EAST, ROW_A), "V10": ("10", EAST, ROW_A), "V12": ("12", 0.0, ROW_A),
    # row A and corner grounds
    "G14": ("14", 0.0, ROW_A), "G16": ("16", 0.0, ROW_A), "G18": ("18", 0.0, ROW_A),
    "G24": ("24", 0.0, ROW_A), "G25": ("25", 0.0, -0.10), "G7": ("7", 0.0, -0.10),
    # corner pads are 0.80, so these two can stand aside for the lanes south of the module.
    # G31's B.Cu ring laps NT1 pad 1, on the same net, which ties that pad to the module's ground
    "G1": ("1", 0.125, 0.0), "G31": ("31", -0.175, -0.15),
    # row B
    "V11": ("11", 0.0, 0.10), "V13": ("13", 0.0, 0.0), "V15": ("15", 0.0, 0.0),
    "V17": ("17", 0.0, 0.0),
    # row C
    "V27": ("27", 0.0, 0.0), "V57": ("57", 0.0, 0.0), "V58": ("58", 0.0, 0.0),
    "V59": ("59", 0.0, 0.0), "V60": ("60", 0.0, 0.0),
    # row D
    "V29": ("29", 0.0, 0.0), "V49": ("49", 0.0, 0.0), "V50": ("50", 0.0, 0.0),
    "V53": ("53", 0.0, 0.0),
    # row E
    "V35": ("35", 0.0, 0.0), "V37": ("37", 0.0, 0.0), "V39": ("39", 0.0, 0.0),
    "V41": ("41", 0.0, 0.0), "V45": ("45", 0.0, 0.0),
}
# F.Cu ties between ground pads, pad centre to pad centre. 21 and 23 get no via of their own, as
# on the Main Board: a via there would close the B.Cu pocket the row B and C nets leave through.
TIES = [("14", "16"), ("16", "18"), ("21", "23"), ("23", "24"), ("24", "25")]
# Interior pads that leave on F.Cu and need no via. pad: points after the pad's centre, offsets
# from it. Each passes a gap of exactly 0.30, so the stub is drawn here and locked.
STUBS = {
    "33": [(-0.40, -0.10), (-1.775, -0.10), (-1.775, 1.35)],  # west under pad 30, then south
    "47": [(0.675, 0.0), (0.675, 1.35)],                      # south between pads 48 and 1
}
# Pads that need nothing here: the outer ring leaves on F.Cu, and pads 20 and 22 only need the
# copper bridge between them, which is a routing job.
DIRECT = {"26", "28", "30", "32", "34", "36", "38", "40", "42", "44", "46", "48"}
BRIDGE = {"20", "22"}

# >>> NO-FLASH EDIT, 2026-11-02. Keep this block on any recopy of this file. ----------------------
# U12, R81 and the QSPI nets are gone, so these U11 pads are spare: no net, no via, no stub.
# Everything else stays exactly where the plan drew it.
NO_FLASH_SPARE = ("11", "15", "17", "27", "45", "47")
for _pad in NO_FLASH_SPARE:
    PINS.pop(_pad, None)
    STUBS.pop(_pad, None)
PLAN = {_k: _v for _k, _v in PLAN.items() if _v[0] not in NO_FLASH_SPARE}
PLAN_ID = "v3"              # not the v2 of the block above: that record carried the QSPI vias
# <<< END NO-FLASH EDIT ---------------------------------------------------------------------------

KEEP = []       # every wrapper, until exit


class Refused(Exception):
    """Something on this save makes the change unsafe. Nothing has been written."""


def hold(x):
    KEEP.append(x)
    return x


def mm(v):
    return pcbnew.ToMM(v)


def local(p):
    return mm(p.x) - OX, mm(p.y) - OY


def xy(p):
    return mm(p.x), mm(p.y)


def nm_vec(x, y):
    return pcbnew.VECTOR2I(round(x * 1e6), round(y * 1e6))      # FromMM truncates


def digest(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:12]


# ---------------------------------------------------------------- geometry

def pad_rect(pad):
    b = pad.GetBoundingBox()
    return mm(b.GetLeft()), mm(b.GetTop()), mm(b.GetRight()), mm(b.GetBottom())


def rect_dist(x, y, r):
    return math.hypot(max(r[0] - x, 0, x - r[2]), max(r[1] - y, 0, y - r[3]))


def seg_dist(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)


def seg_seg(a, b, c, d):
    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    if cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0:
        return 0.0
    return min(seg_dist(*a, c, d), seg_dist(*b, c, d), seg_dist(*c, a, b), seg_dist(*d, a, b))


def seg_rect(a, b, r):
    n = max(2, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.005) + 1)
    return min(rect_dist(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, r) for i in range(n + 1))


def poly_dist(x, y, poly):
    hit, d = False, 1e9
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        d = min(d, seg_dist(x, y, a, b))
        if (a[1] > y) != (b[1] > y) and x < a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
            hit = not hit
    return -d if hit else d


def keepouts(board, u):
    """Polygons no via may enter. U11 must carry its own, on all four copper layers."""
    def polys(zones):
        out = []
        for z in map(hold, zones):
            if z.GetIsRuleArea() and z.GetDoNotAllowVias():
                o = hold(z.Outline())
                out.append((z, [xy(o.CVertex(i)) for i in range(o.TotalVertices())]))
        return out
    mine = polys(u.Zones())
    if not mine:
        raise Refused("U11 carries no antenna keep-out rule area on this save")
    needed = {pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu}
    for z, _ in mine:
        have = set(hold(z.GetLayerSet()).Seq())
        if not needed <= have:
            raise Refused("U11's antenna keep-out does not cover all four copper layers")
    return [p for _, p in mine + polys(board.Zones())]


class Copper:
    """Everything new copper must clear, in board mm."""

    def __init__(self, board):
        self.pads, self.segs, self.vias = [], [], []
        for fp in map(hold, board.GetFootprints()):
            for p in map(hold, fp.Pads()):
                self.pads.append(dict(ref=fp.GetReference(), n=p.GetNumber(), net=p.GetNetCode(), rect=pad_rect(p),
                                      f=p.IsOnLayer(pcbnew.F_Cu), drill=mm(p.GetDrillSizeX()), xy=xy(p.GetPosition())))
        for t in map(hold, board.GetTracks()):
            if t.GetClass() == "PCB_VIA":
                self.vias.append(dict(xy=xy(t.GetPosition()), net=t.GetNetCode(), r=mm(t.GetWidth(pcbnew.F_Cu)) / 2,
                                      h=mm(t.GetDrillValue()) / 2))
            else:
                self.segs.append(dict(a=xy(t.GetStart()), b=xy(t.GetEnd()), net=t.GetNetCode(), w=mm(t.GetWidth()),
                                      layer=t.GetLayer()))

    def via_problem(self, x, y, net):
        r, h = VIA_D / 2, VIA_H / 2
        need = max(r + CLR, h + HOLE_CLR) - 1e-4
        for p in self.pads:
            d = rect_dist(x, y, p["rect"])
            if (p["net"] != net or p["net"] == 0) and d < need:
                return f"{p['ref']}.{p['n']} is {d:.3f} from the via centre, needs {need:.3f}"
            if p["drill"] > 0:
                dd = math.hypot(x - p["xy"][0], y - p["xy"][1]) - p["drill"] / 2 - h
                if dd < HOLE_TO_HOLE - 1e-4:
                    return f"{p['ref']}.{p['n']} hole is {dd:.3f} away"
        for s in self.segs:
            if s["net"] != net:
                d = seg_dist(x, y, s["a"], s["b"]) - s["w"] / 2
                if d < need:
                    return f"a track on another net is {d:.3f} from the via centre, needs {need:.3f}"
        for v in self.vias:
            d = math.hypot(x - v["xy"][0], y - v["xy"][1])
            if d - v["h"] - h < HOLE_TO_HOLE - 1e-4:
                return f"via at {show(v['xy'])} hole is {d - v['h'] - h:.3f} away"
            if v["net"] != net and d - v["r"] - r < CLR - 1e-4:
                return f"via at {show(v['xy'])} is {d - v['r'] - r:.3f} away"
        return None

    def track_problem(self, a, b, w, net):
        for p in self.pads:
            if p["f"] and (p["net"] != net or p["net"] == 0):
                d = seg_rect(a, b, p["rect"]) - w / 2
                if d < CLR - 1e-4:
                    return f"{p['ref']}.{p['n']} is {d:.3f} from it"
        for s in self.segs:
            if s["layer"] == pcbnew.F_Cu and s["net"] != net:
                if seg_seg(a, b, s["a"], s["b"]) - w / 2 - s["w"] / 2 < CLR - 1e-4:
                    return "a track on another net is too close"
        for v in self.vias:
            if v["net"] != net:
                d = seg_dist(*v["xy"], a, b) - w / 2
                if d < max(v["r"] + CLR, v["h"] + HOLE_CLR) - 1e-4:
                    return f"via at {show(v['xy'])} is too close"
        return None

    def find_via(self, x, y):
        return [v for v in self.vias if math.hypot(x - v["xy"][0], y - v["xy"][1]) < SAME]

    def has_track(self, a, b, net):
        for s in self.segs:
            if s["net"] == net and s["layer"] == pcbnew.F_Cu:
                if (math.dist(a, s["a"]) < SAME and math.dist(b, s["b"]) < SAME) or \
                        (math.dist(a, s["b"]) < SAME and math.dist(b, s["a"]) < SAME):
                    return True
        return False


def show(p):
    return f"({p[0] - OX:.3f}, {p[1] - OY:.3f})"


# ---------------------------------------------------------------- crown.net

def read_netlist(path):
    """({ref: footprint}, {(ref, pad): net}) from a KiCad E netlist."""
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        raise Refused(f"cannot read {path}: {e}")
    comps = dict(re.findall(r'\(comp \(ref "([^"]+)"\).*?\(footprint "([^"]*)"\)', text))
    nodes = {}
    for m in re.finditer(r'\(net \(code "?\d+"?\) \(name "((?:[^"\\]|\\.)*)"\)(.*?)(?=\(net \(code|\Z)', text, re.S):
        for ref, pin in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(2)):
            nodes[(ref, pin)] = m.group(1)
    if not comps or not nodes:
        raise Refused(f"{path} has no components or no nets")
    return comps, nodes


def check_netlist(board, comps, nodes):
    """The board must be this netlist's board, apart from U11's pad nets, which are checked next."""
    plan_pins = {p: n for (r, p), n in nodes.items() if r == "U11"}
    if plan_pins != PINS:
        odd = sorted(set(plan_pins.items()) ^ set(PINS.items()), key=lambda t: int(t[0]))
        raise Refused("this netlist is not the pin allocation the plan was drawn for: "
                      + ", ".join(f"{p} {n}" for p, n in odd[:10]))
    fps = {f.GetReference(): f for f in map(hold, board.GetFootprints())}
    wrong = []
    missing = sorted(set(comps) - set(fps) - MAY_BE_ABSENT)
    if missing:
        wrong.append("in the netlist, not on the board: " + ", ".join(missing))
    extra = sorted(r for r, f in fps.items() if r not in comps
                   and not f.GetFPIDAsString().split(":")[-1].startswith(ART_PREFIX))
    if extra:
        wrong.append("on the board, not in the netlist: " + ", ".join(extra))
    for ref, want in sorted(comps.items()):
        if ref in fps and fps[ref].GetFPIDAsString() != want:
            wrong.append(f"{ref} is {fps[ref].GetFPIDAsString()}, the netlist says {want}")
    drift = []
    seen = set()
    for ref, f in sorted(fps.items()):
        if ref not in comps:
            continue
        for p in map(hold, f.Pads()):
            if not p.GetNumber():
                continue
            seen.add((ref, p.GetNumber()))
            want = nodes.get((ref, p.GetNumber()), "")
            if ref != "U11" and p.GetNetname() != want:
                drift.append(f"{ref}.{p.GetNumber()} is {p.GetNetname()!r}, the netlist says {want!r}")
    if drift:
        wrong.append(f"{len(drift)} pad(s) outside U11 differ from the netlist, which is a netlist import, not "
                     "this step: " + "; ".join(drift[:8]))
    absent = sorted(f"{r}.{p}" for r, p in nodes if r in fps and (r, p) not in seen)
    if absent:
        wrong.append("the netlist uses pads that are not on the footprint: " + ", ".join(absent[:8]))
    if wrong:
        raise Refused("this board does not match the netlist:\n  " + "\n  ".join(wrong))


def set_nets(board, pads):
    """Bring U11's pads to PINS, already checked against the netlist. Returns [(pad, old, new)]."""
    todo = [(n, p, p.GetNetname(), PINS.get(n, "")) for n, p in pads.items() if p.GetNetname() != PINS.get(n, "")]
    live = []
    for n, p, have, _ in todo:
        r = pad_rect(p)
        for t in map(hold, board.GetTracks()):
            ends = [t.GetPosition()] if t.GetClass() == "PCB_VIA" else [t.GetStart(), t.GetEnd()]
            if t.IsOnLayer(pcbnew.F_Cu) and any(rect_dist(mm(q.x), mm(q.y), r) == 0 for q in ends):
                live.append(f"{n} ({have})")
                break
    if live:
        raise Refused("U11 pads that must change already have copper on them: " + ", ".join(live))
    for n, p, have, want in todo:
        if want:
            net = board.FindNet(want)
            if net is None:
                net = pcbnew.NETINFO_ITEM(board, want)
                board.Add(net)
            p.SetNet(hold(net))
        else:
            p.SetNetCode(0)
    return [(n, have, want) for n, _, have, want in todo]


# ---------------------------------------------------------------- the board

def check_u11(board, a):
    """U11 itself: the plan and its exit proof hold for this part, this way up, on this spot."""
    u = board.FindFootprintByReference("U11")
    if u is None:
        raise Refused("no U11 on this board")
    hold(u)
    if u.GetFPIDAsString() != U11_FPID:
        raise Refused(f"U11 is {u.GetFPIDAsString()}, expected {U11_FPID}")
    if u.GetLayer() != pcbnew.F_Cu:
        raise Refused("U11 is on the back")
    if abs((u.GetOrientationDegrees() - U11_ROT + 180.0) % 360.0 - 180.0) > 0.01:
        raise Refused(f"U11 is at {u.GetOrientationDegrees()} degrees, the plan is for {U11_ROT}")
    pads = {p.GetNumber(): p for p in map(hold, u.Pads())}
    if len(pads) != U11_PADS:
        raise Refused(f"U11 has {len(pads)} distinct pad numbers, expected {U11_PADS}")
    x, y = local(u.GetPosition())
    off = math.hypot(x - U11_XY[0], y - U11_XY[1])
    if off > POS_TOL and not a.u11_moved:
        raise Refused(f"U11 is {off:.3f} from where the plan was drawn, at ({x:.3f}, {y:.3f}). "
                      "The lanes hold for that spot: check them, then use --u11-moved")
    return u, pads


def check_pins(pads):
    wrong = [f"pad {n} is on {p.GetNetname() or '(no net)'}, the plan says {PINS.get(n) or '(no net)'}"
             for n, p in sorted(pads.items(), key=lambda t: int(t[0])) if p.GetNetname() != PINS.get(n, "")]
    if wrong:
        raise Refused(f"{len(wrong)} U11 pad(s) are on the wrong net: " + "; ".join(wrong[:8])
                      + (" ..." if len(wrong) > 8 else "") + ". Import the netlist or use --set-nets")


def check_coverage():
    """The plan must reach every pad with a net: a hole here is a bug in the plan."""
    reached = {pad for pad, _, _ in PLAN.values()} | set(STUBS) | DIRECT | BRIDGE
    reached |= {p for pair in TIES for p in pair}
    gaps = sorted(set(PINS) - reached, key=int)
    if gaps:
        raise Refused("the plan does not reach pads " + ", ".join(gaps))


def old_fanout(board, u, cu):
    """The 0.3/0.15 gap vias of the earlier plan: they sit inside the courtyard, between pads."""
    box = hold(u.GetBoundingBox(False))
    old = [v for v in cu.vias if v["h"] * 2 < VIA_H - 1e-4
           and mm(box.GetLeft()) <= v["xy"][0] <= mm(box.GetRight()) and mm(box.GetTop()) <= v["xy"][1] <= mm(box.GetBottom())]
    if old:
        raise Refused(f"{len(old)} smaller via(s) already sit under U11, the first at {show(old[0]['xy'])}: "
                      "that is the old gap-via fan-out. Take it off first")


def add_via(board, cu, x, y, net):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(nm_vec(x, y))
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(VIA_D))
    v.SetDrill(pcbnew.FromMM(VIA_H))
    v.SetNet(net)
    v.SetLocked(True)
    board.Add(v)
    hold(v)
    cu.vias.append(dict(xy=(x, y), net=net.GetNetCode(), r=VIA_D / 2, h=VIA_H / 2))


def add_track(board, cu, a, b, w, net):
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(nm_vec(*a))
    t.SetEnd(nm_vec(*b))
    t.SetWidth(pcbnew.FromMM(w))
    t.SetLayer(pcbnew.F_Cu)
    t.SetNet(net)
    t.SetLocked(True)
    board.Add(t)
    hold(t)
    cu.segs.append(dict(a=a, b=b, net=net.GetNetCode(), w=w, layer=pcbnew.F_Cu))


def lay_plan(board, u, pads, recorded_plan, report):
    """Work out and add what is missing. Returns (added vias, added tracks, left off by hand)."""
    ko = keepouts(board, u)
    cu = Copper(board)
    old_fanout(board, u, cu)
    new_vias, new_tracks, off, blocked, rows = 0, 0, [], [], []

    for name, (anchor, dx, dy) in PLAN.items():
        pad = pads[anchor]
        code = pad.GetNetCode()
        x, y = xy(pad.GetPosition())
        x, y = x + dx, y + dy
        here = cu.find_via(x, y)
        if here:
            v = here[0]
            if v["net"] != code:
                raise Refused(f"{name}: a via on another net stands at {show((x, y))}")
            if abs(v["r"] * 2 - VIA_D) > 1e-3 or abs(v["h"] * 2 - VIA_H) > 1e-3:
                raise Refused(f"{name}: the via at {show((x, y))} is {v['r'] * 2:.2f}/{v['h'] * 2:.2f}, "
                              f"the plan says {VIA_D:.2f}/{VIA_H:.2f}")
            rows.append((name, anchor, pad.GetNetname(), x, y, "there"))
            continue
        if recorded_plan:
            off.append(name)
            rows.append((name, anchor, pad.GetNetname(), x, y, "off by hand, left off"))
            continue
        gap = min(poly_dist(x, y, k) for k in ko) - VIA_D / 2
        why = None
        if gap < KEEPOUT_GAP - 1e-4:
            why = f"its ring would be {gap:.3f} from the keep-out"
        else:
            why = cu.via_problem(x, y, code)
        if why:
            blocked.append(f"{name} at {show((x, y))}: {why}")
            continue
        add_via(board, cu, x, y, hold(pad.GetNet()))
        new_vias += 1
        rows.append((name, anchor, pad.GetNetname(), x, y, "added"))

    def want_track(a, b, w, pad, tag):
        nonlocal new_tracks
        code = pad.GetNetCode()
        if cu.has_track(a, b, code):
            return
        if recorded_plan:
            off.append(tag)
            return
        for k in ko:
            for q in (a, b):
                if poly_dist(*q, k) - w / 2 < -1e-4:
                    blocked.append(f"{tag} enters the keep-out")
                    return
        why = cu.track_problem(a, b, w, code)
        if why:
            blocked.append(f"{tag}: {why}")
            return
        add_track(board, cu, a, b, w, hold(pad.GetNet()))
        new_tracks += 1

    for p, q in TIES:
        want_track(xy(pads[p].GetPosition()), xy(pads[q].GetPosition()), TIE_W, pads[p], f"tie {p}-{q}")
    for p, pts in STUBS.items():
        o = xy(pads[p].GetPosition())
        way = [o] + [(o[0] + dx, o[1] + dy) for dx, dy in pts]
        for i, (a, b) in enumerate(zip(way, way[1:])):
            want_track(a, b, STUB_W, pads[p], f"stub {p}.{i}")

    if blocked:
        raise Refused(f"the plan did not land whole, {len(blocked)} item(s) blocked: " + "; ".join(blocked))
    if report:
        for name, anchor, net, x, y, state in rows:
            print(f"{name:4} pad {anchor:3} {net:11} ({x - OX:7.3f}, {y - OY:6.3f}) {state}")
    return new_vias, new_tracks, off


def placement(board):
    out = {}
    for f in map(hold, board.GetFootprints()):
        q = f.GetPosition()
        nets = tuple((p.GetNumber(), p.GetNetname()) for p in map(hold, f.Pads()))
        out[f.GetReference()] = (q.x, q.y, round(f.GetOrientationDegrees(), 4), f.GetLayer(), f.GetValue(), nets)
    return out


def count_items(board):
    vias = sum(1 for t in map(hold, board.GetTracks()) if t.GetClass() == "PCB_VIA")
    return vias, len(board.GetTracks()) - vias, len(board.Zones()), len(board.GetDrawings())


def recorded(board):
    for k, v in hold(board.GetProperties()).items():
        if str(k) == MARK:
            return str(v)
    return ""


def record(board):
    props = hold(pcbnew.MAP_STRING_STRING())
    for k, v in hold(board.GetProperties()).items():
        props[str(k)] = str(v)
    props[MARK] = f"{PLAN_ID} vias {len(PLAN)} ties {len(TIES)} stubs {len(STUBS)}"
    board.SetProperties(props)


def warn_rules(path):
    """A rule file left at the old hole clearance would pass DRC on copper JLC will not accept."""
    dru = os.path.splitext(path)[0] + ".kicad_dru"
    if not os.path.isfile(dru):
        return
    with open(dru, encoding="utf-8") as f:
        low = [float(v) for v in re.findall(r"hole_clearance \(min ([0-9.]+)mm\)", f.read())]
    if low and min(low) < HOLE_CLR - 1e-6:
        print(f"WARNING {os.path.basename(dru)} allows {min(low)} hole clearance; JLC needs {HOLE_CLR}. Not changed here")


def process_flags(board):
    ds = hold(board.GetDesignSettings())
    return bool(ds.m_FillVias), bool(ds.m_CapVias)


def open_copy(path):
    """Load through a fresh temp folder: pcbnew caches a project per path."""
    folder = tempfile.mkdtemp(prefix="bc_eye_vias_")
    src, name = os.path.split(path)
    stem = os.path.splitext(name)[0]
    for f in (stem + ".kicad_pcb", stem + ".kicad_pro", stem + ".kicad_dru", "fp-lib-table"):
        if os.path.exists(os.path.join(src, f)):
            shutil.copyfile(os.path.join(src, f), os.path.join(folder, f))
    work = os.path.join(folder, name)
    return hold(pcbnew.LoadBoard(work)), work


def run(a):
    path = os.path.realpath(a.board)
    target = os.path.realpath(a.out) if a.out else path
    folder, name = os.path.split(path)
    live = os.environ.get("KICAD_LIVE_EDIT") == "1"
    if not name.endswith(".kicad_pcb") or not os.path.isfile(path):
        raise Refused(f"{path} is not a board file")
    if target.startswith(LIVE_DIR) and not a.dry_run and not live:
        raise Refused("that is the live project folder: copy the board out, or use kicad_live.py run")
    lock = os.path.join(os.path.dirname(target), "~" + os.path.basename(target) + ".lck")
    if os.path.exists(lock) and not a.dry_run and not live:
        raise Refused(f"{os.path.basename(target)} is open in KiCad (lock file present). "
                      "Use --out, or kicad_live.py run")
    print(f"board {digest(path)}")
    check_coverage()
    warn_rules(path)

    board, work = open_copy(path)
    start, start_n = placement(board), count_items(board)
    u, pads = check_u11(board, a)

    nets = []
    netlist = a.set_nets or a.netlist
    if netlist:
        check_netlist(board, *read_netlist(netlist))
        print(f"netlist {digest(netlist)} matches this board and the plan's pins")
    if a.set_nets:
        nets = set_nets(board, pads)
        print(f"nets {len(nets)} U11 pad(s) changed")
        for n, old, new in sorted(nets, key=lambda t: int(t[0])):
            print(f"     pad {n:3} {old or '(none)':11} -> {new or '(none)'}")
    check_pins(pads)

    mark = recorded(board)
    if mark and not mark.startswith(PLAN_ID + " "):
        raise Refused(f"this board carries another fan-out plan: {MARK} = {mark}")
    add_v, add_t, off = lay_plan(board, u, pads, bool(mark) and not a.reapply, a.report)
    for what in off:
        print(f"left off, taken off by hand: {what}")
    filled, capped = process_flags(board)
    flags_change = not (filled and capped)
    ds = hold(board.GetDesignSettings())
    ds.m_FillVias = True
    ds.m_CapVias = True

    now, now_n = placement(board), count_items(board)
    strays = sorted(r for r in start if now.get(r) != start[r] and r != "U11")
    u_was, u_now = start.get("U11"), now.get("U11")
    if strays or set(start) != set(now) or u_was[:5] != u_now[:5]:
        raise Refused(f"something else changed: {strays or 'U11 or the footprint list'}")
    if now_n != (start_n[0] + add_v, start_n[1] + add_t, start_n[2], start_n[3]):
        raise Refused("the item counts are not what this run added")
    check_pins(pads)

    in_plan = len(PLAN) - sum(1 for o in off if o in PLAN)
    print(f"plan {len(PLAN)} vias {VIA_D:.2f}/{VIA_H:.2f}, {in_plan} on the board after this run; "
          f"added {add_v} via(s), {add_t} F.Cu track(s)"
          + ("; filling and capping set" if flags_change else ""))
    if any(z.IsFilled() and not z.GetIsRuleArea() for z in map(hold, board.Zones())) and (add_v or add_t):
        print("REMINDER zones are filled: refill them before DRC or gerbers")

    new_mark = not mark
    if not (nets or add_v or add_t or flags_change or new_mark):
        print("nothing to do, nothing written")
        return 0
    if a.dry_run:
        print("dry run, nothing written")
        return 0

    record(board)
    if not pcbnew.SaveBoard(work, board, True):
        raise Refused("pcbnew could not save the working copy")

    # Read the saved file back through another fresh folder before it replaces anything.
    again = tempfile.mkdtemp(prefix="bc_eye_vias_check_")
    check_path = os.path.join(again, name)
    shutil.copyfile(work, check_path)
    check = hold(pcbnew.LoadBoard(check_path))
    if placement(check) != now or count_items(check) != now_n or not recorded(check).startswith(PLAN_ID) \
            or process_flags(check) != (True, True):
        raise Refused("the saved copy does not read back as written")

    if target == path and not a.no_backup:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        shutil.copyfile(path, os.path.join(folder, f"{os.path.splitext(name)[0]}.before-vias-{stamp}.kicad_pcb"))
    side = target + ".apply-vias-tmp"
    shutil.copyfile(work, side)
    os.replace(side, target)
    print(f"saved {target}  {digest(target)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("board")
    how = ap.add_mutually_exclusive_group()
    how.add_argument("--netlist", metavar="NETLIST", help="check the whole board against this netlist; it must match PINS")
    how.add_argument("--set-nets", metavar="NETLIST", help="the same, and first bring U11's pads up to it")
    ap.add_argument("--out", help="write here instead of over BOARD")
    ap.add_argument("--dry-run", action="store_true", help="report only, write nothing")
    ap.add_argument("--no-backup", action="store_true")
    ap.add_argument("--reapply", action="store_true", help="put back planned items taken off by hand")
    ap.add_argument("--u11-moved", action="store_true", help="accept U11 off its drawn spot; the plan follows the pads")
    ap.add_argument("--report", action="store_true", help="list every via and where it landed")
    a = ap.parse_args()
    try:
        return run(a)
    except Refused as e:
        print(f"refused, nothing written: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)
