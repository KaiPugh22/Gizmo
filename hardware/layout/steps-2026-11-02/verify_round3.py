#!/usr/bin/env python3
"""BC-EYE verification round 3: nets and copper. Reads a board and recomputes everything itself.

Run it with KiCad's own Python, on a copy, never on the live board:

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 \
        verify_round3.py BOARD.kicad_pcb --netlist crown.net --snapshot SNAP.kicad_pcb \
        --pinmap kicad_pinmap.py [--old-netlist OLD.net] [--work DIR]

It parses the netlist and the board text with its own reader, measures copper with shapely from pcbnew
items, and never saves the board it is given. --work DIR copies the board there and runs kicad-cli DRC,
once as stored and once with a refill, and compares the two fills. Nothing else is written.

Prints PASS, FAIL or NOTE per check and exits 1 if any check failed. Local mm: board position (170, 20)
is (0, 0). Files under ~/Documents can be iCloud-evicted: `brctl download` this script if it stalls.
"""
import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter, defaultdict

import pcbnew
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely.validation import make_valid

OX, OY = 170.0, 20.0
CU = [("F.Cu", pcbnew.F_Cu), ("In1.Cu", pcbnew.In1_Cu), ("In2.Cu", pcbnew.In2_Cu), ("B.Cu", pcbnew.B_Cu)]
CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"

SPARE = ("11", "15", "17", "27", "45", "47")
QSPI = ("QSPI_SCK", "QSPI_CS", "QSPI_IO0", "QSPI_IO1", "QSPI_IO2", "QSPI_IO3")
PARTS = {"C111": ("22uF 10V X5R", "C86295", "Capacitor_SMD:C_0603_1608Metric"),
         "R79": ("0.5R 1%", "C2934295", "Resistor_SMD:R_1206_3216Metric"),
         "R76": ("10R 1%", "C25077", "Resistor_SMD:R_0402_1005Metric"),
         "R77": ("10R 1%", "C25077", "Resistor_SMD:R_0402_1005Metric")}
LF_PORTS = {"P0.02", "P0.03", "P0.09", "P0.10", "P0.28", "P0.29", "P0.30", "P0.31", "P1.01", "P1.02", "P1.03", "P1.04",
            "P1.05", "P1.06", "P1.07", "P1.10", "P1.11", "P1.12", "P1.13", "P1.14", "P1.15"}
FAST = re.compile(r"SCLK|SCK|MOSI|MISO|QSPI|SDA|SCL|USB|TXD|RXD")
J6_GROUP = {"J6"} | {f"C{n}" for n in range(89, 96)} | {f"R{n}" for n in range(16, 24)} | {f"R{n}" for n in range(41, 47)}
MOVED_OK = J6_GROUP | {"U24", "R75", "R59", "C115", "C118", "C17", "J5", "J24", "R40", "R76", "R77",
                       "TP1", "TP2", "TP3", "TP4", "TP5", "TP10"}
EXPECTED_COURTYARDS = {frozenset(p) for p in (("C6", "R75"), ("R75", "U10"), ("J1", "U24"), ("C115", "U11"), ("U5", "U24"),
                                              ("C24", "U24"), ("C112", "U24"), ("U10", "U24"))}
EXPECTED_OFF_SIDE = {"D1.1", "R59.2", "C117.2", "J1.SH"}

fails = []


def check(ok, what, detail=""):
    print(("PASS  " if ok else "FAIL  ") + what + (f"  [{detail}]" if detail else ""))
    if not ok:
        fails.append(what)


def note(what):
    print("NOTE  " + what)


# ---------------------------------------------------------------- own s-expression reader

