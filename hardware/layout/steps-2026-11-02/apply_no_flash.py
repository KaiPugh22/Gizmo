#!/usr/bin/env python3
"""BC-EYE: U12 and R81 off the board, H3 on, 2026-11-02.

Run it with KiCad's own Python, on a board that is NOT open in KiCad:

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 \
        apply_no_flash.py BOARD.kicad_pcb [--out OTHER.kicad_pcb] [--dry-run]

Coordinates are local mm: board position (170, 20) is the origin.

    U12, R81   deleted, with the QSPI pin functions on U11's six pads. Those pads keep their nets
               here: apply_vias.py --set-nets takes them to no net against the new crown.net.
    H3         a copy of H1 with new ids, plated, no net, at (42.0, 12.7), reference to its west
               because the stock spot lands on U11's south pads.

Run it after apply_moves.py, which guards on U12's position, and before apply_vias.py, which needs
the board to match the new crown.net.

Idempotent: a board with neither part and with H3 writes nothing, so a hand nudge of H3 survives a
rerun. With --out it then just copies the board across.

It refuses, with nothing written, if:
  * the file it would write is open in KiCad (lock file), unless kicad_live.py is handling that
    (KICAD_LIVE_EDIT=1), or sits in the live PCB folder and KICAD_LIVE_EDIT is not set
  * U12 or R81 is locked, on another footprint, in a group, or has a track or via on a pad
  * H1 is missing or is not the stock M2 land
  * H3's ring lands within 0.2 of a pad, track or via, or within 0.5 of the board edge, or its
    courtyard lands on another part's
  * any other footprint, track, zone or drawing changed, in memory or on the saved copy read back

The file is written once, at the end, from a working copy in a fresh temp folder. Every pcbnew
wrapper stays referenced until exit and the process leaves through os._exit, so collection order
cannot corrupt SWIG's type table on KiCad 10.
"""
from __future__ import annotations

import argparse
import hashlib
import math
import os
import shutil
import sys
import tempfile

import pcbnew

OX, OY = 170.0, 20.0
LIVE_DIR = "/Users/kai/Documents/SideProjects/Gizmo/PCB/"   # compared as text, never opened
GONE = {"U12": "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm", "R81": "Resistor_SMD:R_0201_0603Metric"}
SPARE_PADS = ("11", "15", "17", "27", "45", "47")
M2 = "MountingHole:MountingHole_2.2mm_M2_Pad"
H3_XY = (42.0, 12.7)
H3_REF_XY = (38.7, 12.7)    # west of the ring, on the board U12 left empty
RING_R = 2.2
COURT_R = 2.45
MIN_GAP = 0.2
EDGE_GAP = 0.5

_keep = []


def hold(x):
    _keep.append(x)
    return x


class Refused(Exception):
    pass


def mm(v):
    return pcbnew.ToMM(v)


def to_nm(x, y):
    return pcbnew.VECTOR2I(int(round((x + OX) * 1e6)), int(round((y + OY) * 1e6)))


def local(item):
    p = item.GetPosition()
    return mm(p.x) - OX, mm(p.y) - OY


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()[:12]


def placement(board, skip=()):
    out = {}
    for f in map(hold, board.GetFootprints()):
        if f.GetReference() not in skip:
            x, y = local(f)
            out[f.GetReference()] = (round(x, 5), round(y, 5), round(f.GetOrientationDegrees(), 3), f.GetLayer())
    return out


def inventory(board):
    return len(board.GetTracks()), len(list(board.Zones())), len(board.GetDrawings())


def rect_of(b):
    return mm(b.GetLeft()) - OX, mm(b.GetTop()) - OY, mm(b.GetRight()) - OX, mm(b.GetBottom()) - OY


def rect_dist(x, y, r):
    return math.hypot(max(r[0] - x, 0, x - r[2]), max(r[1] - y, 0, y - r[3]))


def seg_dist(px, py, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - a[0]) * dx + (py - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - a[0] - t * dx, py - a[1] - t * dy)


