"""The eye's linkage, first part, as four step pictures drawn from the design meshes.

Writes eye-linkage-steps.png beside this file. The steps themselves are in eye-assembly-screws.md ("The steps")
and the reasons for the order are in that page's linkage section. Reads the master's gimbal print
(print/eye_fix/build_master), the aluminium drive and click pins (cad/master/eye_links) and the eye project's
exports in ~/Downloads/ThirdEye_v6_STL/c2 (v3 lids, rod and eyeball; v63 pitch servo and horn).

    ~/.local/share/crown-gaze-venv/bin/python -I eye_linkage_steps_plot.py
"""
import os
import struct
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image

# ---- meshes
def load_stl(p):
    b=open(p,'rb').read()
    n=struct.unpack('<I',b[80:84])[0]
    if 84+50*n==len(b):
        a=np.frombuffer(b,dtype=np.dtype([('n','<f4',3),('v','<f4',(3,3)),('a','<u2')]),count=n,offset=84)
        return a['v'].astype(float)
    v=[list(map(float,l.split()[1:4])) for l in b.decode(errors='ignore').splitlines() if l.strip().startswith('vertex')]
    return np.array(v).reshape(-1,3,3)
def components(tri, tol=1e-4):
    v=tri.reshape(-1,3)
    key=np.round(v/tol).astype(np.int64)
    _,inv=np.unique(key,axis=0,return_inverse=True)
    inv=inv.reshape(-1,3)
    n=inv.max()+1
    parent=np.arange(n)
    def find(a):
        while parent[a]!=a:
            parent[a]=parent[parent[a]]; a=parent[a]
        return a
    for t in inv:
        r=[find(int(x)) for x in t]
        for x in r[1:]:
            parent[x]=r[0] if x!=r[0] else x
            parent[find(x)]=find(r[0])
    roots=np.array([find(int(t[0])) for t in inv])
    out=[]
    for r in np.unique(roots):
        out.append(tri[roots==r])
    return out
def xray(tri, origin, d):
    # hits of a ray with the mesh, returns sorted t
    o=np.array(origin,float); d=np.array(d,float)
    a,b,c=tri[:,0],tri[:,1],tri[:,2]
    e1=b-a; e2=c-a
    p=np.cross(d,e2); det=(e1*p).sum(1)
    ok=np.abs(det)>1e-12; inv=np.where(ok,1/np.where(ok,det,1),0)
    s=o-a; u=(s*p).sum(1)*inv
    q=np.cross(s,e1); v=(d*q).sum(1)*inv
    t=(e2*q).sum(1)*inv
    m=ok&(u>=0)&(v>=0)&(u+v<=1)
    return np.unique(np.round(t[m],3))

# ---- a small z-buffer renderer: flat shade plus outline, part edge and crease lines
def camera(view, up):
    """view: direction from the object toward the eye. Returns right, up, toward-eye unit vectors."""
    b = np.asarray(view, float)
    b /= np.linalg.norm(b)
    u = np.asarray(up, float)
    r = np.cross(u, b)
    r /= np.linalg.norm(r)
    u = np.cross(b, r)
    return r, u, b


class View:
    def __init__(self, view, up, centre, mm_px, W, H, ss=2):
        self.r, self.u, self.b = camera(view, up)
        self.c = np.asarray(centre, float)
        self.s = mm_px * ss
        self.W, self.H, self.ss = W * ss, H * ss, ss

    def to_px(self, p):
        """world points (...,3) -> pixel coords in the final (not supersampled) image and depth."""
        p = np.asarray(p, float) - self.c
        x = p @ self.r * self.s + self.W / 2
        y = -(p @ self.u) * self.s + self.H / 2
        return np.stack([x, y], -1) / self.ss, p @ self.b

    def _px(self, p):
        p = np.asarray(p, float) - self.c
        return np.stack([p @ self.r * self.s + self.W / 2, -(p @ self.u) * self.s + self.H / 2], -1), p @ self.b


