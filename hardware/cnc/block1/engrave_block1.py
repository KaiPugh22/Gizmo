"""
The band covers' star chart as a Z1 program for block 1: T2 (30 degree V, 0.3
tip) along every stroke of engravings/band_stars_strokes.json, placed where
block1_parts.py put each cover, in setup 2's frame (turned over like a page).
It runs after block1_2_turned.cnc and before block1_4_break_through.cnc.
README.md, "The engraving", says how the strokes become moves.

    ~/.local/share/crown-cad/bin/python -I hardware/cnc/block1/engrave_block1.py
"""
import json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
STROKES = os.path.join(HERE, "..", "..", "..", "graphics", "engravings", "band_stars_strokes.json")
LAY = json.load(open(os.path.join(HERE, "block1_layout.json")))
W, L, T = LAY["block"]
COVERS = ["plate1_R", "plate1_L", "plate2_R", "plate2_L"]
STEP = 0.2            # path points every 0.2 mm along a stroke
FILL = 0.15           # pocket fill stepover: half the 0.3 tip
LIFT = 1.0            # retract this far over the cover's highest point between strokes
SAFE = 5.0            # between covers, over the block's top
S, F, F_PLUNGE = 12000, 800, 300   # the library's hardwood engrave preset, feed taken down from 1000


# ------------------------------------------------------------- map -> band frame
class Face:
    """The outer face's unrolled map, as band_stars_strokes.py's 'mapping' says."""
    def __init__(self, fr):
        self.a, self.b, self.w = fr["head_a_mm"], fr["head_b_mm"], fr["w_face_mm"]
        self.s_ref, self.z0 = fr["s_ref_mm"], fr["z0_mm"]
        t = np.linspace(-math.pi, math.pi, 400001)
        P = self.E(t) + self.w * self.N(t)
        ds = np.hypot(*np.diff(P, axis=0).T)
        s = np.concatenate([[0], np.cumsum(ds)])
        s -= np.interp(0.0, t, s)
        self.t_tab, self.s_tab = t, s

    def E(self, t):
        return np.column_stack([self.a * np.sin(t), self.b * np.cos(t)])

    def N(self, t):
        n = np.column_stack([self.b * np.sin(t), self.a * np.cos(t)])
        return n / np.linalg.norm(n, axis=1)[:, None]

    def band(self, xy, depth):
        xy = np.asarray(xy, float).reshape(-1, 2)
        t = np.interp(self.s_ref - xy[:, 0], self.s_tab, self.t_tab)
        d = np.broadcast_to(np.asarray(depth, float), (len(xy),))
        p = self.E(t) + (self.w - d)[:, None] * self.N(t)
        return np.column_stack([p, xy[:, 1] + self.z0])


def to_block(cover, P):
    """Band frame -> block model frame, as block1_parts.py placed the cover."""
    r = LAY["parts"][cover]
    R = np.array(r["frame_rows"]); c = np.array(r["centre_in_frame"])
    a = math.radians(r["rot_deg"])
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    t = np.array([r["offset_xy"][0], r["offset_xy"][1], (r["z_top"] + r["z_bottom"]) / 2])
    return (Rz @ ((R @ np.asarray(P).T).T - c).T).T + t


def to_setup2(Pm):
    """Turned over like a page: X runs the other way, Y stays, Z points down the model."""
    Pm = np.asarray(Pm)
    return np.column_stack([W - Pm[:, 0], Pm[:, 1], -Pm[:, 2]])


# ------------------------------------------------------------- strokes -> map paths
def densify(xy, closed=False):
    xy = np.asarray(xy, float)
    if closed and np.hypot(*(xy[0] - xy[-1])) > 1e-9:
        xy = np.vstack([xy, xy[:1]])
    out = [xy[0]]
    for p, q in zip(xy[:-1], xy[1:]):
        n = max(1, int(math.ceil(np.hypot(*(q - p)) / STEP)))
        out += [p + (q - p) * k / n for k in range(1, n + 1)]
    return np.array(out)


def fill(outline, holes=()):
    """Zigzag of tool centres over a polygon (and round its edge), map mm."""
    loops = [np.asarray(outline, float)] + [np.asarray(h, float) for h in holes]
    ys = np.concatenate([lp[:, 1] for lp in loops])
    paths = [densify(loops[0], closed=True)] + [densify(h, closed=True) for h in loops[1:]]
    y = ys.min() + FILL / 2; flip = False
    while y < ys.max():
        xs = []
        for lp in loops:
            q = np.vstack([lp, lp[:1]])
            for (x0, y0), (x1, y1) in zip(q[:-1], q[1:]):
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        segs = [(xs[i], xs[i + 1]) for i in range(0, len(xs) - 1, 2)]
        for x0, x1 in (reversed(segs) if flip else segs):
            a, b = (x1, x0) if flip else (x0, x1)
            paths.append(densify([[a, y], [b, y]]))
        flip = not flip; y += FILL
    return paths


