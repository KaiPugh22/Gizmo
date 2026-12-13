"""The star chart for the LONGER plate1 covers (2026-12-09: plate1 grew to theta 40.1-83.1 for the under-eye arm
station, with a third bolt at theta 74). Runs band_stars.py, band_stars_strokes.py and band_stars_cad.py unchanged,
for plate1_R/L only, with three things set from here. Why each one is what it is:
hardware/cnc/band_plate1/README.md, "The star chart for the longer cover".

    ~/.local/share/crown-cad/bin/python -I -B graphics/engravings/band_stars_plate1_long.py probe|design|strokes|cad|all

- The scripts' paths still point at the tree before the 2026-12-06 restructure (graphics/headband, crown/cards); the
  source is read and those three paths are put right in memory. The files themselves are not changed.
- Everything they write goes to graphics/engravings/plate1_long/ (maps, JSONs, strokes, CAD checks), except the
  engraved meshes, which go where the headband expects them: hardware/cad/headband/stl/engraved/wood_plate1_{R,L}.stl
  (the old ones are copied to stl/engraved/superseded/before_plate1_long_2026-12-11/ first, with cp -n). The STEP
  copies go to plate1_long/step/, not into the headband's step/ folder.
- SPECS["plate1"] and PROUD["plate1"] are set for the longer cover (below).
"""
import os
import shutil
import sys
import types

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("PLATE1_LONG_OUT") or os.path.join(HERE, "plate1_long")   # another folder only for trials
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
HB_DIR = os.path.join(ROOT, "hardware", "cad", "headband")
ENGRAVED = os.path.join(HB_DIR, "stl", "engraved")
BACKUP = os.path.join(ENGRAVED, "superseded", "before_plate1_long_2026-12-11")
COVERS = ("plate1",)
sys.path.insert(0, HERE)

# The longer cover: the map is 21.4 mm longer at its back end (x = 0 on an _R map is the back end, the forehead end is
# on the right). The three old figures keep their places counted from the forehead end, so their windows move right by
# the growth; the new stretch at the back gets a fourth figure, and the chain runs on through the star over the new
# bolt (theta 74, the first bolt from the left). The shift is how far the old bolts (theta 62 and 48) moved on the map.
OLD_BOLT_X = {62.0: 21.302, 48.0: 45.487}      # band_stars_plate1_R.json (the old cover), layout.bolts


NEW_FIG = tuple(os.environ.get("PLATE1_NEW_FIG", "cups,4,3.0").split(","))
NEW_FIG = (NEW_FIG[0], int(NEW_FIG[1]), float(NEW_FIG[2]))     # the fourth figure, at the back end (README)


SEED = int(os.environ.get("PLATE1_SEED", "205"))   # the small stars' seed: 205, the first tried after the old 202 (203 failed) whose L map passes too (README)


def spec_long(grow):
    sh = lambda w: (w[0] + grow, w[1] + grow, w[2], w[3])
    return dict(chain=["f3", "wp0", "f1", "wp1", "f0", "wp2", "f2"],
                figs=[("wands", 7, sh((29.0, 37.0, 10.0, 19.0)), 4.2), ("swords", 4, sh((6.0, 15.0, 6.0, 18.0)), 3.2),
                      ("cups", 6, sh((50.0, 58.0, 6.0, 18.0)), 3.0), (NEW_FIG[0], NEW_FIG[1], (4.0, 17.0, 6.0, 20.0), NEW_FIG[2])],
                waypoints=[0, 1, 2], seed=SEED)


def sheet():
    """The long band unrolled, seen from outside, as the old preview drew it: plate2 R, plate1 R (new), keystone,
    plate1 L (new), plate2 L, each map as it is (white untouched, black 1.0 deep), 8 px a mm, no frame lines.
    Writes plate1_long/band_stars_long_band.png and band_stars_plate1_long_sheet.png beside this file."""
    from PIL import Image
    import numpy as np
    names = [("band_stars_plate2_R", HERE), ("band_stars_plate1_R", OUT), ("band_stars_keystone", HERE),
             ("band_stars_plate1_L", OUT), ("band_stars_plate2_L", HERE)]
    ims = []
    for stem, d in names:
        a = np.asarray(Image.open(os.path.join(d, stem + ".png"))).astype(np.float64) / 65535.0
        m = np.asarray(Image.open(os.path.join(d, stem + "_mask.png"))) > 127
        g = np.where(m, 0.25 + 0.75 * a, 1.0)                  # the flat face light grey to black; off the face white
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((round(a.shape[1] * 0.05 * 8), round(a.shape[0] * 0.05 * 8)), Image.LANCZOS)
        ims.append(im)
    pad = 12
    H = max(i.height for i in ims) + 2 * pad
    Wt = sum(i.width for i in ims) + pad * (len(ims) + 1)
    out = Image.new("L", (Wt, H), 255)
    x = pad
    for i in ims:
        out.paste(i, (x, H - pad - i.height))
        x += i.width + pad
    out.save(os.path.join(OUT, "band_stars_long_band.png"))
    big = []
    for stem in ("band_stars_plate1_R", "band_stars_plate1_L"):
        a = np.asarray(Image.open(os.path.join(OUT, stem + ".png"))).astype(np.float64) / 65535.0
        m = np.asarray(Image.open(os.path.join(OUT, stem + "_mask.png"))) > 127
        big.append(Image.fromarray((np.where(m, 0.25 + 0.75 * a, 1.0) * 255).astype(np.uint8)))
    s = Image.new("L", (max(b.width for b in big) + 2 * 40, sum(b.height for b in big) + 3 * 40), 255)
    y = 40
    for b in big:
        s.paste(b, (40, y))
        y += b.height + 40
    s.save(os.path.join(HERE, "band_stars_plate1_long_sheet.png"))
    print("wrote", os.path.join(OUT, "band_stars_long_band.png"), "and band_stars_plate1_long_sheet.png")


