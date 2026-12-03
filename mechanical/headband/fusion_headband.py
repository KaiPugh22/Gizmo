"""
Fusion 360 build script for the Tarot Crown EEG headband.

Builds the same parts as headband.py (the build123d generator that writes the
STLs) as NATIVE Fusion solids, one component per printed part, each modelled
in its own print-flat orientation and then placed in head-frame position.

Run it either way:
  * Fusion GUI: Utilities > ADD-INS > Scripts and Add-Ins > Scripts > green +,
    point at this file, Run.
  * Through the Fusion MCP, which just execs this file and calls build().

It always creates a NEW untitled design and leaves it unsaved.
"""

import json
import math
import os
import struct

import adsk.core
import adsk.fusion

MM = 0.1  # Fusion's internal unit is cm
DOC_ROOT_NAME = "EEG Headband"

# The MCP bridge times out long calls, so the build runs in stages and every
# stage appends to this log.  A timed-out call is then still readable.
LOG_PATH = "/tmp/crown_fusion_build.log"

# Stamped on the design so a later stage can find the right document even
# before it has ever been saved (an unsaved root component cannot be renamed).
MARKER_GROUP = "TarotCrown"
MARKER_NAME = "headband_build"

# Normally stage "new" makes a fresh untitled design and leaves every saved
# document alone.  Set TARGET_DOC to the name of an OPEN document and it
# rebuilds into that one instead, so the file keeps its name, its URL and its
# version history.
#
# It is destructive in a bounded way: it deletes the components this script
# OWNS (the band, the arms, the clip, the coupon, the yoke brackets) and
# rebuilds them.  Anything else in the document is left alone and named in
# the log.  It never saves - that stays yours, and Fusion's version history
# is the undo if you do save and regret it.
TARGET_DOC = "EEG Headband v1"


# ===========================================================================
# v4 MESHES
# ===========================================================================
# The parametric builders further down are v3-era and self-consistent: the
# PARAMETERS block below is the v3 set and they still build correct v3 solids
# from it.  Of v4, only the long band is ported (stage_v4_band, a native
# solid, anchors still centred).  The rest reaches this document as meshes:
# the STLs headband.py exports, plus the placed arms and assembly_v4 from
# docs/next-pass/placed_for_fusion.py (imported by fusion_reimport.py).  What
# changed, in short: BAND_H 26 -> 17 with 10 mm arches
# centred, BAND_T 3 -> 4, one M3 per part on a round 17 mm pad with a 14 mm
# boss in place of a hole pair, the crown lug, the silicone strip channel, and
# the seven pad caps.  README.md has the rest.
MESH_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stl")

# Component name, STL, and whether it comes in visible.  The size is NOT
# pinned here: it is read back out of the file at import time and compared
# with what Fusion made of it, so the check catches a unit misread without
# going stale every time the geometry moves.  Pinned numbers failed exactly
# that way the first time the band grew its elastic anchors.
MESH_SET = (
    # no band_v4_long: the native solid replaces the mesh (docs/handoff.md, "What is in the Fusion document")
    ("band_v4_short", "band_v3_short.stl", False),
    # band frame, written by docs/next-pass/placed_for_fusion.py (assembly_preview.stl is head frame)
    ("assembly_v4", "placed_for_fusion/assembly_v4.stl", False),
    ("pad_cap_v4", "pad_cap.stl", False),
    ("wood_keystone", "wood_keystone.stl", False),
    ("wood_plate1_R", "wood_plate1_R.stl", False),
    ("wood_plate2_R", "wood_plate2_R.stl", False),
)

# Every band mesh is exported about z = 0, the band's centreline (band
# frame), where the native v4 band sits, so no mesh needs moving - keeping
# clear of the grounded-first-component and discarded-move traps at the same
# time.  These are what v4 replaces; stage_supersede hides them, never
# deletes.  In EEG Headband v1 all three were already deleted as superseded
# (docs/handoff.md), so it finds nothing there.
MESH_SUPERSEDED = ("band", "band_v3_long", "band_v3_short")


def log(msg):
    line = "%s\n" % msg
    print(msg)
    try:
        with open(LOG_PATH, "a") as fh:
            fh.write(line)
            fh.flush()
    except Exception:
        pass

# ===========================================================================
# PARAMETERS - kept identical to headband.py
# ===========================================================================

HEAD_A = 78.0
HEAD_B = 99.0

# Only the v3 yoke uses these: at height z above the canthus line the plan
# ellipse is scaled by (1 - (z/HEAD_C)^HEAD_N)^(1/HEAD_N).  Carried so the
# parameter list matches headband.py; no feature here is driven by them.
HEAD_C = 130.0
HEAD_N = 3.0

BAND_T = 3.0
BAND_H = 26.0
BAND_Z = 48.0

# Which band to build.  "v1" is the prototype on the desk and the default.
# The two v3 lengths are PROPOSALS, not decisions: the band has to reach the
# furthest-back arm and no further, so whether TP9/TP10 stay on it decides
# between them, and that is the dry-contact test's answer to give.  See
# README.md, "v3".  Everything else - arms, clip, yoke bracket - is identical
# in all three; only the sweep changes, so this is a length study and NOT the
# tapered, continuous-slot band the v3 plan actually draws.
BAND_VARIANTS = {
    "v1": 120.0,        # 381 mm of arc, the printed prototype
    "v3_long": 113.4,   # 359 mm - TP9/TP10 stay on the band
    "v3_short": 73.2,   # 221 mm - TP9/TP10 move to ear clips
}
BAND_VARIANT = "v1"
BAND_SWEEP = BAND_VARIANTS[BAND_VARIANT]

HOLE_D = 3.5
HOLE_PITCH = 10.0
HOLE_V = 10.0
HOLE_MARGIN = 24.0

# --- v3 band: tapered, with a continuous slot.  Mirrors headband.py --------
V3_HEADS = (52.8, 59.3)
V3_NECK = 18.0
V3_MIN_ARCH = 12.0
V3_EDGE = 4.0
V3_SLOT_W = 3.2
V3_SLOT_INSET = 2.5
# End fitting: elastic on a tail past the band, yoke leg on a riser above the
# bolts.  It CANTILEVERS, so the length a ladder-lock needs lives in a printed
# part rather than in the band - putting it in the band would have pushed the
# long one to 391 mm, longer than v1.  Mirrors headband.py.
V3_END_T = 3.0
V3_END_TAIL = 28.0
V3_END_FWD = 14.0
V3_END_RISE = 8.0
V3_END_SLOT = 20.5
V3_END_SLOT_H = 4.0

STRAP_W = 20.0
STRAP_SLOT_W = 4.0
STRAP_SLOT_1 = 8.0
STRAP_SLOT_2 = 18.0

# Silver-cloth DRY electrodes on a standard ECG snap, not wet gold cups.
# The stud passes through the land and the lead's snap clips on behind it,
# so the SNAP clamps the arm.  The land stays thin because the stud only
# stands SNAP_POST_H proud and the socket needs ~2.5 mm of it to latch.
SNAP_TIP_D = 4.0
SNAP_HOLE_D = 4.5
SNAP_POST_H = 3.5
LAND_T = 0.8
# One land fits 12 mm cloth, 18 mm cloth and disposable ECG pads alike -
# they all share the 4.0 mm stud.  Sized off the smallest dome in hand.
ELECTRODE_SIZES = (12.0, 18.0)
DOME_MARGIN = 1.0
TIP_R = 7.0
SNAP_BEAR_R = 5.0
# The snap sits in a SLOT so the electrode slides along the arm.  Travel is
# a FRACTION of each spring, not a fixed length: k goes as 1/L^3, so a flat
# slot swung the short forehead spring over an 8x force range.
SNAP_SLOT_FRAC = 0.25
# The clamp pad gets one slot carrying BOTH bolts, so the arm rides up and
# down the band with no spring change at all.  One slot, not two: the pair
# is 10 mm apart and separate slots left a 1.5 mm bridge.
CLAMP_SLOT = 8.0
TEST_HOLES = (4.2, 4.5, 4.8)
TEST_LANDS = (0.6, 0.8, 1.2)
STRAIN_D = 3.2

PLATE_T = 0.8
BEND_T = 1.6
PAD_T = 3.0
RIB_INSET = 1.2

PAD_HALF_U = 13.0
PAD_HALF_V = 9.0

# Filament.  The spring is a cantilever, k = 3EI/L^3, so a stiffer filament
# needs a LONGER spring for the same contact force.  The arms below are
# dimensioned for REF_MATERIAL and spring_plan() scales them - see
# headband.py, which carries the same code and exports both sets as STLs.
#
# The parametric arm stages build ONE (v3-era) sizing: change MATERIAL and
# re-run for another.  The document's arms are not these but the _petg_dry
# meshes placed by docs/next-pass/placed_for_fusion.py (2026-12-01).  Spring
# lengths are computed, not parameters, so they do not appear in the
# Parameters dialog.
# petg_dry is NOT a spool.  E_ref/1.75 shortens the spring 17 %, so an arm
# printed in REAL PETG presses with 1.75x the reference force - what dry
# contacts want.  PRINTED_IN says what each entry is actually printed in.
MATERIALS = {"petg": 2000.0, "pla": 3500.0, "petg_dry": 2000.0 / 1.75}
REF_MATERIAL = "petg"
PRINTED_IN = {"petg": "petg", "pla": "pla", "petg_dry": "petg"}
MATERIAL = "pla"  # which of the three sizings THIS script builds

RIB_MIN = 6.0
STRAIN_BACK = 6.0
STRAIN_MARGIN = 1.2

# Cable clip.  The shell used to be 8.0 mm across a 7.0 mm bore - 0.5 mm
# of plastic either side, one perimeter - and it snapped on the first
# handling.  The bore is unchanged; the shell is now sized FROM it, and
# CLIP_Y is DERIVED so the shell can never roof over the lower bolt hole.
CLIP_BORE_W = 7.0
CLIP_BORE_H = 4.0
CLIP_WALL = 2.0
CLIP_GAP = 1.25
CLIP_Y = -(HOLE_V / 2.0 + HOLE_D / 2.0 + CLIP_GAP + CLIP_BORE_W / 2.0 + CLIP_WALL)
CLIP_ROOF_TAPER = 2.0

# Yoke bracket - the v3 crown strap's anchor.  Station 12 is clear to about a
# 57.5 cm head, station 13 from about 55.8 cm up; see yoke_anchor_arc(), which
# checks it against YOKE_W/2 rather than an arm's half-width.
YOKE_STATION = 12
YOKE_W = 28.0
YOKE_T = 3.0
YOKE_SLOT_W = 20.5
YOKE_SLOT_H = 4.0
YOKE_RISE = 8.0
YOKE_BAR = 4.0

