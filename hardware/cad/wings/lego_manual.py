"""
LEGO-manual-style assembly pages for the right wing's fan head (README "Assembly (each wing)", steps 1-7), drawn from
the real CAD: docs/assembly/lego/page_NN.png and docs/assembly/lego/lego_manual.pdf.

    ~/.local/share/crown-cad/bin/python -I lego_manual.py [--cache DIR] [--ss 2] [--only 3,4]

One small action per step, a big step number, a parts box (screws at 1:1 on the printed A4 page, 300 dpi), the new
parts in colour and everything already built faded, an arrow for the way each new part moves, and a round inset
where something must be checked; flat drawings where there is no CAD part (filing, grinding, consumables). Two
tinted check pages ("Why the holes miss", "Still tight? Check these") answer "why don't the bolt holes on the
aluminium plate line up"; the reasoning is in docs/assembly/lego/hole_alignment.md.

Reuses assembly_diagrams.py (its mesh cache, colours, camera, renderer); nothing in wings.py is changed. The meshes
are the cached ones of assembly_diagrams.build_meshes(): the head in W at fan travel 12 (folded), the follower in its
blade's frame. Stand-ins drawn as assembly_diagrams draws them (inserts, paper). Pose: fan folded throughout.
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import assembly_diagrams as AD  # noqa: E402
from assembly_diagrams import Drawing, font, colour, mv, cam  # noqa: E402

OUT = os.path.join(HERE, 'docs', 'assembly', 'lego')
PAGE = (2480, 3508)                   # A4 portrait at 300 dpi
MM = 300 / 25.4                       # px per mm on the printed page (1:1 screws)
INK = (28, 28, 32)
ORANGE = (245, 120, 20)
GREEN, RED = (40, 160, 70), (215, 40, 40)
BOX_FILL, BOX_EDGE = (222, 236, 250), (120, 150, 190)
GHOST = np.array([0.90, 0.90, 0.92])
SS = 2

SCRATCH_CACHE = '/private/tmp/claude-501/s/983004606397/scratchpad/wing_diag'
DEFAULT_CACHE = SCRATCH_CACHE if os.path.exists(os.path.join(SCRATCH_CACHE, 'wing_assembly_meshes.npz')) else \
    os.path.expanduser('~/.cache/crown-wing-diagrams')

M = None                              # the meshes (set in main)


# ---------------------------------------------------------------------------------------------------------------
# Cameras: one per sub-assembly, fixed for every step of it so the build grows in place
# ---------------------------------------------------------------------------------------------------------------
HEAD_VIEW = (-0.45, 0.7, -0.6)
LIGHT, LIGHT_BELOW = (0.3, 0.4, 0.85), (0.3, -0.4, 0.85)   # camera space: from below, light the faces seen
CAMS = {
    'fol': dict(view=(0.45, 0.62, 0.64), up=(0, 0, 1), light=LIGHT_BELOW),   # the follower, from under the blade
    'block': dict(view=(-0.55, -0.55, -0.62), up=(0, 0, 1)),   # block + arm + fan servo
    'head': dict(view=HEAD_VIEW, up=(0, 0, 1)),
    'below': dict(view=(-0.45, 0.7, 0.55), up=(0, 0, 1), light=LIGHT_BELOW),   # the head turned over
    'cap': dict(view=(-0.45, 0.7, 0.6), up=(0, 0, 1), light=LIGHT_BELOW),      # the cap from below (its pockets)
    'part': dict(view=HEAD_VIEW, up=(0, 0, 1)),
}
HEAD_BASE = ['W:block', 'W:spread_servo', 'W:m2x8_0', 'W:m2x8_1', 'W:m3x10_0', 'W:m3x10_1']
HEAD_ALL = HEAD_BASE + [
    'W:col_screw_0', 'W:col_screw_1', 'W:rear_spacer', 'W:pivot_spacer_0', 'W:cam_leading', 'W:washer_0', 'W:tube_0',
    'W:blade_leading', 'W:fol_screw_leading', 'W:fol_sleeve_leading', 'W:washer_1', 'W:pivot_spacer_1', 'W:cas_spacer',
    'W:cas_insert_0', 'W:cas_insert_1', 'W:cam_middle', 'W:washer_2', 'W:tube_1', 'W:blade_middle', 'W:fol_screw_middle',
    'W:fol_sleeve_middle', 'W:washer_3', 'W:rack', 'W:pivot_spacer_2', 'W:cam_lower', 'W:washer_4', 'W:tube_2',
    'W:blade_lower', 'W:fol_screw_lower', 'W:fol_sleeve_lower', 'W:washer_5', 'W:top_spacer', 'W:cas_clamp',
    'W:pinion16', 'W:car_bolt_0', 'W:car_bolt_1', 'W:col_nut_0', 'W:col_nut_1', 'W:cap']


def verts(keys, lifts=None):
    return np.concatenate([(M[k].reshape(-1, 3) + np.asarray((lifts or {}).get(k, (0, 0, 0)))) for k in keys])


def fit_cam(name, keys, size, frac, at, lifts=None):
    """Scale so `keys` (at their lifts) fill `frac` of `size`; their projected centre lands at `at` (fraction)."""
    c = CAMS[name]
    R = cam(c['view'], c['up'])
    P = verts(keys, lifts) @ R.T
    lo, hi = P[:, :2].min(0), P[:, :2].max(0)
    s = min(size[0] * frac[0] / (hi[0] - lo[0]), size[1] * frac[1] / (hi[1] - lo[1]))
    mid = (lo + hi) / 2
    c.update(R=R, scale=s, anchor=R.T @ np.array([mid[0], mid[1], 0.0]), at=at)


def proj(D, pts):
    q = np.asarray(pts, float).reshape(-1, 3) @ D.R.T
    return np.stack([D.off[0] + q[:, 0] * D.scale, D.off[1] - q[:, 1] * D.scale], 1)


def fade(D, keys):
    m = D.mask(list(keys))
    D.rgb[m] = D.rgb[m] * 0.30 + 0.70 * GHOST


def render(items, camname, size, faded=(), at=None, scale=None, anchor=None, ss=None):
    c = CAMS[camname]
    at = at or c['at']
    cx, cy = size[0] * at[0], size[1] * at[1]
    D = Drawing(items, c['view'], c['up'], size, (cx - 1, cy - 1, cx + 1, cy + 1), ss=ss or SS,
                scale=scale or c['scale'], anchor=c['anchor'] if anchor is None else anchor, light=c.get('light', LIGHT))
    fade(D, faded)
    return D


def rgba(D):
    im = D.image().convert('RGBA')
    a = Image.fromarray((~D.bg).astype(np.uint8) * 255).resize(D.size, Image.LANCZOS)
    im.putalpha(a)
    return im


# ---------------------------------------------------------------------------------------------------------------
# Glyphs: arrows, rotation arrows, ticks, crosses
# ---------------------------------------------------------------------------------------------------------------
def arrow(d, p0, p1, w=24, hw=70, hl=70, fill=ORANGE, outline=INK):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = np.linalg.norm(p1 - p0)
    if L < 1:
        return
    u = (p1 - p0) / L
    n = np.array([-u[1], u[0]])
    hl = min(hl, L * 0.6)
    b = p1 - u * hl
    pts = [p0 + n * w / 2, b + n * w / 2, b + n * hw / 2, p1, b - n * hw / 2, b - n * w / 2, p0 - n * w / 2]
    d.polygon([tuple(p) for p in pts], fill=fill, outline=outline, width=5)


def double_arrow(d, p0, p1, **kw):
    m = (np.asarray(p0, float) + np.asarray(p1, float)) / 2
    arrow(d, m, p0, **kw)
    arrow(d, m, p1, **kw)


def rot_arrow(d, c, r, cw=True, fill=ORANGE, w=14, a0=200, sweep=250):
    """A round arrow (tighten = clockwise seen on screen)."""
    c = np.asarray(c, float)
    angs = np.radians(np.linspace(a0, a0 + (sweep if cw else -sweep), 40))
    pts = [tuple(c + r * np.array([math.cos(a), math.sin(a)])) for a in angs]
    d.line(pts, fill=INK, width=w + 8, joint='curve')
    d.line(pts, fill=fill, width=w, joint='curve')
    a = angs[-1]
    tip = c + r * np.array([math.cos(a), math.sin(a)])
    tang = np.array([-math.sin(a), math.cos(a)]) * (1 if cw else -1)
    nrm = np.array([math.cos(a), math.sin(a)])
    q = [tip + tang * 34, tip + nrm * 26, tip - nrm * 26]
    d.polygon([tuple(p) for p in q], fill=fill, outline=INK, width=4)


def tick(d, c, r=34, ok=True):
    c = np.asarray(c, float)
    d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=GREEN if ok else RED, outline=INK, width=4)
    if ok:
        d.line([tuple(c + r * np.array(p)) for p in ((-0.5, 0.0), (-0.12, 0.42), (0.52, -0.4))], fill='white',
               width=int(r * 0.28), joint='curve')
    else:
        for s in (1, -1):
            d.line([tuple(c + r * np.array((-0.45, -0.45 * s))), tuple(c + r * np.array((0.45, 0.45 * s)))],
                   fill='white', width=int(r * 0.26))


def magnifier_glyph(d, c, r=30):
    c = np.asarray(c, float)
    d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill='white', outline=INK, width=7)
    h0 = c + np.array([0.72, 0.72]) * r
    d.line([tuple(h0), tuple(h0 + np.array([0.75, 0.75]) * r)], fill=INK, width=12)


def text_c(d, xy, txt, f, fill=INK):
    w, h = AD.text_size(d, txt, f)
    d.multiline_text((xy[0] - w / 2, xy[1] - h / 2), txt, font=f, fill=fill, spacing=4, align='center')


# ---------------------------------------------------------------------------------------------------------------
# Parts-box icons; screws at 1:1
# ---------------------------------------------------------------------------------------------------------------
_icons = {}
ICON_K = 1.0                          # icon size factor (the "What you need" page draws them larger)


def icon(keys, maxpx=230, cap=9.0, view=HEAD_VIEW, up=(0, 0, 1), tris=None):
    """A small RGBA picture of the part(s); px/mm capped so small parts stay small next to big ones."""
    maxpx, cap = maxpx * ICON_K, cap * ICON_K
    tag = (tuple(keys), maxpx, cap, view)
    if tag in _icons:
        return _icons[tag]
    items = [(k, M[k] if tris is None else tris, colour(k)) for k in keys]
    R = cam(view, up)
    P = np.concatenate([t.reshape(-1, 3) for _, t, _ in items]) @ R.T
    ext = P[:, :2].max(0) - P[:, :2].min(0)
    s = min(maxpx / max(ext), cap)
    w, h = int(ext[0] * s) + 16, int(ext[1] * s) + 16
    mid = (P[:, :2].max(0) + P[:, :2].min(0)) / 2
    D = Drawing(items, view, up, (w, h), (w / 2 - 1, h / 2 - 1, w / 2 + 1, h / 2 + 1), ss=SS, scale=s,
                anchor=R.T @ np.array([mid[0], mid[1], 0]))
    _icons[tag] = rgba(D)
    return _icons[tag]


SCREWS = {   # name: (mesh key, label, measured length, measured from the head's top (countersunk) or its underside)
    'm3x30': ('W:col_screw_0', 'M3 x 30', 30.0, 'csk'),
    'm3x20': ('W:car_bolt_0', 'M3 x 20 > 19', 19.0, 'csk'),
    'm3x10': ('W:m3x10_0', 'M3 x 10', 10.0, 'csk'),
    'm2x8': ('W:m2x8_0', 'M2 x 8', 8.0, 'cap'),
    'm2x5': ('B:screw', 'M2 x 5', 5.0, 'cap'),
}


def screw_icon(name):
    """The screw lying head-left at exactly MM px/mm, with a ruler bar under it (LEGO's 1:1 axle bar)."""
    if name in _icons:
        return _icons[name]
    key, label, L, kind = SCREWS[name]
    v = M[key].reshape(-1, 3).astype(float)
    cxy = v[:, :2].mean(0)
    z0, z1 = v[:, 2].min(), v[:, 2].max()
    r_lo = np.linalg.norm(v[v[:, 2] < z0 + 0.3][:, :2] - cxy, axis=1).max()
    r_hi = np.linalg.norm(v[v[:, 2] > z1 - 0.3][:, :2] - cxy, axis=1).max()
    head_top, sgn = (z1, -1.0) if r_hi > r_lo else (z0, 1.0)
    t = M[key].astype(float)
    a = (t[..., 2] - head_top) * sgn                          # axial distance from the head's top
    T = np.stack([a, t[..., 0] - cxy[0], t[..., 1] - cxy[1]], -1)
    total = a.max()
    head_h = total - L if kind == 'cap' else 0.0
    rmax = np.abs(T[..., 1]).max()
    w, h = int(total * MM) + 40, int(2 * rmax * MM) + 12
    D = Drawing([(key, T, colour(key))], (0, 0, -1), (0, 1, 0), (w, h), (w / 2 - 1, h / 2 - 1, w / 2 + 1, h / 2 + 1),
                ss=SS, scale=MM, anchor=(total / 2, 0, 0))
    scr = rgba(D)
    x0 = w / 2 - total / 2 * MM                              # the head's top, px
    f = font(34, True)
    lw = int(AD.text_size(ImageDraw.Draw(scr), label, f)[0])
    W = max(w, int(x0 + total * MM) + 30 + lw)
    im = Image.new('RGBA', (W, h + 60), (0, 0, 0, 0))
    im.paste(scr, (0, 0), scr)
    d = ImageDraw.Draw(im)
    bx0, bx1 = x0 + head_h * MM, x0 + total * MM
    y = h + 14
    d.rectangle([bx0, y, bx1, y + 26], fill=(255, 255, 255), outline=INK, width=3)
    for i in range(int(round(L)) + 1):
        x = bx0 + i * MM
        d.line([(x, y), (x, y + (16 if i % 5 == 0 else 9))], fill=INK, width=2)
    d.text((bx1 + 18, y - 8), label, font=f, fill=INK)
    _icons[name] = im
    return im


# ---------------------------------------------------------------------------------------------------------------
# The parts catalogue: icon builders and the short labels some parts need (sizes that look alike)
# ---------------------------------------------------------------------------------------------------------------
def blade_icon(n):
    return icon(['W:blade_' + n, 'W:fol_screw_' + n, 'W:fol_sleeve_' + n], maxpx=260)


PARTS = {
    'm2x5': (lambda: screw_icon('m2x5'), None),
    'sleeve': (lambda: icon(['B:sleeve'], cap=14), 'sleeve'),
    'paper': (lambda: paper_icon(), None),
    'strip': (lambda: paper_icon(), 'paper strip'),
    'pshim': (lambda: shim_icon(), 'paper shim'),
    'grease': (lambda: consumable_icon('grease'), 'grease'),
    'loc638': (lambda: consumable_icon('loc638'), 'Loctite 638'),
    'loc243': (lambda: consumable_icon('loc243'), 'Loctite 243'),
    'epoxy': (lambda: consumable_icon('epoxy'), 'epoxy'),
    'file': (lambda: consumable_icon('file'), 'file'),
    'drill20': (lambda: consumable_icon('drill20'), 'by hand'),
    'drill32': (lambda: consumable_icon('drill32'), 'by hand'),
    'tester': (lambda: consumable_icon('tester'), 'servo tester'),
    'blade': (lambda: icon(['B:blade'], maxpx=260), None),
    'blade_leading': (lambda: icon(['W:blade_leading'], maxpx=230), 'leading'),
    'blade_middle': (lambda: icon(['W:blade_middle'], maxpx=230), 'middle'),
    'blade_lower': (lambda: icon(['W:blade_lower'], maxpx=230), 'lower'),
    'sector': (lambda: icon(['W:sector'], maxpx=200), None),
    'insert': (lambda: icon(['W:cas_insert_0'], cap=12), 'insert'),
    'block': (lambda: icon(['W:block'], maxpx=240), None),
    'm3x10': (lambda: screw_icon('m3x10'), None),
    'servo': (lambda: icon(['W:spread_servo'], maxpx=200), None),
    'm2x8': (lambda: screw_icon('m2x8'), None),
    'm3x30': (lambda: screw_icon('m3x30'), None),
    'sp2155': (lambda: icon(['W:rear_spacer'], cap=8), '21.55'),
    'sp345': (lambda: icon(['W:pivot_spacer_0'], cap=8), '3.45'),
    'sp39': (lambda: icon(['W:pivot_spacer_1'], cap=8), '3.9'),
    'sp10': (lambda: icon(['W:top_spacer'], cap=8), '1.0'),
    'cam0': (lambda: icon(['W:cam_leading'], maxpx=220), 'plate 0'),
    'cam1': (lambda: icon(['W:cam_middle'], maxpx=220), 'plate 1'),
    'cam2': (lambda: icon(['W:cam_lower'], maxpx=220), 'plate 2'),
    'washer': (lambda: icon(['W:washer_0'], cap=8), 'washer'),
    'tube': (lambda: icon(['W:tube_0'], cap=8), 'tube'),
    'bl_leading': (lambda: blade_icon('leading'), None),
    'bl_middle': (lambda: blade_icon('middle'), None),
    'bl_lower': (lambda: blade_icon('lower'), None),
    'shim': (lambda: icon(['W:shim_middle'], cap=8), None),
    'cas_spacer': (lambda: icon(['W:cas_spacer'], cap=8), None),
    'cas_spacer_ins': (lambda: icon(['W:cas_spacer', 'W:cas_insert_0', 'W:cas_insert_1'], cap=8), None),
    'rack': (lambda: icon(['W:rack'], cap=8), None),
    'clamp': (lambda: icon(['W:cas_clamp'], cap=8), None),
    'pinion16': (lambda: icon(['W:pinion16'], cap=8), '16T'),
    'm3x20': (lambda: screw_icon('m3x20'), None),
    'nut': (lambda: icon(['W:col_nut_0'], cap=10), None),
    'cap': (lambda: icon(['W:cap'], maxpx=240), None),
}


def consumable_icon(kind, k=None):
    """Flat icons for what isn't a part: grease, threadlockers, epoxy, a file, drill bits, a servo tester."""
    k = k or ICON_K * 0.75
    tag = ('c', kind, k)
    if tag in _icons:
        return _icons[tag]
    W, H = int(130 * k), int(170 * k)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    S = lambda *v: [x * k for x in v]  # noqa: E731
    if kind == 'grease':
        d.rectangle(S(14, 70, 116, 160), fill=(235, 235, 240), outline=INK, width=4)
        d.ellipse(S(14, 140, 116, 168), fill=(235, 235, 240), outline=INK, width=4)
        d.rectangle(S(17, 70, 113, 152), fill=(235, 235, 240))
        d.rectangle(S(8, 52, 122, 74), fill=(250, 200, 60), outline=INK, width=4)
        d.ellipse(S(30, 82, 100, 130), fill=(250, 200, 60), outline=INK, width=3)
        text_c(d, (65 * k, 106 * k), 'G', font(int(36 * k), True))
    elif kind.startswith('loc'):
        col = (40, 150, 70) if kind == 'loc638' else (40, 90, 200)
        d.polygon(S(30, 70, 100, 70, 112, 160, 18, 160), fill=col, outline=INK, width=4)
        d.polygon(S(50, 70, 80, 70, 72, 38, 58, 38), fill=(200, 60, 40), outline=INK, width=3)
        d.polygon(S(60, 38, 70, 38, 65, 8), fill=(200, 60, 40), outline=INK, width=3)
        text_c(d, (65 * k, 118 * k), kind[3:], font(int(34 * k), True), fill=(255, 255, 255))
    elif kind == 'epoxy':
        for x0 in (22, 66):
            d.rectangle(S(x0, 50, x0 + 40, 150), fill=(240, 240, 225), outline=INK, width=4)
            d.rectangle(S(x0 + 14, 150, x0 + 26, 166), fill=(200, 200, 200), outline=INK, width=3)
        d.rectangle(S(18, 36, 110, 50), fill=(90, 90, 100), outline=INK, width=3)
        d.rectangle(S(58, 6, 70, 36), fill=(90, 90, 100), outline=INK, width=3)
    elif kind == 'file':
        d.polygon(S(58, 8, 72, 8, 74, 110, 56, 110), fill=(150, 150, 160), outline=INK, width=4)
        for y in range(16, 106, 10):
            d.line(S(58, y, 72, y + 5), fill=(90, 90, 100), width=2)
        d.rounded_rectangle(S(52, 110, 78, 166), radius=8 * k, fill=(150, 90, 40), outline=INK, width=4)
    elif kind.startswith('drill'):
        txt = kind[5] + '.' + kind[6]
        d.rectangle(S(52, 8, 78, 70), fill=(120, 120, 130), outline=INK, width=4)
        d.polygon(S(54, 70, 76, 70, 76, 140, 65, 160, 54, 140), fill=(170, 170, 180), outline=INK, width=4)
        for y in range(80, 140, 16):
            d.line(S(54, y, 76, y + 12), fill=INK, width=3)
        d.rounded_rectangle(S(4, 20, 50, 56), radius=6 * k, fill=(255, 255, 255), outline=INK, width=3)
        text_c(d, (27 * k, 38 * k), txt, font(int(24 * k), True))
    elif kind == 'tester':
        d.rounded_rectangle(S(10, 50, 120, 150), radius=14 * k, fill=(60, 60, 70), outline=INK, width=4)
        d.ellipse(S(40, 70, 90, 120), fill=(230, 230, 230), outline=INK, width=4)
        d.line(S(65, 95, 65, 72), fill=INK, width=int(6 * k))
        for x in (30, 50, 70):
            d.line(S(x, 150, x, 168), fill=[(150, 90, 40), (200, 40, 40), (240, 200, 60)][(x - 30) // 20],
                   width=int(6 * k))
    _icons[tag] = im
    return im


def shim_icon():
    """The follower's paper shim: a C, open the way it pulls out."""
    tag = ('shim_c', ICON_K)
    if tag in _icons:
        return _icons[tag]
    k = ICON_K
    im = Image.new('RGBA', (int(110 * k), int(110 * k)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c, R, r = 55 * k, 48 * k, 20 * k
    d.pieslice([c - R, c - R, c + R, c + R], 30, 330, fill=(250, 250, 238), outline=INK, width=4)
    d.rectangle([c, c - r, c + R + 4, c + r], fill=(0, 0, 0, 0))
    d.ellipse([c - r, c - r, c + r, c + r], fill=(0, 0, 0, 0), outline=INK, width=4)
    d.rectangle([c, c - r + 2, c + R + 4, c + r - 2], fill=(0, 0, 0, 0))
    d.line([(c, c - r), (c + R * 0.87, c - r)], fill=INK, width=4)
    d.line([(c, c + r), (c + R * 0.87, c + r)], fill=INK, width=4)
    _icons[tag] = im
    return im


def paper_icon():
    if 'paper' in _icons:
        return _icons['paper']
    im = Image.new('RGBA', (90, 120), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(10, 10), (70, 4), (80, 110), (20, 116)], fill=(250, 250, 238), outline=INK, width=3)
    for y in (35, 55, 75):
        d.line([(24, y), (66, y - 4)], fill=(170, 170, 170), width=2)
    _icons['paper'] = im
    return im


def parts_box(entries, maxw=1500):
    """entries: list of (part, count). Icons in a row (screws on their own rows, 1:1), 'Nx' under each, in a rounded
    light box. Returns an RGBA image."""
    tmp = ImageDraw.Draw(Image.new('RGB', (10, 10)))
    fc, fl = font(46, True), font(30, True)
    small = [(p, n) for p, n in entries if p not in SCREWS]
    scr = [(p, n) for p, n in entries if p in SCREWS]
    cells = []
    for p, n in small:
        ic = PARTS[p][0]()
        lab = PARTS[p][1]
        cw = max(ic.size[0], 110, int(AD.text_size(tmp, lab, fl)[0]) + 6 if lab else 0)
        ch = ic.size[1] + (56 if n else 6) + (38 if lab else 0)
        cells.append((ic, n, lab, cw, ch))
    rows, row, x = [], [], 0
    for c in cells:
        if row and x + c[3] > maxw:
            rows.append(row)
            row, x = [], 0
        row.append(c)
        x += c[3] + 34
    if row:
        rows.append(row)
    pad = 26
    W = max([sum(c[3] for c in r) + 34 * (len(r) - 1) for r in rows] + [0])
    H = sum(max(c[4] for c in r) for r in rows) + 20 * max(len(rows) - 1, 0)
    sims = [(screw_icon(p), n) for p, n in scr]
    for s, n in sims:
        W = max(W, s.size[0] + 110)
        H += s.size[1] + 20
    W, H = W + 2 * pad, H + 2 * pad
    im = Image.new('RGBA', (int(W), int(H)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=30, fill=BOX_FILL + (255,), outline=BOX_EDGE + (255,), width=5)
    y = pad
    for r in rows:
        rh = max(c[4] for c in r)
        x = pad
        for ic, n, lab, cw, ch in r:
            iy = y + (rh - ch)
            im.paste(ic, (int(x + (cw - ic.size[0]) / 2), int(iy)), ic)
            yy = iy + ic.size[1] + 4
            if lab:
                text_c(d, (x + cw / 2, yy + 16), lab, fl, fill=(50, 50, 60))
                yy += 38
            if n:
                d.text((x + 4, yy), '%dx' % n, font=fc, fill=INK)
            x += cw + 34
        y += rh + 20
    for s, n in sims:
        d.text((pad, y + s.size[1] / 2 - 40), '%dx' % n, font=fc, fill=INK)
        im.paste(s, (pad + 100, int(y)), s)
        y += s.size[1] + 20
    if sims:
        d.text((W - 92, H - 50), '1:1', font=font(34, True), fill=(80, 110, 160))
    return im


# ---------------------------------------------------------------------------------------------------------------
# Steps
# ---------------------------------------------------------------------------------------------------------------
class G:
    """A group of parts that moves as one: drawn at final + lift, with an arrow to its final place.
    arrows: 'one' (one arrow beside the group), 'each' (one per key), or None."""

    def __init__(self, keys, lift=(0, 0, 0), side=1, arrows='one', gap=50, alen=None, ref=None, mode='gap'):
        self.keys = [keys] if isinstance(keys, str) else list(keys)
        self.ref = ref                    # 3D point the arrow runs beside (default: the group's centre and extent)
        self.lift = np.array(lift, float)
        self.side, self.arrows, self.gap, self.alen, self.mode = side, arrows, gap, alen, mode


class Step:
    def __init__(self, cam, text, add=(), remove=(), parts=(), check=None, base=None, extra=None, items=None,
                 badge=None, label=None, keep=(), tag=None, persist=True, scale=None, anchor=None, at=None, drawn=None):
        self.cam, self.text, self.add, self.remove, self.parts = cam, text, list(add), list(remove), list(parts)
        self.check, self.base, self.extra, self.items, self.badge = check, base, extra, items or [], badge
        self.label, self.keep, self.tag, self.persist = label, list(keep), tag, persist
        self.scale, self.anchor, self.at = scale, anchor, at
        self.drawn = drawn                # a flat drawing instead of a render: drawn(im, d)


def group_arrows(D, g, out=False):
    """Arrows beside a group: from where it is drawn (final + lift) toward its final place (or away, for out)."""
    res = []
    sets = [[k] for k in g.keys] if g.arrows == 'each' else [g.keys]
    if g.arrows is None or not np.any(g.lift):
        return res
    for ks in sets:
        v = verts(ks)
        c = v.mean(0)
        if g.ref is not None:
            c = np.asarray(g.ref, float)
            v = c[None, :]
        a, b = proj(D, [c + g.lift, c])
        if out:
            a, b = proj(D, [c, c + g.lift])
        u = b - a
        L = np.linalg.norm(u)
        u = u / L
        if g.ref is None and not out and g.mode == 'gap':
            Q = proj(D, v + g.lift)
            p0 = a + u * (np.max((Q - a) @ u) + 14)
            Qf = proj(D, v)
            p1 = b + u * (np.min((Qf - b) @ u) + 6)
            if (p1 - p0) @ u > 60:
                if (p1 - p0) @ u > 260:
                    p0 = p1 - u * 260
                res.append((p0, p1))
                continue
        n = np.array([-u[1], u[0]]) * g.side
        Q = proj(D, v + (g.lift if not out else g.lift))
        ext = np.max((Q - proj(D, [c + g.lift])[0]) @ n)
        off = n * (max(ext, 0) + g.gap)
        ln = g.alen or max(L * 0.8, 120)
        mid = (a + b) / 2 + off
        res.append((mid - u * ln / 2, mid + u * ln / 2))
    return res


PANEL_PAD = 30


def draw_step(st, num, size, state):
    """One step panel. state: the keys already built (in this step's camera). Returns (image, new state)."""
    if st.drawn:
        im = Image.new('RGB', size, (255, 255, 255))
        d = ImageDraw.Draw(im)
        st.drawn(im, d)
        chrome(im, d, st, num, size)
        return im, list(state)
    base = st.base if st.base is not None else list(state)
    items = []
    seen = set()
    for k in base:
        if k in seen:
            continue
        seen.add(k)
        items.append((k, M[k], colour(k)))
    faded = [k for k in base if k not in st.keep]
    for g in st.add:
        for k in g.keys:
            items.append((k, mv(M[k], g.lift), colour(k)))
    for g in st.remove:
        for k in g.keys:
            items = [it for it in items if it[0] != k]
            items.append((k, mv(M[k], g.lift), colour(k)))
            faded = [f for f in faded if f != k]
    for name, tris, col, fd in st.items:
        items.append((name, tris, col))
        if fd:
            faded.append(name)
    D = render(items, st.cam, size, faded=faded, scale=st.scale, anchor=st.anchor, at=st.at)
    for name, tris, col, fd in st.items:                   # paper: flat white, outlined (shading made it grey)
        if name.startswith('paper') and not fd:
            D.rgb[D.mask(name)] = (0.99, 0.99, 0.95)
    im = D.image()
    for name, tris, col, fd in st.items:
        if name.startswith('paper') and not fd:
            q = proj(D, [tris[0][0], tris[0][1], tris[0][2], tris[1][2]])
            ImageDraw.Draw(im).polygon([tuple(p) for p in q], outline=INK, width=4)
    d = ImageDraw.Draw(im)
    for g in st.add:
        for p0, p1 in group_arrows(D, g):
            arrow(d, p0, p1)
    for g in st.remove:
        for p0, p1 in group_arrows(D, g, out=True):
            arrow(d, p0, p1)
    if st.extra:
        st.extra(D, im, d)
    for ck in (st.check if isinstance(st.check, (list, tuple)) else [st.check] if st.check else []):
        draw_check(im, D, ck)
    chrome(im, d, st, num, size)
    new = list(state)
    if st.base is None:
        for g in st.add:
            new += [k for k in g.keys if k not in new]
        for g in st.remove:
            new = [k for k in new if k not in g.keys]
    return im, new


def chrome(im, d, st, num, size):
    """Number, parts box, caption, badge and frame."""
    lab = st.label or str(num)
    fnum = font(150, True)
    d.text((PANEL_PAD + 6, PANEL_PAD - 20), lab, font=fnum, fill=INK)
    nw = AD.text_size(d, lab, fnum)[0]
    if st.parts:
        pb = parts_box(st.parts)
        im.paste(pb, (PANEL_PAD + nw + 40, PANEL_PAD), pb)
    if st.text:
        f = font(56, True)
        tw, th = AD.text_size(d, st.text, f)
        d.rounded_rectangle([PANEL_PAD - 8, size[1] - PANEL_PAD - th - 30, PANEL_PAD + tw + 24, size[1] - PANEL_PAD + 2],
                            radius=16, fill=(255, 255, 255))
        d.text((PANEL_PAD + 8, size[1] - PANEL_PAD - th - 16), st.text, font=f, fill=INK)
    if st.badge:
        f = font(80, True)
        x, y = size[0] - PANEL_PAD - 230, PANEL_PAD
        d.rounded_rectangle([x, y, x + 210, y + 120], radius=24, fill=(255, 236, 160), outline=INK, width=5)
        text_c(d, (x + 105, y + 58), st.badge, f)
    d.rounded_rectangle([2, 2, size[0] - 3, size[1] - 3], radius=34, outline=(150, 150, 160), width=5)


# ---------------------------------------------------------------------------------------------------------------
# Check insets (round, like a magnifier) and their contents
# ---------------------------------------------------------------------------------------------------------------
def draw_check(im, D, ck):
    """ck: dict(img=PIL image (square), at=(fx, fy) centre as panel fractions, r=radius, src=3D point or None,
    text=short line, ok=True/False/None (tick, cross, or magnifier))."""
    d = ImageDraw.Draw(im)
    r = ck.get('r', 270)
    cx, cy = im.size[0] * ck['at'][0], im.size[1] * ck['at'][1]
    if ck.get('src') is not None:
        s = proj(D, [ck['src']])[0]
        v = s - np.array([cx, cy])
        e = np.array([cx, cy]) + v / np.linalg.norm(v) * r
        d.line([tuple(e), tuple(s)], fill=INK, width=6)
        d.ellipse([s[0] - 22, s[1] - 22, s[0] + 22, s[1] + 22], outline=INK, width=6)
    content = ck['img'].convert('RGB').resize((2 * r, 2 * r), Image.LANCZOS) if ck['img'].size != (2 * r, 2 * r) \
        else ck['img'].convert('RGB')
    mask = Image.new('L', (2 * r, 2 * r), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=255)
    d.ellipse([cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4], fill='white')
    im.paste(content, (int(cx - r), int(cy - r)), mask)
    d.ellipse([cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6], outline=INK, width=12)
    g = np.array([cx, cy]) + np.array([-0.72, -0.72]) * r
    ok = ck.get('ok', True)
    if ok is None:
        magnifier_glyph(d, g, 40)
    else:
        tick(d, g, 46, ok)
    if ck.get('text'):
        f = font(46, True)
        tw, th = AD.text_size(d, ck['text'], f)
        y = cy + r + 22
        d.rounded_rectangle([cx - tw / 2 - 16, y - 6, cx + tw / 2 + 16, y + th + 18], radius=14, fill='white',
                            outline=INK, width=3)
        text_c(d, (cx, y + th / 2 + 6), ck['text'], f)


def zoom(full, view=HEAD_VIEW, anchor=(0, 0, 0), scale=20.0, size=540, faded=(), lifts=None, extra=None, up=(0, 0, 1),
         tris=None, light=None):
    items = []
    for k in full:
        t = M[k] if (tris is None or k not in tris) else tris[k]
        items.append((k, mv(t, (lifts or {}).get(k, (0, 0, 0))), colour(k)))
    if light is None:
        light = LIGHT_BELOW if (view[2] > 0.3 and up[2] > 0.5) else LIGHT
    D = Drawing(items, view, up, (size, size), (size / 2 - 1, size / 2 - 1, size / 2 + 1, size / 2 + 1), ss=SS,
                scale=scale, anchor=anchor, light=light)
    fade(D, faded)
    im = D.image()
    if extra:
        extra(D, im, ImageDraw.Draw(im))
    return im


TOP = ((0, 0, -1), (0, 1, 0))         # straight down on the head, +y up the page


def hole_rings(D, d, pts, d_mm, col, width=6, dash=False):
    for p in pts:
        c = proj(D, [p])[0]
        r = d_mm / 2 * D.scale
        if not dash:
            d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], outline=col, width=width)
        else:
            for a in range(0, 360, 30):
                d.arc([c[0] - r, c[1] - r, c[0] + r, c[1] + r], a, a + 18, fill=col, width=width)


BOLTS_W = [(-26.0, -15.0), (-26.0, 3.0)]    # the stack bolts in W at fan travel 12 (CAR_BOLTS, cassette frame -12 y)


def hole_view(below, top, dy=0.0, ok=True, size=540, scale=None, centre=(-27.6, -6.0), hole_d=3.4, arrow_dir=None,
              which=None, faded=(), extra=None, tris=None):
    """Top-down at the stack's tab: `below` parts in place, `top` part shifted dy (mm, +y). Rings: the insert bores
    (dashed) and the top part's holes (solid), green when they are over each other, red when not."""
    scale = scale or size / 27.0
    lifts = {k: (0, dy, 0) for k in top}
    col = GREEN if ok else RED

    def ex(D, im, d):
        hole_rings(D, d, [(x, y, 20) for x, y in BOLTS_W], 3.0, col, width=5, dash=True)
        hole_rings(D, d, [(x, y + dy, 20) for x, y in (which or BOLTS_W)], hole_d, col, width=8)
        if arrow_dir is not None:                      # the way to push it: -y (down the page) for arrow_dir -1
            c = proj(D, [(-27.6, -6 + dy, 20)])[0]
            arrow(d, c + np.array([0, 90]) * arrow_dir, c - np.array([0, 90]) * arrow_dir, w=30, hw=80, hl=70)
        if extra:
            extra(D, im, d)
    return zoom(below + top, view=TOP[0], up=TOP[1], anchor=(centre[0], centre[1], 10), scale=scale, size=size,
                lifts=lifts, extra=ex, faded=faded, tris=tris)


POSTS_W = [(0.0, 0.0), (-19.5, 8.0)]       # the two column posts (COLUMNS)


def stop_view(below, top, post_keys, hole_d=3.4, size=540, push=True):
    """Top-down over the whole plate: the plate pushed to the stop (fan-folded end): both posts sit in the round ends
    of their slots (green rings), and the bolt holes are over the holes below (green rings)."""
    def ex(D, im, d):
        hole_rings(D, d, [(x, y, 20) for x, y in BOLTS_W], hole_d, GREEN, width=7)
        hole_rings(D, d, [(x, y, 20) for x, y in POSTS_W], 9.4, GREEN, width=8)
        if push:
            a, b = proj(D, [(-10.5, 6.5, 20), (-10.5, -7.5, 20)])
            arrow(d, a, b, w=26, hw=70, hl=60)
    return zoom(below + top + post_keys, view=TOP[0], up=TOP[1], anchor=(-12.5, -3.5, 10), scale=size / 37.0,
                size=size, extra=ex, faded=below)


def turned(keys, about=(-26.0, -6.0)):
    """The parts turned 180 deg about the vertical through `about` (the spacer or clamp put on the wrong way round)."""
    out = {}
    for k in keys:
        t = M[k].astype(float).copy()
        t[..., 0] = 2 * about[0] - t[..., 0]
        t[..., 1] = 2 * about[1] - t[..., 1]
        out[k] = t
    return out


def wide_marks(y=-15.0, z=20, label='wide'):
    """Orange bar over the wide (6.25) side of the spacer or clamp, from its outer edge to the bolt hole."""
    def ex(D, im, d):
        a, b = proj(D, [(-32.25, y, z), (-26, y, z)])
        d.line([tuple(a), tuple(b)], fill=ORANGE, width=9)
        for p in (a, b):
            d.ellipse([p[0] - 10, p[1] - 10, p[0] + 10, p[1] + 10], fill=ORANGE)
        text_c(d, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 52), label, font(50, True))
    return ex


def orientation_checks(part_keys, below, at_ok=(0.84, 0.30), at_bad=(0.84, 0.74), src=(-27.6, -6, 6.5), z=6.5):
    """Two insets: the right way round (wide side away from the rear post, a gap to it) and turned round (it hits
    the rear post's spacer, which shoves it and its holes sideways)."""
    def gap_ring(D, im, d):
        c = proj(D, [(-21.2, 5.2, z)])[0]
        d.ellipse([c[0] - 50, c[1] - 50, c[0] + 50, c[1] + 50], outline=RED, width=9)
    ok = dict(img=hole_view(below, part_keys, hole_d=4.0 if 'W:cas_spacer' in part_keys else 3.4,
                            centre=(-24.0, -1.5), extra=wide_marks(y=3.0, z=z)),
              at=at_ok, src=src, text='wide side out', ok=True)
    bad = dict(img=hole_view(below, part_keys, hole_d=4.0, ok=False, centre=(-24.0, -1.5), tris=turned(part_keys),
                             extra=gap_ring),
               at=at_bad, r=190, src=None, text='not turned round', ok=False)
    return [ok, bad]


# ---------------------------------------------------------------------------------------------------------------
# Custom drawings inside some steps
# ---------------------------------------------------------------------------------------------------------------
def paper_strip():
    x0, y0, y1, z0, z1 = -34.6, -6.0, 4.0, 8.5, 30.0
    q = np.array([[x0, y0, z0], [x0, y1, z0], [x0, y1, z1], [x0, y0, z1]], np.float32)
    return np.array([[q[0], q[1], q[2]], [q[0], q[2], q[3]]])


def tighten_marks(keys, top=True, cw=True, r=60):
    def ex(D, im, d):
        for k in keys:
            v = verts([k])
            z = v[:, 2].max() if top else v[:, 2].min()
            c = proj(D, [np.r_[v[:, :2].mean(0), z]])[0]
            rot_arrow(d, c + np.array([0, -10 if top else 10]), r, cw=cw)
    return ex


def combine(*fs):
    def ex(D, im, d):
        for f in fs:
            f(D, im, d)
    return ex


def push_arrow(p3, v3, side=0):
    def ex(D, im, d):
        a, b = proj(D, [np.asarray(p3) + np.asarray(v3), p3])
        u = (b - a) / np.linalg.norm(b - a)
        n = np.array([-u[1], u[0]]) * side
        if np.linalg.norm(b - a) < 130:
            a = b - u * 130
        arrow(d, a + n, b + n, w=28, hw=80)
    return ex


def slide_arrow(p3, v3, side=0):
    def ex(D, im, d):
        a, b = proj(D, [np.asarray(p3) - np.asarray(v3), np.asarray(p3) + np.asarray(v3)])
        u = (b - a) / np.linalg.norm(b - a)
        n = np.array([-u[1], u[0]]) * side
        double_arrow(d, a + n, b + n, w=24, hw=66)
    return ex


def fan_arcs(D, im, d):
    """Run the servo: a double arc round the pivot at the blade tips."""
    rr, z = 78.0, 20.0
    angs = np.radians(np.linspace(-58, 2, 60))
    pts = proj(D, [(rr * math.cos(a), rr * math.sin(a), z) for a in angs])
    body = [tuple(p) for p in pts[5:-5]]
    d.line(body, fill=INK, width=32, joint='curve')
    d.line(body, fill=ORANGE, width=20, joint='curve')
    for tip, back in ((pts[0], pts[6]), (pts[-1], pts[-7])):
        u = (tip - back) / np.linalg.norm(tip - back)
        n = np.array([-u[1], u[0]])
        b = tip - u * 72
        d.polygon([tuple(tip), tuple(b + n * 40), tuple(b - n * 40)], fill=ORANGE, outline=INK, width=5)


def clock_glyph(xy, r=60):
    def ex(D, im, d):
        c = np.array(xy) * np.array(im.size)
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill='white', outline=INK, width=8)
        d.line([tuple(c), tuple(c + np.array([0, -r * 0.7]))], fill=INK, width=8)
        d.line([tuple(c), tuple(c + np.array([r * 0.5, 0]))], fill=INK, width=8)
        text_c(d, (c[0], c[1] + r + 40), '24 h', font(48, True))
    return ex


