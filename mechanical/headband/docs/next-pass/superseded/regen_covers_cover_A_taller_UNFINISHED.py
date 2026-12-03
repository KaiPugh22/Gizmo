"""Rebuild only the wooden cover STLs (stl/wood_*.stl), not the rest of main().

Imports headband.py and runs wood_cover_parts(), which is the cover part of
main(). Everything else main() writes (bands, arms, pads, v4_params.json) is
left alone. docs/next-pass.md, "Built 2026-11-29: band covers E".

    ~/.local/share/crown-cad/bin/python -I regen_covers.py            # WOOD_SHAPE as set, into ../../stl
    ~/.local/share/crown-cad/bin/python -I regen_covers.py --shape "" --out DIR
    ~/.local/share/crown-cad/bin/python -I regen_covers.py --lift 0 --out DIR   # A before the lift
"""
import argparse
import importlib.util
import os
import sys
import time

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, "..", "..", "headband.py"))
STL = os.path.normpath(os.path.join(HERE, "..", "..", "stl"))

ap = argparse.ArgumentParser()
ap.add_argument("--shape", default=None, help="override WOOD_SHAPE ('', 'E' or 'A')")
ap.add_argument("--lift", type=float, default=None, help="override WOOD_ARC_LIFT (cover A)")
ap.add_argument("--out", default=STL)
args = ap.parse_args()

sp = importlib.util.spec_from_file_location("headband", SRC)
hb = importlib.util.module_from_spec(sp)
sp.loader.exec_module(hb)
if args.shape is not None:
    hb.WOOD_SHAPE = args.shape
if args.lift is not None:
    hb.WOOD_ARC_LIFT = args.lift
from build123d import export_stl

os.makedirs(args.out, exist_ok=True)
t = time.time()
for name, solid, _on_long in hb.wood_cover_parts():
    path = os.path.join(args.out, name + ".stl")
    export_stl(solid, path)
    bb = solid.bounding_box()
    print("  %-20s %d solid, valid %s, %8.1f mm3, box %.2f x %.2f x %.2f" % (
        name, len(solid.solids()), solid.is_valid, solid.volume, bb.size.X, bb.size.Y, bb.size.Z))
print("WOOD_SHAPE %r, WOOD_ARC_LIFT %s, %.0f s, into %s" % (
    hb.WOOD_SHAPE, getattr(hb, "WOOD_ARC_LIFT", None), time.time() - t, args.out))
for nm, a, b in hb.SOFTENED:
    print("  rounds %-18s outside %s, inside %s" % (nm, a, b))
for nm, ta, lean, hd, under in hb.COVER_REPORT:
    print("  %-13s bolt at theta %5.1f: leans %3.1f deg, hole %.1f, %.2f mm under the cone" % (nm, ta, lean, hd, under))
