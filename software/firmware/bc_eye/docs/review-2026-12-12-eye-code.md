# Review, 2026-12-12: the eye-sideways firmware change (code and safety)

What was reviewed: the change that gives the third eye worn roles, limits, one shared clamp, poses, a look API and
console commands (`src/config.h`, `src/actuators.h`, `src/actuators.cpp`, `src/main.cpp`, `src/reading.cpp`,
`src/console.cpp`, `test/host/eye_check.cpp`, `test/host/Makefile`, `docs/eye-orientation.md`, `README.md`), read
against the backups `*_2026-12-12_before_eye_sideways` in `src/superseded/`, `test/host/superseded/` and
`superseded/` (those backups were removed from the tree on 2026-12-14; git history keeps them). Nothing was flashed, no serial port was opened, nothing was sent to hardware. Every test below was
built and run in a scratch copy of the tree; no repo file was changed except this page.

**Verdict: fix.** The code is sound: every path that can move an eye servo goes through the clamp, no pose or
default leaves its limits, the signs live in one function, the two power rules hold, the wings behave exactly as
before, and the worn build compiles the console away. One finding is major, and it is in the doc, not the code: the
first-power bench check, which the whole design relies on, trims centres before it knows the plug order or the
directions, so following it literally can push a lid link into the oak front, and boot now drives that trim on every
power-up. It is a doc edit (below).

## Findings

### Major

**M1. The bench check trims before it knows what it is trimming** (`docs/eye-orientation.md`, "Bench check", steps 1
and 3; the same text is in the implementer's hand-over).
- Step 1 says: if a lid looks closed or *pressed open against the front*, or the eye looks off to one side, "trim that
  servo's `EYE_CENTRE_DEG` before going on". It gives no direction, and it comes before steps 2 and 3, which are the
  steps that find the plug order and the signs.
- `EYE_CENTRE_DEG` is indexed by *role*, and a role reaches a plug through `EYE_ROLE_PLUG`. If the plug order is
  wrong, trimming the index of the lid Kai is looking at moves a different servo. If the direction assumption is
  wrong (the doc itself says that if one is wrong, all four probably are), trimming a "pressed open" lid by the
  documented sign pushes it further open.
- Boot now homes the eye to its centres on every power-up (`main.cpp`, step 10), so a wrong trim is driven, unasked,
  at every boot and at every reveal. The clamp moves with the centre, so it cannot catch it.
- The margins are small: the right lid's link touches the oak front about 8.9 deg past open; the doc's own estimate
  of the fit-pulse error (1450 vs 1500 us) is about 5 deg. 5 deg of fit error plus a 5 deg trim the wrong way is 10.
- Step 3 has the same blind spot on a smaller scale: `eye 95` and `eye 90 95` move `EYE_1` / `EYE_2` 5 deg before
  anyone knows they are look and tilt. If either is really a lid and 95 is its open way, 5 deg plus a 5 deg fit error
  passes the 8.9-deg contact. The claim "inside every servo's clearance whichever way it turns and whichever plug it
  is on" does not hold together with the fit error the same page raises. Step 3 also sends absolute 90s to the other
  plugs, which are no longer their centres once step 1 has trimmed.

Fix (doc only):
1. Step 1 only *looks*: `eye centre`, and if anything is pressed against something, `oe off` and note which part.
2. Find the plug order and the signs first, with **2-deg** first nudges on every plug (`eye 92`, `eye 90 92`,
   `eye 90 90 88`, `eye 90 90 90 92`), and stop at the first one that heads somewhere it should not.
3. Only then trim centres, with the plug and the sign known, in steps of at most 2 deg; or find the fitted rest
   directly with raw single-plug commands (no rebuild needed) and write that number into `EYE_CENTRE_DEG`.
4. In the nudge table, write the other plugs' angles as their centres, not 90.

### Minor

**m1. Nothing in the firmware stops `eye shut`, `eye look` or the sweep before the bench check.** The doc and README
say to wait, but the console help for `eye open|shut` and `eye look` does not, and with a wrong lid sign `eye shut`
drives that lid 42 deg the open way. The wings set the precedent of a doc-only rule, so this is not a regression,
and before this change nothing was clamped at all. Cheap fixes, either or both: add "(after the bench check,
docs/eye-orientation.md)" to those help lines; or a `constexpr bool EYE_BENCH_CHECKED = false` in `config.h` that
makes `eye shut`, `eye look` and the eye sweep refuse until Kai sets it.

**m2. The sweep build still swings `EYE_1` across the whole look range, unattended.** `bc_eye_servo_sweep`
(`platformio.ini`, LO 30 / HI 150) is now clamped to 68 / 112, every 900 ms at full speed. With the plug order
unverified, if `EYE_1` is really a lid that is 22 deg past open, about 13 deg into the link's contact. It was worse
before (30 / 150, no clamp), and the doc lists the sweep as after the bench check. Narrowing the eye sweep to
85 / 95 until the bench check is done would make it safe whatever is on `EYE_1`.

