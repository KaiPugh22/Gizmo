"""The four tumbled stones' verified seats, in the master cradle's frame.

    ~/.local/share/crown-gaze-venv/bin/python -I hardware/cad/master/tools/stone_seats.py

Runs the eye project's own stones.py carriage() (read, never edited) and, for yellow, the squeeze
from hardware/print/test_plate/yellow_carriage.py, then writes stone_seats.json and stone-seats.png beside
fusion_master.py. Why each choice: docs/stone-seats.md.
"""
import ast
import json
import math
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.dirname(HERE)
STONES_DIR = os.path.expanduser('~/Downloads/ThirdEye_v6_STL/claude_code/stones')
STL_DIR = os.path.expanduser('~/Downloads/ThirdEye_v6_STL/c2/stones')
YELLOW_PY = os.path.join(MASTER, '..', '..', 'print', 'test_plate', 'yellow_carriage.py')
YELLOW_STL = os.path.join(MASTER, '..', '..', 'print', 'test_plate', 'stl', 'carriage_yellow_v2.stl')
sys.path.insert(0, STONES_DIR)
import stones as S  # noqa: E402

# the master's cradle interface (fusion_master.py), only to check against
RING_OD, RING_BORE = 28.0, 20.0
SPIGOT_D = RING_BORE - 0.4
LED_BORE_D = 5.0      # the LED presses into the cradle (2026-12-06; the dia 12 light tube before)
SCREW_R, INSERT_R = 6.8, 2.0   # two M3 heat-set inserts on the long axis (M2 pilots at 8, r 0.8, before)
PRONG_STEP = 0.25     # prong slabs are at most this tall: smooth jaws (1.0 before). docs/stone-seats.md, "Printable cups"

ORDER = ('green', 'gray', 'yellow', 'pink')
THICK = dict(S.TUMBLED)
BASE = 2.0            # carriage() default: the seat floor's height in its own mesh
RIM = 1.0             # carriage() default: the collar's height between prongs
LIP = 1.0             # carriage() default, times S.PRONG_CURL at a prong's top
LEDGE = 3.0           # carriage() default seat_lip: its LED aperture is the seat shrunk this much
PRONG_EXTRA = 3.0     # each prong stands this much taller than carriage()'s: 2.0 from 2026-12-01 ("Taller jaws"),
                      # 3.0 from 2026-12-06 ("Printable cups"), both in docs/stone-seats.md


def stretch_prongs(height):
    """carriage()'s collar-top profile with every prong PRONG_EXTRA taller: the part above the collar
    (RIM) is stretched, so each prong keeps its shape and its lean, only higher."""
    top = float(height.max())
    if PRONG_EXTRA <= 0 or top <= RIM:
        return height
    k = (top + PRONG_EXTRA - RIM) / (top - RIM)
    return np.where(height > RIM, RIM + (height - RIM) * k, height)


def yellow_squeeze():
    """min_box, squeeze and WIDTH taken out of yellow_carriage.py as written (its top level
    also writes an STL, so it is not imported)."""
    tree = ast.parse(open(YELLOW_PY).read())
    keep = [n for n in tree.body
            if (isinstance(n, ast.FunctionDef) and n.name in ('min_box', 'squeeze'))
            or (isinstance(n, ast.Assign) and any(getattr(t, 'id', '') == 'WIDTH' for t in n.targets))]
    ns = dict(math=math, np=np)
    exec(compile(ast.Module(body=keep, type_ignores=[]), YELLOW_PY, 'exec'), ns)
    return ns['squeeze'], ns['WIDTH']


def kabsch_deg(a, b):
    """Rigid turn taking a onto b (matched points): degrees, and the determinant (+1 = no mirror)."""
    a = a - a.mean(0)
    b = b - b.mean(0)
    u, _s, vt = np.linalg.svd(a.T @ b)
    d = np.sign(np.linalg.det(vt.T @ u.T))
    r = vt.T @ np.diag([1.0, d]) @ u.T
    resid = float(np.abs(a @ r.T - b).max())
    return math.degrees(math.atan2(r[1, 0], r[0, 0])), float(d), resid


