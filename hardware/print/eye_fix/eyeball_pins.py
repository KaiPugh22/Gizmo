"""The eyeball's glue-pin fit, redone (Kai, 2026-12-08: the pins wouldn't go in). Why: README.md, "The eyeball".

    <python with trimesh, manifold3d, shapely, networkx> -I eyeball_pins.py

Starts from the v3 eyeball (eye repo c2/v2/world/eyeball.stl). Writes build/c2/print/parts/eyeball.stl (rim down) and
eyeball_pin_1..6.stl (flat, inner face down), the native-frame meshes in build/, and prints the checks.
Tab-local frame: x radial, y tangential, z along the eye axis; each tab is turned to TAB_AZ about z.
"""
import os
import numpy as np, trimesh
from shapely.geometry import Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
E = os.path.expanduser('~/Downloads/ThirdEye_v6_STL/c2')
OUT = os.path.join(HERE, 'build'); PARTS = os.path.join(OUT, 'c2/print/parts')

TAB_AZ = (70.0, 110.0, 250.0, 290.0)
RIM_Z, R_EYE, BOSS_SPHERE_R = 4.5, 20.0, 19.7
OLD_SOCKET = (17.35, 18.65, 2.05, 7.5)            # x0, x1, y half, ceiling z: filled solid, up to the r 20 sphere
BOSS = (16.5, 3.0, 8.1)                            # inner face (was 16.8), y half, top z; clipped by the r 19.7 sphere
SOCKET = (17.35, 18.32, 2.05, 6.5)                 # new socket: x0, x1, y half, ceiling z (2.0 deep from the rim)
LEAD_IN = 0.3                                      # 45 deg lead-in round the socket mouth at the rim
# the stepped pin: wide in the yaw slot (1.40 x 4.30, unchanged), narrow in the socket
PIN_X0 = 17.42                                     # inner face, on the bed when it prints
PIN_SLOT = (-3.0, 4.2, 1.16, 2.06)                 # z0, z1, thickness (0.20 + 8 x 0.12), y half
PIN_SOCK = (4.2, 6.3, 0.80, 1.95)                  # z0, z1, thickness (0.20 + 5 x 0.12), y half
PIN_CHAMFER = 0.3
N_PINS = 6                                         # four and two spares


def boolean(op, a, b):
    return getattr(trimesh.boolean, op)([a, b], engine='manifold', check_volume=False)


def overlap(a, b):
    i = boolean('intersection', a, b)
    return 0.0 if i.is_empty else i.volume


