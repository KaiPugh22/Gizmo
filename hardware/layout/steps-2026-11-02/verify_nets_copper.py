#!/usr/bin/env python3
"""BC-EYE verification: nets and copper. Reads the board and recomputes everything itself.

Run it with KiCad's own Python, on a copy, never on the live board:

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 \
        verify_nets_copper.py BOARD.kicad_pcb --netlist crown.net --snapshot SNAP.kicad_pcb \
        --pinmap kicad_pinmap.py [--sunstone isp1807.py] [--alloc gpio_alloc.json] \
        [--refill --work DIR] [--json OUT.json]

It parses crown.net with its own reader and measures copper with shapely, so nothing here leans on the
step scripts or on DRC's rule exceptions. --refill also runs kicad-cli DRC with a zone refill on a copy
under DIR and compares that fill with the stored one. It writes nothing except inside DIR and OUT.json.

Prints one PASS, FAIL or NOTE line per check and exits 1 if any check failed. Local coordinates: board
position (170, 20) is (0, 0). Safe to run twice: it never saves the board it is given.
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict

import pcbnew
from shapely import make_valid
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

OX, OY = 170.0, 20.0
KICAD_CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
CU = [("F.Cu", pcbnew.F_Cu), ("In1.Cu", pcbnew.In1_Cu), ("In2.Cu", pcbnew.In2_Cu), ("B.Cu", pcbnew.B_Cu)]

SPARE = ("11", "15", "17", "27", "45", "47")
QSPI = ("QSPI_SCK", "QSPI_CS", "QSPI_IO0", "QSPI_IO1", "QSPI_IO2", "QSPI_IO3")
PARTS = {
    "C111": ("22uF 10V", "C86295", "Capacitor_SMD:C_0603_1608Metric"),
    "R79": ("0.5R", "C2934295", "Resistor_SMD:R_1206_3216Metric"),
    "R76": ("10R", "C25077", "Resistor_SMD:R_0402_1005Metric"),
    "R77": ("10R", "C25077", "Resistor_SMD:R_0402_1005Metric"),
}
# Nordic's 21 "standard drive, low frequency I/O only" ports.
LF_PORTS = {"P0.02", "P0.03", "P0.09", "P0.10", "P0.28", "P0.29", "P0.30", "P0.31", "P1.01", "P1.02", "P1.03",
            "P1.04", "P1.05", "P1.06", "P1.07", "P1.10", "P1.11", "P1.12", "P1.13", "P1.14", "P1.15"}
FAST_NET = re.compile(r"SCLK|SCK|MOSI|MISO|QSPI|SDA|SCL|USB|UART|TXD|RXD")
J6_GROUP = {"J6"} | {f"C{n}" for n in range(89, 96)} | {f"R{n}" for n in range(16, 24)} | {f"R{n}" for n in range(41, 47)}
# ref: (dx, dy, turn) against the snapshot, every listed move.
MOVES = {"C115": (-0.235, 0, 0), "C118": (0, 0.03, 0), "C17": (0.1, 0, 0), "J24": (-0.005, 0.025, 0), "J5": (0, 0.05, 0),
         "R40": (0, 0.025, 0), "R59": (0, 0, 180), "R75": (-0.1125, 1.3, 180), "R76": (0.17, -0.245, 0),
         "R77": (0.175, -0.075, 0), "U24": (10.35, 0.8875, 90)}
MOVES.update({r: (-0.4, 0, 0) for r in J6_GROUP})
TP_ROW = {"TP1": 11.15, "TP2": 13.69, "TP3": 16.23, "TP4": 18.77, "TP5": 21.31, "TP10": 23.85}


def mm(v):
    return pcbnew.ToMM(v)


def lc(p):
    return (round(mm(p.x) - OX, 4), round(mm(p.y) - OY, 4))


def L(x, y):
    return (x * 1e-6 - OX, y * 1e-6 - OY)


def sexpr(path):
    text = open(path, encoding="utf-8").read()
    stack, cur = [], []
    for tok in re.findall(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+', text):
        if tok == "(":
            stack.append(cur)
            cur = []
        elif tok == ")":
            parent = stack.pop()
            parent.append(cur)
            cur = parent
        else:
            cur.append(tok[1:-1].replace('\\"', '"') if tok[0] == '"' else tok)
    return cur[0]


def child(node, key):
    return next((c for c in node if isinstance(c, list) and c and c[0] == key), None)


def kids(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def parse_net(path):
    root = sexpr(path)
    comps, nets, pad2net = {}, {}, {}
    for c in kids(child(root, "components"), "comp"):
        fields = {child(f, "name")[1]: (f[2] if len(f) > 2 else "") for f in kids(child(c, "fields") or [], "field")}
        comps[child(c, "ref")[1]] = dict(value=child(c, "value")[1], fp=child(c, "footprint")[1], fields=fields)
    for n in kids(child(root, "nets"), "net"):
        name = child(n, "name")[1]
        nets[name] = []
        for x in kids(n, "node"):
            key = (child(x, "ref")[1], child(x, "pin")[1])
            if key in pad2net:
                sys.exit(f"netlist has {key} on two nets")
            pad2net[key] = name
            nets[name].append(key)
    return comps, nets, pad2net


def poly(ps):
    p = pcbnew.SHAPE_POLY_SET(ps)
    p.Unfracture()
    out = []
    for i in range(p.OutlineCount()):
        o = p.COutline(i)
        ext = [L(o.CPoint(j).x, o.CPoint(j).y) for j in range(o.PointCount())]
        holes = []
        for h in range(p.HoleCount(i)):
            hh = p.CHole(i, h)
            holes.append([L(hh.CPoint(j).x, hh.CPoint(j).y) for j in range(hh.PointCount())])
        if len(ext) >= 3:
            g = Polygon(ext, holes)
            out.append(g if g.is_valid else make_valid(g))
    return unary_union(out) if out else Polygon()


def shape(item, layer):
    ps = pcbnew.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(ps, layer, 0, 1000, pcbnew.ERROR_INSIDE)
    return poly(ps)


def parts(g):
    return list(g.geoms) if hasattr(g, "geoms") else ([] if g.is_empty else [g])


class Geo:
    def __init__(self, path):
        self.path = path
        self.b = pcbnew.LoadBoard(path)
        self.fps = {f.GetReference(): f for f in self.b.GetFootprints()}
        ps = pcbnew.SHAPE_POLY_SET()
        self.b.GetBoardPolygonOutlines(ps, True)
        self.outline = poly(ps)
        self.fill = {}
        for z in self.b.Zones():
            if not z.GetIsRuleArea():
                for l in z.GetLayerSet().Seq():
                    self.fill[(str(z.GetZoneName()), str(z.GetNetname()), pcbnew.LayerName(l))] = poly(z.GetFilledPolysList(l))
        self.pads = [(r, str(p.GetNumber()), str(p.GetNetname()), p) for r, f in self.fps.items() for p in f.Pads()]
        self.vias = [t for t in self.b.GetTracks() if isinstance(t, pcbnew.PCB_VIA)]
        self.tracks = [t for t in self.b.GetTracks() if not isinstance(t, pcbnew.PCB_VIA)]

    def raw_copper(self):
        """Vias and segments as the file stores them. LoadBoard rebuilds connectivity and overwrites a
        via's net from the pad under it, so pcbnew cannot show a wrong net that is in the file."""
        root = sexpr(self.path)
        out = []
        for n in kids(root, "via"):
            at = child(n, "at")
            out.append(("via", [(float(at[1]), float(at[2]))], child(n, "net")[1], [l for _, l in CU]))
        for n in kids(root, "segment"):
            a, b = child(n, "start"), child(n, "end")
            out.append(("track", [(float(a[1]), float(a[2])), (float(b[1]), float(b[2]))], child(n, "net")[1], [self.b.GetLayerID(child(n, "layer")[1])]))
        return out

    def net_fill(self, net, layer):
        g = [v for (_, n, l), v in self.fill.items() if n == net and l == layer]
        return unary_union(g) if g else Polygon()

    def keepout(self):
        for f in self.b.GetFootprints():
            for z in f.Zones():
                if "antenna" in str(z.GetZoneName()).lower():
                    return poly(z.Outline())
        return None


