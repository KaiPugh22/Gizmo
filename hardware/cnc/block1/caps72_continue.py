"""
The two big band covers on the 72.6 offcut (caps_72.py), finished from where the board really is (Kai, 2026-12-12:
"can we continue with the unfinished oak plates now from before? Tell me what orientation it needs to be in as well",
then "it's the headband cat ... It's a 72-ish mil by 108-ish"). README.md, "Continuing the caps on 2026-12-12".

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/block1/caps72_continue.py

Where the board is (MakeraStudio's log of 2026-12-06, review of 2026-12-12): caps_TOP.cnc ran through T20's backs and
3D finish and T3's rest, then T5 snapped about a minute into boring the four 3.6 bolt holes. Its outline never ran,
the board was never turned, and caps_BOTTOM_page.cnc never ran. The two T3 files of 21:49 and 22:05, built for the
faces, most likely ran on the backs (Kai zeroed on "the top of the current stock that's already been cut").

Two programs, both to the Carvera Z1 rules (opencamlib-cam skill, carvera-z1 docs):
  1. nc/caps_72/caps_1_TOP_backs_up_holes_and_outline_2026-12-12.cnc: backs up, Z0 on the faced top. T9 then T20: the
     four 3.6 holes bored on a helix with the 2.0 corn bit, gently (Kai's word 2026-12-12), then caps_TOP's outline.
  2. nc/caps_72/caps_2_BOTTOM_raw_side_up_faces_to_free_2026-12-12.cnc: turned like a page, raw bottom up, Z0 on it.
     caps_BOTTOM_page.cnc whole but for T5's pilot holes (the 1.0 holes get T2 spots) and T3's rest pass (dropped:
     a cone bit along edges whose outline is still uncut), with the 22:12 file's star chart, spots, outline and free cut.
The rules, applied to both: Z feeds at most 600; every rapid below 1.0 over Z0 (the highest wood there is) other than a
straight lift made a feed, a straight one split into a rapid to Z1.0 and a feed; nothing down after a tool change
before the first XY move; the first move down a straight feed at F300 from Z1.0; every comment one plain (...).
A file is written only if every check passes, in block1's height map (nc_sim, BLOCK1_LAYOUT on caps_72's layout),
starting from caps_TOP up to its T5 block:
  - the same wood as the source lines before the rules, and the same moves below Z1.0 in the same order;
  - no rapid within 0.3 of the wood as cut at that moment; the zero-off audit (X or Y 0.5 off, Z 0.5 low, XY with Z
    low) with no rapid meeting wood, and the least clearance it leaves reported;
  - no cone bit (T2, T3) with wood above its flutes within its circle plus 0.3; T2's and T3's sideways bite reported;
  - the touch-off spot X36.3 Y90 uncut (faced only, top) to the end; no new cut into a cap's back but the holes;
  - the bottom: both caps joined to the frame by more than their tabs until the free cut, by their tabs only at the
    end, nothing loose, every 3.6 hole open through;
  - feeds at most 1200, block1's travel check, and the skill's fixture_check.py with clamps on the back.
Rebuild parameter: CAPS72_WIDTH, the board's measured X (default 72.6): the bottom is shifted by the difference. A
broken bit in a bolt hole has no parameter: both sides cut through every hole. A report goes to $CAPS72_SCRATCH
(default: the temp folder) as caps72_continue.json. An existing output that differs is copied to superseded/ first.
"""
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OAK = os.path.normpath(os.path.join(HERE, '..', 'wing_oak'))
DIR = os.path.join(HERE, 'caps_72')
NCD = os.path.join(HERE, 'nc', 'caps_72')
TOP = os.path.join(NCD, 'caps_TOP.cnc')
PAGE = os.path.join(NCD, 'caps_BOTTOM_page.cnc')
OLD = os.path.join(NCD, 'superseded_wrong_side_2026-12-12', 'caps_BOTTOM_page_T2_and_outline_only.cnc')           # 2026-12-06 22:12, never sent
WRONG = os.path.join(NCD, 'superseded_wrong_side_2026-12-12', 'caps_BOTTOM_page_T2_and_outline_only_2026-12-12.cnc')   # this script's first output: wrong board
CRASH_A = os.path.join(NCD, 'superseded_wrong_side_2026-12-12', 'caps_BOTTOM_page_from_T3_no_T5.cnc')            # 21:49, spindle alarm
CRASH_B = os.path.join(NCD, 'superseded_wrong_side_2026-12-12', 'caps_BOTTOM_page_from_rest_no_rub.cnc')         # 22:05, spindle alarm
OUT_TOP = os.path.join(NCD, 'caps_1_TOP_backs_up_holes_and_outline_2026-12-12.cnc')
OUT_BOT = os.path.join(NCD, 'caps_2_BOTTOM_raw_side_up_faces_to_free_2026-12-12.cnc')
SCRATCH = os.environ.get('CAPS72_SCRATCH') or os.path.join(tempfile.gettempdir(), 'caps72_continue')

os.environ['BLOCK1_LAYOUT'] = os.path.join(DIR, 'layout.json')      # as caps_72.py: nc_sim reads it on import
sys.path.insert(0, HERE)
sys.path.append(OAK)
import numpy as np                                                    # noqa: E402
import nc_sim as N                                                    # noqa: E402
import holes_nc as H                                                  # noqa: E402
import ring_nc as RN                                                  # noqa: E402
import tabs as TB                                                     # noqa: E402
import oak_nc as ONC                                                  # noqa: E402
import resume_menu as RM                                              # noqa: E402

RM.N, RM.np, RM.ONC, RM.H, RM.RN = N, np, ONC, H, RN                  # what resume_menu.init would set, for this blank
assert N.LAY['block'] == [72.6, 105.0, 21.5] and N.FLIP == 'x'

W_BUILT = 72.6              # the width the bottom side was built for (the page turn mirrors X about it)
W_REAL = float(os.environ.get('CAPS72_WIDTH') or W_BUILT)   # the board as measured: the bottom shifts by the difference
FACED = 21.0                # the board's thickness after the top's facing
FACE_DZ = 0.5               # the top's facing: caps_TOP's Z0 was the raw top, this file's is the faced top
TOUCH = (36.3, 90.0)        # the Z touch-off spot, both setups: at the back, faced (top) or raw (bottom), never cut
TOUCH_R = 3.0               # uncut and at full height this far round it
ENTRY = 1.0                 # no rapid below this over Z0 but a straight lift; the first move down starts here
F_FIRST = 300               # the first move down, a feed
MARGIN = 0.3                # no rapid this close to the wood as cut
THIN = 0.1                  # wood thinner than this does not join two cells
LOOSE_MM2 = 0.05            # a piece of wood not joined to the frame and bigger than this is loose
CRUMB_MM3, HOLE_R = 2.0, 2.0   # ... unless it is smaller than this and inside a bolt hole: a crumb (README)
HOLES = json.load(open(os.path.join(DIR, 'holes.json')))
BOLT_D = 3.6
BORE_F, BORE_PITCH = 300, 0.3     # T20 on a helix, as eye_back_nc.T20_BORE_F/T20_PITCH (skill, 2026-12-09); unused since
#                                   the corn bore below
CORN_T, CORN_D, CORN_S, CORN_F, CORN_PITCH, CORN_REACH = 9, 2.0, 6700, 300, 0.15, 9.5   # Kai, 2026-12-12: "You can use the
#   corn mills if you want to bore the holes. Just be very conservative with them": T9 at its hardwood rpm, F300 not 800,
#   0.15 a turn not 0.5 (README, "Continuing the caps")
BORE_PAST = 0.5             # each 3.6 hole bored this far past the countersink's top, inside its cone: they meet
SHIFTS = ((0.5, 0, 0), (-0.5, 0, 0), (0, 0.5, 0), (0, -0.5, 0), (0, 0, -0.5),
          (0.5, 0, -0.5), (-0.5, 0, -0.5), (0, 0.5, -0.5), (0, -0.5, -0.5))   # the zero-off audit
