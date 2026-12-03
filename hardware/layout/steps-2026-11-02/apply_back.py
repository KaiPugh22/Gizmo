#!/usr/bin/env python3
"""BC-EYE back side: move the six test pads into one row and rebuild the back labels.

Run it with KiCad's own Python:

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 \
        apply_back.py BOARD.kicad_pcb [--out OTHER.kicad_pcb] [--dry-run] [--no-backup]
                      [--labels-only] [--relabel] [--reapply] [--tp1 X,Y --tp-step DX,DY] [--purge]

Coordinates are local mm: board position (170, 20) is the origin.

What it does, all with pcbnew:

  * TP1-TP5 and TP10 go in one straight row at 2.54 mm pitch, in pad order, at the spot in
    TP_ORIGIN and TP_STEP. The row no longer hangs off J5, so a header moving does not drag it.
  * each test pad loses its stock silk ring, and its courtyard shrinks from r 1.5 to r 1.2.
    Both are board-level edits. A 3 mm courtyard cannot sit on a 2.54 mm pitch, and the ring
    (r 1.2) nearly touches its neighbour. "Update Footprints from Library" undoes both.
  * the old board-level back texts come off B.SilkS, and small labels go in narrow strips
    beside J6, J18, J22, J24, J5 and the pad row: pin 1 and the pin names. Each label comes
    from the net on its pad, so it stays right if a pin is reassigned. Text is 1.0 mm tall
    with a 0.15 mm stroke, JLC's minimum, and only drops below that for a strip that cannot
    hold it, which the run says out loud.

Rerun it whenever a header moves, in KiCad or not. It never refuses because a header moved:
  * each header has its own group, BACK_LABELS <ref>, and a fingerprint of its pads in the
    board property BC_EYE_BACK. Only a header whose pads moved or changed net is rebuilt. The
    others are left exactly as they are, hand edits included
  * a strip that no longer fits slides labels along it, tries the other side of the header,
    then smaller text. A label with no room anywhere is left out and named in a WARNING. The
    run still goes through
  * a strip must name the row beside it. A side beyond a row with one label for the whole row,
    like J6's GND row, is never used while the header has another side. So moving J6 cannot
    put electrode names beside GND pins: a missing name is better than a wrong one

One shot, so hand edits survive a rerun:
  * the row move is recorded in BC_EYE_BACK. From then on the test pads are the owner's, even
    a pad nudged by 0.1 mm. --reapply moves them again
  * old texts are matched by the item ids recorded from the owner's save, and by their text.
    A new text that says GND is not one of them, and neither is an old one reworded. Every
    text removed is listed with its position. Anything else on B.SilkS stays and is listed;
    --purge removes that too
  * a run with nothing to do writes nothing, so the file keeps its hash and modified time

It refuses, leaving the file alone, if:
  * the file it would write is open in KiCad (lock file), or sits in the live PCB folder, unless
    kicad_live.py is handling that (KICAD_LIVE_EDIT=1). Use --out otherwise
  * a test pad is gone, is on the wrong net, is locked or already has copper on it, or the row
    would land on a pad, hole, track, via or the edge, or off GND_EEG. --labels-only skips the
    row, so the labels can still be done
  * a footprint other than the test pads changed, in memory or on the saved copy read back

Writes B.SilkS, the six test pad footprints and the board property, nothing else, and it never
saves project settings. It writes a dated copy of the board next to it first (--no-backup skips
that). The art footprint BACK_ART, if placed, is not touched. Rerun import_art.py after labels
change, because the art is cut around them.

Label key. J6: BIAS, REF, ORL/ORR the left and right lateral orbital rim, TP10, TP9, AF8,
AF7; the edge row is all GND. J22: WGL/WGR the wings, EY1-EY4 the eye servos. J24: WND CUP SRD
PNT the four stones; Swords is SRD because SWD already means the debug port on J18. J5: DIN,
CLK, CS, DC, RST, BSY the e-ink module's own names. J18: DIO and CLK are SWD, RST is nRESET,
P02 and P03 the spare ports. On a two-row header the line nearest the pads names the row
nearest it, and the second line names the far row. The pad row: GP1-GP4, CLK, PGOOD.
"""
from __future__ import annotations

import argparse
import hashlib
import math
import os
import shutil
import sys
import tempfile
import time

import pcbnew

OX, OY = 170.0, 20.0         # board position of the local origin
PITCH = 2.54                 # test pad row, mm
TP_ROW = ["TP1", "TP2", "TP3", "TP4", "TP5", "TP10"]       # pad order
TP_ORIGIN = (11.45, 11.15)   # TP1 centre, local mm
TP_STEP = (0.0, 1.0)         # the row runs this way from TP1, under U10's west side to U6
TP_NET = {"TP1": "ADS_GPIO1", "TP2": "ADS_GPIO2", "TP3": "ADS_GPIO3", "TP4": "ADS_GPIO4",
          "TP5": "ADS_CLK_TP", "TP10": "PGOOD"}
TP_NAME = {"ADS_GPIO1": "GP1", "ADS_GPIO2": "GP2", "ADS_GPIO3": "GP3", "ADS_GPIO4": "GP4",
           "ADS_CLK_TP": "CLK", "PGOOD": "PGOOD"}
TP_COURTYARD_R = 1.2
TP_EDGE_GAP = 0.5            # pad to board edge
TP_PAD_GAP = 0.2             # pad to other copper
TP_HOLE_GAP = 0.3            # pad to any hole
EEG_GAP = 0.2                # pad to the In1 split, and the split's own gap