ARMS = {
    "pod_forehead": dict(
        pts=[(-13, 0), (0, 0), (13, 0), (18, 5), (21, 12), (22, 20), (22, 30)],
        halfw=[9, 9, 9, 7, 4, 2.75, 2.75],
        sched=[(0, 26, PAD_T, 0.0), (26, 35, BEND_T, 1.2), (35, 41, PAD_T, RIB_INSET)],
        theta=48.0,
        bend_hint=16,
    ),
    "arm_rim": dict(
        pts=[(-13, 0), (0, 0), (13, 0), (22, 4), (32, 10), (40, 16), (48, 25)],
        halfw=[9, 9, 9, 7, 5, 4.5, 4.5],
        sched=[(0, 26, PAD_T, 0.0), (26, 34.7, BEND_T, 1.2), (34.7, 46, PAD_T, RIB_INSET)],
        theta=62.0,
        bend_hint=17,
    ),
    "pod_bias": dict(
        # BIAS / DRL return.  ONE of these.  pod_forehead's L-profile at
        # theta=20 instead of 48, so the L reaches x ~ 0 and lands on Fpz.
        pts=[(-13, 0), (0, 0), (13, 0), (18, 5), (21, 12), (22, 20), (22, 30)],
        halfw=[9, 9, 9, 7, 4, 2.75, 2.75],
        sched=[(0, 26, PAD_T, 0.0), (26, 35, BEND_T, 1.2), (35, 41, PAD_T, RIB_INSET)],
        theta=20.0,
        bend_hint=16,
        single=True,
    ),
    "arm_mastoid": dict(
        pts=[(-13, 0), (0, 0), (13, 0), (28, 1), (45, 2), (60, 2), (73, 2)],
        halfw=[9, 9, 9, 7, 5, 4.5, 4.5],
        sched=[(0, 26, PAD_T, 0.0), (26, 36, BEND_T, 1.2), (36, 62, PAD_T, RIB_INSET)],
        theta=100.0,
        bend_hint=14,
    ),
}

# Which user parameters actually drive geometry.  The rest are carried into the
# Parameters dialog as documentation only - see README.md.
PARAMS = [
    ("HEAD_A", "78 mm", "mm", "half head WIDTH, ear to ear (computed, not driving)"),
    ("HEAD_B", "99 mm", "mm", "half head LENGTH, front to back (computed, not driving)"),
    ("BAND_T", "3 mm", "mm", "band wall thickness, radial (computed, not driving)"),
    ("BAND_H", "26 mm", "mm", "band height - DRIVES the band extrude"),
    ("BAND_SWEEP", "%g deg" % BAND_SWEEP, "deg", "half sweep each way from forehead centre"),
    ("BAND_Z", "48 mm", "mm", "band centreline above the canthus line"),
    ("HOLE_D", "3.5 mm", "mm", "M3 clearance - DRIVES the arm clamp holes"),
    ("HOLE_PITCH", "10 mm", "mm", "arc spacing between band hole stations"),
    ("HOLE_V", "10 mm", "mm", "vertical spacing within a hole pair"),
    ("HOLE_MARGIN", "24 mm", "mm", "no band holes within this arc of an end"),
    ("STRAP_W", "20 mm", "mm", "elastic webbing width - DRIVES the strap slots"),
    ("STRAP_SLOT_W", "4 mm", "mm", "strap slot width along the band"),
    ("LAND_R", "5 mm", "mm", "snap land radius - fits 12 and 18 mm domes"),
    ("SNAP_HOLE_D", "4.5 mm", "mm", "stud clearance - DRIVES the land hole"),
    ("LAND_T", "0.8 mm", "mm", "land thickness - DRIVES the snap latch"),
    ("TIP_R", "7 mm", "mm", "land radius cap - DRIVES the land"),
    ("STRAIN_D", "3.2 mm", "mm", "cable-tie hole - DRIVES the strain relief"),
    ("PLATE_T", "0.8 mm", "mm", "the spring - DRIVES the arm base plate"),
    ("BEND_T", "1.6 mm", "mm", "heat-formed bend zones - DRIVES those regions"),
    ("PAD_T", "3 mm", "mm", "clamp pad and rigid ribs - DRIVES those regions"),
    ("RIB_INSET", "1.2 mm", "mm", "rigid ribs inset from the ribbon edge"),
    ("PAD_HALF_U", "13 mm", "mm", "clamp pad half height = BAND_H / 2"),
    ("PAD_HALF_V", "9 mm", "mm", "clamp pad half width, along the band"),
    ("CLIP_BORE_W", "7 mm", "mm", "lead tunnel width - DRIVES the clip bore"),
    ("CLIP_BORE_H", "4 mm", "mm", "lead tunnel height - DRIVES the clip bore"),
    ("CLIP_WALL", "2 mm", "mm", "wall round the tunnel - was 0.5 and it snapped"),
    ("YOKE_W", "28 mm", "mm", "yoke bracket width along the band"),
    ("YOKE_T", "3 mm", "mm", "yoke bracket plate thickness"),
    ("YOKE_SLOT_W", "20.5 mm", "mm", "webbing slot - a 20 mm strap"),
    ("YOKE_SLOT_H", "4 mm", "mm", "webbing slot height"),
    ("YOKE_RISE", "8 mm", "mm", "slot centre above the band top edge"),
]


# ===========================================================================
# Head-frame helpers - lifted verbatim from headband.py
# ===========================================================================


def ellipse_point(theta_deg, a=HEAD_A, b=HEAD_B):
    t = math.radians(theta_deg)
    return (a * math.sin(t), b * math.cos(t))


def ellipse_tangent(theta_deg, a=HEAD_A, b=HEAD_B):
    t = math.radians(theta_deg)
    tx, ty = a * math.cos(t), -b * math.sin(t)
    n = math.hypot(tx, ty)
    return (tx / n, ty / n)


def ellipse_normal(theta_deg, a=HEAD_A, b=HEAD_B):
    t = math.radians(theta_deg)
    nx, ny = b * math.sin(t), a * math.cos(t)
    n = math.hypot(nx, ny)
    return (nx / n, ny / n)


def arc_length(t0, t1, steps=2000):
    total = 0.0
    px, py = ellipse_point(t0)
    for i in range(1, steps + 1):
        t = t0 + (t1 - t0) * i / steps
        x, y = ellipse_point(t)
        total += math.hypot(x - px, y - py)
        px, py = x, y
    return total


def theta_at_arc(target_s, t_start, direction):
    step = 0.05 * direction
    t = t_start
    s = 0.0
    px, py = ellipse_point(t)
    while s < target_s and abs(t) <= 179.0:
        t += step
        x, y = ellipse_point(t)
        s += math.hypot(x - px, y - py)
        px, py = x, y
    return t


def ribbon(pts, halfw):
    n = len(pts)
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        if i == 0:
            tx, ty = pts[1][0] - x, pts[1][1] - y
        elif i == n - 1:
            tx, ty = x - pts[-2][0], y - pts[-2][1]
        else:
            tx, ty = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        m = math.hypot(tx, ty)
        tx, ty = tx / m, ty / m
        nx, ny = -ty, tx
        w = halfw[i]
        left.append((x + nx * w, y + ny * w))
        right.append((x - nx * w, y - ny * w))
    return left + right[::-1]


def cumulative_s(pts):
    s = [0.0]
    for i in range(1, len(pts)):
        s.append(s[-1] + math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]))
    return s


def sample_at(pts, halfw, s, target):
    target = max(s[0], min(s[-1], target))
    for i in range(len(s) - 1):
        if s[i] <= target <= s[i + 1]:
            span = s[i + 1] - s[i]
            f = 0.0 if span < 1e-9 else (target - s[i]) / span
            x = pts[i][0] + f * (pts[i + 1][0] - pts[i][0])
            y = pts[i][1] + f * (pts[i + 1][1] - pts[i][1])
            w = halfw[i] + f * (halfw[i + 1] - halfw[i])
            return (x, y), w
    return pts[-1], halfw[-1]


def tip_direction(spec):
    """Unit vector along the arm's last segment - the way the slot runs."""
    (x0, y0), (x1, y1) = spec["pts"][-2], spec["pts"][-1]
    d = math.hypot(x1 - x0, y1 - y0)
    return (x1 - x0) / d, (y1 - y0) / d


def slot_travel(spec, material=MATERIAL):
    _, spring_s, _ = spring_plan(spec, material)
    return spec.get("slot", (cumulative_s(spec["pts"])[-1] - spring_s) * SNAP_SLOT_FRAC)


def slot_ends(spec, material=MATERIAL):
    tip = spec["pts"][-1]
    dx, dy = tip_direction(spec)
    half = slot_travel(spec, material) / 2.0
    return ((tip[0] - dx * half, tip[1] - dy * half),
            (tip[0] + dx * half, tip[1] + dy * half))


def slot_sketch(sk, a, b, r):
    """A stadium in one sketch: a circle at each end plus the rectangle
    between.  Fusion subdivides the overlaps into separate profiles, so the
    caller must use all_profiles(), never biggest_profile()."""
    circle(sk, a[0], a[1], r)
    circle(sk, b[0], b[1], r)
    dx, dy = (b[0] - a[0]), (b[1] - a[1])
    L = math.hypot(dx, dy)
    if L > 1e-9:
        ux, uy = dx / L, dy / L
        nx, ny = -uy, ux
        polygon(sk, [(a[0] + nx * r, a[1] + ny * r), (b[0] + nx * r, b[1] + ny * r),
                     (b[0] - nx * r, b[1] - ny * r), (a[0] - nx * r, a[1] - ny * r)])


def land_radius(spec=None):
    """One land for every electrode in hand.  Mirrors headband.py."""
    smallest = min(ELECTRODE_SIZES)
    return max(SNAP_BEAR_R, min(TIP_R, smallest / 2.0 - DOME_MARGIN))


def spring_plan(spec, material=MATERIAL):
    """Scale an arm's spring to a filament, and re-place its tie hole.

    Mirrors headband.py.  Matching REF_MATERIAL's contact force in a stiffer
    filament needs a spring (E/E_ref)^(1/3) longer; the length comes out of
    the rigid rib, and the bend zone only gives ground once the rib would
    drop below RIB_MIN.  The tie hole then sits as close to the spring root
    as the rib allows - never in a bend zone, where a 3.2 mm hole through
    1.6 mm of plate at the fold line is a crack waiting to happen.

    Returns (sched, spring_s, strain_s) in arc length along the centreline.
    """
    scale = (MATERIALS[material] / MATERIALS[REF_MATERIAL]) ** (1.0 / 3.0)
    total = cumulative_s(spec["pts"])[-1]
    sched = [list(e) for e in spec["sched"]]

    rib = sched[-1]
    rib[1] = total - (total - rib[1]) * scale
    rib[0] = min(rib[0], rib[1] - RIB_MIN)
    for e in sched[:-1]:
        e[1] = min(e[1], rib[0])
        e[0] = min(e[0], e[1])

    lo = rib[0] + STRAIN_D / 2.0 + STRAIN_MARGIN
    hi = rib[1] - STRAIN_D / 2.0 - STRAIN_MARGIN
    strain_s = max(lo, min(hi, rib[1] - STRAIN_BACK))
    return [tuple(e) for e in sched], rib[1], strain_s


def slice_centreline(pts, halfw, s0, s1, inset):
    s = cumulative_s(pts)
    s0 = max(0.0, s0)
    s1 = min(s[-1], s1)
    p0, w0 = sample_at(pts, halfw, s, s0)
    cp, cw = [p0], [max(w0 - inset, 1.2)]
    EPS = 0.3
    for i, si in enumerate(s):
        if s0 + EPS < si < s1 - EPS:
            cp.append(pts[i])
            cw.append(max(halfw[i] - inset, 1.2))
    p1, w1 = sample_at(pts, halfw, s, s1)
    cp.append(p1)
    cw.append(max(w1 - inset, 1.2))
    return cp, cw


def hole_stations():
    stations = []
    limit = arc_length(0.0, BAND_SWEEP) - HOLE_MARGIN
    for direction in (+1.0, -1.0):
        s = HOLE_PITCH if direction < 0 else 0.0
        while s <= limit:
            stations.append(theta_at_arc(s, 0.0, direction))
            s += HOLE_PITCH
    return sorted(set(round(t, 4) for t in stations))


# ===========================================================================
# Fusion helpers
# ===========================================================================

WARNINGS = []


