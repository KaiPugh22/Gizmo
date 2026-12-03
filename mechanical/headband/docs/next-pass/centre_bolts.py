"""Re-check of eye-back.md's saddle bolt numbers, from fusion_master's formulas."""
import math
HEAD_A, HEAD_B, BAND_T = 78.0, 99.0, 4.0
r0 = HEAD_A**2 / HEAD_B; cy = HEAD_B - r0; r_out = r0 + BAND_T
phi = 16.0 / r_out
c, s = math.cos(phi), math.sin(phi)
def fwd(axial, lat):  # most-forward y of a disc of radius lat at axial distance from the circle centre
    return cy + axial * c + lat * s
print("r_out %.3f cy %.3f phi %.2f deg" % (r_out, cy, math.degrees(phi)))
print("cap head (5.5x3.0) top at r_out+4+3:  y %.2f" % fwd(r_out + 7.0, 2.75))
print("csk head (6.0) top at r_out+4.0:     y %.2f" % fwd(r_out + 4.0, 3.0))
print("eye-back B7 cone: r=3.0 sits %.2f below r_out+4.01" % ((3.41 - 3.0) * 1.7 / 1.71 - 0.01))
# axial stack under a band bolt: nut lane inside the band's 4.0
for under, name in ((4.0, "BOLT_UNDER 4.0, head top flush with it"), (4.0 - 0.40, "B7 as written (head 0.40 deeper)")):
    L = under + BAND_T
    print("%-40s head top to skin %.2f -> M3x8 tip %+.2f (+ = proud)" % (name, L, 8.0 - L))
print("cap M3x10 today: under-head 4.0+4.0 = 8.0 -> %+.1f proud" % (10 - 8.0))
print("centre M3x14 csk today: band 4 + boss 4 + roof 4.3 = 12.3 -> %+.1f proud (before csk sink)" % (14 - 12.3))
print("yf0 today %.1f, fixed %.1f" % (HEAD_B + BAND_T + 4.0 + 4.3, HEAD_B + BAND_T + 3.0 + 2.0))
