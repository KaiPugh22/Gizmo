# Review of lids_side (2026-12-12)

Verdict: **fix**. There is one major finding. Everything else the builder claimed held up under my own measurements.
My scripts are in the scratchpad (`plate1212/review_lids/`); I did not reuse the builder's code.

## Major: each clip's jaw tip starts in mid-air (snap surface)

The C opening faces +X and down. In this pose the jaw tip above the opening is a local minimum of the part, so it starts
as a new island with nothing under it. The support blockers (x 20.2-33.1 upper, 18.99-30.69 lower) cover the empty
column under the tip, so no support is generated there.

From the G-code (trial slice `nightslice.KL7x6S/out/plate_1.gcode`, arcs followed):
- **Upper lid, z 6.80:** two "Overhang wall" strands (about 3.5 mm of path) at local x 30.8, both ear ends.
  - The highest material within 0.5 mm below them is the first layer at z 0.20, so they are 6.6 mm in the air.
  - No same-layer body is within 9.5 mm.
  - The jaw only joins the ring at about z 8.0-9.1 (voxel connectivity: separate solid from z 6.66 to 9.12).
- **Lower lid, z 5.60-5.84:** strands of up to 8.1 mm (z 5.72, y 0.6-8.7, x 27.8), 5.4 mm above the bed layer.
  - No same-layer body is within 5.8-7.0 mm.
  - The jaw joins at about z 6.2 in the G-code, or 7.32 in the voxels.
  - The README calls the lower lid's only bridge "the roof of the sleeve bore". It is not a bridge, because it is
    anchored at neither end.

These jaws are the snap lead-ins, so the result is a drooped or stringy lip on the part that has to fit.

**Fix:** trim each blocker in x so it covers only the bore circle, not the outside of the ring under the jaw tip. That
lets build-plate support rise in the open column outside the opening:
- upper: x1 from 33.1 to about 29.6 (bore edge 25.9 + 3.85)
- lower: x1 from 30.69 to about 26.8 (24.1 + 2.55)

The lower jaw ends at x ≈ 28.3 (upper lid) and 25.8 (lower lid), so a 0.5 mm XY gap keeps that support off the lower
jaw. Then re-slice and check two things: no part extrusion with nothing within 0.4 mm below it, and still 0 support
points inside r < bore radius. If Orca still leaks support into the bore, use a modelled breakaway rib under each jaw tip
instead (it must not span the gap between the jaws).

## Confirmed

- **Mesh health.**
  - Upper: 9854 triangles, lower: 9470. Each is one shell.
  - Every edge is used exactly twice, there are 0 repeated directed edges, and the normals agree 100%.
  - Minimum triangle area 0.00033 / 0.00066 mm2. Euler 0 on both (one through-hole each).
  - z min 0, min corner 0,0,0. Bounding boxes 30.94 x 53.20 x 26.78 and 28.62 x 62.55 x 20.41.
  - The trial slice used byte-identical STLs (md5 match).
- **Rigid.**
  - Volume: STEP 2393.16 / 1926.14 against mesh 2392.24 / 1925.47 mm3.
  - Inertia eigenvalues match within 0.08%, and det R = 1.
  - 400 STL vertices per lid, mapped back through R with a translation I fitted from the centre of mass, land at most
    0.0039 / 0.0032 mm from the STEP surface (tessellation chord).
  - No pads.
- **First layer, voxel 0.05 mm.**
  - z ≤ 0.2: 20.9 / 18.9 mm2 in three islands per lid (upper: trailing 9.5, clips 5.7 + 5.7; lower: 10.3, 4.3, 4.3).
  - True bed contact (z ≤ 0.05): only 6.9 / 5.5 mm2.
  - In the G-code the part's own first layer is 10.3 / 7.8 mm2, brim 301 / 233 mm2, support 246 / 300 mm2. These match
    the builder within about 10%.
- **Tipping.**
  - The centre of mass of the whole part sits 9.23 / 7.48 mm inside the three-spot hull. Tip angle 37 / 41 deg.
    Footprint minimum width 26.8 / 25.0 mm.
  - The partial-print worst case is 7.06 mm at z 3.6 (upper) and 6.62 mm at z 2.0 (lower), so the lever arm never gets
    bad.
  - Caveat: until z 4.2 / 3.84 the trailing edge is a separate island. Its centre of mass (x 2.0-4.1) lies past its own
    1 mm contact strip (x ≤ 1.46) and rests on the support arch. That is fine if the brim and interface hold.
- **Outer face.**
  - Down-facing area more than 50 deg from vertical: 0 mm2 on both lids. The steepest outer normal is 10.9 / 10.2 deg
    below level.
  - Under the 25 deg threshold: outer 0 and inner 0 on both lids. The flattest part of the inner face is 34.7 / 50.1 deg
    from horizontal.
- **Support placement in the G-code.**
  - 0 support points inside the outer face's angular range outside the sphere, 0 inside the shell, and 0 on the
    inner-face side.
  - Support tops out at z 3.56 / 3.32.
  - 0 support within r < 3.0 of the axis in the clip spans on either lid.
  - The lower lid has support up to z 0.92 at r 3.7-4.6 under the sleeve, which is the r3.5 lands. The builder already
    flagged this.
- **Brim cannot weld a clip gap.** The brim is only at z 0.20, and the lowest point of each C opening is at z ≈ 1.2
  (upper) and 2.2 (lower).
- **Process.**
  - Global `ironing_type = no ironing`, and there are no ironing features.
  - Per-object overrides are in the sliced 3MF, with 2 blockers per object.
  - 224 Z levels including the purge, part top at 26.72. The header gives 46 m 23 s.
- **Seams.** Outer-wall loop starts on the outer face:
  - upper: 95 at the lash-edge corner (z 15.4-17.6+), 40 at the trailing corner, 1 in the interior
  - lower: 83 at the lash edge, 39 at the trailing corner, 0 in the interior

  This matches the disclosure (minor, cosmetic).

## Minor

- The 0.24 top gap still leaves layer 2 of the trailing edge landing on the fused brim. The edge overhangs from x 0.9 to
  2.0 at z 0.29, so expect a brim scar on the hidden trailing face.
- The clip hoop runs across the layers. The builder disclosed this and gave a fallback; it is untested.