def v3_windows():
    """Each arm's clamp-pad span in arc mm, across the fitted head range."""
    out = {}
    for name, spec in ARMS.items():
        a0 = arc_length(0.0, spec["theta"])
        circ = arc_length(-180.0, 180.0) / 10.0
        arcs = [a0 * (c / circ) for c in V3_HEADS]
        out[name] = (min(arcs) - PAD_HALF_V, max(arcs) + PAD_HALF_V)
    return out


def v3_plan(keep_mastoid=True):
    """Full-height plates and the band's end, both in arc mm.

    Windows closer than V3_MIN_ARCH merge - an arch too short to see is just
    a stress riser.  The first plate reaches the midline so the brow is one
    keystone: pod_bias uses one side, but an asymmetric band looks broken.
    """
    w = v3_windows()
    spans = sorted(w[n] for n in w if keep_mastoid or n != "arm_mastoid")
    merged = []
    for lo, hi in spans:
        if merged and lo <= merged[-1][1] + V3_MIN_ARCH:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    merged[0][0] = 0.0
    return [tuple(m) for m in merged], merged[-1][1] + V3_EDGE


def p3(x_mm, y_mm, z_mm=0.0):
    return adsk.core.Point3D.create(x_mm * MM, y_mm * MM, z_mm * MM)


def vs(expr):
    return adsk.core.ValueInput.createByString(expr)


def polygon(sk, pts_mm):
    """Closed polyline from a list of (x_mm, y_mm), endpoints chained."""
    lines = sk.sketchCurves.sketchLines
    pts = [p3(x, y) for (x, y) in pts_mm]
    first = lines.addByTwoPoints(pts[0], pts[1])
    prev = first
    for pt in pts[2:]:
        prev = lines.addByTwoPoints(prev.endSketchPoint, pt)
    lines.addByTwoPoints(prev.endSketchPoint, first.startSketchPoint)
    return first


def ring_polygon(sk, t0, t1, din=0.0, dout=0.0):
    """Closed plan outline of an annulus segment: outer arc out, inner back."""
    n = max(8, int(abs(t1 - t0) * 2))
    inner, outer = [], []
    for i in range(n + 1):
        th = t0 + (t1 - t0) * i / n
        px, py = ellipse_point(th)
        nx, ny = ellipse_normal(th)
        inner.append((px - nx * din, py - ny * din))
        outer.append((px + nx * (BAND_T + dout), py + ny * (BAND_T + dout)))
    polygon(sk, outer + inner[::-1])


def circle(sk, cx_mm, cy_mm, r_mm):
    return sk.sketchCurves.sketchCircles.addByCenterRadius(p3(cx_mm, cy_mm), r_mm * MM)


def dim_diameter(sk, circ, expr):
    """Pin a circle's diameter to a user parameter.  Cosmetic - never fatal."""
    try:
        c = circ.centerSketchPoint.geometry
        tp = adsk.core.Point3D.create(c.x + circ.radius * 2.0, c.y + circ.radius * 2.0, 0)
        d = sk.sketchDimensions.addDiameterDimension(circ, tp, True)
        d.parameter.expression = expr
    except Exception as exc:  # noqa: BLE001 - diagnostics only
        WARNINGS.append("diameter dim %s: %s" % (expr, exc))
        log("WARN diameter dim %s: %s" % (expr, exc))


def dim_radius(sk, circ, expr):
    try:
        c = circ.centerSketchPoint.geometry
        tp = adsk.core.Point3D.create(c.x + circ.radius * 2.0, c.y - circ.radius * 2.0, 0)
        d = sk.sketchDimensions.addRadialDimension(circ, tp, True)
        d.parameter.expression = expr
    except Exception as exc:  # noqa: BLE001 - diagnostics only
        WARNINGS.append("radius dim %s: %s" % (expr, exc))
        log("WARN radius dim %s: %s" % (expr, exc))


def yz_point(sk, y_mm, z_mm):
    """Sketch-local (x, y) in mm for a world (y, z) point on a YZ sketch.

    A YZ sketch's own axes are NOT (y, z).  On this build sketch +x maps to
    world -z and sketch +y to world +y, so a polygon fed (y, z) pairs lands
    transposed and a cut through it misses the body entirely - which reads as
    "No target body!", not as a wrong shape.  Solve the 2x2 from the sketch's
    own transform rather than hard-coding whatever today's mapping is.
    """
    o = sk.sketchToModelSpace(adsk.core.Point3D.create(0.0, 0.0, 0.0))
    ex = sk.sketchToModelSpace(adsk.core.Point3D.create(1.0, 0.0, 0.0))
    ey = sk.sketchToModelSpace(adsk.core.Point3D.create(0.0, 1.0, 0.0))
    a11, a12 = ex.y - o.y, ey.y - o.y
    a21, a22 = ex.z - o.z, ey.z - o.z
    det = a11 * a22 - a12 * a21
    ty, tz = y_mm * MM - o.y, z_mm * MM - o.z
    return (((ty * a22 - a12 * tz) / det) / MM,
            ((a11 * tz - ty * a21) / det) / MM)


def biggest_profile(sk):
    best, best_a = None, -1.0
    for prof in sk.profiles:
        a = prof.areaProperties(
            adsk.fusion.CalculationAccuracy.LowCalculationAccuracy
        ).area
        if a > best_a:
            best, best_a = prof, a
    if best is None:
        raise RuntimeError("sketch '%s' produced no profile" % sk.name)
    return best


def ring_profile(sk):
    for prof in sk.profiles:
        if prof.profileLoops.count == 2:
            return prof
    raise RuntimeError("no annular profile in '%s'" % sk.name)


def all_profiles(sk):
    coll = adsk.core.ObjectCollection.create()
    for prof in sk.profiles:
        coll.add(prof)
    return coll


def new_sketch(comp, name, plane=None):
    sk = comp.sketches.add(plane or comp.xYConstructionPlane)
    sk.name = name
    sk.isComputeDeferred = True
    return sk


def extrude(comp, profiles, op, distance=None, symmetric=None, through=None,
            participants=None):
    ei = comp.features.extrudeFeatures.createInput(profiles, op)
    if through is not None:
        ei.setAllExtent(through)
    elif symmetric is not None:
        ei.setSymmetricExtent(vs(symmetric), True)
    else:
        ei.setDistanceExtent(False, vs(distance))
    if participants:
        ei.participantBodies = participants
    return comp.features.extrudeFeatures.add(ei)


JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
NEWBODY = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
POS_ALL = adsk.fusion.ExtentDirections.PositiveExtentDirection
SYM_ALL = adsk.fusion.ExtentDirections.SymmetricExtentDirection


# ===========================================================================
# Parts
# ===========================================================================


def build_band(comp):
    """Elliptical C, modelled flat with the band height along Z.

    It is built at BAND_Z rather than on XY and then lifted, because Fusion
    grounds the first component of a design: an occurrence move on it is
    silently thrown away by the next position snapshot.  Modelling it at
    height sidesteps that and makes BAND_Z a live parameter.  Print
    orientation is unaffected - a slicer drops the part onto the plate.
    """
    pi = comp.constructionPlanes.createInput()
    pi.setByOffset(comp.xYConstructionPlane, vs("BAND_Z"))
    cp = comp.constructionPlanes.add(pi)
    cp.name = "band height"

    # --- ring: two ellipses.  Radial offset BAND_T gives a normal wall of
    #     3.00-3.04 mm over the whole sweep, which is the same part.
    sk = new_sketch(comp, "band ring", cp)
    ell = sk.sketchCurves.sketchEllipses
    inner = ell.add(p3(0, 0), p3(0, HEAD_B), p3(HEAD_A, 0))
    outer = ell.add(p3(0, 0), p3(0, HEAD_B + BAND_T), p3(HEAD_A + BAND_T, 0))
    sk.isComputeDeferred = False
    body = extrude(comp, ring_profile(sk), NEWBODY, symmetric="BAND_H").bodies.item(0)
    body.name = "band"

    # --- trim the rear: a wedge bounded by the rays through the two ends
    px, py = ellipse_point(BAND_SWEEP)
    k, far = 3.0, -600.0
    sk = new_sketch(comp, "band rear trim", cp)
    polygon(sk, [(0, 0), (k * px, k * py), (k * px, far), (-k * px, far), (-k * px, k * py)])
    sk.isComputeDeferred = False
    # A symmetric DISTANCE, not setAllExtent: "through all" in the symmetric
    # direction only reaches one side on a cut, which leaves the back of the
    # band standing above Z=0 (a silent +7 cm3).
    extrude(comp, biggest_profile(sk), CUT, symmetric="BAND_H * 4",
            participants=[body])

    # --- strap slots: the band is a straight Z extrusion, so a slot through
    #     the wall is just a Z-extruded cut of a small radial rectangle.
    half_arc = arc_length(0.0, BAND_SWEEP)
    sk = new_sketch(comp, "strap slots", cp)
    for direction in (+1.0, -1.0):
        for s in (STRAP_SLOT_1, STRAP_SLOT_2):
            th = theta_at_arc(half_arc - s, 0.0, direction)
            ix, iy = ellipse_point(th)
            nx, ny = ellipse_normal(th)
            tx, ty = ellipse_tangent(th)
            cx, cy = ix + nx * BAND_T / 2.0, iy + ny * BAND_T / 2.0
            hw, hn = STRAP_SLOT_W / 2.0, BAND_T / 2.0 + 1.0
            polygon(sk, [
                (cx + tx * hw + nx * hn, cy + ty * hw + ny * hn),
                (cx - tx * hw + nx * hn, cy - ty * hw + ny * hn),
                (cx - tx * hw - nx * hn, cy - ty * hw - ny * hn),
                (cx + tx * hw - nx * hn, cy + ty * hw - ny * hn),
            ])
    sk.isComputeDeferred = False
    extrude(comp, all_profiles(sk), CUT, symmetric="STRAP_W", participants=[body])

    # --- M3 hole rail.  66 radial holes at 10 mm of ARC, which no Fusion
    #     pattern reproduces on an ellipse, so they go in as one base feature
    #     of tool cylinders and one combine-cut: two timeline entries, not 132.
    stations = hole_stations()
    tbm = adsk.fusion.TemporaryBRepManager.get()
    bf = comp.features.baseFeatures.add()
    bf.name = "M3 rail tools"
    bf.startEdit()
    for th in stations:
        ix, iy = ellipse_point(th)
        nx, ny = ellipse_normal(th)
        for dz in (BAND_Z + HOLE_V / 2.0, BAND_Z - HOLE_V / 2.0):
            a = p3(ix - nx * BAND_T * 1.5, iy - ny * BAND_T * 1.5, dz)
            b = p3(ix + nx * BAND_T * 2.5, iy + ny * BAND_T * 2.5, dz)
            comp.bRepBodies.add(
                tbm.createCylinderOrCone(a, HOLE_D / 2.0 * MM, b, HOLE_D / 2.0 * MM), bf
            )
    bf.finishEdit()

    tools = adsk.core.ObjectCollection.create()
    for b in bf.bodies:
        tools.add(b)
    ci = comp.features.combineFeatures.createInput(body, tools)
    ci.operation = CUT
    ci.isKeepToolBodies = False
    comp.features.combineFeatures.add(ci).name = "M3 rail"

    return body, stations


