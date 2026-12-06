"""Swap H1 and H2 for the plated M2 footprint, keeping their positions. No net: they sit
on opposite sides of the ground split. KiCad's Python."""
import sys, pcbnew
path = sys.argv[1]
FP = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints/MountingHole.pretty"
NAME = "MountingHole_2.2mm_M2_Pad"
b = pcbnew.LoadBoard(path); keep = []
for r in ("H1", "H2"):
    old = [f for f in b.GetFootprints() if f.GetReference() == r][0]
    new = pcbnew.FootprintLoad(FP, NAME); new.SetFPID(pcbnew.LIB_ID("MountingHole", NAME))
    new.SetReference(r); new.SetPosition(old.GetPosition())
    new.SetExcludedFromPosFiles(True); new.SetExcludedFromBOM(True)
    keep.append(old); b.Remove(old); b.Add(new); keep.append(new)
pcbnew.SaveBoard(path, b)
print("holes now", NAME, [(p.GetNumber(), p.GetNetname(), round(pcbnew.ToMM(p.GetSize().x), 2), round(pcbnew.ToMM(p.GetDrillSize().x), 2)) for f in keep[1::2] for p in f.Pads()])
