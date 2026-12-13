"""Pictures of the split back. Usage: <mesh python> -I back_split_render.py   (after back_split.py)
Writes back_split/back_split.png (the overview) and back_split/wood_back_sides.png (the plate's two machining sides).
A plain z-buffer, orthographic, in the manner of the eye project's render_views.py."""
import os
import numpy as np, trimesh
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, 'back_split')
OAK, OAK_FRONT, PLA, SEAT, PLATE = (0.80, 0.60, 0.38), (0.90, 0.80, 0.62), (0.42, 0.45, 0.50), (0.95, 0.52, 0.18), (0.60, 0.72, 0.84)
try:
    FONT = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 22)
    SMALL = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 17)
except Exception:
    FONT = SMALL = None


def cam(view, up):
    v = np.array(view, float); v /= np.linalg.norm(v)
    r = np.cross(v, up); r /= np.linalg.norm(r)
    u = np.cross(r, v)
    return np.array([r, u, -v])          # rows: screen x, screen y, depth toward the camera


def render(parts, R, size=(900, 700), scale=5.0, centre=(0, 0, 0), light=(0.3, 0.5, 0.8), depth=None):
    W, H = size
    img = np.ones((H, W, 3))
    zb = np.full((H, W), -1e9)
    L = np.array(light, float); L /= np.linalg.norm(L)
    for mesh, col, off in parts:
        T = (mesh.vertices[mesh.faces] + np.array(off) - np.array(centre)) @ R.T
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        nn = np.linalg.norm(n, axis=1); ok = nn > 1e-12
        T, n = T[ok], n[ok] / nn[ok][:, None]
        sh = 0.35 + 0.65 * np.abs(n @ L)
        P = np.empty_like(T)
        P[..., 0] = W / 2 + T[..., 0] * scale; P[..., 1] = H / 2 - T[..., 1] * scale; P[..., 2] = T[..., 2]
        for t, s in zip(P, sh):
            x0, x1 = int(max(0, np.floor(t[:, 0].min()))), int(min(W - 1, np.ceil(t[:, 0].max())))
            y0, y1 = int(max(0, np.floor(t[:, 1].min()))), int(min(H - 1, np.ceil(t[:, 1].max())))
            if x1 < x0 or y1 < y0:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            a, b, c = t
            d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if abs(d) < 1e-12:
                continue
            l1 = ((b[1] - c[1]) * (X - c[0]) + (c[0] - b[0]) * (Y - c[1])) / d
            l2 = ((c[1] - a[1]) * (X - c[0]) + (a[0] - c[0]) * (Y - c[1])) / d
            l3 = 1 - l1 - l2
            m = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
            if not m.any():
                continue
            Z = l1 * a[2] + l2 * b[2] + l3 * c[2]
            sub = zb[y0:y1 + 1, x0:x1 + 1]
            upd = m & (Z > sub)
            sub[upd] = Z[upd]
            k = s if depth is None else s * np.clip(0.35 + 0.65 * (Z[upd] - depth[0]) / (depth[1] - depth[0]), 0.25, 1.0)[:, None]
            img[y0:y1 + 1, x0:x1 + 1][upd] = np.array(col) * k
    return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))


def label(im, xy, text, font=FONT):
    ImageDraw.Draw(im).text(xy, text, fill='black', font=font)


L = lambda n: trimesh.load(os.path.join(D, n))
wood, printed, seat = L('wood_back.stl'), L('printed_back.stl'), L('pitch_seat.stl')
front, plate = L('ref_master_front.stl'), L('ref_back_plate.stl')

# 1. exploded along z, seen from the side and above the split face, so the parts stand apart on screen
R1 = cam(view=(-0.30, -0.80, -0.52), up=(0, 0, 1))
A = render([(seat, SEAT, (0, 0, 22)), (wood, OAK, (0, 0, 0)), (printed, PLA, (0, 0, -30))], R1,
           size=(1000, 900), scale=4.4, centre=(18, 0, -8))
# 2. assembled, from behind: the outside the master sees, with its back plate
R2 = cam(view=(0.30, 0.45, 0.84), up=(1, 0, 0))
B = render([(wood, OAK, (0, 0, 0)), (printed, PLA, (0, 0, 0)), (seat, SEAT, (0, 0, 0)), (front, OAK_FRONT, (0, 0, 0)),
            (plate, PLATE, (0, 0, 0))], R2, size=(800, 700), scale=4.6, centre=(18, 0, -8))
# 3. a section through the middle (y = 0 half removed), so the stack and the joint show
half = lambda m: trimesh.intersections.slice_mesh_plane(m, (0, 1, 0), (0, 0.0, 0), cap=True)
R3 = cam(view=(0.0, 1.0, -0.25), up=(1, 0, 0))
C = render([(half(wood), OAK, (0, 0, 0)), (half(printed), PLA, (0, 0, 0)), (half(seat), SEAT, (0, 0, 0)),
            (half(front), OAK_FRONT, (0, 0, 0))], R3, size=(800, 600), scale=5.2, centre=(18, 0, -5))

out = Image.new('RGB', (1820, 1560), 'white')
out.paste(A, (0, 50)); out.paste(B, (1010, 50)); out.paste(C, (1010, 900))
label(out, (20, 12), 'Exploded, split face up: pitch seat (orange), wooden plate, printed back (grey)')
label(out, (1030, 12), 'Assembled, from behind, with the master\'s back plate (blue)')
label(out, (1030, 862), 'Cut at y = 0, looking across: front, plate, print')
label(out, (20, 960), 'Wood: 12.9 mm plate + 1 mm lip, flat both sides, every opening straight through.', SMALL)
label(out, (20, 985), 'Its back follows the master\'s R400 arc where the back plate seats (0.4 mm at most).', SMALL)
label(out, (20, 1010), 'Print: everything below the plate - board bay, hatch, ports - printed on its flat top face.', SMALL)
label(out, (20, 1035), 'Joint: 4 x M3 countersunk down through the plate into heat-set inserts in the print;', SMALL)
label(out, (20, 1060), 'the oak front\'s six M2.5 go into 2.1 pilots in the plate, as the master has them in the cover.', SMALL)
out.save(os.path.join(D, 'back_split.png'))

# the plate's two machining sides
Rt = cam(view=(0, 0, -1), up=(1, 0, 0))
Rb = cam(view=(0, 0, 1), up=(1, 0, 0))
T = render([(wood, OAK, (0, 0, 0))], Rt, size=(800, 640), scale=5.6, centre=(18, 0, 0), light=(0.4, 0.3, 0.85),
           depth=(-14.0, 1.0))
Bt = render([(wood, OAK, (0, 0, 0))], Rb, size=(800, 640), scale=5.6, centre=(18, 0, 0), light=(0.4, 0.3, -0.85),
            depth=(-1.0, 14.0))
o2 = Image.new('RGB', (1620, 720), 'white')
o2.paste(T, (0, 50)); o2.paste(Bt, (815, 50))
label(o2, (20, 12), 'Side 1, the split face: lip, seat slot, 6 pilots, 4 countersinks')
label(o2, (835, 12), 'Side 2, the back (page turn): arc, 4 back-plate pilots')
label(o2, (20, 690), 'Darker is deeper. Every opening goes straight through; x (up the module) is up the page.', SMALL)
o2.save(os.path.join(D, 'wood_back_sides.png'))
print('wrote back_split.png, wood_back_sides.png')
