"""Reviewer's replay: original up to each restart line, then the restart with its Z shift undone, against the whole
original. Own sim (esim.py). Writes results JSON per job. Never imports resume_menu or reads its menu.json."""
import glob, hashlib, json, math, os, re, sys, time
from multiprocessing import Pool
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import esim

ROOT = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/wing_oak'
OUT = os.environ.get('REVIEW_OUT') or '/private/tmp/oak_resume_review'   # 2.5 GB of height maps: keep them out of the repo
os.makedirs(OUT, exist_ok=True)
JOBS = {'blocks': (45.0, 138.0, 21.5), 'servo_caps': (47.0, 95.0, 20.5)}
PROGS = ['TOP', 'BOTTOM_page', 'BOTTOM_engrave', 'BOTTOM_outline']
SUBC = re.compile(r'^\((safe |was a |spot for |scratch|level|T\d+: this file|T\d+ as it was|T\d+\))')
TOL = 0.05


def seg_time(s):
    x0, y0, z0, x1, y1, z1, tool, rapid, li, f = s
    dxy = math.hypot(x1 - x0, y1 - y0); dz = abs(z1 - z0)
    if rapid or not f:
        return max(dxy / 1200.0, dz / 600.0)
    l3 = math.sqrt(dxy * dxy + dz * dz)
    t = l3 / min(f, 1200.0)
    return max(t, dz / 600.0)


def apply(grid, S, E, segs, want_clear=True):
    """Sequential replay of segs on S (realistic) and E (envelope). Returns per-segment (volume, rapid clearance or None)."""
    T = grid.T
    vols = np.zeros(len(segs)); clear = np.full(len(segs), np.nan); where = [None] * len(segs)
    for n, s in enumerate(segs):
        if s[0] is None:
            continue
        zlo = min(s[2], s[5])
        if zlo >= 1.0:
            continue
        if zlo >= 0.0 and not s[7]:
            continue
        sl, zz = grid.sweep(s)
        if sl is None:
            continue
        old = S[sl]
        ins = grid.inside[sl]
        cov = np.isfinite(zz) & ins
        vert_up = abs(s[3] - s[0]) < 1e-9 and abs(s[4] - s[1]) < 1e-9 and s[5] >= s[2]
        if s[7] and want_clear and cov.any() and not vert_up:
            d = zz - old
            dd = np.where(cov, d, np.inf)
            k = np.unravel_index(int(np.argmin(dd)), dd.shape)
            clear[n] = float(dd[k])
            if clear[n] < 0.3:
                # how far inside the bit's radius the closest-to-tip wood sits (a sliver at the edge or a real wall)
                qx = grid.xs[sl[0]][:, None]; qy = grid.ys[sl[1]][None, :]
                x0, y0, x1, y1 = s[0], s[1], s[3], s[4]
                ddx, ddy = x1 - x0, y1 - y0; aa = ddx * ddx + ddy * ddy
                t = np.clip(((qx - x0) * ddx + (qy - y0) * ddy) / aa, 0, 1) if aa > 1e-12 else 0.0
                dist = np.hypot(qx - (x0 + ddx * t), qy - (y0 + ddy * t))
                R = esim.TOOLS[s[6]][0]
                low = cov & (d < 0.3)
                intr = float((R - dist)[low].max())
                area = float(low.sum()) * esim.D * esim.D
                into = cov & (d < -1e-6)
                intr_in = float((R - dist)[into].max()) if into.any() else None
                area_in = float(into.sum()) * esim.D * esim.D
                where[n] = (round(float(grid.xs[sl[0]][k[0]]), 2), round(float(grid.ys[sl[1]][k[1]]), 2), round(intr, 3), round(area, 3),
                            None if intr_in is None else round(intr_in, 3), round(area_in, 3), [round(v, 3) for v in s[:6]])
            else:
                where[n] = (round(float(grid.xs[sl[0]][k[0]]), 2), round(float(grid.ys[sl[1]][k[1]]), 2))
        if zlo >= 0.0:
            continue
        new = np.minimum(old, zz)
        vols[n] = float((np.maximum(old, -T) - np.maximum(new, -T))[ins].sum()) * esim.D * esim.D
        S[sl] = new
        np.minimum(E[sl], zz, out=E[sl])
    return vols, clear, where


def restarts_of(job, prog):
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'nc', job, 'resume', '%s_%s_from_*.cnc' % (job, prog)))):
        m = re.search(r'_from_(\d+)_', os.path.basename(p))
        out.append((int(m.group(1)), p))
    return sorted(out)


