"""
The oak cup's back (the bottom side), a second finishing pass with T2 after eye_back_cup_BOTTOM_page_load.cnc, in the
same clamping. Kai, 2026-12-11: "make another toolpath to finish off the steps, contouring the other way, using like
the V-bit ... and also like marking where the holes need to go for the loops" (the bottom side; the fishing-eye bolts).

The bottom's 3D finish ran its rows along X; these run along Y, 0.3 apart (T2's tip), only where the back slopes
(2 to 25 deg: the steps are on the slopes, flat floors have none). T2 is the 30 deg V-bit with a 0.3 tip, modelled for
OpenCAMLib as a ball 0.3 on a 15 deg cone, lifted 0.06 so its flat tip never digs on a slope up to 25 deg. Then a
centre mark at each fishing-eye bolt hole.

Z0 is the faced bottom (the raw bottom was faced 2.77 away): every height here is the bottom program's + 2.77.

    ~/.local/share/crown-cad/bin/python -I vbit_cross.py
"""
import json
import math
import os
import subprocess
import sys

import numpy as np

S_DIR = os.path.dirname(os.path.abspath(__file__))
EYE = os.path.dirname(S_DIR)
B1 = os.path.join(os.path.dirname(EYE), 'block1')
os.environ['BLOCK1_LAYOUT'] = os.path.join(S_DIR, 'cup', 'layout.json')
sys.path[:0] = [EYE, B1]
import nc_sim as N            # noqa: E402
import ocl_finish as OF       # noqa: E402
import holes_nc as H          # noqa: E402
import by_part_nc as BP       # noqa: E402

NAME = 'eye_back_cup'
OUT = os.path.join(S_DIR, 'nc', 'cup', 'eye_back_cup_BOTTOM_2_vbit_cross_and_marks_T2.cnc')
ROW, SPACING = 0.3, 0.15
TIP_R, HALF = 0.15, 15.0
LIFT = 0.06
SLOPE_MIN, SLOPE_MAX = 2.0, 25.0
F, S = 1200, 12000
Z_LINK = 2.0
MARK_DEPTH, F_MARK = 0.8, 150
TOUCH = (4.0, 44.0)


