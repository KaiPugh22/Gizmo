"""Triangles of a build123d / OCP shape, robust to faces that will not mesh (they are skipped and counted)."""
import numpy as np
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS


def triangles(shape, tol=0.08, ang=0.3):
    s = shape.wrapped if hasattr(shape, 'wrapped') else shape
    BRepMesh_IncrementalMesh(s, tol, False, ang, True)
    out, skipped = [], 0
    ex = TopExp_Explorer(s, TopAbs_FACE)
    while ex.More():
        f = TopoDS.Face(ex.Current())
        L = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(f, L)
        if tri is None:
            skipped += 1
            ex.Next()
            continue
        T = L.Transformation()
        V = np.array([[p.X(), p.Y(), p.Z()] for p in (tri.Node(i).Transformed(T) for i in range(1, tri.NbNodes() + 1))])
        idx = np.array([tri.Triangle(i).Get() for i in range(1, tri.NbTriangles() + 1)]) - 1
        if f.Orientation() == TopAbs_REVERSED:
            idx = idx[:, ::-1]
        out.append(V[idx])
        ex.Next()
    return (np.concatenate(out) if out else np.zeros((0, 3, 3))), skipped
