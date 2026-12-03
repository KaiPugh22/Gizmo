"""Cover, pivot-clearance and fabric-pattern numbers for next-pass.md.

Read-only on the generator: imports headband.py, never calls main(). Writes
only the fabric SVGs, next to this script.
    ~/.local/share/crown-cad/bin/python -I covers_and_fabric.py
"""
import importlib.util
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, "..", "..", "headband.py"))
sp = importlib.util.spec_from_file_location("headband", SRC)
hb = importlib.util.module_from_spec(sp)
sp.loader.exec_module(hb)


def offset_arc(t0, t1, off, steps=4000):
    """Arc length of the curve offset `off` outward from the inner ellipse."""
    tot, prev = 0.0, None
    for i in range(steps + 1):
        t = t0 + (t1 - t0) * i / steps
        px, py = hb.ellipse_point(t)
        nx, ny = hb.ellipse_normal(t)
        p = (px + nx * off, py + ny * off)
        if prev:
            tot += math.hypot(p[0] - prev[0], p[1] - prev[1])
        prev = p
    return tot


def turn(t0, t1):
    """Change in the outward normal's direction between two thetas, radians."""
    a = hb.ellipse_normal(t0)
    b = hb.ellipse_normal(t1)
    return abs(math.atan2(a[0] * b[1] - a[1] * b[0], a[0] * b[0] + a[1] * b[1]))


def chord_sag(t0, t1, off):
    """Chord and max sagitta of the offset curve: how curved a cover's face is."""
    pts = []
    for i in range(201):
        t = t0 + (t1 - t0) * i / 200
        px, py = hb.ellipse_point(t)
        nx, ny = hb.ellipse_normal(t)
        pts.append((px + nx * off, py + ny * off))
    (x0, y0), (x1, y1) = pts[0], pts[-1]
    c = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / c, (y1 - y0) / c
    sag = max(abs((x - x0) * uy - (y - y0) * ux) for x, y in pts)
    return c, sag


plates, end_s = hb.v3_plan(True)
print("long band: plates (inner arc mm)", [tuple(round(v, 2) for v in p) for p in plates],
      "end_s %.2f" % end_s)
arm_s = {n: hb.arc_length(0.0, s["theta"]) for n, s in hb.ARMS.items()}
print("arm stations (inner arc mm):", {k: round(v, 2) for k, v in arm_s.items()})

# --- covers ---------------------------------------------------------------
print()
print("covers: WOOD_T %.1f, roof over the boss %.1f mm, stack under a csk head %.1f mm"
      % (hb.WOOD_T, hb.WOOD_T - hb.PIVOT_BOSS_T,
         (hb.WOOD_T - hb.PIVOT_BOSS_T) + hb.PIVOT_BOSS_T + hb.BAND_T + hb.NUT_T))
outer_off = hb.BAND_T + hb.WOOD_T
for t0, t1, ts, name, mir in hb.wood_covers(True):
    L = offset_arc(t0, t1, outer_off)
    c, sag = chord_sag(t0, t1, outer_off)
    s0 = hb.arc_length(0.0, abs(t0)) * (-1 if t0 < 0 else 1)
    s1 = hb.arc_length(0.0, abs(t1))
    cuts = sorted((hb.arc_length(0, abs(ta)) * (-1 if ta < 0 else 1) - hb.WOOD_NOTCH / 2,
                   hb.arc_length(0, abs(ta)) * (-1 if ta < 0 else 1) + hb.WOOD_NOTCH / 2)
                  for ta in ts)
    runs, here = [], s0
    for a, b in cuts:
        if a > here:
            runs.append(round(a - here, 1))
        here = max(here, b)
    if s1 > here:
        runs.append(round(s1 - here, 1))
    kept = [r for r in runs if r >= hb.WOOD_FLANGE_MIN]
    print("  %-9s theta %6.1f..%5.1f  outer-face length %5.1f  chord %5.1f  sag %.2f"
          "  arms %d  flange runs %s kept %s"
          % (name, t0, t1, L, c, sag, len(ts), runs, kept))

# --- how far an arm can turn before it meets a cover ------------------------
# The arm in its own plane: u down, v along the band. The cover, projected on
# that plane, is everything with |v| > WOOD_NOTCH/2 and u inside its height.
# The arm's footprint is the ribbon plus the fork's widened run.
def arm_poly(spec):
    poly = hb.ribbon(spec["pts"], spec["halfw"])
    dense = []
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        for i in range(20):
            f = i / 20
            dense.append((x0 + f * (x1 - x0), y0 + f * (y1 - y0)))
    return dense  # (u, v)