def build_band_v3(comp, keep_mastoid=True):
    """The v3 band: tapered, with a continuous slot instead of a hole rail.

    Mirrors headband.py.  Built the way it would be cut: a full-length spine
    at V3_NECK hung from the straight top edge, plus full-height plates
    wherever an arm clamps.  The arches are what is left between them.

    The slot runs within each plate, not across the whole band - an arm only
    clamps on a plate, and a slot crossing an arch would break out of an
    18 mm neck, since the lower slot edge sits at -6.6 and the neck stops at
    -5.  Taper and rail agreeing, rather than a compromise.
    """
    plates, end_s = v3_plan(keep_mastoid)
    end_t = theta_at_arc(end_s, 0.0, +1.0)
    top = BAND_H / 2.0

    pi = comp.constructionPlanes.createInput()
    pi.setByOffset(comp.xYConstructionPlane, vs("BAND_Z"))
    cp = comp.constructionPlanes.add(pi)
    cp.name = "band height"

    def z_extrude(sk, op, z0, dz, participants=None):
        ei = comp.features.extrudeFeatures.createInput(all_profiles(sk), op)
        ei.startExtent = adsk.fusion.OffsetStartDefinition.create(
            vs("%g mm" % z0))
        ei.setDistanceExtent(False, vs("%g mm" % dz))
        if participants:
            ei.participantBodies = participants
        return comp.features.extrudeFeatures.add(ei)

    # Cut the arches out of a full-height blank rather than joining plates to
    # a spine.  Plate and spine would share their inner and outer faces
    # exactly - tangent along the whole length - and joining across
    # coincident faces is what ASM refuses ("ASM_INCONS_FACE").  A cut has no
    # such problem, and it is how the part gets made: one blank, material off.
    sk = new_sketch(comp, "band blank", cp)
    ring_polygon(sk, -end_t, end_t)
    sk.isComputeDeferred = False
    body = z_extrude(sk, NEWBODY, -top, BAND_H).bodies.item(0)
    body.name = "band"

    for i in range(len(plates) - 1):
        t0 = theta_at_arc(plates[i][1], 0.0, +1.0)
        t1 = theta_at_arc(plates[i + 1][0], 0.0, +1.0)
        sk = new_sketch(comp, "arch %d" % i, cp)
        ring_polygon(sk, t0, t1, din=1.0, dout=1.0)
        ring_polygon(sk, -t1, -t0, din=1.0, dout=1.0)
        sk.isComputeDeferred = False
        z_extrude(sk, CUT, -top, BAND_H - V3_NECK, participants=[body])

    for idx, (lo, hi) in enumerate(plates):
        s0, s1 = lo + V3_SLOT_INSET, hi - V3_SLOT_INSET
        if s1 - s0 < V3_SLOT_W:
            continue
        t1 = theta_at_arc(s1, 0.0, +1.0)
        for dv in (+HOLE_V / 2.0, -HOLE_V / 2.0):
            sk = new_sketch(comp, "slot %d %s" % (idx, "hi" if dv > 0 else "lo"), cp)
            if s0 <= 0.0:
                ring_polygon(sk, -t1, t1, din=1.0, dout=1.0)
            else:
                t0 = theta_at_arc(s0, 0.0, +1.0)
                ring_polygon(sk, t0, t1, din=1.0, dout=1.0)
                ring_polygon(sk, -t1, -t0, din=1.0, dout=1.0)
            sk.isComputeDeferred = False
            z_extrude(sk, CUT, dv - V3_SLOT_W / 2.0, V3_SLOT_W, participants=[body])

    # NO strap slots on this band, unlike v1. Two reasons, and the second one
    # is why the first is not worth working around:
    #
    #   * They collide. The rail slot has to reach the last pad position, and
    #     a ladder-lock pair needs ~26 mm of tail beyond it. On a band that
    #     stops 4 mm past the last pad there is nowhere for them, and putting
    #     them there anyway cuts the strip BETWEEN the two rail slots free -
    #     two loose 0.12 cm3 offcuts, which is how this was found.
    #   * v3 does not want them. The elastic and the yoke leg share one END
    #     FITTING on one bolt pair, which is both tidier and shorter than a
    #     strap-slot tail. That fitting is NOT modelled yet - it is the one
    #     piece of v3 still missing, and on the long band it has to share
    #     space with arm_mastoid, which is not yet resolved.
    return body, plates, end_s


def build_end_fitting(comp, flip=1):
    """The band's end: elastic on a tail, yoke leg on a riser, one bolt pair.

    Cable-clip frame: +x along the band, +y up with the band's top edge at
    +BAND_H/2, extruded in +z (outward).  The tail runs toward -x, which is
    REARWARD on the right-hand side; flip=-1 gives the left-hand part, where
    the same band transform makes +x the rear.
    """
    to_end = V3_EDGE + V3_SLOT_INSET
    top = BAND_H / 2.0
    bot = -(HOLE_V / 2.0 + HOLE_D / 2.0 + 2.0)
    tail_x = -(to_end + V3_END_TAIL)
    riser_hw = V3_END_SLOT / 2.0 + 4.0
    riser_top = top + V3_END_RISE + V3_END_SLOT_H / 2.0 + 4.0
    fx = lambda x: x * flip  # noqa: E731 - mirror about the band's own normal

    sk = new_sketch(comp, "outline")
    polygon(sk, [(fx(a), b) for a, b in (
        (V3_END_FWD, bot),
        (V3_END_FWD, riser_top),
        (-riser_hw, riser_top),
        (-riser_hw, top),
        (tail_x, top),
        (tail_x, -top),
        (-to_end, -top),
        (-to_end, bot),
    )])
    sk.isComputeDeferred = False
    body = extrude(comp, biggest_profile(sk), NEWBODY,
                   distance="%g mm" % V3_END_T).bodies.item(0)
    body.name = "end_fitting"

    def slot(name, cx, cy, w, h):
        sk = new_sketch(comp, name)
        polygon(sk, [(cx - w / 2.0, cy - h / 2.0), (cx + w / 2.0, cy - h / 2.0),
                     (cx + w / 2.0, cy + h / 2.0), (cx - w / 2.0, cy + h / 2.0)])
        sk.isComputeDeferred = False
        extrude(comp, biggest_profile(sk), CUT, through=POS_ALL, participants=[body])

    slot("yoke leg", 0.0, top + V3_END_RISE, V3_END_SLOT, V3_END_SLOT_H)
    slot("elastic", fx(tail_x + V3_END_TAIL / 2.5), 0.0, V3_END_SLOT_H, V3_END_SLOT)

    sk = new_sketch(comp, "bolt holes")
    for dv in (+HOLE_V / 2.0, -HOLE_V / 2.0):
        dim_diameter(sk, circle(sk, 0.0, dv, HOLE_D / 2.0), "HOLE_D")
    sk.isComputeDeferred = False
    extrude(comp, all_profiles(sk), CUT, through=POS_ALL, participants=[body])
    return body


def build_arm(comp, spec, flip):
    """A flat planar arm.  +Z is the OUTWARD face; the skin side stays on Z=0."""
    sgn = -1.0 if flip else 1.0
    pts = [(x, y * sgn) for (x, y) in spec["pts"]]
    halfw = spec["halfw"]
    tip = pts[-1]
    sched, _spring_s, strain_s = spring_plan(spec)

    sk = new_sketch(comp, "ribbon")
    polygon(sk, ribbon(pts, halfw))
    sk.isComputeDeferred = False
    body = extrude(comp, biggest_profile(sk), NEWBODY, distance="PLATE_T").bodies.item(0)
    body.name = comp.name

    names = {PAD_T: "pad", BEND_T: "bend zone"}
    exprs = {PAD_T: "PAD_T", BEND_T: "BEND_T", PLATE_T: "PLATE_T"}
    for i, (s0, s1, thick, inset) in enumerate(sched):
        if thick <= PLATE_T:
            continue
        cp, cw = slice_centreline(pts, halfw, s0 - 0.2, s1 + 0.2, inset)
        if len(cp) < 2:
            continue
        sk = new_sketch(comp, "%s %d" % (names.get(thick, "region"), i))
        polygon(sk, ribbon(cp, cw))
        sk.isComputeDeferred = False
        extrude(comp, biggest_profile(sk), JOIN, distance=exprs.get(thick, "%g mm" % thick))

    a, b = slot_ends(spec)
    a = (a[0], a[1] * sgn)
    b = (b[0], b[1] * sgn)
    sk = new_sketch(comp, "snap land")
    slot_sketch(sk, a, b, land_radius())
    sk.isComputeDeferred = False
    extrude(comp, all_profiles(sk), JOIN, distance="LAND_T")

    # snap hole, M3 clamp pair and the strain-relief hole: one sketch, one cut
    s = cumulative_s(pts)
    (sx, sy), _ = sample_at(pts, halfw, s, strain_s)
    sk = new_sketch(comp, "bores")
    slot_sketch(sk, a, b, SNAP_HOLE_D / 2.0)
    reach = HOLE_V / 2.0 + CLAMP_SLOT / 2.0
    slot_sketch(sk, (-reach, 0.0), (+reach, 0.0), HOLE_D / 2.0)
    strain = circle(sk, sx, sy, STRAIN_D / 2.0)
    sk.isComputeDeferred = False
    dim_diameter(sk, strain, "STRAIN_D")
    extrude(comp, all_profiles(sk), CUT, through=POS_ALL, participants=[body])
    return body


def build_cable_clip(comp):
    """Bonds an electrode lead down to the band.  Mirrors headband.py.

    The tunnel size was right first time; the walls around it were not.  Every
    dimension here is derived from CLIP_BORE_W and CLIP_WALL rather than typed,
    which is what keeps the shell clear of the lower bolt hole.
    """
    half = CLIP_BORE_W / 2.0 + CLIP_WALL
    floor_t = 2.0
    roof_z = floor_t + CLIP_BORE_H + CLIP_ROOF_TAPER
    p_top = HOLE_V / 2.0 + HOLE_D / 2.0 + 2.0
    p_bot = CLIP_Y + half - 3.0

    sk = new_sketch(comp, "plate")
    polygon(sk, [(-7, p_bot), (7, p_bot), (7, p_top), (-7, p_top)])
    sk.isComputeDeferred = False
    body = extrude(comp, biggest_profile(sk), NEWBODY,
                   distance="%g mm" % floor_t).bodies.item(0)
    body.name = "cable_clip"

    sk = new_sketch(comp, "tunnel shell")
    polygon(sk, [(-7, CLIP_Y - half), (7, CLIP_Y - half),
                 (7, CLIP_Y + half), (-7, CLIP_Y + half)])
    sk.isComputeDeferred = False
    extrude(comp, biggest_profile(sk), JOIN,
            distance="%g mm" % (roof_z + CLIP_WALL))

    # Bore cross-section in the YZ plane: straight sides to CLIP_BORE_H, then
    # 45 deg in to a short flat top, so the roof bridges without support.
    # Cut with an explicit start offset, never a symmetric extent - a
    # symmetric cut only removes material on one side of the sketch plane.
    w, t = CLIP_BORE_W / 2.0, CLIP_ROOF_TAPER
    sk = new_sketch(comp, "lead tunnel", comp.yZConstructionPlane)
    polygon(sk, [yz_point(sk, y, z) for (y, z) in (
        (CLIP_Y - w, floor_t),
        (CLIP_Y + w, floor_t),
        (CLIP_Y + w, floor_t + CLIP_BORE_H),
        (CLIP_Y + w - t, roof_z),
        (CLIP_Y - w + t, roof_z),
        (CLIP_Y - w, floor_t + CLIP_BORE_H),
    )])
    sk.isComputeDeferred = False
    ei = comp.features.extrudeFeatures.createInput(biggest_profile(sk), CUT)
    # Two explicit sides, not setSymmetricExtent: a symmetric CUT only removes
    # material on one side of the sketch plane.  9 mm each way clears the
    # clip's own 14 mm width, so the tunnel is open at both ends.
    ei.setTwoSidesExtent(
        adsk.fusion.DistanceExtentDefinition.create(vs("9 mm")),
        adsk.fusion.DistanceExtentDefinition.create(vs("9 mm")),
    )
    ei.participantBodies = [body]
    comp.features.extrudeFeatures.add(ei)

    sk = new_sketch(comp, "bolt holes")
    for dv in (+HOLE_V / 2.0, -HOLE_V / 2.0):
        dim_diameter(sk, circle(sk, 0.0, dv, HOLE_D / 2.0), "HOLE_D")
    sk.isComputeDeferred = False
    extrude(comp, all_profiles(sk), CUT, through=POS_ALL, participants=[body])
    return body


