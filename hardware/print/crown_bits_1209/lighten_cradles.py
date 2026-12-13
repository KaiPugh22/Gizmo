"""Lighten the four stone cradles for the print file. Why: README.md, "The A1 hung on the first file".
Reads ../stones/stl/cradle_*.stl (131k triangles each), simplifies within EPS with manifold3d, checks the
deviation both ways on sampled points, and writes build/c2/print/parts/cradle_*.stl (same pose: the cradles are
used as exported).     <scratch mesh venv python> -I lighten_cradles.py
"""
import os, numpy as np, trimesh, manifold3d as m3
from trimesh.proximity import ProximityQuery
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'stones', 'stl'); OUT = os.path.join(HERE, 'build/c2/print/parts')
EPS = 0.005            # mm; the slicer's own resolution is 0.012
for c in ('green', 'yellow', 'gray', 'pink'):
    t = trimesh.load(os.path.join(SRC, 'cradle_%s.stl' % c))
    M = m3.Manifold(m3.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
    mm = M.simplify(EPS).to_mesh()
    s = trimesh.Trimesh(mm.vert_properties[:, :3], mm.tri_verts, process=False)
    pa, _ = trimesh.sample.sample_surface(t, 20000, seed=1); pb, _ = trimesh.sample.sample_surface(s, 20000, seed=2)
    dev = max(np.abs(ProximityQuery(s).signed_distance(pa)).max(), np.abs(ProximityQuery(t).signed_distance(pb)).max())
    assert s.is_watertight and dev < 2.5 * EPS, (c, s.is_watertight, dev)
    assert np.allclose(s.bounds, t.bounds, atol=0.01), (c, s.bounds, t.bounds)
    s.export(os.path.join(OUT, 'cradle_%s.stl' % c))
    print('cradle_%-6s %6d -> %5d triangles, max deviation %.4f mm, volume %.2f -> %.2f'
          % (c, len(t.faces), len(s.faces), dev, t.volume, s.volume))