def check_gone(board, f):
    ref = f.GetReference()
    if f.GetFPIDAsString() != GONE[ref]:
        raise Refused(f"{ref} is {f.GetFPIDAsString()}, expected {GONE[ref]}")
    if f.IsLocked():
        raise Refused(f"{ref} is locked")
    if f.GetParentGroup() is not None:
        raise Refused(f"{ref} is in a group")
    for p in map(hold, f.Pads()):
        r = rect_of(hold(p.GetBoundingBox()))
        for t in map(hold, board.GetTracks()):
            ends = [t.GetPosition()] if t.GetClass() == "PCB_VIA" else [t.GetStart(), t.GetEnd()]
            if any(rect_dist(mm(q.x) - OX, mm(q.y) - OY, r) == 0 for q in ends):
                raise Refused(f"{ref}.{p.GetNumber()} has copper on it")


def check_site(board, x, y):
    """H3's ring and courtyard, at this spot, against everything already on the board."""
    edges = rect_of(hold(board.GetBoardEdgesBoundingBox()))
    edge = min(x - edges[0], edges[2] - x, y - edges[1], edges[3] - y) - RING_R
    if edge < EDGE_GAP - 1e-6:
        raise Refused(f"H3's ring lands {edge:.3f} from the board edge")
    best = (1e9, "")
    for f in map(hold, board.GetFootprints()):
        for p in map(hold, f.Pads()):
            d = rect_dist(x, y, rect_of(hold(p.GetBoundingBox()))) - RING_R
            if d < best[0]:
                best = (d, f"{f.GetReference()}.{p.GetNumber()}")
        for side in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            court = hold(f.GetCourtyard(side))
            if court.OutlineCount() and side == pcbnew.F_CrtYd:
                b = hold(court.BBox())
                d = rect_dist(x, y, rect_of(b)) - COURT_R
                if d < 0:
                    raise Refused(f"H3's courtyard lands on {f.GetReference()}'s, by {-d:.3f}")
    for t in map(hold, board.GetTracks()):
        if t.GetClass() == "PCB_VIA":
            c = local(t)
            d = math.hypot(x - c[0], y - c[1]) - mm(t.GetWidth(pcbnew.F_Cu)) / 2 - RING_R
            who = f"via on {t.GetNetname()}"
        else:
            a = (mm(t.GetStart().x) - OX, mm(t.GetStart().y) - OY)
            b = (mm(t.GetEnd().x) - OX, mm(t.GetEnd().y) - OY)
            d = seg_dist(x, y, a, b) - mm(t.GetWidth()) / 2 - RING_R
            who = f"track on {t.GetNetname()}"
        if d < best[0]:
            best = (d, who)
    if best[0] < MIN_GAP - 1e-6:
        raise Refused(f"H3's ring lands {best[0]:.3f} from {best[1]}")
    return edge, best


def add_h3(board):
    h1 = hold(board.FindFootprintByReference("H1"))
    if h1 is None:
        raise Refused("H1 is missing, so there is no land to copy")
    if h1.GetFPIDAsString() != M2:
        raise Refused(f"H1 is {h1.GetFPIDAsString()}, expected {M2}")
    new = hold(hold(h1.Duplicate(False)).Cast())
    board.Add(new)
    new.SetPosition(to_nm(*H3_XY))
    new.SetReference("H3")
    hold(new.Reference()).SetPosition(to_nm(*H3_REF_XY))
    for p in map(hold, new.Pads()):
        p.SetNetCode(0)
    return new


