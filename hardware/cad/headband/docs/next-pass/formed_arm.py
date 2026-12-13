"""Fold an arm in 3D on the face model and check where it lands. Why: ../under-eye-arms.md, "The wrap".

    ~/.local/share/crown-cad/bin/python -I -B formed_arm.py [arm] [--wing] [--mesh]

Each BEND_T zone folds as an arc (16 equal hinges along it) toward the skin, by the arm's bend_hint (just touching)
or that plus the preload's angle. Reports, for the arm (default arm_infraorbital): where the electrode lands against
face_model.TARGET, the land's tilt to the skin, the least skin gap along the arm, anything in front of the eye
opening, the gap to arm_rim, the tip stiffness along the skin normal and the force at the preload. --wing also
sweeps the right wing (../../../wings/wings.py) through its motion and gives the least gap: a few minutes.
--mesh writes ../../stl/placed_for_fusion/<arm>_{R,L}_formed.stl: the printed arm bent to touching, band frame,
for display beside the flat one.
The generator's own head_position() is the FLAT part; this is the formed one.
"""
import sys, os, io, math, contextlib, importlib.util
import numpy as np
HB = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, HB)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):
    import headband as h
    sp = importlib.util.spec_from_file_location("sn", os.path.join(HB, "docs", "next-pass", "spring_numbers.py"))
    sn = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(sn)
sn.T, sn.hb = h.SPRING_T, h
import face_model as F

E_H = 3.0        # electrode height under the land: the dome stands this far off the plate (mm)


def rodrigues(k, a):
    k = k / np.linalg.norm(k)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


class Formed:
    def __init__(self, spec, folds, material="petg_dry", side=+1):
        """folds: angle in degrees per BEND_T zone, in order along the arm."""
        self.spec, self.mat = spec, material
        sched, self.spring_s, _ = h.spring_plan(spec, material)
        self.sched = sched
        pts, hw = spec["pts"], spec["halfw"]
        self.cs = h.cumulative_s(pts)
        self.total = self.cs[-1]
        zones = [e for e in sched if abs(e[2] - h.BEND_T) < 1e-9]
        assert len(zones) == len(folds), (zones, folds)
        self.hinges = []
        NSUB = 16      # a zone folds as an arc: NSUB equal hinges spread along it
        for (s0, s1, *_), a in zip(zones, folds):
            (u0, v0), _ = h.sample_at(pts, hw, self.cs, s0)
            (u1, v1), _ = h.sample_at(pts, hw, self.cs, s1)
            t = np.array([u1 - u0, v1 - v0, 0.0]); t /= np.linalg.norm(t)
            k = np.cross(t, [0, 0, -1.0])
            for j in range(NSUB):
                sm = s0 + (j + 0.5) * (s1 - s0) / NSUB
                (um, vm), _ = h.sample_at(pts, hw, self.cs, sm)
                self.hinges.append((sm, np.array([um, vm, 0.0]), rodrigues(k, math.radians(a) / NSUB)))
        th = spec["theta"] * side
        px, py = h.ellipse_point(th)
        nx, ny = h.ellipse_normal(th)
        self.O = np.array([px + nx * h.BAND_T, py + ny * h.BAND_T, h.BAND_Z])
        self.M = np.stack([[0, 0, -1.0], np.array([-ny, nx, 0.0]) * side, [nx, ny, 0.0]], 1)  # local u,v,w -> head

    def local(self, q, s):
        q = np.array(q, float)
        for sm, pm, R in reversed(self.hinges):
            if s > sm:
                q = pm + R @ (q - pm)
        return q

    def rot(self, s):
        R = np.eye(3)
        for sm, pm, Rh in reversed(self.hinges):
            if s > sm:
                R = Rh @ R
        return R

    def head(self, q, s):
        return self.O + self.M @ self.local(q, s)

    def frame(self, s):
        """centre (skin side), strip direction, in-plane normal, plate normal toward the skin; head frame."""
        (u, v), hw = h.sample_at(self.spec["pts"], self.spec["halfw"], self.cs, s)
        ds = 0.05
        a = max(0.0, s - ds); b = min(self.total, s + ds)
        (ua, va), _ = h.sample_at(self.spec["pts"], self.spec["halfw"], self.cs, a)
        (ub, vb), _ = h.sample_at(self.spec["pts"], self.spec["halfw"], self.cs, b)
        t = np.array([ub - ua, vb - va, 0.0]); t /= np.linalg.norm(t)
        n_in = np.array([-t[1], t[0], 0.0])
        R = self.M @ self.rot(s)
        return self.head([u, v, 0.0], s), R @ t, R @ n_in, R @ np.array([0, 0, -1.0]), hw

    def thick(self, s):
        for s0, s1, th, ins in self.sched:
            if s0 - 1e-9 <= s <= s1 + 1e-9:
                return th
        return h.SPRING_T

    def contact(self):
        p, t, n, down, hw = self.frame(self.total - 1e-6)
        return p + down * E_H, down

    def cloud(self, n=500, faces=("skin",)):
        out = []
        for s in np.linspace(0, self.total, n):
            p, t, ni, down, hw = self.frame(s)
            hw = min(hw, h.PIVOT_R)
            for f in np.linspace(-1, 1, 5):
                out.append((p + ni * hw * f, s, 0.0))
                if "top" in faces:
                    out.append((p + ni * hw * f - down * self.thick(s), s, 1.0))
        return out


