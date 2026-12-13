"""Copy a posted program with XY0 moved onto the part's own front-left corner instead of the blank's.

Every X and Y word has DX, DY taken off; I, J, Z, F, S and the order of moves stay as they are. The header lines are
replaced by the ones given. Why and when: README "Zero on the part (2026-12-13)".

    python3 -I shift_origin.py IN.cnc OUT.cnc DX DY HEADER.txt
"""
import re
import sys

WORD = re.compile(r'([XY])(-?\d+(?:\.\d+)?)')


def shift_line(line, dx, dy):
    code, sep, comment = line.partition('(')
    code = WORD.sub(lambda m: '%s%s' % (m.group(1), fmt(float(m.group(2)) - (dx if m.group(1) == 'X' else dy))), code)
    return code + sep + comment


def fmt(v):
    s = ('%.4f' % v).rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def main():
    src, dst, dx, dy, head = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
    lines = open(src).read().split('\n')
    n_head = 0
    while lines[n_head].startswith('('):
        n_head += 1
    new_head = [h for h in open(head).read().split('\n') if h.strip()]
    for h in new_head:
        assert h.startswith('(') and h.endswith(')') and h.count('(') == 1 and h.count(')') == 1 and ';' not in h, h
    body = [shift_line(l, dx, dy) for l in lines[n_head:]]
    open(dst, 'w').write('\n'.join(new_head + body))


if __name__ == '__main__':
    main()
