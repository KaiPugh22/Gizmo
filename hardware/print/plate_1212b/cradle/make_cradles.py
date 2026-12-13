"""Pink stone cradle, two variants for the 2026-12-12 plate. Why each number: README.md (this folder).

    CAD=~/.local/share/crown-cad/bin/python; VIZ=~/.local/share/crown-gaze-venv/bin/python
    $CAD -I make_cradles.py build    # STLs (light ones here, full-detail ones in $SCRATCH)
    $CAD -I make_cradles.py check    # check.json
    $VIZ -I make_cradles.py png      # cradle_holes.png

The cradle comes from the print generator, ../../../cad/master/tools/stone_cups_print.py, read and run here with
LED_BORE_D overridden (its own top level, which writes ../../stones/stl, is skipped). Neither it nor its seats file
(../../stones/stone_seats_print.json) is edited.
"""
import ast, json, math, os, struct, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PRINT = os.path.dirname(os.path.dirname(HERE))
GEN = os.path.join(PRINT, '..', 'cad', 'master', 'tools', 'stone_cups_print.py')
SEATS = os.path.join(PRINT, 'stones', 'stone_seats_print.json')
OLD = os.path.join(PRINT, 'crown_bits_1209', 'build', 'c2', 'print', 'parts', 'cradle_pink.stl')   # the one printed
SCRATCH = os.environ.get('SCRATCH', '/private/tmp/claude-501/s/983004606397/scratchpad/plate1212/cradle')

LED_BORE_NEW = 5.2       # variant A and B: the LED bore, 5.0 before
SEAT_EASE = 0.15         # variant B: seat collar and the lower jaw faces moved out this much
EQUATOR = 13.6 / 2       # variant B: full easing up to the pink stone's half thickness over the floor...
JAW_TOP = 13.2           # ...tapering to none at the jaws' top, so the jaw tips (what holds the stone) stay put
DOT = (5.0, 0.0, 0.75, 0.4)   # variant B's mark: x, y, radius, depth, in the spigot's back face
LIGHT_TOL = 0.0045       # mm, Douglas-Peucker on every outline before building (the light STLs)
Z_FLOOR = 6.3            # seat floor in the print pose (ARM_T + CUP_FLOOR - 0.2)
VARIANTS = {'cradle_pink_led52': dict(seat=False, dot=False), 'cradle_pink_led52_seat': dict(seat=True, dot=True)}


# ---------------------------------------------------------------------------------------------- plan geometry
def seg_dist(p, loop):
    a = loop; ab = np.roll(loop, -1, 0) - a; d = p[:, None, :] - a[None]
    t = np.clip((d * ab[None]).sum(2) / np.maximum((ab * ab).sum(1), 1e-12)[None], 0, 1)
    return np.linalg.norm(d - t[:, :, None] * ab[None], axis=2).min(1)


def inside(loop, p):
    x, y = p[:, :1], p[:, 1:2]
    x0, y0 = loop[None, :, 0], loop[None, :, 1]
    x1, y1 = np.roll(loop[:, 0], -1)[None], np.roll(loop[:, 1], -1)[None]
    with np.errstate(divide='ignore', invalid='ignore'):
        c = ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0) + x0)
    return c.sum(1) % 2 == 1


def depth_in(loop, p):
    """Signed distance into the loop (positive inside)."""
    s = seg_dist(p, loop)
    return np.where(inside(loop, p), s, -s)


def vertex_normals(loop):
    """Outward unit bisector normals of an anticlockwise loop, and the miter factor 1/cos(half turn)."""
    t_in = loop - np.roll(loop, 1, 0); t_out = np.roll(loop, -1, 0) - loop
    n_in = np.stack([t_in[:, 1], -t_in[:, 0]], 1); n_in /= np.linalg.norm(n_in, axis=1)[:, None]
    n_out = np.stack([t_out[:, 1], -t_out[:, 0]], 1); n_out /= np.linalg.norm(n_out, axis=1)[:, None]
    b = n_in + n_out; b /= np.linalg.norm(b, axis=1)[:, None]
    return b, 1.0 / np.maximum((b * n_out).sum(1), 0.3)


