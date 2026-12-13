"""The v66 lids in the eye's frame and the exact cutters of their pivot holes, rebuilt from the eye source
(third_eye_compact.py: _c_hole and T.teardrop / T.obox; constants of 6 Dec 2026), for build123d."""
import math, os
import numpy as np
from build123d import *
from OCP.gp import gp_Trsf
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = '/Users/kai/Documents/SideProjects/Gizmo/hardware/print/eye_dome_for_friends/'
# print pose of the STEP files -> eye frame (../lids_1210/build/pose.json: V_print = R V_eye + t)
POSE = {'upper': (np.array([[1, 0, 0], [0, 0.121869, -0.992546], [0, 0.992546, 0.121869]]), np.array([26.4, 16.6458, 4.4292])),
        'lower': (np.array([[-1, 0, 0], [0, -0.156434, -0.987688], [0, -0.987688, 0.156434]]), np.array([36.05, 14.8374, 4.4806]))}
# ---- eye source constants (third_eye_compact.py)
STUB_R, LID_EAR_CLR, EAR_SNAP = 2.2, 0.35, 0.25
R_LID_LO, R_LID_UP = (22.6, 24.1), (24.4, 25.9)
LO_EAR, UP_EAR = (22.5, 24.1), (24.4, 26.4)
LO_SLEEVE_R, UP_EARL_R, LO_SLEEVE_BIG, EAR_R = 3.5, 5.2, 4.0, 4.6
LO_CRANK, UP_CRANK = (34.05, 36.05), (24.8, 26.8)
SLOT_PHI_UP, SLOT_PHI_LO = -103.0, 111.0
PU_UP, PU_LO = (0.0, 1.0, 0.0), (0.0, -1.0, 0.0)
LID_OPEN_UP, LID_OPEN_LO = (43.0, 111.0), (-95.0, -43.0)

def mat_trsf(R, t):
    tr = gp_Trsf(); tr.SetValues(*R[0], t[0], *R[1], t[1], *R[2], t[2]); return tr
def transformed(shape, R, t):
    return Solid(BRepBuilderAPI_Transform(shape.wrapped, mat_trsf(np.asarray(R, float), np.asarray(t, float)), True).Shape())
def v66(lid):
    s = import_step(SRC + '%s_lid.step' % lid)
    s = s.solids()[0]
    R, t = POSE[lid]
    return transformed(s, R.T, -R.T @ t)
def to_print(shape, lid):
    R, t = POSE[lid]; return transformed(shape, R, t)

def cyl_x(x0, x1, r):
    x0, x1 = min(x0, x1), max(x0, x1)
    return Solid.make_cylinder(r, x1 - x0, Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)))
def obox(c, xd, yd, lx, ly, lz):
    xd, yd = np.asarray(xd, float), np.asarray(yd, float); zd = np.cross(xd, yd)
    b = Solid.make_box(lx, ly, lz, Plane(origin=(0, 0, 0)))
    b = b.translate((-lx / 2, -ly / 2, -lz / 2))
    R = np.c_[xd, yd, zd]
    return transformed(b, R, np.asarray(c, float))
def halfspace_below(p0, n, B=200.0):
    """the big box on the side n.(p - p0) <= 0"""
    n = np.asarray(n, float); n /= np.linalg.norm(n)
    e = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0])
    w = np.cross(n, e); w /= np.linalg.norm(w)
    c = np.asarray(p0, float) - n * B / 2
    return obox(c, n, w, B, B, B)
def teardrop_x(x0, x1, up, r, cap):
    """T.teardrop((mid,0,0), (1,0,0), up, r, x1-x0, cap)"""
    axis = np.array([1.0, 0, 0]); up = np.asarray(up, float); l = abs(x1 - x0); c = np.array([(x0 + x1) / 2, 0, 0])
    t = cyl_x(x0, x1, r)
    h = r / math.sqrt(2)
    d1 = np.cross(up, axis); e1 = d1 + up; e1 /= np.linalg.norm(e1)
    sq = obox(c + up * h, e1, axis, r, l, r)
    sq = sq & halfspace_below(c + up * cap, up)
    return t + sq