# GND_MAIN on In1, local mm: the verified split (placement item 10). GND_EEG is all the rest.
IN1_MAIN = [(46, 15.6), (35.45, 15.6), (35.45, 10.08), (34.15, 10.08), (34.15, 9.6), (32.9, 9.6),
            (32.9, 7.2), (29.7, 7.2), (29.7, 4.9), (20, 4.9), (20, 7.2), (19.35, 7.2), (19.35, 9.55),
            (22.2, 9.55), (22.2, 9.2), (26.1, 9.2), (26.1, 13.35), (25.2, 13.35), (25.2, 16.35),
            (28.1, 16.35), (28.1, 19.6), (23.55, 19.6), (23.55, 19.45), (22.25, 19.45), (22.25, 36),
            (46, 36)]

GROUP = "BACK_LABELS"
MARK = "BC_EYE_BACK"
HEADERS = ["J6", "J18", "J22", "J24", "J5"]
TP_OWNER = "TP"
SIZES = (1.0, 0.95, 0.9, 0.85, 0.8)         # text height, largest first; JLC's minimum is 1.0
TEXT_W, TEXT_T = 0.7, 0.15                  # width kept narrow so three letters fit a 2.54 pitch
PAD_GAP = 0.2                               # pad edge to ink; JLC asks 0.15
LABEL_GAP = 0.1                             # label to label, across the row
WORD_GAP = 0.25                             # along the row, or two labels read as one word
LINE_GAP = 0.15                             # between the lines of a two-row header
EDGE_GAP = 0.3                              # ink to board edge
HOLE_GAP = 0.1                              # ink to any hole, tented or not
NUDGES = tuple(sorted((k * i / 10 for i in range(12) for k in (1, -1)), key=lambda n: (abs(n), -n)))
# NUDGES is how far along its row a label may slide: under half the 2.54 pitch, so it stays
# nearer its own pin than any other.
PUSHES = (0.0, 0.1, 0.2, 0.3)               # a strip's distance from its pads, added to PAD_GAP
LIVE_DIR = "/Users/kai/Documents/SideProjects/Gizmo/PCB/"   # compared as text, never opened

# What a net is called beside its pad. A net not listed gets a short form and a warning.
NET_LABEL = {
    "BIAS_ELECTRODE": "BIAS", "REF_BUS": "REF", "E_LOR_L": "ORL", "E_LOR_R": "ORR",
    "E_TP10": "TP10", "E_TP9": "TP9", "E_AF8": "AF8", "E_AF7": "AF7",
    "GND_EEG": "GND", "GND_MAIN": "GND", "3V3_MCU": "3V3", "VACT": "+5V",
    "SWDIO": "DIO", "SWCLK": "CLK", "NRESET": "RST", "I2C_SDA": "SDA", "I2C_SCL": "SCL",
    "BRK_P0_02": "P02", "BRK_P0_03": "P03",
    "SERVO_WING_L": "WGL", "SERVO_WING_R": "WGR", "SERVO_EYE_1": "EY1", "SERVO_EYE_2": "EY2",
    "SERVO_EYE_3": "EY3", "SERVO_EYE_4": "EY4",
    "STONE_WANDS": "WND", "STONE_CUPS": "CUP", "STONE_SWORDS": "SRD", "STONE_PENTACLES": "PNT",
    "EPD_MOSI": "DIN", "EPD_SCK": "CLK", "EPD_CS": "CS", "EPD_DC": "DC", "EPD_RST": "RST",
    "EPD_BUSY": "BSY",
}
HEADER_NET_LABEL = {("J5", "3V3_MCU"): "VCC"}    # the module's own name for that pin

# netlist.txt section on J22: "check the silk line between the wing and eye pins before power"
DIVIDERS = {"J22": ("5", "7")}

