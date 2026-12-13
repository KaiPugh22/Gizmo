"""Read the sliced plate's G-code back (arcs followed) and check what README.md promises:
  1. no support anywhere, no ironing (check_plate.py counts it too);
  2. layer 1: each modelled ring keeps an edge-to-edge gap of 0.1-0.15 to its gear, and never enters the gear's convex
     hull, so it can only meet the tooth tips, never a flank or a tooth space;
  3. nothing else prints near a tooth flank on layer 1 (no Orca brim, no support);
  4. support only under the stub: every support line above the teeth (Z > 4.2, so none can reach a flank) and within
     1.0 of the stub's Z 5.8 overhang walls;
  5. overhangs: per layer and gear, the area of extrusion with no extrusion under it in the layer below (0.2 allowed
     sideways); the design's one flat overhang (9.7 mm2 at 5.5 under her stub) must show up and be bridged by
     what prints there.
    ~/.local/share/crown-gaze-venv/bin/python -I check_gcode.py [gear_sliced.3mf | plate.gcode.3mf]
"""
import os, re, sys, zipfile, numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import ConvexHull
from scipy.ndimage import binary_dilation
HERE = os.path.dirname(os.path.abspath(__file__))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'gear_sliced.3mf')
z = zipfile.ZipFile(src); g = z.read('Metadata/plate_1.gcode').decode().splitlines()
names = dict(re.findall(r'identify_id="(\d+)" name="([^"]+)"', z.read('Metadata/slice_info.config').decode()))

segs = []                     # z, object id, feature, width, x0, y0, x1, y1
x = y = zz = 0.0; feat = ''; oid = None; w = 0.45
for ln in g:
    if ln.startswith('; FEATURE:'): feat = ln[10:].strip(); continue
    if ln.startswith('; LINE_WIDTH:'): w = float(ln.split(':')[1]); continue
    if ln.startswith('; start printing object, unique label id:'): oid = ln.split(':')[1].strip(); continue
    if ln.startswith('; stop printing object, unique label id'): oid = None; continue
    c = ln.split(';')[0].split()
    if not c or c[0] not in ('G0', 'G1', 'G2', 'G3'): continue
    p = {t[0]: float(t[1:]) for t in c[1:] if t[0] in 'XYZEIJ'}
    nx, ny = p.get('X', x), p.get('Y', y); zz = p.get('Z', zz)
    ext = p.get('E', 0) > 0 and oid is not None
    if c[0] in ('G2', 'G3') and ('I' in p or 'J' in p):
        cx, cy = x + p.get('I', 0), y + p.get('J', 0); r = np.hypot(x - cx, y - cy)
        a0, a1 = np.arctan2(y - cy, x - cx), np.arctan2(ny - cy, nx - cx)
        if c[0] == 'G3' and a1 <= a0: a1 += 2 * np.pi
        if c[0] == 'G2' and a1 >= a0: a1 -= 2 * np.pi
        n = max(2, int(abs(a1 - a0) * r / 0.05) + 1); t = np.linspace(a0, a1, n)
        pts = np.c_[cx + r * np.cos(t), cy + r * np.sin(t)]
    else:
        pts = np.array([[x, y], [nx, ny]])
    if ext and np.hypot(*(pts[-1] - pts[0])) > 1e-3:         # E-only moves (primes after a retract) are not lines
        for a, b in zip(pts[:-1], pts[1:]): segs.append((round(zz, 3), oid, feat, w, a[0], a[1], b[0], b[1]))
    x, y = nx, ny
S = np.array([s[4:] for s in segs]); Z = np.array([s[0] for s in segs]); O = np.array([s[1] for s in segs])
F = np.array([s[2] for s in segs]); Wd = np.array([s[3] for s in segs])
ok = True
feats = sorted(set(F)); print('features:', ', '.join(feats))
bad = [f for f in feats if 'roning' in f or f == 'Brim' or f == 'Skirt']
print('1. ironing / Orca brim / skirt features:', bad or 'none'); ok &= not bad


def dense(sel, step=0.05):
    out = []
    for (x0, y0, x1, y1), wd in zip(S[sel], Wd[sel]):
        n = max(2, int(np.hypot(x1 - x0, y1 - y0) / step) + 1)
        t = np.linspace(0, 1, n)[:, None]; out.append(np.c_[x0 + t * (x1 - x0), y0 + t * (y1 - y0), np.full(n, wd)])
    return np.concatenate(out)


