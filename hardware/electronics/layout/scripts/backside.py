"""Put the 2 mm test pads on the back, each as near its net's top-side pads as the through-hole
pads allow. KiCad's Python. usage: backside.py board.kicad_pcb"""
import sys, math, pcbnew
X0, Y0 = 170.0, 20.0
path = sys.argv[1]
b = pcbnew.LoadBoard(path); F = {f.GetReference(): f for f in b.GetFootprints()}
mm = pcbnew.ToMM
pts = {}          # net -> top-side pad positions
blocked = []      # through-hole pads and holes reach the back
for f in b.GetFootprints():
    if f.GetReference().startswith('TP'): continue
    for p in f.Pads():
        q = (mm(p.GetPosition().x) - X0, mm(p.GetPosition().y) - Y0)
        if p.GetNetname(): pts.setdefault(p.GetNetname(), []).append(q)
        if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) or p.GetDrillSizeX() > 0:
            blocked.append(q + (max(mm(p.GetSize().x), mm(p.GetSize().y)) / 2,))
placed = []
R = 1.0
def free(x, y):
    if not (2.2 < x < 42.8 and 2.2 < y < 42.8): return False
    if any(math.dist((x, y), q[:2]) < R + q[2] + 0.5 for q in blocked): return False
    return all(math.dist((x, y), q) > 2 * R + 1.6 for q in placed)   # room for a label
for r in ('TP1', 'TP2', 'TP3', 'TP4', 'TP5', 'TP10'):
    f = F[r]; net = f.Pads()[0].GetNetname(); src = pts[net]
    cx = sum(p[0] for p in src) / len(src); cy = sum(p[1] for p in src) / len(src)
    best = min(((math.hypot(i * .1, j * .1), cx + i * .1, cy + j * .1) for i in range(-120, 121) for j in range(-120, 121)
                if free(cx + i * .1, cy + j * .1)), key=lambda t: t[0])
    if not f.IsFlipped(): f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(X0 + best[1]), pcbnew.FromMM(Y0 + best[2])))
    placed.append((best[1], best[2]))
    print(f'{r:5s} {net:12s} back at ({best[1]:.1f}, {best[2]:.1f}), {best[0]:.1f} mm from its net')
pcbnew.SaveBoard(path, b)
