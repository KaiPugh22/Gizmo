"""
Pictures of the wing on the crown: docs/wing-*.png.   ~/.local/share/crown-cad/bin/python -I wings_render.py [quick]

The crown's parts are the master's meshes (tools/scene.py reads them; cached in docs/.scene.npz, not in git).
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tools'))
import wings as Wg  # noqa: E402
from render import render, cam, label  # noqa: E402
import scene  # noqa: E402
from mesh import triangles  # noqa: E402

DOCS = os.path.join(HERE, 'docs')
CACHE = os.path.join(DOCS, '.scene.npz')

OAK, OAK_DARK, PLA, PLA_DARK = (0.80, 0.62, 0.40), (0.66, 0.48, 0.30), (0.30, 0.30, 0.34), (0.20, 0.20, 0.23)
ALU, STEEL, BRASS = (0.82, 0.84, 0.88), (0.55, 0.56, 0.60), (0.85, 0.70, 0.35)


def master_scene():
    if os.path.exists(CACHE):
        return dict(np.load(CACHE))
    sc = scene.build()
    np.savez_compressed(CACHE, **{k: v.astype(np.float32) for k, v in sc.items()})
    return sc


def master_parts(sc, fade=1.0):
    out = []
    for k, t in sc.items():
        if k == 'headband/assembly_v4':
            c = t.mean(1)                             # the keystone is hidden in the master: the saddle replaces it
            ks = (np.abs(c[:, 0]) < 27.5) & (c[:, 1] > 94) & (c[:, 1] < 112) & (c[:, 2] > -9) & (c[:, 2] < 17.5)
            out.append((t[~ks], tuple(np.array((0.24, 0.24, 0.27)) * fade + (1 - fade))))
            continue
        if k.startswith('headband/'):
            continue                                  # in assembly_v4 already
        if 'oak' in k or 'wood' in k or 'hub_cover' in k:
            col = (0.78, 0.62, 0.44)
        elif 'aluminium' in k or 'alu' in k:
            col = (0.78, 0.80, 0.84)
        elif k.startswith('eye/Eyeball :: Iris'):
            col = (0.15, 0.25, 0.55)
        elif k.startswith('eye/Eyeball :: Pupil'):
            col = (0.05, 0.05, 0.05)
        elif k.startswith('eye/Eyeball'):
            col = (0.96, 0.96, 0.96)
        elif 'stone' in k and 'reference' in k:
            col = {'green': (0.45, 0.70, 0.45), 'yellow': (0.92, 0.75, 0.40), 'pink': (0.90, 0.55, 0.60),
                   'gray': (0.80, 0.80, 0.82)}[[c for c in ('green', 'yellow', 'pink', 'gray') if c in k][0]]
        else:
            col = (0.30, 0.30, 0.33)
        out.append((t, tuple(np.array(col) * fade + (1 - fade))))
    return out


def colour(name):
    if name.startswith(('blade', 'cam_', 'rack_plate', 'side_plate', 'pad_plate', 'mount')):
        return ALU
    if name.startswith(('follower', 'column', 'carriage_bolts', 'head_screws', 'turntable_screw', 'pivot_washer',
                         'turntable_washer', 'leaf_screws')):
        return STEEL
    if 'sleeve' in name or 'bearings' in name:
        return BRASS
    if name.startswith(('cap', 'block', 'fin_panel')):
        return OAK
    if name.endswith('servo'):
        return (0.15, 0.25, 0.60)
    if name in ('sector', 'pinion24', 'pinion16'):
        return (0.55, 0.30, 0.20)
    return PLA


def wing_tris(A, t, tol=0.08):
    out = []
    for k, v in A.crown(t).items():
        t, _ = triangles(v, tol)
        out.append((t, colour(k)))
    return out


def head_tris():
    """The head model, as a coarse mesh, for context."""
    rows = []
    zs = np.arange(-90, 125, 6.0)
    ang = np.linspace(0, 2 * np.pi, 97)
    rings = []
    for z in zs:
        g = scene.crown_scale(z + scene.BAND_Z) / scene.crown_scale(scene.BAND_Z)
        rings.append(np.stack([scene.HEAD_A * g * np.sin(ang), scene.HEAD_B * g * np.cos(ang), np.full_like(ang, z)], 1))
    for a, b in zip(rings[:-1], rings[1:]):
        for k in range(len(ang) - 1):
            rows.append([a[k], a[k + 1], b[k + 1]])
            rows.append([a[k], b[k + 1], b[k]])
    return np.array(rows)


VIEWS = {
    'front': ((0, -1, 0), (0, 0, 1), (25, 130, 0), 3.3),
    'three-quarter': ((-0.55, -0.75, -0.3), (0, 0, 1), (35, 120, -5), 3.1),
    'top': ((0, 0, -1), (0, 1, 0), (40, 110, 0), 2.8),
    'side': ((-1, 0, 0), (0, 0, 1), (0, 120, -10), 3.1),
}


def picture(A, sc, t, view, fn, title, head=True, size=(1400, 1050)):
    v, up, c, s = VIEWS[view]
    parts = master_parts(sc) + wing_tris(A, t)
    if head:
        parts.append((head_tris(), (0.86, 0.80, 0.74)))
    img = render(parts, cam(v, up), size=size, scale=s, centre=c, min_px=0.01)
    label(img, title)
    img.save(fn)
    return fn


def sequence(fns, out):
    """The four three-quarter views as one 2 x 2 picture."""
    from PIL import Image
    ims = [Image.open(f) for f in fns]
    w, h = ims[0].size
    sheet = Image.new('RGB', (2 * w, 2 * h), (255, 255, 255))
    for k, im in enumerate(ims):
        sheet.paste(im, ((k % 2) * w, (k // 2) * h))
    sheet = sheet.resize((w, h))
    sheet.save(out)
    return out


def both(A, sc):
    """Both wings: across the eye together, and spread."""
    L = Wg.LeftParts(A)
    out = []
    for t, tag in ((1.0, 'in'), (2.0, 'spread'), (0.0, 'folded')):
        tr = master_parts(sc) + wing_tris(A, t) + [(triangles(v, 0.08)[0], colour(k)) for k, v in L.crown(t).items()]
        tr.append((head_tris(), (0.86, 0.80, 0.74)))
        for view, v, up, c, sc_ in (('front', (0, -1, 0), (0, 0, 1), (0, 130, -10), 3.0),
                                    ('top', (0, 0, -1), (0, 1, 0), (0, 120, 0), 2.6)):
            img = render(tr, cam(v, up), size=(1400, 1050), scale=sc_, centre=c, min_px=0.01)
            label(img, 'both wings %s - %s view (left 21 mm in front of the right)' % (tag, view))
            fn = os.path.join(DOCS, 'both-%s-%s.png' % (tag, view))
            img.save(fn)
            out.append(fn)
    return out


def details(A, sc):
    """Close-ups: the head without its cap (folded and spread), and the base frame on the crown."""
    out = []
    for s, tag in ((12.0, 'folded'), (0.0, 'spread')):
        sw = A.swinging(s)
        tr = [(triangles(v, 0.05)[0], colour(k)) for k, v in sw.items() if k not in ('cap', 'column_nuts')]
        img = render(tr, cam((0.25, -0.2, -1), (0, 1, 0)), size=(1300, 1000), scale=6.5, centre=(-15, 5, -10))
        label(img, 'head, oak cap off, fan %s (her frame: blades pivot on the right, cassette slides up and down)' % tag)
        fn = os.path.join(DOCS, 'head-%s-cap-off.png' % tag)
        img.save(fn)
        out.append(fn)
    for t, tag, view in ((1.0, 'in', (-0.55, -0.75, -0.3)), (0.0, 'folded', (0, -1, 0))):
        parts = master_parts(sc) + wing_tris(A, t)
        img = render(parts, cam(view, (0, 0, 1)), size=(1300, 1000), scale=6.0, centre=(50, 125, -40), min_px=0.01)
        label(img, 'base frame: printed block and fin on the aluminium mount, oak cap and fin panel (%s)' % tag)
        fn = os.path.join(DOCS, 'base-frame-%s.png' % tag)
        img.save(fn)
        out.append(fn)
    return out


if __name__ == '__main__':
    quick = len(sys.argv) > 1 and sys.argv[1] == 'quick'
    A = Wg.Parts()
    sc = master_scene()
    poses = [(0.0, 'folded', 'folded at the side'), (0.5, 'spinning', 'spinning in from the side'),
             (1.0, 'in', 'spun in across the eye'), (2.0, 'spread', 'blades up and fanned over the eye')]
    for th, tag, txt in poses:
        for view in (('front', 'top') if quick else VIEWS):
            fn = os.path.join(DOCS, 'wing-%s-%s.png' % (tag, view))
            picture(A, sc, th, view, fn, '%s - %s view' % (txt, view))
            print(fn)
    if not quick:
        print(sequence([os.path.join(DOCS, 'wing-%s-three-quarter.png' % p[1]) for p in poses],
                       os.path.join(DOCS, 'wing-sequence.png')))
        print(details(A, sc))
        print(both(A, sc))