def via_disc(v):
    return Point(lc(v.GetPosition())).buffer(mm(v.GetWidth(pcbnew.F_Cu)) / 2, 32)


def via_hole(v):
    return Point(lc(v.GetPosition())).buffer(mm(v.GetDrillValue()) / 2, 32)


class Report:
    def __init__(self):
        self.rows = []

    def check(self, name, ok, detail=""):
        self.rows.append(("PASS" if ok else "FAIL", name, str(detail)))
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}"[:1600])

    def note(self, name, detail=""):
        self.rows.append(("NOTE", name, str(detail)))
        print(f"NOTE  {name}: {detail}"[:1600])


def check_nets(g, comps, nets, p2n, a, r):
    r.check("footprint count", len(g.fps) == len(comps) == a.expect_fps, f"board {len(g.fps)}, netlist {len(comps)}, want {a.expect_fps}")
    names = {str(k) for k in g.b.GetNetInfo().NetsByName().keys()} - {""}
    r.check("net count", len(names) == len(nets) == a.expect_nets and names == set(nets), f"board {len(names)}, netlist {len(nets)}, want {a.expect_nets}, differ {sorted(names ^ set(nets))}")
    r.check("refs match netlist", set(g.fps) == set(comps), sorted(set(g.fps) ^ set(comps)))
    wrong, seen, extra = [], set(), []
    for ref, num, net, p in g.pads:
        if (ref, num) in p2n:
            seen.add((ref, num))
            if net != p2n[(ref, num)]:
                wrong.append((ref, num, net, p2n[(ref, num)]))
        elif net:
            extra.append((ref, num, net))
    r.check("every pad net", not wrong and not extra and seen == set(p2n), f"{len(g.pads)} pads, {len(p2n)} nodes, wrong {wrong}, extra {extra}, no pad {sorted(set(p2n) - seen)}")
    bad = []
    for ref, c in comps.items():
        f = g.fps.get(ref)
        if not f:
            continue
        fld = {str(k): str(v) for k, v in f.GetFieldsText().items()}
        if f.GetFPIDAsString().split(":")[-1] != c["fp"].split(":")[-1] or str(f.GetValue()) != c["value"] or fld.get("LCSC", "") != c["fields"].get("LCSC", ""):
            bad.append((ref, f.GetFPIDAsString(), str(f.GetValue()), fld.get("LCSC")))
    r.check("footprint, value, LCSC vs netlist", not bad, bad)
    r.check("no single-pad nets", not [n for n, v in nets.items() if len(v) < 2], [n for n, v in nets.items() if len(v) < 2])
    bad = []
    for ref, (val, lcsc, fpid) in PARTS.items():
        f = g.fps.get(ref)
        fld = {str(k): str(v) for k, v in f.GetFieldsText().items()} if f else {}
        if not f or not str(f.GetValue()).startswith(val) or fld.get("LCSC") != lcsc or f.GetFPIDAsString() != fpid:
            bad.append((ref, f and str(f.GetValue()), fld.get("LCSC"), f and f.GetFPIDAsString()))
    r.check("four changed parts", not bad, bad or list(PARTS))


