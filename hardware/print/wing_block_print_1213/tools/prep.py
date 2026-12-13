"""Pose the wing blocks (block, block_L) for printing in PLA, check them, place support blockers, write the parts json.

Kai, 2026-12-13: "can you add the the back caps of the wing spread servo? Add that to the print plate as well."
and "the oak back, but I have it so it's printable instead". Read as the wing block (README.md here, "Reading").
Nothing in the design is changed: the posed STL is the design STL turned over (front face down) and moved to the
origin. Run:  ~/.local/share/crown-cad/bin/python -I tools/prep.py
"""
import sys, os, json, hashlib, datetime
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HW = os.path.dirname(os.path.dirname(HERE))
WINGS = os.path.join(HW, 'cad', 'wings')
sys.path.insert(0, WINGS)
import wings as w                                  # feature positions only (no build); about 3 s

dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
HAND_WORK = ['snap the brim off; deburr the bed-face edges, the servo pocket mouth and the groove edges (the first '
             'layer lips into the pocket\'s 0.5 side clearance and the groove\'s 0.3)',
             'pull the support out of the servo pocket (one patch at the lead-slot end, bed to the pocket floor)',
             'run a 1.6 drill down both tab pilots to 6.0 (printed 1.6 holes come out under size; the M2 x 8 self-taps '
             'into the PLA); drive the M2 gently, the +y pilot has 1.7 of wall to the end face',
             'M3 holes (Ø3.4 drawn): no drilling; check an M3 passes all four, clean with a 3.0 drill only if one binds',
             'countersinks: printed as drawn (90 deg, Ø6.3); the column pair is stepped by the layers on the top face, '
             'the arm pair has the first-layer lip on the bed face: trim it so the heads sit flush',
             'servo seat: the pocket floor is mostly bridged and may sag up to about 0.3, the servo\'s whole clearance '
             'under it: check the tabs sit flat on the face; if the servo bottoms, scrape or sand the floor',
             'no heat-set inserts in the block: its holes are all clearance or M2 pilots (the arm\'s inserts are in the '
             'sector, the column nuts in the cap)']
TEST_SLICE = ('scratch test slice, both blocks alone, OrcaSlicer 2.4.1 CLI, profiles_a1 machine + process_a1_0.20_grip + '
              'filament_a1_pla_grip, these overrides and blockers: 1 h 19 m 43 s, 22.54 g for the pair (1 h 13 m model '
              'time); check_plate.py OK (no ironing, G29, Textured PEI, flow cap 21); support extrusion only inside the '
              'two servo pockets (z 0.2-15.8); without the blockers Orca also fills the follower-head groove '
              '(z 0.2-0.8)')
MARGIN = 0.6                                       # blocker margin round each hole
THRESH = 25.0                                      # the supported parts' support_threshold_angle on plate_1212


def read(p):
    b = open(p, 'rb').read()
    n = int.from_bytes(b[80:84], 'little')
    assert len(b) == 84 + 50 * n, p
    return np.frombuffer(b, dt, count=n, offset=84)['v'].astype(np.float64)


def write(p, T, header):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)
    a = np.zeros(len(T), dt)
    a['n'], a['v'] = n, T
    with open(p, 'wb') as f:
        f.write(header.encode()[:80].ljust(80, b' '))
        f.write(np.uint32(len(T)).tobytes())
        f.write(a.tobytes())


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def health(T):
    fin = bool(np.isfinite(T).all())
    V, inv = np.unique(np.round(T.reshape(-1, 3), 5), axis=0, return_inverse=True)
    F = inv.reshape(-1, 3)
    E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    _, c = np.unique(E, axis=0, return_counts=True)
    cr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    degen = int((np.linalg.norm(cr, axis=1) < 1e-12).sum())
    vol = float(np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6)
    flat = T[..., 2].max(1) < 0.02
    bed = float(0.5 * np.linalg.norm(cr[flat], axis=1).sum())
    lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
    return dict(tris=len(T), finite=fin, closed=bool((c == 2).all()), bad_edges=int((c != 2).sum()), degenerate=degen,
                zmin=round(float(lo[2]), 4), volume_mm3=round(vol, 1), bed_face_mm2=round(bed, 1),
                size=[round(float(x), 2) for x in hi - lo])


# The print pose: turned over about x, so the block's front face (the servo tabs' face, z 20 as made) is on the bed
# and the back cap (the boss floor, z 0 as made) is the top.
ROT = np.diag([1.0, -1.0, -1.0])


def pose(T):
    P = T @ ROT.T
    lo = P.reshape(-1, 3).min(0)
    return P - lo, lo