def turn_over_glyph(xy, r=80):
    def ex(D, im, d):
        c = np.array(xy) * np.array(im.size)
        rot_arrow(d, c, r, cw=True, a0=160, sweep=220, w=18)
    return ex


def servo_angle_glyph(xy, deg_text='47'):
    def ex(D, im, d):
        c = np.array(xy) * np.array(im.size)
        r = 90
        d.pieslice([c[0] - r, c[1] - r, c[0] + r, c[1] + r], 180, 227, fill=(255, 220, 170), outline=INK, width=4)
        d.arc([c[0] - r, c[1] - r, c[0] + r, c[1] + r], 180, 360, fill=INK, width=5)
        a = math.radians(227)
        d.line([tuple(c), tuple(c + r * np.array([math.cos(a), math.sin(a)]))], fill=ORANGE, width=14)
        d.ellipse([c[0] - 12, c[1] - 12, c[0] + 12, c[1] + 12], fill=INK)
        text_c(d, (c[0], c[1] + 50), deg_text + '°', font(64, True))
    return ex


def angle_marks(pivot, a_from, a_to, rr, z, label):
    """An angle arc in the shim inset (top view): from a_from to a_to degrees round pivot."""
    def ex(D, im, d):
        angs = np.radians(np.linspace(a_from, a_to, 30))
        pts = proj(D, [(pivot[0] + rr * math.cos(a), pivot[1] + rr * math.sin(a), z) for a in angs])
        d.line([tuple(p) for p in pts], fill=ORANGE, width=10)
        for a in (a_from, a_to):
            p0, p1 = proj(D, [(pivot[0], pivot[1], z), (pivot[0] + (rr + 4) * math.cos(math.radians(a)),
                                                         pivot[1] + (rr + 4) * math.sin(math.radians(a)), z)])
            d.line([tuple(p0), tuple(p1)], fill=INK, width=5)
        m = pts[len(pts) // 2]
        c0 = proj(D, [(pivot[0], pivot[1], z)])[0]
        u = (m - c0) / np.linalg.norm(m - c0)
        p = m + u * 60
        cc = np.array(im.size, float) / 2
        if np.linalg.norm(p - cc) > 0.34 * im.size[0]:
            p = m - u * 70
        p = np.clip(p, 80, im.size[0] - 80)
        text_c(d, tuple(p), label, font(56, True))
    return ex


# ---------------------------------------------------------------------------------------------------------------
# Flat drawings (prep work and checks that have no CAD part to show)
# ---------------------------------------------------------------------------------------------------------------
STEEL_RGB, STEEL_DARK, ALU_RGB = (128, 130, 140), (80, 82, 92), (190, 194, 204)


def dim(d, p0, p1, text, side=1, off=40, f=None):
    """A dimension line beside p0-p1 (px), offset `off` to `side`, with end ticks and the text at its middle."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    u = (p1 - p0) / np.linalg.norm(p1 - p0)
    n = np.array([-u[1], u[0]]) * side
    a, b = p0 + n * off, p1 + n * off
    for p, q in ((p0, a), (p1, b)):
        d.line([tuple(p + n * 6), tuple(q + n * 12)], fill=INK, width=3)
    d.line([tuple(a), tuple(b)], fill=INK, width=4)
    for p, v in ((a, u), (b, -u)):
        d.polygon([tuple(p), tuple(p + v * 24 + n * 9), tuple(p + v * 24 - n * 9)], fill=INK)
    f = f or font(48, True)
    tw, th = AD.text_size(d, text, f)
    m = (a + b) / 2 + n * (tw / 2 + 26 if abs(u[1]) > 0.5 else th / 2 + 18)
    text_c(d, tuple(m), text, f)


def cap_screw_2d(d, cx, ytop, s, head_d, head_h, shank_d=2.0, L=5.0, col=STEEL_RGB):
    """An M2 cap screw side-on, head up, s px/mm."""
    d.rectangle([cx - shank_d / 2 * s, ytop + head_h * s - 2, cx + shank_d / 2 * s, ytop + (head_h + L) * s],
                fill=col, outline=INK, width=4)
    for y in np.arange(ytop + (head_h + 0.5) * s, ytop + (head_h + L) * s, 0.4 * s):
        d.line([(cx - shank_d / 2 * s, y), (cx + shank_d / 2 * s, y - 0.2 * s)], fill=STEEL_DARK, width=2)
    d.rounded_rectangle([cx - head_d / 2 * s, ytop, cx + head_d / 2 * s, ytop + head_h * s], radius=0.25 * s,
                        fill=col, outline=INK, width=4)


def csk_screw_2d(d, x0, cy, s, L, cut=0.0, chamfer=False, burr=False):
    """An M3 countersunk screw lying head-left, s px/mm, L long from the head's top. `cut`: the last mm hatched red
    (to grind off); chamfer: a 0.3 x 45 deg tip; burr: a flared tip."""
    hh, r, R = 1.65, 1.45, 2.8
    x1 = x0 + L * s
    d.polygon([(x0, cy - R * s), (x0 + hh * s, cy - r * s), (x0 + hh * s, cy + r * s), (x0, cy + R * s)],
              fill=STEEL_RGB, outline=INK, width=4)
    c = 0.3 * s if chamfer else 0
    d.polygon([(x0 + hh * s, cy - r * s), (x1 - c, cy - r * s), (x1, cy - r * s + c), (x1, cy + r * s - c),
               (x1 - c, cy + r * s), (x0 + hh * s, cy + r * s)], fill=STEEL_RGB, outline=INK, width=4)
    for x in np.arange(x0 + (hh + 0.6) * s, x1 - 0.3 * s, 0.5 * s):
        d.line([(x, cy - r * s), (x - 0.25 * s, cy + r * s)], fill=STEEL_DARK, width=2)
    if burr:
        for sg in (1, -1):
            d.polygon([(x1 - 0.15 * s, cy + sg * r * s), (x1 + 0.12 * s, cy + sg * (r + 0.3) * s),
                       (x1 + 0.08 * s, cy + sg * (r - 0.4) * s)], fill=STEEL_DARK, outline=INK, width=3)
    if cut:
        xc = x1 - cut * s
        d.rectangle([xc, cy - (r + 0.25) * s, x1 + 6, cy + (r + 0.25) * s], outline=RED, width=7)
        for x in np.arange(xc, x1, 0.22 * s):
            d.line([(x, cy - r * s), (min(x + 0.3 * s, x1), cy + r * s)], fill=RED, width=3)


def paste_icon(im, ic, c):
    im.paste(ic, (int(c[0] - ic.size[0] / 2), int(c[1] - ic.size[1] / 2)), ic)


def slot_check_img(size=540, ok=True):
    """Top-down: the filed head (Ø3.2) inside a cut 3.5 slot."""
    im = Image.new('RGB', (size, size), (255, 255, 255))
    d = ImageDraw.Draw(im)
    s = size / 7.0
    c = size / 2
    w = 3.5 / 2 * s
    d.rectangle([0, 0, size, size], fill=ALU_RGB)
    d.rounded_rectangle([c - w, -size, c + w, c + w], radius=w, fill=(255, 255, 255), outline=INK, width=5)
    hr = (3.2 if ok else 3.8) / 2 * s
    d.ellipse([c - hr, c - hr, c + hr, c + hr], fill=STEEL_RGB, outline=INK, width=5)
    hx = 0.75 * s                                         # the hex socket
    d.regular_polygon((c, c, hx), 6, fill=STEEL_DARK, outline=INK)
    return im


def follower_prep_drawing(im, d):
    W, H = im.size
    s = 70.0
    # 1: drill the T2 pilot 2.0 by hand, square to the blade (a section through the blade's follower end)
    x0, y0 = W * 0.04, H * 0.76
    sd = 40.0
    bw, bt, hole = 380, 2.0 * sd, 2.0 * sd
    hc = x0 + bw / 2
    d.rectangle([x0, y0, hc - hole / 2, y0 + bt], fill=ALU_RGB, outline=INK, width=4)
    d.rectangle([hc + hole / 2, y0, x0 + bw, y0 + bt], fill=ALU_RGB, outline=INK, width=4)
    yb0, yb1 = y0 - 250, y0 - 30                           # the 2.0 bit, square above the hole
    d.rectangle([hc - hole / 2, yb0, hc + hole / 2, yb1 - 30], fill=(170, 170, 180), outline=INK, width=4)
    d.polygon([(hc - hole / 2, yb1 - 30), (hc + hole / 2, yb1 - 30), (hc, yb1)], fill=(170, 170, 180), outline=INK,
              width=4)
    for y in np.arange(yb0 + 16, yb1 - 40, 28):
        d.line([(hc - hole / 2, y), (hc + hole / 2, y + 16)], fill=INK, width=3)
    text_c(d, (hc - hole / 2 - 60, yb0 + 70), 'Ø2.0', font(48, True))
    arrow(d, (hc + hole / 2 + 60, yb0), (hc + hole / 2 + 60, yb1), w=22, hw=60, hl=50)
    q = (hc + hole / 2, y0)                               # a right-angle mark: square to the blade
    d.line([(q[0] + 50, q[1]), (q[0] + 50, q[1] - 50), (q[0], q[1] - 50)], fill=GREEN, width=6)
    text_c(d, (q[0] + 150, q[1] - 40), '90°', font(48, True), fill=GREEN)
    # 2: the head, before -> after (filed in a drill against a file)
    yt = H * 0.26
    xb, xa = W * 0.36, W * 0.56
    cap_screw_2d(d, xb, yt, s, 3.8, 2.0)
    cap_screw_2d(d, xa, yt, s, 3.2, 1.6)
    dim(d, (xb - 1.9 * s, yt), (xb + 1.9 * s, yt), 'Ø3.8', side=-1, off=30)
    dim(d, (xb - 1.9 * s, yt), (xb - 1.9 * s, yt + 2.0 * s), '2.0', side=1, off=40)
    dim(d, (xa - 1.6 * s, yt), (xa + 1.6 * s, yt), 'Ø3.0–3.4', side=-1, off=30)
    dim(d, (xa + 1.6 * s, yt), (xa + 1.6 * s, yt + 1.6 * s), '1.6', side=-1, off=40)
    ya = yt + 1.0 * s
    arrow(d, (xb + 2.4 * s, ya + 120), (xa - 2.4 * s, ya + 120), w=26, hw=70, hl=60)
    paste_icon(im, consumable_icon('file', 1.3), ((xb + xa) / 2, ya + 330))
    tick(d, (xb, yt + 7.7 * s), 40, ok=False)
    tick(d, (xa, yt + 7.3 * s), 40, ok=True)
    # 3: check: it drops through a cut 3.5 slot
    draw_check(im, None, dict(img=slot_check_img(), at=(0.85, 0.42), r=250, src=None,
                              text='drops through a 3.5 slot', ok=True))


def grind_drawing(im, d):
    W, H = im.size
    s = 40.0
    x0 = W * 0.36
    yb, ya = H * 0.36, H * 0.70
    csk_screw_2d(d, x0, yb, s, 20.0, cut=1.0)
    csk_screw_2d(d, x0, ya, s, 19.0, chamfer=True)
    dim(d, (x0, yb - 2.8 * s), (x0 + 20 * s, yb - 2.8 * s), '20', side=-1, off=34)
    dim(d, (x0, ya + 2.8 * s), (x0 + 19 * s, ya + 2.8 * s), '19', side=1, off=34)
    text_c(d, (x0 + 17.6 * s, yb + 2.9 * s), 'grind 1.0 off', font(44, True), fill=RED)
    arrow(d, (x0 + 21.6 * s, yb + 40), (x0 + 20.6 * s, ya - 40), w=24, hw=64, hl=56)
    # tip detail: a chamfer, then a nut run on and off
    big = Image.new('RGB', (540, 540), (255, 255, 255))
    bd = ImageDraw.Draw(big)
    csk_screw_2d(bd, -770, 270, 150.0, 7.4, chamfer=True)
    nut = PARTS['nut'][0]()
    nut = nut.resize((int(nut.size[0] * 1.6), int(nut.size[1] * 1.6)), Image.LANCZOS)
    big.paste(nut, (400 - nut.size[0] // 2, 120 - nut.size[1] // 2), nut)
    rot_arrow(bd, (300, 300), 170, cw=True, w=14, a0=300, sweep=200)
    draw_check(im, None, dict(img=big, at=(0.84, 0.50), r=250, src=None, text='chamfer; nut on and off', ok=True))


def tip_drawing(im, d):
    """Reference: a burred ground tip (catches) vs a chamfered one."""
    for at, burr, ok in (((0.30, 0.45)), True, False), ((0.62, 0.45), False, True):
        big = Image.new('RGB', (480, 480), (255, 255, 255))
        bd = ImageDraw.Draw(big)
        csk_screw_2d(bd, -820, 240, 130.0, 8.2, chamfer=not burr, burr=burr)
        draw_check(im, None, dict(img=big, at=at, r=230, src=None, text='flared: catches' if burr else 'chamfered',
                                  ok=ok))
    paste_icon(im, consumable_icon('file'), (im.size[0] * 0.46, im.size[1] * 0.45))
    paste_icon(im, PARTS['nut'][0](), (im.size[0] * 0.80, im.size[1] * 0.40))
    text_c(d, (im.size[0] * 0.80, im.size[1] * 0.58), 'run a nut\non and off', font(46, True))


# ---------------------------------------------------------------------------------------------------------------
# The manual
# ---------------------------------------------------------------------------------------------------------------
def blade_keys(n):
    return ['W:blade_' + n, 'W:fol_screw_' + n, 'W:fol_sleeve_' + n]


def head_steps():
    """README steps 3-7 (the head stack), camera 'head', and the block (step 2), camera 'block'."""
    UP = (0, 0, 1)
    z = lambda h: (0, 0, h)  # noqa: E731
    shim_out = []
    for k in ('W:shim_leading', 'W:shim_middle'):
        c = M[k].reshape(-1, 3)[:, :2].mean(0)
        u = c / np.linalg.norm(c)
        shim_out.append(G([k], (34 * u[0], 34 * u[1], 0), side=1))
    def plate_check(top, below, posts):
        return dict(img=stop_view(below, [top], posts), at=(0.83, 0.33), r=290, src=(-12, -4, 10),
                    text='to the stop, holes over holes', ok=True)

    def push_lifted(zt):                                   # push the plate (as drawn, lifted) toward the fold stop
        return push_arrow((-2, -16, zt), (0, 16, 0), side=0)
    blade_check = lambda n, cam_k: dict(  # noqa: E731
        img=zoom([cam_k, 'W:fol_sleeve_' + n, 'W:fol_screw_' + n], view=TOP[0], up=TOP[1],
                 anchor=tuple(verts(['W:fol_sleeve_' + n]).mean(0)), scale=26, faded=[]),
        at=(0.84, 0.30), src=tuple(verts(['W:fol_sleeve_' + n]).mean(0)), text='follower in the slot', ok=True)
    P = []
    # --- the block (README step 2)
    P.append(Step('block', 'inserts: hot iron', base=[], add=[
        G(['W:sector'], z(0), arrows=None), G(['W:arm_insert_0', 'W:arm_insert_1'], z(16), arrows='each', side=-1),
        G(['W:arm_insert_tt'], (0, 14, 0), side=1)], parts=[('sector', 1), ('insert', 3)], tag='blk',
        scale=CAMS['block']['scale'] * 1.5, anchor=tuple(verts(['W:sector']).mean(0)), at=(0.5, 0.66)))
    P.append(Step('block', 'arm into the block', base=['W:sector', 'W:arm_insert_0', 'W:arm_insert_1', 'W:arm_insert_tt'],
                  add=[G(['W:block'], z(30), side=-1)], parts=[('block', 1)]))
    P.append(Step('block', '', base=['W:sector', 'W:arm_insert_tt', 'W:block'],
                  add=[G(['W:m3x10_0', 'W:m3x10_1'], z(30), arrows='each', side=-1)], parts=[('m3x10', 2)]))
    P.append(Step('block', 'fan servo into its pocket', base=['W:sector', 'W:arm_insert_tt', 'W:block', 'W:m3x10_0',
                                                              'W:m3x10_1'],
                  add=[G(['W:spread_servo'], z(34), side=-1)], parts=[('servo', 1)]))
    P.append(Step('block', '', base=['W:sector', 'W:arm_insert_tt', 'W:block', 'W:m3x10_0', 'W:m3x10_1',
                                     'W:spread_servo'],
                  add=[G(['W:m2x8_0', 'W:m2x8_1'], z(24), arrows='each', side=-1)], parts=[('m2x8', 2)]))
    # --- the head stack (README steps 3-4)
    back_check = dict(img=zoom(['W:block', 'W:col_screw_0', 'W:col_screw_1'], view=(0.08, -0.12, 1.0), up=(0, 1, 0),
                               anchor=(-12, 4, -22), scale=11, faded=['W:block']),
                      at=(0.80, 0.62), src=(-9.75, 4, -22), text='heads 14 deep', ok=None)
    P.append(Step('head', 'up from the back', add=[G(['W:col_screw_0', 'W:col_screw_1'], z(-36), arrows='each',
                                                       side=1)],
                  parts=[('m3x30', 2)], check=back_check, tag='head0'))
    P.append(Step('head', 'rear post, foot down', add=[G(['W:rear_spacer'], z(30), side=-1)], parts=[('sp2155', 1)],
                  check=dict(img=zoom(['W:rear_spacer', 'W:block'], anchor=(-19.5, 8, -1), scale=24, faded=['W:block']),
                             at=(0.82, 0.32), src=(-19.5, 8, -1.5), text='foot down', ok=True)))
    P.append(Step('head', 'pivot post, foot down', add=[G(['W:pivot_spacer_0'], z(24), side=1)], parts=[('sp345', 1)]))
    P.append(Step('head', 'down over both posts', add=[G(['W:cam_leading'], z(34), side=-1)], parts=[('cam0', 1)],
                  check=dict(img=zoom(['W:cam_leading', 'W:rear_spacer', 'W:pivot_spacer_0'], view=TOP[0], up=TOP[1],
                                      anchor=(-10, 3, 0), scale=17, extra=lambda D, im, d: [
                                          double_arrow(d, *proj(D, [(-19.5, 2 - 10, 2), (-19.5, 2 + 6, 2)]), w=20,
                                                       hw=56, hl=50)]),
                             at=(0.84, 0.30), src=(-19.5, 2, 1.5), text='slides freely', ok=True)))
    P.append(Step('head', '', add=[G(['W:washer_0'], z(12), side=1), G(['W:tube_0'], z(22), side=-1)],
                  parts=[('washer', 1), ('tube', 1)]))
    P.append(Step('head', 'follower into the slot', add=[G(blade_keys('leading'), z(18), side=-1, gap=90,
                                                           ref=(-8, 8, 3))],
                  parts=[('bl_leading', 1)], check=blade_check('leading', 'W:cam_leading')))
    P.append(Step('head', '', add=[G(['W:washer_1'], z(14), side=1)], parts=[('washer', 1)]))
    sh_lead = M['W:shim_leading'].reshape(-1, 3).mean(0)
    sh_ang = math.degrees(math.atan2(sh_lead[1], sh_lead[0]))     # its handle; square to the blade is 30 deg back
    P.append(Step('head', 'turned 30°', add=[G(['W:shim_leading'], z(16), side=-1)], parts=[('shim', 1)],
                  check=dict(img=zoom(['W:blade_leading', 'W:shim_leading', 'W:fol_sleeve_middle'], view=TOP[0],
                                      up=TOP[1], anchor=(0, 0, 5), scale=12, faded=['W:blade_leading'],
                                      extra=angle_marks((0, 0), sh_ang + 30, sh_ang, 15, 6, '30°')),
                             at=(0.84, 0.30), src=tuple(sh_lead), text='clear of the follower', ok=True)))
    P.append(Step('head', '', add=[G(['W:pivot_spacer_1'], z(16), side=1)], parts=[('sp39', 1)]))
    P.append(Step('part', 'inserts: hot iron', base=[], add=[
        G(['W:cas_spacer'], z(0), arrows=None), G(['W:cas_insert_0', 'W:cas_insert_1'], z(9), arrows='each', side=1)],
        parts=[('cas_spacer', 1), ('insert', 2)], persist=False))
    P.append(Step('head', 'wide side out, holes over holes', add=[G(['W:cas_spacer', 'W:cas_insert_0',
                                                                       'W:cas_insert_1'], z(30), side=-1)],
                  parts=[('cas_spacer_ins', 1)],
                  check=orientation_checks(['W:cas_spacer', 'W:cas_insert_0', 'W:cas_insert_1'],
                                           ['W:cam_leading', 'W:rear_spacer'])))
    P.append(Step('head', 'on, then push to the stop', add=[G(['W:cam_middle'], z(34), side=1)],
                  parts=[('cam1', 1)], extra=push_lifted(8.5 + 34),
                  check=plate_check('W:cam_middle', ['W:cam_leading', 'W:cas_spacer', 'W:cas_insert_0',
                                                     'W:cas_insert_1'], ['W:rear_spacer', 'W:col_screw_0'])))
    P.append(Step('head', '', add=[G(['W:washer_2'], z(12), side=1), G(['W:tube_1'], z(22), side=-1)],
                  parts=[('washer', 1), ('tube', 1)]))
    P.append(Step('head', 'follower into the slot', add=[G(blade_keys('middle'), z(18), side=-1, gap=90,
                                                           ref=(-9, 5, 10))],
                  parts=[('bl_middle', 1)], check=blade_check('middle', 'W:cam_middle')))
    P.append(Step('head', '', add=[G(['W:washer_3'], z(14), side=1)], parts=[('washer', 1)]))
    P.append(Step('head', 'teeth toward the servo', add=[G(['W:rack'], z(30), side=-1)], parts=[('rack', 1)],
                  check=dict(img=hole_view(['W:cam_middle', 'W:spread_servo', 'W:pinion16'], ['W:rack'], hole_d=3.4,
                                           size=540, scale=12, centre=(-34, -6), faded=['W:pinion16']),
                             at=(0.84, 0.30), src=(-34.5, -6, 13.5), text='teeth to the servo', ok=True)))
    P.append(Step('head', 'square to the blade', add=[G(['W:shim_middle'], z(16), side=-1)], parts=[('shim', 1)]))
    P.append(Step('head', '', add=[G(['W:pivot_spacer_2'], z(16), side=1)], parts=[('sp39', 1)]))
    P.append(Step('head', 'on, then push to the stop', add=[G(['W:cam_lower'], z(34), side=1)],
                  parts=[('cam2', 1)], extra=push_lifted(15.5 + 34),
                  check=plate_check('W:cam_lower', ['W:cam_middle', 'W:rack', 'W:cas_spacer', 'W:cas_insert_0',
                                                    'W:cas_insert_1'], ['W:rear_spacer', 'W:col_screw_0'])))
    P.append(Step('head', '', add=[G(['W:washer_4'], z(12), side=1), G(['W:tube_2'], z(22), side=-1)],
                  parts=[('washer', 1), ('tube', 1)]))
    P.append(Step('head', 'follower into the slot', add=[G(blade_keys('lower'), z(18), side=-1, gap=90,
                                                           ref=(-10, 2, 17))],
                  parts=[('bl_lower', 1)], check=blade_check('lower', 'W:cam_lower')))
    P.append(Step('head', '', add=[G(['W:washer_5'], z(14), side=1)], parts=[('washer', 1)]))
    P.append(Step('head', '', add=[G(['W:top_spacer'], z(14), side=1)], parts=[('sp10', 1)]))

    def servo_dial(D, im, d):                              # the 47 deg dial, on a leader from the servo's spline
        c = proj(D, [(-42, 0, 11)])[0]
        g = np.array([im.size[0] * 0.50, im.size[1] * 0.20])
        d.line([tuple(c), tuple(g + np.array([0, 20]))], fill=INK, width=5)
        d.ellipse([c[0] - 20, c[1] - 20, c[0] + 20, c[1] + 20], outline=INK, width=6)
        d.ellipse([g[0] - 110, g[1] - 110, g[0] + 110, g[1] + 130], fill=(255, 255, 255), outline=INK, width=4)
        servo_angle_glyph((g[0] / im.size[0], (g[1] + 10) / im.size[1]))(D, im, d)
        tx = g[0] + 330
        paste_icon(im, consumable_icon('tester', 1.2), (tx, g[1]))
        arrow(d, (tx - 100, g[1]), (g[0] + 120, g[1]), w=18, hw=50, hl=40)
    P.append(Step('head', 'countersinks up, wide side out', add=[G(['W:cas_clamp'], z(30), side=-1)],
                  parts=[('clamp', 1)],
                  check=orientation_checks(['W:cas_clamp'], ['W:cam_lower', 'W:rear_spacer'], src=(-27.6, -6, 18.5),
                                           z=18.5)))
    # --- README step 6 before step 5: the 16T, then the stack bolts
    P.append(Step('head', 'servo folded (47), 16T on', add=[G(['W:pinion16'], z(30), side=-1)],
                  parts=[('pinion16', 1), ('tester', 0)], extra=servo_dial))
    P.append(Step('head', 'both in, loose', add=[G(['W:car_bolt_0', 'W:car_bolt_1'], z(20), arrows='each', side=1)],
                  parts=[('m3x20', 2), ('loc243', 0)],
                  check=dict(img=hole_view(['W:cas_clamp'], [], hole_d=3.4), at=(0.84, 0.30), src=(-26, 3, 18.5),
                             text='drop through, no force', ok=True)))
    def strip_top(D, im, d):
        a, b = proj(D, [(-34.3, -7.5, 20), (-34.3, 5.5, 20)])
        d.rectangle([a[0] - 9, b[1], a[0] + 9, a[1]], fill=(252, 252, 240), outline=INK, width=4)
    P.append(Step('head', 'paper between rack and 16T', items=[('paper', paper_strip(), AD.PAPER, False)],
                  parts=[('strip', 1)], extra=push_arrow((-34.6, -1, 33), (0, 0, 22), side=0),
                  check=dict(img=zoom(['W:pinion16', 'W:rack', 'W:cam_middle'], view=TOP[0], up=TOP[1],
                                      anchor=(-36, -2, 10), scale=24, faded=['W:cam_middle'], extra=strip_top),
                             at=(0.84, 0.33), src=(-34.4, -1, 13.5), text='paper in the teeth', ok=True)))
    P.append(Step('head', 'push the rack to the 16T', items=[('paper', paper_strip(), AD.PAPER, False)],
                  keep=['W:rack'], extra=push_arrow((-31, -6, 11), (16, 0, 0), side=0)))
    P.append(Step('head', 'tighten both, gently', items=[('paper', paper_strip(), AD.PAPER, False)],
                  keep=['W:car_bolt_0', 'W:car_bolt_1'], extra=tighten_marks(['W:car_bolt_0', 'W:car_bolt_1'])))
    P.append(Step('head', 'paper out', items=[('paper', mv(paper_strip(), (0, 0, 22)),
                                                                             AD.PAPER, False)],
                  extra=push_arrow((-34.6, -1, 40), (0, 0, -14), side=0)))
    P.append(Step('head', 'shims out', remove=shim_out))
    P.append(Step('cap', 'the day before: nuts in, epoxy', base=[], add=[G(['W:cap'], z(0), arrows=None),
                                                                         G(['W:col_nut_0', 'W:col_nut_1'], z(-16),
                                                                           arrows='each', side=1)],
                  parts=[('cap', 1), ('nut', 2), ('epoxy', 0)], extra=clock_glyph((0.86, 0.30)), persist=False,
                  tag='cap_prep'))
    P.append(Step('head', 'cap on (nuts set the day before)', add=[G(['W:cap', 'W:col_nut_0', 'W:col_nut_1'], z(20),
                                                                     side=-1)]))
    P.append(Step('below', 'from the back: long 2.0 key', keep=['W:col_screw_0', 'W:col_screw_1'],
                  extra=tighten_marks(['W:col_screw_0', 'W:col_screw_1'], top=False, r=70),
                  check=dict(img=zoom(HEAD_ALL, view=HEAD_VIEW, anchor=(20, -14, 8), scale=6.5,
                                      faded=[k for k in HEAD_ALL if not k.startswith('W:blade')]),
                             at=(0.84, 0.32), src=None, text='every blade still swings', ok=True)))
    P.append(Step('head', 'run the fan servo', keep=HEAD_ALL, extra=fan_arcs))
    return P


def prep_steps(cap_step):
    """Before you start: the cap's nuts (24 h cure), the follower screws' heads, the stack bolts' length."""
    return [cap_step,
            Step('fol', 'drill the pilot 2.0, file the head', parts=[('m2x5', 3), ('drill20', 0), ('file', 0)],
                 badge='3x', drawn=follower_prep_drawing),
            Step('fol', 'grind 1.0 off, chamfer the tip', parts=[('m3x20', 2), ('file', 0)], badge='2x',
                 drawn=grind_drawing)]


def c_shim(tris, centre, pull=(1.0, -1.0), half=1.2):
    """The paper shim as a C: drop the triangles in a slot from the screw out along the pull direction."""
    u = np.asarray(pull, float) / np.linalg.norm(pull)
    c = tris.reshape(-1, 3, 3).mean(1)[:, :2] - np.asarray(centre)
    along = c @ u
    across = np.abs(c @ np.array([-u[1], u[0]]))
    return tris[~((along > 0) & (across < half))]


def follower_steps():
    """README step 1: a follower into each blade (x3), camera 'fol' (from under the blade)."""
    clip = AD.clip_x(M['B:blade'], AD.BLADE_CUT)
    M['B:blade_cut'] = clip
    sl = M['B:sleeve'].reshape(-1, 3).mean(0)
    return [
        Step('fol', 'sleeve onto the screw, greased', base=[], add=[G(['B:screw'], (0, 0, -20), arrows=None),
                                                                   G(['B:sleeve'], (0, 0, -9), arrows=None)],
             parts=[('m2x5', 1), ('sleeve', 1), ('grease', 0)], badge='3x', persist=False, scale=52, anchor=tuple(sl + [0, 0, -15]),
             at=(0.5, 0.50),
             extra=push_arrow(tuple(sl + np.array([0, 0, -19])), (0, 0, 9), side=260)),
        Step('fol', 'up into the blade, paper between', base=[], add=[
            G(['B:blade_cut'], (0, 0, 0), arrows=None), G(['B:paper'], (0, 0, -3), arrows=None),
            G(['B:screw', 'B:sleeve'], (0, 0, -20), side=1)],
            parts=[('blade', 1), ('pshim', 1)], badge='3x', persist=False),
        Step('fol', 'Loctite 638, cure, paper out', base=['B:blade_cut'], add=[
            G(['B:screw', 'B:sleeve'], (0, 0, 0), arrows=None)], remove=[G(['B:paper'], (16, -16, -2), side=1)],
            parts=[('loc638', 0)], badge='3x', persist=False,
            check=dict(img=zoom(['B:blade_cut', 'B:screw', 'B:sleeve'], view=CAMS['fol']['view'], anchor=tuple(sl),
                                scale=40, faded=['B:blade_cut', 'B:screw'],
                                extra=lambda D, im, d: rot_arrow(d, proj(D, [sl])[0], 120, w=16)),
                       at=(0.80, 0.45), src=tuple(sl), text='sleeve spins', ok=True)),
    ]


# ---------------------------------------------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------------------------------------------
MARGIN, FOOT = 60, 150


def panel_sizes(n):
    h = (PAGE[1] - 2 * MARGIN - FOOT - (n - 1) * 40) // n
    return (PAGE[0] - 2 * MARGIN, h)


def page_canvas(num, title=None):
    im = Image.new('RGB', PAGE, (255, 255, 255))
    d = ImageDraw.Draw(im)
    f = font(90, True)
    tw = AD.text_size(d, str(num), f)[0]
    d.text((PAGE[0] - MARGIN - tw - 10, PAGE[1] - FOOT + 10), str(num), font=f, fill=INK)
    d.text((MARGIN, PAGE[1] - FOOT + 40), 'Wing fan head (right wing; the left is the mirror)', font=font(36),
           fill=(140, 140, 150))
    return im


def save(im, name):
    os.makedirs(OUT, exist_ok=True)
    fn = os.path.join(OUT, name)
    im.save(fn, dpi=(300, 300))
    print(fn, flush=True)
    return fn


def inventory_page(num):
    """Everything the fan head takes, with counts; screws at 1:1."""
    global ICON_K
    ICON_K = 1.4
    im = page_canvas(num)
    d = ImageDraw.Draw(im)
    d.text((MARGIN, MARGIN), 'What you need', font=font(110, True), fill=INK)
    groups = [
        [('block', 1), ('sector', 1), ('servo', 1), ('pinion16', 1), ('cap', 1)],
        [('cam0', 1), ('cam1', 1), ('cam2', 1), ('rack', 1), ('cas_spacer', 1), ('clamp', 1)],
        [('blade_leading', 1), ('blade_middle', 1), ('blade_lower', 1), ('sleeve', 3), ('pshim', 1), ('strip', 1)],
        [('sp2155', 1), ('sp345', 1), ('sp39', 2), ('sp10', 1), ('washer', 6), ('tube', 3), ('shim', 2),
         ('insert', 5), ('nut', 2)],
    ]
    y = MARGIN + 170
    for g in groups:
        pb = parts_box(g, maxw=PAGE[0] - 2 * MARGIN - 80)
        im.paste(pb, (MARGIN, y), pb)
        y += pb.size[1] + 40
    pb = parts_box([('m3x30', 2), ('m3x20', 2), ('m3x10', 2), ('m2x8', 2), ('m2x5', 3)])
    im.paste(pb, (MARGIN, y), pb)
    x2 = MARGIN + pb.size[0] + 60
    cb = parts_box([('grease', 0), ('loc638', 0), ('loc243', 0), ('epoxy', 0), ('file', 0), ('drill20', 0),
                    ('tester', 0)], maxw=PAGE[0] - x2 - MARGIN - 60)
    im.paste(cb, (x2, y), cb)
    f = font(44, True)
    for i, t in enumerate(['screws: true size on A4 at 100 %', 'M3 x 20: ground to 19 in step 3']):
        d.text((x2, y + cb.size[1] + 40 + i * 62), t, font=f, fill=INK)
    ICON_K = 1.0
    return save(im, 'page_%02d.png' % num)


def steps_page(num, steps, numbers, states, title=None):
    n = len(steps)
    size = panel_sizes(max(n, 2))
    im = page_canvas(num)
    y = MARGIN
    if title:
        d = ImageDraw.Draw(im)
        d.text((MARGIN, MARGIN - 10), title, font=font(84, True), fill=INK)
        y += 110
        size = (size[0], size[1] - 110 // n)
    for st, k in zip(steps, numbers):
        st_state = states.get(st.cam, [])
        pim, new = draw_step(st, k, size, st_state)
        if st.persist:
            states[st.cam] = new
        im.paste(pim, (MARGIN, y))
        y += size[1] + 40
    return save(im, 'page_%02d.png' % num)


REF_BG = (255, 246, 214)


def ref_canvas(num, title):
    """A check page: tinted, with a banner saying nothing new goes on here."""
    im = page_canvas(num)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, PAGE[0], PAGE[1] - FOOT], fill=REF_BG)
    d.text((MARGIN, MARGIN - 10), title, font=font(84, True), fill=INK)
    f = font(46, True)
    t = 'CHECK PAGE: nothing new goes on'
    tw = AD.text_size(d, t, f)[0]
    x1 = PAGE[0] - MARGIN
    d.rounded_rectangle([x1 - tw - 130, MARGIN - 14, x1, MARGIN + 74], radius=20, fill=(255, 255, 255), outline=INK,
                        width=5)
    magnifier_glyph(d, (x1 - tw - 82, MARGIN + 24), 24)
    d.text((x1 - tw - 30, MARGIN + 2), t, font=f, fill=INK)
    return im