def offset_out(loop, d):
    b, k = vertex_normals(loop)
    return loop + b * (d * k)[:, None]


def ease_slab(loop, seat, e):
    """Move a jaw slab's inner face (inside the seat) out by e along the seat's normal; the outer wall
    (1.6 outside the seat) stays; the radial ends between them blend, monotone, so nothing folds."""
    if e <= 0:
        return loop
    d = depth_in(seat, loop)
    w = np.clip((d + 0.3) / 0.3, 0.0, 1.0)            # 0 at 0.3 outside the seat, 1 at the seat line and in
    # normal at the nearest point of the seat, blended between its two vertex bisectors
    a = seat; ab = np.roll(seat, -1, 0) - a
    dd = loop[:, None, :] - a[None]
    t = np.clip((dd * ab[None]).sum(2) / (ab * ab).sum(1)[None], 0, 1)
    dist = np.linalg.norm(dd - t[:, :, None] * ab[None], axis=2)
    j = dist.argmin(1); tj = t[np.arange(len(loop)), j]
    b, _ = vertex_normals(seat)
    n = b[j] * (1 - tj)[:, None] + b[(j + 1) % len(seat)] * tj[:, None]
    n /= np.linalg.norm(n, axis=1)[:, None]
    return loop + n * (e * w)[:, None]


def jaw_ease(zm):
    """Variant B's easing at a height zm over the seat floor."""
    return SEAT_EASE * float(np.clip((JAW_TOP - zm) / (JAW_TOP - EQUATOR), 0.0, 1.0))


def dp(loop, eps):
    """Douglas-Peucker on a closed loop: every dropped point is within eps of the kept outline."""
    n = len(loop)
    far = int(np.argmax(np.linalg.norm(loop - loop[0], axis=1)))
    keep = np.zeros(n, bool); keep[0] = keep[far] = True
    stack = [(0, far), (far, n)]
    while stack:
        i, j = stack.pop()
        if j - i < 2:
            continue
        a, b = loop[i], loop[j % n]
        idx = np.arange(i + 1, j); p = loop[idx]
        ab = b - a; L = float(ab @ ab)
        t = np.clip(((p - a) @ ab) / L, 0, 1) if L > 0 else np.zeros(len(p))
        dist = np.linalg.norm(p - (a + t[:, None] * ab), axis=1)
        k = int(dist.argmax())
        if dist[k] > eps:
            keep[idx[k]] = True
            stack += [(i, idx[k]), (idx[k], j)]
    return loop[keep]


def crossings(p):
    a, b = p, np.roll(p, -1, 0); n = len(p); hits = 0
    for i in range(n):
        j = np.arange(i + 2, n if i > 0 else n - 1)
        if not len(j):
            continue
        c, d = a[j], b[j]
        o = lambda p1, p2, q: np.sign((p2[0] - p1[0]) * (q[:, 1] - p1[1]) - (p2[1] - p1[1]) * (q[:, 0] - p1[0]))
        o3 = np.sign((d[:, 0] - c[:, 0]) * (a[i][1] - c[:, 1]) - (d[:, 1] - c[:, 1]) * (a[i][0] - c[:, 0]))
        o4 = np.sign((d[:, 0] - c[:, 0]) * (b[i][1] - c[:, 1]) - (d[:, 1] - c[:, 1]) * (b[i][0] - c[:, 0]))
        hits += int(np.count_nonzero((o(a[i], b[i], c) * o(a[i], b[i], d) < 0) & (o3 * o4 < 0)))
    return hits


