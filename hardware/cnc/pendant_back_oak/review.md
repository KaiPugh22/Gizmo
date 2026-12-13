# Review: the oak back plate and its two Z1 programs (2026-12-13)

An independent review of `back_plate_oak()` (hardware/cad/pendant/pendant.py), `step/pendant_back_oak.*`, and the
posted programs in `nc/`. Nothing in this folder was edited except this file, nothing went to the machine, and no GUI
was opened.

**Verdict: no blockers.** The part fits the cut front as drawn. Both programs keep every Carvera text rule and cut
exactly the designed solid. There is one major finding: side 2 runs heavy for a long time, against what Kai said on
12-12 and 12-13. There are also eight minor ones. Kai still has to look at the CAD before any of this is delivered
(his 2026-12-10 rule).

## How it was checked (my own tools, not pb_sim / pb_check)

- **Simulator.** A height-map simulator I wrote myself, on a 0.05 grid over the 86 × 124.5 blank:
  - flat tools swept exactly along each move, ramps included;
  - G2/G3 split into 0.02 rad chords;
  - T3 as a 90° cone with a 0.1 tip;
  - side 1, then the blank turned like a page (X → 86 − X), then side 2.
  The scripts are in the session scratchpad (`rsim.py`, `drive.py`, `compare.py`, `audit.py`, `high.py`, `plunge.py`).
- **Text rules.** Checked by a separate parser over both programs and all seven restarts.
- **Bed.** `fixture_check.py`, run with several L-bracket heights.

### What holds (re-derived, agrees with the report)

| Claim | Result |
| --- | --- |
| Outline vs the front | Same `plate(CASE_W, CASE_L, CORNER_R)`: 45.7 × 108.4 R6. STL extents 45.70 × 108.40 × 5.70. |
| Screws on the front's posts | Holes on `MHOLES` (±16.15, 6.7 / 93.3), the same list the front's pilots use. Side 1 has them at X14.7/47.0, Y14.75/101.35 (neck end at the back). Side 2 has the standoffs at X39.0/71.3 = 86 − X. |
| Board clamped at the printed height | Standoff tops at z 4.7 = `Z_PCB_BACK`, as in the printed MACHINABLE back. |
| Cord mouths closed | The parting face is flat over the whole outline at z 1.5, so the slots and scallops that open down onto it are covered. |
| M2 × 6 cap head | Bore Ø4.2 (head 3.8; ISO 4762 knurled max 3.98 also fits), 3.2 deep, so the head sits 1.2 under the face. The seat is at z 2.2, the tip at 8.2, so there is 1.9 of thread in a post whose pilot reaches 9.2. Right length: a longer screw meets the pilot bottom or the panel floor (10.3). |
| 3.175 tools make every feature | Every inside corner is either a floor corner or convex (standoff ∩ keep). Ø2.4 with T9, Ø4.2 with T20, the chamfer with T3 at 1.2 of its 1.54. |
| Simulated part vs design | Over 4830 mm² away from walls: outer face, chamfer, counterbores, parting face and standoff tops all within ±0.0003. Holes open. Plate X8.00–53.70, Y8.05–116.45, one piece, free of the frame. |
| Text rules | One plain comment at the line end, no `;`, F ≤ 1200, S ≤ 13000, Z rate ≤ 600 (arcs and ramps included). After each M6 the first move is G0 X Y Z. No rapid goes down. No straight plunge into wood. Same result in all 9 files. |
| Rapids, zero 0.5 off (X±, Y±, Z low), both sides | Nearest approach of a rapid other than a straight lift: 1.5 (side 1), 1.0 (side 2). None into wood. |
| Collet nut / shanks | Nut 1.2 over the skim at the outline's last lap. T3 shank 0.14 over the faced face. |
| Restarts | Section for section the same moves as the ALL_IN_ONE. Side 1 is +0.5 in Z with Z0 on the faced top. Side 2 keeps its zero. |

## Findings

### 1. MAJOR: side 2 carries a sustained heavy load, against Kai's latest oak feedback

**Evidence.** Measured on my own grid as wood removed per spindle turn:

| Section | Median bite (mm³ a turn) | Notes |
| --- | --- | --- |
| Skim (lines 24–86) | 0.54 | 2.5 deep in one level, 2.31 step-over, F1200, S12000 |
| Well (lines 87–2489) | 0.59 | 4.27-deep levels, 1.2 step-over; 12.1 of its 13.4 min are over 0.4 |
| Whole of side 2 | — | 16.2 of 23.2 cutting minutes (70 %) over 0.4; 13.9 min (60 %) over 0.5 |

