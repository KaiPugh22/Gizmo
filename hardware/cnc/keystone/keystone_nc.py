"""
The keystone cover on its own oak blank: side 1 (the inside up), the whole blank turned over like a page, side 2 (the
outer face up). ONE program per side (skill, 2026-12-11), and side 2 twice, complete both times: with the star chart
and without it (the engraving is the one optional pass). Built on block1's pipeline the way band_plate1/plate1_nc.py
built the plate1 covers (the same L section, curved face, countersink and star chart), held as every oak job since
2026-12-09 (tape plus clamps, no tabs), and passed through today's Z1 rules on the way out. README.md beside this file.

    ~/.local/share/crown-cad/bin/python -I -B hardware/cnc/keystone/prep.py [--stock W L T]    first
    ~/.local/share/crown-cad/bin/python -I -B hardware/cnc/keystone/keystone_nc.py              then this
    ~/.local/share/crown-cad/bin/python -I -B hardware/cnc/keystone/check.py                    then the proof

Writes nc/keystone_1_TOP_inside_up.cnc, nc/keystone_2_BOTTOM_face_up_with_star_chart.cnc,
nc/keystone_2_BOTTOM_face_up_no_star_chart.cnc and nc/keystone_build.json. Every file is written to a scratch folder
first and moved into nc/ only when the whole build has passed; an older file there that differs is copied to
nc/superseded/ first (cp -n style: an existing backup is never overwritten).
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
JOB = os.path.join(HERE, 'job')
OUT = os.path.join(HERE, 'nc')
B1 = os.path.normpath(os.path.join(HERE, '..', 'block1'))
EBD = os.path.normpath(os.path.join(HERE, '..', 'eye_back'))
OAK = os.path.normpath(os.path.join(HERE, '..', 'wing_oak'))
SCRATCH = os.environ.get('KEYSTONE_SCRATCH') or os.path.join(tempfile.gettempdir(), 'keystone_nc')
os.environ['BLOCK1_LAYOUT'] = os.path.join(JOB, 'layout.json')
for p in (B1, EBD):
    sys.path.insert(0, p)

NAME = 'keystone'
F_TOP = 'keystone_1_TOP_inside_up.cnc'
F_BOT_E = 'keystone_2_BOTTOM_face_up_with_star_chart.cnc'
F_BOT_N = 'keystone_2_BOTTOM_face_up_no_star_chart.cnc'
F_FILL = 'keystone_filler_print_before_the_turn.stl'
REACH = 17.0                # T20's flutes below its tip (it sticks out 20)
OVERLAP = 1.0               # each side's outline runs this far past the middle of the part's thickness
SKIN = 2.0                  # wood left between side 2's outline and side 1's cuts until the free cut (skill, 2026-12-06)
FREE_STEP = 1.0             # the free cut steps through that skin 1 mm at a time (skill, 2026-12-04)
FILM = 0.3                  # the free cut's last level but one stops this short of side 1's slot: the part still held
MEET_PAST = 0.7             # the last level goes this far past side 1's slot (a zero 0.5 off still frees it)
FACE_T = 0.5                # faced off side 1 first
FACE_B = 0.5                # and off side 2 after the turn (skill, 2026-12-09: both faces 0.5 at least)
LEVEL_TOP = 3.2             # roughing levels inside the outline, side 1 (eye_back's LEVEL_MAX)
LEVEL_BOT = 2.0             # side 2, the show face: the one surface pass never meets more than this of terrace
CSK_DEPTHS = (0.5, 1.0)     # T3 tip steps below the face before the last pass, which reaches the cone's narrow end
T3_FLUTE, T3_TIP_R = 1.54, 0.05
S_T3, F_T3, F_T3_DOWN = 10000, 600, 100
AIR_MIN = 0.05              # mm3 (wing_oak: block1's 0.5 dropped real passes)
Z_MAX = 600                 # the Z1's Z axis (machine-setup.md: gamma_max_rate 600)
F_DOWN = 360                # a straight move down that was a rapid: as block1's plunges
MARGIN = 0.3                # no rapid within this of the wood: below this over the faced face, rapids become feeds
FIRST_OVER = 1.0            # in each tool block the first move down below this over the faced face is a feed
SHIFTS = ((0.5, 0, 0), (-0.5, 0, 0), (0, 0.5, 0), (0, -0.5, 0), (0, 0, -0.5),
          (0.5, 0, -0.5), (-0.5, 0, -0.5), (0, 0.5, -0.5), (0, -0.5, -0.5))   # the zero-off audit, XY with Z too
TOUCH = None                # filled in build(): the Z touch-off spot, the blank's middle
MARK = '(=== %s ===)'


def levels(depth, first, step):
    n = max(1, math.ceil((depth - first) / step - 1e-9))
    return [round(first + (depth - first) * (k + 1) / n, 3) for k in range(n)]


def code(s):
    return re.sub(r'\(.*?\)', '', s).strip().upper()


def words(c):
    return dict((k, float(v)) for k, v in re.findall(r'([XYZIJFS])([-+]?(?:\d+\.?\d*|\.\d+))', c))


def gmode(c):
    gs = [int(g) for g in re.findall(r'G0*(\d+)', c) if int(g) in (0, 1, 2, 3)]
    return gs[-1] if gs else None


def set_f(s, f):
    cm = re.search(r'\(.*\)', s)
    body = re.sub(r'\s*F[-+]?(?:\d+\.?\d*|\.\d+)', '', re.sub(r'\(.*\)', '', s)).rstrip()
    return body + ' F%d' % round(f) + ((' ' + cm.group(0)) if cm else '')


# ------------------------------------------------------------------------------------------------ the countersink
def floors(EB, RN, P, side, env, sil, start, title):
    """eye_back_nc.floors (each flat level of 40 mm2 or more cut at its exact height, after the roughing), inside the
    outline only: the outline stays last on both sides. Side 1's tuck rebates at the two ends were left 0.47 high
    without it."""
    import numpy as np
    z = np.round(env[sil] / 0.05) * 0.05
    u, c = np.unique(z, return_counts=True)
    flat = [float(a) for a, n in zip(u, c) if n * RN.PX ** 2 >= EB.FLOOR_MIN]
    depths = sorted(set(round((RN.T - a - 0.005) if side == 'top' else (a - 0.005), 3) for a in flat))
    depths = [d for d in depths if d > start + 0.05]
    out = []
    keep = RN.VLEAVE, RN.LEAVE
    RN.VLEAVE, RN.LEAVE = 0.0, 0.03
    try:
        for d in depths:
            out += RN.ring_section(P, side, [d], [d], '%s: floor at %.2f, exact' % (title, d), z_start=start, which='inside')
    finally:
        RN.VLEAVE, RN.LEAVE = keep
    return out, depths


def countersink(H, c):
    """T3 (90 deg) on circles whose 45 deg flank lies on the countersink's own cone: tip at model z_t, orbit
    rp = z_apex - z_t - tip radius. Steps CSK_DEPTHS below the face, then the last pass with its tip at the cone's narrow
    end, so the whole cone is cut down to the hole. There the flute (1.54) still reaches 0.04 past the face (the cone is
    1.50 deep): no wood above T3's flutes anywhere round it (skill, 2026-12-06). The face round this hole is flat (the
    cover's crown), so nothing else stands near."""
    z_apex = c['z_narrow'] + c['r_hole']
    tips = [c['z_face'] + d for d in CSK_DEPTHS] + [c['z_narrow']]
    if tips[-1] - T3_FLUTE > c['z_face'] - 0.02:
        raise SystemExit('the countersink is deeper than T3 reaches with its flutes: %.2f' % (tips[-1] - c['z_face']))
    x, y, zf = H.to_m('bottom', c['x'], c['y'], c['z_face'])
    out = ['(the countersink, %.1f across at the face, %.2f deep: T3 tip %s below the face, on the cone)'
           % (2 * (z_apex - c['z_face']), c['z_narrow'] - c['z_face'], ', '.join('%.2f' % (t - c['z_face']) for t in tips)),
           'G0 X%.3f Y%.3f' % (x, y), 'G0 Z%.3f' % (zf + 1.0)]
    for zt in tips:
        rp = z_apex - zt - T3_TIP_R
        _, _, zm = H.to_m('bottom', c['x'], c['y'], zt)
        out += ['G1 X%.3f Y%.3f F%d' % (x + rp, y, F_T3), 'G1 Z%.3f F%d' % (zm, F_T3_DOWN),
                'G3 X%.3f Y%.3f I%.3f J0 F%d' % (x + rp, y, -rp, F_T3), 'G1 X%.3f Y%.3f' % (x, y)]
    out.append('G0 Z15.0')
    return out, dict(tips_below_face=[round(t - c['z_face'], 3) for t in tips], orbit=[round(z_apex - t - T3_TIP_R, 3) for t in tips])


