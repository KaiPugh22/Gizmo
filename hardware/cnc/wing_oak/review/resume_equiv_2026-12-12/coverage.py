"""Coverage of the restart points and the INDEX.md ranges, against the original programs (reviewer's own)."""
import glob, hashlib, json, math, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import esim
ROOT = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/wing_oak'
OUT = os.environ.get('REVIEW_OUT') or '/private/tmp/oak_resume_review'   # 2.5 GB of height maps: keep them out of the repo
os.makedirs(OUT, exist_ok=True)
PROGS = ['TOP', 'BOTTOM_page', 'BOTTOM_engrave', 'BOTTOM_outline']
SUBC = re.compile(r'^\((safe |was a |spot for |scratch|level)')


def index_rows(job):
    txt = open(os.path.join(ROOT, 'nc', job, 'resume', 'INDEX.md')).read()
    rows = {}; md5s = {}
    cur = None
    for ln in txt.splitlines():
        m = re.match(r'^## `(\w+)\.cnc`', ln)
        if m:
            cur = m.group(1); rows[cur] = []; continue
        m = re.match(r'^\| `(\w+)\.cnc` \| (\d+) \| `([0-9a-f]+)` \|', ln)
        if m:
            md5s[m.group(1)] = (int(m.group(2)), m.group(3)); continue
        if cur and ln.startswith('| ') and re.match(r'\| \d', ln):
            c = [x.strip() for x in ln.strip('|').split('|')]
            a, b = [int(v) for v in c[0].split(' - ')]
            pl = [float(v) for v in c[1].split(' - ')]
            pb = [float(v) for v in c[2].split(' - ')]
            m2 = re.search(r'_from_(\d+)_', c[3])
            rows[cur].append(dict(a=a, b=b, pl=pl, pb=pb, file=c[3], N=int(m2.group(1)) if m2 else None, start=c[4][:60]))
    return rows, md5s


