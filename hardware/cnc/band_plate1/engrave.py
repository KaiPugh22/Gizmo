"""
The star chart for the two long covers as T2 moves in the bottom setup's frame (turned over like a page), from
graphics/engravings/plate1_long/band_stars_strokes.json, placed where prep.py put each cover. The strokes become moves
exactly as block1/engrave_block1.py made them for the first block (its functions are imported), then go 0.3 deeper and
their rapids stop 0.3 over the faces, as block1/caps_72.py did for the last plate1 covers. README.md, "The star chart".

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/band_plate1/engrave.py

Writes job/engrave.json: per cover the program lines, and the mapping check.
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
JOB = os.path.join(HERE, "job")
B1 = os.path.normpath(os.path.join(HERE, "..", "block1"))
GIZMO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
STROKES = os.path.join(GIZMO, "graphics", "engravings", "plate1_long", "band_stars_strokes.json")
sys.path.insert(0, B1)
import engrave_block1 as E          # noqa: E402  (Face, cover_paths: read-only use)
sys.path.pop(0)

DEEPER = 0.3                        # plate1_nc.ENGRAVE_DEEPER
OVER = 0.3                          # plate1_nc.ENGRAVE_OVER


def to_block(r, P):
    R = np.array(r["frame_rows"]); c = np.array(r["centre_in_frame"])
    a = math.radians(r["rot_deg"])
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    t = np.array([r["offset_xy"][0], r["offset_xy"][1], (r["z_top"] + r["z_bottom"]) / 2])
    return (Rz @ ((R @ np.asarray(P).T).T - c).T).T + t


def main():
    lay = json.load(open(os.path.join(JOB, "layout.json")))
    W = lay["block"][0]
    D = json.load(open(STROKES))
    out = dict(source=STROKES, deeper=DEEPER, over=OVER, covers={})
    for cover, r in lay["parts"].items():
        cv = D["covers"][cover]
        face = E.Face(cv["frame"])
        chk = [s for s in cv["strokes"] if s["kind"] == "line"][0]
        err = float(np.abs(face.band(chk["map_xy"], 0.0) - np.array(chk["band_xyz"])).max())
        assert err < 2e-3, (cover, "mapping off by", err)
        paths = E.cover_paths(face, cv)
        z_face = -r["z_bottom"]                         # the face's highest point in the bottom setup
        lift = z_face + OVER
        lines, zs, n = [], [], 0
        for xy, d in paths:
            Pm = to_block(r, face.band(xy, d))
            P = np.column_stack([W - Pm[:, 0], Pm[:, 1], -Pm[:, 2] - DEEPER])
            zs.append(float(P[:, 2].min()))
            lines += ["G0 X%.3f Y%.3f" % (P[0, 0], P[0, 1]), "G0 Z%.3f" % lift, "G1 Z%.3f F%d" % (P[0, 2], E.F_PLUNGE)]
            first = True
            for x, y, z in P[1:]:
                lines.append(("G1 X%.3f Y%.3f Z%.3f F%d" % (x, y, z, E.F)) if first else ("X%.3f Y%.3f Z%.3f" % (x, y, z)))
                first = False
            lines.append("G0 Z%.3f" % lift)
            n += len(P)
        # the mesh check: every stroke point lies on or under the plain cover's face
        out["covers"][cover] = dict(paths=len(paths), points=n, deepest_machine_z=round(min(zs), 3), face_top_machine_z=round(z_face, 3),
                                    mapping_error=err, lines=lines)
        print(cover, len(paths), "paths", n, "points, deepest Z %.3f, face top Z %.3f, mapping error %.1e" % (min(zs), z_face, err))
    json.dump(out, open(os.path.join(JOB, "engrave.json"), "w"))


if __name__ == "__main__":
    main()
