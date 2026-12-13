"""python review_job.py blocks|servo_caps [--skip-engrave] [--off dx dy dz]"""
import json, math, os, sys
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rsim import *

job = sys.argv[1]
skip_eng = '--skip-engrave' in sys.argv
off = (0.0, 0.0, 0.0)
if '--off' in sys.argv:
    k = sys.argv.index('--off'); off = tuple(float(v) for v in sys.argv[k + 1:k + 4])
lay = json.load(open(os.path.join(PKG, job, 'layout.json')))
W, Lg, Tk = lay['block']
ft, fb = lay['face_top'], lay['face_bottom']
M = Map(W, Lg)
NC = os.path.join(PKG, 'nc', job)
files = sorted(f for f in os.listdir(NC) if f.endswith('.cnc'))
order = [f for f in files if '_TOP' in f] + [f for f in files if 'BOTTOM_page' in f] + \
        ([] if skip_eng else [f for f in files if 'engrave' in f]) + [f for f in files if 'outline' in f]
print(job, 'blank', W, Lg, Tk, 'faced', ft, fb, 'files', order, 'off', off)

# reference parts
meshes = {'blocks': ('block_R', 'block_L'), 'servo_caps': ('cap_servo_R', 'cap_servo_L')}[job]
pzmax = np.full((M.ny, M.nx), -1e9, np.float32); pzmin = np.full((M.ny, M.nx), 1e9, np.float32)
partid = np.zeros((M.ny, M.nx), np.int8)
for pi, (mn, (pname, p)) in enumerate(zip(meshes, lay['parts'].items()), 1):
    d = np.load(os.path.join(HERE, 'mesh', mn + '.npz'))
    V = place(d['v'], p['box'], p['z_bottom'], int(os.environ.get('ROT', '1')))
    zx, zn = raster_mesh(M, V, d['t'])
    hit = zx > -1e8
    pzmax = np.where(hit, np.maximum(pzmax, zx), pzmax); pzmin = np.where(hit, np.minimum(pzmin, zn), pzmin)
    # part footprint (filled, holes included) for part id
    foot = ndimage.binary_fill_holes(hit)
    partid[foot] = pi
inpart = pzmax > -1e8

report = dict(job=job, files={}, off=off, skip_engrave=skip_eng)
H = np.where(M.inblank, Tk, 0.0).astype(np.float32).ravel().copy()
L = np.zeros(M.nx * M.ny, np.float32)


