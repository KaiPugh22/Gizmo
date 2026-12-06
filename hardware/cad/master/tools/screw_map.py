"""Check the six M2.5 screws that hold the wooden front to the eye's back cover.

    ~/.local/share/crown-gaze-venv/bin/python -I screw_map.py

reads   ../ref/eye_v63_columns.npz (shell_columns.py), ../crest_layout.json,
        FRONT_SCREWS in ../fusion_master.py
writes  ../screw-map.png, and prints the table in ../docs/front-relief.md

The rule is the README's, "The screws": the front solid round the hole from the split face
(or the 1.15 register rebate over the cover's lip) up to the counterbore's floor; the cover
solid round a 2.1 pilot from the split face down to 1.8 past the screw's tip; 1.5 of wood
between a counterbore and a pocket.  Checked on the wooden front's own mesh, which has its
holes at r 1.45 (2.9); FRONT_SCREW_CLR_R is what fusion_master.py drills, and the wood
between the two counts as drilled.  The two readings of "round the hole" are in
../docs/front-relief.md.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)   # -I leaves this folder off the path

import numpy as np

from front_relief import REBATE_Z, front_screws, inside
from shell_columns import load

ROOT = os.path.join(HERE, '..')
OUT_PNG = os.path.join(ROOT, 'screw-map.png')
SOLID_R = 2.25                     # the eye project's c2_screws.py: solid this far from the axis
SOLID_PAST = 2.25                  # the strict reading: this far past the hole's (or pilot's) edge
PILOT_R = 2.1 / 2
COVER_PAST_TIP = 1.8
POCKET_WOOD = 1.5
COVER = 'Back cover (PC)'
V63_PILOTS = ((26.0, 31.0), (26.0, -31.0), (59.0, 32.0), (59.0, -32.0))   # SHELL_SCREWS_V63
TOL = 0.02


def poly_dist(p, poly):
    """Least distance from point p to a closed polygon's edges."""
    a = np.asarray(poly, float)
    b = np.roll(a, -1, 0)
    v = b - a
    t = np.clip(((p - a) * v).sum(1) / np.maximum((v * v).sum(1), 1e-12), 0, 1)
    return float(np.hypot(*(a + t[:, None] * v - p).T).min())


def main():
    screws, clr_r, cb_r = front_screws()
    xs, ys, res, F, B = load()
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    lay = json.load(open(os.path.join(ROOT, 'crest_layout.json')))
    n, lo, hi = F['n'], F['lo'], F['hi']
    # the cover: the run through z = -0.1, just under the split face (the lip above it has
    # chamfer crossings that read as a second run)
    k, z0, z1 = B[COVER]
    top = (z0 <= -0.1) & (z1 >= -0.1)
    c_top = np.full(X.size, np.nan); c_bot = np.full(X.size, np.nan)
    c_top[k[top]] = z1[top]; c_bot[k[top]] = z0[top]
    c_top, c_bot = c_top.reshape(X.shape), c_bot.reshape(X.shape)
    # v63's four pilots, filled as the redrawn cover will have them: a column within 1.3 of one
    # takes the median bottom of the ring 1.3..2.0 round it
    c_bot_new = c_bot.copy()
    c_top_new = c_top.copy()
    for px, py in V63_PILOTS:
        rr = np.hypot(X - px, Y - py)
        ring = (rr > 1.3) & (rr < 2.0) & np.isfinite(c_bot)
        if ring.any():
            c_bot_new[rr <= 1.3] = np.median(c_bot[ring])
            c_top_new[rr <= 1.3] = 0.0
    rows = []
    for (sx, sy), length, floor in screws:
        rr = np.hypot(X - sx, Y - sy)
        tip = floor - length
        need = tip - COVER_PAST_TIP
        # front: wood from the split face/rebate to the floor.  The run count is not tested: the
        # hole's, counterbore's and rebate's vertical walls read as two runs (docs, "The six screws")
        f_ok = (n >= 1) & (lo <= REBATE_Z + TOL) & (hi >= floor - TOL)
        mesh_r = float(rr[n > 0].min())                     # the hole as it is in the mesh
        hole_ok = bool((n[rr < mesh_r] == 0).all()) and mesh_r <= clr_r + TOL
        cb_ok = bool((np.abs(hi[(rr > clr_r + 0.1) & (rr < cb_r - 0.1)] - floor) < TOL).all())

        def reach(okmap, r_in):
            """How far out from the axis every column is good (mm)."""
            bad = (~okmap) & (rr > r_in)
            return float(rr[bad].min()) if bad.any() else 9.9

        f_reach = reach(f_ok, clr_r)
        c_ok = np.isfinite(c_top) & (c_bot <= need + TOL)
        c_ok_new = np.isfinite(c_top_new) & (c_bot_new <= need + TOL)
        c_reach, c_reach_new = reach(c_ok, PILOT_R), reach(c_ok_new, PILOT_R)
        ann = (rr > clr_r) & (rr <= SOLID_R)
        pk = min(poly_dist(np.array([sx, sy]), p['pocket']) - cb_r for p in lay['parts'])
        ext = (n == 0) | (hi < floor - TOL)
        ext &= rr > cb_r + 0.05
        wall = float(rr[ext].min() - cb_r) if ext.any() else 9.9
        multi = int(((n > 1) & (rr > clr_r) & (rr <= min(f_reach, 9.9))).sum())
        rows.append(dict(at=(sx, sy), screw='M2.5 x %d' % length, floor=floor, tip=round(tip, 2),
                         hole=hole_ok, cbore=cb_ok, mesh_hole_r=round(mesh_r, 2), multi_run=multi,
                         front_solid_to=round(f_reach, 2), front_lo_max=round(float(lo[ann].max()), 2),
                         front_hi_min=round(float(hi[ann].min()), 2),
                         cover_solid_to=round(c_reach, 2), cover_solid_to_filled=round(c_reach_new, 2),
                         cover_bottom_worst=round(float(np.nanmax(c_bot[(rr > PILOT_R) & (rr <= SOLID_R)])), 2),
                         cover_needs=round(need, 2),
                         cbore_to_pocket=round(pk, 2), cbore_wall_out=round(wall, 2)))
    hdr = ('at', 'screw', 'tip z', 'front solid to r', 'cover solid to r (v63 / old pilots filled)',
           'cover needs to z', 'cbore to pocket', 'cbore wall to outside',
           'verdict, r %.2f / %.2f' % (SOLID_R, clr_r + SOLID_PAST))
    print('| ' + ' | '.join(hdr) + ' |')
    print('|' + '---|' * len(hdr))
    for r in rows:
        verdicts = []
        for f_need, c_need in ((SOLID_R, SOLID_R), (clr_r + SOLID_PAST, PILOT_R + SOLID_PAST)):
            why = []
            if not r['hole']:
                why.append('hole')
            if not r['cbore']:
                why.append('counterbore')
            if r['front_solid_to'] < f_need - 1e-6:
                why.append('front')
            if r['cover_solid_to_filled'] < c_need - 1e-6:
                why.append('cover')
            if r['cbore_to_pocket'] < POCKET_WOOD:
                why.append('pocket')
            note = ' (cover only once v63 pilot filled)' if not why and r['cover_solid_to'] < c_need else ''
            verdicts.append(('passes' + note) if not why else 'FAILS: ' + ', '.join(why))
        r['passes'], r['passes_strict'] = (v.startswith('passes') for v in verdicts)
        print('| (%.1f, %+.1f) | %s | %.1f | %.2f | %.2f / %.2f | %.1f | %.2f | %.2f | %s |' % (
            r['at'][0], r['at'][1], r['screw'], r['tip'], r['front_solid_to'], r['cover_solid_to'],
            r['cover_solid_to_filled'], r['cover_needs'], r['cbore_to_pocket'], r['cbore_wall_out'],
            ' / '.join(verdicts)))
    print('(9.90 means solid past the 4 mm checked; the strict reading asks %.2f past the hole, r %.2f, '
          'and past the pilot, r %.2f)' % (SOLID_PAST, clr_r + SOLID_PAST, PILOT_R + SOLID_PAST))
    print('holes in the mesh at r %s, drilled at r %.2f by fusion_master.py; hole and counterbore found: %s' % (
        sorted(set(r['mesh_hole_r'] for r in rows)), clr_r, all(r['hole'] and r['cbore'] for r in rows)))
    for r in rows:
        print('  (%.1f, %+.1f): front lowest bottom in r %.2f..%.2f %.2f, top %.2f; two-run (wall) columns '
              'inside the good radius %d; cover worst bottom %.2f' % (
                  r['at'][0], r['at'][1], clr_r, SOLID_R, r['front_lo_max'], r['front_hi_min'], r['multi_run'],
                  r['cover_bottom_worst']))
    draw(X, Y, xs, ys, n, lo, hi, c_top_new, c_bot, c_bot_new, screws, clr_r, cb_r, lay)
    return rows


