"""Setup 2 as ONE file (Kai, 2026-12-11: "Why are there so many setups? Why can't we just do a top and bottom?").

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/wing_alu5_nest/join_setup2.py

The plate has two setups, underside up then top up. Setup 2 was posted as one file per tool (2a, 2b, 2c, 2d, 2e).
This joins them, in that order, into one program with the tool changes inside it; the Carvera stops at each change
for the swap. Nothing is re-planned: every code line is the split files' own, in order, less the G28 and M30 that
ended each file but the last. It checks that itself and refuses to write otherwise. README.md, "One file per side".
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NC = os.path.join(HERE, "nc")
PARTS = ("2a_SETUP2_facing_tip_channels_holes_bores_T1.cnc", "2b_SETUP2_rack_teeth_T4.cnc",
         "2c_SETUP2_chamfer_countersinks_T3.cnc", "2d_SETUP2_OPTIONAL_cap_engraving_T2.cnc",
         "2e_SETUP2_outlines_then_freeing_LAST_T1.cnc")
PLAIN = re.compile(r"^[^()]*\([^()]*\)\s*$")


def code(lines):
    return [re.sub(r"\(.*$", "", l).strip() for l in lines if re.sub(r"\(.*$", "", l).strip()]


def join(names, out, title):
    head, body, want = [], [], []
    for k, n in enumerate(names):
        ls = open(os.path.join(NC, n)).read().splitlines()
        start = next(i for i, l in enumerate(ls) if l.startswith("G90"))
        if k == 0:
            head = [l for l in ls[:start] if not l.startswith("(TIME") and not l.startswith("(AFTER") and not l.startswith("(ORDER")]
        last = k == len(names) - 1
        part = ls[start:]
        if not last:
            assert part[-2:] == ["G28", "M30"], (n, part[-3:])
            part = part[:-2]
        body += ["", "(=== %s of %d: %s)" % (k + 1, len(names), n.replace(".cnc", ""))] + part
        want += code(ls[start:] if last else ls[start:-2])
    first = [
        "(%s)" % title,
        "(ONE FILE FOR THE WHOLE OF SETUP 2: the same moves as the single files %s, in that order. The machine stops at each tool change for the swap: %s)"
        % (", ".join(n.split("_")[0] for n in names), ", then ".join(re.search(r"_(T\d+)\.cnc$", n).group(1) for n in names)),
        "(AT THE FIRST TOOL CHANGE, T1 out and T4 in: push a 4 x 0.45 brass sleeve into the leaf bore. It must turn freely. If it does not, stop here, run 2a2 on the same zero, then run the single files from 2b on)",
        "(BEFORE THE T4 SECTION: check Z0 on the raw top beside the racks, right to 0.1, and that the 0.8 bit's flute is 5.5 or more. Do not re-zero XY at any tool change)",
        "(LAST SECTION: the outlines, then the freeing laps over every part. Nothing comes loose before it)",
    ]
    lines = first + head[1:] + body          # head[0] is 2a's own title line
    bad = [i + 1 for i, l in enumerate(lines) if ("(" in l or ")" in l) and not PLAIN.match(l)]
    assert not bad, "comment with a bracket inside it on lines %s" % bad[:5]
    assert code(lines) == want, "the joined file's code is not the split files' code in order"
    open(os.path.join(NC, out), "w").write("\n".join(lines) + "\n")
    tools = [re.search(r"T(\d+)\s*M6", l).group(1) for l in lines if re.search(r"T\d+\s*M6", re.sub(r"\(.*$", "", l))]
    print("%s: %d lines, %d code lines, tools T%s" % (out, len(lines), len(want), ", T".join(tools)))


if __name__ == "__main__":
    join(PARTS, "2_SETUP2_TOP_UP_ALL_IN_ONE.cnc",
         "WING NEST, 5 mm 6061 L PLATE - SETUP 2 of 2, THE TOP UP - ALL IN ONE: facing and holes, rack teeth, chamfer and countersinks, cap engraving, outlines and freeing")
    join(tuple(n for n in PARTS if "OPTIONAL" not in n), "2_SETUP2_TOP_UP_ALL_IN_ONE_no_engraving.cnc",
         "WING NEST, 5 mm 6061 L PLATE - SETUP 2 of 2, THE TOP UP - ALL IN ONE WITHOUT THE CAP ENGRAVING: facing and holes, rack teeth, chamfer and countersinks, outlines and freeing")
    sys.exit(0)
