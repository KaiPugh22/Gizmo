"""
Every round hole and countersink on block 1's parts, in the block frame, read
from block1_parts.step: README.md, "Pilot holes and countersinks".

    ~/.local/share/crown-cad/bin/python -I mechanical/master/mill_block1/holes.py
"""
import json, os
import numpy as np
from build123d import import_step
from OCP.BRepAdaptor import BRepAdaptor_Surface
from OCP.GeomAbs import GeomAbs_Cylinder, GeomAbs_Cone

HERE = os.path.dirname(os.path.abspath(__file__))
LAY = json.load(open(os.path.join(HERE, "block1_layout.json")))


def main():
    solids = [s for s in import_step(os.path.join(HERE, "block1_parts.step")).solids()]
    out = []
    for s in solids:
        bb = s.bounding_box()
        if bb.size.X > 150:          # the stock block
            continue
        cx, cy = (bb.min.X + bb.max.X) / 2, (bb.min.Y + bb.max.Y) / 2
        part = min(LAY["parts"], key=lambda k: abs((LAY["parts"][k]["box"][0] + LAY["parts"][k]["box"][2]) / 2 - cx)
                   + abs((LAY["parts"][k]["box"][1] + LAY["parts"][k]["box"][3]) / 2 - cy))
        for f in s.faces():
            ad = BRepAdaptor_Surface(f.wrapped)
            t = ad.GetType()
            if t not in (GeomAbs_Cylinder, GeomAbs_Cone):
                continue
            ax = ad.Cylinder().Axis() if t == GeomAbs_Cylinder else ad.Cone().Axis()
            d = ax.Direction(); p = ax.Location()
            if abs(abs(d.Z()) - 1) > 1e-3:
                continue
            fb = f.bounding_box()
            # inner (hole) faces only: the face's normal points at the axis
            c = f.center()
            n = f.normal_at(c)
            radial = np.array([c.X - p.X(), c.Y - p.Y()])
            if np.linalg.norm(radial) < 1e-6 or np.dot(radial, [n.X, n.Y]) > 0:
                continue
            rec = dict(part=part, kind="cyl" if t == GeomAbs_Cylinder else "cone", x=round(p.X(), 3), y=round(p.Y(), 3),
                       z0=round(fb.min.Z, 3), z1=round(fb.max.Z, 3))
            if t == GeomAbs_Cylinder:
                rec["d"] = round(2 * ad.Cylinder().Radius(), 3)
            else:
                cn = ad.Cone()
                rec["half_angle_deg"] = round(abs(np.degrees(cn.SemiAngle())), 2)
                rec["d_top"] = round(2 * max(fb.max.X - p.X(), p.X() - fb.min.X), 3)
            out.append(rec)
    # group by axis
    holes = {}
    for r in out:
        key = (r["part"], round(r["x"], 1), round(r["y"], 1))
        holes.setdefault(key, []).append(r)
    res = []
    for (part, x, y), fs in sorted(holes.items()):
        res.append(dict(part=part, x=x, y=y, faces=fs))
    json.dump(res, open(os.path.join(HERE, "holes.json"), "w"), indent=1)
    for h in res:
        print(h["part"], h["x"], h["y"], [(f["kind"], f.get("d", f.get("d_top")), f["z0"], f["z1"]) for f in h["faces"]])


if __name__ == "__main__":
    main()
