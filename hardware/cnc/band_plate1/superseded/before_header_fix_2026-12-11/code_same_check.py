import re, sys, os
B = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/band_plate1'
bad = 0
for sub in ('nc', 'nc_long_side_across'):
    for f in sorted(os.listdir(os.path.join(B, sub))):
        if not f.endswith('.cnc'): continue
        a = open(os.path.join(B, 'superseded/before_header_fix_2026-12-11', sub, f)).read().splitlines()
        b = open(os.path.join(B, sub, f)).read().splitlines()
        code = lambda ls: [re.sub(r'\s+', ' ', re.sub(r'\(.*$', '', l)).strip() for l in ls]
        ca, cb = code(a), code(b)
        # the old files' nested comments: strip from the first bracket to the end of the line, as above
        while ca and ca[-1] == '': ca.pop()
        while cb and cb[-1] == '': cb.pop()
        same = ca == cb
        ncom = sum(1 for x, y in zip(a, b) if x != y)
        print('%-22s %-38s code %s  (%d lines, %d differ in comment text)' % (sub, f, 'IDENTICAL' if same else 'DIFFERENT', len(b), ncom))
        if not same:
            bad += 1
            for i, (x, y) in enumerate(zip(ca, cb)):
                if x != y: print('   first difference line', i + 1, repr(x), repr(y)); break
            print('   lengths', len(ca), len(cb))
sys.exit(1 if bad else 0)