def check_file(fn, res, moves, frame_top):
    r = dict()
    tool_seq = [m['tool'] for m in moves if m['kind'] == 'M6']
    r['tools'] = tool_seq
    rap = [(m['line'], round(p, 3)) for m, v, p, rb, c in res if m['g'] == 0 and p > 0.02]
    r['rapids_in_wood'] = len(rap); r['rapid_worst'] = sorted(rap, key=lambda t: -t[1])[:8]
    rub = [(m['line'], m['tool'], round(rb, 3)) for m, v, p, rb, c in res if rb > 0.05]
    r['rub_moves'] = len(rub); r['rub_worst'] = sorted(rub, key=lambda t: -t[2])[:8]
    cl = [c for m, v, p, rb, c in res if c < 1e8]
    r['collet_min_clear'] = round(min(cl), 2) if cl else None
    # feeds
    fbad = []; zbad = []; load = []; plunges = []
    for m, v, p, rb, c in res:
        a, b = np.array(m['a']), np.array(m['b'])
        ln = np.linalg.norm(b - a)
        if ln < 1e-9 or m['g'] == 0: continue
        if m['F'] > 1200.5: fbad.append((m['line'], m['F']))
        vz = m['F'] * abs(b[2] - a[2]) / ln
        if vz > 600.5 and v > 0.001: zbad.append((m['line'], m['F'], round(vz)))
        if v > 1e-4:
            if m['S'] <= 0: load.append((m['line'], 'SPINDLE OFF', v)); continue
            mt = v * m['F'] / (m['S'] * ln)
            load.append((m['line'], round(mt, 3), round(v, 3), m['F'], m['S'], m['tool']))
            if math.hypot(*(b[:2] - a[:2])) < 1e-6 and b[2] < a[2] and p > 0.3:
                plunges.append((m['line'], m['tool'], round(p, 2), m['F']))
    r['feed_over_1200'] = fbad[:5]; r['z_over_600_cutting'] = zbad[:8]; r['n_z_over_600'] = len(zbad)
    ld = sorted([l for l in load if isinstance(l[1], float)], key=lambda t: -t[1])
    r['load_worst_mm3_per_turn'] = ld[:8]
    r['n_moves_load_over_0.88'] = sum(1 for l in ld if l[1] > 0.88)
    r['spindle_off_cutting'] = [l for l in load if l[1] == 'SPINDLE OFF'][:5]
    r['straight_plunges_into_wood(depth>0.3)'] = len(plunges); r['plunge_worst'] = sorted(plunges, key=lambda t: -t[2])[:6]
    # travel
    pts = np.array([m['b'] for m, *_ in res])
    r['xyz_min'] = pts.min(0).round(3).tolist(); r['xyz_max'] = pts.max(0).round(3).tolist()
    # first moves after each M6
    after = []
    seen = None
    for m in moves:
        if m['kind'] == 'M6': seen = m; continue
        if seen is not None and m['kind'] in ('mv', 'first'):
            if m['kind'] == 'first':
                after.append((m['line'], 'first', m['to'])); seen = None
            else:
                a, b = m['a'], m['b']
                if abs(a[0] - b[0]) + abs(a[1] - b[1]) > 1e-6:
                    after.append((m['line'], 'first XY move at Z', round(a[2], 3), round(b[2], 3), m['g'])); seen = None
    r['first_xy_after_toolchange'] = after
    return r


Hm = H  # top map, blank z
for fn in order:
    moves = parse(os.path.join(NC, fn))
    top = '_TOP' in fn
    if not top and 'Hb' not in globals():
        # turn like a page: bottom frame x_b = W - x; material Z_b in [-T(mirror), 0]
        T2 = Hm.reshape(M.ny, M.nx)
        Hb = np.where(M.inblank, 0.0, 0.0).astype(np.float32)
        Lb = np.where(M.inblank, -T2[:, ::-1], 0.0).astype(np.float32)
        # outside the blank: no wood
        Hb = np.where(M.inblank & (T2[:, ::-1] > 1e-3), 0.0, -100.0).astype(np.float32).ravel().copy()
        Lb = Lb.ravel().copy()
        Lb = np.where(Hb > -50, Lb, -100.0).astype(np.float32)
    if top:
        res = simulate(M, Hm, L, moves, off[0], off[1], Tk + off[2])
    else:
        res = simulate(M, Hb, Lb, moves, off[0], off[1], off[2])
    report['files'][fn] = check_file(fn, res, moves, top)
    if not top:
        Tt = Hm.reshape(M.ny, M.nx); Bt = -Hb.reshape(M.ny, M.nx)[:, ::-1]
        sol = Tt > Bt + 1e-3
        lab_, n_ = ndimage.label(sol)
        fr = set(np.unique(lab_[~ndimage.binary_dilation(partid > 0, iterations=10) & sol])) - {0}
        conn = {pi: bool((set(np.unique(lab_[(partid == pi) & sol])) - {0}) & fr) for pi in (1, 2)}
        # skin: wood thickness in the band 0..4 mm outside each part
        band = ndimage.binary_dilation(partid > 0, iterations=40) & (partid == 0) & M.inblank
        th = np.where(sol, Tt - Bt, 0)[band]
        report['files'][fn]['parts_still_held'] = conn
        dist = ndimage.distance_transform_edt(partid == 0) * D
        line_ = (dist > 1.85) & (dist < 2.05) & M.inblank
        tl = np.where(sol, Tt - Bt, 0)[line_]
        report['files'][fn]['ring_centre_line_thickness_pct'] = {'<0.5': round(100 * float((tl < 0.5).mean()), 1),
            '0.5-2': round(100 * float(((tl >= 0.5) & (tl < 2)).mean()), 1), '>=2': round(100 * float((tl >= 2).mean()), 1)}
        np.save(os.path.join(HERE, 'state_%s_%s.npy' % (job, fn[:-4])), np.stack([Tt, Bt]))
        report['files'][fn]['ring_band_wood_mm2_by_thickness'] = {k: round(float(((th > a) & (th <= b)).sum() * 0.01), 1) for k, (a, b) in
            {'0': (-1, 1e-3), '0-0.5': (1e-3, 0.5), '0.5-1': (0.5, 1), '1-2': (1, 2), '2-6': (2, 6), '>6': (6, 99)}.items()}
    print(fn, json.dumps(report['files'][fn]))

