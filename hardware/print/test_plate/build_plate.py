"""The second test plate's flat pieces: the star and both moons in pockets on one plaque, and two
loose star rings either side of the plaque's star size.

    ~/.local/share/crown-cad/bin/python -I hardware/print/test_plate/build_plate.py

The plaque is the master's front-plate layout (master/tools/crest_layout.py, run here with the
dials below), so its pockets are the master's to the number.  What each piece is for, and what
to read off it, is in README.md.
"""
import json
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.join(HERE, '..', 'master')
sys.path.insert(0, os.path.join(MASTER, 'tools'))

from crest_geom import grow   # noqa: E402

from build123d import (BuildLine, BuildPart, BuildSketch, Box, Locations, Mode, Plane, Polyline,  # noqa: E402
                       export_stl, extrude, make_face)

TRACES = os.path.expanduser('~/Downloads/ThirdEye_v6_STL/claude_code/stones/traces.json')
MESH = os.path.join(MASTER, 'ref', 'eye_front_frame_v63.mesh.json')

STAR_SCALE = 1.10            # the plaque's star; the rings bracket it
RINGS = ((1.07, 1), (1.13, 3))   # (scale, notches on the ring's tab)
HORN_GREEN = 1.0             # the green moon's pocket reaches this far past each horn tip
DIALS = {'CREST_STAR_SCALE': STAR_SCALE, 'CREST_HORN_MOON_GREEN': HORN_GREEN,
         'CREST_SCREW_LAND': -50}   # the eye's four screws ignored: they no longer fit, README
FLOOR = 1.2                  # plaque left under the deepest pocket (the star's)
RING_WALL, RING_LIP, RING_BACK = 1.6, 1.2, 1.0   # as the v12 bezels, but a 1.0 floor
STAR_DEPTH = 3.57            # 0.35 of 10.2, as the master's
TAB = (10.0, 6.0)            # the ring's label tab: wide, and how far past the wall


def face(pts):
    with BuildSketch() as sk:
        with BuildLine():
            Polyline(*[tuple(map(float, p)) for p in pts], close=True)
        make_face()
    return sk.sketch


def at(pts, z):
    with BuildSketch(Plane.XY.offset(z)) as sk:
        with BuildLine():
            Polyline(*[tuple(map(float, p)) for p in pts], close=True)
        make_face()
    return sk.sketch


def plaque(layout):
    depth = max(p['depth'] for p in layout['parts'])
    t = round(depth + FLOOR, 2)
    with BuildPart() as bp:
        with BuildSketch():
            with BuildLine():
                Polyline(*[tuple(p) for p in layout['outline']], close=True)
            make_face()
        extrude(amount=t)
        for p in layout['parts']:
            with BuildSketch(Plane.XY.offset(t)):
                with BuildLine():
                    Polyline(*[tuple(q) for q in p['pocket']], close=True)
                make_face()
            extrude(amount=-p['depth'], mode=Mode.SUBTRACT)
    return bp.part, t


def star_pocket(scale):
    """The master's star pocket at another scale, as photographed: tip up, no turn."""
    T = json.load(open(TRACES))
    stone = grow(np.array(T['star']['loop'], float) * scale, 0.0, n=360, close=0.8)
    stone = stone - 0.5 * (stone.min(0) + stone.max(0))
    return grow(stone * 1.02, 0.6, n=360)


def ring(scale, notches):
    pk = star_pocket(scale)
    out = grow(pk, RING_WALL, n=360)
    ap = grow(pk, -RING_LIP, n=360)
    h = RING_BACK + STAR_DEPTH
    bottom = out[np.abs(out[:, 0]) < 0.6]
    y_valley = float(bottom[bottom[:, 1] < 0][:, 1].max())   # the outline's notch between the lower tips
    y_end = float(out[:, 1].min()) - TAB[1]
    with BuildPart() as bp:
        with BuildSketch():
            with BuildLine():
                Polyline(*[tuple(p) for p in out], close=True)
            make_face()
        extrude(amount=h)
        with BuildSketch(Plane.XY.offset(h)):
            with BuildLine():
                Polyline(*[tuple(p) for p in pk], close=True)
            make_face()
        extrude(amount=-(h - RING_BACK), mode=Mode.SUBTRACT)
        with BuildSketch():
            with BuildLine():
                Polyline(*[tuple(p) for p in ap], close=True)
            make_face()
        extrude(amount=RING_BACK, mode=Mode.SUBTRACT)
        y0, y1 = y_end, y_valley - 0.8
        with Locations((0.0, 0.5 * (y0 + y1), 0.5 * RING_BACK)):
            Box(TAB[0], y1 - y0, RING_BACK)
        pitch = 2.4
        for k in range(notches):
            x = (k - 0.5 * (notches - 1)) * pitch
            with Locations((x, y_end + 1.25, 0.5 * RING_BACK)):
                Box(1.0, 2.5, RING_BACK + 0.2, mode=Mode.SUBTRACT)
    return bp.part, pk, out


def main():
    os.makedirs(os.path.join(HERE, 'stl'), exist_ok=True)
    lay_json = os.path.join(HERE, 'crest_test.json')
    env = dict(os.environ, **{k: str(v) for k, v in DIALS.items()})
    run = subprocess.run([sys.executable, '-I', os.path.join(MASTER, 'tools', 'crest_layout.py'), TRACES, MESH,
                          lay_json, os.path.join(HERE, 'crest_test.png')], env=env, capture_output=True, text=True)
    print(run.stdout.rstrip())
    if run.returncode:
        raise SystemExit(run.stderr)
    layout = json.load(open(lay_json))
    part, t = plaque(layout)
    path = os.path.join(HERE, 'stl', 'stone_plaque.stl')
    export_stl(part, path, tolerance=0.01, angular_tolerance=0.1)
    bb = part.bounding_box()
    print('stone_plaque  %.1f x %.1f x %.2f, %.2f cm3; pockets %s deep' % (
        bb.size.X, bb.size.Y, bb.size.Z, part.volume / 1000,
        ', '.join('%s %.2f' % (p['name'], p['depth']) for p in layout['parts'])))
    for scale, notches in RINGS:
        part, pk, out = ring(scale, notches)
        name = 'star_ring_%d' % round(scale * 100)
        export_stl(part, os.path.join(HERE, 'stl', name + '.stl'), tolerance=0.01, angular_tolerance=0.1)
        bb = part.bounding_box()
        print('%s  star x %.2f, pocket %.2f x %.2f, %d notch%s; %.1f x %.1f x %.2f, %.2f cm3' % (
            name, scale, np.ptp(pk[:, 0]), np.ptp(pk[:, 1]), notches, '' if notches == 1 else 'es',
            bb.size.X, bb.size.Y, bb.size.Z, part.volume / 1000))


if __name__ == '__main__':
    main()
