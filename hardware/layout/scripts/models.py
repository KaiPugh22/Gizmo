"""Point J1, U6 and F1 at real 3D models: KiCad's library has none for these three.
Offsets were checked against pads and drills on test boards. KiCad's Python."""
import sys, pcbnew
path = sys.argv[1]
b = pcbnew.LoadBoard(path); F = {f.GetReference(): f for f in b.GetFootprints()}
def set_model(fp, name, offset, rotation, scale=(1, 1, 1)):
    ms = fp.Models(); ms.clear()
    m = pcbnew.FP_3DMODEL(); m.m_Filename = name
    m.m_Offset = pcbnew.VECTOR3D(*offset); m.m_Rotation = pcbnew.VECTOR3D(*rotation); m.m_Scale = pcbnew.VECTOR3D(*scale)
    m.m_Show = True; fp.Add3DModel(m)
set_model(F['J1'], '${KIPRJMOD}/BC-EYE.3dshapes/J1_USB-C_ShouHan_TYPE-C16PIN_C393939.step', (0, -1.05, 0), (0, 0, 180))
set_model(F['U6'], '${KIPRJMOD}/BC-EYE.3dshapes/U6_LM27762DSSR_WSON-12_L3.0-W2.0_C473398.step', (0, 0, 0), (0, 0, 0), (1, 1, 0.792))
# stock 1812 resistor body as a stand-in: right footprint, height not valid for a real polyfuse
set_model(F['F1'], '${KICAD10_3DMODEL_DIR}/Resistor_SMD.3dshapes/R_1812_4532Metric.step', (0, 0, 0), (0, 0, 0))
pcbnew.SaveBoard(path, b)
print('models set on J1, U6, F1')
