#!/usr/bin/env python3
"""Generate src/board_pins.h from hardware/electronics/gpio_alloc.json.

gpio_alloc.json is the design of record: a port named there is where the copper goes
(hardware/electronics/README.md, step 5). So the firmware does not get to hand-type pin numbers.
Re-run this after any change to the allocation, and commit the generated header.

    python software/utilities/gen_pins.py            # write src/board_pins.h
    python software/utilities/gen_pins.py --check    # exit 1 if the header is stale

--check is what to run before a flash: a stale header means the firmware is driving
the previous board's pads.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
ALLOC = PROJECT.parent.parent.parent / "hardware" / "electronics" / "gpio_alloc.json"  # moved 2026-12-06
HEADER = PROJECT / "src" / "board_pins.h"

# Nordic: "Standard drive, low frequency I/O only" - up to 10 kHz. Faster or high-drive
# signals here can disturb the radio. 21 ports, same set in the aQFN73 and WLCSP tables
# (hardware/electronics/gpio-allocation.md, "Rules").
LOW_FREQ_ONLY = {
    "P0.02", "P0.03", "P0.09", "P0.10", "P0.28", "P0.29", "P0.30", "P0.31",
    "P1.01", "P1.02", "P1.03", "P1.04", "P1.05", "P1.06", "P1.07",
    "P1.10", "P1.11", "P1.12", "P1.13", "P1.14", "P1.15",
}

# AIN0..AIN7. Only these can do analog.
AIN = {
    "P0.02": 0, "P0.03": 1, "P0.04": 2, "P0.05": 3,
    "P0.28": 4, "P0.29": 5, "P0.30": 6, "P0.31": 7,
}

# Continuously clocked lines: a low-frequency pin here is an error. Checked, not assumed -
# the 2026-11-02 pin review exists because three 4 MHz nets had landed on LF-only pads.
MUST_BE_FAST = {
    "ADS_SCLK": "4 MHz clock",
    "ADS_MOSI": "4 MHz data",
    "ADS_MISO": "4 MHz data",
    "I2C_SDA": "400 kHz",
    "I2C_SCL": "400 kHz",
    "EPD_SCK": "SPI clock",
    "EPD_MOSI": "SPI data",
}

# Lines the allocation wanted off low-frequency pins, but which the 2026-11-04 HJ-840
# re-pick put on them anyway. The copper is ordered, so these are firmware constraints
# now, not errors: each is only a problem if the driver toggles it fast, and the e-ink
# driver holds both still for a whole block.
LF_WITH_MITIGATION = {
    "EPD_CS": "hold CS low for a whole block - never toggle it per byte",
    "EPD_DC": "one DC change per command phase, not per byte",
}

# Groups that are real GPIOs. debug and module_fixed are module pads, not ports we drive.
GPIO_GROUPS = [
    "ads1299_spi",
    "ads1299_control",
    "i2c",
    "epd_spi",
    "inputs_status",
    "power_sequencing",
    "analog",
    "breakout_j18",
]

GROUP_TITLES = {
    "ads1299_spi": "ADS1299 SPI (U10) - mode 1, 4 MHz or below",
    "ads1299_control": "ADS1299 control (U10) - each has a 100k pull-down to GND_EEG",
    "i2c": "I2C: U16 LSM6DS3TR-C at 0x6A, U22 PCA9685 at 0x40. 10k pull-ups R37/R38",
    "epd_spi": "E-ink module on J5 (2.9 in 128x296 four-colour, JD7966x family)",
    "inputs_status": "Inputs / status",
    "power_sequencing": "Power sequencing - load-bearing, see netlist section 3",
    "analog": "Analog",
    "breakout_j18": "J18 breakout pins 9 and 10 - spare, no committed function",
}


def port_to_pin(port: str) -> int:
    """P0.21 -> 21, P1.01 -> 33. The nRF52840 numbers P1 from 32."""
    bank, bit = port.split(".")
    base = {"P0": 0, "P1": 32}[bank]
    return base + int(bit)


def collect(alloc: dict) -> list[dict]:
    signals = []
    for group in GPIO_GROUPS:
        if group not in alloc:
            raise SystemExit(f"gpio_alloc.json has no group {group!r}")
        for name, entry in alloc[group].items():
            if name.startswith("_"):
                continue
            port = entry["pin"]
            signals.append(
                {
                    "name": name,
                    "port": port,
                    "pin": port_to_pin(port),
                    "group": group,
                    "lf": port in LOW_FREQ_ONLY,
                    "ain": AIN.get(port),
                }
            )
    return signals


def check_rules(signals: list[dict]) -> tuple[list[str], list[str]]:
    """The constraints hardware/electronics/gpio-allocation.md says the allocation has to respect.

    Re-checked here because the firmware is the thing that would break if one slipped.
    Returns (errors, warnings).
    """
    errors = []
    warnings = []
    seen: dict[str, str] = {}
    for sig in signals:
        if sig["port"] in seen:
            errors.append(f"{sig['port']} is both {seen[sig['port']]} and {sig['name']}")
        seen[sig["port"]] = sig["name"]

        why = MUST_BE_FAST.get(sig["name"])
        if why and sig["lf"]:
            errors.append(
                f"{sig['name']} ({why}) is on {sig['port']}, which Nordic marks "
                "low-frequency only"
            )
        mitigation = LF_WITH_MITIGATION.get(sig["name"])
        if mitigation and sig["lf"]:
            warnings.append(
                f"{sig['name']} is on {sig['port']}, a low-frequency-only pin, although "
                f"gpio_alloc.json's epd_spi note asks for it to stay off one. "
                f"Firmware constraint: {mitigation}"
            )
        if sig["group"] == "analog" and sig["ain"] is None:
            errors.append(f"{sig['name']} needs an AIN pin, but {sig['port']} has no AIN")
        if sig["port"] in ("P0.00", "P0.01"):
            errors.append(
                f"{sig['name']} is on {sig['port']}: the module's own 32 kHz crystal pads, "
                "not bonded out"
            )
        if sig["port"] == "P0.18":
            errors.append(f"{sig['name']} is on P0.18, which is kept for nRESET")
    return errors, warnings


def render(signals: list[dict], alloc_text: str, warnings: list[str]) -> str:
    digest = hashlib.sha256(alloc_text.encode()).hexdigest()
    width = max(len(s["name"]) for s in signals) + len("PIN_")

    out = [
        "// GENERATED by software/utilities/gen_pins.py from hardware/electronics/gpio_alloc.json. Do not edit.",
        "//",
        "// Pin numbers are the nRF52840's own: P0.n = n, P1.n = 32 + n. The BC-EYE variant",
        "// maps Arduino pin numbers 1:1 onto them, so a port named in",
        "// hardware/electronics/gpio-allocation.md is the same number here. U11 is the HJSIP HJ-840",
        "// (LGA-64, JLC C50052094) since 2026-11-04.",
        "//",
        f"// gpio_alloc.json sha256: {digest}",
        "",
    ]
    if warnings:
        out.append("// Constraints this allocation puts on the firmware:")
        for warn in warnings:
            out.append(f"//   {warn}")
        out.append("")
    out += [
        "#pragma once",
        "",
        "#include <stdint.h>",
        "",
        f'#define BOARD_PINS_ALLOC_SHA256 "{digest}"',
        "",
    ]

    for group in GPIO_GROUPS:
        members = [s for s in signals if s["group"] == group]
        if not members:
            continue
        out.append(f"// {GROUP_TITLES[group]}")
        for sig in members:
            macro = f"PIN_{sig['name']}"
            notes = [sig["port"]]
            if sig["ain"] is not None:
                notes.append(f"AIN{sig['ain']}")
            if sig["lf"]:
                notes.append("low-frequency only")
            out.append(
                f"constexpr uint32_t {macro:<{width}} = {sig['pin']:>2};"
                f"  // {', '.join(notes)}"
            )
        out.append("")

    ain = [s for s in signals if s["ain"] is not None]
    out.append("// SAADC input numbers, for the raw nrfx path. Arduino's analogRead() takes the")
    out.append("// pin number above instead.")
    for sig in ain:
        out.append(f"constexpr uint8_t AIN_{sig['name']:<{width - 4}} = {sig['ain']};")
    out.append("")

    out += [
        "// Module pads, not ports we drive: SWDIO, SWCLK, D+, D-, VBUS (pad 12, VBUS_MCU),",
        "// VCC, OUT_ANT, OUT_MOD, and the ten VSS pads. P0.18 is nRESET only (UICR PSELRESET,",
        "// built with -DCONFIG_GPIO_AS_PINRESET). P0.00 and P0.01 are the module's crystal pads",
        "// and are not bonded out: the LF clock runs from the internal RC oscillator.",
        "",
        "// ADS_CS sits on P0.09, which is NFC1 out of reset. It is a GPIO only with UICR",
        "// NFCPINS = 0, which the -DCONFIG_NFCT_PINS_AS_GPIOS build flag writes. Without it",
        "// chip select never moves and every ADS1299 transfer fails.",
        f"static_assert(PIN_ADS_CS == {port_to_pin('P0.09')}, \"ADS_CS moved: recheck the NFC pin flag\");",
        "",
    ]
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the header is current")
    args = parser.parse_args()

    alloc_text = ALLOC.read_text()
    signals = collect(json.loads(alloc_text))

    errors, warnings = check_rules(signals)
    if errors:
        print(f"{ALLOC}: allocation breaks its own rules", file=sys.stderr)
        for err in errors:
            print(f"  error: {err}", file=sys.stderr)
        return 1
    for warn in warnings:
        print(f"  warning: {warn}", file=sys.stderr)

    rendered = render(signals, alloc_text, warnings)

    if args.check:
        current = HEADER.read_text() if HEADER.exists() else ""
        if current != rendered:
            print(
                f"{HEADER} is stale: re-run software/utilities/gen_pins.py "
                "(the allocation changed under it)",
                file=sys.stderr,
            )
            return 1
        print(f"{HEADER.name} matches gpio_alloc.json ({len(signals)} signals)")
        return 0

    HEADER.parent.mkdir(parents=True, exist_ok=True)
    HEADER.write_text(rendered)
    print(f"wrote {HEADER} ({len(signals)} signals, 0 rule errors)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