def load(name, path, subs):
    """Exec a script's source as module `name`, with (old, new) text replacements; refuses if any old text is missing."""
    src = open(path).read()
    for a, b in subs:
        if a not in src:
            raise SystemExit("%s: expected text not found: %r" % (path, a))
        src = src.replace(a, b)
    mod = types.ModuleType(name)
    mod.__file__ = path
    sys.modules[name] = mod
    exec(compile(src, path, "exec"), mod.__dict__)
    return mod


def band_stars():
    if "band_stars" in sys.modules:
        return sys.modules["band_stars"]
    BS = load("band_stars", os.path.join(HERE, "band_stars.py"), [
        ('os.path.join(HERE, "..", "headband", "headband.py")', 'os.path.join(HERE, "..", "..", "hardware", "cad", "headband", "headband.py")'),
        ('STL_DIR = os.path.join(HERE, "..", "headband", "stl")', 'STL_DIR = os.path.join(HERE, "..", "..", "hardware", "cad", "headband", "stl")'),
        ('os.path.join(HERE, "..", "..", "crown", "cards", "deck.json")', 'os.path.join(HERE, "..", "..", "software", "crown", "cards", "deck.json")'),
    ])
    keep = BS.covers
    BS.covers = lambda: {k: v for k, v in keep().items() if k in COVERS}
    # heads that stand proud since the cover grew: theta 48 and 74 (0.63-0.79 proud); theta 62 sits 0.16 under, but
    # keeps its old 1.5 too, so nothing moves nearer a head than on the covers already cut
    BS.PROUD["plate1"] = (48.0, 62.0, 74.0)
    return BS


def shift(BS):
    face = BS.Face("plate1_R", "wood_plate1_R", BS.covers()["plate1"][1])
    d = [cx - OLD_BOLT_X[tb] for tb, _m, cx, _cy, _r in face.holes if tb in OLD_BOLT_X]
    assert len(d) == 2 and abs(d[0] - d[1]) < 0.2, d
    return round(sum(d) / 2, 2)


def probe():
    BS = band_stars()
    for cover, (mir, bolts, t0, t1) in BS.covers().items():
        face = BS.Face(cover + "_R", "wood_" + cover + "_R", bolts)
        print(cover, "theta %.2f..%.2f" % (t0, t1), "bolts", [round(b, 2) for b in bolts])
        print("  map %.2f x %.2f mm (%d x %d px); s_ref %.3f z0 %.3f" % (face.w, face.h, face.W, face.H, face.s_ref, face.z0))
        for tb, m, cx, cy, rad in face.holes:
            print("  countersink theta %.1f at x %.2f y %.2f r %.2f" % (tb, cx, cy, rad))
        import numpy as np
        cols = np.nonzero(face.canvas.any(0))[0]
        print("  canvas x %.2f..%.2f" % (cols.min() * BS.PX, cols.max() * BS.PX))
    return face


def design():
    BS = band_stars()
    grow = shift(BS)
    BS.SPECS["plate1"] = spec_long(grow)
    print("the old bolts moved %.2f mm along the map; the old windows moved right by that" % grow)
    os.makedirs(OUT, exist_ok=True)
    sys.argv = [sys.argv[0], "--out", OUT]
    BS.preview = lambda rows, path: None          # its picture wants every cover; ours is preview() below
    BS.main()


def strokes():
    BS = band_stars()
    BS.SPECS["plate1"] = spec_long(shift(BS))
    ST = load("band_stars_strokes", os.path.join(HERE, "band_stars_strokes.py"), [])
    ST.HERE = OUT                                  # reads the maps it checks against from here
    ST.OUT = os.path.join(OUT, "band_stars_strokes.json")
    ST.main()


def cad():
    band_stars()
    os.makedirs(BACKUP, exist_ok=True)
    for side in ("R", "L"):
        src = os.path.join(ENGRAVED, "wood_plate1_%s.stl" % side)
        dst = os.path.join(BACKUP, "wood_plate1_%s.stl" % side)
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)                 # as cp -n: never over an existing backup
    CAD = load("band_stars_cad", os.path.join(HERE, "band_stars_cad.py"), [])
    CAD.HERE = OUT
    CAD.STROKES = os.path.join(OUT, "band_stars_strokes.json")
    CAD.OUT_STEP = os.path.join(OUT, "step")
    os.makedirs(CAD.OUT_STEP, exist_ok=True)
    sys.argv = [sys.argv[0], "plate1_R", "plate1_L"]
    CAD.main()


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "probe"
    {"probe": probe, "design": design, "strokes": strokes, "cad": cad, "sheet": sheet}.get(mode, lambda: None)()
    if mode == "all":
        design(); strokes(); cad(); sheet()
