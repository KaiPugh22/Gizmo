"""
The two 2 mm aluminium inlays for the oak pendant front's inset panels (Kai, 2026-12-13). Why each number is what it
is: README.md in this folder.

    ~/.local/share/crown-cad/bin/python -I hardware/cad/pendant/inlays/inlays.py
    ... inlays.py --measured "bottom=38.72x13.61,top=38.71x13.11"     # from calipers on the oak instead
    ... inlays.py --allow 0.06                                         # another fit

1. Reads the face-side program that cut the oak front (../nc/pendant_1_front.cnc), sweeps T1 along its "Inset panels"
   moves on a 0.01 grid and measures each panel as cut: size, corner radius, depth below the faced top, floor cleared.
2. Draws each inlay as the as-cut panel less ALLOW a side, corners R_INLAY, T thick, and writes
   step/inlay_top.step, inlay_bottom.step, inlays.step (both, placed in the pendant's frame, sitting in the panels),
   stl/inlay_*.stl (flat, in the inlay's own frame), inlays.json (outlines and every number) and as_cut.png.
3. Lays both out on Kai's 2 mm offcuts and writes stock.png (no G-code).

Pendant frame (pendant.py): x across, 0 on the centre line; y along, 0 at the bottom edge, +y toward the neck; z 0 at the
back face, the front face at z_front. Inlay frame: the same axes, origin at the inlay's centre.
"""
import json
import math
import os
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
PEND = os.path.dirname(HERE)
NC = os.path.join(PEND, 'nc', 'pendant_1_front.cnc')
DRAWN = os.path.join(PEND, 'step', 'pendant_front_machinable.json')

R_T1 = 3.175 / 2           # T1, the 3.175 O-flute that cut the panels (the program's header says D=3.175)
BLOCK_X = 89.9             # the oak block across: the shell is centred on it (fusion_mill.py BLOCK_X)
SHELL_Y0 = 16.8            # the shell's bottom edge, from the block's front edge (README, "The two programs")
GRID = 0.01                # sweep grid, mm

ALLOW = 0.08               # fit allowance a side: a glue line, and room for the oak to move (README, "Fit")
R_INLAY = 2.0              # inlay corner radius: the panel's own as-cut R2.0, so the corners never touch first
T = 2.0                    # the sheet; Kai measures 1.95-2.05
CHANNEL = 3.175            # T1 channel round each inlay when it is cut out
EDGE = 1.5                 # every cut this far inside the stock's edge (as the cam plates)
GAP = 9.2                  # outline to outline: two channels and a 2.85 web, so the waste stays one piece (blades_nc)


# ------------------------------------------------------------------------------------------- 1. the panels as cut
def parse(path, start='(2 Inset panels)', stop='(3 '):
    """Moves of one operation as dense polylines [(x, y, z)], arcs expanded at 0.02 mm."""
    pts, on, mode = [], False, 0
    x = y = z = 0.0
    for raw in open(path):
        line = raw.strip()
        if line.startswith(start):
            on = True
            continue
        if on and line.startswith(stop):
            break
        code = re.sub(r'\(.*?\)', '', line)
        g = re.findall(r'G(\d+)', code)
        for gg in g:
            if int(gg) in (0, 1, 2, 3):
                mode = int(gg)
        w = dict((k, float(v)) for k, v in re.findall(r'([XYZIJ])(-?[\d.]+)', code))
        if not any(k in w for k in 'XYZ'):
            continue
        nx, ny, nz = w.get('X', x), w.get('Y', y), w.get('Z', z)
        if mode in (0, 1):
            n = max(2, int(math.hypot(nx - x, ny - y) / 0.02) + 2)
            if on:
                for t in np.linspace(0, 1, n):
                    pts.append((x + (nx - x) * t, y + (ny - y) * t, z + (nz - z) * t))
        else:
            cx, cy = x + w.get('I', 0.0), y + w.get('J', 0.0)
            r = math.hypot(x - cx, y - cy)
            a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
            if mode == 3:                 # CCW
                while a1 <= a0 + 1e-9:
                    a1 += 2 * math.pi
            else:
                while a1 >= a0 - 1e-9:
                    a1 -= 2 * math.pi
            n = max(4, int(abs(a1 - a0) * r / 0.02) + 2)
            for t in (np.linspace(0, 1, n) if on else []):
                a = a0 + (a1 - a0) * t
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z + (nz - z) * t))
        x, y, z = nx, ny, nz
    return np.array(pts)


