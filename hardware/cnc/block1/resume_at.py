"""
Carry on a program from where it was stopped (Kai, 2026-12-04: "if I stop it at
a certain point, being able to continue at a certain percentage of the way
through ... knowing what's already been cut").

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/block1/resume_at.py PROGRAM.cnc --percent 41
    ~/.local/share/crown-cad/bin/python -I hardware/cnc/block1/resume_at.py PROGRAM.cnc --line 52730

Options:
  --side top|bottom    which face is up (read from the program's first line if left out)
  --layout PATH        the blank's layout json (default: the one in BLOCK1_LAYOUT, else block1_layout.json)
  --before A.cnc,B.cnc programs already run on this side before this one (so their cuts count)
  --keep-air           keep passes that would now cut only air
  --save-state PATH    save the height map of what was cut (for rebuilding the rest with it)

It simulates the program up to the stop. The percentage is taken by lines and by
bytes, and the earlier of the two is used, so it re-runs a little rather than skips.
It backs up to the last lift to a safe height before that point. Then it writes
PROGRAM_from_LINE.cnc: the tool block for the bit that was in, with its spindle
speed, a rapid over the restart point, and the rest of the program. Every move down
into wood is made safe against what is already cut, air passes are dropped, and
the travel check runs. README.md, "Resuming at any point".
"""
import argparse, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
F_REENTER = 300             # the first move back down into the cut, after the restart's rapid over it


