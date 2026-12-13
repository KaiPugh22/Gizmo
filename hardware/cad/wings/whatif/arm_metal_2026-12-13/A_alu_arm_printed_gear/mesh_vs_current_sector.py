"""The printed gear and the current wings.sector_part() against the 25T, overlap volume per pose (boolean). Same teeth, so the same numbers."""
import sys, numpy as np
sys.path.insert(0, '/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/whatif/arm_metal_2026-12-13/A_alu_arm_printed_gear')
import arm_A as A, wings as Wg
from build123d import *
g = A.gear_print(); o = Wg.sector_part()
p = Wg.pinion_socket(Wg.swing_pinion_part(), -4.8)
rows=[]
for b in list(np.linspace(Wg.BETA_OUT-6, Wg.BETA_IN+6, 33)):
    pb = p.moved(Wg.loc(Wg.pinion24_mat(b)))
    f = lambda s: (s.volume if s is not None else 0.0)
    vg = f(g & pb); vo = f(o & pb)
    rows.append((round(b,1), round(vg,3), round(vo,3)))
print(rows)
print('max diff', max(abs(a-b) for _,a,b in rows))
