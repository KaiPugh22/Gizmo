"""Independent heightmap check of the left cam plate programs against the placed STEP faces.

Own G-code parser (G0/G1/G2/G3, helical arcs), own flat-end cutter sweep on a 0.025 grid, own text-rule checks.
Only the placement of the STEP faces comes from cams_nc.place (that is the design intent the programs follow);
the placed faces are checked to be a proper rigid motion of the STEP faces.
usage: hmap_check.py <build name> [grid], writes hmap_<build>.json beside it (2026-12-13, the cams review)
"""
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

WB = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/wing_blades'
sys.path.insert(0, WB)
import cams_nc as C  # noqa: E402
import blades_nc as B  # noqa: E402

BUILDS = {
    'plate60x100_left_leading_middle_cams': dict(names=('left leading', 'left middle'), sheet=(60, 100), poly=None,
                                                 clamp_xy=(51, 90)),
    'L70x46x128_left_lower_cam': dict(names=('left lower',), sheet=(70, 128),
                                      poly=[(0, 0), (70, 0), (70, 46), (28, 46), (28, 128), (0, 128)], clamp_xy=(47, 46)),
    'plate64x130_left_cams_corner': dict(names=('left leading', 'left middle', 'left lower'), sheet=(64, 130),
                                         poly=None, clamp_xy=(51, 131)),
    'plate130x64_left_cams_corner': dict(names=('left leading', 'left middle', 'left lower'), sheet=(130, 64),
                                         poly=None, clamp_xy=(131, 51)),
    'plate88x180_left_cams_corner_1213': dict(names=('left leading', 'left middle', 'left lower'), sheet=(88.6, 180),
                                              poly=None, clamp_xy=(51, 131)),
}
RAD = {1: 3.175 / 2, 9: 1.0}
THICK = 2.0


