"""The eye's back cover split in two: a wooden plate to machine, and a printed back that carries the board.
Built from the crown master's eye (v63, as the master links it). Why each choice: back_split/README.md.

    <python with trimesh, manifold3d, shapely, networkx, rtree> -I back_split.py

Inputs, all read-only, all in the eye's native frame (x up the module, y across, z out of the face; z 0 is the
split face against the wooden front):
- the master's v63 bodies (../../cad/master/ref/eye_v63_bodies.mesh.json): the back cover and every part round it;
- the master's front as built (ref/eye_front_built.mesh.json) and the oak as cut (../../cnc/block1/front2);
- the master's skirt (back_skirt.json) and pivot block (eye_pivot.json), as its stage('backcover') and
  stage('pivot') build them;
- the master's back plate and saddle (ref/built_eye_back.mesh.json, band frame, brought into the eye's frame).

Writes back_split/: wood_back.stl, printed_back.stl, pitch_seat.stl (native frame), print/*.stl (print poses),
wood_back.json (the plate as profiles and holes, for back_split_step.py), and prints every check.
"""
import json, math, os, sys
import numpy as np, trimesh
from shapely.geometry import Point, mapping
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_parts as bp           # noqa: E402  (boolean, box, zcyl, sections, the oak placed by its holes)

MASTER = bp.MASTER
OUT = os.path.join(HERE, 'back_split')

# --- the master's eye (fusion_master.py) -------------------------------------------------------------------
EYE_BACK_R, EYE_BACK_CX, EYE_BACK_CZ = 400.0, -25.2, -412.89    # the cover's rear face round the eye: an arc
EYE_RING_Z = EYE_BACK_CZ + EYE_BACK_R                           # -12.89, its crest
EYE_RAMP_XN = -7.4                                              # above this the back falls away at 1 in 3
FRONT_SCREWS = (((62.0, 32.0), 20, 16.0), ((62.0, -32.0), 20, 16.0),     # (x, y), M2.5 length, counterbore floor z
                ((19.5, 28.5), 20, 13.8), ((19.5, -28.5), 20, 13.8),
                ((-19.3, 23.0), 10, 5.8), ((-19.3, -23.0), 10, 5.8))
SHELL_SCREWS_V63 = ((26.0, 31.0), (26.0, -31.0), (59.0, 32.0), (59.0, -32.0))   # v63's own pilots: filled
PLATE_SCREWS = ((-24.82, 17.38), (-24.82, -17.38), (-12.81, 27.46), (-12.81, -27.46))
COVER_PILOT = (2.1, 7.0)            # the back plate's M2.5 x 8 countersunk, into the cover from behind
FRONT_PILOT_D = 2.1                 # the front's M2.5 into the cover


def band_to_native(v):
    """The master's Eye() at EYE_TILT 0, EYE_Z0 8, EYE_SINK 2.35: band (X, Y, Z) -> native (Z - 8, X, Y - 121.54).
    Checked: the front in both files agrees to 0.005 mm."""
    return np.c_[v[:, 2] - 8.0, v[:, 0], v[:, 1] - 121.54]


# --- the split ---------------------------------------------------------------------------------------------
SPLIT_Z = EYE_RING_Z     # the plate is the cover above the arc's crest ...
PRINT_MIN = 1.0          # ... and all of it wherever the print would be thinner than this: the arc, the ramp's
                         # first 2.1 mm, the skirt's edge. The print starts 1 mm thick instead of feathering out
LIP_H = 1.0              # v63's register lip, z 0 .. 1
TOP_HOLLOW_Z = -0.35     # anything open at this depth from the split face is cut right through the plate
CLEAR = 0.10             # extra room on every through cut
CORNER_R = 0.55          # the corn bit (1.0 mm) plus a little: no inside corner in the wood is tighter
MIN_WALL = 1.5           # wood thinner than this is cut away (it only ever borders clearance)
SEAM_W = 0.6             # openings narrower than this are the mesh's seams, not openings

# the pitch seat: the master's pivot block grown down into a slot across the plate's ring
SEAT_Y = 4.05            # the block's half width (eye_pivot.json)
SEAT_DEPTH = 5.0
SEAT_CLEAR = 0.10        # the slot's half width is SEAT_Y + this
SEAT_X = (-36.0, -24.0)  # right across the ring, from the outside into the eye hole

