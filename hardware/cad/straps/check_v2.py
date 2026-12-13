"""Checks strap cross version 2 on its own: webbing in every slot, the bars left between slots, holes and edges, the
countersinks in the 2.0 plate, the second eye's footprint, the screw length, and whether version 1 could take the
holes instead. README.md, "Is it all good". Usage:
    ~/.local/share/crown-cad/bin/python -I check_v2.py          (writes strap_cross_v2_check.json)
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import strap_cross_v2 as X                          # noqa: E402
from build123d import Location, SlotOverall, Vector, import_step   # noqa: E402

WEB_T = 1.5                  # 20 mm elastic webbing, assumed 1.0..1.5 thick: Kai measures it
NUT_T, WASHER_T = 2.4, 0.5   # M3 nut, DIN 433 M3 washer
R1 = 3.175 / 2               # T1


def main():
    s = import_step(os.path.join(HERE, 'strap_cross_v2.step'))
    rep, bad = {}, []
    o = X.outline().outer_wire()
    slots = [(n, SlotOverall(X.SLOT[0], X.SLOT[1], rotation=r).moved(Location((c[0], c[1], 0))).faces()[0].outer_wire(), c, r)
             for n, c, r in X.slot_list()]
    # webbing in every slot
    rep['webbing'] = dict(webbing_w=X.STRAP_W, slot_straight=X.SLOT[0] - X.SLOT[1],
                          clearance_each_side=round((X.SLOT[0] - X.SLOT[1] - X.STRAP_W) / 2, 2),
                          slot_w=X.SLOT[1], webbing_t_assumed=WEB_T,
                          room_in_slot_for=round(X.SLOT[1] / WEB_T, 1),
                          note='each slot carries one layer (woven over-under-over): 4.0 takes up to about 3.5 thick')
    if rep['webbing']['clearance_each_side'] < 0.2:
        bad.append('webbing tight in its slots')
    # bars: slot to slot, slot to edge
    bars = {}
    for i, (n1, w1, _, _) in enumerate(slots):
        bars['%s to the edge' % n1] = round(w1.distance_to(o), 2)
        for n2, w2, _, _ in slots[i + 1:]:
            bars['%s to %s' % (n1, n2)] = round(w1.distance_to(w2), 2)
    holes = X.holes()
    for (hx, hy) in holes:
        c = Vector(hx, hy, 0)
        from build123d import Vertex
        v = Vertex(hx, hy, 0)
        tag = 'eye hole %s' % ('left' if hx < 0 else 'right')
        bars['%s: hole (Ø%.1f) to the edge' % (tag, X.HOLE_D)] = round(v.distance_to(o) - X.HOLE_D / 2, 2)
        bars['%s: countersink rim (Ø%.1f) to the edge' % (tag, X.CSK_D)] = round(v.distance_to(o) - X.CSK_D / 2, 2)
        bars['%s: countersink rim to the nearest slot' % tag] = round(min(v.distance_to(w) for _, w, _, _ in slots) - X.CSK_D / 2, 2)
    rep['bars_mm'] = bars
    thin = min(bars.values())
    rep['thinnest_bar_mm'] = thin
    if thin < 2.5:
        bad.append('a bar under 2.5 mm')
    # the T1 can reach every inside corner and slot end: radii
    rep['corners'] = dict(inside=X.R_IN, slot_end=X.SLOT[1] / 2, t1_radius=round(R1, 3), ok=X.R_IN > R1 and X.SLOT[1] / 2 > R1)
    # countersinks: probe the opening's radius at a few heights
    prof = []
    hx, hy = holes[1]
    for z in (0.1, 0.3, 0.44, 0.6, 1.0, 1.5, 1.9, 1.99):
        lo, hi = 0.0, 4.5
        for _ in range(30):
            m = (lo + hi) / 2
            if s.is_inside(Vector(hx + m, hy, z)):
                hi = m
            else:
                lo = m
        prof.append((z, round(2 * (lo + hi) / 2, 3)))
    rep['countersink'] = dict(opening_dia_at_z=prof, expect='Ø3.4 up to z %.2f, then 90 deg out to Ø%.1f at z 2.0 (the '
                                                             'head side)' % (X.T - X.CSK_DEPTH, X.CSK_D),
                              depth=round(X.CSK_DEPTH, 2), land_left=round(X.T - X.CSK_DEPTH, 2),
                              iso10642_m3_head=dict(dk_theoretical=6.72, dk_min=5.54, k_max=1.86),
                              head_below_surface=dict(dk_6_72=round((X.CSK_D - 6.72) / 2, 2), dk_6_0=round((X.CSK_D - 6.0) / 2, 2),
                                                      dk_5_54=round((X.CSK_D - 5.54) / 2, 2),
                                                      note='positive = the head sits under the head side; a sharp-'
                                                           'edged 6.72 head would stand 0.11 proud: file it or sink '
                                                           'it a touch deeper by hand'))
    for z, d in prof:
        want = X.HOLE_D if z <= X.T - X.CSK_DEPTH else X.HOLE_D + 2 * (z - (X.T - X.CSK_DEPTH))
        if abs(d - want) > 0.05:
            bad.append('countersink opening at z %.2f is %.3f, want %.3f' % (z, d, want))
    # the second eye's footprint: on the plate, clear of the slots and of the webbing
    fx, fy = X.EYE_LEN / 2, X.EYE_W / 2
    fp = [(sx * fx, X.EYE_Y + sy * fy) for sx in (-1, 1) for sy in (-1, 1)]
    face = X.outline()
    over = []
    for x_, y_ in fp:
        inside = face.is_inside(Vector(x_, y_, 0))
        from build123d import Vertex
        over.append(0.0 if inside else round(Vertex(x_, y_, 0).distance_to(o), 2))
    slot_y_end = X.SLOT[0] / 2
    rep['eye2_footprint'] = dict(
        x=[-fx, fx], y=[X.EYE_Y - fy, X.EYE_Y + fy],
        corners_past_the_plate_edge_mm=over,
        to_the_elastic_slots_ends_y=round((-slot_y_end) - (X.EYE_Y + fy), 2),
        to_the_elastic_webbing_y=round((-X.STRAP_W / 2) - (X.EYE_Y + fy), 2),
        a_12_wide_foot_still_clears_webbing_by=round((-X.STRAP_W / 2) - (X.EYE_Y + 6.0), 2),
        loop_axis='along y (up and down the head): cables from the overhead strap pass under the bridge and on down')
    if max(over) > 0.5 or rep['eye2_footprint']['to_the_elastic_slots_ends_y'] < 0.5:
        bad.append('eye footprint off the plate or over a slot')
    # screws
    rep['screws'] = dict(
        what='M3 countersunk (ISO 10642), from the head side, through plate and eye foot, washer and nut outside',
        length_rule='plate %.1f + eye foot + washer %.1f + nut %.1f + 0.5 = foot + %.1f'
                    % (X.T, WASHER_T, NUT_T, X.T + WASHER_T + NUT_T + 0.5),
        foot_up_to_2_6='M3 x 8', foot_up_to_4_6='M3 x 10', foot_up_to_6_6='M3 x 12')
    # could version 1 take the holes? It is 42 x 55: its bar is +-21, the upright +-15.5
    v1_half = 21.0
    rep['retrofit_v1'] = dict(v1_size=[42.0, 55.0], hole_centres_x=X.EYE_PITCH / 2, v1_bar_half_width=v1_half,
                              hole_centre_past_v1_edge=round(X.EYE_PITCH / 2 - v1_half, 2),
                              need_half_width=round(X.EYE_PITCH / 2 + X.CSK_D / 2 + 2.0, 2),
                              verdict='no: the 42.5 hole pitch puts each hole centre 0.25 outside version 1\'s 42 wide '
                                      'bar, and the eye\'s feet (52.5 long) would hang 5.25 past each side. The only '
                                      'place a 42.5 pitch fits across version 1 is the bar itself, which the elastic '
                                      'and its slots fill.')
    rep['mass_g_6061'] = round(s.volume / 1000 * 2.70, 2)
    rep['problems'] = bad
    json.dump(rep, open(os.path.join(HERE, 'strap_cross_v2_check.json'), 'w'), indent=1)
    print(json.dumps(rep, indent=1))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
