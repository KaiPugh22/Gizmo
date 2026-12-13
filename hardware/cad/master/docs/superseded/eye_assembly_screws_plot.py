"""
Hole maps for the eye's screw guide (eye-assembly-screws.md, beside this file; the reasons are there).

    ~/.local/share/crown-gaze-venv/bin/python -I eye_assembly_screws_plot.py          # writes eye-assembly-screws.png
    ~/.local/share/crown-gaze-venv/bin/python -I eye_assembly_screws_plot.py --audit  # also prints the wood round each pilot

Reads only: the split's meshes and json (../eye_back_split), the drive parts' flat STEPs (../eye_links, through the
crown-cad python, which has build123d). Writes only eye-assembly-screws.png. Changes nothing else.
"""
import json, math, os, struct, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = os.path.dirname(HERE)
SPLIT = os.path.join(MASTER, 'eye_back_split')
LINKS = os.path.join(MASTER, 'eye_links')
CAD_PY = os.path.expanduser('~/.local/share/crown-cad/bin/python')
OUT = os.path.join(HERE, 'eye-assembly-screws.png')


# ---- meshes, numpy only ------------------------------------------------------------------------------------------
def load_stl(p):
    b = open(p, 'rb').read()
    n = struct.unpack('<I', b[80:84])[0]
    if 84 + 50 * n == len(b):
        a = np.frombuffer(b[84:], dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]), count=n)
        return a['v'].astype(float)
    vs = [l.split()[1:4] for l in b.decode().splitlines() if l.strip().startswith('vertex')]
    return np.array(vs, float).reshape(-1, 3, 3)


def section(T, z):
    """Segments (N, 2, 2) where the plane at height z cuts the triangles."""
    d = T[:, :, 2] - z
    d = np.where(d == 0, 1e-9, d)
    m = ~((d > 0).all(1) | (d < 0).all(1))
    T, d = T[m], d[m]
    pts, ok = [], []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        c = d[:, i] * d[:, j] < 0
        t = np.where(c, d[:, i] / (d[:, i] - d[:, j] + 1e-30), 0)
        pts.append(T[:, i, :2] + (T[:, j, :2] - T[:, i, :2]) * t[:, None])
        ok.append(c)
    pts, ok = np.stack(pts, 1), np.stack(ok, 1)
    two = ok.sum(1) == 2
    out = [pts[k][ok[k]] for k in np.nonzero(two)[0]]
    return np.array(out).reshape(-1, 2, 2)


def seg_dist(P, S):
    a, b = S[:, 0], S[:, 1]
    ab = b - a
    t = np.clip(((P - a) * ab).sum(1) / ((ab * ab).sum(1) + 1e-30), 0, 1)
    return np.hypot(*(P - (a + ab * t[:, None])).T)


def vert_runs(T, x, y):
    """The z intervals of solid along the vertical line through (x, y)."""
    A, B, C = T[:, 0, :2], T[:, 1, :2], T[:, 2, :2]
    P = np.array([x, y])
    cr = lambda u, v: (v[:, 0] - u[:, 0]) * (P[1] - u[:, 1]) - (v[:, 1] - u[:, 1]) * (P[0] - u[:, 0])
    d1, d2, d3 = cr(A, B), cr(B, C), cr(C, A)
    m = ((d1 >= 0) & (d2 >= 0) & (d3 >= 0)) | ((d1 <= 0) & (d2 <= 0) & (d3 <= 0))
    zs = []
    for a, b, c in T[m]:
        M = np.array([[b[0] - a[0], c[0] - a[0]], [b[1] - a[1], c[1] - a[1]]])
        if abs(np.linalg.det(M)) < 1e-12:
            continue
        u, v = np.linalg.solve(M, P - a[:2])
        zs.append(a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2]))
    zs = np.sort(zs)
    if len(zs):
        zs = zs[np.concatenate([[True], np.diff(zs) > 1e-4])]
    return [(zs[i], zs[i + 1]) for i in range(0, len(zs) - 1, 2)]


def wall(T, x, y, r, z):
    """Centre of a hole of radius r to the nearest other face, at height z."""
    S = section(T, z)
    P = np.array([x, y])
    own = (np.hypot(*(S[:, 0] - P).T) < r + 0.2) & (np.hypot(*(S[:, 1] - P).T) < r + 0.2)
    S = S[~own]
    return float(seg_dist(P, S).min()) if len(S) else None