def rings_of(tris, n_rings=6, m=S.N):
    """The cyclic rings tube() stitched, read back off its triangles: ring i point j is the first
    vertex of triangle 2*(i*m + j)."""
    return [np.array([tris[2 * (i * m + j)][0] for j in range(m)]) for i in range(n_rings)]


def stl_vertices(path):
    dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    b = open(path, 'rb').read()
    n = int.from_bytes(b[80:84], 'little')
    return np.unique(np.frombuffer(b, dt, count=n, offset=84)['v'].reshape(-1, 3).astype(float), axis=0)


def match_stl(rings, path):
    """Largest distance from any ring point to the nearest vertex of the printed STL."""
    v = stl_vertices(path)
    worst = 0.0
    for r in rings:
        for p in r:
            worst = max(worst, float(np.min(np.linalg.norm(v - p, axis=1))))
    return worst


def seg_dist(p, loop):
    """Distance from points p to a closed polyline."""
    a = loop
    ab = np.roll(loop, -1, axis=0) - a
    d = p[:, None, :] - a[None]
    t = np.clip((d * ab[None]).sum(2) / np.maximum((ab * ab).sum(1), 1e-12)[None], 0, 1)
    return np.linalg.norm(d - t[:, :, None] * ab[None], axis=2).min(1)


def inside(loop, pts):
    from matplotlib.path import Path
    return Path(np.vstack([loop, loop[:1]])).contains_points(np.atleast_2d(pts))


def area(p):
    return 0.5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))


def crossing_pairs(p):
    """(i, j, point) for every pair of non-neighbouring segments i, j > i that cross."""
    n = len(p)
    a, b = p, np.roll(p, -1, axis=0)
    out = []
    for i in range(n):
        for j in range(i + 2, n if i > 0 else n - 1):
            d1, d2 = b[i] - a[i], b[j] - a[j]
            den = d1[0] * d2[1] - d1[1] * d2[0]
            if abs(den) < 1e-14:
                continue
            w = a[j] - a[i]
            t = (w[0] * d2[1] - w[1] * d2[0]) / den
            u = (w[0] * d1[1] - w[1] * d1[0]) / den
            if 0 < t < 1 and 0 < u < 1:
                out.append((i, j, a[i] + t * d1))
    return out


def uncross(p):
    """The outline's outside envelope: where offset() made the loop cross itself, cut out the
    smaller side of each crossing, widest first (docs/stone-seats.md, "Outer wall").
    Returns the loop and how far any cut-out point lies outside it (should be <= 0)."""
    q = np.asarray(p, float)
    cut = []
    while True:
        xs = crossing_pairs(q)
        if not xs:
            break
        n = len(q)
        i, j, x = max(xs, key=lambda c: min(c[1] - c[0], n - (c[1] - c[0])))
        if j - i <= n - (j - i):
            cut.extend(q[i + 1:j + 1])
            q = np.vstack([q[:i + 1], x, q[j + 1:]])
        else:
            cut.extend(np.vstack([q[j + 1:], q[:i + 1]]))
            q = np.vstack([x, q[i + 1:j + 1]])
    worst = -np.inf
    if cut:
        c = np.array(cut)
        d = seg_dist(c, q)
        worst = float(np.max(np.where(inside(q, c), -d, d)))
    return q, worst


def self_crossings(p):
    n = len(p)
    a, b = p, np.roll(p, -1, axis=0)
    hits = 0
    for i in range(n):
        j = np.arange(i + 2, n if i > 0 else n - 1)
        if not len(j):
            continue
        c, d = a[j], b[j]

        def orient(p1, p2, q):
            return np.sign((p2[0] - p1[0]) * (q[:, 1] - p1[1]) - (p2[1] - p1[1]) * (q[:, 0] - p1[0]))
        o1, o2 = orient(a[i], b[i], c), orient(a[i], b[i], d)
        o3 = np.sign((d[:, 0] - c[:, 0]) * (a[i][1] - c[:, 1]) - (d[:, 1] - c[:, 1]) * (a[i][0] - c[:, 0]))
        o4 = np.sign((d[:, 0] - c[:, 0]) * (b[i][1] - c[:, 1]) - (d[:, 1] - c[:, 1]) * (b[i][0] - c[:, 0]))
        hits += int(np.count_nonzero((o1 * o2 < 0) & (o3 * o4 < 0)))
    return hits