# the plate to the printed back: M3 countersunk from the split face, into M3 heat-set inserts in the print
M3_POS = [(26.5, 29.0), (26.5, -29.0), (56.0, 34.0), (56.0, -34.0)]  # where m3_fits() passes, 6 mm or more
                                                                    # off the front's pilots
M3_CLEAR_D = 3.4         # bored with the 3.175 bit
M3_HEAD_D = 6.4          # 90 degree countersink, the head 0.2 under the face
M3_HEAD_SINK = 0.2
INSERT_D, INSERT_L = 4.0, 6.0    # M3 heat-set insert, pressed in from the print's top face
TIP_D, TIP_L = 3.2, 6.5         # then room for the tip: M3 x 18 countersunk (5.3 into the insert) or x 16 (3.3)


def mesh_of(d):
    m = trimesh.Trimesh(np.array(d['xyz'], float).reshape(-1, 3), np.array(d['idx'], int).reshape(-1, 3), process=True)
    trimesh.repair.fix_normals(m)
    return m


def poly_parts(g):
    if g.is_empty:
        return []
    return [g] if g.geom_type == 'Polygon' else [q for q in g.geoms if q.geom_type == 'Polygon']


def full_section(mesh, z):
    s = mesh.section(plane_origin=(0, 0, z), plane_normal=(0, 0, 1))
    p, _ = s.to_2D(to_2D=np.eye(4))
    return unary_union(list(p.polygons_full)).buffer(0)


def prism(poly, z0, z1):
    ms = []
    for p in poly_parts(poly.buffer(0)):
        p = p.simplify(0.005)
        if p.area < 0.01:
            continue
        m = trimesh.creation.extrude_polygon(p, z1 - z0)
        m.apply_translation((0, 0, z0))
        ms.append(m)
    return union_all(ms)


def union_all(ms):
    out = ms[0]
    for m in ms[1:]:
        out = bp.boolean('union', out, m)
    return out


def countersink(x, y, z_top, d_top, d_bot, n=64):
    h = (d_top - d_bot) / 2.0
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    v = np.vstack([np.c_[x + d_top / 2 * np.cos(t), y + d_top / 2 * np.sin(t), np.full(n, z_top + 0.5)],
                   np.c_[x + d_top / 2 * np.cos(t), y + d_top / 2 * np.sin(t), np.full(n, z_top)],
                   np.c_[x + d_bot / 2 * np.cos(t), y + d_bot / 2 * np.sin(t), np.full(n, z_top - h)],
                   [[x, y, z_top + 0.5], [x, y, z_top - h]]])
    f = []
    for i in range(n):
        j = (i + 1) % n
        for a, b in ((0, n), (n, 2 * n)):
            f += [[a + i, b + i, a + j], [a + j, b + i, b + j]]
        f += [[3 * n, j, i], [3 * n + 1, 2 * n + i, 2 * n + j]]
    c = trimesh.Trimesh(v, f, process=True)
    trimesh.repair.fix_normals(c)
    return c


# --- the master's back cover, as its stage('backcover') makes it -------------------------------------------
def master_cover(front):
    B = json.load(open(os.path.join(MASTER, 'ref/eye_v63_bodies.mesh.json')))
    cover = mesh_of(B['Back cover (PC)'])
    prof = json.load(open(os.path.join(MASTER, 'back_skirt.json')))['profile_xz']
    foot = bp.outer_union([bp.section(front, z) for z in (0.3, 1.0, 2.0)])
    cfoot = bp.outer_union([bp.section(cover, z) for z in (-0.05, -2, -5, -10, -15, -20, -25, -30)])
    ramp = bp.skirt_ramp(prof)
    pieces = []
    for pr in bp.prisms(foot.difference(cfoot), -40, 0.0):
        i = bp.boolean('intersection', pr, ramp)
        pieces += [q for q in i.split(only_watertight=False) if q.volume > bp.SKIRT_MIN_MM3]
    for q in pieces:
        cover = bp.boolean('union', cover, q)
    for (x, y) in SHELL_SCREWS_V63:
        cover = bp.boolean('union', cover, bp.boolean('intersection', bp.zcyl(x, y, -12, 0.0, 1.25),
                                                       cover.convex_hull))
    cover, _ = bp.drop_slivers(cover)
    return cover, sum(p.volume for p in pieces), B


