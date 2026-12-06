"""Brim rings for the support cradles on the eye's mech plate. Why: README.md, "Brim on the cradles".

    support_brim.py <sliced.3mf or plate_1.gcode> <layout.json> <plate_boxes.json> <out_dir>

Reads layer 1 of a slice that already has the per-part brims, and for every part whose layer 1 is
mostly support, writes <out_dir>/brim_<part>.stl: a one-layer (0.2 mm) ring, up to WIDTH wide, whose
inner edge is the cradle's own outline, so its first wall fuses to the cradle like a brim. Prints a
layout.json fragment (POS/OVR entries) to merge in, in build_plate.py's pre-recentre coordinates.
"""
import sys, re, json, zipfile, os
import numpy as np
from scipy import ndimage as nd

RES = 0.2          # mm per pixel
WIDTH = 8.0        # ring width, mm
CLEAR = 2.0        # min gap to anything belonging to another part, mm
EDGE = 3.0         # min distance to the bed edge, mm
LINE = 0.4         # drawn width of existing layer-1 lines (slightly under 0.5 so the ring's wall overlaps them a hair)
CLOSE = 1.6        # closing radius: bridges the 2.5 mm support grid
H = 0.2            # = initial_layer_print_height, so the ring is exactly one layer
GAP = {}           # per-part gap between cradle and ring, mm (0 = fused); set from the command line as part=mm,...
ONLY = None        # restrict to these parts
SPLIT = set()      # parts whose ring is cut into four open pieces (split=part,...)
N = int(256 / RES)

src, layout_p, boxes_p, out = sys.argv[1:5]
for a in sys.argv[5:]:
    if a.startswith('gap='):
        GAP = {k: float(v) for k, v in (kv.split(':') for kv in a[4:].split(','))}
    if a.startswith('split='):
        SPLIT = set(a[6:].split(','))
    if a.startswith('only='):
        ONLY = a[5:].split(',')
if src.endswith('.3mf'):
    text = zipfile.ZipFile(src).read('Metadata/plate_1.gcode').decode()
else:
    text = open(src).read()

# --- layer-1 extrusions per object and feature
segs = {}          # (object, feature) -> list of (x0, y0, x1, y1)
obj = feat = None; x = y = None; layer = 0
for line in text.splitlines():
    if line.startswith('; CHANGE_LAYER'):
        layer += 1
        if layer > 1:
            break
    elif line.startswith('; printing object '):
        obj = line.split()[3]
    elif line.startswith('; stop printing object ') and not line.startswith('; stop printing object,'):
        obj = None
    elif line.startswith('; FEATURE:'):
        feat = line.split(':', 1)[1].strip()
    elif line[:3] in ('G0 ', 'G1 ', 'G2 ', 'G3 '):
        X = re.search(r'X([-\d.]+)', line); Y = re.search(r'Y([-\d.]+)', line); E = re.search(r'E([-\d.]+)', line)
        nx = float(X.group(1)) if X else x; ny = float(Y.group(1)) if Y else y
        if layer == 1 and E and float(E.group(1)) > 0 and x is not None and obj:
            segs.setdefault((obj, feat), []).append((x, y, nx, ny))
        x, y = nx, ny

def raster(lines, width):
    m = np.zeros((N, N), bool)
    for x0, y0, x1, y1 in lines:
        n = max(2, int(np.hypot(x1 - x0, y1 - y0) / (RES / 2)) + 1)
        xs = np.linspace(x0, x1, n) / RES; ys = np.linspace(y0, y1, n) / RES
        ok = (xs >= 0) & (xs < N) & (ys >= 0) & (ys < N)
        m[ys[ok].astype(int), xs[ok].astype(int)] = True
    r = width / 2 / RES
    return nd.binary_dilation(m, disk(r)) if r >= 0.5 else m

def disk(r):
    k = int(np.ceil(r)); yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
    return xx * xx + yy * yy <= r * r + 1e-9

def grow(m, mm):
    """dilate by mm, via a distance transform (exact, any radius)"""
    return nd.distance_transform_edt(~m) * RES <= mm