CONE = {3: 1.54, 2: 5.36}   # T3 90 deg and T2 30 deg: cutting edge above the tip (the rest is a 3.175 shank)
CONE_RING = 0.3             # wood within the bit's circle plus this may not stand above the flutes
BITE_REPORT = 1.0           # T2 or T3 sideways moves taking more than this are counted
T2_BITE_MAX = 1.6           # and a T2 sideways move taking more than this fails the file
CLAMP_TALL_Y, CLAMP_TALL_H = 79, 15   # clamp room the skill's fixture_check.py passes (collet nut r8, 2 margin)
CLAMP_LOW_Y, CLAMP_LOW_H = 72, 4
COMMENT_OK = re.compile(r'^[^();]*(\([^()]*\)\s*)?$')
BOTTOM = N.bottom_xy
IDENT = (lambda x, y: (x, y))
FREE_TITLE = '(Free the parts'
LOW_NOTE = 'was a rapid: a feed below %.1f over Z0' % ENTRY


def md5(path):
    return hashlib.md5(open(path, 'rb').read()).hexdigest()


def code(s):
    return RM.code(s)


def read(path):
    return open(path).read().splitlines()


def line_of(lines, pred, start=0):
    return next(i for i in range(start, len(lines)) if pred(lines[i]))


def gmode(c):
    gs = [int(g) for g in re.findall(r'G(\d+)', c) if int(g) in (0, 1, 2, 3)]
    return gs[-1] if gs else None


def bolt_holes():
    """The four 3.6 bolt holes: name, part, x, y (model = the top setup), mouth on the back, countersink top."""
    out = []
    for h in HOLES:
        cyl = [f for f in h['faces'] if f['kind'] == 'cyl' and abs(f['d'] - BOLT_D) < 0.01]
        cone = [f for f in h['faces'] if f['kind'] == 'cone']
        if cyl:
            c = cyl[0]
            out.append(dict(part=h['part'], x=c['x'], y=c['y'], mouth=c['z1'], cone_top=c['z0'],
                            cone_face=cone[0]['z0'] if cone else None))
    out.sort(key=lambda h: (h['part'], h['y']))
    for h in out:
        same = [q for q in out if q['part'] == h['part']]
        h['name'] = '%s_%s' % (h['part'][-1], 'front' if h is min(same, key=lambda q: q['y']) else 'back')
    assert len(out) == 4
    return out


# ------------------------------------------------------------------------------------------------ the sources
def top_source():
    """caps_TOP from its T5 block on, T5 gone: T20's own tool block, the four holes bored by T20, the outline. Raw-top
    frame (caps_TOP's). Returns (state lines, file lines, holes)."""
    top = read(TOP)
    i_t5 = line_of(top, lambda s: s.startswith('(Holes bored - T5'))
    i_out = line_of(top, lambda s: s.startswith('(The outline last - T20'))
    i_m7 = line_of(top, lambda s: s.strip() == 'M7', i_out)
    holes = bolt_holes()
    items = [dict(part=h['part'], x=h['x'], y=h['y'], d=BOLT_D, start=h['mouth'], stop=h['cone_top'] - BORE_PAST)
             for h in holes]
    b = H.bore_section('top', items, CORN_T, CORN_D, CORN_REACH, CORN_S, CORN_F, CORN_PITCH)
    b = b[len(H.tool_block(CORN_T, CORN_S, '')):-len(H.end_block())]
    assert b[0].startswith('G0 Z')
    block9 = H.tool_block(CORN_T, CORN_S, 'T9, the 2.0 corn bit: the %d bolt holes bored on a helix %g a turn at F%d, gently'
                          % (len(items), CORN_PITCH, CORN_F))
    block = H.tool_block(20, 12000, 'T20: the outline one bit wide 8.96 below the faced top, round thin tabs')
    lines = (['G90 G94', 'G17', 'G21'] + block9 + ['', '(The %d bolt holes, 3.6, bored with T9)' % len(items)] + b
             + ['G0 Z%.1f' % H.SAFE] + block + top[i_m7 + 1:])
    return top[:i_t5], lines, holes


def faced_zero(lines):
    """Every Z word up FACE_DZ, outside comments (Z0 moves from the raw top to the faced top); the safe heights stay 20."""
    out = []
    for s in lines:
        parts = re.split(r'(\(.*?\))', s)
        t = ''.join(q if q.startswith('(') else re.sub(r'Z([-+]?(?:\d+\.?\d*|\.\d+))',
                                                       lambda m: 'Z%.3f' % min(float(m.group(1)) + FACE_DZ, H.SAFE), q)
                    for q in parts)
        out.append(t)
    return out


def bottom_source():
    """caps_BOTTOM_page without T5's pilot holes and T3's rest, then the 22:12 file from its star chart (T2 spots for
    the 1.0 holes, the star chart, the outline and the free cut). Returns the lines (bottom frame, Z0 the raw bottom)."""
    page = read(PAGE)
    t5a = line_of(page, lambda s: s.startswith('(Pilot holes - T5'))
    t5b = line_of(page, lambda s: s.startswith('(Countersinks - T3'))
    rest0 = line_of(page, lambda s: s.startswith('(Rest - plate1_L'))
    old = read(OLD)
    star = line_of(old, lambda s: s.startswith('(Star chart - T2'))
    assert page[4] == 'G90 G94' and page[t5a - 1] == '' and page[t5b - 1] == '' and page[rest0 - 1] == ''
    assert page[rest0 - 2].startswith('G0 Z20') and old[star - 1] == 'G21'
    return page[4:t5a] + page[t5b:rest0 - 1] + H.end_block() + [''] + old[star:], \
        dict(page_t5=[t5a + 1, t5b], page_rest_from=rest0 + 1, old_from=star + 1)


# ------------------------------------------------------------------------------------------------ the rules
def zfeed(lines):
    """oak_nc.zfeed on a scratch copy (it works on a file). Returns (lines, moves slowed)."""
    os.makedirs(SCRATCH, exist_ok=True)
    tmp = os.path.join(SCRATCH, 'zfeed_%d.cnc' % os.getpid())
    open(tmp, 'w').write('\n'.join(lines) + '\n')
    n = ONC.zfeed(tmp)
    return open(tmp).read().splitlines(), n


