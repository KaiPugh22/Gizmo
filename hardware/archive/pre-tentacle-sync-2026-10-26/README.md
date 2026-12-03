# Tarot Crown — hardware

| File | What it is |
|---|---|
| `netlist.txt` | the hand-written source netlist (pin **names**, package-agnostic) |
| `netlist_parse.py` | parser → machine-readable forms + a KiCad skeleton |
| `netlist-review.md` | multi-lens design review, pass 1 |
| `netlist-review-pass2.md` | pass 2, with datasheets available |
| `build/` | generated; safe to delete and regenerate |

## Regenerate

```bash
python netlist_parse.py netlist.txt -o build --emit-pinmap-template
```

Produces:

- **`netlist.json`** — every net, node, section, and the `inferred` flag
- **`nets.csv`** — one row per (net, ref, pin); imports into any spreadsheet
- **`components.csv`** — 227 designators with blank `part` / `footprint` columns to fill
- **`pinmap.template.json`** — every component and pin *name*, numbers blank
- **`crown.net`** — KiCad s-expression netlist

Current state: **111 nets, 531 nodes, 227 components.**

## Why `crown.net` is not yet importable

KiCad maps a netlist onto footprint **pads**, so it needs pin *numbers*. This netlist
deliberately uses pin *names* so it stays valid across packages — a good decision for design,
but it means the name→number mapping has to be made before import, and that requires choosing
the actual parts.

So `crown.net` is emitted with every pin as `?NAME` and the real name in `pinfunction`. Fill in
`pinmap.template.json` (rename it `pinmap.json`) and re-run with `--pinmap pinmap.json`; the
tool reports how many pins remain unresolved each time, so progress is visible.

```json
{
  "U10": { "_part": "ADS1299IPAG", "_footprint": "Package_QFP:TQFP-64_10x10mm_P0.5mm",
           "AVDD": "1", "AVSS": "2", "IN1P": "..." }
}
```

## Parser honesty

It **reports every line it could not interpret** rather than dropping it. The remaining 22 are
group labels (`U8 programming`, `Haptics`) and prose — no connections lost. Two classes are
marked in the output rather than hidden:

- `inferred: true` — a pin identity the parser guessed, e.g. which end of `R11` faces ground in
  `U8.ISET -> R11 -> GND_MAIN`. **Check these before trusting them.**
- `<GPIO …>` / `<unassigned>` — 60 nodes, almost all nRF52840 pins still to be allocated.

## Coverage gaps in the source netlist

Designators that exist in the BOM range but are never given a connection:

| | Missing | Likely reason |
|---|---|---|
| **C15, C53–C62, C83, C84** | 13 caps | swept up by "All EEG/MAIN-domain decoupling returns" — never enumerated |
| **C34–C41** | 8 caps | the DNP input RC on IN1P–IN8P |
| **D3–D10** | 8 diodes | the DNP electrode ESD clamps |
| **D11, D12, D13** | 3 | unexplained — check the BOM |
| **J4** | 1 | unexplained — check the BOM |
| **TP2, TP3, TP4** | 3 | written as `TP1..TP4`, a range form the parser does not expand |

Single-node nets are worth an eye in the parser output. The `Q1_DRAIN_EEG` case noted
here previously is gone — the FS8205A was deleted with the move to an external powerbank.
correct) and `SW2` (the pull-up is internal to the MCU).

## Before layout

See the review files. The items I would not lay out without resolving:

1. `J16.2` / `J17.2` put `GND_EEG` on both earlobes with no series impedance, and `SW1` breaks
   only the positive rails — so USB ground reaches the wearer even switched off.
2. `R16–R23` have **no values**, and they are the only current limit between the ADS1299 input
   clamps and eight scalp sites.
3. `U9.VDD`/`U9.CELL` are swapped for a MAX17048 — CELL is not internally connected on that part.
4. `CHG_STAT_EEG` can present ~5 V to a 3.6 V-max GPIO.
5. `R27`/`R28` pull the ADS1299 out of reset before `AVSS_N2V5` is valid — make them pull-downs.


## Check the compiled netlist before trusting it

`netlist_parse.py` will happily compile a netlist with a short in it. Run the checker after every parse:

```bash
python3 netlist_parse.py netlist.txt --pinmap pinmap.json && python3 netlist_check.py
```

It exits non-zero on: a pin on two nets, both legs of a resistor/capacitor on one net, a passive with an
unconnected pin, a prose word read as a part (`V5`, `P1`), a GPIO driving two signals, and an MCU pin wired in the
netlist with no allocation. Each of those has actually happened in this project and passed the parser silently.

The parser now treats **parenthetical text as a comment**, except an explicit `REF.PIN -> NET` assignment. Do not put
`Ref.Pin` tokens in prose — a sentence mentioning `J1.GND` once tied USB ground into the CC2 pull-down.