def main(job):
    rows, md5s = index_rows(job)
    report = {}
    for prog in PROGS:
        name = '%s_%s' % (job, prog)
        path = os.path.join(ROOT, 'nc', job, name + '.cnc')
        raw = open(path, 'rb').read(); L = raw.decode().splitlines(); n = len(L); size = len(raw)
        boff = [0]
        for ln in raw.split(b'\n'):
            boff.append(boff[-1] + len(ln) + 1)
        sd = os.path.join(OUT, 'snap_%s_%s' % (job, prog))
        vbl = np.load(os.path.join(sd, 'vols_by_line.npy')); tbl = np.load(os.path.join(sd, 'time_by_line.npy'))
        Ns = sorted(int(re.search(r'_from_(\d+)_', os.path.basename(p)).group(1))
                    for p in glob.glob(os.path.join(ROOT, 'nc', job, 'resume', name + '_from_*.cnc')))
        r = dict(n_lines=n, md5=hashlib.md5(raw).hexdigest(), index_md5=md5s.get(name), restarts=Ns)
        # stages and tool loads
        m6 = [i for i, s in enumerate(L) if re.match(r'T\d+M6', esim.code(s))]
        body0 = m6[0]
        stages = [(i, L[i].strip()) for i in range(body0, n) if L[i].strip().startswith('(') and not esim.code(L[i]) and not SUBC.match(L[i].strip())]
        cum = np.concatenate([[0.0], np.cumsum(vbl)])           # volume in lines [0, i)
        tcum = np.concatenate([[0.0], np.cumsum(tbl)])
        starts = [1] + Ns                                         # 1 = the original from its start
        def best_restart(line_idx):                               # latest restart (1-based start) at or before 0-based line_idx+1
            k = [N for N in starts if N - 1 <= line_idx]
            return k[-1]
        st_rep = []
        for i, t in stages + [(q, 'M6 T%s' % re.match(r'T(\d+)', esim.code(L[q])).group(1)) for q in m6]:
            # end of this stage: next stage line
            nxt = [q for q, _ in stages if q > i]
            e = nxt[0] if nxt else n
            vol = cum[e] - cum[i]
            if t.startswith('M6'):
                e2 = [q for q, _ in stages if q > i]
                vol = cum[n] - cum[i]
            # first line in [i, e) with volume
            fc = next((q for q in range(i, n) if vbl[q] > 1e-9), None)
            N = best_restart(fc if fc is not None else i)
            pre = cum[fc] - cum[N - 1] if fc is not None else 0.0     # wood cut between that restart's start and this stage's first cut
            st_rep.append(dict(line=i + 1, title=t[:70], stage_vol=round(float(vol), 2), first_cut_line=None if fc is None else fc + 1,
                               restart=N, recut_before_stage_mm3=round(float(pre), 2),
                               own_restart=bool(pre < 0.01)))
        r['stages'] = st_rep
        # gaps between consecutive restart starts (and the file end)
        gaps = []
        bnds = starts + [n + 1]
        for a, b in zip(bnds[:-1], bnds[1:]):
            gaps.append(dict(start=a, end=b - 1, pct_lines=round(100.0 * (b - a) / n, 1),
                             pct_bytes=round(100.0 * (boff[b - 1] - boff[a - 1]) / size, 1),
                             minutes=round(float(tcum[b - 1] - tcum[a - 1]), 2),
                             pct_time=round(100.0 * float(tcum[b - 1] - tcum[a - 1]) / float(tcum[n]), 1),
                             pct_vol=round(100.0 * float(cum[b - 1] - cum[a - 1]) / float(cum[n]), 1)))
        r['gaps'] = gaps
        r['total_minutes_model'] = round(float(tcum[n]), 2)
        # INDEX rows
        rr = rows.get(name, [])
        chk = []
        for k, row in enumerate(rr):
            issues = []
            nxt_a = rr[k + 1]['a'] if k + 1 < len(rr) else n + 1
            if row['b'] != nxt_a - 1:
                issues.append('range end %d != next start - 1 (%d)' % (row['b'], nxt_a - 1))
            if row['N'] is not None and row['N'] > row['a']:
                issues.append('file starts at %d after the range start %d' % (row['N'], row['a']))
            if row['N'] is not None and row['N'] < row['a']:
                # a row that starts later than its file: fine only if nothing is cut between N and a (or it is a FROM THE START)
                gap_vol = cum[row['a'] - 1] - cum[row['N'] - 1]
                if gap_vol > 0.01 and k != 0:
                    issues.append('file starts %d lines before its range (%.1f mm3 cut there)' % (row['a'] - row['N'], gap_vol))
            if row['N'] is None and row['a'] != 1:
                issues.append('original row not at line 1')
            # percent: the displayed lower bound, read as the Carvera's position, must not land before the row's file start
            Nf = row['N'] if row['N'] is not None else 1
            exp_pl = (round(100.0 * (row['a'] - 1) / n, 1), round(100.0 * row['b'] / n, 1))
            exp_pb = (round(100.0 * boff[row['a'] - 1] / size, 1), round(100.0 * boff[row['b']] / size, 1))
            # line shown at percent P: by lines ceil(P*n/100); by bytes the line holding byte P*size/100
            def line_at_lines(P):
                return max(1, int(math.floor(P / 100.0 * n)) + 1)
            def line_at_bytes(P):
                b = P / 100.0 * size
                return int(np.searchsorted(np.array(boff), b, side='right'))
            lo_l, lo_b = line_at_lines(row['pl'][0]), line_at_bytes(row['pb'][0])
            nxt_l, nxt_b = line_at_lines(row['pl'][0] + 0.1), line_at_bytes(row['pb'][0] + 0.1)
            chk.append(dict(row=k, a=row['a'], b=row['b'], N=row['N'], pl=row['pl'], pb=row['pb'], exp_pl=exp_pl, exp_pb=exp_pb,
                            line_at_lo_pct_lines=lo_l, line_at_lo_pct_bytes=lo_b, line_at_lo_plus_0_1_lines=nxt_l,
                            line_at_lo_plus_0_1_bytes=nxt_b, issues=issues,
                            lines_50_as_pct=round(5000.0 / n, 2)))
        r['index_rows'] = chk
        r['index_files_exist'] = all(os.path.exists(os.path.join(ROOT, 'nc', job, row['file'].strip('`'))) or not row['file'].startswith('`resume/')
                                     for row in rr)
        report[prog] = r
    json.dump(report, open(os.path.join(OUT, 'cov_%s.json' % job), 'w'), indent=1)
    return report


if __name__ == '__main__':
    rep = main(sys.argv[1])
    for prog, r in rep.items():
        print('==', prog, r['n_lines'], r['md5'], r['index_md5'], 'restarts', len(r['restarts']), 'model min', r['total_minutes_model'])
        for s in r['stages']:
            if not s['own_restart'] and s['stage_vol'] > 0.01:
                print('   NO OWN RESTART:', s)
        g = max(r['gaps'], key=lambda q: q['pct_lines'])
        gt = max(r['gaps'], key=lambda q: q['pct_time'])
        print('   max gap by lines', g)
        print('   max gap by time ', gt)
        for c in r['index_rows']:
            flag = c['issues'] or (c['N'] and (c['line_at_lo_plus_0_1_lines'] < c['N'] or c['line_at_lo_plus_0_1_bytes'] < c['N'])) or tuple(c['pl']) != tuple(c['exp_pl']) or tuple(c['pb']) != tuple(c['exp_pb'])
            if flag:
                print('   ROW', c)
