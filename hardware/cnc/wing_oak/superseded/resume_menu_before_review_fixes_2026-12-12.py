"""
Restart files for the wing oak jobs, at every stage of every program, each one proven in the simulation (Kai,
2026-12-12: "the large side caps have started off being milled but havent finished", then "Yes, resume file").
Which file and line it stopped at is not known, so this builds a menu: nc/<job>/resume/<program>_from_<line>_<stage>.cnc
and nc/<job>/resume/INDEX.md (pick by the stage, the line or the percent the Carvera showed). README.md, "Restarting
after a stop".

    ~/.local/share/crown-cad/bin/python -I resume_menu.py                       both jobs: every restart, proven, INDEX.md
    ~/.local/share/crown-cad/bin/python -I resume_menu.py servo_caps            one job
    ~/.local/share/crown-cad/bin/python -I resume_menu.py nc/blocks/blocks_TOP.cnc --line 3120      one restart, for the
    ~/.local/share/crown-cad/bin/python -I resume_menu.py nc/blocks/blocks_TOP.cnc --percent 41     line or % it showed

The restart itself is block1/resume_at.py, unchanged, run on a scratch copy of the program (so it writes nothing
beside the original). Round it, this file:
  - restarts at any link (a rapid lift between two passes), not only after a lift to 1 mm over the top: a scratch lift
    to Z15 goes after the link in the copy, so resume_at backs up to it. The second sides' long stages have no lift over
    the top for thousands of lines (the page's slope rows: 16000), so resume_at alone would re-run up to a quarter of a file;
  - the exact-line form backs up BACK lines first (the Carvera reads ahead of the bit), then to the last link;
  - names the stage the file starts with (resume_at's "was in" names the section before the restart);
  - carries the original header's PARTS, HOLDING, ORDER, HAND WORK AFTER, WHAT, REACH and outline lines, their heights
    moved to the new Z0, and says which files come next and with which zero;
  - keeps the oak pipeline's rules (oak_nc.py) on everything resume_at adds: zfeed (no Z feed over 600), deslam against
    what is cut at the restart (a rapid that would meet wood with the zero 0.5 off in X, Y or Z becomes a feed), every
    rapid at least MARGIN over the wood left (else a feed, by deslam's own converter), the first move down at F300
    from 0.5 over Z0;
  - takes the side's earlier files as cut: the page before the engraving and the outline. The outline is built after
    the engraving (so the touch-off spot misses it) and its rapids are checked without it (more wood);
  - proves each file (prove()) and writes it to nc/<job>/resume/ only if every check passes.
Nothing in nc/<job>/ but resume/ is touched. A file it replaces in resume/ is moved to resume/superseded/ first.
"""
import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
B1 = os.path.normpath(os.path.join(HERE, '..', 'block1'))
EBD = os.path.normpath(os.path.join(HERE, '..', 'eye_back'))
PY = sys.executable
SCRATCH = os.environ.get('OAK_RESUME_SCRATCH') or os.path.join(tempfile.gettempdir(), 'oak_resume')

PROGS = (('TOP', 'top'), ('BOTTOM_page', 'bottom'), ('BOTTOM_engrave', 'bottom'), ('BOTTOM_outline', 'bottom'))
MARGIN = 0.3                # every rapid in a restart stays this far over the wood left (task, 2026-12-12)
F_REENTER = 300             # resume_at's: the first move back down, from 0.5 over Z0
STAGE_LONG = 0.12           # a stage longer than this share of its file (task: about 15%) gets restarts inside it,
STAGE_STEP = 0.10           # about this far apart
BACK = 50                   # --line/--percent: back up this many lines first (the Carvera plans moves ahead)
EQUAL_TOL = 0.05            # mm: the restart plus what came before must leave the same wood as the whole file
NUM = r'([-+]?\d*\.?\d+)'
SUB = re.compile(r'^\((safe |was a |spot for |wing_\w+ M\d clear|scratch)')   # comments inside a stage, not a stage

N = H = RN = EC = R = ONC = np = None


def init(job):
    """Point block1's modules at the job's blank (nc_sim reads the layout when it is imported: one job a process)."""
    global N, H, RN, EC, R, ONC, np
    os.environ['BLOCK1_LAYOUT'] = os.path.join(HERE, job, 'layout.json')
    for p in (HERE, EBD, B1):
        if p in sys.path:
            sys.path.remove(p)
        sys.path.insert(0, p)
    import numpy
    import nc_sim
    import holes_nc
    import ring_nc
    import eye_back_check
    import resume_at
    import oak_nc
    N, H, RN, EC, R, ONC, np = nc_sim, holes_nc, ring_nc, eye_back_check, resume_at, oak_nc, numpy
    assert os.path.normpath(N.HERE) == B1 and N.LAY['block'] == json.load(open(os.environ['BLOCK1_LAYOUT']))['block']


def code(s):
    return re.sub(r'\(.*?\)', '', s).strip().upper()


def words(c):
    return dict((k, float(v)) for k, v in re.findall(r'([XYZIJF])' + NUM, c))


def to_model_of(side):
    return (lambda x, y: (x, y)) if side == 'top' else N.bottom_xy


def md5(path):
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


def nc_time(path):
    r = subprocess.run([PY, '-I', os.path.join(B1, 'nc_time.py'), path], capture_output=True, text=True)
    m = re.search(r':\s*([\d.]+) min', r.stdout.splitlines()[0] if r.stdout else '')
    return float(m.group(1)) if m else None


# ------------------------------------------------------------------------------------------------ reading a program
def scan(lines):
    """The program's links (rapid lifts a restart may follow), its stages and tool changes, and the modal state after
    each line: (tool, spindle, feed, x, y, z)."""
    mode, tool, spin, feed, x, y, z = 0, None, None, None, None, None, None
    after, m6, stages, links = [], [], [], []
    body0 = next(i for i, s in enumerate(lines) if code(s).startswith('G90'))
    pend = None                                       # a Z-only rapid up, waiting to see if a sideways rapid follows
    for i, s in enumerate(lines):
        c = code(s)
        st = s.strip()
        if i >= body0 and st.startswith('(') and st.endswith(')') and not c and not SUB.match(st):
            stages.append((i, st[1:-1]))
        m = re.match(r'T(\d+)M6', c)
        if m:
            tool = int(m.group(1))
            m6.append((i, tool))
        m = re.search(r'\bS(\d+)\s*M3\b', c)
        if m:
            spin = int(m.group(1))
        for g in re.findall(r'G(\d+)', c):
            if int(g) in (0, 1, 2, 3):
                mode = int(g)
        w = words(c)
        if 'F' in w:
            feed = w['F']
        if any(k in w for k in 'XYZ'):
            nz = w.get('Z', z)
            zonly = 'Z' in w and 'X' not in w and 'Y' not in w and not re.search(r'G[123]\b', c) and mode == 0
            if pend is not None:
                if mode == 0 and ('X' in w or 'Y' in w):
                    links.append(pend)
                pend = None
            if zonly and tool is not None:
                if nz >= RN.LINK - 1e-6:
                    links.append(i)                   # resume_at's own: a lift to 1 mm over the top or higher
                elif z is not None and nz > z + 1e-6:
                    pend = i
            x, y, z = w.get('X', x), w.get('Y', y), nz
        after.append((tool, spin, feed, x, y, z))
    return dict(after=after, m6=m6, stages=stages, links=sorted(set(links)), body0=body0)


def link_before(sc, i):
    """The last link at or before line index i."""
    k = [q for q in sc['links'] if q <= i]
    return k[-1] if k else None


def link_after(sc, i):
    k = [q for q in sc['links'] if q > i]
    return k[0] if k else None


def first_cut(lines, r):
    """Index of the first feed move from line r on."""
    mode = 0
    for i in range(r, len(lines)):
        c = code(lines[i])
        for g in re.findall(r'G(\d+)', c):
            if int(g) in (0, 1, 2, 3):
                mode = int(g)
        if mode in (1, 2, 3) and re.search(r'[XYZ]' + NUM, c):
            return i
    return None


def stage_at(lines, sc, r):
    """The stage a restart at line index r starts with: a stage title between r and its first cut, else the one in force."""
    fc = first_cut(lines, r)
    ahead = [t for i, t in sc['stages'] if r <= i < (fc if fc is not None else len(lines))]
    if ahead:
        return ahead[0]
    back = [t for i, t in sc['stages'] if i < r]
    return back[-1] if back else ''


def part_by_y(y):
    for n, p in N.LAY['parts'].items():
        if p['box'][1] - 3 <= y <= p['box'][3] + 3:
            return n
    return ''


