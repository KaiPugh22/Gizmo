"""Under-eye (infraorbital) arms for vertical gaze: the report. Why and how: docs/under-eye-arms.md.

    ~/.local/share/crown-cad/bin/python -I -B under_eye_arms.py [--build]

Since 2026-12-09 the arm is `ARMS["arm_infraorbital"]` in headband.py, a third set with its own station, so
headband.py builds it with everything else (band, covers, all three materials). This script prints its numbers
next to arm_rim's, with the whole-arm force the generator doesn't report. With --build it rebuilds just this pair
(stl/arm_infraorbital_{R,L}_{petg_dry,petg}.stl), which is quicker than a full run when only the arm changed.
"""
import sys, os, math
HB = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HB, "stl")
sys.path.insert(0, HB)
import headband as h

NAME = "arm_infraorbital"
spec = h.ARMS[NAME]
spec["_name"] = NAME


def whole_arm_force(s):
    """Force from docs/next-pass/spring_numbers.py's whole-arm model (bend zone and rib flex too).

    On a long arm the generator's spring_force, which takes the rib as rigid, reads several times
    high: the bend zone sits 55-67 mm from the electrode and is the softest part. docs/under-eye-arms.md.
    """
    import importlib.util, io, contextlib
    if not hasattr(whole_arm_force, "sn"):
        sp = importlib.util.spec_from_file_location("sn", os.path.join(HB, "docs", "next-pass", "spring_numbers.py"))
        sn = importlib.util.module_from_spec(sp)
        with contextlib.redirect_stdout(io.StringIO()):
            sp.loader.exec_module(sn)
        sn.T, sn.hb = h.SPRING_T, h   # the arms' plate is SPRING_T since 2026-12-06
        whole_arm_force.sn = sn
    k, _, _ = whole_arm_force.sn.full_arm(s, "petg_dry", h.MATERIALS["petg"])
    return k * h.fold_plan(s, "petg_dry")[4]


def report(name, s):
    x, y, zz = h.head_position(s)
    z, lever, target, gives, pre = h.fold_plan(s, "petg_dry")
    f_mid = h.spring_force(s, "petg_dry", printed_in="petg")
    trav = h.slot_travel(s, "petg_dry")
    f_lo = h.spring_force(s, "petg_dry", slot_offset=-trav / 2, printed_in="petg")
    f_hi = h.spring_force(s, "petg_dry", slot_offset=+trav / 2, printed_in="petg")
    nx, ny = h.ellipse_normal(s["theta"])
    tip_in = lever * math.tan(math.radians(s["bend_hint"]))
    print(f"{name:17s} theta {s['theta']:4.1f} ({h.arc_length(0.0, s['theta']):5.1f} mm of arc)"
          f"  flat tip ({x:5.1f}, {y:5.1f}, {zz:5.1f})  ~formed tip ({x - nx * tip_in:5.1f}, {y - ny * tip_in:5.1f}, {zz:5.1f})"
          f"  arm {h.cumulative_s(s['pts'])[-1]:5.1f} mm  zone {z:4.1f}  lever {lever:4.1f}  fold {gives:4.1f} deg"
          f"  preload {pre:4.2f}  force {f_lo:4.2f}/{f_mid:4.2f}/{f_hi:4.2f} N (slot band end/mid/far, rigid rib)"
          f"  whole arm {whole_arm_force(s):4.2f} N")


print("sched", spec["sched"])
report("arm_rim", h.ARMS["arm_rim"])
report(NAME, spec)
gap = h.arc_length(0.0, spec["theta"]) - h.arc_length(0.0, h.ARMS["arm_rim"]["theta"])
scales = [c * 10.0 / h.arc_length(-180.0, 180.0) for c in h.V3_HEADS]
print(f"pad discs, rim to under-eye: {gap:4.1f} mm apart on the model head, so"
      f" {gap * scales[0] - 2 * h.PIVOT_R:3.1f} mm clear at {h.V3_HEADS[0]} cm"
      f" and {gap - 2 * h.PIVOT_R:3.1f} at the model's {h.arc_length(-180.0, 180.0) / 10:.1f} cm")
print("plate1 now spans", [round(v, 1) for v in h.v3_plan(True)[0][1]], "mm of arc")
print("forehead pod (AF7) flat tip", [round(c, 1) for c in h.head_position(h.ARMS["pod_forehead"])])

if "--build" in sys.argv:
    from build123d import mirror, Plane, export_stl
    os.makedirs(OUT, exist_ok=True)
    for material in ("petg_dry", "petg"):
        arm_r = h.build_arm(spec, material)
        if not arm_r.is_valid:
            arm_r = arm_r.fix()
        arm_l = mirror(arm_r, about=Plane.XZ)
        for side, a in (("R", arm_r), ("L", arm_l)):
            p = os.path.join(OUT, f"{NAME}_{side}_{material}.stl")
            export_stl(a, p)
            bb = a.bounding_box()
            print(f"wrote {os.path.basename(p)}  valid {a.is_valid}  vol {a.volume:7.1f} mm3"
                  f"  box {bb.size.X:5.1f} x {bb.size.Y:5.1f} x {bb.size.Z:4.2f}")
    for r in h.SEW_REPORT:
        print("sew holes", r[0], r[1], "kept", len(r[2]), "skipped", len(r[3]))