def pivot_block():
    block, cuts = bp.pivot_nose()          # eye_pivot.json, tip trimmed to the nose's r 33.7
    for (x0, x1, r) in cuts:
        block = bp.boolean('difference', block, bp.xcyl(x0, x1, r, teardrop_cap=3.5))
    return block, cuts


def seat_slot(clear=0.0):
    return bp.box2d(SEAT_X[0], SEAT_X[1], -SEAT_Y - clear, SEAT_Y + clear)


def outline_of(cover):
    """The plate's outside: the cover's walls below the lip are vertical, so any section, holes filled."""
    return bp.outer_union([bp.section(cover, z) for z in (-3.0, -6.0, -9.0, -12.5)])


def wood_profile(cover, outline):
    """The plate's 2D profile: the outline less everything open at the split face, made cuttable."""
    hollow = outline.difference(full_section(cover, TOP_HOLLOW_Z))
    # the mesh's seams between the skirt and v63's walls show as slits under 0.6 wide: not openings, so closed
    hollow = hollow.buffer(-SEAM_W / 2, join_style=2).buffer(SEAM_W / 2, join_style=2).intersection(hollow)
    # inside the pitch seat's slot the seat carries the cover's shape down to SEAT_DEPTH; under that, the
    # plate follows the cover at the slot's floor (the axle notch stays seat, not a hole through the ring)
    slot = seat_slot(SEAT_CLEAR + 0.5)
    under = outline.difference(full_section(cover, -SEAT_DEPTH - 0.5))
    hollow = hollow.difference(slot).union(under.intersection(slot))
    wood = outline.difference(hollow)
    log = []
    w2 = wood.buffer(-MIN_WALL / 2, join_style=1).buffer(MIN_WALL / 2, join_style=1).intersection(wood)
    log.append('wood slivers under %.1f mm cut away: %.2f mm2' % (MIN_WALL, wood.area - w2.area))
    holes = outline.difference(w2).buffer(CLEAR, join_style=1)
    holes = holes.buffer(-CORNER_R, join_style=1).buffer(CORNER_R, join_style=1)
    wood = unary_union([p for p in poly_parts(outline.difference(holes)) if p.area > 5.0])
    lost = hollow.difference(holes.buffer(1e-3))
    log.append('openings the round tool cannot reach, left as wood: %.2f mm2' % lost.area)
    return wood, holes, lost, log


def wood_solid(cover, prof):
    w = prism(prof, SPLIT_Z, 0.0)
    # the register lip, as v63 has it (in wood it costs nothing; the oak's 1.15 rebate takes it). Its walls are
    # vertical: a prism of its section, which is cleaner than a boolean against the cover's top
    lip = prism(lip_profile(cover, prof), 0.0, LIP_H)
    # below the crest, where the print would be thinner than PRINT_MIN: the cover's own back (the arc, the
    # ramp's start, the skirt's edges), so the outside is the master's
    under = bp.boolean('intersection', cover, prism(prof.difference(print_foot(cover)), SPLIT_Z - PRINT_MIN - 0.01, SPLIT_Z))
    w = union_all([w, lip, under])
    w = bp.boolean('difference', w, prism(seat_slot(SEAT_CLEAR), -SEAT_DEPTH, 3.0))
    cuts = []
    for (x, y), length, floor in FRONT_SCREWS:
        tip = floor - length                              # the screw's tip, native z
        cuts.append(bp.zcyl(x, y, tip - 1.5, 3.0, FRONT_PILOT_D / 2))
    for (x, y) in PLATE_SCREWS:
        zb = EYE_BACK_CZ + math.sqrt(EYE_BACK_R ** 2 - (x - EYE_BACK_CX) ** 2)
        cuts.append(bp.zcyl(x, y, zb - 2.0, zb + COVER_PILOT[1], COVER_PILOT[0] / 2))
    for (x, y) in M3_POS:
        cuts.append(bp.zcyl(x, y, SPLIT_Z - 1.0, 3.0, M3_CLEAR_D / 2))
        cuts.append(countersink(x, y, -M3_HEAD_SINK, M3_HEAD_D, M3_CLEAR_D - 0.4))
        cuts.append(bp.zcyl(x, y, -M3_HEAD_SINK, 3.0, M3_HEAD_D / 2))
    for c in cuts:
        w = bp.boolean('difference', w, c)
    w, _ = bp.drop_slivers(w)
    return w


