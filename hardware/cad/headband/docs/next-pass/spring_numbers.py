"""Spring numbers for next-pass.md, from headband.py's own functions.

Read-only: imports the generator, never calls main(), writes nothing.
    ~/.local/share/crown-cad/bin/python -I spring_numbers.py
"""
import importlib.util
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, "..", "..", "headband.py"))
spec_ = importlib.util.spec_from_file_location("headband", SRC)
hb = importlib.util.module_from_spec(spec_)
spec_.loader.exec_module(hb)

DELTA = 3.0          # the design deflection, README "Contact force"
T = hb.PLATE_T


def material_halfwidth(spec, geom):
    """(s, half-width of MATERIAL) along the spring, from fork_profile."""
    pts, halfw = spec["pts"], spec["halfw"]
    sched, spring_s, _ = hb.spring_plan(spec, geom)
    land_r = hb.land_radius(spec)
    total = hb.cumulative_s(pts)[-1]
    land_s = total - hb.slot_travel(spec, geom) / 2.0 - land_r
    rows = hb.fork_profile(pts, halfw, sched[-1][0], spring_s, land_s)
    cs = hb.cumulative_s(pts)
    # fork_profile does not return s, so rebuild its station list the same way
    ramp, shut, shoulder = hb.SPRING_FORK_RAMP, hb.SPRING_FORK_CLOSE, hb.SPRING_FORK_SHOULDER
    rib_s = sched[-1][0]
    span = land_s - spring_s
    if span < ramp + shoulder + hb.SPRING_FORK_MIN:
        room = span - hb.SPRING_FORK_MIN
        k = room / (ramp + shoulder)
        ramp, shoulder = ramp * k, shoulder * k
        shut = min(shut, shoulder)
    marks = [rib_s, spring_s, spring_s + ramp, land_s - shoulder, land_s - shut, land_s]
    marks += [v for v in cs if rib_s < v < land_s]
    stations = []
    for t in sorted(marks):
        if rib_s - 1e-9 <= t <= land_s + 1e-9 and (not stations or t - stations[-1] > 1e-6):
            stations.append(min(max(t, rib_s), land_s))
    prof = [(s, outer - slot) for s, (_, outer, slot) in zip(stations, rows)]
    return prof, spring_s, land_s, total, land_r


def hw_at(prof, s, land_s, land_r, tip=None, travel=0.0, ribbon_hw=0.0):
    """Half-width of MATERIAL at arc position s.

    Before land_s: the fork's outer edge less its slot. From land_s on: the
    snap land (a stadium of land_r between the two slot centres) less the
    snap slot (a stadium of SNAP_HOLE_D/2), never narrower than the base
    ribbon less the slot.
    """
    if s < land_s:
        for (s0, w0), (s1, w1) in zip(prof, prof[1:]):
            if s0 <= s <= s1:
                f = 0 if s1 - s0 < 1e-9 else (s - s0) / (s1 - s0)
                return w0 + f * (w1 - w0)
        # no fork at all (a spring too short to fork, like the 2026-12-06 pod_bias stub): the plain ribbon
        return prof[-1][1] if prof else ribbon_hw
    a = tip - travel / 2.0
    x = s - a
    stad = math.sqrt(max(0.0, land_r ** 2 - x ** 2)) if x < 0 else land_r
    rs = hb.SNAP_HOLE_D / 2.0
    slot = (math.sqrt(max(0.0, rs ** 2 - x ** 2)) if x < 0 else rs) if x > -rs else 0.0
    return max(stad, ribbon_hw) - slot


def beam(spec, geom, E, slot_offset=0.0, n=4000):
    """Variable-section cantilever, unit-load method. Load at the snap.

    Returns k (N/mm), free length, strain(delta) giving the PEAK outer-fibre
    strain anywhere along the spring, and the material width at that peak.
    """
    prof, spring_s, land_s, total, land_r = material_halfwidth(spec, geom)
    travel = hb.slot_travel(spec, geom)
    tip = total + slot_offset
    L = tip - spring_s
    rib_hw = spec["halfw"][-1]
    comp, peak, w_pk = 0.0, 0.0, 0.0
    for i in range(n):
        s = spring_s + (i + 0.5) * L / n
        w = hw_at(prof, s, land_s, land_r, total, travel, rib_hw)
        I = 2 * w * T ** 3 / 12.0
        comp += (tip - s) ** 2 / (E * I) * (L / n)
        e1 = (tip - s) * (T / 2.0) / (E * I)   # strain per newton of tip load
        if e1 > peak:
            peak, w_pk = e1, 2 * w
    k = 1.0 / comp

    def strain(delta):
        return k * delta * peak
    return k, L, strain, w_pk


rows = []
print("generator constants: PLATE_T %.2f  E %s MPa  SNAP_SLOT_FRAC %.2f"
      % (T, hb.MATERIALS, hb.SNAP_SLOT_FRAC))
print()
print("%-13s %-9s %-5s %6s %6s %6s | %7s %7s %7s | %6s %6s %6s %6s | %5s"
      % ("arm", "geom", "spool", "L", "w_tip", "w_peak", "F_back", "F_nom", "F_fwd",
         "k_gen", "k_bm", "F_bm", "eps%", "d@2%"))
