"""The picture for what-if A3. Run arm_A3.py build and strength first (pic.npz, parts.json, strength_A3.json), then
    ~/.local/share/crown-gaze-venv/bin/python -I picture_A3.py
Writes arm_A3.png (exploded, assembled, the two layers face on, the stack, the cut layout, the numbers).
"""
import json
import os

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Circle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE = os.path.dirname(os.path.abspath(__file__))
T = dict(np.load(os.path.join(HERE, 'pic.npz')))
info = json.load(open(os.path.join(HERE, 'parts.json')))
stren = json.load(open(os.path.join(HERE, 'strength_A3.json')))
chk_p = os.path.join(HERE, 'check_A3.json')
chk = json.load(open(chk_p)) if os.path.exists(chk_p) else None
FE = info['features_W_xz']
ALU_C, ALU2_C, PLA_C = (0.70, 0.74, 0.80), (0.55, 0.60, 0.68), (0.95, 0.62, 0.20)
COL = dict(arm_L1=ALU_C, arm_L2=ALU2_C, gear_print=PLA_C, arm_nuts=(0.30, 0.30, 0.33), turntable_nut=(0.30, 0.30, 0.33),
           gear_screws=(0.20, 0.20, 0.22), ctx_block=(0.55, 0.38, 0.22), ctx_turntable_screw=(0.25, 0.25, 0.27),
           ctx_turntable_sleeve=(0.80, 0.65, 0.25), ctx_turntable_washer=(0.5, 0.5, 0.5), ctx_head_screws=(0.20, 0.20, 0.22),
           ctx_pinion24=(0.45, 0.65, 0.95), ctx_leaf=(0.80, 0.80, 0.80))
LIGHT = np.array([0.4, 0.8, 0.45])
LIGHT /= np.linalg.norm(LIGHT)


def draw(ax, names, shift=None, alpha=None):
    shift, alpha = shift or {}, alpha or {}
    for k in names:
        t = T[k].astype(float) + np.array(shift.get(k, (0, 0, 0)))
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        sh = 0.45 + 0.55 * np.abs(n @ LIGHT)
        c = np.clip(np.array(COL[k])[None, :] * sh[:, None], 0, 1)
        ax.add_collection3d(Poly3DCollection(t, facecolors=np.c_[c, np.full(len(c), alpha.get(k, 1.0))], edgecolors='none'))


def frame(ax, lo, hi, elev, azim):
    ax.set_xlim(lo[0], hi[0]); ax.set_ylim(lo[1], hi[1]); ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect([hi[i] - lo[i] for i in range(3)])
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()


fig = plt.figure(figsize=(20, 13))
fig.suptitle('Turntable arm, what-if A3: two layers of 3 mm 6061 (cut flat, side by side, one setup) on a printed PLA '
             'half gear. The oak block and its pocket are unchanged.', fontsize=15, weight='bold')

# 1. exploded along the turntable axis (W y)
ax = fig.add_subplot(2, 3, 1, projection='3d')
sh = dict(gear_print=(0, -14, 0), arm_L1=(0, 0, 0), arm_L2=(0, 9, 0), gear_screws=(0, 22, 0), arm_nuts=(0, -6, 10),
          turntable_nut=(0, 16, 0), ctx_turntable_screw=(0, -30, 0), ctx_turntable_sleeve=(0, -24, 0),
          ctx_turntable_washer=(0, -27, 0))
draw(ax, ['gear_print', 'arm_L1', 'arm_L2', 'arm_nuts', 'turntable_nut', 'gear_screws', 'ctx_turntable_screw',
          'ctx_turntable_sleeve', 'ctx_turntable_washer'], sh)
frame(ax, (-48, -50, -50), (-8, 30, 8), 18, -62)
ax.set_title('Exploded along the turntable axis', fontsize=12)
for txt, p in (('printed gear (PLA)', (-44, -28, -52)), ('L1, 3 mm (necks for the\nblock\'s screws)', (-9, -4, -40)),
               ('L2, 3 mm (countersinks,\nhex for the turntable nut)', (-9, 10, -26)),
               ('2 square nuts', (-12, -8, 6)), ('turntable nut', (-38, 18, -26)),
               ('2 x M3x10 csk,\narm to gear', (-12, 24, -18)), ('turntable screw M3x16,\nsleeve, washer (as now)', (-52, -40, -40))):
    ax.text(*p, txt, fontsize=8.5)

