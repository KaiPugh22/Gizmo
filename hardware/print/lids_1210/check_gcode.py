"""Check the sliced plate: where support touches each lid, and whether any of it reaches a visible face.

    ~/.local/share/crown-cad/bin/python -I check_gcode.py lids_sliced.3mf [lids.3mf]   -> build/contacts.npz + a report
(meshes come from the unsliced project, where the builder put each placement on the component)

Reads the G-code (G1 and G2/G3 arcs, relative E), and the plate's meshes from the same 3MF. The lid triangles keep
the eye's world-mesh order, so each one is classed in the eye's own frame (pivot axis = x, centre at the origin):
  outer  - the convex outer shell (VISIBLE through the frame opening)
  lead   - the leading edge, the face that meets the other lid (VISIBLE)
  trail  - the trailing edge, which runs back into the frame (kept clean anyway)
  inner  - the concave inner shell (hidden; the upper lid's slides 0.30 mm over the lower lid's outer shell)
  ear    - pivot ears, clips, sleeve and crank tab (hidden inside the frame)
  foot   - the print-only pad (cut off)"""
import sys, os, re, zipfile, json, numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import stl_io
W = os.path.expanduser('~/Downloads/ThirdEye_v6_STL/c2/v2/world/')
SHELL = {'upper_lid': (24.4, 25.9, 43.0, 111.0), 'lower_lid': (22.6, 24.1, -43.0, -95.0)}   # r_in, r_out, lead, trail deg
CLASSES = ['outer', 'lead', 'trail', 'inner', 'ear', 'foot']
VISIBLE = ('outer', 'lead')

def classify(n):
    V = stl_io.read(W + n + '.stl'); ri, ro, lead, trail = SHELL[n]
    P = V.mean(1); N = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-30
    r = np.linalg.norm(P, axis=1); rad = (N * P).sum(1) / r
    th = np.degrees(np.arctan2(P[:, 1], P[:, 2])); shell = (r > ri - 0.15) & (r < ro + 0.15) & (np.abs(P[:, 0]) < 23.5)
    c = np.full(len(V), 'ear', dtype=object)
    c[shell & (rad > 0.8)] = 'outer'; c[shell & (rad < -0.8)] = 'inner'
    edge = shell & (np.abs(rad) < 0.35)
    c[edge & (np.abs(th - lead) < 4)] = 'lead'; c[edge & (np.abs(th - trail) < 4)] = 'trail'
    return c

def gcode_points(g, step=0.25):
    X = Y = Z = 0.0; feat = ''; out = []
    for line in g.splitlines():
        if line.startswith('; FEATURE:'): feat = line[10:].strip(); continue
        if not line or line[0] != 'G': continue
        w = line.split(';')[0].split(); cmd = w[0]
        if cmd not in ('G0', 'G1', 'G2', 'G3'): continue
        a = {t[0]: float(t[1:]) for t in w[1:] if t[0] in 'XYZEIJ' and len(t) > 1}
        nx, ny, nz = a.get('X', X), a.get('Y', Y), a.get('Z', Z); e = a.get('E', 0.0)
        if e > 0 and cmd != 'G0' and (nx, ny) != (X, Y):
            if cmd == 'G1':
                L = np.hypot(nx - X, ny - Y); k = max(2, int(L / step) + 1); s = np.linspace(0, 1, k)
                pts = np.c_[X + (nx - X) * s, Y + (ny - Y) * s]
            else:
                cx, cy = X + a.get('I', 0), Y + a.get('J', 0); r = np.hypot(X - cx, Y - cy)
                a0 = np.arctan2(Y - cy, X - cx); a1 = np.arctan2(ny - cy, nx - cx)
                if cmd == 'G2':
                    if a1 >= a0: a1 -= 2 * np.pi
                else:
                    if a1 <= a0: a1 += 2 * np.pi
                k = max(2, int(abs(a1 - a0) * r / step) + 1); s = np.linspace(a0, a1, k)
                pts = np.c_[cx + r * np.cos(s), cy + r * np.sin(s)]
            for p in pts: out.append((p[0], p[1], nz, feat))
        X, Y, Z = nx, ny, nz
    return out

