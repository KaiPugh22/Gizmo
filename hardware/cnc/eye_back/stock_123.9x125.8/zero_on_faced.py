"""
The oak plate's bottom program for a bottom face that has already been faced dz deep (2026-12-09: Kai ran the glitched
bottom file's 2.8 facing first, then stopped). Skill rule, 2026-12-06: "every continuation zeroes on what is still
there": Kai touches Z off on the faced surface, so every Z word goes up by dz and the facing pass, now all in air, is
dropped. Only Z words change; X, Y, I, J and F stay. The travel check runs on the result.

    ~/.local/share/crown-cad/bin/python -I zero_on_faced.py --dz 2.8      # dz = 21.5 - the block as measured now
"""
import argparse
import os
import re
import sys

S = os.path.dirname(os.path.abspath(__file__))
B1 = os.path.join(os.path.dirname(os.path.dirname(S)), 'block1')
NUM = r'([-+]?(?:\d+\.?\d*|\.\d+))'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dz', type=float, required=True, help='how much is already faced off this side')
    ap.add_argument('--src', default=os.path.join(S, 'nc', 'plate', 'eye_back_plate_BOTTOM_page_load.cnc'))
    a = ap.parse_args()
    lines = open(a.src).read().splitlines()
    # drop the facing pass: from its title to the next section title
    out, skip, dropped = [], False, 0
    for ln in lines:
        if ln.startswith('(Face this side'):
            skip = True
        elif skip and ln.startswith('(') and not ln.startswith('(Face'):
            skip = False
        if skip:
            dropped += 1
            continue
        out.append(ln)

    def shift(ln):
        if ln.startswith('('):
            return ln
        code, cmt = (ln.split('(', 1) + [''])[:2]
        code = re.sub(r'Z' + NUM, lambda m: 'Z%.3f' % (float(m.group(1)) + a.dz), code)
        return code + (('(' + cmt) if cmt else '')
    body_start = next(k for k, s in enumerate(out) if s.startswith('G90'))
    hdr = out[:body_start]
    hdr = [h for h in hdr if not h.startswith('(XY zero') and not h.startswith('(faces ') and not h.startswith('(L BRACKET')]
    hdr[1:1] = ['(Z0 ON THE FACED BOTTOM AS IT NOW SITS: this side is already faced %.2f off, so touch Z off on that faced '
                'surface. Every Z here is %.2f higher than in the full program and its facing pass is left out)' % (a.dz, a.dz),
                '(XY zero: X on the left edge as it now sits, Y on the front edge. The block should now measure %.2f thick '
                'after the top\'s 0.5 facing: say if it is off by more than 0.2)' % (21.0 - a.dz),
                '(L BRACKET AND CLAMPS: no facing on this side now; nothing cuts within 3.5 of a face. Keep them below the '
                'top, and the first move after each tool change is at Z%.1f)' % (15.0 + a.dz)]
    res = hdr + [shift(s) for s in out[body_start:]]
    for h in res[:body_start + 3]:
        if h.startswith('('):
            assert h.count('(') == 1 and h.count(')') == 1, h
    os.environ['BLOCK1_LAYOUT'] = os.path.join(S, 'plate', 'layout.json')
    sys.path.insert(0, B1)
    import holes_nc as H
    H.Z_BOTTOM = -(17.0 + 0.05)                       # T20's reach from the surface it now starts on
    H.Z_TOP = 25.0
    H.check_travel(res, 'bottom, zeroed on the faced surface')
    dst = a.src.replace('.cnc', '_Z0_on_faced_%.1f.cnc' % a.dz)
    open(dst, 'w').write('\n'.join(res) + '\n')
    zs = [float(m) for s in res if not s.startswith('(') for m in re.findall(r'Z' + NUM, s.split('(')[0])]
    print('dropped %d facing lines; deepest Z %.2f; wrote %s' % (dropped, min(zs), os.path.relpath(dst, S)))


if __name__ == '__main__':
    main()
