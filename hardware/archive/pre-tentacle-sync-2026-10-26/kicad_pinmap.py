#!/usr/bin/env python3
"""Build a pin name -> pin number map by reading KiCad's own symbol libraries.

The source netlist uses pin NAMES; KiCad needs pad NUMBERS. Rather than typing
64-pin datasheets by hand, this pulls both from the installed KiCad symbols,
which already carry name and number for every pin.

Usage:
    python kicad_pinmap.py --netlist build/netlist.json -o build/pinmap.json
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

SYMBOL_DIRS = [
    Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols"),
    Path("/usr/share/kicad/symbols"),
]

# refdes -> (library file, symbol name, footprint). Footprints are the standard
# KiCad ones; change them if you fit a different package.
PARTS: dict[str, tuple[str, str, str]] = {
    # Rebuilt 2026-10-16 for the powerbank architecture. Every symbol name below
    # was verified to exist in the installed KiCad libraries before being listed.
    # Deleted with the cell/charger/boost: U1, U2, U3, U7, U8, U14, U15, U17, U20.
    "J1":  ("Connector.kicad_sym", "USB_C_Receptacle_USB2.0_16P",
            "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12"),
    "U4":  ("Regulator_Linear.kicad_sym", "ME6211C33M5", "Package_TO_SOT_SMD:SOT-23-5"),
    "U5":  ("Regulator_Linear.kicad_sym", "ME6211C33M5", "Package_TO_SOT_SMD:SOT-23-5"),
    "U23": ("Regulator_Linear.kicad_sym", "ME6211C33M5", "Package_TO_SOT_SMD:SOT-23-5"),
    "U6":  ("Regulator_SwitchedCapacitor.kicad_sym", "LM27762",
            "Package_DFN_QFN:WSON-10-1EP_3x3mm_P0.5mm_EP1.65x2.4mm"),
    "U10": ("Analog_ADC.kicad_sym", "ADS1299", "Package_QFP:TQFP-64_10x10mm_P0.5mm"),
    "U12": ("Memory_Flash.kicad_sym", "W25Q128JVE", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"),
    "U13": ("Logic_LevelTranslator.kicad_sym", "SN74LVC2T45DCUR",
            "Package_SO:VSSOP-8_2.3x2mm_P0.5mm"),
    "U16": ("Sensor_Motion.kicad_sym", "LIS3DH", "Package_LGA:LGA-16_3x3mm_P0.5mm"),
    "U22": ("Driver_LED.kicad_sym", "PCA9685PW", "Package_SO:TSSOP-28_4.4x9.7mm_P0.65mm"),
    "Q3":  ("Transistor_FET.kicad_sym", "AO3400A", "Package_TO_SOT_SMD:SOT-23"),
    "SW1": ("Switch.kicad_sym", "SW_DPDT_x2", ""),
    "SW2": ("Switch.kicad_sym", "SW_Push", "Button_Switch_SMD:SW_SPST_PTS645"),
}

# Parts with NO symbol in the installed KiCad libraries. Pin numbers typed from
# the datasheet, so each carries a [verify] obligation.
MANUAL: dict[str, tuple[str, str, dict[str, str]]] = {
    # TPS22918DBV, SOT-23-6. [verify] against TI SLVSD76.
    "U21": ("TPS22918DBVR", "Package_TO_SOT_SMD:SOT-23-6",
            {"VIN": "1", "GND": "2", "ON": "3", "CT": "4", "QOD": "5", "VOUT": "6"}),
}

# Two-pin wire-to-board connectors: pin names in the netlist are already 1/2.
# Rebuilt 2026-10-16: J2/J3 are deleted (no cell); the electrode set is J6-J12
# plus the two earlobe clips J16/J17. J14 is the haptic.
for _j in ("J6", "J7", "J8", "J9", "J10", "J11", "J12", "J14", "J16", "J17"):
    PARTS[_j] = ("Connector.kicad_sym", "Conn_01x02_Pin",
                 "Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal")
# ONLY D14-D17 are WS2812 suit stones. The old range(14, 30) was a v1 assumption
# from when there were 16 of them, and it was silently mislabelling D18-D20 (0603
# status LEDs) and D21 (the SS34 Schottky flyback) as addressable LEDs.
for _n in range(14, 18):
    PARTS[f"D{_n}"] = ("LED.kicad_sym", "WS2812", "LED_SMD:LED_WS2812B_PLCC4_5.0x5.0mm_P3.2mm")
for _n in (18, 19, 20):
    PARTS[f"D{_n}"] = ("Device.kicad_sym", "LED", "LED_SMD:LED_0603_1608Metric")
# D1 (power LED) and D21 (SS34) fall through to the POLARISED branch: K=1, A=2.
# Single-pin test pads.
for _t in ("TP1", "TP2", "TP3", "TP4", "TP5"):
    PARTS[_t] = ("Connector.kicad_sym", "TestPoint", "TestPoint:TestPoint_Pad_D1.5mm")

# KiCad symbol pin name -> the name used in this netlist. KiCad writes subscripts as
# V_{BAT} and uses part-specific names (SPC for I2C clock on an LIS3DH, CP for the
# LM27762 charge-pump output).
ALIASES: dict[str, tuple[str, ...]] = {
    "VDD": ("VCC", "V_{DD}", "VIN"), "VCC": ("VDD", "V_{CC}"),
    "VSS": ("GND", "V_{SS}"), "GND": ("VSS", "PGND", "AGND"),
    "VBAT": ("BAT", "V_{BAT}"), "BAT": ("VBAT",),
    "VOUT+": ("OUT+",), "VOUT-": ("OUT-",), "C1+": ("C+",), "C1-": ("C-",),
    "CPOUT": ("CP",), "EN": ("EN+", "EN-", "CE"),
    # ME6211 spells its rails V_{IN}/V_{OUT}/V_{SS} and its enable CE.
    "IN": ("VIN", "V_{IN}"), "OUT": ("VOUT", "V_{OUT}"),
    # KiCad's USB-C symbols call the shell SHIELD.
    "SHELL": ("SHIELD",), "SHIELD": ("SHELL",),
    "SCL": ("SPC", "SCL/SPC"), "SDA": ("SDI", "SDA/SDI", "SDI/SDA"),
    "SDO/SA0": ("SDO", "SA0"), "DIN": ("DI",), "DOUT": ("DO",),
    "I/O1": ("IO1",), "I/O2": ("IO2",),
    "D+": ("D+_1", "DP1", "D+1"), "D-": ("D-_1", "DN1", "D-1"),
    # A DPDT's two poles: COM is the wiper (B), ON is one throw (A).
    "A_COM": ("B",), "A_ON": ("A",), "B_COM": ("B",), "B_ON": ("A",),
}
# Two-terminal parts: pin names in the netlist are already 1/2.
TWO_TERMINAL = ("R", "C", "FB", "L")
# Verified against KiCad Device.kicad_sym: D, D_Schottky and LED are all K=1, A=2.
FOOTPRINT_OVERRIDES = {
    "D1": "LED_SMD:LED_0603_1608Metric", "D18": "LED_SMD:LED_0603_1608Metric",
    "D19": "LED_SMD:LED_0603_1608Metric", "D20": "LED_SMD:LED_0603_1608Metric",
    "D21": "Diode_SMD:D_SMA",            # SS34 flyback
    "D22": "Diode_SMD:D_SMA",            # SMAJ5.0A TVS, same land as SS34
    "C16": "Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B",   # 100 uF tantalum, VCAP1
}
POLARISED = {"D": {"A": "2", "K": "1", "1": "1", "2": "2"}}
PASSIVE_FP = {"R": "Resistor_SMD:R_0603_1608Metric",
              "C": "Capacitor_SMD:C_0603_1608Metric",
              "FB": "Inductor_SMD:L_0805_2012Metric",
              "L": "Inductor_SMD:L_0805_2012Metric"}


def _norm(name: str) -> str:
    """Normalise KiCad and netlist pin names to a common form.

    KiCad writes active-low as ~{CS} and subscripts as V_{BAT}; the netlist writes
    CS and VBAT. Bracketed alternates like DI(IO0) are reduced to the primary name.
    """
    n = name.strip()
    n = re.sub(r"~\{([^}]*)\}", r"\1", n)          # ~{CS} -> CS
    n = re.sub(r"_\{([^}]*)\}", r"\1", n)          # V_{BAT} -> VBAT
    n = re.sub(r"\(([^)]*)\)", "", n)              # DI(IO0) -> DI
    n = n.replace("~", "").replace("/", "/").strip()
    return n.upper()


def _candidates(pin: str) -> list[str]:
    """Every spelling worth trying for one netlist pin name."""
    key = _norm(pin)
    out = [key]
    out.extend(ALIASES.get(key, ()))
    if key.startswith("/"):                          # /CS -> CS
        out.append(key[1:])
    for part in key.split("/"):                      # SDO/SA0 -> SDO, SA0
        part = part.strip()
        if part and part not in out:
            out.append(part)
            out.extend(ALIASES.get(part, ()))
    return out


def _symbol_block(text: str, symname: str) -> str | None:
    i = text.find(f'(symbol "{symname}"')
    if i < 0:
        return None
    depth, j = 0, i
    while j < len(text):
        if text[j] == "(":
            depth += 1
        elif text[j] == ")":
            depth -= 1
            if depth == 0:
                break
        j += 1
    return text[i : j + 1]


def symbol_pins(libfile: str, symname: str, _depth: int = 0) -> dict[str, str]:
    for d in SYMBOL_DIRS:
        p = d / libfile
        if p.exists():
            break
    else:
        return {}
    text = p.read_text()
    block = _symbol_block(text, symname)
    if block is None:
        return {}
    # KiCad symbols inherit: a derived symbol carries (extends "BASE") and no pins
    # of its own, so the pin list has to come from the base.
    m = re.search(r'\(extends\s+"([^"]+)"', block)
    if m and _depth < 4:
        inherited = symbol_pins(libfile, m.group(1), _depth + 1)
        if inherited:
            return inherited
    out: dict[str, str] = {}
    for nm, num in re.findall(r'\(name\s+"([^"]*)".*?\(number\s+"([^"]*)"', block, re.S):
        key = _norm(nm)
        if key and key not in ("NC", "~"):
            out.setdefault(key, num)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--netlist", type=Path, default=Path("build/netlist.json"))
    ap.add_argument("-o", "--out", type=Path, default=Path("build/pinmap.json"))
    ap.add_argument("--gpio", type=Path, default=Path("gpio_alloc.json"),
                    help="nRF52840 signal -> port allocation for U11")
    ap.add_argument("--mcu", default="U11")
    args = ap.parse_args()

    data = json.loads(args.netlist.read_text())
    used: dict[str, set[str]] = {r: set(p) for r, p in data["components"].items()}

    pinmap: dict[str, dict[str, str]] = {}
    report: list[tuple[str, int, int, list[str]]] = []

    for ref, pins in sorted(used.items()):
        prefix = re.match(r"[A-Z]+", ref).group(0)
        entry: dict[str, str] = {}
        if ref in MANUAL:
            partname, fp, table = MANUAL[ref]
            entry["_part"] = partname
            entry["_footprint"] = fp
            entry["_source"] = "MANUAL - datasheet, [verify]"
            unresolved = [p for p in sorted(pins) if p not in table]
            for pin in sorted(pins):
                if pin in table:
                    entry[pin] = table[pin]
            report.append((ref, len(pins) - len(unresolved), len(pins), unresolved))
        elif ref in PARTS:
            libfile, symname, fp = PARTS[ref]
            table = symbol_pins(libfile, symname)
            entry["_part"] = symname
            entry["_footprint"] = fp
            unresolved = []
            for pin in sorted(pins):
                num = None
                for cand in _candidates(pin):
                    if cand in table:
                        num = table[cand]
                        break
                if not num and pin.isdigit():
                    # Conn_01x02_Pin names its pins Pin_1/Pin_2; a netlist that
                    # already uses numbers needs no lookup.
                    num = pin
                if num:
                    entry[pin] = num
                else:
                    unresolved.append(pin)
            report.append((ref, len(pins) - len(unresolved), len(pins), unresolved))
        elif prefix in POLARISED:
            table = POLARISED[prefix]
            entry["_part"] = ""
            entry["_footprint"] = FOOTPRINT_OVERRIDES.get(ref, "Diode_SMD:D_SMA")
            unresolved = [p for p in sorted(pins) if _norm(p) not in table]
            for pin in sorted(pins):
                if _norm(pin) in table:
                    entry[pin] = table[_norm(pin)]
            report.append((ref, len(pins) - len(unresolved), len(pins), unresolved))
        elif prefix in TWO_TERMINAL:
            entry["_part"] = ""
            entry["_footprint"] = FOOTPRINT_OVERRIDES.get(ref, PASSIVE_FP.get(prefix, ""))
            for pin in sorted(pins):
                if pin in ("1", "2"):
                    entry[pin] = pin
            report.append((ref, len(entry) - 2, len(pins), [p for p in pins if p not in ("1", "2")]))
        elif all(pin.isdigit() for pin in pins):
            # A connector described by pin number already: nothing to resolve.
            entry["_part"] = ""
            entry["_footprint"] = ""
            for pin in sorted(pins, key=int):
                entry[pin] = pin
            report.append((ref, len(pins), len(pins), []))
        else:
            entry["_part"] = ""
            entry["_footprint"] = ""
            report.append((ref, 0, len(pins), sorted(pins)))
        pinmap[ref] = entry

    # Fold the MCU allocation in. The netlist labels U11's pins by the signal on
    # them (<ADS_SCLK>, <GPIO CHG_EEG>, <AIN VBAT_EEG_SENSE>), so match on that.
    mcu_done = 0
    if args.gpio.exists() and args.mcu in pinmap:
        alloc = json.loads(args.gpio.read_text())
        sig2pin: dict[str, str] = {}
        for group, items in alloc.items():
            if group.startswith("_"):
                continue
            for sig, spec in items.items():
                if not sig.startswith("_") and isinstance(spec, dict):
                    sig2pin[sig.upper()] = spec["pin"]
        entry = pinmap[args.mcu]
        entry["_part"] = "nRF52840 module"
        for pin in list(used[args.mcu]):
            # "<GPIO ADS_RESET>" / "<AIN VBAT_EEG_SENSE>" / "<ADS_SCLK>" -> signal name
            sig = re.sub(r"^<\s*(?:GPIO|AIN)?\s*", "", pin).rstrip(">").strip().upper()
            if sig in sig2pin:
                entry[pin] = sig2pin[sig]
                mcu_done += 1

    args.out.write_text(json.dumps(pinmap, indent=2))

    resolved = sum(r[1] for r in report)
    total = sum(r[2] for r in report)
    print(f"wrote {args.out}")
    print(f"pins resolved from KiCad symbol libraries: {resolved}/{total} ({resolved/total:.0%})")
    if mcu_done:
        print(f"{args.mcu}: {mcu_done} pins allocated from {args.gpio.name} "
              f"(port names - a module pad map is still needed for import)")
    print("\nper significant part:")
    for ref, ok, tot, missing in report:
        if ref in PARTS or (tot > 4 and ok < tot):
            flag = "" if ok == tot else f"  <-- unresolved: {', '.join(missing[:6])}"
            print(f"  {ref:<5} {ok:>3}/{tot:<3}{flag}")
    still = sorted({r[0] for r in report if r[1] == 0 and r[2] > 0})
    print(f"\n{len(still)} components have no pin numbers yet: {', '.join(still[:18])}"
          + (" ..." if len(still) > 18 else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
