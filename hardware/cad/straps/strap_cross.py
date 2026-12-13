"""The strap cross: where the overhead strap meets the elastic round the head, in 2.0 6061 (Kai, 2026-12-10: "a cross
bracket for the elastic, which connects the overhead elastic bit to the other bit, the one that goes around the head";
cut on the same 2.0 plate as the stone LED backs). Usage:
    ~/.local/share/crown-cad/bin/python -I strap_cross.py          (build123d)
writes strap_cross.step / .stl (flat, z 0..2.0) and strap_cross.json.

It is the "sliding Y connector" hardware/cad/headband/headband.py already plans for the back elastic, so the crown
strap tees off the elastic instead of needing its own anchor (README here). A T, worn against the back of the head:
- the cross bar takes the elastic round the head through two upright slots, woven over-under-over, so it slides to
  adjust and holds by friction;
- the upright takes the overhead strap through two cross slots, woven the same way.
Both straps are the headband's 20 mm webbing (headband.py STRAP_W).
"""
import json
import os

from build123d import Kind, Location, Polyline, SlotOverall, export_step, export_stl, extrude, make_face, offset

HERE = os.path.dirname(os.path.abspath(__file__))

T = 2.0                          # Kai's 6061 plate
STRAP_W = 20.0                   # headband.py STRAP_W
SLOT = (STRAP_W + 0.6 + 4.0, 4.0)   # overall length (20.6 straight + the round ends), width: the 3.175 bit cuts it
SLOT_PITCH = 10.0                # the two slots of a pair, centre to centre: a 6.0 bar between them
BAR = (42.0, 30.0)               # the cross bar, x by y: the elastic round the head runs along x
ARM = (31.0, 25.0)               # the upright, x by y above the bar: the overhead strap runs along y
R_OUT, R_IN = 4.0, 3.0           # outer corners; the two inside corners (over the bit's 1.65)


def outline():
    """The T, its two inside corners rounded R_IN and its outer corners R_OUT (2D offsets in and out)."""
    bx, by = BAR[0] / 2, BAR[1] / 2
    ax, ay = ARM[0] / 2, by + ARM[1]
    pts = [(-bx, -by), (bx, -by), (bx, by), (ax, by), (ax, ay), (-ax, ay), (-ax, by), (-bx, by)]
    f = make_face(Polyline(*[(x, y, 0) for x, y in pts], close=True)).faces()[0]
    f = offset(offset(f, R_IN, kind=Kind.ARC).faces()[0], -R_IN, kind=Kind.ARC).faces()[0]     # inside corners
    f = offset(offset(f, -R_OUT, kind=Kind.ARC).faces()[0], R_OUT, kind=Kind.ARC).faces()[0]   # outer corners
    return f


def slots():
    by = BAR[1] / 2
    yc = by + ARM[1] / 2
    out = []
    for x in (-SLOT_PITCH / 2, SLOT_PITCH / 2):                  # upright slots in the bar: the elastic round the head
        out.append(SlotOverall(SLOT[0], SLOT[1], rotation=90).moved(Location((x, 0, 0))))
    for y in (yc - SLOT_PITCH / 2, yc + SLOT_PITCH / 2):          # cross slots in the upright: the overhead strap
        out.append(SlotOverall(SLOT[0], SLOT[1]).moved(Location((0, y, 0))))
    return out


def part():
    p = extrude(outline(), T)
    for s in slots():
        p = p - extrude(s, T + 2).moved(Location((0, 0, -1)))
    return p


def main():
    p = part()
    bb = p.bounding_box()
    p = p.moved(Location((-bb.min.X, -bb.min.Y, 0)))
    export_step(p, os.path.join(HERE, 'strap_cross.step'))
    export_stl(p, os.path.join(HERE, 'strap_cross.stl'), tolerance=0.01, angular_tolerance=0.1)
    bb = p.bounding_box()
    rep = dict(material='6061, 2.0 plate: one setup, T1 (slots and outline); deburr all edges, they sit on the head',
               size=[round(bb.max.X - bb.min.X, 2), round(bb.max.Y - bb.min.Y, 2), T],
               volume_mm3=round(p.volume, 1), grams_6061=round(p.volume / 1000 * 2.70, 2), valid=p.is_valid,
               slots=dict(overall=SLOT[0], width=SLOT[1], pitch=SLOT_PITCH, webbing=STRAP_W),
               corners=dict(outer=R_OUT, inner=R_IN))
    json.dump(rep, open(os.path.join(HERE, 'strap_cross.json'), 'w'), indent=1)
    print(rep)


if __name__ == '__main__':
    main()