def split_down(lines):
    """A rapid made a straight feed down from ENTRY or higher: a rapid to ENTRY, then the feed. Returns (lines, n)."""
    out, pos, n = [], [None, None, None], 0
    for s in lines:
        w = RM.words(code(s))
        new = [w.get(k, pos[j]) for j, k in enumerate('XYZ')]
        if LOW_NOTE in s and pos[2] is not None and pos[2] > ENTRY + 1e-9 and new[2] < ENTRY - 1e-9 \
                and None not in pos and abs(new[0] - pos[0]) < 1e-6 and abs(new[1] - pos[1]) < 1e-6:
            out += ['G0 Z%.3f' % ENTRY, s]
            n += 1
        else:
            out.append(s)
        if any(k in w for k in 'XYZ'):
            pos = new
    return out, n


def first_feed(lines):
    """The first move below ENTRY: a straight feed down from ENTRY at F_FIRST or slower; the next feed move keeps the
    feed it ran at. Returns (lines, the line as it was)."""
    mode, f, pos = 0, None, [None, None, None]
    for i, s in enumerate(lines):
        c = code(s)
        w = RM.words(c)
        mode = gmode(c) if gmode(c) is not None else mode
        f_before = f
        f = w.get('F', f)
        new = [w.get(k, pos[j]) for j, k in enumerate('XYZ')]
        if 'Z' in w and new[2] < ENTRY - 1e-9:
            if mode != 1 or 'X' in w or 'Y' in w or pos[2] is None or pos[2] < ENTRY - 1e-9:
                raise SystemExit('the first move down is not a straight feed from Z%.1f: line %d %s' % (ENTRY, i + 1, s))
            if f is not None and f <= F_FIRST:
                return lines, s.strip()
            out = list(lines)
            out[i] = RM.set_f(s, F_FIRST)
            for k in range(i + 1, len(out)):
                ck = code(out[k])
                wk = RM.words(ck)
                mk = gmode(ck) if gmode(ck) is not None else 1
                if 'F' in wk:
                    break
                if any(q in wk for q in 'XYZ') and mk in (1, 2, 3):
                    out[k] = RM.set_f(out[k], f)
                    break
            return out, s.strip()
        if any(k in w for k in 'XYZ'):
            pos = new
    raise SystemExit('no move down')


def plain_comment(s):
    """One plain (...) at the end of the line: brackets inside become commas, a ';' a comma."""
    m = re.match(r'^([^(]*)\((.*)\)\s*$', s)
    if not m or COMMENT_OK.match(s):
        return s
    inner = m.group(2).replace(';', ',')
    inner = re.sub(r'\s*\(\s*', ', ', inner)
    inner = re.sub(r'\s*\)\s*', ', ', inner)
    inner = re.sub(r',\s*,', ',', inner).strip(' ,')
    return '%s(%s)' % (m.group(1), inner)


def rules(body):
    c = {'moves_z_over_600': zrate_moves(body)}
    body, c['z_feeds_capped'] = zfeed(body)
    c['dropped_after_m6'] = [s for _, s in RM.post_m6_low(body)]
    body, c['moves_down_after_m6_dropped'] = RM.drop_post_m6_low(body)
    body, c['z_moves_after_m6_merged_into_first_xy'] = ONC.xy_first_after_m6(body)   # oak_nc, review 2026-12-12
    RM.MARGIN, RM.LOW_NOTE = ENTRY, LOW_NOTE
    body, c['low_rapids_made_feeds'] = RM.convert_low_rapids(body)
    body, c['straight_ones_split_at_Z1'] = split_down(body)
    body, c['first_descent_was'] = first_feed(body)
    c['comments_made_plain'] = [s for s in body if plain_comment(s) != s]
    body = [plain_comment(s) for s in body]
    return body, c


def zrate_moves(lines):
    """Feed moves (straight G1) whose Z part runs faster than Z_MAX."""
    mode, f, p, n = 0, None, [None, None, None], 0
    for s in lines:
        c = code(s)
        if re.match(r'G(28|53)\b', c):
            continue
        mode = gmode(c) if gmode(c) is not None else mode
        w = RM.words(c)
        f = w.get('F', f)
        if not any(k in w for k in 'XYZ'):
            continue
        q = [w.get(k, p[j]) for j, k in enumerate('XYZ')]
        if mode == 1 and None not in p and None not in q and f:
            dl = math.sqrt(sum((a - b) ** 2 for a, b in zip(p, q)))
            if dl > 1e-9 and f * abs(q[2] - p[2]) / dl > ONC.Z_MAX + 0.5:
                n += 1
        p = q
    return n


def shift_x(lines, dx):
    """Every X word + dx, outside comments (the bottom for a board wider or narrower than W_BUILT)."""
    if abs(dx) < 1e-9:
        return list(lines)
    out = []
    for s in lines:
        parts = re.split(r'(\(.*?\))', s)
        out.append(''.join(q if q.startswith('(') else re.sub(r'X([-+]?(?:\d+\.?\d*|\.\d+))',
                                                              lambda m: 'X%.3f' % (float(m.group(1)) + dx), q) for q in parts))
    return out


# ------------------------------------------------------------------------------------------------ the simulation
def points(lines, dz=0.0, shift=(0.0, 0.0, 0.0)):
    """N.moves' points (heights dz lower, the zero shifted), and for each the line it came from."""
    st, pts, at = {}, [], []
    for i, s in enumerate(lines):
        p, _, _ = N.moves([s], st)
        pts += [(None if q[0] is None else q[0] + shift[0], None if q[1] is None else q[1] + shift[1],
                 None if q[2] is None else q[2] - dz + shift[2], q[3], q[4]) for q in p]
        at += [i] * len(p)
    return pts, at


def cut(surf, pts, to_model):
    N.RAPID_CUTS.clear()
    N.cut(surf, pts, 0, to_model)
    return list(N.RAPID_CUTS)


def zeros():
    return np.zeros((int(round(N.W / N.PX)), int(round(N.L / N.PX))))


def cached(name, key, make):
    os.makedirs(SCRATCH, exist_ok=True)
    f = os.path.join(SCRATCH, '%s_%s.npy' % (name, key[:12]))
    if os.path.exists(f):
        return np.load(f)
    a = make()
    np.save(f, a)
    return a


