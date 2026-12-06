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
import csv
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
    # 2026-10-26: LM27762 is only made as the DSS WSON-12 3x2 (LM27762DSSR, C473398);
    # the WSON-10 3x3 land that was here does not fit it. Footprint is the symbol's own.
    "U6":  ("Regulator_SwitchedCapacitor.kicad_sym", "LM27762",
            "Package_SON:WSON-12-1EP_3x2mm_P0.5mm_EP1x2.65_ThermalVias"),
    "U10": ("Analog_ADC.kicad_sym", "ADS1299", "Package_QFP:TQFP-64_10x10mm_P0.5mm"),
    # 2026-10-26: LSM6DS3TR-C (C967633, Polariser v2's IMU, already on the panel)
    # replaces the LIS3DH. Same LGA-14 pinout as KiCad's LSM6DS3 symbol.
    "U16": ("Sensor_Motion.kicad_sym", "LSM6DS3",
            "Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y"),
    "U22": ("Driver_LED.kicad_sym", "PCA9685PW", "Package_SO:TSSOP-28_4.4x9.7mm_P0.65mm"),
    # Hand-fitted bin parts: the lands are a sensible default, [verify] against the part.
    "F1":  ("Device.kicad_sym", "Fuse", "Fuse:Fuse_1812_4532Metric"),
    "NT1": ("Device.kicad_sym", "NetTie_2", "NetTie:NetTie-2_SMD_Pad2.0mm"),
}

# Parts with NO symbol in the installed KiCad libraries. Pin numbers typed from
# the datasheet, so each carries a [verify] obligation.
MANUAL: dict[str, tuple[str, str, dict[str, str]]] = {
    # TPS22918DBV, SOT-23-6. [verify] against TI SLVSD76.
    "U21": ("TPS22918DBVR", "Package_TO_SOT_SMD:SOT-23-6",
            {"VIN": "1", "GND": "2", "ON": "3", "CT": "4", "QOD": "5", "VOUT": "6"}),
    # TPD4E1B06DCKR, SC-70-6, ESD clamps: U24 on USB, U25 and U26 on the electrodes. [verify] against the TI datasheet
    # Table 4-1, DCK column: IO1 1, IO2 2, GND 3, IO3 4, IO4 5, NC 6.
    # LBSS138DW1T1G, dual N-FET: one channel per stone LED. Pins from the LCSC symbol for C525406.
    "Q1": ("LBSS138DW1T1G", "Package_TO_SOT_SMD:SOT-363_SC-70-6",
           {"S1": "1", "G1": "2", "D2": "3", "S2": "4", "G2": "5", "D1": "6"}),
    "Q2": ("LBSS138DW1T1G", "Package_TO_SOT_SMD:SOT-363_SC-70-6",
           {"S1": "1", "G1": "2", "D2": "3", "S2": "4", "G2": "5", "D1": "6"}),
    "U24": ("TPD4E1B06DCKR", "Package_TO_SOT_SMD:SOT-363_SC-70-6",
            {"IO1": "1", "IO2": "2", "GND": "3", "IO3": "4", "IO4": "5", "NC": "6"}),
    "U25": ("TPD4E1B06DCKR", "Package_TO_SOT_SMD:SOT-363_SC-70-6",
            {"IO1": "1", "IO2": "2", "GND": "3", "IO3": "4", "IO4": "5", "NC": "6"}),
    "U26": ("TPD4E1B06DCKR", "Package_TO_SOT_SMD:SOT-363_SC-70-6",
            {"IO1": "1", "IO2": "2", "GND": "3", "IO3": "4", "IO4": "5", "NC": "6"}),
}

