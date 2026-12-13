"""Both wing mounts in their new places on the 100 x 100 x 10.3 plate, so the left front cap fits beside them.

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/plate10_100x100/mounts_nc.py [--plate 10.30]

The moves are the two reviewed single-mount programs (../wing_mount/nc/wing_mount_[RL]_alone_..._plate10.30.cnc),
each turned by quarter turns and moved as layout.json says. Only X, Y, I and J words change. The script proves that
by reading the new file back, undoing the turn with ncgeom.turn_point and comparing every move with the reviewed
file, and refuses to write otherwise. README.md, "The mounts".
"""
import json
import os
import re
import sys
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ncgeom import R_BIT, code_of, cut_samples, moves, turn_point, turn_vec  # noqa: E402

SRC_DIR = os.path.join(os.path.dirname(HERE), "wing_mount", "nc")
SRC = {"mount_R": "wing_mount_R_alone_blank42.5x76.5_10mm_T1%s.cnc", "mount_L": "wing_mount_L_alone_blank42.5x76.5_10mm_T1%s.cnc"}
WHO = {"mount_R": "RIGHT", "mount_L": "LEFT"}
ORDER = ("mount_R", "mount_L")
TOK = re.compile(r"([A-Z])([-+]?\d*\.?\d+)")
PLAIN = re.compile(r"^[^()]*\([^()]*\)\s*$")


def num(d):
    t = format(d.normalize(), "f")
    return "0" if t in ("-0", "") else t


def turn_line(line, k, w, h, ox, oy):
    """One program line with its X, Y, I, J words turned k quarter turns and moved. Decimal throughout."""
    j = line.find("(")
    code, com = (line, "") if j < 0 else (line[:j], line[j:])
    if not re.search(r"[XYIJ]", code):
        return line
    toks = TOK.findall(code)
    assert "".join(a + b for a, b in toks) == code.replace(" ", ""), "cannot read %r" % line
    k %= 4
    out = {}
    rest = []
    for a, b in toks:
        v = Decimal(b)
        if a == "X":
            out.update({0: {"X": v + ox}, 1: {"Y": v + oy}, 2: {"X": w - v + ox}, 3: {"Y": w - v + oy}}[k])
        elif a == "Y":
            out.update({0: {"Y": v + oy}, 1: {"X": h - v + ox}, 2: {"Y": h - v + oy}, 3: {"X": v + ox}}[k])
        elif a == "I":
            out.update({0: {"I": v}, 1: {"J": v}, 2: {"I": -v}, 3: {"J": -v}}[k])
        elif a == "J":
            out.update({0: {"J": v}, 1: {"I": -v}, 2: {"J": -v}, 3: {"I": v}}[k])
        else:
            rest.append((a, b))
    # G first, then X Y Z I J, then F and the others, as the generator writes them
    head = [a + b for a, b in rest if a in "GM"]
    z = [a + b for a, b in rest if a == "Z"]
    tail = [a + b for a, b in rest if a not in "GMZ"]
    words = head + [c + num(out[c]) for c in "XY" if c in out] + z + [c + num(out[c]) for c in "IJ" if c in out] + tail
    return " ".join(words) + (" " + com if com else "")


def split(lines):
    """header comments, preamble (G90 .. G0 Z20), body, end block (from the last G0 Z20.0)."""
    a = next(i for i, l in enumerate(lines) if l.startswith("G90"))
    b = next(i for i, l in enumerate(lines) if i > a and l.strip() == "G0 Z20")
    c = max(i for i, l in enumerate(lines) if l.strip() == "G0 Z20.0")
    return lines[:a], lines[a:b + 1], lines[b + 1:c], lines[c:]


def relabel(lines, who, minute0):
    out = []
    for l in lines:
        m = re.match(r"^\(LIFT (\d+) of (\d+), about minute (\d+)(.*)$", l)
        if m:
            l = "(%s MOUNT LIFT %s of %s, about minute %d%s" % (who, m.group(1), m.group(2), int(m.group(3)) + minute0, m.group(4))
        out.append(l)
    return out