# ---- the holes, from the project's records ----------------------------------------------------------------------
SPEC = json.load(open(os.path.join(SPLIT, 'eye_back_split.json')))
REP = SPEC['report']
FRONT = [(h['x'], h['y'], h['what'].replace('front ', ''), -h['z_bottom']) for h in SPEC['holes'] if h['what'].startswith('front')]
BACKP = [(h['x'], h['y']) for h in SPEC['holes'] if h['what'].startswith('back plate')]
M3 = [tuple(p) for p in REP['m3']]
POSTS = {k: tuple(v) for k, v in REP['board']['posts'].items()}
EYE = [(46.0, 21.25), (46.0, -21.25)]          # fishing eye, eye_back_prep.native_ops


def ear_holes(A):
    """The 2.0 plate's four ear holes, found in its own mesh (Ø3.4 circles at |y| 36.5 and 43.5, fusion_master EAR_Y)."""
    pts = section(A, -13.9).reshape(-1, 2)
    out = []
    for y in (36.5, 43.5, -36.5, -43.5):
        xs = np.arange(-33.0, -8.0, 0.02)
        sc = [np.sum(np.abs(np.hypot(pts[:, 0] - x, pts[:, 1] - y) - 1.7) < 0.03) for x in xs]
        out.append((round(float(xs[int(np.argmax(sc))]), 2), y))
    return out


def link_loops():
    """Outlines of the flat drive parts, from their STEPs, through the crown-cad python (build123d)."""
    code = r'''
import json, sys
from build123d import import_step, Axis
D = sys.argv[1]
out = {}
for n in ["link_upper_flat", "link_lower_flat", "socket_flat", "yaw_crank_flat"]:
    top = import_step(D + "/" + n + ".step").faces().sort_by(Axis.Z)[-1]
    out[n] = [[(p.X, p.Y) for p in [w.position_at(t / 300) for t in range(301)]] for w in top.wires()]
print(json.dumps(out))
'''
    try:
        r = subprocess.run([CAD_PY, '-I', '-c', code, LINKS], capture_output=True, text=True, timeout=300)
        return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception as e:                       # the picture still draws, without the drive parts' outlines
        print('drive parts not drawn:', e)
        return None


def audit(P, C):
    """The wood round each oak pilot: printed, and quoted in the guide's audit table."""
    rows = []
    for x, y, what, depth in FRONT:
        tip = {'M2.5 x 20': -4.0 if x > 40 else -6.2, 'M2.5 x 10': -4.2}[what]
        rows.append(('plate face, front ' + what, P, x, y, 1.05, -0.3, tip, -depth))
    for x, y in BACKP:
        rows.append(('plate back, back plate M2.5 x 8', P, x, y, 1.05, -12.54, -12.84 + 5.45, -12.84 + 6.8))
    for x, y in M3:
        rows.append(('cup pillar, M3 x 20', C, x, y, 1.25, -15.3, -20.2, -21.8))
    for k, (x, y) in POSTS.items():
        rows.append(('cup post %s, M2 x 6' % k, C, x, y, 0.8, -22.1, -26.22, -26.82))
    print('%-36s %15s %9s %9s %11s' % ('hole', 'at', 'centre-face', 'wood past', 'oak beyond'))
    print('%-36s %15s %9s %9s %11s' % ('', '(native x, y)', 'least', 'hole wall', 'pilot end'))
    for name, T, x, y, r, z0, ztip, zend in rows:
        ws = [w for w in (wall(T, x, y, r, z) for z in np.linspace(z0, ztip, 6)) if w is not None]
        runs = vert_runs(T, x, y)
        # the solid run that starts where the pilot ends
        beyond = [b - a for a, b in runs if abs(b - zend) < 0.05 or abs(a - zend) < 0.05]
        print('%-36s (%6.2f,%6.2f) %9.2f %9.2f %11s' % (name, x, y, min(ws), min(ws) - r,
                                                         '%.2f' % beyond[0] if beyond else '?'))


# ---- drawing ----------------------------------------------------------------------------------------------------
COL = dict(pilot='#e8590c', clear='#1c7ed6', nut='#7048e8', glue='#2b8a3e', ink='#212529', part='#868e96')
STEP_NAME = {1: 'drive parts (bench)', 3: 'fishing eye', 4: 'board', 6: 'plate to cup', 7: 'oak front',
             8: 'back plate', 9: 'ear bolts (on the crown)'}