The worst bites sit at the 0.8 cap. My grid reads 0.87–0.97 on a few moves of 0.04–0.2 mm, which is grid noise.

Kai's latest word on oak points the other way:
- **2026-12-12**, on the pad caps on this same block 1: "I want to run it a little bit quieter ... Can you give a less
  aggressive depth of cut". That job now uses levels ≤ 1.0, slots at F600, and ≤ 0.29 mm³ a turn.
- **2026-12-13**: two spindle alarms in the oak blocks, at 0.4–0.8 mm³ a turn, after 20–30 min of steady cutting. The
  skill now says to make 0.4 the default for new oak jobs with deep passes.

Side 2 is about 25 min of exactly that kind of cutting, at S12000, with a 4.3 mm-deep compression bit packing chips.

**Fix.**
- Rebuild side 2 with `CAP = 0.4` (block1 `feed_by_load.py --cap 0.4`).
- Cut the well in about 2.0 levels (`LEVEL_MAX` about 2.0–2.2).
- Cut the skim in two levels of 1.25.
- Optionally add a `G4 S60` spindle-on pause at Z15 between the well and the parting level, as in the 12-13 fix.

Expect about +8–10 min on side 2. Better a longer run than a spindle alarm 20 min in, with the bit 15 deep in the well.

### 2. MINOR: the Ø4.2 counterbores are T20 on a 0.51 orbit, which is nearly a plunge

**Evidence.**
- Side 1, lines 107–229: `G3 ... I±0.5125`, which bores Ø4.2.
- Kai's 2026-12-06 rule: T20 takes "big holes, about 4.5 and up ... Not closer to its 3.175 than that: the orbit would
  be under 0.6 mm, nearly a plunge, with nowhere for the chips to go."
- At F300, S12000, 2 flutes, the chip is 0.0125 mm a tooth. That is a rub, the "burning the wood" case from 12-06.
- These mouths are on the visible outer face. A compression bit's down-cut flutes also push chips into a blind bore.

**Fix.** Bore the counterbores with T9 in its existing session: orbit 1.1, the same 0.25-a-turn helix at F400 S8000,
3.2 deep, well inside its 10.5 of flute. Then bore each Ø2.4 hole from that floor. Both stay concentric under one zero.
The tool loads are unchanged: T20 faces, T9 bores both, T3 chamfers.

### 3. MINOR: side-2 zero 0.5 high plus a blank 0.1 thick leaves the four screw holes shut

**Evidence.**
- The T9 holes stop 0.5 past the standoff tops (side 1 Z-6.7).
- Replayed with side 2's Z0 0.5 high and the blank 21.1:
  - the holes are capped by a 0.1 film;
  - with the blank 21.0 they are open by 0.0.
- The plate itself still comes free in that case: T3's chamfer V-groove from side 1 meets the outline slot.
- `pb_check` audits only "Z 0.5 low". The pad caps review on this blank (finding 4, fixed 2026-12-13) made
  "Z 0.5 high" and "Z 0.5 high, blank 0.1 thick" part of the audit. That review raised `BORE_PAST` to 0.7 for this
  same case.

**Fix.**
- Take the T9 holes to Z-7.2 (1.0 past the standoff tops; T9 reach is fine).
- Add both high-zero cases to `pb_check`'s audit.

### 4. MINOR: the screw holes are set by side 1 and the standoffs and outline by side 2, and the turn-over has no fuzz warning

**Evidence.**
- Holes and counterbores come from side 1. Standoffs and outline come from side 2.
- So any turn-over error e moves the screw axes against the standoffs and the outline by e.
- The slack is about 0.35: 0.2 between the M2 shank and the Ø2.4 hole, plus 0.15 between the standoffs and the
  pocket walls. Past that, the screws won't all start, or the plate sits up to 0.15 proud of the shell at the seam.
- Side 1's facing runs past all four top edges and leaves fuzz. After the turn, that fuzz is at the foot of the two
  faces pushed into the L-bracket.
- The front's README says "Sand the fuzz off the faced edges first, or it holds the block off the bracket". Neither
  side-2 header (lines 1 and 4) nor this README says so.

