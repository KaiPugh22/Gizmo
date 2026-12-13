"""Plain-number geometry shared by arm_B.py and the picture (no build123d needed)."""
import math

AXIS = (-33.0, -35.0)                          # wings.TURNTABLE (W x, z)
BLOCK_THIN = -8.0                              # wings.BLOCK_THIN: the arm's top, the block pocket's ceiling
WIN = dict(top=-10.0, h=3.4, half=1.45)        # as arm_B.WIN
SLOT_W = 3.4


def stadium(a, b, r, n=16):
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    pts = []
    for k in range(n + 1):
        t = ang - math.pi / 2 - math.pi * k / n
        pts.append((a[0] + r * math.cos(t), a[1] + r * math.sin(t)))
    for k in range(n + 1):
        t = ang + math.pi / 2 - math.pi * k / n
        pts.append((b[0] + r * math.cos(t), b[1] + r * math.sin(t)))
    return pts


def t_slot_polys(x):
    zc = WIN['top'] - WIN['h'] / 2
    return [stadium((x - WIN['half'], zc), (x + WIN['half'], zc), WIN['h'] / 2),
            [(x - SLOT_W / 2, BLOCK_THIN + 0.4), (x - SLOT_W / 2, zc), (x + SLOT_W / 2, zc), (x + SLOT_W / 2, BLOCK_THIN + 0.4)]]