def face_level(path):
    """Deepest Z of operation 1, the facing: the front face the panels are measured from."""
    p = parse(path, start='(1 Face the top)', stop='(2 ')
    return float(p[:, 2].min())


def sweep(pts, zmax, box):
    """Boolean grid over box (x0, y0, x1, y1): cells T1 reached at or below zmax."""
    sel = pts[pts[:, 2] <= zmax + 1e-6][:, :2]
    x0, y0, x1, y1 = box
    xs = np.arange(x0, x1 + GRID / 2, GRID)
    ys = np.arange(y0, y1 + GRID / 2, GRID)
    X, Y = np.meshgrid(xs, ys)
    d, _ = cKDTree(sel).query(np.c_[X.ravel(), Y.ravel()], distance_upper_bound=R_T1 + 0.05)
    return (d <= R_T1).reshape(X.shape), xs, ys


def measure(cut, xs, ys):
    jj, ii = np.nonzero(cut)
    xa, xb = xs[ii.min()] - GRID / 2, xs[ii.max()] + GRID / 2
    ya, yb = ys[jj.min()] - GRID / 2, ys[jj.max()] + GRID / 2
    # corner radius from each corner's diagonal gap: gap = r (sqrt2 - 1)
    radii = []
    for (cx, sx) in ((xa, 1), (xb, -1)):
        for (cy, sy) in ((ya, 1), (yb, -1)):
            for k in range(1, 400):
                px, py = cx + sx * k * GRID / math.sqrt(2), cy + sy * k * GRID / math.sqrt(2)
                i, j = int(round((px - xs[0]) / GRID)), int(round((py - ys[0]) / GRID))
                if cut[j, i]:
                    radii.append(k * GRID / (math.sqrt(2) - 1))
                    break
    # the floor cleared: every cell of the rectangle inside the corners, 0.02 in from the wall
    inner = (xs[None, :] > xa + 0.02) & (xs[None, :] < xb - 0.02) & (ys[:, None] > ya + 0.02) & (ys[:, None] < yb - 0.02)
    r = float(np.mean(radii))
    cx_, cy_ = (xa + xb) / 2, (ya + yb) / 2
    hx, hy = (xb - xa) / 2 - r, (yb - ya) / 2 - r
    qx = np.maximum(np.abs(xs[None, :] - cx_) - hx, 0)
    qy = np.maximum(np.abs(ys[:, None] - cy_) - hy, 0)
    in_rr = np.hypot(qx, qy) < r - 0.03
    missed = int(np.sum(inner & in_rr & ~cut))
    return dict(x0=xa, x1=xb, y0=ya, y1=yb, w=xb - xa, h=yb - ya, corner_r=r, corner_r_each=radii,
                uncut_cells_inside=missed)


