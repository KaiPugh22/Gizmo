"""
What-if A (2026-12-13): the turntable arm in 5 mm 6061, cut lying flat, with the half gear PRINTED as its own part that
the arm sits in and is screwed to. README.md beside this file has the why.

    ~/.local/share/crown-cad/bin/python -I arm_A.py [build|check|all]

build: STEP + STL of each new part, in its making pose (flat, Z up) and placed in the swinging frame W; parts.json.
check: the new parts against Parts().swinging(s) and Parts().base(beta) from 6 deg past out to 6 deg past in, and the
       25T against the printed gear (wings_check.gear_mesh's test). Writes check_A.json here, nothing else.
Imports wings and wings_check read-only; nothing is monkeypatched on disk.
"""
import json
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WINGS = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, WINGS)
import wings as Wg  # noqa: E402
from build123d import (Box, Compound, Cylinder, Location, Solid, Plane, extrude, export_step, export_stl,  # noqa: E402
                       offset, Kind, Face)

AX = Wg.TURNTABLE                     # W (x, z) of the turntable axis (along W +y)
ALU_T = 5.0                           # 6061 sheet
ALU_Y = (Wg.ARM_SCREWS[0][1] - ALU_T / 2, Wg.ARM_SCREWS[0][1] + ALU_T / 2)   # -5.5..-0.5: centred on the block's screws
ROOT_R = 7.5                          # the arm's round end about the axis
TOP_X = Wg.ARM_TOP_X                  # -31..-11, as the printed arm (the block's pocket was cut round it + 0.3)
TOP_Z = Wg.block_back_z(*TOP_X)       # -8, the pocket's ceiling the arm's top bears on
TOP_H = Wg.ARM_TOP_H                  # 6 full width
# nut windows for the block's two M3 x 10 countersunk screws (square nut DIN 562, 5.5 x 1.8)
NUT = dict(a=5.5, t=1.8)
WIN = dict(w=5.8, h=3.2, r=1.0, bridge=1.2, neck=3.6)  # T9 (2.0) cuts them: R 1.0 corners; 0.4 under the M3 x 10's tip
TT_NUT_AF, TT_NUT_T, TT_POCKET = 5.5, 2.4, 2.5      # the turntable screw's hex nut, in a T9 hex pocket (wings NUT_AF 5.9)
# the printed gear
GEAR_Y0 = Wg.SWING_GEAR['face'][0] - 10.0          # -11: her hub's underside, the print bed (sector-local z -1)
GEAR_TEETH_TOP = Wg.SWING_GEAR['face'][1] - 10.0   # -7
RIM_TOP = ALU_Y[0] + 2.0                           # -3.5: the pocket the arm sits in is 2.0 deep
POCKET_GAP = 0.1
SADDLE_WALL = 1.8                                  # printed wall round the arm's sides (offset of the arm outline)
SADDLE_ZMAX = Wg.BLOCK_BOSS - 1.0                  # -23: 1.0 under the oak block's back
LOWER_R = 9.8                                      # the printed body's radius on the toothed side (the 25T's tips come to r 10.55)
INSERT = (4.0, 4.0)                                # M3 heat-set insert seat: diameter, depth
CSK_D = Wg.CSK_D                                   # 6.3
PACKER_T = 2.2                                     # printed packer between the arm's +y face and the pocket's +y wall (y 1.8)
OUT_DIR = HERE


# ---------------------------------------------------------------------------------------------------------------
# 2D (u, v) = W (x, z) faces on Plane.XY, and prisms along W +y
# ---------------------------------------------------------------------------------------------------------------
ROT = Location((0, 0, 0), (90, 0, 0))      # (u, v, w) -> (u, -w, v): W x = u, W z = v, W y = -w


def prism(face, y0, y1):
    return extrude(face, y1 - y0).moved(Location((0, 0, -y1))).moved(ROT)


def F(pts):
    return Wg.poly_face(pts)


def disc(c, r, n=96):
    return F(Wg.circle_pts(c, r, n))


