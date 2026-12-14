"""
Exploded assembly diagrams of one wing, README "Assembly (each wing)" steps 1-11, drawn from the real CAD in wings.py:
docs/assembly/00_sheet.png .. 07_mount.png and docs/assembly/assembly_diagrams.pdf.

    ~/.local/share/crown-cad/bin/python -I assembly_diagrams.py [--cache DIR] [--rebuild] [--only 04a,06]

The right wing is drawn; the left is its mirror image (and its base plate reaches 21 back to its hanger). What is drawn
is the current build: the 3.0 aluminium base-plate top on the printed lower layer (base_lower_print), the aluminium
leaf, the full-depth oak block (2026-12-13), the 25T swing pinion with the Ø10.6 hub, the printed rack stand-in
(rack_print; the 6061 rack_plate goes in the same place), the 5 mm 6061 front cap, washers under both hanger bolts.
Poses are the assembly pose (docs/servo-angles.md): fan folded (travel 12, R47/L133), swing folded (R28/L152).

Building wings.Parts() and meshing takes a few minutes, so the meshes are cached in an .npz (--cache, default
~/.cache/crown-wing-diagrams; --rebuild remakes it). Everything is drawn in the wing's own frames: the head in W (her
frame, the columns along +z), the base in leaf-local (the turntable axis along +z; wings.leaf_mat()).

Stand-ins (not modelled in wings.py, drawn here as plain cylinders of the right size, `stand_in` below): the heat-set
inserts (Ø4.0), the swing servo's two M2 x 16, the two DIN 433 washers under the hanger bolts, the paper shims (0.1),
and the turntable arm's insert. Every other solid is wings.py's own.

Drawn differently from the model on purpose: the leading blade's assembly shim is turned 30° about the pivot
(SHIM_TURN: square to its blade it would sit on the middle blade's follower); in 04a/04b the followers are dropped
FOL_DROP out of their blades (under a blade they can't be seen); in 02 the blade is cut short with a break line; the
turntable washer is drawn on its M3 x 16 (it goes up with the screw, under the leaf); in 05 the 16T is drawn on its
spline, because it goes on before the rack is set (README step 6 before step 5).
"""
import argparse
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tools'))
from render import cam  # noqa: E402

OUT = os.path.join(HERE, 'docs', 'assembly')
FONT_PATH = '/System/Library/Fonts/Helvetica.ttc'


def font(px, bold=False):
    return ImageFont.truetype(FONT_PATH, px, index=1 if bold else 0)


# Colours by material, as wings_render.colour
OAK, PLA, ALU, STEEL, BRASS = (0.80, 0.62, 0.40), (0.30, 0.30, 0.34), (0.82, 0.84, 0.88), (0.55, 0.56, 0.60), (0.85, 0.70, 0.35)
SERVO_BLUE, GEAR, PAPER = (0.15, 0.25, 0.60), (0.55, 0.30, 0.20), (0.97, 0.97, 0.90)
MATERIAL_KEY = [('oak', OAK), ('6061 aluminium', ALU), ('PLA (printed)', PLA), ('printed gears', GEAR),
                ('MG90S servo', SERVO_BLUE), ('steel screws, nuts, washers', STEEL), ('brass tube / insert', BRASS),
                ('paper (shim, strip)', PAPER)]


# ---------------------------------------------------------------------------------------------------------------
# Meshes (cached)
# ---------------------------------------------------------------------------------------------------------------
def build_meshes():
    """Every solid the diagrams draw, as triangles: 'W:' the head in W at fold travel 12, 'L:' the base in leaf-local,
    'B:' the follower detail in the leading blade's own frame."""
    import wings as Wg
    from build123d import Axis, Cylinder, Location, Solid, Plane
    from mesh import triangles
    loc = Wg.loc
    A = Wg.Parts()
    s = Wg.TRAVEL
    C = loc(Wg.cassette_mat(s))
    out = {}

    def put(key, shape, tol=0.05):
        t, _ = triangles(shape, tol, 0.2)
        out[key] = t.astype(np.float32)
        print(key, len(t), flush=True)

    def tube_z(x, y, z0, z1, od, idia):
        return Wg.tube(x, y, z0, z1, od, idia)

    # --- the head, W, fan folded
    put('W:block', A.block, 0.08)
    put('W:cap', A.cap)
    put('W:spread_servo', A.spread_servo)
    put('W:pinion16', A.pinion16.moved(loc(Wg.pinion16_mat(s))), 0.03)
    put('W:sector', A.sector, 0.05)
    for i, n in enumerate(Wg.RIB_NAMES):
        M = loc(Wg.rib_mat(i, s))
        put('W:blade_' + n, A.blade[i].moved(M))
        put('W:cam_' + n, A.cam[i].moved(C))
        x, y = Wg.PEG[i]
        (d, L), (hd, hh), (od, bore, (s0, s1)) = Wg.FOL_SCREW, Wg.FOL_HEAD, Wg.FOL_SLEEVE
        scr = Cylinder(hd / 2, hh, align=None).moved(Location((x, y, Wg.FOL_HEAD_TOP - hh))) + \
            Cylinder(d / 2, L, align=None).moved(Location((x, y, Wg.FOL_HEAD_TOP)))
        put('W:fol_screw_' + n, scr.moved(M), 0.02)
        put('W:fol_sleeve_' + n, Wg.tube(x, y, s0, s1, od, bore).moved(M), 0.02)
        # assembly shims (two): on the leading and middle blades, the fork's slot round the pivot post, its handle along
        # the blade, away from the follower (README step 4). The leading blade's is turned SHIM_TURN about the pivot:
        # square to its blade it overlaps the middle blade's follower (16.6 mm^3 at travel 12, either way round), which
        # hangs into the same 2.5 gap; turned -30 it clears every follower, spacer, plate, the rack and the block.
        if i < 2:
            sh = Wg.assembly_shim().moved(Location((-10.0, 0.0, Wg.PLATE_T))).rotate(Axis.Z, SHIM_TURN[i])
            put('W:shim_' + n, sh.moved(M))
    put('W:rack', Wg.rack_print().moved(C))
    put('W:cas_spacer', A.cas_spacer.moved(C))
    put('W:cas_clamp', A.cas_clamp.moved(C))
    for k, (x, y) in enumerate(Wg.CAR_BOLTS):
        put('W:car_bolt_%d' % k, Wg.csk_screw(x, y, Wg.CAR_Z[1], Wg.CAR_BOLT_LEN, up=False).moved(C), 0.02)
        z1 = Wg.CAS_SPACER_Z[1]
        put('W:cas_insert_%d' % k, stand_in_insert(Wg, x, y, z1 - Wg.STACK_INSERT[1], z1).moved(C), 0.02)
    # block hardware: the fan servo's two M2 x 8 and the arm's two M3 x 10 (head_hardware), the arm's three inserts
    for k, p in enumerate(Wg.servo_tab_holes(Wg.spread_servo_mat())):
        put('W:m2x8_%d' % k, Cylinder(1.0, 8.0, align=None).moved(Location((p[0], p[1], Wg.BLOCK_TOP - 5.5))) +
            Cylinder(1.9, 2.0, align=None).moved(Location((p[0], p[1], Wg.BLOCK_TOP + Wg.SERVO['tab_t']))), 0.02)
    zt = Wg.block_back_z(*Wg.ARM_TOP_X)
    for k, (x, y) in enumerate(Wg.ARM_SCREWS):
        put('W:m3x10_%d' % k, Wg.csk_screw(x, y, Wg.BLOCK_TOP, 10.0, up=False), 0.02)
        put('W:arm_insert_%d' % k, stand_in_insert(Wg, x, y, zt - 5.0, zt), 0.02)
    ax, az = Wg.TURNTABLE
    ins = Solid.make_cylinder(2.0, 5.0, Plane(origin=(ax, Wg.ARM_Y[1], az), z_dir=(0, -1, 0))) - \
        Solid.make_cylinder(1.25, 5.0, Plane(origin=(ax, Wg.ARM_Y[1], az), z_dir=(0, -1, 0)))
    put('W:arm_insert_tt', ins, 0.02)
    # columns (column_hardware)
    hw = Wg.column_hardware()
    for k, (x, y) in enumerate(Wg.COLUMNS):
        put('W:col_screw_%d' % k, Wg.csk_screw(x, y, Wg.BLOCK_THIN, 30.0, up=True), 0.02)
    for k, q in enumerate(hw['column_nuts'].solids()):
        put('W:col_nut_%d' % k, q, 0.02)
    sp = sorted(hw['pivot_spacers'].solids(), key=lambda q: q.bounding_box().min.Z)
    for k, q in enumerate(sp):
        put('W:pivot_spacer_%d' % k, q, 0.02)
    put('W:rear_spacer', hw['rear_spacer'], 0.02)
    put('W:top_spacer', hw['pivot_top_spacer'], 0.02)
    for k, q in enumerate(sorted(hw['pivot_bearings'].solids(), key=lambda q: q.bounding_box().min.Z)):
        put('W:tube_%d' % k, q, 0.02)
    for k, q in enumerate(sorted(hw['pivot_washers'].solids(), key=lambda q: q.bounding_box().min.Z)):
        put('W:washer_%d' % k, q, 0.02)

    # --- the base, leaf-local (the turntable axis is +z), swing folded
    beta = Wg.BETA_IN - Wg.SWING
    Li = np.linalg.inv(Wg.leaf_mat())
    put('L:cap_servo', Wg.cap_servo_local(), 0.08)
    put('L:swing_servo', Wg.servo_model().moved(loc(Li @ Wg.swing_servo_mat())))
    z0, z1 = Wg.FRAME_BLOCK['z']
    put('L:base_lower', Wg.base_lower_print().moved(Location((0, 0, z0))))
    top_t = dict(Wg.BASE_STACK)['top3']
    put('L:base_top3', Wg.base_plate_layers()['top3'].moved(Location((0, 0, z1 - top_t))))
    put('L:leaf', Wg.leaf_alu_flat().moved(Location((0, 0, -5.0))))
    for k, (x, y) in enumerate(Wg.LEAF_SCREWS):
        put('L:leaf_screw_%d' % k, Wg.csk_screw(x, y, -1.8, Wg.LEAF_SCREW_LEN, up=False), 0.02)
    for k, p in enumerate(Wg.tab_screws_local()):            # stand-in: M2 x 16 cap screw, head in the 2.2 counterbore
        zh = z1 - 2.2
        put('L:m2x16_%d' % k, Cylinder(1.9, 2.0, align=None).moved(Location((p[0], p[1], zh))) +
            Cylinder(1.0, 16.0, align=None).moved(Location((p[0], p[1], zh - 16.0))), 0.02)
    put('L:pinion24', Wg.pinion_socket(Wg.swing_pinion_part(), -4.8).moved(loc(Li @ Wg.pinion24_mat(beta))), 0.03)

    def along(r, a, b):
        return Cylinder(r, b - a, align=None).moved(Location((0, 0, a)))
    put('L:tt_screw', along(1.5, -5.6, 10.4) + along(2.75, -8.6, -5.6), 0.02)
    put('L:tt_sleeve', along(2.0, -5.1, -1.0) - along(1.55, -20, 20), 0.02)
    put('L:tt_washer', along(3.5, -5.6, -5.1) - along(1.6, -20, 20), 0.02)
    put('L:sector', A.sector.moved(loc(Li @ Wg.RY(beta))), 0.05)
    put('L:tt_insert', stand_in_insert(Wg, 0.0, 0.0, Wg.ARM_Y[1] + 10.0 - 5.0, Wg.ARM_Y[1] + 10.0), 0.02)
    Lc = np.linalg.inv(Wg.leaf_crown())
    put('L:mount', Wg.mount('R').moved(loc(Lc)), 0.05)
    hb = Wg.hanger_bolts_local()
    for tag in 'ab':
        put('L:hanger_bolt_' + tag, hb['hanger_bolt_' + tag], 0.02)
        put('L:hanger_nut_' + tag, hb['hanger_nut_' + tag], 0.02)
    for tag, (x, y) in zip('ab', Wg.base_plate_bolts_local()):   # stand-in: DIN 433 washer under each bolt head
        put('L:hanger_washer_' + tag, Wg.tube(x, y, z0 - 0.5, z0, 6.0, 3.2), 0.02)

    # --- the follower, in the leading blade's own frame (plate z 0..2, the follower hanging under it)
    x, y = Wg.PEG[0]
    (d, L), (hd, hh), (od, bore, (s0, s1)) = Wg.FOL_SCREW, Wg.FOL_HEAD, Wg.FOL_SLEEVE
    put('B:blade', A.blade[0], 0.04)
    put('B:screw', Cylinder(hd / 2, hh, align=None).moved(Location((x, y, Wg.FOL_HEAD_TOP - hh))) +
        Cylinder(d / 2, L, align=None).moved(Location((x, y, Wg.FOL_HEAD_TOP))), 0.01)
    put('B:sleeve', Wg.tube(x, y, s0, s1, od, bore), 0.01)
    put('B:paper', Wg.tube(x, y, -0.1, 0.0, 6.0, 2.2), 0.01)       # stand-in: the 0.1 paper shim
    return out


