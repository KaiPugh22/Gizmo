"""
The split eye back's oak plate and oak cup on the Z1: for each, one top program and one bottom program, the block
turned over like a page between them. Built on block1's pipeline the way front2.py is (that file's rules hold here),
plus each part's own holes and pockets from eye_back_prep.py. README.md has the why and the run sheet.

    <mesh python> -I eye_back_prep.py                                   first: blocks, carving models, ops
    BLOCK1_LAYOUT=.../eye_back/<part>/layout.json \
        ~/.local/share/crown-cad/bin/python -I eye_back_nc.py <plate|cup>   then this, once per part
"""
import json, math, os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
B1 = os.path.normpath(os.path.join(HERE, "..", "block1"))
sys.path.insert(0, B1)

TAB_T = 1.0                     # thin tabs (skill, 2026-12-06)
TABS = {"plate": 6, "cup": 5}
OVERLAP = 1.0
LEVEL_MAX = 3.2                 # deepest roughing level: sloped floors keep terraces this tall for the finish (README)
REACH = 17.0                    # T20's flutes below its tip; the bit sticks out 20
# each plate-to-cup M3 head's seat, as the design has it (eye_back_split.py, M3_LIP_CLEAR_R ...): the lip cleared
# r 4.7 to the face, a counterbore r 3.8 x 0.35, then T3's 90 deg cone from r 3.3 at that floor (README)
CSK_TIPS = (0.5, 1.0, 1.45)     # T3 tip depths below that floor (its flutes are 1.54)
F_SPOT = 100                    # spots for the holes Kai drills by hand
SPOT_T, SPOT_DEPTH = 2, 1.5     # T2, the 30 deg V-bit: a 1.1 wide centre mark. T3's 90 deg cone and shank caught the
                                # register lip beside the front's pilots (README, "Fewer small bits, both sides faced")
# Kai, 2026-12-09: "minimizing the amount of the smaller end mills ... if you are using smaller end mills, be very
# conservative, like the corn mills"; and of the 1/8 bit, "there's probably enough clearance in that, since we're
# bolting from both sides, to just kind of keep that for a lot of holes". README, "Fewer small bits, both sides faced".
T20_BORE_MIN = 3.175 + 0.2      # a hole this wide or wider is bored by T20 on a helix, half from each side if through
T20_PITCH, T20_BORE_F = 0.3, 300
FACE_BOTTOM_MIN = 0.5           # both sides faced, for a flat part (Kai, 2026-12-09: "it being flat is like very important")
HEX_STEP = 0.4                  # T9 down per lap in the nut pockets (was 0.8)
T9_S, T9_F, T9_PITCH = 6700, 400, 0.3   # the 2.0 corn bit, at half the hardwood slot preset's feed (was 800, 0.5)


def levels(depth, first=0.0):
    n = max(1, math.ceil((depth - first) / LEVEL_MAX - 1e-9))
    return [round(first + (depth - first) * (k + 1) / n, 3) for k in range(n)]


FACE_SIDE, FACE_END = 3.175 + 0.5, 4.0 + 3.175 / 2     # how far the facing's cutter edge goes past the sides and the ends


def facing_deep(W, L, z, title):
    """Face the whole block down to Z z in one pass (T20, passes along Y past every edge, as small_blank.facing)."""
    D = 3.175; step = 0.75 * D
    out = ["", "(%s)" % title, "G0 Z15.0", "S10000 M3"]
    x = -D / 2 - 0.5; up = True
    out += ["G0 X%.3f Y%.3f" % (x, -4.0), "G0 Z1.0", "G1 Z%.3f F280" % z]
    while x < W + D / 2 + 0.5:
        out.append("G1 Y%.3f F1200" % (L + 4.0 if up else -4.0))
        up = not up
        x = min(x + step, W + D / 2 + 0.5)
        out.append("G1 X%.3f" % x)
    out.append("G1 Y%.3f" % (L + 4.0 if up else -4.0))
    out.append("G0 Z15.0")
    return out


