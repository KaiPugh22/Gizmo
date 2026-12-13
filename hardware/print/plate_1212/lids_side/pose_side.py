"""Pose both eyelids "on their side" for printing (Kai, 2026-12-12). STEP in, posed STL out. Why: README.md.

    ~/.local/share/crown-cad/bin/python -I pose_side.py
reads  ../../eye_dome_for_friends/{upper,lower}_lid.step   (true solids, in the dome-up pose of ../../lids_1210)
writes upper_lid_side.stl, lower_lid_side.stl              (z min 0, min corner at 0,0,0, no pads)
       pose_side.json                                      (the turn from the dome-up pose, every candidate measured, the choice)
"""
import os, json, struct, numpy as np
from build123d import import_step
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.TopAbs import TopAbs_REVERSED
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Sphere, GeomAbs_Plane

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', '..', 'eye_dome_for_friends', '%s.step')
LIN, ANG = 0.01, 0.1          # tessellation: 0.01 mm chord, 0.1 rad
FACES = ['outer', 'inner', 'lead', 'trail', 'clip']
# Ring features, as angles round the pivot axis in the dome-up frame (deg from +Y toward +Z), read off the STEP
# (README.md, "Clips"): upper ear C opens at 276, joins the shell at 70-120; lower sleeve slot at 282, back at 102.
RINGS = {'upper_lid': {'C ring arm roots (most bent)': [70, 120], 'C ring arm middles': [15, 175]},
         'lower_lid': {'sleeve back (most bent)': [102], 'sleeve arm middles': [12, 192]}}
BED_TURN = 90.0               # last turn about z: pivot axis along bed Y, so the seam ('back') goes to one end tip
# Support blockers over the clip bores (README.md, "Support"): dome-up x ranges of the ears/sleeve, outer clip radius,
# bore radius, and the opening angle (deg from +Y toward +Z, dome-up frame). On the opening side the box stops at the
# bore edge, so plate support can still rise under the jaw tip (review 2026-12-12, README.md "Jaw tips").
EARS = {'upper_lid': ([(-0.2, 2.3), (50.5, 53.4)], 5.2, 3.85, 276.0),
        'lower_lid': ([(-0.2, 13.8), (58.3, 62.8)], 4.6, 2.55, 282.0)}
OVR = dict(enable_support='1', support_type='normal(auto)', support_style='snug', support_on_build_plate_only='1',
           support_threshold_angle='25', support_top_z_distance='0.24', support_interface_top_layers='3',
           support_interface_spacing='0.2', support_interface_pattern='rectilinear', support_object_xy_distance='0.5',
           brim_type='outer_only', brim_width='5', brim_object_gap='0', seam_position='back')


def tessellate(path):
    s = import_step(path)
    BRepMesh_IncrementalMesh(s.wrapped, LIN, False, ANG, True)
    tris, tags, info = [], [], []
    for i, f in enumerate(s.faces()):
        loc = TopLoc_Location(); T = BRep_Tool.Triangulation_s(f.wrapped, loc); tr = loc.Transformation()
        P = np.array([T.Node(k + 1).Transformed(tr).Coord() for k in range(T.NbNodes())])
        F = np.array([T.Triangle(k + 1).Get() for k in range(T.NbTriangles())]) - 1
        if f.wrapped.Orientation() == TopAbs_REVERSED: F = F[:, ::-1]
        tris.append(P[F]); tags += [i] * len(F)
        a = BRepAdaptor_Surface(f.wrapped)
        if a.GetType() == GeomAbs_Sphere:
            info.append(('sphere', a.Sphere().Radius(), np.array(a.Sphere().Location().Coord())))
        elif a.GetType() == GeomAbs_Plane and f.area > 80:      # the two lune edges, through the pivot axis
            info.append(('lead' if a.Plane().Axis().Direction().Coord()[1] > 0 else 'trail', 0, None))
        else:
            info.append(('clip', 0, None))
    rr = sorted(r for k, r, _ in info if k == 'sphere')
    C = [c for k, r, c in info if k == 'sphere'][0]
    cls = np.array([('outer' if r == rr[-1] else 'inner') if k == 'sphere' else k for k, r, _ in info])[np.array(tags)]
    return dict(V=np.concatenate(tris), cls=cls, C=C, Ro=rr[-1], Ri=rr[0], solid_volume=s.volume)


