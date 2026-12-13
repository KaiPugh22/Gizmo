"""Independent height-map simulation of a posted rack program (review only, not the builder's code).
usage: sim.py PROGRAM.cnc --blank W H --thick T [--px 0.02] [--bands Y0 Y1 Y2 Y3 --band-top Zb] [--initial-top Z]
Writes review/out/<name>.json and <name>_h.npy."""
import argparse, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gparse import parse, arc_points

TOOLS = {1: dict(r=3.175 / 2, flute=12.0, name='T1 3.175 1F'), 4: dict(r=0.4, flute=5.5, name='T4 0.8 corn', shank_r=3.175 / 2)}
STICK = 20.0
ap = argparse.ArgumentParser()
ap.add_argument('prog'); ap.add_argument('--blank', nargs=2, type=float, required=True)
ap.add_argument('--thick', type=float, required=True); ap.add_argument('--px', type=float, default=0.02)
ap.add_argument('--bands', nargs=4, type=float); ap.add_argument('--band-top', type=float, default=0.0)
ap.add_argument('--face-top', type=float, default=0.0, help='top of the region between the bands')
ap.add_argument('--name')
A = ap.parse_args()
W, H = A.blank
px = A.px
X0, Y0 = -4.0, -2.0
nx, ny = int((W + 8) / px) + 1, int((H + 4) / px) + 1
xs = X0 + np.arange(nx) * px
ys = Y0 + np.arange(ny) * px
AIR = -100.0
h = np.full((nx, ny), AIR, np.float32)
ix0, ix1 = int(round((0 - X0) / px)), int(round((W - X0) / px))
iy0, iy1 = int(round((0 - Y0) / px)), int(round((H - Y0) / px))
h[ix0:ix1, iy0:iy1] = A.face_top
bandmask = np.zeros_like(h, bool)
if A.bands:
    b0, b1, b2, b3 = A.bands
    for lo, hi in ((b0, b1), (b2, b3)):
        j0, j1 = int(round((lo - Y0) / px)), int(round((hi - Y0) / px))
        h[ix0:ix1, j0:j1] = A.band_top
        bandmask[ix0:ix1, j0:j1] = True
bottom = A.face_top - A.thick

moves = parse(A.prog)
issues = []
stats = {}
def st(tool):
    return stats.setdefault('T%s' % tool, dict(zmin=1e9, xmin=1e9, xmax=-1e9, ymin=1e9, ymax=-1e9, max_wall_contact=0.0,
                                                max_axial_new=0.0, shank_hits=0, min_collet_z=1e9,
                                                full_slot_depth_max=0.0, full_slot_moves=0, feeds={}, cut_len=0.0))

def sweep(p0, p1, r):
    (xa, ya, za), (xb, yb, zb) = p0, p1
    i0 = max(0, int((min(xa, xb) - r - X0) / px) - 1); i1 = min(nx, int((max(xa, xb) + r - X0) / px) + 2)
    j0 = max(0, int((min(ya, yb) - r - Y0) / px) - 1); j1 = min(ny, int((max(ya, yb) + r - Y0) / px) + 2)
    if i1 <= i0 or j1 <= j0:
        return None
    cx = xs[i0:i1][:, None]; cy = ys[j0:j1][None, :]
    dx, dy = xb - xa, yb - ya
    L2 = dx * dx + dy * dy
    wx, wy = cx - xa, cy - ya
    if L2 < 1e-14:
        ok = wx * wx + wy * wy <= r * r
        zm = np.where(ok, min(za, zb), np.inf)
    else:
        wd = wx * dx + wy * dy
        ww = wx * wx + wy * wy
        disc = wd * wd - L2 * (ww - r * r)
        ok = disc >= 0
        sq = np.sqrt(np.where(ok, disc, 0))
        t1 = np.clip((wd - sq) / L2, 0, 1); t2 = np.clip((wd + sq) / L2, 0, 1)
        # recheck clipped endpoints inside the disc
        ok &= (wd + sq) / L2 >= 0
        ok &= (wd - sq) / L2 <= 1
        zm = np.where(ok, np.minimum(za + (zb - za) * t1, za + (zb - za) * t2), np.inf)
    return (slice(i0, i1), slice(j0, j1)), zm, (cx, cy)

