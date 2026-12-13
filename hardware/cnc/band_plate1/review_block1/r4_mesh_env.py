"""Review step 4: rasterise the headband's wood_plate1_{R,L}.stl (placed by r1) and the engraved STLs, compare with
the simulated result from sim_b1.py (sim_nominal.npz); copied from review/ for the 93.3 x 124.5 blank. Top frame: z up from the bed, blank 0..21.5."""
import os, sys, json, struct, numpy as np
from scipy import ndimage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gsim as G
HERE = os.path.dirname(os.path.abspath(__file__)); B = os.path.dirname(HERE)
GZ = os.path.normpath(os.path.join(B, "..", "..", ".."))
def stl(p):
    d = open(p, "rb").read(); n = struct.unpack("<I", d[80:84])[0]
    return np.frombuffer(d[84:84 + 50 * n], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("x", "<u2")]))["v"].astype(float)
def raster(T):
    zt = np.full((G.NX, G.NY), -np.inf); zb = np.full((G.NX, G.NY), np.inf)
    for tri in T:
        x, y, z = tri[:, 0], tri[:, 1], tri[:, 2]
        i0 = max(0, int(np.floor((x.min() - G.X0) / G.STEP - 0.5))); i1 = min(G.NX - 1, int(np.ceil((x.max() - G.X0) / G.STEP - 0.5)))
        j0 = max(0, int(np.floor((y.min() - G.Y0) / G.STEP - 0.5))); j1 = min(G.NY - 1, int(np.ceil((y.max() - G.Y0) / G.STEP - 0.5)))
        if i1 < i0 or j1 < j0: continue
        gx, gy = np.meshgrid(G.XC[i0:i1 + 1], G.YC[j0:j1 + 1], indexing="ij")
        d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(d) < 1e-12: continue
        a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d
        b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d
        c = 1 - a - b
        m = (a >= -1e-9) & (b >= -1e-9) & (c >= -1e-9)
        if not m.any(): continue
        Z = a * z[0] + b * z[1] + c * z[2]
        t = zt[i0:i1 + 1, j0:j1 + 1]; u = zb[i0:i1 + 1, j0:j1 + 1]
        t[m] = np.maximum(t[m], Z[m]); u[m] = np.minimum(u[m], Z[m])
    return zt, zb
lay = json.load(open(os.environ.get("R4_LAYOUT", os.path.join(B, "job/layout.json"))))
def place(T, p):
    Rm = np.array(p["frame_rows"]); c = np.array(p["centre_in_frame"])
    a = np.radians(p["rot_deg"]); Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    off = np.array([p["offset_xy"][0], p["offset_xy"][1], 21.5 - 0.5 - p["thickness"] / 2])
    return (T.reshape(-1, 3) @ (Rz @ Rm).T + Rz @ (-c) + off).reshape(-1, 3, 3)
ZT = np.full((G.NX, G.NY), -np.inf); ZB = np.full((G.NX, G.NY), np.inf)
ET = ZT.copy(); EB = ZB.copy()
for nm in ["plate1_R", "plate1_L"]:
    p = lay["parts"][nm]
    t, b = raster(place(stl(os.path.join(GZ, "hardware/cad/headband/stl/wood_" + nm + ".stl")), p))
    ZT = np.maximum(ZT, t); ZB = np.minimum(ZB, b)
    t, b = raster(place(stl(os.path.join(GZ, "hardware/cad/headband/stl/engraved/wood_" + nm + ".stl")), p))
    ET = np.maximum(ET, t); EB = np.minimum(EB, b)