**m3. Kai's requirement, lids open while gazing, is not encoded.** `static_assert` lets `EYE_LID_GAZE_OPEN_DEG` go
down to -42 (shut), and `eye_check` passes at -30 (run on a scratch copy). The doc's own numbers say straight on the
iris edge goes under the right lid at about 8 deg closed and the left at about 4, and from 30 deg off the side 0 is
the minimum. Suggest `static_assert(EYE_LID_GAZE_OPEN_DEG >= 0, ...)`.

**m4. "Nothing automatic depends on a sign" holds only as shipped.** `docs/eye-orientation.md` says boot and the
reveal put every servo at its centre. That is true while `EYE_LID_GAZE_OPEN_DEG` and `EYE_REVEAL_LOOK_DEG` are 0;
the doc offers 2 and a reveal glance as options, and then boot and the reveal depend on the lid and look signs (and
the plug order). Add the condition.

### Nits

- **A wings-group move can name an eye channel.** `actuators_move_channels(ACT_GROUP_WINGS, {EYE_1}, {150})` is
  accepted, clamped to the eye's limits (112), released with the *wings*, so the eye channel stays powered after the
  move ends, and the eye's two-starts and never-together bookkeeping are bypassed. No caller does this. The change
  made an eye move refuse a non-eye channel; the mirror check on wing moves would close it.
- **int16 wrap.** `actuators_eye_command(EYE_LOOK, 32767)` wraps and is clamped to the *opposite* end (68, not 112);
  the console's `eye 40000` becomes -25536 and is clamped to the low end. Safe (inside the limits), and only absurd
  input reaches it.
- **Console parsing.** `eye centre ` with a trailing space falls through to the usage line (harmless); `eye look abc`
  centres silently (atof gives 0); `eye -1` (a typo for `eye look -1`) is a raw angle, clamped to 68.
- **Stale, not changed, already listed by the implementer:** `tools/sweep.py`'s docstring (150 ms busy window, really
  500; its `eye 60 120` example is now clamped); `README.md` line 20's flash/RAM figures; `main.cpp`'s pointer to a
  `docs/handoff.md` section that does not exist in bc_eye.

## What holds

**Every path that moves an eye servo passes the clamp.** Every pulse to a servo channel is
`pca9685_channel_pulse()` in `actuators_tick()`, fed only by `move_channels()`, which clamps every eye and wing
channel by channel before queuing. Its callers: `actuators_move()` (console raw `eye`, the bench sweep),
`actuators_move_channels()`, `actuators_eye_pose()` (boot, the reveal, `eye look`, `eye centre`),
`actuators_eye_look()`, `actuators_eye_lids()` (`eye open`, `eye shut`). The release paths (`actuators_release`,
`_release_all`, `_reinit`) only write full-off. `actuators_stone()` writes only the four fixed stone channels. In the
worn ELF, `move_channels()` is inlined into `actuators_eye_pose()` with the limits folded to 62/118, 68/112, 48/93
and 87/132 (disassembled), so the worn build carries the clamp.

**No pose or default leaves its limits.** Rest and reveal are 90/90/90/90; look -1/0/+1 is 68/90/112 with tilt 90 and
lids 90/90; shut is 48/132. The static_asserts keep the gaze range, the reveal look, the gaze-open lids and the
levelling inside the limits, and every limit inside 0..180 for either sign.

**The signs are in one place.** `actuators_eye_command()` is the only code that applies `EYE_CENTRE_DEG` and
`EYE_SIGN`; the limits, the poses, `eye roles` and the host test all go through it. The raw console `eye` is plug
order and command degrees by design. The look and lid signs agree with the design source, read only:
`third_eye_compact.py` places pitch, upper lid and lower lid with the same axes, horn facing -x (down when worn), and
gives the crank ranges `LIDS = {'upper lid': (-5.0, 50.0), 'lower lid': (-50.0, 5.0)}`. So the two lids close in
opposite senses from identical servos (opposite signs, whatever the servo's direction), and under the HANDOFF's
"lower number turns the horn clockwise, seen from the horn face", a bigger number turns pitch toward the wearer's
right and opens the upper lid: look +1, right lid +1, left lid -1, as shipped. The tilt sign goes through the yaw
linkage and was not re-derived here.

**The power rules hold.**
- Wings and eye never together: boot waits for the wings before the eye; the reveal waits for motion; and
  `move_channels()` refuses while either group moves or the wings are held.
- At most two eye starts a frame: poses start the lids, then look and tilt one frame later; lids-only moves are two.
- A fuzz test (below) found no frame with more than two eye starts and no moment with a wing and an eye channel
  powered together, even with uneven ticks and stalls.

**The wings, the reading and the blink seal are unchanged.** The only `reading.cpp` change is the reveal's eye line
(same move shape and timing: four servos, two frames, done 520 ms after the start). `lib/crown_dsp` is untouched.
The wings' pulse sequence through every wing path (stages, hold, release, raw moves with wild angles, a measuring
phase, release-all, reinit, stones) is identical, event for event, built from the old and the new `actuators.cpp`
(164 events each). The wing clamp's log text is unchanged.