def high_after_tool_change(lines, z_safe=15.0):
    """After every tool change the spindle comes back from the tool setter (back right, in Kai's MakeraStudio logs),
    so its first move across the bed is made at z_safe, whatever the relinking lowered it to. The plate's bottom
    crossed at Z1 (crash review, 2026-12-08; README, "Checks")."""
    out, armed, z = [], False, None
    for ln in lines:
        s = ln.strip()
        if re.match(r"T\d+\s*M6", s):
            armed, z = True, None
        elif armed and re.match(r"G[01]\b", s):
            if re.search(r"[XY]-?[\d.]", s):
                if z is None or z < z_safe - 1e-6:
                    out.append("G0 Z%.1f" % z_safe)
                armed = False
            else:
                m = re.search(r"Z(-?[\d.]+)", s)
                if m:
                    if s.startswith("G0") and float(m.group(1)) < z_safe - 1e-6:
                        continue                  # no descent over the setter: the drop happens over the first cut
                    z = float(m.group(1))
        out.append(ln)
    return out


def counterbores(H, side, items):
    """T20 already running: each M3 head's seat down to the cone - the lip cleared to the face, then the counterbore;
    each a helix down at its outer lap, a full lap, then an inner lap for the middle."""
    out = ["", "(The plate-to-cup M3 heads' seats: the lip cleared, then the counterbore - T20, already in)", "G0 Z15.0", "S10000 M3"]
    R = 3.175 / 2
    for o in items:
        x, y, zf = H.to_m(side, o["x"], o["y"], o["z_face"])
        out.append("(%s at %.2f %.2f)" % (o["what"], o["x"], o["y"]))
        for r_out, z_from, z_to in ((o["lip_clear_r"], zf + 1.1, zf), (o["cb_r"], zf, zf - o["cb_depth"])):
            for r in (r_out - R, max(0.4, r_out - 2 * R - 0.6)):
                out += ["G0 X%.3f Y%.3f" % (x + r, y), "G0 Z%.3f" % (z_from + 1.0), "G1 Z%.3f F280" % (z_from + 0.1)]
                z = z_from + 0.1
                while z > z_to + 1e-6:
                    z = max(z_to, z - 0.8)
                    out.append("G3 X%.3f Y%.3f Z%.3f I%.3f J0 F600" % (x + r, y, z, -r))
                out += ["G3 X%.3f Y%.3f I%.3f J0 F1000" % (x + r, y, -r), "G0 Z%.3f" % (z_from + 1.0)]
        out.append("G0 Z15.0")
    return out


def countersinks(H, side, items):
    """T3 (90 deg): circles stepped down from the counterbore's floor, as holes_nc.csk_section, either side."""
    if not items:
        return []
    out = H.tool_block(3, 12000, "Countersinks - T3 90 deg, from the counterbore floor, circles stepped down")
    out.append("G0 Z15.0")
    for o in items:
        R = o["csk"] / 2
        x, y, zf = H.to_m(side, o["x"], o["y"], o["z_face"])
        zf -= o["cb_depth"]
        out += ["(%s)" % o["what"], "G0 X%.3f Y%.3f" % (x, y), "G0 Z%.3f" % (zf + 1.0)]
        for d in CSK_TIPS:
            rp = R - d
            out += ["G1 X%.3f Y%.3f F600" % (x + rp, y), "G1 Z%.3f F100" % (zf - d),
                    "G3 X%.3f Y%.3f I%.3f J0 F600" % (x + rp, y, -rp), "G1 X%.3f Y%.3f" % (x, y)]
        out.append("G0 Z15.0")
    return out + H.end_block()


FLOOR_MIN = 40.0                # mm2: a flat level this big gets a floor pass at its exact height (README)
CLEAR = 0.8                     # rapids and links stop this far over the wood (block1's 0.5 grazed with the zero 0.5 low)


def floors(RN, P, side, env, sil, start, title, outline_to):
    """Each big flat level of this side: concentric loops at its exact height (no vertical leave), after the roughing
    and before the 3D finish, which on these parts left up to 2 mm on the plate's back and its lip ledge."""
    z = np.round(env[sil] / 0.05) * 0.05
    u, c = np.unique(z, return_counts=True)
    flat = [float(a) for a, n in zip(u, c) if n * RN.PX ** 2 >= FLOOR_MIN]
    # 0.005 into the waste side of each level: the model's flat faces read 4.99998 for 5, which counts as part
    depths = sorted(set(round((RN.T - a - 0.005) if side == "top" else (a - 0.005), 3) for a in flat))
    depths = [d for d in depths if d > start + 0.05]
    out = []
    keep = RN.VLEAVE, RN.LEAVE
    RN.VLEAVE, RN.LEAVE = 0.0, 0.03                              # exact on the floor, and hugging its walls
    try:
        for d in depths:
            # shallower than the outline's own slot: the ring round the outside too (the lip's outer ledge)
            which = "both" if d < outline_to - 0.3 else "inside"
            out += RN.ring_section(P, side, [d], [d], "%s: floor at %.2f, exact" % (title, d), z_start=start, which=which)
    finally:
        RN.VLEAVE, RN.LEAVE = keep
    return out, depths


