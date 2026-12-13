"""
Resume files for the 55 x 105 offcut (offcut_55x105_backs4_rings1.cnc), which Kai stopped at 68% on 2026-12-10, late at
night, leaving the offcut set up (work origin at offset X32 Y25) to carry on in the morning.

Where 68% falls depends on what the Carvera counts. By file position (lines or bytes) it is in the gray back's first
engraving pass (lines 14183-14369, T2 still in the spindle). By time it would be in T1's outline roughing. So two files:

    A - T2 in the spindle: from the gray back's first pass, at a path start before 66% by lines (line 13573), on to the end
    B - T1 in the spindle: from the T1 tool change (slots, ring bore, outlines), on to the end

Each is the original's own lines from that point, verbatim, behind the original's setup and its tool change. Z0 is the
offcut's top, which still exists (the engraving only grooves it), so nothing shifts.

    ~/.local/share/crown-cad/bin/python -I resume_offcut.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'nc', 'offcuts', 'offcut_55x105_backs4_rings1.cnc')
OUT = os.path.join(HERE, 'nc', 'offcuts')
TOUCH = (48.0, 95.0)       # bare top of the offcut: clear of the ring (X0.5-24.5, Y67-91) and the gray back (top at Y74.4)


def build():
    src = open(SRC).read().split('\n')
    assert src[10].startswith('(T2 ') and src[20] == 'G0 Z20', src[10:21]
    t1 = src.index('(T1 - Makera single-flute O-flute 3.175, aluminium: slots, then outlines)')
    a_start = 13573 - 1                                            # 0-based: the G0 X Y after the G0 Z2 at line 13572
    assert src[a_start - 1] == 'G0 Z2' and src[a_start].startswith('G0 X') and 12430 <= a_start + 1 < 15064
    head = src[2:6]                                                 # the original's part, ring, order and air notes

    def top(label, how):
        return ['(RESUME %s of offcut_55x105_backs4_rings1.cnc, stopped at 68%% on 2026-12-10 - %s)' % (label, how),
                '(Z0 = THE TOP OF THE OFFCUT, as before - if the machine was switched off, touch Z off on its bare top at '
                'X%.0f Y%.0f. XY0 = ITS FRONT-LEFT CORNER, the work origin at offset X32 Y25 as Kai left it)' % TOUCH] + \
            head + ['G90 G94', 'G17', 'G21', '']
    files = {
        'offcut_55x105_RESUME_A_T2_from_gray_engraving.cnc':
            top('A, T2 IN THE SPINDLE', 're-runs the gray back\'s first engraving pass from a path before the stop, then '
                'everything after it: the gray back\'s 2nd and 3rd passes, the M2 marks, then T1') +
            src[10:21] + ['(resume: the gray stone back at X42.5 Y62.4 - pentacles, pass 1 at 0.15 from line %d of the '
                          'original)' % (a_start + 1)] + src[a_start:],
        'offcut_55x105_RESUME_B_T1_from_slots.cnc':
            top('B, T1 IN THE SPINDLE', 'all of T2 is done; re-runs every T1 cut from the slots on, which is air where it '
                'already cut') + src[t1:],
    }
    return src, files


def check(name, text, src):
    """Every motion line comes from the original, the tail verbatim; no XY rapid below Z2; brackets balanced."""
    bad = []
    lines = text.split('\n')
    srcset = set(src)
    z = None
    for i, l in enumerate(lines):
        if l.startswith('('):
            if l.count('(') != 1 or l.count(')') != 1:
                bad.append('line %d: brackets' % (i + 1))
            continue
        if l and l not in srcset:
            bad.append('line %d not in the original: %s' % (i + 1, l))
        m = dict((k, float(v)) for k, v in re.findall(r'([XYZ])(-?\d+\.?\d*)', l))
        if l.startswith('G0') and ('X' in m or 'Y' in m) and (z is None or z < 2 - 1e-9):
            bad.append('line %d: XY rapid at Z%s' % (i + 1, z))
        if 'Z' in m:
            z = m['Z']
    tail = lines[-200:]
    if tail != src[-200:]:
        bad.append('the tail differs from the original')
    return bad


def main():
    sys.path.insert(0, os.path.join(HERE, '..', 'block1'))
    import contextlib
    import io
    import nc_time
    src, files = build()
    ok = True
    for name, lines in files.items():
        path = os.path.join(OUT, name)
        text = '\n'.join(lines)
        open(path, 'w').write(text)
        bad = check(name, text, src)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            nc_time.report(path)
        print(name, '|', buf.getvalue().split('\n')[0], '|', 'OK' if not bad else bad[:5])
        ok = ok and not bad
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
