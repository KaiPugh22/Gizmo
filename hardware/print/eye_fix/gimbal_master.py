"""The gimbal for the master's eye (oak front, back split): the bolt through, v63's shorter pitch side.

    <python with trimesh, manifold3d, shapely, networkx> -I gimbal_master.py

Kai, 2026-12-08: the GimbalCrank plate's gimbal (solid stub, v3's long pitch end) "is the wrong gimbal. It needs the
latest one with the bolt that goes through it and the shorter side". So:
- the ring is v3's print-flat ring with v63's pitch end beyond x 36.4 (as ../eye_wood/build_parts.py made it), and
  the left stub keeps its M3 bore, so the pitch axle bolt goes through it;
- the yaw member keeps today's print-in-place fix, its band trimmed to r 19.99 (0.40 to the ring, was 0.24);
- the fins are v3's.
Writes build_master/c2/print/parts/core_pip.stl (flipped, as every core prints) and checks the parts against the
master's split back and the oak front. README.md, "The gimbal for the master's eye".
"""
import os
import numpy as np, trimesh
import fix_parts as F

HERE = os.path.dirname(os.path.abspath(__file__)); HW = os.path.dirname(os.path.dirname(HERE))
E = F.E
OUT = os.path.join(HERE, 'build_master'); PARTS = os.path.join(OUT, 'c2/print/parts')
SPLIT = os.path.join(HW, 'cad/master/eye_back_split')
CORE_SPLIT_X = 36.4        # v63 beyond this: the pitch boss and horn end, 2 mm shorter than v3's (x 41.9, not 43.9)


def main():
    os.makedirs(PARTS, exist_ok=True)
    W = lambda d, n: F.load(os.path.join(E, d, n + '.stl'))
    ring3, ring63 = W('v2/world', 'gimbal_ring'), W('world', 'gimbal_ring')
    yaw3, fins = W('v2/world', 'yaw_member'), W('v2/world', 'fins')
    cut = F.box if hasattr(F, 'box') else None
    big = trimesh.creation.box(extents=(80 - CORE_SPLIT_X, 80, 80)); big.apply_translation(((80 + CORE_SPLIT_X) / 2, 0, 0))
    ring = F.boolean('union', F.boolean('difference', ring3, big), F.boolean('intersection', ring63, big))
    yaw = F.boolean('intersection', yaw3, trimesh.creation.icosphere(subdivisions=6, radius=F.YAW_BAND_R))
    core = F.boolean('union', F.boolean('union', ring, yaw), fins)
    print('ring %.1f mm3 (x to %.2f; stub bore kept), yaw member %.1f mm3 (band r %.2f), core %.1f mm3'
          % (ring.volume, ring.bounds[1][0], yaw.volume, F.YAW_BAND_R, core.volume))
    # the stub bore is still there: section at x -25
    s = ring.section(plane_origin=(-25, 0, 0), plane_normal=(1, 0, 0))
    p, _ = s.to_2D(to_2D=np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0], [0, 0, 0, 1]], float))
    holes = [len(q.interiors) for q in p.polygons_full]
    print('stub section at x -25: area %.1f mm2, holes %s (the M3 bore)' % (p.area, holes))
    for z in (4.45, 4.0, 2.0):
        print('  ring to yaw member at z %+.2f: %.2f mm' % (z, F.gap(ring, yaw, z)))

    # --- checks against the master's eye: oak front as cut, oak plate, cup, pitch seat, back plate, saddle ----------
    fixed = {'oak front': F.load(os.path.join(HW, 'print/eye_wood/build/oak_front_native.stl')),
             'oak plate': F.load(os.path.join(SPLIT, 'eye_back_wood.stl')),
             'cup': F.load(os.path.join(SPLIT, 'eye_back_cup.stl')),
             'pitch seat': F.load(os.path.join(SPLIT, 'eye_pitch_seat.stl')),
             'back plate': F.load(os.path.join(SPLIT, 'ref_back_plate.stl')),
             'saddle': F.load(os.path.join(SPLIT, 'ref_saddle.stl'))}
    for n in ('servo_pitch', 'horn_pitch', 'servo_yaw', 'servo_upper', 'servo_lower'):
        fixed[n] = W('world', n)              # v63's drives: the layout the oak was cut for
    print('at rest, overlap mm3:')
    for n, f in fixed.items():
        print('  %-11s ring %.2f  yaw %.2f' % (n, F.overlap(ring, f), F.overlap(yaw, f)))
    eye = F.load(os.path.join(HERE, 'build/eyeball_native.stl'))
    worst = {}
    X = lambda a: F.rot([1, 0, 0], a); Y = lambda a: F.rot([0, 1, 0], a)
    for P in np.linspace(-25, 25, 7):
        for Yw in np.linspace(-30, 30, 7):
            for name, m, T in (('ring', ring, X(P)), ('yaw', yaw, X(P) @ Y(Yw)), ('eyeball', eye, X(P) @ Y(Yw))):
                mm = m.copy(); mm.apply_transform(T)
                for on, o in fixed.items():
                    if on.startswith('servo') or on == 'horn_pitch':
                        continue
                    v = F.overlap(mm, o)
                    if v > worst.get((name, on), (-1,))[0]:
                        worst[(name, on)] = (v, P, Yw)
    bad = {k: v for k, v in worst.items() if v[0] > 0.005}
    print('gaze sweep, pitch +-25 x yaw +-30 (49 poses): %s' % ('no overlap with the oak, plate, cup, seat, back plate or saddle'
                                                              if not bad else bad))
    core_p = F.pose(core, [('x', 180)])
    core_p.export(os.path.join(PARTS, 'core_pip.stl'))
    ring.export(os.path.join(OUT, 'ring_native.stl')); core.export(os.path.join(OUT, 'core_native.stl'))
    print('wrote core_pip %s' % core_p.extents.round(2).tolist())


if __name__ == '__main__':
    main()