def box(x0, x1, y0, y1, z0, z1):
    b = trimesh.creation.box(extents=(x1 - x0, y1 - y0, z1 - z0))
    b.apply_translation(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    return b


def rz(m, deg):
    m = m.copy(); m.apply_transform(trimesh.transformations.rotation_matrix(np.radians(deg), [0, 0, 1])); return m


def sphere(r):
    return trimesh.creation.icosphere(subdivisions=7, radius=r)


def lead_in():
    """A frustum: the socket mouth opened LEAD_IN at 45 deg, from 0.1 under the rim to LEAD_IN over it."""
    x0, x1, yh, _ = SOCKET
    pts = []
    for z, g in ((RIM_Z - 0.1, LEAD_IN + 0.1), (RIM_Z + LEAD_IN, 0.0)):
        pts += [(x0 - g, -yh - g, z), (x1 + g, -yh - g, z), (x1 + g, yh + g, z), (x0 - g, yh + g, z)]
    return trimesh.convex.convex_hull(np.array(pts))


def chamfered(z0, z1, yh, cut_lo, cut_hi):
    """The pin's plan in (z, y), corners cut 45 deg at the ends asked for."""
    c = PIN_CHAMFER
    pts = []
    pts += [(z0 + c, -yh), (z1 - c, -yh)] if cut_hi or cut_lo else []
    lo = [(z0, -yh + c), (z0 + c, -yh)] if cut_lo else [(z0, -yh)]
    hi = [(z1 - c, -yh), (z1, -yh + c)] if cut_hi else [(z1, -yh)]
    hi2 = [(z1, yh - c), (z1 - c, yh)] if cut_hi else [(z1, yh)]
    lo2 = [(z0 + c, yh), (z0, yh - c)] if cut_lo else [(z0, yh)]
    return Polygon(lo + hi + hi2 + lo2)


def pin_print():
    """The pin as it prints: X along the pin (its z), Y across (its y), Z up from the inner face (its x - PIN_X0)."""
    s0, s1, st, sy = PIN_SLOT
    k0, k1, kt, ky = PIN_SOCK
    lower = chamfered(s0, s1, sy, True, False).union(chamfered(k0, k1, ky, False, True))   # both widths, 0..0.80
    upper = chamfered(s0, s1, sy, True, False)                                             # the slot part, 0.80..1.16
    a = trimesh.creation.extrude_polygon(lower, kt)
    b = trimesh.creation.extrude_polygon(upper, st - kt); b.apply_translation((0, 0, kt))
    return boolean('union', a, b)


def pin_world(az):
    """The same pin in place, in the eye's native frame."""
    p = pin_print()
    v = p.vertices.copy()
    loc = np.column_stack([v[:, 2] + PIN_X0, v[:, 1], v[:, 0]])      # (x radial, y, z) = (Z + X0, Y, X)
    m = trimesh.Trimesh(loc, p.faces[:, ::-1])                         # the axis swap mirrors: flip the winding
    return rz(m, az)


def main():
    os.makedirs(PARTS, exist_ok=True)
    eye0 = trimesh.load(os.path.join(E, 'v2/world/eyeball.stl'))
    eye = eye0
    outer = sphere(R_EYE)
    for az in TAB_AZ:
        x0, x1, yh, zc = OLD_SOCKET
        eye = boolean('union', eye, rz(boolean('intersection', box(x0, x1, -yh, yh, RIM_Z, zc + 0.1), outer), az))
        bx, by, bz = BOSS
        eye = boolean('union', eye, rz(boolean('intersection', box(bx, R_EYE, -by, by, RIM_Z, bz), sphere(BOSS_SPHERE_R)), az))
    for az in TAB_AZ:
        x0, x1, yh, zc = SOCKET
        eye = boolean('difference', eye, rz(box(x0, x1, -yh, yh, RIM_Z - 0.1, zc), az))
        eye = boolean('difference', eye, rz(lead_in(), az))
    print('eyeball: %.1f -> %.1f mm3; sockets %.2f x %.2f, %.1f deep, lead-in %.1f'
          % (eye0.volume, eye.volume, SOCKET[1] - SOCKET[0], 2 * SOCKET[2], SOCKET[3] - RIM_Z, LEAD_IN))

    # --- checks ------------------------------------------------------------------------------------------
    W = lambda n: trimesh.load(os.path.join(E, 'v2/world', n + '.stl'))
    yaw_v3 = W('yaw_member'); yaw_new = trimesh.load(os.path.join(OUT, 'yaw_member_native.stl'))
    ring_new = trimesh.load(os.path.join(OUT, 'ring_native.stl'))
    print('outside the r 20 sphere: %.3f mm3 (the outer surface is unchanged, the old windows are closed)'
          % boolean('difference', eye, sphere(R_EYE + 0.01)).volume)
    for az in TAB_AZ:
        pw = pin_world(az)
        pts, _ = trimesh.sample.sample_surface_even(pw, 4000, seed=1)
        dq = lambda m: -trimesh.proximity.ProximityQuery(m).signed_distance(pts)
        de, dy = dq(eye), dq(yaw_v3)
        sock = pts[:, 2] > RIM_Z + LEAD_IN + 0.05
        slot = pts[:, 2] < RIM_Z - 0.3
        print('pin at %3.0f: overlap eyeball %.3f, v3 yaw %.3f, new yaw %.3f mm3; nearest eyeball in the socket %.3f, '
              'v3 yaw in the slot %.3f' % (az, overlap(pw, eye), overlap(pw, yaw_v3), overlap(pw, yaw_new),
                                            de[sock].min(), dy[slot].min()))
    # the socket's thinnest walls: sample the new socket's faces, distance to the eyeball's outside
    x0, x1, yh, zc = SOCKET
    s = rz(box(x0, x1, -yh, yh, RIM_Z + LEAD_IN, zc), TAB_AZ[0])
    sp, _ = trimesh.sample.sample_surface_even(s, 6000, seed=2)
    out_face = np.abs(np.hypot(sp[:, 0], sp[:, 1]) - x1) < 0.02
    rs = np.linalg.norm(sp[out_face], axis=1)
    print('socket outer wall to the r 20 sphere (radial, 70 deg): min %.2f mm (at the ceiling corner)' % (R_EYE - rs.max()))
    print('eyeball (with boss) against the new yaw member %.3f, new ring %.3f mm3'
          % (overlap(eye, yaw_new), overlap(eye, ring_new)))

    # --- write ----------------------------------------------------------------------------------------------
    e = eye.copy(); e.apply_translation(-e.bounds[0]); e.export(os.path.join(PARTS, 'eyeball.stl'))
    eye.export(os.path.join(OUT, 'eyeball_native.stl'))
    p = pin_print()
    for i in range(N_PINS):
        p.export(os.path.join(PARTS, 'eyeball_pin_%d.stl' % (i + 1)))
    print('wrote eyeball %s (rim down) and %d pins %s, %.1f mm3 each'
          % (e.extents.round(2).tolist(), N_PINS, p.extents.round(2).tolist(), p.volume))


if __name__ == '__main__':
    main()