T = Hm.reshape(M.ny, M.nx)                  # final top surface, blank z
B = -Hb.reshape(M.ny, M.nx)[:, ::-1]         # final bottom surface, blank z
solid = T > B + 1e-3
np.savez(os.path.join(HERE, 'out_%s%s%s.npz' % (job, '_noeng' if skip_eng else '', '_off' if '--off' in sys.argv else '')),
         T=T, B=B, pzmax=pzmax, pzmin=pzmin, partid=partid, xc=M.xc, yc=M.yc)

# geometry against the STEP
g = {}
tol = 0.1
over_top = inpart & solid & (T < pzmax - tol)
over_top |= inpart & ~solid & (pzmax - pzmin > 0.5) & (T < pzmax - tol)   # cut away where part should be
over_bot = inpart & solid & (B > pzmin + tol)
g['overcut_top_cells'] = int(over_top.sum()); g['overcut_bot_cells'] = int(over_bot.sum())
g['overcut_top_worst'] = float((pzmax - T)[over_top].max()) if over_top.any() else 0
g['overcut_bot_worst'] = float((B - pzmin)[over_bot].max()) if over_bot.any() else 0
# part cut through where it should be solid
gone = inpart & ~solid
g['part_cells_cut_through'] = int(gone.sum())
# wood left vs the flat bit's best (grey opening by the tool disk), top and bottom, inside part footprints
r = int(round(1.5875 / D)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; disk = (xx ** 2 + yy ** 2) * D * D <= 1.5875 ** 2
foot = partid > 0
top_target = np.where(inpart, pzmax, B)      # inside footprint but no part (hole): nothing should be left
reach_top = ndimage.grey_opening(np.where(inpart, pzmax, -50).astype(np.float32), footprint=disk)
bot_target = ndimage.grey_closing(np.where(inpart, pzmin, 50).astype(np.float32), footprint=disk)
left_top = foot & solid & inpart & (T > np.maximum(pzmax, reach_top) + 0.3)
left_bot = foot & solid & inpart & (B < np.minimum(pzmin, bot_target) - 0.3)
g['wood_left_top_cells(>0.3)'] = int(left_top.sum()); g['wood_left_bot_cells(>0.3)'] = int(left_bot.sum())
if left_top.any(): g['wood_left_top_worst'] = float((T - np.maximum(pzmax, reach_top))[left_top].max())
if left_bot.any(): g['wood_left_bot_worst'] = float((np.minimum(pzmin, bot_target) - B)[left_bot].max())
# holes in the footprint that should be through
hole = foot & ~inpart
g['hole_cells'] = int(hole.sum()); g['hole_cells_not_through'] = int((hole & solid).sum())
# freed: label solid regions; each part's solid must not connect to the frame
lab, n = ndimage.label(solid)
frame_lab = set(np.unique(lab[~ndimage.binary_dilation(foot, iterations=10) & solid])) - {0}
for pi in (1, 2):
    pl = set(np.unique(lab[(partid == pi) & solid])) - {0}
    g['part%d_connected_to_frame' % pi] = bool(pl & frame_lab)
    g['part%d_pieces' % pi] = len(pl)
report['geometry'] = g
print(json.dumps(g, indent=1))
json.dump(report, open(os.path.join(HERE, 'review_%s%s%s.json' % (job, '_noeng' if skip_eng else '', '_off%g_%g_%g' % off if '--off' in sys.argv else '')), 'w'), indent=1, default=str)
