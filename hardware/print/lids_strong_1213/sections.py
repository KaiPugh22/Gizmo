"""Hoop sections of a lid's clips and the strain the snap puts in them.

A section is the lid cut by a half-plane through the pivot axis (x) at lid angle theta (deg from +z toward +y), kept to
the clip's x range and to rho < RCUT.  psi is the angle from the slot's centre line.

Snap model (curved beam, Winkler): each half of the C is a curved beam from its jaw tip to the back.  The jaws must
part by EAR_SNAP (0.25) each, perpendicular to the slot, as the clip goes over its journal.  Unit-load method:
  delta = (P/E) * integral (z_t - z)^2 / (A e) dpsi,   eps(r) = (P/E)(z_t - z)(r - r_n) / (A e r)
with z the coordinate along the slot axis, r_n the neutral radius (A / integral dA/r), e = r_c - r_n.  Two cases:
'free'  the C is clamped only at its back (psi 180) by symmetry, band sections included as they are;
'rigid' the band (its angular range) is taken as rigid, so the arms alone bend: the worse case for the arms.
"""
import math, numpy as np
from build123d import *
import lidgeo as g

def section(lid_solid, theta, xa, xb, rcut=12.0):
    """-> list of triangles (x, rho) of the section, or []"""
    t = math.radians(theta)
    d = np.array([0.0, math.sin(t), math.cos(t)])
    pts = [(xa, 0, 0), (xb, 0, 0), (xb, *(rcut * d[1:])), (xa, *(rcut * d[1:]))]
    f = Face(Wire.make_polygon([Vector(*p) for p in pts], close=True))
    try:
        s = lid_solid.intersect(f)
    except Exception:
        return []
    faces = s.faces() if s is not None else []
    tris = []
    for fc in faces:
        vs, ts = fc.tessellate(0.005, 0.05)
        V = np.array([(v.X, v.Y * d[1] + v.Z * d[2]) for v in vs])
        for a, b, c in ts:
            tris.append(V[[a, b, c]])
    return tris

def props(tris):
    """A, centroid radius, integral dA/r, r_in, r_out, x extent (via 7-point Gauss on each triangle)"""
    if not len(tris): return None
    T = np.array(tris)
    A = 0.5 * np.abs((T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 2, 0] - T[:, 0, 0]) * (T[:, 1, 1] - T[:, 0, 1]))
    # integrate r and 1/r with 3 interior points per triangle (exact enough at 0.005 tessellation)
    bary = np.array([[2/3, 1/6, 1/6], [1/6, 2/3, 1/6], [1/6, 1/6, 2/3]])
    R = np.einsum('kj,tjd->tkd', bary, T)[..., 1]
    Atot = A.sum()
    if Atot < 1e-6 or T[..., 1].min() < 1.0: return None
    rc = (A[:, None] * R / 3).sum() / Atot
    inv = (A[:, None] / R / 3).sum()
    rn = Atot / inv
    return dict(A=Atot, rc=rc, rn=rn, rin=T[..., 1].min(), rout=T[..., 1].max(), xmin=T[..., 0].min(), xmax=T[..., 0].max())

def sweep(lid_solid, slot_phi, xa, xb, step=2.0, rcut=12.0):
    """sections every `step` deg of psi (0 = slot centre) -> list of (psi, theta, props)"""
    out = []
    for psi in np.arange(-180.0, 180.0 + 1e-9, step):
        th = slot_phi + psi
        p = props(section(lid_solid, th, xa, xb, rcut))
        out.append((psi, th, p))
    return out

def snap_strain(sw, band, slot_phi, r_tip, delta=0.25, case='free', half_w=None):
    """sw from sweep(); band = (theta0, theta1) of the lid's band (lid frame); r_tip = bore radius at the jaw tip.
    Returns per-side dict: tip angle, P/E, max strain and where, the strain at each psi."""
    res = {}
    for side in (1, -1):
        rows = [(abs(psi), p) for psi, th, p in sw if (psi * side > 0 or psi in (180.0, -180.0)) and p is not None]
        rows.sort(key=lambda r: r[0])
        if not rows: continue
        psi_t = rows[0][0]
        zt = r_tip * math.cos(math.radians(psi_t))
        # the jaw (sections the slot still cuts into, psi < asin(half slot / bore)) is taken as a rigid tooth: the
        # beam starts where the half-plane cuts the full ring
        psi_full = math.degrees(math.asin(min(1.0, half_w / r_tip))) if half_w else psi_t
        zt = r_tip * math.cos(math.radians(psi_full))         # load at the jaw's inner corner (bore edge of the slot)
        rows = [r for r in rows if r[0] >= psi_full - 1e-9]
        def in_band(psi_abs):
            th = (slot_phi + side * psi_abs + 180) % 360 - 180
            a, b = band
            return a - 1e-9 <= th <= b + 1e-9 or a - 1e-9 <= th + 360 <= b + 1e-9 or a - 1e-9 <= th - 360 <= b + 1e-9
        rows = [r for r in rows if not (case == 'rigid' and in_band(r[0]))]
        ps = np.radians([r[0] for r in rows])
        z = np.array([r[1]['rc'] * math.cos(q) for q, r in zip(ps, rows)])
        Ae = np.array([r[1]['A'] * (r[1]['rc'] - r[1]['rn']) for r in rows])
        integrand = (zt - z) ** 2 / Ae
        I = np.trapezoid(integrand, ps)
        PE = delta / I
        eps = []
        for (q, r), zz, ae in zip(zip(ps, rows), z, Ae):
            p = r[1]
            ei = PE * (zt - zz) * (p['rin'] - p['rn']) / (ae * p['rin'])
            eo = PE * (zt - zz) * (p['rout'] - p['rn']) / (ae * p['rout'])
            eps.append((math.degrees(q), ei, eo, p['A']))
        k = int(np.argmax([max(abs(a), abs(b)) for _, a, b, _ in eps]))
        res[side] = dict(psi_tip=psi_t, PE=PE, max_strain=max(abs(eps[k][1]), abs(eps[k][2])), at_psi=eps[k][0], rows=eps)
    return res