# 2. assembled with the block (see-through), the 25T and the leaf
ax = fig.add_subplot(2, 3, 2, projection='3d')
draw(ax, ['ctx_block', 'arm_L1', 'arm_L2', 'gear_print', 'arm_nuts', 'turntable_nut', 'gear_screws', 'ctx_head_screws',
          'ctx_turntable_screw', 'ctx_turntable_sleeve', 'ctx_turntable_washer', 'ctx_pinion24'],
     alpha=dict(ctx_block=0.22, ctx_pinion24=0.75))
frame(ax, (-72, -30, -52), (-2, 25, 0), 16, -60)
ax.set_title('Assembled (fan folded): the stack\'s top in the block\'s pocket (see-through),\n'
             'the block\'s two M3x10 into the square nuts; the gear on the 25T (blue) as now', fontsize=11)

# 3. the two layers face on, seen from +y (the block-wall side, L2's countersunk face): page right = -W x, up = W z
ax = fig.add_subplot(2, 3, 3)


def V(pts, dx=0.0):
    q = np.asarray(pts, float).reshape(-1, 2)
    return np.c_[-q[:, 0] + dx, q[:, 1]]


out = np.array(FE['outline'])
for k, (dx, title, col) in enumerate(((0.0, 'L1 (gear side)', ALU_C), (32.0, 'L2 (block-wall side)', ALU2_C))):
    ax.add_patch(Polygon(V(out, dx), closed=True, fc=col, ec='k', lw=1))
    for w in FE['windows']:
        ax.add_patch(Polygon(V(w, dx), closed=True, fc='white', ec='k', lw=0.8))
    ax.add_patch(Polygon(V(FE['light'], dx), closed=True, fc='white', ec='k', lw=0.8))
    if k == 0:
        for n_ in FE['necks_L1']:
            ax.add_patch(Polygon(V(n_, dx), closed=True, fc='white', ec='none'))
        for x, z, d in FE['holes_L1']:
            ax.add_patch(Circle(V([x, z], dx)[0], d / 2, fc='white', ec='k', lw=0.8))
    else:
        ax.add_patch(Polygon(V(FE['hex_L2'], dx), closed=True, fc='white', ec='k', lw=0.8))
        for x, z, d, D in FE['csk_L2']:
            ax.add_patch(Circle(V([x, z], dx)[0], D / 2, fc=(0.85, 0.87, 0.9), ec='k', lw=0.8))
            ax.add_patch(Circle(V([x, z], dx)[0], d / 2, fc='white', ec='k', lw=0.8))
    ax.text(V(out, dx)[:, 0].mean() - 8, -46.5, title, fontsize=10, weight='bold')
sad = V(FE['saddle'])
ax.plot(*np.r_[sad, sad[:1]].T, color=PLA_C, lw=1.2, ls='--')
ax.text(39.5, -25.5, 'the gear\'s\nsaddle\n(dashed)', fontsize=8, color=(0.7, 0.4, 0.1))
ax.axhline(-8.0, color=(0.55, 0.38, 0.22), lw=1.2)
ax.text(8.5, -7.3, 'the pocket\'s ceiling, z -8', fontsize=8, color=(0.45, 0.3, 0.15))
for x in (-27.0, -15.0):
    for dx in (0.0, 32.0):
        ax.plot([-x + dx, -x + dx], [-2, -12.0], color='k', lw=2.0)
ax.text(9, -3.5, 'the block\'s\nM3 x 10', fontsize=8)
ax.plot([66, 76], [-40.5, -40.5], color='k', lw=2)
ax.text(67, -39.6, '10 mm', fontsize=8)
ax.set_xlim(8, 80); ax.set_ylim(-48, -1)
ax.set_aspect('equal')
ax.axis('off')
ax.set_title('Face on, seen from the block-wall side (+y). Windows, necks, hex, holes 3.4: T9;\n'
             'countersinks: T3; lightening window and outline: T1. Every hole is milled.', fontsize=11)

# 4. the true section at W x -27 (through the left block screw and its nut)
ax = fig.add_subplot(2, 3, 4)
SEC = json.load(open(os.path.join(HERE, 'pic_sections.json')))
SC = dict(arm_L1=ALU_C, arm_L2=ALU2_C, gear_print=PLA_C, arm_nuts=(0.30, 0.30, 0.33), gear_screws=(0.2, 0.2, 0.22),
          ctx_block=(0.70, 0.52, 0.33), ctx_head_screws=(0.15, 0.15, 0.17))