def plate_meshes(z):
    top = z.read('3D/3dmodel.model').decode()
    ms = z.read('Metadata/model_settings.config').decode()
    names = dict(re.findall(r'<object id="(\d+)">\s*<metadata key="name" value="([^"]+)"', ms))
    res = {}
    for oid, path, tr in re.findall(r'<object id="(\d+)"[^>]*>\s*<components>\s*<component p:path="([^"]+)"[^>]*transform="([^"]+)"', top):
        t = np.array([float(v) for v in tr.split()])
        m = z.read(path[1:]).decode()
        v = np.array(re.findall(r'<vertex x="([^"]+)" y="([^"]+)" z="([^"]+)"', m), float)
        f = np.array(re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', m), int)
        res[names[oid]] = v[f] @ t[:9].reshape(3, 3) + t[9:]
    return res

def sample(T, d=0.15):
    out = []
    for t in T:
        a, b, c = t; A = np.linalg.norm(np.cross(b - a, c - a)) / 2; k = max(3, int(A / d ** 2))
        u, v = np.random.rand(2, k); m = u + v > 1; u[m], v[m] = 1 - u[m], 1 - v[m]
        out.append(a + np.outer(u, b - a) + np.outer(v, c - a)); out.append(t)
    return np.concatenate(out)

if __name__ == '__main__':
    np.random.seed(0)
    z = zipfile.ZipFile(sys.argv[1]); g = z.read('Metadata/plate_1.gcode').decode()
    pts = gcode_points(g)
    xyz = np.array([p[:3] for p in pts]); feat = np.array([p[3] for p in pts])
    sup = np.isin(feat, ['Support', 'Support interface', 'Support transition'])
    meshes = plate_meshes(zipfile.ZipFile(sys.argv[2] if len(sys.argv) > 2 else sys.argv[1].replace('_sliced', ''))); report = {}; save = {}
    for n, T in meshes.items():
        cls = list(classify(n)); cls += ['foot'] * (len(T) - len(cls)); cls = np.array(cls)
        samp, lab = [], []
        for c in CLASSES:
            if (cls == c).any(): s = sample(T[cls == c]); samp.append(s); lab += [c] * len(s)
        samp = np.concatenate(samp); lab = np.array(lab); tree = cKDTree(samp)
        lo, hi = T.reshape(-1, 3).min(0) - 3, T.reshape(-1, 3).max(0) + 3
        inbox = sup & np.all((xyz >= lo) & (xyz <= hi), axis=1)
        d, i = tree.query(xyz[inbox]); near = lab[i]
        r = {'support points': int(inbox.sum())}
        for c in CLASSES:
            m = near == c
            r[c] = dict(n_within_0p6=int((m & (d < 0.6)).sum()), min_mm=round(float(d[m].min()), 3) if m.any() else None)
        # visible faces vs ALL support: nearest distance from any support point to visible-face samples
        vis = cKDTree(samp[np.isin(lab, VISIBLE)]); dv, _ = vis.query(xyz[inbox])
        r['nearest support to a visible face, mm'] = round(float(dv.min()), 3)
        r['support points within 0.6 mm of a visible face'] = int((dv < 0.6).sum())
        # object first layer area estimate: count of first-layer object extrusion points
        report[n] = r
        save[n + '_contact'] = xyz[inbox][d < 0.6]; save[n + '_contact_class'] = near[d < 0.6].astype(str)
        save[n + '_tris'] = T; save[n + '_cls'] = cls.astype(str); save[n + '_dvis'] = dv
    np.savez(os.path.join(HERE, 'build', 'contacts.npz'), **save)
    head = re.findall(r'; (model printing time|total estimated time|total layer number|max_z_height): ([^;\n]+)', g)
    grams = re.findall(r'; filament used \[g\] = ([\d.]+)', g)
    print(json.dumps(report, indent=1)); print(head, 'grams', grams)
    zs = sorted(set(np.round(xyz[:, 2], 3))); print('layers', len(zs), 'first z', zs[:4])
    ft = {f: int((feat == f).sum()) for f in set(feat)}; print('features', ft)
    print('ironing lines:', g.count('; FEATURE: Ironing'))

def ray_up(points, T, cls, reach=0.6):
    """For each point, the class of the first face straight above it within `reach` mm ('' if none) and the gap."""
    hit = np.full(len(points), '', dtype=object); gap = np.full(len(points), np.inf)
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    lo = T[:, :, :2].min(1); hi = T[:, :, :2].max(1)
    for k in range(len(T)):
        m = np.where((points[:, 0] >= lo[k, 0]) & (points[:, 0] <= hi[k, 0]) & (points[:, 1] >= lo[k, 1]) & (points[:, 1] <= hi[k, 1]))[0]
        if not len(m): continue
        p = points[m, :2]; A, B, C = a[k], b[k], c[k]
        d = (B[1] - C[1]) * (A[0] - C[0]) + (C[0] - B[0]) * (A[1] - C[1])
        if abs(d) < 1e-12: continue
        l1 = ((B[1] - C[1]) * (p[:, 0] - C[0]) + (C[0] - B[0]) * (p[:, 1] - C[1])) / d
        l2 = ((C[1] - A[1]) * (p[:, 0] - C[0]) + (A[0] - C[0]) * (p[:, 1] - C[1])) / d
        l3 = 1 - l1 - l2; ins = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        zf = l1 * A[2] + l2 * B[2] + l3 * C[2]; g = zf - points[m, 2]
        ok = ins & (g > -0.02) & (g < reach) & (g < gap[m])
        gap[m[ok]] = g[ok]; hit[m[ok]] = cls[k]
    return hit, gap

if __name__ == '__main__':
    print('\nsupport straight under a face (first face above the support line within 0.6 mm):')
    for n, T in meshes.items():
        cls = save[n + '_cls']; lo, hi = T.reshape(-1, 3).min(0) - 1, T.reshape(-1, 3).max(0) + 1
        m = sup & np.all((xyz >= lo) & (xyz <= hi), axis=1)
        h, gp = ray_up(xyz[m], T, cls)
        # touching = within the top Z gap (0.16) plus one 0.08 layer and a little: the support's contact layer
        TOUCH = 0.27
        res = {c: dict(under_0p6=int((h == c).sum()), touching=int(((h == c) & (gp < TOUCH)).sum()),
                       min_gap=round(float(gp[h == c].min()), 2) if (h == c).any() else None) for c in CLASSES}
        print(' ', n, json.dumps(res))
        t = (h != '') & (gp < TOUCH)
        save[n + '_under'] = xyz[m][t]; save[n + '_under_class'] = h[t].astype(str)
        report[n]['support straight under'] = res
    np.savez(os.path.join(HERE, 'build', 'contacts.npz'), **save)
