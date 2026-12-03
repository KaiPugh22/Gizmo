#!/usr/bin/env python3
"""BC-EYE: audit a finished build against the snapshot, the netlist and a DRC report.

    KiCad's python3 check_all.py SNAP.kicad_pcb RESULT.kicad_pcb crown.net DRC.json

Reads only, and opens copies in a fresh temp folder. Three checks, each against what was decided
and not against what the scripts did:

  1. Every footprint against the snapshot. EXPECTED below is the full list of parts allowed to move,
     with where they end up. Anything else that moved, turned, flipped, changed library footprint
     or changed pad shape is a problem. Text and flags are listed but are not problems.
  2. Pad nets against crown.net, read twice: through pcbnew and straight from the file text.
  3. DRC sorted into expected and problem. The expected lists are spelled out here, so a new
     violation lands in problems.
  4. No multi-line text anywhere: the plotter ignores line_spacing, so the Gerber would not match
     the screen. See TWO_LINE in step_front_silk.py.

Coordinates are local mm: board position (170, 20) is the origin. Exit 0 clean, 1 problems.
"""
import collections
import json
import os
import re
import shutil
import sys
import tempfile

import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compare_builds import parse    # noqa: E402

OX, OY = 170.0, 20.0
EPS = 0.002
keep = []

J6_DX = -0.4
J6_GROUP = ["J6"] + [f"R{n}" for n in list(range(16, 24)) + list(range(41, 47))] + [f"C{n}" for n in range(89, 96)]

# ref: (reason, x, y, rot); None keeps the snapshot's value. dx means relative to the snapshot.
EXPECTED = {
    "R75": ("M1, off U24's spot", 20.10, 10.05, 0),
    "U24": ("M1, USB ESD next to J1", 20.80, 8.60, 180),
    "R59": ("M2, turned in place", None, None, 0),
    "C115": ("M3, edge clearance", 44.19, 6.26, None),
    "C118": ("M4, off U5's courtyard", 24.305, 12.83, None),
    "C17": ("M6", 18.725, 22.925, None),
    "J5": ("ROW, collinear with J24", None, 32.00, None),
    "J24": ("ROW, 3.81 from J5 pin 8", 36.72, 32.00, None),
    "R40": ("0.025 south, room for two 0402s", 33.425, 19.45, None),
    "R76": ("0201 to 0402, VBUS sense", 33.60, 17.68, 0),
    "R77": ("0201 to 0402, VBUS sense", 33.60, 18.625, 0),
    "TP1": ("back test pad row", 11.45, 11.15, None),
    "TP2": ("back test pad row", 11.45, 13.69, None),
    "TP3": ("back test pad row", 11.45, 16.23, None),
    "TP4": ("back test pad row", 11.45, 18.77, None),
    "TP5": ("back test pad row", 11.45, 21.31, None),
    "TP10": ("back test pad row", 11.45, 23.85, None),
}
SWAPPED = {"R76": "Resistor_SMD:R_0402_1005Metric", "R77": "Resistor_SMD:R_0402_1005Metric"}
REMOVED = {"U12", "R81"}
ADDED = {"H3": (42.0, 12.7)}
SPARE_U11 = ("11", "15", "17", "27", "45", "47")