# ISP1807-LR-RS pad map: the sunstone Main Board's isp1807.py PINMAP plus pads 63/64,
# checked against DS1807 R19 section 3 and Insight SiP's own Eagle library
# (Main Board/vendor/ISP1807LR_Int.lbr). The sunstone PINMAP stops at 62 and its
# docstring says P1.01/P1.04 are not bonded out - they ARE: P1.04 = 63, P1.01 = 64.
# Only P0.00/P0.01 (the module's internal 32 kHz crystal) are unbonded, so a signal
# allocated there has no pad, stays unresolved and is reported. Pads 65-78 are NC.
# The footprint is the Main Board's own, copied into Crown.pretty.
ISP1807_PADS: dict[str, str] = {
    "P1.04": "63", "P1.01": "64",
    "P0.09": "2", "P0.12": "3", "P0.10": "4", "P0.14": "5", "P0.26": "6",
    "D+": "8", "P0.16": "9", "D-": "10", "P0.21": "11", "VBUS": "12",
    "P0.18": "13", "P0.20": "15", "P0.22": "17", "P0.24": "19", "OUT_ANT": "20",
    "OUT_MOD": "22", "VCC": "26", "P0.17": "27", "SWDIO": "28", "P0.13": "29",
    "SWDCLK": "30", "P0.08": "32", "P0.07": "33", "P0.06": "34", "P0.04": "35",
    "P0.05": "36", "P0.15": "37", "P0.03": "38", "P0.27": "39", "P0.02": "40",
    "P0.25": "41", "P0.31": "42", "P0.11": "43", "P0.30": "44", "P0.19": "45",
    "P0.29": "46", "P0.23": "47", "P0.28": "48", "P1.02": "49", "P1.06": "50",
    "P1.15": "51", "P1.14": "52", "P1.13": "53", "P1.05": "54", "P1.08": "55",
    "P1.09": "56", "P1.00": "57", "P1.03": "58", "P1.12": "59", "P1.10": "60",
    "P1.11": "61", "P1.07": "62",
}
ISP1807_GND = ["1", "7", "14", "16", "18", "21", "23", "24", "25", "31"]   # VSS pads
# U11 was the ISP1807 until 2026-11-04; the map above is kept for reference only.

# HJSIP HJ-840 pad map (U11 since 2026-11-04): the same nRF52840 in a 7.0 x 6.2 mm LGA-64
# with its own antenna, pads A1..H8 (rows A-H at 0.90 mm, columns 1-8 at 0.65 mm). From
# HJSIP's Hardware Design Manual V1.7, Table 2-2, as the sunstone Main Board's hj840.py
# PINMAP. All 48 ports are bonded out, P0.00/P0.01 included (the module has no 32 kHz
# crystal; gpio_alloc.json keeps them free in case one is added). The footprint is the
# Main Board's hj840_footprint.py output, copied into Crown.pretty.
_HJ840_ROWS = {
    "A": "GND P1.01 P0.21 P0.20 P0.17 P0.14 ANT BOARD_ANT",
    "B": "P0.22 P1.04 P1.07 P0.09 P1.05 P0.24 P1.06 P1.14",
    "C": "P0.25 SWDIO SWDCLK DEC5 P0.10 P0.13 P1.11 P1.12",
    "D": "P0.19 P1.00 P1.02 P1.03 P0.23 P1.10 P1.13 P0.31",
    "E": "P0.18 P0.15 P0.16 P1.08 P1.15 P0.02 P0.28 P0.03",
    "F": "D+ VBUS P0.11 P0.07 P0.27 P0.00 P0.30 P0.29",
    "G": "D- DECUSB P0.12 P1.09 P0.05 P0.01 P0.26 P0.06",
    "H": "DCCH VDDH VDD VDD P0.08 DEC1 P0.04 GND",
}
HJ840_PADS: dict[str, str] = {}
for _row, _names in _HJ840_ROWS.items():
    for _col, _name in enumerate(_names.split(), 1):
        if _name not in ("GND", "VDD"):
            HJ840_PADS[_name] = f"{_row}{_col}"
# The netlist keeps its package-agnostic pin names: VCC is the supply (VDD H3/H4 and
# VDDH H2 tied = normal-voltage mode), OUT_MOD the radio's 50 ohm port (ANT, A7) and
# OUT_ANT the built-in antenna (BOARD_ANT, A8). DCCH, DEC1, DEC5 and DECUSB stay open.
MANUAL["U11"] = ("HJ-840", "Crown:HJSIP_HJ-840_LGA-64_7.0x6.2mm",
                 {**HJ840_PADS, "GND": ["A1", "H8"], "VCC": ["H2", "H3", "H4"],
                  "OUT_MOD": "A7", "OUT_ANT": "A8", "SWCLK": "C3", "NRESET": "E1"})