def zero_surface(N, surf, to_model, r_min=3.0):
    """The highest flat level of what is left that has a patch at least r_min in radius, well inside the block:
    the stock's own top if any of it is uncut, else the faced level. Returns (shift for every Z word, machine X,
    machine Y of the patch's middle, what to tell Kai)."""
    from scipy.ndimage import distance_transform_edt
    np = N.np
    levels = sorted(set(np.round(surf[surf > -N.T + 0.5], 2).ravel().tolist()), reverse=True)
    for lv in levels[:200]:
        m = np.abs(surf - lv) <= 0.02
        m[:1, :] = m[-1:, :] = m[:, :1] = m[:, -1:] = False
        d = distance_transform_edt(m) * N.PX
        if d.max() >= r_min:
            i, j = np.unravel_index(int(np.argmax(d)), d.shape)
            x, y = to_model(i * N.PX, j * N.PX)                 # the model <-> setup maps are their own inverse
            if lv > -0.02:
                return 0.0, x, y, "the stock top, where it is still uncut - the same zero as before"
            return -lv, x, y, "the faced top, %.2f below the old zero, which is cut away" % -lv
    return 0.0, 0.0, 0.0, "the stock top as before - no flat patch found, check the zero by eye"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("program")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--percent", type=float)
    g.add_argument("--line", type=int)
    ap.add_argument("--side", choices=["top", "bottom"])
    ap.add_argument("--layout")
    ap.add_argument("--before", default="")
    ap.add_argument("--keep-air", action="store_true")
    ap.add_argument("--save-state")
    a = ap.parse_args()
    if a.layout:
        os.environ["BLOCK1_LAYOUT"] = os.path.abspath(a.layout)
    sys.path.insert(0, HERE)
    import nc_sim as N, holes_nc as H, ring_nc as RN
    np = N.np

    raw = open(a.program, "rb").read()
    lines = raw.decode().splitlines()
    if a.line:
        stop = a.line
    else:
        by_lines = int(len(lines) * a.percent / 100.0)
        by_bytes = raw[:int(len(raw) * a.percent / 100.0)].count(b"\n") + 1
        stop = min(by_lines, by_bytes)
        print("%.1f%%: line %d by lines, line %d by bytes: using %d" % (a.percent, by_lines, by_bytes, stop))
    side = a.side or ("bottom" if "BOTTOM" in lines[0].upper() else "top")
    to_model = (lambda x, y: (x, y)) if side == "top" else N.bottom_xy

    # back up to the last lift to a safe height (Z at or above LINK) before the stop
    restart = None
    for i in range(min(stop, len(lines)) - 1, 0, -1):
        s = re.sub(r"\(.*?\)", "", lines[i]).strip().upper()
        m = re.match(r"G0\s*Z([-+]?\d*\.?\d+)$", s) or re.match(r"Z([-+]?\d*\.?\d+)$", s)
        if m and float(m.group(1)) >= RN.LINK - 1e-6:
            restart = i + 1
            break
    if restart is None:
        sys.exit("no safe lift before line %d: run the program from the start" % stop)

    # what was cut: the programs before, then this one up to the restart
    surf = np.zeros((int(round(N.W / N.PX)), int(round(N.L / N.PX))))
    for b in [p for p in a.before.split(",") if p]:
        pts, _, _ = N.moves(b); N.cut(surf, pts, 0, to_model)
    state = {}
    pts, _, _ = N.moves(lines[:restart], state); N.cut(surf, pts, 0, to_model)

    # modal state at the restart: tool, spindle, feed, position, section
    tool, spin, feed, section = None, None, None, ""
    for s in lines[:restart]:
        c = re.sub(r"\(.*?\)", "", s).strip().upper()
        m = re.match(r"T(\d+)M6", c)
        if m:
            tool = int(m.group(1))
        m = re.search(r"\bS(\d+)\s*M3\b", c)
        if m:
            spin = int(m.group(1))
        m = re.search(r"F([-+]?\d*\.?\d+)", c)
        if m:
            feed = float(m.group(1))
        if s.startswith("(") and not s.startswith(("(safe", "(level")):
            section = s
    if tool is None:
        sys.exit("no tool change before line %d" % restart)
    x, y = state.get("x"), state.get("y")
    name = os.path.splitext(os.path.basename(a.program))[0]
    out = ["(%s CONTINUED from line %d - stopped at line %d - Z0: see the next line)" % (name, restart + 1, stop),
           "(was in: %s)" % section.strip("()")[:120],
           "G90 G94", "G17", "G21"]
    out += H.tool_block(tool, spin or 12000, "T%d as it was" % tool)[1:]
    out += ["G0 Z%.1f" % RN.SAFE]
    if x is not None:
        out.append("G0 X%.3f Y%.3f" % (x, y))
    rest = lines[restart:]
    # the first feed move of the rest gets the feed that was in force
    for k, s in enumerate(rest):
        c = re.sub(r"\(.*?\)", "", s).upper()
        if re.search(r"F\d", c):
            break
        if re.match(r"\s*G[123]\b", c) and feed:
            rest[k] = s.rstrip() + " F%g" % feed
            break
    # Back into the cut at a feed, never a rapid (Kai, 2026-12-06: a continuation after a crash and a
    # reset rapided straight down into the part, the zero being off). Every rapid down below the
    # block's top before the first cutting move becomes: rapid to 0.5 over the top, then F_REENTER.
    for k, s in enumerate(rest):
        c = re.sub(r"\(.*?\)", "", s).strip().upper()
        if re.match(r"G[123]\b", c) and re.search(r"[XY]", c):
            break
        m = re.fullmatch(r"(?:G0\s*)?Z([-+]?\d*\.?\d+)", c)
        if m and float(m.group(1)) < 0.5 and (c.startswith("G0") or not c.startswith("G")):
            rest[k] = "G0 Z0.500\nG1 Z%s F%d" % (m.group(1), F_REENTER)
            for q in range(k + 1, len(rest)):                    # the next move keeps its own mode
                cq = re.sub(r"\(.*?\)", "", rest[q]).strip().upper()
                if re.search(r"[XYZ]", cq):
                    if not re.match(r"G\d", cq):
                        rest[q] = "G0 " + rest[q]
                    break
    rest = "\n".join(rest).split("\n")
    out += rest
    dropped = (0, 0)
    if not a.keep_air:
        out, dropped = H.drop_air(out, to_model, surf.copy())
    pl, ot, sl = H.analyse(out, to_model, surf=surf)
    out = H.make_safe(out, pl, ot, sl)
    # Z0 on a surface that is still there (Kai, 2026-12-06: "have it so that I can set it as 0 and that will
    # be the correct height ... the stock that's not there anymore isn't the 0"). README, "Resuming at any point".
    dz, zx, zy, what = zero_surface(N, surf, to_model)
    if abs(dz) > 1e-6:
        out = [s if s.lstrip().startswith("(") else re.sub(r"Z([-+]?\d*\.?\d+)", lambda m: "Z%.3f" % min(float(m.group(1)) + dz, H.SAFE), s) for s in out]
    out.insert(1, "(Z0 HERE: %s, e.g. X%.1f Y%.1f. Touch off there, set Z0, run: every height in this file is from that surface)" % (what, zx, zy))
    path = os.path.join(os.path.dirname(os.path.abspath(a.program)), "%s_from_%d.cnc" % (name, restart + 1))
    H.write_program(path, out)
    if a.save_state:
        np.save(a.save_state, surf)
    print("restart at line %d (%s), T%d at S%s; air passes dropped %d of %d; moves into wood made safe %d"
          % (restart + 1, section.strip("()")[:60], tool, spin, dropped[0], dropped[1], len([q for q in pl if isinstance(q, int)])))
    print("wrote", path)


if __name__ == "__main__":
    main()