def rot(axis, deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return {'x': np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), 'y': np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
            'z': np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]


def posed(L, a, tau=0.0, bed_turn=0.0):
    """Turn a deg about the pivot axis (x, through the sphere centre), tilt the axis tau deg (about y), then turn
    bed_turn about z; z min to 0."""
    R = rot('z', bed_turn) @ rot('y', tau) @ rot('x', a)
    V = (L['V'] - L['C']) @ R.T
    return V - np.array([0, 0, V[..., 2].min()]), R


def raster(V, h):
    """Lowest material z and the triangle that owns it, per h x h cell (z-buffer from below)."""
    P = V.reshape(-1, 3); lo = P[:, :2].min(0) - h; hi = P[:, :2].max(0) + h
    nx, ny = int((hi[0] - lo[0]) / h) + 1, int((hi[1] - lo[1]) / h) + 1
    zlow = np.full((nx, ny), np.inf); idx = np.full((nx, ny), -1)
    for t, (a, b, c) in enumerate(V):
        x0, y0 = np.minimum(np.minimum(a, b), c)[:2]; x1, y1 = np.maximum(np.maximum(a, b), c)[:2]
        i0, i1 = int(np.ceil((x0 - lo[0]) / h)), int(np.floor((x1 - lo[0]) / h))
        j0, j1 = int(np.ceil((y0 - lo[1]) / h)), int(np.floor((y1 - lo[1]) / h))
        if i1 < i0 or j1 < j0: continue
        I, J = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1), indexing='ij')
        px, py = lo[0] + I * h, lo[1] + J * h
        d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-12: continue
        l1 = ((b[0] - px) * (c[1] - py) - (c[0] - px) * (b[1] - py)) / d
        l2 = ((c[0] - px) * (a[1] - py) - (a[0] - px) * (c[1] - py)) / d; l3 = 1 - l1 - l2
        m = (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
        if not m.any(): continue
        z = (l1 * a[2] + l2 * b[2] + l3 * c[2])[m]; Ii, Jj = I[m], J[m]
        k = z < zlow[Ii, Jj]; zlow[Ii[k], Jj[k]] = z[k]; idx[Ii[k], Jj[k]] = t
    return zlow, idx, lo


def hull(pts):
    pts = sorted(set(map(tuple, np.round(pts, 4))))
    if len(pts) < 3: return np.array(pts)
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1])