for k in ('ctx_block', 'gear_print', 'arm_L1', 'arm_L2', 'arm_nuts', 'gear_screws', 'ctx_head_screws'):
    for L in SEC['parts'].get(k, []):
        ax.add_patch(Polygon(np.array(L['pts']), closed=True, fc=SC[k] if L['outer'] else 'white', ec='k', lw=0.6,
                             alpha=0.75 if k == 'ctx_block' else 1.0))
for L in SEC['parts'].get('old_sector', []):
    q = np.array(L['pts'])
    ax.plot(*np.r_[q, q[:1]].T, color='r', lw=0.9, ls=':')
ax.text(-13.5, -36, 'red dots: today\'s printed sector', fontsize=8, color='r')
ax.text(-10.5, -30, 'printed\ngear', fontsize=8.5)
ax.text(-4.3, -20, 'L1', fontsize=9, weight='bold')
ax.text(-1.1, -20, 'L2', fontsize=9, weight='bold')
ax.text(2.4, -14, 'oak block\n(the pocket\'s\n+y wall at 2.0)', fontsize=8)
ax.annotate('square nut, 1.35 out of L1\'s face\n(the pocket is open to -y)', xy=(-5.3, -10.6), xytext=(-13.7, -17),
            fontsize=8, arrowprops=dict(arrowstyle='->', lw=0.8), bbox=dict(fc='white', ec='none', alpha=0.85))
ax.annotate('the M3\'s shank runs down L1\'s neck,\n0.1 off L2: the arm can\'t slide -y', xy=(-1.55, -10.0),
            xytext=(-13.7, -21.5), fontsize=8, arrowprops=dict(arrowstyle='->', lw=0.8), bbox=dict(fc='white', ec='none', alpha=0.85))
ax.set_xlim(-14, 8); ax.set_ylim(-37, -1.5)
ax.set_aspect('equal')
ax.set_xlabel('W y: along the turntable axis (+ is up on the head)', fontsize=9)
ax.set_ylabel('W z', fontsize=9)
ax.set_title('True section at x -27 (through a block screw, fan folded)', fontsize=11)
ax.tick_params(labelsize=8)

# 5. the cut layout on the 3 mm blank (cut pose: X = W x, Y = -W z; +y face up)
ax = fig.add_subplot(2, 3, 5)
lay = info['stock_layout']
bw, bh, _ = lay['blank']
ax.add_patch(Rectangle((0, 0), bw, bh, fc=(0.88, 0.89, 0.92), ec='k', lw=1.2))
P = np.c_[out[:, 0], -out[:, 1]]
mn = P.min(0)


def place(pts, x0, y0, mirror):
    q = np.c_[np.asarray(pts)[:, 0], -np.asarray(pts)[:, 1]]
    if mirror:
        q = np.c_[-q[:, 0], q[:, 1]]
        m = np.c_[-P[:, 0], P[:, 1]].min(0)
    else:
        m = mn
    return q - m + [x0, y0]


for slot in lay['parts']:
    x0, y0, mir = slot['x0'], slot['y0'], slot['mirrored']
    is_l2 = slot['part'].startswith('L2')
    ax.add_patch(Polygon(place(out, x0, y0, mir), closed=True, fc=ALU2_C if is_l2 else ALU_C, ec='k', lw=1))
    for w in FE['windows']:
        ax.add_patch(Polygon(place(w, x0, y0, mir), closed=True, fc='white', ec='k', lw=0.6))
    ax.add_patch(Polygon(place(FE['light'], x0, y0, mir), closed=True, fc='white', ec='k', lw=0.6))
    if is_l2:
        ax.add_patch(Polygon(place(FE['hex_L2'], x0, y0, mir), closed=True, fc='white', ec='k', lw=0.6))
        for x, z, d, D in FE['csk_L2']:
            c = place([[x, z]], x0, y0, mir)[0]
            ax.add_patch(Circle(c, D / 2, fc=(0.85, 0.87, 0.9), ec='k', lw=0.6))
            ax.add_patch(Circle(c, d / 2, fc='white', ec='k', lw=0.6))
    else:
        for n_ in FE['necks_L1']:
            ax.add_patch(Polygon(place(n_, x0, y0, mir), closed=True, fc='white', ec='none'))
        for x, z, d in FE['holes_L1']:
            ax.add_patch(Circle(place([[x, z]], x0, y0, mir)[0], d / 2, fc='white', ec='k', lw=0.6))
    c = place(out, x0, y0, mir).mean(0)
    ax.text(c[0], y0 + lay['part_box'][1] + 1.5, slot['part'], ha='center', fontsize=8)