def rapid_clear(lines, to_model, surf, dz, shift=(0.0, 0.0, 0.0), margin=MARGIN):
    """resume_menu.rapid_margins with the zero shifted: every rapid measured against the wood as cut at that moment
    (cut with the same shifted zero). Returns (rapids closer than margin, least clearance)."""
    st, kern, bad, worst, prev = {}, {}, [], 99.0, None
    for i, ln in enumerate(lines):
        pts, _, _ = N.moves([ln], st)
        for (x, y, z, tool, rapid) in pts:
            if x is None or y is None or z is None:
                prev = None
                continue
            x, y, z0 = x + shift[0], y + shift[1], z - dz + shift[2]
            if prev is not None:
                if rapid and min(prev[2], z0) < 2.0 and max(abs(x - prev[0]), abs(y - prev[1]), abs(z0 - prev[2])) > 1e-9:
                    d = math.hypot(x - prev[0], y - prev[1])
                    n = max(1, int(d / (N.PX * 0.7)))
                    c = min(RM.clearance(surf, to_model, prev[0] + (x - prev[0]) * q / n, prev[1] + (y - prev[1]) * q / n,
                                         prev[2] + (z0 - prev[2]) * q / n, tool, kern) for q in range(1, n + 1))
                    worst = min(worst, c)
                    if c < margin:
                        bad.append((i + 1, round(x, 3), round(y, 3), round(z, 3), tool, round(c, 3)))
                N.cut(surf, [(prev[0], prev[1], prev[2], tool, rapid), (x, y, z0, tool, rapid)], 0, to_model)
            prev = (x, y, z0)
    return bad, worst


def discs(r):
    k = int(math.ceil(r / N.PX))
    yy, xx = np.mgrid[-k:k + 1, -k:k + 1]
    return k, np.hypot(xx, yy) * N.PX <= r


def cone_bits(lines, to_model, surf, dz):
    """T2 and T3 against the wood as cut: wood within the bit's circle plus CONE_RING standing above its flutes (the
    shank would rub, skill 2026-12-06), and the wood a sideways move takes above the tip (its bite)."""
    rk = {t: discs(N.TOOLS[t][0] / 2 + CONE_RING) for t in CONE}
    ck = {t: discs(N.TOOLS[t][0] / 2) for t in CONE}
    nx, ny = surf.shape
    st, prev = {}, None
    rep = {t: dict(shank_worst=-99.0, shank_bad=[], bite_max=0.0, bite_line=None, bites_over=0, bite_lines=[]) for t in CONE}

    def most(c, k, mask, mx, my):
        ci, cj = int(mx / N.PX), int(my / N.PX)
        i0, i1, j0, j1 = ci - k, ci + k + 1, cj - k, cj + k + 1
        a0, b0, a1, b1 = max(i0, 0), max(j0, 0), min(i1, nx), min(j1, ny)
        if a1 <= a0 or b1 <= b0:
            return -99.0
        m = mask[a0 - i0:a1 - i0, b0 - j0:b1 - j0]
        return float(c[a0:a1, b0:b1][m].max()) if m.any() else -99.0
    for i, ln in enumerate(lines):
        pts, _, _ = N.moves([ln], st)
        for (x, y, z, tool, rapid) in pts:
            if x is None or y is None or z is None:
                prev = None
                continue
            z0 = z - dz
            if prev is not None and tool in CONE and not rapid and min(prev[2], z0) < 0.5:
                d = math.hypot(x - prev[0], y - prev[1])
                n = max(1, int(d / (N.PX * 0.7)))
                r = rep[tool]
                bite_here = 0.0
                for q in range(1, n + 1):
                    sx, sy, sz = prev[0] + (x - prev[0]) * q / n, prev[1] + (y - prev[1]) * q / n, prev[2] + (z0 - prev[2]) * q / n
                    mx, my = to_model(sx, sy)
                    over = most(surf, *rk[tool], mx, my) - sz - CONE[tool]
                    if over > r['shank_worst']:
                        r['shank_worst'] = over
                    if over > 0.0 and (not r['shank_bad'] or r['shank_bad'][-1][0] != i + 1):
                        r['shank_bad'].append((i + 1, round(sx, 2), round(sy, 2), round(sz, 2), round(over, 2)))
                    if d > 1e-6:
                        bite_here = max(bite_here, most(surf, *ck[tool], mx, my) - sz)
                if bite_here > r['bite_max']:
                    r['bite_max'], r['bite_line'] = round(bite_here, 3), (i + 1, ln.strip())
                if bite_here > BITE_REPORT:
                    r['bites_over'] += 1
                    if len(r['bite_lines']) < 5:
                        r['bite_lines'].append((i + 1, round(bite_here, 2)))
            if prev is not None:
                N.cut(surf, [(prev[0], prev[1], prev[2], tool, rapid), (x, y, z0, tool, rapid)], 0, to_model)
            prev = (x, y, z0)
    for t in rep:
        rep[t]['shank_worst'] = round(rep[t]['shank_worst'], 3)
        rep[t]['shank_bad'] = rep[t]['shank_bad'][:10]
    return rep