def pretty(t):
    """A stage title, short enough for a table."""
    m = re.search(r'(wing_\w+?_[RL])\b', t)
    part = m.group(1) if m else ''
    m2 = re.match(r'(Open slot|Opening) at ([\d.]+) ([\d.]+)', t)
    if m2 and not part:
        part = part_by_y(float(m2.group(3)))
    rules = ((r'^Face', lambda: t.split(',')[0]), (r'^Holes bored', lambda: 'The M3 holes, bored with T20'),
             (r'8\.5 hole', lambda: 'The 8.5 bore through the end - ' + part),
             (r'^3D finish of the slopes', lambda: '3D finish of the slopes, in rows - ' + part),
             (r'^3D finish', lambda: '3D finish of the walls, contours - ' + part),
             (r'^T3|^Countersinks', lambda: 'T3 countersinks'), (r'^T2.*centre marks', lambda: 'T2 centre marks for the pilots'),
             (r'^T2.*engraving', lambda: 'T2 engraving'), (r'engraving:', lambda: 'The engraving - ' + part),
             (r'^The cuts the page file held back', lambda: 'The cuts the page held back for the skin'),
             (r'^Free the parts', lambda: 'Free the parts, 1 mm steps'),
             (r'^(Open slot|Opening)', lambda: t.split(':')[0] + ' - ' + part),
             (r'^(Top|Bottom): floor at', lambda: 'The floor at ' + t.split('floor at ')[1]),
             (r"^The openings' edges", lambda: "The openings' edges, inner contours - " + part))
    for pat, f in rules:
        if re.search(pat, t):
            return f()
    return t.split(': ')[0][:80]


def short(t):
    """A stage title as a file-name word."""
    m = re.search(r'wing_\w+?_([RL])\b', t)
    sfx = ('_' + m.group(1)) if m else ''
    m2 = re.match(r'(Open slot|Opening) at ([\d.]+) ([\d.]+)', t)
    if m2 and not sfx:
        sfx = '_' + (part_by_y(float(m2.group(3)))[-1:] or 'X')
    mf = re.match(r'(Top|Bottom): floor at ([\d.]+)', t)
    rules = ((r'^Face', 'face'), (r'^Holes bored', 'bores'), (r'8\.5 hole', 'bore8p5'), (r'^Inside the outline', 'inside'),
             (r'^Open slot', 'slot'), (r'^Opening at', 'opening'), (r"^The openings' edges", 'edges'),
             (r'^3D finish of the slopes', 'slopes'), (r'^3D finish', 'walls'), (r'^T3|^Countersinks', 'T3_countersinks'),
             (r'^T2.*centre marks', 'T2_marks'), (r'^T2.*engraving', 'engrave'), (r'engraving:', 'engrave'),
             (r'^The cuts the page file held back', 'heldback'), (r'^Free the parts', 'free'), (r'^The outline', 'outline'))
    if mf:
        return 'floor%d%s' % (round(float(mf.group(2))), sfx)
    for pat, w in rules:
        if re.search(pat, t):
            return w + ('' if w.startswith('T') else sfx)
    return 'stage'


# ------------------------------------------------------------------------------------------------ where to restart
def pick(lines, key):
    """Restart points (index of the first line run again) at every stage boundary, every tool load, every outline level,
    and about every STAGE_STEP of the file inside any stage longer than STAGE_LONG. Returns [(r, kind, title, extra)]."""
    sc = scan(lines)
    n = len(lines)
    m6s = [i for i, _ in sc['m6']]
    start = link_after(sc, m6s[0]) + 1                # the first stage, right after the first tool block
    pts = {}

    def add(r, kind, extra=''):
        if r is None or r >= n or first_cut(lines, r) is None:
            return
        if r < start:
            r = start
        if r not in pts:
            pts[r] = (kind, extra)
    for s, title in sc['stages']:
        if s < m6s[0]:
            continue
        lb = link_before(sc, s)
        m6 = [q for q in m6s if (lb if lb is not None else -1) < q <= s + 5]
        if m6:                                        # a tool load: restart after it, with that bit
            add(link_after(sc, m6[-1]) + 1, 'tool')
        else:
            add((lb + 1) if lb is not None else start, 'stage')
    # the outline's levels: each new depth between lifts over the top
    spans = [(i, t) for i, t in sc['stages']] + [(n, '')]
    for (s, title), (e, _) in zip(spans[:-1], spans[1:]):
        if not re.match(r'(The outline|Free the parts)', title):
            continue
        tops = [q for q in sc['links'] if s <= q < e]
        last, k = None, 0
        for a, b in zip(tops, tops[1:] + [e]):         # a new level: a pass deeper than any before it in the stage
            deep = min([sc['after'][q][5] for q in range(a + 1, b) if sc['after'][q][5] is not None] or [99])
            if deep < 0 and (last is None or deep < last - 0.05):
                k += 1
                if last is not None:
                    add(a + 1, 'level', 'level %d, %.2f deep from the raw face' % (k, -deep))
                last = deep
    # inside long stages: about every STAGE_STEP of the file
    for _ in range(2):
        rs = sorted(pts) + [n]
        for a, b in zip(rs[:-1], rs[1:]):
            if b - a > STAGE_LONG * n:
                k = math.ceil((b - a) / (STAGE_STEP * n))
                for j in range(1, k):
                    lb = link_before(sc, int(a + j * (b - a) / k))
                    if lb is not None and a < lb + 1 < b:
                        add(lb + 1, 'mid')
    rs = sorted(pts)
    for a, b in zip(rs[:-1], rs[1:]):                 # a stage with no cut before the next point: the next one serves
        fc = first_cut(lines, a)
        if fc is None or fc >= b:
            del pts[a]
    out = []
    for r in sorted(pts):
        if key in ('TOP', 'BOTTOM_page') and r <= start:
            continue                                  # the original file is the restart from its start
        kind, extra = pts[r]
        out.append((r, kind, stage_at(lines, sc, r), extra))
    return out, sc, start


def restart_name(prog, r, kind, title, extra, n):
    w = short(title)
    if kind == 'mid':
        w += '_at%dpct' % round(100.0 * r / n)
    elif kind == 'level':
        w += '_level%s' % re.match(r'level (\d+)', extra).group(1)
    return '%s_from_%d_%s.cnc' % (prog, r + 1, w)


# ------------------------------------------------------------------------------------------------ the simulation
def sim(lines, side, surf, dz=0.0, shift=(0.0, 0.0, 0.0)):
    """block1's height map, as oak_check runs it (eye_back_check.simulate): heights of a file zeroed dz lower are
    moved back to the original zero."""
    return EC.simulate(lines, to_model_of(side), (shift[0], shift[1], shift[2] - dz), surf=surf)


def clearance(surf, to_model, x, y, z, tool, kern):
    """Least height of the bit's profile over the wood under it, at one point."""
    if tool not in kern:
        kern[tool] = N.kernel(tool if tool in N.TOOLS else 1)
    r, k = kern[tool]
    mx, my = to_model(x, y)
    ci, cj = int(mx / N.PX), int(my / N.PX)
    i0, i1, j0, j1 = ci - r, ci + r + 1, cj - r, cj + r + 1
    a0, b0, a1, b1 = max(i0, 0), max(j0, 0), min(i1, surf.shape[0]), min(j1, surf.shape[1])
    if a1 <= a0 or b1 <= b0:
        return 99.0
    dk = k[a0 - i0:a1 - i0, b0 - j0:b1 - j0]
    f = np.isfinite(dk)
    if not f.any():
        return 99.0
    return float((z + dk - surf[a0:a1, b0:b1])[f].min())


def rapid_margins(lines, side, surf, dz, margin=MARGIN):
    """Cut the file into surf as it runs and measure every rapid against the wood left at that moment. Returns the
    rapids (line, x, y, z in the file, tool, clearance) that pass closer than margin, and the least clearance."""
    to_model = to_model_of(side)
    st, kern, bad, worst, prev = {}, {}, [], 99.0, None
    for i, ln in enumerate(lines):
        pts, _, _ = N.moves([ln], st)
        for (x, y, z, tool, rapid) in pts:
            if x is None or y is None or z is None:
                prev = None
                continue
            z0 = z - dz
            if prev is not None:
                if rapid and min(prev[2], z0) < margin + 0.05:
                    d = math.hypot(x - prev[0], y - prev[1])
                    n = max(1, int(d / (N.PX * 0.7)))
                    c = min(clearance(surf, to_model, prev[0] + (x - prev[0]) * q / n, prev[1] + (y - prev[1]) * q / n,
                                      prev[2] + (z0 - prev[2]) * q / n, tool, kern) for q in range(1, n + 1))
                    worst = min(worst, c)
                    if c < margin:
                        bad.append((i, x, y, z, tool, round(c, 3)))
                N.cut(surf, [(prev[0], prev[1], prev[2], tool, rapid), (x, y, z0, tool, rapid)], 0, to_model)
            prev = (x, y, z0)
    return bad, worst