def features(left):
    """The holes and the pocket in the making frame (z 0 = boss floor, z 20 = front face), x mirrored for _L."""
    zb = -w.BLOCK_BOSS
    S = w.SERVO
    px0, py0, px1, py1 = w.servo_pocket_rect()
    depth = S['tab_z'] + 0.3
    f = {}
    f['servo_pocket'] = ('box', (px0, px1, py0, py1, w.BLOCK_TOP - depth + zb, w.BLOCK_TOP + zb))
    for i, p in enumerate(w.servo_tab_holes(w.spread_servo_mat())):
        f['tab_pilot_%d' % (i + 1)] = ('cyl', (p[0], p[1], 0.8, w.BLOCK_TOP - 6.0 + zb, w.BLOCK_TOP + zb))
    for i, (x, y) in enumerate(w.COLUMNS):         # countersunk from the back, through the 6 plate
        f['column_hole_%d' % (i + 1)] = ('cyl', (x, y, w.CSK_D / 2, w.BLOCK_THIN + zb, w.BLOCK_TOP + zb))
    for i, (x, y) in enumerate(w.ARM_SCREWS):      # countersunk from the front, through the 6 plate
        f['arm_hole_%d' % (i + 1)] = ('cyl', (x, y, w.CSK_D / 2, w.BLOCK_THIN + zb, w.BLOCK_TOP + zb))
    hb = w.head_relief().bounding_box()
    f['head_relief_groove'] = ('box', (hb.min.X, hb.max.X, hb.min.Y, hb.max.Y, max(hb.min.Z + zb, 0), min(hb.max.Z + zb, 20)))
    if left:
        for k, (kind, a) in f.items():
            if kind == 'box':
                f[k] = (kind, (-a[1], -a[0]) + tuple(a[2:]))
            else:
                f[k] = (kind, (-a[0],) + tuple(a[1:]))
    return f


def feature_box(kind, a, lo):
    """Axis box of a feature in the posed frame."""
    if kind == 'box':
        c = np.array([[x, y, z] for x in a[0:2] for y in a[2:4] for z in a[4:6]], float)
    else:
        x, y, r, z0, z1 = a
        c = np.array([[x + sx * r, y + sy * r, z] for sx in (-1, 1) for sy in (-1, 1) for z in (z0, z1)], float)
    c = c @ ROT.T - lo
    return c.min(0), c.max(0)


def overhangs(T, thresh):
    """Down-facing triangles off the bed steeper than thresh deg from horizontal (the ones a slicer would support)."""
    cr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    a = np.linalg.norm(cr, axis=1)
    nz = cr[:, 2] / np.maximum(a, 1e-30)
    zc = T[..., 2].mean(1)
    m = (nz < -np.cos(np.radians(thresh))) & (zc > 0.05)
    return m, 0.5 * a, zc


def inside(pts, b0, b1, tol=1e-6):
    return np.all((pts >= b0 - tol) & (pts <= b1 + tol), axis=-1)


def bed_loops(T):
    """Boundary loops of the bed face (z 0): their count and bounding boxes, to see whether any bed-face opening
    breaks the outline (an outer brim would run into it)."""
    flat = T[..., 2].max(1) < 0.02
    B = T[flat][..., :2]
    V, inv = np.unique(np.round(B.reshape(-1, 2), 5), axis=0, return_inverse=True)
    F = inv.reshape(-1, 3)
    E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    key = np.sort(E, 1)
    u, idx, c = np.unique(key, axis=0, return_index=True, return_counts=True)
    bnd = E[idx[c == 1]]
    nxt = {int(a): int(b) for a, b in bnd}
    loops, seen = [], set()
    for s in list(nxt):
        if s in seen:
            continue
        L, v = [], s
        while v not in seen:
            seen.add(v); L.append(v); v = nxt[v]
        P = V[L]
        area = 0.5 * float(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]))
        loops.append(dict(n=len(L), signed_area=round(area, 1), bb=[round(float(x), 2) for x in (*P.min(0), *P.max(0))]))
    return sorted(loops, key=lambda d: -abs(d['signed_area']))