TOK = re.compile(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+')


def parse(path):
    stack, cur = [], []
    for t in TOK.findall(open(path, encoding="utf-8").read()):
        if t == "(":
            stack.append(cur)
            cur = []
        elif t == ")":
            p = stack.pop()
            p.append(cur)
            cur = p
        else:
            cur.append(t)
    return cur[0]


def unq(s):
    return s[1:-1].replace('\\"', '"') if isinstance(s, str) and s.startswith('"') else s


def kids(n, name):
    return [k for k in n if isinstance(k, list) and k and k[0] == name]


def one(n, name):
    k = kids(n, name)
    return k[0] if k else None


def canon(n, drop=("uuid", "tstamp")):
    if not isinstance(n, list):
        return n
    return "(" + " ".join(canon(k, drop) for k in n if not (isinstance(k, list) and k and k[0] in drop)) + ")"


def fp_ref(fp):
    return next(unq(p[2]) for p in kids(fp, "property") if unq(p[1]) == "Reference")


def netlist(path):
    tree = parse(path)
    comps, node = {}, {}
    for c in kids(one(tree, "components"), "comp"):
        d = {"value": unq(one(c, "value")[1]), "footprint": unq(one(c, "footprint")[1])}
        for fs in kids(c, "fields"):
            for f in kids(fs, "field"):
                d[unq(one(f, "name")[1])] = unq(f[2]) if len(f) > 2 else ""
        comps[unq(one(c, "ref")[1])] = d
    names = set()
    for n in kids(one(tree, "nets"), "net"):
        name = unq(one(n, "name")[1])
        names.add(name)
        for nd in kids(n, "node"):
            key = (unq(one(nd, "ref")[1]), unq(one(nd, "pin")[1]))
            if key in node:
                raise SystemExit(f"netlist has {key} on two nets")
            node[key] = name
    return comps, node, names


# ---------------------------------------------------------------- shapely from pcbnew, local mm

def lp(p):
    return (pcbnew.ToMM(p.x) - OX, pcbnew.ToMM(p.y) - OY)


def ring(line):
    return [lp(line.CPoint(i)) for i in range(line.PointCount())]


def to_polys(sps):
    s = pcbnew.SHAPE_POLY_SET(sps)
    s.Unfracture()
    out = []
    for i in range(s.OutlineCount()):
        ext = ring(s.Outline(i))
        if len(ext) >= 3:
            p = Polygon(ext, [ring(s.Hole(i, h)) for h in range(s.HoleCount(i))])
            out.append(p if p.is_valid else make_valid(p))
    return out


def shape(item, layer):
    s = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(s, layer, 0, pcbnew.FromMM(0.002), pcbnew.ERROR_INSIDE)
    return unary_union(to_polys(s)) if s.OutlineCount() else None


class Item:
    def __init__(self, kind, name, net, geo, owner="", drill=None, obj=None):
        self.kind, self.name, self.net, self.geo, self.owner, self.drill, self.obj = kind, name, net, geo, owner, drill, obj


def collect(board):
    items = []
    for f in board.GetFootprints():
        r = f.GetReference()
        for p in f.Pads():
            geo = {n: shape(p, l) for n, l in CU if p.IsOnLayer(l)}
            geo = {k: v for k, v in geo.items() if v is not None and not v.is_empty}
            drill = None
            if p.GetDrillSizeX() > 0:
                pos = lp(p.GetPosition())
                d = min(p.GetDrillSizeX(), p.GetDrillSizeY())
                if p.GetDrillSizeX() == p.GetDrillSizeY():
                    drill = Point(pos).buffer(pcbnew.ToMM(d) / 2, 32)
                else:
                    h = p.GetEffectiveHoleShape()
                    drill = LineString([lp(h.GetSeg().A), lp(h.GetSeg().B)]).buffer(pcbnew.ToMM(h.GetWidth()) / 2, 32)
            if geo or drill is not None:
                items.append(Item("pad", f"{r}.{p.GetNumber()}", p.GetNetname(), geo, r, drill, p))
    for t in board.GetTracks():
        if isinstance(t, pcbnew.PCB_VIA):
            pos = lp(t.GetPosition())
            c = Point(pos).buffer(pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu)) / 2, 32)
            d = Point(pos).buffer(pcbnew.ToMM(t.GetDrillValue()) / 2, 32)
            items.append(Item("via", f"via({pos[0]:.3f},{pos[1]:.3f})", t.GetNetname(), {n: c for n, _ in CU}, "", d, t))
        else:
            s, e = lp(t.GetStart()), lp(t.GetEnd())
            g = LineString([s, e]).buffer(pcbnew.ToMM(t.GetWidth()) / 2)
            items.append(Item("track", f"track({s[0]:.2f},{s[1]:.2f})", t.GetNetname(), {t.GetLayerName(): g}, "", None, t))
    for n, l in CU:
        for z in board.Zones():
            if z.GetIsRuleArea() or not z.IsOnLayer(l):
                continue
            for i, p in enumerate(to_polys(z.GetFilledPolysList(l))):
                items.append(Item("fill", f"{z.GetZoneName()}#{i}", z.GetNetname(), {n: p}, "", None, z))
    return items


