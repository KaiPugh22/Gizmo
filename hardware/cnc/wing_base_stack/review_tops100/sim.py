"""Independent height-map simulation of a program on a W x L x T blank, zero front-left top.
Usage: sim.py program.cnc W L T out.npz"""
import sys, math, json
import numpy as np
from scipy import ndimage
from gparse import parse

PX = 0.05
R1 = 3.175 / 2
TIP, HALF = 0.15, math.radians(15)
SPOTS = lambda W, L: {'FL': (0, 0, 10, 10), 'FR': (W - 10, 0, W, 10), 'BL': (0, L - 10, 10, L), 'BR': (W - 10, L - 10, W, L)}

def run(fn, W, L, T, rpm=12000, snaps_at=('freeing',)):
    moves, issues = parse(fn)
    xs = np.arange(-6, W + 6 + 1e-9, PX); ys = np.arange(-6, L + 6 + 1e-9, PX)
    inb = (xs[:, None] >= 0) & (xs[:, None] <= W) & (ys[None, :] >= 0) & (ys[None, :] <= L)
    H = np.where(inb, 0.0, -50.0)          # uncut top 0, no metal outside the blank
    BOARD = -T
    rep = dict(issues=issues, rapid_min_clear=1e9, rapid_min_clear_uncut=1e9, rapid_worst=None,
               t1_straight_plunges=[], t2_pecks_over=[], feed_load=[], clamp_hits=[], below_board=None,
               min_x=1e9, min_y=1e9, max_x=-1e9, max_y=-1e9, cut_near_spot=[], snaps={}, max_rapid_xyoff=None)
    spots = SPOTS(W, L)
    lowest = 0
    prev_sec = None
    order_sec = []
    for k, m in enumerate(moves):
        if m['kind'] == 'tool':
            continue
        sec = m['sec']
        if sec != prev_sec:
            order_sec.append((m['ln'], sec))
            # snapshot material connectivity at every section start
            mat = (H > BOARD + 0.01) & inb
            lab, n = ndimage.label(mat)
            sizes = ndimage.sum(mat, lab, range(1, n + 1)) * PX * PX
            rep['snaps'][m['ln']] = dict(sec=sec, n=int(n), sizes=sorted([round(float(s), 2) for s in sizes], reverse=True)[:6])
            prev_sec = sec
        (ax, ay, az), (bx, by, bz) = m['a'], m['b']
        tool = m['tool']
        r = R1 if tool == 1 else TIP + 12 * math.tan(HALF)
        for X, Y in ((ax, ay), (bx, by)):
            rep['min_x'] = min(rep['min_x'], X); rep['min_y'] = min(rep['min_y'], Y)
            rep['max_x'] = max(rep['max_x'], X); rep['max_y'] = max(rep['max_y'], Y)
        lo_x, hi_x = min(ax, bx) - r - PX, max(ax, bx) + r + PX
        lo_y, hi_y = min(ay, by) - r - PX, max(ay, by) + r + PX
        i0, i1 = np.searchsorted(xs, lo_x), np.searchsorted(xs, hi_x)
        j0, j1 = np.searchsorted(ys, lo_y), np.searchsorted(ys, hi_y)
        # clamp spots: any part of the bit over a spot while under 12 + 1
        if min(az, bz) < 13:
            for nm, (x0, y0, x1, y1) in spots.items():
                # distance from segment to the spot rectangle, sampled
                for t in np.linspace(0, 1, 50):
                    px_, py_ = ax + (bx - ax) * t, ay + (by - ay) * t
                    dx = max(x0 - px_, 0, px_ - x1); dy = max(y0 - py_, 0, py_ - y1)
                    zz = az + (bz - az) * t
                    if math.hypot(dx, dy) < r and zz < 13:
                        rep['clamp_hits'].append((m['ln'], nm, m['kind'], round(zz, 3))); break
        if i1 <= i0 or j1 <= j0:
            continue
        cx = xs[i0:i1, None]; cy = ys[None, j0:j1]
        dx, dy, dz = bx - ax, by - ay, bz - az
        ll = dx * dx + dy * dy
        if tool == 1:
            # exact flat-end sweep: t-interval where the cell is under the disc; z linear so min at an end
            if ll < 1e-12:
                d2 = (cx - ax) ** 2 + (cy - ay) ** 2
                inside = d2 <= R1 * R1
                zc = np.where(inside, min(az, bz), np.inf)
            else:
                ex, ey = cx - ax, cy - ay
                # |e - t d|^2 <= R^2 :  ll t^2 - 2 (e.d) t + |e|^2 - R^2 <= 0
                b_ = ex * dx + ey * dy
                c_ = ex * ex + ey * ey - R1 * R1
                disc = b_ * b_ - ll * c_
                ok = disc >= 0
                sq = np.sqrt(np.where(ok, disc, 0))
                t0 = np.clip((b_ - sq) / ll, 0, 1); t1 = np.clip((b_ + sq) / ll, 0, 1)
                ok &= t0 <= t1
                # the clipped interval still must be inside the disc: check endpoints actually in range
                zc = np.where(ok, np.minimum(az + dz * t0, az + dz * t1), np.inf)
                # guard: when both roots outside [0,1] on the same side, clip gives t0==t1 at an end with dist>R
                ptx, pty = ax + dx * t0 - cx, ay + dy * t0 - cy
                zc = np.where((ptx ** 2 + pty ** 2) <= R1 * R1 + 1e-9, zc, np.inf)
        else:
            # V-bit: closest point along the segment (pecks are vertical)
            if ll < 1e-12:
                tt = np.zeros_like(cx + cy)
            else:
                tt = np.clip(((cx - ax) * dx + (cy - ay) * dy) / ll, 0, 1)
            d = np.hypot(ax + dx * tt - cx, ay + dy * tt - cy)
            zt = np.minimum(az, bz) if ll < 1e-12 else az + dz * tt
            zc = zt + np.maximum(0, d - TIP) / math.tan(HALF)
        sub = H[i0:i1, j0:j1]
        cut = zc < sub - 1e-9
        if m['kind'] == 'G0' and not (ll < 1e-12 and dz >= 0):
            clear = zc - sub
            fin = np.isfinite(clear) & (sub > -49)
            if fin.any():
                cm = clear[fin].min()
                if cm < rep['rapid_min_clear']:
                    rep['rapid_min_clear'] = float(cm); rep['rapid_worst'] = (m['ln'], float(cm))
                unc = fin & (sub > -1e-9)
                if unc.any():
                    rep['rapid_min_clear_uncut'] = min(rep['rapid_min_clear_uncut'], float(clear[unc].min()))
        else:
            if tool == 1 and ll < 1e-12 and dz < 0 and cut.any():
                rep['t1_straight_plunges'].append((m['ln'], float((sub - zc)[cut].max())))
            if tool == 2 and ll < 1e-12 and dz < 0 and cut.any():
                newd = float((sub - zc)[cut].max())
                if newd > 0.3 + 1e-6:
                    rep['t2_pecks_over'].append((m['ln'], newd))
            if cut.any():
                vol = float((sub - zc)[cut].sum()) * PX * PX
                L3 = math.sqrt(ll + dz * dz)
                revs = L3 / m['f'] * rpm if m['f'] else 1e-9
                if revs > 0:
                    rep['feed_load'].append((m['ln'], vol / revs, m['f'], L3, m['sec'][:40]))
        if cut.any():
            sub[cut] = zc[cut]
        lowest = min(lowest, float(sub.min()))
    rep['lowest'] = lowest
    rep['order_sec'] = order_sec
    return H, xs, ys, rep, moves

if __name__ == '__main__':
    fn, W, L, T, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
    H, xs, ys, rep, moves = run(fn, W, L, T)
    np.savez_compressed(out, H=H, xs=xs, ys=ys)
    fl = sorted(rep['feed_load'], key=lambda v: -v[1])
    rep['feed_load_top'] = fl[:8]
    rep['n_cut_moves'] = len(fl)
    del rep['feed_load']
    json.dump(rep, open(out.replace('.npz', '.json'), 'w'), indent=1, default=str)
    for k, v in rep.items():
        if k in ('snaps', 'order_sec'):
            continue
        print(k, v if not isinstance(v, list) else v[:10])
