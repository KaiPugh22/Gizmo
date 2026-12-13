"""Block-1 review (93.3 x 124.5 x 21.5): simulate 1_TOP, then 2a, 2b, 2c turned like a page (x' = W - x), with the
zero nominal or 0.5 off. Independent of check.py / deslam.py; built on review/gsim.py (copied here, grid widened).
usage: sim_b1.py CASE   CASE = nominal | both:dx,dy,dz | bot:dx,dy,dz | late:dx,dy,dz | tN:dx,dy,dz
(both: top and bottom zero off the same way; late: only 2b and 2c off; tN: only tool N's moves on the bottom off)"""
import json, math, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsim as G
HERE = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(HERE); NC = os.environ.get("GSIM_NC", os.path.join(B, "nc")); OUT = os.environ.get("GSIM_OUT", "")
W, L, T = G.W_BLANK, G.L_BLANK, 21.5
NUT_R, STICK = 9.0, 20.0
inblank = (G.XC[:, None] >= 0) & (G.XC[:, None] <= W) & (G.YC[None, :] >= 0) & (G.YC[None, :] <= L)

def run(path, S, below=None, shift=(0, 0, 0), snaps=None, snap_lines=(), only_tool=None):
    mv = G.parse(path)
    rep = dict(file=os.path.basename(path), shift=shift, rapids_into_wood=[], rubs=[], nut=[], maxdepth=0.0, maxdepth_line=None,
               feed_xy_over=[], feed_z_over=[], travel=[1e9, -1e9, 1e9, -1e9, 1e9, -1e9], tools=[], g1_time=0.0, g0_time=0.0,
               g0_below_zero=[], nofeed=[])
    sl = sorted(snap_lines); k = 0
    for m in mv:
        if snaps is not None:
            while k < len(sl) and "line" in m and m["line"] >= sl[k]:
                snaps[sl[k]] = S.copy(); k += 1
        if "toolchange" in m: rep["tools"].append(m["toolchange"]); continue
        if "home" in m: continue
        a, b = m["a"], m["b"]
        if b[0] is None or b[1] is None: continue
        if a[0] is None or a[1] is None or a[2] is None:
            a = (b[0] if a[0] is None else a[0], b[1] if a[1] is None else a[1], 50.0 if a[2] is None else a[2])
        tr = rep["travel"]
        for q, v in enumerate(b):
            tr[2 * q] = min(tr[2 * q], v); tr[2 * q + 1] = max(tr[2 * q + 1], v)
        dxy = math.hypot(b[0] - a[0], b[1] - a[1]); dz = abs(b[2] - a[2]); Ln = math.hypot(dxy, dz)
        if Ln < 1e-9: continue
        if m["g"] == 0:
            rep["g0_time"] += max(dxy / 1200, dz / 600)
            if min(a[2], b[2]) < -0.01 and dxy > 1e-6: rep["g0_below_zero"].append(m["line"])
        else:
            f = m["f"]
            if f is None: rep["nofeed"].append(m["line"]); f = 100
            if f * dxy / Ln > 1200 + 1e-6: rep["feed_xy_over"].append((m["line"], f))
            if f * dz / Ln > 600 + 1e-6: rep["feed_z_over"].append((m["line"], round(f * dz / Ln)))
            rep["g1_time"] += max(Ln / f, dxy / 1200, dz / 600)
        if only_tool is None or m["tool"] == only_tool:
            a = (a[0] + shift[0], a[1] + shift[1], a[2] + shift[2]); b = (b[0] + shift[0], b[1] + shift[1], b[2] + shift[2])
        tl = G.TOOLS[m["tool"]]
        e = G.envelope(a, b, tl)
        if e is None: continue
        i0, i1, j0, j1, env = e
        sub = S[i0:i1, j0:j1]
        fin = np.isfinite(env) & np.isfinite(sub)
        dmax = float(np.max(np.where(fin, sub - env, -1))) if fin.any() else -1
        zlow = min(a[2], b[2])
        if m["g"] == 0:
            if dmax > 0.02: rep.setdefault("grazes_full_radius", []).append((m["line"], round(dmax, 3)))
            if dmax > 0.02:
                t2 = dict(tl); t2["r"] = tl["r"] - 0.1
                e2 = G.envelope(a, b, t2) if tl["flat"] else e
                k0, k1, l0, l1, env2 = e2
                s2 = S[k0:k1, l0:l1]
                f2 = np.isfinite(env2) & np.isfinite(s2)
                d2 = float(np.max(np.where(f2, s2 - env2, -1))) if f2.any() else -1
                if d2 > 0.02: rep["rapids_into_wood"].append((m["line"], round(d2, 3), [round(v, 3) for v in a], [round(v, 3) for v in b]))
            continue
        if dmax > 0:
            if -zlow > rep["maxdepth"]: rep["maxdepth"], rep["maxdepth_line"] = -zlow, m["line"]
            if np.any(np.isfinite(env) & (sub > zlow + tl["flute"] + 0.02)):
                rep["rubs"].append((m["line"], m["tool"], round(float(np.max(np.where(np.isfinite(env), sub - (zlow + tl["flute"]), -9))), 3)))
            en = G.envelope(a, b, tl, R=NUT_R)
            if en is not None:
                k0, k1, l0, l1, envn = en
                sn = S[k0:k1, l0:l1]
                o = np.where(np.isfinite(envn) & np.isfinite(sn), sn - (zlow + STICK), -99).max()
                if o > -1.0: rep["nut"].append((m["line"], round(float(o), 3)))
        np.minimum(sub, env, out=sub)
        if below is not None:
            sub[sub <= below[i0:i1, j0:j1] + 1e-6] = -np.inf
    if snaps is not None:
        while k < len(sl): snaps[sl[k]] = S.copy(); k += 1
    return rep