def lip_profile(cover, prof):
    B = json.load(open(os.path.join(MASTER, 'ref/eye_v63_bodies.mesh.json')))
    raw = mesh_of(B['Back cover (PC)'])
    return full_section(raw, LIP_H / 2).intersection(prof).buffer(0)


def print_foot(cover):
    """Where the print is at least PRINT_MIN thick under the plate: the cover's section there, holes filled."""
    return bp.outer_union([bp.section(cover, SPLIT_Z - PRINT_MIN)])


def printed_back(cover, inserts=True):
    p = bp.boolean('intersection', cover, bp.box(-60, 90, -60, 60, -60, SPLIT_Z))
    p = bp.boolean('intersection', p, prism(print_foot(cover), -60, SPLIT_Z + 1))
    for (x, y) in (M3_POS if inserts else []):
        p = bp.boolean('difference', p, bp.zcyl(x, y, SPLIT_Z - INSERT_L, SPLIT_Z + 1, INSERT_D / 2))
        p = bp.boolean('difference', p, bp.zcyl(x, y, SPLIT_Z - TIP_L, SPLIT_Z + 1, TIP_D / 2))
    p, _ = bp.drop_slivers(p)
    return p


def pitch_seat(cover, block):
    lower = bp.boolean('intersection', cover, prism(seat_slot(0.0), -SEAT_DEPTH, 0.0))
    s, _ = bp.drop_slivers(bp.boolean('union', lower, block), min_mm3=0.5)
    return s


def m3_fits(prof, printed, x, y):
    """An M3 countersunk screw fits here: MIN_WALL of wood round the countersink, and the print solid under the
    plate for TIP_L + 1 with 1.2 mm round the insert."""
    if not prof.buffer(-(M3_HEAD_D / 2 + MIN_WALL)).contains(Point(x, y)):
        return False
    ring = [(x, y)] + [(x + (INSERT_D / 2 + 1.2) * math.cos(t), y + (INSERT_D / 2 + 1.2) * math.sin(t))
                       for t in np.linspace(0, 2 * np.pi, 16, endpoint=False)]
    o = np.array([[px, py, SPLIT_Z - 0.01] for px, py in ring]); d = np.tile([0, 0, -1.0], (len(o), 1))
    loc, idx, _ = printed.ray.intersects_location(o, d, multiple_hits=True)
    for i in range(len(o)):
        zs = sorted(loc[idx == i][:, 2], reverse=True)
        if not zs or zs[0] > SPLIT_Z - TIP_L - 1.0:
            return False
    return True


def bed_check(name, m, brim=4.0):
    """The eye project's bed_grip rule (claude_code/tools/audit/bed_grip.py: at risk if taller than 3 mm and layer 1
    is under 60 mm2 or under a third of the widest layer), read off the print pose instead of a slice. The brim is
    a normal one, `brim` wide, outside the first layer."""
    l1 = full_section(m, 0.1)
    wide = max(full_section(m, z).area for z in np.arange(0.2, m.extents[2], 0.2))
    b = l1.buffer(brim).difference(l1).area
    for lab, tot in (('no brim', l1.area), ('%.0f mm brim' % brim, l1.area + b)):
        risk = m.extents[2] > 3.0 and (tot < 60.0 or wide / tot > 3.0)
        print('  %-13s %-11s layer 1 %7.1f mm2, widest %7.1f, %4.1f mm tall, w/L1 %.2f: %s' % (
            name, lab, tot, wide, m.extents[2], wide / tot, 'AT RISK' if risk else 'held'))