def start_states(job, grid, cache):
    """Bottom side: page before engraving and outline. Returns dict prog -> list of (tag, S0)."""
    W, L, T = JOBS[job]
    z = grid.blank(0.0)
    cp = os.path.join(OUT, 'start_%s.npz' % job)
    if os.path.exists(cp):
        d = np.load(cp)
        return {'TOP': [('main', z)], 'BOTTOM_page': [('main', z)], 'BOTTOM_engrave': [('main', d['page'])],
                'BOTTOM_outline': [('main', d['eng']), ('no_engrave', d['page'])]}
    res = {'TOP': [('main', z)], 'BOTTOM_page': [('main', z)]}
    def full(prog, S0):
        lines = open(os.path.join(ROOT, 'nc', job, '%s_%s.cnc' % (job, prog))).read().splitlines()
        segs, _, _ = esim.parse(lines)
        S = S0.copy(); E = grid.blank(np.inf)
        apply(grid, S, E, segs, want_clear=False)
        return S
    after_page = full('BOTTOM_page', z)
    after_eng = full('BOTTOM_engrave', after_page)
    res['BOTTOM_engrave'] = [('main', after_page)]
    res['BOTTOM_outline'] = [('main', after_eng), ('no_engrave', after_page)]
    np.savez(cp, page=after_page, eng=after_eng)
    return res


def header_info(path):
    L = open(path).read().splitlines()
    m1 = re.search(r'RESTART from line (\d+) of (\d+)', L[0])
    m2 = re.search(r'(\d+\.\d+) under the raw face', L[1])
    m3 = re.search(r'Touch off at X([-\d.]+) Y([-\d.]+)', L[1])
    return dict(N=int(m1.group(1)), n=int(m1.group(2)), dz=float(m2.group(1)) if m2 else None,
                zx=float(m3.group(1)), zy=float(m3.group(2)), lines=L, l1=L[0], l2=L[1])


def sections_orig(lines, segs, vols, start_idx):
    """[(label, volume)] for the original from line index start_idx on, split at stage comments."""
    labels = {}
    cur = '(head)'; out = [[cur, 0.0]]
    comm = {i: lines[i].strip() for i in range(start_idx, len(lines)) if lines[i].strip().startswith('(') and not esim.code(lines[i]) and not SUBC.match(lines[i].strip())}
    seg_by_line = {}
    for n, s in enumerate(segs):
        seg_by_line.setdefault(s[8], []).append(n)
    for i in range(start_idx, len(lines)):
        if i in comm:
            out.append([comm[i], 0.0])
        for n in seg_by_line.get(i, []):
            out[-1][1] += vols[n]
    return out, set(comm.values())


def sections_restart(lines, segs, vols, labels, body0):
    out = [['(head)', 0.0]]
    seg_by_line = {}
    for n, s in enumerate(segs):
        seg_by_line.setdefault(s[8], []).append(n)
    for i in range(len(lines)):
        st = lines[i].strip()
        if i >= body0 and st.startswith('(') and not esim.code(lines[i]) and st in labels:
            out.append([st, 0.0])
        for n in seg_by_line.get(i, []):
            out[-1][1] += vols[n]
    return out


def diff_report(grid, A, B):
    """A - B; cells over TOL: count, max, bbox (machine X Y) of the >TOL cells."""
    d = A - B
    bad = np.abs(d) > TOL
    r = dict(max_abs=round(float(np.abs(d).max()), 4), n_over=int(bad.sum()))
    if bad.any():
        ii, jj = np.nonzero(bad)
        r['bbox'] = [round(float(grid.xs[ii.min()]), 2), round(float(grid.ys[jj.min()]), 2), round(float(grid.xs[ii.max()]), 2), round(float(grid.ys[jj.max()]), 2)]
        k = np.unravel_index(int(np.argmax(np.abs(d))), d.shape)
        r['worst_at'] = [round(float(grid.xs[k[0]]), 2), round(float(grid.ys[k[1]]), 2), round(float(A[k]), 3), round(float(B[k]), 3)]
        r['restart_leaves_more'] = int((d > TOL).sum()); r['restart_cuts_deeper'] = int((d < -TOL).sum())
    return r


G = {}


def worker_init(job, prog, snapdir):
    W, L, T = JOBS[job]
    G['grid'] = esim.Grid(W, L, T); G['job'] = job; G['prog'] = prog; G['snapdir'] = snapdir