def check_removed(g, board_text, r):
    r.check("U12 and R81 gone", "U12" not in g.fps and "R81" not in g.fps)
    left = [str(k) for k in g.b.GetNetInfo().NetsByName().keys() if "QSPI" in str(k)]
    r.check("QSPI nets gone", not left and "QSPI" not in board_text, left)
    u11 = {n: p for ref, n, _, p in g.pads if ref == "U11" and n}
    bad = []
    for n in SPARE:
        p = u11[n]
        vs = [lc(v.GetPosition()) for v in g.vias if p.HitTest(v.GetPosition())]
        ts = [lc(t.GetStart()) for t in g.tracks if p.HitTest(t.GetStart()) or p.HitTest(t.GetEnd())]
        if str(p.GetNetname()) or vs or ts:
            bad.append((n, str(p.GetNetname()), vs, ts))
    r.check("spare U11 pads bare", not bad, bad or SPARE)


def check_vias(g, board_text, r):
    u11 = [p for ref, n, _, p in g.pads if ref == "U11" and n and p.GetLayerSet().Contains(pcbnew.F_Cu)]
    wrong, short, fan, other = [], [], [], []
    for v in g.vias:
        net, pos = str(v.GetNetname()), v.GetPosition()
        hit = [(ref, n, nt) for ref, n, nt, p in g.pads if nt != net and p.GetLayerSet().Contains(pcbnew.F_Cu) and p.HitTest(pos)]
        hit += [(ref, n, nt) for ref, n, nt, p in g.pads if nt != net and p.GetLayerSet().Contains(pcbnew.B_Cu) and p.HitTest(pos)]
        if hit:
            wrong.append((lc(pos), net, hit))
        disc = via_disc(v)
        for ref, n, nt, p in g.pads:
            if nt == net:
                continue
            for ln, l in (("F.Cu", pcbnew.F_Cu), ("B.Cu", pcbnew.B_Cu)):
                if p.GetLayerSet().Contains(l) and disc.intersects(shape(p, l)):
                    short.append((lc(pos), net, ref, n, nt, ln))
        size = (round(mm(v.GetWidth(pcbnew.F_Cu)), 3), round(mm(v.GetDrillValue()), 3))
        (fan if any(p.HitTest(pos) for p in u11) else other).append((lc(pos), net, size))
    r.check("via nets", not wrong, wrong or f"{len(g.vias)} vias, none on a foreign pad")
    stored = g.raw_copper()
    raw_bad = []
    for kind, points, net, layers in stored:
        for x, y in points:
            at = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
            raw_bad += [(kind, (round(x - OX, 3), round(y - OY, 3)), net, ref, n, nt) for ref, n, nt, p in g.pads
                        if nt != net and n and any(p.GetLayerSet().Contains(l) for l in layers) and p.HitTest(at)]
    # A mid-chain segment touches no pad, so copper that meets end to end has to agree with itself too.
    ends = defaultdict(set)
    for kind, points, net, layers in stored:
        for x, y in points:
            for l in layers:
                ends[(round(x, 4), round(y, 4), l)].add(net)
    raw_bad += [("chain", (round(x - OX, 3), round(y - OY, 3)), sorted(v)) for (x, y, _), v in ends.items() if len(v) > 1]
    r.check("nets as stored in the file, vias and tracks", len(stored) == len(g.vias) + len(g.tracks) and not raw_bad, raw_bad or f"{len(stored)} items read from the file")
    r.check("via copper shorts nothing", not short, short)
    bad = [x for x in fan if x[2] != (0.4, 0.2)]
    r.check("U11 fan-out vias 0.40/0.20", fan and not bad, bad or f"{len(fan)} vias")
    off = [x for x in other if x[2] != (0.4, 0.2)]
    if off:
        r.note("vias that are not 0.40/0.20, none in a U11 pad", off)
    ds = g.b.GetDesignSettings()
    flags = len(re.findall(r"\(filling (?:yes|no)\)", board_text)), len(re.findall(r"\(capping (?:yes|no)\)", board_text))
    r.check("filling and capping yes, no per-via override", ds.m_FillVias and ds.m_CapVias and flags == (1, 1), f"fill {ds.m_FillVias}, cap {ds.m_CapVias}, flags in file {flags}")
    if not ds.m_HasStackup:
        r.note("no (stackup) block", "the board keeps the two flags in (setup), so the stackup table shows nothing")


