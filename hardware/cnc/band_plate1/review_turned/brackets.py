import sys
sys.path.insert(0, '.')
from linecheck import split, FILES, ROOT
import re
for name, side in FILES:
    src = open(ROOT + 'nc/' + name + '.cnc').read().split('\n')
    trn = open(ROOT + 'nc_long_side_across/' + name + '_ACROSS.cnc').read().split('\n')
    hc, hcom, hsk = split(trn[0])
    print(name, 'header skeleton', hsk, 'code outside', repr(hc), 'inner ( in header:', trn[0].count('('), trn[0].count(')'))
    for k, (a, b) in enumerate(zip(src, trn[1:])):
        ca, _, ska = split(a); cb, _, skb = split(b)
        if re.search(r'[a-z]', ca) or ')' in ca:
            print('  ', name, k + 1, '(turned', k + 2, ') same_code=', ca == cb, 'outside:', repr(ca.strip())[:120])
        if not re.search(r'[XYIJ]\s*[-+.0-9]', ca) and ca != cb:
            print('  CODE CHANGED without XYIJ', name, k + 1, a, b)
