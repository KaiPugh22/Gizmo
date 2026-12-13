"""Run every review check on one posted file and write review/out_<name>.json."""
import sys, os, json, re
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rsim, review

FILES = {
 'tops_1': ('../nc/tops/tops_1_both_tops_T2_T1.cnc', 73.2, 132.5, 3.0, 'top', 'R,L'),
 'tops_2': ('../nc/tops/tops_2_right_top_alone_T2_T1.cnc', 52.1, 82.6, 3.0, 'top', 'R'),
 'tops_3': ('../nc/tops/tops_3_left_top_alone_T2_T1.cnc', 73.2, 83.1, 3.0, 'top', 'L'),
 'layers2_1': ('../nc/layers2/layers2_1_all_four_2mm_T2_T1.cnc', 122.6, 153.5, 2.0, None, 'R_mid,R_bot,L_mid,L_bot'),
 'layers2_2': ('../nc/layers2/layers2_2_right_mid_alone_T2_T1.cnc', 52.1, 82.6, 2.0, 'mid', 'R'),
 'layers2_3': ('../nc/layers2/layers2_3_right_bot_alone_T2_T1.cnc', 52.1, 82.6, 2.0, 'bot', 'R'),
 'layers2_4': ('../nc/layers2/layers2_4_left_mid_alone_T2_T1.cnc', 73.2, 83.1, 2.0, 'mid', 'L'),
 'layers2_5': ('../nc/layers2/layers2_5_left_bot_alone_T2_T1.cnc', 73.2, 83.1, 2.0, 'bot', 'L'),
}

def go(name):
    path, W, L, T, layer, sides = FILES[name]
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, path)
    review.MASKS.clear()
    if layer is None:
        # mixed layers: mid and bot are the same shape; review as mid with keys R_mid.. then check names
        keys = sides.split(',')
        o, G, moves, lab = review.main(path, W, L, T, 'mid', keys)
    else:
        o, G, moves, lab = review.main(path, W, L, T, layer, sides.split(','))
    masks = dict(review.MASKS)
    # ---- held until the last lap
    lines = open(path).read().splitlines()
    last = [(i + 1, l) for i, l in enumerate(lines) if 'LAST LAP' in l]
    free_start = min(i + 1 for i, l in enumerate(lines) if l.startswith('(FREEING LAST'))
    o['last_laps'] = [l[:40] for i, l in last]
    # nothing but freeing after the first freeing lap
    after = [l for l in lines[free_start - 1:] if l.startswith('(') and 'freeing' not in l.lower() and 'T2' not in l]
    o['non_freeing_comments_after_freeing_start'] = after[:5]
    held = []
    snap_lines = [free_start] + [i for i, l in last]
    for k, ln in enumerate(snap_lines):
        Gs, rep, _, _, _, _ = rsim.run(path, W, L, T, stop_at_line=ln)
        metal = Gs.H > -T + 0.005
        lb, n = ndi.label(metal)
        X = Gs.xs[:, None]; Y = Gs.ys[None, :]
        frame = set(np.unique(lb[Gs.inb & metal & ((X < 0.5) | (Y < 0.5))]).tolist()) - {0}
        sizes = ndi.sum(metal, lb, range(1, n + 1)) * Gs.px ** 2
        loose = [round(float(s), 1) for i, s in enumerate(sizes) if (i + 1) not in frame]
        rec = dict(line=ln, what=lines[ln - 1][:50], pieces_not_frame_mm2=loose)
        # which parts are still held
        rec['held'] = {key: bool(set(np.unique(lb[m & metal]).tolist()) - {0} <= frame) for key, m in masks.items()}
        held.append(rec)
    o['held_snapshots'] = held
    exp_loose = 0
    for rec in held:
        if len(rec['pieces_not_frame_mm2']) != exp_loose:
            o['problems'].append('at line %d (%s) %d pieces are loose, expected %d: %s' % (rec['line'], rec['what'], len(rec['pieces_not_frame_mm2']), exp_loose, rec['pieces_not_frame_mm2']))
        if rec is not held[0]:
            exp_loose += 1
    # ---- the zero off
    offs = {}
    for off in [(0.5, 0, -0.5), (0, 0.5, -0.5), (0.5, 0.5, -0.5), (-0.5, -0.5, -0.5), (-0.5, 0.5, 0), (0, 0, -0.5)]:
        Go, rep, _, _, _, _ = rsim.run(path, W, L, T, off=off)
        air = [a for a in rep['air_feed_cuts'] if 'F600' in a[2] or (' X' not in a[2] and ' Y' not in a[2])]
        X = Go.xs[:, None]; Y = Go.ys[None, :]
        cl = int(((Go.Zmin < -0.001) & ((Y < 5) | (Y > L - 5))).sum())
        offs[str(off)] = dict(rapid_hits=rep['rapid_hits'][:3], plunges=rep['plunges'][:3], air_cuts=air[:3],
                              clamp_band_cells=cl, load_max=round(max(l[0] for l in rep['loads']), 4))
        if rep['rapid_hits'] or rep['plunges'] or air or cl:
            o['problems'].append('zero off %s: rapids %d plunges %d air-feed cuts %d clamp cells %d' % (off, len(rep['rapid_hits']), len(rep['plunges']), len(air), cl))
    o['zero_off'] = offs
    json.dump(o, open(os.path.join(here, 'out_%s.json' % name), 'w'), indent=1, default=str)
    print(name, 'problems:', o['problems'])

if __name__ == '__main__':
    for n in sys.argv[1:]:
        go(n)
