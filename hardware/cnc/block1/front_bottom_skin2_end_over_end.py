"""Front BOTTOM (README.md, "The front's bottom: 2 mm skin, free cut last"), end over end, 2 mm skin while carving, freeing cut last on the 6 tabs."""
import sys, os, json
M = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, M)
RELINK = True
OUTF = sys.argv[1] if len(sys.argv) > 1 else M + "/nc/front_108/front_BOTTOM_end_over_end_skin2.cnc"
import front_offcut as FO, holes_nc as H, ring_nc as RN, nc_sim as N, by_part_nc as BP, eye_pocket, ocl_finish as OF, small_blank as SB
import tabs as TB
assert N.FLIP == "y"
SKIN_DEPTH = 6.5                       # outline ring stops here: 20.5 - 12 (top ring) - 2.0 skin
OUTLINE_ROUGH, OUTLINE_FINISH = [4.0, SKIN_DEPTH], [5.0, SKIN_DEPTH]
FREE = [7.5, 8.5, 9.5]
DEEP = [11.5, 13.5, 15.5, 17.0]          # then down to each tab's underside (clamped to 2.5 thick); air passes dropped                 # 1 mm steps through the skin, last 1.0 past the top ring floor (8.5) for thickness error

def outline_section(part, side, levels, skin, finish, title, near, r_bore=28.0):
    """ring_nc.ring_section(which="outline"), but only loops wholly inside the eye bore go below the
    skin depth: the bore's waste is milled away through, not left as loose crescents for the free cut."""
    np = N.np
    from scipy.ndimage import label
    out = ["", "(%s - %s)" % (title, part.name), "G0 Z%.1f" % RN.SAFE, "S%d M3" % RN.S_ROUGH]
    pos = None; top = RN.surface_z(side)
    regions, _ = label(part.rough_area(side, RN.model_z(side, levels[0])))
    items = []; nb = 0
    for k, d in enumerate(levels):
        z_from = top if k == 0 else -levels[k - 1]
        for lp, slot in part.rough_loops(side, RN.model_z(side, d)):
            ii = (lp[:, 0] / RN.PX - part.i0).astype(int).clip(0, part.d_sil.shape[0] - 1)
            jj = (lp[:, 1] / RN.PX - part.j0).astype(int).clip(0, part.d_sil.shape[1] - 1)
            if not np.median(part.d_sil[ii, jj]) > 0.3:
                continue
            bore = np.hypot(lp[:, 0] - near[0], lp[:, 1] - near[1]).max() < r_bore
            if d > skin + 1e-9 and not bore:
                continue
            nb += bore and d > skin
            items.append((part.region_of(lp, regions), k, z_from, d, lp, slot))
    seen = []
    for it in items:
        if it[0] not in seen:
            seen.append(it[0])
    for reg in seen:
        for _, k, z_from, d, lp, slot in sorted((it for it in items if it[0] == reg), key=lambda it: it[1]):
            lines, pos = RN.loop_code(side, lp, z_from, -d, RN.F_SLOT if slot else RN.F_ROUGH, pos, RN.SPIRAL_LAP if slot else None)
            out += lines
    lines, pos = RN.finish_code(side, part.finish_paths(side, 0.0, finish[-1], finish), RN.surface_z(side), pos)
    out += ["S%d M3" % RN.S_FINISH] + lines + ["G0 Z%.1f" % RN.SAFE]
    print("bore loops below the skin depth:", nb)
    return out

P = RN.Part(FO.PART, *N.envelopes())
drills, csks, _ = H.plan()
eye_top, eye_bottom = eye_pocket.sections()
m_bot = N.bottom_xy
fin_bot = OF.sections([P], "bottom")
z0 = N.np.zeros((int(round(N.W / N.PX)), int(round(N.L / N.PX))))
B = ["(eye front - BOTTOM SIDE, TURNED END OVER END: the back edge comes to the front, the SAME LEFT EDGE stays on the bracket (no spacer needed: the cutter stays 0.5 above a 5 mm bracket on the 20.0 faced block))",
     "(zero X on the block's left edge, Y on the edge now at the front (the one that was at the back), Z on the new top. 2 mm skin while carving, the freeing cut last, held by 6 tabs; stays above a 5 mm bracket - no spacer needed)"]