# ------------------------------------------------------------------------------------------------ today's Z1 rules
def plain_text(s):
    """A comment's inner text with no brackets and no ';' (wing_oak/oak_nc.plain_text)."""
    s = s.replace(';', ',').replace('(', '[').replace(')', ']')
    while True:
        t = re.sub(r'\s*\[([^\[\]]*)\]', r', \1,', s)
        if t == s:
            break
        s = t
    for pat, rep in ((r',\s*,', ','), (r',\s*,', ','), (r',\s*([.:])', r'\1'), (r',\s+-\s', ' - '), (r':\s*,\s*', ': '),
                     (r'^\s*,\s*', ''), (r'\s*,\s*$', '')):
        s = re.sub(pat, rep, s)
    return s.replace('[', '').replace(']', '')


def plain_lines(lines):
    out = []
    for q in lines:
        q = re.sub(r'\(safe entry, (?:rapid|plunge): ([\d.]+) into wood(, ramped)?\)',
                   lambda m: '(safe entry: down to the wood at a feed, then %s into it%s)' % (m.group(1), ', ramped' if m.group(2) else ', in pecks'), q)
        if '(' in q or ')' in q:
            i = q.index('(') if '(' in q else len(q)
            j = q.rindex(')') if ')' in q else len(q)
            q = (q[:i].rstrip() + ' ' if q[:i].strip() else '') + '(' + plain_text(q[i + 1:j]) + ')'
        out.append(q)
    return out


def xy_first_after_m6(lines):
    """After every M6 the spindle is parked over the tool setter (back right, G53 Z-20): no Z move before the first XY
    move. Z-only moves there are dropped and the highest of them goes onto that XY rapid (wing_oak/oak_nc's rule)."""
    out, armed, pend, n = [], False, [], 0
    for s in lines:
        c = code(s)
        if re.match(r'T\d+\s*M6', c):
            armed, pend = True, []
            out.append(s)
            continue
        if armed:
            w = words(c)
            if 'X' in w or 'Y' in w:
                armed = False
                if pend:
                    if gmode(c) not in (0, None) or 'Z' in w:
                        raise SystemExit('the first XY move after a tool change is not a plain rapid: %s' % s)
                    s = 'G0 X%.3f Y%.3f Z%.1f' % (w['X'], w['Y'], max(pend))
                    n += 1
            elif 'Z' in w:
                if gmode(c) not in (0, None):
                    raise SystemExit('a feed move over the tool setter: %s' % s)
                pend.append(w['Z'])
                continue
        out.append(s)
    return out, n


def convert_low_rapids(lines, z_face):
    """Every rapid that goes below z_face + MARGIN (z_face: the side's faced face, the highest wood once the facing is
    done) other than a straight lift becomes a feed: straight down at F_DOWN, any other way at 1200 or slower so Z stays
    under Z_MAX (skill, 2026-12-12, "the originals keep the restarts' rapid rules"; resume_menu.convert_low_rapids). The
    following lines keep the mode and feed they ran at. Returns (lines, count)."""
    lim = z_face + MARGIN
    out, n = [], 0
    m_in, m_out, f_in, f_out, pos = 0, 0, None, None, [None, None, None]
    for s in lines:
        c = code(s)
        w = words(c)
        g = gmode(c)
        if not any(k in w for k in 'XYZ') or re.match(r'G(28|53)\b', c):
            if g is not None:
                m_in = m_out = g
            if 'F' in w:
                f_in = f_out = w['F']
            out.append(s)
            continue
        mode = g if g is not None else m_in
        new = [w.get(k, pos[j]) for j, k in enumerate('XYZ')]
        if mode == 0 and None not in pos and None not in new:
            flat = abs(new[0] - pos[0]) < 1e-6 and abs(new[1] - pos[1]) < 1e-6
            if min(pos[2], new[2]) < lim - 1e-9 and not (flat and new[2] >= pos[2] - 1e-9):
                if flat:
                    fr = F_DOWN
                else:
                    dl = math.sqrt(sum((a - b) ** 2 for a, b in zip(new, pos)))
                    dz = abs(new[2] - pos[2])
                    fr = 1200 if dz < 1e-9 or 1200 * dz / dl <= Z_MAX else math.floor(Z_MAX * dl / dz)
                coords = ' '.join('%s%s' % (k, re.search(k + r'([-+]?(?:\d+\.?\d*|\.\d+))', c).group(1)) for k in 'XYZ' if k in w)
                if flat and pos[2] > lim + 0.05 + 1e-9:          # straight down from above: a rapid to just over the line first
                    out.append('G0 Z%.3f' % (lim + 0.05))
                out.append('G1 %s F%d (was a rapid: a feed below %.1f over the faced face)' % (coords, fr, MARGIN))
                n += 1
                m_in, m_out, f_out = 0, 1, fr
                pos = new
                continue
        line = s
        if g is None and m_out != mode:
            line = 'G%d %s' % (mode, line.strip())
        m_in = m_out = mode
        if 'F' in w:
            f_in = f_out = w['F']
        elif mode in (1, 2, 3) and f_in is not None and f_out != f_in:
            line = set_f(line, f_in)
            f_out = f_in
        out.append(line)
        pos = new
    return out, n


