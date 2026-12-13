"""Draw a sliced plate's FIRST LAYER by feature, following G2/G3 arcs, with each object's own layer-1 area.
The eye plates' *_layer1.png pictures were made this way; their script was not kept, so this is render_plate.py's
parser (../../../Downloads/ThirdEye_v6_STL/claude_code/tools/render_plate.py) cut down to layer 1.

    ~/.local/share/crown-gaze-venv/bin/python -I layer1_png.py <plate.gcode.3mf> <out.png> <plate_boxes.json>
"""
import zipfile, re, json, math, sys, collections
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

src, out, boxes = sys.argv[1], sys.argv[2], json.load(open(sys.argv[3]))
g = zipfile.ZipFile(src).read('Metadata/plate_1.gcode').decode()
num = re.compile(r'\b([XYZEIJ])(-?\d*\.?\d+)')
COL = {'Brim': '#2c7be5', 'Outer wall': '#1d1d1d', 'Inner wall': '#777777', 'Bottom surface': '#e0a030',
       'Support': '#d9701c', 'Support interface': '#d9701c'}
segs = collections.defaultdict(list); area = collections.defaultdict(float)
feat = obj = pend = None; lay = 0; x0 = y0 = None; lw1 = 0.5
for ln in g.splitlines():
    if ln.startswith('; initial_layer_line_width'):
        lw1 = float(ln.split('=')[1].split(',')[0])
    if ln.startswith('; layer num/total_layer_count: '):
        lay = int(ln.split(': ')[1].split('/')[0])
        if lay > 1:
            break
    elif ln.startswith('; printing object '):
        pend = ln.split('; printing object ')[1].rsplit(' id:', 1)[0].strip()
    elif ln.startswith('; start printing object'):
        obj = pend
    elif ln.startswith('; stop printing object, unique label'):
        obj = None
    elif ln.startswith('; FEATURE: '):
        feat = ln[11:].strip()
    elif ln[:3] in ('G0 ', 'G1 ', 'G2 ', 'G3 '):
        v = {k: float(q) for k, q in num.findall(ln)}
        x, y = v.get('X', x0), v.get('Y', y0)
        if lay == 1 and v.get('E', 0) > 0 and x0 is not None and x is not None:
            if ln[:3] in ('G2 ', 'G3 ') and ('I' in v or 'J' in v):
                i, j = v.get('I', 0.0), v.get('J', 0.0); cx, cy = x0 + i, y0 + j; r = math.hypot(i, j)
                a0, a1 = math.atan2(y0 - cy, x0 - cx), math.atan2(y - cy, x - cx)
                if ln[:2] == 'G2' and a1 >= a0: a1 -= 2 * math.pi
                if ln[:2] == 'G3' and a1 <= a0: a1 += 2 * math.pi
                n = max(2, int(abs(a1 - a0) * r / 0.3))
                pts = [(cx + r * math.cos(a0 + (a1 - a0) * t / n), cy + r * math.sin(a0 + (a1 - a0) * t / n)) for t in range(n + 1)]
                new = list(zip(pts[:-1], pts[1:]))
            else:
                new = [((x0, y0), (x, y))]
            segs[feat if feat in COL else 'Bottom surface'] += new
            if obj and feat not in ('Support', 'Support interface', 'Brim'):
                area[obj] += sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in new) * lw1
        x0, y0 = x, y
fig, ax = plt.subplots(figsize=(8.4, 8), dpi=130)
ax.add_patch(plt.Rectangle((0, 0), 256, 256, fill=False, lw=1.2, ec='#666'))
for f in ('Bottom surface', 'Inner wall', 'Support', 'Brim', 'Outer wall'):
    ax.add_collection(LineCollection(segs[f], colors=COL[f], linewidths=0.35, alpha=0.9))
for k, (b0, b1) in boxes.items():
    ax.text((b0[0] + b1[0]) / 2, b0[1] - 2, '%s  %.0f mm2' % (k.replace('_', ' '), area.get(k, 0)), ha='center', va='top',
            fontsize=6, color='#333')
for lab, f in (('outer wall', 'Outer wall'), ('inner wall', 'Inner wall'), ('bottom surface', 'Bottom surface'),
               ('support base', 'Support'), ('Orca brim', 'Brim')):
    ax.plot([], [], color=COL[f], lw=2, label=lab)
ax.legend(loc='lower right', fontsize=7, frameon=False)
xs = [p for s in sum(segs.values(), []) for p in (s[0][0], s[1][0])]; ys = [p for s in sum(segs.values(), []) for p in (s[0][1], s[1][1])]
ax.set_xlim(min(xs) - 8, max(xs) + 8); ax.set_ylim(min(ys) - 12, max(ys) + 8); ax.set_aspect('equal')
ax.set_title('%s: first layer by feature (G2/G3 followed); label = object\'s own layer-1 area' % src.split('/')[-1], fontsize=8)
ax.set_xlabel('X (mm)'); ax.set_ylabel('Y (mm)')
plt.tight_layout(); plt.savefig(out)
for k in boxes:
    print('%-16s layer-1 own extrusion %7.1f mm2' % (k, area.get(k, 0)))
