# Check of eye-back-2.md, 2026-11-29

Re-measured: the stack arithmetic; the gap slope (head surface at band z 34.3 is 91.3, slope 0.376, so 0.94 per mm back, gap 7.49 today); the pocket's static margin (yaw link rear at native z -12.50, block front at -13.49, so 0.99 off); the scenario table (scenarios.py reproduces 1.50, 2.90, 2.39 checked, 3.70, 4.47, 4.54, 5.00); the window fit of the block at EYE_Z0 8 (corner 22.18 of 26.5); the ear pilot 1.75; the files exist and the master, headband and eye-back.md were not edited by this study.

Defects found:

1. The "raise EYE_Z0 to about 14.3 to win the gap back" route does not fit the pocket. The block's lower corner (z -11.7, x 10.2) is at radius sqrt((11.7+Z0)^2+10.2^2) from the eye's axis and must stay inside the 26.5 window, so Z0 must be 12.7 or less. z0runs.py stops at 12. At Z0 12.7 and 2.4 back the gap is about 6.9, not 7.49. The table rows for Z0 14 and 16 are for the eye placed without the saddle.
2. The ring relief of 1.5 deep is enough only up to 3.0 back (plate rear 105.1 + 1.5 = 106.6 against the rib at 106.0 at 2.9). Levers 5, 6, 7 and 9 (3.7 to 5.0 back) are computed with the plate removed through the slot (levers.py plate_mask slot), which splits the ring into a C. The doc does not say so for those rows.
3. "2.4 clears the gimbal however it is driven" is 0.39 off the key's wall at the checked range, under the doc's own 0.4; the model's limit there is 2.39.
4. stack2.py's last block (cover behind pod_bias) reads the old c2 back_cover.stl from Downloads, not v63. Those numbers are not in the decision rows, but the doc says v63 throughout.
5. Not checked: the other eye-fixed parts (arms, hub covers, stones) against the headband's own station hardware, beyond the single hub-cover figure.
