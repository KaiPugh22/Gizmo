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

HERE = Path(__file__).parent
KNOWN_PREFIX = ("U", "J", "R", "C", "D", "Q", "L", "F", "FB", "SW", "NT", "TP")
TWO_PIN = ("R", "C", "D", "L", "FB")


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
    signals = {sig.upper() for g, items in alloc.items()
               if not g.startswith("_") and isinstance(items, dict)
               for sig, spec in items.items() if isinstance(spec, dict) and "pin" in spec
               and re.fullmatch(r"P[01]\.\d\d", str(spec["pin"])) and not sig.startswith("QSPI")}
    module_pads = {name.upper() for name in alloc.get("module_fixed", {}) if not name.startswith("_")}
    for sig in sorted(wired - signals - module_pads):
        errors.append(f"U11 pin <{sig}> is wired in the netlist but has no GPIO allocation")
    for sig in sorted(signals - wired):
        if not sig.startswith(("UART", "NRESET", "BRK_", "P0")):
            warns.append(f"GPIO signal {sig} is allocated but not wired to U11 in the netlist")

    print(f"{len(by_ref)} components, {len(net_pins)} nets, {len(pin_nets)} pins checked")
    for w in warns:
        print(f"  WARN  {w}")
    for e in errors:
        print(f"  ERROR {e}")
    print(f"\n{len(errors)} error(s), {len(warns)} warning(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
