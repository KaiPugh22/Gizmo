"""Each front cap's second setup as ONE file, zeroed at the front-left (Kai, 2026-12-11: "Why can't we just do a top
and bottom?" and "on setup 2 origins in wrong place").

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/wing_alu5/cap_one_file_per_side.py [--width 46.7]

The reviewed cap job is file 1 (underside up, zero front-left) and, after the page turn, 2a, 2b and 2c, zeroed on the
front-RIGHT corner with every X negative. This joins 2a + 2b + 2c in order (and a second copy without the engraving,
2b) and adds the blank's width to every X, so setup 2 also zeroes at the front-left. Nothing else changes; the script
checks that line by line and refuses to write otherwise. README.md, "One file per side".
"""
import argparse
import os
import re
import sys
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
XW = re.compile(r"X([-+]?\d*\.?\d+)")
PLAIN = re.compile(r"^[^()]*\([^()]*\)\s*$")


def num(d):
    t = format(d.normalize(), "f")
    return "0" if t in ("-0", "") else t


def code(lines):
    return [re.sub(r"\(.*$", "", l).strip() for l in lines if re.sub(r"\(.*$", "", l).strip()]


def make(side, W, engraving):
    d = os.path.join(HERE, "nc", "cap_%s" % side)
    names = ["cap_%s_2a_TOP_UP_chamfer_T3.cnc" % side] + (["cap_%s_2b_TOP_UP_engraving_fan_T2_OPTIONAL.cnc" % side] if engraving else []) + \
            ["cap_%s_2c_TOP_UP_outline_LAST_T1.cnc" % side]
    body, want = [], []
    for k, n in enumerate(names):
        ls = open(os.path.join(d, n)).read().splitlines()
        a = next(i for i, l in enumerate(ls) if l.startswith("G90"))
        part = ls[a:]
        if k < len(names) - 1:
            assert part[-2:] == ["G28", "M30"], part[-3:]
            part = part[:-2]
        want += code(part)
        body += ["(=== %d of %d: %s)" % (k + 1, len(names), n.replace(".cnc", ""))] + part
    shifted = []
    for l in body:
        k = l.find("(")
        c, com = (l, "") if k < 0 else (l[:k], l[k:])
        shifted.append(XW.sub(lambda m: "X" + num(Decimal(m.group(1)) + W), c) + com)
    who = "LEFT" if side == "L" else "RIGHT"
    hdr = [
        "(WING %s FRONT CAP, 5 mm 6061 - SETUP 2 of 2, THE TOP UP, ALL IN ONE%s: chamfer T3, %soutline and freeing T1 - BLANK %s x 83.8 x 5.00, LONG SIDE ALONG Y)"
        % (who, "" if engraving else " WITHOUT THE ENGRAVING", "fan engraving T2, " if engraving else "", num(W)),
        "(Z0 = THE TOP OF THE PLATE AS IT NOW LIES. XY0 = THE BLANK'S FRONT-LEFT CORNER AS IT NOW LIES, as in setup 1. The blank was turned like a page: the front edge stays the front, the face marked X0 in setup 1 is now on the right. EVERY X IS POSITIVE)",
        "(THE BLANK MUST BE %s ACROSS: the turn mirrors X about that width. From %s to %s it runs as it is, with 2.5 or more spare between the underside pockets and the outline; outside that, rebuild with cap_one_file_per_side.py --width)"
        % (num(W), num(W - Decimal("0.5")), num(W + Decimal("0.5"))),
        "(HOLDING: tape under the whole blank on a flat sacrificial board; CLAMPS ONLY in the front and back 5 mm, Y 0 to 5 and Y 78.8 to 83.8, no taller than 14 over the plate. Every cut stays 3.0 off them and 2.0 inside the left and right faces)",
        "(ONE FILE FOR THE WHOLE SIDE: the same moves as the reviewed files 2a, %s2c in that order. The machine stops at each tool change. Do not re-zero XY at a tool change. The last section frees the cap onto the tape)"
        % ("2b, " if engraving else ""),
        "(AFTER: lift the cap off the tape, deburr the underside edge and the pocket rims, set the two square nuts in with Loctite 638. LUBRICANT: brush on before each tool and again halfway; air on, M7)",
    ]
    out = hdr + shifted
    got = code(shifted)
    assert len(got) == len(want)
    xs = []
    for a, b in zip(want, got):
        xa, xb = XW.findall(a), XW.findall(b)
        assert XW.sub("X#", a) == XW.sub("X#", b) and len(xa) == len(xb), (a, b)
        for u, v in zip(xa, xb):
            assert Decimal(v) == Decimal(u) + W, (a, b)
            xs.append(float(v))
    bad = [i + 1 for i, l in enumerate(out) if ("(" in l or ")" in l) and not PLAIN.match(l)]
    assert not bad, "comment with a bracket inside it on lines %s: %r" % (bad[:5], out[bad[0] - 1][:100])
    assert min(xs) > 0.5 and max(xs) < float(W) - 0.5, (min(xs), max(xs))
    f = "cap_%s_2_TOP_UP_ALL_IN_ONE%s_ORIGIN_FRONT_LEFT.cnc" % (side, "" if engraving else "_no_engraving")
    open(os.path.join(d, f), "w").write("\n".join(out) + "\n")
    tools = [re.search(r"T(\d+)\s*M6", l).group(1) for l in out if re.search(r"T\d+\s*M6", re.sub(r"\(.*$", "", l))]
    print("cap_%s/%s: %d lines, tools T%s, tool centre X %.2f..%.2f" % (side, f, len(out), ", T".join(tools), min(xs), max(xs)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", default="46.7")
    W = Decimal(ap.parse_args().width)
    assert Decimal("45.2") <= W <= Decimal("60"), W
    for side in ("L", "R"):
        for eng in (True, False):
            make(side, W, eng)
    sys.exit(0)


if __name__ == "__main__":
    main()
