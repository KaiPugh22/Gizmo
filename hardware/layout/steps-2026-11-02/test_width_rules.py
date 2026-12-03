#!/usr/bin/env python3
"""BC-EYE: do the .kicad_dru rules parse and bite? Probes on a small test copy, judged by real DRC.

    KiCad's python3 test_width_rules.py BOARD.kicad_pcb WORK_DIR

Copies the board and its .kicad_pro, .kicad_dru and fp-lib-table into WORK_DIR, draws short test
tracks in free space on B.Cu and two vias, runs kicad-cli DRC, and checks each probe against what
should happen. The board given is never written. Overwrites its own files in WORK_DIR. Exit 0 if
every probe did what it should, 1 if not. Local mm: (170, 20) is the origin.
"""
import json
import os
import re
import shutil
import subprocess
import sys

import pcbnew

CLI = "/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli"
OX, OY = 170.0, 20.0
keep = []
P = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))

# net, width, rule that must fire or None
TRACKS = [
    ("VACT", 0.15, "width_VACT"), ("VACT", 0.20, None), ("VACT", 0.50, None),
    ("VBUS_RAW", 0.15, "width_VBUS_RAW"), ("VBUS_RAW", 0.20, None),
    ("VBUS", 0.15, "width_VBUS"), ("VBUS", 0.20, None),
    ("V5", 0.12, "width_V5"), ("V5", 0.15, None),
    ("3V3_MCU", 0.095, "width_3V3_MCU"), ("3V3_MCU", 0.10, None),
    ("AVDD_P2V5", 0.12, "width_AVDD_P2V5"), ("AVSS_N2V5", 0.12, "width_AVSS_N2V5"),
    ("DVDD_ADS", 0.12, "width_DVDD_ADS"), ("VREFP", 0.12, "width_VREFP"),
    # Names that contain a ruled name, and a plain signal: only the board minimum applies.
    ("VBUS_MCU", 0.12, None), ("VBUS_SENSE", 0.12, None), ("I2C_SDA", 0.10, None),
]


def free_spots(board, count):
    """Spots 1.2 mm apart with no pad, via or track within 1.5 mm. A track that touches a pad takes
    that pad's net when the file is loaded, so a probe has to sit in truly empty space."""
    items = []
    for f in board.GetFootprints():
        keep.append(f)
        for p in f.Pads():
            keep.append(p)
            r = p.GetBoundingBox()
            items.append((r.GetLeft() / 1e6 - OX, r.GetTop() / 1e6 - OY, r.GetRight() / 1e6 - OX, r.GetBottom() / 1e6 - OY))
    for t in board.GetTracks():
        keep.append(t)
        r = t.GetBoundingBox()
        items.append((r.GetLeft() / 1e6 - OX, r.GetTop() / 1e6 - OY, r.GetRight() / 1e6 - OX, r.GetBottom() / 1e6 - OY))
    spots, y = [], 2.0
    while y < 33 and len(spots) < count:
        x = 2.0
        while x < 42 and len(spots) < count:
            m = 1.5
            clear = all(x + 1 + m < a or x - m > c or y + m < b or y - m > d for a, b, c, d in items)
            near = any(abs(x - s[0]) < 2.2 and abs(y - s[1]) < 1.2 for s in spots)
            if clear and not near and not (y < 10 and x > 29):
                spots.append((x, y))
            x += 0.2
        y += 0.2
    assert len(spots) == count, f"only {len(spots)} free spots"
    return spots


def main():
    src, work = sys.argv[1:3]
    os.makedirs(work, exist_ok=True)
    stem = src[:-len(".kicad_pcb")]
    dst = os.path.join(work, "t.kicad_pcb")
    shutil.copyfile(src, dst)
    for ext in (".kicad_pro", ".kicad_dru"):
        shutil.copyfile(stem + ext, os.path.join(work, "t" + ext))
    shutil.copyfile(os.path.join(os.path.dirname(src), "fp-lib-table"), os.path.join(work, "fp-lib-table"))
    b = pcbnew.LoadBoard(dst)
    keep.append(b)
    spots = free_spots(b, len(TRACKS))
    for (x, y), (net, w, _) in zip(spots, TRACKS):
        n = b.FindNet(net)
        assert n is not None, f"net {net} is not on the board"
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(P(x, y)); t.SetEnd(P(x + 1.0, y)); t.SetLayer(pcbnew.B_Cu)
        t.SetWidth(pcbnew.FromMM(w)); t.SetNet(n)
        b.Add(t); keep.extend([n, t])
    # Vias that the area rules must refuse.
    for x, y, net in ((39.0, 3.0, "I2C_SDA"), (29.5, 3.5, "GND_EEG")):
        v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetWidth(pcbnew.F_Cu, pcbnew.FromMM(0.4)); v.SetDrill(pcbnew.FromMM(0.2)); v.SetNet(b.FindNet(net))
        b.Add(v); keep.append(v)
    pcbnew.SaveBoard(dst, b, True)
    out = os.path.join(work, "drc.json")
    r = subprocess.run([CLI, "pcb", "drc", "--format", "json", "--severity-all", "--all-track-errors", "-o", out, dst],
                       capture_output=True, text=True)
    if not os.path.exists(out):
        print(r.stdout, r.stderr)
        sys.exit(1)
    d = json.load(open(out))
    widths = [v for v in d["violations"] if v["type"] == "track_width"]
    bad = 0
    # Each probe is judged by its own width and net as saved. A rule's min, not its name, is what
    # counts: KiCad 10 merges fields and may label the result "board setup constraints".
    mins = {}
    for name, value in re.findall(r'\(rule "width_([^"]+)"\s+\(constraint track_width \(min ([0-9.]+)mm\)', open(stem + ".kicad_dru").read()):
        mins[name] = float(value)
    saved = pcbnew.LoadBoard(dst)
    keep.append(saved)
    found = {}
    for t in saved.GetTracks():
        keep.append(t)
        found[(round(t.GetStart().x / 1e6 - OX, 2), round(t.GetStart().y / 1e6 - OY, 2))] = t.GetNetname()
    used = set()
    for (x, y), (net, w, rule) in zip(spots, TRACKS):
        got_net = found.get((round(x, 2), round(y, 2)))
        hit = [i for i, v in enumerate(widths) for it in v["items"]
               if abs(it["pos"]["y"] - OY - y) < 0.02 and abs(it["pos"]["x"] - OX - x) < 1.1]
        used.update(hit)
        text = widths[hit[0]]["description"] if hit else "nothing"
        want_min = mins.get(rule[6:]) if rule else None
        good = got_net == net and ((rule is None and not hit) or
                                   (rule is not None and hit and f"min width {want_min:.4f} mm" in text))
        bad += not good
        print(f"{'ok ' if good else 'BAD'} {net:11} ({got_net}) {w:5.3f} at ({x:.1f}, {y:.1f})  want {rule or 'nothing':16} got {text}")
    other = [v for i, v in enumerate(widths) if i not in used]
    print("track_width violations away from the probes:", len(other))
    bad += len(other)
    for name, x, y in (("antenna_keepout_no_copper", 39.0, 3.0), ("ground_neck_no_vias", 29.5, 3.5)):
        hit = [v for v in d["violations"] if name in v["description"]]
        print(f"{'ok ' if hit else 'BAD'} via at ({x}, {y}) {name}: {len(hit)} report(s) {hit[0]['description'] if hit else ''}")
        bad += not hit
    print("FAILED" if bad else "ALL PROBES AS EXPECTED")
    sys.stdout.flush()
    os._exit(1 if bad else 0)


main()
