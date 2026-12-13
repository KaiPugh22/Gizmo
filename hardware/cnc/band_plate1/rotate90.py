"""Turn the verified long-cover programs a quarter turn, for a block lying with its long side ACROSS the bed (X).

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/band_plate1/rotate90.py

Reads nc/*.cnc (built by plate1_nc.py for a blank W across x L deep, long side along Y) and writes the same cuts
into nc_long_side_across/ for the blank lying L across x W deep. Only X, Y, I and J change; every Z, feed, speed,
tool and line stays as it was. Why, and why the two sides turn opposite ways: README.md, "Turned for the block lying
long side across".

  top side:     X' = L - y,  Y' = x        (a quarter turn anticlockwise);  I' = -J, J' = I
  bottom side:  X' = y,      Y' = W - x    (a quarter turn clockwise);      I' = J,  J' = -I

With these the blank is still turned over LIKE A PAGE (front edge stays at the front) and the zero is still the
front-left corner each time. rotate90_check.py proves the result.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "nc")
OUT = os.path.join(HERE, "nc_long_side_across")
W, L, T = json.load(open(os.path.join(SRC, "plate1.json")))["blank"]

WORD = re.compile(r"([XYIJ])([-+]?\d*\.?\d+)")


def num(v):
    """Three decimals, and never a minus zero."""
    t = "%.3f" % v
    return "0.000" if t == "-0.000" else t


def split_comments(line):
    """[(text, is_comment)] pieces of a line, comments being the (...) parts."""
    out, k = [], 0
    for m in re.finditer(r"\(.*?\)", line):
        if m.start() > k:
            out.append((line[k:m.start()], False))
        out.append((m.group(0), True))
        k = m.end()
    if k < len(line):
        out.append((line[k:], False))
    return out


def turn(lines, side):
    """side 'top' (anticlockwise) or 'bottom' (clockwise). Tracks the modal X and Y so a line that names only one of
    them still gets both new words."""
    x = y = None
    out = []
    for n, line in enumerate(lines, 1):
        pieces = split_comments(line)
        code = "".join(t for t, c in pieces if not c)
        words = dict((k, float(v)) for k, v in WORD.findall(code.upper()))
        if not words:
            out.append(line)
            continue
        if "X" in words:
            x = words["X"]
        if "Y" in words:
            y = words["Y"]
        new = {}
        if "X" in words or "Y" in words:
            if x is None or y is None:
                raise SystemExit("line %d names only one of X and Y before both are known: %r" % (n, line))
            new["XY"] = "X%s Y%s" % tuple(num(v) for v in ((L - y, x) if side == "top" else (y, W - x)))
        if "I" in words or "J" in words:
            i, j = words.get("I", 0.0), words.get("J", 0.0)
            new["IJ"] = "I%s J%s" % tuple(num(v) for v in ((-j, i) if side == "top" else (j, -i)))
        res = []
        for text, is_c in pieces:
            if is_c:
                res.append(text)
                continue
            done = set()

            def sub(m):
                key = "XY" if m.group(1).upper() in "XY" else "IJ"
                if key in done:
                    return ""
                done.add(key)
                return new[key]
            text = WORD.sub(sub, text)
            res.append(re.sub(r"  +", " ", text))
        # a word kind split across two code pieces of one line would be written twice: no program here does that
        out.append("".join(res).rstrip())
    return out


def box_text(m):
    """'X11..42 Y22..102' in a header -> the same box after the top's turn."""
    x0, x1, y0, y1 = (float(v) for v in m.groups())
    return "X%.0f..%.0f Y%.0f..%.0f" % (L - y1, L - y0, x0, x1)


def headers(lines, name):
    """The few header and section comments that name a direction or a size."""
    first = ("(TURNED A QUARTER TURN for the block lying %.1f ACROSS and %.1f FRONT TO BACK. Same cuts as the verified "
             "long-side-along-Y program, line for line. The block must be %.1f across to within 0.1: turning it over mirrors "
             "X about that width)" % (L, W, L))
    out = [first]
    for l in lines:
        if l.startswith("("):
            l = l.replace("Blank %g x %g x %g, LONG SIDE ALONG Y" % (W, L, T), "Blank %g x %g x %g, LONG SIDE ALONG X, ACROSS THE BED" % (L, W, T))
            # (no brackets inside a comment: the rest of the line would be read as code)
            l = re.sub(r"X(\d+)\.\.(\d+) Y(\d+)\.\.(\d+)", box_text, l)
            l = l.replace("The blank must be %g across to within 0.1" % W, "The blank must be %g across to within 0.1" % L)
            l = l.replace("3.7 past the left and right faces and 5.6 past the front and back", "5.6 past the left and right faces and 3.7 past the front and back")
            l = l.replace("3.7 past the sides and 5.6 past the front and back", "5.6 past the sides and 3.7 past the front and back")
            l = l.replace("passes along Y past every edge", "passes along X past every edge")
        out.append(l)
    return out


FILES = (("1_TOP.cnc", "top"), ("2a_BOTTOM_faces.cnc", "bottom"), ("2b_BOTTOM_star_chart_T2.cnc", "bottom"),
         ("2c_BOTTOM_outline_free.cnc", "bottom"), ("BOTTOM_all_in_one.cnc", "bottom"))


def main():
    os.makedirs(OUT, exist_ok=True)
    rep = dict(source_blank=[W, L, T], turned_blank=[L, W, T], files={})
    for name, side in FILES:
        src = open(os.path.join(SRC, name)).read().splitlines()
        res = headers(turn(src, side), name)
        dst = name.replace(".cnc", "_ACROSS.cnc")
        open(os.path.join(OUT, dst), "w").write("\n".join(res) + "\n")      # every source line kept, a blank last line included
        rep["files"][dst] = dict(source=name, side=side, lines=len(res), source_lines=len(src))
        print("%-34s -> %s (%d lines)" % (name, dst, len(res)))
    json.dump(rep, open(os.path.join(OUT, "turned.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
