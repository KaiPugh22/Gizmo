"""Review step 2: simulate 1_TOP then 2a, 2b, 2c (turned like a page) with gsim; write checks to review/sim_out.npz + text."""
import json, math, os, sys, time
import numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsim as G
HERE = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(HERE); NC = os.path.join(B, "nc")
W, L, T = 82.0, 91.0, 21.5
NUT_R, STICK = 9.0, 20.0
inblank = (G.XC[:, None] >= 0) & (G.XC[:, None] <= W) & (G.YC[None, :] >= 0) & (G.YC[None, :] <= L)

def run(path, S, below=None, label="", checkpoints=None):
    """S: surface height map in this side's bed frame (-inf where no wood). below: wood underside in this frame."""
    mv = G.parse(path)
    rep = dict(file=os.path.basename(path), rapids_into_wood=[], rubs=[], nut=[], maxdepth=[], feed_xy_over=[], feed_z_over=[],
               travel=[1e9, -1e9, 1e9, -1e9, 1e9, -1e9], tools=[], g1_time=0.0, g0_time=0.0, deep=[])
    tool = None
    lastlevel = None
    for m in mv:
        if "toolchange" in m:
            rep["tools"].append(m["toolchange"]); continue
        if "home" in m: continue
        a, b = m["a"], m["b"]
        if b[0] is None or b[1] is None:
            continue
        if a[0] is None or a[1] is None or a[2] is None:
            a = (b[0] if a[0] is None else a[0], b[1] if a[1] is None else a[1], 50.0 if a[2] is None else a[2])
        tr = rep["travel"]
        for k, v in enumerate(b):
            tr[2 * k] = min(tr[2 * k], v); tr[2 * k + 1] = max(tr[2 * k + 1], v)
        dxy = math.hypot(b[0] - a[0], b[1] - a[1]); dz = abs(b[2] - a[2]); Ln = math.hypot(dxy, dz)
        if Ln < 1e-9: continue
        if m["g"] == 0:
            rep["g0_time"] += max(dxy / 1200, dz / 600)
        else:
            f = m["f"]
            if f is None: rep["feed_xy_over"].append((m["line"], None)); f = 100
            if f * dxy / Ln > 1200 + 1e-6: rep["feed_xy_over"].append((m["line"], f))
            if f * dz / Ln > 600 + 1e-6: rep["feed_z_over"].append((m["line"], round(f * dz / Ln)))
            rep["g1_time"] += max(Ln / f, dxy / 1200, dz / 600)
        tl = G.TOOLS[m["tool"]]
        e = G.envelope(a, b, tl)
        if e is None: continue
        i0, i1, j0, j1, env = e
        sub = S[i0:i1, j0:j1]
        cut = sub - env
        dmax = float(np.max(np.where(np.isfinite(env) & np.isfinite(sub), cut, -1)))
        zlow = min(a[2], b[2])
        if m["g"] == 0:
            if dmax > 0.02:
                tr_ = dict(tl); tr_["r"] = tl["r"] - 0.1
                e2 = G.envelope(a, b, tr_) if tl["flat"] else e
                k0, k1, l0, l1, env2 = e2
                s2 = S[k0:k1, l0:l1]
                d2 = float(np.max(np.where(np.isfinite(env2) & np.isfinite(s2), s2 - env2, -1)))
                if d2 > 0.02: rep["rapids_into_wood"].append((m["line"], round(d2, 3), round(dmax, 3)))
                else: rep.setdefault("rapid_grazes", []).append((m["line"], round(dmax, 3)))
            continue
        if dxy > 0.3:
            vol = float(np.sum(np.where(np.isfinite(env) & np.isfinite(sub), np.maximum(cut, 0), 0))) * G.STEP ** 2
            rep.setdefault("xsec", []).append((round(vol / dxy, 2), m["line"], m["tool"], m["f"], round(zlow, 3)))
        if dmax > 0:
            rep["maxdepth"].append((dmax, m["line"], m["tool"]))
            # shank rub: wood above flute top inside the cutter radius (with the cutter at its lowest end)
            if np.any(np.isfinite(env) & (sub > zlow + tl["flute"] + 0.02)) and m["tool"] in (2, 3, 20, 1):
                over = float(np.max(np.where(np.isfinite(env), sub - (zlow + tl["flute"]), -9)))
                rep["rubs"].append((m["line"], m["tool"], round(over, 3)))
            # collet nut: wood within NUT_R of the path higher than tip + stick-out
            en = G.envelope(a, b, tl, R=NUT_R)
            if en is not None:
                k0, k1, l0, l1, envn = en
                sn = S[k0:k1, l0:l1]
                o = np.where(np.isfinite(envn) & np.isfinite(sn), sn - (zlow + STICK), -99).max()
                if o > -1.0: rep["nut"].append((m["line"], round(float(o), 3)))
        np.minimum(sub, env, out=sub)
        if below is not None:
            bl = below[i0:i1, j0:j1]
            sub[sub <= bl + 1e-6] = -np.inf
        if checkpoints is not None and m["g"] == 1 and m["tool"] == 20:
            if m["line"] in (3057, 3058, 3059, 6118, 6119, 6120, 6121, 6122, 6123, 6124, 6125) or lastlevel is None or zlow < lastlevel - 0.4:
                lastlevel = zlow
                checkpoints.append((m["line"], zlow, S.copy()))
    rep["xsec_top8"] = sorted(rep.get("xsec", []), reverse=True)[:8]
    rep.pop("xsec", None)
    md = sorted(rep["maxdepth"], reverse=True)[:5]
    rep["maxdepth_top5"] = [(round(d, 3), l, t) for d, l, t in md]
    del rep["maxdepth"]
    return rep