def deslam_restart(path, side, state, dz):
    """oak_nc.deslam on one restart, with what is cut at the restart as the wood, then the same converter for every rapid
    closer than MARGIN to the wood with the zero right. Returns (zero-off fixes, margin fixes)."""
    def sim_off(ln, to_model, sh, surf=None):         # deslam's call; heights back to the original zero, wood as cut
        s, rap, rub = EC.simulate(ln, to_model, (sh[0], sh[1], sh[2] - dz), surf=state.copy())
        return s, [(c[0], c[1], c[2] + dz) + tuple(c[3:]) for c in rap], rub

    def sim_margin(ln, to_model, sh, surf=None):      # the margin, once a round: the rapid line's end, as deslam finds it
        if tuple(sh) != tuple(ONC.SHIFTS[0]):
            return None, [], []
        bad, _ = rapid_margins(ln, side, state.copy(), dz)
        return None, [(x + sh[0], y + sh[1], z + sh[2], t, 0.2) for (_, x, y, z, t, _) in bad], []
    a = ONC.deslam([(path, side, [])], N, types.SimpleNamespace(simulate=sim_off))
    b = ONC.deslam([(path, side, [])], N, types.SimpleNamespace(simulate=sim_margin))
    return a, b


def feed_limits(lines):
    """The fastest Z and the fastest feed any feed move asks for (arcs along the arc)."""
    mode, f, x, y, z = 0, None, None, None, None
    zmax, fmax, where = 0.0, 0.0, None
    for i, s in enumerate(lines):
        c = code(s)
        if not c or re.match(r'G(28|53)\b', c):
            continue
        for g in re.findall(r'G(\d+)', c):
            if int(g) in (0, 1, 2, 3):
                mode = int(g)
        w = words(c)
        if 'F' in w:
            f = w['F']
        if not any(k in w for k in 'XYZ'):
            continue
        nx, ny, nz = w.get('X', x), w.get('Y', y), w.get('Z', z)
        if None in (x, y, z) or None in (nx, ny, nz):
            x, y, z = nx, ny, nz
            continue
        if mode in (1, 2, 3):
            dxy = math.hypot(nx - x, ny - y)
            if mode in (2, 3) and ('I' in w or 'J' in w):
                cx, cy = x + w.get('I', 0.0), y + w.get('J', 0.0)
                rr = math.hypot(x - cx, y - cy)
                a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
                da = (a1 - a0) % (2 * math.pi) if mode == 3 else (a0 - a1) % (2 * math.pi)
                dxy = rr * (da if da > 1e-9 else 2 * math.pi)
            dl = math.hypot(dxy, nz - z)
            if f is not None and dl > 1e-9:
                zr = f * abs(nz - z) / dl
                if zr > zmax:
                    zmax, where = zr, i + 1
                fmax = max(fmax, f)
        x, y, z = nx, ny, nz
    return zmax, fmax, where


def disc_level(state, side, x, y, level, r=1.6):
    """Is the wood within r of (x, y) all at `level`, and how far is the nearest other height (a 10 mm look round)?"""
    from scipy.ndimage import distance_transform_edt
    mx, my = to_model_of(side)(x, y)
    ci, cj = int(mx / N.PX), int(my / N.PX)
    w = int(10 / N.PX)
    i0, i1, j0, j1 = max(ci - w, 0), min(ci + w + 1, state.shape[0]), max(cj - w, 0), min(cj + w + 1, state.shape[1])
    sub = np.abs(state[i0:i1, j0:j1] - level) <= 0.02
    yy, xx = np.mgrid[i0:i1, j0:j1]
    near = np.hypot((yy - ci) * N.PX, (xx - cj) * N.PX) <= r
    flat = bool(sub[near].all()) if near.any() else False
    d = distance_transform_edt(sub) * N.PX
    return flat, round(float(d[ci - i0, cj - j0]), 2) if 0 <= ci - i0 < d.shape[0] and 0 <= cj - j0 < d.shape[1] else 0.0


def where_on(side, x, y):
    mx, my = to_model_of(side)(x, y)
    for n, p in N.LAY['parts'].items():
        b = p['box']
        if b[0] <= mx <= b[2] and b[1] <= my <= b[3]:
            return 'on ' + n + "'s face"
    return 'in the frame round the parts'


# ------------------------------------------------------------------------------------------------ one restart
def header(t, lines, r, fin_body, dz, zx, zy, side, tools, n_m6):
    """The restart's own header: what it is, where Z0 is, then the original's notes that still apply."""
    name = t['name']
    n = len(lines)
    stage = pretty(t['title']) + ({'mid': ', continued', 'level': ', ' + t['extra']}.get(t['kind'], ''))
    lay = N.LAY
    W, L, T = lay['block']
    if side == 'top':
        xy = "XY0 the blank's front-left corner, as for %s.cnc" % name
        surf = 'the faced top' if dz > 1e-6 else 'the raw top'
    else:
        xy = 'XY0 the front-left corner as the blank now lies, turned like a page, as for %s_BOTTOM_page.cnc' % t['job']
        surf = 'the faced %s, the face now up' % ('back' if lay.get('part') == 'block' else 'underside')
    out = ['(%s RESTART from line %d of %d [%.1f%% of its lines], starting with: %s. Tools: %s [%d tool load%s]. %s; Z0 on the '
           'surface on the next line)' % (name, r + 1, n, 100.0 * r / n, stage, ', '.join(tools), n_m6, '' if n_m6 == 1 else 's', xy)]
    if dz > 1e-6:
        z0 = ('(Z0 HERE: %s, %.2f under the raw face the original zeroed on, which is cut away. Touch off at X%.1f Y%.1f, %s, '
              'set Z0 there, then run: every height in this file is from that surface)' % (surf, dz, zx, zy, where_on(side, zx, zy)))
    else:
        z0 = ('(Z0 HERE: %s, still uncut there - the same Z0 as the original. Touch off at X%.1f Y%.1f, %s, set Z0 there, then '
              'run)' % (surf, zx, zy, where_on(side, zx, zy)))
    out.append(z0)
    out.append('(RE-ZERO BEFORE RUNNING: after an alarm, a crash, a power cut or a reset, or if the blank moved, set XY0 again '
               '[front-left corner as the blank lies] and Z0 on the surface above. Stopped cleanly with nothing moved: XY0 still '
               'holds, %s. Every depth here is from the Z0 you set: touch off with care)'
               % ('but touch off Z0 on that surface even so - it is not the original Z0' if dz > 1e-6 else 'and so does Z0'))
    out.append('(The first move back down is a feed at F%d or slower from 0.5 over Z0, never a rapid. Anything already cut after line %d is cut '
               'again, in air. Made for %s.cnc, md5 %s, %d lines; any other version needs its own restart)'
               % (F_REENTER, r + 1, name, t['md5'], n))
    if side == 'bottom':
        out.append('(XY0 AS THE ORIGINAL: X on the left edge as the blank now lies, Y on the front edge. Right only if the blank is '
                   '%g across X to 0.1: the turn mirrors X about that width)' % W)

    def conv(s):                                      # heights in the original's notes, moved to this file's Z0
        s = re.sub(r'Z([-+]\d+(?:\.\d+)?)', lambda m: 'Z%+.2f' % (float(m.group(1)) + dz), s)
        s = re.sub(r'([\d.]+) below Z0', lambda m: '%.2f below Z0' % (float(m.group(1)) - dz), s)
        return re.sub(r'([\d.]+) over Z0', lambda m: '%.2f over Z0' % (float(m.group(1)) + dz), s)
    deep20 = min([float(m) for s in fin_body for m in re.findall(r'Z' + NUM, code(s))] or [0]) - dz
    hdr = lines[:next(i for i, s in enumerate(lines) if code(s).startswith('G90'))]
    moved = False
    for s in hdr:
        tag = s[1:].split(':')[0].split(' - ')[0].strip()
        if tag.startswith(('PARTS', 'HOLDING', 'HAND WORK AFTER', 'HAND WORK', 'WHAT', 'EXCEPTION', 'The outline from')) \
                and not tag.startswith('HAND WORK BEFORE'):
            c = conv(s)
            moved |= c != s
            out.append(c)
        elif tag.startswith('ORDER'):                 # its NEXT is the original's: the restart's own NEXT says what follows
            out.append(re.sub(r'\.?\s*NEXT:.*$', '', s[:-1]) + '. THIS RESTART STARTS AT: %s)' % stage)
        elif tag.startswith('REACH') and deep20 < -17.0 + 1e-6:
            c = conv(s)
            moved |= c != s
            out.append(c)
    if moved and dz > 1e-6:
        out.append('(The heights in the notes above are from this file\'s Z0, %.2f under the original\'s)' % dz)
    if t.get('next'):
        out.append('(NEXT: %s)' % t['next'])
    return out