B += BP.START + H.tool_block(20, 12000, "T20")[1:] + eye_bottom + [""]
B += RN.ring_section(P, "bottom", RN.BOT_ROUGH, RN.BOT_FINISH, "Inside the outline, %g deep" % RN.BOT_DEPTH, which="inside")
B += fin_bot[FO.PART]
after = z0.copy(); BP.cut_lines(after, B, m_bot)
rest_b = OF.cone_rest([P], "bottom", after).get(FO.PART, [])
B += H.end_block()
B += H.hole_sections("bottom", drills)      # bored with a smaller corn bit, not drilled (README, "Holes are bored")
for h in drills["bottom"]:                    # each bored hole must still meet the top side's drilling
    top = [t for t in drills["top"] if abs(t["x"] - h["x"]) < 0.05 and abs(t["y"] - h["y"]) < 0.05]
    if "bored_to" in h and top and h["bored_to"] < top[0]["stop"] + 0.5:
        raise SystemExit("hole at %.2f %.2f: bored to %.2f, the top side only reached %.2f" % (h["x"], h["y"], h["bored_to"], top[0]["stop"]))
B += BP.t3_block(H, [c for c in csks if c.get("open_bottom")], rest_b)
B += H.tool_block(20, 12000, "The outline last, %g deep (2 mm skin left), then free the part on its tabs - T20" % SKIN_DEPTH)
B += outline_section(P, "bottom", OUTLINE_ROUGH + FREE, SKIN_DEPTH, OUTLINE_FINISH, "The outline, contours %g deep, one bit wide (the eye bore's edge right through)" % SKIN_DEPTH, N.LAY["eye_near"])
k_free = len(B)
B += RN.through_section([P], "bottom", FREE, FREE, SKIN_DEPTH, "Free the part - the very last cut, 1 mm steps through the skin, the tabs hold it")
B += RN.through_section([P], "bottom", DEEP, DEEP, FREE[-1], "Free the part, deeper - only where the top side left the tabs standing, down to 2.5 mm tabs")
B += H.end_block() + ["G28", "M30", ""]
tab_list = TB.place([P]); zones = TB.zones(tab_list)
old = json.load(open(M + "/nc/front_108/tabs.json"))
same = len(old) == len(tab_list) and all(max(abs(a - b) for a, b in zip(o[1] + o[2] + [o[3]], list(t[1]) + list(t[2]) + [t[3]])) < 1e-6 for o, t in zip(old, tab_list))
print("tabs:", len(tab_list), "same as the top side's:", same)
B, nt = TB.clamp(B, zones, [P], "bottom"); print("moves held over tabs:", nt)
i_free = next(i for i, l in enumerate(B) if l.startswith("(Free the part"))
head, air = H.drop_air(B[:i_free], m_bot, z0.copy()); print("air passes dropped before the free cut:", air)
i_deep = next(i for i, l in enumerate(B) if l.startswith("(Free the part, deeper"))
surf = z0.copy(); pts, _, _ = N.moves(head + B[i_free:i_deep]); N.cut(surf, pts, 0, m_bot)
deep, air2 = H.drop_air(B[i_deep:], m_bot, surf); print("air passes dropped in the deeper free levels:", air2)
B = head + B[i_free:i_deep] + deep         # 7.5-9.5 keep every pass: margin if the block is thicker than 20.5
if RELINK:                                  # links only as high as the wood needs (README, "Ordering and linking the 3D finish")
    B, nl, saved = H.relink(B, m_bot, z0.copy()); print("links lowered:", nl, "mm of Z travel saved: %.0f" % saved)
import bracket
B, nb = bracket.clear(B, -14.5, 2.6); print("points held above the 5 mm bracket:", nb)   # no spacer needed
pl, ot, sl = H.analyse(B, m_bot, surf=z0); B = H.make_safe(B, pl, ot, sl)
print("safe entries", len([q for q in pl if isinstance(q, int)]), "slowed", len(sl), "other rapids into wood", len(ot))
i3 = next(i for i, l in enumerate(B) if l.startswith("T3M6"))
j3 = next(k for k in range(i3, len(B)) if B[k].startswith("S") and "M3" in B[k]); B[j3] = "S12000 M3"   # rest pass at 12000, as in the file that ran
H.write_program(OUTF, B); print("written", OUTF)
