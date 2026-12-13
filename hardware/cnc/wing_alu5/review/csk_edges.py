"""Do the leaf/clamp countersinks reach the part outline (knife edge claim in the headers)?"""
from build123d import import_step, GeomType
import sys
for f in sys.argv[1:]:
    s = import_step(f); bb = s.bounding_box()
    out = []
    for fc in s.faces():
        if fc.geom_type == GeomType.CONE:
            b = fc.bounding_box()
            out.append(((b.min.X + b.max.X) / 2, (b.min.Y + b.max.Y) / 2, b.max.X - b.min.X, b.max.Y - b.min.Y))
    print(f.split('/')[-1], 'part bbox x %.2f..%.2f y %.2f..%.2f' % (bb.min.X, bb.max.X, bb.min.Y, bb.max.Y))
    for c in out:
        print('   cone centre (%.2f, %.2f) size %.2f x %.2f; margin to bbox x %.2f/%.2f y %.2f/%.2f' % (c[0], c[1], c[2], c[3],
              c[0] - c[2] / 2 - bb.min.X, bb.max.X - c[0] - c[2] / 2, c[1] - c[3] / 2 - bb.min.Y, bb.max.Y - c[1] - c[3] / 2))