np.savez_compressed(os.path.join(HERE, os.environ.get("R4_OUT", "mesh_raster.npz")), ZT=ZT, ZB=ZB, ET=ET, EB=EB)
s = np.load(os.path.join(HERE, os.environ.get("R4_SIM", "sim_nominal.npz")))
Hi = s["Hi"]; Sb = s["Sb"]; Lo = -Sb[::-1]
mat = np.isfinite(Lo) & np.isfinite(Hi) & (Hi > Lo + 0.02)
part = np.isfinite(ZT)
inner = ndimage.binary_erosion(part, iterations=4)           # 0.4 mm in from every wall
print("design footprint %.0f mm2, sim material inside footprint %.0f mm2" % (part.sum() * .01, (mat & part).sum() * .01))
# material left outside the design footprint, attached to a part
lab, n = ndimage.label(mat)
ids = set(np.unique(lab[part & mat]).tolist()) - {0}
stuck = mat & np.isin(lab, list(ids)) & ~ndimage.binary_dilation(part, iterations=1)
print("material outside the footprint (>0.1) still attached to a cover: %.1f mm2" % (stuck.sum() * .01))
print("labels touching covers:", len(ids), "; cover pieces sizes mm2:", sorted([round((lab == k).sum() * .01) for k in ids], reverse=True)[:6])
# top side
dt = Hi - ZT; db = ZB - Lo        # >0: wood left; <0: overcut
for nmz, d, m in [("back (top)", dt, inner), ("face (bottom) vs plain", db, inner)]:
    v = d[m & mat]
    print("%s: left median %.3f p95 %.3f max %.3f ; overcut (<-0.05) %.1f mm2, worst %.3f" % (nmz, np.median(v), np.percentile(v, 95), v.max(), (v < -0.05).sum() * .01, v.min()))
de = EB - Lo
v = de[inner & mat]
print("face vs engraved: left median %.3f p95 %.3f ; overcut(<-0.05) %.1f mm2 worst %.3f ; (<-0.35) %.1f mm2" % (np.median(v), np.percentile(v, 95), (v < -0.05).sum() * .01, v.min(), (v < -0.35).sum() * .01))
# where the engraved mesh has grooves (EB > ZB + 0.05), is the sim cut?
gro = inner & (EB > ZB + 0.05)
print("designed groove area %.1f mm2; of it cut to within 0.1 of design %.1f mm2; mean sim groove depth %.3f; max %.3f" % (
    gro.sum() * .01, (gro & (Lo >= EB - 0.1)).sum() * .01, np.mean((Lo - ZB)[gro]), np.max((Lo - ZB)[gro])))
outside = inner & ~ndimage.binary_dilation(EB > ZB + 0.02, iterations=3) & (Lo > ZB + 0.15)
print("face cut >0.15 into the cover OUTSIDE the chart grooves: %.1f mm2" % (outside.sum() * .01))
if outside.any():
    lb, k = ndimage.label(outside)
    for q in range(1, min(k, 8) + 1):
        w = np.argwhere(lb == q); c = w.mean(0)
        print("   spot at top-frame x %.2f y %.2f, %.2f mm2, depth %.2f" % (G.XC[int(c[0])], G.YC[int(c[1])], len(w) * .01, (Lo - ZB)[lb == q].max()))
over_t = inner & (dt < -0.05)
if over_t.any():
    lb, k = ndimage.label(over_t)
    for q in range(1, min(k, 8) + 1):
        w = np.argwhere(lb == q); c = w.mean(0)
        print("   top overcut at x %.2f y %.2f, %.2f mm2, worst %.2f" % (G.XC[int(c[0])], G.YC[int(c[1])], len(w) * .01, dt[lb == q].min()))
# holes: open right through?
holes = json.load(open(os.environ.get("R4_HOLES", os.path.join(B, "job/holes.json"))))
for h in holes:
    for f in h["faces"]:
        if f["kind"] == "cyl":
            i = int((f["x"] - G.X0) / G.STEP); j = int((f["y"] - G.Y0) / G.STEP)
            r = int(f["d"] / 2 / G.STEP) - 1
            w = (slice(i - r, i + r + 1), slice(j - r, j + r + 1))
            gx, gy = np.meshgrid(G.XC[w[0]], G.YC[w[1]], indexing="ij")
            disk = (gx - f["x"]) ** 2 + (gy - f["y"]) ** 2 <= (f["d"] / 2 - 0.1) ** 2
            print("hole %s d%.1f at %.2f,%.2f: cells in disk with wood %d of %d; design z %.2f..%.2f" % (
                h["part"], f["d"], f["x"], f["y"], int((mat[w] & disk).sum()), int(disk.sum()), f["z0"], f["z1"]))