def as_cut():
    face = face_level(NC)
    pts = parse(NC)
    drawn = json.load(open(DRAWN))
    out = []
    for k, (px0, py0, px1, py1) in enumerate(drawn['panels']):
        name = ('bottom', 'top')[k]
        X0, Y0 = px0 + BLOCK_X / 2, py0 + SHELL_Y0           # the drawn panel in machine XY
        X1, Y1 = px1 + BLOCK_X / 2, py1 + SHELL_Y0
        box = (X0 - 2.5, Y0 - 2.5, X1 + 2.5, Y1 + 2.5)
        near = pts[(pts[:, 0] > box[0] - 2) & (pts[:, 0] < box[2] + 2) & (pts[:, 1] > box[1] - 2) & (pts[:, 1] < box[3] + 2)]
        floor = float(near[:, 2].min())
        top_cut, xs, ys = sweep(near, face - 0.001, box)              # just under the faced top
        floor_cut, _, _ = sweep(near, floor + 0.001, box)             # at the floor
        mt, mf = measure(top_cut, xs, ys), measure(floor_cut, xs, ys)
        # the outermost tool path, analytically: its extents plus the tool radius
        deep = near[near[:, 2] <= floor + 0.001]
        path_ext = [float(deep[:, 0].min() - R_T1), float(deep[:, 0].max() + R_T1),
                    float(deep[:, 1].min() - R_T1), float(deep[:, 1].max() + R_T1)]
        walls_differ = max(abs(mt[a] - mf[a]) for a in ('x0', 'x1', 'y0', 'y1'))
        # The numbers used are the analytic ones (the path's extents plus R, the corner from the path's nearest point
        # to the box corner); the 0.01 grid sweep checks them (to +-0.01) and that the floor and walls are clean.
        ax0, ax1, ay0, ay1 = path_ext
        tree = cKDTree(deep[:, :2])
        radii = []
        for cx_ in (ax0, ax1):
            for cy_ in (ay0, ay1):
                g = tree.query((cx_, cy_))[0] - R_T1
                radii.append(g / (math.sqrt(2) - 1))
        m = dict(x0=ax0, x1=ax1, y0=ay0, y1=ay1, w=ax1 - ax0, h=ay1 - ay0, corner_r=float(np.mean(radii)),
                 corner_r_each=radii)
        pend = dict(x0=m['x0'] - BLOCK_X / 2, x1=m['x1'] - BLOCK_X / 2, y0=m['y0'] - SHELL_Y0, y1=m['y1'] - SHELL_Y0)
        out.append(dict(
            name=name, machine={k2: round(v, 4) for k2, v in m.items() if k2 in ('x0', 'x1', 'y0', 'y1')},
            pendant={k2: round(v, 4) for k2, v in pend.items()},
            w=round(m['w'], 4), h=round(m['h'], 4), corner_r=round(m['corner_r'], 4),
            corner_r_each=[round(r, 4) for r in m['corner_r_each']],
            depth=round(face - floor, 4), face_z=face, floor_z=floor,
            grid_check=dict(w=round(mf['w'], 3), h=round(mf['h'], 3), corner_r=round(mf['corner_r'], 3),
                            note='0.01 grid, cell edges: reads up to 0.01 large'),
            walls_top_vs_floor_max_diff=round(walls_differ, 4),
            uncut_cells_on_floor=mf['uncut_cells_inside'],
            drawn=dict(x0=px0, x1=px1, y0=py0, y1=py1, w=round(px1 - px0, 4), h=round(py1 - py0, 4),
                       corner_r=drawn['panel_r'], depth=drawn['panel_d']),
            diff=dict(w=round(m['w'] - (px1 - px0), 4), h=round(m['h'] - (py1 - py0), 4),
                      cx=round((pend['x0'] + pend['x1']) / 2 - (px0 + px1) / 2, 4),
                      cy=round((pend['y0'] + pend['y1']) / 2 - (py0 + py1) / 2, 4),
                      corner_r=round(m['corner_r'] - drawn['panel_r'], 4),
                      depth=round(face - floor - drawn['panel_d'], 4)),
            grid=(top_cut, floor_cut, xs, ys, (X0, Y0, X1, Y1))))
    return out, drawn


# ------------------------------------------------------------------------------------------- 2. the inlays
def rounded_rect(w, h, r, cx=0.0, cy=0.0, step=0.05):
    """Closed outline, CCW from the right edge's midpoint, first point not repeated."""
    pts = []
    hx, hy = w / 2 - r, h / 2 - r
    n = max(8, int(math.pi / 2 * r / step))
    for (ox, oy, a0) in ((hx, hy, 0), (-hx, hy, 90), (-hx, -hy, 180), (hx, -hy, 270)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + ox + r * math.cos(a), cy + oy + r * math.sin(a)))
    return pts


def inlays(panels):
    res = []
    for p in panels:
        w, h = p['w'] - 2 * ALLOW, p['h'] - 2 * ALLOW
        cx = (p['pendant']['x0'] + p['pendant']['x1']) / 2
        cy = (p['pendant']['y0'] + p['pendant']['y1']) / 2
        r = max(R_INLAY, round(p['corner_r'], 2))
        # the gap that leaves, side and corner (the corner along the diagonal)
        rp = p['corner_r']
        cxp, cyp = p['w'] / 2 - rp, p['h'] / 2 - rp           # panel corner centre (panel frame)
        cxi, cyi = w / 2 - r, h / 2 - r                         # inlay corner centre
        diag = (rp + (math.hypot(cxp, cyp) - math.hypot(cxi, cyi))) - r   # along the corner diagonal
        res.append(dict(name=p['name'], w=round(w, 4), h=round(h, 4), r=r, t=T, centre=[round(float(cx), 4), round(float(cy), 4)],
                        z=[None, None], gap_side=ALLOW, gap_corner_diag=round(diag, 4),
                        outline_local=[[round(a, 4), round(b, 4)] for a, b in rounded_rect(w, h, r)],
                        outline_pendant=[[round(a + cx, 4), round(b + cy, 4)] for a, b in rounded_rect(w, h, r)]))
    return res