# Reasons are for the report; a pair not listed is a problem.
COURTYARD_OK = {
    frozenset(("C6", "R75")): "M1: R75 sits by U24, no clean spot near J1",
    frozenset(("R75", "U10")): "M1: as above",
    frozenset(("J1", "U24")): "M1: U24 is meant to be at J1's ground pins",
    frozenset(("U5", "U24")): "M1: no free 2.3 x 3 mm site near J1",
    frozenset(("C24", "U24")): "M1: as above",
    frozenset(("C112", "U24")): "M1: as above",
    frozenset(("U10", "U24")): "M1: as above",
    frozenset(("C115", "U11")): "M3: the trade for clearing the 0.5 mm edge rule",
}
BEFORE_ROUTING = {"unconnected_items", "via_dangling", "track_dangling"}
LIB_MISMATCH_OK = {
    "C16": "in the snapshot", "U16": "in the snapshot", "J1": "in the snapshot", "U4": "in the snapshot",
    "U26": "in the snapshot, dot for triangle", "U24": "silk trimmed, dot", "Q1": "dot", "Q2": "dot",
    "U22": "dot for triangle", "U25": "dot for triangle", "TP1": "test pad", "TP2": "test pad", "TP3": "test pad", "TP4": "test pad",
    "TP5": "test pad", "TP10": "test pad",
}
SILK_OK = [
    ("silk_edge_clearance", "Segment of J1", "J1's outline overhangs the edge, as the connector does"),
    ("silk_overlap", "Segment of R76", "R76 and D1 outlines touch at one corner"),
]


def hold(x):
    keep.append(x)
    return x


def load(path):
    src, name = os.path.split(os.path.abspath(path))
    folder = tempfile.mkdtemp(prefix="bc_eye_check_")
    stem = os.path.splitext(name)[0]
    for f in (name, stem + ".kicad_pro", stem + ".kicad_dru", "fp-lib-table"):
        if os.path.exists(os.path.join(src, f)):
            shutil.copyfile(os.path.join(src, f), os.path.join(folder, f))
    return hold(pcbnew.LoadBoard(os.path.join(folder, name)))


def facts(board):
    out = {}
    for f in map(hold, board.GetFootprints()):
        p = f.GetPosition()
        pads = []
        for q in map(hold, f.Pads()):
            s, o = q.GetSize(pcbnew.F_Cu), q.GetPosition() - p
            pads.append((q.GetNumber(), pcbnew.ToMM(s.x), pcbnew.ToMM(s.y), q.GetShape(pcbnew.F_Cu), q.GetAttribute()))
        out[f.GetReference()] = {
            "x": pcbnew.ToMM(p.x) - OX, "y": pcbnew.ToMM(p.y) - OY, "rot": f.GetOrientationDegrees() % 360,
            "side": f.GetLayerName(), "fpid": f.GetFPIDAsString(), "value": f.GetValue(), "pads": sorted(pads, key=str),
            "lcsc": f.GetFieldText("LCSC") if f.HasField("LCSC") else "",
            "flags": (f.IsDNP(), f.IsExcludedFromPosFiles(), f.IsExcludedFromBOM()), "fp": f,
        }
    return out


def fmt(f):
    return f"({f['x']:.3f}, {f['y']:.3f}) {f['rot']:g}"


def read_net(path):
    s = open(path).read()
    pins, parts = {}, set(re.findall(r'\(comp \(ref "([^"]+)"\)', s))
    for block in re.split(r'\(net \(code ', s)[1:]:
        name = re.search(r'\(name "([^"]*)"\)', block).group(1)
        for ref, pin in re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', block):
            pins[(ref, pin)] = name
    return pins, parts


def text_pads(path):
    """[(ref, pad, net)] from the file itself, with no pcbnew in between."""
    def unq(t):
        return t[1:-1].replace('\\"', '"') if t.startswith('"') else t

    out = []
    for fp in parse(open(path).read())[1:]:
        if not (isinstance(fp, list) and fp[0] == "footprint"):
            continue
        ref = next(unq(k[2]) for k in fp if isinstance(k, list) and k[:2] == ["property", '"Reference"'])
        for pad in (k for k in fp if isinstance(k, list) and k[0] == "pad"):
            net = next((k for k in pad if isinstance(k, list) and k[0] == "net"), None)
            out.append((ref, unq(pad[1]), unq(net[-1]) if net else ""))
    return out