def parse(path):
    """-> list of segments (tool, mode, pts Nx3) sampled every <=0.02, plus text problems and stats."""
    probs, segs = [], []
    tool, mode = None, None
    pos = [0.0, 0.0, 50.0]          # unknown start: high
    after_m6 = False
    lifts = []
    fmax = smax = zfeed_max = 0.0
    feed = None
    for ln, raw in enumerate(open(path), 1):
        line = raw.rstrip('\n')
        if ';' in line:
            probs.append('%d: semicolon' % ln)
        if line.count('(') > 1 or line.count(')') > 1:
            probs.append('%d: more than one comment or nested bracket' % ln)
        if '(' in line:
            i = line.index('(')
            if not line.rstrip().endswith(')') or ')' in line[i + 1:-1].rstrip(')') or '(' in line[i + 1:]:
                probs.append('%d: comment not one plain (...) at line end' % ln)
            code = line[:i]
        else:
            if ')' in line:
                probs.append('%d: stray )' % ln)
            code = line
        code = code.strip().upper()
        if not code:
            continue
        words = dict((m[0], float(m[1:])) for m in re.findall(r'[A-Z][-+]?\d*\.?\d*', code) if len(m) > 1)
        gs = [int(float(m[1:])) for m in re.findall(r'G\d+\.?\d*', code)]
        if 'M6' in re.findall(r'M\d+', code) or re.search(r'M0*6\b', code):
            tool = int(words['T'])
            after_m6 = True
            pos = [pos[0], pos[1], None]
            continue
        if 'S' in words and re.search(r'M0*3\b|^S', code):
            smax = max(smax, words['S'])
        for gg in gs:
            if gg in (0, 1, 2, 3):
                mode = gg
        if 'F' in words:
            feed = words['F']
            fmax = max(fmax, feed)
        if not any(k in words for k in 'XYZ'):
            continue
        if after_m6:
            if not ('X' in words and 'Y' in words):
                probs.append('%d: first move after M6 is not an XY move: %s' % (ln, code))
            if mode != 0:
                probs.append('%d: first move after M6 not a rapid' % ln)
            after_m6 = False
            if 'Z' not in words:
                probs.append('%d: first move after M6 carries no Z' % ln)
            pos[2] = words.get('Z', 999.0)
            start = [pos[0], pos[1], pos[2]]
        else:
            start = list(pos)
        end = [words.get('X', start[0]), words.get('Y', start[1]), words.get('Z', start[2])]
        if start[2] is None:
            probs.append('%d: Z unknown' % ln)
            start[2] = end[2]
        if mode in (0, 1):
            L = math.dist(start, end)
            n = max(2, int(math.ceil(L / 0.02)) + 1)
            pts = np.linspace(start, end, n)
            if mode == 1:
                xy = math.hypot(end[0] - start[0], end[1] - start[1])
                dz = abs(end[2] - start[2])
                if dz > 1e-9:
                    zf = feed * dz / math.hypot(xy, dz)
                    zfeed_max = max(zfeed_max, zf)
        else:
            cx, cy = start[0] + words.get('I', 0.0), start[1] + words.get('J', 0.0)
            r = math.hypot(start[0] - cx, start[1] - cy)
            r2 = math.hypot(end[0] - cx, end[1] - cy)
            if abs(r - r2) > 0.002:
                probs.append('%d: arc radius mismatch %.4f %.4f' % (ln, r, r2))
            a0 = math.atan2(start[1] - cy, start[0] - cx)
            a1 = math.atan2(end[1] - cy, end[0] - cx)
            if mode == 3:
                sweep = (a1 - a0) % (2 * math.pi)
                if sweep < 1e-9:
                    sweep = 2 * math.pi
            else:
                sweep = -((a0 - a1) % (2 * math.pi))
                if abs(sweep) < 1e-9:
                    sweep = -2 * math.pi
            n = max(8, int(math.ceil(abs(sweep) * r / 0.02)) + 1)
            t = np.linspace(0, 1, n)
            a = a0 + sweep * t
            pts = np.stack([cx + r * np.cos(a), cy + r * np.sin(a), start[2] + (end[2] - start[2]) * t], 1)
        segs.append((tool, mode, pts, ln, code))
        if mode == 0 and pts[:, 2].min() < 1 - 1e-9:
            vertical = abs(end[0] - start[0]) < 1e-9 and abs(end[1] - start[1]) < 1e-9
            if not (vertical and end[2] > start[2]):
                probs.append('%d: rapid below Z1 that is not a straight lift: %s' % (ln, code))
            else:
                lifts.append((tool, start[0], start[1], start[2]))
        pos = end
    return segs, probs, dict(F_max=fmax, S_max=smax, Z_feed_max=round(zfeed_max, 1), lifts=lifts)


def raster(polys_fill, polys_holes, x0, y0, nx, ny, g):
    """Material mask: filled outlines minus holes, on cells centred at x0 + (i+.5) g."""
    im = Image.new('1', (nx, ny), 0)
    d = ImageDraw.Draw(im)
    tr = lambda P: [((x - x0) / g - 0.5, (y - y0) / g - 0.5) for x, y in P]  # noqa: E731
    for P in polys_fill:
        d.polygon(tr(P), fill=1)
    for P in polys_holes:
        d.polygon(tr(P), fill=0)
    return np.array(im, bool)       # [row=y, col=x]