def pink_seat(variant, light):
    s = json.load(open(SEATS))['stones']['pink']
    seat0 = np.array(s['seat'], float)
    rep = {}
    seat = offset_out(seat0, SEAT_EASE) if variant['seat'] else seat0
    if variant['seat']:
        g = seg_dist(seat0, seat)
        rep['seat_eased_by'] = [round(float(g.min()), 4), round(float(g.max()), 4)]
    prongs, moved = [], []
    for pr in s['prongs']:
        loop = np.array(pr['loop'], float)
        if variant['seat']:
            e = jaw_ease(0.5 * (pr['z0'] + pr['z1']))
            new = ease_slab(loop, seat0, e)
            moved.append((round(0.5 * (pr['z0'] + pr['z1']), 3), round(e, 4)))
            loop = new
        prongs.append(dict(pr, loop=loop))
    out = np.array(s['outer'], float)
    if light:
        seat, out = dp(seat, LIGHT_TOL), dp(out, LIGHT_TOL)
        prongs = [dict(p, loop=dp(p['loop'], LIGHT_TOL)) for p in prongs]
    bad = [i for i, p in enumerate(prongs) if crossings(p['loop'])] + (['seat'] if crossings(seat) else [])
    assert not bad, ('self-crossing loops', bad)
    rep['jaw_ease_by_slab_mid_z'] = moved
    return dict(s, seat=seat.tolist(), outer=out.tolist(), prongs=[dict(p, loop=p['loop'].tolist()) for p in prongs]), rep


# ---------------------------------------------------------------------------------------------- build
def generator():
    """stone_cups_print.py's constants and functions, without its top level (which reads argv and writes STLs)."""
    tree = ast.parse(open(GEN).read())
    keep = []
    last_def = max(i for i, n in enumerate(tree.body) if isinstance(n, ast.FunctionDef))
    for n in tree.body[:last_def + 1]:
        if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef)):
            keep.append(n)
        elif isinstance(n, ast.Assign) and 'sys.argv' not in ast.unparse(n):
            keep.append(n)
    ns = {'__name__': 'stone_cups_print'}
    exec(compile(ast.Module(body=keep, type_ignores=[]), GEN, 'exec'), ns)
    return ns


def build():
    from build123d import Compound, Cylinder, Pos, Align, export_stl
    os.makedirs(SCRATCH, exist_ok=True)
    G = generator()
    assert G['LED_BORE_D'] == 5.0 and abs(G['z_floor'] - 0.2 - Z_FLOOR) < 1e-9
    G['LED_BORE_D'] = LED_BORE_NEW
    report = {}
    for name, v in VARIANTS.items():
        for light in (False, True):
            seat, rep = pink_seat(v, light)
            base, slabs = G['cradle'](seat)
            if v['dot']:
                x, y, r, dep = DOT
                base -= Pos(x, y, -1) * Cylinder(r, dep + 1, align=(Align.CENTER, Align.CENTER, Align.MIN))
            assert base.is_valid and len(base.solids()) == 1
            path = os.path.join(HERE if light else SCRATCH, name + ('.stl' if light else '_full.stl'))
            if light:   # curved faces to 0.005, same as the outlines
                export_stl(Compound(children=[base] + slabs), path, tolerance=LIGHT_TOL, angular_tolerance=0.04)
            else:
                export_stl(Compound(children=[base] + slabs), path, tolerance=0.0005, angular_tolerance=0.05)
            report[name + ('' if light else '_full')] = dict(rep, base_volume=round(base.volume, 3), slabs=len(slabs))
            print(name, 'light' if light else 'full', 'base vol %.3f' % base.volume, len(slabs), 'slabs', path)
    json.dump(report, open(os.path.join(SCRATCH, 'build_report.json'), 'w'), indent=1)


# ---------------------------------------------------------------------------------------------- mesh checks
def read_stl(p):
    b = open(p, 'rb').read()
    n = struct.unpack('<I', b[80:84])[0]
    if len(b) == 84 + 50 * n:
        dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
        return np.frombuffer(b, dt, count=n, offset=84)['v'].astype(float)
    v = [list(map(float, l.split()[1:4])) for l in b.decode().splitlines() if l.strip().startswith('vertex')]
    return np.array(v, float).reshape(-1, 3, 3)


def weld(T):
    v, inv = np.unique(T.reshape(-1, 3), axis=0, return_inverse=True)
    return v, inv.reshape(-1, 3)