**Fix.**
- Add to the side-1 `NEXT` line and the side-2 `HOLDING` line: "sand or knife the facing fuzz off the bottom edges of
  the left and front faces, push the blank hard into the bracket corner".
- Keep the 0.1 width measurement. If Kai would rather not rely on it, the T9 holes can be bored from side 2 instead,
  which costs one T9 load on side 2.

### 5. MINOR: "measure the thickness" should name the side-2 touch-off spot

**Evidence.**
- Side 1 header, line 6, says to measure "at the four corners and the middle".
- Side 2 is cut from Z0 on the raw face at side-2 X10 Y62.2, which is side-1 X76 Y62.2. So:
  - the slab comes out (thickness there − 18.5);
  - the outline frees the plate only if that thickness is ≤ 21.3.
- On a "21.5 ish" block the raw underside need not be parallel to the faced top. The four-corner reading can differ
  from the reading at the touch-off spot.

**Fix.** Say: "measure the thickness at side-1 X76 Y62.2, the side-2 touch-off spot, and rebuild side 2 with
`--faced` that number".

### 6. MINOR: L-bracket height is assumed (12); the sister job on this blank now uses spacer bars

**Evidence.** `fixture_check.py`, blank at bed 15,15, tape 0.3:

| Bracket height | Side 1 | Side 2 |
| --- | --- | --- |
| 12, 17 | clean | clean |
| 19 | clean | bracket hit at line 30 (skim, Z-2.5); collet nut over the bracket at line 8619 |
| 22 | facing hits the bracket at line 27 | issues |

- Side 2's header limit (lower than 17.0 within 6 mm) is right, but it isn't tied to the bracket.
- The bracket's height is still unmeasured (bed-and-fixtures.md).
- Pad caps review finding 2, on this blank: add 7 mm spacer bars along each arm, and check every job with the bracket
  at 22.

**Fix.** Measure the bracket and rerun `fixture_check.py --bracket-height H`. Or adopt the pad caps' 7 mm spacer bars
and say so in both headers.

### 7. MINOR: outline and counterbore mouths are cut only by the compression bit's up-cut tip

**Evidence.**
- The outline cuts from side-2 Z-18.5 to -21.3. That is 2.8 mm, all inside T20's bottom ~3 mm of up-cut flute; the
  library entry for T20 says "no pass shallower than 5 mm".
- So the parting face's outer edge will lift and fuzz. That edge is the visible seam with the front.
- The counterbore mouths on the outer face are the same (3.2 deep).

**Fix.**
- The side-2 `AFTER` line should say: "break the parting-face edge lightly by hand; do not sand the parting face
  flat" (the front's README rule).
- In side 1's T3 session, add a 0.3 chamfer lap round each counterbore mouth. That costs no extra tool load.

### 8. MINOR (doc): the spare strip is narrower than stated

**Evidence.**
- README line 60 says the spare is "X 53.7 to 86 on side 1 ... 21.0 thick and about 32 wide".
- Simulated thickness across Y62.2:

| Side-1 X | Thickness | Why |
| --- | --- | --- |
| 57.7–64.3 | 18.5 | inside the well's 4.0 margin, then under side 2's skim, which reaches side-2 X21.7 |
| 64.3–86 | 21.0 | full thickness |
| 0–4.0 | 18.5 | a 4.0 wall on the far side |

- Full-thickness spare is 21.7 wide, not 32.

**Fix.** Correct the README so nothing is planned on a 32 × 21 strip.

### 9. MINOR: an oak counterbore floor is a poor head seat

**Evidence.**
- The head bears on about 6.8 mm² (Ø3.8 to Ø2.4) at z 2.2.
- The load runs across the grain. White oak gives at about 7 MPa that way, so a firm turn of the 1.5 key (more than
  about 50 N) sinks the head into the floor.
- The trimmed standoff leaves a 0.95 wall at the counterbore over z 1.5–2.2. On the ±Y sides that wall is short grain.
  It is internal and carries no load, but it can chip during side 2's standoff pass.

**Fix.**
- Header and README: tighten "snug only".
- Wick thin CA into the four counterbore floors, as the README already says for the front's pilots.
- Or use a DIN 433 M2 washer: Ø4.0 fits the Ø4.2 bore, and the head then sits 0.9 under the face.

## Not findings, but for Kai

- The CAM was built before Kai looked at the CAD, against his 2026-12-10 rule. Nothing has been delivered. Keep it
  that way until he has seen `step/pendant_back_oak.step`.
