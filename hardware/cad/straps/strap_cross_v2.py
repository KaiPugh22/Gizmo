"""The strap cross, version 2 (2026-12-11): version 1 plus a seat for a second "fishing eye" below the crossing, so
the pendant's wires can run through it on their way down the back of the neck. Why it is this shape: README.md,
"Version 2". Usage:
    ~/.local/share/crown-cad/bin/python -I strap_cross_v2.py
writes strap_cross_v2.step / .stl / .json (and the drawing's numbers; draw_v2.py makes the .png).

Frame (the part as it sits on the mill, and as drawn): x across the head (the elastic runs along x), y up the head
(the overhead strap runs along y), z 0..2.0 with z = 2.0 the HEAD SIDE (the countersinks open there). The origin is the
middle of the elastic's two slots. Version 1's files are untouched.
"""
import json
import math
import os

from build123d import (Axis, Cone, Cylinder, Kind, Location, Polyline, SlotOverall, export_step, export_stl, extrude,
                       make_face, offset)

HERE = os.path.dirname(os.path.abspath(__file__))

T = 2.0                            # Kai's 6061 plate
STRAP_W = 20.0                     # headband.py STRAP_W: both straps
SLOT = (STRAP_W + 0.6 + 4.0, 4.0)  # as version 1: 24.6 overall (20.6 straight), 4.0 wide
SLOT_PITCH = 10.0                  # as version 1: a 6.0 bar between the two slots of a pair
BAR = (42.0, 30.0)                 # as version 1: the elastic's bar, x by y, centred on the origin
ARM = (31.0, 25.0)                 # as version 1: the upright above the bar, for the overhead strap
R_OUT, R_IN = 4.0, 3.0             # outer corners; inside corners (over T1's 1.59)

# the second fishing eye (README, "The second eye"): the same eye as on the eye cup, holes 42.5 apart
EYE_PITCH = 42.5                   # eye_back_split.py EYE_HOLE_PITCH
EYE_LEN, EYE_W = 52.5, 10.0        # its length (Kai, 2026-12-06: "about 52.5") and foot width (eye_back_split EYE_PAD)
EYE_Y = -18.5                      # its hole line, below the elastic: footprint y -23.5..-13.5, clear of the slots' ends
HOLE_D = 3.4                       # M3 clearance
CSK_D = 6.5                        # 90 deg countersink on the head side: ISO 10642 M3 heads are 5.54..6.72 across
CSK_DEPTH = (CSK_D - HOLE_D) / 2   # 1.55: leaves a 0.45 straight land in the 2.0 plate
EDGE = 6.0                         # hole centre to the plate's edge
LOBE_X = EYE_PITCH / 2 + EDGE      # 27.25: the lobe that carries the eye
LOBE_Y0 = EYE_Y - EDGE             # -24.5: the plate's bottom edge
TAPER = ((BAR[0] / 2, -10.5), (LOBE_X, -13.0))   # the bar's side runs out to the lobe below the webbing (y < -10)


def outline_pts():
    bx, by = BAR[0] / 2, BAR[1] / 2
    ax, ay = ARM[0] / 2, by + ARM[1]
    right = [(0.0, LOBE_Y0), (LOBE_X, LOBE_Y0), TAPER[1], TAPER[0], (bx, by), (ax, by), (ax, ay), (0.0, ay)]
    pts = right[1:-1] + [(-x, y) for x, y in reversed(right[1:-1])]
    return pts


def outline():
    f = make_face(Polyline(*[(x, y, 0) for x, y in outline_pts()], close=True)).faces()[0]
    f = offset(offset(f, R_IN, kind=Kind.ARC).faces()[0], -R_IN, kind=Kind.ARC).faces()[0]     # inside corners
    f = offset(offset(f, -R_OUT, kind=Kind.ARC).faces()[0], R_OUT, kind=Kind.ARC).faces()[0]   # outer corners
    return f