def check_keepout(g, r, snap):
    ko = g.keepout()
    r.check("antenna keep-out exists", ko is not None)
    if ko is None:
        return
    hits = [("fill", k, round(v.intersection(ko).area, 4)) for k, v in g.fill.items() if v.intersection(ko).area > 1e-6]
    hits += [("track", lc(t.GetStart()), str(t.GetNetname()), t.GetLayerName()) for t in g.tracks if shape(t, t.GetLayer()).intersection(ko).area > 1e-6]
    hits += [("via", lc(v.GetPosition()), str(v.GetNetname())) for v in g.vias if via_disc(v).intersects(ko)]
    pads = [(ref, n, nt, ln) for ref, n, nt, p in g.pads for ln, l in CU if p.GetLayerSet().Contains(l) and shape(p, l).intersection(ko).area > 1e-6]
    hits += [("netted pad",) + x for x in pads if x[2]]
    for d in g.b.GetDrawings():
        if d.IsOnCopperLayer() and shape(d, d.GetLayer()).intersects(ko):
            hits.append(("drawing", d.GetLayerName()))
    r.check("nothing in the keep-out, any layer", not hits, hits or "no fill, track, via, netted pad or drawing")
    gone = [x for x in pads if not x[2]]
    if gone:
        same = bool(snap) and {(x[0], x[1]) for x in gone} == {(a, b) for a, b, c, p in snap.pads if a == "U11" and p.GetLayerSet().Contains(pcbnew.F_Cu) and shape(p, pcbnew.F_Cu).intersection(ko).area > 1e-6}
        r.note("no-net module pads inside the keep-out", f"{gone[0][0]} {gone[0][1]} to {gone[-1][1]}, {len(gone)} pads, same as snapshot: {same}")
    if snap and snap.keepout() is not None:
        r.check("keep-out same as snapshot", ko.symmetric_difference(snap.keepout()).area < 1e-6)


def check_split(g, a, r):
    both = sorted(f.GetReference() for f in g.b.GetFootprints() if {"GND_MAIN", "GND_EEG"} <= {str(p.GetNetname()) for p in f.Pads()})
    r.check("NT1 is the only part on both grounds", both == ["NT1"] and g.fps["NT1"].IsNetTie(), both)
    worst = None
    for ln, _ in CU:
        m, e = g.net_fill("GND_MAIN", ln), g.net_fill("GND_EEG", ln)
        if not m.is_empty and not e.is_empty:
            d = m.distance(e)
            worst = d if worst is None else min(worst, d)
            r.check(f"split gap on {ln}", d >= a.split_min, f"{d:.4f} mm, want {a.split_min}")
        else:
            r.check(f"split on {ln}", True, f"one ground only (MAIN {m.area:.1f}, EEG {e.area:.1f} mm2)")
    r.check("the split exists", worst is not None)
    close = []
    for net, other in (("GND_MAIN", "GND_EEG"), ("GND_EEG", "GND_MAIN")):
        for ln, l in CU:
            pl = g.net_fill(other, ln)
            if pl.is_empty:
                continue
            for ref, n, nt, p in g.pads:
                if nt == net and p.GetLayerSet().Contains(l) and shape(p, l).distance(pl) < a.split_min:
                    close.append((ref, n, ln))
            for v in g.vias:
                if str(v.GetNetname()) == net and via_disc(v).distance(pl) < a.split_min:
                    close.append(("via", lc(v.GetPosition()), ln))
            for t in g.tracks:
                if str(t.GetNetname()) == net and t.GetLayer() == l and shape(t, l).distance(pl) < a.split_min:
                    close.append(("track", lc(t.GetStart()), ln))
    r.check("no ground item on the other ground's plane", not close, close)


