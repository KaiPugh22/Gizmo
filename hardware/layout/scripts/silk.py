"""Silkscreen pass for BC-EYE. KiCad's Python. usage: silk.py board.kicad_pcb

Front: readable references on ICs, connectors and switches only (a 0201 cannot carry a
legible one), a function label by every connector, BC-EYE. Back: every through-hole pin
named beside its pad, since a plugged housing hides the front, and the test pads named by
function (their designators would clash with electrode site TP10)."""
import sys, re, pcbnew
X0, Y0, W = 170.0, 20.0, 45.0
EDGE = 0.45
REF_H, LABEL_H, PIN_H = 0.8, 0.8, 0.8
THICK = 0.12
path = sys.argv[1]
b = pcbnew.LoadBoard(path)
mm = pcbnew.ToMM
F = {f.GetReference(): f for f in b.GetFootprints()}
V = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(X0 + x), pcbnew.FromMM(Y0 + y))

def pad_box(p):
    c = p.GetBoundingBox()
    return mm(c.GetLeft()) - X0, mm(c.GetRight()) - X0, mm(c.GetTop()) - Y0, mm(c.GetBottom()) - Y0

front_cu, back_cu, bodies = [], [], {}
for r, f in F.items():
    for p in f.Pads():
        q = pad_box(p); tht = p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
        if tht or not f.IsFlipped(): front_cu.append(q)
        if tht or f.IsFlipped(): back_cu.append(q)
    xs, ys = [], []
    for g in f.GraphicalItems():
        if g.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            c = g.GetBoundingBox(); xs += [mm(c.GetLeft()) - X0, mm(c.GetRight()) - X0]; ys += [mm(c.GetTop()) - Y0, mm(c.GetBottom()) - Y0]
    if xs and not f.IsFlipped():
        bodies[r] = (min(xs), max(xs), min(ys), max(ys))
for d in b.GetDrawings():      # the owner's F.Fab rectangle stays; nothing else is on silk yet
    pass

used = {'F': [], 'B': []}
for r, f in F.items():
    for g in f.GraphicalItems():
        if g.GetLayer() == pcbnew.F_SilkS:
            c = g.GetBoundingBox()
            used['F'].append((mm(c.GetLeft()) - X0, mm(c.GetRight()) - X0, mm(c.GetTop()) - Y0, mm(c.GetBottom()) - Y0))
def size(text, h, ang):
    w = 0.92 * h * len(text) + THICK
    return (w, h + THICK) if ang == 0 else (h + THICK, w)
def hit(a, c, e, g, side, skip=()):
    if a < EDGE or c > W - EDGE or e < EDGE or g > W - EDGE: return True
    for q in (front_cu if side == 'F' else back_cu):
        if a < q[1] + .12 and q[0] - .12 < c and e < q[3] + .12 and q[2] - .12 < g: return True
    for q in used[side]:
        if a < q[1] + .1 and q[0] - .1 < c and e < q[3] + .1 and q[2] - .1 < g: return True
    if side == 'F':
        for r, q in bodies.items():
            if r not in skip and a < q[1] and q[0] < c and e < q[3] and q[2] < g: return True
    return False

def fit(text, h, x, y, side, angs=(0, 90), reach=5.0, skip=()):
    """Nearest free spot to (x, y). Returns (x, y, angle) or None."""
    best = None
    n = int(reach / 0.1)
    for ang in angs:
        w, t = size(text, h, ang)
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                d = (i * i + j * j) * 0.01 + (0.3 if ang else 0)
                if best is not None and d >= best[0]: continue
                cx, cy = x + i * .1, y + j * .1
                if not hit(cx - w / 2, cx + w / 2, cy - t / 2, cy + t / 2, side, skip): best = (d, cx, cy, ang)
    if best is None: return None
    _, cx, cy, ang = best
    w, t = size(text, h, ang)
    used[side].append((cx - w / 2, cx + w / 2, cy - t / 2, cy + t / 2))
    return cx, cy, ang