objs = sorted({o for o, _ in segs})
area = lambda m: m.sum() * RES * RES
own, sup, foot = {}, {}, {}
for o in objs:
    allo = [s for (oo, f), ss in segs.items() if oo == o for s in ss]
    supo = [s for (oo, f), ss in segs.items() if oo == o and f.startswith('Support') for s in ss]
    own[o] = raster(allo, LINE)
    sup[o] = raster(supo, LINE) if supo else np.zeros((N, N), bool)
    # footprint: everything this object lays on layer 1, gaps in the support grid closed, holes filled
    foot[o] = nd.binary_fill_holes(nd.binary_closing(own[o], disk(CLOSE / RES), border_value=0))

edge = np.zeros((N, N), bool); e = int(EDGE / RES); edge[e:-e, e:-e] = True
L = json.load(open(layout_p)); B = json.load(open(boxes_p))
k0 = next(iter(L['POS'])); sx = B[k0][0][0] - L['POS'][k0][0]; sy = B[k0][0][1] - L['POS'][k0][1]

rings = {}
pos, ovr = {}, {}
for o in objs:
    s_area, o_area = area(sup[o]), area(own[o])
    if s_area < 0.5 * o_area or (ONLY and o not in ONLY):
        continue                      # its own brim already wraps it
    others = np.zeros((N, N), bool)
    for p in objs:
        if p != o:
            others |= foot[p]
    for p, r in rings.items():
        others |= r
    g = GAP.get(o, 0.0)
    ring = grow(foot[o], WIDTH + g) & ~(grow(foot[o], g) if g else foot[o]) & ~grow(others, CLEAR) & edge
    if o in SPLIT:                    # four 3 mm slots through the cradle's centre, so no piece encloses it
        cy, cx = [int(c) for c in nd.center_of_mass(foot[o])]; h = int(1.5 / RES)
        ring[:, cx - h:cx + h] = False; ring[cy - h:cy + h, :] = False
    ring = nd.binary_opening(ring, disk(0.6 / RES))          # no slivers under ~1.2 mm
    lab, n = nd.label(ring)
    for i in range(1, n + 1):
        if area(lab == i) < 5.0:
            ring[lab == i] = False
    # how much of the cradle's outline the ring actually touches
    rim = foot[o] & ~nd.binary_erosion(foot[o], disk(1))
    touch = (rim & grow(ring, 2 * RES)).sum() / max(1, rim.sum())
    rings[o] = ring
    # mesh: one box per run of ring pixels in each row (boxes share faces; the slicer unions them)
    V, T = [], []
    for r_i in range(N):
        row = ring[r_i]
        if not row.any():
            continue
        d = np.diff(np.concatenate([[0], row.astype(np.int8), [0]]))
        for a, b in zip(np.where(d == 1)[0], np.where(d == -1)[0]):
            x0, x1, y0, y1 = a * RES, b * RES, r_i * RES, (r_i + 1) * RES
            base = len(V)
            V += [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), (x0, y0, H), (x1, y0, H), (x1, y1, H), (x0, y1, H)]
            T += [(base + a_, base + b_, base + c_) for a_, b_, c_ in
                  [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]]
    V = np.array(V, np.float32); T = np.array(T)
    tri = V[T]
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    rec = np.zeros(len(T), np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))
    rec['n'] = nrm; rec['v'] = tri
    name = 'brim_' + o
    with open(os.path.join(out, name + '.stl'), 'wb') as f:
        f.write(b'support brim ring'.ljust(80, b' ')); f.write(np.uint32(len(T)).tobytes()); f.write(rec.tobytes())
    pos[name] = [round(float(V[:, 0].min()) - sx, 4), round(float(V[:, 1].min()) - sy, 4)]
    ovr[name] = {'enable_support': '0', 'brim_type': 'no_brim'}
    print(f'{name:18s} cradle {s_area:7.1f} mm2 of {o_area:7.1f} on layer 1 | ring {area(ring):7.1f} mm2 | touches {100 * touch:5.1f}% of its outline')

json.dump({'POS': pos, 'OVR': ovr}, open(os.path.join(out, 'support_brim_layout.json'), 'w'), indent=1)
