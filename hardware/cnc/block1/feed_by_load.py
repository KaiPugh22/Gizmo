"""
Slow the feed wherever a move takes too big a bite (Kai, 2026-12-06: the spindle halted 11% into the
second front, in the roughing inside the outline). The program is cut into the height map line by line;
each feed move's bite is the wood it removes per mm of travel, and its feed is cut so the wood
taken per turn of the spindle stays under CAP. Wood per turn is what the spindle's torque has to
shear: chip load times the depth and width the bit is buried, so it counts how deep the bit is as
well as how thick each chip is, and a higher spindle speed earns a higher feed (Kai, 2026-12-06:
"It's just the instantaneous like chip load ... I don't think that's a good metric" - of mm3/min). The lines stay the same, only F words change, so a percentage still points at
the same place. README.md, "Feed by load".

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/block1/feed_by_load.py PROGRAM.cnc [--side top|bottom]
        [--cap 0.8] [--before A.cnc,B.cnc] [--out PATH]

Run it with BLOCK1_LAYOUT pointing at the blank's layout json, as nc_sim needs.
"""
import argparse, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CAP = 0.8           # mm3 of wood per spindle turn: the spindle halted on about 1.5 (15 mm2 per mm at F1000, S10000)
F_MIN = 200         # never slower than this


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("program")
    ap.add_argument("--side", choices=["top", "bottom"])
    ap.add_argument("--cap", type=float, default=CAP)
    ap.add_argument("--before", default="")
    ap.add_argument("--out")
    a = ap.parse_args()
    sys.path.insert(0, HERE)
    import nc_sim as N
    np = N.np
    lines = open(a.program).read().splitlines()
    side = a.side or ("bottom" if "BOTTOM" in lines[0].upper() else "top")
    to_model = (lambda x, y: (x, y)) if side == "top" else N.bottom_xy
    surf = np.zeros((int(round(N.W / N.PX)), int(round(N.L / N.PX))))
    for b in [p for p in a.before.split(",") if p]:
        pts, _, _ = N.moves(b); N.cut(surf, pts, 0, to_model)

    x = y = z = None; tool = 20; mode = 0; feed = 1000.0; rpm = 10000.0
    want = {}                                   # line index -> the feed it should run at
    t_old = t_new = 0.0; slowed = 0; worst = (0, 0)
    for i, raw in enumerate(lines):
        s = re.sub(r"\(.*?\)", "", raw).strip().upper()
        if not s:
            continue
        m = re.match(r"T(\d+)M6", s)
        if m:
            tool = int(m.group(1)); continue
        m = re.search(r"\bS(\d+)", s)
        if m and "M851" not in s:
            rpm = float(m.group(1))
        for g in re.findall(r"G(\d+)", s):
            if int(g) in (0, 1, 2, 3):
                mode = int(g)
        w = dict((k, float(v)) for k, v in re.findall(r"([XYZIJF])([-+]?\d*\.?\d+)", s))
        if "F" in w:
            feed = w["F"]
        if not any(k in w for k in "XYZ"):
            continue
        nx_, ny_, nz_ = w.get("X", x), w.get("Y", y), w.get("Z", z)
        if None in (x, y, z, nx_, ny_, nz_):
            x, y, z = nx_, ny_, nz_; continue
        pts, _, _ = N.moves([raw], dict(x=x, y=y, z=z, tool=tool, mode=mode))
        length = 0.0; px, py, pz = x, y, z
        for (p, q, r, _, _) in pts:
            length += math.sqrt((p - px) ** 2 + (q - py) ** 2 + (r - pz) ** 2); px, py, pz = p, q, r
        f = min(feed, 1200.0)
        if mode != 0 and min(z, nz_) < 0.5 and length > 1e-6:
            before = float(surf.sum())
            N.cut(surf, [(x, y, z, tool, False)] + [(p, q, r, tt, False) for (p, q, r, tt, _) in pts], 0, to_model)
            bite = (before - float(surf.sum())) * N.PX * N.PX / length       # mm2 of wood per mm of travel
            if bite * f / rpm > a.cap:
                f2 = max(F_MIN, int(a.cap * rpm / bite / 10) * 10)
                if f2 < f:
                    want[i] = f2; slowed += 1
                    worst = max(worst, (bite * f / rpm, i + 1))
                    t_new += length / f2 * 60; t_old += length / f * 60
                    x, y, z = nx_, ny_, nz_; continue
        if mode != 0:
            want[i] = f
            t_old += length / f * 60; t_new += length / f * 60
        else:
            t_old += length / 1200 * 60; t_new += length / 1200 * 60
        x, y, z = nx_, ny_, nz_

    # write: every feed move carries the feed it should run at whenever that differs from the last one given
    out = []; given = None
    for i, raw in enumerate(lines):
        if i in want:
            body = re.sub(r"\s*F[-+]?\d*\.?\d+", "", raw).rstrip()
            if want[i] != given:
                body += " F%d" % want[i]; given = want[i]
            out.append(body)
        else:
            m = re.search(r"F([-+]?\d*\.?\d+)", re.sub(r"\(.*?\)", "", raw))
            if m:
                given = float(m.group(1))
            out.append(raw)
    path = a.out or os.path.splitext(a.program)[0] + "_load.cnc"
    out[0] = out[0].rstrip(")") + " - feeds cut where the bite is big, at most %.2f mm3 a turn)" % a.cap if out[0].endswith(")") else out[0]
    open(path, "w").write("\n".join(out) + "\n")
    print("%s: %d moves slowed; worst bite was %.2f mm3 a turn at line %d; %.1f min -> %.1f min" %
          (os.path.basename(path), slowed, worst[0], worst[1], t_old / 60, t_new / 60))


if __name__ == "__main__":
    main()