def make_restart(t):
    """One restart: resume_at on a scratch copy, the oak rules on what it adds, then prove(). t comes from plan()."""
    t0 = time.time()
    lines = open(t['path']).read().splitlines()
    r, side, name = t['r'], t['side'], t['name']
    work = os.path.join(t['scratch'], name, 'r%d' % (r + 1))
    os.makedirs(work, exist_ok=True)
    copy = os.path.join(work, name + '.cnc')
    c = code(lines[r - 1])
    m = re.match(r'(?:G0\s*)?Z' + NUM + '$', c)
    assert m, '%s line %d is not a lift' % (name, r)
    rest = list(lines[r:])
    # resume_at puts the bit at Z15 over the restart; where the original moved sideways at the link's own height and then
    # cut on without a rapid down (a ramp from a low link), put that rapid down back, so resume_at makes it its re-entry
    # (rapid to 0.5 over the top, then F300) and the cut starts from where the original's did
    sc = scan(lines)
    z_l = sc['after'][r - 1][5]
    j = 0
    while j < len(rest):                              # skip what isn't a move, and the sideways rapids of the link
        cj = code(rest[j])
        wj = words(cj)
        if not any(q in wj for q in 'XYZ') or (re.match(r'G0\b', cj) and 'Z' not in wj):
            j += 1
            continue
        break
    if j < len(rest) and z_l is not None and z_l < RN.SAFE - 1e-6:
        mode_at = 0                                   # the modal G the original had at that line
        for q in range(r + j):
            for g in re.findall(r'G(\d+)', code(lines[q])):
                if int(g) in (0, 1, 2, 3):
                    mode_at = int(g)
        cj = code(rest[j])
        wj = words(cj)
        gj = [int(g) for g in re.findall(r'G(\d+)', cj) if int(g) in (0, 1, 2, 3)]
        mj = gj[-1] if gj else mode_at
        if not (mj == 0 and 'Z' in wj and 'X' not in wj and 'Y' not in wj):
            if not gj:                                # it ran in the mode before it: say so, the rapid down sets G0
                rest[j] = 'G%d %s' % (mode_at, rest[j].strip())
            rest[j:j] = ['G0 Z%.3f' % z_l]
    if float(m.group(1)) >= RN.LINK - 1e-6:
        cp, stop = lines[:r] + rest, r                 # resume_at backs up to this lift itself
    else:
        cp, stop = lines[:r] + ['G0 Z%.1f (scratch: a lift for resume_at to back up to)' % RN.SAFE] + rest, r + 1
    open(copy, 'w').write('\n'.join(cp) + '\n')
    sys.argv = ['resume_at.py', copy, '--line', str(stop), '--side', side, '--layout', os.environ['BLOCK1_LAYOUT'],
                '--keep-air', '--save-state', os.path.join(work, 'state.npy')]
    if t['before']:
        sys.argv += ['--before', ','.join(t['before'])]
    H.LIFT_OVER = 0.8                                 # eye_back_nc.CLEAR, as oak_nc.finish_program sets it
    H.Z_BOTTOM = t['z_bottom']
    R.main()
    got = [f for f in os.listdir(work) if f.startswith(name + '_from_') and f.endswith('.cnc')]
    assert len(got) == 1, got
    raw = open(os.path.join(work, got[0])).read().splitlines()
    assert raw[0].startswith('(%s CONTINUED from line' % name) and raw[1].startswith('(Z0 HERE') and raw[2].startswith('(was in'), raw[:3]
    state_r = np.load(os.path.join(work, 'state.npy'))
    dz, zx, zy, what = R.zero_surface(N, state_r, to_model_of(side))
    zx, zy = round(zx, 1), round(zy, 1)
    assert 'X%.1f Y%.1f' % (zx, zy) in raw[1], raw[1]
    body = raw[3:]
    body = [s.replace('(T%d as it was)' % t['tool'], '(T%d: this file starts with it)' % t['tool']) for s in body]
    # resume_at's re-entry goes down from 0.5 over the OLD zero (Z0.5 + dz here): from 0.5 over this Z0 instead
    k_cut = first_cut(body, 0)
    k = 0
    while k < len(body) - 1 and (k_cut is None or k < k_cut):
        m_ = re.fullmatch(r'G1 Z' + NUM + r' F%d' % F_REENTER, code(body[k + 1]))
        if code(body[k]) == 'G0 Z%.3f' % (0.5 + dz) and m_:
            if float(m_.group(1)) < 0.5 - 1e-9:
                body[k] = 'G0 Z0.500'
            else:                                     # the old target is still 0.5 or more over this Z0: in air, as it was
                body[k:k + 2] = ['G0 Z%.3f' % float(m_.group(1))]
                k_cut = first_cut(body, 0)
        k += 1
    # the first move down below 0.5 over Z0: a straight feed down, F_REENTER or slower, from a rapid to 0.5 over Z0
    # (a faster straight G1 is split; a slow one from higher up gets the rapid to 0.5 in front of it)
    mode, x, y, z, f = 0, None, None, None, None
    for k, s in enumerate(body):
        cc = code(s)
        gs = [int(g) for g in re.findall(r'G(\d+)', cc) if int(g) in (0, 1, 2, 3)]
        if gs:
            mode = gs[-1]
        w = words(cc)
        if 'F' in w:
            f = w['F']
        if 'Z' in w and w['Z'] < 0.5 - 1e-9 and (z is None or z >= 0.5 - 1e-9):
            straight = mode == 1 and None not in (x, y) and abs(w.get('X', x) - x) < 1e-6 and abs(w.get('Y', y) - y) < 1e-6
            if straight and (w.get('F', f) or 0) > F_REENTER:
                body[k:k + 1] = ['G0 Z0.500', 'G1 Z%.3f F%d' % (w['Z'], F_REENTER)]
                for q in range(k + 2, len(body)):     # the next move gets its own feed back
                    cq = code(body[q])
                    if re.search(r'[XYZ]' + NUM, cq):
                        if 'F' not in cq and not cq.startswith('G0'):
                            body[q] = body[q].rstrip() + ' F%g' % w.get('F', f)
                        break
            elif straight and z is not None and z > 0.5 + 1e-6:
                body[k:k + 1] = ['G0 Z0.500', s if gs else 'G1 ' + s.strip()]
            elif not straight and mode in (1, 2, 3):   # a ramp or helix into the cut: F_REENTER while it goes down
                if z is not None and z > 0.5 + 1e-6:
                    body[k:k] = ['G0 Z0.500']
                    k += 1
                f_run, zq, q = f, z, k
                while q < len(body) and q < k + 200:
                    cq = code(body[q])
                    wq = words(cq)
                    if 'F' in wq:
                        f_run = wq['F']
                    if not any(c_ in wq for c_ in 'XYZ'):
                        q += 1
                        continue
                    if re.match(r'G0\b', cq) or wq.get('Z', zq) >= zq - 1e-9:
                        if re.search(r'G[123]\b', cq) or not re.match(r'G', cq):
                            if 'F' not in cq and not re.match(r'G0\b', cq):
                                body[q] = body[q].rstrip() + ' F%g' % f_run      # the program's own feed back
                        break
                    if f_run > F_REENTER:
                        body[q] = re.sub(r'\s*F[-+]?\d*\.?\d+', '', body[q].split('(')[0]).rstrip() + ' F%d' % F_REENTER + \
                            ((' (' + body[q].split('(', 1)[1]) if '(' in body[q] else '')
                    zq = wq.get('Z', zq)
                    q += 1
            break
        if any(q in w for q in 'XYZ'):
            x, y, z = w.get('X', x), w.get('Y', y), w.get('Z', z)
    fin = os.path.join(work, 'final.cnc')
    tools_seq = [int(m_.group(1)) for s in body for m_ in [re.match(r'T(\d+)M6', code(s))] if m_]
    tools = []
    for q in tools_seq:
        tools.append('T%d' % q + (' again' if 'T%d' % q in tools else ''))
    hdr = header(t, lines, r, body, dz, zx, zy, side, tools, len(tools_seq))
    open(fin, 'w').write('\n'.join(hdr + body) + '\n')
    n_z1 = ONC.zfeed(fin)
    st_rapid = sim(lines[:r], side, np.load(t['before_rapid_npy']))[0]
    n_off, n_margin = deslam_restart(fin, side, st_rapid, dz)
    n_z2 = ONC.zfeed(fin)
    out = open(fin).read().splitlines()
    tm = nc_time(fin)
    tm_s = '%.1f' % tm if tm is not None else '?'
    sv = t['t_orig'] - (tm or 0)
    out.insert(2, '(TIME: about %s min by nc_time.py, plus about 1 min for each of the %d tool loads; the whole file is about %.1f, '
                  '%s. The Carvera\'s own figure runs longer, take that as the real one)'
               % (tm_s, len(tools_seq), t['t_orig'], ('so about %.1f saved' % sv) if sv >= 0.1 else
                  'so nothing saved' + (': its rapids near the wood are feeds here, in case the new zero is off'
                                        if n_off + n_margin else '')))
    open(fin, 'w').write('\n'.join(out) + '\n')
    res = dict(file=t['file'], program=name, restart_line=r + 1, kind=t['kind'], stage=pretty(t['title']),
               extra=t.get('extra', ''), tool=t['tool'], tools=tools, tool_loads=len(tools_seq), dz=round(dz, 3),
               touch_off=[zx, zy], touch_where=where_on(side, zx, zy), z0_surface=what, minutes=tm,
               saved=round(t['t_orig'] - (tm or 0), 1), zfeed_slowed=n_z1 + n_z2, deslam_fixed=n_off, margin_fixed=n_margin,
               state_vs_resume_at=None)
    res.update(prove(t, lines, r, out, dz, zx, zy, state_r, st_rapid))
    w = res.get('t3_zero_low_warning')
    if w:
        k = next(i for i, s in enumerate(out) if s.startswith('(The first move back down'))
        out.insert(k + 1, '(T3 COUNTERSINKS ARE CUT FROM THIS Z0: touch off to 0.1. Set more than %.2f too low, T3\'s plain shank rubs '
                          'the countersinks\' rims [0.5 too low: %.2f into them]; set high, they come out shallow by as much)'
                   % (w['rubs_from_mm_low'], w['worst_mm_at_0_5_low']))
    res['seconds'] = round(time.time() - t0, 1)
    if res['ok']:
        dest = os.path.join(t['out_dir'], t['file'])
        res['written'] = put(dest, out)
    return res