def cover_paths(face, cv):
    """Every T2 path for one cover: (map xy, depth per point)."""
    out = []
    for s in cv["strokes"]:
        k, d = s["kind"], s["depth"]
        if k == "line":
            p = densify(s["map_xy"], s.get("closed", False)); out.append((p, np.full(len(p), d)))
        elif k == "plunge":
            p = np.array(s["map_xy"][:1]); out.append((p, np.full(1, d)))
        elif k == "pocket":
            for p in fill(s["map_xy"]):
                out.append((p, np.full(len(p), d)))
        elif k == "vcarve":
            for tp in s["t2_paths"]:
                xyd = np.array(tp["map_xyd"])
                p = densify(xyd[:, :2]); dd = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(xyd)), xyd[:, 2])
                out.append((p, dd))
            if s.get("t2_floor_outline"):
                for p in fill(s["t2_floor_outline"]["map_xy"]):
                    out.append((p, np.full(len(p), d)))
    for pk in cv["land_fill_pockets"]:
        holes = [h["map_xy"] if isinstance(h, dict) else h for h in pk["tool_centre_holes"]]
        for p in fill(pk["tool_centre_outline"]["map_xy"], holes):
            out.append((p, np.full(len(p), pk["depth"])))
    for e in cv["land_fill_edge_moves"]:
        p = densify(e["map_xy"]) if len(e["map_xy"]) > 1 else np.array(e["map_xy"])
        out.append((p, np.full(len(p), e["depth"])))
    return out


def main():
    D = json.load(open(STROKES))
    lines = ["(1003)", "(block 1 star chart - T2 - setup 2, turned over like a page)",
             "(zero: the block's front-left corner, top as it lies now: the same as block1_2_turned)",
             "G90 G94", "G17", "G21", "", "(Star chart)", "T2M6 ", "M400", "M851 S100", "S%d M3" % S, "G54", "M400", "M7",
             "G0 Z%.3f" % SAFE]
    report = {}
    for cover in COVERS:
        cv = D["covers"][cover]; face = Face(cv["frame"])
        # The mapping must give back the file's own points.
        chk = [s for s in cv["strokes"] if s["kind"] == "line"][0]
        err = np.abs(face.band(chk["map_xy"], 0.0) - np.array(chk["band_xyz"])).max()
        assert err < 2e-3, (cover, "mapping off by", err)
        paths = cover_paths(face, cv)
        top = -LAY["parts"][cover]["z_bottom"]          # the cover's outer face, highest in setup 2
        lift = top + LIFT
        zs, n_moves = [], 0
        lines.append("(%s: %d paths)" % (cover, len(paths)))
        for xy, d in paths:
            P = to_setup2(to_block(cover, face.band(xy, d)))
            zs.append(P[:, 2].min())
            lines.append("G0 X%.3f Y%.3f" % (P[0, 0], P[0, 1]))
            lines.append("G0 Z%.3f" % lift)
            lines.append("G1 Z%.3f F%d" % (P[0, 2], F_PLUNGE))
            first = True
            for x, y, z in P[1:]:
                lines.append(("G1 X%.3f Y%.3f Z%.3f F%d" % (x, y, z, F)) if first else ("X%.3f Y%.3f Z%.3f" % (x, y, z)))
                first = False
            lines.append("G0 Z%.3f" % lift); n_moves += len(P)
        lines.append("G0 Z%.3f" % SAFE)
        report[cover] = dict(paths=len(paths), points=n_moves, deepest_z=round(min(zs), 3),
                             face_top_z=round(top, 3), mapping_error=float(err))
    lines += ["M400", "M9", "M5", "M400", "M852", "G28", "M30", ""]
    os.makedirs(os.path.join(HERE, "nc", "parts"), exist_ok=True)
    open(os.path.join(HERE, "nc", "parts", "block1_3_engrave.cnc"), "w").write("\n".join(lines))
    json.dump(report, open(os.path.join(HERE, "engrave_block1.json"), "w"), indent=1)
    for k, v in report.items():
        print(k, v)


if __name__ == "__main__":
    main()