def cut_box(lines):
    p = cut_samples(lines, step=0.5)
    xs = [q[0] for q in p]
    ys = [q[1] for q in p]
    return min(xs) - R_BIT, max(xs) + R_BIT, min(ys) - R_BIT, max(ys) + R_BIT


def prove(new_body, old_body, k, w, h, ox, oy, name):
    """Read both back as absolute moves and compare: the new one must be the old one turned and moved, nothing else."""
    a = list(moves(old_body))
    b = list(moves(new_body))
    assert len(a) == len(b), (name, len(a), len(b))
    worst = 0.0
    for m0, m1 in zip(a, b):
        g0, x0, y0, z0, x1, y1, z1, i, j, f, n = m0
        G0, X0, Y0, Z0, X1, Y1, Z1, I, J, F, N = m1
        assert g0 == G0 and z1 == Z1 and f == F, (name, n, m0, m1)
        ex, ey = turn_point(k, w, h, x1, y1)
        ei, ej = turn_vec(k, i, j)
        d = max(abs(ex + ox - X1), abs(ey + oy - Y1), abs(ei - I), abs(ej - J))
        worst = max(worst, d)
        assert d < 1e-9, (name, n, m0, m1)
    # and the lines that are not moves are untouched
    plain = lambda ls: [code_of(l) for l in ls if code_of(l) and not re.search(r"[XYIJ]", code_of(l))]
    assert plain(old_body) == plain(new_body), name
    return len(a), worst


