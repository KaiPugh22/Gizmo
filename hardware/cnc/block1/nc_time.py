"""
Where a program's time goes on the Z1: cutting, lifts, traverses, descents and
plunges, per section. Every move runs at its programmed feed, rapids at the
Z1's 1200 mm/min cap (feeds above 1200 are capped too), and Z no faster than 600 (the controller's
gamma_max_rate). Arcs are measured
along the arc.

    ~/.local/share/crown-cad/bin/python -I nc_time.py PROGRAM.cnc [--sections]

README.md, "Where the time goes (nc_time.py)".
"""
import math, re, sys

CAP = 1200.0                # Z1 feed and rapid ceiling, mm/min
ZCAP = 600.0                # Z alone: Kai's ControllerConfig.txt has gamma_max_rate 600 (crash review, 2026-12-08)
NUM = r"([-+]?(?:\d+\.?\d*|\.\d+))"
KINDS = ("cut", "plunge", "lift", "traverse", "descend")


def classify(lines):
    """Yield (section, kind, mm, minutes, zlift) for every move."""
    x = y = z = None; mode = 0; feed = CAP; sec = "(start)"
    for raw in lines:
        st = raw.strip()
        if st.startswith("(") and st.endswith(")") and len(st) > 6 and not st.startswith("(safe entry"):
            sec = st[1:-1][:90]
        s = re.sub(r"\(.*?\)", "", raw).strip().upper()
        if not s or re.search(r"\bG(28|53)\b", s):
            continue
        for v in re.findall(r"\bG(\d+)", s):
            if int(v) in (0, 1, 2, 3):
                mode = int(v)
        fm = re.search(r"F" + NUM, s)
        if fm:
            feed = float(fm.group(1))
        w = dict((k, float(v)) for k, v in re.findall(r"([XYZIJ])" + NUM, s))
        if not any(k in w for k in "XYZ"):
            continue
        nx, ny, nz = w.get("X", x), w.get("Y", y), w.get("Z", z)
        if None in (x, y, z):
            x, y, z = nx, ny, nz; continue
        dxy = math.hypot(nx - x, ny - y); dz = nz - z
        if mode in (2, 3) and ("I" in w or "J" in w):
            cx, cy = x + w.get("I", 0.0), y + w.get("J", 0.0)
            r = math.hypot(x - cx, y - cy)
            a0 = math.atan2(y - cy, x - cx); a1 = math.atan2(ny - cy, nx - cx)
            da = (a1 - a0) % (2 * math.pi) if mode == 3 else (a0 - a1) % (2 * math.pi)
            if da < 1e-9:
                da = 2 * math.pi
            dxy = r * da
        d = math.hypot(dxy, dz)
        f = CAP if mode == 0 else min(feed, CAP)
        if mode == 0:
            kind = "traverse" if dxy > 1e-6 else ("lift" if dz > 0 else "descend")
        else:
            kind = "cut" if dxy > 1e-6 else ("lift" if dz > 0 else "plunge")
        t = max(d / f if f > 0 else 0.0, abs(dz) / ZCAP)
        yield sec, kind, d, t, max(dz, 0.0) if dxy <= 1e-6 else 0.0
        x, y, z = nx, ny, nz


def report(path, per_section=False):
    tot = dict((k, [0.0, 0.0, 0]) for k in KINDS); secs = {}; order = []
    for sec, kind, d, t, _ in classify(open(path).read().splitlines()):
        for bucket in (tot, secs.setdefault(sec, dict((k, [0.0, 0.0, 0]) for k in KINDS))):
            b = bucket[kind]; b[0] += d; b[1] += t; b[2] += 1
        if sec not in order:
            order.append(sec)
    T = sum(v[1] for v in tot.values())
    print("%s: %.1f min" % (path.split("/")[-1], T))
    for k in KINDS:
        d, t, n = tot[k]
        print("  %-9s %6.1f min %5.0f%%  %8.0f mm  %6d moves" % (k, t, 100 * t / T if T else 0, d, n))
    cut = tot["cut"][1]
    print("  not cutting: %.1f min (%.0f%%)" % (T - cut, 100 * (T - cut) / T if T else 0))
    if per_section:
        print("  per section (min: cut / everything else, lifts):")
        for s in order:
            v = secs[s]; t = sum(b[1] for b in v.values())
            if t < 0.05:
                continue
            print("   %6.1f  %5.1f / %5.1f  %5d  %s" % (t, v["cut"][1], t - v["cut"][1], v["lift"][2], s))
    return tot


if __name__ == "__main__":
    a = [s for s in sys.argv[1:] if not s.startswith("--")]
    for p in a:
        report(p, "--sections" in sys.argv)
