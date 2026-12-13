"""Both wing mounts as ONE program on Kai's 100 x 100 x 10 plate, zero at the plate's front-left corner.

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/wing_mount/both_on_plate100.py [--plate 10.30]

--plate joins the single-mount programs mount_nc.py built for that plate (their names end _plate10.30).

mount_nc.py's own pair layout needs 42.5 x 138.4 and refuses a 100 x 100 blank, so this joins the two reviewed
single-mount programs side by side: the right mount moved 3.0 in X, the left 48.0, one after the other with the same
bit. Only X words change; every other move, depth and feed is the reviewed files'. The script checks that and that
the two mounts' cuts stay apart. README.md, "Both mounts on Kai's 100 x 100 x 10 plate".
"""
import os
import re
import sys
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
NC = os.path.join(HERE, "nc")
SRC = {"R": "wing_mount_R_alone_blank42.5x76.5_10mm_T1.cnc", "L": "wing_mount_L_alone_blank42.5x76.5_10mm_T1.cnc"}
DX = {"R": Decimal("3.0"), "L": Decimal("48.0")}
OUT = "wing_mounts_BOTH_on_plate100x100_10mm_T1.cnc"
XW = re.compile(r"X([-+]?\d*\.?\d+)")
PLAIN = re.compile(r"^[^()]*\([^()]*\)\s*$")
R_BIT = 1.5875


def num(d):
    t = format(d.normalize(), "f")
    return "0" if t in ("-0", "") else t


def split(lines):
    """header comments, preamble (G90 .. G0 Z20), body, end block (from the last G0 Z20.0)."""
    a = next(i for i, l in enumerate(lines) if l.startswith("G90"))
    b = next(i for i, l in enumerate(lines) if i > a and l.strip() == "G0 Z20")
    c = max(i for i, l in enumerate(lines) if l.strip() == "G0 Z20.0")
    return lines[:a], lines[a:b + 1], lines[b + 1:c], lines[c:]


def shift(lines, dx, who, minute0):
    out = []
    for l in lines:
        k = l.find("(")
        code, com = (l, "") if k < 0 else (l[:k], l[k:])
        code = XW.sub(lambda m: "X" + num(Decimal(m.group(1)) + dx), code)
        m = re.match(r"^\(LIFT (\d+) of (\d+), about minute (\d+)(.*)$", com)
        if m:
            com = "(%s MOUNT LIFT %s of %s, about minute %d%s" % (who, m.group(1), m.group(2), int(m.group(3)) + minute0, m.group(4))
        out.append(code + com)
    return out


def cut_box(lines):
    x = y = z = None
    xs, ys = [], []
    for l in lines:
        c = re.sub(r"\(.*$", "", l)
        w = dict((k, float(v)) for k, v in re.findall(r"([XYZ])([-+]?\d*\.?\d+)", c))
        x, y, z = w.get("X", x), w.get("Y", y), w.get("Z", z)
        if w and None not in (x, y, z) and z < 0:
            xs.append(x); ys.append(y)
    return min(xs) - R_BIT, max(xs) + R_BIT, min(ys) - R_BIT, max(ys) + R_BIT


