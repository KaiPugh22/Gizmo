"""45 x 45 outline on a copy of the board: old edge removed, new one drawn, holes re-homed,
title set. Local coordinates start at (170, 20)."""
import sys, pcbnew
X0, Y0, W, R = 170.0, 20.0, 45.0, 3.0
path = sys.argv[1]
b = pcbnew.LoadBoard(path)
keep = []
for d in list(b.GetDrawings()):
    if d.GetLayer() == pcbnew.Edge_Cuts:
        keep.append(d); b.Remove(d)
P = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(X0 + x), pcbnew.FromMM(Y0 + y))
def line(a, c):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(P(*a)); s.SetEnd(P(*c))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(0.05)); b.Add(s)
def arc(start, mid, end):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetArcGeometry(P(*start), P(*mid), P(*end))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(pcbnew.FromMM(0.05)); b.Add(s)
k = R * (1 - 0.70710678)
line((R, 0), (W - R, 0)); arc((W - R, 0), (W - k, k), (W, R))
line((W, R), (W, W - R)); arc((W, W - R), (W - k, W - k), (W - R, W))
line((W - R, W), (R, W)); arc((R, W), (k, W - k), (0, W - R))
line((0, W - R), (0, R)); arc((0, R), (k, k), (R, 0))
fps = {f.GetReference(): f for f in b.GetFootprints()}
fps['H1'].SetPosition(P(3, 3)); fps['H2'].SetPosition(P(W - 3, W - 3))
tb = b.GetTitleBlock(); tb.SetTitle('BC-EYE'); b.SetTitleBlock(tb)
pcbnew.SaveBoard(path, b)
print('outline', W, 'holes', [(r, fps[r].GetPosition().x) for r in ('H1', 'H2')])