# The 42 back texts on the owner's save: item id, and the text it had.
OLD_TEXTS = {
    "7bfa1be2-2d94-4fe3-8a6e-e5ddee1b3f77": "REF", "f195d3c1-e539-470b-8ce9-2addcbfa22b7": "TP9",
    "612977f9-0100-4bb1-a39e-beaecf26f1d4": "AF8", "bf1b4b16-1c89-4d3e-91b0-1d5561b56676": "AF7",
    "40a242c8-f9d8-4e9b-a551-2f1dd33039a0": "BIAS", "0fcd0ddb-4e45-4080-b888-d1f7142445e5": "TP10",
    "7043d5f9-2772-4291-9977-fe4c1c2a5d85": "LOR-L", "3ed942a9-fca7-4162-8cad-a7502caaf8ea": "LOR-R",
    "2bddc8a5-f10a-446c-a456-321dd92d1d19": "PGOOD", "962d75e5-04ac-4baf-b4e2-00d2d452803a": "GP4",
    "4545190c-b89c-460e-b8fa-b57ae1bc1c73": "MOSI", "216ae742-b5dc-43fb-863b-0dbe81efcee7": "BUSY",
    "c351616c-152d-4aec-98c6-78446fa7c3a1": "CLK", "62e22b33-7f43-4077-8e62-f2d931a1aa52": "3V3",
    "8cb89c17-990c-4582-8fee-62715b5b986b": "GND", "6bf20fd5-cc4e-448c-8bb0-e895e1262642": "SCK",
    "78e15259-8c7c-4c3b-8ab1-bf49243f5cad": "RST", "65b7c8e1-a8d9-48f4-827d-5651f3b0796a": "CS",
    "b7b1a1bd-ce14-4d36-a0cb-1f8935524aaa": "DC", "c90167e8-4f81-4990-bd1b-56c43876cfec": "GP2",
    "dd400b93-9857-4c9e-8557-c82bfcb826c7": "GP1", "60eb7891-e4dd-4147-aa07-af3e013f4295": "GP3",
    "58955595-aa21-4d91-a7c6-40a61795fdf5": "OK RD ER", "68ad0d22-69d0-4173-ae30-8c4872ad5f94": "POWER",
    "3b2a588d-039d-43ec-9000-af7cf51f2302": "J22 SERVOS", "66471592-bfaa-4e4c-ab0c-4fce8417c091": "PIN 1 AT TOP",
    "850d4f9a-2a72-40c2-8081-19d6d2eee771": "GND GND", "e1ea5f67-2b04-4e2f-a29e-77f530178ce4": "EYE1 EYE2",
    "79a8cae3-7202-4641-9b16-c0b403e10a2e": "+5V EYE3", "7ee76440-a224-4188-82c2-8b71e7852395": "DATA",
    "2354ce25-cf24-41ea-b1b3-4b23ca4bdd7c": "LEDS", "1d4ea177-2e6f-4158-8eea-96857f9e92d9": "GND EYE4",
    "696016b3-3f49-4ae3-b9ec-245e4ec414db": "+5V", "90106e09-5ce7-4818-9d87-09a241dedcb9": "GND",
    "3d268c0a-3e33-4e43-b2b7-7205d45dd7e9": "WNGL WNGR", "069afad0-c4a6-4178-80fb-cf1bd8750aa0": "+5V +5V",
    "d2cf72c4-83ef-455b-abca-23bd8cc60368": "P02/P03", "91141350-0f7f-45a9-a577-8f27c6ee36ae": "SDA/SCL",
    "a058ab7a-0858-4a7b-bd0a-0f6fdee15e63": "RST/GND", "5782cede-bb91-4a59-a76e-8aeca3213676": "3V3/GND",
    "9da7727b-e7f8-496a-80a9-79732fb435fd": "DIO/CLK", "03a3e0d3-46d6-4fa4-9aa4-3fbcd7f61ddd": "BC-EYE",
}

GRAVEYARD = []     # every removed item and map stays referenced until exit (KiCad 10 SWIG type table)
mm = pcbnew.ToMM
nm = pcbnew.FromMM


class Refused(Exception):
    """Something on this save makes the change unsafe. Nothing has been written."""


def V(x, y):
    return pcbnew.VECTOR2I(nm(x), nm(y))


def pos(item):
    p = item.GetPosition()
    return mm(p.x), mm(p.y)


def outline_mm(board):
    ps = pcbnew.SHAPE_POLY_SET()
    if not board.GetBoardPolygonOutlines(ps, False) or ps.OutlineCount() < 1:
        raise Refused("the board outline on Edge.Cuts is not closed")
    chain = ps.Outline(0)
    return [(mm(chain.CPoint(i).x), mm(chain.CPoint(i).y)) for i in range(chain.PointCount())]


def point_seg(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)


def inside(px, py, poly):
    hit = False
    for i in range(len(poly)):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % len(poly)]
        if (ay > py) != (by > py) and px < ax + (py - ay) * (bx - ax) / (by - ay):
            hit = not hit
    return hit


def edge_distance(px, py, poly):
    """Distance to the outline, negative outside it."""
    d = min(point_seg(px, py, poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly)))
    return d if inside(px, py, poly) else -d


class Back:
    """Everything a back label or a test pad has to keep clear of."""

    def __init__(self, board, skip=()):
        self.board = board
        self.outline = outline_mm(board)
        self.copper = []      # (ref, pad, net, polygon, box, keep ink off it)
        self.holes = []       # (ref, x, y, r)
        for fp in board.GetFootprints():
            ref = fp.GetReference()
            for p in fp.Pads():
                layers = p.GetLayerSet()
                drill = p.GetDrillSize()
                if drill.x > 0:
                    x, y = pos(p)
                    self.holes.append((ref, x, y, mm(max(drill.x, drill.y)) / 2))
                if ref in skip or not (layers.Contains(pcbnew.B_Cu) or layers.Contains(pcbnew.B_Mask)):
                    continue
                buf = pcbnew.SHAPE_POLY_SET()
                p.TransformShapeToPolygon(buf, pcbnew.B_Cu, 0, nm(0.005), pcbnew.ERROR_OUTSIDE)
                chain = buf.Outline(0)
                poly = [(mm(chain.CPoint(i).x), mm(chain.CPoint(i).y)) for i in range(chain.PointCount())]
                xs, ys = zip(*poly)
                self.copper.append((ref, p.GetNumber(), p.GetNetname(), poly,
                                    (min(xs), min(ys), max(xs), max(ys)),
                                    layers.Contains(pcbnew.B_Mask) or fp.IsNetTie()))
        for t in board.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T:
                x, y = pos(t)
                self.holes.append(("via", x, y, mm(t.GetDrill()) / 2))

    def box_ok(self, box, gap=0.15):
        """True when a label's ink box is clear of bare pads, of every hole and of the edge."""
        x0, y0, x1, y1 = box
        for _, _, _, _, (a, b, c, d), bare in self.copper:
            if bare and x0 < c + gap and a - gap < x1 and y0 < d + gap and b - gap < y1:
                return False
        for _, hx, hy, r in self.holes:
            if math.hypot(max(x0 - hx, 0, hx - x1), max(y0 - hy, 0, hy - y1)) < r + HOLE_GAP:
                return False
        corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        return all(edge_distance(x, y, self.outline) >= EDGE_GAP for x, y in corners)