def ref_panels(im, steps, n=4):
    size = (PAGE[0] - 2 * MARGIN, (PAGE[1] - 2 * MARGIN - FOOT - 110 - (n - 1) * 40) // n)
    y = MARGIN + 110
    for st in steps:
        pim, _ = draw_step(st, st.label, size, [])
        im.paste(pim, (MARGIN, y))
        y += size[1] + 40


def align_page(num):
    """Line up the rack-stack holes: why they don't, and how (the answer to "why don't the holes line up")."""
    im = ref_canvas(num, 'Why the holes miss')
    base = HEAD_BASE + ['W:col_screw_0', 'W:col_screw_1', 'W:rear_spacer', 'W:pivot_spacer_0']
    stack_all = ['W:cas_spacer', 'W:cas_insert_0', 'W:cas_insert_1', 'W:cam_leading', 'W:cam_middle', 'W:rack',
                 'W:cam_lower', 'W:cas_clamp']
    posts = ['W:rear_spacer', 'W:pivot_spacer_0', 'W:col_screw_0']

    def wide_top(dy, ex=None):                             # top view over the whole plate: both posts in their slots
        return zoom(['W:cam_leading'] + posts, view=TOP[0], up=TOP[1], anchor=(-9.75, 4, 0), scale=480 / 34.0,
                    size=480, lifts={'W:cam_leading': (0, dy, 0)}, extra=ex)

    def slide_ex(D, im, d):                                # the plate slides 12 along its slots, and rocks a little
        double_arrow(d, *proj(D, [(-9.5, -5, 2), (-9.5, 9, 2)]), w=22, hw=60, hl=54)
        rot_arrow(d, proj(D, [(-9.75, 4, 2)])[0] + np.array([0, -20]), 150, cw=True, w=12, a0=300, sweep=60)

    def stop_ex(D, im, d):                                 # pushed until both posts sit in their slots' round ends
        arrow(d, *proj(D, [(-9.5, 9, 2), (-9.5, -5, 2)]), w=22, hw=60, hl=54)
        hole_rings(D, d, [(x, y, 2) for x, y in POSTS_W], 9.0, GREEN, width=9)

    def fold_view():                                       # the fan folded (blades in), as at this stop
        keys = ['W:cam_leading', 'W:blade_leading', 'W:blade_middle', 'W:blade_lower', 'W:block']
        v = verts(keys)
        lo, hi = v[:, :2].min(0), v[:, :2].max(0)
        mid = (lo + hi) / 2
        return zoom(keys, view=TOP[0], up=TOP[1], anchor=(mid[0], mid[1], 0), scale=400 / max(hi - lo), size=480,
                    faded=['W:block'])
    # A: each plate slides by itself on both posts, 12 along and a little rock: that is why the holes wander
    A = Step('align', 'each plate slides 12 on its posts, and rocks', base=base, keep=[],
             add=[G(['W:cam_leading'], (0, 5, 0), arrows=None)],
             extra=slide_arrow((-6, 3, 1.5), (0, 9, 0), side=0),
             check=dict(img=wide_top(5, slide_ex), at=(0.78, 0.44), r=230, src=(-9.75, 9, 1.5),
                        text='tight? sand it to 0.05–0.1 under the slot', ok=None))
    # B: push the plate to the stop, the fan-folded end, both posts at their slot ends (that also stops the rock)
    B = Step('align', 'push to the stop: the fan-folded end, every plate', base=base, keep=[], add=[G(['W:cam_leading'], (0, 6, 0), arrows=None)],
             extra=push_arrow((-4, -12, 1.5), (0, 14, 0), side=0),
             check=[dict(img=wide_top(0, stop_ex), at=(0.84, 0.45), r=230, src=(-9.75, 4, 1.5),
                         text='both posts at the slot ends', ok=True),
                    dict(img=fold_view(), at=(0.60, 0.45), r=190, src=None, text='= fan folded', ok=None)])
    # C: every layer: holes over holes before the next (red -> green)
    stack_below = ['W:cam_leading', 'W:cas_spacer', 'W:cas_insert_0', 'W:cas_insert_1']
    red = hole_view(stack_below, ['W:cam_middle'], dy=2.2, ok=False, size=480, arrow_dir=-1)
    green = hole_view(stack_below, ['W:cam_middle'], dy=0.0, ok=True, size=480)

    def c_ex(D, imx, dx):
        r = 230
        for (cx, ok, pic) in ((0.56, False, red), (0.84, True, green)):
            mask = Image.new('L', (2 * r, 2 * r), 0)
            ImageDraw.Draw(mask).ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=255)
            X, Y = imx.size[0] * cx, imx.size[1] * 0.45
            dx.ellipse([X - r - 6, Y - r - 6, X + r + 6, Y + r + 6], fill='white')
            imx.paste(pic.resize((2 * r, 2 * r), Image.LANCZOS), (int(X - r), int(Y - r)), mask)
            dx.ellipse([X - r - 6, Y - r - 6, X + r + 6, Y + r + 6], outline=INK, width=12)
            tick(dx, (X - 0.72 * r, Y - 0.72 * r), 46, ok)
        Y = imx.size[1] * 0.45
        arrow(dx, (imx.size[0] * 0.56 + r + 14, Y), (imx.size[0] * 0.84 - r - 14, Y), w=30, hw=80, hl=60)
        s_ = proj(D, [(-27.6, -6, 8.5)])[0]
        X0 = imx.size[0] * 0.56 - r
        dx.line([tuple(s_), (X0, Y)], fill=INK, width=6)
        dx.ellipse([s_[0] - 22, s_[1] - 22, s_[0] + 22, s_[1] + 22], outline=INK, width=6)
    C = Step('align', 'every layer: holes over holes, then the next', base=base + stack_below, keep=[],
             add=[G(['W:cam_middle'], (0, 0, 10), side=1)], extra=c_ex)

    # D: both bolts drop in loose, as pins through everything, then tighten (one arrow each, beside the bolt)
    def bolt_arrows(D, im, d):
        for x, y in BOLTS_W:
            a, b = proj(D, [(x - 4.5, y, 36), (x - 4.5, y, 24)])
            arrow(d, a, b, w=22, hw=60, hl=50)
    D_ = Step('align', 'both bolts drop in loose, then tighten', base=base + stack_all, keep=[],
              add=[G(['W:car_bolt_0', 'W:car_bolt_1'], (0, 0, 16), arrows=None)], extra=bolt_arrows,
              check=dict(img=zoom(stack_all + ['W:car_bolt_0', 'W:car_bolt_1'], view=(-1, 0.0001, 0), up=(0, 0, 1),
                                  anchor=(-26, -6, 9), scale=16, size=480, faded=stack_all,
                                  tris={k: AD.clip_x(M[k], -26.0) for k in stack_all}), at=(0.82, 0.45), r=230,
                         src=(-26, -15, 14), text='through all six, into plate 0', ok=True))
    for lab, st in zip('ABCD', (A, B, C, D_)):
        st.label = lab
    ref_panels(im, (A, B, C, D_))
    return save(im, 'page_%02d.png' % num)