def main():
    global SRC, OUT
    plate = 10.0
    if "--plate" in sys.argv:
        plate = float(sys.argv[sys.argv.index("--plate") + 1])
    sfx = "" if abs(plate - 10.0) < 1e-9 else "_plate%.2f" % plate
    SRC = {k: v.replace(".cnc", sfx + ".cnc") for k, v in SRC.items()}
    OUT = OUT.replace(".cnc", sfx + ".cnc")
    collet = 9.7 - (plate - 10.0)
    r = open(os.path.join(NC, SRC["R"])).read().splitlines()
    l = open(os.path.join(NC, SRC["L"])).read().splitlines()
    rh, rp, rb, re_ = split(r)
    lh, lp, lb, le = split(l)
    assert [x for x in rp if not x.startswith("(")] == [x for x in lp if not x.startswith("(")], "the two programs start differently"
    R2 = shift(rb, DX["R"], "RIGHT", 0)
    L2 = shift(lb, DX["L"], "LEFT", 47)
    bR, bL = cut_box(R2), cut_box(L2)
    web = bL[0] - bR[1]
    assert web >= 4.0 and bR[0] >= 3.5 and bL[1] <= 96.0, (bR, bL)
    lifts = sum(1 for x in R2 + L2 if "MOUNT LIFT" in x)
    hdr = [
        "(BOTH WING MOUNTS WITH HANGERS, 10 mm 6061 - ONE FILE, ONE SETUP, T1 ONLY - THE 100 x 100 x %.2f PLATE: the right mount at the left, then the left mount beside it)" % plate,
        "(X0 Y0 = THE PLATE'S FRONT-LEFT CORNER. Z0 = THE TOP OF THE PLATE. FRONT FACE UP, the plate's own rear face on the tape. Built for a %.2f plate, web floor 2.0 over the bed: MEASURE IT, and if it is off by more than 0.05 say so before cutting)" % plate,
        "(THE CUTS: right mount X%.1f to X%.1f, left mount X%.1f to X%.1f, both Y%.1f to Y%.1f. %.1f of plate stays between them, %.1f at the left edge, %.1f at the right)"
        % (bR[0], bR[1], bL[0], bL[1], min(bR[2], bL[2]), max(bR[3], bL[3]), web, bR[0], 100.0 - bL[1]),
        "(CLAMPS: at the front, toes no more than 6 in from the front edge; at the back, anywhere behind Y72; no taller than 8 over the plate - the collet nut passes %.1f over it at the deepest cut. Tape under the whole plate)" % collet,
        "(LUBRICANT: a drop of WD-40 or cutting fluid on the cut before each mount, and in the T-slot and windows at each lift; air on throughout, M7)",
        "(T-SLOT AND WINDOWS: the bit lifts clear every 2 mm with a slow 6 s rise. At each lift pause the job, blow the chips out of the slot, add a drop of lubricant, resume. Packed chips there break the bit. NOTHING STOPS BY ITSELF: %d lifts, each marked RIGHT or LEFT MOUNT LIFT n of 15, about minutes 36 to 45 and 83 to 92)" % lifts,
        "(ORDER per mount: web step - ear holes - outline channel and finishing lap - T-slot neck from the foot - nut windows - freeing laps. The right mount is finished and free before the left starts)",
        "(AFTER: deburr the bed-side edges, the windows' edges so the square M3 nuts slide in, and each flare's thin tip. Nothing is threaded: square M3 nuts DIN 562 go in the windows)",
        "(TIME: about 96 min at the program's feeds; the Carvera's own estimate is the real one. Same moves as the two reviewed single-mount files, moved 3.0 and 48.0 in X. README: hardware/cnc/wing_mount/README.md)",
    ]
    out = hdr + rp + ["(=== RIGHT MOUNT)"] + R2 + ["G0 Z20.0", "(=== LEFT MOUNT - the same bit, no tool change)"] + L2 + le
    # ---- proof: un-shifting gives back the reviewed bodies, and nothing else is in the file
    def code(ls):
        return [re.sub(r"\(.*$", "", x).strip() for x in ls]
    def unshift(ls, dx):
        return [XW.sub(lambda m: "X" + num(Decimal(m.group(1)) - dx), x) for x in code(ls)]
    def norm(ls):
        return [XW.sub(lambda m: "X" + num(Decimal(m.group(1))), x) for x in code(ls)]
    assert unshift(R2, DX["R"]) == norm(rb) and unshift(L2, DX["L"]) == norm(lb), "a reviewed move changed"
    assert code(le) == code(re_)
    bad = [i + 1 for i, x in enumerate(out) if ("(" in x or ")" in x) and not PLAIN.match(x)]
    assert not bad, "comment with a bracket inside it on lines %s: %r" % (bad[:5], out[bad[0] - 1][:120])
    assert lifts == 30, lifts
    open(os.path.join(NC, OUT), "w").write("\n".join(out) + "\n")
    print("%s: %d lines; right cuts X %.2f..%.2f, left X %.2f..%.2f, Y %.2f..%.2f; web %.2f; %d lifts" % (OUT, len(out), bR[0], bR[1], bL[0], bL[1], bR[2], bR[3], web, lifts))
    sys.exit(0)


if __name__ == "__main__":
    main()
