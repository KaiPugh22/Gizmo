"""
Tabs that hold each part to the frame after the freeing cut (Kai, 2026-12-04:
"Yes, add tabs"). They sit just under the back face, where every part reaches its
full outline: on the TOP side, every move whose tool centre is outside a part's
outline and inside a tab's footprint stays above z = DEEPEST + TAB_T, so the
bottom side's cuts (17 deep at most) leave a TAB_T bridge across the ring.
README.md, "Tabs".
"""
import math, re
import numpy as np

import nc_sim as S
import ring_nc as RN

TAB_W = 3.0                 # wood left across the tab
TAB_T = 2.5                 # tab thickness, from the bottom side's deepest reach up
TAB_REACH = 2.0             # the tab runs this far past the ring, into the frame


def per_part(perimeter):
    return int(min(6, max(3, round(perimeter / 60.0))))


def place(parts):
    """[(part name, p (outline point, model), n (outward unit normal))] for every part."""
    from scipy.ndimage import distance_transform_edt
    others_d = {}
    tabs = []
    for p in parts:
        # outline as a closed contour of the part's own silhouette
        loops = RN.contours(np.where(p.sil, 1.0, -1.0), 0.0)      # the part's own boundary only (inside positive)
        if not loops:
            continue
        lp = max(loops, key=len)
        m = p.to_model(lp)
        seg = np.hypot(*np.diff(np.vstack([m, m[:1]]), axis=0).T)
        s = np.concatenate([[0], np.cumsum(seg)]); per = s[-1]
        n_tabs = per_part(per)
        # outward normals from the distance-to-outline field
        g0, g1 = np.gradient(p.d_sil)
        # how far, along the normal, until another part's outline (prefer tabs into open frame)
        other = np.zeros_like(p.sil)
        for q in parts:
            if q is p:
                continue
            a0, b0 = max(q.i0, p.i0), max(q.j0, p.j0)
            a1, b1 = min(q.i1, p.i1), min(q.j1, p.j1)
            if a1 > a0 and b1 > b0:
                other[a0 - p.i0:a1 - p.i0, b0 - p.j0:b1 - p.j0] |= q.sil[a0 - q.i0:a1 - q.i0, b0 - q.j0:b1 - q.j0]
        d_other = distance_transform_edt(~other) * S.PX if other.any() else np.full(p.sil.shape, 1e9)
        cands = []
        for k in range(len(m)):
            i, j = int(lp[k][0]), int(lp[k][1])
            i = min(max(i, 1), p.sil.shape[0] - 2); j = min(max(j, 1), p.sil.shape[1] - 2)
            nv = np.array([g0[i, j], g1[i, j]]); nn = np.hypot(*nv)
            if nn < 1e-6:
                continue
            nv = nv / nn
            reach = RN.RING + RN.R + TAB_REACH
            far = m[k] + nv * reach
            fi, fj = int(far[0] / S.PX - p.i0), int(far[1] / S.PX - p.j0)
            free = d_other[fi, fj] if 0 <= fi < p.sil.shape[0] and 0 <= fj < p.sil.shape[1] else 1e9
            cands.append((s[k], m[k], nv, free))
        for t in range(n_tabs):
            target = per * (t + 0.5) / n_tabs
            window = [c for c in cands if min(abs(c[0] - target), per - abs(c[0] - target)) < per / (3.0 * n_tabs)]
            if not window:
                continue
            best = max(window, key=lambda c: (min(c[3], 8.0), -abs(c[0] - target)))
            tabs.append((p.name, best[1], best[2]))
    return tabs


def zones(tabs):
    """Tool-centre zones: a capsule from the outline point out past the ring, TAB_W/2 + R either side."""
    out = []
    for name, p, n in tabs:
        a = p - n * 0.5
        b = p + n * (RN.RING + RN.R + TAB_REACH)
        out.append((name, a, b, TAB_W / 2 + RN.R))
    return out


def in_zone(zs, x, y):
    for _, a, b, hw in zs:
        ab = b - a; t = np.clip(((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        if math.hypot(x - (a[0] + t * ab[0]), y - (a[1] + t * ab[1])) <= hw:
            return True
    return False


def top_limit():
    """How deep (from the block's top) top-side moves may go over a tab."""
    return S.T - (RN.DEEPEST + TAB_T)


def clamp(lines, zs, parts, limit, to_model=lambda x, y: (x, y), step=0.1):
    """Bottom-side program with every point of every G0/G1 move that lies in a
    tab zone, outside all part outlines and deeper than -limit raised to -limit.
    Moves are split where they enter and leave a zone. Arcs must not touch one."""
    sil = []
    for p in parts:
        sil.append(p)

    def outside_parts(mx, my):
        for p in sil:
            i, j = int(mx / S.PX - p.i0), int(my / S.PX - p.j0)
            if 0 <= i < p.sil_filled.shape[0] and 0 <= j < p.sil_filled.shape[1] and p.sil_filled[i, j]:
                return False
        return True

    def held(X, Y, Z):
        if Z >= -limit:
            return False
        mx, my = to_model(X, Y)
        return in_zone(zs, mx, my) and outside_parts(mx, my)

    out = []; x = y = z = None; mode = 0; changed = 0
    for raw in lines:
        s = re.sub(r"\(.*?\)", "", raw).strip().upper()
        g = [int(q) for q in re.findall(r"G(\d+)", s) if int(q) in (0, 1, 2, 3)]
        m_new = g[-1] if g else mode
        w = dict((k, float(v)) for k, v in re.findall(r"([XYZIJF])([-+]?(?:\d+\.?\d*|\.\d+))", s))
        if not any(k in w for k in "XYZ") or None in (x, y, z) or re.match(r"G28\b", s):
            out.append(raw)
            if any(k in w for k in "XYZ") and not re.match(r"G28\b", s):
                x, y, z = w.get("X", x), w.get("Y", y), w.get("Z", z)
            mode = m_new
            continue
        nx_, ny_, nz_ = w.get("X", x), w.get("Y", y), w.get("Z", z)
        if m_new in (2, 3):
            n = 24; ok = True
            for k in range(n + 1):
                if held(x + (nx_ - x) * k / n, y + (ny_ - y) * k / n, min(z, nz_)):
                    ok = False
            if not ok:
                raise RuntimeError("an arc crosses a tab: %s" % raw)
            out.append(raw); x, y, z = nx_, ny_, nz_; mode = m_new; continue
        L = math.hypot(nx_ - x, ny_ - y)
        n = max(1, int(L / step))
        pts = [(x + (nx_ - x) * k / n, y + (ny_ - y) * k / n, z + (nz_ - z) * k / n) for k in range(n + 1)]
        flags = [held(*q) for q in pts]
        if not any(flags):
            out.append(raw)
        else:
            changed += 1
            f = (" F%g" % w["F"]) if "F" in w else ""
            gw = "G%d" % m_new

            def at(q, h):
                return (q[0], q[1], max(q[2], -limit) if h else q[2])
            seq = []
            for k in range(1, n + 1):
                if flags[k] != flags[k - 1]:
                    # the last point on one side as it is, then the first on the other
                    seq.append(at(pts[k - 1], flags[k - 1])); seq.append(at(pts[k], flags[k]))
            seq.append(at(pts[n], flags[n]))
            for q in seq:
                out.append("%s X%.3f Y%.3f Z%.3f%s" % (gw, q[0], q[1], q[2], f)); f = ""
        x, y, z = nx_, ny_, nz_; mode = m_new
    return out, changed