def move_list(lines, dz=0.0):
    """Each move's end point (Z put back by dz; anything 14 or higher is 'high'), arc centre and whether it is a rapid."""
    mode, x, y, z, out = 0, None, None, None, []
    for s in lines:
        c = code(s)
        if not c or re.match(r'G(28|53)\b', c):
            continue
        gs = [int(g) for g in re.findall(r'G(\d+)', c) if int(g) in (0, 1, 2, 3)]
        if gs:
            mode = gs[-1]
        w = words(c)
        if not any(k in w for k in 'XYZ'):
            continue
        x, y = w.get('X', x), w.get('Y', y)
        if 'Z' in w:
            z = w['Z'] - dz
        zz = 'high' if z is not None and z >= 14.0 else (None if z is None else round(z, 3))
        arc = (round(w.get('I', 0.0), 3), round(w.get('J', 0.0), 3)) if mode in (2, 3) else None
        out.append(((None if x is None else round(x, 3)), (None if y is None else round(y, 3)), zz,
                    mode if mode in (2, 3) else 'line', arc, mode == 0))
    return out


def prove(t, lines, r, fin, dz, zx, zy, state_r, st_rapid):
    """Every check on one restart. ok only if all pass."""
    side, name = t['side'], t['name']
    res, fails = {}, []
    # 1. what is cut at the restart: block1's simulate against resume_at's own map
    st_main = sim(lines[:r], side, np.load(t['before_main_npy']))[0]
    res['state_vs_resume_at'] = round(float(np.abs(st_main - state_r).max()), 4)
    if res['state_vs_resume_at'] > EQUAL_TOL:
        fails.append('state differs from resume_at\'s by %.3f' % res['state_vs_resume_at'])
    # 2. the whole file against what came before plus the restart, Z put back: the same wood left
    eq = {}
    for tag, sb, sf in (('main', st_main, t['full_main_npy']), ('rapid', st_rapid, t['full_rapid_npy'])):
        if tag == 'rapid' and t['full_rapid_npy'] == t['full_main_npy']:
            continue
        got = sim(fin, side, sb.copy(), dz)[0]
        eq[tag] = round(float(np.abs(got - np.load(sf)).max()), 4)
    res['equal_worst_mm'] = eq
    if max(eq.values()) > EQUAL_TOL:
        fails.append('final surface differs from the whole file by %.3f' % max(eq.values()))
    # 3. rapids against the wood left (the state with more wood), MARGIN
    bad, worst = rapid_margins(fin, side, st_rapid.copy(), dz)
    res['rapids_within_margin'] = len(bad)
    res['rapid_least_clearance'] = round(worst, 3)
    if bad:
        fails.append('%d rapids within %.1f of the wood, e.g. line %d' % (len(bad), MARGIN, bad[0][0] + 1))
    # 4. the zero off by 0.5 in X, Y or Z: no rapid into wood over 0.1, no T3 shank rub
    aud, res['t3_zero_low_warning'] = {}, None
    for sh in ONC.SHIFTS:
        _, rap, rub = sim(fin, side, st_rapid.copy(), dz, sh)
        nr = sum(1 for q in rap if q[4] > 0.1)
        aud['%+.1f,%+.1f,%+.1f' % sh] = [nr, len(rub)]
        if nr:
            fails.append('zero off %s: %d rapids into wood' % (sh, nr))
        if rub and sh[0] == 0 and sh[1] == 0 and sh[2] < 0:
            # the restart's Z0 is touched off on the faced surface, so a low zero sinks the countersinks (the original's
            # facing moves with its zero, a restart's doesn't): a warning with the tolerance, in the header (make_restart)
            w = max(q[3] for q in rub)
            res['t3_zero_low_warning'] = dict(rubs=len(rub), worst_mm_at_0_5_low=round(w, 2),
                                              rubs_from_mm_low=round(0.55 - w, 2))
        elif rub:
            fails.append('zero off %s: %d T3 shank rubs' % (sh, len(rub)))
    _, rap0, rub0 = sim(fin, side, st_rapid.copy(), dz)
    nut = EC.simulate.nut
    res['zero_off_audit'] = aud
    res['exact_zero'] = dict(rapids_into_wood=len(rap0), t3_rubs=len(rub0), collet_nut_least=round(nut[0], 2))
    if rap0 or rub0:
        fails.append('exact zero: %d rapids into wood, %d T3 rubs' % (len(rap0), len(rub0)))
    if nut[0] < 1.0:
        fails.append('collet nut within %.2f of the wood' % nut[0])
    # 5. feeds
    zmax, fmax, zline = feed_limits(fin)
    res['z_feed_max'], res['feed_max'] = round(zmax, 1), fmax
    if zmax > ONC.Z_MAX + 0.5:
        fails.append('Z feed %.0f at line %s' % (zmax, zline))
    if fmax > 1200 + 1e-6:
        fails.append('feed %.0f' % fmax)
    # 6. comments: one plain (...) at the end of its line
    badc = [i + 1 for i, s in enumerate(fin) if not re.fullmatch(r'[^()]*(\([^()]*\))?\s*', s)]
    res['bad_comments'] = len(badc)
    if badc:
        fails.append('bracket inside a comment at lines %s' % badc[:5])
    # 7. the tool block before any cut: the bit and spindle in force at the restart, and M6
    m6 = [i for i, s in enumerate(fin) if re.match(r'T\d+M6', code(s))]
    fc = first_cut(fin, 0)
    lowz = next((i for i, s in enumerate(fin) if re.search(r'Z' + NUM, code(s)) and
                 float(re.search(r'Z' + NUM, code(s)).group(1)) < 0.5), None)
    s_idx = next((i for i in range(m6[0] + 1, len(fin)) if re.search(r'\bS(\d+)\s*M3\b', code(fin[i]))), None) if m6 else None
    ok_tb = bool(m6) and s_idx is not None and fc is not None and m6[0] < s_idx < fc and (lowz is None or s_idx < lowz) \
        and int(re.match(r'T(\d+)M6', code(fin[m6[0]])).group(1)) == t['tool'] \
        and int(re.search(r'\bS(\d+)\s*M3\b', code(fin[s_idx])).group(1)) == t['spin']
    res['tool_block'] = dict(ok=ok_tb, tool=t['tool'], spindle=t['spin'])
    if not ok_tb:
        fails.append('tool block')
    # 8. line 1 and line 2
    l1 = fin[0]
    ok1 = name in l1 and ('line %d ' % (r + 1)) in l1 and ('[%d tool load' % len(m6)) in l1
    ok2 = fin[1].startswith('(Z0 HERE') and ('X%.1f Y%.1f' % (zx, zy)) in fin[1]
    res['line1_ok'], res['line2_ok'] = ok1, ok2
    if not (ok1 and ok2):
        fails.append('line 1 or 2')
    # 9. the touch-off spot is on that surface, in both states
    tch = {}
    for tag, stt in (('main', st_main), ('rapid', st_rapid)):
        flat, rad = disc_level(stt, side, zx, zy, -dz)
        tch[tag] = dict(flat_under_bit=flat, flat_radius_mm=rad)
        if not flat:
            fails.append('touch-off spot not on the surface (%s)' % tag)
    res['touch_off_check'] = tch
    # 10. the first move down: F_REENTER from 0.5 over Z0
    mode, x, y, z, f, ok_re = 0, None, None, None, None, False
    for i, s in enumerate(fin):
        cc = code(s)
        for g in re.findall(r'G(\d+)', cc):
            if int(g) in (0, 1, 2, 3):
                mode = int(g)
        w = words(cc)
        if 'F' in w:
            f = w['F']
        if not any(q in w for q in 'XYZ'):
            continue
        if 'Z' in w and w['Z'] < 0.5 - 1e-9:           # a straight feed down, at F_REENTER or slower, from 0.5 over Z0 or higher
            ok_re = mode in (1, 2, 3) and None not in (x, y, z) and (f or 1e9) <= F_REENTER and z >= 0.5 - 1e-9
            res['reentry'] = dict(line=i + 1, from_z=z, to_z=w['Z'], feed=f)
            break
        x, y, z = w.get('X', x), w.get('Y', y), w.get('Z', z)
    res['reentry_ok'] = ok_re
    if not ok_re:
        fails.append('first move down is not F%d from 0.5 over Z0' % F_REENTER)
    # 11. travel, as the pipeline checks it
    H.Z_BOTTOM = t['z_bottom']
    try:
        H.check_travel(fin, t['file'])
        res['travel'] = 'inside the blank plus the facing margin, Z %.2f..%.1f' % (H.Z_BOTTOM, H.Z_TOP)
    except Exception as e:
        res['travel'] = 'FAIL: %s' % e
        fails.append(res['travel'])
    # 12. feed_by_load: the load rule holds (it would slow nothing), with what was cut before as its --before
    work = os.path.join(t['scratch'], name, 'r%d' % (r + 1))
    pre = os.path.join(work, 'prefix.cnc')
    open(pre, 'w').write('\n'.join(lines[:r]) + '\n')
    uns = os.path.join(work, 'final_at_original_zero.cnc')
    open(uns, 'w').write('\n'.join(s if s.lstrip().startswith('(') else
                                   re.sub(r'Z' + NUM, lambda m_: 'Z%.3f' % (float(m_.group(1)) - dz), s) for s in fin) + '\n')
    p = subprocess.run([PY, '-I', os.path.join(B1, 'feed_by_load.py'), uns, '--side', side, '--out', os.path.join(work, 'fbl.cnc'),
                        '--before', ','.join(t['before'] + [pre])], capture_output=True, text=True, env=dict(os.environ))
    m_ = re.search(r'(\d+) moves slowed', p.stdout)
    res['feed_by_load_slowed'] = int(m_.group(1)) if m_ else ('error: ' + p.stderr[-200:])
    if not m_ or int(m_.group(1)) > t.get('fbl_orig', 0):
        fails.append('feed_by_load would slow %s moves' % res['feed_by_load_slowed'])
    # 13. every move of the original from the restart line on is in the restart, in order: same end point and arc centre
    #     (a rapid made a feed counts as the same move; extra moves - the re-entry, pecks - are allowed)
    a, b = move_list(lines[r:]), move_list(fin, dz)
    same = lambda p, q: p[:2] == q[:2] and (p[2] == q[2] or q[2] is None) and p[3] == q[3] and p[4] == q[4]
    i, changed = 0, []
    for mv in b:
        if i < len(a) and (same(mv, a[i]) or a[i][0] is None):
            i += 1
        elif i + 1 < len(a) and same(mv, a[i + 1]):
            changed.append(a[i])
            i += 2
    missing = len(a) - i
    res['original_moves'] = len(a)
    res['moves_changed'] = [dict(x=q[0], y=q[1], z=q[2], rapid=q[5]) for q in changed]
    if missing or any(not q[5] for q in changed):
        fails.append('%d original moves missing, %d changed (%s)' % (missing, len(changed), changed[:2]))
    res['fails'] = fails
    res['ok'] = not fails
    return res