def fill_table(board):
    out = defaultdict(list)
    for n, l in CU:
        for z in board.Zones():
            if not z.GetIsRuleArea() and z.IsOnLayer(l):
                out[(n, z.GetZoneName())] += to_polys(z.GetFilledPolysList(l))
    return out


# ---------------------------------------------------------------- the checks

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("board")
    ap.add_argument("--netlist", required=True)
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--pinmap", required=True, help="kicad_pinmap.py, read as text and never run")
    ap.add_argument("--old-netlist", help="the netlist before the GPIO moves, to list them")
    ap.add_argument("--work", help="directory for DRC copies; without it DRC and the refill are skipped")
    a = ap.parse_args()

    comps, node, netnames = netlist(a.netlist)
    b = pcbnew.LoadBoard(a.board)
    A, S = parse(a.board), parse(a.snapshot)
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    afp = {fp_ref(f): f for f in kids(A, "footprint")}
    sfp = {fp_ref(f): f for f in kids(S, "footprint")}
    text = open(a.board, encoding="utf-8").read()
    items = collect(b)
    by = defaultdict(list)
    for it in items:
        for n in it.geo:
            by[n].append(it)
    pads = [i for i in items if i.kind == "pad"]
    vias = [i for i in items if i.kind == "via"]

    print("--- counts and pad nets")
    pnets = {str(n) for n in b.GetNetsByName().keys()} - {""}
    check(len(fps) == 144 and len(comps) == 144 and set(fps) == set(comps), "144 footprints, same refs as the netlist", f"{len(fps)}, {len(comps)}")
    check(pnets == netnames and len(pnets) == 109, "109 nets, same names as the netlist", f"{len(pnets)}")
    wrong, seen = [], set()
    for r, f in afp.items():
        for p in kids(f, "pad"):
            num, nn = unq(p[1]), one(p, "net")
            nn = unq(nn[1]) if nn else ""
            if (r, num) in node:
                seen.add((r, num))
                if node[(r, num)] != nn:
                    wrong.append((r, num, nn))
            elif nn:
                wrong.append((r, num, nn))
    check(not wrong and seen == set(node), "every pad in the board text matches the netlist", f"{len(seen)} nodes, wrong {wrong}")
    wrong = [(i.name, i.net) for i in pads if i.obj.GetNumber() and node.get((i.owner, i.obj.GetNumber()), "") != i.net]
    check(not wrong, "every pad through pcbnew matches the netlist", str(wrong))
    wrong = [r for r, f in fps.items() if f.GetValue() != comps[r]["value"] or f.GetFPIDAsString() != comps[r]["footprint"]]
    check(not wrong, "value and footprint of every part match the netlist", str(wrong))

    print("--- the four parts")
    for r, (val, lcsc, fpid) in PARTS.items():
        f = fps[r]
        have = next((x.GetText() for x in f.GetFields() if x.GetName() == "LCSC"), "")
        check((f.GetValue(), have, f.GetFPIDAsString()) == (val, lcsc, fpid), f"{r} is {val}, {lcsc}, {fpid}", f"{f.GetValue()}, {have}")
    for r in ("R76", "R77"):
        got = sorted((p.GetNumber(), round(pcbnew.ToMM(p.GetSizeX()), 3), round(pcbnew.ToMM(p.GetSizeY()), 3)) for p in fps[r].Pads())
        check(got == [("1", 0.54, 0.64), ("2", 0.54, 0.64)], f"{r} has the library 0402 land", str(got))

    def land(fp):
        out = Counter()
        for p in kids(fp, "pad"):
            q = [k for k in p if not (isinstance(k, list) and k and k[0] in ("uuid", "tstamp", "net", "pinfunction", "pintype"))]
            q = [(k[:3] if isinstance(k, list) and k[0] == "at" else k) for k in q]
            out[canon(q)] += 1
        return out

    for r in ("C111", "R79"):
        check(land(afp[r]) == land(sfp[r]), f"{r} keeps its land")

    print("--- vias")
    wrong, sizes, fan, other = [], Counter(), [], []
    for v in vias:
        pos = Point(lp(v.obj.GetPosition()))
        size = (round(pcbnew.ToMM(v.obj.GetWidth(pcbnew.F_Cu)), 3), round(pcbnew.ToMM(v.obj.GetDrillValue()), 3))
        sizes[size] += 1
        served = [p for p in pads if p.obj.GetDrillSizeX() == 0 and any(n in v.geo and g.intersects(pos) for n, g in p.geo.items())]
        for p in served:
            if p.net != v.net:
                wrong.append((v.name, v.net, p.name, p.net))
        (fan if any(p.owner == "U11" for p in served) else other).append((v, size, served))
    check(not wrong, "every via sits on a pad of its own net", str(wrong))
    check(all(s == (0.4, 0.2) for _, s, _ in fan), "U11 fan-out vias are 0.40/0.20", f"{len(fan)} vias")
    if other:
        note(f"{len(other)} vias outside U11 are {sorted({s for _, s, _ in other})}: {[v.name for v, _, _ in other]}")
    raw = {(float(one(v, 'at')[1]), float(one(v, 'at')[2])): unq(one(v, "net")[1]) for v in kids(A, "via")}
    wrong = [v.name for v in vias if raw.get((pcbnew.ToMM(v.obj.GetPosition().x), pcbnew.ToMM(v.obj.GetPosition().y))) not in (v.net,)]
    check(not wrong, "via nets in the text are the nets pcbnew shows", str(wrong))
    setup = one(A, "setup")
    flags = (one(setup, "capping")[1], one(setup, "filling")[1])
    override = [canon(v)[:70] for v in kids(A, "via") if one(v, "capping") or one(v, "filling")]
    check(flags == ("yes", "yes") and not override, "board says capping yes and filling yes, no via overrides it", str(flags))
    if not one(setup, "stackup"):
        note("no (stackup) block: the capping and filling flags are in (setup), which is where KiCad keeps them")

    print("--- antenna keep-out")
    kz = [z for z in fps["U11"].Zones() if "antenna" in z.GetZoneName()]
    check(len(kz) == 1, "one antenna keep-out on U11")
    KO = unary_union(to_polys(kz[0].Outline()))
    check(sorted(b.GetLayerName(l) for l in kz[0].GetLayerSet().Seq()) == ["B.Cu", "F.Cu", "In1.Cu", "In2.Cu"], "keep-out is on all four layers")
    hits = [(i.name, i.net, n, round(g.intersection(KO).area, 6)) for i in items if i.owner != "U11" for n, g in i.geo.items() if g.intersection(KO).area > 1e-6]
    check(not hits, "no copper of anything but U11 itself inside the keep-out", str(hits))
    u11in = sorted({i.obj.GetNumber() for i in pads if i.owner == "U11" for g in i.geo.values() if g.intersection(KO).area > 1e-6}, key=int)
    netted = [p for p in u11in if node.get(("U11", p))]
    check(not netted, "U11's own pads inside the keep-out carry no net", f"pads {u11in}")

    print("--- ground split")
    for n, _ in CU:
        mf = [i.geo[n] for i in by[n] if i.kind == "fill" and i.net == "GND_MAIN"]
        ef = [i.geo[n] for i in by[n] if i.kind == "fill" and i.net == "GND_EEG"]
        if mf and ef:
            d = min(x.distance(y) for x in mf for y in ef)
            check(d >= 0.2, f"{n}: GND_MAIN and GND_EEG pours do not touch", f"gap {d:.3f}")
        else:
            note(f"{n}: pours MAIN {len(mf)}, EEG {len(ef)}, so nothing to measure")
    shorts = []
    for n, _ in CU:
        its = by[n]
        for x in range(len(its)):
            for y in range(x + 1, len(its)):
                p, q = its[x], its[y]
                if p.net == q.net or (p.owner and p.owner == q.owner):
                    continue
                if p.geo[n].distance(q.geo[n]) < 1e-6:
                    shorts.append((n, p.name, p.net, q.name, q.net))
    check(not shorts, "no two nets touch on any layer", str(shorts[:8]))
    both = sorted(r for r in comps if {"GND_MAIN", "GND_EEG"} <= {v for k, v in node.items() if k[0] == r})
    check(both == ["NT1"], "NT1 is the only part on both grounds", str(both))
    tie = {i.obj.GetNumber(): i.net for i in pads if i.owner == "NT1"}
    check(set(tie.values()) == {"GND_MAIN", "GND_EEG"} and fps["NT1"].IsNetTie(), "NT1 is a net tie across the two grounds", str(tie))

    print("--- fills")
    ft = fill_table(b)
    for (n, name), polys in sorted(ft.items()):
        check(len(polys) == 1, f"{name} on {n} is one region", f"{len(polys)}, {unary_union(polys).area:.1f} mm2")
    for net in ("GND_EEG", "GND_MAIN"):
        nodes = [i for i in items if i.net == net]
        par = list(range(len(nodes)))

        def find(x):
            while par[x] != x:
                par[x] = par[par[x]]
                x = par[x]
            return x

        for x in range(len(nodes)):
            for y in range(x + 1, len(nodes)):
                if any(nodes[x].geo[n].distance(nodes[y].geo[n]) < 1e-5 for n in set(nodes[x].geo) & set(nodes[y].geo)):
                    par[find(x)] = find(y)
        groups = defaultdict(list)
        for x, it in enumerate(nodes):
            groups[find(x)].append(it)
        with_fill = [g for g in groups.values() if any(i.kind == "fill" for i in g)]
        check(len(with_fill) == 1, f"{net}: all its pours are one connected piece", f"{sum(i.kind == 'fill' for i in with_fill[0])} pours, {len(with_fill[0])} items")
        stray = [i.name for g in groups.values() if g is not with_fill[0] for i in g if i.kind != "pad"]
        check(not stray, f"{net}: every via and track reaches the pour", str(stray))
        loose = [i.name for g in groups.values() if g is not with_fill[0] for i in g]
        note(f"{net}: {len(groups) - 1} pad groups still to route to it: {len(loose)} pads")
    for r in ("U11", "U10", "U6"):
        short = []
        for i in pads:
            if i.owner == r and i.net.startswith("GND"):
                g = next(iter(i.geo.values()))
                cover = sum(g.intersection(f.geo["In1.Cu"]).area for f in by["In1.Cu"] if f.kind == "fill" and f.net == i.net) / g.area
                if cover < 0.99:
                    short.append((i.name, round(cover, 2)))
        check(not short, f"{r}: In1 pour of its own net under every ground pad", str(short))
    fl = {i.net: i.geo["In1.Cu"] for i in by["In1.Cu"] if i.kind == "fill"}
    off = set()
    for i in pads:
        if i.net in fl and not any(g.distance(fl[i.net]) < 1e-5 for n, g in i.geo.items() if n == "In1.Cu") and "In1.Cu" not in i.geo:
            c = Point(lp(i.obj.GetPosition())).buffer(0.2)
            if c.intersection(fl[i.net]).area / c.area < 0.6:
                off.add(i.name)
        elif i.net in fl and "In1.Cu" in i.geo and i.geo["In1.Cu"].distance(fl[i.net]) > 1e-5:
            off.add(i.name)
    check(off <= EXPECTED_OFF_SIDE, "only the known pads sit off their own pour", str(sorted(off)))

    print("--- GPIO")
    t = open(a.pinmap).read()
    m = re.search(r'"P1\.15": "51"', t)
    pinmap = ast.literal_eval(re.sub(r"#.*", "", t[t.rfind("{", 0, m.start()):t.index("}", m.start()) + 1]))
    port = {v: k for k, v in pinmap.items() if re.match(r"P[01]\.\d\d", k)}
    upad = {p.GetNumber(): p.GetNetname() for p in fps["U11"].Pads()}
    wrong = [(k, v) for k, v in upad.items() if v != node.get(("U11", k), "")]
    check(not wrong, "each U11 pad matches the netlist", str(wrong))
    on15 = {port[k]: v for k, v in upad.items() if k in port and port[k] in ("P1.13", "P1.14", "P1.15") and v}
    check(not any(FAST.search(v) for v in on15.values()), "no fast net on P1.13 to P1.15", str(on15))
    lf = {port[k]: v for k, v in upad.items() if k in port and port[k] in LF_PORTS and v}
    check(not any(FAST.search(v) for v in lf.values()), "no fast net on any of the 21 low-frequency ports", str(sorted(lf.items())))
    if a.old_netlist:
        _, old, _ = netlist(a.old_netlist)
        was = {v: port[k[1]] for k, v in old.items() if k[0] == "U11" and k[1] in port}
        now = {v: port[k] for k, v in upad.items() if k in port and v}
        moved = {n: (was.get(n), now[n]) for n in now if was.get(n) != now[n]}
        check(len(moved) == 16, "16 GPIO moves against the old netlist", str(moved))
        others = {k for k in set(old) | set(node) if old.get(k) != node.get(k) and k[0] not in ("U11", "U12", "R81")}
        check(not others, "no node changed outside U11, U12 and R81", str(sorted(others)))

    print("--- U12, R81, QSPI")
    check("U12" not in fps and "R81" not in fps, "U12 and R81 are gone")
    check(not any(q in text for q in QSPI) and "QSPI" not in text, "no QSPI name anywhere in the board file")
    check(re.search(r"\bR81\b", text) is None, "no R81 anywhere in the board file")
    left = [text[max(0, h.start() - 30):h.end() + 2].replace("\n", " ") for h in re.finditer(r"\bU12\b", text)]
    if left:
        note(f"U12 still appears {len(left)} time(s) in the file: {left}")
    u = {p.GetNumber(): p for p in fps["U11"].Pads()}
    for s in SPARE:
        g = shape(u[s], pcbnew.F_Cu)
        near = [i.name for i in items if i.owner != "U11" and "F.Cu" in i.geo and i.geo["F.Cu"].distance(g) < 0.02]
        holes = [i.name for i in items if i.drill is not None and i.drill.distance(g) < 0.02]
        check(u[s].GetNetname() == "" and not near and not holes and ("U11", s) not in node, f"U11 pad {s} has no net, no via, no track")

    print("--- H3")
    h = next(i for i in pads if i.owner == "H3")
    hpos = lp(h.obj.GetPosition())
    check(abs(hpos[0] - 42.0) < 0.5 and abs(hpos[1] - 12.7) < 0.5, "H3 is near (42.0, 12.7)", f"{hpos[0]:.3f}, {hpos[1]:.3f}")
    check(h.net == "" and fps["H3"].GetFPIDAsString() == fps["H1"].GetFPIDAsString(), "H3 has no net and matches H1")
    ring3 = next(iter(h.geo.values()))
    dmin = min((i.geo[n].distance(h.geo[n]), i.name, n) for n in h.geo for i in by[n] if i is not h)
    check(dmin[0] >= 0.2, "H3 copper clears all other copper", f"{dmin[0]:.3f} to {dmin[1]} on {dmin[2]}")
    ok, outl = True, pcbnew.SHAPE_POLY_SET()
    b.GetBoardPolygonOutlines(outl, False)
    edge = unary_union(to_polys(outl)).exterior
    check(edge.distance(ring3) >= 0.5, "H3 copper clears the board edge", f"{edge.distance(ring3):.3f}")
    check(ring3.distance(KO) >= 1, "H3 is clear of the keep-out", f"{ring3.distance(KO):.3f}")

    print("--- against the snapshot")
    check(set(sfp) - set(afp) == {"U12", "R81"} and set(afp) - set(sfp) == {"H3"}, "gone U12 and R81, new H3 and nothing else")
    moved = {}
    for r in set(afp) & set(sfp):
        pa, ps = one(afp[r], "at"), one(sfp[r], "at")
        if pa[1:] != ps[1:]:
            moved[r] = (ps[1:], pa[1:])
    check(set(moved) <= MOVED_OK, "only the listed parts moved", f"{len(moved)} moved, unlisted {sorted(set(moved) - MOVED_OK)}")
    j6 = {r: float(moved[r][1][0]) - float(moved[r][0][0]) for r in J6_GROUP}
    check(len(j6) == 22 and all(abs(v + 0.4) < 1e-6 for v in j6.values()), "the J6 group of 22 went exactly 0.4 west")
    SILK = ("F.SilkS", "B.SilkS")
    lost = []
    for r in set(afp) & set(sfp):
        if r not in ("R76", "R77") and land(afp[r]) != land(sfp[r]):
            lost.append(r)
        if unq(one(afp[r], "layer")[1]) != unq(one(sfp[r], "layer")[1]):
            lost.append(r + " side")
    check(not lost, "no part changed side or land, apart from R76 and R77", str(lost))
    changed = Counter()
    for r in set(afp) & set(sfp):
        for sign, x, y in (("-", sfp[r], afp[r]), ("+", afp[r], sfp[r])):
            keys = ("fp_line", "fp_rect", "fp_circle", "fp_arc", "fp_poly", "fp_text", "zone", "model", "net_tie_pad_groups")
            cx = Counter(canon(k) for k in x if isinstance(k, list) and k and k[0] in keys)
            cy = Counter(canon(k) for k in y if isinstance(k, list) and k and k[0] in keys)
            for q in cx - cy:
                mm_ = re.search(r'\(layers? "([^"]+)"', q)
                lay = mm_.group(1) if mm_ else q.split()[0]
                if lay not in SILK:
                    changed[(r, sign, lay)] += 1
    expected = re.compile(r"^(R76|R77|TP\d+|R59|R75|U24)$")
    odd = sorted(k for k in changed if not expected.match(k[0]))
    check(not odd, "footprint art outside silk changed only on R76, R77, the test pads and rotated parts' fab text", str(odd))
    for kind in ("gr_line", "gr_arc", "gr_rect"):
        ca = Counter(canon(k) for k in kids(A, kind) if "Edge.Cuts" in canon(k))
        cs = Counter(canon(k) for k in kids(S, kind) if "Edge.Cuts" in canon(k))
        check(ca == cs, f"board outline {kind} unchanged", str(sum(ca.values())))
    for kind in ("segment", "arc", "via", "zone"):
        check(not kids(S, kind), f"snapshot had no top-level {kind} to lose")

    if a.work:
        print("--- DRC and refill, on copies")
        os.makedirs(a.work, exist_ok=True)
        base = os.path.splitext(a.board)[0]
        for tag in ("stored", "refill"):
            d = os.path.join(a.work, tag)
            os.makedirs(d, exist_ok=True)
            for ext in (".kicad_pcb", ".kicad_pro", ".kicad_dru"):
                shutil.copyfile(base + ext, os.path.join(d, "b" + ext))
            lib = os.path.join(os.path.dirname(a.board), "fp-lib-table")
            if os.path.exists(lib):
                shutil.copyfile(lib, os.path.join(d, "fp-lib-table"))
        def drc(tag, *extra):
            d = os.path.join(a.work, tag)
            subprocess.run([CLI, "pcb", "drc", "--format", "json", "--all-track-errors", "--severity-all", *extra,
                            "-o", os.path.join(d, "drc.json"), os.path.join(d, "b.kicad_pcb")], check=True, capture_output=True)
            return json.load(open(os.path.join(d, "drc.json")))
        r1 = drc("stored")
        r2 = drc("refill", "--refill-zones", "--save-board")
        for tag, r in (("stored", r1), ("refilled", r2)):
            c = Counter((v["type"], v["severity"]) for v in r["violations"])
            bad = [k for k in c if k[1] == "error" and k[0] != "courtyards_overlap"]
            check(not bad, f"DRC, {tag}: no error but courtyards", str(dict(c)))
            yards = {frozenset(i["description"].replace("Footprint ", "") for i in v["items"]) for v in r["violations"] if v["type"] == "courtyards_overlap"}
            check(yards <= EXPECTED_COURTYARDS, f"DRC, {tag}: courtyard errors are the 8 known ones", str(len(yards)))
            un = Counter(re.search(r"\[([^\]]+)\]", v["items"][0]["description"]).group(1) for v in r["unconnected_items"])
            note(f"DRC, {tag}: {len(r['unconnected_items'])} unconnected, GND_EEG {un.get('GND_EEG')}, GND_MAIN {un.get('GND_MAIN')}")
        b2 = pcbnew.LoadBoard(os.path.join(a.work, "refill", "b.kicad_pcb"))
        ft2 = fill_table(b2)
        for k in sorted(ft):
            d = unary_union(ft[k]).symmetric_difference(unary_union(ft2[k])).area
            check(d < 0.01, f"stored fill equals a fresh refill: {k[1]}", f"{d:.4f} mm2")

    print(f"\n{len(fails)} failed" + (": " + "; ".join(fails) if fails else ""))
    sys.exit(1 if fails else 0)


main()