def main():
    case = sys.argv[1] if len(sys.argv) > 1 else "nominal"
    if case == "nominal": st, sb = (0, 0, 0), (0, 0, 0)
    else:
        kind, v = case.split(":"); v = tuple(float(x) for x in v.split(","))
        sb = v; st = v if kind == "both" else (0, 0, 0)
    # late: 2a nominal, 2b and 2c off (a re-zero between files); tT: only tool T's moves in the bottom off (its length)
    late = case.startswith("late"); only_tool = int(case.split(":")[0][1:]) if case.startswith("t") else None
    t0 = time.time(); reps = []
    S = np.where(inblank, 0.0, -np.inf)
    reps.append(run(os.path.join(NC, "1_TOP.cnc"), S, shift=st))
    Hi = S + T
    print(case, "top done %.0fs" % (time.time() - t0), flush=True)
    mir = lambda A: A[::-1, :]
    Sb = np.where(mir(inblank), 0.0, -np.inf)
    below = -mir(Hi); below = np.where(np.isfinite(below), below, np.inf)
    Sb[Sb <= below] = -np.inf
    snaps = {}
    for f in ["2a_BOTTOM_faces.cnc", "2b_BOTTOM_star_chart_T2.cnc", "2c_BOTTOM_outline_free.cnc"]:
        snap_lines = ()
        if f.startswith("2c") and case == "nominal":
            snap_lines = tuple(int(x) for x in open(os.path.join(HERE, "snap_lines.txt")).read().split())
        reps.append(run(os.path.join(NC, f), Sb, below=below, shift=(0, 0, 0) if late and f.startswith("2a") else sb, snaps=snaps if snap_lines else None, snap_lines=snap_lines, only_tool=only_tool))
        if f.startswith("2b") and case == "nominal": snaps[0] = Sb.copy()
        print(case, f, "done %.0fs" % (time.time() - t0), flush=True)
    tag = case.replace(":", "_").replace(",", "_")
    if case == "nominal":
        np.savez_compressed(os.path.join(HERE, "sim_nominal%s.npz" % OUT), Hi=Hi, Sb=Sb, below=below,
                            **{"snap_%d" % k: v for k, v in snaps.items()})
    json.dump(reps, open(os.path.join(HERE, "rep_%s%s.json" % (tag, OUT)), "w"), indent=0, default=str)
    for r in reps:
        print(case, r["file"], "rapids_into_wood", len(r["rapids_into_wood"]), r["rapids_into_wood"][:6], "rubs", len(r["rubs"]), "nut", len(r["nut"]),
              "zover", len(r["feed_z_over"]), "xyover", len(r["feed_xy_over"]), "nofeed", len(r["nofeed"]), "maxdepth %.3f@%s" % (r["maxdepth"], r["maxdepth_line"]),
              "travel", [round(v, 3) for v in r["travel"]], "tools", r["tools"], "time %.1f+%.1f" % (r["g1_time"], r["g0_time"]))
main()
