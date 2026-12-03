# design:eye-back

Agent report, copied as it was returned (dictated-list). Not edited.

## Summary

I specified the fixed centre mount and the changes to headband.py and fusion_master.py; I changed no part. Written: /Users/kai/Documents/SideProjects/Gizmo/mechanical/master/docs/eye-back.md. The numbers come from three scratch scripts that re-implement the master's formulas and read the eye's c2/shell meshes (dated 2026-11-24): stack.py, gap.py and force.py.

What makes pod_bias adjustable today: one countersunk M3 pivot through the arm's pad, a boss, the rail and nut lane in the keystone, and the saddle's 20 mm notch, which leaves ±1.5 of slide. The boss is only 1.0 mm above the 3.0 pad: its top is 4.0 from the skin face. So removing the boss saves 1.0 mm, not 4.

The fixed mount:
- The arm is unchanged except that the boss and the countersink go. A plain Ø3.2 hole stays.
- The electrode lands where it does now (head_position 0, 103.0, 8.0). The force is unchanged because spring_force reads only the spring length, halfw[-1] and PLATE_T: 1.25 N at 3 mm in the _petg and _pla sets, 2.19 N for the _petg geometry printed in PLA.
- The saddle holds the pad instead of a bolt: a notch 17.4 wide (the pad plus 0.2 a side, so it cannot turn), closed at the top at z +8.7, floor on the pad at y 106.0. There is no centre bolt; the two band bolts clamp it.

Why the roof can come down: the limit is now the band bolts at ±16, not the centre bolt.
- M3 cap heads with 4.0 under them reach y 108.51. That allows a 3.0 roof and yf0 = 109.0.
- M3 x 8 countersunk, with the head top 4.0 off the band, reach y 105.66. Then the pad is the limit: a 2.0 roof gives yf0 = 108.0.
- The back plate stays at 3.0. It is already 1.5 thick behind the window.

Recommended build: the countersunk version, yf0 108.0. The eye's centre comes back 3.3 mm (y 127.19 to 123.89) and the apex from 147.16 to 143.86. The eye to head gap above the band drops from 11.04 to 7.94 by my metric, about 11.4 to 8.3 on the README's scale.

On "use the curvature": lowering EYE_Z0 does not move the eye back at all, because the mount plane is vertical. Going 8 to 0 makes the eye stand only 1.0 mm less proud of the forehead behind it, puts the rim at 14.3 mm above the canthus line (over the brows), and costs 2.35 mm of gap. Leaning back 3 degrees brings the apex back 0.37 mm and costs 2.05 mm of gap. So: EYE_Z0 8, EYE_TILT 0.

The bolts in the current master are 1.8 mm too long. The nut lane is cut inside the band's 4.0, but the master README adds the nut on top of it, so the M3 x 10 band bolts stand 2.0 proud of the skin face and the M3 x 14 centre bolt 1.7 proud. The same slip is in headband/docs/next-pass.md section 3a: at WOOD_T 8.3 the right cover bolt is an M3 x 12 (0.3 short of the skin), not an M3 x 14 (1.7 proud).

My gap metric reads 11.04 where the README says 11.4, and it does not reproduce the README's tilt figures. The README's figures probably include the hatch's strap loop, which these meshes may not have. The doc therefore leans on the changes, which hold either way.

## For the main session

A. headband.py edits, for whichever agent writes headband.py. They are against the frozen copy; line numbers are approximate.

A1. After the line `PAD_T = 3.0  # clamp pad and rigid sections, total     (mm)` (about line 402), add:
```
CENTRE_FIXED = True  # pod_bias is held by the master's saddle, not pivoted: master/docs/eye-back.md
CENTRE_PAD_T = PAD_T  # its clamp is the bare pad, no boss                     (mm)
CENTRE_NOTCH_W = 2 * PIVOT_R + 2 * 0.2  # 17.4: the saddle's notch keys the pad  (mm)
```

A2. In ARMS["pod_bias"], after `single=True,  # BIAS needs one contact, not a left/right pair`, add:
```
        fixed=CENTRE_FIXED,  # no boss, no countersink: master/docs/eye-back.md
```