def put(dest, out):
    """Write a restart into resume/, moving an older different one to resume/superseded/ first."""
    text = '\n'.join(out)
    if os.path.exists(dest):
        if open(dest).read() == text:
            return 'unchanged'
        sd = os.path.join(os.path.dirname(dest), 'superseded')
        os.makedirs(sd, exist_ok=True)
        bk = os.path.join(sd, '%s_%s' % (time.strftime('%Y%m%d_%H%M%S'), os.path.basename(dest)))
        assert not os.path.exists(bk)
        os.rename(dest, bk)
    H.write_program(dest, out)
    return 'written'


# ------------------------------------------------------------------------------------------------ a job
def programs(job):
    d = os.path.join(HERE, 'nc', job)
    lay = json.load(open(os.path.join(HERE, job, 'layout.json')))
    rep = json.load(open(os.path.join(d, job + '.json')))
    face_b = lay['face_bottom']
    reach_top = max(17.0, rep['top_deepest'] + 0.1)
    path = lambda suf: os.path.join(d, '%s_%s.cnc' % (job, suf))
    page, eng = path('BOTTOM_page'), path('BOTTOM_engrave')
    eng = eng if os.path.exists(eng) else None
    out = []
    for suf, side in PROGS:
        p = path(suf)
        if not os.path.exists(p):
            continue
        before_main = {'BOTTOM_engrave': [page], 'BOTTOM_outline': [page] + ([eng] if eng else [])}.get(suf, [])
        before_rapid = {'BOTTOM_engrave': [page], 'BOTTOM_outline': [page]}.get(suf, [])
        out.append(dict(job=job, key=suf, path=p, side=side, name='%s_%s' % (job, suf), before=before_main,
                        before_rapid=before_rapid, z_bottom=-(reach_top + 0.05) if side == 'top' else -(17.0 + face_b + 0.05)))
    return out


def baseline(pg, scratch):
    """What the side's earlier files leave, and what the whole file leaves after them (saved for the workers)."""
    side = pg['side']
    lines = open(pg['path']).read().splitlines()
    for tag, before in (('main', pg['before']), ('rapid', pg['before_rapid'])):
        s = np.zeros((int(round(N.W / N.PX)), int(round(N.L / N.PX))))
        for b in before:
            s = sim(open(b).read().splitlines(), side, s)[0]
        fb = os.path.join(scratch, '%s_before_%s.npy' % (pg['name'], tag))
        np.save(fb, s)
        ff = os.path.join(scratch, '%s_full_%s.npy' % (pg['name'], tag))
        np.save(ff, sim(lines, side, s.copy())[0])
        pg['before_%s_npy' % tag], pg['full_%s_npy' % tag] = fb, ff
    if pg['before'] == pg['before_rapid']:
        pg['full_rapid_npy'] = pg['full_main_npy']
    pg['t_orig'] = nc_time(pg['path'])
    pg['md5'] = md5(pg['path'])
    pg['n_lines'] = len(lines)
    raw = open(pg['path'], 'rb').read()
    pg['size'] = len(raw)
    pg['bytes'] = [0]
    for ln in raw.split(b'\n'):
        pg['bytes'].append(pg['bytes'][-1] + len(ln) + 1)
    # feed_by_load on the original, with its earlier files: what the restarts are held to
    p = subprocess.run([PY, '-I', os.path.join(B1, 'feed_by_load.py'), pg['path'], '--side', side, '--out',
                        os.path.join(scratch, pg['name'] + '_fbl.cnc')] + (['--before', ','.join(pg['before'])] if pg['before'] else []),
                       capture_output=True, text=True, env=dict(os.environ))
    m = re.search(r'(\d+) moves slowed', p.stdout)
    pg['fbl_orig'] = int(m.group(1)) if m else 0
    H.Z_BOTTOM = pg['z_bottom']
    H.check_travel(lines, pg['name'])                 # the original passes the travel check these restarts use
    return pg


def tasks_for(pg, points, scratch, out_dir, nxt):
    lines = open(pg['path']).read().splitlines()
    sc = scan(lines)
    ts = []
    for r, kind, title, extra in points:
        tool, spin = sc['after'][r - 1][0], sc['after'][r - 1][1]
        t = dict(pg, r=r, kind=kind, title=title, extra=extra, tool=tool, spin=spin, scratch=scratch, out_dir=out_dir,
                 next=nxt.get(pg['key'], ''), file=restart_name(pg['name'], r, kind, title, extra, len(lines)))
        ts.append(t)
    return ts


def worker_init(job, scratch):
    os.environ['OAK_RESUME_SCRATCH'] = scratch
    init(job)


def run_one(t):
    import io
    import contextlib
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            return make_restart(t)
    except BaseException as e:                         # resume_at exits with SystemExit on a problem
        import traceback
        return dict(file=t['file'], program=t['name'], restart_line=t['r'] + 1, ok=False,
                    fails=['error: %r' % (e,), traceback.format_exc()[-1500:]], log=buf.getvalue()[-500:])


def plan(job, scratch):
    """Every program's restart points and tasks."""
    pgs = programs(job)
    out_dir = os.environ.get('OAK_RESUME_OUT') or os.path.join(HERE, 'nc', job, 'resume')      # the env: testing only
    pts, first = {}, {}
    for pg in pgs:
        lines = open(pg['path']).read().splitlines()
        p, sc, start = pick(lines, pg['key'])
        pts[pg['key']] = p
        if p:
            first[pg['key']] = restart_name(pg['name'], p[0][0], p[0][1], p[0][2], p[0][3], len(lines))
    W = N.LAY['block'][0]
    fb = N.LAY['face_bottom']
    nxt = {'TOP': 'drill the T2 marks by hand as HAND WORK AFTER says, turn the blank like a page and run %s_BOTTOM_page.cnc, '
                  'the original, zeroed as its own header says [Z0 on the raw face then up]' % job}
    later = [first.get(k) for k in ('BOTTOM_engrave', 'BOTTOM_outline') if first.get(k)]
    if later:
        nxt['BOTTOM_page'] = ('with Z0 on the faced face, run %s from resume/, NOT the original%s: the originals zero on the raw '
                              'face this file faced away, and would cut %.2f too deep. The engraving is optional'
                              % (' then '.join(later), 's' if len(later) > 1 else '', fb))
    if first.get('BOTTOM_outline') and first.get('BOTTOM_engrave'):
        nxt['BOTTOM_engrave'] = ('with Z0 on the faced face, run %s from resume/, NOT the original: it zeroes on the raw face, '
                                 'which is cut away, and would cut %.2f too deep' % (first['BOTTOM_outline'], fb))
    tasks = []
    for pg in pgs:
        baseline(pg, scratch)
        tasks += tasks_for(pg, pts[pg['key']], scratch, out_dir, nxt)
    return pgs, tasks, out_dir


