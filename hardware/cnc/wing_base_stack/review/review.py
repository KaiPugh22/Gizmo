"""Independent review of wing_base_stack programs. Usage: review.py <file> W L T <layer: top|mid|bot> <sides: e.g. R,L>"""
import sys, json, math, itertools, time
import numpy as np
from scipy import ndimage as ndi
from matplotlib.path import Path
sys.path.insert(0, __import__('os').path.dirname(__file__))
import rsim

SEC = json.load(open(__import__('os').path.join(__import__('os').path.dirname(__file__), 'step_sections.json')))
DESIGN = {'top': 3.0, 'mid': 2.0, 'bot': 2.0}

def step_feats(key):
    c = SEC[key]['cyl']
    T = SEC[key]['bbox'][5]
    h34 = [(x, y) for x, y, d, z0, z1 in c if abs(d - 3.4) < 1e-3]
    h85 = [(x, y) for x, y, d, z0, z1 in c if abs(d - 8.5) < 1e-3]
    h22 = [(x, y) for x, y, d, z0, z1 in c if abs(d - 2.2) < 1e-3]
    cb = [(x, y) for x, y, d, z0, z1 in c if abs(d - 4.2) < 1e-3]
    return dict(h34=h34, h85=h85, h22=h22, cb=cb, T=T)

def inside_loops(loops, P):
    m = np.zeros(len(P), bool)
    for l in loops:
        m ^= Path(np.array(l['pts'])[::3]).contains_points(P)
    return m

def xf(pts, M):
    """M = (A 2x2, t)"""
    A, t = M
    return np.asarray(pts) @ A.T + t

def fit(src, dst):
    """rigid fit with optional reflection: returns (A,t,rms,reflect,angle)"""
    best = None
    src = np.asarray(src); dst = np.asarray(dst)
    for refl in (False, True):
        S = src * ([-1, 1] if refl else [1, 1])
        cs, cd = S.mean(0), dst.mean(0)
        Hm = (S - cs).T @ (dst - cd)
        U, _, Vt = np.linalg.svd(Hm)
        Rm = (U @ Vt).T
        if np.linalg.det(Rm) < 0:
            Vt[-1] *= -1; Rm = (U @ Vt).T
        t = cd - cs @ Rm.T
        res = np.sqrt((((S @ Rm.T + t) - dst) ** 2).sum(1).mean())
        A = Rm @ np.diag([-1, 1]) if refl else Rm
        if best is None or res < best[2]:
            best = (A, t, res, refl, math.degrees(math.atan2(Rm[1, 0], Rm[0, 0])))
    return best

