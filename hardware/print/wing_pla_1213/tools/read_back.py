"""Read the sliced plate back from its G-code (arcs followed): which layers each object prints on, where the support
and the Orca brim went, and layer 1's edge-to-edge gap between each pinion's teeth and its modelled ring.
    ~/.local/share/crown-cad/bin/python -I tools/read_back.py Wing_pla_1213_A1_PLA_bbs.gcode.3mf
Object names come from Metadata/slice_info.config; the servo pockets from ../wing_block_print_1213/tools/prep_report.json
placed with plate_boxes_wing_pla.json. Pure reading; writes nothing.
"""
import json, math, os, re, sys, zipfile
import numpy as np
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
z = zipfile.ZipFile(sys.argv[1])
g = z.read('Metadata/plate_1.gcode').decode()
names = dict(re.findall(r'identify_id="(\d+)" name="([^"]+)"', z.read('Metadata/slice_info.config').decode()))
boxes = json.load(open(os.path.join(HERE, 'plate_boxes_wing_pla.json')))
rep = json.load(open(os.path.join(HERE, '..', 'wing_block_print_1213', 'tools', 'prep_report.json')))

obj, feat, Z, W = None, None, 0.0, 0.4
x = y = 0.0
layers, segs = {}, []          # segs: (obj, feat, z, width, x0, y0, x1, y1)
num = lambda s, k: float(re.search(k + r'(-?[\d.]+)', s).group(1)) if re.search(k + r'(-?[\d.]+)', s) else None
for line in g.splitlines():
    if line.startswith('; start printing object, unique label id:'):
        obj = names.get(line.split(':')[1].strip()); continue
    if line.startswith('; stop printing object'):
        obj = None; continue
    if line.startswith('; FEATURE:'):
        feat = line[10:].strip(); continue
    if line.startswith('; Z_HEIGHT:'):
        Z = float(line.split(':')[1]); continue
    if line.startswith(';WIDTH:') or line.startswith('; LINE_WIDTH:'):
        W = float(line.split(':')[1]); continue
    c = line.split(';')[0].strip()
    if not c or c[:2] not in ('G0', 'G1', 'G2', 'G3'):
        continue
    nx, ny, e = num(c, ' X'), num(c, ' Y'), num(c, ' E')
    nx = x if nx is None else nx; ny = y if ny is None else ny
    if e is not None and e > 0 and (nx, ny) != (x, y):
        pts = [(x, y), (nx, ny)]
        if c[:2] in ('G2', 'G3'):
            cx, cy = x + (num(c, ' I') or 0), y + (num(c, ' J') or 0)
            a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx); r = math.hypot(x - cx, y - cy)
            if c[:2] == 'G2' and a1 >= a0: a1 -= 2 * math.pi
            if c[:2] == 'G3' and a1 <= a0: a1 += 2 * math.pi
            n = max(2, int(abs(a1 - a0) * r / 0.2))
            pts = [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
        for p, q in zip(pts, pts[1:]):
            segs.append((obj, feat, Z, W, *p, *q))
        layers.setdefault((obj or 'brim/none') + (' (support)' if (feat or '').startswith('Support') else ''), set()).add(round(Z, 3))
    x, y = nx, ny

print('layers (z of first..last, count, steps):')
for o in sorted(layers, key=str):
    zs = sorted(layers[o]); st = sorted({round(b - a, 3) for a, b in zip(zs, zs[1:])})
    print('  %-20s %5.2f..%5.2f  %3d layers  steps %s' % (o, zs[0], zs[-1], len(zs), st))

def sample(rows):
    P, Wd = [], []
    for r in rows:
        n = max(1, int(math.hypot(r[6] - r[4], r[7] - r[5]) / 0.05))
        for k in range(n + 1):
            P.append((r[4] + (r[6] - r[4]) * k / n, r[5] + (r[7] - r[5]) * k / n)); Wd.append(r[3])
    return np.array(P), np.array(Wd)

print('support / brim extents (x0, y0, x1, y1, z range):')
for f in ('Support', 'Support interface', 'Support transition', 'Brim', 'Skirt'):
    rows = [r for r in segs if r[1] == f]
    if not rows:
        print('  %-18s none' % f); continue
    for o in sorted({r[0] for r in rows}, key=str):
        rr = [r for r in rows if r[0] == o]; P, _ = sample(rr); zz = [r[2] for r in rr]
        print('  %-18s %-10s x %.1f..%.1f  y %.1f..%.1f  z %.2f..%.2f' % (f, o, P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max(), min(zz), max(zz)))
        if f.startswith('Support') and o in rep:
            pk = rep[o]['bed_loops'][1]['bb']; (bx, by), _ = boxes[o]
            P0 = np.array([bx + pk[0], by + pk[1]]); P1 = np.array([bx + pk[2], by + pk[3]])
            inside = np.all((P >= P0 - 0.01) & (P <= P1 + 0.01), axis=1).mean()
            print('  %-18s %-10s pocket x %.1f..%.1f y %.1f..%.1f: %.1f%% of the support path inside' % ('', '', P0[0], P1[0], P0[1], P1[1], 100 * inside))

print('layer 1, ring to teeth (edge to edge, nearest paths):')
L1 = min(r[2] for r in segs if r[0])
for o in sorted({r[0] for r in segs if r[0] and r[0].endswith('_ring')}):
    part = o[:-5]
    A, wa = sample([r for r in segs if r[0] == o and abs(r[2] - L1) < 1e-6])
    B, wb = sample([r for r in segs if r[0] == part and abs(r[2] - L1) < 1e-6])
    d, i = cKDTree(B).query(A)
    k = int(np.argmin(d - (wa + wb[i]) / 2))
    print('  %-18s %.3f  (centre lines %.3f, widths %.2f/%.2f)' % (part, d[k] - (wa[k] + wb[i[k]]) / 2, d[k], wa[k], wb[i[k]]))