def check_fill(g, a, r):
    r.check("zones are filled", g.fill and all(not v.is_empty for v in g.fill.values()), {k[0]: round(v.area, 1) for k, v in g.fill.items()})
    pieces = {k[0]: len(parts(v)) for k, v in g.fill.items()}
    r.check("no islands", all(v == 1 for v in pieces.values()), pieces)
    ko = g.keepout()
    block = []
    for ref, n, nt, p in g.pads:
        if p.GetLayerSet().Contains(pcbnew.In1_Cu):
            block.append(shape(p, pcbnew.In1_Cu).buffer(0.55))
        elif p.GetDrillSizeX() > 0:
            block.append(Point(lc(p.GetPosition())).buffer(mm(p.GetDrillSizeX()) / 2 + 0.3))
    block += [via_disc(v).buffer(0.55) for v in g.vias] + [g.outline.exterior.buffer(0.52)]
    if ko is not None:
        block.append(ko)
    main, eeg = g.net_fill("GND_MAIN", "In1.Cu"), g.net_fill("GND_EEG", "In1.Cu")
    pockets = g.outline.difference(unary_union([main, eeg])).difference(unary_union(block)).difference(main.buffer(0.52))
    big = [([round(x, 2) for x in p.bounds], round(p.area, 3)) for p in parts(pockets) if p.area > 0.05]
    r.check("In1 has no unexplained hole", not big, big)
    low = []
    for ref in ("U11", "U10", "U6"):
        pads = [(n, nt, p) for rr, n, nt, p in g.pads if rr == ref and nt.startswith("GND") and n]
        for n, nt, p in pads:
            lay = pcbnew.F_Cu if p.GetLayerSet().Contains(pcbnew.F_Cu) else pcbnew.B_Cu
            pg = shape(p, lay)
            cover = pg.intersection(g.net_fill(nt, "In1.Cu")).area / pg.area
            if cover < 0.99:
                low.append((ref, n, nt, round(cover, 3)))
    r.check("plane under U11, U10, U6 ground pads", not low, low or "all 100% over their own ground on In1")
    eeg_open = eeg.buffer(-0.25, join_style=1).buffer(0.25, join_style=1)
    r.note("In1 EEG pieces at a 0.5 mm opening, mm2", f"{sorted((round(p.area, 1) for p in parts(eeg_open) if p.area > 5), reverse=True)}")
    r.note("In1 EEG neck to U11", {y: round(sum(s.length for s in parts(LineString([(30.0, y), (30.7, y)]).intersection(eeg))), 3) for y in (5.0, 5.2)})