def main(name, g=0.025):
    spec = BUILDS[name]
    C.HOLE3, C.ALIGN, C.EDGE_X, C.CLAMP_CLEAR, C.CLAMP, C.CLAMP_BAND = 'bore', 'corner', 1.5, 1.5, 'x', 0.0
    C.STOCK_POLY = spec['poly']
    B.set_thickness(THICK)
    plates = C.plate_defs(spec['names'])
    placed, ext, usable, long_y = C.place(plates, spec['sheet'])
    assert placed is not None
    rep = dict(build=name, grid=g)
    # placed faces vs STEP faces: same area, hole spacing and handedness
    from build123d import import_step, Axis
    rig = []
    for p in placed:
        s = import_step(os.path.join(C.GIZMO, p['src']))
        top = s.faces().sort_by(Axis.Z)[-1]
        hs = sorted([((e.arc_center.X, e.arc_center.Y), e.radius) for w in top.inner_wires()
                     for e in w.edges() if len(w.edges()) == 1], key=lambda h: h[1])
        hp = sorted([((e.arc_center.X, e.arc_center.Y), e.radius) for w in p['F'].inner_wires()
                     for e in w.edges() if len(w.edges()) == 1], key=lambda h: h[1])
        ds = math.dist(hs[0][0], hs[1][0])
        dp = math.dist(hp[0][0], hp[1][0])
        # handedness: sign of (hole1-hole0) x (face centre - hole0)
        cs, cp = top.center(), p['F'].center()
        sg = lambda h, c: np.sign((h[1][0][0] - h[0][0][0]) * (c.Y - h[0][0][1]) - (h[1][0][1] - h[0][0][1]) * (c.X - h[0][0][0]))  # noqa
        rig.append(dict(plate=p['name'], area_step=round(top.area, 3), area_placed=round(p['F'].area, 3),
                        hole_gap_step=round(ds, 4), hole_gap_placed=round(dp, 4),
                        hole_d=[round(2 * h[1], 3) for h in hp], same_hand=bool(sg(hs, cs) == sg(hp, cp)),
                        centre=[round(v, 2) for v in p['centre']]))
    rep['rigid'] = rig
    rigid_ok = all(abs(r['area_step'] - r['area_placed']) < 1e-3 and abs(r['hole_gap_step'] - r['hole_gap_placed']) < 1e-4
                   and r['same_hand'] for r in rig)
    # grid
    SX, SY = spec['sheet']
    x0, y0 = -3.0, -3.0
    nx, ny = int(math.ceil((SX + 6) / g)), int(math.ceil((SY + 6) / g))
    fills = [p['outline_pts'] for p in placed]
    holes = []
    for p in placed:
        holes += [gd['pts'] for gd in p['guides']] + [p['cam']['pts']] + list(p['hole_pts'])
    MAT = raster(fills, holes, x0, y0, nx, ny, g)            # part material
    OUTL = raster(fills, [], x0, y0, nx, ny, g)              # inside some outline
    WASTE_IN = OUTL & ~MAT                                     # inner features
    d_in = ndimage.distance_transform_edt(MAT) * g             # depth into material
    d_out = ndimage.distance_transform_edt(~MAT) * g           # distance outside material
    d_outl = ndimage.distance_transform_edt(~OUTL) * g         # distance outside the outlines
    stock_poly = spec['poly'] or [(0, 0), (SX, 0), (SX, SY), (0, SY)]
    STOCK = raster([stock_poly], [], x0, y0, nx, ny, g)
    d_stock_in = ndimage.distance_transform_edt(STOCK) * g
    xs = x0 + (np.arange(nx) + 0.5) * g
    ys = y0 + (np.arange(ny) + 0.5) * g
    files = sorted(f for f in os.listdir(os.path.join(WB, 'nc', name)) if f.endswith('.cnc'))
    out = {}
    for f in files:
        path = os.path.join(WB, 'nc', name, f)
        segs, probs, st = parse(path)
        key = 'ALL' if '_ALL_IN_ONE_' in f else ('A' if '_A_' in f else 'C')
        r = dict(text_problems=probs, F_max=st['F_max'], S_max=st['S_max'], Z_feed_max_G1=st['Z_feed_max'])
        # lifts per T9 hole
        if any(t == 9 for t, *_ in st['lifts']):
            hz = {}
            for t, x, y, z in st['lifts']:
                if t == 9 and z < 0:
                    hz.setdefault((round(x, 3), round(y, 3)), []).append(round(z, 3))
            r['T9_lifts_per_hole'] = {'%s,%s' % k: v for k, v in hz.items()}
        # feeds that enter the stock top (from z>=0 to z<0): mode
        entries = sum(1 for t, m, pts, ln, c in segs if m != 0 and pts[0, 2] >= 0 and pts[:, 2].min() < 0)
        r['rapids_into_stock'] = sum(1 for t, m, pts, ln, c in segs if m == 0 and pts[:, 2].min() < 0
                                     and not (abs(pts[0, 0] - pts[-1, 0]) < 1e-9 and pts[-1, 2] > pts[0, 2]))
        r['feed_entries'] = entries
        cutpts = {}
        for t, m, pts, ln, c in segs:
            if m == 0:
                continue
            q = pts[pts[:, 2] < 0]
            if len(q):
                cutpts.setdefault(t, []).append(q)
        cut_any = np.zeros((ny, nx), bool)
        cut_thru = np.zeros((ny, nx), bool)
        deepest = {}
        for t, qs in cutpts.items():
            q = np.concatenate(qs)
            deepest['T%d' % t] = round(float(q[:, 2].min()), 3)
            for thr, acc in ((-1e-6, cut_any), (-THICK - 0.05, cut_thru)):
                qq = q[q[:, 2] <= thr]
                if not len(qq):
                    continue
                ci = np.clip(np.round((qq[:, 0] - x0) / g - 0.5).astype(int), 0, nx - 1)
                cj = np.clip(np.round((qq[:, 1] - y0) / g - 0.5).astype(int), 0, ny - 1)
                cm = np.zeros((ny, nx), bool)
                cm[cj, ci] = True
                dist = ndimage.distance_transform_edt(~cm) * g
                acc |= dist <= RAD[t] + 1e-9
        r['deepest'] = deepest
        # exact: every cutting centre against the dense boundary of the placed faces
        from scipy.spatial import cKDTree
        bt = cKDTree(np.concatenate(fills + holes))
        worst_pen, inside_centres = -9.0, 0
        thru_c = {}
        for t, qs in cutpts.items():
            q = np.concatenate(qs)
            dd = bt.query(q[:, :2])[0]
            ins = np.zeros(len(q), bool)
            for p in placed:
                ins |= C.B.inside(p['outline_pts'], q[:, :2]) & ~np.any(
                    [C.B.inside(P, q[:, :2]) for P in [gd['pts'] for gd in p['guides']] + [p['cam']['pts']] + list(p['hole_pts'])], 0)
            inside_centres += int(ins.sum())
            worst_pen = max(worst_pen, float((RAD[t] - dd[~ins]).max()))
            thru_c[t] = q[q[:, 2] <= -THICK - 0.05][:, :2]
        r['exact_centres_inside_material'] = inside_centres
        r['exact_max_penetration_mm'] = round(worst_pen, 4)
        # exact: each feature wall that should be through is reached by a through centre at R (+-0.02)
        reach = {}
        for p in placed:
            feats = []
            if key in ('A', 'ALL'):
                feats += [('guide', gd['pts'], 1) for gd in p['guides']] + [('cam', p['cam']['pts'], 1)]
                feats += [(('3.4 hole T1' if c_ else '3.0 hole T9'), P, 1 if c_ else 9)
                          for P, c_ in zip(p['hole_pts'], p['hole_cut'])]
            if key in ('C', 'ALL'):
                feats += [('outline', p['outline_pts'], 1)]
            for nm, P, t in feats:
                cpts = thru_c.get(t, np.zeros((0, 2)))
                if not len(cpts):
                    reach[nm] = 99.0
                    continue
                e = float(np.abs(cKDTree(cpts).query(P[::3])[0] - RAD[t]).max())
                reach[nm] = max(reach.get(nm, 0.0), round(e, 4))
        r['exact_wall_reach_worst_mm'] = reach
        q_err = g * math.sqrt(0.5) + 1e-6              # centre quantisation
        # gouge: any cut deeper than this cell's distance into material beyond quantisation+grid
        pen = d_in[cut_any & MAT]
        r['max_penetration_into_part_mm'] = round(float(pen.max()), 4) if len(pen) else 0.0
        r['gouge_cells_deeper_than_0.05'] = int((pen > 0.08).sum())  # raster: 0.05 + grid error
        # through: waste that should be through (0.05 or more from the material)
        want = np.zeros((ny, nx), bool)
        if key in ('A', 'ALL'):
            want |= WASTE_IN & (d_out >= 0.08)
        if key in ('C', 'ALL'):
            want |= (~OUTL) & (d_outl >= 0.08) & (d_outl <= 1.0)
        r['want_through_cells'] = int(want.sum())
        r['not_through_cells'] = int((want & ~cut_thru).sum())
        jj_, ii_ = np.nonzero(want & ~cut_thru)
        r['not_through_where'] = [[round(float(xs[i]), 3), round(float(ys[j]), 3), round(float(d_out[j, i]), 3)] for j, i in zip(jj_[:12], ii_[:12])]
        if key == 'A':
            # the outlines must be still attached: nothing cut through all round
            r['outline_ring_through_frac_in_A'] = round(float((cut_thru & ~OUTL & (d_outl <= 1)).sum()) /
                                                        max(1, int((~OUTL & (d_outl <= 1)).sum())), 3)
        # edge margin to the stock outline, and the cut extent
        cc = cut_any & STOCK
        r['cut_outside_stock_cells'] = int((cut_any & ~STOCK).sum())
        r['least_cut_to_stock_edge_mm'] = round(float(d_stock_in[cc].min()), 3) if cc.any() else None
        jj, ii = np.nonzero(cut_any)
        r['cut_extent_xy'] = [round(float(xs[ii].min()), 2), round(float(ys[jj].min()), 2),
                              round(float(xs[ii].max()), 2), round(float(ys[jj].max()), 2)]
        cx_, cy_ = spec['clamp_xy']
        r['cuts_clear_of_clamp_spots'] = bool(xs[ii].max() < cx_ and ys[jj].max() < cy_) if spec['poly'] is None else \
            bool(xs[ii].max() < cx_ and ys[jj].max() < cy_)
        # freed: after ALL, each part is an island of uncut stock
        if key == 'ALL':
            solid = STOCK & ~cut_thru
            lab, n = ndimage.label(solid)
            isl = []
            for p in placed:
                core = raster([p['outline_pts']], [], x0, y0, nx, ny, g) & MAT & (d_in > 0.1)
                ids = set(np.unique(lab[core])) - {0}
                frame = set(np.unique(lab[STOCK & (d_stock_in < 0.5)])) - {0}
                isl.append(dict(plate=p['name'], components=len(ids), touches_frame=bool(ids & frame)))
            r['parts_freed'] = isl
        ok = (not probs and r['gouge_cells_deeper_than_0.05'] == 0 and r['exact_centres_inside_material'] == 0
              and r['exact_max_penetration_mm'] <= 0.01 and max(r['exact_wall_reach_worst_mm'].values()) <= 0.02 and r['not_through_cells'] == 0
              and r['cut_outside_stock_cells'] == 0 and (r['least_cut_to_stock_edge_mm'] or 9) >= 1.5 - 0.05
              and r['rapids_into_stock'] == 0 and st['F_max'] <= 1200 and st['S_max'] <= 13000
              and st['Z_feed_max'] <= 600 and r['cuts_clear_of_clamp_spots']
              and all(v >= -2.15 - 1e-6 for v in deepest.values())
              and all(x['components'] == 1 and not x['touches_frame'] for x in r.get('parts_freed', [])))
        if key == 'A':
            ok = ok and r['outline_ring_through_frac_in_A'] < 0.99
        r['ok'] = bool(ok)
        out[key] = r
    rep['programs'] = out
    rep['rigid_ok'] = rigid_ok
    rep['ok'] = rigid_ok and all(v['ok'] for v in out.values())
    return rep


if __name__ == '__main__':
    name = sys.argv[1]
    g = float(sys.argv[2]) if len(sys.argv) > 2 else 0.025
    rep = main(name, g)
    od = os.path.dirname(os.path.abspath(__file__))
    json.dump(rep, open(os.path.join(od, 'hmap_%s.json' % name), 'w'), indent=1)
    print(json.dumps(rep, indent=1)[:6000])