for name, spec in hb.ARMS.items():
    spec["_name"] = name
    for geom, spool in (("petg", "pla"), ("pla", "pla"), ("petg", "petg"), ("petg_dry", "petg")):
        E = hb.MATERIALS[spool]
        travel = hb.slot_travel(spec, geom)
        f = [hb.spring_force(spec, geom, DELTA, so, printed_in=spool)
             for so in (-travel / 2, 0.0, travel / 2)]
        _, spring_s, _ = hb.spring_plan(spec, geom)
        L = hb.cumulative_s(spec["pts"])[-1] - spring_s
        k_gen = f[1] / DELTA
        k_bm, Lb, strain, w_root = beam(spec, geom, E)
        eps = strain(DELTA) * 100
        d2 = 0.02 / strain(1.0)
        # worst case: slot fully back (shortest spring)
        k_bk, _, strain_bk, _ = beam(spec, geom, E, -travel / 2)
        print("%-13s %-9s %-5s %6.1f %6.2f %6.2f | %7.2f %7.2f %7.2f | %6.3f %6.3f %6.2f %6.2f | %5.1f"
              % (name, geom, spool, L, 2 * spec["halfw"][-1], w_root, f[0], f[1], f[2],
                 k_gen, k_bm, k_bm * DELTA, eps, d2))
        rows.append(dict(name=name, geom=geom, spool=spool, L=L, F=f, k_gen=k_gen,
                         k_bm=k_bm, eps=eps, d2=d2, eps_back=strain_bk(DELTA) * 100,
                         k_back=k_bk, travel=travel))
    print()

print("worst case, slot fully back, 3 mm, _petg geometry in PLA:")
for r in rows:
    if r["geom"] == "petg" and r["spool"] == "pla":
        print("  %-13s travel %.2f  k_bm %.3f N/mm  F %.2f N  eps %.2f %%  sigma %.1f MPa"
              % (r["name"], r["travel"], r["k_back"], r["k_back"] * DELTA, r["eps_back"],
                 r["eps_back"] / 100 * 3500))

# torsion of the land about the spring axis, St Venant J = sum(b t^3 / 3)
print()
print("twist: torque per degree at the land, and the edge force to rock it 1 deg")
G = 3500 / (2 * 1.35)
for name, spec in hb.ARMS.items():
    _, spring_s, _ = hb.spring_plan(spec, "petg")
    L = hb.cumulative_s(spec["pts"])[-1] - spring_s
    J = 2 * spec["halfw"][-1] * T ** 3 / 3.0
    kt = G * J / L  # N mm / rad
    r = min(hb.ELECTRODE_SIZES) / 2.0
    print("  %-13s J %.3f mm4  %.2f N.mm/deg  -> %.3f N at the dome edge per deg"
          % (name, J, kt * math.pi / 180, kt * math.pi / 180 / r))

# parameter levers on pod_forehead, _petg in PLA
print()
spec = hb.ARMS["pod_forehead"]
base_k, base_L, base_strain, _ = beam(spec, "petg", 3500)
print("levers, pod_forehead _petg in PLA: k %.3f N/mm, eps@3mm %.2f%%" % (base_k, base_strain(3) * 100))
for t in (0.8, 1.0, 1.2):
    s = t / T
    print("  PLATE_T %.1f: k x%.2f, eps at 3 mm x%.2f, eps at the SAME force x%.2f"
          % (t, s ** 3, s, 1 / s ** 2))


# ---------------------------------------------------------------------------
# Whole arm, not just the spring: the bend zone (BEND_T) and rib (PAD_T) flex
# too, and they sit on a long lever. Clamp pad (s < sched[0][1]) taken rigid.
def strip_I(hw, thick, inset):
    """Second moment of a plate PLATE_T thick with a raised centre strip."""
    if thick <= T or hw <= inset:
        b = [(2 * hw, T)]
    else:
        b = [(2 * (hw - inset), thick), (2 * inset, T)]
    A = sum(w * t for w, t in b)
    zc = sum(w * t * t / 2 for w, t in b) / A
    return sum(w * t ** 3 / 12 + w * t * (t / 2 - zc) ** 2 for w, t in b), max(t for _, t in b) - zc


def full_arm(spec, geom, E, n=6000):
    prof, spring_s, land_s, total, land_r = material_halfwidth(spec, geom)
    travel = hb.slot_travel(spec, geom)
    sched, _, _ = hb.spring_plan(spec, geom)
    pts, halfw = spec["pts"], spec["halfw"]
    cs = hb.cumulative_s(pts)
    s_start = sched[0][1]
    comp, comp_spring, worst = 0.0, 0.0, (0.0, "")
    for i in range(n):
        s = s_start + (i + 0.5) * (total - s_start) / n
        ds = (total - s_start) / n
        if s < spring_s:
            _, hw = hb.sample_at(pts, halfw, cs, s)
            ent = [e for e in sched if e[0] <= s <= e[1]]
            thick, inset = (ent[-1][2], ent[-1][3]) if ent else (T, 0.0)
            I, c = strip_I(hw, thick, inset)
            zone = "bend" if thick == hb.BEND_T else "rib"
        else:
            hwm = hw_at(prof, s, land_s, land_r, total, travel, spec["halfw"][-1])
            I, c = 2 * hwm * T ** 3 / 12.0, T / 2.0
            zone = "spring"
        d = (total - s) ** 2 / (E * I) * ds
        comp += d
        if zone == "spring":
            comp_spring += d
        e1 = (total - s) * c / (E * I)
        if e1 > worst[0]:
            worst = (e1, zone)
    return 1.0 / comp, comp_spring / comp, worst


print()
print("whole arm from the clamp pad out (bend zone + rib + spring), _petg geometry in PLA, 3 mm:")
print("  %-13s %8s %8s %8s %10s %8s" % ("arm", "k N/mm", "F N", "spring%", "peak eps%", "where"))
for name, spec in hb.ARMS.items():
    for geom, spool in (("petg", "pla"),):
        k, frac, (e1, zone) = full_arm(spec, geom, hb.MATERIALS[spool])
        print("  %-13s %8.3f %8.2f %8.0f %10.2f %8s"
              % (name, k, 3 * k, frac * 100, k * 3 * e1 * 100, zone))