EPS = 1e-4                 # cutters 0.1 micron oversize: exactly coincident faces make OCC booleans fail here
def c_hole(x0, x1, r, phi, w, pu):
    """_c_hole: bore of radius r along x (x0..x1) with a flat-topped pointed roof toward pu, plus a slot of width w
    opening toward phi (deg from +z toward +y), 12 long from the axis."""
    r, w = r + EPS, w + 2 * EPS
    c = teardrop_x(x0, x1, pu, r, r * 1.2)
    u = np.array([0.0, math.sin(math.radians(phi)), math.cos(math.radians(phi))])
    return c + obox(((x0 + x1) / 2, 6.0 * u[1], 6.0 * u[2]), (1, 0, 0), u, abs(x1 - x0), 12.0, w)
def holes(lid):
    if lid == 'upper':
        e1 = UP_EAR[1]; r = LO_SLEEVE_R + LID_EAR_CLR; w = 2 * (LO_SLEEVE_R - EAR_SNAP)
        return [c_hole(LO_EAR[1] + 0.15, e1 + 0.5, r, SLOT_PHI_UP, w, PU_UP),
                c_hole(-e1 - 0.2, -LO_EAR[1] - 0.15, r, SLOT_PHI_UP, w, PU_UP)]
    l0 = LO_EAR[0]; c1 = LO_CRANK[1]; e1 = UP_EAR[1]; sr = STUB_R + LID_EAR_CLR; w = 2 * (STUB_R - EAR_SNAP)
    return [c_hole(l0 - 0.1, c1 - 0.4 + 0.2, sr, SLOT_PHI_LO, w, PU_LO),
            c_hole(-e1 - 0.3, -l0 + 0.1, sr, SLOT_PHI_LO, w, PU_LO)]
def lune_clear(lid):
    """the upper lid's r 5.0 clearance round the lower lid's ears (x 22.2..24.3 each side)"""
    if lid != 'upper': return []
    return [cyl_x(s * (LO_EAR[0] - 0.3), s * (LO_EAR[1] + 0.2), EAR_R + 0.4 + EPS) for s in (1, -1)]

def _one(s):
    if isinstance(s, (list, tuple)) or type(s).__name__ == 'ShapeList':
        ss = [x for y in s for x in y.solids()]
    else:
        ss = s.solids()
    if len(ss) == 1: return ss[0]
    return Compound(ss)
from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse, BRepAlgoAPI_Cut, BRepAlgoAPI_Common
from OCP.collections import List_TopoDS_Shape as TopTools_ListOfShape
from OCP.ShapeUpgrade import ShapeUpgrade_UnifySameDomain
FUZZ = 1e-5
def _bop(cls, a, b):
    op = cls(); la = TopTools_ListOfShape(); lb = TopTools_ListOfShape()
    la.Append(a.wrapped); lb.Append(b.wrapped)
    op.SetArguments(la); op.SetTools(lb); op.SetFuzzyValue(FUZZ); op.SetRunParallel(True); op.Build()
    if not op.IsDone():
        raise RuntimeError('boolean failed: %s' % cls.__name__)
    sh = op.Shape()
    try:
        u = ShapeUpgrade_UnifySameDomain(sh, True, True, True); u.Build(); sh = u.Shape()
    except Exception:
        pass
    return _one(Compound(sh))
def U(a, *bs):
    for b in bs: a = _bop(BRepAlgoAPI_Fuse, a, b)
    return a
def D(a, *bs):
    for b in bs: a = _bop(BRepAlgoAPI_Cut, a, b)
    return a
def I(a, b):
    return _bop(BRepAlgoAPI_Common, a, b)
def vol(s):
    try:
        return sum(x.volume for x in s.solids())
    except Exception:
        return 0.0