def health(T):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    v, f = weld(T)
    area = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    e = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    und = np.sort(e, 1)
    _, cnt = np.unique(und, axis=0, return_counts=True)
    _, dcnt = np.unique(e, axis=0, return_counts=True)
    n = len(v)
    g = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n))
    ncomp, lab = connected_components(g, directed=False)
    tri_lab = lab[f[:, 0]]
    vol = np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])) / 6.0
    shell_vol = np.bincount(tri_lab, vol, minlength=ncomp)
    return dict(triangles=int(len(T)), finite=bool(np.isfinite(T).all()), shells=int(ncomp),
                every_edge_used_twice=bool((cnt == 2).all()), consistent_orientation=bool((dcnt == 1).all()),
                negative_shells=int((shell_vol <= 0).sum()),
                min_triangle_area=float(area.min()), zero_area_triangles=int((area < 1e-9).sum()),
                volume_sum_of_shells=round(float(vol.sum()), 3),
                bbox_min=np.round(T.reshape(-1, 3).min(0), 4).tolist(),
                bbox_max=np.round(T.reshape(-1, 3).max(0), 4).tolist(),
                size=np.round(np.ptp(T.reshape(-1, 3), 0), 3).tolist()), tri_lab


def sample(T, n, seed):
    rng = np.random.default_rng(seed)
    area = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1)
    i = rng.choice(len(T), n, p=area / area.sum())
    r1, r2 = rng.random(n), rng.random(n)
    s = np.sqrt(r1)
    return T[i, 0] * (1 - s)[:, None] + T[i, 1] * (s * (1 - r2))[:, None] + T[i, 2] * (s * r2)[:, None]


def pt_tri_dist(p, a, b, c):
    """Distance from points p to triangles abc (broadcast), Ericson's closest-point regions."""
    dot = lambda x, y: (x * y).sum(-1)
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = dot(ab, ap), dot(ac, ap)
    bp = p - b; d3, d4 = dot(ab, bp), dot(ac, bp)
    cp = p - c; d5, d6 = dot(ab, cp), dot(ac, cp)
    vc = d1 * d4 - d3 * d2; vb = d5 * d2 - d1 * d6; va = d3 * d6 - d5 * d4
    with np.errstate(divide='ignore', invalid='ignore'):
        q_ab = a + ab * (d1 / (d1 - d3))[..., None]
        q_ac = a + ac * (d2 / (d2 - d6))[..., None]
        q_bc = b + (c - b) * ((d4 - d3) / ((d4 - d3) + (d5 - d6)))[..., None]
        den = 1.0 / (va + vb + vc)
        q_in = a + ab * (vb * den)[..., None] + ac * (vc * den)[..., None]
    conds = [(d1 <= 0) & (d2 <= 0), (d3 >= 0) & (d4 <= d3), (vc <= 0) & (d1 >= 0) & (d3 <= 0),
             (d6 >= 0) & (d5 <= d6), (vb <= 0) & (d2 >= 0) & (d6 <= 0), (va <= 0) & (d4 - d3 >= 0) & (d5 - d6 >= 0)]
    q = q_in
    for cnd, val in reversed(list(zip(conds, [a + 0 * p, b + 0 * p, q_ab, c + 0 * p, q_ac, q_bc]))):
        q = np.where(cnd[..., None], val, q)
    return np.linalg.norm(p - q, axis=-1)


def dist_to_mesh(P, T, chunk=64):
    """Exact unsigned distance from each point to the triangle soup T."""
    from scipy.spatial import cKDTree
    ub = cKDTree(T.reshape(-1, 3)).query(P)[0]                  # nearest vertex: an upper bound
    lo, hi = T.min(1), T.max(1)
    order = np.lexsort((P[:, 0], np.round(P[:, 1] / 1.5), np.round(P[:, 2] / 1.5)))
    out = np.empty(len(P))
    for s in range(0, len(P), chunk):
        ids = order[s:s + chunk]; p = P[ids]; u = ub[ids].max()
        m = np.all((lo <= p.max(0) + u) & (hi >= p.min(0) - u), axis=1)
        t = T[m]
        out[ids] = pt_tri_dist(p[:, None], t[None, :, 0], t[None, :, 1], t[None, :, 2]).min(1)
    return out


