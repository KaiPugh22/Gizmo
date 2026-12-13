"""Independent G-code reader for the resume review. Not shared with resume_menu.py / resume_at.py / nc_sim.py."""
import re, math
WORD = re.compile(r'([A-Z])\s*([-+]?(?:\d+\.?\d*|\.\d+))')

def comments_ok(raw):
    """Kai's rule: every comment is one plain (...) at the end of its line, never a bracket inside one."""
    s = raw.rstrip('\n').rstrip()
    n_open, n_close = s.count('('), s.count(')')
    if n_open == 0 and n_close == 0:
        return True, ''
    if n_open != 1 or n_close != 1:
        return False, 'more than one ( or ) on the line'
    a, b = s.index('('), s.index(')')
    if b < a:
        return False, ') before ('
    if b != len(s) - 1:
        return False, 'text after the comment'
    return True, ''

def parse(path_or_lines):
    lines = path_or_lines if isinstance(path_or_lines, list) else open(path_or_lines).read().split('\n')
    if lines and lines[-1] == '':
        lines = lines[:-1]
    st = dict(x=None, y=None, z=None, mode=None, f=None, s=None, spin=False, tool=None, loaded=None,
              cool=False, absmode=None, units=None, plane=None, wcs=None)
    moves = []; events = []
    for ln, raw in enumerate(lines, 1):
        code = re.sub(r'\(.*?\)', '', raw)
        code = code.split(';')[0].strip().upper()
        if not code:
            continue
        words = WORD.findall(code)
        leftover = WORD.sub('', code).strip()
        if leftover:
            events.append((ln, 'UNPARSED', leftover))
        g = [float(v) for k, v in words if k == 'G']
        m = [float(v) for k, v in words if k == 'M']
        w = {}
        for k, v in words:
            if k not in 'GM':
                w[k] = float(v)
        for gg in g:
            gi = int(round(gg))
            if gi in (0, 1, 2, 3): st['mode'] = gi
            elif gi == 90: st['absmode'] = True
            elif gi == 91: st['absmode'] = False; events.append((ln, 'G91', raw))
            elif gi == 21: st['units'] = 'mm'
            elif gi == 20: st['units'] = 'inch'; events.append((ln, 'G20', raw))
            elif gi == 17: st['plane'] = 17
            elif gi in (18, 19): st['plane'] = gi; events.append((ln, 'PLANE', raw))
            elif gi in (54, 55, 56, 57, 58, 59): st['wcs'] = gi
            elif gi == 94: pass
            elif gi == 28: events.append((ln, 'G28', raw))
            else: events.append((ln, 'G%g' % gg, raw))
        if 'F' in w: st['f'] = w['F']
        if 'S' in w and not any(int(mm) in (851,) for mm in m): st['s'] = w['S']
        if 'T' in w: st['tool'] = int(w['T'])
        for mm in m:
            mi = int(round(mm))
            if mi == 6:
                st['loaded'] = st['tool']; events.append((ln, 'M6', st['tool']))
            elif mi == 3: st['spin'] = True; events.append((ln, 'M3', st['s']))
            elif mi == 4: st['spin'] = True; events.append((ln, 'M4', raw))
            elif mi == 5: st['spin'] = False; events.append((ln, 'M5', None))
            elif mi in (7, 8): st['cool'] = True
            elif mi == 9: st['cool'] = False
            elif mi in (400, 851, 852, 30, 2): events.append((ln, 'M%d' % mi, raw))
            else: events.append((ln, 'M%g' % mm, raw))
        if any(k in w for k in 'XYZ') and st['mode'] is not None and not (g and int(round(g[0])) in (28, 53)):
            if st['absmode'] is False:
                raise ValueError('incremental move at line %d' % ln)
            nx, ny, nz = w.get('X', st['x']), w.get('Y', st['y']), w.get('Z', st['z'])
            mv = dict(line=ln, mode=st['mode'], x0=st['x'], y0=st['y'], z0=st['z'], x=nx, y=ny, z=nz,
                      f=st['f'], s=st['s'], spin=st['spin'], tool=st['loaded'], cool=st['cool'],
                      absmode=st['absmode'], units=st['units'], wcs=st['wcs'], raw=raw,
                      explicitF=('F' in w))
            if st['mode'] in (2, 3):
                if 'R' in w: raise ValueError('R arc at %d' % ln)
                mv['i'] = w.get('I', 0.0); mv['j'] = w.get('J', 0.0)
            moves.append(mv)
            st['x'], st['y'], st['z'] = nx, ny, nz
    return lines, moves, events

def arc_points(mv, step=0.1):
    """Chord points (excluding start) of a G2/G3 in the XY plane, helical in Z."""
    x0, y0, z0 = mv['x0'], mv['y0'], mv['z0']
    cx, cy = x0 + mv['i'], y0 + mv['j']
    r = math.hypot(x0 - cx, y0 - cy)
    a0 = math.atan2(y0 - cy, x0 - cx); a1 = math.atan2(mv['y'] - cy, mv['x'] - cx)
    if mv['mode'] == 2:
        while a1 >= a0 - 1e-9: a1 -= 2 * math.pi
    else:
        while a1 <= a0 + 1e-9: a1 += 2 * math.pi
    if abs(mv['x'] - x0) < 1e-6 and abs(mv['y'] - y0) < 1e-6:
        a1 = a0 + (-2 * math.pi if mv['mode'] == 2 else 2 * math.pi)
    n = max(4, int(math.ceil(abs(a1 - a0) * r / step)))
    pts = []
    for k in range(1, n + 1):
        f = k / n
        pts.append((cx + r * math.cos(a0 + (a1 - a0) * f), cy + r * math.sin(a0 + (a1 - a0) * f), z0 + (mv['z'] - z0) * f))
    return pts, r