def centre(board):
    xs, ys = zip(*outline_mm(board))
    return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2


def footprints(board):
    return {f.GetReference(): f for f in board.GetFootprints()}


def numbered_pads(fp):
    """{pad number: (x, y, half size, net)} for a header, numbered pads only."""
    out = {}
    for p in fp.Pads():
        n = p.GetNumber()
        if n:
            x, y = pos(p)
            bb = p.GetBoundingBox()
            out[n] = (x, y, max(mm(bb.GetWidth()), mm(bb.GetHeight())) / 2, p.GetNetname())
    return out


# ---------------------------------------------------------------- the record on the board

def recorded(board):
    """The BC_EYE_BACK property as a dict: "row" and one fingerprint per header."""
    props = board.GetProperties()
    GRAVEYARD.append(props)
    for k, v in props.items():
        if str(k) == MARK:
            return dict(tok.split("=", 1) for tok in str(v).split())
    return {}


def record(board, rec):
    props = pcbnew.MAP_STRING_STRING()
    GRAVEYARD.append(props)
    old = board.GetProperties()
    GRAVEYARD.append(old)
    for k, v in old.items():
        props[str(k)] = str(v)
    props[MARK] = " ".join(f"{k}={rec[k]}" for k in sorted(rec))
    board.SetProperties(props)


# ---------------------------------------------------------------- test pads

def plan_tp_row(board, tp1=None, step=None, force=False):
    """{ref: (x, y)} for each pad centre, board mm. Empty once the row is recorded as in.

    tp1 is TP1's centre in board mm and step a direction, for trying another row.
    """
    missing = [r for r in TP_ROW if r not in footprints(board)]
    if missing:
        raise Refused("missing on this board: " + ", ".join(missing))
    if "row" in recorded(board) and tp1 is None and not force:
        return {}
    x, y = tp1 if tp1 else (TP_ORIGIN[0] + OX, TP_ORIGIN[1] + OY)
    dx, dy = step if step else TP_STEP
    return {r: (x + i * PITCH * dx, y + i * PITCH * dy) for i, r in enumerate(TP_ROW)}


