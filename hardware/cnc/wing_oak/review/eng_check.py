"""eng_check.py job : the engraving cut in the simulation (bottom face lifted past the STEP) against the json's fills,
mapped into the blank by this review's own transform: right part view x -> STEP x = -view x; left = mirror."""
import json, os, sys, numpy as np
from scipy import ndimage
HERE = os.path.dirname(os.path.abspath(__file__)); PKG = os.path.dirname(HERE)
job = sys.argv[1]
jf = {'blocks': 'cap_back.json', 'servo_caps': 'cap_servo.json'}[job]
depth = {'blocks': 0.45, 'servo_caps': 0.35}[job]
E = json.load(open('/Users/kai/Documents/SideProjects/Gizmo/hardware/cad/wings/engraving/' + jf))
lay = json.load(open(os.path.join(PKG, job, 'layout.json')))
d = np.load(os.path.join(HERE, 'out_%s.npz' % job)); B, zn, xc, yc = d['B'], d['pzmin'], d['xc'], d['yc']
eng = (zn < 1e8) & (B > zn + float(os.environ.get("ETH", "0.05")))
meshes = {'blocks': ('block_R', 'block_L'), 'servo_caps': ('cap_servo_R', 'cap_servo_L')}[job]
X, Y = np.meshgrid(xc, yc)
def inpoly(px, py, poly):
    poly = np.asarray(poly); n = len(poly); ins = np.zeros(px.shape, bool)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        c = ((y1 > py) != (y2 > py)) & (px < (x2 - x1) * (py - y1) / (y2 - y1 + 1e-15) + x1)
        ins ^= c
    return ins
for (pname, p), mn, side in zip(lay['parts'].items(), meshes, ('R', 'L')):
    V = np.load(os.path.join(HERE, 'mesh', mn + '.npz'))['v']
    Vr = np.c_[-V[:, 1], V[:, 0]]; off = np.array(p['box'][:2]) - Vr.min(0)
    want = np.zeros(X.shape, bool)
    for f in E['fills']:
        f = np.asarray(f, float)
        sx = -f[:, 0] if side == 'R' else f[:, 0]          # view x = -(STEP x) on the right; the left STEP is its mirror
        sy = f[:, 1]
        bx, by = -sy + off[0], sx + off[1]
        want |= inpoly(X, Y, np.c_[bx, by])
    box = (Y > p['box'][1] - 1) & (Y < p['box'][3] + 1)
    got = eng & box
    r = int(round(0.4 / 0.1)); grow = ndimage.binary_dilation(want, iterations=r)
    core = ndimage.binary_erosion(want, iterations=1)
    dep = (B - zn)[core]
    print(pname, 'json area %.1f mm2, cut area %.1f mm2' % (want.sum() * .01, got.sum() * .01),
          '| cut outside the shapes grown 0.4: %.2f mm2' % ((got & ~grow).sum() * .01),
          '| shape core not cut: %.2f mm2' % ((core & ~got).sum() * .01),
          '| core depth min %.3f median %.3f max %.3f' % (dep.min(), np.median(dep), dep.max()))
    # the same test with the opposite mirror, to show the orientation is not ambiguous
    want2 = np.zeros(X.shape, bool)
    for f in E['fills']:
        f = np.asarray(f, float); sx = f[:, 0] if side == 'R' else -f[:, 0]; sy = f[:, 1]
        want2 |= inpoly(X, Y, np.c_[-sy + off[0], sx + off[1]])
    print('   if mirrored the other way: overlap %.0f%% of the cut' % (100 * (got & want2).sum() / max(1, got.sum())), ' (as read: %.0f%%)' % (100 * (got & want).sum() / max(1, got.sum())))