def checks_page(num):
    """Still tight once the plates are at the stop: plate 0's hand-drilled holes, the inserts, which way round the
    spacer and clamp go, the ground tips."""
    im = ref_canvas(num, 'Still tight? Check these')

    def plate0(im, d):
        W, H = im.size
        # a bare M3 down through one hole of plate 0 on its own
        pic = zoom(['W:cam_leading', 'W:car_bolt_0'], view=HEAD_VIEW, anchor=(-26, -15, 10), scale=17, size=480,
                   lifts={'W:car_bolt_0': (0, 0, 8)},
                   extra=lambda D, im2, d2: arrow(d2, *proj(D, [(-31.5, -15, 24), (-31.5, -15, 8)]), w=20, hw=56,
                                                  hl=46))
        im.paste(pic, (int(W * 0.06), int(H * 0.10)))
        text_c(d, (W * 0.06 + 240, H * 0.10 + 470), 'each hole alone', font(44, True))

        def dims(D, im2, d2):
            hole_rings(D, d2, [(x, y, 2) for x, y in BOLTS_W], 3.0, INK, width=4)
            a, b = proj(D, [(-26, -13.5, 2), (-26, 1.5, 2)])
            dim(d2, a, b, '15.0', side=1, off=60, f=font(40, True))
            a, b = proj(D, [(-26, -16.5, 2), (-26, 4.5, 2)])
            dim(d2, a, b, '21.0', side=-1, off=60, f=font(40, True))
        top = zoom(['W:cam_leading'], view=TOP[0], up=TOP[1], anchor=(-26, -6, 0), scale=480 / 30.0, size=480,
                   extra=dims)
        im.paste(top, (int(W * 0.34), int(H * 0.06)))

        def open_up(D, im2, d2):
            hole_rings(D, d2, [(-26, -15, 2)], 3.0, RED, width=6, dash=True)
            hole_rings(D, d2, [(-26, -15, 2)], 3.2, GREEN, width=8)
        big = zoom(['W:cam_leading'], view=TOP[0], up=TOP[1], anchor=(-26, -15, 0), scale=480 / 8.0, size=480,
                   extra=open_up)
        draw_check(im, None, dict(img=big, at=(0.86, 0.42), r=200, src=None, text='tight? open to 3.2', ok=None))
        paste_icon(im, consumable_icon('drill32', 1.6), (W * 0.68, H * 0.42))
    E = Step('ref', 'plate 0: a bare M3 through each 3.0 hole', drawn=plate0, label='E')

    def inserts(im, d):
        W, H = im.size
        keys = ['W:cas_spacer', 'W:cas_insert_0', 'W:cas_insert_1', 'W:car_bolt_0', 'W:car_bolt_1']
        tris = {'W:car_bolt_0': mv(M['W:car_bolt_0'], (0, 0, 4)), 'W:car_bolt_1': mv(M['W:car_bolt_1'], (0, 0, 4))}

        def dims(D, im2, d2):
            for zz in (10.5, 20.5):
                a, b = proj(D, [(-26, -16.45, zz), (-26, 4.45, zz)])
                dim(d2, a, b, '20.9', side=-1, off=26, f=font(40, True))
        side = zoom(keys, view=(-1, 0.0001, 0), up=(0, 0, 1), anchor=(-26, -6, 12), scale=480 / 30.0, size=480,
                    tris=tris, extra=dims)
        im.paste(side, (int(W * 0.14), int(H * 0.06)))
        tick(d, (W * 0.14 + 40, H * 0.06 + 40), 40, ok=True)
        t = mv(M['W:car_bolt_1'], (0, 0, 4)).astype(float)
        c = np.array([-26.0, 3.0, 4.0])
        a = math.radians(5)
        R = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        tris2 = dict(tris)
        tris2['W:car_bolt_1'] = ((t.reshape(-1, 3) - c) @ R.T + c).reshape(t.shape)
        bad = zoom(keys, view=(-1, 0.0001, 0), up=(0, 0, 1), anchor=(-26, -6, 12), scale=480 / 30.0, size=480,
                   tris=tris2)
        draw_check(im, None, dict(img=bad, at=(0.62, 0.42), r=210, src=None, text='crooked: reheat, press flush',
                                  ok=False))
    F = Step('ref', 'bolts in the loose spacer stand square', drawn=inserts, label='F')

    def wide(im, d):
        ck1 = orientation_checks(['W:cas_spacer', 'W:cas_insert_0', 'W:cas_insert_1'],
                                 ['W:cam_leading', 'W:rear_spacer'], at_ok=(0.22, 0.42), at_bad=(0.80, 0.42))
        ck2 = orientation_checks(['W:cas_clamp'], ['W:cam_lower', 'W:rear_spacer'], at_ok=(0.51, 0.42), z=18.5)
        for ck in (ck1[0], ck2[0], ck1[1]):
            ck = dict(ck, src=None, r=min(ck.get('r', 270), 210))
            draw_check(im, None, ck)
        text_c(d, (im.size[0] * 0.22, im.size[1] * 0.08), 'spacer', font(48, True))
        text_c(d, (im.size[0] * 0.51, im.size[1] * 0.08), 'clamp', font(48, True))
    G_ = Step('ref', 'spacer and clamp: wide side away from the post', drawn=wide, label='G')
    H_ = Step('ref', 'ground tips: chamfered, not flared', drawn=tip_drawing, label='H')
    ref_panels(im, (E, F, G_, H_))
    return save(im, 'page_%02d.png' % num)


