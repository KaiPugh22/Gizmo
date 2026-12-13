"""Reviewer's own checks of the posted wing_alu5 programs. Run: crown-cad python -I review.py JOB"""
import sys, os, json, math, re, time
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsim as G

HERE = os.path.dirname(os.path.abspath(__file__))
NC = os.path.join(HERE, '..', 'nc')
STEP = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/step'
SF = {('leaf', 'R'): STEP + '/leaf_alu.step', ('leaf', 'L'): STEP + '/left/leaf_alu_L.step',
      ('clamp', 'R'): STEP + '/cassette_clamp.step', ('clamp', 'L'): STEP + '/left/cassette_clamp_L.step',
      ('cap', 'R'): STEP + '/cap.step', ('cap', 'L'): STEP + '/left/cap_L.step'}


def header_blank(path):
    txt = open(path).read(3000)
    m = re.search(r'BLANK ([\d.]+) x ([\d.]+) x ([\d.]+)', txt)
    return tuple(float(v) for v in m.groups())


def safety(recs, path, W, L, T, bands=5.0):
    """Rapid, tool change, travel, depth, feed, engagement checks."""
    out = dict(file=os.path.basename(path), issues=[], stats={})
    after_m6 = False
    lo = [1e9] * 3; hi = [-1e9] * 3
    by_tool = {}
    for r in recs:
        if r['kind'] == 'M6':
            after_m6 = True; continue
        p0, p1 = r['p0'], r['p1']
        moved_xy = abs(p0[0] - p1[0]) > 1e-9 or abs(p0[1] - p1[1]) > 1e-9
        if after_m6 and moved_xy:
            if min(p0[2], p1[2]) < 15:
                out['issues'].append('first XY move after M6 at Z%.2f (line %d)' % (min(p0[2], p1[2]), r['line']))
            out['stats'].setdefault('first_xy_after_m6_z', []).append(round(min(p0[2], p1[2]), 3))
            after_m6 = False
        if r['known'] and all(r['known']) or True:
            for p in (p1,):
                for i in range(3):
                    lo[i] = min(lo[i], p[i]); hi[i] = max(hi[i], p[i])
        t = r['tool']
        st = by_tool.setdefault(t, dict(maxdepth_cut=0, min_z=9, max_f=0, shank=-9, slot_depth_max=0, worst=[]))
        st['min_z'] = min(st['min_z'], p1[2])
        if r['kind'] == 'G0':
            if r['rapid_in'] > 1e-3:
                out['issues'].append('G0 into material by %.3f at line %d' % (r['rapid_in'], r['line']))
            if moved_xy and min(p0[2], p1[2]) < 1.0:
                out['issues'].append('XY rapid at Z%.2f line %d' % (min(p0[2], p1[2]), r['line']))
            # rapids over clamp bands below clamp height (14 over plate)
            for p in (p0, p1):
                if (p[1] < bands + 1.5875 or p[1] > L - bands - 1.5875) and p[2] < 15 and moved_xy:
                    out['issues'].append('rapid over clamp band at Z%.1f Y%.2f line %d' % (p[2], p[1], r['line']))
        else:
            st['max_f'] = max(st['max_f'], r['f'] or 0)
            if r['f'] and r['f'] > 1200:
                out['issues'].append('feed %.0f > 1200 line %d' % (r['f'], r['line']))
            dz = abs(p1[2] - p0[2]); dxy = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            if dz > 1e-6 and r['f'] and r['f'] * dz / math.hypot(dz, dxy) > 600.5 and r['vol'] > 0:
                pass
            if r['vol'] > 1e-6:
                st['maxdepth_cut'] = max(st['maxdepth_cut'], r['maxdepth'])
                if dxy > 0.05:
                    w = r['vol'] / (dxy * max(r['maxdepth'], 1e-3))
                    if w > 0.9 * 3.175 and t == 1:
                        st['slot_depth_max'] = max(st['slot_depth_max'], r['maxdepth'])
                    st['worst'].append((round(r['maxdepth'], 3), round(w, 3), r['f'], r['line']))
                # straight plunge into material (T1): xy small, z drops, cutting
                if dxy < 0.01 and p1[2] < p0[2] and r['maxdepth'] > 0.01:
                    out['issues'].append('straight plunge cutting %.3f deep, T%d, F%s, line %d' % (r['maxdepth'], t, r['f'], r['line']))
            if r['shank'] > 0.005:
                out['issues'].append('T%d shank/collet-side above flute in material by %.3f line %d' % (t, r['shank'], r['line']))
            # cutting moves inside clamp bands
            for p in (p0, p1):
                if (p[1] < bands + 1.5875 or p[1] > L - bands - 1.5875) and p[2] < 15:
                    out['issues'].append('cut near clamp band Y%.2f Z%.2f line %d' % (p[1], p[2], r['line']))
                    break
    for t, st in by_tool.items():
        st['worst'] = sorted(st['worst'], key=lambda w: -w[0] * w[1])[:5]
    out['travel'] = dict(lo=[round(v, 3) for v in lo], hi=[round(v, 3) for v in hi])
    out['by_tool'] = by_tool
    # dedupe
    seen = []; 
    for i in out['issues']:
        if i not in seen: seen.append(i)
    out['n_issues'] = len(seen); out['issues'] = seen[:40]
    return out


