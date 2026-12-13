"""
The part as the programs leave it (eye_back_check.py's height maps), only inside its own outline (waste left in a
notch stays with the frame), against everything that sits on or in it at rest: the servos and the eye's v63 bodies,
the oak front as cut, the flat back plate, the saddle, the pitch seat, and for the cup the board and its envelope.
Wood left where the design has none shows up here when it touches something. README.md, "Checks".

    <mesh python> -I eye_back_fit.py <plate|cup>          (after eye_back_check.py)
"""
import json, os, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
GIZMO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
SPLIT = os.path.join(GIZMO, "hardware", "cad", "master", "eye_back_split")
sys.path.insert(0, os.path.join(GIZMO, "hardware", "cad", "master", "tools"))
import eye_back_mesh as em          # noqa: E402
from scipy.ndimage import binary_fill_holes   # noqa: E402

FRONT_SCREWS = (((62.0, 32.0), 20, 16.0), ((62.0, -32.0), 20, 16.0), ((19.5, 28.5), 20, 13.8), ((19.5, -28.5), 20, 13.8),
                ((-19.3, 23.0), 10, 5.8), ((-19.3, -23.0), 10, 5.8))


def main(part):
    name = "eye_back_" + part
    d = np.load(os.path.join(HERE, "nc", part, name + "_sim.npz"))
    zt, zb, top = d["z_top"], d["z_bot"], d["top"]
    sil = np.isfinite(top)                                    # the part's own cells; openings and notches are not
    mv = np.array(json.load(open(os.path.join(HERE, part, "ops.json")))["moved"])
    B = em.master_bodies()
    bodies = {}
    for n in B:
        if n in ("Back cover (PC)", "Blank (from sketch)", "Board hatch (placeholder)") or n.startswith("Front frame") or n.startswith("Board 35"):
            continue
        bodies["v63 " + n] = em.mesh_of(B[n])
    bodies["oak front as cut"] = em.oak_as_cut(FRONT_SCREWS)[0]
    bodies["flat back plate"] = trimesh.load(os.path.join(SPLIT, "eye_backplate_alu.stl"))
    bodies["saddle"] = trimesh.load(os.path.join(SPLIT, "ref_saddle.stl"))
    bodies["pitch seat"] = trimesh.load(os.path.join(SPLIT, "eye_pitch_seat.stl"))
    bodies["board + envelope"] = trimesh.load(os.path.join(SPLIT, "eye_board_ref.stl"))
    other = "eye_back_cup.stl" if part == "plate" else "eye_back_wood.stl"
    bodies["the other oak part (as designed)"] = trimesh.load(os.path.join(SPLIT, other))
    rep = {}
    for n, m in bodies.items():
        m = m.copy(); m.apply_translation(mv)
        pts = np.vstack([m.vertices, trimesh.sample.sample_surface_even(m, 20000, seed=1)[0]])
        i = (pts[:, 0] / 0.1).astype(int); j = (pts[:, 1] / 0.1).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < zt.shape[0]) & (j < zt.shape[1])
        p, i, j = pts[ok], i[ok], j[ok]
        def wood(ii, jj):
            ii = ii.clip(0, zt.shape[0] - 1); jj = jj.clip(0, zt.shape[1] - 1)
            return sil[ii, jj] & (p[:, 2] < zt[ii, jj] - 0.05) & (p[:, 2] > zb[ii, jj] + 0.05)
        # and in the 4 cells round it: a body 0.1 off a wall lands in the wall's own cell on this 0.1 grid
        inside = wood(i, j) & wood(i + 1, j) & wood(i - 1, j) & wood(i, j + 1) & wood(i, j - 1)
        if inside.any():
            q = p[inside]; dep = np.minimum(zt[i, j] - p[:, 2], p[:, 2] - zb[i, j])[inside]
            rep[n] = dict(points=int(inside.sum()), deepest=round(float(dep.max()), 2),
                          native_box=[[round(float(v), 1) for v in q.min(0) - mv], [round(float(v), 1) for v in q.max(0) - mv]])
    json.dump(rep, open(os.path.join(HERE, "nc", part, name + "_fit.json"), "w"), indent=1)
    print("%s: bodies meeting the cut part (points of their surface in its wood, 0.05 in or more):" % part)
    for n, r in rep.items():
        print("  %-42s %5d points, deepest %.2f, native %s" % (n[:42], r["points"], r["deepest"], r["native_box"]))
    if not rep:
        print("  none")


if __name__ == "__main__":
    main(sys.argv[1])
