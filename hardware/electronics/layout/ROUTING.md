# BC-EYE routing sheet (final board, 2026-11-02 20:23)

> **2026-11-04: `U11` is now the HJSIP HJ-840** (the ISP1807 had no stock). The module corner (x 34.5-45,
> y 0-15.6 local) was ripped up and re-routed by script with the new pad allocation in `../gpio_alloc.json`;
> `R86` (1k reset pull-up) was added beside `C52`. DRC in place: 0 unconnected, 0 errors. Lines below that
> name U11 pad numbers, its via plan or "pads 20 and 22" describe the ISP1807 board and are history; the
> via counts changed too (see `hardware/electronics/sunstone/Panel 1/Main Board/docs/HJ840_SWAP.md`). Backup of the board as it
> was: `EEG 1.before-hj840-20261104.kicad_pcb`.

Board: 45 x 35 mm, 4 layers, 144 parts, 109 nets. Positions below are local; KiCad position = local + (170, 20).
Opening: if asked to recover changes, click Discard. Then Ctrl+S once before anything else.
Never "Update PCB from Schematic". You shouldn't need a netlist import: the board already matches `crown.net`.

## Layers
- In1: ground plane, split into GND_MAIN and GND_EEG. NT1 (back, under F1) is the only join.
- In2: signals, plus two GND_EEG patches: electrodes (west) and ADS (x 24 to 36.5, y 10.7 to 19).
  Keep tracks out of those patches where you can. Do not remove the 4 ADS stitch vias.
- F.Cu, B.Cu: routing. No pours until routing is done. Press B to refill zones.

## Widths
"Use net class width" takes these from the rules. The size lists have them too.
- VBUS_RAW 0.8, VBUS 1.0, VACT 0.5 (0.36 at the neck beside U21 is fine), V5 0.3, 3V3_MCU 0.25
- AVDD_P2V5, AVSS_N2V5 0.25; DVDD_ADS, VREFP 0.2
- Signals draw 0.2 by default. Pick 0.1 by hand near U11: its lanes are 0.35 mm.
- Tight spots may neck down to the rule minimums: VBUS_RAW, VBUS, VACT 0.2; V5 and the analog rails 0.15; 3V3_MCU 0.1.
- Vias: 0.40/0.20 near U11, 0.45/0.30 elsewhere. Power nets (rules added 2026-11-03): VBUS_RAW, VBUS, VACT
  0.8/0.4 where it fits, DRC minimum 0.45/0.30 (the hole carries the current); V5 0.6/0.3 where it fits,
  minimum 0.40/0.20 (about 0.1 A). Presets 0.5/0.3, 0.6/0.3 and 0.8/0.4 are in the via size list.
  2026-11-03: the 11 existing power vias were enlarged as far as their neighbours allow. The servo
  path's via beside C64 (VACT, 35.04, 12.37) stays 0.5/0.3, boxed in by 3V3_MCU on In2.

## Order
1. VBUS_RAW, VBUS, VACT on F.Cu first.
2. U11 ground via about (39.67, 5.47), KiCad (209.67, 25.47). VBUS_MCU first through its lane, then USB. Lock them.
3. USB crosses the split at about x = 32.9 (KiCad 202.9) on F.Cu, under F1, past NT1. Nowhere else.
   *As routed (2026-11-03):* D+/D- run mostly on B.Cu, out to U24 at (10.8, 7.4) and back, and cross the
   split near (21-23, 8.6-9) as well. Accepted: full speed only, and idle on a power bank.
   J1 has D+ and D- twice, so the cable works either way up. It is one pair: tie A6 to B6 and A7 to B7 right at J1.
   The pads alternate, so one tie hops to another layer: keep that stub under 1 mm. Then one pair runs through U24 pads 1 and 2 to U11 pads 8 and 10.
4. Bridge U11 pads 20 and 22 (MCU_RF) with copper. It is not drawn yet.
5. U11.12 to C115.1, then R7.1 to U4.1: a straight F.Cu stub at x = 23.81 (KiCad 193.81) clears the via at (24.3, 16.4).
6. SWCLK and SWDIO on F.Cu before joining the 3V3 caps: no 0.40 via fits that corridor.
7. ADS nets on B.Cu first and lock. Steer DRDY and START by hand. IN7 to IN1, VCAP3 first in the top row.
8. Electrodes start on B.Cu at J6. J18 I2C branch by hand.
9. Ground pads off their own pour: C117.2 and R59.2 by track to MAIN (R59.2 to C97.2 is 2.15 mm on F.Cu).
   J1's GND pins reach MAIN by track: they sit over EEG on In1. D1.K takes GND_EEG by a trace or a via to the ADS patch.
10. Test pads: move them as you go. Their nets are ADS GPIO1 to 4, CLK and PGOOD. Keep the first five
    out of the analog area where you can, or on B.Cu.

## Vias already on the board
- Before routing: 30 in all, 24 under U11, 2 at NT1, 4 stitches for the ADS patch. J1's shell also has 2 short strap tracks.
- Routed (2026-11-03): 196 vias, 129 centred in SMD pads and 9 more cutting a pad edge. All need filling and capping.
- Re-routed around U11 (2026-11-04, HJ-840): 202 vias, 109 in SMD pads, 33 under U11; 166 are 0.40/0.20.
- 16 vias show "dangling" until routed. That is expected.
- No vias close to NT1's back copper, about (34.9, 7.3): all the routed trials hit a DRC error there.

## Tight spots
Autorouter trial on this board: best 5 nets open at rule-minimum widths, 9 at full widths, 8 with tracks kept out of the In2 patches.
V5 and VBUS_MCU were open most often. Also watch SWCLK, ADS_MISO, ADS_RESET, NRESET, VBUS_SENSE and REF_BUS.
Expect to finish the last handful by hand.

## Known DRC flags
8 courtyard errors around U24, R75 and C115/U11 were reviewed and are fine.
Silk warnings on J1's edge (2) and R76/D1 (1) are fine. U11 pads 11, 15, 17, 27, 45, 47 are spare: leave them unconnected.
A stray 0.6 mm silk dash at (38.2 to 38.8, 23.87) beside J22 can be deleted if you like.

## Before ordering
- Read DRC warnings as well as errors: hole-to-hole is a warning here, so it won't show among the errors.
- Order form: "Epoxy Filled & Capped", not "Tented": required, with 138 vias in or on SMD pads. The Gerbers do not carry this.
- Art template: `hardware/electronics/art/make_template.py BOARD --print-over-vias` (filled and capped vias), and `import_art.py --print-over-vias`. Rebuilt from the 2026-11-03 15:05 save.
