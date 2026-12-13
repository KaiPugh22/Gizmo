"""Lighten the long band (565k triangles) for the A1, the way ../crown_bits_1209/lighten_cradles.py does the cradles.
Why: memory/skill "A1 hangs on heavy meshes". Writes build/parts/band_v3_long.stl in the band's own pose (on edge)."""
import os, numpy as np, trimesh, manifold3d as m3
from trimesh.proximity import ProximityQuery
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '../../cad/headband/stl/band_v3_long.stl')
EPS = 0.01           # 0.005 left 117k triangles; the slicer resolves 0.012
t = trimesh.load(SRC)
M = m3.Manifold(m3.Mesh(vert_properties=np.asarray(t.vertices, np.float32), tri_verts=np.asarray(t.faces, np.uint32)))
mm = M.simplify(EPS).to_mesh()
s = trimesh.Trimesh(mm.vert_properties[:, :3], mm.tri_verts, process=False)
pa, _ = trimesh.sample.sample_surface(t, 20000, seed=1); pb, _ = trimesh.sample.sample_surface(s, 20000, seed=2)
dev = max(np.abs(ProximityQuery(s).signed_distance(pa)).max(), np.abs(ProximityQuery(t).signed_distance(pb)).max())
assert s.is_watertight and dev < 2.5 * EPS, (s.is_watertight, dev)
assert np.allclose(s.bounds, t.bounds, atol=0.01), (s.bounds, t.bounds)
s.export(os.path.join(HERE, 'build/parts/band_v3_long.stl'))
print('band %d -> %d triangles, max deviation %.4f mm, volume %.2f -> %.2f, extents %s'
      % (len(t.faces), len(s.faces), dev, t.volume, s.volume, s.extents.round(2)))