def write_cad(inl, z_front):
    from build123d import Plane, Pos, RectangleRounded, extrude, export_step, export_stl, Compound
    os.makedirs(os.path.join(HERE, 'step'), exist_ok=True)
    os.makedirs(os.path.join(HERE, 'stl'), exist_ok=True)
    placed = []
    for i in inl:
        z0 = z_front - T
        i['z'] = [round(z0, 4), round(z_front, 4)]
        sk = Plane.XY.offset(z0) * Pos(i['centre'][0], i['centre'][1]) * RectangleRounded(i['w'], i['h'], i['r'])
        solid = extrude(sk, T)
        solid.label = 'inlay_' + i['name']
        export_step(solid, os.path.join(HERE, 'step', 'inlay_%s.step' % i['name']))
        flat = extrude(Plane.XY * RectangleRounded(i['w'], i['h'], i['r']), T)
        export_stl(flat, os.path.join(HERE, 'stl', 'inlay_%s.stl' % i['name']))
        placed.append(solid)
        i['volume_mm3'] = round(solid.volume, 2)
    export_step(Compound(children=placed), os.path.join(HERE, 'step', 'inlays.step'))


# ------------------------------------------------------------------------------------------- 3. stock
def stock_plan(inl):
    """Both inlays long along X, packed into a corner, outlines GAP apart, every cut EDGE inside the stock."""
    m = EDGE + CHANNEL
    bot, top = [i for i in inl if i['name'] == 'bottom'][0], [i for i in inl if i['name'] == 'top'][0]
    W = max(bot['w'], top['w'])
    a = dict(name='bottom', x0=m, y0=m, w=bot['w'], h=bot['h'])
    b = dict(name='top', x0=m, y0=m + bot['h'] + GAP, w=top['w'], h=top['h'])
    cuts_x, cuts_y = m + W + CHANNEL, b['y0'] + top['h'] + CHANNEL
    blank = dict(stock='100 x 100 blank', parts=[a, b], cuts_to=[round(cuts_x, 2), round(cuts_y, 2)],
                 needs=[round(cuts_x + EDGE, 2), round(cuts_y + EDGE, 2)],
                 clamp_zone='X >= %.1f or Y >= %.1f' % (cuts_x + 3, cuts_y + 3))
    # the L's leg: X 0-28, Y 46-128 from the foot's front-left corner; the foot's cam cuts stop at Y 42.6
    one = m + W + CHANNEL + EDGE                      # one inlay along Y
    two = 2 * (CHANNEL + W + CHANNEL) + (GAP - 2 * CHANNEL) + 2 * EDGE
    two_shared = 2 * W + 3 * CHANNEL + 2 * EDGE       # even with one shared channel and no web
    leg = dict(stock="the L's leg, 28 x 82 (X 0-28, Y 46-128)", width_needed=round(max(bot['h'], top['h']) + 2 * m, 2),
               one_needs_along=round(one, 2), two_need_along=round(two, 2), two_shared_channel_need=round(two_shared, 2),
               available_along=82.0, available_incl_foot_strip=round(128 - 42.6, 1),
               fits=('one' if one <= 82.0 else 'none'),
               part=dict(name='either', x0=round(14 - top['h'] / 2, 2), y0=round(46 + EDGE + CHANNEL, 2)))
    return dict(blank=blank, leg=leg)


# ------------------------------------------------------------------------------------------- pictures
def font(sz):
    for f in ('/System/Library/Fonts/Supplemental/Arial.ttf', '/System/Library/Fonts/Helvetica.ttc'):
        if os.path.exists(f):
            return ImageFont.truetype(f, sz)
    return ImageFont.load_default()


