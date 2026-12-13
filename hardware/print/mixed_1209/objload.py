"""Plain OBJ reader (v and f lines only; materials and textures ignored)."""
import numpy as np, trimesh
def load_obj(path):
    V, F = [], []
    with open(path) as fh:
        for line in fh:
            if line.startswith('v '):
                V.append([float(t) for t in line.split()[1:4]])
            elif line.startswith('f '):
                idx = []
                for t in line.split()[1:]:
                    i = int(t.split('/')[0]); idx.append(i - 1 if i > 0 else len(V) + i)
                for k in range(1, len(idx) - 1):
                    F.append([idx[0], idx[k], idx[k + 1]])
    m = trimesh.Trimesh(np.array(V), np.array(F), process=True)
    m.merge_vertices(); trimesh.repair.fix_normals(m)
    return m