def first_down_feed(lines, z_face):
    """In every tool block, the first move that comes down below z_face + FIRST_OVER is a feed: a rapid there (it is
    always straight down) is split into a rapid to z_face + FIRST_OVER and a feed on to its end (caps72_continue's rule).
    The lines after it keep the mode and feed they ran in. Returns (lines, count)."""
    lim = z_face + FIRST_OVER
    out, armed, n = [], True, 0
    m_prog, m_mach, f_prog, f_mach, pos = 0, 0, None, None, [None, None, None]
    for s in lines:
        c = code(s)
        if re.match(r'T\d+\s*M6', c):
            armed = True
        w = words(c)
        g = gmode(c)
        motion = any(k in w for k in 'XYZ') and not re.match(r'G(28|53)\b', c)
        if not motion:
            if g is not None:
                m_prog = m_mach = g
            if 'F' in w:
                f_prog = f_mach = w['F']
            out.append(s)
            continue
        mode = g if g is not None else m_prog
        new = [w.get(k, pos[j]) for j, k in enumerate('XYZ')]
        if armed and new[2] is not None and pos[2] is not None and new[2] < lim - 1e-9 and new[2] < pos[2] - 1e-9:
            armed = False
            if mode == 0:
                if None in pos or abs(new[0] - pos[0]) > 1e-6 or abs(new[1] - pos[1]) > 1e-6:
                    raise SystemExit('the first move down in a tool block is not straight down: %s' % s)
                if pos[2] > lim + 1e-9:
                    out.append('G0 Z%.3f' % lim)
                out.append('G1 Z%.3f F%d (the first move down in this tool block: a feed)' % (new[2], F_DOWN))
                n += 1
                m_prog, m_mach, f_mach = 0, 1, F_DOWN
                pos = new
                continue
        line = s
        if g is None and m_mach != mode:
            line = 'G%d %s' % (mode, line.strip())
        m_prog = m_mach = mode
        if 'F' in w:
            f_prog = f_mach = w['F']
        elif mode in (1, 2, 3) and f_prog is not None and f_mach != f_prog:
            line = set_f(line, f_prog)
            f_mach = f_prog
        out.append(line)
        pos = new
    return out, n


def cap_z_feed(lines, zmax=Z_MAX):
    """band_plate1/plate1_nc.cap_z_feed: lower F on any G1/G2/G3 whose Z part would pass zmax, the program's F back on
    the next feed move. F words only."""
    x = y = z = None
    mode, want, sent, n = 0, None, None, 0
    out = []
    for ln in lines:
        c = code(ln)
        if not c:
            out.append(ln)
            continue
        g = gmode(c)
        if g is not None:
            mode = g
        w = words(c)
        if 'F' in w:
            want = w['F']
        nx, ny, nz = w.get('X', x), w.get('Y', y), w.get('Z', z)
        moving = any(k in w for k in 'XYZ') and not re.match(r'G(28|53)\b', c)
        if mode in (1, 2, 3) and moving and want is not None and None not in (x, y, z, nx, ny, nz):
            dz = abs(nz - z)
            if mode == 1:
                L = math.sqrt((nx - x) ** 2 + (ny - y) ** 2 + dz ** 2)
            else:
                cx, cy = x + w.get('I', 0.0), y + w.get('J', 0.0)
                r = math.hypot(x - cx, y - cy)
                a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
                sweep = (a1 - a0) % (2 * math.pi) if mode == 3 else (a0 - a1) % (2 * math.pi)
                if sweep < 1e-9:
                    sweep = 2 * math.pi
                L = math.hypot(r * sweep, dz)
            f = want
            if dz > 1e-9 and L > 0 and want * dz / L > zmax + 1e-6:
                f = math.floor(zmax * L / dz)
                n += 1
            if f != sent:
                ln = set_f(ln, f)
                sent = f
        elif 'F' in w:
            sent = w['F']
        if moving:
            x, y, z = nx, ny, nz
        out.append(ln)
    return out, n


def deslam(path, side, N, EC, surf0=None):
    """band_plate1/deslam.py's rule on one program, with the XY-and-Z-low shifts too: a rapid that would meet wood with
    the zero 0.5 off becomes a feed, line for line. Returns the count."""
    import numpy as np
    m = (lambda x, y: (x, y)) if side == 'top' else N.bottom_xy
    n_fixed = 0
    for _round in range(6):
        pts = []
        ln = open(path).read().splitlines()
        for sh in SHIFTS:
            _, rap, _ = EC.simulate(ln, m, sh, surf=None if surf0 is None else surf0.copy())
            pts += [(c[0] - sh[0], c[1] - sh[1], c[2] - sh[2]) for c in rap if c[4] > 0.1]
        if not pts:
            return n_fixed
        P = np.array(pts)
        st, hit, last = {}, set(), None
        for i, l in enumerate(ln):
            mv, _, _ = N.moves([l], st)
            for q in mv:
                if q[0] is None:
                    continue
                if q[4] and last is not None:
                    a, b = np.array(last[:3], float), np.array(q[:3], float)
                    ab = b - a
                    L2 = float(ab @ ab)
                    t = np.zeros(len(P)) if L2 < 1e-12 else np.clip(((P - a) @ ab) / L2, 0.0, 1.0)
                    if np.any(np.linalg.norm(a + t[:, None] * ab - P, axis=1) < 0.16):
                        hit.add(i)
                last = q
        if not hit:
            raise SystemExit('deslam: could not find the rapids in %s' % path)
        out, mode, f_mod, pos, restore = [], 0, None, [None, None, None], False
        for i, l in enumerate(ln):
            c = code(l)
            w = words(c)
            g = gmode(c)
            new = [w.get(k, pos[j]) for j, k in enumerate('XYZ')]
            if i in hit:
                down = None not in pos and abs(new[0] - pos[0]) < 1e-6 and abs(new[1] - pos[1]) < 1e-6 and new[2] < pos[2]
                if down:
                    fr = F_DOWN
                else:
                    dl = math.sqrt(sum((a - b) ** 2 for a, b in zip(new, pos))) if None not in pos else 0
                    dz = abs(new[2] - pos[2]) if None not in pos else 0
                    fr = 1200 if dl < 1e-9 or 1200 * dz / dl <= Z_MAX else math.floor(Z_MAX * dl / dz)
                out.append(re.sub(r'\bG0\b', 'G1', l.split('(')[0]).rstrip() + ' F%d (was a rapid: a feed in case the zero is off)' % fr)
                n_fixed += 1
                restore, mode, pos = True, 1, new
                continue
            if g is not None:
                mode = g
            if restore and re.search(r'[XYZ]', c):
                if g is None:
                    l = 'G0 ' + l.strip()
                    mode = 0
                elif mode in (1, 2, 3) and 'F' not in w and f_mod is not None:
                    l = set_f(l, f_mod)
                restore = False
            if 'F' in w:
                f_mod = w['F']
            pos = new
            out.append(l)
        open(path, 'w').write('\n'.join(out) + '\n')
    raise SystemExit('deslam: rapids into wood with the zero off are still left in %s' % path)


def feed_by_load(path, side, before=()):
    r = subprocess.run([sys.executable, '-I', '-B', os.path.join(B1, 'feed_by_load.py'), path, '--side', side, '--out', path] +
                       (['--before', ','.join(before)] if before else []), capture_output=True, text=True, env=dict(os.environ))
    if r.returncode:
        raise SystemExit('feed_by_load failed on %s: %s' % (path, r.stderr[-800:]))
    return (r.stdout.strip().splitlines() or [''])[-1]


def nc_time(path):
    r = subprocess.run([sys.executable, '-I', '-B', os.path.join(B1, 'nc_time.py'), path], capture_output=True, text=True)
    m = re.search(r':\s*([\d.]+) min', r.stdout.splitlines()[0] if r.stdout else '')
    return float(m.group(1)) if m else None


