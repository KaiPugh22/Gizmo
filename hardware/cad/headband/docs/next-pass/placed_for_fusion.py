"""The arms placed on the band, in band frame, for the Fusion document `EEG Headband v1`.

    ~/.local/share/crown-cad/bin/python -I placed_for_fusion.py [set] [--check-doc]

set          petg_dry (default: Kai prints the arms in PETG), petg or pla
--check-doc  only print each set's placed bounding boxes against the document's arms as read
             on 2026-12-01 (version 8), to show which set the document carries

reads   ../../stl/<arm>_{R,L}_<set>.stl, ../../stl/pod_bias_<bias>.stl, the long band, and its covers from
        ../../stl/engraved/ (the star chart cut in: ../../../engravings/README.md, 'Band covers: stars in CAD')
writes  ../../stl/placed_for_fusion/<arm>_{R,L}.stl, pod_bias.stl, assembly_v4.stl

It moves the printed meshes themselves (no rebuild), with the same move as headband.place_on_band
followed by -BAND_Z, so the document shows exactly what prints. Why: ../handoff.md, "What is in the
Fusion document".
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
HB = os.path.normpath(os.path.join(HERE, '..', '..'))
STL = os.path.join(HB, 'stl')
OUT = os.path.join(STL, 'placed_for_fusion')
sys.path.insert(0, HB)
import headband as H  # noqa: E402

BIAS = {'petg_dry': 'petg', 'petg': 'petg', 'pla': 'pla'}   # the pod_bias that goes with each set
# the long band's covers, in band frame already (wood_cover_parts() marks these on_long), engraved
ENGRAVED = os.path.join(STL, 'engraved')
LONG_COVERS = ('wood_keystone.stl', 'wood_plate1_R.stl', 'wood_plate1_L.stl',
               'wood_plate2_R.stl', 'wood_plate2_L.stl')
# The v4 long band for the display mesh, re-tessellated coarser than band_v3_long.stl (767k triangles,
# 0.001 mm chords), so the hidden mesh does not weigh down the document and every master that links it.
# Not assembly_preview's band: that is build_band()'s v1 C band (headband.py, main()).
BAND_TOL = (0.02, 0.3)                                          # export_stl tolerance (mm), angular (rad)

# The document's arms as read on 2026-12-01, version 8: name -> (min, max), band frame, mm
DOC = {
    'arm_mastoid_L': ((-85.55, -26.57, -82.51), (-79.61, 3.23, 8.50)),
    'arm_mastoid_R': ((79.61, -26.57, -82.51), (85.55, 3.23, 8.50)),
    'arm_rim_L': ((-78.61, 40.18, -57.36), (-59.17, 80.29, 8.50)),
    'arm_rim_R': ((59.17, 40.18, -57.36), (78.61, 80.29, 8.50)),
    'pod_forehead_L': ((-68.59, 61.63, -29.85), (-38.27, 101.38, 8.50)),
    'pod_forehead_R': ((38.27, 61.63, -29.85), (68.59, 101.38, 8.50)),
    'pod_bias': ((-8.50, 103.00, -49.26), (8.50, 107.00, 8.50)),
}


def read(p):
    b = open(p, 'rb').read()
    n = int(np.frombuffer(b[80:84], '<u4')[0])
    d = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))
    return d['v'].astype(float)                                     # (n, 3, 3)


def write(p, tri, name):
    tri = np.asarray(tri, float)
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ln = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = np.divide(nrm, ln, out=np.zeros_like(nrm), where=ln > 0)
    rec = np.zeros(len(tri), dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]))
    rec['n'], rec['v'] = nrm, tri
    with open(p, 'wb') as f:
        f.write(name.encode()[:80].ljust(80, b' '))
        f.write(np.uint32(len(tri)).tobytes())
        f.write(rec.tobytes())


def placement(spec, side):
    """headband.place_on_band's Plane, as a rotation and origin, then down by BAND_Z."""
    th = spec['theta'] * side
    px, py = H.ellipse_point(th)
    nx, ny = H.ellipse_normal(th)
    z = np.array([nx, ny, 0.0])
    z /= np.linalg.norm(z)
    x = np.array([0.0, 0.0, -1.0])
    y = np.cross(z, x)
    R = np.stack([x, y, z], axis=1)                                 # columns: local x, y, z in band frame
    o = np.array([px + nx * H.BAND_T, py + ny * H.BAND_T, H.BAND_Z - H.BAND_Z])
    return R, o