def draw_segments(ax, S, view, lw=0.6, color=None, alpha=1.0):
    from matplotlib.collections import LineCollection
    if not len(S):
        return
    X = S.copy()
    if view == 'front':                          # seen from the front: x up, wearer's right on the viewer's left
        X = np.stack([-S[:, :, 1], S[:, :, 0]], -1)
    else:                                        # seen from behind: x up, wearer's right on the viewer's right
        X = np.stack([S[:, :, 1], S[:, :, 0]], -1)
    ax.add_collection(LineCollection(X, colors=color or COL['part'], linewidths=lw, alpha=alpha))


def to_view(x, y, view):
    return (-y, x) if view == 'front' else (y, x)


def mark(ax, x, y, kind, step, label, view, d=3.4, csk=False, off=(0, 0), fs=12):
    import matplotlib.patches as mp
    u, v = to_view(x, y, view)
    r = max(d / 2, 1.3)
    if kind == 'pilot':
        ax.add_patch(mp.Circle((u, v), r, fc=COL['pilot'], ec=COL['ink'], lw=1.2, zorder=5))
    elif kind == 'clear':
        ax.add_patch(mp.Circle((u, v), r, fc='white', ec=COL['clear'], lw=2.2, zorder=5))
    elif kind == 'nut':
        ax.add_patch(mp.RegularPolygon((u, v), 6, radius=5.9 / math.sqrt(3), fc='#e5dbff', ec=COL['nut'], lw=2.2, zorder=4))
        ax.add_patch(mp.Circle((u, v), 1.7, fc='white', ec=COL['nut'], lw=1.2, zorder=5))
    elif kind == 'glue':
        ax.add_patch(mp.RegularPolygon((u, v), 4, radius=1.6, fc=COL['glue'], ec=COL['ink'], lw=1.0, zorder=5))
    if csk:
        ax.add_patch(mp.Circle((u, v), csk / 2, fc='none', ec=COL['clear'] if kind != 'pilot' else COL['ink'],
                               lw=1.2, ls='--', zorder=5))
    du, dv = off
    ax.annotate('', xy=(u, v), xytext=(u + du, v + dv),
                arrowprops=dict(arrowstyle='-', color=COL['ink'], lw=0.8), zorder=6)
    ax.text(u + du, v + dv, ' %d  %s ' % (step, label), fontsize=fs, ha='center', va='center', zorder=7,
            bbox=dict(boxstyle='round,pad=0.25', fc='white', ec=COL['ink'], lw=0.8))


def finish(ax, title, view, note=None):
    ax.set_aspect('equal')
    ax.autoscale_view()
    ax.margins(0.12)
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    side = 'seen from the FRONT (wearer\'s right is on your left)' if view == 'front' else \
        'seen from BEHIND (wearer\'s right is on your right)'
    ax.set_title(title + '\n' + side, fontsize=15, fontweight='bold', loc='left')
    if note:
        ax.text(0.0, -0.02, note, transform=ax.transAxes, fontsize=11.5, va='top', ha='left', color='#495057')