# Every wire connector is a hand-fitted 2.54 mm through-hole header (user decision,
# 2026-10-26: "2.54mm headers then I have options") - the holes take pin headers,
# sockets, keyed 2.54 mm housings or soldered wires. It replaced JST-PH SMD, which had
# replaced a JST-SH land the same day.
# Electrodes and earlobe clips: FEMALE sockets. Everything else on the board is male,
# so an electrode lead (male pins) cannot mate with an actuator header at any offset.
# All 8 share one 2x08 (2026-10-31): odd pins signals, even pins their GND_EEG shields.
PARTS["J6"] = ("Connector.kicad_sym", "Conn_02x08_Odd_Even",
               "Connector_PinSocket_2.54mm:PinSocket_2x08_P2.54mm_Vertical")
# All six servos share one 2x06 (2026-10-31): odd pins power, even pins signals.
PARTS["J22"] = ("Connector.kicad_sym", "Conn_02x06_Odd_Even",
                "Connector_PinHeader_2.54mm:PinHeader_2x06_P2.54mm_Vertical")
# Stones: 3-pin male header, 1 signal, 2 VACT, 3 GND.
PARTS["J24"] = ("Connector.kicad_sym", "Conn_01x06_Pin",
                "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical")
# Hand-fitted 2.54 mm headers: the e-ink module (J5), programming and expansion (J18).
PARTS["J5"] = ("Connector.kicad_sym", "Conn_01x08_Pin",
               "Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical")
PARTS["J18"] = ("Connector.kicad_sym", "Conn_02x05_Odd_Even",
                "Connector_PinHeader_2.54mm:PinHeader_2x05_P2.54mm_Vertical")
# The suit stones are off-board (on the J24 harness), so there are no WS2812
# footprints on this board. D14-D17 were deleted 2026-10-26.
for _n in (18, 19, 20):
    PARTS[f"D{_n}"] = ("Device.kicad_sym", "LED", "LED_SMD:LED_0603_1608Metric")
# D1 (power LED) and D21 (SS34) fall through to the POLARISED branch: K=1, A=2.
# Plated M2 mounting holes, no net: they sit on opposite sides of the ground split.
for _h in ("H1", "H2", "H3"):
    PARTS[_h] = ("Mechanical.kicad_sym", "MountingHole_Pad", "MountingHole:MountingHole_2.2mm_M2_Pad")
# Single-pin test pads.
for _t in ("TP1", "TP2", "TP3", "TP4", "TP5", "TP10"):
    PARTS[_t] = ("Connector.kicad_sym", "TestPoint", "TestPoint:TestPoint_Pad_D2.0mm")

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
    "D22": "Diode_SMD:D_SMA",            # SMAJ5.0A TVS, same land as SS34
    "C16": "Capacitor_Tantalum_SMD:CP_EIA-3528-21_Kemet-B",   # 100 uF tantalum, VCAP1
}
POLARISED = {"D": {"A": "2", "K": "1", "1": "1", "2": "2"}}
# Passive footprints come from the package column of parts.csv. Until 2026-10-26
# every R and C was emitted as 0603, against a netlist that says 0201 for the 100 nF
# decoupling and 0402 for nearly everything else.
PASSIVE_LAND = {"0201": "0603Metric", "0402": "1005Metric", "0603": "1608Metric",
                "0805": "2012Metric", "1206": "3216Metric"}
PASSIVE_LIB = {"R": ("Resistor_SMD", "R"), "C": ("Capacitor_SMD", "C"),
               "FB": ("Inductor_SMD", "L"), "L": ("Inductor_SMD", "L")}


def passive_footprint(prefix: str, package: str) -> str:
    lib = PASSIVE_LIB.get(prefix)
    if not lib or package not in PASSIVE_LAND:
        return ""
    return f"{lib[0]}:{lib[1]}_{package}_{PASSIVE_LAND[package]}"


def load_parts(path: Path) -> dict[str, dict[str, str]]:
    """parts.csv: one row per designator - value, package, LCSC code and fit."""
    if not path.exists():
        return {}
    with path.open() as fh:
        rows = [r for r in csv.DictReader(ln for ln in fh if not ln.startswith("#")) if r.get("ref")]
    return {r["ref"].strip(): r for r in rows}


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


