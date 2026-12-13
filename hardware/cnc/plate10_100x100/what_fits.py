"""Faster packing estimate (0.5 mm grid): which 10 mm wing parts fit one 100 x 100 plate."""
import itertools, json, struct
import numpy as np
from scipy import ndimage, signal
W = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/stl/'
RES = 0.5
N = int(100 / RES)
CH = 3.175
def load(path):
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[80:84])[0]
    return np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))['v'].astype(float)
def footprint(tri, res=0.25):
    lo = tri.reshape(-1, 3).min(0); hi = tri.reshape(-1, 3).max(0)
    nx = int(np.ceil((hi[0] - lo[0]) / res)) + 3; ny = int(np.ceil((hi[1] - lo[1]) / res)) + 3
    m = np.zeros((ny, nx), bool)
    xs = lo[0] + (np.arange(nx) - 1) * res; ys = lo[1] + (np.arange(ny) - 1) * res
    for t in tri:
        p = t[:, :2]
        i0 = max(0, int((p[:, 0].min() - xs[0]) / res)); i1 = min(nx - 1, int((p[:, 0].max() - xs[0]) / res) + 1)
        j0 = max(0, int((p[:, 1].min() - ys[0]) / res)); j1 = min(ny - 1, int((p[:, 1].max() - ys[0]) / res) + 1)
        d = (p[1, 1] - p[2, 1]) * (p[0, 0] - p[2, 0]) + (p[2, 0] - p[1, 0]) * (p[0, 1] - p[2, 1])
        if abs(d) < 1e-12 or i1 < i0 or j1 < j0: continue
        X, Y = np.meshgrid(xs[i0:i1 + 1], ys[j0:j1 + 1])
        a = ((p[1, 1] - p[2, 1]) * (X - p[2, 0]) + (p[2, 0] - p[1, 0]) * (Y - p[2, 1])) / d
        b = ((p[2, 1] - p[0, 1]) * (X - p[2, 0]) + (p[0, 0] - p[2, 0]) * (Y - p[2, 1])) / d
        m[j0:j1 + 1, i0:i1 + 1] |= (a >= -1e-9) & (b >= -1e-9) & (1 - a - b >= -1e-9)
    m = ndimage.binary_fill_holes(m)
    # to the coarse grid, conservatively (any fine cell set -> coarse cell set)
    f = int(round(RES / res)); ny2, nx2 = -(-m.shape[0] // f), -(-m.shape[1] // f)
    mm = np.zeros((ny2 * f, nx2 * f), bool); mm[:m.shape[0], :m.shape[1]] = m
    c = mm.reshape(ny2, f, nx2, f).any(axis=(1, 3))
    ys_, xs_ = np.where(c)
    return c[ys_.min():ys_.max() + 1, xs_.min():xs_.max() + 1], hi - lo
def disk(r):
    k = int(np.ceil(r / RES)); y, x = np.ogrid[-k:k + 1, -k:k + 1]
    return (x * x + y * y) * RES * RES <= r * r + 1e-9
P = {}
for name, f in (('mount R', 'mount.stl'), ('mount L', 'left/mount_L.stl'), ('base R', 'base_frame.stl'), ('base L', 'left/base_frame_L.stl')):
    m, size = footprint(load(W + f)); P[name] = m
    print('%-8s box %.1f x %.1f x %.1f, outline area %.0f mm2' % (name, size[0], size[1], size[2], m.sum() * RES * RES), flush=True)
def pack(names, edge, gap):
    e = int(np.ceil(edge / RES)); g = disk(gap)
    rots = {n: [np.rot90(P[n], k) for k in range(4)] for n in names}
    grown = {n: [ndimage.binary_dilation(np.pad(r, g.shape[0] // 2), g) for r in rots[n]] for n in names}
    best = None
    for order in itertools.permutations(names):
        for ks in itertools.product(range(4), repeat=len(names)):
            occ = np.zeros((N, N), bool); blk = np.zeros((N + 2 * g.shape[0], N + 2 * g.shape[0]), bool); pad = g.shape[0]
            place = []; ok = True
            for n, k in zip(order, ks):
                m = rots[n][k]; h, w = m.shape
                if w + 2 * e > N or h + 2 * e > N: ok = False; break
                c = signal.fftconvolve(blk[pad:pad + N, pad:pad + N].astype(np.float32), m[::-1, ::-1].astype(np.float32), mode='valid')
                free = c < 0.5
                free[:e, :] = False; free[:, :e] = False; free[free.shape[0] - e:, :] = False; free[:, free.shape[1] - e:] = False
                js, is_ = np.where(free)
                if not len(js): ok = False; break
                idx = np.lexsort((is_, js))[0]; j, i = js[idx], is_[idx]
                occ[j:j + h, i:i + w] |= m
                gm = grown[n][k]; r = g.shape[0] // 2
                blk[pad + j - r:pad + j - r + gm.shape[0], pad + i - r:pad + i - r + gm.shape[1]] |= gm
                place.append((n, int(k) * 90, round(i * RES, 1), round(j * RES, 1), round(w * RES, 1), round(h * RES, 1)))
            if ok:
                ys_, xs_ = np.where(occ)
                used = ((xs_.max() + 1) * RES, (ys_.max() + 1) * RES)
                sc = used[0] * used[1]
                if best is None or sc < best[0]: best = (sc, place, occ.copy(), used)
    return best
out = {}
cases = [(('mount R', 'mount L', 'base R', 'base L'), 'both mounts + both bases'),
         (('mount R', 'mount L', 'base L'), 'both mounts + left base'),
         (('mount R', 'mount L', 'base R'), 'both mounts + right base'),
         (('mount R', 'mount L'), 'both mounts')]
for edge, gap, label in ((CH + 2.0, CH + 0.3, 'sound'), (CH + 0.3, CH + 0.3, 'tight')):
    for names, what in cases:
        b = pack(names, edge, gap)
        print('%-6s %-26s %s' % (label, what, ('FITS in %.1f x %.1f: %s' % (b[3][0], b[3][1], b[1])) if b else 'does not fit'), flush=True)
        if b:
            out['%s | %s' % (label, what)] = dict(place=b[1], used=b[3]); np.save('occ_%s_%s.npy' % (label, what.replace(' ', '_').replace('+', 'and')), b[2])
json.dump(out, open('nest10.json', 'w'), indent=1)