def check_tp_row(board, plan):
    """Raise Refused unless the row is clear of pads, holes, tracks, vias, the edge and GND_MAIN."""
    if not plan:
        return
    fps = footprints(board)
    back = Back(board, skip=TP_ROW)
    main = [(x + OX, y + OY) for x, y in IN1_MAIN]
    for ref, (x, y) in plan.items():
        f = fps[ref]
        pad = f.Pads()[0]
        if math.hypot(pos(pad)[0] - x, pos(pad)[1] - y) < 0.001:
            continue            # already there, routed or not
        if f.IsLocked():
            raise Refused(f"{ref} is locked on this save")
        net = pad.GetNetname()
        if net != TP_NET[ref]:
            raise Refused(f"{ref} is on net {net!r}, expected {TP_NET[ref]}")
        r = mm(pad.GetBoundingBox().GetWidth()) / 2
        if edge_distance(x, y, back.outline) < r + TP_EDGE_GAP:
            raise Refused(f"{ref} would be within {TP_EDGE_GAP} mm of the board edge")
        if inside(x, y, main) or min(point_seg(x, y, main[i], main[(i + 1) % len(main)])
                                     for i in range(len(main))) < r + EEG_GAP - 1e-6:
            raise Refused(f"{ref} would not sit over GND_EEG")
        for oref, onum, onet, poly, _, _ in back.copper:
            d = min(point_seg(x, y, poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly))) - r
            if inside(x, y, poly):
                d = -r
            if d < TP_PAD_GAP:
                raise Refused(f"{ref} would be {d:.2f} mm from {oref} pad {onum}")
        for oref, hx, hy, hr in back.holes:
            if math.hypot(x - hx, y - hy) - r - hr < TP_HOLE_GAP:
                raise Refused(f"{ref} would be too close to the hole in {oref}")
        ox, oy = pos(pad)
        for t in board.GetTracks():
            ends = [(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]
            on_back = t.IsOnLayer(pcbnew.B_Cu)
            half = mm(t.GetWidth(pcbnew.B_Cu) if t.Type() == pcbnew.PCB_VIA_T else t.GetWidth()) / 2
            if t.GetNetname() == net and on_back and point_seg(ox, oy, *ends) < r:
                raise Refused(f"{ref} already has copper on it (net {net}); routed pads are not moved")
            if on_back and point_seg(x, y, *ends) - r - half < TP_PAD_GAP:
                raise Refused(f"{ref} would hit a track or via on {t.GetNetname() or 'no net'}")


def move_tp_row(board, plan):
    """Apply the row and record it. Returns [(ref, x, y)]. An empty plan does nothing."""
    if not plan:
        return []
    fps = footprints(board)
    out = []
    for ref, (x, y) in plan.items():
        f = fps[ref]
        pad = f.Pads()[0]
        px, py = pos(pad)
        f.Move(V(x - px, y - py))
        for g in list(f.GraphicalItems()):
            if g.GetLayer() == pcbnew.B_SilkS and isinstance(g, pcbnew.PCB_SHAPE):
                f.Remove(g)
                GRAVEYARD.append(g)
            elif g.GetLayer() == pcbnew.B_CrtYd and g.GetShape() == pcbnew.SHAPE_T_CIRCLE:
                g.SetRadius(nm(TP_COURTYARD_R))
        out.append((ref, x, y))
    rec = recorded(board)
    rec["row"] = "in"
    record(board, rec)
    return out


# ---------------------------------------------------------------- labels

def make_text(board, s, x, y, ang, h=SIZES[0], w=TEXT_W):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetLayer(pcbnew.B_SilkS)
    t.SetMirrored(True)
    t.SetKeepUpright(False)
    t.SetTextSize(pcbnew.VECTOR2I(nm(w), nm(h)))
    t.SetTextThickness(nm(TEXT_T))
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
    t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    t.SetTextAngleDegrees(ang)
    t.SetPosition(V(x, y))
    return t


def ink_box(t):
    buf = pcbnew.SHAPE_POLY_SET()
    t.TransformTextToPolySet(buf, 0, nm(0.005), pcbnew.ERROR_INSIDE)
    c = buf.BBox()
    return mm(c.GetLeft()), mm(c.GetTop()), mm(c.GetRight()), mm(c.GetBottom())


def ink_length(board, s, h=SIZES[0], w=TEXT_W):
    b = ink_box(make_text(board, s, 0, 0, 0, h, w))
    return b[2] - b[0]


def ink_tall(h):
    return h + TEXT_T


def label_for(ref, net, warn):
    if (ref, net) in HEADER_NET_LABEL:
        return HEADER_NET_LABEL[(ref, net)]
    if net in NET_LABEL:
        return NET_LABEL[net]
    if not net:
        warn.append(f"{ref}: a pad has no net, so it gets no label")
        return ""
    short = net.replace("/", "_").split("_")[-1].upper()[:3]
    warn.append(f"{ref}: net {net} is not in NET_LABEL, labelled {short}")
    return short


def rows_of(pads):
    """Split header pads into rows. Returns (axis, rows): axis 0 means the rows run along x.

    Pads within 1 mm across the row are one row, so a hand-nudged pad stays in its row.
    """
    pts = list(pads.values())
    spread_x = max(p[0] for p in pts) - min(p[0] for p in pts)
    spread_y = max(p[1] for p in pts) - min(p[1] for p in pts)
    axis = 0 if spread_x >= spread_y else 1
    rows = []
    last = None
    for n in sorted(pads, key=lambda k: pads[k][1 - axis]):
        c = pads[n][1 - axis]
        if last is None or c - last > 1.0:
            rows.append([])
        rows[-1].append(n)
        last = c
    return axis, rows


def angle_for(axis):
    """Row along x: 0, reads along the card's long side. Row along y: 270, upright on the card."""
    return 0.0 if axis == 0 else 270.0


def hits(a, taken, axis):
    gx, gy = (WORD_GAP, LABEL_GAP) if axis == 0 else (LABEL_GAP, WORD_GAP)
    return any(a[0] < b[2] + gx and b[0] - gx < a[2] and a[1] < b[3] + gy and b[1] - gy < a[3] for b in taken)


def settle(board, back, items, axis, used, h):
    """Check each label, sliding it along its row if something is in the way.

    Works from one end of the row, then from the other if that leaves a label without a place,
    because a blocked last label can often fit once its neighbour has slid out of the way.
    """
    best = None
    for reverse in (False, True):
        done, boxes, problems = [], [], []
        taken = list(used)
        for it in sorted(items, key=lambda i: (i[1], i[2]), reverse=reverse):
            s, x0, y0, ang = it
            for nudge in NUDGES:
                x, y = (x0 + nudge, y0) if axis == 0 else (x0, y0 + nudge)
                box = ink_box(make_text(board, s, x, y, ang, h))
                if back.box_ok(box) and not hits(box, taken, axis):
                    done.append((s, x, y, ang))
                    boxes.append(box)
                    taken.append(box)
                    break
            else:
                problems.append(s)
        if best is None or len(problems) < len(best[2]):
            best = (done, boxes, problems)
        if not problems:
            break
    return best


def pin_one_mark(board, back, pads, axis, half, items, named, taken, spare, h):
    """A "1" past the end of the row at pin 1, else past pin 1's label, else in the next line,
    else on the far side of the pin."""
    perp = 1 - axis
    pin = pads["1"]
    first = min(p[axis] for p in pads.values())
    d = -1 if pin[axis] <= first + 0.01 else 1
    half_ink = ink_length(board, "1", h) / 2
    spots = [(pin[axis] + d * (half + PAD_GAP + half_ink), pin[perp])]
    for s, x, y, ang in items:
        if s == named.get("1") and abs((x, y)[axis] - pin[axis]) < 0.8:
            spots.append(((x, y)[axis] + d * (ink_length(board, s, h) / 2 + LABEL_GAP + 0.05 + half_ink), (x, y)[perp]))
    spots.append((pin[axis], spare))
    side = 1 if spare > pin[perp] else -1
    spots.append((pin[axis], pin[perp] - side * (half + PAD_GAP + ink_tall(h) / 2)))
    for a, b in spots:
        at = [0.0, 0.0]
        at[axis], at[perp] = a, b
        box = ink_box(make_text(board, "1", at[0], at[1], angle_for(axis), h))
        if back.box_ok(box) and not hits(box, taken, axis):
            return ("1", at[0], at[1], angle_for(axis)), box
    return None


def lay_out_header(board, back, ref, pads, used, warn, tag=None):
    """Labels for one header or pad row. Returns (items, divider, boxes, height).

    items is [(text, x, y, angle)]. Tries the board-edge strip then the inside one at each
    height, largest first. Never raises: a label with no room is left out and warned about.
    A row whose pads are all one net (J6's GND row) gets one label at its end instead of a line.
    """
    axis, rows = rows_of(pads)
    perp = 1 - axis
    c = centre(board)
    named = dict(tag) if tag else {n: label_for(ref, p[3], warn) for n, p in pads.items()}
    uniform = [r for r in rows if len(r) > 1 and len(rows) > 1 and len({pads[n][3] for n in r}) == 1]
    lined = [r for r in rows if r not in uniform]
    coord = lambda r: sum(pads[n][perp] for n in r) / len(r)
    row_perp = [coord(r) for r in rows]
    half = pads[rows[0][0]][2]
    outward = -1 if sum(row_perp) / len(row_perp) < c[perp] else 1

    def nearest_is_named(side):
        return (max if side > 0 else min)(rows, key=coord) in lined

    def attempt(side, h, push):
        near = max(row_perp) if side > 0 else min(row_perp)
        step = ink_tall(h) + LINE_GAP
        base = near + side * (half + PAD_GAP + push + ink_tall(h) / 2)
        lines = sorted(lined, key=lambda r: -side * coord(r))    # nearest row first
        items = []
        for i, row in enumerate(lines):
            ends = sorted(row, key=lambda m: pads[m][axis])
            for n in row:
                s = named[n]
                if not s:
                    continue
                at = [0.0, 0.0]
                at[axis] = pads[n][axis]
                at[perp] = base + side * i * step
                extra = (ink_length(board, s, h) - (PITCH - 0.2)) / 2
                if extra > 0 and len(ends) > 1 and n in (ends[0], ends[-1]):      # a long end label runs off the row
                    at[axis] += -extra if n == ends[0] else extra
                items.append((s, at[0], at[1], angle_for(axis)))
        for row in uniform:
            ends = sorted(row, key=lambda n: pads[n][axis])
            far = ends[-1] if "1" not in row and pads.get("1", (0, 0))[axis] <= pads[ends[0]][axis] else ends[0]
            d = 1 if far == ends[-1] else -1
            s = named[row[0]]
            at = [0.0, 0.0]
            at[perp] = pads[far][perp]
            at[axis] = pads[far][axis] + d * (half + PAD_GAP + ink_length(board, s, h) / 2)
            items.append((s, at[0], at[1], angle_for(axis)))
        got, boxes, missed = settle(board, back, items, axis, used, h)
        marked = "1" not in pads
        if not marked:
            spare = base + side * len(lines) * step
            mark = pin_one_mark(board, back, pads, axis, half, got, named, used + boxes, spare, h)
            if mark is not None:
                got.append(mark[0])
                boxes.append(mark[1])
                marked = True
        divider = None
        if ref in DIVIDERS:
            a, b = (pads[n] for n in DIVIDERS[ref])
            mid = (a[axis] + b[axis]) / 2
            ink_end = base + side * ((len(lines) - 1) * step + ink_tall(h) / 2)
            far_end = (min(row_perp) if side > 0 else max(row_perp)) - side * half
            p0, p1 = [0.0, 0.0], [0.0, 0.0]
            p0[axis] = p1[axis] = mid
            p0[perp], p1[perp] = min(ink_end, far_end), max(ink_end, far_end)
            divider = (p0[0], p0[1], p1[0], p1[1])
        return got, divider, boxes, missed, marked

    # A name beside the wrong pin is worse than a missing one, so a side beyond a row with one
    # label for the whole row is taken only if the header has no other.
    sides = [s for s in (outward, -outward) if nearest_is_named(s)]
    if not sides:
        sides = [outward, -outward]
        warn.append(f"{ref}: its labels sit beyond a row they do not name; check them")
    best = None
    for h in SIZES:
        unmarked = None
        for side in sides:
            for push in PUSHES:
                got, divider, boxes, missed, marked = attempt(side, h, push)
                if not missed and marked:
                    if h != SIZES[0]:
                        warn.append(f"{ref}: strip holds {h} mm text at most, not {SIZES[0]}")
                    return got, divider, boxes, h
                if not missed and unmarked is None:
                    unmarked = (got, divider, boxes)
                if best is None or len(missed) < len(best[3]):
                    best = (got, divider, boxes, missed, h)
        if unmarked:            # the pad is square anyway, so a mark is not worth smaller text
            warn.append(f"{ref}: no room for the pin 1 mark; pin 1 is the square pad")
            if h != SIZES[0]:
                warn.append(f"{ref}: strip holds {h} mm text at most, not {SIZES[0]}")
            return unmarked + (h,)
    got, divider, boxes, missed, h = best
    warn.append(f"{ref}: no room for {sorted(set(missed))}, left out; the rest are {h} mm")
    return got, divider, boxes, h


def ours(item):
    g = item.GetParentGroup()
    return g is not None and g.GetName().split(" ")[0] == GROUP


def members(board, name):
    out = []
    for d in board.GetDrawings():
        g = d.GetParentGroup()
        if g is not None and g.GetName() == name:
            out.append(d)
    return out


def clear_generated(board, names=None):
    """Remove what an earlier run made, for the named groups or all. Returns how many items went."""
    gone = 0
    for g in list(board.Groups()):
        name = g.GetName()
        if name.split(" ")[0] != GROUP or (names is not None and name not in names):
            continue
        for d in members(board, name):
            board.Remove(d)
            GRAVEYARD.append(d)
            gone += 1
        board.Remove(g)
        GRAVEYARD.append(g)
    return gone


def clear_old_texts(board, purge=False):
    """Take the old board-level B.SilkS items off. Returns (removed, left alone).

    Each entry is "text at (x, y)" in local mm. An item is old only if its id is on the list and
    it still says what it said.
    """
    removed, left = [], []
    for d in list(board.GetDrawings()):
        if d.GetLayer() != pcbnew.B_SilkS or ours(d):
            continue
        text = isinstance(d, pcbnew.PCB_TEXT)
        s = d.GetText() if text else type(d).__name__
        x, y = pos(d)
        said = f"{s!r} at ({x - OX:.2f}, {y - OY:.2f})"
        if purge or (text and OLD_TEXTS.get(d.m_Uuid.AsString()) == s):
            board.Remove(d)
            GRAVEYARD.append(d)
            removed.append(said)
        else:
            left.append(said)
    return removed, left


def header_pads(board, warn):
    """{owner: (pads, tag)} for every header and the pad row that is on the board."""
    fps = footprints(board)
    gone = [r for r in HEADERS + TP_ROW if r not in fps]
    if gone:
        warn.append("not on this board, so no labels for: " + ", ".join(gone))
    out = {ref: (numbered_pads(fps[ref]), None) for ref in HEADERS if ref in fps}
    tp_pads, tp_names = {}, {}
    for i, ref in enumerate(TP_ROW):
        if ref not in fps:
            continue
        p = fps[ref].Pads()[0]
        x, y = pos(p)
        key = f"tp{i}"          # not "1": a pad row has no pin 1
        tp_pads[key] = (x, y, mm(p.GetBoundingBox().GetWidth()) / 2, p.GetNetname())
        tp_names[key] = TP_NAME.get(p.GetNetname(), ref)
    if tp_pads:
        out[TP_OWNER] = (tp_pads, tp_names)
    return out


def fingerprint(pads):
    text = ";".join(f"{n},{p[0]:.3f},{p[1]:.3f},{p[3]}" for n, p in sorted(pads.items()))
    return hashlib.sha256(text.encode()).hexdigest()[:10]


def rebuild_back_labels(board, force=False):
    """Remake the labels of every header whose pads changed since the last run.

    Returns (items, warnings), where items is [(owner, text, x, y, angle, height)] in board mm
    for what was remade this run. Headers left alone are not listed. Never raises for lack of
    room. --relabel (force) remakes them all.
    """
    notes = []
    src = header_pads(board, notes)
    rec = recorded(board)
    groups = {g.GetName() for g in board.Groups()}
    stale = [o for o in src
             if force or rec.get(o) != fingerprint(src[o][0]) or f"{GROUP} {o}" not in groups]
    if not stale:
        return [], notes
    back = Back(board)
    legacy = {GROUP} if GROUP in groups else set()

    def lay_out(owners):
        """Plan these headers around everything staying on B.SilkS, the owner's text included."""
        names = {f"{GROUP} {o}" for o in owners} | legacy
        used, warn, plan = [], [], []
        for d in board.GetDrawings():
            if d.GetLayer() == pcbnew.B_SilkS and isinstance(d, pcbnew.PCB_TEXT):
                g = d.GetParentGroup()
                if g is None or g.GetName() not in names:
                    used.append(ink_box(d))
        for owner in owners:
            pads, tag = src[owner]
            items, divider, boxes, h = lay_out_header(board, back, owner, pads, used, warn, tag)
            used.extend(boxes)
            plan.append((owner, items, divider, h))
        return names, plan, warn

    names, plan, warn = lay_out(stale)
    if warn:
        # A moved header that does not fit beside a neighbour's labels: remake that neighbour
        # too, if that helps, rather than leave a label out or shrink a strip.
        others = [o for o in src if o not in stale]
        for extra in [[o] for o in others] + ([others] if len(others) > 1 else []):
            names2, plan2, warn2 = lay_out([o for o in src if o in stale or o in extra])
            if len(warn2) < len(warn):
                warn2.append(f"{', '.join(extra)} remade too, to make room for {', '.join(stale)}")
                names, plan, warn = names2, plan2, warn2
                break
    notes += warn
    warn = notes

    clear_generated(board, names)
    made = []
    for owner, items, divider, h in plan:
        group = pcbnew.PCB_GROUP(board)
        group.SetName(f"{GROUP} {owner}")
        board.Add(group)
        for s, x, y, ang in items:
            t = make_text(board, s, x, y, ang, h)
            board.Add(t)
            group.AddItem(t)
            made.append((owner, s, x, y, ang, h))
        if divider:
            line = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
            line.SetStart(V(divider[0], divider[1]))
            line.SetEnd(V(divider[2], divider[3]))
            line.SetLayer(pcbnew.B_SilkS)
            line.SetWidth(nm(TEXT_T))
            board.Add(line)
            group.AddItem(line)
            made.append((owner, "(wing/eye divider)", divider[0], divider[1], 0.0, h))
        rec[owner] = fingerprint(src[owner][0])
    record(board, rec)
    return made, warn


# ---------------------------------------------------------------- the file

def open_copy(path):
    """Load through a fresh temp folder: pcbnew caches a project per path."""
    folder = tempfile.mkdtemp(prefix="bc_eye_back_")
    stem = os.path.splitext(os.path.basename(path))[0]
    src = os.path.dirname(os.path.abspath(path))
    for ext in (".kicad_pcb", ".kicad_pro", ".kicad_dru"):
        if os.path.exists(os.path.join(src, stem + ext)):
            shutil.copyfile(os.path.join(src, stem + ext), os.path.join(folder, stem + ext))
    work = os.path.join(folder, stem + ".kicad_pcb")
    return pcbnew.LoadBoard(work), work


def placement(board):
    """Where every footprint is, except the test pads."""
    out = {}
    for f in board.GetFootprints():
        if f.GetReference() not in TP_ROW:
            p = f.GetPosition()
            out[f.GetReference()] = (p.x, p.y, round(f.GetOrientationDegrees(), 3), f.GetLayer())
    return out


def inventory(board):
    return (len(board.GetTracks()), len(board.Zones()), len(board.GetFootprints()))


def parse_xy(s):
    x, y = s.split(",")
    return float(x), float(y)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("board")
    ap.add_argument("--out", help="write here instead of over BOARD")
    ap.add_argument("--dry-run", action="store_true", help="report only, write nothing")
    ap.add_argument("--tp1", type=parse_xy, help="TP1 centre as X,Y in local mm, instead of the planned row")
    ap.add_argument("--tp-step", type=parse_xy, help="row direction as DX,DY, used with --tp1")
    ap.add_argument("--labels-only", action="store_true", help="leave the test pads where they are")
    ap.add_argument("--reapply", action="store_true", help="move the test pads even though the record says they are in")
    ap.add_argument("--relabel", action="store_true", help="remake every label, even for headers that have not moved")
    ap.add_argument("--purge", action="store_true", help="also remove back texts this script does not recognise")
    ap.add_argument("--no-backup", action="store_true")
    args = ap.parse_args()

    path = os.path.realpath(args.board)
    target = os.path.realpath(args.out) if args.out else path
    folder, name = os.path.split(path)
    live = os.environ.get("KICAD_LIVE_EDIT") == "1"
    if not name.endswith(".kicad_pcb") or not os.path.isfile(path):
        raise Refused(f"{path} is not a board file")
    if target.startswith(LIVE_DIR) and not args.dry_run and not live:
        raise Refused("that is the live project folder: copy the board out, or use kicad_live.py run")
    lock = os.path.join(os.path.dirname(target), "~" + os.path.basename(target) + ".lck")
    if os.path.exists(lock) and not args.dry_run and not live:
        raise Refused(f"{os.path.basename(target)} is open in KiCad (lock file present). "
                      "Use --out, or kicad_live.py run")

    board, work = open_copy(path)
    start, start_inv = placement(board), inventory(board)
    moved = []
    if not args.labels_only:
        tp1 = (args.tp1[0] + OX, args.tp1[1] + OY) if args.tp1 else None
        plan = plan_tp_row(board, tp1, args.tp_step, force=args.reapply)
        check_tp_row(board, plan)
        moved = move_tp_row(board, plan)
        if not plan:
            print("test pad row is in already, left alone")
    removed, left = clear_old_texts(board, args.purge)
    made, warn = rebuild_back_labels(board, args.relabel)

    print(f"test pads, pitch {PITCH} mm (local mm):")
    for ref, x, y in moved:
        print(f"  {ref:5s} {x - OX:7.3f} {y - OY:7.3f}  {TP_NET[ref]}")
    print(f"back texts removed: {len(removed)}; labels made: {len(made)}")
    for s in removed:
        print(f"  removed {s}")
    for owner, s, x, y, ang, h in made:
        print(f"  {owner:4s} {s:20s} {x - OX:7.3f} {y - OY:7.3f} {ang:5.0f}  {h:g} mm")
    for s in left:
        print(f"LEFT ALONE, not recognised: {s}")
    for w in warn:
        print("WARNING", w)
    if any(z.IsFilled() and not z.GetIsRuleArea() for z in board.Zones()) and moved:
        print("REMINDER zones are filled: refill them before DRC or gerbers")

    if placement(board) != start or inventory(board) != start_inv:
        raise Refused("something other than the test pads and the silk changed")
    if not (moved or removed or made):
        print("nothing to do, nothing written")
        return 0
    if args.dry_run:
        print("dry run: nothing written")
        return 0

    if not pcbnew.SaveBoard(work, board, True):
        raise Refused("pcbnew could not save the board")
    # Read the saved file back through another fresh folder before it replaces anything.
    again = tempfile.mkdtemp(prefix="bc_eye_back_check_")
    check_path = os.path.join(again, os.path.basename(work))
    shutil.copyfile(work, check_path)
    check = pcbnew.LoadBoard(check_path)
    if placement(check) != start or inventory(check) != start_inv or recorded(check) != recorded(board):
        raise Refused("the saved copy does not read back as written")

    if target == path and not args.no_backup:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        shutil.copyfile(path, os.path.join(folder, f"{os.path.splitext(name)[0]}.before-back-{stamp}.kicad_pcb"))
    side = target + ".apply-back-tmp"
    shutil.copyfile(work, side)
    os.replace(side, target)
    print("wrote", target)
    return 0


if __name__ == "__main__":
    try:
        code = main()
    except Refused as e:
        print("REFUSED, nothing written:", e)
        code = 2
    sys.stdout.flush()
    os._exit(code)      # no teardown: removed items must not be collected
