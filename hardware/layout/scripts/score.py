"""Score a placed BC-EYE board on what the owner asked for. KiCad's Python, read-only.
usage: score.py board.kicad_pcb [--json out.json]"""
import sys, json, math, re, subprocess, collections, itertools, pcbnew
path = sys.argv[1]
b = pcbnew.LoadBoard(path)
mm = pcbnew.ToMM
X0, Y0, W = 170.0, 20.0, 45.0
fps = {f.GetReference(): f for f in b.GetFootprints()}
pads = {}
for r, f in fps.items():
    for p in f.Pads():
        q = p.GetPosition(); s = p.GetBoundingBox()
        pads.setdefault(r, []).append(dict(n=p.GetNumber(), net=p.GetNetname(), x=mm(q.x) - X0, y=mm(q.y) - Y0,
             w=mm(s.GetWidth()), h=mm(s.GetHeight()), tht=p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH))
def box(f):
    pts = []
    for g in f.GraphicalItems():
        if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            c = g.GetBoundingBox(); pts += [(mm(c.GetLeft()) - X0, mm(c.GetTop()) - Y0), (mm(c.GetRight()) - X0, mm(c.GetBottom()) - Y0)]
    if not pts: return None
    return min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)
out = collections.OrderedDict()
out['footprints'] = len(fps)
out['on_back'] = sorted(r for r, f in fps.items() if f.IsFlipped())
boxes = {r: box(f) for r, f in fps.items()}
vals = [v for r, v in boxes.items() if v and r not in ('H1', 'H2')]
out['block'] = [round(min(v[0] for v in vals), 2), round(max(v[1] for v in vals), 2), round(min(v[2] for v in vals), 2), round(max(v[3] for v in vals), 2)]
out['outside_board'] = [r for r, v in boxes.items() if v and r != 'J1' and r != 'SW1' and (v[0] < 0 or v[1] > W or v[2] < 0 or v[3] > W)]
area = sum((v[1] - v[0]) * (v[3] - v[2]) for r, v in boxes.items() if v)
out['courtyard_fill_pct'] = round(100 * area / (W * W), 1)

# decouplers: each cap across a rail and a ground, nearest same-net IC pin, both legs
GND = ('GND_EEG', 'GND_MAIN', 'AVSS_N2V5')
ICS = ('U4', 'U5', 'U6', 'U10', 'U11', 'U12', 'U13', 'U16', 'U21', 'U22', 'U23')
rows = []
for r, ps in pads.items():
    if not re.fullmatch(r'C\d+', r) or len(ps) != 2: continue
    a, c = ps
    if not a['net'] or not c['net']: continue
    best = None
    for ic in ICS:
        for p in pads.get(ic, []):
            for leg, other in ((a, c), (c, a)):
                if leg['net'] == p['net'] and leg['net'] not in ('GND_EEG', 'GND_MAIN'):
                    d = math.dist((leg['x'], leg['y']), (p['x'], p['y']))
                    if best is None or d < best[0]: best = (d, ic, p['n'], leg['net'], other)
    if best is None: continue
    d, ic, pin, net, other = best
    g = min((math.dist((other['x'], other['y']), (p['x'], p['y'])) for p in pads[ic] if p['net'] == other['net']), default=None)
    rows.append(dict(cap=r, ic=ic, pin=pin, net=net, rail_mm=round(d, 2), return_mm=None if g is None else round(g, 2)))
rows.sort(key=lambda x: -x['rail_mm'])
out['decouplers'] = dict(count=len(rows), mean_rail_mm=round(sum(x['rail_mm'] for x in rows) / max(1, len(rows)), 2),
                         over_2mm=sum(x['rail_mm'] > 2 for x in rows), over_3mm=sum(x['rail_mm'] > 3 for x in rows), worst=rows[:12])

# nets
nets = collections.defaultdict(list)
for r, ps in pads.items():
    for p in ps:
        if p['net']: nets[p['net']].append((p['x'], p['y'], r))
def mst(pts):
    if len(pts) < 2: return []
    used = [pts[0]]; left = list(pts[1:]); seg = []
    while left:
        d, u, v = min(((math.dist(a[:2], c[:2]), a, c) for a in used for c in left), key=lambda t: t[0])
        seg.append((u[:2], v[:2])); used.append(v); left.remove(v)
    return seg
segs = {}
for n, pts in nets.items():
    if n in ('GND_EEG', 'GND_MAIN'): continue      # planes
    segs[n] = mst(pts)
total = sum(math.dist(*s) for v in segs.values() for s in v)
allseg = [(n, s) for n, v in segs.items() for s in v]
def cross(p, q):
    (a, c), (e, g) = p, q
    o = lambda u, v, w: (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0])
    return o(a, c, e) * o(a, c, g) < 0 and o(e, g, a) * o(e, g, c) < 0
xs = sum(1 for (n, p), (m, q) in itertools.combinations(allseg, 2) if n != m and cross(p, q))
out['ratsnest_mm'] = round(total, 1); out['crossings'] = xs
out['longest_nets'] = sorted(((n, round(sum(math.dist(*s) for s in v), 1)) for n, v in segs.items()), key=lambda t: -t[1])[:10]

# electrode area: nearest foreign copper to the input network
INPUT = set(['J6'] + [f'R{i}' for i in list(range(16, 24)) + list(range(41, 47))] + [f'C{i}' for i in range(89, 96)])
def is_input_net(n):
    return bool(re.match(r'(E_|IN\dP|IN\dN|REF_BUS|BIAS_ELECTRODE)', n))
input_pads = [p for r in INPUT if r in pads for p in pads[r] if is_input_net(p['net'])]
near = []
for r, ps in pads.items():
    if r in INPUT or r == 'U10': continue
    for p in ps:
        if not p['net'] or p['net'] == 'GND_EEG': continue
        d = min(math.dist((p['x'], p['y']), (q['x'], q['y'])) for q in input_pads)
        near.append((round(d, 2), r, p['n'], p['net']))
near.sort()
out['electrodes'] = dict(nearest_foreign=near[:6], parts_within_5mm=sorted({n[1] for n in near if n[0] < 5}))
sw = [n for n in near if re.match(r'(CP_|VACT|V5|VBUS|SERVO|LED_|EPD|CPOUT)', n[3])]
out['electrodes']['nearest_noisy'] = sw[:4]

# owner's specifics
u = fps['U11'].GetPosition(); out['isp'] = dict(origin=[round(mm(u.x) - X0, 2), round(mm(u.y) - Y0, 2)], rot=fps['U11'].GetOrientationDegrees())
if 'SW1' in boxes and boxes['SW1']:
    v = boxes['SW1']; out['sw1_box'] = [round(x, 2) for x in v]; out['sw1_edge_gap'] = round(min(v[0], W - v[1], v[2], W - v[3]), 2)
if 'D1' in boxes: v = boxes['D1']; out['d1_edge_gap'] = round(min(v[0], W - v[1], v[2], W - v[3]), 2)
for r in ('J6', 'J22', 'J18', 'J5', 'J24', 'J1', 'SW2', 'H1', 'H2', 'U22', 'U10'):
    if boxes.get(r): out.setdefault('boxes', {})[r] = [round(x, 2) for x in boxes[r]]
if 'J6' in pads:
    p = {q['n']: q for q in pads['J6']}
    out['j6_gnd_outward'] = abs(p['2']['x'] - 22.5) > abs(p['1']['x'] - 22.5) if abs(p['1']['x'] - p['2']['x']) > 1 else abs(p['2']['y'] - 22.5) > abs(p['1']['y'] - 22.5)
print(json.dumps(out, indent=1))
