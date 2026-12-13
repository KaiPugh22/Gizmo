import sys, numpy as np
sys.path.insert(0,'.'); import rsim
for f in sys.argv[1:]:
    mv=[m for m in rsim.parse(f) if m['kind'] in ('G1',) and None not in m['p0']]
    rev=[]; 
    for a,b in zip(mv[:-1],mv[1:]):
        if b['line']!=a['line']+1: continue
        d1=np.subtract(a['p1'][:2],a['p0'][:2]); d2=np.subtract(b['p1'][:2],b['p0'][:2])
        n1,n2=np.linalg.norm(d1),np.linalg.norm(d2)
        if n1>1e-6 and n2>1e-6 and abs(a['p1'][2]-a['p0'][2])<1e-9 and d1@d2/(n1*n2)<-0.5:
            rev.append((b['line'], b['sect'][:30], round(n1,4), round(b['p1'][2],3)))
    import collections
    c=collections.Counter(r[1] for r in rev)
    print(f.split('/')[-1], len(rev), dict(c))
    # clusters
    z=collections.Counter((r[1][:12], r[3]) for r in rev)
    print('  by section,z:', sorted(z.items())[:40])
