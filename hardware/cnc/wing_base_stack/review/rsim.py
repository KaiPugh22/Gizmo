"""Independent review simulator for wing_base_stack. Own G-code parser, own height map. Not the builder's code."""
import re, math, json, sys
import numpy as np

R1 = 3.175 / 2
TIP_R, TAN15 = 0.15, math.tan(math.radians(15))
WORD = re.compile(r'([A-Z])\s*([-+]?(?:\d+\.?\d*|\.\d+))')

def parse(path):
    """Return list of moves: dict(kind, a(xyz), b(xyz), F, S, tool, line, i_line, sec, arc...) and comment stats."""
    st = dict(x=None, y=None, z=None, F=None, S=0, tool=None, mode=None, absmode=True, spin=False)
    moves, comments, bad_comments, other = [], [], [], []
    sec = ''
    for il, raw in enumerate(open(path).read().splitlines()):
        line = raw.strip()
        # comments
        cms = re.findall(r'\(([^()]*)\)', line)
        if '(' in line or ')' in line:
            # exactly one plain (...) at end, no bracket inside
            m = re.match(r'^(.*?)\(([^()]*)\)\s*$', line)
            if not m or line.count('(') != 1 or line.count(')') != 1:
                bad_comments.append((il + 1, raw))
            else:
                comments.append((il + 1, m.group(2)))
                if m.group(1).strip() == '':
                    sec = m.group(2)
            line = re.sub(r'\(.*?\)', '', line).strip()
        if not line:
            continue
        if ';' in line:
            bad_comments.append((il + 1, raw))
        words = WORD.findall(line.upper())
        g = [float(v) for k, v in words if k == 'G']
        d = {k: float(v) for k, v in words if k not in 'GM'}
        mm = [float(v) for k, v in words if k == 'M']
        for gv in g:
            if gv in (0, 1, 2, 3):
                st['mode'] = int(gv)
            elif gv == 91:
                st['absmode'] = False
            elif gv == 90:
                st['absmode'] = True
            elif gv in (17, 21, 94, 54, 28, 90.1):
                pass
            else:
                other.append((il + 1, raw))
        if 'T' in d and 6 in mm:
            st['tool'] = int(d['T'])
        if 'S' in d:
            st['S'] = d['S']
        if 'F' in d:
            st['F'] = d['F']
        if 3 in mm: st['spin'] = True
        if 5 in mm: st['spin'] = False
        if 28 in g:
            moves.append(dict(kind='home', line=il + 1)); continue
        if any(k in d for k in 'XYZ') and st['mode'] is not None:
            assert st['absmode']
            a = (st['x'], st['y'], st['z'])
            b = (d.get('X', st['x']), d.get('Y', st['y']), d.get('Z', st['z']))
            mv = dict(kind=st['mode'], a=a, b=b, F=st['F'], S=st['S'], tool=st['tool'], line=il + 1, sec=sec,
                      spin=st['spin'], raw=raw)
            if st['mode'] in (2, 3):
                mv['I'], mv['J'] = d.get('I', 0.0), d.get('J', 0.0)
                assert 'R' not in d
            moves.append(mv)
            st['x'], st['y'], st['z'] = b
    return moves, comments, bad_comments, other

def chords(mv, maxang=math.radians(6)):
    a, b = mv['a'], mv['b']
    if mv['kind'] in (0, 1):
        return [(np.array(a, float), np.array(b, float))]
    cx, cy = a[0] + mv['I'], a[1] + mv['J']
    r = math.hypot(a[0] - cx, a[1] - cy)
    r2 = math.hypot(b[0] - cx, b[1] - cy)
    assert abs(r - r2) < 0.01, (mv['line'], r, r2)
    t0 = math.atan2(a[1] - cy, a[0] - cx)
    t1 = math.atan2(b[1] - cy, b[0] - cx)
    if mv['kind'] == 3:
        sweep = (t1 - t0) % (2 * math.pi)
    else:
        sweep = -((t0 - t1) % (2 * math.pi))
    if abs(sweep) < 1e-9 and math.hypot(a[0]-b[0], a[1]-b[1]) < 1e-6:
        sweep = 2 * math.pi if mv['kind'] == 3 else -2 * math.pi     # full circle, as the controller reads it
    n = max(1, int(math.ceil(abs(sweep) / maxang)))
    pts = []
    for i in range(n + 1):
        t = t0 + sweep * i / n
        pts.append(np.array([cx + r * math.cos(t), cy + r * math.sin(t), a[2] + (b[2] - a[2]) * i / n]))
    mv['sweep'] = sweep; mv['r'] = r
    return list(zip(pts[:-1], pts[1:]))

