"""
Block 1 one part at a time: for each part, its top side, the block turned
over, its bottom side down to freeing it, the block turned back. Writes
nc/by_part/NN_<part>_TOP.cnc and NN_<part>_BOTTOM.cnc in running order; the
first TOP program also faces the whole block. README.md, "One part at a
time", has the run order and why.

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/block1/by_part_nc.py
"""
import json, math, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import holes_nc as H      # noqa: E402
import ring_nc as RN      # noqa: E402
import nc_sim as N        # noqa: E402
import eye_pocket         # noqa: E402

OUT = os.path.join(HERE, "nc", "by_part")
W, L, T = N.W, N.L, N.T
# Fusion's finishing passes only, not its fine roughing: README, "Part by part".
TOP_OPS = ["5 Finish walls inside the parts", "6 Finish tops and floors"]
BOT_OPS = ["3 Finish walls inside the parts", "4 Finish tops and floors"]
START = ["G90 G94", "G17", "G21"]


def cut_lines(surf, lines, to_model):
    with tempfile.NamedTemporaryFile("w", suffix=".cnc") as fh:
        fh.write("\n".join(lines)); fh.flush()
        pts, _, _ = N.moves(fh.name)
    N.cut(surf, pts, 0, to_model)


def near_map(names):
    """Each cell's nearest part within 6 mm of its outline, -1 elsewhere."""
    from scipy.ndimage import distance_transform_edt
    lab = N.np.full((int(round(W / N.PX)), int(round(L / N.PX))), -1)
    best = N.np.full(lab.shape, 1e9)
    for k, n in enumerate(names):
        t, _ = N.envelopes([n])
        d = distance_transform_edt(~N.np.isfinite(t)) * N.PX
        m = d < best; lab[m] = k; best[m] = d[m]
    lab[best > 6.0] = -1
    return lab


def split(c, lab, names, to_model):
    """A Fusion piece that cuts round two parts without lifting is split where
    it passes from one to the other; each half starts with a rapid over its
    start, a straight move down (made into pecks where there is wood) and its
    own mode and feed. README, "One part at a time"."""
    import re
    x, y, z = c["start"]; mode = 0; feed = c["feed"]
    pieces = []; cur = dict(start=c["start"], feed=feed, lines=[], part=None, head=None)
    for raw in c["lines"]:
        s = re.sub(r"\(.*?\)", "", raw).strip().upper()
        w = dict((k, float(v)) for k, v in re.findall(r"([XYZF])([-+]?(?:\d+\.?\d*|\.\d+))", s))
        g = [int(q) for q in re.findall(r"G(\d+)", s) if int(q) in (0, 1, 2, 3)]
        m_new = g[-1] if g else mode
        nx_, ny_, nz_ = w.get("X", x), w.get("Y", y), w.get("Z", z)
        part = None
        if nz_ is not None and nz_ < 0 and nx_ is not None:
            mx, my = to_model(nx_, ny_)
            i, j = int(mx / N.PX), int(my / N.PX)
            if 0 <= i < lab.shape[0] and 0 <= j < lab.shape[1] and lab[i, j] >= 0:
                part = names[lab[i, j]]
        if part is not None and cur["part"] is not None and part != cur["part"] and m_new != 0:
            pieces.append(cur)
            # The move that crosses over is Fusion's link between the two parts,
            # made with both rings cut. Here the other part's ring may still be
            # wood, so the second half starts where this move enters its own
            # part's zone (whose ring is cut first), or at its end for an arc.
            sx, sy, sz = nx_, ny_, nz_
            line = None
            if m_new == 1:
                n = max(1, int(math.hypot(nx_ - x, ny_ - y) / 0.1))
                for k in range(n + 1):
                    t = k / n
                    px, py, pz = x + (nx_ - x) * t, y + (ny_ - y) * t, z + (nz_ - z) * t
                    mx, my = to_model(px, py)
                    i, j = int(mx / N.PX), int(my / N.PX)
                    if 0 <= i < lab.shape[0] and 0 <= j < lab.shape[1] and lab[i, j] >= 0 and names[lab[i, j]] == part:
                        sx, sy, sz = px, py, pz
                        break
                if math.hypot(nx_ - sx, ny_ - sy) > 1e-3 or abs(nz_ - sz) > 1e-3:
                    line = "G1 X%.3f Y%.3f Z%.3f F%g" % (nx_, ny_, nz_, w.get("F", feed))
            cur = dict(start=(sx, sy, sz), feed=w.get("F", feed), lines=[line] if line else [], part=part,
                       head=["G0 Z%.1f" % RN.SAFE, "G0 X%.3f Y%.3f" % (sx, sy), "G0 Z%.1f" % RN.LINK,
                             "G1 Z%.3f F%d" % (sz, H.F_PLUNGE)] + ([] if line else ["G%d F%g" % (1 if m_new == 0 else m_new, w.get("F", feed))]))
            if not line:
                # the crossing move was an arc, skipped: the head sets the feed in G1, and the
                # next line that moves gets the arc's own G word if it has none
                cur["head"][-1] = "G1 F%g" % w.get("F", feed)
                cur["pending"] = m_new
        else:
            if cur.get("pending") and re.search(r"[XYZ]", s):
                pm = cur.pop("pending")
                if not g:
                    raw = "G%d " % pm + raw
            cur["lines"].append(raw)
            if cur["part"] is None and part is not None:
                cur["part"] = part
        if "F" in w:
            feed = w["F"]
        mode = m_new; x, y, z = nx_, ny_, nz_
    pieces.append(cur)
    return pieces