def tidy(loop, min_gap=0.05):
    """Anticlockwise, and no two neighbours closer than min_gap (drops the later one)."""
    p = np.asarray(loop, float)
    if area(p) < 0:
        p = p[::-1]
    out = [p[0]]
    for q in p[1:]:
        if np.linalg.norm(q - out[-1]) >= min_gap:
            out.append(q)
    while len(out) > 2 and np.linalg.norm(out[-1] - out[0]) < min_gap:
        out.pop()
    return np.array(out)


def check_loop(name, p, least=200):
    gaps = np.linalg.norm(np.roll(p, -1, axis=0) - p, axis=1)
    x = self_crossings(p)
    ok = least <= len(p) <= 360 and gaps.min() >= 0.05 and x == 0 and area(p) > 0
    if not ok:
        raise SystemExit('%s: %d points, min gap %.3f, %d crossings, area %.2f'
                         % (name, len(p), gaps.min(), x, area(p)))
    return float(gaps.min())


def lerp_loop(loop, s):
    """Point at fractional index s on a cyclic sampled loop, straight between samples."""
    m = len(loop)
    j0 = int(math.floor(s)) % m
    f = s - math.floor(s)
    return loop[j0] * (1 - f) + loop[(j0 + 1) % m] * f


def prong_slabs(seat, outer, inner_top, height):
    """Each prong as stacked slabs, read off carriage()'s own rings: at a slab's mid-height its
    plan runs between the outer wall and the leaning inner face, over the angles where the
    collar's top stands at least that high. height[j] is the top above the seat floor."""
    m = len(seat)
    top = float(height.max())
    peaks = [j for j in range(m) if height[j] >= top - 1e-9]
    slabs = []
    for jc in peaks:
        n = max(1, int(math.ceil((top - RIM) / PRONG_STEP - 1e-9)))
        edges = np.linspace(RIM, top, n + 1)
        for z0, z1 in zip(edges[:-1], edges[1:]):
            zm = 0.5 * (z0 + z1)
            ends = []
            for step in (-1, +1):          # walk out from the peak to where the top drops below zm
                j = jc
                while height[(j + step) % m] >= zm:
                    j += step
                ha, hb = height[j % m], height[(j + step) % m]
                ends.append(j + step * (ha - zm) / (ha - hb))
            s1, s2 = ends
            k = 100
            ss = np.linspace(s1, s2, k)

            def h_at(s):
                return float(lerp_loop(height[:, None], s)[0])
            out_side = [lerp_loop(outer, s) for s in ss]
            in_side = []
            for s in ss[::-1]:
                sp, it, hh = lerp_loop(seat, s), lerp_loop(inner_top, s), h_at(s)
                in_side.append(sp + (it - sp) * min(zm / hh, 1.0))
            o_end, i_end = out_side[-1], in_side[0]
            i_start, o_start = in_side[-1], out_side[0]
            r1 = [o_end + (i_end - o_end) * f for f in np.linspace(0, 1, 12)[1:-1]]
            r2 = [i_start + (o_start - i_start) * f for f in np.linspace(0, 1, 12)[1:-1]]
            loop, cut = uncross(tidy(np.array(out_side + r1 + in_side + r2), 1e-4))
            per = float(np.linalg.norm(np.roll(loop, -1, axis=0) - loop, axis=1).sum())
            loop = S.resample(loop, int(min(S.N, per / 0.06)))     # short loops: fewer points
            slabs.append(dict(loop=tidy(loop), z0=float(z0), z1=float(z1), peak=jc, cut=cut))
    return slabs


