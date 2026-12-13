import sys, os, glob, math, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsim as G
for f in sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'nc', '*', '*.cnc'))):
    t = 0.0; tc = 0
    for m in G.parse(f):
        if m['kind'] == 'M6': tc += 1; continue
        p0, p1 = m['p0'], m['p1']
        dxy = math.hypot(p1[0]-p0[0], p1[1]-p0[1]); dz = abs(p1[2]-p0[2]); L = math.hypot(dxy, dz)
        if L < 1e-9: continue
        F = 1200 if m['kind'] == 'G0' else min(m['f'] or 1200, 1200)
        # axis caps
        v = F
        if dz > 0: v = min(v, 600 * L / dz)
        t += L / v
    hdr = re.search(r'about ([\d.]+) min of cutting', open(f).read(4000))
    print('%-70s sim %.1f min  header %s  tool changes %d' % (os.path.basename(f), t, hdr.group(1) if hdr else '?', tc))