def check_parts(snap, res, problems):
    print("1. FOOTPRINTS")
    print(f"snapshot {len(snap)}, result {len(res)}; gone {sorted(set(snap) - set(res))}, new {sorted(set(res) - set(snap))}")
    if set(snap) - set(res) != REMOVED:
        problems.append(f"removed parts {sorted(set(snap) - set(res))}")
    if set(res) - set(snap) != set(ADDED):
        problems.append(f"added parts {sorted(set(res) - set(snap))}")
    for ref, (x, y) in ADDED.items():
        if ref in res and (abs(res[ref]["x"] - x) > EPS or abs(res[ref]["y"] - y) > EPS):
            problems.append(f"{ref} at {fmt(res[ref])}")
    moved = []
    for ref in sorted(set(snap) & set(res), key=lambda r: (re.sub(r"\d", "", r), int(re.sub(r"\D", "", r) or 0))):
        a, b = snap[ref], res[ref]
        dx, dy = b["x"] - a["x"], b["y"] - a["y"]
        dr = (b["rot"] - a["rot"]) % 360
        changed = abs(dx) > EPS or abs(dy) > EPS or min(dr, 360 - dr) > 0.01
        if ref in J6_GROUP:
            why, tx, ty, tr = "J6W, group 0.4 west", a["x"] + J6_DX, a["y"], a["rot"]
        elif ref in EXPECTED:
            why, tx, ty, tr = EXPECTED[ref]
            tx = a["x"] if tx is None else tx
            ty = a["y"] if ty is None else ty
            tr = a["rot"] if tr is None else tr % 360
        else:
            why, tx, ty, tr = None, a["x"], a["y"], a["rot"]
        if changed:
            moved.append((ref, fmt(a), fmt(b), dx, dy, dr, why or "UNEXPECTED"))
        if abs(b["x"] - tx) > EPS or abs(b["y"] - ty) > EPS or abs((b["rot"] - tr + 180) % 360 - 180) > 0.01:
            problems.append(f"{ref}: at {fmt(b)}, expected ({tx:.3f}, {ty:.3f}) {tr:g}")
        if a["side"] != b["side"]:
            problems.append(f"{ref}: side {a['side']} to {b['side']}")
        if a["fpid"] != b["fpid"] and SWAPPED.get(ref) != b["fpid"]:
            problems.append(f"{ref}: footprint {a['fpid']} to {b['fpid']}")
        if a["pads"] != b["pads"] and ref not in SWAPPED:
            problems.append(f"{ref}: pad list or shapes changed")
    missing = [r for r in list(EXPECTED) + J6_GROUP if r in snap and not [m for m in moved if m[0] == r]]
    if missing:
        problems.append(f"expected to move, did not: {missing}")
    print(f"moved {len(moved)}")
    print(f"{'part':6}{'snapshot':26}{'result':26}{'dx':>8}{'dy':>8}{'drot':>6}  why")
    for ref, was, now, dx, dy, dr, why in moved:
        print(f"{ref:6}{was:26}{now:26}{dx:8.3f}{dy:8.3f}{dr:6.0f}  {why}")
    print("other changes, none of them a position:")
    for ref in sorted(set(snap) & set(res)):
        a, b = snap[ref], res[ref]
        d = [f"{k} {a[k]!r} to {b[k]!r}" for k in ("value", "lcsc", "fpid") if a[k] != b[k]]
        if a["flags"] != b["flags"]:
            d.append("flags dnp/pos/bom %s to %s" % (a["flags"], b["flags"]))
        if d:
            print(f"  {ref}: " + "; ".join(d))


