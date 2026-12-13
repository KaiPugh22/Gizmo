"""A face for the band's head frame (x lateral, y forward, z up, 0 on the canthus line, band at z 48).

Horizontal skin sections, right side, from the midline round to the back, at z levels; between levels and
between points the surface is interpolated in polar form about the head's axis (x = y = 0).
Anchors (adult means, Farkas): pupils +-31.5, outer eye corners +-45, inner +-16, bizygomatic 140 (zygion
+-70 near z -15), minimum frontal breadth 110; cornea about 10 mm behind the brow, outer canthus about 16 mm
behind the cornea (Hertel), lower orbital rim about 15 mm under the pupil; band ellipse 78 x 99 at z 48.
The eyes sit at (+-31, 88) like the wing tools' (wings_check.py).
"""
import math
import numpy as np

SECTIONS = {
    48: None,  # the band ellipse
    30: [(0, 100), (20, 98), (40, 91), (52, 80), (60, 64), (66, 45), (71, 25), (75, 0), (76, -30), (70, -60), (50, -85), (0, -98)],
    15: [(0, 101), (15, 100), (30, 97), (42, 91), (50, 80), (56, 66), (62, 48), (68, 28), (73, 5), (75, -30), (68, -60), (48, -85), (0, -97)],
    0: [(0, 103), (8, 101), (16, 93), (24, 91), (31.5, 92), (40, 88), (45, 76), (50, 66), (56, 56), (61, 46), (65, 30), (69, 10), (72, -5), (74, -30), (67, -60), (47, -85), (0, -96)],
    -10: [(0, 110), (9, 104), (16, 95), (24, 90), (32, 88), (42, 84), (50, 77), (57, 67), (63, 53), (67, 38), (70, 18), (71, -5), (72, -30), (65, -60), (45, -85), (0, -94)],
    -20: [(0, 115), (10, 104), (18, 94), (26, 89), (34, 87), (44, 83), (52, 76), (58, 66), (64, 52), (68, 36), (70, 18), (70, -5), (70, -30), (63, -60), (44, -85), (0, -92)],
    -30: [(0, 108), (14, 98), (24, 92), (34, 89), (44, 84), (52, 77), (58, 67), (63, 54), (66, 38), (68, 18), (67, -5), (66, -30), (60, -60), (42, -85), (0, -90)],
    -45: [(0, 100), (18, 95), (30, 90), (42, 84), (50, 76), (56, 65), (60, 50), (62, 35), (63, 15), (60, -5), (58, -30), (52, -60), (38, -85), (0, -88)],
}
PHI = np.radians(np.linspace(0, 180, 361))


def _radius_curve(pts):
    phi = np.array([math.atan2(x, y) for x, y in pts])
    r = np.array([math.hypot(x, y) for x, y in pts])
    o = np.argsort(phi)
    return np.interp(PHI, phi[o], r[o])


ZS = sorted(SECTIONS)
RC = []
for z in ZS:
    if SECTIONS[z] is None:
        t = np.linspace(0, math.pi, 400)
        pts = [(78 * math.sin(a), 99 * math.cos(a)) for a in t]
    else:
        pts = SECTIONS[z]
    RC.append(_radius_curve(pts))
RC = np.array(RC)


def skin_r(phi, z):
    """Skin radius at plan angle phi (rad, 0 forward, +x positive) and height z."""
    phi = abs(phi)
    ri = np.array([np.interp(phi, PHI, rc) for rc in RC])
    return float(np.interp(z, ZS, ri))


def outside(p):
    """Signed distance outside the skin, along the plan radius (mm; negative = inside)."""
    x, y, z = p
    phi = math.atan2(x, y)
    return math.hypot(x, y) - skin_r(phi, z)


def skin_point(x_guess, z, y_hint=None):
    """The skin point at lateral x and height z, on the front of the face (solve along y)."""
    lo, hi = 0.0, 130.0
    for _ in range(60):
        mid = (lo + hi) / 2
        (lo, hi) = (mid, hi) if outside((x_guess, mid, z)) < 0 else (lo, mid)
    return np.array([x_guess, (lo + hi) / 2, z])


def normal(p, h=0.5):
    g = np.array([(outside(p + d) - outside(p - d)) / (2 * h) for d in np.eye(3) * h])
    return g / np.linalg.norm(g)


# where the electrode should be: under the pupil, a little outside it, its 17 mm dome's top edge below the
# lower orbital rim's lid line (z about -12)
TARGET = skin_point(33.0, -23.0)
# the eye opening, which nothing may cross in front of: x 16-47, z -9..+12
EYE_BOX = dict(x=(16.0, 47.0), z=(-9.0, 12.0))