def section_h(T, z):
    """Segments where the plane z cuts the triangles."""
    d = T[:, :, 2] - z
    m = (d.min(1) < 0) & (d.max(1) > 0)
    segs = []
    for t, dd in zip(T[m], d[m]):
        pts = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            if (dd[i] < 0) != (dd[j] < 0):
                f = dd[i] / (dd[i] - dd[j]); pts.append(t[i] + f * (t[j] - t[i]))
        segs.append(pts[:2])
    return np.array(segs)[:, :, :2]


def dense(segs, step=0.01):
    out = []
    for a, b in segs:
        k = max(2, int(np.linalg.norm(b - a) / step) + 1)
        out.append(a + np.linspace(0, 1, k)[:, None] * (b - a))
    return np.vstack(out)


def holes_at(T, z):
    pts = dense(section_h(T, z))
    r = np.linalg.norm(pts, axis=1)
    bore = pts[r < 3.2]
    rb = np.linalg.norm(bore, axis=1)
    ins = [pts[np.linalg.norm(pts - (0, sy), axis=1) < 2.6] for sy in (6.8, -6.8)]
    rr = [np.linalg.norm(q - (0, sy), axis=1) for q, sy in zip(ins, (6.8, -6.8))]
    wall = [float(np.min(np.linalg.norm(bore[:, None] - q[None], axis=2))) for q in ins]
    return dict(z=z, bore_dia_min=round(2 * float(rb.min()), 3), bore_dia_max=round(2 * float(rb.max()), 3),
                insert_dia_min=[round(2 * float(x.min()), 3) for x in rr],
                insert_dia_max=[round(2 * float(x.max()), 3) for x in rr],
                wall_bore_to_insert=[round(w, 3) for w in wall])


def where(P, seat0):
    """Which changed region a point is in: bore, dot, seat (stone side of the cup above the floor) or elsewhere."""
    r = np.linalg.norm(P[:, :2], axis=1)
    bore = (r < 2.75) & (P[:, 2] <= Z_FLOOR + 0.02)
    dot = (np.linalg.norm(P[:, :2] - DOT[:2], axis=1) < DOT[2] + 0.1) & (P[:, 2] <= DOT[3] + 0.02)
    seat = (P[:, 2] >= Z_FLOOR - 0.02) & (depth_in(seat0, P[:, :2]) > -0.3)
    return bore, dot, seat