def max_turn(spec, half_notch, u_lo, u_hi, sign):
    pts = arm_poly(spec)
    for tenth in range(0, 901):
        a = math.radians(sign * tenth / 10)
        ca, sa = math.cos(a), math.sin(a)
        for u, v in pts:
            if math.hypot(u, v) <= hb.PIVOT_R + 1e-6:
                continue  # the pivot disc itself sweeps nothing
            u2, v2 = u * ca - v * sa, u * sa + v * ca
            if u_lo < u2 < u_hi and abs(v2) > half_notch:
                return tenth / 10
    return 90.0


def need_notch(spec, deg, u_hi, signs=(+1, -1)):
    pts = arm_poly(spec)
    w = 0.0
    for sign in signs:
        a = math.radians(sign * deg)
        ca, sa = math.cos(a), math.sin(a)
        for u, v in pts:
            u2, v2 = u * ca - v * sa, u * sa + v * ca
            if -hb.BAND_H / 2 < u2 < u_hi:
                w = max(w, abs(v2))
    return w


cover_half = (hb.BAND_H + 2 * hb.WOOD_GAP) / 2 + hb.WOOD_FLANGE_T
band_bot = hb.BAND_H / 2 + hb.WOOD_GAP
print()
print("arm turn before it touches a cover (deg, each way), notch %.1f wide:" % hb.WOOD_NOTCH)
for name, spec in hb.ARMS.items():
    a = [max_turn(spec, hb.WOOD_NOTCH / 2, -cover_half, cover_half, s) for s in (+1, -1)]
    b = [max_turn(spec, hb.WOOD_NOTCH / 2, -cover_half, band_bot, s) for s in (+1, -1)]
    n = ["%4.1f/%4.1f" % (2 * need_notch(spec, d, band_bot, (+1,)) + 1.0,
                          2 * need_notch(spec, d, band_bot, (-1,)) + 1.0) for d in (20, 30)]
    print("  %-13s today %4.1f / %4.1f   no skirt below the band %4.1f / %4.1f"
          "   notch (symmetric, +0.5 each side) for 20 deg +/-: %s   30 deg: %s"
          % (name, a[0], a[1], b[0], b[1], n[0], n[1]))
print("  nut slide inside the notch: +-%.1f mm" % ((hb.WOOD_NOTCH - 2 * hb.PIVOT_R) / 2))
print("  temple plate: arms %.1f mm apart" % (arm_s["arm_rim"] - arm_s["pod_forehead"]))

# --- the bare band, for fabric -------------------------------------------
print()
SEAM = 6.0   # allowance at the two ENDS, mm: folds under, tucks under the cover
SEAM_LONG = 3.0  # allowance on the two long edges: one turn-under on the skin face
WRAP = 3.0   # how far the fabric turns onto the skin face
r = hb.ARRIS_R
H = hb.V3_NECK
around = (WRAP + (math.pi / 2) * r + (hb.BAND_T - 2 * r) + (math.pi / 2) * r
          + (H - 2 * r) + (math.pi / 2) * r + (hb.BAND_T - 2 * r) + (math.pi / 2) * r + WRAP)
print("arch section %.1f x %.1f, r%.1f arrises: outer face + both edges + %.0f mm onto the"
      " skin face = %.2f mm around" % (H, hb.BAND_T, r, WRAP, around))
covers = hb.wood_covers(True)
pieces = []
for i in range(len(plates) - 1):
    s_a, s_b = plates[i][1], plates[i + 1][0]
    t_a = hb.theta_at_arc(s_a, 0.0, +1.0)
    t_b = hb.theta_at_arc(s_b, 0.0, +1.0)
    L_out = offset_arc(t_a, t_b, hb.BAND_T)
    L_in = offset_arc(t_a, t_b, 0.0)
    L_mid = offset_arc(t_a, t_b, hb.BAND_T / 2)
    phi = turn(t_a, t_b)
    pa = hb.ellipse_point(t_a)
    pb = hb.ellipse_point(t_b)
    print("  arch%d  inner arc %.2f..%.2f  theta %.1f..%.1f  outer face %.2f  skin face %.2f"
          "  turn %.1f deg  skin-flap excess %.2f mm (%.1f %%)  x %.1f..%.1f"
          % (i + 1, s_a, s_b, t_a, t_b, L_out, L_in, math.degrees(phi), L_out - L_in,
             100 * (L_out - L_in) / L_out, pa[0] + hb.ellipse_normal(t_a)[0] * hb.BAND_T,
             pb[0] + hb.ellipse_normal(t_b)[0] * hb.BAND_T))
    pieces.append(("arch%d" % (i + 1), L_out, L_in, phi))

