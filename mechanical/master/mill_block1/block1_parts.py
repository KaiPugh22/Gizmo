"""
Block 1: every wooden crown part except the pendant, laid out on one oak block
for the Makera Z1 and written as one STEP in the block's own frame.

Block frame: x across the 152.5 width, y along the length (the grain), z up from
the block's bottom face; setup 1's side of every part faces +z. README.md beside
this file says why the parts sit where they do.

    ~/.local/share/crown-cad/bin/python -I mechanical/master/mill_block1/block1_parts.py
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.signal import fftconvolve
from scipy.ndimage import binary_dilation

HERE = os.path.dirname(os.path.abspath(__file__))
MECH = os.path.abspath(os.path.join(HERE, "..", ".."))
NEST = os.path.join(MECH, "master", "nest", "nest.json")
FUSION_STEP = "/private/tmp/claude-501/-Users-kai-Documents-SideProjects-Gizmo/9842c973-2c59-4a93-b236-625e6d32a514/scratchpad/fusion_parts/step"
sys.path.insert(0, os.path.join(MECH, "headband"))

from build123d import import_step, export_step, export_stl, Compound, Solid, Location
from OCP.gp import gp_Trsf
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform

BLOCK_W, BLOCK_L, BLOCK_T = 152.0, 180.0, 21.5     # the second blank, 2026-12-03: "the width is 152" (151.7 for the first: superseded/w151_7)
NEST_W = 152.5        # the width the parts were nested and Fusion's toolpaths made on: README, "Block width"
SHIFT_X = -0.10       # the nest moved left so the cut keeps the same wood to the left and right edges (-0.25 on the 151.7 block)
MARGIN, GAP, PX = 9.6, 7.0, 0.25
BACK = 5.0            # the back edge has no bracket or clamp, so the cut may come closer there
FACE = 0.5            # faced off the top first; every part's setup 1 side sits at this depth
ORDER = ["eye_front", "hub_cover_L", "hub_cover_R", "plate1_R", "plate1_L", "plate2_R", "plate2_L"]   # the shortest of the orders tried
# The LED covers are left off: README, "Why the parts sit flush with the top".


def nest(parts):
    """Bottom-left placement of the real silhouettes; README, 'Layout'."""
    r = int(round(GAP / 2 / PX)); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; disk = xx ** 2 + yy ** 2 <= r * r
    nx, ny = int(NEST_W / PX), int(300 / PX)
    occ = np.zeros((nx, ny), bool); lo = int((MARGIN - GAP / 2) / PX)
    occ[:lo, :] = occ[nx - lo:, :] = occ[:, :lo] = True
    out = {}
    for k in ORDER:
        p = parts[k]; best = None
        for rot in ([0, 180] if p["grain"] != "free" else [0, 90]):
            a = np.radians(rot); P = np.array(p["outline"]) @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
            mn = P.min(0); sz = np.ceil((P.max(0) - mn) / PX).astype(int) + 1
            im = Image.new("1", (int(sz[0]), int(sz[1])), 0)
            ImageDraw.Draw(im).polygon([tuple((q - mn) / PX) for q in P], fill=1)
            md = binary_dilation(np.pad(np.array(im, bool).T, r), disk)
            ok = fftconvolve(occ.astype(float), md[::-1, ::-1].astype(float), mode="valid") < 0.5
            xs, ys = np.nonzero(ok); top = ys + md.shape[1]; i = np.lexsort((xs, top))[0]
            cand = (top[i], xs[i], ys[i], rot, md, mn, P)
            if best is None or cand[:2] < best[:2]:
                best = cand
        _, x0, y0, rot, md, mn, P = best
        occ[x0:x0 + md.shape[0], y0:y0 + md.shape[1]] |= md
        off = np.array([x0 + r, y0 + r]) * PX - mn + np.array([SHIFT_X, 0.0])
        out[k] = dict(rot=rot, off=off.tolist(), outline=(P + off).tolist())
    return out


def trsf(M, t=(0, 0, 0)):
    T = gp_Trsf()
    T.SetValues(*M[0], t[0], *M[1], t[1], *M[2], t[2])
    return T


def moved(shape, T):
    return Solid(BRepBuilderAPI_Transform(shape.wrapped, T, True).Shape())


def mesh_volume(s):
    v, t = s.tessellate(0.02, 0.2)
    V = np.array([[p.X, p.Y, p.Z] for p in v]); T = np.array(t)
    return float(np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum() / 6)


def sources():
    import headband
    covers = {n: s for n, s, _ in headband.wood_cover_parts()}
    led = [s for s in import_step(os.path.join(FUSION_STEP, "stone_green.step")).solids()
           if abs(s.volume - 3436.36) < 2.0]
    assert len(led) == 1, "LED cover not found by volume"
    one = lambda f: import_step(os.path.join(FUSION_STEP, f)).solids()[0]
    src = {"eye_front": one("eye_front.step"), "hub_cover_L": one("hub_cover_L.step"),
           "hub_cover_R": one("hub_cover_R.step")}
    for c in ("gray", "green", "pink", "yellow"):
        src["led_cover_" + c] = led[0]
    for n in ("plate1_R", "plate1_L", "plate2_R", "plate2_L"):
        src[n] = covers["wood_" + n]
    return src


def main():
    D = json.load(open(NEST)); parts = {p["key"]: p for p in D["parts"]}
    lay = nest(parts)
    src = sources()
    placed, record = [], {}
    for k in ORDER:
        p = parts[k]; R = np.array(p["frame_rows_xyz"], float)
        assert abs(np.linalg.det(R) - 1) < 1e-6, k + ": frame is mirrored"
        vol = mesh_volume(src[k])                     # OCC's own volume is 9 % high on the front: README
        assert abs(vol - p["volume_mm3"]) < 0.01 * p["volume_mm3"], (k, vol, p["volume_mm3"])
        s = moved(src[k], trsf(R))                    # into the part's milling frame, setup 1 side +z
        bb = s.bounding_box()
        c = np.array([(bb.min.X + bb.max.X) / 2, (bb.min.Y + bb.max.Y) / 2, (bb.min.Z + bb.max.Z) / 2])
        th = bb.max.Z - bb.min.Z
        a = np.radians(lay[k]["rot"]); Rz = [[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]
        t = np.array(Rz) @ (-c) + np.array([lay[k]["off"][0], lay[k]["off"][1], BLOCK_T - FACE - th / 2])
        s = moved(s, trsf(Rz, t)); s.label = k
        bb = s.bounding_box()
        poly = np.array(lay[k]["outline"])
        dbox = max(abs(bb.min.X - poly[:, 0].min()), abs(bb.max.X - poly[:, 0].max()),
                   abs(bb.min.Y - poly[:, 1].min()), abs(bb.max.Y - poly[:, 1].max()))
        assert dbox < 0.3, (k, "solid and silhouette disagree by", dbox)
        assert MARGIN - 0.6 <= bb.min.X and bb.max.X <= BLOCK_W - MARGIN + 0.6 and bb.min.Y >= MARGIN - 0.3 \
            and bb.max.Y <= BLOCK_L - BACK + 0.3, (k, "outside the block")
        placed.append(s)
        record[k] = dict(rot_deg=lay[k]["rot"], offset_xy=lay[k]["off"], frame_rows=R.tolist(), centre_in_frame=c.tolist(),
                         thickness=round(th, 3), z_bottom=round(bb.min.Z, 3), z_top=round(bb.max.Z, 3),
                         box=[round(bb.min.X, 2), round(bb.min.Y, 2), round(bb.max.X, 2), round(bb.max.Y, 2)],
                         volume_mm3=round(mesh_volume(s), 1), setup1_side=p["setup1_side_up"], provisional=p["provisional"])
        export_stl(s, os.path.join(HERE, "parts", k + ".stl"), tolerance=0.01, angular_tolerance=0.1)
    from build123d import Box, Align
    block = Box(BLOCK_W, BLOCK_L, BLOCK_T, align=(Align.MIN, Align.MIN, Align.MIN)); block.label = "stock_block"
    export_step(Compound(children=placed + [block]), os.path.join(HERE, "block1_parts.step"))
    json.dump(dict(block=[BLOCK_W, BLOCK_L, BLOCK_T], fusion_block_w=NEST_W, shift_x=SHIFT_X, margin=MARGIN, gap=GAP, frame="x across, y along the grain, z up from the bottom; setup 1 side up",
                   parts=record), open(os.path.join(HERE, "block1_layout.json"), "w"), indent=1)
    need = max(r["box"][3] for r in record.values()) + BACK
    for k, r in record.items():
        print("%-17s rot %3d  box %s  z %.2f..%.2f  t %.2f" % (k, r["rot_deg"], r["box"], r["z_bottom"], r["z_top"], r["thickness"]))
    print("block needs %.1f long of %.1f" % (need, BLOCK_L))


if __name__ == "__main__":
    os.makedirs(os.path.join(HERE, "parts"), exist_ok=True)
    main()