def ff(s):
    """first face of a 2D result"""
    if isinstance(s, Face):
        return s
    fs = s.faces()
    return fs[0] if len(fs) == 1 else s


def rrect(x0, z0, x1, z1, r):
    return F(Wg.round_rect(x0, z0, x1, z1, r))


def arm_face():
    x0, x1 = TOP_X
    pts = Wg.hull(Wg.circle_pts(AX, ROOT_R, 96) + [(x0, TOP_Z - TOP_H), (x1, TOP_Z - TOP_H), (x1, TOP_Z), (x0, TOP_Z)])
    return ff(F(pts) & F(Wg.arm_clip()))


def windows():
    """Per block screw: the window the square nut sits in and the neck the screw comes down."""
    out = []
    for x, _ in Wg.ARM_SCREWS:
        ceil = TOP_Z - WIN['bridge']
        out.append(rrect(x - WIN['w'] / 2, ceil - WIN['h'], x + WIN['w'] / 2, ceil, WIN['r']))
        out.append(F([(x - WIN['neck'] / 2, ceil - 0.5), (x + WIN['neck'] / 2, ceil - 0.5),
                      (x + WIN['neck'] / 2, TOP_Z + 1.0), (x - WIN['neck'] / 2, TOP_Z + 1.0)]))
    return out


def gear_bolts():
    """Two M3 countersunk screws, gear to arm, on the toothless side above the axis: the pair that leaves the most
    wall to both the arm's edge (round the 6.3 countersink) and the saddle's (round the 4.0 insert), 8 apart, and
    clear of the turntable nut's pocket (picked by a grid search, README "Gear to arm")."""
    return [(-33.3, -27.6), (-25.0, -27.0)]


def hex_face(c, af, r=0.0):
    R = af / math.sqrt(3)
    return F([(c[0] + R * math.cos(math.radians(30 + 60 * k)), c[1] + R * math.sin(math.radians(30 + 60 * k)))
              for k in range(6)])


def ycyl(x, z, r, y0, y1):
    return Cylinder(r, y1 - y0, align=None).moved(Location((x, -y1, z)) if False else Location((0, 0, 0))).moved(
        Location((x, z, -y1))).moved(ROT)


def ycone(x, z, r_top, r_bot, y_top, depth):
    """A countersink opening at W y_top, narrowing toward -y."""
    c = Solid.make_cone(r_top, r_bot, depth, Plane(origin=(x, z, -y_top), z_dir=(0, 0, 1)))
    return c.moved(ROT)


# ---------------------------------------------------------------------------------------------------------------
# Parts, in W
# ---------------------------------------------------------------------------------------------------------------
def arm_alu():
    a = arm_face()
    body = prism(a, *ALU_Y)
    for w in windows():
        body = body - prism(w, ALU_Y[0] - 1, ALU_Y[1] + 1)
    ax, az = AX
    body = body - ycyl(ax, az, 1.7, -20, 20)                                         # turntable screw, 3.4
    body = body - prism(hex_face(AX, TT_NUT_AF + 0.4), ALU_Y[1] - TT_POCKET, ALU_Y[1] + 1)   # its nut (T9 cuts 5.9)
    for x, z in gear_bolts():
        body = body - ycyl(x, z, 1.7, -20, 20)
        body = body - ycone(x, z, CSK_D / 2, 1.7, ALU_Y[1], (CSK_D - 3.4) / 2) - ycyl(x, z, CSK_D / 2, ALU_Y[1], ALU_Y[1] + 3)
    return body


def toothless_wedge(r=40.0):
    """W (x, z) wedge of the half gear's toothless arc (sector-local 210..348 deg), from the axis."""
    M = Wg.sector_mat()
    pts = [tuple(AX)]
    for a in np.linspace(214.0, 344.0, 40):
        p = M @ np.array([r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), 0, 1])
        pts.append((p[0], p[2]))
    return F(pts)