def check_nets(path, board, res, net_path, problems):
    print("\n2. PAD NETS")
    pins, parts = read_net(net_path)
    bad, seen, count = [], set(), 0
    for ref, f in res.items():
        for p in map(hold, f["fp"].Pads()):
            n = p.GetNumber()
            if n:
                count += 1
                seen.add((ref, n))
                if pins.get((ref, n), "") != p.GetNetname():
                    bad.append(f"{ref}.{n}: board {p.GetNetname()!r}, netlist {pins.get((ref, n), '')!r}")
    tbad, tcount = [], 0
    for ref, pad, net in text_pads(path):
        if pad:
            tcount += 1
            if pins.get((ref, pad), "") != net:
                tbad.append(f"{ref}.{pad}: file {net!r}, netlist {pins.get((ref, pad), '')!r}")
    lost = [k for k in pins if k not in seen]
    print(f"pcbnew: {count} numbered pads, {len(bad)} mismatches. File text: {tcount} pads, {len(tbad)} mismatches.")
    print(f"netlist pins not on the board {len(lost)}; netlist parts {len(parts)}, footprints {len(res)}, "
          f"not in netlist {sorted(set(res) - parts)}, not on board {sorted(parts - set(res))}")
    print(f"nets: netlist {len(set(pins.values()))}, on pads {len({p.GetNetname() for f in res.values() for p in map(hold, f['fp'].Pads()) if p.GetNetname()})}")
    problems += bad + tbad + [f"netlist pin not on board: {k}" for k in lost]
    if set(res) != parts:
        problems.append("board and netlist have different parts")
    # The six spare pads: no net, and no copper of ours on them.
    copper = [t for t in map(hold, board.GetTracks())]
    for p in map(hold, res["U11"]["fp"].Pads()):
        if p.GetNumber() in SPARE_U11:
            hit = [t for t in copper for e in ([t.GetPosition()] if t.Type() == pcbnew.PCB_VIA_T else [t.GetStart(), t.GetEnd()])
                   if p.HitTest(e)]
            if p.GetNetname() or hit:
                problems.append(f"U11.{p.GetNumber()} spare: net {p.GetNetname()!r}, {len(hit)} items on it")
    print(f"U11 spare pads {', '.join(SPARE_U11)}: checked for no net and no via or track")


def check_drc(path, problems):
    print("\n3. DRC")
    d = json.load(open(path))
    rows = collections.Counter()
    for v in d["violations"]:
        names = [i["description"] for i in v["items"]]
        t = v["type"]
        if t == "courtyards_overlap":
            pair = frozenset(n.split()[-1] for n in names)
            ok = COURTYARD_OK.get(pair)
            print(f"  courtyard {' / '.join(sorted(pair))}: {ok or 'NEW'}")
        elif t == "lib_footprint_mismatch":
            ok = LIB_MISMATCH_OK.get(names[0].split()[-1])
        elif t in BEFORE_ROUTING:
            ok = "before routing"
        else:
            ok = next((why for k, who, why in SILK_OK if k == t and any(n.startswith(who) for n in names)), None)
        rows[(t, v["severity"], "expected" if ok else "PROBLEM")] += 1
        if not ok:
            problems.append(f"DRC {t}: {v['description']}: {names}")
    rows[("unconnected_items", "error", "expected")] = len(d["unconnected_items"])
    print(f"{'type':26}{'severity':10}{'count':>6}  sorted")
    for (t, sev, how), n in sorted(rows.items()):
        print(f"{t:26}{sev:10}{n:6}  {how}")
    print(f"{'total':36}{sum(rows.values()):6}")


def main():
    snap_path, res_path, net_path, drc = sys.argv[1:5]
    board = load(res_path)
    snap, res = facts(load(snap_path)), facts(board)
    problems = []
    check_parts(snap, res, problems)
    check_nets(res_path, board, res, net_path, problems)
    check_drc(drc, problems)
    print("\n4. TEXT")
    multi = [m for m in re.findall(r'\(gr_text "((?:[^"\\]|\\.)*)"', open(res_path).read()) if "\\n" in m]
    print(f"multi-line board texts: {len(multi)}")
    problems += [f"multi-line text {m!r}" for m in multi]
    print(f"\nPROBLEMS {len(problems)}")
    for p in problems:
        print("  " + p)
    sys.stdout.flush()
    os._exit(1 if problems else 0)


main()