def measure(L, a, tau=0.0, h=0.1, threshold=30.0):
    V, R = posed(L, a, tau); cls = L['cls']
    N = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); A = np.linalg.norm(N, axis=1) / 2; N = N / (2 * A[:, None] + 1e-30)
    up = V[:, :, 2].max(1) > 0.05                                         # not lying on the bed
    d50 = (N[:, 2] < -np.sin(np.radians(50))) & up                       # facing down, more than 50 deg from vertical
    dthr = (N[:, 2] < -np.cos(np.radians(threshold))) & up               # what Orca supports at this threshold
    o = dict(rot_about_pivot_deg=round(float(a), 2), axis_tilt_deg=float(tau), height_mm=round(float(V[..., 2].max()), 2))
    o['down_over_50deg_from_vertical_mm2'] = {k: round(float(A[d50 & (cls == k)].sum()), 1) for k in FACES}
    zlow, idx, lo = raster(V, h); first = np.isfinite(zlow) & (zlow <= 0.2); ci = cls[np.maximum(idx, 0)]
    o['first_layer_mm2'] = round(float(first.sum() * h * h), 1)
    o['first_layer_by_face_mm2'] = {k: round(float((first & (ci == k)).sum() * h * h), 1) for k in FACES if (first & (ci == k)).any()}
    sup = np.isfinite(zlow) & (zlow > 0.2) & dthr[np.maximum(idx, 0)] & (idx >= 0)   # build plate only: lowest surface
    o['support_threshold_deg'] = threshold
    o['support_volume_mm3_est'] = round(float(zlow[sup].sum() * h * h))
    o['support_footprint_by_face_mm2'] = {k: round(float((sup & (ci == k)).sum() * h * h), 1) for k in FACES}
    o['support_max_height_mm'] = round(float(zlow[sup].max()), 1) if sup.any() else 0.0
    I, J = np.nonzero(first); H = hull(np.c_[lo[0] + I * h, lo[1] + J * h])
    v6 = np.einsum('ij,ij->i', V[:, 0], np.cross(V[:, 1], V[:, 2])); com = (v6[:, None] * V.sum(1)).sum(0) / (4 * v6.sum())
    w, m = 0.0, -99.0
    if len(H) >= 3:
        w, m = 1e9, 1e9
        for k in range(len(H)):
            e = H[(k + 1) % len(H)] - H[k]; nn = np.array([-e[1], e[0]]) / np.linalg.norm(e)
            w = min(w, float(((H - H[k]) @ nn).max())); m = min(m, float((com[:2] - H[k]) @ nn))
    o['footprint_min_width_mm'] = round(w, 1); o['height_over_footprint_width'] = round(o['height_mm'] / max(w, 0.1), 1)
    o['com_height_mm'] = round(float(com[2]), 1)
    o['com_inside_footprint_by_mm'] = round(m, 1)                        # negative: the centre of mass is outside
    ax = R @ np.array([1.0, 0, 0]); o['pivot_axis_elevation_deg'] = round(float(np.degrees(np.arcsin(min(1, abs(ax[2]))))), 1)
    return o, V, R


def clip_angles(name, R):
    """Angle between the hoop (bending) direction of each ring feature and the layer plane: 0 = along the layer
    lines (strong), 90 = across them (weak)."""
    out = {}
    for k, ths in RINGS[name].items():
        out[k] = [round(float(np.degrees(np.arcsin(min(1, abs((R @ np.array([0, -np.sin(np.radians(t)), np.cos(np.radians(t))]))[2]))))))
                  for t in ths]
    return out


def edge_elev(L, R, k):
    P = L['V'][L['cls'] == k].reshape(-1, 3) - L['C']; P = P[np.abs(P[:, 0]) < 3]
    d = (R @ P.mean(0)); return round(float(np.degrees(np.arcsin(d[2] / np.linalg.norm(d)))), 1)


def write_stl(path, V, header):
    N = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); N /= np.linalg.norm(N, axis=1)[:, None]
    rec = np.zeros(len(V), np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])); rec['n'] = N; rec['v'] = V
    with open(path, 'wb') as f:
        f.write(header.ljust(80, b' ')[:80]); f.write(struct.pack('<I', len(V))); f.write(rec.tobytes())


