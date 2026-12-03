#!/usr/bin/env python3
"""Invariant checks on the compiled netlist. Run after netlist_parse.py.

The parser reads a human-written file and is happy to produce *a* netlist from
almost anything - including one with a short in it. This is the safety net: it
fails loudly on the classes of mistake that have actually occurred in this
project, each of which the parser accepted silently.

    python3 netlist_check.py            # exit 0 = clean, 1 = errors

ERROR = would put a wrong or missing connection into the board.
WARN  = probably intentional, but read it.
"""

from __future__ import annotations

import collections
import csv
import json
import re
import sys
from pathlib import Path

from netlist_parse import NETLESS

HERE = Path(__file__).parent
KNOWN_PREFIX = ("U", "J", "R", "C", "D", "Q", "L", "F", "FB", "SW", "NT", "TP")
TWO_PIN = ("R", "C", "D", "L", "FB")
# JLC = placed by JLC from stock. CONSIGN = placed by JLC from parts we send
# (the ISP1807 is stock 0). HAND = fitted here, no feeder fee. DNP = footprint only.
# PCB = copper only, never a part (test pads, the net tie, the Tag-Connect lands).
FITS = ("JLC", "CONSIGN", "HAND", "DNP", "PCB")
KICAD_FP = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
# The sunstone panel the crown rides. Its codes cost the crown no extra line fee.
PANEL_BOM = Path("/Users/kai/Code/Refugee-AR/hardware/sunstone/panel/panel_bom_jlc.csv")