def saddle_face():
    a = arm_face()
    big = ff(offset(a, SADDLE_WALL, kind=Kind.ARC))
    below = F([(-120, -120), (120, -120), (120, SADDLE_ZMAX), (-120, SADDLE_ZMAX)])
    up = ff(big & below & toothless_wedge())
    return ff(up + disc(AX, LOWER_R))


def gear_print():
    sec = Wg.swing_sector_teeth().moved(Wg.loc(Wg.sector_mat()))     # the 23T teeth and her hub disc, exactly as now
    body = sec + prism(saddle_face(), GEAR_Y0, RIM_TOP)
    pocket = ff(offset(arm_face(), POCKET_GAP, kind=Kind.ARC))
    body = body - prism(pocket, ALU_Y[0], 10.0)
    ax, az = AX
    body = body - ycyl(ax, az, 1.7, -40, 40)                                         # turntable screw, M3 clear
    for x, z in gear_bolts():
        body = body - ycyl(x, z, INSERT[0] / 2, ALU_Y[0] - INSERT[1], ALU_Y[0] + 0.01)   # insert seat
        body = body - ycyl(x, z, 1.6, GEAR_Y0 - 1, ALU_Y[0])                            # screw tip room, through
    return body


def packer_print():
    """PLA strip on the arm's +y face under the block: the block rests on it (W +y is up on the head)."""
    top = F([(-120, -18.0), (120, -18.0), (120, TOP_Z), (-120, TOP_Z)])
    f = ff(arm_face() & top)
    body = prism(f, ALU_Y[1], ALU_Y[1] + PACKER_T)
    for x, _ in Wg.ARM_SCREWS:                    # the nuts stand 0.25 proud of the 5.0 plate
        ceil = TOP_Z - WIN['bridge']
        body = body - prism(F(Wg.round_rect(x - 3.4, ceil - WIN['h'] - 0.3, x + 3.4, ceil + 0.3, 0.5)), -10, 10)
    return body


def hardware():
    """The new loose parts: square nuts in the windows, the turntable nut, the two gear screws (M3 x 10 csk)."""
    out = {}
    nuts = []
    for x, y in Wg.ARM_SCREWS:
        ceil = TOP_Z - WIN['bridge']
        # the nut's top corners rest on the window's R 1.0 corners: dz below the ceiling
        dx = NUT['a'] / 2 - (WIN['w'] / 2 - WIN['r'])
        dz = WIN['r'] - math.sqrt(max(WIN['r'] ** 2 - dx ** 2, 0.0))
        zt = ceil - dz - 0.02                     # (0.02 so the model's nut and window only touch)
        n = Box(NUT['a'], NUT['a'], NUT['t'], align=None).moved(Location((x - NUT['a'] / 2, y - NUT['a'] / 2, zt - NUT['t'])))
        nuts.append(n - Cylinder(1.5, 10, align=None).moved(Location((x, y, zt - 5))))
    out['arm_nuts'] = Compound(nuts)
    ax, az = AX
    tn = prism(hex_face(AX, TT_NUT_AF), ALU_Y[1] - TT_POCKET + 0.05, ALU_Y[1] - TT_POCKET + 0.05 + TT_NUT_T)
    out['turntable_nut'] = tn - ycyl(ax, az, 1.5, -20, 20)
    scr = []
    for x, z in gear_bolts():
        h = (CSK_D - 0.3 - 3.0) / 2
        s = ycone(x, z, (CSK_D - 0.3) / 2, 1.5, ALU_Y[1], h) + ycyl(x, z, 1.5, ALU_Y[1] - 10.0, ALU_Y[1] - h + 0.01)
        scr.append(s)
    out['gear_screws'] = Compound(scr)
    return out


def new_parts():
    d = dict(arm_alu=arm_alu(), gear_print=gear_print(), packer_print=packer_print())
    d.update(hardware())
    return d


FLAT = Location((0, 0, 0), (90, 0, 0))   # W -> making pose: W +y up (Z), W x -> X, W z -> -Y