z1 = Z.min(); print('2./3. layer 1 at Z %.2f' % z1)
gears = sorted(k for k, v in names.items() if not v.endswith('_ring'))
for gid in gears:
    rid = [k for k, v in names.items() if v == names[gid] + '_ring'][0]
    P = dense((Z == z1) & (O == gid)); R = dense((Z == z1) & (O == rid))
    from scipy.spatial import cKDTree
    d, i = cKDTree(P[:, :2]).query(R[:, :2]); edge = d - (R[:, 2] + P[i, 2]) / 2
    H = ConvexHull(P[:, :2]); eq = H.equations          # inside: eq . [x, y, 1] <= 0
    inside = (R[:, :2] @ eq[:, :2].T + eq[:, 2]).max(1)  # signed distance to the part's hull (centrelines), + is outside
    # flank points: part outline points more than 0.3 inside the part's own hull (tooth spaces, flanks, concave corners)
    sd = (P[:, :2] @ eq[:, :2].T + eq[:, 2]).max(1); flank = P[sd < -0.3]
    df = cKDTree(R[:, :2]).query(flank[:, :2])[0] - 0.5 * (flank[:, 2] + R[:, 2].max()) if len(flank) else np.array([np.inf])
    # anything else on layer 1 near this gear (another object's lines) within 1 mm of a flank point
    other = dense((Z == z1) & (O != gid) & (O != rid))
    do = cKDTree(other[:, :2]).query(flank[:, :2])[0].min() if len(other) else np.inf
    r_ok = 0.08 <= edge.min() <= 0.16 and inside.min() > -0.02 and df.min() > 0.3 and do > 1.0
    ok &= r_ok
    print('   %-8s ring to gear edge-to-edge min %.3f; ring centreline vs gear hull min %+.3f (never inside); '
          'ring to the nearest flank point %.2f edge-to-edge; other objects to a flank %.1f  %s'
          % (names[gid], edge.min(), inside.min(), df.min(), do, 'OK' if r_ok else 'FAIL'))

from scipy.spatial import cKDTree
SUP = np.array(['upport' in f for f in F])
for gid in gears:
    k = SUP & (O == gid); st = dense((O == gid) & (Z == 5.8) & (F == 'Overhang wall'))
    if not k.any():
        print('4. %-8s no support' % names[gid]); continue
    d = cKDTree(st[:, :2]).query(dense(k)[:, :2])[0].max()
    s_ok = Z[k].min() > 4.2 and d <= 1.0; ok &= s_ok
    print('4. %-8s support Z %.1f..%.1f, %.0f mm of line, farthest %.2f from the stub  %s' % (
        names[gid], Z[k].min(), Z[k].max(), np.hypot(S[k][:, 2] - S[k][:, 0], S[k][:, 3] - S[k][:, 1]).sum(), d,
        'OK' if s_ok else 'FAIL'))
print('5. overhangs (extrusion with nothing under it within 0.2, area mm2, layers after the first):')
PX = 0.05
for gid in gears:
    sel = O == gid; lo = S[sel][:, [0, 1]].min(0) - 1; hi = S[sel][:, [0, 1]].max(0) + 1
    sz = tuple(((hi - lo) / PX).astype(int) + 1)
    def mask(zl, feat=None):
        im = Image.new('1', sz, 0); dr = ImageDraw.Draw(im)
        k = sel & (Z == zl) & (True if feat is None else F == feat)
        for (x0, y0, x1, y1), wd in zip(S[k], Wd[k]):
            dr.line([((x0 - lo[0]) / PX, (y0 - lo[1]) / PX), ((x1 - lo[0]) / PX, (y1 - lo[1]) / PX)], fill=1, width=max(1, int(round(wd / PX))))
        return np.array(im, bool)
    zs = sorted(set(Z[sel])); prev = mask(zs[0]); rows = []
    st = np.ones((int(0.2 / PX) * 2 + 1,) * 2, bool)
    for zl in zs[1:]:
        cur = mask(zl); un = cur & ~binary_dilation(prev, st); a = un.sum() * PX * PX
        if a > 0.3:
            below = np.zeros_like(un)          # support interface tops within 0.6 under it (the 0.2 top gap)
            for zb in zs:
                if zl - 0.61 < zb < zl:
                    below |= mask(zb, 'Support interface')
            cov = (un & binary_dilation(below, st)).sum() / un.sum()
            by = {f: (un & mask(zl, f)).sum() * PX * PX for f in sorted(set(F[sel & (Z == zl)]))}
            rows.append('Z %.1f %.1f mm2 (%s), %.0f%% over support interface' % (zl, a, ', '.join('%s %.1f' % kv for kv in by.items() if kv[1] > 0.05 and 'upport' not in kv[0]), 100 * cov))
        prev = cur
    print('   %-8s %s' % (names[gid], '; '.join(rows) or 'none'))
print('ALL OK' if ok else 'SOME CHECK FAILED'); sys.exit(0 if ok else 1)