def check():
    from scipy.spatial import cKDTree  # noqa: F401
    s = json.load(open(SEATS))['stones']['pink']
    seat0 = np.array(s['seat'], float)
    old = read_stl(OLD)
    res = dict(old=dict(file=os.path.relpath(OLD, HERE)))
    res['old'].update(health(old)[0])
    res['old']['holes'] = [holes_at(old, z) for z in (1.0, 3.0, 5.0)]
    N = 20000
    for name, v in VARIANTS.items():
        new = read_stl(os.path.join(HERE, name + '.stl'))
        full = read_stl(os.path.join(SCRATCH, name + '_full.stl'))
        r = dict(file=name + '.stl')
        r.update(health(new)[0])
        r['full_detail'] = {k: health(full)[0][k] for k in ('triangles', 'volume_sum_of_shells', 'every_edge_used_twice', 'finite')}
        # lightening: full-detail against light, both ways
        a, b = sample(full, N, 1), sample(new, N, 2)
        r['lightening_max_deviation'] = round(float(max(dist_to_mesh(a, new).max(), dist_to_mesh(b, full).max())), 5)
        # against the printed mesh, both ways
        po, pn = sample(old, N, 3), sample(new, N, 4)
        do, dn = dist_to_mesh(po, new), dist_to_mesh(pn, old)
        P, D = np.vstack([po, pn]), np.concatenate([do, dn])
        bore, dot, seat = where(P, seat0)
        changed = bore | (dot if v['dot'] else False) | (seat if v['seat'] else False)
        r['vs_printed'] = dict(
            samples=2 * N, max_anywhere=round(float(D.max()), 4),
            max_outside_changed_regions=round(float(D[~changed].max()), 4),
            changed_regions=['bore'] + (['seat'] if v['seat'] else []) + (['dot'] if v['dot'] else []),
            max_in_bore=round(float(D[bore].max()), 4),
            max_in_seat=round(float(D[seat].max()), 4),
            max_in_seat_clear_of_bore_rim=round(float(D[seat & (np.linalg.norm(P[:, :2], axis=1) > 3.0)].max()), 4),
            max_in_dot=round(float(D[dot].max()), 4) if dot.any() else None,
            points_over_0p02_outside_changed=int((D[~changed] > 0.02).sum()))
        r['holes'] = [holes_at(new, z) for z in (1.0, 3.0, 5.0)]
        r['volume_change_vs_printed'] = round(r['volume_sum_of_shells'] - res['old']['volume_sum_of_shells'], 3)
        res[name] = r
        print(name, json.dumps({k: r[k] for k in ('triangles', 'lightening_max_deviation', 'vs_printed', 'volume_change_vs_printed')}))
    res['expected_bore_volume_change'] = round(math.pi * ((LED_BORE_NEW / 2) ** 2 - 2.5 ** 2) * Z_FLOOR, 3)
    rep = os.path.join(SCRATCH, 'build_report.json')
    if os.path.exists(rep):
        b = json.load(open(rep))
        res['seat_easing'] = dict(collar_seat_offset_min_max=b['cradle_pink_led52_seat']['seat_eased_by'],
                                  jaw_inner_face_out_by_slab_mid_z=b['cradle_pink_led52_seat']['jaw_ease_by_slab_mid_z'][:49],
                                  base_volume=dict((k, b[k]['base_volume']) for k in b))
    # B's jaws against the stone's traced outline: how far each slab's inner face reaches into it (+ = into the stone)
    stone = np.array(s['stone'], float)
    eased, _ = pink_seat(VARIANTS['cradle_pink_led52_seat'], False)
    rows = []
    for k in range(0, 49, 4):
        o, n = np.array(s['prongs'][k]['loop']), np.array(eased['prongs'][k]['loop'])
        rows.append(dict(z_over_floor=round(0.5 * (s['prongs'][k]['z0'] + s['prongs'][k]['z1']), 2),
                         printed=round(float(depth_in(stone, o).max()), 3), B=round(float(depth_in(stone, n).max()), 3)))
    res['B_jaw_face_into_stone_outline'] = rows
    res['B_collar_clearance_to_stone'] = dict(printed=round(float(seg_dist(stone, seat0).min()), 3),
                                              B=round(float(seg_dist(stone, np.array(eased['seat'])).min()), 3))
    json.dump(res, open(os.path.join(HERE, 'check.json'), 'w'), indent=1)


# ---------------------------------------------------------------------------------------------- picture
def raster(T, lab, origin, udir, u_rng, z_rng, px=0.02):
    """Filled vertical section: plane through `origin` along `udir` (unit, horizontal), shells ORed."""
    us = np.arange(u_rng[0], u_rng[1], px); zs = np.arange(z_rng[0], z_rng[1], px)
    img = np.zeros((len(zs), len(us)), bool)
    A, B, C = T[:, 0, :2], T[:, 1, :2], T[:, 2, :2]
    for k, u in enumerate(us):
        q = np.array(origin) + u * np.array(udir)
        cr = lambda p0, p1: (p1[:, 0] - p0[:, 0]) * (q[1] - p0[:, 1]) - (p1[:, 1] - p0[:, 1]) * (q[0] - p0[:, 0])
        w0, w1, w2 = cr(B, C), cr(C, A), cr(A, B)
        hit = ((w0 > 0) & (w1 > 0) & (w2 > 0)) | ((w0 < 0) & (w1 < 0) & (w2 < 0))
        if not hit.any():
            continue
        s = w0[hit] + w1[hit] + w2[hit]
        z = (w0[hit] * T[hit, 0, 2] + w1[hit] * T[hit, 1, 2] + w2[hit] * T[hit, 2, 2]) / s
        sh = lab[hit]
        o = np.lexsort((z, sh)); z, sh = z[o], sh[o]
        start = np.r_[True, sh[1:] != sh[:-1]]
        rank = np.arange(len(z)) - np.maximum.accumulate(np.where(start, np.arange(len(z)), 0))
        acc = np.zeros(len(zs) + 1, int)
        i0 = np.searchsorted(zs, z[rank % 2 == 0]); i1 = np.searchsorted(zs, z[rank % 2 == 1])
        n = min(len(i0), len(i1))
        np.add.at(acc, i0[:n], 1); np.add.at(acc, i1[:n], -1)
        img[:, k] = np.cumsum(acc)[:-1] > 0
    return img, us, zs