def ground_graph(g, net, r):
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def join(x, y):
        parent[find(x)] = find(y)

    items = {}
    for (zn, nt, l), v in g.fill.items():
        if nt == net:
            for i, pg in enumerate(parts(v)):
                items[("zone", zn, l, i)] = (l, pg)
    for ref, n, nt, p in g.pads:
        if nt != net:
            continue
        keys = []
        for ln, l in CU:
            if p.GetLayerSet().Contains(l):
                k = ("pad", ref, n, lc(p.GetPosition()), ln, p.m_Uuid.AsString() if hasattr(p, "m_Uuid") else id(p))
                items[k] = (ln, shape(p, l))
                keys.append(k)
        for k in keys[1:]:
            join(keys[0], k)
    for i, t in enumerate(g.tracks):
        if str(t.GetNetname()) == net:
            items[("track", i)] = (t.GetLayerName(), shape(t, t.GetLayer()))
    for i, v in enumerate(g.vias):
        if str(v.GetNetname()) == net:
            keys = [("via", i, ln) for ln, _ in CU]
            for k in keys:
                items[k] = (k[2], via_disc(v))
            for k in keys[1:]:
                join(keys[0], k)
    keys = list(items)
    for i, x in enumerate(keys):
        for y in keys[i + 1:]:
            if items[x][0] == items[y][0] and items[x][1].intersects(items[y][1]):
                join(x, y)
    groups = defaultdict(list)
    for k in keys:
        groups[find(k)].append(k)
    plane = [gp for gp in groups.values() if any(k[0] == "zone" for k in gp)]
    r.check(f"{net}: all pours are one conductor", len(plane) == 1, f"{len(plane)} group(s) with a pour")
    if len(plane) != 1:
        return
    on = set(plane[0])
    tht = [(ref, n) for ref, n, nt, p in g.pads if nt == net and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and n
           and not any(k in on for k in keys if k[0] == "pad" and k[1] == ref and k[2] == n and k[3] == lc(p.GetPosition()))]
    r.check(f"{net}: every through pad reaches the pour", not tht, tht)
    loose = [k for k in keys if k[0] == "via" and k not in on]
    r.check(f"{net}: every via reaches the pour", not loose, loose)
    tie = [k for k in keys if k[0] == "pad" and k[1] == "NT1"]
    r.check(f"{net}: NT1 reaches the pour", tie and all(k in on for k in tie), f"{len(tie)} pad layer(s)")
    left = sorted({f"{k[1]}.{k[2]}" for k in keys if k[0] == "pad" and k not in on})
    r.note(f"{net}: SMD pads routing still has to connect", f"{len(left)}: {' '.join(left)}")


def check_gpio(g, a, r):
    src = open(a.pinmap, encoding="utf-8").read()
    port2pad = dict(re.findall(r'"(P[01]\.\d\d)"\s*:\s*\(?"?(\d+)', src))
    r.check("port map loaded", len(port2pad) >= 40, f"{len(port2pad)} ports")
    if a.sunstone:
        other = {x.replace("_", "."): y for x, y in re.findall(r'["\'](P[01][._]\d+)["\']\s*:\s*\(?\s*["\']?(\d+)', open(a.sunstone, encoding="utf-8").read())}
        bad = {k: (v, other[k]) for k, v in port2pad.items() if k in other and other[k] != v}
        r.check("port map agrees with sunstone isp1807.py", not bad, bad or f"{len(set(port2pad) & set(other))} ports compared")
    u11 = {n: nt for ref, n, nt, _ in g.pads if ref == "U11" and n}
    on = {port: u11.get(port2pad[port], "") for port in port2pad}
    if a.alloc:
        found = {}

        def walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if isinstance(v, str) and re.fullmatch(r"P[01]\.\d\d", v) and k != "pin":
                        found[k] = v
                    elif isinstance(v, dict) and isinstance(v.get("pin"), str) and re.fullmatch(r"P[01]\.\d\d", v["pin"]):
                        found[k] = v["pin"]
                    walk(v)

        walk(json.load(open(a.alloc, encoding="utf-8")))
        used = {s: p for s, p in found.items() if s in set(u11.values())}
        bad = [(s, p, on.get(p)) for s, p in used.items() if on.get(p) != s]
        r.check("gpio_alloc.json matches the pads", len(used) >= 20 and not bad, bad or f"{len(used)} signals compared, {len(found)} read")
    p13 = {p: on.get(p, "?") for p in ("P1.13", "P1.14", "P1.15")}
    r.check("no fast net on P1.13 to P1.15", not any(FAST_NET.search(v) for v in p13.values()), p13)
    lf = {p: n for p, n in on.items() if p in LF_PORTS and n}
    bad = {p: n for p, n in lf.items() if FAST_NET.search(n)}
    r.check("no fast net on any low-frequency port", not bad, bad or lf)


def check_h3(g, a, r):
    h = g.fps.get("H3")
    r.check("H3 exists", h is not None)
    if h is None:
        return
    pos = lc(h.GetPosition())
    pad = next(iter(h.Pads()))
    c, hole, ring = Point(lc(pad.GetPosition())), mm(pad.GetDrillSizeX()) / 2, mm(pad.GetSizeX()) / 2
    r.check("H3 where decided, same part as H1", math.dist(pos, (42.0, 12.7)) < 0.5 and h.GetFPIDAsString() == g.fps["H1"].GetFPIDAsString() and not str(pad.GetNetname()), f"{pos} {h.GetFPIDAsString()}")
    gaps = []
    for ref, n, nt, p in g.pads:
        if ref != "H3":
            for ln, l in CU:
                if p.GetLayerSet().Contains(l):
                    gaps.append((round(shape(p, l).distance(c) - ring, 3), ref, n, ln))
    gaps += [(round(via_disc(v).distance(c) - ring, 3), "via", lc(v.GetPosition()), "") for v in g.vias]
    gaps += [(round(shape(t, t.GetLayer()).distance(c) - ring, 3), "track", lc(t.GetStart()), t.GetLayerName()) for t in g.tracks]
    gaps += [(round(v.distance(c) - ring, 3), "fill", k[0], k[2]) for k, v in g.fill.items()]
    gaps.sort(key=lambda x: x[0])
    r.check("H3 pad clears copper by 0.2", gaps[0][0] >= 0.199, gaps[:3])
    edge = g.outline.exterior.distance(c) - ring
    r.check("H3 clears the edge by 0.5", edge >= 0.5, f"pad to edge {edge:.3f} mm")

    def cy(f):
        s = f.GetCourtyard(pcbnew.F_CrtYd)
        return poly(s) if s.OutlineCount() else Polygon()

    mine = cy(h)
    near = sorted((round(mine.distance(cy(f)), 3), ref) for ref, f in g.fps.items() if ref != "H3" and not cy(f).is_empty)
    r.check("H3 courtyard clear", near[0][0] > 0, near[:3])