def main():
    rows, report = [], {}
    for name, src, left in (('block_R', 'stl/block.stl', False), ('block_L', 'stl/left/block_L.stl', True)):
        sp = os.path.join(WINGS, src)
        stp = sp.replace('/stl/', '/step/').replace('.stl', '.step')
        T0 = read(sp)
        h0 = health(T0)
        assert h0['finite'] and h0['closed'] and h0['degenerate'] == 0, (name, h0)
        assert h0['tris'] < 30000, (name, h0['tris'])  # under 30k: no simplification needed
        T, lo = pose(T0)
        out = os.path.join(HERE, 'parts', name + '.stl')
        write(out, T.astype(np.float32), 'wing %s, PLA print pose: front face down (from %s)' % (name, src))
        T = read(out)                                # what the slicer will see (float32)
        h = health(T)
        assert h['finite'] and h['closed'] and h['zmin'] == 0, (name, h)
        assert abs(h['volume_mm3'] - h0['volume_mm3']) < 0.5, (h['volume_mm3'], h0['volume_mm3'])
        F = features(left)
        boxes = {k: feature_box(kind, a, lo) for k, (kind, a) in F.items()}
        # support blockers: every hole and the groove, never the servo pocket
        blockers, bl_names = [], []
        for k, (b0, b1) in boxes.items():
            if k == 'servo_pocket':
                continue
            b0 = b0 - MARGIN; b1 = b1 + MARGIN
            b0[2] = -0.2 if b0[2] < MARGIN + 0.01 else b0[2]
            blockers.append([round(float(v), 2) for v in (b0[0], b1[0], b0[1], b1[1], b0[2], b1[2])])
            bl_names.append(k)
        pk0, pk1 = boxes['servo_pocket']
        for k, b in zip(bl_names, blockers):           # no blocker reaches into the pocket's ceiling
            over = [max(0, min(b[1], pk1[0]) - max(b[0], pk0[0])), max(0, min(b[3], pk1[1]) - max(b[2], pk0[1]))]
            assert over[0] * over[1] == 0, (name, k, b, pk0, pk1)
        # overhangs at the plate's threshold and at 45 deg
        res = {}
        for th in (THRESH, 45.0):
            m, area, zc = overhangs(T, th)
            cen = T[m].mean(1)
            in_pocket = inside(cen, pk0 - [0.01, 0.01, 0], pk1 + [0.01, 0.01, 0.05]) & (np.abs(zc[m] - pk1[2]) < 0.05)
            in_bl = np.zeros(len(cen), bool)
            for b in blockers:
                in_bl |= inside(cen, np.array(b[0::2]), np.array(b[1::2]))
            res['%g' % th] = dict(total_mm2=round(float(area[m].sum()), 1),
                                  pocket_ceiling_mm2=round(float(area[m][in_pocket].sum()), 1),
                                  under_blockers_mm2=round(float(area[m][in_bl & ~in_pocket].sum()), 1),
                                  elsewhere_mm2=round(float(area[m][~in_bl & ~in_pocket].sum()), 1),
                                  elsewhere_z=sorted(set(round(float(z), 2) for z in zc[m][~in_bl & ~in_pocket]))[:20])
        loops = bed_loops(T)
        pb = {k: [round(float(v), 2) for v in (*b0, *b1)] for k, (b0, b1) in boxes.items()}
        report[name] = dict(overhangs=res, bed_loops=loops, features_posed=pb)
        st = os.stat(sp)
        ovr = dict(brim_type='outer_only', brim_width='5', brim_object_gap='0',
                   enable_support='1', support_type='normal(auto)', support_style='snug',
                   support_on_build_plate_only='1', support_threshold_angle='25',
                   support_top_z_distance='0.2', support_bottom_z_distance='0.2',
                   support_interface_top_layers='3', support_interface_spacing='0.2',
                   support_interface_pattern='rectilinear', support_object_xy_distance='0.5',
                   wall_loops='4', sparse_infill_density='40%', sparse_infill_pattern='gyroid',
                   ironing_type='no ironing', seam_position='back')
        sz = h['size']
        rows.append(dict(
            name=name, file=name + '.stl', src='hardware/cad/wings/' + src, design_step='hardware/cad/wings/' +
            os.path.relpath(stp, WINGS), md5=md5(out), design_src_md5=md5(sp), design_step_md5=md5(stp),
            design_src_mtime=datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec='seconds'),
            design_step_mtime=datetime.datetime.fromtimestamp(os.stat(stp).st_mtime).isoformat(timespec='seconds'),
            qty=1, spare=1, tier='1 (spare: tier 2, if it fits)', footprint_xy=sz[:2],
            footprint_with_orca_brim_xy=[round(sz[0] + 10, 2), round(sz[1] + 10, 2)], height=sz[2], tris=h['tris'],
            health={k: h[k] for k in ('finite', 'closed', 'bad_edges', 'degenerate', 'zmin', 'volume_mm3', 'bed_face_mm2')},
            pose='turned over about x (x, y, z) -> (x, -y, -z), then moved to the origin: the front face (servo '
                 'tabs, arm countersinks, tab pilots) on the bed, the back cap (the boss floor) on top',
            ovr=ovr,
            blockers=blockers, blocker_names=bl_names,
            support_note='supports only inside the servo pocket, from the bed up to its ceiling (the pocket\'s floor as '
                         'designed, %.1f up, %.1f x %.1f); every hole and the follower-head groove is under a blocker' % (
                             pk1[2], pk1[0] - pk0[0], pk1[1] - pk0[1]),
            layer_height='0.20 (process_a1_0.20_grip, functional)',
            hand_work=HAND_WORK,
            test_slice=TEST_SLICE,
            note='PLA instead of the oak block (Kai 2026-12-13). Design unchanged: the posed STL is the design STL '
                 'turned over. Hand work in README.md'))
        print(name, json.dumps(h), '\n  overhangs', json.dumps(res), '\n  bed loops', json.dumps(loops))
    json.dump(rows, open(os.path.join(HERE, 'wing_block_parts.json'), 'w'), indent=1)
    json.dump(report, open(os.path.join(HERE, 'tools', 'prep_report.json'), 'w'), indent=1)
    print('wrote wing_block_parts.json and tools/prep_report.json')


if __name__ == '__main__':
    main()
