"""Independent line-by-line check of nc_long_side_across/*_ACROSS.cnc against nc/*.cnc.
Own parser: '(' opens a comment, the FIRST ')' closes it (controller rule); everything else is code."""
import re, sys, json
from decimal import Decimal as D
ROOT = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/band_plate1/'
W, L = D('93.3'), D('124.5')
FILES = [('1_TOP', 'top'), ('2a_BOTTOM_faces', 'bot'), ('2b_BOTTOM_star_chart_T2', 'bot'),
         ('2c_BOTTOM_outline_free', 'bot'), ('BOTTOM_all_in_one', 'bot')]

def split(line):
    """returns (code_text, [comments], bracket_skeleton)"""
    code, comments, i, skel = [], [], 0, []
    while i < len(line):
        c = line[i]
        if c == '(':
            j = line.find(')', i + 1)
            if j < 0:
                comments.append(line[i + 1:]); skel.append('(~'); break
            comments.append(line[i + 1:j]); skel.append('()'); i = j + 1; continue
        if c == ')':
            skel.append(')')
        code.append(c); i += 1
    return ''.join(code), comments, ''.join(skel)

WORD = re.compile(r'([A-Za-z])\s*([+-]?[0-9]*\.?[0-9]*)')
def words(code):
    return [(m.group(1).upper(), m.group(2)) for m in WORD.finditer(code)]

def tf(side, x, y):
    if side == 'top':  return L - y, x
    return y, W - x
def tfv(side, i, j):
    if side == 'top':  return -j, i
    return j, -i

def fmt(v):  # value as written with 3 decimals
    return v.quantize(D('0.001'))

problems, comment_changes = [], []
summary = {}
for name, side in FILES:
    src = open(ROOT + 'nc/' + name + '.cnc').read().split('\n')
    trn = open(ROOT + 'nc_long_side_across/' + name + '_ACROSS.cnc').read().split('\n')
    p = lambda *a: problems.append((name,) + a)
    # header line
    hc, hcom, hsk = split(trn[0])
    if hsk != '()' or hc.strip():
        p(1, 'header not one clean comment', trn[0])
    body = trn[1:]
    if len(body) != len(src):
        p(0, 'line count', len(src), len(body))
    sX = sY = None; tX = tY = None
    n_xy = n_arc = 0
    for k, (a, b) in enumerate(zip(src, body)):
        ln = k + 1
        ca, coma, ska = split(a); cb, comb, skb = split(b)
        if ska != skb: p(ln, 'bracket structure differs', a, b)
        if coma != comb:
            comment_changes.append((name, ln, a, b))
        wa, wb = words(ca), words(cb)
        # letters outside comments
        la = sorted(set(w for w, _ in wa)); lb = sorted(set(w for w, _ in wb))
        if not set(lb) <= set(la) | (set('XY') if set(la) & set('XY') else set()) | (set('IJ') if set(la) & set('IJ') else set()):
            p(ln, 'new letter outside comment', la, lb, b)
        # non-XYIJ words identical and in same order
        na = [w for w in wa if w[0] not in 'XYIJ']; nb = [w for w in wb if w[0] not in 'XYIJ']
        if na != nb: p(ln, 'non-XYIJ words differ', na, nb)
        # non-word text (spaces, punctuation) after removing words
        if WORD.sub('', ca).replace(' ', '') != WORD.sub('', cb).replace(' ', ''):
            p(ln, 'other code text differs', repr(ca), repr(cb))
        da = {w: D(v) for w, v in wa if w in 'XYIJ' and v not in ('', '+', '-', '.')}
        db = {w: D(v) for w, v in wb if w in 'XYIJ' and v not in ('', '+', '-', '.')}
        if not da and not db: continue
        if any(w in 'XYIJ' and v in ('', '+', '-', '.') for w, v in wa + wb):
            p(ln, 'XYIJ word without number', a, b)
        # modal update
        if 'X' in da: sX = da['X']
        if 'Y' in da: sY = da['Y']
        if 'X' in db: tX = db['X']
        if 'Y' in db: tY = db['Y']
        if ('X' in da or 'Y' in da):
            n_xy += 1
            if sX is None or sY is None: p(ln, 'XY before both known'); continue
            ex, ey = tf(side, sX, sY)
            if tX != fmt(ex) or tY != fmt(ey): p(ln, 'XY wrong', a, b, str(ex), str(ey))
            # each written turned value must correspond to a changed source axis
            moved = set()
            if 'X' in da: moved |= ({'Y'} if side == 'top' else {'Y'})
            if 'Y' in da: moved |= ({'X'} if side == 'top' else {'X'})
            if not moved <= set(db): p(ln, 'turned line misses an axis the source moved', a, b)
        elif 'X' in db or 'Y' in db:
            p(ln, 'turned line has XY but source not', a, b)
        if 'I' in da or 'J' in da or 'I' in db or 'J' in db:
            n_arc += 1
            I = da.get('I', D(0)); J = da.get('J', D(0))
            ei, ej = tfv(side, I, J)
            gi = db.get('I', D(0)); gj = db.get('J', D(0))
            if gi != fmt(ei) or gj != fmt(ej): p(ln, 'IJ wrong', a, b)
    # trailing lines
    summary[name] = dict(src_lines=len(src), turned_lines=len(trn), xy_lines=n_xy, arc_lines=n_arc)
print(json.dumps(summary, indent=1))
print('PROBLEMS', len(problems))
for q in problems[:60]: print(q)
print('COMMENT CHANGES', len(comment_changes))
for c in comment_changes:
    print('--', c[0], c[1]); print('  S:', c[2]); print('  T:', c[3])