def check_mesh(V):
    """closed, one shell, consistent winding, no zero-area triangles; float32 as written."""
    V = V.astype(np.float32).astype(float)
    u, inv = np.unique(V.reshape(-1, 3), axis=0, return_inverse=True); F = inv.reshape(-1, 3)
    D = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    ue, cnt = np.unique(np.sort(D, 1), axis=0, return_counts=True); ud, cd = np.unique(D, axis=0, return_counts=True)
    A = np.linalg.norm(np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]), axis=1) / 2
    par = np.arange(len(u))                                                   # shells by union-find over shared vertices
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for a, b in np.concatenate([F[:, [0, 1]], F[:, [1, 2]]]):
        ra, rb = find(a), find(b)
        if ra != rb: par[ra] = rb
    shells = len({find(i) for i in range(len(u))})
    vol = np.einsum('ij,ij->i', V[:, 0], np.cross(V[:, 1], V[:, 2])).sum() / 6
    return dict(triangles=int(len(V)), edges_not_shared_by_two=int((cnt != 2).sum()), directed_edges_repeated=int((cd > 1).sum()),
                shells=shells, zero_area_triangles=int((A < 1e-6).sum()), min_triangle_area_mm2=float(A.min()),
                volume_mm3=round(float(vol), 1), bbox_min=np.round(V.reshape(-1, 3).min(0), 4).tolist(),
                bbox_max=np.round(V.reshape(-1, 3).max(0), 3).tolist())