def build(name, squeeze=None, width=None):
    T = S._traces()
    saved = T['tum_' + name]['loop']
    if squeeze is not None:
        real = np.array(saved, float)
        real -= 0.5 * (real.min(0) + real.max(0))
        T['tum_' + name]['loop'] = squeeze(real, width)[0].tolist()
    try:
        flat = S.traced('tum_' + name, close_r=2.0, rotate=False)     # closed, as photographed
        turned = S.traced('tum_' + name, close_r=2.0)                  # long axis on +y
        turn, det, resid = kabsch_deg(flat, turned)
        assert det > 0 and resid < 1e-6, (name, det, resid)
        stone = S.angular(turned)
        tris, info = S.carriage(name, stone, THICK[name])
        traced_used = np.array(T['tum_' + name]['loop'], float)
        real_trace = np.array(saved, float)
    finally:
        T['tum_' + name]['loop'] = saved
    r = rings_of(tris)
    led, outer0, outer_h, inner_top, seat, led_b = r
    assert np.allclose(seat[:, :2], info['pocket']) and np.allclose(outer0[:, :2], info['out'])
    stl = YELLOW_STL if squeeze is not None else os.path.join(STL_DIR, 'carriage_%s.stl' % name)
    stl_err = match_stl(r, stl) if os.path.exists(stl) else None
    return dict(stone=stone, seat=seat[:, :2], outer=outer0[:, :2], inner_top=inner_top[:, :2],
                led=led[:, :2], height=stretch_prongs(outer_h[:, 2] - BASE), turn=turn, det=det, info=info,
                stl=os.path.basename(stl), stl_err=stl_err, traced=traced_used, real=real_trace)


def fits_any(trace, seat):
    """stones.fits() of a trace in the seat; fits() searches every turn and offset itself."""
    return S.fits(trace - 0.5 * (trace.min(0) + trace.max(0)), seat)