def main():
    plate = 10.3
    if "--plate" in sys.argv:
        plate = float(sys.argv[sys.argv.index("--plate") + 1])
    sfx = "" if abs(plate - 10.0) < 1e-9 else "_plate%.2f" % plate
    L = json.load(open(os.path.join(HERE, "layout.json")))
    assert abs(L["plate"]["t"] - plate) < 1e-9, "layout.json is for a %.2f plate" % L["plate"]["t"]
    PX, PY = L["plate"]["x"], L["plate"]["y"]
    bodies, boxes, pre, end, counts = {}, {}, None, None, {}
    minute0 = 0
    for name in ORDER:
        p = L["parts"][name]
        w, h = (Decimal(str(v)) for v in L["blanks"][name])
        ox, oy = Decimal(str(p["ox"])), Decimal(str(p["oy"]))
        src = open(os.path.join(SRC_DIR, SRC[name] % sfx)).read().splitlines()
        hdr, pr, body, en = split(src)
        if pre is None:
            pre = pr
        else:
            assert [code_of(x) for x in pr] == [code_of(x) for x in pre], "the two programs start differently"
        if end is not None:
            assert [code_of(x) for x in en] == [code_of(x) for x in end], "the two programs end differently"
        end = en
        first = next(code_of(l) for l in body if code_of(l))
        assert first.startswith("G0 X"), "the body must start with its own rapid: %r" % first
        new = relabel([turn_line(l, p["turn"], w, h, ox, oy) for l in body], WHO[name], minute0)
        counts[name] = prove(new, body, p["turn"], float(w), float(h), float(ox), float(oy), name)
        bodies[name] = new
        boxes[name] = cut_box(new)
        minute0 += int(next(re.search(r"about (\d+) min", l) for l in hdr if "TIME:" in l).group(1)) - 3
    # every move stays on the plate, and the two mounts' cuts stay apart
    for name in ORDER:
        for g, x0, y0, z0, x1, y1, z1, i, j, f, n in moves(bodies[name]):
            assert -1e-9 <= x1 <= PX and -1e-9 <= y1 <= PY, (name, n, x1, y1)
        b = boxes[name]
        assert b[0] >= 2.0 - 1e-6 and b[1] <= PX - 2.0 + 1e-6 and b[2] >= 8.0 - 1e-6 and b[3] <= PY - 8.0 + 1e-6, (name, b)
    lifts = sum(1 for n in ORDER for x in bodies[n] if "MOUNT LIFT" in x)
    assert lifts == 30, lifts
    bR, bL = boxes["mount_R"], boxes["mount_L"]
    collet = 9.7 - (plate - 10.0)
    back = max(bR[3], bL[3])
    hdr = [
        "(BOTH WING MOUNTS WITH HANGERS on the 100 x 100 x %.2f plate, NEW PLACES so the left front cap fits behind them - ONE SETUP, T1 ONLY - this is FILE 1 of the plate's front side; the cap's front-side file runs after it without moving the plate)" % plate,
        "(X0 Y0 = THE PLATE'S FRONT-LEFT CORNER. Z0 = THE TOP OF THE PLATE. FRONT FACE UP, the plate's own rear face on the tape. Built for a %.2f plate, web floor 2.0 over the bed: if yours is off by more than 0.05 say so before cutting)" % plate,
        "(THE CUTS: right mount, turned half a turn, X%.1f to X%.1f, Y%.1f to Y%.1f; left mount, lying on its side, X%.1f to X%.1f, Y%.1f to Y%.1f. The cap is cut later from the back-left of the plate, about X2 to X70 and Y40 to Y83, so keep that area whole)" % (bR[0], bR[1], bR[2], bR[3], bL[0], bL[1], bL[2], bL[3]),
        "(CLAMPS: front edge, toes no more than 6 in; back edge, toes no more than 14 in; no taller than 8 over the plate - the collet nut passes %.1f over it at the deepest cut. Tape under the WHOLE plate, pressed down hard: the cap is cut from the back half later)" % collet,
        "(LUBRICANT: a drop of WD-40 or cutting fluid on the cut before each mount, and in the T-slot and windows at each lift; air on throughout, M7)",
        "(T-SLOT AND WINDOWS: the bit lifts clear every 2 mm with a slow 6 s rise. At each lift pause the job, blow the chips out of the slot, add a drop of lubricant, resume. Packed chips there break the bit. NOTHING STOPS BY ITSELF: 30 lifts, each marked RIGHT or LEFT and numbered 1 to 15)",
        "(ORDER per mount: web step - ear holes - outline channel and finishing lap - T-slot neck from the foot - nut windows - freeing laps. The right mount is finished and free before the left starts)",
        "(AFTER: leave the plate clamped and taped where it is if the cap file is to follow; the freed mounts can stay on the tape or be lifted out. Deburr the bed-side edges, the windows' edges and each flare's thin tip later)",
        "(TIME: about 96 min at the program's feeds; the Carvera's own estimate is the real one. Same moves as the two reviewed single-mount files, turned and moved. README: hardware/cnc/plate10_100x100/README.md)",
    ]
    out = hdr + pre + ["(=== RIGHT MOUNT)"] + bodies["mount_R"] + ["G0 Z20.0", "(=== LEFT MOUNT - the same bit, no tool change)"] + bodies["mount_L"] + end
    bad = [i + 1 for i, x in enumerate(out) if ("(" in x or ")" in x) and not PLAIN.match(x)]
    assert not bad, "comment with a bracket inside it on lines %s: %r" % (bad[:5], out[bad[0] - 1][:120])
    name = "plate10_1_FRONT_UP_file1_both_mounts_T1%s.cnc" % sfx
    os.makedirs(os.path.join(HERE, "nc"), exist_ok=True)
    open(os.path.join(HERE, "nc", name), "w").write("\n".join(out) + "\n")
    print("%s: %d lines, %d lifts" % (name, len(out), lifts))
    for n in ORDER:
        b = boxes[n]
        print("  %s: %d moves match the reviewed file, worst difference %.1e; cuts X %.2f..%.2f Y %.2f..%.2f" % (n, counts[n][0], counts[n][1], b[0], b[1], b[2], b[3]))


if __name__ == "__main__":
    main()