def render(view, parts, light=(0.35, 0.55, 0.75), line=(0.17, 0.17, 0.19), crease_deg=38, bg=(1, 1, 1),
           depth_jump_mm=0.6):
    """parts: list of (tris (n,3,3), rgb). Returns an RGB uint8 image of the final size."""
    W, H = view.W, view.H
    tris = np.concatenate([p[0] for p in parts])
    pid = np.concatenate([np.full(len(p[0]), i) for i, p in enumerate(parts)])
    cols = np.array([p[1] for p in parts], float)
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    nl = np.linalg.norm(n, axis=1)
    keep = nl > 1e-12
    tris, pid, n = tris[keep], pid[keep], n[keep] / nl[keep, None]
    P, D = view._px(tris)  # (n,3,2), (n,3)
    # two-sided: face the normal toward the viewer
    nb = n @ view.b
    n = np.where(nb[:, None] < 0, -n, n)
    L = light[0] * view.r + light[1] * view.u + light[2] * view.b  # light fixed to the camera
    L /= np.linalg.norm(L)
    lam = np.clip(n @ L, 0, 1)
    rim = np.clip(n @ view.b, 0, 1)
    shade = 0.50 + 0.38 * lam + 0.12 * rim
    mn = np.floor(P.min(1)).astype(int)
    mx = np.ceil(P.max(1)).astype(int)
    ok = (mx[:, 0] >= 0) & (mx[:, 1] >= 0) & (mn[:, 0] < W) & (mn[:, 1] < H)
    idx_all = np.nonzero(ok)[0]
    size = np.maximum(mx[:, 0] - mn[:, 0], mx[:, 1] - mn[:, 1]) + 1
    zbuf = np.full(W * H, -np.inf)
    PIX, DEP, TRI = [], [], []
    lo = 0
    for s in (2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 4096):
        sel = idx_all[(size[idx_all] > lo) & (size[idx_all] <= s)]
        lo = s
        if len(sel) == 0:
            continue
        chunk = max(1, int(3e6 // (s * s)))
        ar = np.arange(s)
        for k in range(0, len(sel), chunk):
            t = sel[k:k + chunk]
            p0, p1, p2 = P[t, 0], P[t, 1], P[t, 2]
            X = (mn[t, 0][:, None, None] + ar[None, None, :]) + 0.5
            Y = (mn[t, 1][:, None, None] + ar[None, :, None]) + 0.5

            def ef(a, b_):
                return (b_[:, 0, None, None] - a[:, 0, None, None]) * (Y - a[:, 1, None, None]) - \
                       (b_[:, 1, None, None] - a[:, 1, None, None]) * (X - a[:, 0, None, None])
            w0, w1, w2 = ef(p1, p2), ef(p2, p0), ef(p0, p1)
            area = w0 + w1 + w2
            inside = ((w0 >= 0) & (w1 >= 0) & (w2 >= 0)) | ((w0 <= 0) & (w1 <= 0) & (w2 <= 0))
            inside &= np.abs(area) > 1e-12
            inside &= (X >= 0) & (X < W) & (Y >= 0) & (Y < H)
            ti, yi, xi = np.nonzero(inside)
            if len(ti) == 0:
                continue
            a = area[ti, yi, xi]
            d = (w0[ti, yi, xi] * D[t[ti], 0] + w1[ti, yi, xi] * D[t[ti], 1] + w2[ti, yi, xi] * D[t[ti], 2]) / a
            px = (mn[t[ti], 1] + yi) * W + (mn[t[ti], 0] + xi)
            PIX.append(px)
            DEP.append(d)
            TRI.append(t[ti])
    PIX = np.concatenate(PIX)
    DEP = np.concatenate(DEP)
    TRI = np.concatenate(TRI)
    np.maximum.at(zbuf, PIX, DEP)
    win = DEP >= zbuf[PIX] - 1e-9
    tbuf = np.full(W * H, -1)
    tbuf[PIX[win]] = TRI[win]
    tb = tbuf.reshape(H, W)
    zb = zbuf.reshape(H, W)
    img = np.empty((H, W, 3))
    img[:] = bg
    m = tb >= 0
    img[m] = cols[pid[tb[m]]] * shade[tb[m], None]
    # lines: part boundary, depth jump, crease
    pb = np.where(m, pid[np.where(m, tb, 0)], -1)
    nn = np.zeros((H, W, 3))
    nn[m] = n[tb[m]]
    edge = np.zeros((H, W), bool)
    for a, b_ in (((slice(None), slice(0, -1)), (slice(None), slice(1, None))),
                  ((slice(0, -1), slice(None)), (slice(1, None), slice(None)))):
        diff = pb[a] != pb[b_]
        za, zb2 = zb[a], zb[b_]
        both = np.isfinite(za) & np.isfinite(zb2)
        diff |= both & (np.abs(za - zb2) > depth_jump_mm)
        diff |= both & (pb[a] == pb[b_]) & ((nn[a] * nn[b_]).sum(-1) < np.cos(np.radians(crease_deg)))
        edge[a] |= diff
        edge[b_] |= diff
    img[edge] = line
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.resize((W // view.ss, H // view.ss), Image.LANCZOS))

# ---- the parts, in the eye's own frame (x toward the servos, y across, z to the front)
H = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')) + '/'
E3 = os.path.expanduser('~/Downloads/ThirdEye_v6_STL/c2/v2/world/')   # v3 export: lids, rod, eyeball, lid/yaw servos
E63 = os.path.expanduser('~/Downloads/ThirdEye_v6_STL/c2/world/')     # v63 export: the pitch servo and horn the oak expects

COL = {
    'pla': (0.86, 0.86, 0.84),
    'eye': (0.97, 0.96, 0.92),
    'upper': (0.93, 0.74, 0.47),
    'lower': (0.62, 0.80, 0.93),
    'alu': (0.74, 0.77, 0.81),
    'petg': (0.98, 0.50, 0.12),
    'screw': (0.30, 0.30, 0.33),
    'servo': (0.30, 0.42, 0.62),
    'horn': (0.98, 0.98, 0.98),
    'rod': (0.50, 0.78, 0.45),
    'ghost': (0.93, 0.93, 0.93),
}


def P():
    d = {}
    d['core'] = load_stl(H + 'print/eye_fix/build_master/core_native.stl')
    d['eyeball'] = load_stl(E3 + 'eyeball.stl')
    d['upper_lid'] = load_stl(E3 + 'upper_lid.stl')
    d['lower_lid'] = load_stl(E3 + 'lower_lid.stl')
    d['yaw_rod'] = load_stl(E3 + 'yaw_rod.stl')
    for k in ('upper', 'lower', 'yaw'):
        d['servo_' + k] = load_stl(E3 + 'servo_%s.stl' % k)
    d['servo_pitch'] = load_stl(E63 + 'servo_pitch.stl')
    d['horn_pitch'] = load_stl(E63 + 'horn_pitch.stl')
    # stock single-blade lid horns, blade cut at r 6.0, as they sit epoxied in the sockets (shaft along x at z 0)
    for k in ('upper', 'lower'):
        t = load_stl(E3 + 'horn_%s.stl' % k)
        d['horn_' + k] = t[t[:, :, 2].max(1) <= 6.05]
    d['horn_yaw'] = load_stl(E3 + 'horn_yaw.stl')
    alu = components(load_stl(H + 'cad/master/eye_links/eye_drive_alu.stl'))
    for c in alu:
        v = c.reshape(-1, 3)
        x0, x1, y0 = v[:, 0].min(), v[:, 0].max(), v[:, 1].min()
        if y0 < -20:
            d['yaw_crank'] = c
        elif x1 - x0 > 5.5:
            d['screw_upper' if x0 < 30 else 'screw_lower'] = c
        elif v[:, 1].max() > 17 and v[:, 2].min() > 5:
            d['link_upper' if x0 < 30 else 'link_lower'] = c
        else:
            d['socket_upper' if x0 < 35 else 'socket_lower'] = c
    pins = components(load_stl(H + 'cad/master/eye_links/eye_click_pins.stl'))
    for c in pins:
        d['pin_upper' if c.reshape(-1, 3)[:, 0].min() < 30 else 'pin_lower'] = c
    return d


def mv(t, off):
    return t + np.asarray(off, float)

# ---- the four steps
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'eye-linkage-steps.png')
d = P()
W, Hh = 1400, 820
RED = '#d0342c'

G_LOWER = np.array([0, 0.94, -0.34])   # the direction the lower lid's clips move to snap on (gap at 340 deg)
G_UPPER = np.array([0, -0.98, -0.21])  # the upper lid's (gap at 192 deg)


def grp(names, off=(0, 0, 0)):
    out = []
    for k in names:
        c = {'core': 'pla', 'eyeball': 'eye', 'upper_lid': 'upper', 'lower_lid': 'lower', 'yaw_rod': 'rod',
             'yaw_crank': 'alu', 'horn_pitch': 'horn', 'horn_upper': 'horn', 'horn_lower': 'horn', 'horn_yaw': 'horn'}
        col = c.get(k) or ('servo' if k.startswith('servo') else 'alu' if k.startswith(('link', 'socket'))
                           else 'screw' if k.startswith('screw') else 'petg' if k.startswith('pin') else 'pla')
        out.append((mv(d[k], off), COL[col]))
    return out


def panel(ax, view, parts):
    img = render(view, parts)
    w, h = view.W // view.ss, view.H // view.ss
    ax.imshow(img, extent=(0, w, h, 0))
    ax.set_xlim(0, w)
    ax.set_ylim(h, 0)
    ax.axis('off')


def px(view, p):
    return view.to_px(np.asarray(p, float))[0]


def move_arrow(ax, view, a, b, color=RED):
    pa, pb = px(view, a), px(view, b)
    ax.annotate('', xy=pb, xytext=pa, arrowprops=dict(arrowstyle='-|>,head_width=0.5,head_length=0.9', lw=3.2,
                                                      color=color, shrinkA=0, shrinkB=0))


def call(ax, view, p, text, dxy, ha='left', fs=15):
    q = px(view, p)
    t = (q[0] + dxy[0], q[1] + dxy[1])
    ax.annotate(text, xy=q, xytext=t, fontsize=fs, ha=ha, va='center', color='#1d1d1f',
                bbox=dict(boxstyle='round,pad=0.35', fc='white', ec='#9a9aa0', lw=1),
                arrowprops=dict(arrowstyle='-', lw=1.3, color='#55555a', shrinkA=0, shrinkB=2))
    ax.plot(*q, 'o', ms=6, color='#1d1d1f', zorder=5)


def triad(ax, view, corner=(130, Hh - 70), which=('front', 'servo side')):
    for vec, lab in (((0, 0, 1), 'front'), ((1, 0, 0), 'servo side')):
        if lab not in which:
            continue
        v = np.asarray(vec, float)
        s = np.array([v @ view.r, -(v @ view.u)])
        s = s / np.linalg.norm(s) * 55
        ax.annotate('', xy=(corner[0] + s[0], corner[1] + s[1]), xytext=corner,
                    arrowprops=dict(arrowstyle='-|>', lw=2, color='#55555a'))
        ax.text(corner[0] + s[0] * 1.35, corner[1] + s[1] * 1.35, lab, fontsize=12, color='#55555a',
                ha='center', va='center')



# layout in pixels: each block is a title, a picture and a few lines of text
FW, TITLE, PIC, TXT, FOOT = 1400, 78, Hh, 132, 90
FH = 4 * (TITLE + PIC + TXT) + FOOT + 20
fig = plt.figure(figsize=(FW / 100, FH / 100), dpi=100)


def block(i, title, lines, split=False):
    y = 20 + i * (TITLE + PIC + TXT)
    fig.text(0.035, 1 - y / FH, title, fontsize=27, weight='bold', color='#1d1d1f', va='top')
    fig.text(0.04, 1 - (y + TITLE + PIC + 6) / FH, '\n'.join(lines), fontsize=16.5, color='#2c2c30', va='top',
             linespacing=1.45)
    b = 1 - (y + TITLE + PIC) / FH
    if split:
        return (fig.add_axes([0.0, b, 0.5, PIC / FH]), fig.add_axes([0.5, b, 0.5, PIC / FH]))
    return fig.add_axes([0.0, b, 1.0, PIC / FH])


HW = 700  # half width for split panels

# ---------------------------------------------------------------- 1. gimbal and eyeball
axa, axb = block(0, '1   Gimbal and eyeball', [
    'Use the gimbal with a hole through its plain stub, 70.4 mm end to end. One that is 72.4 mm long, or has a',
    'solid stub, is the wrong gimbal.',
    'Glue the eyeball on with its four stepped pins before the lids go on. Skip this if it is already on.'], split=True)
v1 = View((-0.55, 0.36, 0.76), (0, 1, 0), (6, -4, 0), 8.2, HW, Hh)
panel(axa, v1, grp(['core']))
call(axa, v1, (-28.5, 0, 0), 'hole through\nthis end', (-20, -230), ha='center')
call(axa, v1, (40, 0, 4.5), 'horn slot end', (-30, -200), ha='center')
a, b = px(v1, (-28.5, -30, 0)), px(v1, (41.9, -30, 0))
axa.annotate('', xy=b, xytext=a, arrowprops=dict(arrowstyle='<|-|>', lw=1.6, color='#1d1d1f', shrinkA=0, shrinkB=0))
for e in ((-28.5, 0, 0), (41.9, 0, 0)):
    p0, p1 = px(v1, (e[0], -3, 0)), px(v1, (e[0], -32, 0))
    axa.plot([p0[0], p1[0]], [p0[1], p1[1]], color='#77777c', lw=1, ls=(0, (4, 3)))
m = (a + b) / 2
axa.text(m[0], m[1] + 34, '70.4 mm end to end', fontsize=16, ha='center', va='center',
         bbox=dict(boxstyle='round,pad=0.25', fc='white', ec='none'))
triad(axa, v1, corner=(110, Hh - 60))
v1b = View((-0.28, 0.30, 0.91), (0, 1, 0), (6, 0, 4), 9.0, HW, Hh)
panel(axb, v1b, grp(['core', 'eyeball']))
call(axb, v1b, (0, -14, 17), 'eyeball, glued on', (120, 150), ha='center')

# ---------------------------------------------------------------- 2. links onto the lids
ax = block(1, '2   Links onto the lids, on the bench', [
    'Short link to the upper lid, long link to the lower lid. One M2 x 4 each, from the outside face, through the',
    "link into the lid's crank. Snug only: the link must still swing freely. Its slot opens toward the back.",
    "Do this before the lids go on: after that, the lower lid's crank sits in front of the upper link's screw."])
v2 = View((0.78, 0.22, 0.58), (0, 1, 0), (24, 6, 4), 8.6, W, Hh)
U, L = np.array((0, 21, 0)), np.array((0, -21, 0))
LX, SX = np.array((11, 0, 0)), np.array((22, 0, 0))
panel(ax, v2, grp(['upper_lid'], U) + grp(['link_upper'], U + LX) + grp(['screw_upper'], U + SX)
      + grp(['lower_lid'], L) + grp(['link_lower'], L + LX) + grp(['screw_lower'], L + SX))
for off, sc in ((U, (28, 0, 9)), (L, (37.3, 0, 9))):
    move_arrow(ax, v2, np.array((sc[0] + 28, -5.5, 9)) + off, np.array((sc[0] + 6, -5.5, 9)) + off)
call(ax, v2, np.array((28, 9, 11.4)) + U + LX, 'short link', (-250, -70), ha='center')
call(ax, v2, np.array((37.3, 13, 11.4)) + L + LX, 'long link', (-290, -40), ha='center')
call(ax, v2, np.array((25.5, -2, 9)) + U, "upper lid's crank", (-320, 20), ha='center')
call(ax, v2, np.array((35.2, -2, 9)) + L, "lower lid's crank", (-320, 50), ha='center')
call(ax, v2, np.array((31, 0, 9)) + U + SX, 'M2 x 4', (140, -40))
call(ax, v2, np.array((40.3, 0, 9)) + L + SX, 'M2 x 4', (140, 40))
call(ax, v2, np.array((28, 17.9, 6)) + U + LX, 'slot opens\ntoward the back', (190, -30))
triad(ax, v2)

# ---------------------------------------------------------------- 3. lids onto the gimbal
ax = block(2, '3   Lids onto the gimbal', [
    "Lower lid first: push it on until both of its clips snap over the gimbal's stubs.",
    "Then the upper lid: its clips go over the lower lid's clips, both sides.",
    'Swing each lid by hand: it should move freely all the way.'])
v3 = View((0.42, 0.26, 0.87), (0, 1, 0), (6, 0, 4), 9.3, W, Hh)
EL, EU = -15 * G_LOWER, -15 * G_UPPER
panel(ax, v3, grp(['core', 'eyeball']) + grp(['lower_lid', 'link_lower', 'screw_lower'], EL)
      + grp(['upper_lid', 'link_upper', 'screw_upper'], EU))
for off, g in ((EL, G_LOWER), (EU, G_UPPER)):
    s = np.array((-33, 0, 2)) + off
    move_arrow(ax, v3, s, s + 12 * g)
call(ax, v3, np.array((-10, -20, 14)) + EL, '1  lower lid', (-210, 40), ha='center')
call(ax, v3, np.array((-10, 22, 14)) + EU, '2  upper lid', (-210, -40), ha='center')
call(ax, v3, (-26, 0, 0), "gimbal's stub", (-250, 0), ha='center')
triad(ax, v3, corner=(W - 220, Hh - 70))

# ---------------------------------------------------------------- 4. servos
axa, axb = block(3, '4   Servos and their drive parts', [
    'Centre all four servos at 90 first (test rig: SERVO ALL CENTER), then press each part onto its spline and do',
    "up its horn screw. Yaw rod: press its ball pin into the crank's hole from the front. Its other end clips onto",
    'the eye later, from behind, once the core is in.'], split=True)
v4 = View((-0.70, 0.20, 0.68), (0, 1, 0), (46, 9, 2), 10.0, HW, Hh)
panel(axa, v4, grp(['servo_upper', 'servo_lower', 'servo_pitch', 'horn_upper', 'horn_lower', 'horn_pitch',
                    'socket_upper', 'socket_lower', 'pin_upper', 'pin_lower']))
call(axa, v4, (27.5, 14.5, 9), 'lid sockets point to\nthe front, click pins\ntoward the eye', (-60, -190),
     ha='center')
call(axa, v4, (39, 0, 5.5), 'pitch horn: blades\nfront and back', (-70, 150), ha='center')
triad(axa, v4, corner=(560, Hh - 90), which=('front',))
v4b = View((0.15, 0.30, -0.94), (0, 1, 0), (24, -6, -4), 9.6, HW, Hh)
panel(axb, v4b, grp(['servo_yaw', 'horn_yaw', 'yaw_crank', 'yaw_rod'])
      + [(d['servo_pitch'], COL['ghost']), (d['horn_pitch'], COL['ghost'])])
axb.text(HW / 2, 70, 'yaw servo, seen from behind', fontsize=15, ha='center', color='#55555a', style='italic')
call(axb, v4b, (36.3, -2.8, -12.4), "rod's ball pin: press it\ninto this hole from the front", (-10, -230),
     ha='center')
call(axb, v4b, (36.3, -9.5, -12.4), 'yaw crank: arm points\nat the pitch servo', (-60, 200), ha='center')
call(axb, v4b, (0, 1.5, -9), "rod's free end:\nclips onto the eye later", (-60, -110), ha='center')
call(axb, v4b, (52, 0, -12.2), 'pitch servo', (-40, -130), ha='center')

fig.text(0.04, 1 - (FH - FOOT + 10) / FH, "Next: servos into the oak plate and the plate onto the cup. Then the core goes "
         "in,\nand each link's slot drops onto its orange click pin.", fontsize=16.5, color='#1d1d1f',
         weight='bold', va='top', linespacing=1.4)
fig.savefig(OUT, dpi=100, facecolor='white')
print('wrote', OUT)