OPEN_STEP = 1.4                 # between the offsets that clear an opening
OPEN_WALL = 0.25                # left on an opening's wall for its edge pass


def openings(RN, N, side, z_meet, start):
    """Every opening enclosed by the part (the eye's bore, the yaw window...), cleared from this side down to z_meet
    (model z) by offsets in from its edge, innermost first, in levels no deeper than LEVEL_MAX, so no slug comes
    loose; block1's ring roughing only works a band about 2 mm round each edge. The edge itself is finished by the
    openings' edge pass (front2.outline_sel, inner). The two sides meet past the middle (Kai's compression-bit rule)."""
    from scipy.ndimage import binary_fill_holes, distance_transform_edt, label
    top, bot = N.envelopes()
    sil = np.isfinite(top)
    lab, n = label(binary_fill_holes(sil) & ~sil)
    depth_to = (N.T - z_meet) if side == "top" else z_meet
    k = max(1, math.ceil((depth_to - start) / LEVEL_MAX - 1e-9))
    lv = [round(start + (depth_to - start) * (q + 1) / k, 3) for q in range(k)]
    out = []; pos = None; done = []
    for c in range(1, n + 1):
        m = lab == c
        if m.sum() * N.PX ** 2 < 20.0:
            continue
        g = distance_transform_edt(m) * N.PX - (RN.R + OPEN_WALL)
        if g.max() <= 0:
            continue
        loops = []
        e = g.max() - 0.05
        while e >= 0.0:
            for lp in RN.contours(g / N.PX, e / N.PX):
                loops.append((N.np.column_stack([(lp[:, 0] + 0.5) * N.PX, (lp[:, 1] + 0.5) * N.PX]), e))
            if e == 0.0:
                break
            e = max(0.0, e - OPEN_STEP)
        if not loops:
            continue
        ii, jj = np.nonzero(m)
        done.append((round(float(m.sum() * N.PX ** 2), 1), round(float(ii.mean() * N.PX), 1), round(float(jj.mean() * N.PX), 1)))
        out += ["", "(Opening at %.1f %.1f, %.0f mm2: cleared from this side to %.2f deep, offsets %.1f apart, innermost first)"
                % (done[-1][1], done[-1][2], done[-1][0], depth_to, OPEN_STEP), "G0 Z%.1f" % RN.SAFE, "S%d M3" % RN.S_ROUGH]
        z_from = -start
        for d in lv:
            for lp, e in loops:                               # innermost (largest e) first
                lines, pos = RN.loop_code(side, lp, z_from, -d, RN.F_SLOT, pos, RN.SPIRAL_LAP)
                out += lines
            z_from = -d
        out.append("G0 Z%.1f" % RN.SAFE)
    return out, done


def clear_entries(lines, surface):
    """A rapid down to within CLEAR of the side's starting surface (block1's loops start 0.3 over it) stops CLEAR
    over it and feeds the rest at F1200: with the zero 0.5 low, 0.3 was 0.2 into the wood (README, "Checks")."""
    import re
    out = []; z = None
    for raw in lines:
        m = re.match(r"^G0 Z([-+]?\d*\.?\d+)\s*$", raw.strip())
        if m:
            v = float(m.group(1))
            if z is not None and v < z and surface - 1e-6 <= v < surface + CLEAR:
                out += ["G0 Z%.3f" % (surface + CLEAR), "G1 Z%.3f F1200" % v]
                z = v
                continue
            z = v
        else:
            mz = re.search(r"\bZ([-+]?\d*\.?\d+)", re.sub(r"\(.*?\)", "", raw))
            if mz and re.match(r"^G[0123]\b", raw.strip()):
                z = float(mz.group(1))
        out.append(raw)
    return out


