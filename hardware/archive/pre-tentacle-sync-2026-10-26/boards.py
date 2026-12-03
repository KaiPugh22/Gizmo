#!/usr/bin/env python3
"""Assign footprints and split the crown into its three boards.

Three physical boards:
  MAIN  rigid  - everything active, the batteries, the switch, the connectors
  ELEC  flex   - the pogo-pin electrode islands and the ear-clip tails
  LED   flex   - the four suit-stone LEDs and their decoupling

Passives default to 0201. That is only sane because the board is machine
assembled: 0201 is 0.6 x 0.3 mm, effectively un-reworkable by hand, and cannot
hold much capacitance - so bulk and high-value parts are pinned to larger
packages explicitly below.

Usage:
    python boards.py --netlist build/netlist.json -o build
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

# ---------------------------------------------------------------- footprints

R_0201 = "Resistor_SMD:R_0201_0603Metric"
C_0201 = "Capacitor_SMD:C_0201_0603Metric"
C_0805 = "Capacitor_SMD:C_0805_2012Metric"
C_1206 = "Capacitor_SMD:C_1206_3216Metric"

# Capacitors that cannot be 0201. A 0201 tops out around 100 nF at a usable
# voltage rating, so anything bulk, or in a charge pump, gets a real package.
BIG_CAPS = {
    "C16": (C_1206, "100 uF ADS1299 VCAP1 - bulk, must be 1206 or a tantalum"),
    "C2":  (C_0805, "charge input bulk"),
    "C3":  (C_0805, "EEG cell bulk"),
    "C4":  (C_0805, "VBAT_EEG bulk"),
    "C9":  (C_0805, "LM27762 flying cap - needs low ESR, not 0201"),
    "C12": (C_0805, "VSYS_MAIN bulk"),
    "C13": (C_0805, "VSYS_MAIN bulk"),
    "C14": (C_0805, "MAIN cell bulk"),
    "C79": (C_0805, "LED rail bulk"),
}
IC_FOOTPRINTS = {
    "U2":  "Package_TO_SOT_SMD:SOT-23-6",
    "U3":  "Package_TO_SOT_SMD:SOT-23-5",
    "U4":  "Package_TO_SOT_SMD:SOT-23-5",
    "U5":  "Package_TO_SOT_SMD:SOT-23-5",
    "U6":  "Package_DFN_QFN:DFN-10-1EP_3x3mm_P0.5mm_EP1.55x2.48mm",
    "U7":  "Package_TO_SOT_SMD:SOT-23-6",
    "U8":  "Package_DFN_QFN:QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm",
    "U9":  "Package_DFN_QFN:DFN-8-1EP_2x2mm_P0.5mm_EP0.6x1.2mm",
    "U10": "Package_QFP:TQFP-64_10x10mm_P0.5mm",
    "U11": "",  # module-specific: set once the module is chosen
    "U12": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    "U13": "Package_TO_SOT_SMD:SOT-23-6",
    "U14": "Package_DFN_QFN:QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm",
    "U15": "Package_SO:MSOP-10-1EP_3x3mm_P0.5mm_EP1.68x1.88mm",
    "U16": "Package_LGA:LGA-16_3x3mm_P0.5mm",
    "U17": "OptoDevice:MAXIM_OLGA-14_3.3x5.6mm",
    "U18": "Package_TO_SOT_SMD:SOT-23-5",
}
JST = "Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal"
CONN_FOOTPRINTS = {
    "J2": JST, "J3": JST, "J6": JST, "J8": JST, "J16": JST, "J17": JST,
    "J5":  "Connector_FFC-FPC:Hirose_FH12-24S-0.5SH_1x24-1MP_P0.50mm_Horizontal",
    "J18": "Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical",
    "J19": "crown:ChargePad_2x_Pogo",   # project library - two exposed pads
    "J20": "Connector_FFC-FPC:Hirose_FH12-20S-0.5SH_1x20-1MP_P0.50mm_Horizontal",
    "J21": "Connector_FFC-FPC:Hirose_FH12-6S-0.5SH_1x06-1MP_P0.50mm_Horizontal",
    # Flex tails: exposed gold pads at 0.5 mm pitch that slot into J20/J21.
    "J22": "crown:FlexTail_1x20_P0.5mm",
    "J23": "crown:FlexTail_1x04_P0.5mm",
}
SNAP = "crown:SnapStud_4mm"          # project library - DNP fabric snap
MISC_FOOTPRINTS = {
    "J7": JST,
    **{f"J{i}": SNAP for i in range(9, 16)},
    "Q1": "Package_TO_SOT_SMD:SOT-23-6", "Q2": "Package_TO_SOT_SMD:SOT-23-6",
    "F1": "Fuse:Fuse_1206_3216Metric",
    "SW1": "crown:SW_DPDT_Slide",       # project library - pick the actual switch
    "SW2": "Button_Switch_SMD:SW_SPST_PTS810",
    "NT1": "NetTie:NetTie-2_SMD_Pad0.5mm",
    "FB1": "Inductor_SMD:L_0402_1005Metric", "FB2": "Inductor_SMD:L_0402_1005Metric",
    "D1": "LED_SMD:LED_0603_1608Metric", "D2": "LED_SMD:LED_0603_1608Metric",
}
# The suit stones. 2020 keeps a headpiece discreet; swap to the 5050 if you want
# the brightness: LED_SMD:LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm
LED_FOOTPRINT = "LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm"
# Electrode ESD clamps and the DNP buffers
DNP_FOOTPRINTS = {"D3": "Diode_SMD:D_0201_0603Metric"}
BUFFER_FOOTPRINT = "Package_TO_SOT_SMD:SOT-23-5"
POGO_FOOTPRINT = "crown:PogoPad_D1.5mm"      # project library - one pad per pin
TP_FOOTPRINT = "TestPoint:TestPoint_Pad_D1.0mm"

# ------------------------------------------------------------------- boards

ELEC = set(f"P{i}" for i in range(1, 50)) | set(f"R{i}" for i in range(30, 37)) \
     | set(f"J{i}" for i in range(9, 16)) | {"J16", "J17"} \
     | set(f"U{i}" for i in range(19, 26)) | set(f"C{i}" for i in range(34, 50)) \
     | set(f"D{i}" for i in range(3, 11)) | {"J22"}
LED = set(f"D{i}" for i in range(14, 18)) | set(f"C{i}" for i in range(63, 67)) | {"C79", "J23"}


def board_of(ref: str) -> str:
    if ref in ELEC:
        return "ELEC"
    if ref in LED:
        return "LED"
    return "MAIN"


def footprint_of(ref: str) -> tuple[str, str]:
    """Return (footprint, note)."""
    prefix = re.match(r"[A-Z]+", ref).group(0)
    if ref in IC_FOOTPRINTS:
        return IC_FOOTPRINTS[ref], "module-specific - set when chosen" if not IC_FOOTPRINTS[ref] else ""
    if ref in CONN_FOOTPRINTS:
        return CONN_FOOTPRINTS[ref], ""
    if ref in MISC_FOOTPRINTS:
        return MISC_FOOTPRINTS[ref], ""
    if ref in BIG_CAPS:
        return BIG_CAPS[ref]
    if ref in LED and prefix == "D":
        return LED_FOOTPRINT, "swap to the 5050 for more brightness"
    if prefix == "U" and ref in ELEC:
        return BUFFER_FOOTPRINT, "DNP unity buffer"
    if prefix == "P":
        return POGO_FOOTPRINT, "one pad per pogo pin"
    if prefix == "TP":
        return TP_FOOTPRINT, ""
    if prefix == "D":
        return "Diode_SMD:D_0201_0603Metric", "DNP electrode ESD clamp"
    if prefix == "C":
        return C_0201, ""
    if prefix == "R":
        return R_0201, ""
    if prefix == "FB":
        return MISC_FOOTPRINTS["FB1"], ""
    return "", "no footprint assigned"


def _uuid(ref: str) -> str:
    """Stable per-component UUID so regenerating does not churn the file."""
    import hashlib
    h = hashlib.blake2b(ref.encode(), digest_size=16).hexdigest()
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}"


def write_net(path: Path, title: str, refs: set[str], nets: list[dict],
              comps: dict, assign: dict, pinmap: dict) -> tuple[int, int]:
    """Emit a KiCad netlist for one board. Returns (nodes written, pins unresolved)."""
    out = ['(export (version "E")', "  (design",
           f'    (source "{title}")',
           '    (tool "crown boards.py")', "  )", "  (components"]
    for ref in sorted(refs, key=lambda r: (r[0], int(re.sub(r"\D", "", r) or 0))):
        fp = assign[ref]["footprint"]
        part = pinmap.get(ref, {}).get("_part", "") or ref
        out.append(f'    (comp (ref "{ref}") (value "{part}")'
                   + (f' (footprint "{fp}")' if fp else "")
                   + f' (tstamps "/{_uuid(ref)}"))')
    out += ["  )", "  (nets"]
    code = 0
    written = unresolved = 0
    for net in nets:
        if net["name"].startswith("_"):
            continue
        nodes = [n for n in net["nodes"] if n["ref"] in refs]
        if not nodes:
            continue
        code += 1
        out.append(f'    (net (code "{code}") (name "{net["name"]}")')
        for n in nodes:
            num = pinmap.get(n["ref"], {}).get(n["pin"])
            if num is None:
                num = f"?{n['pin']}"
                unresolved += 1
            out.append(f'      (node (ref "{n["ref"]}") (pin "{num}") '
                       f'(pinfunction "{n["pin"]}"))')
            written += 1
        out.append("    )")
    out += ["  )", ")"]
    path.write_text("\n".join(out) + "\n")
    return written, unresolved


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--netlist", type=Path, default=Path("build/netlist.json"))
    ap.add_argument("-o", "--outdir", type=Path, default=Path("build"))
    args = ap.parse_args()
    data = json.loads(args.netlist.read_text())
    comps = data["components"]

    assign = {r: {"board": board_of(r), "footprint": footprint_of(r)[0],
                  "note": footprint_of(r)[1]} for r in comps}
    (args.outdir / "assignment.json").write_text(json.dumps(assign, indent=2))

    # Which nets cross a board boundary?
    crossing: dict[str, set[str]] = defaultdict(set)
    for net in data["nets"]:
        boards = {assign[n["ref"]]["board"] for n in net["nodes"] if n["ref"] in assign}
        if len(boards) > 1:
            crossing[net["name"]] = boards

    with (args.outdir / "bom_by_board.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["board", "ref", "footprint", "pins", "note"])
        for ref in sorted(assign, key=lambda r: (assign[r]["board"], r[0], int(re.sub(r"\D", "", r) or 0))):
            a = assign[ref]
            w.writerow([a["board"], ref, a["footprint"], len(comps[ref]), a["note"]])

    counts = defaultdict(int)
    missing_fp = []
    for ref, a in assign.items():
        counts[a["board"]] += 1
        if not a["footprint"]:
            missing_fp.append(ref)
    print("components per board:")
    for b in ("MAIN", "ELEC", "LED"):
        print(f"  {b:<5} {counts[b]:>4}")
    print(f"\nfootprints assigned: {len(assign) - len(missing_fp)}/{len(assign)}")
    if missing_fp:
        print(f"  still blank: {', '.join(sorted(missing_fp))}")
    pinmap_path = args.outdir / "pinmap.json"
    pinmap = json.loads(pinmap_path.read_text()) if pinmap_path.exists() else {}
    by_board: dict[str, set[str]] = defaultdict(set)
    for ref, a in assign.items():
        by_board[a["board"]].add(ref)
    print()
    for board in ("MAIN", "ELEC", "LED"):
        refs = by_board[board]
        n, bad = write_net(args.outdir / f"{board.lower()}.net", f"crown {board}",
                           refs, data["nets"], comps, assign, pinmap)
        print(f"  {board.lower()}.net   {len(refs):>4} parts  {n:>4} nodes  "
              f"{bad:>4} pins unresolved")
    n, bad = write_net(args.outdir / "crown.net", "crown all boards",
                       set(assign), data["nets"], comps, assign, pinmap)
    print(f"  crown.net  {len(assign):>4} parts  {n:>4} nodes  {bad:>4} pins unresolved")

    print(f"\nnets crossing a board boundary: {len(crossing)}")
    for name, boards in sorted(crossing.items()):
        print(f"  {name:<20} {' + '.join(sorted(boards))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