def islands(hi, T, inside):
    mat = (hi > -T + 0.02) & inside
    lab, n = ndi.label(mat)
    frame = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])) - {0}
    # frame: biggest label
    sizes = ndi.sum(np.ones_like(lab), lab, range(1, n + 1))
    big = int(np.argmax(sizes)) + 1
    return lab, n, big, sizes


def fit(sim, mask, kind, cands, top_ref=None):
    """Best (side, rotk, tx, ty) for island mask; returns sorted list of (xor_cells, side, rotk, tx, ty)."""
    ys, xs = np.nonzero(mask)
    cx = sim.x[ys].mean(); cy = sim.y[xs].mean()
    res = []
    for side in cands:
        V, Tr = G.mesh(SF[(kind, side)])
        P = V[:, :2].copy()
        for k in range(4):
            c0 = (P.min(0) + P.max(0)) / 2
            dx, dy = cx - c0[0], cy - c0[1]
            for it in range(2):
                top, bot = G.raster(SF[(kind, side)], sim, k, dx, dy)
                dm = ~np.isnan(top)
                if not dm.any():
                    break
                a, b = np.nonzero(dm)
                dx, dy = dx + cx - sim.x[a].mean(), dy + cy - sim.y[b].mean()
            t2, b2 = G.raster(SF[(kind, side)], sim, k, dx, dy)
            x = int(((~np.isnan(t2)) ^ mask).sum())
            res.append([x, side, k, dx, dy])
            P = np.c_[-P[:, 1], P[:, 0]]
    res.sort(key=lambda r: r[0])
    return res


def refine(sim, mask, kind, side, k, dx, dy):
    best = None
    for sx in np.arange(-0.1, 0.1001, 0.025):
        for sy in np.arange(-0.1, 0.1001, 0.025):
            t2, _ = G.raster(SF[(kind, side)], sim, k, dx + sx, dy + sy)
            x = int(((~np.isnan(t2)) ^ mask).sum())
            if best is None or x < best[0]:
                best = (x, dx + sx, dy + sy)
    return best