# ------------------------------------------------------------------------------------------------ review fixes, 2026-12-12
FINE = 0.05                 # the grid the edge pass and the link guard work on
EDGE_U = 3.35               # the edge pass's widest reach inside the silhouette (the R3 round plus a step)
EDGE_STEP = 0.25            # its contours, this far apart
EDGE_OUT = 0.1              # its outermost rim stays this far inside the silhouette: centres to silhouette + R - 0.1
GOUGE_TOL = 0.02            # a link that dips this far under the drop-cutter height is split
F_EDGE = 1200
FILLER_CLEAR = 0.3          # the filler stands this far short of the part's inside (the tape on its two faces)
FILLER_IN = 0.5             # and this far inside the silhouette


def fine_envelopes(N):
    """N.envelopes() on the FINE grid (the carve model: plain cover, the hole plugged)."""
    keep = N.PX
    N.PX = FINE
    try:
        return N.envelopes()
    finally:
        N.PX = keep


def disk(r, px=FINE):
    import numpy as np
    n = int(math.ceil(r / px))
    yy, xx = np.mgrid[-n:n + 1, -n:n + 1]
    return np.hypot(xx, yy) * px <= r


def cl_map(side, env, r, outside=None):
    """Drop-cutter height of a flat bit of radius r over env (model z), as MACHINE Z, on env's grid. outside: the wood
    beyond the part (model z of its top for side 1, of its bottom for side 2), else nothing is there."""
    import numpy as np
    from scipy.ndimage import maximum_filter, minimum_filter
    fin = np.isfinite(env)
    if side == 'top':
        ob = np.where(fin, env, -1e9 if outside is None else outside)
        return maximum_filter(ob, footprint=disk(r), mode='constant', cval=-1e9) - RN_T[0]
    ob = np.where(fin, env, 1e9 if outside is None else outside)
    return -minimum_filter(ob, footprint=disk(r), mode='constant', cval=1e9)


RN_T = [None]               # the blank's thickness, set in build()


def sample(M, side, X, Y, W):
    """Machine X, Y -> the nearest cell of a model-frame map M (FINE grid)."""
    import numpy as np
    mx = np.asarray(X, float) if side == 'top' else W - np.asarray(X, float)
    i = np.clip((mx / FINE).astype(int), 0, M.shape[0] - 1)
    j = np.clip((np.asarray(Y, float) / FINE).astype(int), 0, M.shape[1] - 1)
    return M[i, j]


def no_gouge_links(lines, side, cl_small, cl_full, W):
    """Review finding 3: a straight G1 that changes XY and Z together between two drop-cutter points can cut the top of a
    wall it steps off (side 1, line 7377 of the 22:29 build: 0.18 into the flange's inner wall). Every such move that
    dips more than GOUGE_TOL under the drop-cutter height anywhere along it becomes: up first (if the next point is
    higher), across at the safe height, then down. Returns (lines, count)."""
    import numpy as np
    out, pos, mode, n = [], [None, None, None], 0, 0
    for s in lines:
        c = code(s)
        w = words(c)
        g = gmode(c)
        if g is not None:
            mode = g
        if not any(k in w for k in 'XYZ') or re.match(r'G(28|53)\b', c):
            out.append(s)
            continue
        new = [w.get(k, pos[j]) for j, k in enumerate('XYZ')]
        if mode == 1 and None not in pos and None not in new and 'Z' in w and ('X' in w or 'Y' in w):
            dxy = math.hypot(new[0] - pos[0], new[1] - pos[1])
            if dxy > 1e-6 and abs(new[2] - pos[2]) > 1e-6:
                k = max(2, int(math.ceil(dxy / 0.025)) + 1)
                t = np.linspace(0, 1, k)
                X = pos[0] + (new[0] - pos[0]) * t
                Y = pos[1] + (new[1] - pos[1]) * t
                Z = pos[2] + (new[2] - pos[2]) * t
                if np.any(Z < sample(cl_small, side, X, Y, W) - GOUGE_TOL):
                    zs = max(pos[2], new[2], float(np.max(sample(cl_full, side, X, Y, W))) + 0.01)
                    fw = ' F%d' % round(w['F']) if 'F' in w else ''
                    seq = []
                    if zs > pos[2] + 1e-4:
                        seq.append('G1 Z%.3f%s' % (zs, fw))
                        fw = ''
                    seq.append('G1 X%.3f Y%.3f%s' % (new[0], new[1], fw))
                    if new[2] < zs - 1e-4:
                        seq.append('G1 Z%.3f' % new[2])
                    seq[0] += ' (no diagonal through a wall top: up, across, down)'
                    out += seq
                    n += 1
                    pos = new
                    continue
        out.append(s)
        pos = new
    return out, n


def edge_pass(N, RN, H, EC, side, env, outline_lines, title):
    """Review finding 2: the rounds on the part's edges (R3 and R1.5 on the outer face, R1.5 on the flange's inside top
    edge, the rounded ends). Roughing, the 3D finish and the outline all keep the bit's centre inside the silhouette or
    cut straight down at it, so the rounds came out as square shoulders. After the outline, with the part still held,
    T20 runs contours of the silhouette EDGE_STEP apart, from EDGE_U inside it out to EDGE_OUT inside it (centres out to
    silhouette + R - EDGE_OUT, inside the slot the outline left), each point at its drop-cutter height over the model
    and over the wood beyond it as the outline left it (the slot floor and the frame: never deeper than the slot). Side
    2's slot floor sits below the feet of the long rounds (7.57 and 6.07 over the bed against 7.87); where an end's round
    runs deeper than the slot, the rest stays for hand work and check.py measures it."""
    import numpy as np
    from scipy.ndimage import binary_fill_holes, distance_transform_edt
    W, L, T = N.W, N.L, N.T
    m = (lambda x, y: (x, y)) if side == 'top' else N.bottom_xy
    s_out, _, _ = EC.simulate(['T20M6'] + list(outline_lines), m)   # the outline alone (T20), on N's 0.1 grid, machine Z
    s_out = np.repeat(np.repeat(s_out, 2, axis=0), 2, axis=1)[:env.shape[0], :env.shape[1]]
    outside = (T + s_out) if side == 'top' else -s_out          # model z of the wood beyond the part, as the outline left it
    # the 0.1 grid leaves a one-cell sliver between the slot and the part where the cut touches the silhouette: the slot
    # is taken 0.15 wider each way (waste only: at most 0.15 more off the frame's wall)
    from scipy.ndimage import minimum_filter as _mnf, maximum_filter as _mxf
    if side == 'top':
        outside = _mnf(np.minimum(outside, T - FACE_T), size=7)  # the face is faced before
    else:
        outside = _mxf(np.maximum(outside, FACE_B), size=7)
    clm = cl_map(side, env, 3.175 / 2, outside)
    sil = binary_fill_holes(np.isfinite(env))
    sd = (distance_transform_edt(~sil) - distance_transform_edt(sil)) * FINE      # + outside, - inside, mm
    us = []
    u = EDGE_U
    while u > EDGE_OUT + 1e-6:
        us.append(round(u, 3))
        u -= EDGE_STEP
    us.append(EDGE_OUT)
    out = ['', '(%s - %d contours of the silhouette %.2f apart, from %.2f inside it out to the bit centre at the silhouette '
           'plus %.2f, each point at its drop-cutter height: the edge rounds)' % (title, len(us), EDGE_STEP, EDGE_U, 3.175 / 2 - EDGE_OUT),
           'G0 Z%.1f' % RN.SAFE, 'S%d M3' % RN.S_FINISH]
    n_pts = 0
    for u in us:
        d = 3.175 / 2 - u                                       # centre offset from the silhouette, + outside
        for lp in RN.contours(-sd, -d):                       # inside the offset curve is > level; the border pad is outside
            P = (np.asarray(lp, float) + 0.5) * FINE            # cell index -> model mm
            if len(P) < 8:
                continue
            seg = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
            if seg[-1] < 2.0:
                continue
            k = max(8, int(seg[-1] / 0.1))
            tt = np.linspace(0, seg[-1], k)
            Q = np.c_[np.interp(tt, seg, P[:, 0]), np.interp(tt, seg, P[:, 1])]
            i = np.clip((Q[:, 0] / FINE).astype(int), 0, clm.shape[0] - 1)
            j = np.clip((Q[:, 1] / FINE).astype(int), 0, clm.shape[1] - 1)
            Z = clm[i, j]
            if side != 'top':
                Q = np.c_[W - Q[:, 0], Q[:, 1]]
            Q = np.r_[Q, Q[:1]]
            Z = np.r_[Z, Z[:1]]
            out += ['G0 Z%.1f' % RN.SAFE, 'G0 X%.3f Y%.3f' % (Q[0, 0], Q[0, 1]), 'G1 Z%.3f F%d' % (Z[0], F_DOWN)]
            out += ['G1 X%.3f Y%.3f Z%.3f%s' % (q[0], q[1], z, ' F%d' % F_EDGE if kk == 0 else '') for kk, (q, z) in enumerate(zip(Q[1:], Z[1:]))]
            n_pts += len(Q)
    out.append('G0 Z%.1f' % RN.SAFE)
    return out, dict(contours=len(us), reach_inside=EDGE_U, centre_past_silhouette=round(3.175 / 2 - EDGE_OUT, 3), points=n_pts)