def build_yoke_bracket(comp):
    """Anchors the v3 crown strap to the band.  Mirrors headband.py.

    Same frame as the cable clip: +x along the band, +y up - so the band's top
    edge is at +BAND_H/2 - and +z outward.  Flat, not curved to the band:
    flattening a 28 mm chord is in-plane bending, the direction the band is
    deliberately limp in, so the band conforms to the bracket.
    """
    top = BAND_H / 2.0 + YOKE_RISE + YOKE_SLOT_H / 2.0 + YOKE_BAR
    bot = -(HOLE_V / 2.0 + HOLE_D / 2.0 + 2.0)
    half = YOKE_W / 2.0
    slot_y = BAND_H / 2.0 + YOKE_RISE
    sw, sh = YOKE_SLOT_W / 2.0, YOKE_SLOT_H / 2.0

    sk = new_sketch(comp, "plate")
    polygon(sk, [(-half, bot), (half, bot), (half, top), (-half, top)])
    sk.isComputeDeferred = False
    body = extrude(comp, biggest_profile(sk), NEWBODY,
                   distance="%g mm" % YOKE_T).bodies.item(0)
    body.name = "yoke_bracket"

    sk = new_sketch(comp, "webbing slot")
    polygon(sk, [(-sw, slot_y - sh), (sw, slot_y - sh),
                 (sw, slot_y + sh), (-sw, slot_y + sh)])
    sk.isComputeDeferred = False
    extrude(comp, biggest_profile(sk), CUT, through=POS_ALL, participants=[body])

    sk = new_sketch(comp, "bolt holes")
    for dv in (+HOLE_V / 2.0, -HOLE_V / 2.0):
        dim_diameter(sk, circle(sk, 0.0, dv, HOLE_D / 2.0), "HOLE_D")
    sk.isComputeDeferred = False
    extrude(comp, all_profiles(sk), CUT, through=POS_ALL, participants=[body])
    return body


def build_test_fit(comp):
    """A 6-up coupon for the snap, two rows of three.  Mirrors headband.py.

    Each pad is counted in raised dots on a tag, 1-2-3, so you can tell them
    apart afterwards.  The old cup coupon could not be read: three identical
    discs, symmetric end to end, 0.1 mm apart.

    Order matters.  Row A's bar is the NEW body; row B's bar and the spine go
    in together, because the spine is the only thing touching row A - a JOIN
    extrude that intersects nothing lands as a second body instead.
    """
    PITCH, ROW = 20.0, 22.0

    def rect(sk, cx, cy, w, h):
        polygon(sk, [(cx - w / 2.0, cy - h / 2.0), (cx + w / 2.0, cy - h / 2.0),
                     (cx + w / 2.0, cy + h / 2.0), (cx - w / 2.0, cy + h / 2.0)])

    sk = new_sketch(comp, "row A bar")
    rect(sk, PITCH, 0.0, 2 * PITCH + 10, 5)
    sk.isComputeDeferred = False
    body = extrude(comp, biggest_profile(sk), NEWBODY,
                   distance="PLATE_T").bodies.item(0)
    body.name = "test_fit"

    sk = new_sketch(comp, "row B bar and spine")
    rect(sk, PITCH, -ROW, 2 * PITCH + 10, 5)
    rect(sk, PITCH, -ROW / 2.0 - 1.0, 6, ROW)
    sk.isComputeDeferred = False
    extrude(comp, all_profiles(sk), JOIN, distance="PLATE_T")

    # row A varies the HOLE at the nominal land; row B varies the LAND at the
    # nominal hole.  Row B is the one that decides it.
    for row, (vals, is_hole) in enumerate(((TEST_HOLES, True), (TEST_LANDS, False))):
        y = -row * ROW
        for i, v in enumerate(vals):
            t = LAND_T if is_hole else v
            sk = new_sketch(comp, "pad %d-%d" % (row, i))
            circle(sk, i * PITCH, y, TIP_R)
            sk.isComputeDeferred = False
            extrude(comp, biggest_profile(sk), JOIN, distance="%g mm" % t)

            sk = new_sketch(comp, "tag %d-%d" % (row, i))
            rect(sk, i * PITCH, y - 9.0, 10, 8)
            sk.isComputeDeferred = False
            extrude(comp, biggest_profile(sk), JOIN, distance="PLATE_T")

            sk = new_sketch(comp, "dots %d-%d" % (row, i))
            for k in range(i + 1):
                circle(sk, i * PITCH - i + k * 2.0, y - 9.5, 0.7)
            sk.isComputeDeferred = False
            extrude(comp, all_profiles(sk), JOIN,
                    distance="%g mm" % (PLATE_T + 0.6))

    # Holes LAST, after every pad and bar is joined - otherwise the bar floors
    # the bottom 0.8 mm of each hole and the stud cannot pass.
    sk = new_sketch(comp, "snap holes")
    for i, d in enumerate(TEST_HOLES):
        circle(sk, i * PITCH, 0.0, d / 2.0)
    for i in range(3):
        circle(sk, i * PITCH, -ROW, SNAP_HOLE_D / 2.0)
    sk.isComputeDeferred = False
    extrude(comp, all_profiles(sk), CUT, through=POS_ALL, participants=[body])
    return body


# ===========================================================================
# Placement
# ===========================================================================


def band_transform():
    """Identity: the band is modelled at BAND_Z, not moved there.  See
    build_band() for why."""
    return adsk.core.Matrix3D.create()


def arm_transform(spec, side):
    """Hang a flat arm off the band's outer face.

    local +u (x) -> straight down          = (0, 0, -1)
    local +v (y) -> n_hat x (-z_hat)       = (-ny, nx, 0)
    local +z     -> outward normal         = (nx, ny, 0)
    """
    th = spec["theta"] * side
    px, py = ellipse_point(th)
    nx, ny = ellipse_normal(th)
    m = adsk.core.Matrix3D.create()
    m.setWithCoordinateSystem(
        p3(px + nx * BAND_T, py + ny * BAND_T, BAND_Z),
        adsk.core.Vector3D.create(0, 0, -1),
        adsk.core.Vector3D.create(-ny, nx, 0),
        adsk.core.Vector3D.create(nx, ny, 0),
    )
    return m


def yoke_anchor_arc():
    """Arc position for the yoke bracket, and what it fouls there.

    The bracket is YOKE_W wide, so its half-width is 14 mm - not PAD_HALF_V.
    Getting that wrong is what made station 12 look universally clear when it
    is only clear up to about a 57.5 cm head.

    On the short v3 band there is NO position both on the band and clear of
    pod_forehead and arm_rim, so the bracket is pushed to the band's end and
    the fouls are reported.  That is the model showing you why the v3 plan
    puts the yoke leg on the END FITTING instead of a station of its own.
    """
    half = YOKE_W / 2.0
    end = arc_length(0.0, BAND_SWEEP)
    arc = min(YOKE_STATION * HOLE_PITCH, end - half)
    fouls = []
    for nm, sp in ARMS.items():
        a = arc_length(0.0, sp["theta"])
        lo, hi = a - PAD_HALF_V, a + PAD_HALF_V
        if not (arc + half <= lo or arc - half >= hi):
            fouls.append("%s by %.1f mm" % (nm, min(arc + half, hi) - max(arc - half, lo)))
    return arc, fouls


def bracket_transform(theta, side):
    """Put a clip-frame part flat on the band's outer face.

    local +x (along the band) -> n_hat x (-z_hat)
    local +y (up)             -> (0, 0, 1)
    local +z (outward)        -> n_hat

    The part is symmetric about its own x = 0, so the SAME frame serves both
    sides - negating x here would make the triad left-handed for nothing.
    """
    th = theta * side
    px, py = ellipse_point(th)
    nx, ny = ellipse_normal(th)
    m = adsk.core.Matrix3D.create()
    m.setWithCoordinateSystem(
        p3(px + nx * BAND_T, py + ny * BAND_T, BAND_Z),
        adsk.core.Vector3D.create(-ny, nx, 0),
        adsk.core.Vector3D.create(0, 0, 1),
        adsk.core.Vector3D.create(nx, ny, 0),
    )
    return m


def offset_transform(x_mm, y_mm):
    m = adsk.core.Matrix3D.create()
    m.translation = adsk.core.Vector3D.create(x_mm * MM, y_mm * MM, 0)
    return m


def place(occ, matrix):
    try:
        occ.transform2 = matrix
    except Exception:  # older API
        occ.transform = matrix


# ===========================================================================
# Staged entry points
#
# Each stage is a separate short call, because the MCP bridge gives up on a
# long one.  Order: new -> band -> arm:<name>:<R|L> (six of them) -> extras.
# ===========================================================================


def owned_names():
    """The components this script builds, and therefore may replace."""
    names = {"band", "cable_clip", "test_fit", "yoke_bracket_R", "yoke_bracket_L"}
    for n in ARMS:
        for suffix in (("R",) if ARMS[n].get("single") else ("R", "L")):
            names.add(comp_name(n, suffix))
    return names


def find_doc(app):
    """The marked build document, wherever it is in the open set.

    With TARGET_DOC set that document wins outright.  Otherwise a stale
    unsaved build sitting earlier in the open set shadows it, and the stages
    quietly operate on the wrong design.
    """
    if TARGET_DOC:
        for i in range(app.documents.count):
            doc = app.documents.item(i)
            if doc.name != TARGET_DOC:
                continue
            try:
                design = doc.design
            except Exception:
                design = None
            if design is not None:
                return doc, design
    for i in range(app.documents.count):
        doc = app.documents.item(i)
        try:
            design = doc.design
        except Exception:
            continue
        if design and design.attributes.itemByName(MARKER_GROUP, MARKER_NAME):
            return doc, design
    return None, None


def require_design(app):
    doc, design = find_doc(app)
    if design is None:
        raise RuntimeError("no marked build document - run stage 'new' first")
    if app.activeDocument is not doc:
        doc.activate()
    return doc, design