class Grid:
    def __init__(self, W, L, T, px=0.03, margin=4.0):
        self.W, self.L, self.T, self.px = W, L, T, px
        self.x0 = self.y0 = -margin
        self.nx = int((W + 2 * margin) / px) + 1
        self.ny = int((L + 2 * margin) / px) + 1
        self.xs = self.x0 + np.arange(self.nx) * px
        self.ys = self.y0 + np.arange(self.ny) * px
        inb = ((self.xs >= 0) & (self.xs <= W))[:, None] & ((self.ys >= 0) & (self.ys <= L))[None, :]
        self.inb = inb
        self.H = np.where(inb, 0.0, -50.0)
        self.Zmin = np.full((self.nx, self.ny), 99.0)     # lowest tool point reached, anywhere
    def win(self, lo, hi, r):
        i0 = max(0, int((lo[0] - r - self.x0) / self.px) - 1); i1 = min(self.nx, int((hi[0] + r - self.x0) / self.px) + 2)
        j0 = max(0, int((lo[1] - r - self.y0) / self.px) - 1); j1 = min(self.ny, int((hi[1] + r - self.y0) / self.px) + 2)
        return slice(i0, i1), slice(j0, j1)

    def footprint(self, p, q, tool):
        """Lowest tool surface over the sub-grid swept by p->q (straight, z linear). Returns slices, zsurf array."""
        r = R1 if tool == 1 else R1
        lo = np.minimum(p[:2], q[:2]); hi = np.maximum(p[:2], q[:2])
        si, sj = self.win(lo, hi, r)
        X = self.xs[si][:, None]; Y = self.ys[sj][None, :]
        d = q[:2] - p[:2]; L2 = float(d @ d)
        if tool == 1:
            if L2 < 1e-14:
                m = (X - p[0]) ** 2 + (Y - p[1]) ** 2 <= r * r
                return si, sj, np.where(m, min(p[2], q[2]), np.inf)
            t0 = ((X - p[0]) * d[0] + (Y - p[1]) * d[1]) / L2
            ex = X - p[0] - t0 * d[0]; ey = Y - p[1] - t0 * d[1]
            p2 = ex * ex + ey * ey
            hh = np.sqrt(np.maximum(r * r - p2, 0)) / math.sqrt(L2)
            ta, tb = np.clip(t0 - hh, 0, 1), np.clip(t0 + hh, 0, 1)
            m = (p2 <= r * r) & (t0 - hh <= 1) & (t0 + hh >= 0)
            za = p[2] + (q[2] - p[2]) * ta; zb = p[2] + (q[2] - p[2]) * tb
            return si, sj, np.where(m, np.minimum(za, zb), np.inf)
        else:   # V bit: cone, sample along the segment
            n = max(1, int(math.sqrt(L2) / 0.01))
            out = np.full((len(self.xs[si]), len(self.ys[sj])), np.inf)
            for k in range(n + 1):
                c = p + (q - p) * k / n
                rr = np.hypot(X - c[0], Y - c[1])
                zs = c[2] + np.maximum(rr - TIP_R, 0) / TAN15
                zs = np.where(rr <= r, zs, np.inf)
                out = np.minimum(out, zs)
            return si, sj, out

def run(path, W, L, T, off=(0, 0, 0), px=0.03, snap_secs=None, stop_at_line=None):
    """Simulate. off: the zero's error (program coords + off = real). Returns grid and the per-move report."""
    moves, comments, badc, other = parse(path)
    G = Grid(W, L, T, px)
    rep = dict(rapid_hits=[], plunges=[], air_feed_cuts=[], loads=[], feed_over=[], zfeed_over=[], spin_off_cut=[],
               below=[], rpm=set(), tools=set())
    offv = np.array(off, float)
    bot = -T
    for mv in moves:
        if mv['kind'] == 'home':
            continue
        if stop_at_line and mv['line'] >= stop_at_line:
            break
        if None in mv['a']:
            continue
        tool = mv['tool']; rep['tools'].add(tool)
        segs = chords(mv)
        removed = 0.0
        hit = 0.0
        length = 0.0
        for p, q in segs:
            p = p + offv; q = q + offv
            length += float(np.linalg.norm(q - p))
            # split ramps
            nz = max(1, int(abs(q[2] - p[2]) / 0.02))
            for k in range(nz):
                pa = p + (q - p) * k / nz; pb = p + (q - p) * (k + 1) / nz
                si, sj, zs = G.footprint(pa, pb, tool)
                Hs = G.H[si, sj]
                depth = Hs - zs
                dmax = float(np.max(depth)) if depth.size else -1
                if dmax > 0.002:
                    if mv['kind'] == 0:
                        hit = max(hit, dmax)
                    # volume: metal only above bot
                    newH = np.minimum(Hs, zs)
                    rem = (np.clip(Hs, bot, None) - np.clip(newH, bot, None))
                    removed += float(rem.sum()) * px * px
                    G.H[si, sj] = newH
                G.Zmin[si, sj] = np.minimum(G.Zmin[si, sj], zs)
        if mv['kind'] == 0 and hit > 0:
            rep['rapid_hits'].append((mv['line'], round(hit, 3), mv['raw']))
        dxy = math.hypot(mv['b'][0] - mv['a'][0], mv['b'][1] - mv['a'][1]) if mv['kind'] in (0, 1) else 1
        if mv['kind'] == 1 and dxy < 1e-6 and mv['b'][2] < mv['a'][2] and removed > 0.0005 and tool == 1:
            rep['plunges'].append((mv['line'], round(removed, 4), mv['raw']))
        if mv['kind'] != 0 and removed > 0:
            if not mv['spin']:
                rep['spin_off_cut'].append(mv['line'])
            if mv['F'] and mv['F'] >= 600 and removed > 0.0005:
                rep['air_feed_cuts'].append((mv['line'], round(removed, 4), mv['raw']))
            if mv['S'] and mv['F']:
                t_min = length / mv['F']
                lpt = removed / (t_min * mv['S'])
                rep['loads'].append((lpt, mv['line'], mv['F'], removed, length, mv['sec'][:60]))
        if mv['kind'] in (1, 2, 3):
            if mv['F'] and mv['F'] > 1200: rep['feed_over'].append(mv['line'])
            dz = abs(mv['b'][2] - mv['a'][2])
            if mv['F'] and length > 0 and dz > 1e-9:
                vz = mv['F'] * dz / length
                if vz > 600.001: rep['zfeed_over'].append((mv['line'], vz))
        if mv['S']: rep['rpm'].add(mv['S'])
    rep['rpm'] = sorted(rep['rpm']); rep['tools'] = sorted(t for t in rep['tools'] if t)
    return G, rep, moves, comments, badc, other