if __name__ == '__main__':
    report = {'source': 'eye_dome_for_friends/<lid>.step (Eye Mechanism Small v66 lids, dome-up pose of lids_1210)',
              'frame': 'turns are about the pivot axis (x of the dome-up STEP, through the sphere centre), then the axis '
                       'tilt about y, then a turn about z on the bed; R maps dome-up coordinates to print coordinates',
              'lids': {}}
    blockers = {}
    for n in ['upper_lid', 'lower_lid']:
        L = tessellate(SRC % n)
        # The chosen pose: trailing edge down until its outer corner and both ear clips touch the bed together.
        # The trailing edge sits 62 (upper) / 76 (lower) deg above horizontal in the dome-up pose; the clip ring's
        # lowest radius is 5.2 (upper C ring) / 4.6 (lower sleeve collars).
        trail0 = edge_elev(L, np.eye(3), 'trail'); r_clip = {'upper_lid': 5.2, 'lower_lid': 4.6}[n]
        e_down = float(np.degrees(np.arcsin(r_clip / L['Ro'])))
        a_pick = -(trail0 + e_down)
        lead0 = edge_elev(L, np.eye(3), 'lead')
        cands = {
            'dome_up_today (lids_1210, reference)': (0.0, 0.0),
            'a_trail_edge_down_tripod (CHOSEN)': (a_pick, 0.0),
            'a_trail_edge_down_lune_level (ears in the air)': (-(trail0 + (180 - trail0 - lead0) / 2 - 0) + 0.0, 0.0),
            'a_trail_edge_down_steep_40deg': (-(trail0 + 40.0), 0.0),
            'b_lash_edge_down_tripod': (lead0 + e_down, 0.0),
            'c_axis_vertical_on_plain_ear': (0.0, 90.0),
            'c_axis_vertical_on_crank_end': (0.0, -90.0),
            'e_axis_tilted_30_lune_sideways': (-90.0, 30.0),
            'e_axis_tilted_45_lune_sideways': (-90.0, 45.0),
        }
        if n == 'lower_lid':      # the lower lid's crank is at the -x end, the upper's at +x
            cands['c_axis_vertical_on_plain_ear'], cands['c_axis_vertical_on_crank_end'] = (0.0, -90.0), (0.0, 90.0)
        for a in range(-180, 180, 15):
            cands['d_sweep_about_pivot_%+04d' % a] = (float(a), 0.0)
        res = {}
        for k, (a, tau) in cands.items():
            o, V, R = measure(L, a, tau, h=0.1 if 'sweep' not in k else 0.2)
            o['clip_hoop_vs_layers_deg'] = clip_angles(n, R)
            if abs(tau) < 1e-9:
                o['trail_edge_elevation_deg'] = edge_elev(L, R, 'trail'); o['lash_edge_elevation_deg'] = edge_elev(L, R, 'lead')
            res[k] = o
            print('%-10s %-48s H %5.1f first %5.1f sup %5d out50 %6.1f in50 %6.1f clip %s' % (
                n, k, o['height_mm'], o['first_layer_mm2'], o['support_volume_mm3_est'],
                o['down_over_50deg_from_vertical_mm2']['outer'], o['down_over_50deg_from_vertical_mm2']['inner'], o['clip_hoop_vs_layers_deg']))
        # the chosen pose, finer threshold check, written out
        Vb, R = posed(L, a_pick, 0.0, BED_TURN)
        Vb = Vb - Vb.reshape(-1, 3).min(0)
        Vb = np.round(Vb, 6) + 0.0                     # weld: no -0.0 or 1e-15 strays beside the exact 0 corner
        path = os.path.join(HERE, n + '_side.stl')
        write_stl(path, Vb, b'%s on its side, plate_1212/lids_side/pose_side.py' % n.encode())
        chk = check_mesh(Vb); chk['solid_volume_mm3'] = round(L['solid_volume'], 1)
        report['lids'][n] = dict(
            chosen='a_trail_edge_down_tripod (CHOSEN)',
            rotation_about_pivot_deg=round(a_pick, 3), trail_edge_below_horizontal_deg=round(e_down, 3),
            bed_turn_about_z_deg=BED_TURN,
            R_domeup_to_print=np.round(R, 6).tolist(),
            translate_after_R_from_sphere_centre=np.round(-(((L['V'].reshape(-1, 3) - L['C']) @ R.T).min(0)), 4).tolist(),
            sphere_centre_in_dome_up=np.round(L['C'], 4).tolist(), sphere_radii=[L['Ri'], L['Ro']],
            stl=os.path.basename(path), mesh_check=chk, candidates=res)
        t = -(((L['V'].reshape(-1, 3) - L['C']) @ R.T).min(0)); ears, ring, bore, op = EARS[n]
        side = np.sign((R @ [0, np.cos(np.radians(op)), np.sin(np.radians(op))])[0])
        boxes = []
        for x0, x1 in ears:
            y = sorted([(R @ [x0 - L['C'][0], 0, 0])[1] + t[1], (R @ [x1 - L['C'][0], 0, 0])[1] + t[1]])
            bx = [t[0] - ring - 0.5, t[0] + ring + 0.5]; bx[1 if side > 0 else 0] = t[0] + bore * side
            boxes.append([round(float(v), 2) for v in (bx[0], bx[1], y[0], y[1], t[2] - 1.0, t[2] + ring + 0.5)])
        blockers[n + '_side'] = boxes
        print(n, 'chosen a = %.3f' % a_pick, chk)
    report['support_blockers'] = dict(boxes=blockers, note='[x0, x1, y0, y1, z0, z1] in each STL; on the C opening side each box '
                                      'stops at the bore edge so the jaw tip gets plate support (README.md, "Review fix")')
    json.dump(report, open(os.path.join(HERE, 'pose_side.json'), 'w'), indent=1)
    json.dump({'what': 'per-part slicer settings for the two lids on their side (plate_1212/lids_side, README.md)',
               'process': '0.12 mm layers, 0.2 first layer, the bed-grip profile (cradle_pink_1211/profiles/process_overnight_0.12_grip.json)',
               'place': 'as the STLs sit: no turn, no flip on the plate (pivot axis along bed Y; seam_position back relies on it)',
               'POS_hint': {'upper_lid_side': [0, 0], 'lower_lid_side': [60, 0]},
               'keep_out_mm': 'part bounding box plus 6 mm on every side (5 mm brim at the three bed spots, support stays inside the box +2 mm)',
               'OVR': {k + '_side': dict(OVR) for k in ['upper_lid', 'lower_lid']},
               'BLOCKERS': blockers,
               'BLOCKERS_note': 'boxes [x0, x1, y0, y1, z0, z1] in each STL\'s own coordinates (min corner 0), the BLOCKERS key of '
                                'build_plate_blockers.py; they keep support out of the clip bores; on the opening side each box stops at the bore edge so the jaw tip gets support'},
              open(os.path.join(HERE, 'settings.json'), 'w'), indent=1)