def stage_new(app):
    """Fresh design, marked and parameterised.  Nothing else touched."""
    try:
        with open(LOG_PATH, "w") as fh:
            fh.write("")
    except Exception:
        pass

    # Drop a previous marked build, and any empty unsaved design this script
    # left behind.  Never touches a saved document.
    for i in range(app.documents.count - 1, -1, -1) if not TARGET_DOC else ():
        doc = app.documents.item(i)
        if doc.isSaved:
            continue
        try:
            design = doc.design
            marked = bool(design.attributes.itemByName(MARKER_GROUP, MARKER_NAME))
            empty = (design.timeline.count == 0
                     and design.rootComponent.occurrences.count == 0
                     and design.rootComponent.bRepBodies.count == 0)
        except Exception:
            continue
        if marked or empty:
            log("closing stale unsaved document '%s'" % doc.name)
            try:
                # Fusion refuses to close the ACTIVE document from a script
                # ("failed to find product"), so step off it first.
                if app.activeDocument is doc:
                    for j in range(app.documents.count):
                        other = app.documents.item(j)
                        if other is not doc:
                            other.activate()
                            break
                doc.close(False)
            except Exception as exc:
                log("  could not close it (%s) - unmarking it instead, so the"
                    " new build is still found" % exc)
                try:
                    attr = doc.design.attributes.itemByName(
                        MARKER_GROUP, MARKER_NAME)
                    if attr:
                        attr.deleteMe()
                except Exception:
                    pass

    if TARGET_DOC:
        doc = None
        for i in range(app.documents.count):
            if app.documents.item(i).name == TARGET_DOC:
                doc = app.documents.item(i)
                break
        if doc is None:
            raise RuntimeError(
                "TARGET_DOC %r is not open - open it in Fusion first" % TARGET_DOC)
        doc.activate()
        design = adsk.fusion.Design.cast(app.activeProduct)
        log("rebuilding into '%s' (was %d components, %d features, %d params)"
            % (doc.name, design.rootComponent.occurrences.count,
               design.timeline.count, design.userParameters.count))
        mine, root = owned_names(), design.rootComponent
        kept = []
        for i in range(root.occurrences.count - 1, -1, -1):
            occ = root.occurrences.item(i)
            if occ.component.name in mine:
                occ.deleteMe()
            else:
                kept.append(occ.component.name)
        for name in kept:
            log("  left alone (not ours): %s" % name)
        log("  cleared, %d features left" % design.timeline.count)
    else:
        doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        log("created document, designType=%s" % design.designType)

    # NOT setting designType: switching it pops a modal that deadlocks a
    # scripted session.  Report it instead and let the user convert by hand.
    if design.designType != adsk.fusion.DesignTypes.ParametricDesignType:
        log("WARNING design is direct-modelling, not parametric - there will "
            "be no timeline.  Fusion preference 'Design History' decides this.")

    design.attributes.add(MARKER_GROUP, MARKER_NAME, "1")
    try:
        design.fusionUnitsManager.distanceDisplayUnits = (
            adsk.fusion.DistanceUnits.MillimeterDistanceUnits
        )
    except Exception as exc:
        log("units: %s" % exc)
    if not TARGET_DOC:
        try:
            design.rootComponent.name = DOC_ROOT_NAME
        except Exception as exc:
            log("root rename (expected until saved): %s" % exc)

    added = updated = 0
    for name, value, units, comment in PARAMS:
        p = design.userParameters.itemByName(name)
        if p is None:
            design.userParameters.add(name, vs(value), units, comment)
            added += 1
        else:
            if p.expression != value:
                p.expression = value
                updated += 1
            p.comment = comment
    log("stage new OK: %d user parameters (%d added, %d re-valued)"
        % (design.userParameters.count, added, updated))


def existing(design, name):
    """The occurrence of a component already built, if any.

    Stages are resumable: a timed-out run can simply be repeated and the parts
    already in the document are left alone instead of being duplicated.
    """
    root = design.rootComponent
    for i in range(root.occurrences.count):
        occ = root.occurrences.item(i)
        if occ.component.name == name:
            return occ
    return None


def component(design, name):
    root = design.rootComponent
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    occ.component.name = name
    return occ


def stage_band(app):
    _doc, design = require_design(app)
    if existing(design, "band"):
        log("band already present, skipping")
        return
    occ = component(design, "band")
    log("band component created")
    _body, stations = build_band(occ.component)
    log("band solid done, %d hole pairs" % len(stations))
    log("stage band OK: features=%d" % design.timeline.count)


def comp_name(name, suffix):
    """A single arm (BIAS) carries no R/L suffix - there is only one."""
    return name if ARMS[name].get("single") else "%s_%s" % (name, suffix)


def stage_arm(app, name, suffix):
    _doc, design = require_design(app)
    spec = ARMS[name]
    side = +1 if suffix == "R" else -1
    cn = comp_name(name, suffix)
    if existing(design, cn):
        log("arm %s already present, skipping" % cn)
        return
    occ = component(design, cn)
    build_arm(occ.component, spec, flip=(side < 0))
    log("stage arm %s OK: features=%d" % (cn, design.timeline.count))


def stage_extras(app):
    _doc, design = require_design(app)
    if not existing(design, "cable_clip"):
        occ = component(design, "cable_clip")
        build_cable_clip(occ.component)
        log("cable_clip OK")
    if not existing(design, "test_fit"):
        occ = component(design, "test_fit")
        build_test_fit(occ.component)
        log("test_fit OK")
    for suffix in ("R", "L"):
        name = "yoke_bracket_%s" % suffix
        if not existing(design, name):
            occ = component(design, name)
            build_yoke_bracket(occ.component)
            log("%s OK" % name)

    try:
        app.activeViewport.fit()
    except Exception:
        pass
    log("stage extras OK: features=%d" % design.timeline.count)


def stage_place(app):
    """Move every component into head-frame position, then snapshot.

    This runs LAST and all at once on purpose.  A parametric design treats an
    occurrence move as a pending position change, and the next feature that
    forces a recompute throws it away again - so placing each part as it was
    built left everything stacked at the origin.
    """
    _doc, design = require_design(app)

    def put(name, matrix):
        occ = existing(design, name)
        if occ is None:
            log("  MISSING component %s" % name)
            return
        place(occ, matrix)

    # band deliberately not placed - it is modelled at height already
    for name, spec in ARMS.items():
        put(comp_name(name, "R"), arm_transform(spec, +1))
        if not spec.get("single"):
            put(comp_name(name, "L"), arm_transform(spec, -1))
    put("cable_clip", offset_transform(-70, -170))
    put("test_fit", offset_transform(-20, -210))
    arc, fouls = yoke_anchor_arc()
    yth = theta_at_arc(arc, 0.0, +1.0)
    if fouls:
        msg = ("yoke bracket at %.0f mm of arc fouls %s - on this band it has "
               "to share the end fitting" % (arc, ", ".join(fouls)))
        WARNINGS.append(msg)
        log("  WARNING " + msg)
    put("yoke_bracket_R", bracket_transform(yth, +1))
    put("yoke_bracket_L", bracket_transform(yth, -1))
    # End fittings sit at the LONG v3 band's end.  The short band takes the
    # same part at the same V3_EDGE + V3_SLOT_INSET offset from its own end -
    # only this placement differs, so one position is shown, not two.
    v3_plates, _v3_end = v3_plan(True)
    eth = theta_at_arc(v3_plates[-1][1] - V3_SLOT_INSET, 0.0, +1.0)
    put("end_fitting_R", bracket_transform(eth, +1))
    put("end_fitting_L", bracket_transform(eth, -1))

    if design.snapshots.hasPendingSnapshot:
        design.snapshots.add()
        log("position snapshot captured")
    else:
        log("WARNING nothing pending to snapshot - check the transforms below")

    root = design.rootComponent
    for i in range(root.occurrences.count):
        occ = root.occurrences.item(i)
        t = occ.transform2.translation
        log("  %-16s origin (%7.1f %7.1f %7.1f) mm"
            % (occ.component.name, t.x * 10, t.y * 10, t.z * 10))
    try:
        app.activeViewport.fit()
    except Exception:
        pass


def report(app):
    _doc, design = require_design(app)
    root = design.rootComponent
    circ_inner = arc_length(-BAND_SWEEP, BAND_SWEEP)
    full = arc_length(-180.0, 180.0)
    arc, fouls = yoke_anchor_arc()
    log("Tarot Crown headband - Fusion build")
    log("  band variant        %s  (+-%.1f deg)" % (BAND_VARIANT, BAND_SWEEP))
    log("  yoke anchor         %.0f mm of arc%s"
        % (arc, "" if not fouls else "  FOULS " + ", ".join(fouls)))
    log("  user parameters     %d" % design.userParameters.count)
    log("  timeline features   %d" % design.timeline.count)
    log("  printed band arc    %.0f mm of a %.0f mm head" % (circ_inner, full))
    log("  elastic spans       %.0f mm at rest" % (full - circ_inner))
    for i in range(root.occurrences.count):
        comp = root.occurrences.item(i).component
        bodies = comp.bRepBodies
        vol = sum(b.volume for b in bodies)
        log("    %-16s %d body  %7.2f cm3  valid=%s"
            % (comp.name, bodies.count, vol,
               all(b.isValid for b in bodies) if bodies.count else "-"))
    bad = []
    for i in range(design.timeline.count):
        item = design.timeline.item(i)
        if item.healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState:
            bad.append("%s: %s" % (item.name, item.errorOrWarningMessage))
    log("  unhealthy features  %d" % len(bad))
    for line in bad[:12]:
        log("    " + line)
    log("  warnings            %d" % len(WARNINGS))
    for line in WARNINGS[:12]:
        log("    " + line)


