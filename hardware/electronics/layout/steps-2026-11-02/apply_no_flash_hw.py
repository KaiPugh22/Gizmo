#!/usr/bin/env python3
"""BC-EYE: take U12 out of the netlist and add H3, 2026-11-02, on a copy of the netlist folder.

    python3 apply_no_flash_hw.py HW_DIR

HW_DIR holds netlist.txt, parts.csv, gpio_alloc.json, gpio-allocation.md and the pipeline. Run it
on a copy. It removes U12, R81 and the six QSPI nets, adds H3 the way H1 and H2 are added, frees
the six ports and rewrites the prose that said the flash was kept. Then rerun the pipeline there:
netlist_parse.py, kicad_pinmap.py, netlist_parse.py --pinmap, netlist_check.py.

Repeatable: a text already changed counts as done. An expected text in neither form stops the run
with nothing written. All files are worked out first and written together.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

NOTE_DECISION = """\
DECISIONS MADE 2026-11-02 - U12 REMOVED (owner decision)
  * U12, R81 and the six QSPI nets are gone for good, not DNP: no footprint, no bus, no
    vias. The only bulk data on this board is the card art, flat 1-bit images, and all 78
    cards fit in the module's 1 MB of internal flash. See section 7.
  * U11 pads 11, 15, 17, 27, 45 and 47 are spare, with no net and no via. A third M2
    mounting hole, H3, takes the space U12 left.

"""

SECTION_7 = """\
QSPI flash (U12) - REMOVED 2026-11-02 (owner decision)
  U12, R81 and the six QSPI nets came off the board. No footprint is left and no bus to
  fit one to. The only thing that needed bulk storage was the card artwork, and those are
  flat 1-bit images with no animation: 78 cards at 200x200 1-bit is ~5 KB each, ~390 KB
  total, and less if run-length coded. That fits in the nRF52840's 1 MB of internal flash
  beside the firmware, so the art lives there.
  It also takes six nets out of the most crowded part of the board. Routing trials on the
  moved board left 3 of 108 nets open without U12, against 10 of 114 with it.
  Ports P0.17, P0.19, P0.20, P0.21, P0.22 and P0.23 (pads 27, 45, 15, 11, 17, 47) are
  spare, with no net and no via. H3 sits in the space U12 left.
  [verify] once the first NCS build links: report free internal flash. The art needs
  ~400 KB of it and there is no external flash to fall back on, so if it is short,
  run-length code the art.