def symbol_pins(libfile: str, symname: str, _depth: int = 0) -> dict[str, str | list[str]]:
    """Pin name -> pad number, or a LIST of pad numbers when several pads share a name.

    The ADS1299 has five AVDD, five AVSS, three DGND and two DVDD pads. Keeping only
    the first (as this did until 2026-10-26) left the rest unconnected in crown.net.
    """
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
    # Pins are grouped by unit. Same-name pins inside ONE unit are the same signal on
    # several pads (merge them); the same name in DIFFERENT units is a different
    # physical pin - SW1's two poles both have a "B" - so only the lowest unit's is used.
    starts = [(m.start(), int(m.group(1))) for m in
              re.finditer(rf'\(symbol "{re.escape(symname)}_(\d+)_\d+"', block)]
    found: dict[str, dict[int, list[str]]] = {}
    for m in re.finditer(r'\(name\s+"([^"]*)".*?\(number\s+"([^"]*)"', block, re.S):
        key, num = _norm(m.group(1)), m.group(2)
        unit = next((u for pos, u in reversed(starts) if pos < m.start()), 0)
        if key and key not in ("NC", "~"):
            pads = found.setdefault(key, {}).setdefault(unit, [])
            if num not in pads:
                pads.append(num)
    out: dict[str, str | list[str]] = {}
    for key, units in found.items():
        common = units.get(0, [])
        nonzero = [u for u in units if u]
        own = units[min(nonzero)] if nonzero else []
        pads = common + [p for p in own if p not in common]
        out[key] = pads[0] if len(pads) == 1 else pads
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--netlist", type=Path, default=Path("build/netlist.json"))
    ap.add_argument("-o", "--out", type=Path, default=Path("build/pinmap.json"))
    ap.add_argument("--gpio", type=Path, default=Path("gpio_alloc.json"),
                    help="nRF52840 signal -> port allocation for U11")
    ap.add_argument("--mcu", default="U11")
    ap.add_argument("--parts", type=Path, default=Path("parts.csv"),
                    help="ref -> value, package, LCSC, fit (JLC / HAND / DNP)")
    args = ap.parse_args()

    data = json.loads(args.netlist.read_text())
    used: dict[str, set[str]] = {r: set(p) for r, p in data["components"].items()}
    parts = load_parts(args.parts)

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
            entry["_footprint"] = FOOTPRINT_OVERRIDES.get(
                ref, passive_footprint(prefix, parts.get(ref, {}).get("package", "")))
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
        pads = MANUAL[args.mcu][2] if args.mcu in MANUAL else {}
        for pin in sorted(used[args.mcu]):
            # "<GPIO ADS_RESET>" / "<AIN VBAT_EEG_SENSE>" / "<ADS_SCLK>" -> signal name
            sig = re.sub(r"^<\s*(?:GPIO|AIN)?\s*", "", pin).rstrip(">").strip().upper()
            if sig in sig2pin:
                # port name -> module pad. A port the module does not bond out
                # (P0.00, P0.01) has no pad and stays unresolved, loudly.
                port = sig2pin[sig]
                if port in pads:
                    entry[pin] = pads[port]
                    mcu_done += 1
                else:
                    entry.pop(pin, None)
                    print(f"  {args.mcu}: {sig} is on {port}, which has NO pad on this module")
        # The per-part report above was taken before this fold; recount the MCU.
        left = sorted(p for p in used[args.mcu] if p not in entry)
        report = [(r, len(used[r]) - len(left), len(used[r]), left) if r == args.mcu else row
                  for row in report for r in [row[0]]]

    # Value, LCSC code and fit from parts.csv, carried into crown.net as fields.
    for ref, entry in pinmap.items():
        row = parts.get(ref)
        if row:
            entry["_value"] = row.get("value", "")
            entry["_lcsc"] = row.get("lcsc", "")
            entry["_fit"] = row.get("fit", "")

    args.out.write_text(json.dumps(pinmap, indent=2))

    resolved = sum(r[1] for r in report)
    total = sum(r[2] for r in report)
    print(f"wrote {args.out}")
    print(f"pins resolved from KiCad symbol libraries: {resolved}/{total} ({resolved/total:.0%})")
    if mcu_done:
        print(f"{args.mcu}: {mcu_done} signals allocated from {args.gpio.name} "
              f"and mapped to HJ-840 pads")
    missing_parts = sorted(set(used) - set(parts))
    if missing_parts:
        print(f"{len(missing_parts)} components have no parts.csv row: {', '.join(missing_parts)}")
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
