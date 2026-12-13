"""Setup 2 with its XY zero at the FRONT-LEFT instead of the front-right (Kai, 2026-12-11, at the machine: "on setup 2
origins in wrong place").

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/wing_alu5_nest/origin_front_left.py [--width 100.0]

The reviewed setup-2 programs zero on the corner where the long straight face (now on the right) meets the front edge,
so every X is negative. Kai zeroes at the front-left, as on every other job. This writes the same programs with every
X moved by the plate's width, so X0 is the plate's left-most edge as it lies in setup 2 (the end of the foot) and Y0 is
still the front edge. Nothing else changes; the script checks that and refuses to write otherwise.
README.md, "Setup 2 zeroed at the front-left".
"""
import argparse
import os
import re
import sys
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
NC = os.path.join(HERE, "nc")
FILES = ("2_SETUP2_TOP_UP_ALL_IN_ONE.cnc", "2_SETUP2_TOP_UP_ALL_IN_ONE_no_engraving.cnc",
         "2a2_SETUP2_OPTIONAL_open_leaf_bores_to_4.14_T1.cnc")
XW = re.compile(r"X([-+]?\d*\.?\d+)")
PLAIN = re.compile(r"^[^()]*\([^()]*\)\s*$")


def num(d):
    t = format(d.normalize(), "f")
    return "0" if t in ("-0", "") else t


def shift(lines, W):
    out = []
    for l in lines:
        k = l.find("(")
        code_, com = (l, "") if k < 0 else (l[:k], l[k:])
        code_ = XW.sub(lambda m: "X" + num(Decimal(m.group(1)) + W), code_)
        if com:
            if "XY0 = THE FRONT-RIGHT CORNER" in com:
                com = ("(Z0 = THE TOP OF THE PLATE AS IT NOW LIES, touched off on the raw top, which stays all round the parts. XY0 = THE FRONT-LEFT "
                       "of the plate's %s square: X0 ON THE PLATE'S LEFT-MOST EDGE, the end of the foot at the back left; Y0 ON THE FRONT EDGE of the "
                       "leg. The corner itself is in the notch, so there is no metal at X0 Y0. The long straight face marked X0 in setup 1 is now "
                       "on the RIGHT, at X%s. EVERY X IS POSITIVE)" % (num(W), num(W)))
            elif com.startswith("(THE TURN:"):
                com = ("(THE TURN: like a page about the long straight face - it goes from the left to the right, THE FRONT EDGE STAYS THE FRONT. "
                       "This file measures X from the plate's left-most edge and assumes the plate is %s across: measure it across the back. "
                       "From %s to %s it runs as it is; outside that, rebuild with origin_front_left.py --width)"
                       % (num(W), num(W - Decimal("0.5")), num(W + Decimal("0.5"))))
            else:
                com = re.sub(r"X(-\d+\.?\d*)", lambda m: "X" + num(Decimal(m.group(1)) + W), com)
                com = com.replace("long face, on the right at", "long face, on the right, at")
        out.append(code_ + com)
    return out


def code(lines):
    return [re.sub(r"\(.*$", "", l).strip() for l in lines]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--width", default="100.0", help="the plate's width across the back, foot end to long face, as measured")
    W = Decimal(ap.parse_args().width)
    assert Decimal("98") <= W <= Decimal("102"), W
    for f in FILES:
        src = open(os.path.join(NC, f)).read().splitlines()
        new = shift(src, W)
        first = ("(ORIGIN AT THE FRONT-LEFT: the reviewed setup-2 program with every X moved by the plate width %s. Same cuts, same order, same Y and Z)" % num(W))
        new = [new[0], first] + new[1:]
        # ---- proof: same number of lines, every code line identical except its X words, each X = source X + W
        body = [new[0]] + new[2:]
        assert len(body) == len(src)
        xs = []
        for a, b in zip(code(src), code(body)):
            xa, xb = XW.findall(a), XW.findall(b)
            assert XW.sub("X#", a) == XW.sub("X#", b) and len(xa) == len(xb), (a, b)
            for u, v in zip(xa, xb):
                assert Decimal(v) == Decimal(u) + W, (a, b)
                xs.append(float(v))
        bad = [i + 1 for i, l in enumerate(new) if ("(" in l or ")" in l) and not PLAIN.match(l)]
        assert not bad, "comment with a bracket inside it on lines %s" % bad[:5]
        assert min(xs) > -8.0, min(xs)
        out = f.replace(".cnc", "_ORIGIN_FRONT_LEFT.cnc")
        open(os.path.join(NC, out), "w").write("\n".join(new) + "\n")
        print("%-70s %d lines, %d X words, X %.2f..%.2f" % (out, len(new), len(xs), min(xs), max(xs)))
    sys.exit(0)


if __name__ == "__main__":
    main()