def main():
    S = np.where(inblank, 0.0, -np.inf)      # top program units: Z0 on the raw top
    reps = []
    t0 = time.time()
    reps.append(run(os.path.join(NC, "1_TOP.cnc"), S))
    Hi = S + T                   # top-frame top surface (z = T + Z_top)
    print("top done %.0fs" % (time.time() - t0), flush=True)
    fin = np.isfinite(Hi) & inblank
    print("min height left inside blank after top (facing check): blank top cells at", np.round(np.percentile(Hi[fin], [50, 90, 100]), 3))
    # bottom frame: h = 21.0 - z_top ; Z_b = h - 21.0 -> run with Z0 = 21.0 so shift the program: our S is in "Z" units of program + 21.0
    TB = 21.0
    mir = lambda A: A[::-1, :]
    # bottom frame material top = TB - Lo(mirror); Lo = 0 everywhere in blank initially. underside = TB - Hi(mirror)
    Sb = np.where(mir(inblank), 0.0, -np.inf)           # in program Z units: top as it sits = 0
    below = -mir(Hi)                                    # underside in bottom program units (Z_b = -z_top)
    below = np.where(np.isfinite(below), below, np.inf)
    Sb[Sb <= below] = -np.inf
    # convert: program Z directly (Z0 = top). our run() compares S with tip Z, so Sb in program units is right.
    cps = []
    for f in ["2a_BOTTOM_faces.cnc", "2b_BOTTOM_star_chart_T2.cnc", "2c_BOTTOM_outline_free.cnc"]:
        snap = Sb.copy()
        reps.append(run(os.path.join(NC, f), Sb, below=below, checkpoints=cps if f.startswith("2c") else None))
        cps.append((f, None, Sb.copy()))
        print(f, "done %.0fs" % (time.time() - t0), flush=True)
    np.savez_compressed(os.path.join(HERE, "sim_out.npz"), Hi=Hi, Sb=Sb, below=below)
    # freeing: per checkpoint, is each part connected to the frame?
    cent = {"plate1_R": (20.8, 45.5), "plate1_L": (61.2, 45.5)}
    def ij(x, y): return int((x - G.X0) / G.STEP), int((y - G.Y0) / G.STEP)
    free_log = []
    for ln, z, Sc in cps:
        lo_top = mir(-Sc)                   # top-frame underside z = -Z_b ... (Z_b = -z_top)
        mat = np.isfinite(Sc)
        mat_top = mir(mat) & (Hi > lo_top + 0.02)
        lab, n = ndimage.label(mat_top)
        frame = lab[ij(0.3, 0.3)]
        st = {}
        for nm, (x, y) in cent.items():
            # find a material cell near the part's middle
            i, j = ij(x, y)
            win = lab[i - 30:i + 30, j - 30:j + 30]
            ids = set(np.unique(win[win > 0]).tolist())
            st[nm] = "held" if frame in ids else "FREE"
        free_log.append((ln, None if z is None else round(z, 3), st))
    for r in reps:
        print(json.dumps(r, default=str)[:3000])
    for x in free_log: print("free", x)
    json.dump(dict(reports=reps, free=free_log), open(os.path.join(HERE, "sim_report.json"), "w"), indent=1, default=str)

main()
