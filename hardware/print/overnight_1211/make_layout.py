"""Overnight plate, night of 2026-12-10: the long band, every printed wing part, and a spare yellow cradle.
Why these, and the adhesion settings: README.md. Packs the wing parts round the band's arch on a 1 mm grid and writes
layout_overnight.json for build_plate_blockers.py. numpy and scipy only."""
import json, os
import numpy as np
from scipy.ndimage import binary_dilation
HERE = os.path.dirname(os.path.abspath(__file__)); PARTS = os.path.join(HERE, 'build/c2/print/parts')
BED = 256; EDGE = 5                      # keep this far from the bed's edges
GAP = 3                                  # between one part's brim or ring and the next
BAND_AT = (17.0, 17.0)                   # the band's own min corner, as on the 2026-12-10 plate
BAND_BRIM = 12; ORCA_BRIM = {'spacers': 5, 'spacers_2': 5, 'cradle_yellow': 5}   # every other wing part carries a modelled ring
CRADLE_SUPPORT = 6                       # the cradle's tree supports stand 5.2 off it on layer 1: keep that ring clear too
def tris(name):
    b = open(os.path.join(PARTS, name + '.stl'), 'rb').read(); n = int.from_bytes(b[80:84], 'little')
    return np.frombuffer(b, np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]), count=n, offset=84)['v'].reshape(-1, 3).astype(float)
def disk(r):
    y, x = np.mgrid[-r:r + 1, -r:r + 1]; return x * x + y * y <= r * r
occ = np.zeros((BED, BED), bool)         # [y, x], 1 mm cells
occ[:EDGE] = occ[-EDGE:] = True; occ[:, :EDGE] = occ[:, -EDGE:] = True
occ[:12, 95:165] = True                  # the A1's purge line and wipe, front centre
# the band: its whole plan outline (every vertex, sampled along edges), grown by its brim and the gap
v = tris('band_v3_long'); v = v - v.min(0) + np.array([*BAND_AT, 0])
t = v.reshape(-1, 3, 3); pts = [t[:, i, :2] * (1 - s) + t[:, (i + 1) % 3, :2] * s for i in range(3) for s in np.linspace(0, 1, 9)]
pts = np.concatenate(pts); band = np.zeros_like(occ)
band[np.clip(pts[:, 1].astype(int), 0, BED - 1), np.clip(pts[:, 0].astype(int), 0, BED - 1)] = True
occ |= binary_dilation(band, disk(BAND_BRIM + GAP))
POS = {'band_v3_long': BAND_AT}
ORDER = ['cradle_yellow', 'sector', 'sector_L', 'pinion24', 'pinion24_L', 'leaf', 'leaf_L', 'spacers', 'spacers_2', 'pinion16', 'pinion16_L',
         'cassette_spacer', 'cassette_spacer_L', 'cassette_clamp', 'cassette_clamp_L',
         'assembly_shim_1', 'assembly_shim_2', 'assembly_shim_3', 'assembly_shim_4']
ext = {}
for n in ORDER:
    e = tris(n); ext[n] = e.max(0) - e.min(0)
def fits(x, y, w, h):
    return x >= 0 and y >= 0 and x + w <= BED and y + h <= BED and not occ[y:y + h, x:x + w].any()
for n in ORDER:
    pad = ORCA_BRIM.get(n, 0) + (CRADLE_SUPPORT if n == 'cradle_yellow' else 0)
    w, h = int(np.ceil(ext[n][0])) + 2 * pad, int(np.ceil(ext[n][1])) + 2 * pad
    best = None
    for rot_w, rot_h in ((w, h),):
        for y in range(EDGE, BED - rot_h):
            for x in range(EDGE, BED - rot_w):
                if fits(x, y, rot_w, rot_h):
                    best = (x, y); break
            if best: break
    assert best, 'no room for ' + n
    x, y = best
    POS[n] = (x + pad, y + pad)
    occ[max(0, y - GAP):y + h + GAP, max(0, x - GAP):x + w + GAP] = True
    print('%-18s %5.1f x %5.1f at (%5.1f, %5.1f)' % (n, ext[n][0], ext[n][1], *POS[n]))
# the builder centres the union of the meshes on AT: give it that centre, so POS are bed coordinates
lo = np.array([min(p[0] for p in POS.values()), min(p[1] for p in POS.values())])
hi = np.array([max(POS[n][0] + (164.0 if n == 'band_v3_long' else ext[n][0]) for n in POS), max(POS[n][1] + (147.2 if n == 'band_v3_long' else ext[n][1]) for n in POS)])
bv = tris('band_v3_long'); be = bv.max(0) - bv.min(0)
hi = np.array([max(POS[n][0] + (be[0] if n == 'band_v3_long' else ext[n][0]) for n in POS), max(POS[n][1] + (be[1] if n == 'band_v3_long' else ext[n][1]) for n in POS)])
AT = [float((lo[0] + hi[0]) / 2), float((lo[1] + hi[1]) / 2)]
wings = json.load(open(os.path.join(HERE, '../wings_1209/layout_precision.json')))['OVR']
cradle = json.load(open(os.path.join(HERE, '../overnight_1210/layout_cradle.json')))['OVR']['cradle_yellow']
band_ovr = json.load(open(os.path.join(HERE, '../overnight_1210/layout_overnight.json')))['OVR']['band_v3_long']
OVR = {'band_v3_long': band_ovr, 'cradle_yellow': cradle}
OVR.update({n: wings[n] for n in ORDER if n != 'cradle_yellow'})
json.dump({'POS': {k: [float(a) for a in v] for k, v in POS.items()}, 'OVR': OVR, 'AT': AT,
           'title': 'Overnight 2026-12-10/11: long band, wing printed parts, spare yellow cradle'},
          open(os.path.join(HERE, 'layout_overnight.json'), 'w'), indent=1)
print('union', lo.round(1), hi.round(1), 'AT', np.round(AT, 2))
# a text map of the bed, 8 mm cells
for yy in range(BED - 8, -1, -8):
    print(''.join('#' if occ[yy:yy + 8, xx:xx + 8].mean() > 0.5 else '.' for xx in range(0, BED, 8)))