sides = {}
pos = None
tool = None
after_tc = False
nmoves = 0
for mv in moves:
    if mv['kind'] == 'TC':
        tool = mv['tool']; after_tc = True; pos = None; continue
    if mv['kind'] == 'G28':
        continue
    p0, p1 = mv['p0'], mv['p1']
    if after_tc:
        # first move after a tool change: must be Z only, high
        if p0[0] is None and (p1[0] is not None or p1[1] is not None):
            issues.append(dict(line=mv['line'], what='XY move right after tool change before any Z lift', p1=p1))
        if p1[2] is not None and p1[2] < 15:
            issues.append(dict(line=mv['line'], what='first move after tool change below Z15', z=p1[2]))
        after_tc = False
    if None in p0 or None in p1:
        continue
    T = TOOLS[tool]; r = T['r']; S = st(tool)
    x, y, z = p1
    S['zmin'] = min(S['zmin'], z); S['xmin'] = min(S['xmin'], x); S['xmax'] = max(S['xmax'], x)
    S['ymin'] = min(S['ymin'], y); S['ymax'] = max(S['ymax'], y)
    if mv['kind'] in ('G2', 'G3'):
        pts, rerr = arc_points(mv)
        if mv.get('full'):
            issues.append(dict(line=mv['line'], what='arc read as FULL circle (start==end at 4 dp)'))
        if rerr > 0.005:
            issues.append(dict(line=mv['line'], what='arc radius mismatch %.4f' % rerr))
        segs = list(zip(pts[:-1], pts[1:]))
        for q in pts:
            S['xmin'] = min(S['xmin'], q[0]); S['xmax'] = max(S['xmax'], q[0]); S['ymin'] = min(S['ymin'], q[1]); S['ymax'] = max(S['ymax'], q[1])
    else:
        segs = [(p0, p1)]
    L = sum(math.dist(a, b) for a, b in segs)
    if mv['kind'] != 'G0' and mv['f']:
        lxy = sum(math.dist(a[:2], b[:2]) for a, b in segs)
        dz = abs(p1[2] - p0[2])
        if L > 0 and mv['f'] * dz / L > 600.5:
            issues.append(dict(line=mv['line'], what='Z feed over 600', zrate=mv['f'] * dz / L))
        if mv['f'] > 1200:
            issues.append(dict(line=mv['line'], what='feed over 1200', f=mv['f']))
    for a, b in segs:
        res = sweep(a, b, r)
        if res is None:
            continue
        sl, zm, (cx, cy) = res
        hb = h[sl]
        cut = hb > zm + 1e-4
        if not cut.any():
            continue
        depth = (hb - zm)[cut]
        dmax = float(depth.max())
        # collet: nut bottom at tool z + 20 over anything standing within ~9.5 of the axis (checked separately)
        if mv['kind'] == 'G0' and dmax > 0.01 and int((depth > 0.01).sum()) > 4:
            issues.append(dict(line=mv['line'], what='RAPID removes material', depth=round(dmax, 4), at=[round(v, 3) for v in b]))
        if T['flute'] < dmax + 1e-6:
            issues.append(dict(line=mv['line'], what='material above the flute', depth=dmax))
        S['max_wall_contact'] = max(S['max_wall_contact'], dmax)
        # feed of a cutting move
        if mv['kind'] != 'G0':
            fk = str(int(mv['f']))
            S['feeds'][fk] = S['feeds'].get(fk, 0) + 1
            if tool == 4 and mv['f'] >= 600 and dmax > 0.01:
                issues.append(dict(line=mv['line'], what='T4 cuts metal at the air feed F%d' % mv['f'], depth=round(dmax, 3)))
            if bandmask[sl][cut].any():
                issues.append(dict(line=mv['line'], what='cuts into a clamp band'))
        # full-slot detection for T1 on straight moves: removed cells on both sides of the path beyond 0.9 r
        if tool == 1 and mv['kind'] in ('G1',) and math.dist(a[:2], b[:2]) > 0.5:
            dx, dy = b[0] - a[0], b[1] - a[1]; Lx = math.hypot(dx, dy)
            lat = ((cx - a[0]) * (-dy) + (cy - a[1]) * dx) / Lx
            latc = np.broadcast_to(lat, cut.shape)[cut]
            # only material that is new at this level: cells whose removal depth exceeds 0.05
            m = depth > 0.05
            if m.any():
                spread = latc[m].max() - latc[m].min()
                if spread > 1.8 * r:
                    S['full_slot_moves'] += 1
                    S['full_slot_depth_max'] = max(S['full_slot_depth_max'], dmax)
                    dm = float(depth[m].max())
                    S.setdefault('slot_depths', {}).setdefault('%.2f' % round(dm, 1), []).append(mv['line'])
        if mv['kind'] != 'G0' and math.dist(a[:2], b[:2]) > 1e-6:
            dx, dy = b[0] - a[0], b[1] - a[1]; Lx = math.hypot(dx, dy)
            latv = np.broadcast_to(((cx - b[0]) * (-dy) + (cy - b[1]) * dx) / Lx, cut.shape)[cut]
            key = 'T%s F%d' % (tool, mv['f'])
            sd = sides.setdefault(key, [0, 0, []])
            if abs(latv.mean()) > 0.02:
                if latv.mean() > 0:
                    sd[0] += 1
                    if len(sd[2]) < 8: sd[2].append(mv['line'])
                else:
                    sd[1] += 1
        h[sl] = np.where(cut, zm, hb).astype(np.float32)
    nmoves += 1

name = A.name or os.path.splitext(os.path.basename(A.prog))[0]
os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out'), exist_ok=True)
base = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', name)
np.save(base + '_h.npy', h)
json.dump(dict(prog=A.prog, grid=dict(X0=X0, Y0=Y0, px=px, nx=nx, ny=ny), blank=[W, H], thick=A.thick, bottom=bottom,
               stats=stats, sides_left_right={k: v for k, v in sides.items()}, issues=issues[:400], n_issues=len(issues)), open(base + '.json', 'w'), indent=1, default=float)
print(json.dumps(dict(sides_left_right=sides, stats=stats, n_issues=len(issues), first=issues[:25]), indent=1, default=float))