# ------------------------------------------------------------------------------------------------ joined / loose
def tab_mask():
    tl = json.load(open(os.path.join(NCD, 'tabs.json')))
    zs = TB.zones([(t[0], np.array(t[1]), np.array(t[2]), t[3]) for t in tl])
    nx, ny = zeros().shape
    X, Y = np.meshgrid((np.arange(nx) + 0.5) * N.PX, (np.arange(ny) + 0.5) * N.PX, indexing='ij')
    m = np.zeros((nx, ny), bool)
    for _, a, b, hw, _ in zs:
        ab = b - a
        t = np.clip(((X - a[0]) * ab[0] + (Y - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        m |= np.hypot(X - (a[0] + t * ab[0]), Y - (a[1] + t * ab[1])) <= hw
    return m, len(tl)


PART_CELLS = None


def part_cells():
    global PART_CELLS
    if PART_CELLS is None:
        from scipy.ndimage import binary_erosion
        PART_CELLS = {}
        for n in N.LAY['parts']:
            top, _ = N.envelopes([n])
            PART_CELLS[n] = binary_erosion(~np.isnan(top), iterations=5)     # 0.5 inside the outline
    return PART_CELLS


def pieces(s1, s2, drop=None):
    """Label the wood: cells joined where their columns of wood overlap by more than THIN (model z: the top side's
    surface T + s1, the bottom side's -s2)."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    zt, zb = N.T + s1, -s2
    ok = (zt - zb) > THIN
    if drop is not None:
        ok &= ~drop
    nx, ny = ok.shape
    idx = np.arange(nx * ny).reshape(nx, ny)
    h = ok[:-1, :] & ok[1:, :] & (np.minimum(zt[:-1, :], zt[1:, :]) - np.maximum(zb[:-1, :], zb[1:, :]) > THIN)
    v = ok[:, :-1] & ok[:, 1:] & (np.minimum(zt[:, :-1], zt[:, 1:]) - np.maximum(zb[:, :-1], zb[:, 1:]) > THIN)
    r = np.concatenate([idx[:-1, :][h], idx[:, :-1][v]])
    c = np.concatenate([idx[1:, :][h], idx[:, 1:][v]])
    g = coo_matrix((np.ones(len(r)), (r, c)), shape=(nx * ny, nx * ny))
    _, lab = connected_components(g, directed=False)
    lab = lab.reshape(nx, ny)
    lab[~ok] = -1
    return lab, zt - zb


def joined(s1, s2, tabs):
    """Each part joined to the frame (the touch-off spot's wood) with and without its tab zones, and the loose pieces."""
    fi, fj = int(TOUCH[0] / N.PX), int(TOUCH[1] / N.PX)       # model frame: the top setup's X Y
    out = {}
    for name, drop in (('with_tabs', None), ('without_tabs', tabs)):
        lab, th = pieces(s1, s2, drop)
        frame = lab[fi, fj]
        assert frame >= 0
        parts = {}
        for n, m in part_cells().items():
            ls = lab[m & (lab >= 0)]
            parts[n] = bool(ls.size) and bool((ls == frame).mean() > 0.5)
        out[name] = parts
        if drop is None:
            loose, crumbs = [], []
            ids, cnt = np.unique(lab[lab >= 0], return_counts=True)
            for k, n_ in zip(ids, cnt):
                if k == frame or n_ * N.PX ** 2 < LOOSE_MM2:
                    continue
                m = lab == k
                ii, jj = np.nonzero(m)
                mx, my = ii.mean() * N.PX, jj.mean() * N.PX
                vol = float(th[m].sum() * N.PX ** 2)
                d = dict(mm2=round(float(n_ * N.PX ** 2), 2), mm3=round(vol, 2), x_top=round(float(mx), 1),
                         y=round(float(my), 1), thick=round(float(th[m].max()), 2))
                crumb = vol < CRUMB_MM3 and any(math.hypot(mx - h['x'], my - h['y']) < HOLE_R for h in HOLES)
                (crumbs if crumb else loose).append(d)
            out['loose'] = sorted(loose, key=lambda d: -d['mm2'])[:10]
            out['crumbs'] = sorted(crumbs, key=lambda d: -d['mm2'])[:10]
    return out


def joined_run(new, pn, at, s1, s2, tabs, bad, label):
    """Joined and loose at each section, the tool changes and every 150 lines of the free cut."""
    free_line = line_of(new, lambda s: s.startswith(FREE_TITLE))
    sections = [i for i, s in enumerate(new) if s.startswith('(') and i > 0 and re.match(r'\((Face|3D|Countersinks|Star|'
                                                                                        r'The outline|Free|plate1)', s)]
    t_ch = [i for i, s in enumerate(new) if re.match(r'T\d+M6', code(s))]
    snaps = sorted(set(sections + t_ch + [free_line] + list(range(free_line, len(new), 150)) + [len(new)]))
    c, prev, log = s2.copy(), 0, []
    for k in snaps:
        seg = [q for q, li in zip(pn, at) if prev <= li < k]
        if prev > 0:
            before = [q for q, li in zip(pn, at) if li < prev]
            seg = before[-1:] + seg
        cut(c, seg, BOTTOM)
        prev = k
        j = joined(s1, c, tabs)
        need_skin = k <= free_line
        ok = all(j['with_tabs'].values()) and not j['loose'] and (all(j['without_tabs'].values()) if need_skin else True)
        log.append(dict(line=k, ok=ok, **j))
        if not ok:
            bad.append('%s line %d: joined %s, without tabs %s, loose %s' % (label, k, j['with_tabs'], j['without_tabs'], j['loose'][:2]))
    end = log[-1]
    if any(end['without_tabs'].values()):
        bad.append('%s: at the end a part is still joined by more than its tabs: %s' % (label, end['without_tabs']))
    return dict(at_end_joined_by_tabs=end['with_tabs'], at_end_joined_without_tabs=end['without_tabs'], joined_checks=len(log),
                joined_by_skin_until_line=max((q['line'] for q in log if all(q['without_tabs'].values())), default=None),
                free_cut_from_line=free_line + 1, loose_anywhere=[q['loose'] for q in log if q['loose']][:3],
                crumbs_at_end=end['crumbs'], crumbs_most=max((q['crumbs'] for q in log), key=len))


# ------------------------------------------------------------------------------------------------ the checks
def text_checks(new, src, name, w_travel):
    rep, bad = {}, []
    zmax, fmax, where = RM.feed_limits(new)
    rep['z_feed_max'], rep['feed_max'] = round(zmax, 1), fmax
    rep['z_feed_max_source'] = round(RM.feed_limits(src)[0], 1)
    if zmax > ONC.Z_MAX + 0.5:
        bad.append('%s: Z at %.0f on line %s' % (name, zmax, where))
    if fmax > 1200:
        bad.append('%s: feed %s' % (name, fmax))
    rep['z_over_600_moves'] = dict(source=zrate_moves(src), new=zrate_moves(new))
    RM.MARGIN = ENTRY
    rep['rapids_below_Z1_left'] = RM.low_rapids(new, 0.0)
    rep['rapids_below_Z1_in_source'] = len(RM.low_rapids(src, 0.0))
    if rep['rapids_below_Z1_left']:
        bad.append('%s: rapids below %.1f over Z0: %s' % (name, ENTRY, rep['rapids_below_Z1_left'][:3]))
    rep['down_after_m6'] = RM.post_m6_low(new)
    if rep['down_after_m6']:
        bad.append('%s: down after a tool change: %s' % (name, rep['down_after_m6']))
    badc = [(i + 1, s) for i, s in enumerate(new) if not COMMENT_OK.match(s)]
    rep['comment_lines_not_plain'] = badc
    if badc:
        bad.append('%s: comments %s' % (name, badc[:3]))
    mode, f, z = 0, None, None
    for i, s in enumerate(new):
        c = code(s)
        mode = gmode(c) if gmode(c) is not None else mode
        w = RM.words(c)
        f = w.get('F', f)
        if 'Z' in w and w['Z'] < ENTRY - 1e-9:
            ok = mode == 1 and 'X' not in w and 'Y' not in w and (f or 1e9) <= F_FIRST and z is not None and z >= ENTRY - 1e-9
            rep['first_move_down'] = dict(line=i + 1, text=s, from_z=z, ok=ok)
            if not ok:
                bad.append('%s: first move down: %s' % (name, s))
            break
        z = w.get('Z', z)
    try:
        H.check_travel(new, name, W_=w_travel)
        rep['travel'] = 'ok'
    except Exception as e:                        # noqa: BLE001
        rep['travel'] = str(e)
        bad.append(str(e))
    return rep, bad


def sim_checks(new, src, name, to_model, dz, start, rep, bad):
    """Wood, moves, rapids, zero off, cone bits, from the state `start` (the setup's own frame)."""
    po, _ = points(src, dz)
    pn, at = points(new, dz)
    key = lambda p: (round(p[0], 4), round(p[1], 4), round(p[2], 4), p[3])
    lo = [key(p) for p in po if p[2] is not None and p[2] < ENTRY - dz and p[0] is not None]
    ln = [key(p) for p in pn if p[2] is not None and p[2] < ENTRY - dz and p[0] is not None]
    rep['same_moves_below_Z1'] = lo == ln
    if lo != ln:
        bad.append('%s: the moves below Z%.1f differ from the source' % (name, ENTRY))
    a = start.copy()
    cut(a, po, to_model)
    b = start.copy()
    rc = cut(b, pn, to_model)
    rep['same_wood_max_diff'] = float(np.abs(a - b).max())
    if rep['same_wood_max_diff'] > 1e-9:
        bad.append('%s: the wood differs from the source by %.4f' % (name, rep['same_wood_max_diff']))
    rep['rapid_points_into_wood'] = len(rc)
    if rc:
        bad.append('%s: %d rapid points into wood, first %s' % (name, len(rc), rc[:2]))
    mx, my = to_model(*TOUCH) if to_model is IDENT else BOTTOM(*TOUCH)
    ti, tj = int(mx / N.PX), int(my / N.PX)
    k, disc = discs(TOUCH_R)
    lvl = float(start[ti, tj])
    rep['touch_spot_level'] = lvl
    rep['touch_spot_flat_at_start'] = bool(np.all(np.abs(start[ti - k:ti + k + 1, tj - k:tj + k + 1][disc] - lvl) < 0.01))
    rep['touch_spot_untouched_to_end'] = bool(np.all(np.abs(b[ti - k:ti + k + 1, tj - k:tj + k + 1][disc] - lvl) < 1e-9))
    if not (rep['touch_spot_flat_at_start'] and rep['touch_spot_untouched_to_end']) or abs(lvl + dz) > 1e-6:
        bad.append('%s: the touch-off spot is not the flat, uncut Z0 surface' % name)
    badr, worst = rapid_clear(new, to_model, start.copy(), dz)
    rep['rapids_within_0_3'] = badr[:10]
    rep['rapid_least_clearance'] = round(worst, 3)
    if badr:
        bad.append('%s: %d rapids within %.1f of the wood' % (name, len(badr), MARGIN))
    off = {}
    for sh in SHIFTS:
        s = start.copy()
        rcs = cut(s, points(new, dz, sh)[0], to_model)
        _, w = rapid_clear(new, to_model, start.copy(), dz, sh, -99)
        off[str(sh)] = dict(rapid_points_into_wood=len(rcs), least_rapid_clearance=round(w, 3))
        if rcs or w < 0.0:
            bad.append('%s: zero off %s: %d rapid points meet wood, least clearance %.2f' % (name, sh, len(rcs), w))
    rep['zero_off'] = off
    rep['cone_bits'] = {('T%d' % t): v for t, v in cone_bits(new, to_model, start.copy(), dz).items()}
    for t, v in rep['cone_bits'].items():
        if v['shank_bad']:
            bad.append('%s: %s has wood above its flutes: %s' % (name, t, v['shank_bad'][:3]))
    if rep['cone_bits']['T2']['bite_max'] > T2_BITE_MAX:
        bad.append('%s: T2 takes %.2f sideways at line %s' % (name, rep['cone_bits']['T2']['bite_max'], rep['cone_bits']['T2']['bite_line']))
    return b, pn, at


def gouges_top(pre, post, holes):
    """New top-side cuts more than 0.2 into a cap's back, outside the bolt holes' 1.9 radius."""
    env_top, _ = N.envelopes()
    back = env_top - N.T
    nx, ny = pre.shape
    X, Y = np.meshgrid((np.arange(nx) + 0.5) * N.PX, (np.arange(ny) + 0.5) * N.PX, indexing='ij')
    near = np.zeros_like(pre, bool)
    for h in bolt_holes():
        near |= np.hypot(X - h['x'], Y - h['y']) <= 1.9
    m = np.isfinite(back) & ~near & (post < back - 0.2) & (post < pre - 1e-9)
    return dict(cells=int(m.sum()), mm2=round(float(m.sum() * N.PX ** 2), 2),
                deepest=round(float((back - post)[m].max()), 3) if m.any() else 0.0)


def holes_through(s1, s2):
    """Each 3.6 hole: the most wood left in its middle (r 1.4) between the two sides; 0 or less is open."""
    out = {}
    nx, ny = s1.shape
    X, Y = np.meshgrid((np.arange(nx) + 0.5) * N.PX, (np.arange(ny) + 0.5) * N.PX, indexing='ij')
    for h in bolt_holes():
        m = np.hypot(X - h['x'], Y - h['y']) <= 1.4
        out[h['name']] = round(float(((N.T + s1) - (-s2))[m].max()), 3)
    return out


def crash_marks(s1_pre):
    """What the 21:49 and 22:05 files cut if they ran on the backs (Z0 on the faced top, XY as built for the faces):
    places more than 0.15 into a cap's back. Their countersinks, T3's first plunge, then the 22:05 row along Y8."""
    env_top, _ = N.envelopes()
    back = env_top - N.T
    a, b = read(CRASH_A), read(CRASH_B)
    a_n = line_of(a, lambda s: s.startswith('(Rest - plate1_L')) + 12
    s = s1_pre.copy()
    cut(s, [q for q, li in zip(*points(a, FACE_DZ)) if li < a_n], IDENT)
    cut(s, [q for q, li in zip(*points(b, FACE_DZ)) if li < 200], IDENT)
    from scipy.ndimage import label
    m = np.isfinite(back) & (s < back - 0.15) & (s < s1_pre - 0.15)
    lab, n = label(m)
    out = []
    for k in range(1, n + 1):
        q = lab == k
        if q.sum() < 5:
            continue
        i, j = np.nonzero(q)
        out.append(dict(x=round(float(i.mean() * N.PX), 1), y=round(float(j.mean() * N.PX), 1), mm2=round(float(q.sum() * N.PX ** 2), 1),
                        deepest_into_back=round(float((back - s)[q].max()), 1)))
    return sorted(out, key=lambda d: (d['x'], d['y']))


def recess_walls(s1):
    """The two carved recesses' outer walls along Y37 and the left one's front wall at X29.15 (an XY check on the backs)."""
    j = int(37.0 / N.PX)
    js = np.nonzero(s1[:, j] < -FACE_DZ - 0.2)[0]
    seg = np.split(js, np.nonzero(np.diff(js) > 1)[0] + 1)
    i = int(29.15 / N.PX)
    col = np.nonzero(s1[i] < -FACE_DZ - 0.2)[0]
    return dict(left_x=round(seg[0][0] * N.PX, 1), right_x=round((seg[-1][-1] + 1) * N.PX, 1), front_y=round(col[0] * N.PX, 1))


def wrong_file_on_real_board(s1_pre):
    """Finding 1 reproduced: this script's first output, the 12-12 file, on the real board turned like a page."""
    w = read(WRONG)
    r = cone_bits(w, BOTTOM, zeros(), 0.0)[2]
    first = next((s for s in w if re.match(r'G1 Z-', code(s))), None)
    return dict(md5=md5(WRONG), T2_sideways_bites_over_1=r['bites_over'], T2_bite_max=r['bite_max'], T2_bite_line=r['bite_line'],
                first_plunge=first)


FIXTURE = os.path.expanduser('~/.claude/skills/opencamlib-cam/carvera-z1/tools/fixture_check.py')


def fixture(path, w):
    """The skill's fixture_check.py with the header's two clamp rooms, each as a clamp the whole width of the board."""
    out = {}
    for name, y, h in (('tall', CLAMP_TALL_Y, CLAMP_TALL_H), ('low', CLAMP_LOW_Y, CLAMP_LOW_H)):
        r = subprocess.run(['python3', '-I', FIXTURE, path, '--stock-corner', '15,15', '--stock-thickness', '%.1f' % FACED,
                            '--stock-size', '%.1f,%.1f' % (w, N.L), '--board', '0.2',
                            '--clamp', '0,%g,%.1f,%.1f,%g' % (y, w, N.L, h)], capture_output=True, text=True)
        out[name] = dict(exit=r.returncode, last=r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr[-300:])
    return out


def nc_time(path):
    r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'nc_time.py'), path], capture_output=True, text=True)
    m = re.search(r':\s*([\d.]+) min', r.stdout.splitlines()[0] if r.stdout else '')
    return float(m.group(1))


def clamp_room(new, dz):
    """The lowest tool tip anywhere over the back strip, Y over 70 with the bit's edge, from the setup's top."""
    lo = None
    for (x, y, z, t, _) in points(new, dz)[0]:
        if x is None or y is None or z is None:
            continue
        if y + N.TOOLS.get(t, (3.175,))[0] / 2 > 70.0:
            lo = z if lo is None else min(lo, z)
    return lo


def tool_order(lines):
    return [int(m.group(1)) for m in (re.match(r'T(\d+)M6', code(s)) for s in lines) if m]


# ------------------------------------------------------------------------------------------------ the headers
def header_top(minutes, c, holes, walls, marks):
    hl = ', '.join('%s X%.2f Y%.2f' % (h['name'], h['x'], h['y']) for h in bolt_holes())
    pits = ', '.join('X%.1f Y%.1f' % (m['x'], m['y']) for m in marks if m['mm2'] >= 10)
    return [
        '(CAPS 1 OF 2 - plate1_L and plate1_R, the two big band covers - TOP SIDE FINISH, the backs: the 3.6 bolt holes and '
        'the outline. Built 2026-12-12 from caps_TOP.cnc of 2026-12-06, which stopped when T5 snapped boring the first '
        'bolt hole. Run this first, then turn the board and run caps 2)',
        '(ORIENTATION: CARVED BACKS UP, raw bottom down on the tape, as for caps_TOP on 2026-12-06. Up are two dished '
        'recesses 3 to 13 deep side by side in the front 70 mm, and a plain faced strip at the back)',
        '(LOOK FIRST: a broken 1 mm bit in a bolt hole, at %s. If one is there, stop and tell me: both sides '
        'cut through every hole. Also 90 deg pits about 6 wide and up to 5 deep in the backs at %s, a T3 plunge at X58.2 Y8.0 '
        'with a groove along Y8 to its left, from the two T3 files of 21:49 and 22:05 if they ran on this side. Tell me what you find)' % (hl, pits),
        '(XY ZERO: X0 Y0 on the front-left corner of the board as it lies. XY CHECK before the start: the bit over X0 Y0 '
        'and X%.1f Y0 sits on the two front corners. Along Y37 the left recess starts at X%.1f and the right one ends at '
        'X%.1f, and at X29.15 the left recess starts at Y%.1f: the bit at X%.1f Y37 and X%.1f Y37 should have its side on '
        'those walls)' % (W_BUILT, walls['left_x'], walls['right_x'], walls['front_y'], walls['left_x'] + 1.6, walls['right_x'] - 1.6),
        '(Z ZERO: touch off on the faced top at X%.1f Y%.1f, the plain strip at the back, the same spot as on 2026-12-06. '
        'Every height in this file is from the faced top, caps_TOP plus 0.5, and that spot is never cut)' % TOUCH,
        '(HOLDING: tape plus clamps. Clamps on the back strip only: from Y%d back up to %d over the faced top, or from Y%d '
        'back if no more than %d over it. Keep a 10 mm circle round X%.1f Y%.1f clear. Nothing on the front or the sides)'
        % (CLAMP_TALL_Y, CLAMP_TALL_H, CLAMP_LOW_Y, CLAMP_LOW_H, TOUCH[0], TOUCH[1]),
        '(WHAT: T9, the 2.0 corn bit, bores the %d bolt holes 3.6 on a helix %g a turn at F%d, gently, from the back down to %.1f past the '
        'countersink the bottom side cuts, then the outline one bit wide 8.96 below the faced top, leaving 3 tabs a cap '
        'for the bottom side. The tabs stay on purpose: the bottom side\'s free cut is built round them)'
        % (len(holes), CORN_PITCH, CORN_F, BORE_PAST),
        '(TIME: about %.1f min by nc_time.py, plus 2 tool changes, T9 then T20)' % minutes,
        '(RULES 2026-12-12: Z feeds at most 600, %d rapids below Z%.1f made feeds, the first move down a feed at F%d from '
        'Z%.1f, nothing down after a tool change)' % (c['low_rapids_made_feeds'], ENTRY, F_FIRST, ENTRY),
        '(AFTER: take the board off and turn it over like a page: the front edge stays at the front, the right edge goes '
        'to the left. Then caps 2)',
    ]


def header_bot(minutes, c, w):
    shift = '' if abs(W_REAL - W_BUILT) < 1e-9 else ' THIS FILE IS SHIFTED for a board %.2f wide.' % W_REAL
    return [
        '(CAPS 2 OF 2 - plate1_L and plate1_R - BOTTOM SIDE, the faces, from the raw wood: caps_BOTTOM_page.cnc of '
        '2026-12-06, which never ran, without T5\'s pilot holes and without T3\'s rest pass. Run caps 1 first)',
        '(ORIENTATION: RAW BOTTOM UP, flat uncut oak all over. The carved cap backs face down on fresh tape. Turned over '
        'like a page from caps 1: the front edge stays at the front, the right edge of caps 1 is now on the left)',
        '(XY ZERO: X0 Y0 on the front-left corner as it lies now. MEASURE X across the board first: this side is built '
        'for %.2f wide.%s If it is more than 0.2 off, stop and tell me: rebuild with CAPS72_WIDTH)' % (w, shift),
        '(XY CHECK before the start: the bit over X0 Y0 and over X%.2f Y0 sits on the two front corners. Nothing from '
        'caps 1 shows on this side)' % w,
        '(Z ZERO: touch off on the raw bottom at X%.1f Y%.1f, the back of the board. MEASURE the thickness there: built for '
        '%.1f. If it is more than 0.3 off, stop and tell me. That spot is never cut)' % (TOUCH[0] + (w - W_BUILT), TOUCH[1], FACED),
        '(HOLDING: tape under the whole board, plus clamps on the back only: from Y%d back up to %d over the stock top, '
        'or from Y%d back if no more than %d over it, the collet nut passes over Y%d to %d while the outline runs deep. '
        'Keep a 10 mm circle round the touch-off spot clear. Nothing on the front or the sides)'
        % (CLAMP_TALL_Y, CLAMP_TALL_H, CLAMP_LOW_Y, CLAMP_LOW_H, CLAMP_LOW_Y, CLAMP_TALL_Y),
        '(WHAT: T20 faces and 3D finish, T3 countersinks for the 4 bolt holes, T2 spots the two 1.0 holes 0.8 deep and '
        'cuts the star chart, T20 cuts the outline to 10.04 with a 2 mm skin, then frees the caps last, in 1 mm steps '
        'down to 13.04, held by 6 tabs 1.0 thick. No T5, no T3 rest)',
        '(BITS: T20, T3, T2, T20. Look at T3\'s point before it goes in: it stalled twice on 2026-12-06)',
        '(TIME: about %.1f min by nc_time.py, plus 4 tool changes)' % minutes,
        '(RULES 2026-12-12: %d moves whose Z ran over 600 slowed, %d rapids below Z%.1f made feeds, the first move down a '
        'feed at F%d from Z%.1f, nothing down after a tool change)' % (c['moves_z_over_600'], c['low_rapids_made_feeds'], ENTRY,
                                                                       F_FIRST, ENTRY),
        '(AFTER: cut the 6 tabs, 3 a cap, 1.0 thick and 3 wide, and sand them flush. Drill the two 1.0 holes by hand at '
        'the T2 spots, plate1_R at X%.2f Y14.12 and plate1_L at X%.2f Y60.41 in this setup, square to the face)'
        % (7.606 + (w - W_BUILT), 43.800 + (w - W_BUILT)),
    ]


# ------------------------------------------------------------------------------------------------ main
def write(path, new, rep):
    if os.path.exists(path) and open(path).read() != '\n'.join(new) + '\n':
        sup = os.path.join(HERE, 'superseded')
        bk = os.path.join(sup, '%s_%s.cnc' % (os.path.basename(path)[:-4], md5(path)[:8]))
        if not os.path.exists(bk):
            shutil.copy2(path, bk)
        rep['backup'] = bk
    open(path, 'w').write('\n'.join(new) + '\n')
    rep['md5'] = md5(path)


def main():
    os.makedirs(SCRATCH, exist_ok=True)
    rep, bad = {'width_built': W_BUILT, 'width_written': W_REAL}, []
    # ---------- top
    pre_lines, top_raw, holes = top_source()
    s1_pre = cached('top_pre', md5(TOP), lambda: (lambda s: (cut(s, points(pre_lines)[0], IDENT), s)[1])(zeros()))
    top_src = faced_zero(top_raw)
    top_body, ct = rules(top_src)
    marks = crash_marks(s1_pre)
    walls = recess_walls(s1_pre)
    tmp_top = os.path.join(SCRATCH, os.path.basename(OUT_TOP))
    open(tmp_top, 'w').write('\n'.join(['(header)'] + top_body) + '\n')
    t_top = nc_time(tmp_top)
    top_new = header_top(t_top, ct, holes, walls, marks) + top_body
    open(tmp_top, 'w').write('\n'.join(top_new) + '\n')
    rt, b = text_checks(top_new, top_src, 'caps_1_TOP', W_BUILT)
    bad += b
    s1, _, _ = sim_checks(top_new, top_src, 'caps_1_TOP', IDENT, FACE_DZ, s1_pre, rt, bad)
    rt['gouges_into_backs'] = gouges_top(s1_pre, s1, holes)
    if rt['gouges_into_backs']['cells']:
        bad.append('caps_1_TOP: cuts into a back: %s' % rt['gouges_into_backs'])
    rt.update(changes=ct, minutes=t_top, tools=tool_order(top_new), lines=len(top_new), clamp_back_strip_lowest_tip=clamp_room(top_new, 0.0),
              holes=[dict((k, h[k]) for k in ('name', 'x', 'y', 'mouth', 'cone_top')) for h in holes],
              fixture_check=fixture(tmp_top, W_BUILT))
    for k, v in rt['fixture_check'].items():
        if v['exit'] != 0:
            bad.append('caps_1_TOP fixture_check, %s clamps: %s' % (k, v['last']))
    rt['header'] = top_new[:len(top_new) - len(top_body)]
    rep['top'] = rt
    print('top:', {k: v for k, v in rt.items() if k not in ('header', 'changes', 'zero_off')}, flush=True)
    # ---------- bottom
    bot_src, where = bottom_source()
    bot_body, cb = rules(bot_src)
    tmp_bot = os.path.join(SCRATCH, os.path.basename(OUT_BOT))
    open(tmp_bot, 'w').write('\n'.join(['(header)'] + bot_body) + '\n')
    t_bot = nc_time(tmp_bot)
    bot_new = header_bot(t_bot, cb, W_BUILT) + bot_body                  # checked as built, written as measured
    rb, b = text_checks(bot_new, bot_src, 'caps_2_BOTTOM', W_BUILT)
    bad += b
    s2, pn, at = sim_checks(bot_new, bot_src, 'caps_2_BOTTOM', BOTTOM, 0.0, zeros(), rb, bad)
    tabs, n_tabs = tab_mask()
    rb.update(joined_run(bot_new, pn, at, s1, zeros(), tabs, bad, 'caps_2_BOTTOM'))
    rb['holes_wood_left'] = holes_through(s1, s2)
    for k, v in rb['holes_wood_left'].items():
        if v > 0.0:
            bad.append('caps_2_BOTTOM: hole %s not through, %.2f left' % (k, v))
    open(tmp_bot, 'w').write('\n'.join(bot_new) + '\n')
    rb.update(changes=cb, minutes=t_bot, tools=tool_order(bot_new), lines=len(bot_new), source_lines=where, tabs=n_tabs,
              clamp_back_strip_lowest_tip=clamp_room(bot_new, 0.0), fixture_check=fixture(tmp_bot, W_BUILT))
    for k, v in rb['fixture_check'].items():
        if v['exit'] != 0:
            bad.append('caps_2_BOTTOM fixture_check, %s clamps: %s' % (k, v['last']))
    bot_out = header_bot(t_bot, cb, W_REAL) + shift_x(bot_body, W_REAL - W_BUILT)
    if abs(W_REAL - W_BUILT) > 1e-9:
        try:
            H.check_travel(bot_out, 'caps_2_BOTTOM as written', W_=W_REAL)
        except Exception as e:                    # noqa: BLE001
            bad.append(str(e))
    rb['header'] = bot_out[:len(bot_out) - len(bot_body)]
    rep['bottom'] = rb
    print('bottom:', {k: v for k, v in rb.items() if k not in ('header', 'changes', 'zero_off', 'crumbs_most')}, flush=True)
    # ---------- what the board has been through
    rep['crash_marks_if_on_the_backs'] = marks
    rep['recess_walls'] = walls
    rep['wrong_12_12_file_on_real_board'] = wrong_file_on_real_board(s1_pre) if os.path.exists(WRONG) else None
    rep['fails'] = bad
    if bad:
        rep['status'] = 'NOT WRITTEN'
    else:
        write(OUT_TOP, top_new, rep['top'])
        write(OUT_BOT, bot_out, rep['bottom'])
        rep['status'] = 'written'
        rep['files'] = {OUT_TOP: rep['top']['md5'], OUT_BOT: rep['bottom']['md5']}
    json.dump(rep, open(os.path.join(SCRATCH, 'caps72_continue.json'), 'w'), indent=1, default=str)
    print('status:', rep['status'], rep.get('files'), 'fails:', bad[:10])
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