MASKS = {}
def main(path, W, L, T, layer, sides, px=0.03):
    out = dict(file=path, blank=[W, L, T], layer=layer, problems=[])
    P = out['problems']
    t0 = time.time()
    G, rep, moves, comments, badc, other = rsim.run(path, W, L, T, px=px)
    out['sim_s'] = round(time.time() - t0, 1)
    # ---- (e) comments
    out['bad_comments'] = badc[:5]
    if badc: P.append('comment format: %d bad, e.g. %s' % (len(badc), badc[:2]))
    if other: P.append('other G words: %s' % other[:3])
    hdr = ' '.join(c for l, c in comments if l < 15).lower()
    for word in ('z0', 'xy0', 'tool', 'clamp', 'time', 'tape', '%.1f' % W, '%.1f' % L):
        if word not in hdr: P.append('header lacks %r' % word)
    if 'tap' in ' '.join(c.lower() for l, c in comments).replace('tape', ''):
        P.append('a comment says tap')
    # ---- (c) motion
    for k in ('rapid_hits', 'plunges', 'feed_over', 'zfeed_over', 'spin_off_cut'):
        if rep[k]: P.append('%s: %d e.g. %s' % (k, len(rep[k]), rep[k][:3]))
    air = [a for a in rep['air_feed_cuts'] if 'F600' in a[2] or (' Z' in a[2] and ' X' not in a[2] and ' Y' not in a[2] and a[1] > 0.0005)]
    out['air_feed_cuts_F600_or_Z'] = air[:5]
    L_ = sorted(rep['loads'], reverse=True)
    out['load_max'] = [(round(a, 4), b, c, s) for a, b, c, d, e, s in L_[:5]]
    if L_ and L_[0][0] > 0.0715: P.append('load over 0.0715 mm3/turn: %s' % out['load_max'][:3])
    out['rpm'], out['tools'] = rep['rpm'], rep['tools']
    out['zmin'] = round(min(m['b'][2] for m in moves if m['kind'] in (1, 2, 3)), 3)
    # time
    tmin = 0
    for m in moves:
        if m['kind'] == 'home' or None in m['a']: continue
        d = math.dist(m['a'], m['b'])
        if m['kind'] in (2, 3): d = abs(m.get('sweep', 0)) * m.get('r', 0); d = math.hypot(d, m['b'][2] - m['a'][2])
        tmin += d / (m['F'] if m['kind'] != 0 else 1200) if (m['F'] or m['kind'] == 0) else 0
    out['minutes_feed_only'] = round(tmin, 1)
    # ---- clamps and edges: any tool point below the sheet top
    cut = (G.Zmin < -0.001)
    X = G.xs[:, None]; Y = G.ys[None, :]
    bad_edge = cut & ((X < 2.0 - 1e-6) | (X > W - 2.0 + 1e-6))
    bad_clamp = cut & ((Y < 7.0 - 1e-6) | (Y > L - 7.0 + 1e-6))
    out['cut_cells_within_2_of_side'] = int(bad_edge.sum()); out['cut_cells_within_clamp_band_plus_2'] = int(bad_clamp.sum())
    if bad_edge.any() or bad_clamp.any():
        xs_ = G.xs[np.nonzero(cut.any(1))[0]]; ys_ = G.ys[np.nonzero(cut.any(0))[0]]
        P.append('cuts in edge/clamp zone: cut X %.2f..%.2f Y %.2f..%.2f' % (xs_.min(), xs_.max(), ys_.min(), ys_.max()))
    xs_ = G.xs[np.nonzero(cut.any(1))[0]]; ys_ = G.ys[np.nonzero(cut.any(0))[0]]
    out['cut_extent'] = [round(xs_.min() - px/2, 2), round(xs_.max() + px/2, 2), round(ys_.min() - px/2, 2), round(ys_.max() + px/2, 2)]
    # rapids over clamps below 12.5
    rc = []
    for m in moves:
        if m['kind'] == 0 and None not in m['a'] and min(m['a'][2], m['b'][2]) < 12.5:
            for y in (m['a'][1], m['b'][1]):
                if y - rsim.R1 < 5.0 or y + rsim.R1 > L - 5.0: rc.append(m['line'])
    if rc: P.append('rapids under Z12.5 over the clamp bands, lines %s' % rc[:5])
    # ---- pieces at the end
    metal = G.H > -T + 0.005
    lab, n = ndi.label(metal)
    edge_l = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]).tolist()) | set(np.unique(lab[~G.inb & metal]).tolist())
    inb_idx = np.nonzero(G.inb)
    frame_l = set(np.unique(lab[G.inb & metal & ((X < 0.5) | (Y < 0.5))]).tolist()) - {0}
    sizes = ndi.sum(metal, lab, range(1, n + 1)) * px * px
    pieces = [(i + 1, round(float(s), 1)) for i, s in enumerate(sizes) if (i + 1) not in frame_l]
    out['frame_pieces'] = len(frame_l); out['loose_pieces_mm2'] = [s for i, s in pieces]
    parts_l = [i for i, s in pieces if s > 300]
    slugs = [s for i, s in pieces if s <= 300 and s > 0.01]
    if len(frame_l) != 1: P.append('frame in %d pieces' % len(frame_l))
    if slugs: P.append('loose slugs/slivers: %s mm2' % slugs[:10])
    # ---- per part: fit, compare to STEP
    keys = [s if '_' in s else '%s_%s' % (s, layer) for s in sides]
    out['parts'] = {}
    thru = G.H <= -T + 0.005
    used = set()
    fits = {}
    for li in parts_l:
        pm = lab == li
        filled = ndi.binary_fill_holes(pm)
        holes = filled & ~pm & thru
        hl, hn = ndi.label(holes)
        hs = []
        for k in range(1, hn + 1):
            cc = hl == k
            a = cc.sum() * px * px
            ii, jj = np.nonzero(cc)
            hs.append((a, G.xs[ii].mean(), G.ys[jj].mean()))
        small = [(x, y) for a, x, y in hs if 7 < a < 11]
        big = [(x, y) for a, x, y in hs if 50 < a < 62]
        best = None
        for key in keys:
            if key in used: continue
            F = step_feats(key)
            if len(small) != len(F['h34']) or len(big) != 1: continue
            for perm in itertools.permutations(range(len(small))):
                src = F['h34'] + F['h85']; dst = [small[i] for i in perm] + big
                A, t, res, refl, ang = fit(src, dst)
                # outline area check
                if best is None or res < best[3]:
                    best = (key, A, t, res, refl, ang, pm, hs)
        if best is None:
            P.append('a piece of %.0f mm2 matches no STEP (holes %s)' % (pm.sum() * px * px, [round(h[0], 1) for h in hs])); continue
        key, A, t, res, refl, ang, pm, hs = best
        layer = key.split('_')[1]
        used.add(key)
        MASKS[key] = pm
        fits[key] = (A, t)
        r = dict(fit_rms_hole_centres=round(res, 4), mirrored=refl, angle=round(ang, 2), piece_mm2=round(pm.sum() * px * px, 1))
        if refl: P.append('%s cut MIRRORED' % key)
        if res > 0.02: P.append('%s hole centres off STEP by rms %.3f' % (key, res))
        # expected heights
        Fk = step_feats(key)
        ii, jj = np.nonzero(ndi.binary_dilation(pm, iterations=int(1.0 / px)))
        i0, i1, j0, j1 = ii.min(), ii.max() + 1, jj.min(), jj.max() + 1
        Xs, Ys = np.meshgrid(G.xs[i0:i1], G.ys[j0:j1], indexing='ij')
        Pb = np.c_[Xs.ravel(), Ys.ravel()]
        Ainv = np.linalg.inv(A)
        Pp = (Pb - t) @ Ainv.T
        secs = SEC[key]['sections']
        Tn = Fk['T']
        E = np.full(len(Pb), -np.inf)
        if layer == 'top':
            m3 = inside_loops(secs['2.25'], Pp); E[m3] = -2.2
            m2 = inside_loops(secs['0.95'], Pp); E[m2] = -0.9
        m1 = inside_loops(secs['0.05'], Pp); E[m1] = 0.0
        mb = inside_loops(secs['%.2f' % (Tn - 0.05)], Pp)
        E = E.reshape(Xs.shape); mb = mb.reshape(Xs.shape)
        Hs = G.H[i0:i1, j0:j1]
        d22 = np.zeros(Xs.shape, bool)
        for (x, y) in Fk['h22']:
            c = xf([(x, y)], (A, t))[0]
            d22 |= np.hypot(Xs - c[0], Ys - c[1]) < 1.1 + 0.08
        mat = np.isfinite(E)
        Dthr = ndi.distance_transform_edt(~mat) * px    # inside through: distance to material
        LV = [-1e9, -2.2, -0.9, 0.0] if layer == 'top' else [-1e9, 0.0]
        Ec = np.where(mat, E, -1e9)
        Hc = np.where(Hs <= -T + 0.005, -1e9, Hs)
        roi = ~d22 & (mat | (Dthr <= 0.5))
        worst_over, worst_left, zerr = 0.0, 0.0, []
        for lv in LV:
            # cells cut down to (about) this level or lower, where more metal was wanted
            reached = (Hc <= lv + 0.02) & (Ec > lv + 0.02) & roi
            if reached.any():
                d = ndi.distance_transform_edt(~(Ec <= lv + 0.02)) * px
                worst_over = max(worst_over, float(d[reached].max()))
            # cells left at or above this level where it was wanted lower
            above = (Hc >= lv - 0.02) & (Ec < lv - 0.02) & roi
            if above.any():
                d = ndi.distance_transform_edt(~(Ec >= lv - 0.02)) * px
                worst_left = max(worst_left, float(d[above].max()))
        r['overcut_xy_max'] = round(worst_over, 3)
        r['left_xy_max'] = round(worst_left, 3)
        if worst_over > 0.045: P.append('%s overcut, %.3f from where that depth belongs' % (key, worst_over))
        if worst_left > 0.045: P.append('%s metal left, %.3f from where it belongs' % (key, worst_left))
        for lvl in LV[1:]:
            inner = ndi.distance_transform_edt(np.abs(Ec - lvl) < 1e-6) * px
            fm = (inner > 0.1) & ~d22
            if fm.any():
                hi = Hs[fm]
                r['floor_%.1f' % lvl] = [round(float(hi.min()), 3), round(float(hi.max()), 3), int(fm.sum())]
                if hi.max() > lvl + 0.02 or hi.min() < lvl - 0.02: P.append('%s floor %.1f at %.3f..%.3f' % (key, lvl, hi.min(), hi.max()))
        topm = mat & (E == 0) & ~d22
        r['top_face'] = [round(float(Hs[topm].min()), 3), round(float(Hs[topm].max()), 3)]
        # T2 marks
        marks = []
        for (x, y) in Fk['h22']:
            c = xf([(x, y)], (A, t))[0]
            disk = np.hypot(Xs - c[0], Ys - c[1]) < 1.1
            fl = -2.2 if layer == 'top' else 0.0
            mk = disk & (Hs < fl - 0.05)
            if not mk.any():
                marks.append(None); P.append('%s no T2 mark at 2.2 centre %s' % (key, c)); continue
            mx, my = Xs[mk].mean(), Ys[mk].mean()
            dmin = float(Hs[disk].min())
            # metal outside the mark within the 2.2 disk should be at floor level
            rest = disk & ~mk
            marks.append(dict(off=round(math.hypot(mx - c[0], my - c[1]), 3), depth=round(dmin, 3),
                              mark_dia=round(2 * math.sqrt(mk.sum() * px * px / math.pi), 2),
                              disk_rest=[round(float(Hs[rest].min()), 3), round(float(Hs[rest].max()), 3)]))
            if marks[-1]['off'] > 0.03: P.append('%s T2 mark %.3f off the 2.2 centre' % (key, marks[-1]['off']))
        r['marks'] = marks
        # feature centroids in the part's own frame (for the stack)
        feats = {}
        for name, lst in (('h34', Fk['h34']), ('h85', Fk['h85'])):
            for k_, (x, y) in enumerate(lst):
                c = xf([(x, y)], (A, t))[0]
                best_h = min(hs, key=lambda h: math.hypot(h[1] - c[0], h[2] - c[1]))
                own = (np.array([best_h[1], best_h[2]]) - t) @ Ainv.T
                feats['%s_%d' % (name, k_)] = [round(float(own[0]), 4), round(float(own[1]), 4)]
        wins = [h for h in hs if h[0] > 62]
        for k_, h in enumerate(wins):
            own = (np.array([h[1], h[2]]) - t) @ Ainv.T
            feats['window_%d' % k_] = [round(float(own[0]), 4), round(float(own[1]), 4), round(h[0], 2)]
        # outline: centroid of the filled piece
        ii2, jj2 = np.nonzero(ndi.binary_fill_holes(pm))
        own = (np.array([G.xs[ii2].mean(), G.ys[jj2].mean()]) - t) @ Ainv.T
        feats['outline_centroid'] = [round(float(own[0]), 4), round(float(own[1]), 4), round(len(ii2) * px * px, 1)]
        # STEP centroid for the same
        stepfill = inside_loops([max(secs['%.2f' % (Tn - 0.05)], key=lambda l: len(l['pts']))], Pp).reshape(Xs.shape)
        sc = (np.array([Xs[stepfill].mean(), Ys[stepfill].mean()]) - t) @ Ainv.T
        feats['outline_centroid_step'] = [round(float(sc[0]), 4), round(float(sc[1]), 4), round(stepfill.sum() * px * px, 1)]
        r['feats_own_frame'] = feats
        r['placed_origin'] = [round(float(t[0]), 3), round(float(t[1]), 3)]
        out['parts'][key] = r
    missing = set(keys) - used
    if missing: P.append('parts not found: %s' % missing)
    # ---- webs between cut regions
    cutreg = (G.H < -0.01) & G.inb
    cl, cn = ndi.label(cutreg)
    sz = ndi.sum(cutreg, cl, range(1, cn + 1)) * px * px
    bigc = [i + 1 for i, s in enumerate(sz) if s > 30]
    webs = []
    for a_, b_ in itertools.combinations(bigc, 2):
        d = ndi.distance_transform_edt(cl != a_) * px
        webs.append(round(float(d[cl == b_].min()) - px, 3))
    out['cut_regions'] = len(bigc); out['min_web_between_cut_regions'] = min(webs) if webs else None
    if webs and min(webs) < 1.5 - 0.03: P.append('web %.3f under 1.5' % min(webs))
    return out, G, moves, lab

if __name__ == '__main__':
    a = sys.argv
    o, G, moves, lab = main(a[1], float(a[2]), float(a[3]), float(a[4]), a[5], a[6].split(','))
    print(json.dumps(o, indent=1, default=str))