def check_one(args):
    N, path = args
    grid = G['grid']; job, prog, sd = G['job'], G['prog'], G['snapdir']
    t0 = time.time()
    meta = json.load(open(os.path.join(sd, 'meta.json')))
    oL = open(os.path.join(ROOT, 'nc', job, '%s_%s.cnc' % (job, prog))).read().splitlines()
    h = header_info(path)
    res = dict(file=os.path.basename(path), N_name=N, N_hdr=h['N'], dz=h['dz'], touch=[h['zx'], h['zy']])
    dz = h['dz'] if h['dz'] is not None else 0.0
    segs, ev, up = esim.parse(h['lines'], dz)
    res['unknown_xy_plunges'] = up
    res['unknownG'] = [e for e in ev if e[1] == 'unknownG']
    m6 = [e for e in ev if e[1] == 'M6']
    res['tools'] = [e[2] for e in m6]
    body0 = m6[0][0] if m6 else 0
    E_full = np.load(os.path.join(sd, 'E_full.npy'))
    E_N = np.load(os.path.join(sd, 'E_%d.npy' % N))
    out_tags = {}
    for tag in meta['tags']:
        S0 = np.load(os.path.join(sd, 'S0_%s.npy' % tag))
        S_N = np.load(os.path.join(sd, 'S_%s_%d.npy' % (tag, N)))
        S_full = np.load(os.path.join(sd, 'S_%s_full.npy' % tag))
        S = S_N.copy(); E = grid.blank(np.inf)
        vols, clear, where = apply(grid, S, E, segs)
        r = dict(realistic=diff_report(grid, S, S_full))
        if tag == meta['tags'][0]:
            strict_r = np.minimum(np.minimum(E_N, E), 0.0); strict_o = np.minimum(E_full, 0.0)
            r['strict'] = diff_report(grid, strict_r, strict_o)
            # sections
            ovols = np.load(os.path.join(sd, 'vols_%s.npy' % tag))
            osegs = meta['seg_lines']
            # rebuild original sections from line N-1 on
            secs_o, labels = sections_orig(oL, [(None,) * 8 + (li,) for li in osegs], ovols, N - 1)
            secs_r = sections_restart(h['lines'], segs, vols, labels, body0)
            res['sections'] = dict(n_orig=len(secs_o), n_restart=len(secs_r),
                                   labels_match=[a[0] for a in secs_o] == [b[0] for b in secs_r],
                                   worst_vol_diff=max([abs(a[1] - b[1]) for a, b in zip(secs_o, secs_r)] or [0.0]),
                                   total_orig=round(sum(a[1] for a in secs_o), 2), total_restart=round(sum(b[1] for b in secs_r), 2))
            bad = [(a[0][:60], round(a[1], 3), round(b[1], 3)) for a, b in zip(secs_o, secs_r) if abs(a[1] - b[1]) > 0.5 or a[0] != b[0]]
            res['sections']['diffs'] = bad[:10]
            # zero-volume original sections (air) that the restart keeps or drops
        # rapids
        rap = [(i, c, where[i]) for i, c in enumerate(clear) if not np.isnan(c)]
        worst = min(rap, key=lambda q: q[1]) if rap else None
        r['rapid_min_clear'] = None if worst is None else dict(clear=round(worst[1], 3), line=segs[worst[0]][8] + 1, at=worst[2])
        r['rapids_under_0.3'] = [(segs[i][8] + 1, round(c, 3), w) for i, c, w in rap if c < 0.3 - 1e-6]
        r['n_rapids_under_0.3'] = sum(1 for i, c, w in rap if c < 0.3 - 1e-6)
        r['n_rapids_into_wood'] = sum(1 for i, c, w in rap if c < -0.01)
        # touch-off: the T20 footprint (r 1.6) and a wider 3 mm disc round (zx, zy) on S_N
        xs, ys = grid.xs[:, None], grid.ys[None, :]
        for rad in (1.6, 3.0):
            m = (xs - h['zx']) ** 2 + (ys - h['zy']) ** 2 <= rad * rad
            v = S_N[m]
            r['touch_r%.1f' % rad] = [round(float(v.min()), 3), round(float(v.max()), 3)]
        out_tags[tag] = r
    res['tags'] = out_tags
    # feeds
    zr = 0.0; fx = 0.0; zline = None
    for s in segs:
        if s[7] or not s[9] or s[0] is None:
            continue
        x0, y0, z0, x1, y1, z1 = s[:6]
        l3 = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2 + (z1 - z0) ** 2)
        if l3 < 1e-9:
            continue
        v = s[9] * abs(z1 - z0) / l3
        if v > zr:
            zr, zline = v, s[8] + 1
        fx = max(fx, s[9])
    res['z_rate_max'] = round(zr, 1); res['z_rate_line'] = zline; res['feed_max'] = fx
    res['time_min'] = round(sum(seg_time(s) for s in segs if s[0] is not None) , 2)
    res['secs'] = round(time.time() - t0, 1)
    return res