def text(s, x, y, side='F', h=LABEL_H, ang=0, thick=THICK):
    t = pcbnew.PCB_TEXT(b)
    t.SetText(s); t.SetPosition(V(x, y)); t.SetLayer(pcbnew.F_SilkS if side == 'F' else pcbnew.B_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(h), pcbnew.FromMM(h))); t.SetTextThickness(pcbnew.FromMM(thick))
    t.SetTextAngleDegrees(ang)
    t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    if side == 'B': t.SetMirrored(True)
    b.Add(t)
    return t

def label(s, x, y, side='F', h=LABEL_H, reach=5.0, angs=(0, 90), skip=()):
    q = fit(s, h, x, y, side, angs, reach, skip)
    if q is None:
        print('  no room for label', repr(s), 'near', (round(x, 1), round(y, 1)), side); return False
    text(s, q[0], q[1], side, h, q[2]); return True

# ---- references: legible on what can carry one, hidden on the rest
kept, hid = [], []
for r, f in sorted(F.items()):
    ref = f.Reference()
    if re.fullmatch(r'(R|C|TP|H|NT)\d+', r) or r in ('D1', 'D18', 'D19', 'D20'):
        ref.SetVisible(False); hid.append(r); continue
    q = bodies.get(r)
    if q is None: ref.SetVisible(False); continue
    ref.SetLayer(pcbnew.F_SilkS); ref.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(REF_H), pcbnew.FromMM(REF_H)))
    ref.SetTextThickness(pcbnew.FromMM(THICK)); ref.SetKeepUpright(True)
    ref.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER); ref.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
    spot = None
    if r == 'U10':      # its perimeter is all pins and decouplers: print it on the body
        spot = fit(r, REF_H, (q[0] + q[1]) / 2, (q[2] + q[3]) / 2, 'F', reach=1.0, skip=(r,))
    for tx, ty in (() if spot else (((q[0] + q[1]) / 2, q[2] - .55), ((q[0] + q[1]) / 2, q[3] + .55), (q[0] - .9, (q[2] + q[3]) / 2), (q[1] + .9, (q[2] + q[3]) / 2))):
        s = fit(r, REF_H, tx, ty, 'F', reach=1.5)
        if s:
            spot = s; break
    if spot is None:
        spot = fit(r, REF_H, (q[0] + q[1]) / 2, (q[2] + q[3]) / 2, 'F', reach=5.0)
    if spot is None:
        spot = fit(r, REF_H, (q[0] + q[1]) / 2, (q[2] + q[3]) / 2, 'F', reach=2.0, skip=(r,))
    if spot is None:
        ref.SetVisible(False); hid.append(r + '(no room)'); continue
    ref.SetTextAngleDegrees(spot[2]); ref.SetPosition(V(spot[0], spot[1])); ref.SetVisible(True); kept.append(r)
print('references kept', len(kept), kept); print('hidden', len(hid), [h for h in hid if 'room' in h])

def pads(ref):
    return {p.GetNumber(): (mm(p.GetPosition().x) - X0, mm(p.GetPosition().y) - Y0) for p in F[ref].Pads()}

# ---- the name
label('BC-EYE', 5.0, 31.0, 'F', h=1.6, reach=7.0, angs=(0,))
label('BC-EYE', 36.0, 28.0, 'B', h=2.2, reach=10.0, angs=(0,))

# ---- back: every through-hole pin named
def col_names(ref, m):
    """One rotated label per column of a 2-row horizontal header: top pin / bottom pin."""
    P = pads(ref); cols = {}
    for n, (x, y) in P.items():
        cols.setdefault(round(x, 1), []).append((y, m[int(n)]))
    top = min(y for _, y in P.values())
    for x, pair in sorted(cols.items()):
        pair.sort()
        s_ = '/'.join(n for _, n in pair)
        w = .92 * PIN_H * len(s_) + THICK
        q = fit(s_, PIN_H, x, top - 1.1 - w / 2, 'B', angs=(90,), reach=1.5)
        if q: text(s_, q[0], q[1], 'B', PIN_H, q[2])
        else: print('  no room for', ref, s_)

