#!/usr/bin/env python3
"""BC-EYE: the power part changes of 2026-11-02 on the board.

Run it with KiCad's own Python, on a board that is NOT open in KiCad:

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 \
        apply_power_parts.py BOARD.kicad_pcb [--out OTHER.kicad_pcb] [--dry-run]

Coordinates are local mm: board position (170, 20) is the origin.

    R76, R77  0201 to Resistor_SMD:R_0402_1005Metric, 10R 1%, C25077. Nets, reference, layer
              and fields stay, and pad 1 (VBUS) stays west. The footprint gets a new id; no
              group or DRC exclusion on this board refers to the old one.
    C111      22uF 10V X5R, C86295. Same land, only Value and LCSC change.
    R79       0.5R 1%, C2934295. Same land, only Value and LCSC change.

Why the numbers. The 0402 courtyard is 1.86 x 0.94. R78's courtyard ends at x 32.6675 and R6's
starts at 34.70, so x 33.60 fits both. In y, D1's courtyard ends at 17.205 and R40's starts at
19.075, which is 1.87 for two 0.94 courtyards. So R40 moves 0.025 south, and 0.005 of air stays
at each of the three joins. Nothing else moves.

Idempotent: a board that already has the 0402s and the new values writes nothing, so the file
keeps its hash and its modified time. The R76/R77/R40 moves belong to the swap, so a hand
nudge after it survives a rerun.

It refuses, with nothing written, if:
  * the file it would write is open in KiCad (lock file), unless kicad_live.py is handling that
    (KICAD_LIVE_EDIT=1), or sits in the live PCB folder and KICAD_LIVE_EDIT is not set
  * a part is missing, flipped, locked or on a footprint it does not expect
  * R76 or R77 is not rot 0, with pad 1 on VBUS and pad 2 on VBUS_MCU
  * R76, R77 or R40 is more than 1 mm from its expected spot, or has a track or via on a pad
  * a new pad lands within 0.1 of other-net copper or 0.5 of the board edge
  * any other footprint or item count changed, in memory or on the saved copy read back

The file is written once, at the end, from a working copy in a fresh temp folder. Every pcbnew
wrapper stays referenced until exit and the process leaves through os._exit, so collection
order cannot corrupt SWIG's type table on KiCad 10.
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
STOCK = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/Resistor_SMD.pretty"
R0201 = "Resistor_SMD:R_0201_0603Metric"
R0402 = "Resistor_SMD:R_0402_1005Metric"
TOL = 1.0
MIN_GAP = 0.1
EDGE_GAP = 0.5

VALUES = {"C111": ("22uF 10V X5R", "C86295", "Capacitor_SMD:C_0603_1608Metric"),
          "R79": ("0.5R 1%", "C2934295", "Resistor_SMD:R_1206_3216Metric"),
          "R76": ("10R 1%", "C25077", None),
          "R77": ("10R 1%", "C25077", None)}
# ref: (expected x, y, new x, y)
SWAP = {"R76": (33.43, 17.925, 33.60, 17.68), "R77": (33.425, 18.70, 33.60, 18.625)}
NUDGE = {"R40": (33.425, 19.425, 33.425, 19.45)}
NETS = {"1": "VBUS", "2": "VBUS_MCU"}

_keep = []


def hold(x):
    _keep.append(x)
    return x


class Refused(Exception):
    pass


def mm(v):
    return pcbnew.ToMM(v)


def local(f):
    p = f.GetPosition()
    return mm(p.x) - OX, mm(p.y) - OY


def to_nm(x, y):
    return pcbnew.VECTOR2I(int(round((x + OX) * 1e6)), int(round((y + OY) * 1e6)))


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()[:12]


def placement(board, skip=()):
    out = {}
    for f in map(hold, board.GetFootprints()):
        if f.GetReference() in skip:
            continue
        x, y = local(f)
        out[f.GetReference()] = (round(x, 5), round(y, 5), round(f.GetOrientationDegrees(), 3), f.GetLayer())
    return out


def inventory(board):
    return len(board.GetFootprints()), len(board.GetTracks()), len(list(board.Zones())), len(board.GetDrawings())


def field(f, name):
    return f.GetFieldText(name) if f.HasField(name) else ""


def check_part(board, ref, fpids):
    f = hold(board.FindFootprintByReference(ref))
    if f is None:
        raise Refused(f"{ref} is missing")
    if f.GetFPIDAsString() not in fpids:
        raise Refused(f"{ref} is {f.GetFPIDAsString()}, expected {' or '.join(fpids)}")
    if f.GetLayer() != pcbnew.F_Cu:
        raise Refused(f"{ref} is flipped")
    if f.IsLocked():
        raise Refused(f"{ref} is locked")
    return f


def check_free(board, f):
    """No track or via may sit on a pad that moves: it would stay behind."""
    for p in map(hold, f.Pads()):
        for t in map(hold, board.GetTracks()):
            if t.GetNetCode() == p.GetNetCode() and p.GetNetCode() > 0 and p.HitTest(t.GetCenter() if t.Type() == pcbnew.PCB_VIA_T else t.GetStart()):
                raise Refused(f"{f.GetReference()}.{p.GetNumber()} has copper on it")
            if t.Type() != pcbnew.PCB_VIA_T and t.GetNetCode() == p.GetNetCode() and p.GetNetCode() > 0 and p.HitTest(t.GetEnd()):
                raise Refused(f"{f.GetReference()}.{p.GetNumber()} has copper on it")


def swap(board, ref, new_xy):
    """Put the stock 0402 on the board in R76's or R77's place, keeping what the board knows."""
    old = hold(board.FindFootprintByReference(ref))
    new = hold(pcbnew.FootprintLoad(STOCK, "R_0402_1005Metric"))
    if new is None:
        raise Refused("the stock 0402 footprint did not load")
    new.SetFPIDAsString(R0402)
    nets = {p.GetNumber(): (hold(p.GetNet()), p.GetPinFunction(), p.GetPinType()) for p in map(hold, old.Pads()) if p.GetNumber()}
    keep_ref_visible = old.Reference().IsVisible()
    fields = [(x.GetName(), x.GetText(), x.IsVisible(), x.GetLayer(), x.GetTextHeight(), x.GetTextWidth(), x.GetTextThickness())
              for x in map(hold, old.GetFields()) if x.GetName() not in ("Reference", "Value", "Datasheet", "Description", "KiLib_Generator")]
    attrs = old.GetAttributes()
    board.Remove(old)
    board.Add(new)
    new.SetLayer(pcbnew.F_Cu)
    new.SetPosition(to_nm(*new_xy))
    new.SetOrientationDegrees(0)
    new.SetAttributes(attrs)
    new.SetReference(ref)
    new.SetValue(VALUES[ref][0])
    new.Reference().SetVisible(keep_ref_visible)
    for name, text, vis, layer, h, w, t in fields:
        new.SetField(name, VALUES[ref][1] if name == "LCSC" else text)
        x = hold(new.GetField(name))
        x.SetVisible(vis)
        x.SetLayer(layer)
        x.SetTextHeight(h)
        x.SetTextWidth(w)
        x.SetTextThickness(t)
        x.SetPosition(new.GetPosition())
    for p in map(hold, new.Pads()):
        net, func, kind = nets[p.GetNumber()]
        p.SetNet(net)
        p.SetPinFunction(func)
        p.SetPinType(kind)
    return new


def pad_gaps(board, f):
    """Smallest copper gap and edge gap from f's pads to anything else on its layer."""
    worst = (1e9, "")
    for p in map(hold, f.Pads()):
        for g in map(hold, board.GetFootprints()):
            if g.GetReference() == f.GetReference():
                continue
            for q in map(hold, g.Pads()):
                if not q.IsOnLayer(pcbnew.F_Cu) or (q.GetNetCode() == p.GetNetCode() and p.GetNetCode() > 0):
                    continue
                d = _gap(p, q)
                if d < worst[0]:
                    worst = (d, f"{g.GetReference()}.{q.GetNumber()}")
    return worst