def slot_list():
    """(name, centre, rotation): the elastic's two upright slots in the bar, the overhead strap's two cross slots."""
    yc = BAR[1] / 2 + ARM[1] / 2
    return ([('elastic %s' % s, (x, 0.0), 90) for s, x in (('left', -SLOT_PITCH / 2), ('right', SLOT_PITCH / 2))] +
            [('overhead %s' % s, (0.0, y), 0) for s, y in (('lower', yc - SLOT_PITCH / 2), ('upper', yc + SLOT_PITCH / 2))])


def holes():
    return [(-EYE_PITCH / 2, EYE_Y), (EYE_PITCH / 2, EYE_Y)]


def part():
    p = extrude(outline(), T)
    for _, c, rot in slot_list():
        p = p - extrude(SlotOverall(SLOT[0], SLOT[1], rotation=rot), T + 2).moved(Location((c[0], c[1], -1)))
    for x, y in holes():
        p = p - Cylinder(HOLE_D / 2, T + 2).moved(Location((x, y, T / 2)))
        # the countersink: a 90 deg cone, Ø CSK_D at the head side (z = T), down to the hole
        h = CSK_D / 2 + 0.5
        p = p - Cone(0.0, h, h).moved(Location((x, y, T - CSK_D / 2 + h / 2)))   # apex at T - CSK_D/2, centred
    return p


def wire_pts(w, n=240):
    return [[round(v.X, 3), round(v.Y, 3)] for v in (w.position_at(k / n) for k in range(n + 1))]


def main():
    p = part()
    bb = p.bounding_box()
    export_step(p, os.path.join(HERE, 'strap_cross_v2.step'))
    export_stl(p, os.path.join(HERE, 'strap_cross_v2.stl'), tolerance=0.01, angular_tolerance=0.1)
    sec = p.faces().sort_by(Axis.Z)[-1]      # the head side
    rep = dict(
        frame='x across the head, y up the head, z 0..2.0 with z 2.0 the HEAD SIDE (as on the mill); origin = the '
              'middle of the elastic slots',
        material='6061, 2.0 plate: one setup head side up, T3 countersinks then T1 holes, slots and the outline last; '
                 'deburr all edges, it sits on the head',
        size=[round(bb.max.X - bb.min.X, 2), round(bb.max.Y - bb.min.Y, 2), T],
        bbox=[[round(bb.min.X, 3), round(bb.min.Y, 3)], [round(bb.max.X, 3), round(bb.max.Y, 3)]],
        volume_mm3=round(p.volume, 1), grams_6061=round(p.volume / 1000 * 2.70, 2), valid=p.is_valid,
        slots=[dict(name=n, centre=c, along='y' if rot == 90 else 'x', overall=SLOT[0], width=SLOT[1])
               for n, c, rot in slot_list()],
        eye_holes=dict(centres=holes(), d=HOLE_D, csk_d=CSK_D, csk_depth=round(CSK_DEPTH, 3),
                       land=round(T - CSK_DEPTH, 3), side='head side (z 2.0)'),
        eye_footprint=dict(x=[-EYE_LEN / 2, EYE_LEN / 2], y=[EYE_Y - EYE_W / 2, EYE_Y + EYE_W / 2]),
        corners=dict(outer=R_OUT, inner=R_IN),
        outline_poly=[[round(x, 3), round(y, 3)] for x, y in outline_pts()],
        head_face_area_mm2=round(sec.area, 1),
        drawing=dict(outline=wire_pts(outline().outer_wire()),
                     slots=[wire_pts(SlotOverall(SLOT[0], SLOT[1], rotation=rot).moved(Location((c[0], c[1], 0)))
                                     .faces()[0].outer_wire()) for _, c, rot in slot_list()]),
        v1=dict(size=[42.0, 55.0, 2.0], grams_6061=8.85))
    json.dump(rep, open(os.path.join(HERE, 'strap_cross_v2.json'), 'w'), indent=1)
    print(json.dumps({k: rep[k] for k in ('size', 'bbox', 'volume_mm3', 'grams_6061', 'valid', 'eye_holes')}, indent=1))


if __name__ == '__main__':
    main()