def hexagon(af):
    r = af / math.sqrt(3)
    return [(r * math.cos(math.radians(30 + 60 * k)), r * math.sin(math.radians(30 + 60 * k))) for k in range(6)]


def hex_pocket(H, side, o, z_top, z_floor, af):
    """A nut pocket with T9 (2.0): a helix down in the middle, then the hex's tool-centre path (the flats less
    the bit's radius) at each lap's depth, corners rounded r 1.0 by the bit (README: AF 5.9 for a 5.5 nut)."""
    x, y, zt = H.to_m(side, o["x"], o["y"], z_top)
    _, _, zf = H.to_m(side, o["x"], o["y"], z_floor)
    rb = 1.0
    inner = [(px * (af / 2 - rb) / (af / 2), py * (af / 2 - rb) / (af / 2)) for px, py in hexagon(af)]
    out = ["(%s: hex AF %.1f, %.2f deep)" % (o["what"], af, zt - zf), "G0 X%.3f Y%.3f" % (x + 0.6, y),
           "G0 Z%.3f" % (zt + 1.0), "G1 Z%.3f F%d" % (zt + 0.2, F_SPOT)]
    z = zt + 0.2
    while z > zf + 1e-6:
        z = max(zf, z - HEX_STEP)
        out.append("G3 X%.3f Y%.3f Z%.3f I-0.6 J0 F%d" % (x + 0.6, y, z, 400))
        out.append("G3 X%.3f Y%.3f I-0.6 J0" % (x + 0.6, y))
        out.append("G1 X%.3f Y%.3f F%d" % (x + inner[0][0], y + inner[0][1], T9_F))
        for px, py in inner[1:] + inner[:1]:
            out.append("G1 X%.3f Y%.3f" % (x + px, y + py))
        out.append("G1 X%.3f Y%.3f" % (x + 0.6, y))
    out.append("G0 Z15.0")
    return out


def t20_bores(H, side, ops):
    """T20 already running: every hole T20_BORE_MIN or wider bored on a helix; a through hole half from each side,
    0.5 past the middle, so neither side bores deeper than it needs. Returns (lines, bores) - bores as t9_block's."""
    out, bores = [], []
    for o in ops:
        if o["d"] < T20_BORE_MIN - 1e-6 or o["kind"] not in ("through", "bore"):
            continue
        if o["kind"] == "bore" and o["side"] != side:
            continue
        top, bot = o["z_top_mouth"], o["z_bot_mouth"]
        if o["kind"] == "through":
            mid = (top + bot) / 2
            start, stop = (top, mid - 0.5) if side == "top" else (bot, mid + 0.5)
        else:
            start, stop = (top, bot) if side == "top" else (bot, top)
        bores.append(dict(part=o["what"], x=o["x"], y=o["y"], d=o["d"], start=start, stop=stop))
    if bores:
        b = H.bore_section(side, bores, 20, 3.175, REACH, 12000, T20_BORE_F, T20_PITCH)
        out = ["", "(Holes bored with T20, already in: helix %g a turn at F%d)" % (T20_PITCH, T20_BORE_F)] + \
              b[len(H.tool_block(20, 12000, "")) + 1:-len(H.end_block())]
    return out, bores


def spot_moves(H, side, ops):
    """SPOT_T already running: a centre mark at each hole drilled by hand."""
    out = []
    for o in [o for o in ops if o["kind"] == "spot" and o["side"] == side]:
        d = SPOT_DEPTH
        z0 = o["z_top_mouth"] if side == "top" else o["z_bot_mouth"]
        z1 = z0 - d if side == "top" else z0 + d
        x, y, mz0 = H.to_m(side, o["x"], o["y"], z0)
        _, _, mz1 = H.to_m(side, o["x"], o["y"], z1)
        out += ["(spot for %s, %.1f: drill by hand %.1f deep from this surface)" % (o["what"], o["d"], o["depth"]),
                "G0 X%.3f Y%.3f" % (x, y), "G0 Z%.3f" % (mz0 + 1.0), "G1 Z%.3f F%d" % (mz1, F_SPOT), "G0 Z15.0"]
    return out


