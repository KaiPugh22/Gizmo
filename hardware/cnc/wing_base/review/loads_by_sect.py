import json, sys, collections
L = json.load(open('loads_%s.json' % sys.argv[1]))
g = collections.defaultdict(list)
for d in L: g[(d['file'], d['sect'][:60])].append(d)
for k, v in g.items():
    v.sort(key=lambda d: -d['per_rev'])
    n1 = sum(d['per_rev'] > 0.1 for d in v); n2 = sum(d['per_rev'] > 0.2 for d in v)
    tot = sum(d['vol'] for d in v)
    w = v[0]
    print('%d %-60s n=%5d >0.1:%4d >0.2:%4d  worst %.3f (line %d len %.3f vol %.3f dep %.2f F%d S%d)  vol %.0f' % (k[0], k[1], len(v), n1, n2, w['per_rev'], w['line'], w['len'], w['vol'], w['depth'], w['F'], w['S'], tot))