def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import matplotlib.patches as mp
    from matplotlib.lines import Line2D

    P = load_stl(os.path.join(SPLIT, 'eye_back_wood.stl'))
    C = load_stl(os.path.join(SPLIT, 'eye_back_cup.stl'))
    A = load_stl(os.path.join(SPLIT, 'eye_backplate_alu.stl'))
    F = load_stl(os.path.join(SPLIT, 'ref_master_front.stl'))
    if '--audit' in sys.argv:
        audit(P, C)
    EAR = ear_holes(A)

    fig = plt.figure(figsize=(15, 30), dpi=110)
    gs = fig.add_gridspec(4, 2, hspace=0.16, wspace=0.05, top=0.94, bottom=0.02, left=0.02, right=0.98)
    fig.suptitle('The eye: every fastener hole, by assembly step (eye-assembly-screws.md)', fontsize=21,
                 fontweight='bold', x=0.02, ha='left')

    # A. oak front, face up
    ax = fig.add_subplot(gs[0, 0])
    draw_segments(ax, section(F, 0.4), 'front', lw=0.5)
    draw_segments(ax, section(F, 9.0), 'front', lw=0.4, alpha=0.5)
    offs = {62: (0, 14), 19.5: (0, -13), -19.3: (0, -12)}
    for x, y, what, depth in FRONT:
        u_off = (-14 if y > 0 else 14, offs[x][1])
        mark(ax, x, y, 'clear', 7, what.replace(' x ', 'x') + ' cap', 'front', d=3.2, csk=5.2, off=u_off)
    finish(ax, 'Oak front, its face', 'front',
           'Ø3.2 through, Ø5.2 counterbore for the cap head. The screw only passes through here.')

    # B. oak plate, split face up
    ax = fig.add_subplot(gs[0, 1])
    draw_segments(ax, section(P, -0.3), 'front', lw=0.5)
    draw_segments(ax, section(P, -9.0), 'front', lw=0.4, alpha=0.45)
    for x, y, what, depth in FRONT:
        mark(ax, x, y, 'pilot', 7, 'Ø2.1×%.1f' % depth, 'front', d=2.1, off=(-13 if y > 0 else 13, 7 if x > 0 else -8))
    for x, y in M3:
        inward = 12 if y > 0 else -12
        mark(ax, x, y, 'clear', 6, 'M3x20 csk', 'front', d=3.4, csk=6.6, off=(inward, -7 if x > 40 else 6))
    finish(ax, 'Oak eye-back plate, split face (motor side)', 'front',
           'Orange: drill Ø2.1 to the depth shown, from the T2 mark. The M3 heads sit in their countersinks.')

    # C. oak plate, back up
    ax = fig.add_subplot(gs[1, 0])
    draw_segments(ax, section(P, -14.6), 'back', lw=0.5)
    draw_segments(ax, section(P, -12.6), 'back', lw=0.4, alpha=0.45)
    for x, y in BACKP:
        mark(ax, x, y, 'pilot', 8, 'Ø2.1×6.8', 'back', d=2.1, off=(12 if y > 0 else -12, -9 if x < -20 else 9))
    for x, y in M3:
        mark(ax, x, y, 'clear', 6, 'M3 exits', 'back', d=3.4, off=(10 if y > 0 else -10, 7))
    finish(ax, 'Oak eye-back plate, its back (seats on the cup)', 'back',
           'The four pilots are in the flat seat under the ring, for the 2.0 back plate.')

    # D. cup, rim up
    ax = fig.add_subplot(gs[1, 1])
    draw_segments(ax, section(C, -15.25), 'front', lw=0.6)
    draw_segments(ax, section(C, -22.5), 'front', lw=0.4, alpha=0.5)
    for i, (x, y) in enumerate(M3):
        mark(ax, x, y, 'pilot', 6, 'Ø2.5×6.8', 'front', d=2.5, off=(-12 if y > 0 else 12, 8 if i % 2 else -8))
    poff = {'H1': (-12, 9), 'H2': (13, -2), 'H3': (13, 8)}
    for k, (x, y) in POSTS.items():
        mark(ax, x, y, 'pilot', 4, 'Ø1.6×%s %s' % ('4.6' if k == 'H2' else '5.0', k), 'front', d=1.6, off=poff[k])
    for x, y in EYE:
        mark(ax, x, y, 'nut', 3, 'M3 nut', 'front', off=(-12 if y > 0 else 12, -2))
    finish(ax, 'Oak cup, rim side (looking in)', 'front',
           'H2 only 4.6 deep: 1.0 of oak under a 5.0 pilot. Nuts sit under the board: fit the eye first.')

    # E. cup, back up
    ax = fig.add_subplot(gs[2, 0])
    draw_segments(ax, section(C, -15.25), 'back', lw=0.6)
    draw_segments(ax, section(C, -28.4), 'back', lw=0.5, alpha=0.6)
    for x, y in EYE:
        mark(ax, x, y, 'clear', 3, 'fishing eye M3 csk', 'back', d=3.4, off=(0, 13))
    finish(ax, 'Oak cup, its back (the elastic side)', 'back',
           'Bolts in from here, through the eye\'s own countersinks; nuts in the hex pockets inside.')

    # F. 2.0 aluminium back plate, rear face up (as you screw it on)
    ax = fig.add_subplot(gs[2, 1])
    draw_segments(ax, section(A, -13.9), 'back', lw=0.8, color=COL['ink'])
    for x, y in BACKP:
        lo = x < -20
        mark(ax, x, y, 'clear', 8, 'M2.5x8\n+ washer', 'back', d=3.4, fs=11,
             off=(0, -15) if lo else ((10 if y > 0 else -10), -26))
    for x, y in EAR:
        inner = abs(y) < 40
        lab = 'M3x12\ninner' if inner else 'M3x16\nouter'
        mark(ax, x, y, 'clear', 9, lab, 'back', d=3.4, fs=11,
             off=((-4 if y > 0 else 4) if inner else (6 if y > 0 else -6), 12))
    finish(ax, '2.0 aluminium eye back plate, rear face', 'back',
           'All eight are Ø3.4 clearance. Step 9 bolts thread into the saddle (PLA), not the oak.')
    ax.set_xlim(-55, 55); ax.set_ylim(-48, 14)

    # G. drive parts
    ax = fig.add_subplot(gs[3, 0])
    loops = link_loops()
    if loops:
        place = {'link_upper_flat': (0, 0), 'link_lower_flat': (0, -12), 'socket_flat': (0, -26), 'yaw_crank_flat': (14, -44)}
        names = {'link_upper_flat': 'upper lid link', 'link_lower_flat': 'lower lid link',
                 'socket_flat': 'horn socket (x2)', 'yaw_crank_flat': 'yaw crank'}
        for n, (dx, dy) in place.items():
            for l in loops[n]:
                a = np.array(l)
                ax.plot(a[:, 0] + dx, a[:, 1] + dy, color=COL['ink'], lw=1.0)
            ax.text(dx - 4, dy + 5.2, names[n], fontsize=12, fontweight='bold')
        for dy in (0, -12):                                  # the links' Ø2.2 crank-screw hole, at their origin
            ax.add_patch(mp.Circle((0, dy), 1.1, fc='white', ec=COL['clear'], lw=2.0, zorder=5))
            ax.text(-11, dy - 0.5, '1  M2x4 →', fontsize=11.5, ha='center', va='center',
                    bbox=dict(boxstyle='round,pad=0.2', fc='white', ec=COL['ink'], lw=0.8))
        ax.add_patch(mp.RegularPolygon((9, -26), 4, radius=1.5, fc=COL['glue'], ec=COL['ink'], zorder=5))
        ax.text(22, -27, '1  click pin glued', fontsize=11.5, ha='center',
                bbox=dict(boxstyle='round,pad=0.2', fc='white', ec=COL['ink'], lw=0.8))
        ax.text(23.2, -52, '1  Ø3.3: yaw rod ball pin\n(no screw)', fontsize=11, ha='center')
        ax.set_xlim(-18, 36); ax.set_ylim(-57, 8)
    ax.set_aspect('equal'); ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title('2 mm aluminium drive parts (actual size ratio, not to the other maps)', fontsize=15,
                 fontweight='bold', loc='left')
    ax.text(0.0, -0.02, 'Drill the eight T2 marks Ø2.2. The M2x4 goes through the link into the printed lid crank.',
            transform=ax.transAxes, fontsize=11.5, va='top', color='#495057')

    # H. legend
    ax = fig.add_subplot(gs[3, 1])
    ax.axis('off')
    items = [
        (Line2D([], [], marker='o', ms=17, mfc=COL['pilot'], mec=COL['ink'], ls=''),
         'PILOT: the screw cuts its own thread.\nNo tap, no insert. Wax it, drive by hand.'),
        (Line2D([], [], marker='o', ms=17, mfc='white', mec=COL['clear'], mew=2.5, ls=''),
         'CLEARANCE: the screw only passes through.'),
        (Line2D([], [], marker='o', ms=24, mfc='none', mec=COL['clear'], ls='', markeredgewidth=1.3),
         'dashed ring: countersink or counterbore\nfor the head'),
        (Line2D([], [], marker='h', ms=20, mfc='#e5dbff', mec=COL['nut'], mew=2.2, ls=''),
         'NUT POCKET: hex, the nut can\'t turn'),
        (Line2D([], [], marker='D', ms=13, mfc=COL['glue'], mec=COL['ink'], ls=''),
         'GLUE: a pin glued in, no screw'),
        (Line2D([], [], marker='s', ms=15, mfc='#ffe066', mec=COL['ink'], ls=''),
         'INSERT: none anywhere in the oak eye'),
    ]
    ax.legend([i[0] for i in items], [i[1] for i in items], loc='upper left', fontsize=14, frameon=False,
              labelspacing=1.3, borderpad=0.2, handletextpad=1.0)
    steps = ('Steps (tables in the .md):\n'
             ' 1  drive parts on the bench (glue cures)\n'
             ' 2  drill every pilot (checklist)\n'
             ' 3  fishing eye onto the cup\n'
             ' 4  board onto the cup\'s posts\n'
             ' 5  motors into the plate (no screws)\n'
             ' 6  plate onto the cup, 4 x M3x20 csk\n'
             ' 7  core, pitch seat + axle, oak front\n'
             ' 8  2.0 back plate, 4 x M2.5x8\n'
             ' 9  on the crown: ears to the saddle')
    ax.text(0.0, 0.38, steps, fontsize=14, va='top', family='monospace', transform=ax.transAxes)
    fig.savefig(OUT)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