SHIM_TURN = (-30.0, 0.0)      # degrees about the pivot, leading and middle blade's shims (see build_meshes)


def stand_in_insert(Wg, x, y, z0, z1):
    """Stand-in for an M3 heat-set insert: a Ø4.0 brass tube, 3.0 bore (not modelled in wings.py)."""
    return Wg.tube(x, y, z0, z1, 4.0, 3.0)


def load_meshes(cache, rebuild=False):
    fn = os.path.join(cache, 'wing_assembly_meshes.npz')
    if os.path.exists(fn) and not rebuild:
        return {k: v for k, v in np.load(fn).items()}
    os.makedirs(cache, exist_ok=True)
    m = build_meshes()
    np.savez_compressed(fn, **m)
    return m


# ---------------------------------------------------------------------------------------------------------------
# Drawing: a painter's-algorithm render like tools/render.py (same cam(), same flat shading), but it also keeps which
# triangle won each pixel, so outlines can be drawn and every callout's leader lands on pixels of its own part that
# are actually visible.
# ---------------------------------------------------------------------------------------------------------------
def xf(tris, M):
    return tris @ M[:3, :3].T + M[:3, 3]


def mv(tris, d):
    return tris + np.asarray(d, np.float32)


def subdivide(t, max_edge):
    """Split big triangles (so the depth sort works on the long flat faces of plates)."""
    out = []
    while len(t):
        e = np.max(np.linalg.norm(t[:, [1, 2, 0]] - t, axis=2), axis=1)
        big = e > max_edge
        out.append(t[~big])
        t = t[big]
        if not len(t):
            break
        a, b, c = t[:, 0], t[:, 1], t[:, 2]
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        t = np.concatenate([np.stack(q, 1) for q in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
    return np.concatenate(out) if out else np.zeros((0, 3, 3), np.float32)


class Drawing:
    """items: list of (key, tris, rgb). Fits the projected parts into box (x0, y0, x1, y1) of a canvas."""

    def __init__(self, items, view, up, size, box, ss=2, light=(0.3, 0.4, 0.85), scale=None, anchor=None,
                 max_edge=4.0):
        self.R = cam(view, up)
        self.size, self.ss = size, ss
        keys, tris, cols = [], [], []
        for k, t, c in items:
            if len(t):
                keys.append(k)
                tris.append(subdivide(np.asarray(t, np.float64), max_edge))
                cols.append(c)
        self.keys = keys
        T = [t @ self.R.T for t in tris]
        allxy = np.concatenate([t.reshape(-1, 3)[:, :2] for t in T])
        lo, hi = allxy.min(0), allxy.max(0)
        bw, bh = box[2] - box[0], box[3] - box[1]
        self.scale = scale or min(bw / (hi[0] - lo[0]), bh / (hi[1] - lo[1]))
        mid = (lo + hi) / 2 if anchor is None else (np.asarray(anchor) @ self.R.T)[:2]
        self.off = np.array([(box[0] + box[2]) / 2 - mid[0] * self.scale, (box[1] + box[3]) / 2 + mid[1] * self.scale])
        L = np.array(light, float)
        L /= np.linalg.norm(L)
        W, H = size[0] * ss, size[1] * ss
        P, Z, C, PID, N = [], [], [], [], []
        for pid, (t, c) in enumerate(zip(T, cols)):
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
            nn = np.linalg.norm(n, axis=1)
            ok = nn > 1e-12
            t, n = t[ok], n[ok] / nn[ok][:, None]
            sh = 0.30 + 0.70 * np.abs(n @ L)
            p = np.empty((len(t), 3, 2))
            p[..., 0] = (self.off[0] + t[..., 0] * self.scale) * ss
            p[..., 1] = (self.off[1] - t[..., 1] * self.scale) * ss
            P.append(p)
            Z.append(t[..., 2].mean(1))
            C.append(np.clip(np.array(c)[None, :] * sh[:, None], 0, 1))
            PID.append(np.full(len(t), pid + 1))
            N.append(n)
        P, Z, C, PID, N = map(np.concatenate, (P, Z, C, PID, N))
        self.P, self.PID = P, PID
        o = np.argsort(Z)
        img = Image.new('I', (W, H), 0)
        d = ImageDraw.Draw(img)
        for i in o:
            p = P[i]
            d.polygon([(p[0, 0], p[0, 1]), (p[1, 0], p[1, 1]), (p[2, 0], p[2, 1])], fill=int(i) + 1)
        tri = np.asarray(img, np.int64)                    # 0 = background, else triangle index + 1
        self.tri = tri
        pid = np.zeros_like(tri)
        pid[tri > 0] = PID[tri[tri > 0] - 1]
        rgb = np.ones((H, W, 3))
        rgb[tri > 0] = C[tri[tri > 0] - 1]
        # outlines: where the part changes, or across a crease (normals > 35 deg apart)
        nrm = np.zeros((H, W, 3))
        nrm[tri > 0] = N[tri[tri > 0] - 1]
        edge = np.zeros((H, W), bool)
        for dy, dx in ((0, 1), (1, 0)):
            a = pid[:H - dy, :W - dx]
            b = pid[dy:, dx:]
            na, nb = nrm[:H - dy, :W - dx], nrm[dy:, dx:]
            e = (a != b) | ((a > 0) & (np.abs((na * nb).sum(2)) < math.cos(math.radians(35))))
            edge[:H - dy, :W - dx] |= e
        ink = np.array([0.18, 0.18, 0.20])
        rgb[edge] = rgb[edge] * 0.25 + ink * 0.75
        self.rgb = rgb                                     # supersampled
        self.pid = pid
        self.bg = pid == 0

    def project(self, p):
        q = np.asarray(p, float) @ self.R.T
        return np.array([self.off[0] + q[0] * self.scale, self.off[1] - q[1] * self.scale])

    def axis_line(self, a, b, dash=10, gap=7, col=(0.55, 0.55, 0.58), width=2):
        """A dashed line from a to b (3D), drawn only over the background (so it shows between parts, behind them)."""
        ss = self.ss
        pa, pb = self.project(a) * ss, self.project(b) * ss
        m = Image.new('L', (self.rgb.shape[1], self.rgb.shape[0]), 0)
        d = ImageDraw.Draw(m)
        L = np.linalg.norm(pb - pa)
        if L < 1:
            return
        u = (pb - pa) / L
        t = 0.0
        while t < L:
            e = min(t + dash * ss, L)
            d.line([tuple(pa + u * t), tuple(pa + u * e)], fill=255, width=width * ss)
            t = e + gap * ss
        mk = (np.asarray(m) > 0) & self.bg
        mk[:int(TOP * ss) - 10] = False                   # never into the title
        self.rgb[mk] = col

    def image(self):
        ss = self.ss
        im = Image.fromarray((np.clip(self.rgb, 0, 1) * 255).astype(np.uint8))
        return im.resize(self.size, Image.LANCZOS)

    def mask(self, keys):
        ks = [keys] if isinstance(keys, str) else keys
        ids = [self.keys.index(k) + 1 for k in ks if k in self.keys]
        return np.isin(self.pid, ids)

    def silhouette(self, key):
        """Pixels part `key` would cover with nothing in front of it."""
        m = Image.new('L', (self.rgb.shape[1], self.rgb.shape[0]), 0)
        d = ImageDraw.Draw(m)
        for p in self.P[self.PID == self.keys.index(key) + 1]:
            d.polygon([tuple(p[0]), tuple(p[1]), tuple(p[2])], fill=255)
        return np.asarray(m) > 0

    def visible(self, key):
        """The fraction of part `key`'s own silhouette that is actually seen."""
        if key not in self.keys:
            return 0.0
        sil = self.silhouette(key).sum()
        return float(self.mask(key).sum()) / max(sil, 1)

    def anchor(self, key, toward=None):
        """A visible point of part `key` (canvas px): deep inside its visible pixels, and of those, the one nearest
        `toward` (an x in canvas px), so leaders stay short."""
        from scipy.ndimage import distance_transform_edt
        m = self.mask(key)
        if not m.any():
            raise ValueError('part %s is not visible' % key)
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        dt = distance_transform_edt(np.pad(m[y0:y1, x0:x1], 1))[1:-1, 1:-1]
        lim = min(dt.max() * 0.6, 5.0 * self.ss)
        cy, cx = np.nonzero(dt >= max(lim, 1.0))
        if toward is None:
            k = np.argmax(dt[cy, cx])
        else:
            k = np.argmin(np.abs(cx + x0 - toward * self.ss) - 0.15 * dt[cy, cx])
        return np.array([(cx[k] + x0 + 0.5) / self.ss, (cy[k] + y0 + 0.5) / self.ss])

    def bbox(self):
        ys, xs = np.nonzero(~self.bg)
        s = self.ss
        return xs.min() / s, ys.min() / s, xs.max() / s, ys.max() / s


def text_size(d, txt, f):
    b = d.multiline_textbbox((0, 0), txt, font=f, spacing=4)
    return b[2] - b[0], b[3] - b[1]


def callouts(im, D, labels, left_x, right_x, top, bottom, f=None, gap=10, number=False, max_w=420):
    """labels: list of dict(text, keys, side ('L'/'R'/None), num). Places each label in the left or right column,
    sorted by its anchor's height and pushed apart so none overlap, and draws a leader to each of its keys."""
    f = f or font(20)
    d = ImageDraw.Draw(im)
    cx = (left_x + right_x) / 2
    rows = []
    for lab in labels:
        keys = lab['keys'] if isinstance(lab['keys'], (list, tuple)) else [lab['keys']]
        for k in keys:                                     # every key, not just the first: warn on a part mostly hidden
            v = D.visible(k)
            if v < 0.2:
                print('  MOSTLY HIDDEN: %s %.0f%% visible (%s)' % (k, 100 * v, (lab.get('text') or str(lab.get('num')))[:40]))
        hidden = [k for k in keys if not D.mask(k).any()]
        if hidden:
            print('  NOT VISIBLE, label dropped:', hidden, lab.get('text', '')[:40])
            keys = [k for k in keys if k not in hidden]
            if not keys:
                continue
        keys = [k for k in lab.get('lead', keys) if k in keys]   # leaders only to these (default: every key)
        a0 = [D.anchor(k) for k in keys]
        side = lab.get('side') or ('L' if np.mean([a[0] for a in a0]) < cx else 'R')
        tx = left_x if side == 'L' else right_x
        an = [D.anchor(k, toward=tx) for k in keys]
        if lab.get('at') is not None:
            an = [np.array(lab['at'], float)]
        txt = lab['text']
        if any(text_size(d, ln, f)[0] > max_w for ln in txt.split('\n')):   # too wide: reflow as one paragraph
            txt = wrap(d, txt.replace('\n', ' '), f, max_w)
        if number:
            txt = '%d' % lab['num']
        w, h = text_size(d, txt, f)
        if number:
            w = h = 34
        rows.append(dict(side=side, an=an, txt=txt, w=w, h=h, y=np.mean([a[1] for a in an]) - h / 2, lab=lab))
    tops = top if isinstance(top, tuple) else (top, top)
    for side, top in zip('LR', tops):
        col = sorted([r for r in rows if r['side'] == side], key=lambda r: np.mean([a[1] for a in r['an']]))
        for i, r in enumerate(col):
            r['y'] = max(r['y'], top if i == 0 else col[i - 1]['y'] + col[i - 1]['h'] + gap)
        for i in range(len(col) - 1, -1, -1):
            r = col[i]
            lim = bottom - r['h'] if i == len(col) - 1 else col[i + 1]['y'] - gap - r['h']
            r['y'] = min(r['y'], lim)
    for r in rows:
        x = left_x - r['w'] if r['side'] == 'L' else right_x
        y = r['y']
        ex = x + r['w'] + 8 if r['side'] == 'L' else x - 8
        ey = y + r['h'] / 2
        for a in r['an']:
            d.line([(ex, ey), (a[0], a[1])], fill=(40, 40, 45), width=3)
            d.ellipse([a[0] - 4, a[1] - 4, a[0] + 4, a[1] + 4], fill=(200, 40, 40), outline=(40, 40, 45))
        if number:
            d.ellipse([x, y, x + r['w'], y + r['h']], fill=(255, 255, 255), outline=(40, 40, 45), width=2)
            tw, th = text_size(d, r['txt'], f)
            d.text((x + (r['w'] - tw) / 2, y + (r['h'] - th) / 2 - 3), r['txt'], fill=(0, 0, 0), font=f)
        else:
            d.rectangle([x - 4, y - 3, x + r['w'] + 4, y + r['h'] + 7], fill=(255, 255, 255))
            d.multiline_text((x, y), r['txt'], fill=(0, 0, 0), font=f, spacing=4,
                             align='right' if r['side'] == 'L' else 'left')
    return rows


def title(im, head, sub=None):
    d = ImageDraw.Draw(im)
    d.text((30, 18), head, fill=(0, 0, 0), font=font(34, True))
    if sub:
        d.multiline_text((30, 64), sub, fill=(60, 60, 60), font=font(21), spacing=5)


def material_key(im, cols, xy):
    d = ImageDraw.Draw(im)
    f = font(18)
    x, y = xy
    d.text((x, y), 'Colours:', fill=(0, 0, 0), font=font(18, True))
    y += 26
    for name, c in MATERIAL_KEY:
        if c not in cols:
            continue
        d.rectangle([x, y + 2, x + 22, y + 20], fill=tuple(int(v * 255) for v in c), outline=(60, 60, 60))
        d.text((x + 30, y), name, fill=(0, 0, 0), font=f)
        y += 26
    return y


def notes(im, lines, xy, width=None, f=None, head=None):
    d = ImageDraw.Draw(im)
    f = f or font(19)
    x, y = xy
    if head:
        d.text((x, y), head, fill=(0, 0, 0), font=font(20, True))
        y += 30
    for ln in lines:
        d.multiline_text((x, y), ln, fill=(20, 20, 20), font=f, spacing=4)
        y += text_size(d, ln, f)[1] + 12
    return y



def colour(key):
    n = key.split(':', 1)[1]
    if n in ('block', 'cap_servo'):
        return OAK
    if n.startswith(('blade', 'cam_', 'cap', 'base_top3', 'mount', 'cas_clamp')) or n == 'leaf':
        return ALU
    if 'servo' in n:
        return SERVO_BLUE
    if n in ('sector', 'pinion16', 'pinion24', 'rack'):
        return GEAR
    if 'sleeve' in n or n.startswith(('tube', 'cas_insert', 'arm_insert', 'tt_insert')):
        return BRASS
    if n == 'paper':
        return PAPER
    if n.startswith(('fol_screw', 'car_bolt', 'm2', 'm3', 'col_', 'washer', 'tt_', 'leaf_screw', 'hanger', 'screw')):
        return STEEL
    return PLA


SIZE = (1800, 1350)
TOP = 150                    # below the title lines


class Fig:
    """One diagram: parts (key, tris), a view, labels."""

    def __init__(self, M, view, up=(0, 0, 1)):
        self.M, self.view, self.up = M, view, up
        self.items, self.axes = [], []

    def add(self, key, d=(0, 0, 0), tris=None, name=None, col=None, X=None, fade=0.0):
        t = self.M[key] if tris is None else tris
        if X is not None:
            t = xf(t, X)
        c = np.array(col or colour(key)) * (1 - fade) + fade
        self.items.append((name or key, mv(t, d), tuple(c)))
        if fade:
            self.faded = getattr(self, 'faded', set()) | {tuple(c)}

    def colours(self):
        return {c for _, _, c in self.items} - getattr(self, 'faded', set())

    def draw(self, box, size=SIZE, **kw):
        self.D = Drawing(self.items, self.view, self.up, size, box, **kw)
        for ax in self.axes:
            self.D.axis_line(*ax[:2], **(ax[2] if len(ax) > 2 else {}))
        self.im = self.D.image()
        return self.D



def save(im, name):
    fn = os.path.join(OUT, name)
    im.save(fn)
    print(fn)
    return fn


def head_offsets(layers, G, extra=None):
    """layers: list of (num, keys, text). Layer k is lifted k * G (k from 1), so each sits G over the one under it;
    extra {num: mm} opens a further gap under layer num (and so lifts every layer from it up)."""
    out, add = {}, 0.0
    for i, (num, keys, _) in enumerate(layers):
        add += (extra or {}).get(num, 0.0)
        for k in keys:
            out[k] = (i + 1) * G + add
    return out


# ---------------------------------------------------------------------------------------------------------------
# The diagrams
# ---------------------------------------------------------------------------------------------------------------
def clip_x(tris, xc):
    """The part of a closed mesh with x <= xc, the cut closed by a flat cap (the convex hull of the section)."""
    out, sec = [], []
    for t in np.asarray(tris, np.float64):
        d = t[:, 0] - xc
        inn = d <= 0
        n = inn.sum()
        if n == 3:
            out.append(t)
            continue
        if n == 0:
            continue
        poly = []
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]
            if d[i] <= 0:
                poly.append(a)
            if (d[i] <= 0) != (d[(i + 1) % 3] <= 0):
                q = a + (b - a) * (d[i] / (d[i] - d[(i + 1) % 3]))
                poly.append(q)
                sec.append(q)
        for i in range(1, len(poly) - 1):
            out.append(np.array([poly[0], poly[i], poly[i + 1]]))
    if sec:                                                # cap: convex hull of the section in (y, z)
        P = np.unique(np.round(np.array(sec)[:, 1:], 5), axis=0)
        P = P[np.lexsort((P[:, 1], P[:, 0]))]

        def cross2(a, b):
            return a[0] * b[1] - a[1] * b[0]

        def half(pts):
            h = []
            for p in pts:
                while len(h) >= 2 and cross2(h[-1] - h[-2], p - h[-2]) <= 0:
                    h.pop()
                h.append(p)
            return h
        hull = half(P)[:-1] + half(P[::-1])[:-1]
        c = np.mean(hull, axis=0)
        for i in range(len(hull)):
            a, b = hull[i], hull[(i + 1) % len(hull)]
            out.append(np.array([[xc, c[0], c[1]], [xc, a[0], a[1]], [xc, b[0], b[1]]]))
    return np.array(out, np.float32)


BLADE_CUT = 24.0              # 02: the blade drawn only to x 24 from its pivot (it is 89 long), with a break line


def fig_followers(M):
    F = Fig(M, (0.55, 0.62, -0.56))
    F.add('B:blade', tris=clip_x(M['B:blade'], BLADE_CUT))
    F.add('B:paper', (0, 0, -7))
    F.add('B:sleeve', (0, 0, -15))
    F.add('B:screw', (0, 0, -27))
    x, y = M['B:sleeve'].reshape(-1, 3)[:, :2].mean(0)
    F.axes.append(((x, y, -33), (x, y, 6)))
    D = F.draw((560, TOP + 40, 1240, SIZE[1] - 60), scale=22.0, anchor=(x + 9, y, -15))
    im = F.im
    # break line across the cut end: a zigzag over the cap, then a note
    bt = M['B:blade'].reshape(-1, 3)
    sec = bt[np.abs(bt[:, 0] - BLADE_CUT) < 1.5]
    y0, y1 = float(sec[:, 1].min()), float(sec[:, 1].max())
    pa, pb = D.project((BLADE_CUT, y0 - 1.5, 2.0)), D.project((BLADE_CUT, y1 + 1.5, 2.0))
    u = (pb - pa) / np.linalg.norm(pb - pa)
    nv = np.array([-u[1], u[0]])
    pts = [tuple(pa + (pb - pa) * i / 10 + nv * (8 if i % 2 else -8)) for i in range(11)]
    dz = ImageDraw.Draw(im)
    dz.line(pts, fill=(40, 40, 45), width=4, joint='curve')
    dz.multiline_text(tuple(max(pa, pb, key=lambda q: q[0]) + np.array([22, -12])), '(blade cut short:\nit runs on 65 more)', fill=(90, 90, 90), font=font(18))
    title(im, 'Step 1  Followers: one per blade (3 + 1 spare)',
          'Fit dry, then glue. Drawn: the leading blade from above, the follower exploded down its axis (it hangs under the blade,\n'
          'into the cam plate\'s slot). The middle and lower blades are the same.')
    callouts(im, D, [
        dict(text='blade (6061, 2.0). Follower hole: drill the T2 pilot 2.0 by hand,\nsquare to the blade; deburr, 0.1 chamfer at most', keys='B:blade', side='L'),
        dict(text='0.1 shim (printer paper) between sleeve and blade:\nsets the end play; pull it once the glue has cured', keys='B:paper', side='L'),
        dict(text='sleeve, 3.0 OD x 2.1 bore x 2.95\n(brass tube or printed PETG); grease bore and outside', keys='B:sleeve', side='R'),
        dict(text='M2 x 5 cap screw, 12.9 alloy steel (not A2)\nhead filed to Ø3.0-3.4 x 1.6 tall;\npushed UP through the sleeve into the hole', keys='B:screw', side='L'),
    ], 560, 1060, TOP + 250, SIZE[1] - 30)
    notes(im, ['1. File the head: a nut jammed on the thread, spin it in a drill\n    against a file; check it drops through a cut 3.5 slot.',
               '2. Grease the sleeve, slide it onto the screw, push the screw up\n    from the underside until snug, the paper shim in between\n    (set the play by the shim, not by the tip).',
               '3. Wick Loctite 638 in from the visible face, off the sleeve.',
               '4. Cure, pull the shim, file the tip flush; the sleeve must\n    spin and slide freely.'],
          (1000, SIZE[1] - 330), head='Sequence', f=font(18))
    # inset: where the follower is on the blade
    I = Drawing([('B:blade', M['B:blade'], ALU), ('B:sleeve', M['B:sleeve'], BRASS)], (0, 0, -1), (0, 1, 0), (520, 200),
                (20, 20, 500, 180))
    ii = I.image()
    p = I.project((x, y, 0))
    dd = ImageDraw.Draw(ii)
    dd.ellipse([p[0] - 14, p[1] - 14, p[0] + 14, p[1] + 14], outline=(200, 40, 40), width=3)
    dd.text((10, 2), 'whole blade, from above: follower hole circled', fill=(0, 0, 0), font=font(18))
    im.paste(ii, (30, TOP + 10))
    material_key(im, F.colours() | {PAPER}, (30, SIZE[1] - 140))
    return save(im, '02_followers.png')


def fig_block(M, Wg):
    F = Fig(M, (0.5, -0.8, -0.35))
    arm = (0, 0, -32)
    F.add('W:sector', arm)
    for k in (0, 1):
        F.add('W:arm_insert_%d' % k, (0, 0, -20))
    F.add('W:arm_insert_tt', (0, 14, -32))
    F.add('W:block')
    for k in (0, 1):
        F.add('W:m3x10_%d' % k, (0, 0, 13))
    F.add('W:spread_servo', (0, 0, 40))
    for k in (0, 1):
        F.add('W:m2x8_%d' % k, (0, 0, 66))
    for k in (0, 1):
        p = M['W:m3x10_%d' % k].reshape(-1, 3)[:, :2].mean(0)
        F.axes.append(((p[0], p[1], -48), (p[0], p[1], 13)))
        p = M['W:m2x8_%d' % k].reshape(-1, 3)[:, :2].mean(0)
        F.axes.append(((p[0], p[1], -6), (p[0], p[1], 70)))
    ax, az = Wg.TURNTABLE
    F.axes.append(((ax, -4, az - 32), (ax, 22, az - 32)))
    D = F.draw((470, TOP + 30, 1330, SIZE[1] - 40))
    im = F.im
    title(im, 'Step 2  Block: the arm first, then the fan servo',
          'Press the arm\'s three inserts, screw the arm on from the block\'s face (cam plate 0 covers these screws later),\n'
          'then drop the fan servo in and screw its tabs down before the 16T goes on (one tab screw is under the pinion).')
    callouts(im, D, [
        dict(text='oak block (full depth, 2026-12-13)\nthe arm nests in its back pocket', keys='W:block', side='L'),
        dict(text='turntable arm (sector, PLA)', keys='W:sector', side='L'),
        dict(text='2x M3 heat-set insert in the arm\'s top\n(for the block screws)', keys=['W:arm_insert_0', 'W:arm_insert_1'], side='R'),
        dict(text='1x M3 heat-set insert in the arm\'s top face over\nthe axis (for the turntable screw, step 9)', keys='W:arm_insert_tt', side='R'),
        dict(text='2x M3 x 10 countersunk, down from the\nblock\'s face into the arm\'s inserts', keys=['W:m3x10_0', 'W:m3x10_1'], side='R'),
        dict(text='fan servo (MG90S), into its pocket from the front,\ntabs on the block\'s face', keys='W:spread_servo', side='L'),
        dict(text='2x M2 x 8, through the tabs into\n1.6 pilots, 6 deep', keys=['W:m2x8_0', 'W:m2x8_1'], side='R'),
    ], 450, 1350, TOP + 20, SIZE[1] - 40)
    material_key(im, F.colours(), (30, SIZE[1] - 230))
    return save(im, '03_block.png')


HEAD_A = [
    (1, ['W:col_screw_0', 'W:col_screw_1'], '2x M3 x 30 countersunk, up through the block from its back: they stand as posts (pivot, rear). '
     'Their heads sit 14 deep in the Ø6.4 back counterbores (inset): tighten them in step 7 with a long 2.0 key'),
    (2, ['W:rear_spacer'], '21.55 spacer on the REAR post, foot down: it runs up to the cap, and all three cam plates\' '
     '6.4 guide slots slide down over it'),
    (3, ['W:pivot_spacer_0'], '3.45 spacer on the PIVOT post, foot down'),
    (4, ['W:cam_leading'], 'cam plate 0, down over both posts'),
    (5, ['W:washer_0'], 'M3 washer (DIN 433)'),
    (6, ['W:tube_0'], 'bearing tube (4 x 0.45 brass, 2.1)'),
    (7, ['W:blade_leading', 'W:fol_screw_leading', 'W:fol_sleeve_leading'], 'leading blade, its follower (drawn dropped out of its hole) into cam plate 0\'s slot'),
    (8, ['W:washer_1'], 'M3 washer'),
    (9, ['W:shim_leading'], 'assembly shim on the leading blade, slot round the pivot post, handle away from the follower, '
     'turned about 30° (as drawn) so it clears the middle blade\'s follower, which hangs into the same gap'),
    (10, ['W:pivot_spacer_1'], '3.9 spacer (pivot post)'),
    (11, ['W:cas_spacer', 'W:cas_insert_0', 'W:cas_insert_1'], 'cassette spacer (2 M3 inserts pressed in its top first) on cam plate 0\'s tab, holes over plate 0\'s two 3.0 holes'),
    (12, ['W:cam_middle'], 'cam plate 1: rests on the shim (pivot end) and the cassette spacer (tab)'),
]
HEAD_B = [
    (13, ['W:washer_2'], 'M3 washer'),
    (14, ['W:tube_1'], 'bearing tube'),
    (15, ['W:blade_middle', 'W:fol_screw_middle', 'W:fol_sleeve_middle'], 'middle blade, follower (drawn dropped) into cam plate 1\'s slot'),
    (16, ['W:washer_3'], 'M3 washer'),
    (17, ['W:rack'], 'rack (printed stand-in or 6061) on cam plate 1\'s tab, teeth toward the fan servo'),
    (18, ['W:shim_middle'], 'second assembly shim, on the middle blade, square to it (handle along the blade, away from the follower)'),
    (19, ['W:pivot_spacer_2'], '3.9 spacer (pivot post)'),
    (20, ['W:cam_lower'], 'cam plate 2'),
    (21, ['W:washer_4'], 'M3 washer'),
    (22, ['W:tube_2'], 'bearing tube'),
    (23, ['W:blade_lower', 'W:fol_screw_lower', 'W:fol_sleeve_lower'], 'lower blade, follower (drawn dropped) into cam plate 2\'s slot'),
    (24, ['W:washer_5'], 'M3 washer'),
    (25, ['W:top_spacer'], '1.0 top spacer (pivot post)'),
    (26, ['W:cas_clamp'], 'clamp (6061) on cam plate 2\'s tab: countersinks UP, wide side (6.25 from the holes) OUTBOARD'),
]
HEAD_BASE = ['W:block', 'W:spread_servo', 'W:m2x8_0', 'W:m2x8_1', 'W:m3x10_0', 'W:m3x10_1']   # the arm under the block: not drawn
HEAD_VIEW = (-0.5, 0.8, -0.28)
FOL_DROP = 7.0               # the followers are drawn this far out of their blades (under a blade they can't be seen)


def legend_panel(im, layers, x, y, w, head):
    d = ImageDraw.Draw(im)
    f = font(19)
    d.text((x, y), head, fill=(0, 0, 0), font=font(22, True))
    y += 36
    for num, _, txt in layers:
        lines = wrap(d, txt, f, w - 50)
        d.ellipse([x, y - 2, x + 28, y + 26], outline=(40, 40, 45), width=2)
        tw, _ = text_size(d, str(num), font(17))
        d.text((x + 14 - tw / 2, y + 2), str(num), fill=(0, 0, 0), font=font(17))
        d.multiline_text((x + 40, y), lines, fill=(20, 20, 20), font=f, spacing=3)
        y += text_size(d, lines, f)[1] + 14
    return y


def wrap(d, txt, f, w):
    out, line = [], ''
    for word in txt.split(' '):
        t = (line + ' ' + word).strip()
        if text_size(d, t, f)[0] > w and line:
            out.append(line)
            line = word
        else:
            line = t
    out.append(line)
    return '\n'.join(out)


def fig_head(M, part):
    G = 11.0
    F = Fig(M, HEAD_VIEW)
    for k in HEAD_BASE:
        F.add(k)
    if part == 'a':
        layers, done = HEAD_A, []
        off = head_offsets(layers[1:], G, {4: 14.0, 7: 9.0})   # wider gaps: under cam plate 0 (the 21.55 spacer shows
        #                                                  whole) and under the blade (its dropped follower)
        for k in layers[0][1]:
            F.add(k, (0, 0, -52))                      # the posts, below the block (they go in from the back)
    else:
        layers, done = HEAD_B, [k for _, ks, _ in HEAD_A for k in ks]
        off = head_offsets(layers, G, {15: 9.0, 23: 9.0})
        for k in done:
            F.add(k)
    for _, ks, _ in layers:
        for k in ks:
            if k in off:
                drop = FOL_DROP if k.startswith('W:fol_') else 0.0
                F.add(k, (0, 0, off[k] - drop))
                if k.startswith('W:fol_sleeve'):
                    x, y = M[k].reshape(-1, 3)[:, :2].mean(0)
                    F.axes.append(((x, y, off[k] - drop - 8), (x, y, off[k] + 3)))
    top = max(off.values()) + 22
    for x, y in ((0.0, 0.0), (-19.5, 8.0)):
        F.axes.append(((x, y, -64 if part == 'a' else -10), (x, y, top)))
    HS = (2100, 1500)
    D = F.draw((260, TOP + 10, 1180, HS[1] - 20), size=HS)
    im = F.im
    labs = [dict(text='', keys=ks, lead=[k for k in ks if not k.startswith(('W:fol_sleeve', 'W:cas_insert'))],
                 num=n, side='L') for n, ks, _ in layers]
    callouts(im, D, labs, D.bbox()[0] - 70, 2000, TOP + 10, HS[1] - 20, f=font(20, True), gap=6, number=True)
    if part == 'a':
        title(im, 'Steps 3-4 (a)  Head stack: block to cam plate 1, along the column axis',
              'Every cam plate comes DOWN over both posts (its guide slots are closed), with its blade in between.\n'
              'Order from the block up = the numbers. Followers face down, into the slot of the cam plate under them.')
    else:
        title(im, 'Step 4 (b)  Head stack: middle blade to the clamp',
              'Same view as (a); the part done in (a) is drawn assembled at the bottom. The shims hold each cam plate\'s pivot end\n'
              'at height (2.5 over the blade below) until the stack bolts are tight (step 5).')
    y = legend_panel(im, layers, 1260, TOP + 10, 800, 'In this order:')
    y = notes(im, ['At the bottom: ' + ('the block with the fan servo, done in step 2\n(the turntable arm under it is not drawn).'
                                        if part == 'a' else 'block to cam plate 1, assembled in (a).')], (1260, y + 10), f=font(19))
    if part == 'a':
        im.paste(block_back_inset(M, (780, 440)), (1250, y + 10))
    material_key(im, F.colours(), (1260, HS[1] - 230))
    return save(im, '04%s_head_stack.png' % part)


def block_back_inset(M, size):
    """The oak block from its back (from below), the two M3 x 30 seated: their heads at the bottom of the Ø6.4
    counterbores, 14 deep (block back z -22, the old back face at -8)."""
    import wings as Wg
    I = Drawing([('W:block', M['W:block'], OAK), ('W:col_screw_0', M['W:col_screw_0'], STEEL),
                 ('W:col_screw_1', M['W:col_screw_1'], STEEL)], (0.08, -0.12, 1.0), (0, 1, 0), size,
                (20, 50, size[0] - 330, size[1] - 10))
    ii = I.image()
    d = ImageDraw.Draw(ii)
    d.rectangle([0, 0, size[0] - 1, size[1] - 1], outline=(150, 150, 150))
    d.text((12, 8), 'Block from its BACK (step 3 and step 7):', fill=(0, 0, 0), font=font(20, True))
    zb = Wg.BLOCK_BOSS                                  # the full-depth block's back face
    for (x, y), nm in zip(Wg.COLUMNS, ('pivot', 'rear')):
        p = I.project((x, y, zb))
        d.ellipse([p[0] - 26, p[1] - 26, p[0] + 26, p[1] + 26], outline=(200, 40, 40), width=3)
    tx = size[0] - 310
    d.multiline_text((tx, 60), 'the two Ø6.4 counterbores\n(circled): each M3 x 30\'s\ncountersunk head sits at\nthe bottom, 14 deep.\n\n'
                     'Push the screws up from\nhere in step 3; tighten\nthem from here in step 7\nwith a long 2.0 hex key\n'
                     '(a short key won\'t reach).', fill=(20, 20, 20), font=font(19), spacing=4)
    return ii


PIN16_LIFT = 0.0             # the 16T, drawn on its spline, meshed (it goes on first)


def fig_rack_cap(M):
    F = Fig(M, HEAD_VIEW)
    for _, ks, _ in HEAD_A + HEAD_B:
        for k in ks:
            if not k.startswith('W:shim'):
                F.add(k)
    for k in HEAD_BASE:
        F.add(k)
    for k in ('W:shim_leading', 'W:shim_middle'):         # pulled out sideways, along its handle (away from the pivot)
        c = M[k].reshape(-1, 3)[:, :2].mean(0)
        u = c / np.linalg.norm(c)
        F.add(k, (36 * u[0], 36 * u[1], 0))
    for k in (0, 1):
        F.add('W:car_bolt_%d' % k, (0, 0, 40))
    F.add('W:pinion16', (0, 0, PIN16_LIFT))             # drawn on its spline: it goes on FIRST (see the subtitle)
    F.add('W:cap', (0, 0, 88))
    for k in (0, 1):
        F.add('W:col_nut_%d' % k, (0, 0, 76))
    # the paper strip between the rack's teeth and the 16T (stand-in, upright)
    import itertools
    x0, y0, y1, z0, z1 = -34.6, -6.0, 4.0, 8.5, 30.0      # at the mesh line, standing proud to pull
    q = np.array([[x0, y0, z0], [x0, y1, z0], [x0, y1, z1], [x0, y0, z1]], np.float32)
    F.items.append(('paper', np.array([[q[0], q[1], q[2]], [q[0], q[2], q[3]]]), PAPER))
    for k in (0, 1):
        p = M['W:car_bolt_%d' % k].reshape(-1, 3)[:, :2].mean(0)
        F.axes.append(((p[0], p[1], 18), (p[0], p[1], 60)))
    sp = M['W:pinion16'].reshape(-1, 3)[:, :2].mean(0)
    F.axes.append(((sp[0], sp[1], 0), (sp[0], sp[1], PIN16_LIFT + 14)))
    for x, y in ((0.0, 0.0), (-19.5, 8.0)):
        F.axes.append(((x, y, 22), (x, y, 108)))
    D = F.draw((470, TOP + 30, 1330, SIZE[1] - 40))
    im = F.im
    title(im, 'Steps 5-7  Rack-stack bolts, the 16T, the front cap: in the numbered order',
          'Fan folded (fan servo at its folded end: right 47, left 133). The 16T goes on FIRST (README step 6 before step 5):\n'
          'the rack is set against it. (The turntable arm under the block is not drawn.)')
    callouts(im, D, [
        dict(text='1. 16T pinion onto the fan servo\'s spline, fan\nfolded, meshed with the rack; horn screw in', keys='W:pinion16', side='L'),
        dict(text='2. 2x M3 x 20 countersunk, 1.0 ground off (19), Loctite 243,\nin loosely: down through clamp, plate 2, rack, plate 1 into\nthe cassette spacer\'s inserts; the shanks run on into\ncam plate 0\'s 3.0 holes', keys=['W:car_bolt_0', 'W:car_bolt_1'], side='L'),
        dict(text='3. strip of printer paper between rack and 16T: push\nthe rack toward the pinion, tighten the two M3 x 20\n(0.1-0.2 N·m), pull the paper out', keys='paper', side='L'),
        dict(text='rack (from step 4)', keys='W:rack', side='L'),
        dict(text='4. pull both assembly shims\nout sideways', keys=['W:shim_leading', 'W:shim_middle'], side='R'),
        dict(text='5. front cap (5 mm 6061) on, over\nboth posts', keys='W:cap', side='R'),
        dict(text='(the day before: epoxy the 2 square\nM3 nuts into the cap\'s pockets)', keys=['W:col_nut_0', 'W:col_nut_1'], side='R'),
        dict(text='6. tighten the two M3 x 30 (step 3) from the block\'s\nback: heads 14 deep in the Ø6.4 bores, long 2.0 key.\nUntil the stack stops rattling; swing each blade, back\noff if one stiffens (PETG tubes: snug only)', keys=['W:col_screw_0'], side='R'),
    ], 450, 1350, TOP + 20, SIZE[1] - 40)
    notes(im, ['7. Run the fan servo through its travel.'], (1350, SIZE[1] - 60), f=font(20, True))
    material_key(im, F.colours() | {PAPER}, (30, SIZE[1] - 260))
    return save(im, '05_rack_bolts_16T_cap.png')


TT_AXIS = dict(dash=22, gap=6, col=(0.25, 0.25, 0.30), width=3)     # the turntable axis: long dark dashes
# the turntable washer goes up on the M3 x 16 (Ø7 in the plate's and cap's Ø8.5 holes: laid on the plate it would drop
# through), so it is drawn threaded on the screw, just over its head (head top at -8.6 + dz)
BASE_EXPLODE = {'L:tt_screw': -46, 'L:tt_washer': -42, 'L:cap_servo': 0, 'L:swing_servo': 34, 'L:base_lower': 44,
                'L:base_top3': 58, 'L:m2x16_0': 84, 'L:m2x16_1': 84, 'L:leaf': 98,
                'L:leaf_screw_0': 124, 'L:leaf_screw_1': 124, 'L:leaf_screw_2': 124, 'L:tt_sleeve': 145,
                'L:pinion24': 136, 'L:sector': 158, 'L:tt_insert': 175}


BASE_VIEW = (0.356, -0.881, -0.33)    # turned 19° from the overview's so the leaf's screws stand clear of the turntable
                                       # axis on the page (3 mm or more apart; at (0.6, -0.7) one fell 0.9 from it)


def fig_base(M):
    F = Fig(M, BASE_VIEW)
    for k, dz in BASE_EXPLODE.items():
        F.add(k, (0, 0, dz))
    F.axes.append(((0, 0, -60), (0, 0, 190), TT_AXIS))
    sp = M['L:pinion24'].reshape(-1, 3)[:, :2].mean(0)
    F.axes.append(((sp[0], sp[1], 30), (sp[0], sp[1], 142)))
    for k in range(3):
        p = M['L:leaf_screw_%d' % k].reshape(-1, 3)[:, :2].mean(0)
        F.axes.append(((p[0], p[1], -20), (p[0], p[1], 124)))
    for k in range(2):
        p = M['L:m2x16_%d' % k].reshape(-1, 3)[:, :2].mean(0)
        F.axes.append(((p[0], p[1], -20), (p[0], p[1], 84)))
    D = F.draw((470, TOP + 20, 1330, SIZE[1] - 30))
    im = F.im
    title(im, 'Steps 8-9  Base: servo cap, plate, leaf, 25T, then the turntable',
          'Exploded along the turntable axis. Order matters: the LEAF, then the 25T, then the turntable (the sector covers\n'
          'two of the leaf\'s screws at every angle, the third is under the 25T). Swing servo at folded (right 28, left 152).')
    callouts(im, D, [
        dict(text='oak servo cap ("the big cap")', keys='L:cap_servo', side='L'),
        dict(text='swing servo (MG90S), into the cap,\ntabs in the cap\'s recesses', keys='L:swing_servo', side='L'),
        dict(text='printed lower layer (base_lower_print, PLA)\nepoxy between the layers (scuff the PLA)', keys='L:base_lower', side='L'),
        dict(text='3.0 aluminium top (base_plate_top3),\nepoxied onto the printed layer', keys='L:base_top3', side='L'),
        dict(text='2x M2 x 16, down through the plate and the\nservo tabs into the cap\'s recess floors', keys=['L:m2x16_0', 'L:m2x16_1'], side='L'),
        dict(text='aluminium leaf (leaf_alu). The left wing uses the\nprinted leaf for now: same shape, same screws', keys='L:leaf', side='R'),
        dict(text='3x M3 x 20 countersunk, down through the leaf and the\nplate into 2.5 pilots in the cap\'s ramp. They clamp the\nprinted layer: snug only; PLA creeps, so re-tighten them\nafter a day (easiest before the 25T and the turntable\ncover them)', keys=['L:leaf_screw_0', 'L:leaf_screw_1', 'L:leaf_screw_2'], side='R'),
        dict(text='25T swing pinion (Ø10.6 hub) onto the swing\nservo\'s spline, servo at folded; horn screw', keys='L:pinion24', side='L'),
        dict(text='turntable: sector hub (the head rides on its arm;\nmesh it with the wing folded)', keys='L:sector', side='R'),
        dict(text='M3 insert in the arm\'s top face (from step 2)', keys='L:tt_insert', side='R'),
        dict(text='sleeve (4 x 0.45 brass, 4.1) through the leaf', keys='L:tt_sleeve', side='L'),
        dict(text='M3 washer, ON the M3 x 16 under its head: it\ngoes up with the screw through the Ø8.5 holes\nand ends under the sleeve, under the leaf', keys='L:tt_washer', side='L'),
        dict(text='M3 x 16 socket head + washer, UP from below through\nthe cap\'s and plate\'s Ø8.5 holes, the sleeve and the hub,\ninto the insert (PETG sleeve: snug only; turn the wing\nthrough its swing)', keys='L:tt_screw', side='R'),
    ], 450, 1350, (TOP + 230, TOP + 10), SIZE[1] - 20)
    material_key(im, F.colours(), (30, TOP + 10))
    return save(im, '06_base_stack.png')


def crown_y_local():
    import wings as Wg
    return (np.linalg.inv(Wg.leaf_crown())[:3, :3] @ np.array([0.0, 1.0, 0.0]))


def fig_mount(M):
    F = Fig(M, (0.55, -0.75, -0.3))
    for k in ('L:cap_servo', 'L:swing_servo', 'L:base_lower', 'L:base_top3', 'L:leaf', 'L:leaf_screw_0', 'L:leaf_screw_1',
              'L:leaf_screw_2', 'L:m2x16_0', 'L:m2x16_1', 'L:pinion24', 'L:tt_screw', 'L:tt_sleeve', 'L:tt_washer'):
        F.add(k, fade=0 if k in ('L:base_top3', 'L:base_lower') else 0.55)     # the sector rides with the head: not drawn
    up = 34.0
    F.add('L:mount', (0, 0, up))
    yl = crown_y_local()
    F.add('L:hanger_nut_a', tuple(np.array([0, 0, up]) - 24 * yl))
    F.add('L:hanger_nut_b', tuple(np.array([0, 0, up]) + 24 * yl))
    F.add('L:hanger_washer_a', (0, 0, -10))
    F.add('L:hanger_washer_b', (0, 0, -10))
    F.add('L:hanger_bolt_a', (0, 0, -24))
    F.add('L:hanger_bolt_b', (0, 0, -24))
    for t in 'ab':
        p = M['L:hanger_bolt_' + t].reshape(-1, 3)[:, :2].mean(0)
        F.axes.append(((p[0], p[1], -42), (p[0], p[1], up + 12)))
        c = M['L:hanger_nut_' + t].reshape(-1, 3).mean(0) + np.array([0, 0, up])
        F.axes.append((tuple(c - 30 * yl), tuple(c + 30 * yl)))
    D = F.draw((470, TOP + 20, 1330, SIZE[1] - 120))
    im = F.im
    title(im, 'Step 10  On the crown: base plate to the mount\'s hanger',
          'The mount\'s web is already clamped on the crown (see the note). Nuts first, then offer the base up under the\n'
          'hanger\'s foot and bolt it from below. The head, and its turntable arm (the sector), are not drawn.')
    callouts(im, D, [
        dict(text='mount + hanger (6061, 10 plate)', keys='L:mount', side='R'),
        dict(text='square M3 nut A (DIN 562), slid into the back window\nfrom the BACK face, flats to the walls, ~1 proud', keys='L:hanger_nut_a', side='R'),
        dict(text='square M3 nut B, into the front window\nfrom the FRONT face, ~1 proud', keys='L:hanger_nut_b', side='L'),
        dict(text='base plate: the hanger foot\'s tongue sits in\nthe register pocket in its top', keys='L:base_top3', side='R'),
        dict(text='2x M3 washer (6 OD, DIN 433) under the heads:\nthey bear on the printed layer', keys=['L:hanger_washer_a', 'L:hanger_washer_b'], side='R'),
        dict(text='A: M3 x 14 socket head, into nut A (back\nwindow): FIRST. Up from below, Loctite 243', keys='L:hanger_bolt_a', side='R'),
        dict(text='B: M3 x 20 socket head, into nut B (front\nwindow): second. Up from below, Loctite 243', keys='L:hanger_bolt_b', side='L'),
    ], 450, 1350, TOP + 10, SIZE[1] - 140)
    notes(im, ['Torque: 0.2 N·m at most (the nuts bear on two lines of the window fillets; more would coin them;\n'
               'on soft plate, finger tight). With the printed lower layer: snug only, and re-tighten all five that clamp it (these two and\n'
               'the leaf\'s three, step 9) after a day: PLA creeps. Nothing is drilled into the hub covers.',
               'Not drawn (not in wings.py): the mount\'s 2.0 web goes over the straight arm\'s tab, in the saddle\'s recess, under the eye back\n'
               'plate\'s ear, clamped by the ear bolts: inner M3 x 12, then outer M3 x 16 through the hub cover. Step 11: leave a lead loop round the axle.'],
          (30, SIZE[1] - 132), f=font(18))
    y = material_key(im, F.colours(), (30, TOP + 10))
    ImageDraw.Draw(im).multiline_text((30, y + 6), 'Faded: the base, as built\nin steps 8-9 (oak cap, servo,\nleaf, 25T, turntable screw)',
                                      fill=(90, 90, 90), font=font(18), spacing=4)
    return save(im, '07_mount.png')


def fig_overview(M, Wg):
    beta = Wg.BETA_IN - Wg.SWING
    X = np.linalg.inv(Wg.leaf_mat()) @ Wg.RY(beta)
    F = Fig(M, (0.6, -0.7, -0.33))
    head_up = 70.0
    head = [k for k in M if k.startswith('W:') and not k.startswith('W:shim')]
    for k in head:
        F.add(k, (0, 0, head_up), X=X)
    base = ['L:cap_servo', 'L:swing_servo', 'L:base_lower', 'L:base_top3', 'L:leaf', 'L:leaf_screw_0', 'L:leaf_screw_1',
            'L:leaf_screw_2', 'L:m2x16_0', 'L:m2x16_1', 'L:pinion24']
    for k in base:
        F.add(k)
    F.add('L:tt_screw', (0, 0, -40))
    F.add('L:tt_washer', (0, 0, -36))                  # on the screw, just over its head (it goes up with the screw)
    F.add('L:tt_sleeve', (0, 0, 28))
    up = 48.0
    F.add('L:mount', (0, 0, up))
    for t in 'ab':
        F.add('L:hanger_nut_' + t, (0, 0, up))
        F.add('L:hanger_washer_' + t, (0, 0, -14))
        F.add('L:hanger_bolt_' + t, (0, 0, -30))
        p = M['L:hanger_bolt_' + t].reshape(-1, 3)[:, :2].mean(0)
        F.axes.append(((p[0], p[1], -50), (p[0], p[1], up)))
    F.axes.append(((0, 0, -55), (0, 0, head_up + 15)))
    D = F.draw((470, TOP + 20, 1330, SIZE[1] - 40))
    im = F.im
    title(im, 'Overview  One wing (the right), its sub-assemblies pulled apart',
          'The left wing is the mirror image (its base plate reaches 21 back to its hanger). Assembly pose: fan folded, swing folded.\n'
          'Build the head (steps 1-7) and the base (8-9) apart, join them at the turntable (9), then hang the base on the mount (10).')
    callouts(im, D, [
        dict(text='HEAD (steps 1-7)\noak block, cam plates, blades, rack stack,\nfan servo + 16T, front cap; the turntable\narm (sector) is screwed to the block in step 2', keys='W:cap', side='L'),
        dict(text='sector hub: the head\'s side of the turntable', keys='W:sector', side='L'),
        dict(text='TURNTABLE joint (step 9)\nsleeve down through the leaf', keys=['L:tt_sleeve'], side='L'),
        dict(text='M3 x 16 + washer (on the screw, under\nits head), up from below through the base,\nthe sleeve and the hub (step 9)', keys=['L:tt_screw', 'L:tt_washer'], side='L'),
        dict(text='BASE (steps 8-9)\noak servo cap + swing servo, base plate\n(3.0 aluminium on the printed layer),\naluminium leaf, 25T swing pinion', keys='L:base_top3', side='L'),
        dict(text='MOUNT + HANGER (step 10)\n6061, clamped on the crown under the ear', keys='L:mount', side='R'),
        dict(text='hanger bolts M3 x 14 (A, back) + M3 x 20 (B)\nwith washers, up into square nuts (step 10)', keys=['L:hanger_bolt_a', 'L:hanger_bolt_b'], side='R'),
    ], 450, 1350, TOP + 10, SIZE[1] - 30)
    material_key(im, F.colours(), (SIZE[0] - 330, TOP))
    return save(im, '01_overview.png')


def sheet(files):
    ims = [Image.open(f).convert('RGB') for f in files]
    tw, th = 900, 680
    cols = 3
    rows = (len(ims) + cols - 1) // cols
    S = Image.new('RGB', (cols * tw, rows * th + 70), (255, 255, 255))
    ImageDraw.Draw(S).text((20, 15), 'Wing assembly (right wing; the left is its mirror): README "Assembly (each wing)", steps 1-11',
                           fill=(0, 0, 0), font=font(30, True))
    for i, im in enumerate(ims):
        im = im.copy()
        im.thumbnail((tw - 16, th - 16), Image.LANCZOS)
        x, y = (i % cols) * tw + (tw - im.size[0]) // 2, 70 + (i // cols) * th + (th - im.size[1]) // 2
        S.paste(im, (x, y))
        ImageDraw.Draw(S).rectangle([x - 1, y - 1, x + im.size[0], y + im.size[1]], outline=(180, 180, 180))
    fn = save(S, '00_sheet.png')
    pdf = os.path.join(OUT, 'assembly_diagrams.pdf')
    ims[0].save(pdf, save_all=True, append_images=ims[1:], resolution=150)
    print(pdf)
    return fn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cache', default=os.path.expanduser('~/.cache/crown-wing-diagrams'))
    ap.add_argument('--rebuild', action='store_true')
    ap.add_argument('--only', default='')
    a = ap.parse_args()
    M = load_meshes(a.cache, a.rebuild)
    import wings as Wg
    os.makedirs(OUT, exist_ok=True)
    only = set(a.only.split(',')) - {''}
    jobs = [('01', lambda: fig_overview(M, Wg)), ('02', lambda: fig_followers(M)), ('03', lambda: fig_block(M, Wg)),
            ('04a', lambda: fig_head(M, 'a')), ('04b', lambda: fig_head(M, 'b')), ('05', lambda: fig_rack_cap(M)),
            ('06', lambda: fig_base(M)), ('07', lambda: fig_mount(M))]
    files = []
    for tag, fn in jobs:
        if not only or tag in only:
            files.append(fn())
    if not only:
        sheet(files)


if __name__ == '__main__':
    main()