def main():
    squeeze, width = yellow_squeeze()
    data, rep = {}, []
    for name in ORDER:
        b = build(name, *((squeeze, width) if name == 'yellow' else ()))
        stone, seat = tidy(b['stone']), tidy(b['seat'])
        outer, outer_cut = uncross(b['outer'])
        outer = tidy(outer)
        for k, p in (('stone', stone), ('seat', seat), ('outer', outer)):
            check_loop('%s %s' % (name, k), p)
        slabs = prong_slabs(b['seat'], b['outer'], b['inner_top'], b['height'])
        for i, sl in enumerate(slabs):
            check_loop('%s prong slab %d' % (name, i), sl['loop'], least=40)

        # against the interface
        origin = np.zeros((1, 2))
        screws = np.array([[0.0, SCREW_R], [0.0, -SCREW_R]])
        bore_in_stone = float(seg_dist(origin, stone)[0]) - LED_BORE_D / 2
        bore_in_seat = float(seg_dist(origin, seat)[0]) - LED_BORE_D / 2
        insert_to_seat = float(seg_dist(screws, seat).min()) - INSERT_R
        insert_in_seat = bool(inside(seat, screws).all())
        insert_to_bore = SCREW_R - INSERT_R - LED_BORE_D / 2
        insert_in_spigot = SPIGOT_D / 2 - (SCREW_R + INSERT_R)
        rad = np.linalg.norm(outer, axis=1)
        prong_plan = np.vstack([sl['loop'] for sl in slabs])
        prong_to_insert = float(min(np.linalg.norm(prong_plan - s, axis=1).min() for s in screws)) - INSERT_R
        ledge = float(seg_dist(np.array([[LED_BORE_D / 2 * math.cos(a), LED_BORE_D / 2 * math.sin(a)]
                                         for a in np.linspace(0, 2 * math.pi, 360, endpoint=False)]),
                               seat).min())
        cen = stone.mean(0)
        a = area(stone)
        cx = float(np.sum((stone[:, 0] + np.roll(stone[:, 0], -1)) *
                          (stone[:, 0] * np.roll(stone[:, 1], -1) - np.roll(stone[:, 0], -1) * stone[:, 1])) / (6 * a))
        cy = float(np.sum((stone[:, 1] + np.roll(stone[:, 1], -1)) *
                          (stone[:, 0] * np.roll(stone[:, 1], -1) - np.roll(stone[:, 0], -1) * stone[:, 1])) / (6 * a))
        clear_min = float(seg_dist(stone, seat).min())
        fit_real = fits_any(b['real'], b['seat'])
        fit_used = fits_any(b['traced'], b['seat']) if name == 'yellow' else fit_real

        peak = float(b['height'].max())
        chk = dict(
            led_bore_inside_stone_by=round(bore_in_stone, 2), led_bore_inside_seat_by=round(bore_in_seat, 2),
            inserts_inside_seat=insert_in_seat, insert_edge_to_seat_wall=round(insert_to_seat, 2),
            insert_web_to_led_bore=round(insert_to_bore, 2), insert_inside_spigot_by=round(insert_in_spigot, 2),
            cup_radius_min=round(float(rad.min()), 2), cup_radius_max=round(float(rad.max()), 2),
            overhang_past_ring_max=round(float(rad.max()) - RING_OD / 2, 2),
            ring_shows_past_cup_max=round(RING_OD / 2 - float(rad.min()), 2),
            prong_to_insert_plan=round(prong_to_insert, 2), ledge_seat_to_led_bore_min=round(ledge, 2),
            stone_area_centroid=[round(cx, 2), round(cy, 2)],
            seat_box=list(S.dims(seat)), outer_box=list(S.dims(outer)), stone_box=list(S.dims(stone)),
            printed_stl=b['stl'], max_dev_from_printed_stl=None if b['stl_err'] is None else round(b['stl_err'], 4),
            fit_trace_as_photographed=round(fit_real, 2),
            outer_crossings_cut=int(len(b['outer']) - len(outer)),
            outer_cut_points_outside_by=None if outer_cut == -np.inf else round(outer_cut, 4),
            prong_cut_points_outside_by=None if max(sl['cut'] for sl in slabs) == -np.inf
            else round(max(sl['cut'] for sl in slabs), 4))
        if name == 'yellow':
            chk['fit_squeezed_trace'] = round(fit_used, 2)
        notes = ('carriage() of stones.py, %s; seat = the stone grown %.1f along each point\'s bisector '
                 '(stones.offset), wall %.1f; collar %.1f over the floor between prongs, four prongs at '
                 '45/135/225/315 deg, each %.0f deg half-wide, tops %.2f over the floor, curling in %.1f; '
                 'prongs given as slabs at most %.1f tall, cut at each slab\'s mid-height.'
                 % ('on the trace squeezed to %.2f across, as print/test_plate/yellow_carriage.py' % width
                    if name == 'yellow' else 'as printed on the v12 plate',
                    S.FIT, 1.6, RIM, S.PRONG_HALF, peak, LIP * S.PRONG_CURL, PRONG_STEP))
        data[name] = dict(
            trace='tum_' + name, turned_deg=round(b['turn'], 2), thick=THICK[name],
            stone=np.round(stone, 4).tolist(), seat=np.round(seat, 4).tolist(),
            outer=np.round(outer, 4).tolist(), seat_depth=RIM, lip=round(LIP * S.PRONG_CURL, 3),
            prongs=[dict(loop=np.round(sl['loop'], 4).tolist(), z0=round(sl['z0'], 4), z1=round(sl['z1'], 4))
                    for sl in slabs],
            clear_min=round(clear_min, 3), prong_top=round(peak, 3), wall=1.6, fit=S.FIT,
            ledge_carriage=LEDGE, checks=chk, notes=notes)
        rep.append('%-6s turned %+7.2f deg (det %+.0f)  stone %s  seat %s  outer %s  clear %.2f  '
                   'prong top %.2f  %d slabs  printed-STL dev %s'
                   % (name, b['turn'], b['det'], chk['stone_box'], chk['seat_box'], chk['outer_box'],
                      clear_min, peak, len(slabs), chk['max_dev_from_printed_stl']))
        rep.append('       LED bore in stone by %.2f, in seat by %.2f | inserts in seat %s, edge to wall %.2f, '
                   'web to LED bore %.2f, in spigot by %.2f | cup r %.2f..%.2f, past ring %.2f, ring shows %.2f '
                   '| prong to insert %.2f | ledge %.2f | centroid %s | fit photo %+.2f%s'
                   % (bore_in_stone, bore_in_seat, insert_in_seat, insert_to_seat, insert_to_bore,
                      insert_in_spigot, rad.min(), rad.max(), chk['overhang_past_ring_max'],
                      chk['ring_shows_past_cup_max'], prong_to_insert, ledge, chk['stone_area_centroid'],
                      fit_real, ('  fit squeezed %+.2f' % fit_used) if name == 'yellow' else ''))
        data[name]['_draw'] = (stone, seat, outer, slabs, b['led'])

    frame = ('cradle local frame, mm: origin at the arm ring\'s centre, x/y in the arm\'s front face, '
             '+z out of the front toward the viewer, +y the stone\'s long axis, outlines as seen from the '
             'front (never mirrored). Loops are closed (first point not repeated), anticlockwise. '
             'Prong z0/z1 are up from the seat floor, which is at ARM_T + CUP_FLOOR in the master.')
    out = dict(frame=frame, source=dict(stones_py=os.path.join(STONES_DIR, 'stones.py'),
                                        yellow=os.path.relpath(YELLOW_PY, MASTER), prong_step=PRONG_STEP),
               stones={k: {kk: vv for kk, vv in v.items() if kk != '_draw'} for k, v in data.items()})
    with open(os.path.join(MASTER, 'stone_seats.json'), 'w') as f:
        json.dump(out, f, indent=1)
    draw({k: v['_draw'] for k, v in data.items()}, data)
    print('\n'.join(rep))
    print('wrote stone_seats.json, stone-seats.png')


