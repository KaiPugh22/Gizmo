"""
Checks one oak job's programs (top, then bottom turned like a page) in a height map against the parts as designed
(real/, holes and all), as eye_back_check.py does for the eye back, for Kai's holding with no tabs. README.md.

    ~/.local/share/crown-cad/bin/python -I oak_check.py <job>

Overcut, wood left, every outline cut right through all round (the parts end on the tape), no hole through a part
that isn't designed, openings through, rapids into wood, T3's shank against wood, the collet nut's clearance, and the
same run with the zero off by 0.5 in X, Y and Z (skill, 2026-12-06).
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
B1 = os.path.normpath(os.path.join(HERE, '..', 'block1'))
EBD = os.path.normpath(os.path.join(HERE, '..', 'eye_back'))


def main(job):
    os.environ['BLOCK1_LAYOUT'] = os.path.join(HERE, job, 'layout.json')
    for p in (B1, EBD):
        sys.path.insert(0, p)
    import nc_sim as N
    import numpy as np
    import eye_back_check as EC
    from scipy.ndimage import minimum_filter, maximum_filter, label, distance_transform_edt, binary_fill_holes, binary_erosion
    d = os.path.join(HERE, 'nc', job)
    two = N.LAY['sides'] == 2
    fa, fb = os.path.join(d, job + '_TOP.cnc'), os.path.join(d, job + '_BOTTOM_page.cnc')
    A = open(fa).read().splitlines()
    Bl = open(fb).read().splitlines() if two else []
    N.LAY['parts_dir'] = os.path.join(HERE, job, 'real')
    top, bot = N.envelopes()
    inside = np.isfinite(top)
    m_top, m_bot = (lambda x, y: (x, y)), N.bottom_xy
    s1, rapA, rubA = EC.simulate(A, m_top)
    nutA = EC.simulate.nut
    if two:
        s2, rapB, rubB = EC.simulate(Bl, m_bot)
        nutB = EC.simulate.nut
    else:
        s2, rapB, rubB, nutB = np.zeros_like(s1), [], [], [99.0, 0]
    z_top, z_bot = N.T + s1, -s2
    top_ok = minimum_filter(np.where(inside, top, -1e9), size=5)
    bot_ok = maximum_filter(np.where(inside, bot, 1e9), size=5)
    g1 = inside & (z_top < top_ok - 0.05)
    g2 = inside & (z_bot > bot_ok + 0.05)
    rep = {'job': job, 'programs': [os.path.basename(fa)] + ([os.path.basename(fb)] if two else [])}
    for nm, g, err in (('from_top', g1, top_ok - z_top), ('from_bottom', g2, z_bot - bot_ok)):
        rep['overcut_' + nm] = dict(cells=int(g.sum()), worst=round(float(np.max(np.where(g, err, 0))), 3), spots=EC.spots(g, err))
    ops = json.load(open(os.path.join(HERE, job, 'ops.json')))['ops']
    X, Y = np.meshgrid((np.arange(s1.shape[0]) + 0.5) * N.PX, (np.arange(s1.shape[1]) + 0.5) * N.PX, indexing='ij')
    pil = np.zeros_like(inside)
    for o in ops:                                    # the M2 pilots are spotted and drilled by hand
        if o['kind'] == 'spot':
            pil |= np.hypot(X - o['x'], Y - o['y']) <= o['d'] / 2 + 0.5
    # a wall's own edge cells (within 0.2 of a step in the model) are the grid, not wood left
    tz = np.where(inside, top, np.nan); bz = np.where(inside, bot, np.nan)
    flat_t = inside & ~pil & ((maximum_filter(np.nan_to_num(tz, nan=-1e3), size=5) - minimum_filter(np.nan_to_num(tz, nan=1e3), size=5)) < 0.3)
    flat_b = inside & ~pil & ((maximum_filter(np.nan_to_num(bz, nan=-1e3), size=5) - minimum_filter(np.nan_to_num(bz, nan=1e3), size=5)) < 0.3)
    lt = np.where(inside, z_top - top, 0)
    lb = np.where(inside, bot - z_bot, 0) if two else np.where(inside, bot - 0.0, 0)
    rep['left_on_top_p95'] = round(float(np.percentile(lt[inside], 95)), 3)
    rep['left_on_top_over_0.3'] = EC.spots(flat_t & (lt > 0.3), lt)
    if two:
        rep['left_below_p95'] = round(float(np.percentile(lb[inside], 95)), 3)
        rep['left_below_over_0.3'] = EC.spots(flat_b & (lb > 0.3), lb)
    else:
        rep['bottom'] = 'one setup: the part sits on the tape, its underside is the board as it came (%.2f under its own bottom)' % float(np.nanmin(bot))
    sil = inside
    dist = distance_transform_edt(~sil) * N.PX
    band = (dist > 0.3) & (dist < 1.5) & ~pil
    through = z_top <= z_bot + 1e-6
    rep['outline_band_cut_through_pct'] = round(100.0 * float((band & through).sum()) / max(1, band.sum()), 2)
    lab, k = label(band & ~through)
    rep['outline_band_bridges'] = int(k)
    core = binary_erosion(sil, iterations=2)                   # a hole's or the outline's own edge cell is not a hole through
    rep['cut_through_inside_part_cells'] = int((core & through).sum())
    opening = binary_erosion(binary_fill_holes(sil) & ~sil, iterations=3)
    for o in ops:                                    # the M2 pilots are spotted and drilled by hand: not openings to cut
        if o['kind'] == 'spot':
            opening &= np.hypot(X - o['x'], Y - o['y']) > o['d'] / 2 + 0.3
    stuck = opening & (z_top > z_bot + 0.05)
    rep['openings_not_through_mm2'] = round(float(stuck.sum() * N.PX ** 2), 2)
    rep['rapids_into_wood'] = [len(rapA), len(rapB)]
    rep['t3_shank_rubs'] = [len(rubA), len(rubB)]
    rep['collet_nut_least_clearance'] = [round(nutA[0], 2), round(nutB[0], 2)]
    rep['collet_nut_moves_under_1mm'] = [int(nutA[1]), int(nutB[1])]
    audit = {}
    for lbl, sh in (('X+0.5', (0.5, 0, 0)), ('X-0.5', (-0.5, 0, 0)), ('Y+0.5', (0, 0.5, 0)), ('Y-0.5', (0, -0.5, 0)), ('Z-0.5', (0, 0, -0.5))):
        _, ra, ua = EC.simulate(A, m_top, sh)
        rb, ub = ([], [])
        if two:
            _, rb, ub = EC.simulate(Bl, m_bot, sh)
        bad = [c for c in ra + rb if c[4] > 0.1]
        audit[lbl] = dict(rapids_over_0_1=len(bad), worst_rapid=round(max([c[4] for c in ra + rb] or [0]), 3),
                          t3_rubs=len(ua) + len(ub), worst=sorted(bad, key=lambda c: -c[4])[:3])
    rep['zero_off_audit'] = audit
    for f in [fa] + ([fb] if two else []):
        r = subprocess.run([sys.executable, '-I', os.path.join(B1, 'nc_time.py'), f], capture_output=True, text=True)
        rep['time_' + os.path.basename(f)] = r.stdout.strip().splitlines()[0] if r.stdout else r.stderr[-300:]
    problems = []
    for k_ in ('left_on_top_over_0.3', 'left_below_over_0.3'):
        big = [sp for sp in rep.get(k_, []) if sp['mm2'] > 0.5]
        if big:
            problems.append('wood left (%s): %s' % (k_, big[:3]))
    for nm in ('from_top', 'from_bottom'):
        if rep['overcut_' + nm]['cells'] and rep['overcut_' + nm]['worst'] > 0.1:
            problems.append('overcut %s: %d cells, worst %.2f' % (nm, rep['overcut_' + nm]['cells'], rep['overcut_' + nm]['worst']))
    if rep['outline_band_cut_through_pct'] < 99.5 or rep['outline_band_bridges']:
        problems.append('outline not through all round: %.1f%%, %d bridges' % (rep['outline_band_cut_through_pct'], rep['outline_band_bridges']))
    if rep['cut_through_inside_part_cells'] > 20:
        problems.append('%d cells cut right through inside a part' % rep['cut_through_inside_part_cells'])
    if rep['openings_not_through_mm2'] > 0.5:
        problems.append('openings not through: %.1f mm2' % rep['openings_not_through_mm2'])
    if sum(rep['rapids_into_wood']):
        problems.append('rapids into wood: %s' % rep['rapids_into_wood'])
    if sum(rep['t3_shank_rubs']):
        problems.append('T3 shank rubs: %s' % rep['t3_shank_rubs'])
    if min(rep['collet_nut_least_clearance']) < 1.0:
        problems.append('collet nut within %.2f of the wood' % min(rep['collet_nut_least_clearance']))
    for lbl, a in audit.items():
        if a['rapids_over_0_1'] or a['t3_rubs']:
            problems.append('zero %s: %d rapids into wood, %d T3 rubs' % (lbl, a['rapids_over_0_1'], a['t3_rubs']))
    rep['problems'] = problems
    np.savez_compressed(os.path.join(d, job + '_sim.npz'), z_top=z_top, z_bot=z_bot, top=top, bot=bot)
    json.dump(rep, open(os.path.join(d, job + '_check.json'), 'w'), indent=1)
    try:
        from PIL import Image
        def shade(z, lo, hi):
            a = np.clip((z - lo) / (hi - lo), 0, 1)
            return (np.stack([a * 0.8 + 0.1, a * 0.6 + 0.1, a * 0.4 + 0.1], -1) * 255).astype(np.uint8)
        im1 = shade(np.rot90(z_top), 0, N.T)
        im2 = shade(np.rot90(-z_bot[::-1, :]), -N.T, 0)
        img = np.concatenate([im1, np.full((im1.shape[0], 20, 3), 255, np.uint8), im2], axis=1) if two else im1
        Image.fromarray(img).save(os.path.join(d, job + '_sim.png'))
    except Exception as e:
        print('picture skipped:', e)
    print(json.dumps(rep, indent=1, default=str))
    return rep


if __name__ == '__main__':
    r = main(sys.argv[1])
    sys.exit(1 if r['problems'] else 0)
