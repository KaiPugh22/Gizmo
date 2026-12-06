"""
Clears the eye's bore in the wooden front: one pocket from each side, which
holes_nc.py puts into block1_TOP (after the facing) and block1_BOTTOM (first).
README.md, "The eye's bore", says why.
"""
import math, os, sys
import numpy as np
from scipy.ndimage import distance_transform_edt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nc_sim as S

W, L, T, PX = S.W, S.L, S.T, S.PX
R = 3.175 / 2
WALL = 0.25                 # left on the bore's wall
TOP_FLOOR = T - 17.0        # model z: 17 down from the block's top, the flutes' length
BOT_FLOOR = TOP_FLOOR + 0.5 # model z: from below, 0.5 past the top pocket's floor (5.0 on a 21.5 block)
STEP_OVER = 1.2             # as the library's adaptive preset
HELIX_R = 1.0
RAMP_DEG = 3.0
S_RPM, F_CUT, F_STEP, F_RAMP = 12000, 1000, 500, 280
SAFE = 15.0
NEAR = tuple(S.LAY.get("eye_near", (52.0, 41.0)))   # roughly the bore's centre, block frame


def centre_and_radius(open_mask, centre=None):
    """The largest circle in open_mask round the bore (or round centre)."""
    d = distance_transform_edt(open_mask) * PX
    if centre is None:
        i0, j0 = int(NEAR[0] / PX), int(NEAR[1] / PX); w = int(15 / PX)
        sub = d[i0 - w:i0 + w, j0 - w:j0 + w]
        a, b = np.unravel_index(np.argmax(sub), sub.shape)
        i, j = i0 - w + a, j0 - w + b
        centre = ((i + 0.5) * PX, (j + 0.5) * PX)
    i, j = int(centre[0] / PX), int(centre[1] / PX)
    return centre, float(d[i, j]) - PX


def pocket(cx, cy, r_max, z_start, levels, title, setup):
    out = ["", "(%s)" % title, "(%s)" % setup, "G0 Z%.1f" % SAFE]
    z_from = z_start
    for z in levels:
        out.append("(level Z%.3f)" % z)
        out.append("G0 X%.3f Y%.3f" % (cx + HELIX_R, cy))
        out.append("G0 Z%.3f" % (z_from + 0.5))
        drop = 2 * math.pi * HELIX_R * math.tan(math.radians(RAMP_DEG))
        zz = z_from + 0.5; first = True
        while zz > z + 1e-6:
            zz = max(z, zz - drop)
            out.append("G3 X%.3f Y%.3f Z%.3f I%.3f J0%s" % (cx + HELIX_R, cy, zz, -HELIX_R, " F%d" % F_RAMP if first else ""))
            first = False
        out.append("G3 X%.3f Y%.3f I%.3f J0" % (cx + HELIX_R, cy, -HELIX_R))
        r = HELIX_R
        while r < r_max - 1e-6:
            r = min(r_max, r + STEP_OVER)
            out.append("G1 X%.3f F%d" % (cx + r, F_STEP))
            out.append("G3 X%.3f Y%.3f I%.3f J0 F%d" % (cx + r, cy, -r, F_CUT))
        out.append("G0 Z%.1f" % SAFE)
        z_from = z
    return out


def sections():
    """The two pockets as program sections for T20 already running: (top, bottom)."""
    top, bot = S.envelopes()
    open_top = np.isnan(top) | (top < TOP_FLOOR - 0.05)
    open_bot = np.isnan(bot) | (bot > BOT_FLOOR + 0.05)
    c, d_top = centre_and_radius(open_top)
    _, d_bot = centre_and_radius(open_bot, c)
    r_top, r_bot = d_top - R - WALL, d_bot - R - WALL
    depth = T - TOP_FLOOR
    n = math.ceil(depth / 6.0)
    levels = [-(depth * (k + 1) / n) for k in range(n)]
    a = pocket(c[0], c[1], r_top, 0.0, levels, "1b Eye bore - pocket 17 deep, T20 circles from the middle out",
               "centre %.2f %.2f, tool centre out to r %.2f" % (c[0], c[1], r_top))
    bx, by = S.bottom_xy(c[0], c[1])
    b = pocket(bx, by, r_bot, 0.0, [-BOT_FLOOR], "0 Eye bore - pocket %g deep to meet the top side's, T20 circles from the middle out" % BOT_FLOOR,
               "centre %.2f %.2f, tool centre out to r %.2f" % (bx, by, r_bot))
    return a, b


if __name__ == "__main__":
    a, b = sections()
    print("\n".join(a[:4]), "\n", "\n".join(b[:4]))