def t9_block(H, side, ops):
    """One T9 block per side, only for what T20 and T3 can't do: nut pockets, then holes under T20_BORE_MIN bored on a
    helix. Spots are T3's now (t3_spots), the wider holes T20's (t20_bores)."""
    nuts = [o for o in ops if o["kind"] == "nut" and side == "top"]
    bores = []
    for o in ops:
        if o.get("d", 0) >= T20_BORE_MIN - 1e-6 and o["kind"] in ("bore", "through"):
            continue                                                # T20's (t20_bores)
        if o["kind"] == "bore" and o["side"] == side:
            bores.append(dict(part=o["what"], x=o["x"], y=o["y"], d=o["d"], start=o["z_top_mouth"], stop=o["z_bot_mouth"]))
        if o["kind"] == "through":
            if side == "top":
                bores.append(dict(part=o["what"], x=o["x"], y=o["y"], d=o["d"], start=o["z_top_mouth"], stop=o["z_bot_mouth"]))
            else:
                bores.append(dict(part=o["what"], x=o["x"], y=o["y"], d=o["d"], start=o["z_bot_mouth"], stop=o["z_top_mouth"]))
        if o["kind"] == "nut" and side == "top":
            z_nut = o["z_bot_mouth"] + 3.0                         # the lid and pad under the nut (EYE_GRIP)
            bores.append(dict(part=o["what"] + ": bolt hole", x=o["x"], y=o["y"], d=o["d"], start=z_nut, stop=o["z_bot_mouth"] - 0.4))
    if not (nuts or bores):
        return [], bores
    out = H.tool_block(9, T9_S, "T9, the 2.0 corn bit, conservative: nut pockets, small holes bored on a helix")
    out.append("G0 Z15.0")
    for o in nuts:
        out += hex_pocket(H, side, o, o["z_top_mouth"], o["z_bot_mouth"] + 3.0, o["af"])
    if bores:
        b = H.bore_section(side, bores, 9, 2.0, 9.5, T9_S, T9_F, T9_PITCH)
        out += b[len(H.tool_block(9, T9_S, "")) + 1:-len(H.end_block())]
    return out + H.end_block(), bores