def piece_code(p):
    return p["head"] + p["lines"] if p.get("head") else RN.chunk_code(p)


def by_part(body, titles, to_model, boxes, names, lab):
    got = {n: [] for n in names}; n_split = 0
    for t in titles:
        for c in RN.chunks(RN.op_lines(body, t), to_model, boxes):
            if not c["part"]:
                continue
            ps = split(c, lab, names, to_model)
            n_split += len(ps) - 1
            for p in ps:
                got[p["part"] or c["part"]].append(p)
    print("Fusion pieces split between parts:", n_split)
    return got


def engrave_for(eng, name):
    k = next(i for i, s in enumerate(eng) if s.startswith("(%s:" % name))
    e = next(i for i in range(k + 1, len(eng)) if eng[i].startswith("(") and ":" in eng[i] or eng[i].strip() == "M400")
    return eng[k:e]



def rest_blocks(H, OF, csk, rest):
    """The countersinks (T3) and the rest pass: on T3 too, or on T14, the tapered ball nose."""
    if OF.REST_T == 3:
        return t3_block(H, csk, rest)
    out = t3_block(H, csk, [])
    if rest:
        out += H.tool_block(14, OF.REST[14]["S"], "Rest - T14 tapered ball nose") + rest + H.end_block()
    return out


def t3_block(H, csk, rest):
    """One T3 block: the countersinks, if any, then the rest pass."""
    if not csk and not rest:
        return []
    out = H.csk_section(csk)[:-len(H.end_block())] if csk else H.tool_block(3, 10000, "Rest - T3 90 deg chamfer bit")
    return out + rest + H.end_block()