def compliance(fm, n_press, E=2000.0, n=3000):
    """Tip compliance along n_press (unit, the skin normal), formed: sum m^2/(E I) ds over the arm."""
    spec, geom = fm.spec, fm.mat
    prof, spring_s, land_s, total, land_r = sn.material_halfwidth(spec, geom)
    travel = h.slot_travel(spec, geom)
    ptip, *_ = fm.frame(total - 1e-6)
    s_start = fm.sched[0][1]
    C, worst = 0.0, (0.0, "")
    for i in range(n):
        ds = (total - s_start) / n
        s = s_start + (i + 0.5) * ds
        p, t, ni, down, hw = fm.frame(s)
        if s < spring_s:
            ent = [e for e in fm.sched if e[0] <= s <= e[1]]
            thick, inset = (ent[-1][2], ent[-1][3]) if ent else (sn.T, 0.0)
            I, c = sn.strip_I(hw, thick, inset)
            zone = "bend" if thick == h.BEND_T else "rib"
        else:
            hwm = sn.hw_at(prof, s, land_s, land_r, total, travel, spec["halfw"][-1])
            I, c = 2 * hwm * sn.T ** 3 / 12.0, sn.T / 2.0
            zone = "spring"
        axis = np.cross(t, down)            # the plate's weak bending axis, in the plate, across the strip
        m = abs(np.dot(np.cross(ptip - p, n_press), axis))
        C += m * m / (E * I) * ds
        e1 = m * c / (E * I)
        if e1 > worst[0]:
            worst = (e1, zone)
    return 1.0 / C, worst


def wing_tree():
    from scipy.spatial import cKDTree
    W = os.path.normpath(os.path.join(HB, "..", "wings"))
    sys.path.insert(0, W); sys.path.insert(0, os.path.join(W, "tools"))
    cwd = os.getcwd(); os.chdir(W)
    try:
        import wings_check as WC, wings as Wg
        from mesh import triangles
        A = Wg.Parts()
        P = []
        for t in np.linspace(0, 2, 41):
            for name, shp in A.crown(float(t)).items():
                p = WC.surface_points(triangles(shp, 0.2)[0], 1.0, seed=2)
                p = p + [0, 0, h.BAND_Z]                     # the wing's band frame has z 0 on the band
                P.append(p[(p[:, 0] > 20) & (p[:, 1] < 120) & (p[:, 2] < 40)])
    finally:
        os.chdir(cwd)
    return cKDTree(np.concatenate(P))


def _read_stl(path):
    b = open(path, "rb").read()
    n = int(np.frombuffer(b[80:84], "<u4")[0])
    d = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    return d["v"].astype(float)