def check_snapshot(g, s, g_text, s_text, comps, r):
    r.check("only U12, R81 lost, only H3 new", set(s.fps) - set(g.fps) == {"U12", "R81"} and set(g.fps) - set(s.fps) == {"H3"}, (sorted(set(s.fps) - set(g.fps)), sorted(set(g.fps) - set(s.fps))))
    no = {str(k) for k in s.b.GetNetInfo().NetsByName().keys()}
    nn = {str(k) for k in g.b.GetNetInfo().NetsByName().keys()}
    r.check("only the QSPI nets lost, no net new", no - nn == set(QSPI) and not nn - no, (sorted(no - nn), sorted(nn - no)))
    bad = []
    for ref in set(s.fps) & set(g.fps):
        x, y = s.fps[ref], g.fps[ref]
        d = (mm(y.GetPosition().x - x.GetPosition().x), mm(y.GetPosition().y - x.GetPosition().y), round((y.GetOrientationDegrees() - x.GetOrientationDegrees()) % 360, 1))
        want = MOVES.get(ref, (0, 0, 0))
        if ref in TP_ROW:
            p = lc(y.GetPosition())
            if abs(p[0] - 11.45) > 0.6 or abs(p[1] - TP_ROW[ref]) > 0.6:
                bad.append((ref, p))
        elif abs(d[0] - want[0]) > 0.002 or abs(d[1] - want[1]) > 0.002 or d[2] != want[2]:
            bad.append((ref, d, want))
        if x.GetLayer() != y.GetLayer():
            bad.append((ref, "side"))
    r.check("no part moved outside the list", not bad, bad)
    allowed_fp = {"R76", "R77"}
    bad = [r_ for r_ in set(s.fps) & set(g.fps) if s.fps[r_].GetFPIDAsString() != g.fps[r_].GetFPIDAsString() and r_ not in allowed_fp]
    r.check("no footprint swapped outside the list", not bad, bad)

    def sig(p):
        f = p.GetParentFootprint()
        a0 = f.GetOrientationDegrees()
        rad = math.radians(a0)
        dx, dy = mm(p.GetPosition().x - f.GetPosition().x), mm(p.GetPosition().y - f.GetPosition().y)
        # Tenths of a micron: a turned part lands 1 nm off and 0.8375 sits on a rounding edge at 3 places.
        return (str(p.GetNumber()), round((dx * math.cos(rad) - dy * math.sin(rad)) * 1e4 / 10) * 10, round((dx * math.sin(rad) + dy * math.cos(rad)) * 1e4 / 10) * 10,
                p.GetSizeX(), p.GetSizeY(), p.GetDrillSizeX(), p.GetAttribute())

    bad = [r_ for r_ in set(s.fps) & set(g.fps) if r_ not in allowed_fp and sorted(sig(p) for p in s.fps[r_].Pads()) != sorted(sig(p) for p in g.fps[r_].Pads())]
    r.check("no land changed outside the list", not bad, bad)
    nets_now = {}
    for ref in set(s.fps) & set(g.fps):
        if ref == "U11":
            continue
        a_ = sorted((str(p.GetNumber()), str(p.GetNetname())) for p in s.fps[ref].Pads() if str(p.GetNumber()))
        b_ = sorted((str(p.GetNumber()), str(p.GetNetname())) for p in g.fps[ref].Pads() if str(p.GetNumber()))
        if a_ != b_:
            nets_now[ref] = (a_, b_)
    r.check("nets changed on U11 only", not nets_now, nets_now)
    allowed_val = {"C111", "R79"}
    bad = [r_ for r_ in set(s.fps) & set(g.fps) if str(s.fps[r_].GetValue()) != str(g.fps[r_].GetValue()) and r_ not in allowed_val]
    r.check("no value changed outside the list", not bad, bad)

    def edge(b):
        return sorted((d.GetClass(), round(mm(d.GetStart().x), 3), round(mm(d.GetStart().y), 3), round(mm(d.GetEnd().x), 3), round(mm(d.GetEnd().y), 3)) for d in b.GetDrawings() if d.GetLayerName() == "Edge.Cuts")

    r.check("board outline unchanged", edge(s.b) == edge(g.b), f"{len(edge(g.b))} edges")
    head = [x for x in zip(s_text.splitlines()[:86], g_text.splitlines()[:86]) if x[0] != x[1]]
    r.check("header differs by filling and capping only", len(head) == 2 and all(re.search("capping|filling", x[1]) for x in head), head)
    bad = [ref for ref, c in comps.items() if ref in g.fps and g.fps[ref].IsDNP() != (c["fields"].get("Fit") == "DNP")]
    r.check("DNP flags follow the netlist Fit field", not bad, bad)