def run(a):
    path = os.path.abspath(a.board)
    target = os.path.abspath(a.out) if a.out else path
    live = os.environ.get("KICAD_LIVE_EDIT") == "1"
    folder, name = os.path.split(target)
    if not path.endswith(".kicad_pcb") or not os.path.isfile(path):
        raise Refused(f"{path} is not a board file")
    if not a.dry_run:
        if os.path.exists(os.path.join(folder, f"~{name}.lck")) and not live:
            raise Refused(f"{name} is open in KiCad")
        if target.startswith(LIVE_DIR) and not live:
            raise Refused("that is the live PCB folder; use kicad_live.py or --out")

    tmp = tempfile.mkdtemp(prefix="bc_eye_noflash_")
    src, srcname = os.path.split(path)
    stem = os.path.splitext(srcname)[0]
    for f in (stem + ".kicad_pcb", stem + ".kicad_pro", stem + ".kicad_dru", "fp-lib-table"):
        if os.path.exists(os.path.join(src, f)):
            shutil.copyfile(os.path.join(src, f), os.path.join(tmp, f))
    work = os.path.join(tmp, srcname)
    board = hold(pcbnew.LoadBoard(work))
    print(f"board {digest(path)}")

    start, start_inv = placement(board, skip=set(GONE)), inventory(board)
    parts = [(r, hold(board.FindFootprintByReference(r))) for r in GONE]
    parts = [(r, f) for r, f in parts if f is not None]
    for _, f in parts:
        check_gone(board, f)

    changed = []
    for r, f in parts:
        x, y = local(f)
        board.Remove(f)
        changed.append(r)
        print(f"delete {r} at ({x:.3f}, {y:.3f})")

    u11 = hold(board.FindFootprintByReference("U11"))
    if u11 is None:
        raise Refused("no U11 on this board")
    for p in map(hold, u11.Pads()):
        if p.GetNumber() in SPARE_PADS and "QSPI" in p.GetPinFunction():
            p.SetPinFunction("")
            changed.append(f"U11.{p.GetNumber()}")

    h3 = hold(board.FindFootprintByReference("H3"))
    if h3 is None:
        edge, (gap, who) = check_site(board, *H3_XY)
        h3 = add_h3(board)
        changed.append("H3")
        print(f"add    H3 at ({H3_XY[0]:.3f}, {H3_XY[1]:.3f}): ring {gap:.3f} from {who}, {edge:.3f} from the edge")
        u21 = hold(board.FindFootprintByReference("U21"))
        if u21 is not None:
            d = min(rect_dist(*H3_XY, rect_of(hold(p.GetBoundingBox()))) for p in map(hold, u21.Pads())) - RING_R
            print(f"       ring {d:.3f} from U21's nearest pad, so the VACT lane beside it is untouched")

    if placement(board, skip=set(GONE) | {"H3"}) != {k: v for k, v in start.items() if k != "H3"} \
            or inventory(board) != start_inv:
        raise Refused("something else changed")
    if not changed:
        print("nothing to do, nothing written")
        if a.out and target != path and not a.dry_run:
            shutil.copyfile(path, target)
        return 0
    if a.dry_run:
        print("dry run, nothing written")
        return 0

    if not pcbnew.SaveBoard(work, board, True):
        raise Refused("pcbnew could not save the working copy")

    again = tempfile.mkdtemp(prefix="bc_eye_noflash_check_")
    check_path = os.path.join(again, srcname)
    shutil.copyfile(work, check_path)
    check = hold(pcbnew.LoadBoard(check_path))
    if placement(check) != placement(board) or inventory(check) != start_inv:
        raise Refused("the saved copy does not read back as written")
    if any(hold(check.FindFootprintByReference(r)) is not None for r in GONE):
        raise Refused("a deleted part reads back")
    back = hold(check.FindFootprintByReference("H3"))
    if back is None or back.GetFPIDAsString() != M2 or any(p.GetNetname() for p in map(hold, back.Pads())):
        raise Refused("H3 does not read back as a plated M2 land with no net")

    side = target + ".apply-no-flash-tmp"
    shutil.copyfile(work, side)
    os.replace(side, target)
    print(f"saved {target}  {digest(target)}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("board")
    ap.add_argument("--out", help="write here instead of over BOARD")
    ap.add_argument("--dry-run", action="store_true", help="report only, write nothing")
    a = ap.parse_args()
    try:
        rc = run(a)
    except Refused as e:
        print(f"REFUSED: {e}", file=sys.stderr)
        rc = 2
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(rc)


if __name__ == "__main__":
    main()