def filler_stl(env, W, T, path):
    """Review finding 5: after the free cut the part lies inside down on the tape, touching it only at its two arch tips,
    while 184 moves still run round it. A printed filler for side 1's cavity, put in before the turn with tape on both
    faces, carries its middle. Heightfield over the side-2 frame (X mirrored: print it flat face down, turn it over like
    a page and lay it shaped face down in the cavity), FILLER_CLEAR short of the part's inside, FILLER_IN inside the
    silhouette. Binary STL, 0.5 cells."""
    import numpy as np
    import struct
    from scipy.ndimage import binary_fill_holes, binary_erosion
    sil = binary_fill_holes(np.isfinite(env))
    foot = binary_erosion(sil, structure=disk(FILLER_IN), border_value=0)
    h = np.where(foot, (T - FACE_T) - np.where(np.isfinite(env), env, T) - FILLER_CLEAR, 0.0)
    h = h[::-1, :]                                              # side-2 frame: X mirrored
    s = 10                                                      # 0.5 cells: under 30k triangles (the A1 hangs on heavy meshes)
    nx, ny = h.shape[0] // s, h.shape[1] // s
    hc = h[:nx * s, :ny * s].reshape(nx, s, ny, s).min(axis=(1, 3))   # the lowest in each cell: never taller than the cavity
    on = hc >= 0.6
    tris = []
    c = FINE * s

    def quad(a, b, cc, dd):
        tris.append((a, b, cc)); tris.append((a, cc, dd))
    for i in range(nx):
        for j in range(ny):
            if not on[i, j]:
                continue
            x0, x1, y0, y1, z = i * c, (i + 1) * c, j * c, (j + 1) * c, float(hc[i, j])
            quad((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z))
            quad((x0, y0, 0), (x0, y1, 0), (x1, y1, 0), (x1, y0, 0))
            for (di, dj, p, q) in ((-1, 0, (x0, y1), (x0, y0)), (1, 0, (x1, y0), (x1, y1)), (0, -1, (x0, y0), (x1, y0)), (0, 1, (x1, y1), (x0, y1))):
                ii, jj = i + di, j + dj
                zn = float(hc[ii, jj]) if 0 <= ii < nx and 0 <= jj < ny and on[ii, jj] else 0.0
                if zn < z - 1e-9:
                    quad((p[0], p[1], zn), (q[0], q[1], zn), (q[0], q[1], z), (p[0], p[1], z))
    with open(path, 'wb') as f:
        f.write(b'keystone side-1 cavity filler'.ljust(80, b' '))
        f.write(struct.pack('<I', len(tris)))
        for a, b, cc in tris:
            A, B, C = np.array(a), np.array(b), np.array(cc)
            nn = np.cross(B - A, C - A)
            ln = np.linalg.norm(nn)
            nn = nn / ln if ln > 0 else nn
            f.write(struct.pack('<12fH', *nn, *A, *B, *C, 0))
    xs, ys = np.nonzero(on)
    return dict(file='nc/' + os.path.basename(path), triangles=len(tris), tallest=round(float(hc.max()), 2),
                footprint_mm2=round(float(on.sum() * c * c), 1),
                extent_side2_frame=[round(xs.min() * c, 2), round((xs.max() + 1) * c, 2), round(ys.min() * c, 2), round((ys.max() + 1) * c, 2)])


def section_starts(lines):
    """Section comments: a whole-line comment after a blank line (ring_nc, holes_nc and this file write them so)."""
    return [k for k in range(1, len(lines)) if lines[k - 1] == '' and lines[k].startswith('(') and code(lines[k]) == '']


def section_of(lines, title):
    st = section_starts(lines)
    for a, k in enumerate(st):
        if lines[k].startswith('(' + title):
            return k, (st[a + 1] if a + 1 < len(st) else len(lines))
    return None, None


def posted_levels(lines, title, cands):
    """Review finding 4: the levels (depths) of cands a section really cuts to: drop_air takes out levels that are all
    air (side 1's 13.53 lies under its 13.43 floor, side 2's 9.90 and 11.79 under the outer face)."""
    a, b = section_of(lines, title)
    if a is None:
        return []
    zs, mode = [], 0
    for s in lines[a + 1:b]:
        c = code(s)
        g = gmode(c)
        if g is not None:
            mode = g
        w = words(c)
        if mode in (1, 2, 3) and 'Z' in w:
            zs.append(w['Z'])
    return [d for d in cands if any(abs(z + d) < 0.011 for z in zs)]


def drop_empty_sections(lines, prefix):
    """Review finding 4: a section whose comment starts with prefix and which posts no feed loses its comment (side 1's
    floor at 13.45 had no wood: the lead groove is narrower than T20). Returns (lines, the titles taken out)."""
    gone, drop = [], set()
    st = section_starts(lines) + [len(lines)]
    for a, k in enumerate(st[:-1]):
        if not lines[k].startswith('(' + prefix):
            continue
        mode, feed = 0, False
        for s in lines[k + 1:st[a + 1]]:
            c = code(s)
            g = gmode(c)
            if g is not None:
                mode = g
            if mode in (1, 2, 3) and any(q in words(c) for q in 'XYZ'):
                feed = True
        if not feed:
            gone.append(lines[k].strip('()'))
            drop.add(k)
    return [s for k, s in enumerate(lines) if k not in drop], gone