for cx, cy in ((3, 3), (bw - 3, 3), (3, bh - 3), (bw - 3, bh - 3)):
    ax.add_patch(Rectangle((cx - 3, cy - 3), 6, 6, fc=(0.3, 0.3, 0.35), ec='none', alpha=0.5))
ax.text(bw / 2, bh + 4.5, 'one 3 mm 6061 blank, %.0f x %.0f (both wings); one wing: %.0f x %.0f'
        % (bw, bh, lay['one_wing_blank'][0], lay['one_wing_blank'][1]), ha='center', fontsize=9.5, weight='bold')
ax.text(bw / 2, -5, 'face up = the +y face (L2\'s countersinks). Tape + corner clamps, no tabs, outlines last.',
        ha='center', fontsize=8.5)
ax.set_xlim(-4, bw + 4); ax.set_ylim(-9, bh + 8)
ax.set_aspect('equal')
ax.axis('off')
ax.set_title('Cut layout on the stock, seen from above as clamped (as the cut-pose STEPs sit:\n'
             'X = W x, Y = -W z, so each arm\'s top edge faces -Y)', fontsize=11)

# 6. numbers
ax = fig.add_subplot(2, 3, 6)
ax.axis('off')
r = stren['ratio_to_today']
m = info['mass_g']
tip = stren['fan_tip_under_3g']
pk = stren['stress_3g_plus_stall']['s0']['peak']
lines = ['Against today\'s printed sector (12.5 PLA), beam from the hub to the nuts',
         '                         in plane   out of plane   twist',
         '  2 x 3, glued (638)      %4.1f x      %4.2f x      %4.2f x' % (r['bonded']['k_in_N_per_mm'], r['bonded']['k_out_N_per_mm'], r['bonded']['k_torsion_Nmm_per_rad']),
         '  2 x 3, loose            %4.1f x      %4.2f x      %4.2f x' % (r['unbonded']['k_in_N_per_mm'], r['unbonded']['k_out_N_per_mm'], r['unbonded']['k_torsion_Nmm_per_rad']),
         '  one 3 (not enough)      %4.1f x      %4.2f x      %4.2f x' % (r['one3']['k_in_N_per_mm'], r['one3']['k_out_N_per_mm'], r['one3']['k_torsion_Nmm_per_rad']),
         '',
         'What it means: a 3 g jolt on the %.0f g wing bends the arm so the' % stren['wing']['s0']['mass_g'],
         'fan tip moves %.3f mm (glued) / %.3f mm (loose); today %.3f mm.' % (tip['bonded']['tip_mm'], tip['unbonded']['tip_mm'], tip['old']['tip_mm']),
         'The turntable already has 0.5 mm of axial play.',
         'Stress, 3 g + the servo\'s stall: %.1f MPa at most (loose), 6061 yields at 240+.' % pk['sigma_unbonded'],
         '',
         'Weight: today %.1f g (sector + 3 inserts)' % m['today_total'],
         '        new  %.1f g (L1 %.1f, L2 %.1f, gear %.1f, hardware %.1f)' % (
             m['new_total'], m['new']['arm_L1'], m['new']['arm_L2'], m['new']['gear_print'],
             m['new_total'] - m['new_without_hardware']),
         '        the lightening window takes %.2f g off each layer' % m['lightening_window_saves_per_layer'],
         '']
if chk:
    ms = chk['mesh_summary']
    lines += ['Checks (%d poses, beta %.1f..%.1f, %.1f deg steps; fan s 0/6/12):' % (chk['poses'], chk['beta_range'][0], chk['beta_range'][1], chk['beta_step']),
              '  clashes: %d (25T at 6 past in: %.1f mm3, today %.1f)   touching where not meant: %d' % (len(chk['clashes']), chk['mesh_summary']['gear_max_overlap_mm3'], chk['mesh_summary']['today_max_overlap_mm3'], len(chk['unintended_touch'])),
              '  25T mesh: overlap beyond today %.3f mm3; not held at: %s' % (ms['max_overlap_beyond_today_mm3'], ms['gear_not_in_mesh'] or 'none')]
ax.text(0.0, 1.0, '\n'.join(lines), va='top', family='DejaVu Sans Mono', fontsize=10.5)
plt.tight_layout(rect=(0, 0, 1, 0.96))
p = os.path.join(HERE, 'arm_A3.png')
plt.savefig(p, dpi=100)
print(p)
