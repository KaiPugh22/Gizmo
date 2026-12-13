"""Under-eye (infraorbital) test arms for vertical gaze. Why and how: docs/under-eye-arms.md.

    ~/.local/share/crown-cad/bin/python -I -B under_eye_arms.py [--build]

Imports headband.py and never edits it. Prints the arm's numbers (where it lands, fold, force) next to
arm_rim's. With --build, also writes stl/arm_infraorbital_{R,L}_{petg_dry,petg}.stl.
"""
import sys, os, math
HB = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HB, "stl")
sys.path.insert(0, HB)
import headband as h

NAME = "arm_infraorbital"
FORMER = 45.0          # the rim arms' can: no new former to find
BEND0 = 13.0           # bend zone starts where the clamp pad ends, as on every arm
SPRING = 23.9          # spring length in the reference set, mm: the same as arm_rim, so the same force

spec = dict(
    # From the rim arms' station: down the temple, past the outer edge of the eye socket at the
    # height of the eye's corner (u 48, where arm_rim's electrode sits), then forward and down
    # onto the cheekbone below the eye.
    pts=[(0, 0), (13, 0), (24, 4), (36, 11), (48, 20), (58, 29), (66, 38), (70, 46)],
    halfw=[h.PIVOT_R, h.PIVOT_R, 7, 6, 5.5, 5, 4.8, 4.5],
    sched=None,              # solved below
    theta=h.ARMS["arm_rim"]["theta"],   # the same band station and M3 pair as arm_rim
    bend_hint=15,            # electrode just touching: ~17 mm in from the flat plane at the tip
    preload=2.88,            # the same as arm_rim (eased with the 1.0 springs, 2026-12-06)
    former=FORMER,
)

total = h.cumulative_s(spec["pts"])[-1]
rib_end = total - SPRING
zone = 8.0
for _ in range(30):         # solve the zone so the 45 mm can gives bend_hint + preload/lever
    spec["sched"] = [(0, BEND0, h.PAD_T, 0.0), (BEND0, BEND0 + zone, h.BEND_T, 1.2),
                     (BEND0 + zone, rib_end, h.PAD_T, h.RIB_INSET)]
    z, lever, target, gives, pre = h.fold_plan(spec, "petg_dry")
    zone = math.radians(target) * (FORMER / 2 + h.BEND_T / 2)
spec["sched"] = [(0, BEND0, h.PAD_T, 0.0), (BEND0, round(BEND0 + zone, 1), h.BEND_T, 1.2),
                 (round(BEND0 + zone, 1), round(rib_end, 1), h.PAD_T, h.RIB_INSET)]
spec["_name"] = NAME


def report(name, s):
    x, y, zz = s and h.head_position(s)
    z, lever, target, gives, pre = h.fold_plan(s, "petg_dry")
    f_mid = h.spring_force(s, "petg_dry", printed_in="petg")
    trav = h.slot_travel(s, "petg_dry")
    f_lo = h.spring_force(s, "petg_dry", slot_offset=-trav / 2, printed_in="petg")
    f_hi = h.spring_force(s, "petg_dry", slot_offset=+trav / 2, printed_in="petg")
    nx, ny = h.ellipse_normal(s["theta"])
    tip_in = lever * math.tan(math.radians(s["bend_hint"]))
    print(f"{name:17s} flat tip ({x:5.1f}, {y:5.1f}, {zz:5.1f})  ~formed tip ({x - nx * tip_in:5.1f}, {y - ny * tip_in:5.1f}, {zz:5.1f})"
          f"  arm {h.cumulative_s(s['pts'])[-1]:5.1f} mm  zone {z:4.1f}  lever {lever:4.1f}  fold {gives:4.1f} deg"
          f"  preload {pre:4.2f}  force {f_lo:4.2f}/{f_mid:4.2f}/{f_hi:4.2f} N (slot band end/mid/far)")


print("sched", spec["sched"])
report("arm_rim", h.ARMS["arm_rim"])
report(NAME, spec)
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