"""

TEXT = {
    "netlist.txt": [
        ("DECISIONS MADE 2026-10-31, LATEST - USB PROGRAMMING",
         NOTE_DECISION + "DECISIONS MADE 2026-10-31, LATEST - USB PROGRAMMING"),
        ("  * U12 QSPI flash moved to DNP: footprint and bus routed, part left out of the\n"
         "    BOM, hand-solderable later if the firmware image does not fit internal flash.\n",
         "  * U12 QSPI flash moved to DNP: footprint and bus routed, part left out of the\n"
         "    BOM. Removed outright on 2026-11-02: see section 7.\n"),
        ("  * Mounting holes H1 and H2 are plated with pads (user decision). They are board-only\n"
         "    footprints and stay on NO net: they sit on opposite sides of the ground split, so\n"
         "    tying each to its ground would let a metal screw or bracket join GND_EEG and GND_MAIN\n"
         "    a second time around NT1.\n",
         "  * Mounting holes H1, H2 and H3 are plated with pads (user decision; H3 was added on\n"
         "    2026-11-02, in the space U12 left). They are board-only footprints and stay on NO\n"
         "    net: H1 and H2 sit on opposite sides of the ground split, so tying each to its\n"
         "    ground would let a metal screw or bracket join GND_EEG and GND_MAIN a second time\n"
         "    around NT1. H3 follows the same rule.\n"),
        ("    R81 pull-up on the QSPI chip select; C66 moved",
         "    R81 pull-up on the QSPI chip select (gone with U12 on 2026-11-02); C66 moved"),
        ("  * SWD, QSPI and the R26 series\n    chain are real nets now (they were prose).",
         "  * SWD and the R26 series\n    chain are real nets now (they were prose, as QSPI was until U12 went)."),
        ("  U12.VCC                (DNP)\n", ""),
        ("  R81.2                  (QSPI chip-select pull-up)\n", ""),
        ("  U12.GND                (DNP)\n", ""),
        ("  COUNT: the module bonds out 46 ports; 29 are committed (QSPI reserved for U12, P0.18\n"
         "  kept for reset) and 17 are spare. Two reach J18. The other 15 stay unconnected, which\n"
         "  also spares their interior pads a via-in-pad. Any peripheral can be mapped in software\n"
         "  onto those two GPIOs.\n",
         "  COUNT: the module bonds out 46 ports; 23 are committed (the two J18 ports count, and\n"
         "  P0.18 is kept for reset) and 23 are spare, six of them QSPI's until 2026-11-02. The\n"
         "  spares stay unconnected, which also spares their interior pads a via-in-pad. Any\n"
         "  peripheral can be mapped in software onto the two J18 GPIOs.\n"),
        ("DNP: U12 (QSPI flash), R59 (keep-alive load, on a 1206\n", "DNP: R59 (keep-alive load, on a 1206\n"),
        ("    U12 QSPI flash -> DNP, bus still routed              (sec 7)\n",
         "    U12 QSPI flash -> DNP, then removed 2026-11-02       (sec 7)\n"),
        ("[ ] U12 left OUT of the JLC BOM, but its footprint and bus fully routed\n"
         "[ ] First NCS build: report free internal flash; if under ~450 KB, populate U12\n",
         "[ ] First NCS build: report free internal flash; the card art needs ~400 KB of it and\n"
         "    there is no external flash to fall back on\n"),
    ],
    "netlist_parse.py": [('NETLESS = ("H1", "H2")', 'NETLESS = ("H1", "H2", "H3")')],
    "kicad_pinmap.py": [
        ('for _h in ("H1", "H2"):', 'for _h in ("H1", "H2", "H3"):'),
        ("    # DNP. SOIC-8 208 mil is the hand-solderable W25Q128 package (the old 150 mil land\n"
         "    # does not exist for a 128 Mbit part, and the -E symbol is the WSON-8).\n"
         '    "U12": ("Memory_Flash.kicad_sym", "W25Q128JVS", "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm"),\n', ""),
    ],
    "netlist_check.py": [
        ("    # QSPI used to be excluded here because the netlist never wired it; it is real\n"
         "    # nets since 2026-10-26, so it is checked like everything else.\n",
         "    # Every signal is checked here. QSPI used to be excluded and has been gone since 2026-11-02.\n"),
    ],
    "gpio-allocation.md": [
        ("## Pin review, 2026-11-02\n\n",
         "## Pin review, 2026-11-02\n\n"
         "*Later the same day `U12` was removed: see \"QSPI flash\" below. This review describes the board with it, "
         "so its QSPI pads have since gone spare and lost their vias.*\n\n"),
        ("- **QSPI.** Any port can be assigned, and this design uses the DK's mapping. Nordic's table labels\n"
         "  `P0.18`, `P0.19`, `P0.21`, `P0.22`, `P0.23` and `P1.00` for QSPI; the DK's `P0.17` and `P0.20` are\n"
         "  plain general-purpose pins. Both are legal. Nordic asks for high drive on QSPI, so these stay off\n"
         "  low-frequency pins, and all six do.\n",
         "- **QSPI.** Not used since 2026-11-02. If a later board adds flash, any port can be assigned; Nordic\n"
         "  asks for high drive on QSPI, so keep it off low-frequency pins.\n"),
        ("46 ports are bonded out, 29 are committed (the QSPI pins count, reserved for `U12`, and `P0.18` is kept\n"
         "for reset) and 17 are spare. None of the 17 is brought out, so none needs copper or a via in its pad.\n",
         "46 ports are bonded out, 23 are committed (`P0.18` is kept for reset and the two `J18` ports count) and 23\n"
         "are spare. None of the 23 is brought out, so none needs copper or a via in its pad.\n"),
        ("| `P0.16` | 9 |  |  |\n",
         "| `P0.16` | 9 |  |  |\n"
         "| `P0.17` | 27 |  | `QSPI_CS` until 2026-11-02 |\n"
         "| `P0.19` | 45 |  | `QSPI_SCK` until 2026-11-02 |\n"
         "| `P0.20` | 15 |  | `QSPI_IO0` until 2026-11-02 |\n"
         "| `P0.21` | 11 |  | `QSPI_IO1` until 2026-11-02 |\n"
         "| `P0.22` | 17 |  | `QSPI_IO2` until 2026-11-02 |\n"
         "| `P0.23` | 47 |  | `QSPI_IO3` until 2026-11-02 |\n"),
        ("- **2026-11-02:** the pin review above.\n",
         "- **2026-11-02:** the pin review above. Later that day `U12`, `R81` and the six QSPI nets were removed and\n"
         "  their ports went spare, because all 78 cards fit in internal flash.\n"),
    ],
}

# (file, first line of the block, the line after it, replacement)
BLOCKS = [
    ("netlist.txt", "QSPI flash (U12) - FOOTPRINT ONLY (DNP)\n", "I2C (TWIM0)\n", SECTION_7),
    ("gpio-allocation.md", "## QSPI flash\n", "## I2C (TWIM0)\n",
     "## QSPI flash\n\n"
     "*Removed on 2026-11-02. `U12`, `R81` and the six QSPI nets are gone, because all 78 cards fit in internal\n"
     "flash at 1 bit. Those nets touched only `U11`, `U12` and `R81`, so nothing else depended on them. Their six\n"
     "ports are spare: see \"Left free\".*\n\n"),
]

PARTS_DROP = ("U12,", "R81,")
PARTS_AFTER = "H2,M2 mounting hole,"
PARTS_H3 = "H3,M2 mounting hole,-,,PCB,plated with no net; in crown.net so a netlist import adds it\n"

FREED = {"P0.17": "QSPI_CS", "P0.19": "QSPI_SCK", "P0.20": "QSPI_IO0",
         "P0.21": "QSPI_IO1", "P0.22": "QSPI_IO2", "P0.23": "QSPI_IO3"}
ALLOC_NOTE = ("2026-11-02, later: U12, R81 and the six QSPI nets removed, because all 78 cards fit in internal "
              "flash at 1 bit. P0.17, P0.19, P0.20, P0.21, P0.22 and P0.23 are spare, with no net and no via.")
ACT_OLD = "it can run on F.Cu under U12 to U21."
ACT_NEW = "it can run on F.Cu to U21."


class Refused(Exception):
    pass


def edit_text(name, text):
    for start, end, new in [(s, e, n) for f, s, e, n in BLOCKS if f == name]:
        i = text.find(start)
        if i >= 0:
            j = text.find(end, i)
            if j < 0 or text.count(start) != 1:
                raise Refused(f"{name}: cannot find the block {start.strip()!r}")
            text = text[:i] + new + text[j:]
        elif new not in text:
            raise Refused(f"{name}: has neither form of the block {start.strip()!r}")
    for old, new in TEXT.get(name, []):
        if new and new in text:         # done already; some new texts contain their old one
            continue
        n = text.count(old)
        if n == 1:
            text = text.replace(old, new)
        elif not (n == 0 and not new):  # a plain removal that is done has neither
            raise Refused(f"{name} has {n} of {old[:60]!r}")
    return text


def edit_parts(text):
    lines = [ln for ln in text.splitlines(keepends=True) if not ln.startswith(PARTS_DROP)]
    if PARTS_H3 in lines:
        return "".join(lines)
    at = [i for i, ln in enumerate(lines) if ln.startswith(PARTS_AFTER)]
    if len(at) != 1:
        raise Refused("parts.csv has no single H2 row")
    lines.insert(at[0] + 1, PARTS_H3)
    return "".join(lines)


def edit_alloc(text):
    d = json.loads(text)
    d.pop("qspi_flash", None)
    free = dict(d["_free"])
    for port, sig in FREED.items():
        free.setdefault(port, f"spare, not brought out, {sig} until 2026-11-02")
    d["_free"] = dict(sorted(free.items()))
    if ALLOC_NOTE not in d["_comment"]:
        d["_comment"].append(ALLOC_NOTE)
    act = d["power_sequencing"]["ACT_EN"]
    act["why"] = act["why"].replace(ACT_OLD, ACT_NEW)
    if "U12" in act["why"]:
        raise Refused("gpio_alloc.json: ACT_EN still names U12")
    return json.dumps(d, indent=2) + "\n"


def main():
    hw = Path(sys.argv[1])
    try:
        out = {}
        for name in ("netlist.txt", "netlist_parse.py", "kicad_pinmap.py", "netlist_check.py", "gpio-allocation.md"):
            out[name] = edit_text(name, (hw / name).read_text())
        out["parts.csv"] = edit_parts((hw / "parts.csv").read_text())
        out["gpio_alloc.json"] = edit_alloc((hw / "gpio_alloc.json").read_text())
    except (Refused, KeyError, OSError, ValueError) as e:
        print(f"REFUSED, nothing written: {e}", file=sys.stderr)
        return 1
    changed = [n for n, t in out.items() if (hw / n).read_text() != t]
    for name in changed:
        (hw / name).write_text(out[name])
    print(f"no flash: {', '.join(changed) if changed else 'nothing to do'} in {hw}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