# ------------------------------------------------------------------------------------------------ the build
def build():
    import numpy as np
    import holes_nc as H, ring_nc as RN, nc_sim as N, by_part_nc as BP, ocl_finish as OF
    import eye_back_nc as EB
    import eye_back_check as EC
    import front2 as F2
    from scipy.ndimage import binary_fill_holes, distance_transform_edt
    t_start = time.time()
    OF.CACHE = os.path.join(JOB, 'ocl_cache')
    W, L, T = N.W, N.L, N.T
    lay = N.LAY
    assert list(lay['parts']) == [NAME]
    eng = json.load(open(os.path.join(JOB, 'engrave.json')))
    holes = json.load(open(lay['holes_file']))
    os.makedirs(SCRATCH, exist_ok=True)
    RN.aggressive()                                            # the newest oak pipeline's profile (wing_oak/oak_nc.py)
    RN_T[0] = T
    ftop, fbot = fine_envelopes(N)                             # the carve model on the FINE grid (edge pass, link guard)
    R_ = 3.175 / 2
    CLS = {'top': (cl_map('top', ftop, R_ - FINE), cl_map('top', ftop, R_)),
           'bottom': (cl_map('bottom', fbot, R_ - FINE), cl_map('bottom', fbot, R_))}
    guard = lambda ln, sd: no_gouge_links(ln, sd, CLS[sd][0], CLS[sd][1], W)
    top_env, bot_env = N.envelopes()
    sil = np.isfinite(top_env)
    P = RN.Part(NAME, top_env, bot_env)
    PL = [P]
    r = lay['parts'][NAME]
    z_lo, z_hi = r['z_bottom'], r['z_top']
    zc = (z_lo + z_hi) / 2
    top_floor = zc - OVERLAP                                   # model z side 1's outline reaches
    meet = top_floor + MEET_PAST                               # model z the free cut's last level reaches, from below
    d_top = round(T - top_floor, 3)
    top_deep = round(T - float(np.nanmin(top_env)) + 0.1, 2)
    bot_deep = round(float(np.nanmax(bot_env)) + 0.1, 2)
    if max(d_top, top_deep) > REACH or meet > REACH:
        raise SystemExit('deeper than T20 reaches: side 1 %.2f / %.2f, side 2 %.2f' % (d_top, top_deep, meet))
    TOP_IN = levels(min(top_deep, REACH), FACE_T, LEVEL_TOP)
    TOP_OUT = sorted({round((FACE_T + d_top) / 2, 3), d_top})
    # side 1 cuts lower than top_floor beside the outline where the inside sits low (the notch runs out through the
    # outline): the skin is measured from the lowest inside surface within a bit's width of the outline (band_plate1)
    sil_f = binary_fill_holes(sil)
    edge = sil_f & (distance_transform_edt(sil_f) * N.PX < 3.175 / 2 + 0.1)
    edge_low = float(np.nanmin(np.where(edge, top_env, np.nan)))
    SK = round(min(top_floor, edge_low) - SKIN, 3)
    BOT_IN = levels(min(bot_deep, top_floor), FACE_B, LEVEL_BOT)   # inside the outline only: never opens the skin
    BOT_OUT = [round((FACE_B + SK) / 2, 3), SK]
    # 1 mm steps (or less) up to FILM short of side 1's slot, then the last level through it and MEET_PAST beyond: the
    # part is held all round until that last level (check.py proves it), and the last step is FREE_STEP too
    hold_to = top_floor - FILM
    n_free = max(1, math.ceil((hold_to - SK) / FREE_STEP - 1e-9))
    FREE = [round(SK + (hold_to - SK) * (k + 1) / n_free, 3) for k in range(n_free)] + [round(meet, 3)]
    print('part z %.3f..%.3f, middle %.3f; lowest inside beside the outline %.3f; side 1: inside %s, outline %s; side 2: '
          'inside %s, outline %s, free %s' % (z_lo, z_hi, zc, edge_low, TOP_IN, TOP_OUT, BOT_IN, BOT_OUT, FREE), flush=True)
    # ---------------------------------------------------------------- the hole and its countersink
    h = holes[0]
    cyl = [f for f in h['faces'] if f['kind'] == 'cyl'][0]
    cone = [f for f in h['faces'] if f['kind'] == 'cone'][0]
    bore = dict(what=NAME, x=cyl['x'], y=cyl['y'], d=cyl['d'], kind='through', z_top_mouth=cyl['z1'], z_bot_mouth=cone['z0'])
    csk = dict(x=cyl['x'], y=cyl['y'], r_hole=cyl['d'] / 2, z_narrow=cone['z1'], z_face=cone['z0'])
    b_top, bt = EB.t20_bores(H, 'top', [bore])
    b_bot, bb = EB.t20_bores(H, 'bottom', [bore])
    if bb[0].get('bored_to', bb[0]['start']) < bt[0].get('bored_to', bt[0]['start']) + 0.5:
        raise SystemExit('the two bores do not meet')
    csk_lines, csk_rep = countersink(H, csk)
    m_top, m_bot = (lambda x, y: (x, y)), N.bottom_xy
    z0 = np.zeros((int(round(W / N.PX)), int(round(L / N.PX))))
    print('3D finish (OpenCAMLib)...', flush=True)
    fin_top, fin_bot = OF.sections(PL, 'top'), OF.sections(PL, 'bottom')
    fin_top[NAME], n_g_top = guard(fin_top[NAME], 'top')
    fin_bot[NAME], n_g_bot = guard(fin_bot[NAME], 'bottom')
    print('3D finish links split off wall tops: side 1 %d, side 2 %d' % (n_g_top, n_g_bot), flush=True)
    bx = r['box']
    tx, ty = round(W / 2, 1), round(L / 2, 1)
    global TOUCH
    TOUCH = (tx, ty)
    FACED = T - FACE_T
    near_h = T - FACE_T - 0.5                                  # clamps beside the blank stand lower than this over the bed
    # ---------------------------------------------------------------- side 1: the inside up
    NOT_IN_BUILD = ('(NOT IN THIS BUILD: hardware/BUILD-PLAN.md lists the oak keystone as already made - Kai, 2026-12-12: '
                    '"that\'s already been done" - and the printed eye_saddle replaced it in the master. Run this only if Kai asks '
                    'for a second one)')
    HA = lambda top_in, gone: [NOT_IN_BUILD, '(KEYSTONE COVER - SIDE 1 OF 2, TOP: THE INSIDE UP - the channel, the notch and the top flange. Oak blank %g x %g x %g, '
         'LONG SIDE ALONG Y. XY0 the blank\'s front-left corner, L bracket on the front and left. Z0 on the raw top, touched off '
         'at X%.1f Y%.1f, the middle of the blank. Tools: T20 only, 1 tool load)' % (W, L, T, tx, ty),
         '(THE BLANK MUST BE %g ACROSS X TO 0.1: turning it over mirrors X about that width. %g to %g along Y. %g thick to 0.2, '
         'or rebuild: prep.py --stock W L T, then keystone_nc.py and check.py. README, The blank)' % (W, L, L + 5, T),
         '(PART: the keystone at X%.1f..%.1f Y%.1f..%.1f, its long side along Y, the outer face down. The bolt hole at X%.2f '
         'Y%.2f)' % (bx[0], bx[2], bx[1], bx[3], cyl['x'], cyl['y']),
         '(HOLDING: X-Fasten tape under the whole blank on a flat board, plus LOW edge clamps on the right and back faces. No '
         'tabs. The facing takes the cutter %.1f past the left and right faces and %.1f past the front and back at Z-%.1f, so '
         'the bracket and every clamp within 7 mm of the blank must stand lower than %.1f over the bed. Nothing may sit on the '
         'top)' % (EB.FACE_SIDE, EB.FACE_END, FACE_T, near_h),
         '(ORDER: face %.1f; the inside of the part, levels %s deep; the flat floor%s at %s; then its 3D finish, which takes '
         'the channel the last %.2f down to %.2f; the bolt hole bored from this side with T20 on a helix; the outline, %.2f '
         'deep, %.0f past the part\'s middle; then the edge rounds, contours round the outline. THEN lay the printed filler '
         'nc/%s shaped face down in the channel, tape on both its faces, turn the blank over like a page and run side 2)' % (FACE_T, ', '.join('%.2f' % q for q in top_in), 's' if len(fd_top_posted) > 1 else '',
                                          ', '.join('%.2f' % q for q in fd_top_posted), top_deep - 0.1 - top_in[-1],
                                          top_deep - 0.1, d_top, OVERLAP, F_FILL)]
    A = BP.START + H.tool_block(20, 12000, 'T20')[1:] + EB.facing_deep(W, L, -FACE_T, 'Face the top %.1f, passes along Y past every edge' % FACE_T)
    A += RN.ring_section(P, 'top', TOP_IN, TOP_IN, 'The inside, inside the outline', which='inside')
    fl_top, fd_top = floors(EB, RN, P, 'top', top_env, sil, FACE_T, 'Side 1')
    A += fl_top
    A += fin_top[NAME]
    A += b_top
    A += ['', '(The outline - T20 still in, one bit wide, %.2f deep: %.0f past the part\'s middle. Then the edge rounds)' % (d_top, OVERLAP), 'G0 Z15.0']
    ol_top = F2.outline_sel(RN, P, 'top', TOP_OUT, [TOP_OUT[-1]], 'The outline, %.2f deep' % d_top, False)
    A += ol_top
    print('edge rounds, side 1...', flush=True)
    e_top, er_top = edge_pass(N, RN, H, EC, 'top', ftop, ol_top, 'Side 1: the edge rounds, after the outline')
    e_top, n_ge_top = guard(e_top, 'top')
    A += e_top
    A += H.end_block() + ['G28', 'M30', '']
    # ---------------------------------------------------------------- side 2: the outer face up
    tools_e = ['T20', 'T3', 'T2', 'T20']
    tools_n = ['T20', 'T3', 'T20']
    head = lambda with_e, bot_last: [NOT_IN_BUILD,
        '(KEYSTONE COVER - SIDE 2 OF 2, BOTTOM: THE OUTER FACE UP, %s. The blank cut by %s, turned over LIKE A PAGE: the front '
        'edge stays at the front, the RIGHT edge goes to the LEFT, against the bracket. XY0 its front-left corner as it now '
        'sits. Z0 on the top as it now sits, the raw underside, touched off at X%.1f Y%.1f. Tools: %s, %d tool loads)'
        % ('WITH THE STAR CHART' if with_e else 'NO STAR CHART - plain face', F_TOP, tx, ty, ', '.join(tools_e if with_e else tools_n),
           len(tools_e if with_e else tools_n)),
        '(MEASURE FIRST: built for the blank %g across X - to 0.1, the turn mirrors X about it - and %.2f thick after side 1\'s '
        'facing: say if it is off by more than 0.2. %s)' % (W, FACED, 'The other side-2 file, %s, is the same without the T2 star chart' %
                                                             (F_BOT_N if with_e else F_BOT_E)),
        '(HOLDING: fresh tape under the whole faced inside, plus LOW edge clamps on the right and back faces: the facing takes the '
        'cutter %.1f past the sides and %.1f past the front and back at Z-%.1f, so nothing within 7 mm of the blank may stand '
        'higher than %.1f over the bed. Nothing on the top. No tabs: the last cut frees the part onto the tape)'
        % (EB.FACE_SIDE, EB.FACE_END, FACE_B, FACED - FACE_B - 0.5),
        '(BEFORE THE TURN: lay the printed filler nc/%s shaped face down in side 1\'s channel, tape on both its faces, so the '
        'freed part rests on it and not on its two arch tips. No filler: stand by from the free cut\'s last level, %.2f deep, '
        'with the feed hold to hand)' % (F_FILL, FREE[-1]),
        '(ORDER: face %.1f; the outer face inside the outline, levels to %.2f, and its 3D finish; the bolt hole\'s other half, T20; '
        'T3 the countersink%s; T20 the outline to %.2f, leaving %.0f of wood under side 1\'s cuts; the edge rounds, contours '
        'round the outline; then the free cut, the very last, %s deep, 1 mm steps: the part stays held until the last of them)'
        % (FACE_B, bot_last, '; T2 the star chart, %.1f deeper than drawn' % eng['deeper'] if with_e else '',
           SK, SKIN, ', '.join('%.2f' % q for q in FREE))]
    B = [MARK % 'page']
    B += BP.START + H.tool_block(20, 12000, 'T20')[1:] + EB.facing_deep(W, L, -FACE_B, 'Face this side %.1f, passes along Y past every edge' % FACE_B)
    B += RN.ring_section(P, 'bottom', BOT_IN, BOT_IN, 'The outer face, inside the outline', z_start=FACE_B, which='inside')
    fd_bot = []                                                # side 2 is the outer face, a curved sweep: no flat floors (the
                                                               # 0.05 bins found three at its crown, 5 min of passes on a curve)
    B += fin_bot[NAME]
    B += b_bot + H.end_block()
    B += H.tool_block(3, S_T3, 'T3, the 90 deg chamfer: the countersink, circles down its cone') + ['G0 Z15.0'] + csk_lines + H.end_block()
    B += [MARK % 'engrave']
    B += H.tool_block(2, eng.get('spindle', 12000), 'T2, the 30 deg V-bit: THE STAR CHART, %.1f deeper than drawn, OPTIONAL' % eng['deeper']) + ['G0 Z5.000']
    B += ['(the star chart: %d paths, %d points)' % (eng['paths'], eng['points'])] + eng['lines'] + ['G0 Z5.000'] + H.end_block()
    B += [MARK % 'outline']
    B += H.tool_block(20, 12000, 'The outline last, %.2f deep - %.0f of wood left under side 1\'s cuts all round - then the free cut - T20' % (SK, SKIN))
    ol_bot = F2.outline_sel(RN, P, 'bottom', BOT_OUT, [BOT_OUT[-1]], 'The outline, down to the skin', False, z_start=FACE_B)
    B += ol_bot
    print('edge rounds, side 2...', flush=True)
    e_bot, er_bot = edge_pass(N, RN, H, EC, 'bottom', fbot, ol_bot, 'Side 2: the edge rounds, after the outline, the part still held by the skin')
    e_bot, n_ge_bot = guard(e_bot, 'bottom')
    B += e_bot
    B += RN.through_section(PL, 'bottom', FREE, FREE, SK, 'Free the part - the very last cut, %s deep, 1 mm steps through the skin, held until the last, which goes %.1f past '
                            'side 1\'s slot; the filler and the tape hold it' % (', '.join('%.2f' % q for q in FREE), MEET_PAST))
    B += H.end_block() + ['G28', 'M30', '']
    # ---------------------------------------------------------------- block1's chain (as band_plate1), both sides
    print('air, links, entries...', flush=True)
    A, airA = H.drop_air(A, m_top, z0.copy(), min_mm3=AIR_MIN)
    B, airB = H.drop_air(B, m_bot, z0.copy(), min_mm3=AIR_MIN)
    H.LIFT_OVER = EB.CLEAR
    keep_r = RN.R
    RN.R = keep_r + 0.5                                        # links clear the wood within 0.5 of the bit too (oak_nc)
    try:
        A, la, sa = H.relink(A, m_top, z0.copy(), margin=EB.CLEAR)
        B, lb, sb = H.relink(B, m_bot, z0.copy(), margin=EB.CLEAR)
    finally:
        RN.R = keep_r
    A = EB.clear_entries(A, -FACE_T)
    B = EB.clear_entries(B, -FACE_B)
    plA, otA, slA = H.analyse(A, m_top, surf=z0.copy())
    A = H.make_safe(A, plA, otA, slA)
    plB, otB, slB = H.analyse(B, m_bot, surf=z0.copy())
    B = H.make_safe(B, plB, otB, slB)
    A = EB.high_after_tool_change(A)
    B = EB.high_after_tool_change(B)
    A, nA6 = xy_first_after_m6(A)
    B, nB6 = xy_first_after_m6(B)
    A, goneA = drop_empty_sections(A, 'Side 1: floor at')
    fd_top_posted = [d for d in fd_top if not any(g.startswith('Side 1: floor at %.2f' % d) for g in goneA)]
    top_posted = posted_levels(A, 'The inside, inside the outline', TOP_IN)
    bot_posted = posted_levels(B, 'The outer face, inside the outline', BOT_IN)
    print('posted: side 1 levels %s, floors %s (gone: %s); side 2 levels %s' % (top_posted, fd_top_posted, goneA, bot_posted), flush=True)
    H.Z_BOTTOM = -(REACH + 0.05)
    H.check_travel(A, 'side 1')
    H.check_travel(B, 'side 2')
    # the two side-2 programs: with the star chart, and the same lines with the engraving block cut out
    i_e, i_o = B.index(MARK % 'engrave'), B.index(MARK % 'outline')
    body_e = [q for q in B if not q.startswith('(=== ')]
    body_n = [q for k, q in enumerate(B) if not (i_e <= k < i_o) and not q.startswith('(=== ')]
    fa = os.path.join(SCRATCH, F_TOP)
    fe = os.path.join(SCRATCH, F_BOT_E)
    fn = os.path.join(SCRATCH, F_BOT_N)
    open(fa, 'w').write('\n'.join(A) + '\n')
    open(fe, 'w').write('\n'.join(body_e) + '\n')
    open(fn, 'w').write('\n'.join(body_n) + '\n')
    rep = dict(blank=[W, L, T], part_z=[z_lo, z_hi], middle=round(zc, 3), top_floor=round(top_floor, 3), lowest_inside_beside_outline=round(edge_low, 3),
               skin=SKIN, top_inside=TOP_IN, top_outline=TOP_OUT, bottom_inside=BOT_IN, bottom_outline=BOT_OUT, free=FREE,
               meet=round(meet, 3), floors=dict(side1=fd_top, side2=fd_bot), faced=[FACE_T, FACE_B], built_for_thickness_after_side1_facing=FACED, touch_off=[tx, ty],
               bores=dict(top=bt, bottom=bb), countersink=csk_rep, rapids_into_wood_block1=[len(otA), len(otB)], air_dropped=[airA, airB],
               links_lowered=[la, lb], posted=dict(side1_levels=top_posted, side1_floors=fd_top_posted, side1_sections_taken_out=goneA,
                                                   side2_levels=bot_posted),
               edge_rounds=dict(side1=er_top, side2=er_bot), finish_links_split=dict(side1=n_g_top, side2=n_g_bot, edge1=n_ge_top, edge2=n_ge_bot),
               filler=filler_stl(ftop, W, T, os.path.join(SCRATCH, F_FILL)), post_m6_merged=[nA6, nB6], tools=dict(side1=['T20'], side2_with=tools_e, side2_without=tools_n),
               engraving=dict(paths=eng['paths'], points=eng['points'], deeper=eng['deeper'], deepest_machine_z=eng['deepest_machine_z']))
    # ---------------------------------------------------------------- load, then the Z1 rules on each finished program
    print('feed by load...', flush=True)
    rep['feed_by_load'] = {F_TOP: feed_by_load(fa, 'top'), F_BOT_E: feed_by_load(fe, 'bottom'), F_BOT_N: feed_by_load(fn, 'bottom')}
    for f, side, face in ((fa, 'top', FACE_T), (fe, 'bottom', FACE_B), (fn, 'bottom', FACE_B)):
        ln = open(f).read().splitlines()
        ln, n_low = convert_low_rapids(ln, -face)
        ln, n_first = first_down_feed(ln, -face)
        ln, n_z = cap_z_feed(ln)
        open(f, 'w').write('\n'.join(ln) + '\n')
        print('zero-off audit on %s...' % os.path.basename(f), flush=True)
        n_ds = deslam(f, side, N, EC)
        ln, n_z2 = cap_z_feed(open(f).read().splitlines())
        ln, n_low2 = convert_low_rapids(ln, -face)
        if n_low2:
            raise SystemExit('a low rapid came back after the zero-off audit')
        hd = HA(top_posted, goneA) if side == 'top' else head(f == fe, bot_posted[-1])
        ln = plain_lines(hd + ln)
        open(f, 'w').write('\n'.join(ln) + '\n')
        H.check_travel(ln, os.path.basename(f))
        t = nc_time(f)
        n6 = sum(1 for q in ln if re.match(r'T\d+\s*M6', code(q)))
        ln.insert(1, '(TIME: about %.1f min by nc_time.py, plus about 1 min for each of the %d tool loads. The Carvera\'s own '
                     'figure runs longer: take that as the real one)' % (t, n6))
        open(f, 'w').write('\n'.join(ln) + '\n')
        rep[os.path.basename(f)] = dict(rapids_made_feeds_low=n_low, first_moves_down_made_feeds=n_first, z_feed_capped=n_z + n_z2,
                                        rapids_made_feeds_for_the_zero_off_audit=n_ds, minutes=t, tool_loads=n6, lines=len(ln))
    rep['build_minutes'] = round((time.time() - t_start) / 60, 1)
    rep['scratch'] = SCRATCH
    json.dump(rep, open(os.path.join(SCRATCH, 'keystone_build.json'), 'w'), indent=1, default=str)
    print(json.dumps(rep, indent=1, default=str)[:4000])


def install():
    """Move the scratch programs into nc/, an older different file copied to nc/superseded/ first (never overwritten)."""
    os.makedirs(OUT, exist_ok=True)
    for nm in (F_TOP, F_BOT_E, F_BOT_N, F_FILL, 'keystone_build.json'):
        src, dst = os.path.join(SCRATCH, nm), os.path.join(OUT, nm)
        if os.path.exists(dst) and open(dst, 'rb').read() != open(src, 'rb').read():
            sup = os.path.join(OUT, 'superseded')
            os.makedirs(sup, exist_ok=True)
            bk = os.path.join(sup, time.strftime('%Y-%m-%d_%H%M_', time.localtime(os.path.getmtime(dst))) + nm)
            if not os.path.exists(bk):
                shutil.copy2(dst, bk)
        shutil.copyfile(src, dst)
    print('installed in', OUT)


if __name__ == '__main__':
    build()
    install()
