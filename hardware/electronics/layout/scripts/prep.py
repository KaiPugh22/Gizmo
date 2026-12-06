"""Add the designed In1 ground split to a COPY of a placed board: GND_MAIN polygon (priority 1)
and a full-outline GND_EEG pour (priority 0) that fills around it.
usage: prep.py in.kicad_pcb out.kicad_pcb [main_poly_json]"""
import sys, json, pcbnew
X0, Y0 = 170.0, 20.0
src, dst = sys.argv[1], sys.argv[2]
MAIN = [(19.95, 5.6), (29.9, 5.6), (29.9, 7.15), (32.05, 7.15), (32.05, 9.45), (31.35, 9.45), (31.35, 15.3),
        (45, 15.3), (45, 45), (27.2, 45), (27.2, 17.4), (27.75, 17.4), (27.75, 9.72), (22.1, 9.72),
        (22.1, 8.95), (19.95, 8.95)]
if len(sys.argv) > 3: MAIN = [tuple(p) for p in json.load(open(sys.argv[3]))]
b = pcbnew.LoadBoard(src)
P = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(X0 + x), pcbnew.FromMM(Y0 + y))
def zone(net, pts, prio):
    z = pcbnew.ZONE(b)
    z.SetLayer(pcbnew.In1_Cu)
    z.SetNet(b.FindNet(net))
    ol = z.Outline(); ol.NewOutline()
    for x, y in pts: ol.Append(P(x, y))
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(pcbnew.FromMM(0.15))
    z.SetMinThickness(pcbnew.FromMM(0.15))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetIsFilled(False)
    b.Add(z)
    return z
zone('GND_MAIN', MAIN, 1)
zone('GND_EEG', [(-1, -1), (46, -1), (46, 46), (-1, 46)], 0)
pcbnew.SaveBoard(dst, b)
print('zones added', dst)
