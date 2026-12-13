"""Own interpreter + material-frame model. Samples the tool centre path of every move (G0/G1 lines, G2/G3 helical arcs,
I/J incremental from the start point) and maps it into the block's own frame (u, v) = position on the ORIGINAL top face
as it sat for the source top setup (u across 0..93.3 from its left edge, v 0..124.5 from its front edge).
   source top    : u = X,        v = Y
   source bottom : u = 93.3 - X, v = Y          (page turn of a 93.3-wide block about the bed Y axis)
   turned top    : u = Y,        v = 124.5 - X  (block rotated so the original front edge is now on the right)
   turned bottom : u = Y,        v = X          (page turn of the 124.5-wide block about the bed Y axis)
Also a control: what the bottom would cut if it had been turned the SAME way as the top."""
import re, math, json, sys
import numpy as np
ROOT = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/band_plate1/'
W, L = 93.3, 124.5

def code_of(line):
    out, i = [], 0
    while i < len(line):
        if line[i] == '(':
            j = line.find(')', i + 1)
            if j < 0: break
            i = j + 1; continue
        out.append(line[i]); i += 1
    return ''.join(out).split(';')[0]

W_RE = re.compile(r'([GXYZIJFSTM])([+-]?\d*\.?\d+)')
def run(path, skip_first=False):
    lines = open(path).read().split('\n')
    if skip_first: lines = lines[1:]
    x = y = z = None; mode = 0; tool = None
    segs = []  # (lineno, tool, rapid, pts Nx3)
    for n, ln in enumerate(lines, 1):
        c = code_of(ln)
        ws = W_RE.findall(c)
        d = {}
        gs = []
        for a, v in ws:
            if a == 'G': gs.append(float(v))
            elif a == 'T': tool = int(float(v))
            else: d[a] = float(v)
        for g in gs:
            if g in (0, 1, 2, 3): mode = int(g)
        if not any(k in d for k in 'XYZ'): continue
        nx, ny, nz = d.get('X', x), d.get('Y', y), d.get('Z', z)
        if x is None or y is None or z is None:
            x, y, z = nx, ny, nz; continue
        if mode in (0, 1):
            ln_ = math.hypot(nx - x, ny - y) + abs(nz - z)
            k = max(2, int(round(ln_, 6) / 0.2) + 2)
            t = np.linspace(0, 1, k)
            pts = np.c_[x + (nx - x) * t, y + (ny - y) * t, z + (nz - z) * t]
        else:
            cx, cy = x + d.get('I', 0.0), y + d.get('J', 0.0)
            r = math.hypot(x - cx, y - cy)
            a0 = math.atan2(y - cy, x - cx); a1 = math.atan2(ny - cy, nx - cx)
            if mode == 3:
                sw = (a1 - a0) % (2 * math.pi)
                if sw < 1e-9: sw = 2 * math.pi
            else:
                sw = -((a0 - a1) % (2 * math.pi))
                if sw > -1e-9: sw = -2 * math.pi
            k = max(8, int(round(abs(sw) * r, 6) / 0.1) + 2)
            t = np.linspace(0, 1, k)
            a = a0 + sw * t
            pts = np.c_[cx + r * np.cos(a), cy + r * np.sin(a), z + (nz - z) * t]
        segs.append((n, tool, mode == 0, pts))
        x, y, z = nx, ny, nz
    return segs

def to_mat(pts, kind):
    X, Y = pts[:, 0], pts[:, 1]
    if kind == 'src_top':  u, v = X, Y
    elif kind == 'src_bot': u, v = W - X, Y
    elif kind == 'trn_top': u, v = Y, L - X
    elif kind == 'trn_bot': u, v = Y, X
    elif kind == 'trn_bot_sameway':  # bottom file turned like the top (X'=124.5-y, Y'=x) then placed after a page turn
        # source bottom machine (xb, yb) -> X' = L - yb, Y' = xb ; material after page turn: u = Y', v = X'
        # here pts are SOURCE bottom points, so compose directly
        u, v = X, L - Y
    return np.c_[u, v, pts[:, 2]]

