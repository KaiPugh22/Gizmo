"""Placement helper for BC-EYE. Run with KiCad's Python. Local coordinates: (0,0) is the
outline's top-left corner, y down, board 45 x 45. Everything goes on the top side.

    from lib import Layout
    L = Layout(BASE)
    L.put('U11', 40.4, 4.6, 180)              # footprint origin at (x, y), rotation in degrees
    L.keepout(30, 0, 45, 4.6)                 # no part may enter this rectangle
    L.snap('C28', ['U10.59', 'U10.58'])       # nearest legal spot to those pins, any rotation
    L.report()                                # overlaps, unplaced, out of bounds
    L.save(OUT)                               # writes a board file; BASE is never touched
Courtyards may touch but not overlap. Rotation: +90 is counter-clockwise as seen on screen.
"""
import math, pcbnew
X0, Y0, W = 170.0, 20.0, 45.0
OUTSIDE_OK = {'J1', 'SW1'}          # bodies that may overhang the edge

def rot(p, r):
    x, y = p; r %= 360
    return {0: (x, y), 90: (y, -x), 180: (-x, -y), 270: (-y, x)}[r]

class Layout:
    def __init__(self, base):
        self.b = pcbnew.LoadBoard(base); self.base = base
        self.f = {f.GetReference(): f for f in self.b.GetFootprints()}
        self.geo = {}; self.pos = {}; self.zones = []
        for r, f in self.f.items():
            if f.IsFlipped(): f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            f.SetOrientationDegrees(0); f.SetPosition(pcbnew.VECTOR2I(0, 0))
            xs, ys = [], []
            for g in f.GraphicalItems():
                if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
                    c = g.GetBoundingBox()
                    xs += [pcbnew.ToMM(c.GetLeft()), pcbnew.ToMM(c.GetRight())]; ys += [pcbnew.ToMM(c.GetTop()), pcbnew.ToMM(c.GetBottom())]
            pads = [(p.GetNumber(), p.GetNetname(), pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)) for p in f.Pads()]
            if not xs:
                xs = [q[2] for q in pads]; ys = [q[3] for q in pads]
            self.geo[r] = dict(box=(min(xs), max(xs), min(ys), max(ys)), pads=pads)
        self.put('H1', 3, 3, 0); self.put('H2', 42, 42, 0)

    def rect(self, ref, x, y, r):
        a, c, e, g = self.geo[ref]['box']
        pts = [rot(p, r) for p in ((a, e), (a, g), (c, e), (c, g))]
        return min(p[0] for p in pts) + x, max(p[0] for p in pts) + x, min(p[1] for p in pts) + y, max(p[1] for p in pts) + y

    def box(self, ref):
        return self.rect(ref, *self.pos[ref])

    def put(self, ref, x, y, r=0):
        self.pos[ref] = (float(x), float(y), r % 360)

    def edge(self, ref, r, left=None, right=None, top=None, bottom=None, x=None, y=None):
        """Place by courtyard: left= distance of its left side from x=0, right= of its right
        side from x=45, likewise top and bottom. x or y fix the origin on the other axis."""
        a, c, e, g = self.rect(ref, 0, 0, r)
        if left is not None: x = left - a
        if right is not None: x = W - right - c
        if top is not None: y = top - e
        if bottom is not None: y = W - bottom - g
        self.put(ref, x, y, r)

    def keepout(self, x0, y0, x1, y1):
        self.zones.append((x0, x1, y0, y1))

    def pad(self, ref, num):
        x, y, r = self.pos[ref]
        out = []
        for n, net, px, py in self.geo[ref]['pads']:
            if n == str(num):
                q = rot((px, py), r); out.append((q[0] + x, q[1] + y, net))
        if not out: raise KeyError(f'{ref}.{num}')
        return out[0]

    def pads(self, ref):
        x, y, r = self.pos[ref]
        return [(n, net) + tuple(a + b for a, b in zip(rot((px, py), r), (x, y))) for n, net, px, py in self.geo[ref]['pads']]

    def _clear(self, ref, rc):
        a, c, e, g = rc
        if ref not in OUTSIDE_OK and (a < 0.2 or c > W - 0.2 or e < 0.2 or g > W - 0.2): return False
        for z in self.zones:
            if a < z[1] and z[0] < c and e < z[3] and z[2] < g: return False
        for o in self.pos:
            if o == ref: continue
            q = self.box(o)
            if a < q[1] and q[0] < c and e < q[3] and q[2] < g: return False
        return True

    def snap(self, ref, pins, radius=6.0, step=0.05, rots=(0, 90, 180, 270)):
        """Nearest legal position to the named pins ('U10.59'). Each pin is matched to the
        pad of this part on the same net, so the part ends up the right way round."""
        tg = []
        for s in pins:
            u, n = s.split('.'); tg.append(self.pad(u, n))
        cx = sum(t[0] for t in tg) / len(tg); cy = sum(t[1] for t in tg) / len(tg)
        pads = self.geo[ref]['pads']
        best = None; n = int(radius / step)
        cand = sorted(((i * step) ** 2 + (j * step) ** 2, i, j) for i in range(-n, n + 1) for j in range(-n, n + 1))
        for r in rots:
            rp = [(net, rot((px, py), r)) for _, net, px, py in pads]
            for d2, i, j in cand:
                if best is not None and math.sqrt(d2) > best[0] + 2: break
                x, y = cx + i * step, cy + j * step
                cost = 0
                for t in tg:
                    m = [math.dist((q[0] + x, q[1] + y), t[:2]) for net, q in rp if net == t[2]]
                    if not m: raise ValueError(f'{ref} has no pad on {t[2]}')
                    cost += min(m)
                if best is not None and cost >= best[0]: continue
                if self._clear(ref, self.rect(ref, x, y, r)): best = (cost, x, y, r)
        if best is None: raise RuntimeError(f'no room for {ref} near {pins}')
        self.put(ref, round(best[1], 3), round(best[2], 3), best[3])
        return round(best[0], 2)

    def report(self):
        refs = sorted(self.pos); ov = []
        for i, p in enumerate(refs):
            A = self.box(p)
            for q in refs[i + 1:]:
                B = self.box(q)
                if A[0] < B[1] - 1e-6 and B[0] < A[1] - 1e-6 and A[2] < B[3] - 1e-6 and B[2] < A[3] - 1e-6: ov.append((p, q))
            if p not in OUTSIDE_OK and (A[0] < 0 or A[1] > W or A[2] < 0 or A[3] > W): ov.append((p, 'EDGE'))
        left = sorted(set(self.f) - set(self.pos))
        print('placed', len(self.pos), 'of', len(self.f), 'unplaced', left); print('overlaps', len(ov), ov[:30])
        return ov, left

    def save(self, out):
        for r, (x, y, a) in self.pos.items():
            f = self.f[r]; f.SetOrientationDegrees(a)
            f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(X0 + x), pcbnew.FromMM(Y0 + y)))
        pcbnew.SaveBoard(out, self.b); print('saved', out)