def placed(arm, side, mset):
    spec = H.ARMS[arm]
    if spec.get('single'):
        f = 'pod_bias_%s.stl' % BIAS[mset]
        key = arm
    else:
        f = '%s_%s_%s.stl' % (arm, 'R' if side > 0 else 'L', mset)
        key = '%s_%s' % (arm, 'R' if side > 0 else 'L')
    t = read(os.path.join(STL, f))
    R, o = placement(spec, side)
    return key, f, t @ R.T + o


def cover(f):
    """The engraved cover, or the plain blank in stl/ when the engraved one no longer matches it (its box is more
    than 0.5 mm off), as it was while plate1 was longer for the under-eye station (2026-12-09 to 2026-12-12)."""
    eng, blank = read(os.path.join(ENGRAVED, f)), read(os.path.join(STL, f))
    e, b = eng.reshape(-1, 3), blank.reshape(-1, 3)
    off = max(np.abs(e.min(0) - b.min(0)).max(), np.abs(e.max(0) - b.max(0)).max())
    if off > 0.5:
        print('%-15s engraved copy is %.1f mm off its blank: using the plain blank (re-run '
              'graphics/engravings/band_stars_cad.py)' % (f, off))
        return blank
    return eng


def jobs():
    for arm, spec in H.ARMS.items():
        for side in ((+1,) if spec.get('single') else (+1, -1)):
            yield arm, side


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--check-doc' in sys.argv:
        for mset in ('petg_dry', 'petg', 'pla'):
            worst = 0.0
            for arm, side in jobs():
                key, f, t = placed(arm, side, mset)
                if key not in DOC:     # arm_infraorbital: not in the document on 2026-12-01
                    continue
                v = t.reshape(-1, 3)
                lo, hi = np.array(DOC[key][0]), np.array(DOC[key][1])
                worst = max(worst, np.abs(v.min(0) - lo).max(), np.abs(v.max(0) - hi).max())
            print('%-9s worst bounding-box difference from the document: %.3f mm' % (mset, worst))
        return
    mset = args[0] if args else 'petg_dry'
    os.makedirs(OUT, exist_ok=True)
    for arm, side in jobs():
        key, f, t = placed(arm, side, mset)
        write(os.path.join(OUT, key + '.stl'), t, '%s placed, band frame, from %s' % (key, f))
        v = t.reshape(-1, 3)
        print('%-15s from %-27s %6d triangles  %s .. %s' % (key, f, len(t), np.round(v.min(0), 2), np.round(v.max(0), 2)))
    # The under-eye arms were in H.ARMS from 2026-12-09 to 2026-12-12, so the loop above placed them. Retired
    # since (../under-eye-arms.md, "Retired, 2026-12-12"): they are in H.RETIRED_ARMS and nothing here places them.
    # The whole build as one display mesh: the v4 long band, its covers and these arms, so it shows the same
    # parts as the document. Shells overlap; display only.
    from build123d import export_stl
    band, _plates, _end_s = H.build_band_v3(True)
    bpath = os.path.join(OUT, 'band_v4_long_display.stl')
    export_stl(band, bpath, tolerance=BAND_TOL[0], angular_tolerance=BAND_TOL[1])
    bt = read(bpath)
    fine = read(os.path.join(STL, 'band_v3_long.stl'))
    vol = lambda t: np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6
    bv, fv = bt.reshape(-1, 3), fine.reshape(-1, 3)
    print('band for display: %d triangles (band_v3_long.stl %d), volume %.1f against %.1f mm3, box off by %.3f mm'
          % (len(bt), len(fine), vol(bt), vol(fine),
             max(np.abs(bv.min(0) - fv.min(0)).max(), np.abs(bv.max(0) - fv.max(0)).max())))
    parts = [bt] + [cover(f) for f in LONG_COVERS]
    parts += [placed(arm, side, mset)[2] for arm, side in jobs()]
    a = np.concatenate(parts)
    write(os.path.join(OUT, 'assembly_v4.stl'), a, 'long band, covers and %s arms, band frame' % mset)
    v = a.reshape(-1, 3)
    print('%-15s from %-27s %6d triangles  %s .. %s' % ('assembly_v4', 'band, covers, arms', len(a), np.round(v.min(0), 2), np.round(v.max(0), 2)))
    print('wrote', OUT)


if __name__ == '__main__':
    main()
