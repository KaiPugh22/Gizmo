"""Side 2 of a two-setup oak job as one file (Kai, 2026-12-13: "Can you make combined files for them as well?").
The page, the engraving (optional) and the outline all run on the page's zero with nothing moved between them, so they
join end to end: each file's M30 is dropped except the last, and each keeps its own tool change, spindle start and
first moves. The top side stays its own file: the blank is turned between the sides.

    ~/.local/share/crown-cad/bin/python -I combine_bottom.py blocks
"""
import hashlib, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
job = sys.argv[1] if len(sys.argv) > 1 else 'blocks'
D = os.path.join(HERE, 'nc', job)
src = {k: open(os.path.join(D, '%s_BOTTOM_%s.cnc' % (job, k))).read().splitlines() for k in ('page', 'engrave', 'outline')}


def body(lines, last):
    out = [l for l in lines if l.strip() != 'M30']
    return out + (['M30'] if last else [])


def build(parts, name, label):
    head = ['(WING OAK %s - BOTTOM SIDE, ALL IN ONE: %s, one after another on ONE zero. Touch off once, as the page file '
            'below says, and nothing is moved between them. Same as running those files in turn. The TOP side is its own file, run first)'
            % (job.upper(), label)]
    lines = head[:]
    for i, k in enumerate(parts):
        lines.append('(---- %s_BOTTOM_%s.cnc starts here ----)' % (job, k))
        lines += body(src[k], i == len(parts) - 1)
    txt = '\n'.join(lines) + '\n'
    p = os.path.join(D, name)
    open(p, 'w').write(txt)
    return p, txt


def lint(txt):
    bad = []
    lines = txt.splitlines()
    for n, l in enumerate(lines, 1):
        c = re.findall(r'\(([^)]*)\)', l)
        if ';' in l or l.count('(') != l.count(')') or any('(' in x for x in c):
            bad.append((n, 'comment', l[:60]))
        if l.lstrip().startswith('(') and not l.rstrip().endswith(')'):
            bad.append((n, 'comment end', l[:60]))
        for f in re.findall(r'F(\d+\.?\d*)', re.sub(r'\([^)]*\)', '', l)):
            if float(f) > 1200:
                bad.append((n, 'feed', l))
    after_m6 = False
    for n, l in enumerate(lines, 1):
        s = re.sub(r'\([^)]*\)', '', l).strip()
        if re.search(r'M6\b', s):
            after_m6 = True
            continue
        if after_m6 and re.match(r'G[01]\b', s):
            if re.search(r'[XY]', s):
                after_m6 = False
            elif 'Z' in s:
                bad.append((n, 'Z before XY after M6', s))
    assert txt.rstrip().endswith('M30') and txt.count('\nM30') == 1, 'one M30, at the end'
    return bad


for parts, name, label in ((('page', 'engrave', 'outline'), '%s_BOTTOM_ALL_IN_ONE_with_stars.cnc' % job,
                            'the page, the star engraving, then the outline LAST'),
                           (('page', 'outline'), '%s_BOTTOM_ALL_IN_ONE_no_stars.cnc' % job, 'the page, then the outline LAST, no engraving')):
    p, txt = build(parts, name, label)
    bad = lint(txt)
    print('%-45s %6d lines  md5 %s  problems %s' % (os.path.basename(p), txt.count('\n'), hashlib.md5(txt.encode()).hexdigest(), bad[:5] or 'none'))