def _write_stl(path, tri, name):
    tri = np.asarray(tri, float)
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    ln = np.linalg.norm(nrm, axis=1, keepdims=True)
    nrm = np.divide(nrm, ln, out=np.zeros_like(nrm), where=ln > 0)
    rec = np.zeros(len(tri), dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    rec["n"], rec["v"] = nrm, tri
    with open(path, "wb") as f:
        f.write(name.encode()[:80].ljust(80, b" "))
        f.write(np.uint32(len(tri)).tobytes())
        f.write(rec.tobytes())


def formed_mesh(name, material="petg_dry", fold=None):
    """The printed STL of an arm, bent by the same arcs, in the band frame (z 0 on the band's centreline), for both
    sides: {side: triangles}. Display only: each vertex takes the fold of the nearest centreline point."""
    s = h.ARMS.get(name) or h.RETIRED_ARMS[name]   # arm_infraorbital is retired since 2026-12-12
    folds = [s["bend_hint"] if fold is None else fold] * sum(1 for e in s["sched"] if abs(e[2] - h.BEND_T) < 1e-9)
    pts = np.array(s["pts"], float)
    cs = np.array(h.cumulative_s(s["pts"]))
    out = {}
    for side, tag in ((+1, "R"), (-1, "L")):
        tri = _read_stl(os.path.join(HB, "stl", "%s_%s_%s.stl" % (name, tag, material)))
        v = tri.reshape(-1, 3).copy()
        if side < 0:
            v[:, 1] = -v[:, 1]                     # the L part is the XZ mirror of the R one
        a, b = pts[:-1], pts[1:]
        d = b - a
        L = np.linalg.norm(d, axis=1)
        q = v[:, None, :2] - a[None]
        t = np.clip((q * d[None]).sum(-1) / (L * L)[None], 0, 1)
        dist = np.linalg.norm(q - t[..., None] * d[None], axis=-1)
        j = dist.argmin(1)
        sv = cs[j] + t[np.arange(len(v)), j] * L[j]
        fm = Formed(s, folds, material, side=+1)
        w = np.array([fm.O + fm.M @ fm.local(p, si) for p, si in zip(v, sv)])
        if side < 0:
            w[:, 0] = -w[:, 0]
        w[:, 2] -= h.BAND_Z
        tri_out = w.reshape(-1, 3, 3)
        if side < 0:
            tri_out = tri_out[:, ::-1]             # mirrored twice: keep the winding outward
        out[tag] = tri_out
    return out


def main():
    from scipy.spatial import cKDTree
    name = next((a for a in sys.argv[1:] if not a.startswith("--")), "arm_infraorbital")
    s = h.ARMS.get(name) or h.RETIRED_ARMS[name]   # arm_infraorbital is retired since 2026-12-12
    zone, lever, target, gives, pre = h.fold_plan(s, "petg_dry")
    touch = s["bend_hint"]
    folds = [touch] * sum(1 for e in s["sched"] if abs(e[2] - h.BEND_T) < 1e-9)
    fm = Formed(s, folds)
    c, down = fm.contact()
    ns = F.normal(F.TARGET)
    tilt = math.degrees(math.acos(max(-1, min(1, float(np.dot(down, -ns))))))
    print(f"{name}: {fm.total:.1f} mm, bend zone {zone:.1f} mm, touching at {touch} deg, {gives:.1f} deg on the {s['former']:.0f} mm former")
    print(f"  electrode (touching) {c.round(1)}, skin gap {F.outside(c):.1f}; target {F.TARGET.round(1)}; land {tilt:.1f} deg off the skin")
    cl = fm.cloud(300, faces=("skin", "top"))
    gaps = {}
    for p, ss, top in cl:
        if not top and ss < fm.total - 12.0:
            b = int(ss // 10) * 10
            gaps[b] = min(gaps.get(b, 99.0), F.outside(p))
    print("  least skin gap per 10 mm of arm (to 12 mm from the tip):", {b: round(g, 1) for b, g in sorted(gaps.items())})
    eb = F.EYE_BOX
    n_eye = sum(1 for p, ss, t in cl if eb["x"][0] < p[0] < eb["x"][1] and eb["z"][0] < p[2] < eb["z"][1] and p[1] > 60)
    print(f"  points in front of the eye opening (x {eb['x']}, z {eb['z']}): {n_eye}")
    P = np.array([p for p, ss, t in cl])
    if name != "arm_rim":
        r = h.ARMS["arm_rim"]
        R = Formed(r, [r["bend_hint"]])
        d = cKDTree(np.array([p for p, ss, t in R.cloud(200, faces=("skin", "top"))])).query(P)[0]
        print(f"  least gap to arm_rim (both touching): {d.min():.1f} mm")
    k, worst = compliance(fm, ns)
    ang = gives - touch
    f2 = Formed(s, [touch] * (len(folds) - 1) + [touch + 1.0])
    per_deg = float(np.dot(c - f2.contact()[0], ns))
    delta = ang * per_deg
    print(f"  tip stiffness along the skin normal {k:.3f} N/mm; the preload's {ang:.1f} deg is {delta:.1f} mm into the skin:"
          f" {k * delta:.2f} N, peak strain {worst[0] * k * delta * 100:.2f} % ({worst[0] * k * delta * h.MATERIALS['petg']:.1f} MPa in PETG, {worst[1]})")
    if "--mesh" in sys.argv:
        dst = os.path.join(HB, "stl", "placed_for_fusion")
        for tag, tri in formed_mesh(name).items():
            pth = os.path.join(dst, "%s_%s_formed.stl" % (name, tag))
            _write_stl(pth, tri, "%s_%s formed (touching), band frame, display only" % (name, tag))
            vv = tri.reshape(-1, 3)
            print(f"  wrote {os.path.relpath(pth, HB)}: {vv.min(0).round(1)} .. {vv.max(0).round(1)}")
    if "--wing" in sys.argv:
        tree = wing_tree()
        for f in (touch, gives):
            Pf = np.array([p for p, ss, t in Formed(s, [touch] * (len(folds) - 1) + [f]).cloud(300, faces=("skin", "top"))])
            print(f"  least gap to the right wing's sweep, fold {f:.1f}: {tree.query(Pf)[0].min():.1f} mm")


if __name__ == "__main__":
    main()