def run_drc(path, work, g, r):
    os.makedirs(work, exist_ok=True)
    d = tempfile.mkdtemp(prefix="refill-", dir=work)
    src = os.path.dirname(os.path.abspath(path))
    stem = os.path.splitext(os.path.basename(path))[0]
    for name in os.listdir(src):
        if name.startswith(stem) and name.endswith((".kicad_pcb", ".kicad_pro", ".kicad_dru")) or name == "fp-lib-table":
            shutil.copy2(os.path.join(src, name), d)
    copy = os.path.join(d, os.path.basename(path))
    out = os.path.join(d, "drc.json")
    subprocess.run([KICAD_CLI, "pcb", "drc", "--format", "json", "--severity-all", "--refill-zones", "--save-board", "-o", out, copy], check=True, capture_output=True, cwd=d)
    h = Geo(copy)
    diffs = {k[0]: round(v.symmetric_difference(h.fill[k]).area, 4) for k, v in g.fill.items()}
    r.check("stored fill equals a fresh refill", all(v < 0.01 for v in diffs.values()), diffs)
    rep = json.load(open(out))
    kinds = Counter(x["type"] for x in rep["violations"])
    copper = {"clearance", "shorting_items", "hole_clearance", "hole_to_hole", "copper_edge_clearance", "items_not_allowed", "annular_width",
              "via_diameter", "drill_out_of_range", "tracks_crossing", "isolated_copper", "starved_thermal", "copper_sliver", "connection_width",
              "net_conflict", "unresolved_variable", "invalid_outline"}
    r.check("DRC has no copper or hole error", not copper & set(kinds), {k: v for k, v in kinds.items() if k in copper} or dict(kinds))
    r.note("unconnected in DRC", len(rep.get("unconnected_items", [])))
    court = [" / ".join(i["description"].split()[-1] for i in x["items"]) for x in rep["violations"] if x["type"] == "courtyards_overlap"]
    if court:
        r.note("courtyard overlaps", ", ".join(court))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("board")
    ap.add_argument("--netlist", required=True)
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--pinmap", required=True)
    ap.add_argument("--sunstone")
    ap.add_argument("--alloc")
    ap.add_argument("--refill", action="store_true")
    ap.add_argument("--work")
    ap.add_argument("--json")
    ap.add_argument("--expect-fps", type=int, default=144)
    ap.add_argument("--expect-nets", type=int, default=109)
    ap.add_argument("--split-min", type=float, default=0.2)
    a = ap.parse_args()
    if a.refill and not a.work:
        ap.error("--refill needs --work")
    comps, nets, p2n = parse_net(a.netlist)
    g, s = Geo(a.board), Geo(a.snapshot)
    g_text = open(a.board, encoding="utf-8").read()
    s_text = open(a.snapshot, encoding="utf-8").read()
    r = Report()
    check_nets(g, comps, nets, p2n, a, r)
    check_removed(g, g_text, r)
    check_vias(g, g_text, r)
    check_keepout(g, r, s)
    check_split(g, a, r)
    check_fill(g, a, r)
    ground_graph(g, "GND_MAIN", r)
    ground_graph(g, "GND_EEG", r)
    check_gpio(g, a, r)
    check_h3(g, a, r)
    check_snapshot(g, s, g_text, s_text, comps, r)
    if a.refill:
        run_drc(a.board, a.work, g, r)
    fails = [x for x in r.rows if x[0] == "FAIL"]
    print(f"\n{Counter(x[0] for x in r.rows)}")
    if a.json:
        json.dump(r.rows, open(a.json, "w"), indent=1)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