# --- SVGs, 1:1 -----------------------------------------------------------
def svg(name, L_out, L_in, phi, n_cut):
    """Rectangle on the OUTER face length, flaps marked, seam allowance outside.

    The finished (fold) line is solid, the cut line dashed. The two skin-face
    flaps are shortened symmetrically to the skin-face length, which is the
    only part of the wrap that is meaningfully shorter.
    """
    W = around
    m = 10.0
    cw, ch = L_out + 2 * SEAM, W + 2 * SEAM_LONG
    vw, vh = max(cw + 2 * m, 70.0), ch + 2 * m + 28
    ox, oy = m + SEAM, m + SEAM_LONG
    d = (L_out - L_in) / 2.0
    # fold lines across the width, from the top edge of the finished piece
    folds = [WRAP, WRAP + math.pi / 2 * r + (hb.BAND_T - 2 * r) + math.pi / 2 * r]
    folds += [folds[-1] + (H - 2 * r), folds[-1] + (H - 2 * r) + math.pi / 2 * r
              + (hb.BAND_T - 2 * r) + math.pi / 2 * r]
    out = []
    out.append('<svg xmlns="http://www.w3.org/2000/svg" width="%.2fmm" height="%.2fmm" '
               'viewBox="0 0 %.2f %.2f">' % (vw, vh, vw, vh))
    out.append('<rect x="0" y="0" width="%.2f" height="%.2f" fill="white"/>' % (vw, vh))
    # cut line: finished outline grown by SEAM
    fin = [(ox + d, oy), (ox + L_out - d, oy), (ox + L_out - d, oy + folds[0]),
           (ox + L_out, oy + folds[0]), (ox + L_out, oy + folds[3]),
           (ox + L_out - d, oy + folds[3]), (ox + L_out - d, oy + W), (ox + d, oy + W),
           (ox + d, oy + folds[3]), (ox, oy + folds[3]), (ox, oy + folds[0]),
           (ox + d, oy + folds[0])]
    out.append('<rect x="%.2f" y="%.2f" width="%.2f" height="%.2f" fill="none" stroke="black"'
               ' stroke-width="0.3" stroke-dasharray="2,1.2"/>' % (m, m, cw, ch))
    out.append('<polygon points="%s" fill="none" stroke="black" stroke-width="0.35"/>'
               % " ".join("%.2f,%.2f" % p for p in fin))
    for f in folds:
        out.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="grey" '
                   'stroke-width="0.25" stroke-dasharray="0.8,0.8"/>' % (ox, oy + f, ox + L_out, oy + f))
    lines = ["%s: cut %d, both sides alike" % (name, n_cut),
             "outer face %.1f, skin face %.1f mm" % (L_out, L_in),
             "dashed = cut: +%.0f ends, +%.0f long edges" % (SEAM, SEAM_LONG),
             "solid = finished outline",
             "grey = folds at the band edges",
             "grain along the long edge",
             "the bar below must measure 50 mm"]
    for i, t in enumerate(lines):
        out.append('<text x="%.2f" y="%.2f" font-family="sans-serif" font-size="2.6">%s</text>'
                   % (m, ch + m + 5 + 3.4 * i, t))
    out.append('<line x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f" stroke="black" stroke-width="0.6"/>'
               % (m, vh - 4, m + 50, vh - 4))
    out.append('</svg>')
    path = os.path.join(HERE, "fabric_%s.svg" % name)
    with open(path, "w") as fh:
        fh.write("\n".join(out))
    return path, cw, ch


print()
for name, L_out, L_in, phi in pieces:
    p, cw, ch = svg(name, L_out, L_in, phi, 2)
    print("  wrote %s  cut size %.1f x %.1f mm" % (os.path.basename(p), cw, ch))


# --- as built 2026-11-27: the capped-top cover ------------------------------
# Same 2D arm-in-its-plane model as above. The cover is now everything above
# the band's top edge (roof and top flange run over the arm), plus everything
# beside a WOOD_PIVOT_NOTCH-wide notch down to the band's bottom edge, and
# nothing below. cover_check.py does the same with 3D booleans.
def max_turn_capped(spec, half_notch, band_top, band_bot, sign):
    pts = arm_poly(spec)
    for tenth in range(0, 901):
        a = math.radians(sign * tenth / 10)
        ca, sa = math.cos(a), math.sin(a)
        for u, v in pts:
            if math.hypot(u, v) <= hb.PIVOT_R + 1e-6:
                continue
            u2, v2 = u * ca - v * sa, u * sa + v * ca
            if u2 < -band_top or (u2 < band_bot and abs(v2) > half_notch):
                return tenth / 10
    return 90.0


print()
print("as built 2026-11-27: notch %.1f wide, capped top, nothing below the band (deg, each way):"
      % hb.WOOD_PIVOT_NOTCH)
for name, spec in hb.ARMS.items():
    c = [max_turn_capped(spec, hb.WOOD_PIVOT_NOTCH / 2, band_bot, band_bot, s) for s in (+1, -1)]
    print("  %-13s %4.1f / %4.1f" % (name, c[0], c[1]))