def draw(X, Y, xs, ys, n, lo, hi, c_top_new, c_bot, c_bot_new, screws, clr_r, cb_r, lay):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    body = n > 0
    front = (n >= 1) & (lo <= REBATE_Z + TOL)
    deep = np.isfinite(c_top_new) & (c_bot_new <= -6.0)
    img = np.ones(X.shape + (3,))
    img[body] = (0.82, 0.74, 0.62)
    img[front] = (0.62, 0.76, 0.86)
    img[front & deep] = (0.45, 0.72, 0.45)
    fig, ax = plt.subplots(figsize=(9, 9.6))
    ax.imshow(img, origin='lower',
              extent=(ys[0], ys[-1], xs[0], xs[-1]), aspect='equal', interpolation='nearest')
    o = np.array(lay['outline'])
    ax.plot(o[:, 1], o[:, 0], color='0.3', lw=0.8)
    for p in lay['parts']:
        q = np.array(p['pocket'])
        ax.fill(q[:, 1], q[:, 0], color='0.25', alpha=0.45, lw=0)
    for (sx, sy), _l, _f in screws:
        for r, st, c in ((clr_r, '-', 'k'), (SOLID_R, '--', 'r'), (clr_r + SOLID_PAST, ':', 'r'), (cb_r, ':', 'k')):
            ax.add_patch(plt.Circle((sy, sx), r, fill=False, ls=st, color=c, lw=1.0))
    for px, py in V63_PILOTS:
        ax.add_patch(plt.Circle((py, px), PILOT_R, fill=False, color='m', lw=0.8))
    ax.set_xlim(44, -44)
    ax.set_ylim(-36, 72)
    ax.set_xlabel('native y (mm); +y, the wearer\'s right, is drawn on the left as seen from the front')
    ax.set_ylabel('native x (mm)')
    ax.set_title('Screw map on the wooden front (seen from the front)\n'
                 'blue: front wood from the split face or rebate; green: and the cover 6 mm deep under it\n'
                 'red: r 2.25 (dashed) or 2.25 past the hole (dotted) that must be solid; black: hole and counterbore; '
                 'magenta: v63 cover pilots',
                 fontsize=9)
    ax.grid(True, alpha=0.25)
    fig.savefig(OUT_PNG, dpi=110, bbox_inches='tight')
    print('wrote', os.path.normpath(OUT_PNG))


if __name__ == '__main__':
    main()