def main():
    LAY = json.load(open(os.path.join(HERE, "block1_layout.json")))
    parts_dir = os.path.join(HERE, "nc", "parts")
    dx_top = LAY.get("shift_x", 0.0)
    dx_bottom = (W - LAY.get("fusion_block_w", W)) - LAY.get("shift_x", 0.0)
    top_body = H.moved_x(H.body(os.path.join(parts_dir, "block1_1_top.cnc")), dx_top)
    turned = H.moved_x(H.body(os.path.join(parts_dir, "block1_2_turned.cnc")), dx_bottom)
    eng = open(os.path.join(parts_dir, "block1_3_engrave.cnc")).read().splitlines()
    eye_top, eye_bottom = eye_pocket.sections()
    drills, csks, _ = H.plan()
    top_env, bot_env = N.envelopes()
    names = list(LAY["parts"])
    P = {n: RN.Part(n, top_env, bot_env) for n in names}
    boxes = {n: LAY["parts"][n]["box"] for n in names}
    m_top, m_bot = (lambda x, y: (x, y)), (lambda x, y: (W - x, y))
    lab = near_map(names)
    inside_top = by_part(top_body, TOP_OPS, m_top, boxes, names, lab)
    inside_bot = by_part(turned, BOT_OPS, m_bot, boxes, names, lab)
    order = RN.order({n: P[n].centre for n in names}, (0.0, 0.0))
    import ocl_finish as OF
    RN.aggressive(); OF.aggressive()                             # README, "Aggressive profile"
    fin_top = OF.sections([P[n] for n in order], "top")          # OpenCAMLib, in place of Fusion's finishing
    fin_bot = OF.sections([P[n] for n in order], "bottom")
    import tabs as TB                                            # README, "Tabs"
    tab_list = TB.place([P[n] for n in order]); tab_zones = TB.zones(tab_list)
    json.dump([(t[0], list(map(float, t[1])), list(map(float, t[2])), t[3]) for t in tab_list], open(os.path.join(OUT, "tabs.json"), "w"), indent=1)
    facing = top_body[:top_body.index("(2 Rough round the parts)")]      # G90.., T20, the facing
    os.makedirs(OUT, exist_ok=True)
    s_top = N.np.zeros((int(round(W / N.PX)), int(round(L / N.PX)))); s_bot = s_top.copy()
    report = []
    for k, n in enumerate(order, 1):
        # ---- top side
        A = H.header(os.path.join(parts_dir, "block1_1_top.cnc"),
                     "block 1, part %d of %d: %s - TOP SIDE, block as it comes (%s), zero front-left corner, Z on the top"
                     % (k, len(order), n, "face it first" if k == 1 else "faced already, back on the tape"))
        A += START + H.tool_block(20, 12000, "T20")[1:]
        if k == 1:
            import small_blank as SB
            A += SB.facing(W, L)
        if n == "eye_front":
            A += eye_top + [""]
        A += RN.ring_section(P[n], "top", RN.TOP_ROUGH, RN.TOP_FINISH, "Round the part, contours 12 deep")
        A += fin_top[n]
        after = s_top.copy(); cut_lines(after, A, m_top)
        A += H.end_block() + rest_blocks(H, OF, [], OF.cone_rest([P[n]], "top", after).get(n, []))
        for _, tn, _, _ in H.PILOTS:
            items = [h for h in drills["top"] if h["T"] == tn and h["part"] == n]
            if items:
                A += H.drill_section("top", items, tn)
        A += ["G28", "M30", ""]
        # ---- bottom side
        B = H.header(os.path.join(parts_dir, "block1_2_turned.cnc"),
                     "block 1, part %d of %d: %s - BOTTOM SIDE, turned over like a page, zero front-left corner again, Z on the new top"
                     % (k, len(order), n))
        B += START + H.tool_block(20, 12000, "T20")[1:]
        if n == "eye_front":
            B += eye_bottom + [""]
        B += RN.ring_section(P[n], "bottom", RN.BOT_ROUGH, RN.BOT_FINISH, "Round the part, contours 9 deep")
        B += fin_bot[n]
        after = s_bot.copy(); cut_lines(after, B, m_bot)
        rest_b = OF.cone_rest([P[n]], "bottom", after).get(n, [])
        B += H.end_block()
        for _, tn, _, _ in H.PILOTS:
            items = [h for h in drills["bottom"] if h["T"] == tn and h["part"] == n]
            if items:
                B += H.drill_section("bottom", items, tn)
        mine = [c for c in csks if c.get("open_bottom") and c["part"] == n]
        B += rest_blocks(H, OF, mine, rest_b)
        if any(s.startswith("(%s:" % n) for s in eng):
            B += H.tool_block(2, 12000, "Star chart - T2")
            B += ["G0 Z5.000"] + engrave_for(eng, n) + ["G0 Z5.000"] + H.end_block()
        B += H.tool_block(20, 12000, "Free the part - T20, a slot round it %g to %g deep" % (RN.BOT_DEPTH, RN.DEEPEST))
        B += RN.through_section([P[n]], "bottom", RN.THRU_ROUGH, RN.THRU_FINISH, RN.BOT_DEPTH, "Free the part - %s" % n)
        B += H.end_block() + ["G28", "M30", ""]
        # ---- safety against the block as the earlier programs left it, then cut it in
        A, airA = H.drop_air(A, m_top, s_top.copy())
        A, tabbed = TB.clamp(A, tab_zones, [P[q] for q in order], "top")
        B, tabbed_b = TB.clamp(B, tab_zones, [P[q] for q in order], "bottom")
        B, airB = H.drop_air(B, m_bot, s_bot.copy())
        plA, otA, slA = H.analyse(A, m_top, surf=s_top)
        A = H.make_safe(A, plA, otA, slA)
        cut_lines(s_top, A, m_top)
        plB, otB, slB = H.analyse(B, m_bot, surf=s_bot)
        B = H.make_safe(B, plB, otB, slB)
        cut_lines(s_bot, B, m_bot)
        fa = os.path.join(OUT, "%02d_%s_TOP.cnc" % (k, n)); fb = os.path.join(OUT, "%02d_%s_BOTTOM.cnc" % (k, n))
        H.write_program(fa, A); H.write_program(fb, B)
        r = dict(part=n, top=os.path.basename(fa), bottom=os.path.basename(fb),
                 safe_entries=[len([q for q in plA if isinstance(q, int)]), len([q for q in plB if isinstance(q, int)])],
                 slowed=[len(slA), len(slB)], other_rapids_into_wood=[len(otA), len(otB)], air_passes_dropped=[airA, airB])
        report.append(r); print(r)
    json.dump(dict(order=order, block=[W, L, T], programs=report), open(os.path.join(OUT, "by_part.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