def final_page(num, files, st, k, states):
    """The last step (the whole fan, in colour, run through its travel) and a contact sheet of every page."""
    im = page_canvas(num)
    d = ImageDraw.Draw(im)
    size = panel_sizes(2)
    pim, _ = draw_step(st, k, size, states['head'])
    im.paste(pim, (MARGIN, MARGIN))
    ims = [Image.open(f).convert('RGB') for f in files]
    cols = 8
    tw = (PAGE[0] - 2 * MARGIN - (cols - 1) * 20) // cols
    th = int(tw * PAGE[1] / PAGE[0])
    y0 = MARGIN + size[1] + 60
    for i, p in enumerate(ims):
        t = p.resize((tw, th), Image.LANCZOS)
        x, y = MARGIN + (i % cols) * (tw + 20), y0 + (i // cols) * (th + 20)
        im.paste(t, (x, y))
        d.rectangle([x - 1, y - 1, x + tw, y + th], outline=(160, 160, 170), width=2)
    return save(im, 'page_%02d.png' % num)


def main():
    global M, SS
    ap = argparse.ArgumentParser()
    ap.add_argument('--cache', default=DEFAULT_CACHE)
    ap.add_argument('--ss', type=int, default=2)
    ap.add_argument('--only', default='', help='page numbers, e.g. 3,4')
    a = ap.parse_args()
    SS = a.ss
    M = AD.load_meshes(a.cache)
    only = {int(x) for x in a.only.split(',') if x}

    # cameras: the head's scale from the whole head with room above for the lifts; the others from their parts
    hsize = panel_sizes(2)
    fit_cam('head', HEAD_ALL, hsize, (0.90, 0.76), (0.52, 0.60))
    fit_cam('below', HEAD_ALL, hsize, (0.88, 0.80), (0.45, 0.55))
    CAMS['align'] = dict(CAMS['head'], scale=CAMS['head']['scale'] * 0.62, at=(0.27, 0.50),
                         anchor=CAMS['head']['R'].T @ np.r_[(np.array([-18.0, 0.0, 2.0]) @ CAMS['head']['R'].T)[:2], 0])
    fit_cam('block', ['W:sector', 'W:block', 'W:spread_servo'], panel_sizes(3), (0.55, 0.80), (0.48, 0.52),
            lifts={'W:spread_servo': (0, 0, 34)})
    fit_cam('cap', ['W:cap'], panel_sizes(3), (0.45, 0.42), (0.45, 0.50))
    fit_cam('part', ['W:cas_spacer'], panel_sizes(2), (0.30, 0.38), (0.45, 0.62))
    M['B:blade_cut'] = AD.clip_x(M['B:blade'], AD.BLADE_CUT)
    M['B:paper'] = c_shim(M['B:paper'], M['B:sleeve'].reshape(-1, 3)[:, :2].mean(0))
    fit_cam('fol', ['B:blade_cut', 'B:screw'], panel_sizes(3), (0.55, 0.62), (0.47, 0.58),
            lifts={'B:screw': (0, 0, -20)})
    CAMS['fol']['scale'] = min(CAMS['fol']['scale'], 34.0)

    fol = follower_steps()
    hs = head_steps()
    cap_prep = [st for st in hs if st.tag == 'cap_prep'][0]
    hs = [st for st in hs if st is not cap_prep]
    blk, rest, last = hs[:5], hs[5:-1], hs[-1]
    # pages: (kind, steps). Before-you-start first (the cap's epoxy needs a day); two head steps a page; the two check
    # pages (why the stack holes miss) just before the cassette spacer's page; the last step (run the servo, the whole
    # fan) on the final page with the contact sheet
    plan = [('inv', None), ('steps', prep_steps(cap_prep)), ('steps', fol), ('steps', blk[:3]), ('steps', blk[3:])]
    for i in range(0, len(rest), 2):
        pair = rest[i:i + 2]
        if any(st.cam == 'part' for st in pair):
            plan.append(('align', None))
            plan.append(('checks', None))
        plan.append(('steps', pair))
    plan.append(('final', [last]))

    # number the steps in order
    states, files, k = {'head': list(HEAD_BASE), 'below': None}, [], 1
    for pnum, (kind, steps) in enumerate(plan, start=1):
        nums = []
        if steps:
            nums = list(range(k, k + len(steps)))
            k += len(steps)
        fn = os.path.join(OUT, 'page_%02d.png' % pnum)
        if only and pnum not in only and kind != 'final':
            # keep the head state flowing for later pages
            for st in steps or []:
                if st.base is None and st.cam == 'head':
                    new = list(states['head'])
                    for g in st.add:
                        new += [q for q in g.keys if q not in new]
                    for g in st.remove:
                        new = [q for q in new if q not in g.keys]
                    states['head'] = new
            if os.path.exists(fn):
                files.append(fn)
            continue
        if kind == 'inv':
            files.append(inventory_page(pnum))
        elif kind == 'steps':
            # the 'below' camera shows the head as it stands
            for st in steps:
                if st.cam == 'below':
                    states['below'] = list(states['head'])
            title = 'Before you start' if steps and steps[0].tag == 'cap_prep' else None
            files.append(steps_page(pnum, steps, nums, states, title=title))
        elif kind == 'align':
            files.append(align_page(pnum))
        elif kind == 'checks':
            files.append(checks_page(pnum))
        elif kind == 'final':
            if not only or pnum in only:
                files.append(final_page(pnum, files, steps[0], nums[0], states))
    if not only:
        sheet = files
        ims = [Image.open(f).convert('RGB') for f in sheet]
        pdf = os.path.join(OUT, 'lego_manual.pdf')
        ims[0].save(pdf, save_all=True, append_images=ims[1:], resolution=300)
        print(pdf)


if __name__ == '__main__':
    main()