def main():
    os.makedirs(os.path.join(OUT, 'print'), exist_ok=True)
    front = mesh_of(json.load(open(os.path.join(MASTER, 'ref/eye_front_built.mesh.json')))['front (proposal, wood)'])
    oak, err = bp.wood_front()
    print('the oak as cut, placed by its six screw holes: %.3f mm' % err)
    cover, skirt_v, B = master_cover(front)
    block, _ = pivot_block()
    print('master cover: v63 %.2f cm3, skirt %.2f cm3, v63 pilots filled: %.2f cm3' % (
        mesh_of(B['Back cover (PC)']).volume / 1000, skirt_v / 1000, cover.volume / 1000))
    outline = outline_of(cover)
    prof, holes, lost, log = wood_profile(cover, outline)
    print('wood profile: ' + '; '.join(log))
    printed = printed_back(cover)
    seat = pitch_seat(cover, block)
    wood = wood_solid(cover, prof)

    solid = printed_back(cover, inserts=False)
    for p in M3_POS:
        print('M3 at %s: %s' % (p, 'fits' if m3_fits(prof, solid, *p) else 'DOES NOT FIT'))
    for w in (1.5, 2.0, 3.0):
        print('plate profile thinner than %.1f mm: %.2f mm2' % (w, prof.difference(prof.buffer(-w / 2).buffer(w / 2)).area))
    # the print's thinnest, sampled over its top face
    G = np.array([(x, y) for x in np.arange(-10, 71, 0.5) for y in np.arange(-43, 43.1, 0.5)])
    o = np.c_[G, np.full(len(G), -60.0)]
    loc, idx, _ = printed.ray.intersects_location(o, np.tile([0, 0, 1.0], (len(o), 1)), multiple_hits=True)
    th = []
    for i in np.unique(idx):
        zs = np.sort(loc[idx == i][:, 2])
        if abs(zs[-1] - SPLIT_Z) < 0.02:
            th.append((SPLIT_Z - zs[-2], G[i]))
    tmin = min(th, key=lambda t: t[0])
    print('print: thinnest column up from its top face %.2f mm at %s' % (tmin[0], tmin[1].round(1)))
    print('volumes: wood %.2f cm3, print %.2f cm3, seat %.3f cm3 (the cover was %.2f + block %.3f)' % (
        wood.volume / 1000, printed.volume / 1000, seat.volume / 1000, cover.volume / 1000, block.volume / 1000))

    # --- fit at rest ---------------------------------------------------------------------------------------
    built = json.load(open(os.path.join(MASTER, 'ref/built_eye_back.mesh.json')))['bodies']
    def native(k):
        m = mesh_of(built[k]); m.vertices = band_to_native(m.vertices); trimesh.repair.fix_normals(m); return m
    plate = native('eye_backplate :: eye_backplate (PLA)')
    saddle = native('eye_saddle :: eye_saddle (PLA)')
    pieces = {'wood': wood, 'print': printed, 'seat': seat}
    fixed = {'master front': front, 'oak as cut': oak, 'back plate': plate, 'saddle': saddle}
    print('at rest, mm3 overlapping (0.00 is clear):')
    names = list(pieces)
    for i, a in enumerate(names):
        row = ['%s %.2f' % (n, bp.clash(pieces[a], m)) for n, m in fixed.items()]
        row += ['%s %.2f' % (b, bp.clash(pieces[a], pieces[b])) for b in names[i + 1:]]
        hits = []
        for n, d in B.items():
            if n in ('Back cover (PC)', 'Blank (from sketch)') or n.startswith('Front frame'):
                continue
            c = bp.clash(pieces[a], mesh_of(d))
            if c > 0.01:
                hits.append('%s %.2f' % (n, c))
        print('  %-5s x %s; v63 bodies: %s' % (a, ', '.join(row), ', '.join(hits) or 'none'))
    # the back plate sits on the wood's arc: how close
    pts, fi = trimesh.sample.sample_surface_even(plate, 20000, seed=3)
    up = plate.face_normals[fi][:, 2] > 0.95                  # the plate's seat: its faces looking at the wood
    g = -trimesh.proximity.ProximityQuery(wood).signed_distance(pts[up])
    g = g[g < 1.0]                                            # its seat, not the ears' tops
    print('back plate seat to the wood: %.3f min, %.3f median, %.3f max mm over %d points (the master asks 0.05)' % (
        g.min(), np.median(g), g.max(), len(g)))
    allp = union_all([wood, printed, seat])
    env = bp.boolean('union', cover, block)
    out = bp.boolean('difference', allp, env)
    big = max([q.volume for q in out.split(only_watertight=False)] or [0])
    print('new material outside the master cover + block: %.2f mm3, the largest lump %.2f mm3 (facet chords, and the'
          ' corn bit\'s fillets in inside corners)' % (0.0 if out.is_empty else out.volume, big))
    gone = bp.boolean('difference', env, allp)
    print('master cover material in no piece: %.2f cm3 (the through cuts, slot ends, holes)' % (gone.volume / 1000))

    # --- machining: one solid run per vertical line, so it cuts from the two sides -------------------------
    P = np.array([(x, y) for x in np.arange(-33.5, 70.5, 0.4) for y in np.arange(-42.3, 42.4, 0.4)])
    o = np.c_[P, np.full(len(P), 5.0)]
    loc, idx, _ = wood.ray.intersects_location(o, np.tile([0, 0, -1.0], (len(P), 1)), multiple_hits=True)
    n = np.bincount(idx, minlength=len(P))
    print('wood: vertical lines meeting it in more than one run: %d of %d' % (int((n > 2).sum()), int((n > 0).sum())))
    print('wood: z %.2f to %.2f (%.2f thick), reach from either side well under 17' % (
        wood.bounds[0][2], wood.bounds[1][2], wood.extents[2]))

    # --- write ---------------------------------------------------------------------------------------------
    for nme, m in (('wood_back', wood), ('printed_back', printed), ('pitch_seat', seat)):
        m.export(os.path.join(OUT, nme + '.stl'))
        print('wrote %-13s %s mm, watertight %s' % (nme, np.round(m.extents, 2).tolist(), m.is_watertight))
    pp = bp.pose(printed, [('x', 180)]); pp.export(os.path.join(OUT, 'print/printed_back.stl'))   # top face down
    ps = bp.pose(seat, []); ps.export(os.path.join(OUT, 'print/pitch_seat.stl'))       # on its bottom, teardrop up
    print('on the bed (bed_grip rule from geometry):')
    bed_check('printed back', pp)
    bed_check('pitch seat', ps)
    lip = full_section(cover, 0.5).intersection(prof)
    spec = {'frame': 'eye native, mm; z 0 is the split face', 'z_split': SPLIT_Z, 'print_min': PRINT_MIN,
            'arc': {'r': EYE_BACK_R, 'cx': EYE_BACK_CX, 'cz': EYE_BACK_CZ}, 'ramp': {'x0': EYE_RAMP_XN, 'slope': 1 / 3.0},
            'profile': mapping(prof), 'lip': {'z': LIP_H, 'profile': mapping(lip)},
            'slot': {'x': SEAT_X, 'half_width': SEAT_Y + SEAT_CLEAR, 'floor_z': -SEAT_DEPTH},
            'holes': [{'x': x, 'y': y, 'd': FRONT_PILOT_D, 'from': 'top', 'z_bottom': floor - length - 1.5,
                       'what': 'front M2.5 x %d' % length} for (x, y), length, floor in FRONT_SCREWS] +
                     [{'x': x, 'y': y, 'd': COVER_PILOT[0], 'from': 'back', 'depth': COVER_PILOT[1],
                       'what': 'back plate M2.5 x 8 countersunk'} for (x, y) in PLATE_SCREWS] +
                     [{'x': x, 'y': y, 'd': M3_CLEAR_D, 'from': 'top', 'through': True, 'csk_d': M3_HEAD_D,
                       'csk_sink': M3_HEAD_SINK, 'what': 'M3 countersunk to the print'} for (x, y) in M3_POS]}
    json.dump(spec, open(os.path.join(OUT, 'wood_back.json'), 'w'))
    und = prof.difference(print_foot(cover)).buffer(0)                  # where the plate takes the back
    spec['under_profile'] = mapping(unary_union([q.simplify(0.01) for q in poly_parts(und) if q.area > 0.5]))
    json.dump(spec, open(os.path.join(OUT, 'wood_back.json'), 'w'))
    for nme, m in (('master_front', front), ('back_plate', plate), ('saddle', saddle), ('cover_master', cover),
                   ('pivot_block', block)):
        m.export(os.path.join(OUT, 'ref_' + nme + '.stl'))


if __name__ == '__main__':
    main()
