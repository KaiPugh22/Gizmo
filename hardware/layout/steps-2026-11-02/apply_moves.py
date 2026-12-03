#!/usr/bin/env python3
"""BC-EYE: the verified placement moves, as one repeatable step.

Run it with KiCad's own Python, on a board that is NOT open in KiCad:

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 \
        apply_moves.py BOARD.kicad_pcb [--j6-west] [--out OTHER.kicad_pcb] [--dry-run]
                       [--no-backup] [--reapply]

Coordinates are local mm: board position (170, 20) is the origin.

    M1   R75 to (20.10, 10.05) rot 0, and U24 to (20.80, 8.60) rot 180. One move: U24's new
         spot is on R75's old one, and U24 next to J1 is the reason for both.
    M2   R59 turned 180 degrees in place, to orientation 0.
    M3   C115 to (44.19, 6.26).
    M4   C118 to (24.305, 12.83).
    M6   C17 to (18.725, 22.925).
    U12  U12 to (40.1, 12.525). Opens the VACT lane.
    ROW  J5 and J24 collinear at y = 32.00, with 3.81 mm from J5 pin 8 to J24 pin 6, which is
         1.5 pin pitches. J5 keeps its x, so the test pad row keyed off J5 stays put, and J24
         takes up the difference.
    J6W  only with --j6-west: J6, R16-R23, R41-R46 and C89-C95 together 0.4 mm west. All 22 or
         none, because a partial shift failed in trials. A hand nudge inside the group survives,
         since each part shifts relative to where it is.

Nothing here routes anything. The R59.2 to C97.2 trace that M2 calls for, and the DRC
exclusions M1 and M3 call for, are left to routing and to the owner.

M3 and the U11 fan-out plan collide: C115.1 at its new spot is 0.230 from via G7's centre at its
planned offset of +0.525 from pad 7, and the via needs 0.275. Measured on a copy: +0.480 lands
it, 0.200 from hole to C115.1 and 0.005 from hole to pad 7. Run this step before the vias. With
G7 already on the board at +0.525, this script refuses C115.

Safe on a newer save. It refuses, with nothing written, if:
  * the file it would write is open in KiCad (lock file), unless kicad_live.py is handling
    that (KICAD_LIVE_EDIT=1)
  * the file it would write sits in the live PCB folder and KICAD_LIVE_EDIT is not set
  * a part is missing, has another footprint, is on the other side or is locked
  * a part is more than 1 mm from both where the list expects it and where it should end up,
    or at an angle that is neither. It does not guess
  * R59's or U24's pads are on other nets: which way round they go depends on those nets
  * a part it must move has a track or via on a pad: the copper would stay behind
  * a moved pad would land within 0.1 of other-net copper, 0.2 of a via hole or 0.5 of the
    board edge, closer than it was. So it stops if the spot was taken on a newer save
  * any other footprint changed, on the board in memory or on the reloaded save

Idempotent, and one shot per move. Each move is recorded in the board's own property
BC_EYE_PLACEMENT when it goes in, and from then on that move is left alone. So the owner's
later hand edits to these parts survive a rerun, even when a part sits inside the 1 mm window
around its old spot. --reapply ignores the record for moves selected in this run. A run with
nothing to do writes nothing, so the file keeps its hash and its modified time.

The file is written once, at the end, from a working copy in a fresh temp folder. Every pcbnew
wrapper stays referenced until exit and the process leaves through os._exit, so collection
order cannot corrupt SWIG's type table on KiCad 10. Temp folders stay behind in the system temp
area, since nothing here deletes files.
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

OX, OY = 170.0, 20.0        # board position of the local origin
TOL = 1.0                   # beyond this from both ends of a move, refuse
EPS = 0.0015                # within this a part counts as exactly there
MIN_GAP = 0.1               # .kicad_pro min_clearance
HOLE_GAP = 0.2              # JLC via hole to track
EDGE_GAP = 0.5              # .kicad_pro min_copper_edge_clearance
MARK = "BC_EYE_PLACEMENT"
LIVE_DIR = "/Users/kai/Documents/SideProjects/Gizmo/PCB/"   # compared as text, never opened

R0201 = "Resistor_SMD:R_0201_0603Metric"
C0201 = "Capacitor_SMD:C_0201_0603Metric"
C0402 = "Capacitor_SMD:C_0402_1005Metric"
R1206 = "Resistor_SMD:R_1206_3216Metric"
SOT363 = "Package_TO_SOT_SMD:SOT-363_SC-70-6"
SOIC8 = "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm"
HDR8 = "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical"
HDR6 = "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical"
SKT16 = "Connector_PinSocket_2.54mm:PinSocket_2x08_P2.54mm_Vertical"

# move id: [(ref, footprint, was (x, y, rot), now (x, y, rot))]. "was" is the owner's 22:02 save.
SINGLE = {
    "M1": [("R75", R0201, (20.2125, 8.75, 180), (20.10, 10.05, 0)),
           ("U24", SOT363, (10.45, 7.7125, 90), (20.80, 8.60, 180))],
    "M2": [("R59", R1206, (19.825, 24.525, 180), (19.825, 24.525, 0))],
    "M3": [("C115", C0402, (44.425, 6.25995, -90), (44.19, 6.26, -90))],
    "M4": [("C118", C0402, (24.305, 12.80, 180), (24.305, 12.83, 180))],
    "M6": [("C17", C0201, (18.625, 22.925, 0), (18.725, 22.925, 0))],
    "U12": [("U12", SOIC8, (39.90, 12.525, 0), (40.10, 12.525, 0))],
}

ROW_Y = 32.00
ROW_GAP = 3.81              # J5 pin 8 to J24 pin 6, centre to centre
ROW = {"J5": (HDR8, (2.43, 31.95, 90)), "J24": (HDR6, (36.725, 31.975, -90))}

J6_DX = -0.4
J6_GROUP = {
    "J6": (SKT16, 4.525, 7.98, 0),
    "R16": (R0201, 7.0625, 20.225, 0), "R17": (R0201, 7.0625, 18.725, 0),
    "R18": (R0201, 7.0625, 17.225, 0), "R19": (R0201, 7.0625, 15.725, 0),
    "R20": (R0201, 7.0625, 14.225, 0), "R21": (R0201, 7.0625, 12.725, 0),
    "R22": (R0201, 7.0625, 11.225, 0), "R23": (R0201, 7.0625, 10.475, 0),
    "R41": (R0201, 7.0625, 19.475, 0), "R42": (R0201, 7.0625, 17.975, 0),
    "R43": (R0201, 7.0625, 16.475, 0), "R44": (R0201, 7.0625, 14.975, 0),
    "R45": (R0201, 7.0625, 13.475, 0), "R46": (R0201, 7.0625, 11.975, 0),
    "C89": (C0201, 8.1625, 19.85, 90), "C90": (C0201, 8.1625, 18.35, 90),
    "C91": (C0201, 8.1625, 16.85, 90), "C92": (C0201, 8.1625, 15.35, 90),
    "C93": (C0201, 8.1625, 13.85, 90), "C94": (C0201, 8.1625, 12.35, 90),
    "C95": (C0201, 8.1625, 10.85, 90),
}

# Which way round these go depends on their nets. Pads not listed are not checked.
NETS = {"R59": {"1": "V5", "2": "GND_MAIN"},
        "U24": {"1": "USB_DP", "2": "USB_DN", "3": "GND_MAIN"}}

KEEP = []       # every wrapper, until exit


class Refused(Exception):
    """Something on this save makes the change unsafe. Nothing has been written."""


def hold(x):
    KEEP.append(x)
    return x


def local(p):
    return pcbnew.ToMM(p.x) - OX, pcbnew.ToMM(p.y) - OY


def board_pos(x, y):
    return pcbnew.VECTOR2I(round((x + OX) * 1e6), round((y + OY) * 1e6))    # FromMM truncates


def same_angle(a, b):
    return abs((a - b + 180.0) % 360.0 - 180.0) < 0.01


def digest(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:12]


def footprints(board):
    return {hold(f).GetReference(): f for f in board.GetFootprints()}


def placement(board):
    """{ref: (x nm, y nm, angle, layer, value, pad nets)} for every footprint."""
    out = {}
    for ref, f in footprints(board).items():
        p = f.GetPosition()
        nets = tuple((q.GetNumber(), q.GetNetname()) for q in map(hold, f.Pads()))
        out[ref] = (p.x, p.y, round(f.GetOrientationDegrees() % 360.0, 4), f.GetLayer(), f.GetValue(), nets)
    return out


def inventory(board):
    return (len(board.GetTracks()), len(board.Zones()), len(board.GetDrawings()), len(board.GetFootprints()))


# ---------------------------------------------------------------- the record on the board

def recorded(board):
    props = hold(board.GetProperties())
    for k, v in props.items():
        if str(k) == MARK:
            return set(str(v).split())
    return set()


def record(board, done):
    props = hold(pcbnew.MAP_STRING_STRING())
    for k, v in hold(board.GetProperties()).items():
        props[str(k)] = str(v)
    props[MARK] = " ".join(sorted(done))
    board.SetProperties(props)


# ---------------------------------------------------------------- checks on one part

def check_part(fps, ref, fpid):
    f = fps.get(ref)
    if f is None:
        raise Refused(f"{ref} is not on this board")
    got = str(f.GetFPID().GetUniStringLibId())
    if got != fpid:
        raise Refused(f"{ref} is {got}, expected {fpid}")
    if f.GetLayer() != pcbnew.F_Cu:
        raise Refused(f"{ref} is on the back")
    return f


def where(f):
    x, y = local(f.GetPosition())
    return x, y, f.GetOrientationDegrees()


def must_be_free(board, f):
    """Called only for a part that really moves."""
    ref = f.GetReference()
    if f.IsLocked():
        raise Refused(f"{ref} is locked")
    pads = [p for p in map(hold, f.Pads()) if p.IsOnCopperLayer()]
    for t in map(hold, board.GetTracks()):
        ends = [t.GetPosition()] if t.GetClass() == "PCB_VIA" else [t.GetStart(), t.GetEnd()]
        for e in ends:
            for p in pads:
                if p.HitTest(e):
                    raise Refused(f"{ref} pad {p.GetNumber()} has copper on it at "
                                  f"({local(e)[0]:.3f}, {local(e)[1]:.3f}); moving it would leave that behind")
    for pad, net in NETS.get(ref, {}).items():
        got = {p.GetNumber(): p.GetNetname() for p in pads}.get(pad)
        if got != net:
            raise Refused(f"{ref} pad {pad} is on {got}, expected {net}")


def plan_single(fps, ref, fpid, was, now):
    """(x, y, rot) to set, or None if it is already placed. Raises Refused if it cannot tell."""
    f = check_part(fps, ref, fpid)
    x, y, rot = where(f)
    d_was = math.hypot(x - was[0], y - was[1])
    d_now = math.hypot(x - now[0], y - now[1])
    span = math.hypot(was[0] - now[0], was[1] - now[1])
    if min(d_was, d_now) > TOL:
        raise Refused(f"{ref} is at ({x:.3f}, {y:.3f}), {d_was:.3f} from where the list expects it at "
                      f"({was[0]}, {was[1]}) and {d_now:.3f} from its target")
    if not same_angle(rot, was[2]) and not same_angle(rot, now[2]):
        raise Refused(f"{ref} is at {rot:.1f} degrees, expected {was[2]} or {now[2]}")
    turned = not same_angle(was[2], now[2])
    if span < EPS:                                              # turned in place, wherever it sits
        return None if same_angle(rot, now[2]) else (x, y, now[2])
    far = span > 2 * TOL                                        # the two windows cannot overlap
    if far and turned and same_angle(rot, now[2]) != (d_now <= TOL):
        raise Refused(f"{ref} is half moved: at ({x:.3f}, {y:.3f}) and {rot:.1f} degrees")
    if d_now <= EPS or (far and d_now <= TOL):
        return None if same_angle(rot, now[2]) else (x, y, now[2])
    return (now[0], now[1], now[2])


def pad_map(f):
    return {hold(p).GetNumber(): p for p in f.Pads()}


def plan_row(fps):
    plans = {}
    j5 = check_part(fps, "J5", ROW["J5"][0])
    j24 = check_part(fps, "J24", ROW["J24"][0])
    for f in (j5, j24):
        ref = f.GetReference()
        x, y, rot = where(f)
        was = ROW[ref][1]
        if math.hypot(x - was[0], y - was[1]) > TOL:
            raise Refused(f"{ref} is at ({x:.3f}, {y:.3f}), more than {TOL} from ({was[0]}, {was[1]})")
        if not same_angle(rot, was[2]):
            raise Refused(f"{ref} is at {rot:.1f} degrees, expected {was[2]}")
    p8, p6 = pad_map(j5).get("8"), pad_map(j24).get("6")
    if p8 is None or p6 is None:
        raise Refused("J5 pin 8 or J24 pin 6 is missing")
    x5, y5, _ = where(j5)
    x24, y24, _ = where(j24)
    x8 = local(p8.GetPosition())[0]
    x6 = local(p6.GetPosition())[0]
    new24 = x24 + (x8 + ROW_GAP - x6)           # J5 keeps its x
    if abs(y5 - ROW_Y) > EPS / 2:
        plans["J5"] = (x5, ROW_Y, ROW["J5"][1][2])
    if abs(y24 - ROW_Y) > EPS / 2 or abs(new24 - x24) > EPS / 2:
        plans["J24"] = (new24, ROW_Y, ROW["J24"][1][2])
    return plans


def plan_j6(fps):
    pending, placed = [], []
    for ref, (fpid, wx, wy, rot0) in J6_GROUP.items():
        f = check_part(fps, ref, fpid)
        x, y, rot = where(f)
        d_was = math.hypot(x - wx, y - wy)
        d_now = math.hypot(x - wx - J6_DX, y - wy)
        if min(d_was, d_now) > TOL:
            raise Refused(f"{ref} is at ({x:.3f}, {y:.3f}), {d_was:.3f} from where the list expects it")
        if not same_angle(rot, rot0):
            raise Refused(f"{ref} is at {rot:.1f} degrees, expected {rot0}")
        (placed if d_now < d_was else pending).append(ref)
    if pending and placed:
        raise Refused(f"the J6 group is split: {', '.join(sorted(placed))} already shifted, "
                      f"{', '.join(sorted(pending))} not. A partial shift failed in trials")
    plans = {}
    for ref in pending:
        x, y, rot = where(fps[ref])
        plans[ref] = (x + J6_DX, y, rot)
    return plans


# ---------------------------------------------------------------- will the new spot work

def rect(p):
    b = p.GetBoundingBox()
    return pcbnew.ToMM(b.GetLeft()), pcbnew.ToMM(b.GetTop()), pcbnew.ToMM(b.GetRight()), pcbnew.ToMM(b.GetBottom())


def rect_gap(a, b):
    return math.hypot(max(a[0] - b[2], b[0] - a[2], 0.0), max(a[1] - b[3], b[1] - a[3], 0.0))


def shape_of(p, layer):
    """A pad's copper outline in mm. Rectangles alone are wrong here: H2's 4.4 mm ring has a
    bounding box that takes in pads well clear of the ring."""
    ps = hold(pcbnew.SHAPE_POLY_SET())
    p.TransformShapeToPolygon(ps, layer, 0, pcbnew.FromMM(0.002), pcbnew.ERROR_INSIDE)
    o = hold(ps.Outline(0))
    return [(pcbnew.ToMM(o.CPoint(i).x), pcbnew.ToMM(o.CPoint(i).y)) for i in range(o.PointCount())]


def seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def seg_seg(a, b, c, d):
    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    if cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0:
        return 0.0
    return min(seg_dist(a, c, d), seg_dist(b, c, d), seg_dist(c, a, b), seg_dist(d, a, b))


def inside(p, poly):
    hit = False
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]):
            hit = not hit
    return hit


def poly_gap(pa, pb):
    """Edge to edge. pb may be a single point or a two-point segment."""
    if inside(pa[0], pb) or inside(pb[0], pa):
        return 0.0
    return min(seg_seg(pa[i], pa[(i + 1) % len(pa)], pb[j], pb[(j + 1) % len(pb)])
               for i in range(len(pa)) for j in range(len(pb)))


def outline(board):
    """Straight-edge box of the outline: line centres, so the 0.05 line width does not count."""
    xs, ys = [], []
    for d in map(hold, board.GetDrawings()):
        if d.GetLayer() == pcbnew.Edge_Cuts:
            for p in (d.GetStart(), d.GetEnd()):
                xs.append(pcbnew.ToMM(p.x))
                ys.append(pcbnew.ToMM(p.y))
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def tight_spots(board, moved):
    """{what: (gap, limit)} for each moved pad against other-net copper and the edge."""
    pads = []
    for f in footprints(board).values():
        for p in map(hold, f.Pads()):
            if p.IsOnCopperLayer():
                pads.append((f.GetReference(), p, rect(p), p.IsOnLayer(pcbnew.F_Cu), p.IsOnLayer(pcbnew.B_Cu)))
    vias, segs = [], []
    for t in map(hold, board.GetTracks()):
        if t.GetClass() == "PCB_VIA":
            c = pcbnew.ToMM(t.GetPosition().x), pcbnew.ToMM(t.GetPosition().y)
            vias.append((c, t.GetNetCode(), pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2, pcbnew.ToMM(t.GetDrillValue()) / 2))
        else:
            segs.append(((pcbnew.ToMM(t.GetStart().x), pcbnew.ToMM(t.GetStart().y)),
                         (pcbnew.ToMM(t.GetEnd().x), pcbnew.ToMM(t.GetEnd().y)),
                         t.GetNetCode(), pcbnew.ToMM(t.GetWidth()) / 2, t.GetLayer()))
    edge = outline(board)
    out = {}

    def note(what, gap, limit):
        if gap < limit + 1e-6 and (what not in out or gap < out[what][0]):
            out[what] = (gap, limit)

    for ref, p, r, front, back in pads:
        if ref not in moved:
            continue
        net = p.GetNetCode()
        who = f"{ref}.{p.GetNumber()}"
        layer = pcbnew.F_Cu if front else pcbnew.B_Cu
        mine = None
        for ref2, q, r2, f2, b2 in pads:
            if ref2 == ref or (net and q.GetNetCode() == net) or not ((front and f2) or (back and b2)):
                continue
            if ref2 in moved and (ref2, q.GetNumber()) < (ref, p.GetNumber()):
                continue
            if rect_gap(r, r2) > MIN_GAP:
                continue
            mine = mine or shape_of(p, layer)
            note(f"{who} to {ref2}.{q.GetNumber()}", poly_gap(mine, shape_of(q, pcbnew.F_Cu if f2 and front else pcbnew.B_Cu)), MIN_GAP)
        for c, net2, rad, hole in vias:
            if net2 == net and net:
                continue
            if rect_gap(r, (c[0], c[1], c[0], c[1])) > HOLE_GAP + hole:
                continue
            mine = mine or shape_of(p, layer)
            d = poly_gap(mine, [c])
            note(f"{who} to the via at ({c[0] - OX:.3f}, {c[1] - OY:.3f})", d - rad, MIN_GAP)
            note(f"{who} to the via hole at ({c[0] - OX:.3f}, {c[1] - OY:.3f})", d - hole, HOLE_GAP)
        for a, b, net2, half, lay in segs:
            if (net2 == net and net) or not ((lay == pcbnew.F_Cu and front) or (lay == pcbnew.B_Cu and back)):
                continue
            if rect_gap(r, (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1]))) > MIN_GAP + half:
                continue
            mine = mine or shape_of(p, layer)
            note(f"{who} to a track at ({a[0] - OX:.3f}, {a[1] - OY:.3f})", poly_gap(mine, [a, b]) - half, MIN_GAP)
        if edge:
            note(f"{who} to the board edge", min(r[0] - edge[0], r[1] - edge[1], edge[2] - r[2], edge[3] - r[3]), EDGE_GAP)
    return out


# ---------------------------------------------------------------- load, save

def open_copy(path):
    """Load through a fresh temp folder: pcbnew caches a project per path."""
    folder = tempfile.mkdtemp(prefix="bc_eye_moves_")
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

    board, work = open_copy(path)
    start, start_inv = placement(board), inventory(board)
    fps = footprints(board)
    done = recorded(board)
    if a.reapply:
        done -= set(SINGLE) | {"ROW"} | ({"J6W"} if a.j6_west else set())

    # Work everything out first: a refusal anywhere leaves even the board in memory alone.
    plans, owner, ok = {}, {}, set()
    for move, parts in SINGLE.items():
        if move in done:
            print(f"{move:4} in already, left alone")
            continue
        for ref, fpid, was, now in parts:
            spot = plan_single(fps, ref, fpid, was, now)
            if spot is not None:
                plans[ref], owner[ref] = spot, move
        ok.add(move)
    for move, planner, wanted in (("ROW", plan_row, True), ("J6W", plan_j6, a.j6_west)):
        if not wanted:
            continue
        if move in done:
            print(f"{move:4} in already, left alone")
            continue
        got = planner(fps)
        for ref, spot in got.items():
            plans[ref], owner[ref] = spot, move
        ok.add(move)

    for ref in plans:
        must_be_free(board, fps[ref])
    before = tight_spots(board, set(plans))

    expected = {r: w[:2] for parts in SINGLE.values() for r, _, w, _ in parts}
    expected.update({r: w[1][:2] for r, w in ROW.items()})
    expected.update({r: w[1:3] for r, w in J6_GROUP.items()})
    x_y = {}
    for ref, (x, y, rot) in plans.items():
        f = fps[ref]
        x_y[ref] = where(f)
        f.SetPosition(board_pos(x, y))
        if not same_angle(f.GetOrientationDegrees(), rot):
            f.SetOrientationDegrees(rot)

    worse = []
    for what, (gap, limit) in tight_spots(board, set(plans)).items():
        if gap < limit - 1e-6 and (what not in before or gap < before[what][0] - 1e-6):
            worse.append(f"{what} would be {gap:.3f}, limit {limit}")
    if worse:
        raise Refused("; ".join(sorted(worse)))

    now = placement(board)
    strays = sorted(r for r in start if r not in plans and start[r] != now.get(r))
    if strays or inventory(board) != start_inv:
        raise Refused(f"something else changed: {strays or 'item counts'}")

    for ref in sorted(plans, key=lambda r: (owner[r], r)):
        x0, y0, r0 = x_y[ref]
        x1, y1, r1 = where(fps[ref])
        off = math.hypot(x0 - expected[ref][0], y0 - expected[ref][1])
        print(f"{owner[ref]:4} {ref:5} ({x0:8.4f}, {y0:8.4f}) {r0:6.1f}  ->  ({x1:8.4f}, {y1:8.4f}) {r1:6.1f}"
              + (f"   was {off:.3f} from the expected spot" if off > EPS else ""))
    print(f"{len(plans)} part(s) to move, {len(ok)} move(s) checked")
    if any(z.IsFilled() and not z.GetIsRuleArea() for z in map(hold, board.Zones())) and plans:
        print("REMINDER zones are filled: refill them before DRC or gerbers")

    new_marks = (done | ok) if not a.reapply else (recorded(board) | ok)
    if new_marks == recorded(board) and not plans:
        print("nothing to do, nothing written")
        return 0
    if a.dry_run:
        print("dry run, nothing written")
        return 0

    record(board, new_marks)
    if not pcbnew.SaveBoard(work, board, True):
        raise Refused("pcbnew could not save the working copy")

    # Read the saved file back through another fresh folder before it replaces anything.
    again = tempfile.mkdtemp(prefix="bc_eye_moves_check_")
    check_path = os.path.join(again, name)
    shutil.copyfile(work, check_path)
    check = hold(pcbnew.LoadBoard(check_path))
    if placement(check) != now or inventory(check) != start_inv or recorded(check) != new_marks:
        raise Refused("the saved copy does not read back as written")

    if target == path and not a.no_backup:
        stamp = time.strftime("%Y%m%d-%H%M%S")
        shutil.copyfile(path, os.path.join(folder, f"{os.path.splitext(name)[0]}.before-moves-{stamp}.kicad_pcb"))
    side = target + ".apply-moves-tmp"
    shutil.copyfile(work, side)
    os.replace(side, target)
    print(f"saved {target}  {digest(target)}  record: {' '.join(sorted(new_marks))}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("board")
    ap.add_argument("--j6-west", action="store_true", help="also move the J6 group 0.4 mm west (owner's call)")
    ap.add_argument("--out", help="write here instead of over BOARD")
    ap.add_argument("--dry-run", action="store_true", help="report only, write nothing")
    ap.add_argument("--no-backup", action="store_true")
    ap.add_argument("--reapply", action="store_true", help="ignore the record for the moves selected in this run")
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