def png():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    old = read_stl(OLD); _, lo = health(old)
    meshes = {n: read_stl(os.path.join(HERE, n + '.stl')) for n in VARIANTS}
    labs = {n: health(m)[1] for n, m in meshes.items()}
    d45 = (math.sqrt(0.5), math.sqrt(0.5))
    views = [('cradle_pink_led52', 'A: LED bore 5.2', (0, 0), (0, 1), (-15.5, 15.5), (-0.5, 20)),
             ('cradle_pink_led52_seat', 'B: bore 5.2 + seat eased + dot', (0, 0), (0, 1), (-15.5, 15.5), (-0.5, 20)),
             ('cradle_pink_led52_seat', 'B, through a jaw (45 deg)', (0, 0), d45, (-17, 17), (-0.5, 20)),
             ('cradle_pink_led52_seat', 'B: section y = 0, through the dot', (0, 0), (1, 0), (-15.5, 15.5), (-0.5, 20))]
    zooms = [('cradle_pink_led52', 'A: bore wall, x = 0', (0, 0), (0, 1), (1.6, 3.6), (-0.3, 7.5)),
             ('cradle_pink_led52_seat', 'B: seat collar and floor, x = 0', (0, 0), (0, 1), (11.5, 14.5), (5.5, 9.0)),
             ('cradle_pink_led52_seat', 'B: jaw face, 45 deg (tip unchanged)', (0, 0), d45, (8.5, 13.0), (6, 20)),
             ('cradle_pink_led52_seat', 'B: the dot, y = 0', (0, 0), (1, 0), (3.5, 6.5), (-0.3, 1.5))]
    fig, axs = plt.subplots(2, 4, figsize=(22, 11))
    for ax, (n, title, o, ud, ur, zr) in zip(list(axs[0]) + list(axs[1]), views + zooms):
        a, us, zs = raster(old, lo, o, ud, ur, zr)
        b, _, _ = raster(meshes[n], labs[n], o, ud, ur, zr)
        rgb = np.ones(a.shape + (3,))
        rgb[a & b] = (0.62, 0.64, 0.70)
        rgb[a & ~b] = (0.85, 0.15, 0.15)      # removed
        rgb[~a & b] = (0.15, 0.45, 0.85)      # added
        ax.imshow(rgb, origin='lower', extent=(us[0], us[-1], zs[0], zs[-1]), interpolation='nearest')
        ax.set_title(title, fontsize=10); ax.set_aspect('equal')
        ax.set_xlabel({(0, 1): 'y (mm)', (1, 0): 'x (mm)'}.get(ud, 'along x = y (mm)')); ax.set_ylabel('z (mm), bed at 0')
        ax.text(0.01, 0.99, 'removed: %.2f mm2' % (np.count_nonzero(a & ~b) * 4e-4), transform=ax.transAxes,
                va='top', fontsize=8, color='#a01010')
    fig.suptitle('Pink cradle, old (printed, grey) against new: red = material removed, blue = added. '
                 'Sections through the LED bore; top row whole part, bottom row zoomed.', fontsize=11)
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    fig.savefig(os.path.join(HERE, 'cradle_holes.png'), dpi=110)


if __name__ == '__main__':
    {'build': build, 'check': check, 'png': png}[sys.argv[1]]()