def making(s):
    s = s.moved(Location((0, 0, 0), (90, 0, 0)))
    bb = s.bounding_box()
    return s.moved(Location((-bb.min.X, -bb.min.Y, -bb.min.Z)))


def build():
    P = new_parts()
    os.makedirs(os.path.join(OUT_DIR, 'step'), exist_ok=True)
    os.makedirs(os.path.join(OUT_DIR, 'stl'), exist_ok=True)
    rep = {}
    for k, v in P.items():
        export_step(v, os.path.join(OUT_DIR, 'step', k + '_W.step'))
        export_stl(v, os.path.join(OUT_DIR, 'stl', k + '_W.stl'), tolerance=0.02, angular_tolerance=0.1)
        if k in ('arm_alu', 'gear_print', 'packer_print'):
            m = making(v)
            export_step(m, os.path.join(OUT_DIR, 'step', k + '.step'))
            export_stl(m, os.path.join(OUT_DIR, 'stl', k + '.stl'), tolerance=0.02, angular_tolerance=0.1)
            bb = m.bounding_box()
            rep[k] = dict(volume_mm3=round(v.volume, 1), making_size=[round(bb.max.X - bb.min.X, 2),
                          round(bb.max.Y - bb.min.Y, 2), round(bb.max.Z - bb.min.Z, 2)])
        bw = v.bounding_box()
        rep.setdefault(k, {})['W_bbox'] = [[round(c, 2) for c in (bw.min.X, bw.min.Y, bw.min.Z)],
                                           [round(c, 2) for c in (bw.max.X, bw.max.Y, bw.max.Z)]]
    old = Wg.sector_part()
    rep['sector_printed_now'] = dict(volume_mm3=round(old.volume, 1))
    rep['gear_bolts_W_xz'] = [[round(c, 2) for c in p] for p in gear_bolts()]
    rep['arm_y'] = ALU_Y
    # 2D sections for the picture (W x, z outlines) and triangles
    pic = {}
    for k, v in P.items():
        verts, tris = v.tessellate(0.05, 0.3)
        pic[k] = np.array([[(verts[i].X, verts[i].Y, verts[i].Z) for i in t] for t in tris], dtype=np.float32)
    A = Wg.Parts()
    for k in ('block', 'leaf'):
        pass
    sw = A.swinging(Wg.TRAVEL)
    for k in ('block', 'turntable_screw', 'turntable_sleeve', 'turntable_washer', 'head_screws'):
        verts, tris = sw[k].tessellate(0.1, 0.3)
        pic['ctx_' + k] = np.array([[(verts[i].X, verts[i].Y, verts[i].Z) for i in t] for t in tris], dtype=np.float32)
    b = A.base(Wg.BETA_IN - Wg.SWING)
    for k in ('pinion24', 'leaf'):
        verts, tris = b[k].tessellate(0.1, 0.3)
        pic['ctx_' + k] = np.array([[(verts[i].X, verts[i].Y, verts[i].Z) for i in t] for t in tris], dtype=np.float32)
    verts, tris = old.tessellate(0.1, 0.3)
    pic['old_sector'] = np.array([[(verts[i].X, verts[i].Y, verts[i].Z) for i in t] for t in tris], dtype=np.float32)
    np.savez_compressed(os.path.join(OUT_DIR, 'picture_tris.npz'), **pic)
    with open(os.path.join(OUT_DIR, 'parts.json'), 'w') as f:
        json.dump(rep, f, indent=1)
    print(json.dumps(rep, indent=1))
    return rep