def run(job, prog, workers):
    W, L, T = JOBS[job]
    grid = esim.Grid(W, L, T)
    sd = os.path.join(OUT, 'snap_%s_%s' % (job, prog))
    os.makedirs(sd, exist_ok=True)
    path = os.path.join(ROOT, 'nc', job, '%s_%s.cnc' % (job, prog))
    raw = open(path, 'rb').read()
    oL = raw.decode().splitlines()
    rs = restarts_of(job, prog)
    Ns = sorted(set(N for N, _ in rs))
    segs, ev, up = esim.parse(oL)
    st = start_states(job, grid, None)[prog]
    tags = [t for t, _ in st]
    meta = dict(tags=tags, seg_lines=[s[8] for s in segs], md5=hashlib.md5(raw).hexdigest(), n_lines=len(oL), size=len(raw))
    orig = {}
    for tag, S0 in st:
        np.save(os.path.join(sd, 'S0_%s.npy' % tag), S0)
        S = S0.copy(); E = grid.blank(np.inf)
        # snapshots: before the first segment whose line index >= N-1
        bounds = [(N, N - 1) for N in Ns]
        k = 0; done = 0
        vols = np.zeros(len(segs)); clear = np.full(len(segs), np.nan); where = [None] * len(segs)
        idx = 0
        for N, li in bounds:
            j = idx
            while j < len(segs) and segs[j][8] < li:
                j += 1
            v, c, w = apply(grid, S, E, segs[idx:j])
            vols[idx:j] = v; clear[idx:j] = c; where[idx:j] = w
            idx = j
            np.save(os.path.join(sd, 'S_%s_%d.npy' % (tag, N)), S)
            if tag == tags[0]:
                np.save(os.path.join(sd, 'E_%d.npy' % N), E)
        v, c, w = apply(grid, S, E, segs[idx:])
        vols[idx:] = v; clear[idx:] = c; where[idx:] = w
        np.save(os.path.join(sd, 'S_%s_full.npy' % tag), S)
        np.save(os.path.join(sd, 'vols_%s.npy' % tag), vols)
        if tag == tags[0]:
            np.save(os.path.join(sd, 'E_full.npy'), E)
        rap = [(i, cc) for i, cc in enumerate(clear) if not np.isnan(cc)]
        orig[tag] = dict(rapid_min_clear=min([cc for _, cc in rap] or [None]),
                         n_rapids_under_0_3=sum(1 for _, cc in rap if cc < 0.3 - 1e-6),
                         n_rapids_into_wood=sum(1 for _, cc in rap if cc < -0.01),
                         rapid_clear_by_line=[(segs[i][8] + 1, round(cc, 3), where[i]) for i, cc in rap if cc < 0.3 - 1e-6],
                         total_vol=round(float(vols.sum()), 1))
    json.dump(meta, open(os.path.join(sd, 'meta.json'), 'w'))
    tl = np.zeros(len(oL))
    for s in segs:
        if s[0] is not None:
            tl[s[8]] += seg_time(s)
    np.save(os.path.join(sd, 'time_by_line.npy'), tl)
    np.save(os.path.join(sd, 'vols_by_line.npy'), np.bincount(np.array([s[8] for s in segs]), weights=np.load(os.path.join(sd, 'vols_%s.npy' % tags[0])), minlength=len(oL)))
    with Pool(workers, initializer=worker_init, initargs=(job, prog, sd)) as p:
        results = p.map(check_one, rs, chunksize=1)
    out = dict(job=job, prog=prog, md5=meta['md5'], n_lines=len(oL), size=len(raw), orig=orig, restarts=results,
               orig_unknown_xy_plunges=up, orig_time_min=round(float(tl.sum()), 2))
    json.dump(out, open(os.path.join(OUT, 'res_%s_%s.json' % (job, prog)), 'w'), indent=1, default=str)
    return out


if __name__ == '__main__':
    job = sys.argv[1]; progs = sys.argv[2].split(',') if len(sys.argv) > 2 else PROGS
    w = int(os.environ.get('WORKERS', '4'))
    for prog in progs:
        t0 = time.time()
        o = run(job, prog, w)
        bad = [r['file'] for r in o['restarts'] if any(r['tags'][t]['realistic']['n_over'] for t in r['tags']) or r['tags'][list(r['tags'])[0]]['strict']['n_over']]
        print(job, prog, 'restarts', len(o['restarts']), 'not equal:', bad, '%.0fs' % (time.time() - t0), flush=True)
