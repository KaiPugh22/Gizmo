"""Pick the finishing file up again after a halt in the cap's outline channel (Kai, 2026-12-11: "I accidentally just
halted the machine at 69% progress on the finishing the 5 mm plate ... give me the rest of that").

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/wing_alu5_nest/resume_finish.py [--z -2.0]

69% of either 2R3 file (with or without the engraving) is inside the right cap's outline channel, at about Z-3.2 to
Z-3.5; the chamfer, countersinks and engraving before it are done. The T1 section is the same in both files. This
writes the T1 section again from the point where the channel's ramp first reaches --z (default -2.0, a millimetre
or more above where it stopped): the bit goes down into the slot it has already cut, runs a few laps in air, then
carries on with everything that was left. Only the entry is new; every other line is the 2R3 file's own, checked.
README.md, "After the broken bit".
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NC = os.path.join(HERE, "nc")
SRC = os.path.join(NC, "2R3_FINISH_cap_leaf_clamp_RACKS_LEFT_IN_ORIGIN_FRONT_LEFT.cnc")
PLAIN = re.compile(r"^[^()]*\([^()]*\)\s*$")


def words(l):
    return dict((k, float(v)) for k, v in re.findall(r"([XYZF])([-+]?\d*\.?\d+)", re.sub(r"\(.*$", "", l)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--z", type=float, default=-2.0)
    a = ap.parse_args()
    ls = open(SRC).read().splitlines()
    s5 = next(i for i, l in enumerate(ls) if l.startswith("(=== 5 of 5"))
    ch = next(i for i, l in enumerate(ls) if i > s5 and l.startswith("(right cap - outline channel"))
    fin = next(i for i, l in enumerate(ls) if i > ch and l.startswith("(right cap - outline finishing"))
    pre = ls[s5 + 1:ch]                                   # G90 .. T1M6 .. G0 Z20
    assert pre[-1].strip() == "G0 Z20", pre[-3:]
    # walk the channel: the first line whose end is at or below --z
    x = y = z = None
    k = None
    for i in range(ch + 1, fin):
        w = words(ls[i])
        px, py, pz = x, y, z
        x, y, z = w.get("X", x), w.get("Y", y), w.get("Z", z)
        if z is not None and z <= a.z + 1e-9 and pz is not None and pz > a.z and None not in (px, py):
            k, start = i, (px, py, pz)
            break
    assert k is not None, "the channel never reaches %g" % a.z
    assert "F" in words(ls[k]), ls[k]
    # the plunge point must already be cut deeper: the same XY comes round again, lower, well before the halt
    halt_earliest = s5 + 3600                              # 69% of the longer file, less 250 lines of doubt
    x = y = z = None
    deeper = None
    for i in range(k + 1, halt_earliest):
        w = words(ls[i])
        x, y, z = w.get("X", x), w.get("Y", y), w.get("Z", z)
        if None not in (x, y, z) and abs(x - start[0]) < 0.02 and abs(y - start[1]) < 0.02 and z <= start[2] - 0.35:
            deeper = (i + 1, z)
            break
    assert deeper, "cannot show the entry point was cut deeper before the halt"
    hdr = [
        "(WING NEST, 5 mm 6061 L PLATE - SETUP 2, THE REST OF THE FINISHING FILE AFTER THE HALT AT 69 PERCENT - TOOL T1 only - ORIGIN AT THE FRONT-LEFT, the same zero: do not move the plate or re-zero XY)",
        "(WHERE IT PICKS UP: the right cap's outline channel, from Z%.2f. The halt was at about Z-3.2 to Z-3.5 in that channel, so the first few laps cut air. The chamfer, countersinks and engraving are already done and are not in this file)" % start[2],
        "(ENTRY: a rapid to X%.3f Y%.3f over the channel, down to Z2, then a slow feed down into the slot that is already cut. After that every line is the finishing file's own: the rest of the cap's outline, the leaf, the clamp, then the freeing laps. The racks stay in the plate)" % (start[0], start[1]),
        "(IF THE MACHINE WAS RESET: home it and keep the work origin as it was. Z0 is the plate top as before; the bit is measured again at the tool change)",
    ]
    entry = ["(Back into the right cap's outline channel where it is already cut)",
             "G0 X%.4f Y%.4f" % (start[0], start[1]), "G0 Z2", "G1 Z%.4f F100" % start[2]]
    out = hdr + pre + entry + ls[k:]
    bad = [i + 1 for i, l in enumerate(out) if ("(" in l or ")" in l) and not PLAIN.match(l)]
    assert not bad, "comment with a bracket inside it on lines %s" % bad[:5]
    assert out[len(hdr) + len(pre) + len(entry):] == ls[k:]
    f = "2R4_RESUME_finish_after_halt_T1_ORIGIN_FRONT_LEFT.cnc"
    open(os.path.join(NC, f), "w").write("\n".join(out) + "\n")
    print("%s: %d lines; picks up at source line %d (%s); entry X%.3f Y%.3f Z%.4f; that point was cut again at source line %d at Z%.3f, before the halt; %d source lines skipped, %d kept"
          % (f, len(out), k + 1, ls[k].strip()[:50], start[0], start[1], start[2], deeper[0], deeper[1], k - ch - 1, len(ls) - k))
    sys.exit(0)


if __name__ == "__main__":
    main()