A3. In build_arm, wrap the boss and the countersink, but not the hole.
- Indent this block under `if not spec.get("fixed"):`. It runs from `boss = Cylinder(PIVOT_R - 1.5, PIVOT_BOSS_T,` through `arm += boss`.
- Leave `arm += Cylinder(PIVOT_R, PAD_T, ...)` where it is.
- Keep the hole line `arm -= Pos(0, 0, -1) * Cylinder(HOLE_D / 2, PIVOT_BOSS_T + 4, ...)` unconditional.
- Indent the countersink, `arm -= Pos(0, 0, PIVOT_BOSS_T - CSK_T) * Cone(HOLE_D / 2, CSK_D / 2, CSK_T, ...)`, under `if not spec.get("fixed"):`.

A4. In build_wood_cover, replace `notch_t = BAND_T + PIVOT_BOSS_T` with:
```
notch_t = BAND_T + (CENTRE_PAD_T if CENTRE_FIXED and abs(ta) < 1e-9 else PIVOT_BOSS_T)
```
This only affects the headband-only wood keystone, which the crown build does not use. Another agent is editing the wood covers (WOOD_T), so apply this after theirs.

A5. In main(), in the params key tuple, add "PAD_T", "CENTRE_FIXED", "CENTRE_PAD_T", "CENTRE_NOTCH_W" after "PIVOT_BOSS_T", "PIVOT_R". Leave every existing key and value as it is.

A6. Run headband.py. It regenerates pod_bias_petg/pla/petg_dry.stl and v4_params.json. Spring force and head_position do not change (1.25 N; 0, 103.0, 8.0). Arms already printed: file off the 1.0 mm Ø14 boss.

B. fusion_master.py edits.

B1. After `PIVOT_BOSS_T = 4.0 ...`, add:
```
CENTRE_PAD_T = 3.0     # pod_bias's pad, clamped flat under the saddle: docs/eye-back.md
CENTRE_NOTCH_W = 17.4  # the saddle's notch over it: the pad + 0.2 a side, so it cannot turn
```

B2. In _load_band_params, add "CENTRE_PAD_T", "CENTRE_NOTCH_W" to the key tuple. The `if k in d` check already tolerates an old json.

B3. Replace `SADDLE_ROOF = 4.3` and its two comment lines with:
```
SADDLE_ROOF = 2.0      # saddle over pod_bias's pad; no bolt through it. docs/eye-back.md
```

B4. Replace `BOLT_UNDER = 4.0 ... -> M3 x 10` with:
```
BOLT_UNDER = 4.0       # a band bolt's countersunk head, top face this far off the band -> M3 x 8, flush at the skin (the nut is inside the band)
BOLT_CSK = (6.0, 1.8)  # M3 countersunk head: dia x height (headband CSK_D, CSK_T)
```

B5. In Eye.__init__, change `self.yf0 = HEAD_B + BAND_T + PIVOT_BOSS_T + SADDLE_ROOF` to `self.yf0 = HEAD_B + BAND_T + CENTRE_PAD_T + SADDLE_ROOF`. The result is 108.0.

B6. In saddle_body, replace the three pod_bias lines (the "pod_bias notch" box, "pod_bias bolt" and "pod_bias countersink") with:
```
floor = HEAD_B + BAND_T + CENTRE_PAD_T
sub(body, box_axis(-CENTRE_NOTCH_W / 2, CENTRE_NOTCH_W / 2, 0, floor, -60, grip), "pod_bias notch")
sub(body, box_axis(-1.5, 1.5, 0, floor + 1.0, -60, -grip), "pod_bias lead")
```
`grip` is already defined in that function as BAND_H/2 + WOOD_GAP = 8.7. Update the comment above to say the notch is flat, keyed and closed at the top.