def build(part):
    import holes_nc as H, ring_nc as RN, nc_sim as N, by_part_nc as BP, ocl_finish as OF, tabs as TB
    import front2 as F2
    np = N.np
    W, L, T = N.W, N.L, N.T
    assert N.FLIP == "x"
    name = "eye_back_" + part
    OUT = os.path.join(HERE, "nc", part)
    os.makedirs(OUT, exist_ok=True)
    ops = json.load(open(os.path.join(HERE, part, "ops.json")))["ops"]
    RN.aggressive()                                              # README: Kai's "one finishing pass" profile
    OF.DZ, OF.ROW = 0.4, 0.8                                     # one coarser surface pass; no rest pass (README)
    top_env, bot_env = N.envelopes()
    sil = np.isfinite(top_env)
    top_deep = round(T - float(np.nanmin(top_env)) + 0.1, 2)     # the lowest part top, from Z0 (the raw top)
    bot_deep = round(float(np.nanmax(bot_env)) + 0.1, 2)         # the highest part bottom, from the raw bottom
    if top_deep > REACH:
        raise SystemExit("%s: the top side needs %.2f, past the bit's %.1f" % (part, top_deep, REACH))
    face_b = round(max(FACE_BOTTOM_MIN, bot_deep - (REACH - 0.2)), 2)   # both sides faced; deeper when the reach needs it
    through_meet = (T - top_deep) + OVERLAP                       # openings: the bottom runs this far up to meet the top
    bot_to = max(bot_deep, through_meet)
    TOP_IN = levels(top_deep, 0.5)
    # roughing levels from the raw face, as before the flatness facing was added (2026-12-09): starting them at the 0.5
    # facing shifted them and left a 1.5 mm sliver on the plate's back where the cup seats; only a reach facing moves them
    BOT_IN = levels(bot_to, face_b if face_b > FACE_BOTTOM_MIN + 1e-6 else 0.0)
    # two thin levels just under the highest bottom (the cup's near-end lip, overhanging): its terraces stay ~1 mm
    BOT_IN = sorted(set(BOT_IN + [round(bot_deep - 1.25, 3), round(bot_deep - 0.35, 3)]))
    RN.surface_z = lambda side, _fb=face_b: -0.5 if side == "top" else -_fb
    FACED = T - 0.5
    P = RN.Part(name, top_env, bot_env); PL = [P]
    rec = N.LAY["parts"][name]
    z_lo, z_hi = rec["z_bottom"], rec["z_top"]
    zc = (z_lo + z_hi) / 2
    TB.TAB_T = TAB_T
    F2.TAB_T = TAB_T
    tab_list = F2.pick_tabs_local(TB, P, TABS[part], zc)
    tab_tops = [t[3] for t in tab_list]
    tab_top, tab_bot = min(tab_tops), min(tab_tops) - TAB_T
    top_floor = tab_bot - OVERLAP
    deep_to = max(tab_tops) - TAB_T
    d_top = lambda zm: T - zm
    SK = round(top_floor - 2.0, 3)
    if SK < face_b + 1.0:
        raise SystemExit("%s: skin %.2f is under the bottom's facing %.2f" % (part, SK, face_b))
    FREE = [round(SK + 1.0, 3), round(SK + 2.0, 3), round(tab_bot, 3)]
    while FREE[-1] < deep_to - 1e-6:
        FREE.append(round(min(deep_to, FREE[-1] + 0.5), 3))       # 0.5: shelves near the edge (the cup's rim overhangs)
    # on up under the part's highest bottom near its edge (the cup's near-end lip), 0.5 at a time; the tab zones hold
    # the bit under each tab (tabs.clamp) and passes that cut only air are dropped
    while FREE[-1] < bot_deep - 0.2:
        FREE.append(round(min(bot_deep - 0.08, FREE[-1] + 0.5), 3))
    TOP_OUT = [round((0.5 + d_top(top_floor)) / 2, 3), round(d_top(top_floor), 3)]
    print("%s: block %g x %g x %g; part z %.2f..%.2f; top inside to %.2f %s; bottom faced %.2f, inside to %.2f %s; tab %.2f..%.2f; "
          "outer slot from the top to %.2f; skin %.2f; free %s" % (part, W, L, T, z_lo, z_hi, top_deep, TOP_IN, face_b, bot_to, BOT_IN,
                                                                   tab_bot, tab_top, top_floor, SK, FREE))
    OF.DEEPEST = REACH                                           # the 3D finish's depth limit, from each side's raw face:
    fin_top = OF.sections(PL, "top")
    OF.DEEPEST = max(REACH, face_b + REACH - 0.2)                # ... the bottom's grows by its facing
    fin_bot = OF.sections(PL, "bottom")
    z0 = np.zeros((int(round(W / N.PX)), int(round(L / N.PX))))
    m_top, m_bot = (lambda x, y: (x, y)), N.bottom_xy
    csk_items = [o for o in ops if o["kind"] == "through" and o.get("csk_side") == "top"]
    t9_top, bores_top = t9_block(H, "top", ops)
    t9_bot, bores_bot = t9_block(H, "bottom", ops)
    b20_top, bt20 = t20_bores(H, "top", ops)
    b20_bot, bb20 = t20_bores(H, "bottom", ops)
    sp_top, sp_bot = spot_moves(H, "top", ops), spot_moves(H, "bottom", ops)
    bores_top, bores_bot = bores_top + bt20, bores_bot + bb20
    for hb in bores_bot:                                          # a through hole: the two sides' bores must meet
        ht = [q for q in bores_top if abs(q["x"] - hb["x"]) < 0.05 and abs(q["y"] - hb["y"]) < 0.05]
        if ht and hb.get("bored_to", hb["start"]) < ht[0].get("bored_to", ht[0]["start"]) + 0.5:
            raise SystemExit("hole at %.2f %.2f: the two bores do not meet" % (hb["x"], hb["y"]))
    swaps_top = 1 + (1 if csk_items else 0) + (1 if sp_top else 0) + (1 if t9_top else 0) + 1
    small_bot = bool(sp_bot or t9_bot)
    swaps_bot = 1 + (1 if sp_bot else 0) + (1 if t9_bot else 0) + (1 if small_bot else 0)
    what = {"plate": "oak motor plate", "cup": "oak cup"}[part]
    hdr = "(Z0 ON THE TOP OF THE STOCK: top side on the raw top before facing; bottom side on the raw new top after turning)"
    up_first = {"plate": "the split face (motor pockets) up", "cup": "the rim (the cup's inside) up"}[part]
    A = ["(eye back - %s - TOP SIDE, %s, on the %g x %g x %g block; XY zero front-left corner; tools: T20, %sT20 again (%d tool loads))"
         % (what, up_first, W, L, T, ("T3, " if csk_items else "") + ("T%d, " % SPOT_T if sp_top else "") + ("T9, " if t9_top else ""), swaps_top), hdr,
         "(faces 0.5 off the top first; the native x of the eye runs along X; L bracket front and left)",
         "(L BRACKET AND CLAMPS: the facing takes the cutter's edge %.1f past the left and right faces and %.1f past the front and back at Z-0.5, "
         "so the bracket and anything within 6 mm of the block must stand lower than %.1f above the bed; further out, under Z+9 (the collet nut). "
         "The block must be exactly %.2f across X for the turn: measure it)" % (FACE_SIDE, FACE_END, T - 1.0, W)]
    A += BP.START + H.tool_block(20, 12000, "T20")[1:] + facing_deep(W, L, -0.5, "Face the top - 0.5, passes along Y past every edge")
    if csk_items:
        A += counterbores(H, "top", csk_items)
    A += b20_top
    A += RN.ring_section(P, "top", TOP_IN, TOP_IN, "Inside the outline, %.2f deep" % top_deep, which="inside")
    op_top, op_done = openings(RN, N, "top", zc - OVERLAP, 0.5)
    op_bot, _ = openings(RN, N, "bottom", zc + OVERLAP, face_b)
    print("openings cleared:", op_done)
    A += op_top
    fl, fl_top = floors(RN, P, "top", top_env, sil, 0.5, "Top", d_top(top_floor)); A += fl
    A += F2.outline_sel(RN, P, "top", TOP_IN, [TOP_IN[-1]], "The openings' edges (early: inner contours)", True)
    A += fin_top[name]
    t3 = countersinks(H, "top", csk_items) if csk_items else []
    spt = (H.tool_block(SPOT_T, 12000, "T%d, the 30 deg V-bit: centre marks for the holes drilled by hand" % SPOT_T) + sp_top + H.end_block()) if sp_top else []
    A += H.end_block() + t3 + spt + t9_top
    A += H.tool_block(20, 12000, "The outline last - T20, one bit wide, %.2f below the faced top (thin tabs)" % (d_top(top_floor) - 0.5))
    A += F2.outline_sel(RN, P, "top", TOP_OUT, [TOP_OUT[-1]], "The outline, %.2f below the faced top" % (d_top(top_floor) - 0.5), False)
    A += H.end_block() + ["G28", "M30", ""]
    B = ["(eye back - %s - BOTTOM SIDE. Turned over LIKE A PAGE: the front edge stays at the front, the RIGHT edge goes to the bracket's left leg; tools: T20%s (%d tool loads))"
         % (what, (", T%d" % SPOT_T if sp_bot else "") + (", T9" if t9_bot else "") + (", T20 again" if small_bot else ""), swaps_bot), hdr,
         "(XY zero: X on the left edge as it now sits, Y on the front edge. Built for the block %.2f thick after the top's facing: measure it, and tell me if it is off by more than 0.2)" % FACED,
         "(faces %.2f off this side first, so both faces are flat%s; %.1f mm tabs, the free cut last)" % (face_b, " and the T20 reaches the rim's underside" if face_b > FACE_BOTTOM_MIN + 1e-6 else "", TAB_T),
         ("(L BRACKET AND CLAMPS: the facing takes the cutter's edge %.1f past the sides and %.1f past the front and back at Z-%.2f, so the bracket "
          "and anything within 6 mm of the block must stand lower than %.1f above the bed. MEASURE THE BRACKET, or take it off once the block is "
          "clamped and zeroed. The facing can't stop short of it: the free cut goes to Z-%.2f within 5 mm of every face, and the collet nut needs "
          "the faced surface round it. Clamps further out: below the top)" % (FACE_SIDE, FACE_END, face_b, FACED - face_b - 0.5, max(FREE + [bot_to]))
          if face_b else
          "(L BRACKET AND CLAMPS: nothing cuts within 3.5 of a face; keep them below the top. The first move after each tool change is at Z15)")]
    B += BP.START + H.tool_block(20, 12000, "T20")[1:]
    if face_b:
        B += facing_deep(W, L, -face_b, "Face this side %.2f down, passes along Y past every edge: waste under the part" % face_b)
    B += RN.ring_section(P, "bottom", BOT_IN, BOT_IN, "Inside the outline, %.2f deep" % bot_to, z_start=face_b, which="inside")
    B += op_bot
    fl, fl_bot = floors(RN, P, "bottom", bot_env, sil, face_b, "Bottom", SK); B += fl
    B += b20_bot
    B += F2.outline_sel(RN, P, "bottom", BOT_IN, [BOT_IN[-1]], "The openings' edges (early: inner contours)", True, z_start=face_b)
    B += fin_bot[name]
    B += H.end_block()
    if sp_bot:
        B += H.tool_block(SPOT_T, 12000, "T%d, the 30 deg V-bit: centre marks for the holes drilled by hand" % SPOT_T) + sp_bot + H.end_block()
    B += t9_bot
    if small_bot:
        B += H.tool_block(20, 12000, "The outline last, %.2f deep (2 mm skin left), then free the part on its tabs - T20" % SK)
    else:
        B += ["", "(The outline last, %.2f deep (2 mm skin left), then free the part on its tabs - T20, already in)" % SK]
    B += F2.outline_sel(RN, P, "bottom", [round((face_b + SK) / 2, 3), SK], [SK], "The outline, %.2f deep" % SK, False, z_start=face_b)
    B += RN.through_section(PL, "bottom", FREE, FREE, SK, "Free the part - the very last cut, 1 mm steps through the skin, the tabs hold it")
    B += H.end_block() + ["G28", "M30", ""]
    zones = TB.zones(tab_list)
    A, na = TB.clamp(A, zones, PL, "top"); B, nb = TB.clamp(B, zones, PL, "bottom")
    A, airA = H.drop_air(A, m_top, z0.copy()); B, airB = H.drop_air(B, m_bot, z0.copy())
    H.LIFT_OVER = CLEAR
    A, la, sa = H.relink(A, m_top, z0.copy(), margin=CLEAR); B, lb, sb = H.relink(B, m_bot, z0.copy(), margin=CLEAR)
    A, B = clear_entries(A, -0.5), clear_entries(B, -face_b)
    plA, otA, slA = H.analyse(A, m_top, surf=z0); A = H.make_safe(A, plA, otA, slA)
    plB, otB, slB = H.analyse(B, m_bot, surf=z0); B = H.make_safe(B, plB, otB, slB)
    A, B = high_after_tool_change(A), high_after_tool_change(B)
    H.check_travel(A, name + "_TOP")
    H.Z_BOTTOM = -(REACH + face_b + 0.05)                        # the bottom's reach is from its faced surface
    H.check_travel(B, name + "_BOTTOM")
    fa, fb = os.path.join(OUT, name + "_TOP.cnc"), os.path.join(OUT, name + "_BOTTOM_page.cnc")
    open(fa, "w").write("\n".join(A) + "\n"); open(fb, "w").write("\n".join(B) + "\n")
    print("floors: top %s, bottom %s" % (fl_top, fl_bot))
    print("tabs (x, y, underside..top):", [(round(float(t[1][0]), 1), round(float(t[1][1]), 1), round(t[3] - TAB_T, 2), round(t[3], 2)) for t in tab_list])
    print("moves held over tabs: top %d bottom %d; air passes dropped %s %s; links lowered %d %d" % (na, nb, airA, airB, la, lb))
    hand = [dict(what=o["what"], d=o["d"], depth=o["depth"], side=o["side"]) for o in ops if o["kind"] == "spot"]
    rep = dict(block=[W, L, T], faced_top=0.5, faced_bottom=face_b, top_inside=TOP_IN, bottom_inside=BOT_IN, tab=[tab_bot, tab_top],
               outer_slot_top=top_floor, skin=SK, free=FREE, tabs=[(list(map(float, t[1])), t[3]) for t in tab_list],
               tool_loads=[swaps_top, swaps_bot], drill_by_hand=hand,
               safe_entries=[len([q for q in plA if isinstance(q, int)]), len([q for q in plB if isinstance(q, int)])],
               other_rapids_into_wood=[len(otA), len(otB)], zero="top of the stock, both sides")
    json.dump(rep, open(os.path.join(OUT, name + ".json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in rep.items() if k not in ("tabs", "drill_by_hand")}))


if __name__ == "__main__":
    build(sys.argv[1])
