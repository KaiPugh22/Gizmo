"""Carry on with the rack teeth after a broken 0.8 bit (Kai, 2026-12-11: "bit snapped already at 10%").

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/wing_alu5_nest/resume_teeth.py [--from R2]

Reads nc/2_SETUP2_TOP_UP_ALL_IN_ONE_ORIGIN_FRONT_LEFT.cnc (the reviewed moves, zero at the front-left) and writes:
  nc/2R1_RESUME_rack_teeth_from_<gap>_T4_ORIGIN_FRONT_LEFT.cnc   the teeth from that gap on, T4 only
  nc/2R2_REST_after_the_teeth[_no_engraving]_ORIGIN_FRONT_LEFT.cnc   chamfer, countersinks, engraving, outlines, freeing
The teeth moves are the reviewed ones, line for line. Two things are ADDED, both in air:
  - before each new level of a gap, a rapid straight up to Z2 out of the slot, so chips can blow clear (each level
    starts in the open tip channel, where the reviewed file plunges anyway);
  - before each gap, a lift to Z20 and a slow 10 s move marked PAUSE, the moment to feed-hold, clean the bit and
    put a drop of lubricant in the gap.
The script checks that nothing else differs and refuses to write otherwise. README.md, "After the broken bit".
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NC = os.path.join(HERE, "nc")
SRC = os.path.join(NC, "2_SETUP2_TOP_UP_ALL_IN_ONE_ORIGIN_FRONT_LEFT.cnc")
PLAIN = re.compile(r"^[^()]*\([^()]*\)\s*$")
GAP = re.compile(r"^\((right|left) rack - gap (\d) of 7 ")


def code(lines):
    return [re.sub(r"\(.*$", "", l).strip() for l in lines if re.sub(r"\(.*$", "", l).strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", default="R2", help="R1..R7 or L1..L7: the gap to start again at")
    a = ap.parse_args()
    ls = open(SRC).read().splitlines()
    sec = [i for i, l in enumerate(ls) if l.startswith("(===")]
    assert len(sec) == 5 and "2b_SETUP2_rack_teeth_T4" in ls[sec[1]], sec
    head_end = next(i for i, l in enumerate(ls) if l.startswith("(==="))
    t4 = ls[sec[1] + 1:sec[2]]
    gaps = [(i, ("R" if GAP.match(l).group(1) == "right" else "L") + GAP.match(l).group(2)) for i, l in enumerate(t4) if GAP.match(l)]
    names = [g for _, g in gaps]
    assert len(gaps) == 14 and a.start in names, (names, a.start)
    k0 = names.index(a.start)
    pre = t4[:gaps[0][0]]                                  # G90 .. T4M6 .. G0 Z20
    end = next(i for i in range(len(t4) - 1, 0, -1) if t4[i].startswith("G0 Z20"))
    tail = t4[end:]                                        # G0 Z20.0 .. M852
    body, want, n_lift, n_pause = [], [], 0, 0
    todo = len(names) - k0
    for j in range(k0, len(gaps)):
        i0 = gaps[j][0]
        i1 = gaps[j + 1][0] if j + 1 < len(gaps) else end
        blk = t4[i0:i1]
        want += blk
        n_pause += 1
        body += ["G0 Z20",
                 "(PAUSE %d of %d before %s rack gap %s: FEED HOLD NOW - brush the bit clean, check it is whole, put a drop of lubricant in this gap and blow the chips out - then resume)"
                 % (n_pause, todo, "the right" if names[j][0] == "R" else "the left", names[j][1]),
                 "G1 Z19 F6"]
        pos, z = None, 99.0
        for l in blk:
            c = re.sub(r"\(.*$", "", l)
            m = re.match(r"^G1 X([-\d.]+) Y([-\d.]+) Z(-[\d.]+) F100\s*$", c.strip())
            if m and pos == (m.group(1), m.group(2)) and z < 0:   # the next level's plunge, on the spot, in the tip channel
                body.append("G0 Z2")
                n_lift += 1
            w = dict(re.findall(r"([XYZ])([-\d.]+)", c))
            if "X" in w and "Y" in w:
                pos = (w["X"], w["Y"])
            if "Z" in w:
                z = float(w["Z"])
            body.append(l)
    hdr = [
        "(WING NEST, 5 mm 6061 L PLATE - SETUP 2, RACK TEETH AGAIN FROM %s RACK GAP %s ON - TOOL T4, the 0.8 corn cob - ORIGIN AT THE FRONT-LEFT, same zero as the file that broke the bit: do not move the plate or re-zero XY)"
        % ("THE RIGHT" if a.start[0] == "R" else "THE LEFT", a.start[1]),
        "(BEFORE YOU START: find the broken tip. If it is stuck in the gap, pick it out - a new bit that meets it snaps at once. Fit a new 0.8 bit, flute 5.5 or more)",
        "(SAME MOVES AS THE REVIEWED FILE from that gap on, with two additions in air: a lift to Z2 out of the slot before every level, and before every gap a lift to Z20 and a slow 10 s move marked PAUSE)",
        "(AT EVERY PAUSE, %d of them: feed hold, brush the bit clean, a drop of lubricant in the next gap, blow the chips out, resume. The first gap re-cuts air down to where the bit broke)" % todo,
        "(IF IT SQUEALS OR THE BIT LOADS UP WITH ALUMINIUM: feed override down to 60 or 70 percent. If a second bit breaks, stop and do not fit a third - see the README)",
        "(AFTER THIS FILE: run 2R2_REST_after_the_teeth, same zero)",
    ]
    out = hdr + pre + body + tail + ["G28", "M30"]
    # ---- proof: taking the additions out gives exactly the reviewed lines
    strip, i = [], 0
    while i < len(body):
        if body[i] == "G0 Z20" and i + 2 < len(body) and body[i + 1].startswith("(PAUSE") and body[i + 2] == "G1 Z19 F6":
            i += 3
            continue
        strip.append(body[i]); i += 1
    core, it = [], iter(want)
    nxt = next(it)
    for l in strip:
        if l == nxt:
            core.append(l)
            nxt = next(it, None)
        else:
            assert l == "G0 Z2", "unexpected added line %r" % l
    assert nxt is None and core == want, "the resume file lost or changed a reviewed line"
    assert n_lift == 11 * todo, (n_lift, todo)
    bad = [i + 1 for i, l in enumerate(out) if ("(" in l or ")" in l) and not PLAIN.match(l)]
    assert not bad, "comment with a bracket inside it on lines %s" % bad[:5]
    f1 = "2R1_RESUME_rack_teeth_from_%s_T4_ORIGIN_FRONT_LEFT.cnc" % a.start
    open(os.path.join(NC, f1), "w").write("\n".join(out) + "\n")
    print("%s: %d lines, %d gaps, %d pauses, %d lifts added, %d reviewed lines kept" % (f1, len(out), todo, n_pause, n_lift, len(want)))
    # ---- the rest, after the teeth: sections 3, 4, 5 as they are
    for eng in (True, False):
        parts = [ls[sec[2]:sec[3]], ls[sec[3]:sec[4]] if eng else [], ls[sec[4]:]]
        rest = [l for p in parts for l in p]
        h2 = ["(WING NEST, 5 mm 6061 L PLATE - SETUP 2, THE REST AFTER THE RACK TEETH%s: chamfer and countersinks T3, %soutlines and freeing T1 - ORIGIN AT THE FRONT-LEFT, same zero: do not move the plate or re-zero XY)"
              % ("" if eng else ", WITHOUT THE CAP ENGRAVING", "cap engraving T2, " if eng else ""),
              "(SAME MOVES AS THE REVIEWED ALL-IN-ONE from its third section on. The last section frees every part, the racks included: run it only when the teeth are finished or given up)"]
        out2 = h2 + rest
        src_rest = ls[sec[2]:] if eng else ls[sec[2]:sec[3]] + ls[sec[4]:]
        assert code(out2) == code(src_rest)
        bad = [i + 1 for i, l in enumerate(out2) if ("(" in l or ")" in l) and not PLAIN.match(l)]
        assert not bad, bad[:5]
        f2 = "2R2_REST_after_the_teeth%s_ORIGIN_FRONT_LEFT.cnc" % ("" if eng else "_no_engraving")
        open(os.path.join(NC, f2), "w").write("\n".join(out2) + "\n")
        print("%s: %d lines" % (f2, len(out2)))
    sys.exit(0)


if __name__ == "__main__":
    main()