def stl_bbox_mm(path, budget=40000):
    """The bounding box the STL file itself describes, in its own units.

    An STL carries no units, so Fusion has to be told; get that wrong and
    everything arrives ten times over and still looks plausible on screen.
    Comparing Fusion's result with the file's own numbers catches that, and
    unlike a pinned size it stays true when the part changes.

    Large meshes are sampled - `budget` triangles is far more than a 10x
    error needs, and the comparison is a ratio for that reason.
    """
    with open(path, "rb") as fh:
        fh.read(80)
        n = struct.unpack("<I", fh.read(4))[0]
        if n == 0:
            raise RuntimeError("%s has no triangles" % path)
        step = max(1, n // budget)
        lo = [1e30, 1e30, 1e30]
        hi = [-1e30, -1e30, -1e30]
        for i in range(0, n, step):
            fh.seek(84 + i * 50)
            d = struct.unpack("<12fH", fh.read(50))
            for k in (3, 6, 9):
                for a in range(3):
                    c = d[k + a]
                    if c < lo[a]:
                        lo[a] = c
                    if c > hi[a]:
                        hi[a] = c
    return tuple(hi[a] - lo[a] for a in range(3))


# ===========================================================================
# v4 BAND, as NATIVE Fusion solids
# ===========================================================================
# Everything above is v3 and reads the v3 PARAMETERS block. This reads
# stl/v4_params.json, which headband.py writes on every run. The geometry is
# derived twice whichever way round - but the NUMBERS cannot drift, and
# drifting quietly is how a second derivation goes wrong.

_V4 = None


def v4():
    global _V4
    if _V4 is None:
        path = os.path.join(MESH_DIR, "v4_params.json")
        if not os.path.exists(path):
            raise RuntimeError("%s missing - run headband.py" % path)
        with open(path) as fh:
            _V4 = json.load(fh)
        if (abs(_V4["HEAD_A"] - HEAD_A) > 1e-9
                or abs(_V4["HEAD_B"] - HEAD_B) > 1e-9):
            raise RuntimeError(
                "head ellipse differs: here %g x %g, v4 says %g x %g"
                % (HEAD_A, HEAD_B, _V4["HEAD_A"], _V4["HEAD_B"]))
    return _V4


def _plane_at_z(comp, z_mm, name):
    if abs(z_mm) < 1e-9:
        return comp.xYConstructionPlane
    pi = comp.constructionPlanes.createInput()
    pi.setByOffset(comp.xYConstructionPlane, vs("%g mm" % z_mm))
    cp = comp.constructionPlanes.add(pi)
    cp.name = name
    return cp


def z_extrude(comp, sk, op, z0, dz, participants=None):
    ei = comp.features.extrudeFeatures.createInput(all_profiles(sk), op)
    ei.startExtent = adsk.fusion.OffsetStartDefinition.create(
        vs("%g mm" % z0))
    ei.setDistanceExtent(False, vs("%g mm" % dz))
    if participants:
        ei.participantBodies = participants
    return comp.features.extrudeFeatures.add(ei)


def v4_ring(sk, t0, t1, din=0.0, dout=0.0):
    """Plan annulus segment, at v4's BAND_T."""
    bt = v4()["BAND_T"]
    n = max(8, int(abs(t1 - t0) * 2))
    inner, outer = [], []
    for i in range(n + 1):
        th = t0 + (t1 - t0) * i / n
        px, py = ellipse_point(th)
        nx, ny = ellipse_normal(th)
        inner.append((px - nx * din, py - ny * din))
        outer.append((px + nx * (bt + dout), py + ny * (bt + dout)))
    polygon(sk, outer + inner[::-1])


def v4_sweep(comp, t0, t1, height, thick, z_centre=0.0, r_shift=0.0, n=60,
             op=None, participants=None, name="bar"):
    """headband.py's swept_bar, in the Fusion API - but SQUARE in section.

    build123d rounds the profile; this does not, and rounds every long edge
    in one 3D fillet pass at the end instead. Same part, and it is the only
    order that works here: a sweep along a spline gives ONE face per side,
    so each long edge is a single curve that a fillet can take. Extruding a
    sampled ring_polygon instead would leave the top arris as some hundreds
    of 0.7 mm segments, which no fillet will touch.
    """
    bt = v4()["BAND_T"]
    pts = []
    for i in range(n + 1):
        th = t0 + (t1 - t0) * i / n
        px, py = ellipse_point(th)
        nx, ny = ellipse_normal(th)
        pts.append((px + nx * bt / 2.0, py + ny * bt / 2.0))

    psk = new_sketch(comp, "%s path" % name,
                     _plane_at_z(comp, z_centre, "%s z" % name))
    coll = adsk.core.ObjectCollection.create()
    for (x, y) in pts:
        coll.add(p3(x, y))
    spline = psk.sketchCurves.sketchFittedSplines.add(coll)
    psk.isComputeDeferred = False

    cpi = comp.constructionPlanes.createInput()
    cpi.setByDistanceOnPath(spline, adsk.core.ValueInput.createByReal(0.0))
    pplane = comp.constructionPlanes.add(cpi)
    pplane.name = "%s section" % name

    # The profile plane's own axes are whatever Fusion picked, so place the
    # rectangle in MODEL space and map it in - the same trap yz_point exists
    # for, and a transposed profile sweeps a plausible wrong shape.
    sk = comp.sketches.add(pplane)
    sk.name = "%s profile" % name
    sk.isComputeDeferred = True
    nx, ny = ellipse_normal(t0)
    cx = pts[0][0] - nx * r_shift
    cy = pts[0][1] - ny * r_shift
    hh, ht = height / 2.0, thick / 2.0
    corners = []
    for sh, st in ((+1, +1), (+1, -1), (-1, -1), (-1, +1)):
        corners.append(sk.modelToSketchSpace(adsk.core.Point3D.create(
            (cx + nx * ht * st) * MM, (cy + ny * ht * st) * MM,
            (z_centre + hh * sh) * MM)))
    lines = sk.sketchCurves.sketchLines
    first = lines.addByTwoPoints(corners[0], corners[1])
    prev = first
    for c in corners[2:]:
        prev = lines.addByTwoPoints(prev.endSketchPoint, c)
    lines.addByTwoPoints(prev.endSketchPoint, first.startSketchPoint)
    sk.isComputeDeferred = False

    si = comp.features.sweepFeatures.createInput(
        biggest_profile(sk), comp.features.createPath(spline, False),
        op or NEWBODY)
    try:
        si.orientation = (
            adsk.fusion.SweepOrientationTypes.PerpendicularOrientationType)
    except Exception as exc:
        log("  sweep orientation: %s" % exc)
    if participants:
        si.participantBodies = participants
    return comp.features.sweepFeatures.add(si)


def join_into(comp, target_name, tools, label=""):
    """Merge `tools` into the body called `target_name`.

    NOT join-on-create. Setting a sweep or extrude to JoinFeatureOperation
    with participantBodies leaves every tool standing as its own body here,
    and the target then loses its name to one of them - the first run of
    this builder ended up with 39 bodies and no band. A combine is what the
    v3 M3 rail already uses and it merges properly.
    """
    target = comp.bRepBodies.itemByName(target_name)
    if target is None:
        raise RuntimeError("join_into: no body called %r" % target_name)
    coll = adsk.core.ObjectCollection.create()
    for b in tools:
        if b is not None and b.isValid and b is not target:
            coll.add(b)
    if coll.count == 0:
        log("  %-16s nothing to join" % label)
        return None
    ci = comp.features.combineFeatures.createInput(target, coll)
    ci.operation = JOIN
    ci.isKeepToolBodies = False
    f = comp.features.combineFeatures.add(ci)
    if label:
        f.name = label
    return f


def _radial_pick(z, length, tol=0.08, signed=False):
    """A step corner: a short edge across the wall at a known height."""
    def pick(e):
        bb = e.boundingBox
        zc = (bb.minPoint.z + bb.maxPoint.z) / 2.0 / MM
        hit = (abs(zc - z) < tol) if signed else (abs(abs(zc) - abs(z)) < tol)
        return hit and abs(e.length / MM - length) < 0.35
    return pick


def _arris_pick(sign):
    """A long horizontal edge clear of the slot: what you see and feel.

    The |z| > 4.5 test is not cosmetic - the rail slot's edges sit at +-1.6
    and the nut lane's at +-2.9, and the nut bears on 1.3 mm of ledge
    between them that a 1 mm round would eat.
    """
    def pick(e):
        bb = e.boundingBox
        zc = (bb.minPoint.z + bb.maxPoint.z) / 2.0 / MM
        dz = (bb.maxPoint.z - bb.minPoint.z) / MM
        return (dz < 0.1 and e.length / MM > 8.0 and abs(zc) > 4.5
                and (zc > 0) == (sign > 0))
    return pick


def soften_f(comp, body, pick, radius, label):
    """Fillet whatever `pick` selects. Advisory - a sharp edge still prints."""
    edges = adsk.core.ObjectCollection.create()
    for i in range(body.edges.count):
        e = body.edges.item(i)
        try:
            if pick(e):
                edges.add(e)
        except Exception:
            pass
    if edges.count == 0:
        log("  %-16s nothing matched" % label)
        return 0
    why = "?"
    for r in (radius, radius * 0.66, radius * 0.4, radius * 0.25):
        try:
            fi = comp.features.filletFeatures.createInput()
            fi.isRollingBallCorner = True
            fi.addConstantRadiusEdgeSet(edges, vs("%g mm" % r), True)
            comp.features.filletFeatures.add(fi)
            log("  %-16s %d edges at r%.2f" % (label, edges.count, r))
            return edges.count
        except Exception as exc:
            why = (str(exc).strip().splitlines() or ["?"])[0][:70]
    log("  %-16s %d edges, none took (%s)" % (label, edges.count, why))
    WARNINGS.append("%s: %d edges took no radius" % (label, edges.count))
    return -1


def build_band_v4(comp, tag="long"):
    """The v4 band as a native solid. Mirrors headband.py's build_band_v3.

    Order matters and is not the generator's: everything is swept or cut
    SQUARE first and every long edge is rounded in one pass near the end,
    then the silicone lips go on. Rounding the lips is exactly what must not
    happen - _arris_pick takes any long edge with |z| > 4.5, and an 0.8 mm
    lip rounded at r1.0 simply vanishes.
    """
    P = v4()
    band = P["bands"][tag]
    plates = [tuple(p) for p in band["plates"]]
    end_s = band["end_s"]
    BH, BT = P["BAND_H"], P["BAND_T"]
    top = BH / 2.0
    end_t = theta_at_arc(end_s, 0.0, +1.0)
    name = "band_v4_%s_solid" % tag

    def body():
        return comp.bRepBodies.itemByName(name)

    def vol():
        b = body()
        return b.volume if b else float("nan")

    sw = v4_sweep(comp, -end_t, end_t, BH, BT, name="blank")
    sw.bodies.item(0).name = name
    log("  blank            %.3f cm3" % vol())

    # Arches. Cut from a full-height blank rather than joining plates to a
    # spine: plate and spine share their inner and outer faces exactly, and
    # joining across coincident faces is what ASM refuses.
    rise = (BH - P["V3_NECK"]) / 2.0
    for i in range(len(plates) - 1):
        a = theta_at_arc(plates[i][1], 0.0, +1.0)
        b = theta_at_arc(plates[i + 1][0], 0.0, +1.0)
        sk = new_sketch(comp, "arch %d" % i)
        v4_ring(sk, a, b, 1.0, 1.0)
        v4_ring(sk, -b, -a, 1.0, 1.0)
        sk.isComputeDeferred = False
        z_extrude(comp, sk, CUT, -top, rise, participants=[body()])
        z_extrude(comp, sk, CUT, top - rise, rise, participants=[body()])
    log("  arches           %.3f cm3" % vol())

    # One rail per plate, with the nut lane over it. The lane is a channel,
    # not a counterbore per station: the square nut SLIDES along it, and
    # that is where the fore-and-aft adjustment lives.
    for lo, hi in plates:
        s0 = lo + P["V3_SLOT_INSET"] if lo > 0 else 0.0
        s1 = hi - P["V3_SLOT_INSET"]
        if s1 - s0 < P["V3_SLOT_W"]:
            continue
        t1 = theta_at_arc(s1, 0.0, +1.0)
        t0 = theta_at_arc(s0, 0.0, +1.0) if s0 > 0 else 0.0
        rail = new_sketch(comp, "rail %.0f" % lo)
        lane = new_sketch(comp, "lane %.0f" % lo)
        for sgn in (+1, -1):
            a, b = sorted((sgn * t0, sgn * t1))
            if abs(b - a) < 1e-6:
                continue
            v4_ring(rail, a, b, 1.0, 1.0)
            v4_ring(lane, a, b, 1.0, -(BT - P["NUT_T"]))
        rail.isComputeDeferred = False
        lane.isComputeDeferred = False
        z_extrude(comp, rail, CUT, -P["V3_SLOT_W"] / 2.0, P["V3_SLOT_W"],
                  participants=[body()])
        z_extrude(comp, lane, CUT, -P["NUT_LANE"] / 2.0, P["NUT_LANE"],
                  participants=[body()])
    log("  rails and lanes  %.3f cm3" % vol())

    if P["CROWN_LUG"]:
        lug_t = theta_at_arc(P["LUG_ARC"] / 2.0, 0.0, +1.0)
        lug_h = P["LUG_RISE"] + P["LUG_SLOT_H"] / 2.0 + P["LUG_BAR"]
        drop = 3.0
        # 0.4 mm thinner than the band on purpose: at full BAND_T its side
        # faces would be coincident with the band's over the whole overlap.
        sw = v4_sweep(comp, -lug_t, lug_t, lug_h + drop, BT - 0.4,
                      z_centre=top + lug_h / 2.0 - drop / 2.0, name="lug")
        join_into(comp, name, [sw.bodies.item(0)], "crown lug")
        slot_t = theta_at_arc(P["LUG_SLOT"] / 2.0, 0.0, +1.0)
        sk = new_sketch(comp, "lug slot")
        v4_ring(sk, -slot_t, slot_t, 1.0, 1.0)
        sk.isComputeDeferred = False
        z_extrude(comp, sk, CUT,
                  top + P["LUG_RISE"] - P["LUG_SLOT_H"] / 2.0,
                  P["LUG_SLOT_H"], participants=[body()])
        log("  crown lug        %.3f cm3" % vol())

    # Elastic anchors: 20 mm webbing needs a 20.5 mm slot and the band is
    # 17 mm tall, so it rises locally. Inset 0.4 for the lug's reason.
    boss_t = theta_at_arc(end_s - P["END_BOSS_ARC"], 0.0, +1.0)
    tools = []
    for sgn in (+1, -1):
        a, b = sorted((sgn * boss_t, sgn * end_t))
        sw = v4_sweep(comp, a, b, P["END_BOSS_H"], BT - 0.4,
                      name="anchor%d" % sgn)
        tools.append(sw.bodies.item(0))
    join_into(comp, name, tools, "anchors")
    smid = end_s - P["END_BOSS_ARC"] / 2.0
    e0 = theta_at_arc(smid - P["V3_END_SLOT_H"] / 2.0, 0.0, +1.0)
    e1 = theta_at_arc(smid + P["V3_END_SLOT_H"] / 2.0, 0.0, +1.0)
    sk = new_sketch(comp, "elastic slots")
    for sgn in (+1, -1):
        a, b = sorted((sgn * e0, sgn * e1))
        v4_ring(sk, a, b, 1.0, 1.0)
    sk.isComputeDeferred = False
    z_extrude(comp, sk, CUT, -P["V3_END_SLOT"] / 2.0, P["V3_END_SLOT"],
              participants=[body()])
    log("  elastic anchors  %.3f cm3  (%d bodies)"
        % (vol(), comp.bRepBodies.count))

    nk = P["V3_NECK"] / 2.0
    soften_f(comp, body(), _radial_pick(nk, BT, signed=True), P["SOFTEN_R"],
             "arch step up")
    soften_f(comp, body(), _radial_pick(-nk, BT, signed=True), P["SOFTEN_R"],
             "arch step down")
    soften_f(comp, body(), _arris_pick(+1), P["ARRIS_R"], "arris +")
    soften_f(comp, body(), _arris_pick(-1), P["ARRIS_R"], "arris -")
    log("  filleted         %.3f cm3" % vol())

    # Lips LAST, and extruded rather than swept. 36 sweeps would be 180
    # timeline entries for 0.6 mm of rail; the lip only shows for the 0.6 mm
    # it stands proud of the skin and the rest is buried in the band, so a
    # sampled ring is invisible here.  Plates only - an arch is 10 mm tall
    # and a 14.7 strip does not fit it.
    lip_out = P["SIL_LIP"] + BT / 2.0 - P["SIL_LIP"]
    sk = new_sketch(comp, "silicone lips")
    count = 0
    for lo, hi in plates:
        s = lo + P["SIL_LUG_END"]
        while s + P["SIL_LUG"] <= hi - P["SIL_LUG_END"]:
            u0 = theta_at_arc(s, 0.0, +1.0)
            u1 = theta_at_arc(s + P["SIL_LUG"], 0.0, +1.0)
            for sgn in (+1, -1):
                a, b = sorted((sgn * u0, sgn * u1))
                if abs(b - a) > 1e-6:
                    v4_ring(sk, a, b, P["SIL_LIP"], lip_out - BT)
                    count += 1
            s += P["SIL_LUG"] + P["SIL_LUG_GAP"]
    sk.isComputeDeferred = False
    half = P["SIL_W"] / 2.0
    tools = []
    for z0 in (half, -half - P["SIL_LIP_H"]):
        ext = z_extrude(comp, sk, NEWBODY, z0, P["SIL_LIP_H"])
        for i in range(ext.bodies.count):
            tools.append(ext.bodies.item(i))
    join_into(comp, name, tools, "silicone lips")
    log("  %d lips x 2      %.3f cm3  (%d bodies in the component)"
        % (count, vol(), comp.bRepBodies.count))

    b = body()
    bb = b.boundingBox
    log("  bbox %.2f x %.2f x %.2f mm, z %.2f..%.2f"
        % ((bb.maxPoint.x - bb.minPoint.x) / MM,
           (bb.maxPoint.y - bb.minPoint.y) / MM,
           (bb.maxPoint.z - bb.minPoint.z) / MM,
           bb.minPoint.z / MM, bb.maxPoint.z / MM))
    return b


def stage_v4_band(app, tag):
    _doc, design = require_design(app)
    cname = "band_v4_%s_solid" % tag
    was = existing(design, cname)
    if was is not None:
        was.deleteMe()
        log("%s: dropped the previous build" % cname)
    occ = component(design, cname)
    build_band_v4(occ.component, tag)
    settle_timeline(design)
    log("stage v4band:%s OK: %d features" % (tag, design.timeline.count))


def stage_mesh(app, name):
    """Import one v4 mesh, replacing any earlier import of the same name.

    One mesh per MCP call: band_v3_long is 591k triangles and a longer call
    can time out, and the log is then still readable.
    """
    _doc, design = require_design(app)
    entry = None
    for item in MESH_SET:
        if item[0] == name:
            entry = item
            break
    if entry is None:
        raise ValueError("unknown mesh %r, expected one of %s"
                         % (name, [m[0] for m in MESH_SET]))
    _n, fname, visible = entry
    path = os.path.join(MESH_DIR, fname)
    if not os.path.exists(path):
        raise RuntimeError("%s is missing - run headband.py to export it" % path)

    was = existing(design, name)
    if was is not None:
        was.deleteMe()
        log("%s: dropped the previous import" % name)
    occ = component(design, name)
    bodies = occ.component.meshBodies.add(
        path, adsk.fusion.MeshUnits.MillimeterMeshUnit)
    if bodies is None or bodies.count == 0:
        raise RuntimeError("%s: the mesh import returned nothing" % name)
    body = bodies.item(0)
    body.name = name

    bb = body.boundingBox
    got = ((bb.maxPoint.x - bb.minPoint.x) / MM,
           (bb.maxPoint.y - bb.minPoint.y) / MM,
           (bb.maxPoint.z - bb.minPoint.z) / MM)
    expect = stl_bbox_mm(path)
    log("%s: %s -> %.1f x %.1f x %.1f mm (file says %.1f x %.1f x %.1f)"
        % (name, fname, got[0], got[1], got[2],
           expect[0], expect[1], expect[2]))
    off = []
    for i in range(3):
        if expect[i] < 0.05:
            continue  # a flat axis: a ratio means nothing
        ratio = got[i] / expect[i]
        if abs(ratio - 1.0) > 0.02:
            off.append("%s x%.3f" % ("xyz"[i], ratio))
    if off:
        raise RuntimeError(
            "%s came in the wrong size (%s) - an STL carries no units, so "
            "check MeshUnits" % (name, ", ".join(off)))
    try:
        occ.isLightBulbOn = bool(visible)
    except Exception as exc:
        log("  visibility: %s" % exc)
    log("stage mesh:%s OK%s" % (name, "" if visible else " (hidden)"))


def stage_meshes(app):
    for item in MESH_SET:
        stage_mesh(app, item[0])


def settle_timeline(design):
    """Nudge the marker across the newest feature so its health state is real.

    meshBodies.add leaves the base feature it just made reporting
    RolledBackFeatureHealthState even with the marker already at the end, and
    it stays that way until the marker actually crosses it.  The body is fine
    - right size, right triangle count, valid - but the document opens with a
    feature flagged for no reason.  Rolling back one step and returning
    clears it.
    """
    tl = design.timeline
    if tl.count < 2:
        return
    try:
        tl.markerPosition = tl.count - 1
        tl.moveToEnd()
    except Exception as exc:
        log("  could not settle the timeline: %s" % exc)
        return
    bad = 0
    for i in range(tl.count):
        it = tl.item(i)
        # 0 healthy, 5 unknown (groups and position snapshots carry no state)
        if it.healthState not in (0, 5):
            bad += 1
            log("  unhealthy: %s (state %d) %s"
                % (it.name, it.healthState, it.errorOrWarningMessage))
    log("  timeline settled: %d features, %d unhealthy" % (tl.count, bad))


def stage_supersede(app):
    """Hide what v4 replaces.  Nothing is deleted - one click brings it back,
    and the parametric history behind it stays intact."""
    _doc, design = require_design(app)
    for name in MESH_SUPERSEDED:
        occ = existing(design, name)
        if occ is None:
            log("  %s: not in this document" % name)
            continue
        try:
            occ.isLightBulbOn = False
            log("  %s: hidden, superseded by the v4 mesh" % name)
        except Exception as exc:
            log("  %s: could not hide it (%s)" % (name, exc))
    settle_timeline(design)
    log("stage supersede OK")


def stage_v3_bands(app):
    """The two v3 bands, in the same document as v1.

    Tapered, slotted, in their true wearing position and switched OFF, so the
    file opens looking exactly as it did.  Turn one on to see where it ends
    against the arms and against the v1 band it would replace.

    Still missing from v3 proper: the end bracket that puts the elastic and
    the yoke leg on one fitting, and a radius at each step between plate and
    arch.  Both are geometry, not parameters.
    """
    _doc, design = require_design(app)
    for keep, tag in ((True, "long"), (False, "short")):
        name = "band_v3_%s" % tag
        if existing(design, name):
            log("%s already present, skipping" % name)
            continue
        occ = component(design, name)
        body, plates, end_s = build_band_v3(occ.component, keep)
        body.name = name
        try:
            occ.isLightBulbOn = False
        except Exception as exc:
            log("  could not hide %s: %s" % (name, exc))
        arches = [plates[i + 1][0] - plates[i][1] for i in range(len(plates) - 1)]
        log("%s OK: %.0f mm of arc, %d plates, arches %s (hidden)"
            % (name, 2 * end_s, len(plates),
               ", ".join("%.0f mm" % a for a in arches) or "none"))
    for suffix, flip in (("R", +1), ("L", -1)):
        name = "end_fitting_%s" % suffix
        if existing(design, name):
            continue
        occ = component(design, name)
        body = build_end_fitting(occ.component, flip)
        body.name = name
        try:
            occ.isLightBulbOn = False
        except Exception as exc:
            log("  could not hide %s: %s" % (name, exc))
        log("%s OK (hidden)" % name)
    log("stage v3bands OK: features=%d" % design.timeline.count)


def stage_arms(app):
    for name in ARMS:
        for suffix in (("R",) if ARMS[name].get("single") else ("R", "L")):
            stage_arm(app, name, suffix)


# The v3 parametric build, in order.  Correct v3 geometry, a revision behind.
V3_STAGES = ["band"] + [
    "arm:%s:%s" % (n, s)
    for n in ARMS
    for s in (("R",) if ARMS[n].get("single") else ("R", "L"))
] + ["extras", "v3bands", "place"]

# The default run brings v4 in as meshes and hides what it replaces.  It does
# NOT include "new": stage new with TARGET_DOC set deletes every component
# this script owns, and the v4 meshes would not replace them.  Run "new" only
# when you actually want that clear-out.
MESH_STAGES = ["mesh:%s" % m[0] for m in MESH_SET] + ["supersede"]

STAGES = MESH_STAGES + ["report"]


def stage(which):
    app = adsk.core.Application.get()
    if which == "new":
        return stage_new(app)
    if which == "band":
        return stage_band(app)
    if which == "arms":
        return stage_arms(app)
    if which == "place":
        return stage_place(app)
    if which == "extras":
        return stage_extras(app)
    if which == "v3bands":
        return stage_v3_bands(app)
    if which == "meshes":
        return stage_meshes(app)
    if which == "supersede":
        return stage_supersede(app)
    if which == "report":
        return report(app)
    if which.startswith("mesh:"):
        return stage_mesh(app, which.split(":", 1)[1])
    if which.startswith("v4band:"):
        return stage_v4_band(app, which.split(":", 1)[1])
    if which.startswith("arm:"):
        _, name, suffix = which.split(":")
        return stage_arm(app, name, suffix)
    raise ValueError("unknown stage %r, expected one of %s" % (which, STAGES))


def build():
    """Everything in one go.  Fine from Fusion's Scripts dialog; too slow for
    the MCP bridge, which should call stage() one step at a time."""
    for which in STAGES:
        stage(which)


def run(_context):
    build()