def grid(segs, kind, res=0.25):
    nu, nv = int((W + 20) / res), int((L + 20) / res)
    g = np.full((nu, nv), np.inf)
    for n, tool, rapid, pts in segs:
        m = to_mat(pts, kind)
        cut = m[m[:, 2] < 0]
        if not len(cut): continue
        iu = np.clip(np.floor(np.round((cut[:, 0] + 10) / res, 6)).astype(int), 0, nu - 1)
        iv = np.clip(np.floor(np.round((cut[:, 1] + 10) / res, 6)).astype(int), 0, nv - 1)
        np.minimum.at(g, (iu, iv), cut[:, 2])
    return g

out = {}
pairs = [('1_TOP', 'top'), ('2a_BOTTOM_faces', 'bot'), ('2b_BOTTOM_star_chart_T2', 'bot'),
         ('2c_BOTTOM_outline_free', 'bot'), ('BOTTOM_all_in_one', 'bot')]
grids = {}
for name, side in pairs:
    s = run(ROOT + 'nc/' + name + '.cnc')
    t = run(ROOT + 'nc_long_side_across/' + name + '_ACROSS.cnc', skip_first=True)
    assert len(s) == len(t), (name, len(s), len(t))
    worst = 0.0; worst_at = None; mism = 0
    for (n1, t1, r1, p1), (n2, t2, r2, p2) in zip(s, t):
        if n1 != n2 or t1 != t2 or r1 != r2 or p1.shape != p2.shape: mism += 1; continue
        a = to_mat(p1, 'src_' + side); b = to_mat(p2, 'trn_' + side)
        dd = np.abs(a - b).max()
        if dd > worst: worst, worst_at = dd, n1
    gs, gt = grid(s, 'src_' + side), grid(t, 'trn_' + side)
    both = np.isfinite(gs) & np.isfinite(gt)
    only = int((np.isfinite(gs) ^ np.isfinite(gt)).sum())
    gd = float(np.abs(gs[both] - gt[both]).max()) if both.any() else 0
    rec = dict(moves=len(s), move_mismatch=mism, worst_point_diff=round(worst, 4), worst_line=worst_at,
               cells_cut=int(np.isfinite(gs).sum()), cells_only_one=only, grid_worst_dz=round(gd, 4))
    if side == 'bot':
        gw = grid(s, 'trn_bot_sameway')
        b2 = np.isfinite(gs) & np.isfinite(gw)
        rec['control_same_turn_cells_only_one'] = int((np.isfinite(gs) ^ np.isfinite(gw)).sum())
        rec['control_same_turn_worst_dz'] = round(float(np.abs(gs[b2] - gw[b2]).max()), 3) if b2.any() else None
    # machine extents of the turned file, cutting moves (Z<0) and all moves
    allp = np.vstack([p for *_, p in t]); cutp = allp[allp[:, 2] < 0]
    rec['turned_all_xy'] = [round(float(allp[:, 0].min()), 3), round(float(allp[:, 0].max()), 3),
                            round(float(allp[:, 1].min()), 3), round(float(allp[:, 1].max()), 3)]
    rec['turned_cut_xy'] = [round(float(cutp[:, 0].min()), 3), round(float(cutp[:, 0].max()), 3),
                            round(float(cutp[:, 1].min()), 3), round(float(cutp[:, 1].max()), 3)]
    # excursions outside the block (tool centre) below Z0 other than facing rows
    out[name] = rec
    grids[name] = (gs, gt)
# relationship top <-> bottom in material frame: the covers' top outline and bottom outline must sit over each other.
def outline_centroid(g):
    m = np.isfinite(g) & (g < -2.0)
    iu, iv = np.nonzero(m)
    return [round(float(iu.mean() * 0.25 - 10), 2), round(float(iv.mean() * 0.25 - 10), 2)]
out['deep_cut_centroid_material_src_top'] = outline_centroid(grids['1_TOP'][0])
out['deep_cut_centroid_material_trn_top'] = outline_centroid(grids['1_TOP'][1])
out['deep_cut_centroid_material_src_bot'] = outline_centroid(grids['BOTTOM_all_in_one'][0])
out['deep_cut_centroid_material_trn_bot'] = outline_centroid(grids['BOTTOM_all_in_one'][1])
print(json.dumps(out, indent=1))