def compare(sim, hi_top, lo_bot, isl_mask, kind, side, k, tx, ty, T, zoff_top):
    """hi_top: sim top Z; lo_bot: sim bottom Z (or -T). design z -> Z = z + zoff_top."""
    top, bot = G.raster(SF[(kind, side)], sim, k, tx, ty)
    dm = ~np.isnan(top)
    px = sim.px
    dt_in = ndi.distance_transform_edt(dm) * px
    dt_out = ndi.distance_transform_edt(~dm) * px
    Dt = top + zoff_top; Db = bot + zoff_top
    r = {}
    over = dm & (hi_top < Dt - 0.03)
    r['overcut_top_cells'] = int(over.sum())
    r['overcut_top_max_xy_mm'] = round(float(dt_in[over].max()), 3) if over.any() else 0.0
    deep = over & (dt_in > 0.11)
    r['overcut_top_beyond_grid_cells'] = int(deep.sum())
    r['overcut_top_beyond_grid_max_z'] = round(float((Dt - hi_top)[deep].max()), 3) if deep.any() else 0.0
    if deep.any():
        ii = np.argwhere(deep)
        r['overcut_top_beyond_grid_at'] = [(round(float(sim.x[a]), 2), round(float(sim.y[b]), 2)) for a, b in ii[:: max(1, len(ii) // 6)][:6]]
    overb = dm & (lo_bot > Db + 0.03)
    r['overcut_bot_cells'] = int(overb.sum())
    deepb = overb & (dt_in > 0.11)
    r['overcut_bot_beyond_grid_cells'] = int(deepb.sum())
    r['overcut_bot_beyond_grid_max_z'] = round(float((lo_bot - Db)[deepb].max()), 3) if deepb.any() else 0.0
    if deepb.any():
        ii = np.argwhere(deepb)
        r['overcut_bot_at'] = [(round(float(sim.x[a]), 2), round(float(sim.y[b]), 2)) for a, b in ii[:: max(1, len(ii) // 6)][:6]]
    mat = (hi_top - lo_bot > 0.02)
    left = isl_mask & mat & ~dm
    r['material_where_none_cells'] = int(left.sum())
    r['material_where_none_max_xy_mm'] = round(float(dt_out[left].max()), 3) if left.any() else 0.0
    if left.any():
        big = left & (dt_out > 0.11)
        lab, n = ndi.label(big)
        blobs = []
        for i in range(1, n + 1):
            ii = np.argwhere(lab == i)
            blobs.append(dict(cells=len(ii), mm2=round(len(ii) * px * px, 3), max_xy=round(float(dt_out[lab == i].max()), 3),
                              at=(round(float(sim.x[ii[:, 0]].mean()), 2), round(float(sim.y[ii[:, 1]].mean()), 2)),
                              max_height=round(float((hi_top - lo_bot)[lab == i].max()), 3)))
        r['leftover_blobs'] = sorted(blobs, key=lambda b: -b['mm2'])[:12]
    # surface height errors well inside
    core = dm & (dt_in > 0.11)
    dtop = (hi_top - Dt)[core]
    r['top_left_above_design_max'] = round(float(dtop.max()), 3)
    r['top_left_above_design_p99'] = round(float(np.percentile(dtop, 99)), 3)
    ab = core & (hi_top - Dt > 0.03)
    if ab.any():
        lab, n = ndi.label(ab)
        blobs = []
        for i in range(1, n + 1):
            ii = np.argwhere(lab == i)
            if len(ii) < 3: continue
            blobs.append(dict(mm2=round(len(ii) * px * px, 3), max_dz=round(float((hi_top - Dt)[lab == i].max()), 3),
                              at=(round(float(sim.x[ii[:, 0]].mean()), 2), round(float(sim.y[ii[:, 1]].mean()), 2)),
                              design_z=round(float(top[lab == i].mean()), 3)))
        r['top_above_design_blobs'] = sorted(blobs, key=lambda b: -b['mm2'])[:12]
    dbt = (lo_bot - Db)[core]
    r['bot_material_below_design_min'] = round(float(dbt.min()), 3)
    bb = core & (lo_bot - Db < -0.03)
    if bb.any():
        lab, n = ndi.label(bb)
        blobs = []
        for i in range(1, n + 1):
            ii = np.argwhere(lab == i)
            if len(ii) < 3: continue
            blobs.append(dict(mm2=round(len(ii) * px * px, 3), max_dz=round(float((Db - lo_bot)[lab == i].max()), 3),
                              at=(round(float(sim.x[ii[:, 0]].mean()), 2), round(float(sim.y[ii[:, 1]].mean()), 2)),
                              design_bot=round(float(bot[lab == i].mean()), 3)))
        r['bot_left_blobs'] = sorted(blobs, key=lambda b: -b['mm2'])[:12]
    # every design-empty cell inside the island's hull (holes) through?
    hull = ndi.binary_fill_holes(dm)
    holes = hull & ~dm
    if holes.any():
        notthru = holes & mat & (dt_out > 0.11)
        r['holes_not_through_cells'] = int(notthru.sum())
    # outline through: ring 0.1-0.3 outside the part
    ring = (~hull) & (ndi.distance_transform_edt(~hull) * px <= 0.3) & (ndi.distance_transform_edt(~hull) * px > 0.1)
    r['outline_ring_material_cells'] = int((ring & mat).sum())
    r['outline_ring_cells'] = int(ring.sum())
    return r, top, bot


def job_small(name, files, parts_expected, extra=None):
    t0 = time.time()
    W, L, T = header_blank(files[0])
    sim = G.Sim(W, L, T)
    res = dict(job=name, blank=[W, L, T], files=[], parts=[])
    for f in files:
        mv = G.parse(f)
        recs = G.run(sim, mv)
        res['files'].append(safety(recs, f, W, L, T))
    lab, n, big, sizes = islands(sim.hi, T, sim.inside)
    isl = [i for i in range(1, n + 1) if i != big]
    res['islands'] = [dict(label=i, mm2=round(float(sizes[i - 1]) * sim.px ** 2, 2)) for i in isl]
    lo = np.full_like(sim.hi, -T)
    for i in isl:
        m = lab == i
        if m.sum() * sim.px ** 2 < 5:
            res['parts'].append(dict(label=i, loose_small_piece=True, mm2=float(m.sum() * sim.px ** 2)))
            continue
        kind = 'leaf' if m.sum() * sim.px ** 2 > 350 else 'clamp'
        cands = fit(sim, m, kind, ['R', 'L'])
        best = cands[0]
        x, tx, ty = refine(sim, m, kind, best[1], best[2], best[3], best[4])
        r, top, bot = compare(sim, sim.hi, lo, ndi.binary_dilation(m, iterations=8), kind, best[1], best[2], tx, ty, T, -T)
        ys, xs = np.nonzero(m)
        r.update(kind=kind, matched=best[1], rotk=best[2], tx=round(tx, 3), ty=round(ty, 3), xor_cells=x,
                 runner_up=[c[:3] for c in cands[1:3]],
                 centroid=(round(float(sim.x[ys].mean()), 2), round(float(sim.y[xs].mean()), 2)),
                 area_mm2=round(float(m.sum()) * sim.px ** 2, 2))
        res['parts'].append(r)
    res['seconds'] = round(time.time() - t0, 1)
    return res, sim


def _main():
    job = sys.argv[1]
    if job.startswith('cap_'):
        side = job[4]
        res = job_cap(side, with_feather=not job.endswith('nofeather'))
        json.dump(res, open(os.path.join(HERE, 'review_%s.json' % job), 'w'), indent=1, default=str)
        return
    D = lambda *a: os.path.join(NC, *a)
    if job == 'clamps':
        files = [D('clamps', 'clamps_ONE_FILE_face_holes_csk_outlines_T1_T3_T1.cnc')]
    elif job == 'leaves':
        files = [D('leaves', 'leaves_A_face_bores_window_holes_csk_T1_T3.cnc'), D('leaves', 'leaves_B_outlines_LAST_T1.cnc')]
    elif job == 'leavesA2':
        files = [D('leaves', 'leaves_A_face_bores_window_holes_csk_T1_T3.cnc'), D('leaves', 'leaves_A2_OPTIONAL_open_bores_to_4.14_T1.cnc'), D('leaves', 'leaves_B_outlines_LAST_T1.cnc')]
    elif job == 'leaves_clamps':
        files = [D('leaves_clamps', f) for f in ('leaves_clamps_A_face_bores_window_holes_csk_T1_T3.cnc', 'leaves_clamps_B_outlines_LAST_T1.cnc')]
    res, sim = job_small(job, files, None)
    np.save(os.path.join(HERE, 'hi_%s.npy' % job), sim.hi)
    json.dump(res, open(os.path.join(HERE, 'review_%s.json' % job), 'w'), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str)[:12000])


def job_cap(side, with_feather=True):
    t0 = time.time()
    d = os.path.join(NC, 'cap_' + side)
    fs = sorted(os.listdir(d))
    f1 = [os.path.join(d, f) for f in fs if '_1_' in f][0]
    f2 = [os.path.join(d, f) for f in fs if '_2a_' in f or ('_2b_' in f and with_feather) or '_2c_' in f]
    f2.sort()
    W, L, T = header_blank(f1)
    s1 = G.Sim(W, L, T); s2 = G.Sim(W, L, T)
    res = dict(job='cap_' + side, blank=[W, L, T], files=[], with_feather=with_feather)
    recs = G.run(s1, G.parse(f1)); res['files'].append(safety(recs, f1, W, L, T))
    for f in f2:
        recs = G.run(s2, G.parse(f)); res['files'].append(safety(recs, f, W, L, T))
    # setup 1 frame X1 = W - X2: mirror s1.hi in x. grid symmetric? x = -pad + (i+.5)px; W - x
    h1 = s1.hi
    xs = s2.x
    idx = np.rint((W - xs + s1.pad) / s1.px - 0.5).astype(int)
    ok = (idx >= 0) & (idx < s1.nx)
    h1m = np.full_like(h1, -1e9); h1m[ok] = h1[idx[ok]]
    assert np.allclose(s1.x[idx[ok]], W - xs[ok], atol=1e-6), 'grid not mirror-symmetric'
    lo = -T - h1m
    lo[~s2.inside] = 1e9
    hi = s2.hi
    mat = (hi - lo > 0.02) & s2.inside
    lab, n = ndi.label(mat)
    sizes = ndi.sum(np.ones_like(lab), lab, range(1, n + 1))
    big = int(np.argmax(sizes)) + 1
    isl = [i for i in range(1, n + 1) if i != big]
    res['islands'] = [round(float(sizes[i - 1]) * s2.px ** 2, 2) for i in isl]
    res['parts'] = []
    for i in isl:
        m = lab == i
        if m.sum() * s2.px ** 2 < 50:
            res['parts'].append(dict(loose_piece_mm2=float(m.sum() * s2.px ** 2))); continue
        cands = fit(s2, m, 'cap', ['R', 'L'])
        b = cands[0]
        x, tx, ty = refine(s2, m, 'cap', b[1], b[2], b[3], b[4])
        r, top, bot = compare(s2, hi, lo, ndi.binary_dilation(m, iterations=8), 'cap', b[1], b[2], tx, ty, T, -5.0)
        r.update(matched=b[1], rotk=b[2], tx=round(tx, 3), ty=round(ty, 3), xor_cells=x, runner_up=[c[:3] for c in cands[1:3]])
        # thickness
        th = np.where(m, hi - lo, np.nan)
        dm = ~np.isnan(top)
        dth = np.where(dm, top - bot, np.nan)
        core = dm & (ndi.distance_transform_edt(dm) * s2.px > 1.3)   # away from the chamfer
        r['min_thickness_core_sim'] = round(float(np.nanmin(th[core])), 3)
        r['min_thickness_core_design'] = round(float(np.nanmin(dth[core])), 3)
        thin = core & (th < 2.05)
        if thin.any():
            lb, nn = ndi.label(thin)
            r['thin_spots_below_2.05'] = [dict(mm2=round(float((lb == j).sum()) * 0.0025, 3), min=round(float(np.nanmin(th[lb == j])), 3),
                                              at=(round(float(s2.x[np.argwhere(lb == j)[:, 0]].mean()), 2), round(float(s2.y[np.argwhere(lb == j)[:, 1]].mean()), 2)))
                                         for j in range(1, nn + 1)]
        # registration margin: distance from any underside cut to the part outline
        under = m & (lo > -T + 0.01)
        outside = ~ndi.binary_fill_holes(m)
        dto = ndi.distance_transform_edt(~outside) * s2.px
        r['underside_cut_to_outline_min_mm'] = round(float(dto[under].min()), 3) if under.any() else None
        # T2 cut area
        res['parts'].append(r)
        tag = side + ('' if with_feather else '_nofeather'); np.save(os.path.join(HERE, 'cap_%s_hi.npy' % tag), hi); np.save(os.path.join(HERE, 'cap_%s_lo.npy' % tag), lo)
    res['seconds'] = round(time.time() - t0, 1)
    return res


if __name__ == '__main__':
    _main()