def write_index(job, pgs, results, out_dir):
    """INDEX.md: per program, one row per restart file, so Kai can pick by the stage, the line or the percent."""
    lay = N.LAY
    W, L, T = lay['block']
    byp = {}
    for x in results:
        byp.setdefault(x['program'], []).append(x)
    fb = lay['face_bottom']
    o = ['# Restart files: `%s` (%s, %g x %g x %g blank)' % (job, lay.get('what', job), W, L, T), '',
         'Built %s by `hardware/cnc/wing_oak/resume_menu.py` (README.md beside the jobs, "Restarting after a stop"). Kai, '
         '2026-12-12: the job started on the machine and did not finish, and which file and line it stopped at is not known. '
         'So every program below has restart files at every stage, every tool load, every outline level, and about every '
         '10%% of the file inside long stages.' % time.strftime('%Y-%m-%d %H:%M'), '',
         '## How to pick', '',
         '1. Find the program that was running, and where it stopped: the line number or the percent the Carvera showed, or '
         'the stage it was cutting.',
         '2. Pick the row whose range contains that line or percent. If unsure, take the row before: it only cuts again, in air, '
         'what was already cut. Take the row before too if the line is within %d lines of a row\'s start (the Carvera reads '
         'ahead of the bit).' % BACK,
         '3. If it stopped on an alarm, a crash or a power cut, or the blank moved: re-zero XY at the front-left corner as the '
         'blank lies, and Z on the surface the row names (it is on line 2 of the file, with an X Y to touch off at). If it was '
         'stopped cleanly and nothing moved, the same rule still applies to Z: these files zero on the surface named on line 2, '
         'not on the raw face the original zeroed on (that face is cut away).',
         '4. Load the bit the row names and run the file. Then carry on with the job: each restart\'s header ends with a NEXT line.',
         '5. **After restarting the page or the engraving file** (so Z0 is now on the faced face): run the engraving and the '
         'outline from the rows marked FROM THE START, not the originals. The originals zero on the raw face, which the page '
         'faces away: with Z0 on the faced face they would cut %.2f too deep.' % fb,
         '6. For an exact line (or percent) instead of a row: `~/.local/share/crown-cad/bin/python -I hardware/cnc/wing_oak/'
         'resume_menu.py hardware/cnc/wing_oak/nc/%s/<program>.cnc --line N` (or `--percent P`). It backs up %d lines, then to '
         'the last link, writes the file here and runs every check below on it.' % (job, BACK), '',
         'The ranges are the original file\'s own line numbers. "% lines" is the share of its lines; "% bytes" the share of '
         'its size (the two differ a little; use whichever the Carvera shows, both point at the same row).', '',
         '## The programs these restarts are for', '',
         'These match only these files (the ones in `nc/%s/` today). A rebuilt program needs a rebuilt menu (`resume_menu.py %s`).'
         % (job, job), '', '| Program | Lines | md5 | Time (nc_time) |', '|---|---|---|---|']
    for pg in pgs:
        o.append('| `%s.cnc` | %d | `%s` | %.1f min |' % (pg['name'], pg['n_lines'], pg['md5'], pg['t_orig']))
    if job == 'blocks':
        o += ['', 'These are the default 21.5-thick build (blank 45 x 138 x 21.5; the bottom files say "built for the blank 21.00 '
              'thick after the top\'s facing"). The 21.0-thick variant that was also built and checked is NOT in `nc/blocks/`: its '
              'programs are in `superseded/nc_review_attempts/blocks_stock_21.0_variant/` (different md5s) and only its check, '
              '`blocks_check_stock_21.0_thick.json`, sits in `nc/blocks/`. No restarts were made for it.']
    for pg in pgs:
        rs = sorted([x for x in byp.get(pg['name'], []) if x.get('ok')], key=lambda x: x['restart_line'])
        n, by = pg['n_lines'], pg['bytes']
        o += ['', '## `%s.cnc` (%d lines, about %.1f min)' % (pg['name'], n, pg['t_orig']), '',
              '| Stopped at line | % lines | % bytes | Run this | It starts with | Bit | Z0: touch off on | Saves |',
              '|---|---|---|---|---|---|---|---|']
        starts = [x['restart_line'] for x in rs]
        if pg['key'] in ('TOP', 'BOTTOM_page'):
            end0 = (starts[0] - 1) if starts else n
            o.append('| 1 - %d | 0 - %.1f | 0 - %.1f | the original `%s.cnc` | its first stage, the facing | T20 | as its own header '
                     'says: the raw face, which is still there if it stopped before the facing finished: touch off where the '
                     'facing has not reached | - |' % (end0, 100.0 * end0 / n, 100.0 * by[end0] / pg['size'], pg['name']))
        for k, x in enumerate(rs):
            a = x['restart_line']
            b = (rs[k + 1]['restart_line'] - 1) if k + 1 < len(rs) else n
            st = x['stage'] + {'mid': ', continued', 'level': ', ' + x.get('extra', '')}.get(x['kind'], '')
            if k == 0 and pg['key'] in ('BOTTOM_engrave', 'BOTTOM_outline'):
                st = '**FROM THE START** (Z0 on the faced face). ' + st
                a_show = 1
            else:
                a_show = a
            bits = x['tools'][0] + ((' (then %s)' % ', '.join(x['tools'][1:])) if len(x['tools']) > 1 else '')
            z0 = '%s, X%.1f Y%.1f, %s' % ('faced face, %.2f under the raw face' % x['dz'] if x['dz'] > 1e-6 else 'raw face',
                                          x['touch_off'][0], x['touch_off'][1], x['touch_where'].replace("'s face", ''))
            if x.get('t3_zero_low_warning'):
                z0 += '. **T3 countersinks: touch off to 0.1**'
            o.append('| %d - %d | %.1f - %.1f | %.1f - %.1f | `resume/%s` | %s | %s | %s | %.1f min |'
                     % (a_show, b, 100.0 * (a_show - 1) / n, 100.0 * b / n, 100.0 * by[a_show - 1] / pg['size'], 100.0 * by[b] / pg['size'],
                        x['file'], st, bits, z0, max(0.0, x['saved'])))
    bad = [x for x in results if not x.get('ok')]
    ok = [x for x in results if x.get('ok')]
    o += ['', '## What was proven for every file above', '',
          'Each restart was simulated in block1\'s 0.1 mm height map (nc_sim, as oak_check.py runs it; the bottom files turned '
          'like a page, X mirrored about %g), starting from what the side\'s earlier files and the original up to the restart '
          'line leave. A file is written here only if every check passed:' % W, '',
          '- **Same result:** the original up to the restart plus the restart (its Z put back to the original zero) leaves the '
          'same wood as the whole original, within %.2f mm everywhere. Worst over all %d files: %.4f mm. The outline\'s restarts '
          'are checked with and without the engraving before them.' % (EQUAL_TOL, len(ok), max([max(x['equal_worst_mm'].values()) for x in ok] or [0])),
          '- **Rapids:** no rapid comes within %.1f mm of the wood left at that moment (least clearance over all files: %.2f mm). '
          'Rapids that did were made feeds by oak_nc.deslam\'s converter (%d lines in all).' % (
              MARGIN, min([x['rapid_least_clearance'] for x in ok] or [0]), sum(x['margin_fixed'] for x in ok)),
          '- **Zero off by 0.5** in X, Y or Z (the skill\'s audit, against what is cut at the restart): no rapid into wood over 0.1, '
          'no T3 shank rub with X or Y off. oak_nc.deslam ran on every file the same way (%d rapids made feeds in all).'
          % sum(x['deslam_fixed'] for x in ok)] + ([
          '- **Not passed, and said in the header: Z0 set 0.5 too low with T3 still to run** (%d files, marked in the Z0 column). '
          'The original\'s facing moves with its zero, a restart\'s is already done, so the countersinks come out as much too deep: '
          'from %.2f low T3\'s plain shank rubs their rims (%.2f into them at 0.5 low). Those files say "touch off to 0.1".'
          % (sum(1 for x in ok if x.get('t3_zero_low_warning')),
             min(x['t3_zero_low_warning']['rubs_from_mm_low'] for x in ok if x.get('t3_zero_low_warning')),
             max(x['t3_zero_low_warning']['worst_mm_at_0_5_low'] for x in ok if x.get('t3_zero_low_warning')))]
          if any(x.get('t3_zero_low_warning') for x in ok) else []) + [
          '- **Feeds:** no Z feed over 600 mm/min (fastest %.0f), no feed over 1200 (oak_nc.zfeed ran on every file); '
          'feed_by_load.py, rerun on each restart with what was cut before it, slows nothing (the load rule holds).'
          % max([x['z_feed_max'] for x in ok] or [0]),
          '- **The first move back down** is a rapid to 0.5 over Z0, then a feed at F%d or slower, never a rapid (where the '
          'original\'s own entry there is a ramp, the ramp runs at F%d until it stops going down).' % (F_REENTER, F_REENTER),
          '- **The same moves:** every move of the original from the restart line on is in the restart, in order, with the same end '
          'point and arc centre (Z put back); a rapid made a feed counts as the same move. Changed: %s.'
          % ('none' if not any(x.get('moves_changed') for x in ok) else '; '.join(
              '%s, %d rapid%s ending lower, 0.5 over the new Z0 [the rapid and zero-off checks above cover it]'
              % (x['file'], len(x['moves_changed']), '' if len(x['moves_changed']) == 1 else 's') for x in ok if x.get('moves_changed'))),
          '- **Tool block** with the right bit, spindle speed and M6 before any cut; **line 1** names the program, the restart line '
          'and the tool loads; **line 2** names the Z0 surface and an X Y on it, and the simulation has that surface flat under the '
          'whole bit there.',
          '- **Comments:** one plain (...) at the end of its line, nothing bracketed inside one.',
          '- **Travel:** block1\'s check (inside the blank plus the facing margin, Z within the bit\'s reach).',
          '- The original header\'s PARTS, HOLDING, ORDER, HAND WORK AFTER and REACH lines are carried over, heights moved to the new Z0.',
          '', 'Per-file numbers: `menu.json` beside this file.']
    if bad:
        o += ['', '## NOT built (a check failed)', ''] + ['- `%s`: %s' % (x['file'], '; '.join(str(f) for f in x['fails'][:3])) for x in bad]
    text = '\n'.join(o) + '\n'
    dest = os.path.join(out_dir, 'INDEX.md')
    if os.path.exists(dest) and open(dest).read() != text:
        sd = os.path.join(out_dir, 'superseded')
        os.makedirs(sd, exist_ok=True)
        os.rename(dest, os.path.join(sd, '%s_INDEX.md' % time.strftime('%Y%m%d_%H%M%S')))
    open(dest, 'w').write(text)
    mj = os.path.join(out_dir, 'menu.json')
    if os.path.exists(mj):
        sd = os.path.join(out_dir, 'superseded')
        os.makedirs(sd, exist_ok=True)
        os.rename(mj, os.path.join(sd, '%s_menu.json' % time.strftime('%Y%m%d_%H%M%S')))
    json.dump(dict(job=job, programs=[{k: pg[k] for k in ('name', 'n_lines', 'md5', 't_orig', 'fbl_orig')} for pg in pgs],
                   restarts=sorted(results, key=lambda x: (x['program'], x['restart_line']))), open(mj, 'w'), indent=1, default=str)
    return dest