def as_cut_png(panels, inl, path):
    S = 25                                                   # px per mm (the 0.01 grid taken every 4th cell)
    tiles = []
    for p, i in zip(panels, inl):
        top_cut, floor_cut, xs, ys, (X0, Y0, X1, Y1) = p['grid']
        k = int(round(1 / (GRID * S))) or 1
        cut = floor_cut[::-1][::k, ::k]
        h_, w_ = cut.shape
        im = Image.new('RGB', (w_, h_), (205, 160, 105))
        a = np.asarray(im).copy()
        a[cut] = (150, 110, 70)
        im = Image.fromarray(a)
        d = ImageDraw.Draw(im)
        x0g, y1g = xs[0], ys[-1]

        def px(x, y):
            return ((x - x0g) * S, (y1g - y) * S)
        dr = rounded_rect(X1 - X0, Y1 - Y0, 2.0, (X0 + X1) / 2, (Y0 + Y1) / 2)
        d.line([px(*q) for q in dr + dr[:1]], fill=(30, 80, 200), width=1)
        mx, my = (p['machine']['x0'] + p['machine']['x1']) / 2, (p['machine']['y0'] + p['machine']['y1']) / 2
        io = [(a_ + mx, b_ + my) for a_, b_ in i['outline_local']]
        d.line([px(*q) for q in io + io[:1]], fill=(200, 30, 30), width=1)
        tiles.append((im, p, i))
    W = max(t[0].width for t in tiles) + 40
    H = sum(t[0].height + 70 for t in tiles) + 90
    sheet = Image.new('RGB', (W, H), (250, 250, 248))
    d = ImageDraw.Draw(sheet)
    d.text((20, 12), 'Oak pendant front: the inset panels as cut by pendant_1_front.cnc (T1 swept, %.2f grid), %d px/mm'
           % (GRID, S), fill=(0, 0, 0), font=font(18))
    d.text((20, 40), 'brown: cut to the floor   blue: the drawing (json panels, R2.0)   red: the inlay (as cut less %.2f a side, R%.1f)'
           % (ALLOW, R_INLAY), fill=(60, 60, 60), font=font(15))
    y = 80
    for im, p, i in tiles:
        d.text((20, y), '%s panel: as cut %.3f x %.3f, R%.2f, %.3f deep   drawn %.3f x %.3f, R%.1f, %.1f deep   inlay %.3f x %.3f R%.1f'
               % (p['name'], p['w'], p['h'], p['corner_r'], p['depth'], p['drawn']['w'], p['drawn']['h'],
                  p['drawn']['corner_r'], p['drawn']['depth'], i['w'], i['h'], i['r']), fill=(0, 0, 0), font=font(15))
        sheet.paste(im, (20, y + 26))
        y += im.height + 70
    sheet.save(path)


def stock_png(plan, inl, path):
    S = 6
    sheet = Image.new('RGB', (1500, 900), (250, 250, 248))
    d = ImageDraw.Draw(sheet)
    d.text((20, 12), "2 mm aluminium: where the two inlays go (%d px/mm, XY0 at each stock's front-left corner, Y up)" % S,
           fill=(0, 0, 0), font=font(20))
    alu, cutc, part = (200, 203, 210), (90, 90, 100), (235, 238, 245)

    def box(ox, oy, x0, y0, x1, y1, fill, outline=None):
        d.rectangle([ox + x0 * S, oy - y1 * S, ox + x1 * S, oy - y0 * S], fill=fill, outline=outline)

    def rr(ox, oy, x0, y0, w, h, r, fill, outline):
        d.rounded_rectangle([ox + x0 * S, oy - (y0 + h) * S, ox + (x0 + w) * S, oy - y0 * S], radius=r * S,
                            fill=fill, outline=outline)

    # the 100 x 100 blank
    ox, oy = 40, 80 + 100 * S
    box(ox, oy, 0, 0, 100, 100, alu, (60, 60, 60))
    b = plan['blank']
    cx, cy = b['cuts_to']
    box(ox, oy, cx + 3, 0, 100, 100, (240, 200, 150))
    box(ox, oy, 0, cy + 3, cx + 3, 100, (240, 200, 150))
    for p in b['parts']:
        rr(ox, oy, p['x0'] - CHANNEL, p['y0'] - CHANNEL, p['w'] + 2 * CHANNEL, p['h'] + 2 * CHANNEL, 2 + CHANNEL, cutc, None)
        rr(ox, oy, p['x0'], p['y0'], p['w'], p['h'], 2.0, part, (0, 0, 0))
        d.text((ox + (p['x0'] + 2) * S, oy - (p['y0'] + p['h'] / 2 + 2) * S), p['name'], fill=(0, 0, 0), font=font(16))
    d.text((ox, oy + 10), 'RECOMMENDED: one 100 x 100 blank, both inlays, one setup', fill=(0, 0, 0), font=font(17))
    d.text((ox, oy + 34), 'cuts stop at X %.1f, Y %.1f; orange = clamp zone (%s); tape under all of it'
           % (cx, cy, b['clamp_zone']), fill=(60, 60, 60), font=font(14))
    # the L
    lg = plan['leg']
    ox2, oy2 = 760, 80 + 128 * S
    d.polygon([(ox2 + x * S, oy2 - y * S) for x, y in ((0, 0), (70, 0), (70, 46), (28, 46), (28, 128), (0, 128))],
              fill=alu, outline=(60, 60, 60))
    box(ox2, oy2, 0, 0, 44.4, 42.6, (170, 170, 178))
    d.text((ox2 + 6, oy2 - 25 * S), 'left lower cam\nplate (cut)', fill=(40, 40, 40), font=font(13))
    t = [i for i in inl if i['name'] == 'top'][0]
    p = lg['part']
    rr(ox2, oy2, p['x0'] - CHANNEL, p['y0'] - CHANNEL, t['h'] + 2 * CHANNEL, t['w'] + 2 * CHANNEL, 2 + CHANNEL, cutc, None)
    rr(ox2, oy2, p['x0'], p['y0'], t['h'], t['w'], 2.0, part, (0, 0, 0))
    d.text((ox2 + 30 * S, oy2 - 110 * S), "the leg, 28 x 82: ONE inlay\n(needs %.1f along it; two need %.1f,\n"
           "%.1f even sharing one channel)" % (lg['one_needs_along'], lg['two_need_along'], lg['two_shared_channel_need']),
           fill=(0, 0, 0), font=font(15))
    d.text((ox2, oy2 + 10), "alternative: one inlay on the L's leg,\nthe other on a blank (two setups)", fill=(0, 0, 0),
           font=font(16))
    sheet.save(path)