def main():
    rep = json.load(open(os.path.join(S_DIR, 'nc', 'cup', NAME + '.json')))
    FB = rep['faced_bottom']
    data, pts = OF.machine_stl(NAME, 'bottom')
    cache = os.path.join(S_DIR, 'cup', 'vbit')
    os.makedirs(cache, exist_ok=True)
    stl = os.path.join(cache, NAME + '_bottom.stl')
    open(stl, 'wb').write(data)
    x0, y0 = pts[:, :2].min(0)
    x1, y1 = pts[:, :2].max(0)
    xs = np.arange(x0 + TIP_R, x1 - TIP_R + 1e-9, ROW)
    ys = np.arange(y0, y1 + 1e-9, SPACING)
    X, Y = np.meshgrid(xs, ys, indexing='ij')
    job = dict(stl=stl, dia=3.175, length=5.36, cutter=dict(type='ballcone', ball_dia=2 * TIP_R, half_angle_deg=HALF),
               points=np.c_[X.ravel(), Y.ravel()].tolist())
    jp, op = os.path.join(cache, 'job.json'), os.path.join(cache, 'out.json')
    json.dump(job, open(jp, 'w'))
    subprocess.run([OF.OCL_PY, '-I', OF.OCL_SCRIPT, jp, op], check=True)
    Z = np.array(json.load(open(op))['points'])[:, 2].reshape(X.shape)
    zmin = pts[:, 2].min()
    on = Z > zmin + 0.05                                   # over the part (off it the cutter drops to nothing)
    gx, gy = np.gradient(Z, ROW, SPACING)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    want = on & (slope >= SLOPE_MIN) & (slope <= SLOPE_MAX)
    # a 3x3 erosion of "on": stay a row off the part's edge, where the cutter would ride down the side
    from scipy.ndimage import binary_erosion, binary_dilation
    want &= binary_erosion(on, iterations=2)
    want = binary_dilation(want, iterations=1) & binary_erosion(on, iterations=2) & (slope <= SLOPE_MAX)
    Zc = Z + LIFT + FB                                     # program Z: from the faced bottom
    passes = []
    flip = False
    for i in range(len(xs)):
        m = want[i]
        if not m.any():
            continue
        idx = np.nonzero(m)[0]
        runs = np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1)
        col = [np.c_[np.full(len(r), xs[i]), ys[r], Zc[i, r]] for r in runs if len(r) >= 3]
        if flip:
            col = [c[::-1] for c in col[::-1]]
        passes += col
        flip = not flip
    # the fishing-eye bolt holes, marked on the back
    ops = json.load(open(os.path.join(S_DIR, 'cup', 'ops.json')))['ops']
    nuts = [o for o in ops if o['kind'] == 'nut']
    marks = []
    for o in nuts:
        mx, my = N.bottom_xy(o['x'], o['y'])
        zs = -o['z_bot_mouth'] + FB                        # the back face there, from the faced bottom
        marks.append((mx, my, zs))
    W, L = N.W, N.L
    lines = ['(eye back - oak cup - BOTTOM SIDE, PART 2: T2 cross pass over the sloped back, rows along Y, then the fishing-eye '
             'bolt marks - run after eye_back_cup_BOTTOM_page_load.cnc in the SAME CLAMPING; tools: T2 (1 tool load))',
             '(Z0 HERE = THE FACED BOTTOM: the raw bottom was faced %.2f away. Touch off on the faced frame at X%.0f Y%.0f, set '
             'Z0 there. XY0 as the bottom file: the front-left corner as it sits)' % (FB, TOUCH[0], TOUCH[1]),
             '(T2, the 30 deg V-bit, 0.3 tip: rows %.1f apart along Y at F%d, only where the back slopes %.0f to %.0f deg, %.2f '
             'proud of the surface so the flat tip never digs; then a %.1f deep mark at each fishing-eye bolt hole)'
             % (ROW, F, SLOPE_MIN, SLOPE_MAX, LIFT, MARK_DEPTH)]
    A = lines + BP.START + H.tool_block(2, S, 'T2 - 30 deg V-bit, 0.3 tip: the cross pass, then the marks')[1:]
    A += ['', '(The cross pass: %d stretches along Y)' % len(passes), 'G0 Z15.0']
    for P in passes:
        A += ['G0 Z%.1f' % Z_LINK, 'G0 X%.3f Y%.3f' % (P[0, 0], P[0, 1]), 'G0 Z%.3f' % (P[0, 2] + 0.5),
              'G1 Z%.3f F300' % P[0, 2]]
        A += ['G1 X%.3f Y%.3f Z%.3f F%d' % (q[0], q[1], q[2], F) if k == 0 else 'G1 X%.3f Y%.3f Z%.3f' % tuple(q)
              for k, q in enumerate(P[1:])]
        A.append('G0 Z%.1f' % Z_LINK)
    A += ['', '(The fishing-eye bolt holes, marked on the back: %d)' % len(marks)]
    for mx, my, zs in marks:
        A += ['G0 Z%.1f' % Z_LINK, 'G0 X%.3f Y%.3f' % (mx, my), 'G0 Z%.3f' % (zs + 1.0),
              'G1 Z%.3f F%d' % (zs - MARK_DEPTH, F_MARK), 'G0 Z%.1f' % Z_LINK]
    A += ['G0 Z15.0'] + H.end_block() + ['G28', 'M30', '']
    open(OUT, 'w').write('\n'.join(A))
    # check: the V-bit against the part's back, from the height map (program Z)
    top_env, bot_env = N.envelopes()
    px = N.PX
    surf = np.where(np.isfinite(bot_env), -bot_env + FB, -1e9)   # program Z of the part's back, model cells
    rr = int(math.ceil(1.5875 / px))
    oi, oj = np.meshgrid(np.arange(-rr, rr + 1), np.arange(-rr, rr + 1), indexing='ij')
    dist = np.hypot(oi, oj) * px
    keep = dist <= 1.5875
    oi, oj, dist = oi[keep], oj[keep], dist[keep]
    rise = np.where(dist <= TIP_R, 0.0, (dist - TIP_R) / math.tan(math.radians(HALF)))
    worst, n_bad = 0.0, 0
    allp = np.vstack(passes) if passes else np.zeros((0, 3))
    for k0 in range(0, len(allp), 4000):
        P = allp[k0:k0 + 4000]
        mx_, my_ = N.bottom_xy(P[:, 0], P[:, 1])
        ci, cj = np.round(np.asarray(mx_) / px).astype(int), np.round(np.asarray(my_) / px).astype(int)
        need = np.full(len(P), -1e9)
        for a, b, h in zip(oi, oj, rise):
            ii, jj = np.clip(ci + a, 0, surf.shape[0] - 1), np.clip(cj + b, 0, surf.shape[1] - 1)
            need = np.maximum(need, surf[ii, jj] - h)
        d = need - P[:, 2]
        worst = max(worst, float(d.max()))
        n_bad += int((d > 0.05).sum())
    t = subprocess.run([sys.executable, '-I', os.path.join(B1, 'nc_time.py'), OUT], capture_output=True, text=True).stdout
    res = dict(program=os.path.relpath(OUT, os.path.dirname(os.path.dirname(EYE))), stretches=len(passes), points=len(allp),
               marks=[[round(a, 2), round(b, 2), round(c, 2)] for a, b, c in marks], faced_bottom=FB,
               gouge_worst_mm=round(worst, 3), points_over_0_05=n_bad, time=t.strip().splitlines()[0] if t.strip() else None,
               xy_range=[round(float(allp[:, 0].min()), 1), round(float(allp[:, 0].max()), 1), round(float(allp[:, 1].min()), 1),
                         round(float(allp[:, 1].max()), 1)] if len(allp) else None,
               z_range=[round(float(allp[:, 2].min()), 2), round(float(allp[:, 2].max()), 2)] if len(allp) else None)
    print(json.dumps(res, indent=1))
    json.dump(res, open(OUT.replace('.cnc', '_check.json'), 'w'), indent=1)
    sys.exit(1 if n_bad else 0)


if __name__ == '__main__':
    main()