def draw(shapes, data):
    fig, axs = plt.subplots(1, 4, figsize=(17, 5.6))
    th = np.linspace(0, 2 * math.pi, 361)
    cmap = plt.get_cmap('Oranges')
    for ax, name in zip(axs, ORDER):
        stone, seat, outer, slabs, led = shapes[name]
        d = data[name]

        def fill(p, **kw):
            ax.fill(*np.vstack([p, p[:1]]).T, **kw)

        def line(p, **kw):
            ax.plot(*np.vstack([p, p[:1]]).T, **kw)
        ax.plot(RING_OD / 2 * np.cos(th), RING_OD / 2 * np.sin(th), color='#888', lw=1.2, ls='--',
                label='arm ring Ø28')
        fill(outer, color='#c9ced6', zorder=1)
        fill(seat, color='white', zorder=2)
        line(outer, color='#4a5568', lw=1, zorder=3, label='cup outer wall')
        line(seat, color='#1a202c', lw=1.2, zorder=3, label='seat')
        top = max(sl['z1'] for sl in slabs)
        for sl in slabs:
            fill(sl['loop'], color=cmap(0.25 + 0.7 * sl['z1'] / top), lw=0, zorder=4)
        fill(stone, color='#7b6fb0', alpha=0.35, zorder=5)
        line(stone, color='#4c3f8f', lw=1, zorder=5, label='stone (as carriage() starts)')
        ax.plot(LED_BORE_D / 2 * np.cos(th), LED_BORE_D / 2 * np.sin(th), color='#d69e2e', lw=1.4, zorder=6,
                label='LED bore Ø5')
        for sy in (SCREW_R, -SCREW_R):
            ax.add_patch(plt.Circle((0, sy), INSERT_R, color='#c53030', zorder=7))
        ax.plot([], [], 's', color=cmap(0.8), label='prongs (darker = taller)')
        ax.plot([], [], 'o', color='#c53030', label='M3 inserts Ø4 (0, ±6.8)')
        c = d['checks']
        ax.set_title('%s (%s)  turned %+.1f°\nseat %.2f × %.2f, clear %.2f, prongs %.2f tall\n'
                     'cup past ring %.2f, ring shows %.2f' % (
                         name, d['trace'], d['turned_deg'], c['seat_box'][0], c['seat_box'][1],
                         d['clear_min'], d['prong_top'], c['overhang_past_ring_max'],
                         c['ring_shows_past_cup_max']), fontsize=9)
        ax.set_aspect('equal')
        ax.set_xlim(-18, 18)
        ax.set_ylim(-18, 18)
        ax.axhline(0, color='#eee', lw=0.5, zorder=0)
        ax.axvline(0, color='#eee', lw=0.5, zorder=0)
        ax.set_xlabel('x (mm)')
        ax.tick_params(labelsize=7)
    axs[0].set_ylabel('y (mm), the long axis')
    h, lab = axs[0].get_legend_handles_labels()
    fig.legend(h, lab, loc='lower center', ncol=7, fontsize=8, frameon=False)
    fig.suptitle('Stone seats in the cradle frame, seen from the front: carriage() of stones.py '
                 '(yellow: print/test_plate/yellow_carriage.py)', fontsize=11)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(os.path.join(MASTER, 'stone-seats.png'), dpi=120)
    plt.close(fig)


if __name__ == '__main__':
    main()
