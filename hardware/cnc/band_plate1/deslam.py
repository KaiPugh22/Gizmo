"""A rapid that would meet wood with the zero 0.5 off becomes a feed (skill, 2026-12-06). The function is
wing_oak/oak_nc.py's deslam(), copied on 2026-12-11 so this job does not import the oak generator, with one change:
it also finds a rapid that meets the wood part-way along (marked below).
Why: README.md, "Zero off by 0.5"."""
import math

Z_MAX = 600                 # the Z1's Z feed limit (machine-setup.md)
F_DOWN = 360                # a straight move down: as block1's plunges


SHIFTS = ((0.5, 0, 0), (-0.5, 0, 0), (0, 0.5, 0), (0, -0.5, 0), (0, 0, -0.5))   # the skill's zero-off audit (2026-12-06)


def deslam(files, N, EC):
    """Every rapid that would meet wood with the zero 0.5 off (in X, Y or Z) becomes a feed at F1200: a wrong zero then
    cuts slowly instead of slamming (skill, 2026-12-06). files: [(path, side, before)] in run order. Returns the count."""
    import re
    import numpy as np
    m_top, m_bot = (lambda x, y: (x, y)), N.bottom_xy
    n_fixed = 0
    for _round in range(4):
        bad = {}
        for sh in SHIFTS:
            surf = None
            for f, side, _ in files:
                ln = open(f).read().splitlines()
                if side == 'top':
                    _, rap, _ = EC.simulate(ln, m_top, sh)
                else:
                    surf, rap, _ = EC.simulate(ln, m_bot, sh, surf=surf)
                for c in rap:
                    if c[4] > 0.1:
                        bad.setdefault(f, []).append((c[0] - sh[0], c[1] - sh[1], c[2] - sh[2]))
        if not bad:
            return n_fixed
        for f, pts in bad.items():
            ln = open(f).read().splitlines()
            P = np.array(pts)
            st, hit, last = {}, set(), None
            for i, l in enumerate(ln):
                mv, _, _ = N.moves([l], st)
                for q in mv:
                    if q[0] is None:
                        continue
                    if q[4] and last is not None:
                        # changed here on 2026-12-11: the wood may be met part-way along a rapid, not only at its end
                        # (a 0.7 mm link between two finishing rows did, on the 93.3 x 124.5 blank), so measure from
                        # each bad point to the whole move
                        a, b = np.array(last[:3], float), np.array(q[:3], float)
                        ab = b - a
                        L2 = float(ab @ ab)
                        t = np.zeros(len(P)) if L2 < 1e-12 else np.clip(((P - a) @ ab) / L2, 0.0, 1.0)
                        d = np.linalg.norm(a + t[:, None] * ab - P, axis=1)
                        if np.any(d < 0.16):
                            hit.add(i)
                    last = q
            if not hit:
                raise SystemExit('deslam: could not find the rapids in %s' % f)
            out, f_mod, mode, pos, restore = [], None, 0, [None, None, None], False
            for i, l in enumerate(ln):
                body = re.sub(r'\(.*?\)', '', l).upper()
                w = dict((k, float(v)) for k, v in re.findall(r'([XYZF])([-+]?\d*\.?\d+)', body))
                gs = [int(g) for g in re.findall(r'G(\d+)', body) if int(g) in (0, 1, 2, 3)]
                new = [w.get(k, pos[j]) for j, k in enumerate('XYZ')]
                if i in hit:
                    down = None not in pos and abs(new[0] - pos[0]) < 1e-6 and abs(new[1] - pos[1]) < 1e-6 and new[2] < pos[2]
                    if down:
                        fr = F_DOWN
                    else:
                        dl = math.sqrt(sum((a_ - b_) ** 2 for a_, b_ in zip(new, pos))) if None not in pos else 0
                        dz = abs(new[2] - pos[2]) if None not in pos else 0
                        fr = 1200 if dl < 1e-9 or 1200 * dz / dl <= Z_MAX else math.floor(Z_MAX * dl / dz)
                    if out and out[-1].startswith('(safe entry: rapid to just over the wood'):
                        out[-1] = out[-1].replace('(safe entry: rapid to just over the wood', '(safe entry: down to just over the wood at a feed')
                    out.append(re.sub(r'\bG0\b', 'G1', l).rstrip() + ' F%d (was a rapid: a feed in case the zero is off)' % fr)
                    n_fixed += 1
                    restore = True
                    mode = 1
                    pos = new
                    continue
                if gs:
                    mode = gs[-1]
                if restore and re.search(r'[XYZ]', body):
                    if not gs:                                  # the program's own mode here was a rapid
                        l = 'G0 ' + l.strip()
                        mode = 0
                    elif mode in (1, 2, 3) and 'F' not in w and f_mod is not None:
                        l = l.rstrip() + ' F%g' % f_mod         # and its own feed back
                    restore = False
                if 'F' in w:
                    f_mod = w['F']
                pos = new
                out.append(l)
            open(f, 'w').write('\n'.join(out) + '\n')
    raise SystemExit('deslam: rapids into wood with the zero off are still left')