def row_names(ref, m, dx):
    """One label per pad of a 1-row or single-column header, beside the pad."""
    P = pads(ref)
    for n, name in m.items():
        x, y = P[str(n)]
        w = .92 * PIN_H * len(name)
        q = fit(name, PIN_H, x + dx * (1.3 + w / 2), y, 'B', angs=(0,), reach=1.4)
        if q: text(name, q[0], q[1], 'B', PIN_H, q[2])
        else: print('  no room for pin name', ref, n, name)

row_names('J6', {1: 'BIAS', 3: 'REF', 5: 'LOR-L', 7: 'LOR-R', 9: 'TP10', 11: 'TP9', 13: 'AF8', 15: 'AF7'}, 1)
row_names('J5', {1: '3V3', 2: 'GND', 3: 'MOSI', 4: 'SCK', 5: 'CS', 6: 'DC', 7: 'RST', 8: 'BUSY'}, -1)
row_names('J24', {1: 'DATA', 2: '+5V', 3: 'GND'}, -1)
col_names('J18', {1: '3V3', 2: 'GND', 3: 'DIO', 4: 'CLK', 5: 'RST', 6: 'GND', 7: 'SDA', 8: 'SCL', 9: 'P02', 10: 'P03'})
# J22: pin map as a block, since J24 sits in the way of labels beside the lower rows
P = pads('J22'); gx = 33.5; gy = min(v[1] for v in P.values()) - 8.5
lines = ['J22 SERVOS', 'PIN 1 AT TOP', 'WNGL WNGR', '+5V +5V', 'GND GND', 'EYE1 EYE2', '+5V EYE3', 'GND EYE4']
ok = True
q0 = fit('PIN 1 AT TOP', PIN_H, gx, gy, 'B', angs=(0,), reach=6.0)
if q0:
    used['B'].pop(); gx, gy = q0[0], q0[1]
    for i, line in enumerate(lines):
        y = gy + i * 1.2; w, t = size(line, PIN_H, 0)
        if hit(gx - w / 2, gx + w / 2, y - t / 2, y + t / 2, 'B'): ok = False; print('  J22 map line blocked', line); continue
        used['B'].append((gx - w / 2, gx + w / 2, y - t / 2, y + t / 2)); text(line, gx, y, 'B', PIN_H, 0)
else:
    print('  no room for the J22 pin map')

# ---- back: test pads by function
for r, s in (('TP1', 'GP1'), ('TP2', 'GP2'), ('TP3', 'GP3'), ('TP4', 'GP4'), ('TP5', 'CLK'), ('TP10', 'PGOOD')):
    x, y = pads(r)['1']
    label(s, x, y + 1.7, 'B', h=PIN_H, reach=3.0, angs=(0,))
for r, s in (('H1', None),):
    pass

# ---- front: what each connector is
Q = bodies
label('ELECTRODES', Q['J6'][0] + 3.2, Q['J6'][2] - .6, 'F', reach=6.0, skip=())
j6 = pads('J6')
label('GND', j6['16'][0], Q['J6'][3] + .65, 'F', reach=1.2, angs=(0,))
label('SIG', j6['15'][0] + .35, Q['J6'][3] + .65, 'F', reach=1.2, angs=(0,))
label('LEDS', pads('J24')['3'][0] - 2.6, pads('J24')['3'][1] + 2.2, 'B', reach=4.0, angs=(0,))
label('E-INK', Q['J5'][0] - 1.2, (Q['J5'][2] + Q['J5'][3]) / 2, 'F', reach=6.0, angs=(90, 0))
label('SWD+I2C', (Q['J18'][0] + Q['J18'][1]) / 2, Q['J18'][2] - .6, 'F', reach=6.0)
sw = pads('SW1')
label('POWER', sw['2'][0], sw['2'][1] - 2.4, 'B', reach=4.0, angs=(0,))
label('DATA: J6 OUT', 10.5, 2.4, 'F', h=.8, reach=6.0, angs=(0,))
d = pads('D1')['1']; label('PWR', d[0], d[1] + 1.4, 'F', h=.8, reach=3.0)
d = pads('D19')['1']; label('OK RD ER', d[0], d[1] + 0.2, 'B', reach=8.0, angs=(0,))

pcbnew.SaveBoard(path, b)
print('silk done, front', len(used['F']), 'back', len(used['B']))