# ---------------------------------------------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------------------------------------------
def _wc():
    import importlib.util
    spec = importlib.util.spec_from_file_location('wings_check_ro', os.path.join(WINGS, 'wings_check.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)          # defines functions only; its OUT is never written from here
    return m


NEW_SWINGING = ('arm_alu', 'gear_print', 'packer_print', 'arm_nuts', 'turntable_nut', 'gear_screws')


def swinging_new(A, P, s):
    sw = A.swinging(s)
    sw.pop('sector')
    sw.update(P)
    return sw


def chunk_base(betas):
    wc = _wc()
    A = Wg.Parts()
    P = new_parts()
    Mb = Wg.loc(Wg.T_base())
    rows = []
    for beta in betas:
        Ms = Wg.loc(Wg.swing_mat(beta))
        bs = {k: v.moved(Mb) for k, v in A.base(beta).items()}
        for a in NEW_SWINGING:
            sa = P[a].moved(Ms)
            for b, sb in bs.items():
                if wc.bbox_gap(sa, sb) > 3.0:
                    continue
                d, v = wc.clearance(sa, sb)
                rows.append(dict(beta=round(beta, 2), a=a, b=b, dist=round(d, 4), clash=round(v, 4)))
        # the gear mesh, as wings_check.gear_mesh: clear, and held: turned 3 deg either way the 25T hits a tooth
        g = P['gear_print']
        p24 = A.pinion24.moved(Wg.loc(Wg.pinion24_mat(beta)))
        d1, v1 = wc.clearance(g, p24)
        held = all(wc.clearance(g, A.pinion24.moved(Wg.loc(Wg.pinion24_mat(beta, phase=Wg.MESH['pinion24'] + dd))),
                                False)[0] < 1e-6 for dd in (-3, 3))
        rows.append(dict(beta=round(beta, 2), a='gear_print', b='pinion24(mesh)', dist=round(d1, 4), clash=round(v1, 4),
                         in_mesh=held))
    return rows


def chunk_internal(svals):
    wc = _wc()
    A = Wg.Parts()
    P = new_parts()
    rows = []
    for s in svals:
        sw = swinging_new(A, P, s)
        for a in NEW_SWINGING:
            for b in sorted(sw):
                if b == a or (b in NEW_SWINGING and b < a):
                    continue
                if wc.bbox_gap(sw[a], sw[b]) > 3.0:
                    continue
                d, v = wc.clearance(sw[a], sw[b])
                rows.append(dict(s=round(s, 2), a=a, b=b, dist=round(d, 4), clash=round(v, 4)))
    return rows


def check():
    from multiprocessing import Pool
    t0 = time.time()
    lo, hi = Wg.BETA_OUT - 6.0, Wg.BETA_IN + 6.0
    betas = list(np.linspace(lo, hi, 33)) + [Wg.BETA_OUT, Wg.BETA_IN - Wg.SWING, Wg.BETA_IN]
    chunks = [betas[k::6] for k in range(6)]
    with Pool(7) as pool:
        ri = pool.apply_async(chunk_internal, ([0.0, 6.0, 12.0],))
        rb = pool.map(chunk_base, chunks)
        internal = ri.get()
    base = sorted((r for c in rb for r in c), key=lambda r: (r['a'], r['b'], r['beta']))

    def least(rows):
        m = {}
        for r in rows:
            k = (r['a'], r['b'])
            if k not in m or r['dist'] < m[k]['dist'] or r['clash'] > m[k]['clash']:
                m[k] = r
        return sorted(m.values(), key=lambda r: r['dist'])
    mesh = [r for r in base if r['b'] == 'pinion24(mesh)']
    out = dict(beta_range=[lo, hi], poses=len(betas), s_values=[0, 6, 12],
               internal_least=least(internal), base_least=least([r for r in base if r['b'] != 'pinion24(mesh)']),
               mesh=dict(least=min(r['dist'] for r in mesh), most=max(r['dist'] for r in mesh),
                         clash=max(r['clash'] for r in mesh), not_in_mesh=[r['beta'] for r in mesh if not r['in_mesh']]),
               clashes=[r for r in internal + base if r['clash'] > 1e-3], seconds=round(time.time() - t0, 1))
    with open(os.path.join(OUT_DIR, 'check_A.json'), 'w') as f:
        json.dump(out, f, indent=1)
    print(json.dumps(dict(out, internal_least=out['internal_least'][:12], base_least=out['base_least'][:12]), indent=1))
    return out


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if what in ('build', 'all'):
        build()
    if what in ('check', 'all'):
        check()