**The worn build compiles the console away**, as before: the `bc_eye_worn` ELF has no `console_tick`, `cmd_eye`,
`cmd_move` or log strings. It keeps only `actuators_eye_pose`, `_rest_pose` and `_reveal_pose`: boot homing and the
reveal.

**Console help and parsing are right** for every command the help lists (extracted verbatim and run on 32 inputs):
`eye roles`; raw `eye 95` / `90 95` / `90 90 88` / `+95` / `-5` (raw, plug order, then clamped); `eye look 0.5`
gives 101, `-1` gives 68, `2` / `-7` / `inf` are held to +-1 with a message, `nan` looks ahead; `centre`, `center`
and `rest`; `open`, `shut`; anything else gets the usage line. `ACT_EN` is checked on every moving command.

**The docs match the code**: limits, poses, the console table, the plug table, the log text, the README's
safety-table row, console list and Known-gaps lines, and the `eye_check` description. The exceptions are M1 and m4.

## What was run

All on 2026-12-12, by this review.

**Builds** (`~/.local/bin/pio run -e <env>`): first in the normal workspace, which was cached and up to date; then a
fresh full compile of all three (269 files each) into a scratch build dir. Same sizes both ways:

| env | result | RAM | Flash |
|---|---|---|---|
| `bc_eye` | SUCCESS | 88.5% (210,344 of 237,568 B), unchanged | 42.8% (349,260 of 815,104 B), +5,072 B on the 344,188 baseline |
| `bc_eye_worn` | SUCCESS | 84.9% (201,628 B), unchanged | 36.6% (298,040 B), -96 B |
| `bc_eye_servo_sweep` | SUCCESS | 88.5% (210,352 B), unchanged | 42.9% (349,420 B), +5,088 B |

The only warning from `src/` is the old `calibration.cpp:60 "F" redefined`.

**Host tests**, built from the repo's Makefile in a scratch copy:
- `eye_check`: all passed, 32 clamp log lines. Look 68..112, tilt 62..118, right lid 48..93, left lid 87..132.
- `wings_check`: all passed.
- `fft_check`: all ok, worst bin error 0.
- `card_check` + `compare_cards`: 78 cards, worst 0.63% on major-20.
- `check_dsp` (crown-gaze-venv): 17/17 at 256 Hz; 15/17 at 250 Hz. The two failures are the ones the baseline had
  with the repo's Dec-11 binary: 20261024-175743-gaze (a 56 uV blink on the laptop only, doubles 2 vs 3) and
  20260924-203731-worn2 (margin, board 0 vs laptop 0.920).

**Adversarial checks** (scratch only, `/private/tmp/claude-501/s/983004606397/scratchpad/eye_sideways/review_code/`):
- `adv/adv_check.cpp`: 20,000 random moves through every eye path (raw moves with any int16, random eye channels
  with repeats, poses with +-400 worn deg, `look` with random floats, `inf`, `nan`, lids with +-400). Ticks were
  uneven (1 to 7 ms) and a 60 ms stall was included.
  - It was run under four configs: as shipped; plugs {2,1,4,3}; plugs {4,3,2,1} with all signs flipped; and centres
    {95,85,88,93} with gaze-open 2, level 3 and reveal -10.
  - Each run sent 63,199 pulses. In every config: no eye pulse outside its limits, no frame with more than two eye
    starts, and the eye limp after every move. The rest pose started the lids a frame before look and tilt, and
    landed on the centres. In the trimmed config the lids landed 2 deg open of their centres (90 and 91). That is
    the gaze-open setting doing its job: the test's own check, which expected the bare centres, reported it as 2
    FAILED.
  - 2,000 interleaved wing and eye moves never powered both groups at once.
- `wingdiff/`: the old and new wing sequences, identical.
- `mut/`: `eye_check` on altered `config.h` copies.
  - Fails, as it should: lids with the same sign (1 FAILED), look 30 (1), tilt 36 (1), lid past-open 10 (2), shut 46
    (2).
  - Refuses to compile: a duplicate plug, reveal 30, gaze-open 4.
  - Passes: all four signs flipped; the look sign alone flipped, with the note; gaze-open -30 (m3).
- `console_parse/`: the console's `cmd_move`, `cmd_eye_roles` and `cmd_eye`, extracted verbatim, on 32 inputs.

**Not checked:** anything on the real eye; the tilt sign; the coverage and clearance numbers in
`docs/eye-orientation.md` (they come from the geometry stage); boot and the reveal end to end (read, not run: they
need the board's drivers).