B7. In the band bolt loop, replace the "band bolt counterbore" line, `cyl(on_axis(r_out + BOLT_UNDER), on_axis(r_out + 60), 3.2)`, with:
```
sub(body, cone(on_axis(r_out + BOLT_UNDER - 1.71), 1.7, on_axis(r_out + BOLT_UNDER + 0.01), 3.41), "band bolt countersink")
sub(body, cyl(on_axis(r_out + BOLT_UNDER), on_axis(r_out + 60), 3.41), "band bolt head room")
```
This is the same 1.7 to 3.41 cone the old centre countersink used. Change the comment `# --- two M3 x 10 ...` to `two M3 x 8 countersunk`.

B8. No change to PLATE_T, HUB_T, EYE_Z0 (8) or EYE_TILT (0).

C. Rebuild order.
1. Run headband.py.
2. Re-import the pod_bias mesh in "EEG Headband v1". This must come first: the old boss reaches y 107 and meshcheck would flag it against the 106 floor.
3. In the master, one stage per call: place, saddle, backplate, arms, stones, hubcovers, frontplate (copy, pads, crest, pockets, screws), crest, eyeshown, looks, check, meshcheck, views, finish.

D. Doc updates for whoever owns them.
- master/README.md "Where the eye sits": stack table 107.0 becomes pad 106.0, roof 2.0 at 108.0, plate at 111.0, eye centre 123.9, apex 143.9. Change the 11.4 gap to about 8.3 on the README's own scale (7.94 by gap.py). Replace "The only way to take real depth out..." with a pointer to docs/eye-back.md.
- master/README.md "The saddle": the bolts become two M3 x 8 countersunk, flush, and the centre bolt is gone. Fix the "9.8" and "14.1" sums.
- master/docs/handoff.md: "pod_bias is under the saddle ... ±1.5 of slide" becomes "fixed, keyed in a 17.4 notch".
- headband docs: pod_bias is fixed (CENTRE_FIXED).
- backlog.md: mark the "Bring the eye back" row built.
- next-pass.md §3a: change "M3 x 14 stops 0.1 short" to "M3 x 12 stops 0.3 short". The nut is inside the band.

E. What is safe to build now and what needs Kai.
- Safe now: A1 to A6, B1 to B8 and the rebuild. This is the reading the brief asked for, and every other stage moves through Eye().
- Safe now, independently: the bolt-length correction (M3 x 8, not M3 x 10 or M3 x 14).
- Needs Kai: whether a gap of about 8 mm behind the hatch is enough for the loom, and for the strap if CROWN_LUG comes back. If not, the fallback keeps cap heads: B7 not applied, BOLT_UNDER still 4.0 with M3 x 8 cap screws, SADDLE_ROOF 3.0. That gives yf0 109.0, 2.3 mm back and an 8.9 mm gap.
- Not recommended: lowering EYE_Z0 or any tilt.

## Open

- Kai: is about 8 mm (7.94 by gap.py, about 8.3 on the README's scale) behind the board hatch enough for the electrode loom, and for the crown strap if CROWN_LUG is turned back on? If not, build the fallback: cap-head M3 x 8 and a 3.0 roof, which gives yf0 109.0 and an 8.9 mm gap.
- gap.py reads 11.04 for today's eye where the README says 11.4, and it does not reproduce the README's tilt figures (6.7 at 6 degrees, 0.8 at 10). The README probably includes the strap loop on the reworked hatch, which the 2026-11-24 c2/shell meshes may not have.
- The 2.0 roof's strength is only a hand beam estimate (about 50 N for 0.1 mm of flex, about 14 MPa). No FEA, and the pad's grip under the clamp is untested.
- Not checked: the print tolerance of the 0.2 key on the pad, and whether the countersinks in the saddle print front face down without support.
- Where the pod_bias lead runs after the 3 x 1 groove has not been worked out.
- Nothing has been run in Fusion: check, meshcheck and the hub covers' clearance (back at y 103.25) all wait for the rebuild.
- The headband-only wood keystone has edit A4 specified but is not used in the crown build. It overlaps the other agent's WOOD_T work.

## Files

- `/Users/kai/Documents/SideProjects/Gizmo/mechanical/master/docs/eye-back.md`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/eye-back/stack.py`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/eye-back/gap.py`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/eye-back/gap_runs.json`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/eye-back/force.py`
- `/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/w7/eye-back/stlread.py`
