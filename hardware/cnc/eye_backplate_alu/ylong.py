"""
Turn finished, checked programs a quarter turn so the sheet's long side runs along Y (Kai, 2026-12-09: "The y-axis is
the long axis now, and assume that from now on"), by arithmetic on the G-code words, without regenerating (Kai's
2026-12-04 to-do in the CAM skill: "if there's something like an origin move or a flip move ... you can just add numbers
to all of the G code numbers"). README.md, "Long side along Y".

    ~/.local/share/crown-cad/bin/python -I ylong.py --sheet W L        # W, L: the sheet as backplate_alu_nc built it

backplate_alu_nc builds on a sheet W (X, the part's 95) by L (Y), setup 2 a page turn about X = W/2. Here, as the sheet
lies with its long side along Y (X' = L across, Y' = W long):
- setup 1, counter-clockwise: X' = L - Y, Y' = X
- setup 2, clockwise:        X' = Y,     Y' = W - X
so that setup 2 is still a page turn of setup 1 (X' -> L - X'). Both are rotations, so G2/G3 keep their direction;
I and J turn with the axes. The original programs and their checks are untouched; the turned copies get new header
lines and the travel check on the turned sheet.
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NUM = r'([-+]?(?:\d+\.?\d*|\.\d+))'


def f4(v):
    s = '%.4f' % v
    s = s.rstrip('0').rstrip('.') if '.' in s else s
    return '0' if s in ('-0', '') else s


def turn(lines, setup, W, L):
    """Every X/Y (absolute, G90) and I/J (relative) word turned; a line naming only X or only Y gets both, from the
    position the program has reached, so the turned move goes to the same place."""
    out, x, y = [], 0.0, 0.0
    for raw in lines:
        m = re.match(r'^([^(]*)(\(.*\))?\s*$', raw)
        code, cmt = (m.group(1), m.group(2) or '') if m else (raw, '')
        if not re.search(r'[XYIJ]' + NUM, code, re.I) or re.match(r'\s*G(28|53)\b', code):
            out.append(raw)
            continue
        w = dict((k.upper(), float(v)) for k, v in re.findall(r'([XYIJxyij])' + NUM, code))
        nx, ny = w.get('X', x), w.get('Y', y)
        i, j = w.get('I'), w.get('J')
        if setup == 1:
            X, Y = L - ny, nx
            I, J = (None if j is None else -j), (None if i is None else i)
        else:
            X, Y = ny, W - nx
            I, J = (None if j is None else j), (None if i is None else -i)
        if (i is None) != (j is None):                # one of I/J missing means 0
            I = I if I is not None else 0.0
            J = J if J is not None else 0.0
        base = re.sub(r'\s*[XYIJxyij]' + NUM, '', code).rstrip()
        words = ''
        if 'X' in w or 'Y' in w:
            words += ' X%s Y%s' % (f4(X), f4(Y))
        if I is not None:
            words += ' I%s J%s' % (f4(I), f4(J))
        # keep Z and F where they were: put the XY(IJ) words right after the G word
        mg = re.match(r'^(\s*G\d+)(.*)$', base)
        new = (mg.group(1) + words + mg.group(2)) if mg else (base + words)
        out.append(new + ((' ' + cmt) if cmt else ''))
        x, y = nx, ny
    return out


def main():
    sys.path.insert(0, HERE)
    sys.path.insert(0, os.path.join(HERE, '..', 'block1'))
    import backplate_alu_nc as NC
    import holes_nc as H
    ap = argparse.ArgumentParser()
    ap.add_argument('--sheet', nargs=2, type=float, metavar=('W', 'L'), default=NC.SHEET[:2],
                    help='the sheet as backplate_alu_nc built it: W along the part\'s 95, L across')
    ap.add_argument('--one', action='store_true', help='the one-setup program (backplate_alu_ONE_SETUP_front_up.cnc), '
                    'turned counter-clockwise: X\' = L - Y, Y\' = X; --sheet as it was built (its header)')
    a = ap.parse_args()
    W, L = a.sheet
    if a.one:                                        # Kai, 2026-12-09: "Can you rotate by 90 degrees, please?"
        lines = open(NC.P_ONE).read().splitlines()
        first_code = next(k for k, s in enumerate(lines) if s.startswith('G90'))
        body = turn(lines[first_code:], 1, W, L)
        keep = [s for s in lines[:first_code] if s.startswith('(THE SHEET MUST') or s.startswith('(ORDER') or s.startswith('(Air')]
        hdr = ['(EYE BACK PLATE, 2.0 6061 - ONE SETUP, FRONT FACE UP, NO TURN - SHEET %.2f x %.2f, X x Y, LONG SIDE ALONG Y - '
               'the same cuts as %s, turned a quarter turn by ylong.py - TOOL T1 only: 1 tool change)'
               % (L, W, os.path.basename(NC.P_ONE)),
               '(Z0 = THE TOP OF THE SHEET, the front face. XY0 = the sheet FRONT-LEFT corner. The part\'s 95 mm runs along Y. '
               'Packed into the front-left corner of any 2.0 sheet at least %.1f x %.1f: every move stays inside X %.1f..%.1f '
               'and Y %.1f..%.1f)' % (L, W, NC.CORNER[1], L - NC.CORNER[1], NC.CORNER[0], W - NC.CORNER[0])
               if NC.CORNER else '(Z0 = THE TOP OF THE SHEET, the front face. XY0 = the sheet FRONT-LEFT corner)',
               '(TAPE ONLY: clamps only on the spare, at X %.0f or more or Y %.0f or more. X-Fasten tape under the whole sheet '
               'on a flat sacrificial board: through cuts go 0.15 into it)' % (L + 3, W + 3)] + keep
        out = hdr + body
        H.check_travel(out, os.path.basename(NC.P_ONE) + ' turned', L, W)
        dst = NC.P_ONE.replace('.cnc', '_Ylong.cnc')
        open(dst, 'w').write('\n'.join(out) + '\n')
        print('wrote', os.path.relpath(dst, HERE))
        return
    for setup, src in ((1, NC.P1), (2, NC.P2)):
        lines = open(src).read().splitlines()
        hdr = [k for k, s in enumerate(lines) if s.startswith('(')]
        first_code = next(k for k, s in enumerate(lines) if s.startswith('G90'))
        body = turn(lines[first_code:], setup, W, L)
        what = ('SETUP 1 of 2, REAR FACE UP' if setup == 1 else
                'SETUP 2 of 2, FRONT FACE UP: turned over LIKE A PAGE from setup 1, the right edge to the left, the front '
                'edge stays at the front')
        new_hdr = [
            '(EYE BACK PLATE, 6061 sheet - %s - SHEET %.2f x %.2f, X x Y, LONG SIDE ALONG Y - the same cuts as %s, turned '
            'a quarter turn by ylong.py)' % (what, L, W, os.path.basename(src)),
            '(Z0 = THE TOP OF THE SHEET as it lies now. XY0 = the sheet FRONT-LEFT corner. The part\'s 95 mm runs along Y. '
            'Setup 2 needs the sheet exactly %.2f across X: it is turned about X = %.2f)' % (L, L / 2),
            '(CLAMPS only in the left and right %.0f mm, X 0..%.0f and X %.0f..%.0f, no taller than 15 over the sheet. '
            'X-Fasten tape under the whole sheet on a flat sacrificial board; through cuts go 0.15 into it)'
            % (NC.CLAMP_BAND, NC.CLAMP_BAND, L - NC.CLAMP_BAND, L),
        ] + [lines[k] for k in hdr if k < first_code and any(t in lines[k] for t in ('TOOLS', 'ORDER', 'MEASURE', 'THICK', 'tool'))
             and 'SHEET' not in lines[k] and 'XY0' not in lines[k] and 'CLAMP' not in lines[k]]
        out = new_hdr + body
        H.check_travel(out, os.path.basename(src) + ' turned', L, W)
        dst = src.replace('.cnc', '_Ylong.cnc')
        open(dst, 'w').write('\n'.join(out) + '\n')
        print('wrote', os.path.relpath(dst, HERE))


if __name__ == '__main__':
    main()
