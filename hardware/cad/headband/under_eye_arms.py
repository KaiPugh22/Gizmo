"""Under-eye (infraorbital) arms for vertical gaze: the report. Why and how: docs/under-eye-arms.md.

    ~/.local/share/crown-cad/bin/python -I -B under_eye_arms.py [--build] [--wing]

RETIRED 2026-12-12: the pair is not worn and the band has no station for it (docs/under-eye-arms.md, "Retired,
2026-12-12"). The arm is `RETIRED_ARMS["arm_infraorbital"]` in headband.py, which no longer builds it; from
2026-12-09 to 2026-12-12 it was in `ARMS`, a third set at its own station. This script still works, for the record.

It prints where the arm lands FORMED, on the face model, with its force, from docs/next-pass/formed_arm.py
(--wing adds the right wing's sweep, a few minutes). Until 2026-12-09 this script guessed the formed tip from one
fold at the band, which is how the hook that could not reach under the eye got through: docs/under-eye-arms.md,
"The wrap". With --build it writes the pair (stl/arm_infraorbital_{R,L}_{petg_dry,petg}.stl).
"""
import sys, os, importlib.util
HB = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HB, "stl")
sys.path.insert(0, HB)
import headband as h

NAME = "arm_infraorbital"
spec = h.ARMS.get(NAME) or h.RETIRED_ARMS[NAME]
spec["_name"] = NAME

sp = importlib.util.spec_from_file_location("formed_arm", os.path.join(HB, "docs", "next-pass", "formed_arm.py"))
fa = importlib.util.module_from_spec(sp)
sp.loader.exec_module(fa)
sys.argv = [sys.argv[0], NAME] + [a for a in sys.argv[1:] if a == "--wing"] + [a for a in sys.argv[1:] if a == "--build"]
fa.main()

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