def main() -> int:
    rows = list(csv.DictReader(open(HERE / "nets.csv")))
    errors: list[str] = []
    warns: list[str] = []

    pin_nets: dict[tuple[str, str], set[str]] = collections.defaultdict(set)
    net_pins: dict[str, set[tuple[str, str]]] = collections.defaultdict(set)
    for r in rows:
        key = (r["ref"], r["pin_name"])
        pin_nets[key].add(r["net"])
        net_pins[r["net"]].add(key)

    # 1. a physical pin cannot sit on two nets: that is a short or a typo
    for (ref, pin), nets in sorted(pin_nets.items()):
        if len(nets) > 1:
            errors.append(f"{ref}.{pin} is on {len(nets)} nets: {', '.join(sorted(nets))}")

    # 2. both legs of a two-terminal part on one net = the part is shorted out
    by_ref: dict[str, dict[str, set[str]]] = collections.defaultdict(dict)
    for (ref, pin), nets in pin_nets.items():
        by_ref[ref][pin] = nets
    for ref, pins in sorted(by_ref.items()):
        prefix = re.match(r"[A-Z]+", ref).group(0)
        if prefix in TWO_PIN:
            if len(pins) < 2:
                errors.append(f"{ref} has only {len(pins)} connected pin(s): {', '.join(sorted(pins))}")
            elif prefix != "D" and pins.get("1") and pins.get("2") and pins["1"] & pins["2"]:
                errors.append(f"{ref} has both pins on {', '.join(sorted(pins['1'] & pins['2']))} (shorted out)")

    # 3. designators that are really net names or prose (V5, P0, VCAP2 ...)
    for ref in sorted(by_ref):
        if re.match(r"[A-Z]+", ref).group(0) not in KNOWN_PREFIX:
            errors.append(f"{ref} is not a plausible designator (a net name or prose read as a part?)")

    # 4. nets with a single node
    for net, pins in sorted(net_pins.items()):
        if len(pins) == 1 and not net.startswith(("_CHAIN", "_BLOCK")):
            warns.append(f"net {net} has one node: {next(iter(pins))[0]}.{next(iter(pins))[1]}")

    # 5. leftover pseudo-nets mean a line was read as a chain, not a net
    pseudo = sorted(n for n in net_pins if n.startswith(("_CHAIN", "_BLOCK")))
    if pseudo:
        warns.append(f"{len(pseudo)} pseudo-nets from arrow chains / prose, e.g. {pseudo[0][:60]}")

    # 6. one physical GPIO driving two signals
    alloc = json.load(open(HERE / "gpio_alloc.json"))
    by_pin: dict[str, list[str]] = collections.defaultdict(list)
    for group, items in alloc.items():
        if group.startswith("_") or not isinstance(items, dict):
            continue
        for sig, spec in items.items():
            if isinstance(spec, dict) and re.fullmatch(r"P[01]\.\d\d", str(spec.get("pin", ""))):
                by_pin[spec["pin"]].append(f"{group}/{sig}")
    optional = {"debug/UART_TX", "debug/UART_RX", "module_fixed/P0", "debug/nRESET"}
    for pin, sigs in sorted(by_pin.items()):
        live = [s for s in sigs if s not in optional]
        if len(live) > 1:
            errors.append(f"GPIO {pin} is assigned to {len(live)} signals: {', '.join(live)}")

    # 7. signals allocated but never wired to the MCU, and the reverse
    nl = json.load(open(HERE / "netlist.json"))
    wired = {re.sub(r"^<\s*(?:GPIO|AIN)?\s*", "", p).rstrip(">").strip().upper()
             for p in nl["components"].get("U11", [])}
    # QSPI used to be excluded here because the netlist never wired it; it is real
    # nets since 2026-10-26, so it is checked like everything else.
    entries = [(sig, spec) for g, items in alloc.items()
               if not g.startswith("_") and isinstance(items, dict)
               for sig, spec in items.items() if isinstance(spec, dict) and "pin" in spec]
    signals = {sig.upper() for sig, spec in entries
               if re.fullmatch(r"P[01]\.\d\d", str(spec["pin"]))}
    # Module pads that are not GPIOs: module_fixed, plus allocations to a named pad
    # (SWDIO, SWCLK) rather than a port.
    module_pads = {name.upper() for name in alloc.get("module_fixed", {}) if not name.startswith("_")}
    module_pads |= {sig.upper() for sig, spec in entries
                    if not re.fullmatch(r"P[01]\.\d\d", str(spec["pin"]))}
    for sig in sorted(wired - signals - module_pads):
        errors.append(f"U11 pin <{sig}> is wired in the netlist but has no GPIO allocation")
    for sig in sorted(signals - wired):
        if not sig.startswith(("UART", "NRESET", "BRK_", "P0")):
            warns.append(f"GPIO signal {sig} is allocated but not wired to U11 in the netlist")

    # 8. every wired pin has a pad number. Catches a GPIO allocated to a port the
    # module does not bond out, and a pin name the KiCad symbol does not have.
    pm_path = HERE / "pinmap.json"
    if pm_path.exists():
        pinmap = json.load(open(pm_path))
        for (ref, pin) in sorted(pin_nets):
            if ref in pinmap and pin not in pinmap[ref]:
                errors.append(f"{ref}.{pin} has no pad number in pinmap.json")
            elif ref not in pinmap:
                errors.append(f"{ref} is not in pinmap.json")

    # 8b. every part has a footprint that exists, and every pad crown.net will use is a
    # real pad of that footprint. A part with no footprint is silently DROPPED by
    # KiCad's netlist import - F1, SW1, NT1 and TP10 were, taking the whole power
    # path and the only ground join with them, while every other check passed.
    if pm_path.exists():
        for ref, entry in sorted(pinmap.items()):
            fp = entry.get("_footprint", "")
            if not fp:
                errors.append(f"{ref} has no footprint - KiCad would drop it on import")
                continue
            lib, _, name = fp.partition(":")
            path = (HERE / f"{lib}.pretty" if (HERE / f"{lib}.pretty").exists()
                    else KICAD_FP / f"{lib}.pretty") / f"{name}.kicad_mod"
            if not path.exists():
                errors.append(f"{ref} footprint {fp} not found ({path})")
                continue
            land = set(re.findall(r'\(pad\s+"([^"]*)"', path.read_text()))
            for (r, pin) in pin_nets:
                if r != ref or pin not in entry:
                    continue
                for pad in (entry[pin] if isinstance(entry[pin], list) else [entry[pin]]):
                    if pad not in land:
                        errors.append(f"{ref}.{pin} -> pad {pad}, which {name} does not have")

    # 9. parts.csv: one row per board part, a known fit, and an LCSC code on every
    # part JLC places. Until 2026-10-26 values and codes lived only in prose.
    parts_path = HERE / "parts.csv"
    jlc_codes: dict[str, list[str]] = collections.defaultdict(list)
    if parts_path.exists():
        prows = [r for r in csv.DictReader(ln for ln in open(parts_path) if not ln.startswith("#"))
                 if r["ref"]]
        seen = collections.Counter(r["ref"] for r in prows)
        for ref, n in seen.items():
            if n > 1:
                errors.append(f"parts.csv lists {ref} {n} times")
        for r in prows:
            if r["fit"] not in FITS:
                errors.append(f"parts.csv {r['ref']}: fit '{r['fit']}' is not one of {', '.join(FITS)}")
            if r["fit"] in ("JLC", "CONSIGN") and not re.fullmatch(r"C\d+", r["lcsc"]):
                errors.append(f"parts.csv {r['ref']}: machine-placed but has no LCSC code")
            if r["ref"] not in by_ref and r["ref"] not in NETLESS:
                errors.append(f"parts.csv {r['ref']} is not in the netlist")
            if r["fit"] == "JLC":
                jlc_codes[r["lcsc"]].append(r["ref"])
        for ref in sorted(set(by_ref) - set(seen)):
            errors.append(f"{ref} is in the netlist but has no parts.csv row")
    else:
        warns.append("no parts.csv - values, packages and LCSC codes are unchecked")

    print(f"{len(by_ref)} components, {len(net_pins)} nets, {len(pin_nets)} pins checked")
    if jlc_codes:
        # The fee is $1.50 per UNIQUE part number. A code already on the sunstone
        # panel costs the crown nothing extra if it rides that order.
        panel = set()
        if PANEL_BOM.exists():
            panel = {r["LCSC Part #"].strip() for r in csv.DictReader(open(PANEL_BOM))}
        new = sorted(c for c in jlc_codes if c not in panel)
        print(f"JLC-placed: {len(jlc_codes)} unique part numbers"
              + (f"; {len(new)} not already on the sunstone panel = ${1.5 * len(new):.2f} in fees:"
                 if PANEL_BOM.exists() else f" (panel BOM not found at {PANEL_BOM})"))
        if PANEL_BOM.exists():
            for c in new:
                print(f"    {c:<10} {', '.join(sorted(jlc_codes[c]))}")
    for w in warns:
        print(f"  WARN  {w}")
    for e in errors:
        print(f"  ERROR {e}")
    print(f"\n{len(errors)} error(s), {len(warns)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