def _gap(p, q):
    """Rectangle gap between two pads, good enough for a refusal at 0.1."""
    a, b = p.GetBoundingBox(), q.GetBoundingBox()
    dx = max(a.GetLeft() - b.GetRight(), b.GetLeft() - a.GetRight(), 0)
    dy = max(a.GetTop() - b.GetBottom(), b.GetTop() - a.GetBottom(), 0)
    return mm(math.hypot(dx, dy))


def run(a):
    path = os.path.abspath(a.board)
    target = os.path.abspath(a.out) if a.out else path
    live = os.environ.get("KICAD_LIVE_EDIT") == "1"
    folder, name = os.path.split(target)
    if not a.dry_run:
        if os.path.exists(os.path.join(folder, f"~{name}.lck")) and not live:
            raise Refused(f"{name} is open in KiCad")
        if target.startswith(LIVE_DIR) and not live:
            raise Refused("that is the live PCB folder; use kicad_live.py or --out")

    tmp = tempfile.mkdtemp(prefix="bc_eye_parts_")
    src, srcname = os.path.split(path)
    stem = os.path.splitext(srcname)[0]
    for f in (stem + ".kicad_pcb", stem + ".kicad_pro", stem + ".kicad_dru", "fp-lib-table"):
        if os.path.exists(os.path.join(src, f)):
            shutil.copyfile(os.path.join(src, f), os.path.join(tmp, f))
    work = os.path.join(tmp, srcname)
    board = hold(pcbnew.LoadBoard(work))
    print(f"board {digest(path)}")

    changed = []
    start = placement(board, skip=set(SWAP) | set(NUDGE))
    start_inv = inventory(board)

    for ref, (value, lcsc, fpid) in VALUES.items():
        f = check_part(board, ref, [fpid] if fpid else [R0201, R0402])
        if ref in SWAP and f.GetFPIDAsString() == R0201:
            continue
        if f.GetValue() != value or field(f, "LCSC") != lcsc:
            print(f"value {ref}: {f.GetValue()} {field(f, 'LCSC')} -> {value} {lcsc}")
            f.SetValue(value)
            f.SetField("LCSC", lcsc)
            changed.append(ref)

    to_swap = [r for r in SWAP if hold(board.FindFootprintByReference(r)).GetFPIDAsString() == R0201]
    if to_swap and set(to_swap) != set(SWAP):
        raise Refused(f"only {to_swap} are still 0201: fix that by hand first")

    if to_swap:
        for ref, (ex, ey, nx, ny) in SWAP.items():
            f = check_part(board, ref, [R0201])
            x, y = local(f)
            if math.hypot(x - ex, y - ey) > TOL:
                raise Refused(f"{ref} is at ({x:.3f}, {y:.3f}), more than {TOL} from ({ex}, {ey})")
            if abs(f.GetOrientationDegrees()) > 0.01:
                raise Refused(f"{ref} is at {f.GetOrientationDegrees()} degrees, expected 0")
            for num, net in NETS.items():
                pad = hold(f.FindPadByNumber(num))
                if pad is None or pad.GetNetname() != net:
                    raise Refused(f"{ref}.{num} is not on {net}")
            check_free(board, f)
        for ref, (ex, ey, nx, ny) in NUDGE.items():
            f = check_part(board, ref, [R0201])
            x, y = local(f)
            if math.hypot(x - ex, y - ey) > TOL:
                raise Refused(f"{ref} is at ({x:.3f}, {y:.3f}), more than {TOL} from ({ex}, {ey})")
            check_free(board, f)
            f.SetPosition(to_nm(x + nx - ex, y + ny - ey))
            print(f"nudge {ref}: ({x:.4f}, {y:.4f}) -> ({x + nx - ex:.4f}, {y + ny - ey:.4f})")
            changed.append(ref)
        for ref, (ex, ey, nx, ny) in SWAP.items():
            x, y = local(hold(board.FindFootprintByReference(ref)))
            new = swap(board, ref, (nx + x - ex, ny + y - ey))
            nx2, ny2 = local(new)
            print(f"swap  {ref}: 0201 ({x:.4f}, {y:.4f}) -> 0402 ({nx2:.4f}, {ny2:.4f})")
            changed.append(ref)
        for ref in list(SWAP) + list(NUDGE):
            f = hold(board.FindFootprintByReference(ref))
            gap, who = pad_gaps(board, f)
            if gap < MIN_GAP - 1e-6:
                raise Refused(f"{ref} lands {gap:.3f} from {who}")
            print(f"gap   {ref}: {gap:.3f} to {who}")
        box = board.GetBoardEdgesBoundingBox()
        for ref in SWAP:
            for p in map(hold, hold(board.FindFootprintByReference(ref)).Pads()):
                b = p.GetBoundingBox()
                edge = min(b.GetLeft() - box.GetLeft(), box.GetRight() - b.GetRight(),
                           b.GetTop() - box.GetTop(), box.GetBottom() - b.GetBottom())
                if mm(edge) < EDGE_GAP:
                    raise Refused(f"{ref}.{p.GetNumber()} lands {mm(edge):.3f} from the edge")

    if placement(board, skip=set(SWAP) | set(NUDGE)) != start or inventory(board) != start_inv:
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

    again = tempfile.mkdtemp(prefix="bc_eye_parts_check_")
    check_path = os.path.join(again, srcname)
    shutil.copyfile(work, check_path)
    check = hold(pcbnew.LoadBoard(check_path))
    if placement(check) != placement(board) or inventory(check) != start_inv:
        raise Refused("the saved copy does not read back as written")
    for ref, (value, lcsc, _) in VALUES.items():
        f = hold(check.FindFootprintByReference(ref))
        if f.GetValue() != value or field(f, "LCSC") != lcsc:
            raise Refused(f"{ref} does not read back with its new value")
    for ref in SWAP:
        f = hold(check.FindFootprintByReference(ref))
        if f.GetFPIDAsString() != R0402 or field(f, "Fit") != "JLC":
            raise Refused(f"{ref} does not read back as the 0402")
        for num, net in NETS.items():
            if hold(f.FindPadByNumber(num)).GetNetname() != net:
                raise Refused(f"{ref}.{num} does not read back on {net}")

    side = target + ".apply-parts-tmp"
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