def run_job(job, workers, only=None, limit=None):
    scratch = os.path.join(SCRATCH, '%s_%s' % (job, time.strftime('%Y%m%d_%H%M%S')))
    os.makedirs(scratch, exist_ok=True)
    os.environ['OAK_RESUME_SCRATCH'] = scratch
    init(job)
    pgs, tasks, out_dir = plan(job, scratch)
    if only:
        tasks = [t for t in tasks if t['key'] in only.split(',')]
    if os.environ.get('OAK_RESUME_AT'):                # testing: only these restart lines
        tasks = [t for t in tasks if str(t['r'] + 1) in os.environ['OAK_RESUME_AT'].split(',')]
    if limit:
        tasks = tasks[:limit]
    os.makedirs(out_dir, exist_ok=True)
    print('%s: %d restarts to build, scratch %s' % (job, len(tasks), scratch), flush=True)
    import multiprocessing as mp
    tasks.sort(key=lambda t: -(t['n_lines'] - t['r']))       # the long ones first
    results = []
    with mp.get_context('spawn').Pool(workers, initializer=worker_init, initargs=(job, scratch)) as pool:
        for x in pool.imap_unordered(run_one, tasks):
            results.append(x)
            print('%-62s %s %s' % (x['file'], 'ok' if x.get('ok') else 'FAIL', '' if x.get('ok') else x.get('fails')), flush=True)
    write_index(job, pgs, results, out_dir)
    print('%s: %d ok, %d failed' % (job, sum(1 for x in results if x.get('ok')), sum(1 for x in results if not x.get('ok'))))
    return results


def run_line(path, line=None, percent=None, back=BACK):
    """One restart for the line (or percent) the Carvera showed: back up `back` lines, then to the last link."""
    path = os.path.abspath(path)
    job = os.path.basename(os.path.dirname(path))
    scratch = os.path.join(SCRATCH, '%s_line_%s' % (job, time.strftime('%Y%m%d_%H%M%S')))
    os.makedirs(scratch, exist_ok=True)
    os.environ['OAK_RESUME_SCRATCH'] = scratch
    init(job)
    pg = next(p for p in programs(job) if os.path.abspath(p['path']) == path)
    lines = open(path).read().splitlines()
    if percent is not None:                            # resume_at's rule: the earlier of by lines and by bytes
        raw = open(path, 'rb').read()
        line = min(int(len(lines) * percent / 100.0), raw[:int(len(raw) * percent / 100.0)].count(b'\n') + 1)
    pts, sc, start = pick(lines, pg['key'])
    lb = link_before(sc, max(0, line - 1 - back))
    r = (lb + 1) if lb is not None else start
    if r <= start:
        if pg['key'] in ('TOP', 'BOTTOM_page'):
            print('line %d is in the first stage: run the original %s.cnc from the start, zeroed as its header says' % (line, pg['name']))
            return None
        r = start
    title = stage_at(lines, sc, r)
    first = {}
    for p in programs(job):
        if p['key'] in ('BOTTOM_engrave', 'BOTTOM_outline'):
            ln = open(p['path']).read().splitlines()
            q, _, _ = pick(ln, p['key'])
            first[p['key']] = restart_name(p['name'], q[0][0], q[0][1], q[0][2], q[0][3], len(ln))
    fb = N.LAY['face_bottom']
    later = [first[k] for k in ('BOTTOM_engrave', 'BOTTOM_outline') if k in first]
    nxt = {'TOP': 'drill the T2 marks by hand, turn the blank like a page and run %s_BOTTOM_page.cnc, the original' % job,
           'BOTTOM_page': 'with Z0 on the faced face, run %s from resume/, NOT the originals: they would cut %.2f too deep' % (' then '.join(later), fb),
           'BOTTOM_engrave': 'with Z0 on the faced face, run %s from resume/, NOT the original' % first.get('BOTTOM_outline')}
    baseline(pg, scratch)
    t = tasks_for(pg, [(r, 'line', title, 'from line %d' % line)], scratch,
                  os.environ.get('OAK_RESUME_OUT') or os.path.join(HERE, 'nc', job, 'resume'), nxt)[0]
    t['file'] = '%s_from_%d_%s.cnc' % (pg['name'], r + 1, short(title))
    res = make_restart(t)
    print(json.dumps(res, indent=1, default=str))
    print('\n%s: restart at line %d (%s), %s' % ('OK' if res['ok'] else 'NOT WRITTEN, a check failed', r + 1, pretty(title),
                                                  os.path.join(t['out_dir'], t['file']) if res['ok'] else res['fails']))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', nargs='*', help='jobs (blocks, servo_caps), or one program .cnc with --line or --percent')
    ap.add_argument('--line', type=int)
    ap.add_argument('--percent', type=float)
    ap.add_argument('--back', type=int, default=BACK)
    ap.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument('--only', help='programs, e.g. TOP,BOTTOM_engrave (testing)')
    ap.add_argument('--limit', type=int, help='at most this many restarts (testing)')
    a = ap.parse_args()
    if a.what and a.what[0].endswith('.cnc'):
        if a.line is None and a.percent is None:
            sys.exit('give --line N or --percent P')
        res = run_line(a.what[0], a.line, a.percent, a.back)
        sys.exit(0 if res is None or res['ok'] else 1)
    jobs = a.what or ['blocks', 'servo_caps']
    if len(jobs) > 1:                                  # one process per job: nc_sim reads its blank when imported
        bad = 0
        for j in jobs:
            bad |= subprocess.run([PY, '-I', os.path.abspath(__file__), j, '--workers', str(a.workers)] +
                                  (['--only', a.only] if a.only else []) + (['--limit', str(a.limit)] if a.limit else [])).returncode
        sys.exit(bad)
    res = run_job(jobs[0], a.workers, a.only, a.limit)
    sys.exit(0 if all(x.get('ok') for x in res) else 1)


if __name__ == '__main__':
    main()