def main():
    import argparse
    global ALLOW
    ap = argparse.ArgumentParser()
    ap.add_argument('--measured', default='', help='calipers on the oak, e.g. "bottom=38.72x13.61,top=38.71x13.11": '
                    'the inlays are drawn from these instead of the program (centres unchanged)')
    ap.add_argument('--allow', type=float, default=ALLOW, help='fit allowance a side (default %(default)s)')
    a = ap.parse_args()
    ALLOW = a.allow
    panels, drawn = as_cut()
    for item in filter(None, a.measured.split(',')):
        name, wh = item.split('=')
        w, h = (float(v) for v in wh.lower().split('x'))
        p = [q for q in panels if q['name'] == name.strip()][0]
        p['program'] = dict(w=p['w'], h=p['h'])
        p['w'], p['h'], p['measured'] = w, h, True
    inl = inlays(panels)
    write_cad(inl, drawn['z_front'])
    plan = stock_plan(inl)
    as_cut_png(panels, inl, os.path.join(HERE, 'as_cut.png'))
    stock_png(plan, inl, os.path.join(HERE, 'stock.png'))
    for p in panels:
        p.pop('grid')
    info = dict(
        source=dict(program=os.path.relpath(NC, HERE), drawing=os.path.relpath(DRAWN, HERE), tool='T1 3.175 flat',
                    frame='pendant.py: x across (0 centre), y from the bottom edge toward the neck, z from the back face',
                    machine_to_pendant='x = X - %.2f, y = Y - %.1f (face side up)' % (BLOCK_X / 2, SHELL_Y0)),
        panels_as_cut=panels, allowance_a_side=ALLOW, inlay_corner_r=R_INLAY, thickness=T,
        inlays=inl, stock=plan)
    json.dump(info, open(os.path.join(HERE, 'inlays.json'), 'w'), indent=1)
    for p, i in zip(panels, inl):
        print('%-6s as cut %.3f x %.3f R%.2f depth %.3f | drawn %.3f x %.3f R%.1f %.1f | diff w %+.3f h %+.3f cx %+.3f cy %+.3f '
              '| walls top/floor %.3f | floor uncut cells %d' % (
                  p['name'], p['w'], p['h'], p['corner_r'], p['depth'], p['drawn']['w'], p['drawn']['h'],
                  p['drawn']['corner_r'], p['drawn']['depth'], p['diff']['w'], p['diff']['h'], p['diff']['cx'],
                  p['diff']['cy'], p['walls_top_vs_floor_max_diff'], p['uncut_cells_on_floor']))
        print('       grid check', p['grid_check'], 'corners', p['corner_r_each'])
        print('       inlay %.3f x %.3f R%.1f at %s, corner gap %.3f, vol %.1f' % (
            i['w'], i['h'], i['r'], i['centre'], i['gap_corner_diag'], i['volume_mm3']))
    print(json.dumps(plan, indent=1))


if __name__ == '__main__':
    main()