- Three design changes he should decide on:
  - 2.5 slab, so the case grows from 12.3 to 13.3;
  - no locating rib (the standoffs do locate it, 0.15 a side);
  - the grain direction of block 1, which is unknown.
- The engravings and aluminium recesses in his request are in `hardware/cad/pendant/inlays/`, not here.

## Verdict on each finding (2026-12-13, after the rebuild)

Each finding was reproduced on the first build (kept in `superseded/before_review_2026-12-13/`) before anything
changed. All nine are real, and all nine are fixed. The programs were rebuilt by `pb_nc.py` and every check was
re-run: `pb_check.py` problems none, `cad_check.py` all clear, the sheet redrawn. README.md, "After the review", has the
table of what changed. Nothing was delivered to the machine.

1. **Real, fixed.** Reproduced with `pb_sim`: 15.8 of side 2's 23.2 cutting min over 0.4 mm³ a turn, 14.2 over 0.5,
   time-weighted median 0.51. Now: `CAP` 0.4; the skim in 2 levels of 1.25; the well in 6 levels of 2.13; the parting
   level in 2 levels of 1.6; loops at a step-over that takes 0.30 on a straight stretch (1.41 and 1.88); a `G4 S60` at Z15
   between the well and the parting level. Re-measured: nothing over 0.4, median 0.30. Cost: side 2 went from 24.7 to
   41.9 min (+17.2), more than the +8-10 estimated, because the extra levels run at full feed.
2. **Real, fixed.** Side 1 lines 107-229 bored with `I±0.5125` at F300 on T20. T9 now bores each counterbore on a 1.1
   orbit, 0.25 a turn, F400, S8000, then its Ø2.4 hole from the floor, hole by hole. Still three tool loads.
3. **Real, fixed.** Replayed: a 0.10 film over all four holes with side 2's zero 0.5 high and the blank 21.1. The holes
   now go to Z-7.4, 1.2 past the standoff tops, not the 1.0 suggested: with 1.0, both zeros 0.5 high and the blank
   0.1 thick still left a 0.1 film. `pb_check` audits Z 0.5 high on both sides for rapids, plus three cases for open
   holes and a free plate: side 2 high; side 2 high and blank thick; both high and blank thick. All open, all free.
4. **Real, fixed.** Neither header warned about the fuzz. Side 1's NEXT line and side 2's HOLDING line now say to knife
   it off the four faced edges and push the blank hard against the bars. The holes stay on side 1.
5. **Real, fixed.** Both headers and the README now name side-1 X76.0 Y62.2, side 2's touch-off spot, and say to
   rebuild with `--faced` that reading.
6. **Real, fixed.** Reproduced with `fixture_check.py`: bracket 19, side 2 hits it at line 30 and the nut passes over it
   at 8619; at 22, side 1 hits it at line 27. Adopted the 7 mm spacer bars: corner at bed 22,22, bars lower than 17.0,
   in both headers (BED line) and on the sheet. `pb_check` runs `fixture_check` three ways a side: as placed, bracket at
   22, zero 0.5 low. All clear. The zero-low run counts a 1 mm sacrificial board under the tape, which both HOLDING
   lines now ask for, because the outline then goes 0.8 past the plate.
7. **Real, fixed.** Side 2's AFTER line says to break the parting-face edge lightly by hand and leave the face flat.
   A 0.3 chamfer now runs round each counterbore mouth in side 1's T3 session. It is drawn in `back_plate_oak()`
   (`OAK_MOUTH`), so the plate check compares it too, and `cad_check.py` counts it as T3's.
8. **Real, fixed.** Reproduced: full 21.0 only from side-1 X 64.3 to 86, 21.7 wide. README corrected.
9. **Real, fixed (in the docs; no machining change).** 6.8 mm² at about 7 MPa is about 50 N. "Snug only", CA wicked
   into the counterbore floors, or a DIN 433 M2 washer: in side 2's SCREWS line, this folder's README and the pendant
   README.

Found on the way and fixed:
- build123d's `offset()` fails on some faces with holes, and the old `offsets()` took the exception for "nothing left".
  At the new step the parting level lost its middle, and `pb_check` caught it as 3.2 of wood left. Now a robust
  `face_offset()` is used, plus a coverage test before any stop.
- The two-level parting pass's lifts crossed the standoff tops 0.6 low. Caught as rapids into wood. They now lift over
  the standoffs.
