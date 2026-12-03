#!/usr/bin/env python3
"""BC-EYE: check a built board against crown.net and compare two DRC reports.

    KiCad's python3 report_1.py BOARD.kicad_pcb crown.net BEFORE.json AFTER.json

Reads only. Coordinates are local mm: board position (170, 20) is the origin.
"""
import collections
import json
import math
import os
import re
import sys

import pcbnew

OX, OY = 170.0, 20.0
keep = []


def hold(x):
    keep.append(x)
    return x


def mm(v):
    return pcbnew.ToMM(v)


def counts(path):
    d = json.load(open(path))
    c = collections.Counter(v["type"] for v in d.get("violations", []))
    c["unconnected_items"] = len(d.get("unconnected_items", []))
    return c


def read_net(path):
    """{(ref, pin): net} and {ref: footprint} from a KiCad s-expression netlist."""
    s = open(path).read()
    pins, parts = {}, {}
    for m in re.finditer(r'\(comp \(ref "([^"]+)"\) \(value "[^"]*"\) \(footprint "([^"]+)"\)', s):
        parts[m.group(1)] = m.group(2)
    for block in re.split(r'\(net \(code ', s)[1:]:
        name = re.search(r'\(name "([^"]*)"\)', block).group(1)
        for ref, pin in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', block):
            pins[(ref, pin)] = name
    return pins, parts


def main():
    board_path, net_path, before, after = sys.argv[1:5]
    b = hold(pcbnew.LoadBoard(board_path))
    pins, parts = read_net(net_path)

    bad, seen = [], set()
    pads = 0
    for f in map(hold, b.GetFootprints()):
        r = f.GetReference()
        for p in map(hold, f.Pads()):
            n = p.GetNumber()
            if not n:
                continue
            pads += 1
            want = pins.get((r, n), "")
            have = p.GetNetname()
            seen.add((r, n))
            if want != have:
                bad.append(f"{r}.{n}: board {have!r}, netlist {want!r}")
        if r in parts and parts[r] != f.GetFPIDAsString():
            bad.append(f"{r}: footprint {f.GetFPIDAsString()}, netlist {parts[r]}")
    missing = [k for k in pins if k not in seen]
    extra = sorted(r for r in (f.GetReference() for f in map(hold, b.GetFootprints())) if r not in parts)
    print(f"pads checked {pads}, nets differ {len(bad)}, netlist pins not on board {len(missing)}, parts not in netlist {extra}")
    for x in bad[:20]:
        print("  ", x)
    for x in missing[:20]:
        print("   missing", x)

    text = open(board_path).read()
    used = {p.GetNetname() for f in map(hold, b.GetFootprints()) for p in map(hold, f.Pads()) if p.GetNetname()}
    print(f"footprints {len(b.GetFootprints())}, netlist parts {len(parts)}, pad nets {len(used)}, "
          f"netlist nets {len(set(pins.values()))}, QSPI in the file {text.count('QSPI')}, "
          f"U12 or R81 on the board {sorted(r for r in ('U12', 'R81') if b.FindFootprintByReference(r))}")

    vias = [t for t in map(hold, b.GetTracks()) if t.Type() == pcbnew.PCB_VIA_T]
    tracks = [t for t in map(hold, b.GetTracks()) if t.Type() != pcbnew.PCB_VIA_T]
    sizes = collections.Counter((round(mm(v.GetWidth(pcbnew.F_Cu)), 3), round(mm(v.GetDrillValue()), 3)) for v in vias)
    print(f"vias {len(vias)} {dict(sizes)}, tracks {len(tracks)}")

    for ref in ("R76", "R77", "R40", "C111", "R79"):
        f = hold(b.FindFootprintByReference(ref))
        print(f"{ref}: ({mm(f.GetPosition().x) - OX:.4f}, {mm(f.GetPosition().y) - OY:.4f}) rot {f.GetOrientationDegrees():.1f} "
              f"{f.GetFPIDAsString()} {f.GetValue()} {f.GetFieldText('LCSC')} {[(p.GetNumber(), p.GetNetname()) for p in map(hold, f.Pads())]}")

    h3 = hold(b.FindFootprintByReference("H3"))
    print(f"H3: ({mm(h3.GetPosition().x) - OX:.4f}, {mm(h3.GetPosition().y) - OY:.4f}) {h3.GetFPIDAsString()} "
          f"{[(p.GetNumber(), p.GetNetname(), p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH) for p in map(hold, h3.Pads())]}")
    u11 = hold(b.FindFootprintByReference("U11"))
    spare = ("11", "15", "17", "27", "45", "47")
    print("U11 spare pads:", [(p.GetNumber(), p.GetNetname()) for p in map(hold, u11.Pads()) if p.GetNumber() in spare])

    def near(refs, name):
        best = (1e9, "")
        for ref in refs:
            f = hold(b.FindFootprintByReference(ref))
            for p in map(hold, f.Pads()):
                q = p.GetPosition()
                for t in vias + tracks:
                    ends = [t.GetPosition()] if t.Type() == pcbnew.PCB_VIA_T else [t.GetStart(), t.GetEnd()]
                    for e in ends:
                        d = mm(int(math.hypot(q.x - e.x, q.y - e.y)))
                        if d < best[0]:
                            best = (d, f"{ref}.{p.GetNumber()}")
        print(f"{name}: nearest via or track end {best[0]:.2f} from {best[1]}")

    near(("R76", "R77"), "R76/R77")
    near(["J6"] + [f"R{n}" for n in list(range(16, 24)) + list(range(41, 47))] + [f"C{n}" for n in range(89, 96)], "J6 group")

    a, c = counts(before), counts(after)
    print(f"{'DRC type':34}{'before':>7}{'after':>7}")
    for k in sorted(set(a) | set(c)):
        print(f"{k:34}{a[k]:7}{c[k]:7}")
    print(f"{'total':34}{sum(a.values()):7}{sum(c.values()):7}")
    sys.stdout.flush()
    os._exit(0)


main()
