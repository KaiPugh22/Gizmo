"""Pictures of the split eye back. Usage: <mesh python> -I eye_back_split_render.py   (after eye_back_split.py)
Writes ../eye_back_split/eye-back-split.png, eye-back-wood-sides.png, eye-back-cup-sides.png, eye-backplate-alu.png.
A plain z-buffer, orthographic, in the manner of the eye project's render_views.py."""
import json
import os
import numpy as np, trimesh
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.normpath(os.path.join(HERE, '..', 'eye_back_split'))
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
wood, cup, seat, board = L('eye_back_wood.stl'), L('eye_back_cup.stl'), L('eye_pitch_seat.stl'), L('eye_board_ref.stl')
front, plate = L('ref_master_front.stl'), L('eye_backplate_alu.stl')     # eye_backplate_alu.py
BOARD = (0.20, 0.55, 0.30)
rep = json.load(open(os.path.join(D, 'eye_back_split.json')))['report']

# 1. exploded along z: seat, plate, board, cup
R1 = cam(view=(-0.30, -0.80, -0.52), up=(0, 0, 1))
A = render([(seat, SEAT, (0, 0, 24)), (wood, OAK, (0, 0, 0)), (board, BOARD, (0, 0, -14)), (cup, OAK, (0, 0, -34))], R1,
           size=(1000, 980), scale=4.0, centre=(18, 0, -14))
# 2. the cup from above, board out: the room, the posts, the nut pockets, the rim grooves, the USB window
Rc = cam(view=(-0.25, -0.35, -0.90), up=(1, 0, 0))
C = render([(cup, OAK, (0, 0, 0))], Rc, size=(800, 640), scale=5.6, centre=(30, 0, -22), depth=(-34, -14))
# 3. assembled from behind, with the flat back plate
R2 = cam(view=(0.30, 0.45, 0.84), up=(1, 0, 0))
Bv = render([(wood, OAK, (0, 0, 0)), (cup, (0.70, 0.52, 0.32), (0, 0, 0)), (seat, SEAT, (0, 0, 0)), (front, OAK_FRONT, (0, 0, 0)),
             (plate, PLATE, (0, 0, 0))], R2, size=(800, 640), scale=4.4, centre=(18, 0, -8))
# 4. cut at y = 0
half = lambda m: trimesh.intersections.slice_mesh_plane(m, (0, 1, 0), (0, 0.0, 0), cap=True)
R3 = cam(view=(0.0, 1.0, -0.25), up=(1, 0, 0))
S3 = render([(half(wood), OAK, (0, 0, 0)), (half(cup), (0.70, 0.52, 0.32), (0, 0, 0)), (half(board), BOARD, (0, 0, 0)),
             (half(front), OAK_FRONT, (0, 0, 0))], R3, size=(800, 560), scale=5.0, centre=(18, 0, -6))

out = Image.new('RGB', (1830, 1960), 'white')
out.paste(A, (0, 50)); out.paste(C, (1020, 50)); out.paste(Bv, (1020, 730)); out.paste(S3, (1020, 1400))
label(out, (20, 12), 'Exploded: pitch seat (orange), oak plate, BC-EYE board (green), oak cup')
label(out, (1040, 12), 'The oak cup from above, board out: posts, pillars, nut pockets, USB notch')
label(out, (1040, 692), "Assembled from behind, with the flat back plate (blue)")
label(out, (1040, 1362), 'Cut at y = 0: oak front, plate, board, cup')
b = rep['board']
lines = ['Oak plate 15 mm + 1 mm lip: the motors sit on 2.5 mm of oak (pockets to -12.5).',
         'A slot at each motor\'s far end; four channels down the thick sides drop into the room by the board.',
         'The cup is the plate\'s full outline at full depth, foot to top end: one face on the back.',
         'Board flat on 3 posts from the lid, parts up, %.1f mm over it for parts.' % b['parts_room'],
         'Fishing eye on a level land across the back, blended into the slope (no pad): holes 42.5 apart, nuts inside.',
         'Cup in oak too: walls and lid 2.5, every opening from the rim or the back, no undercut.',
         'Plate to cup: 4 x M3 countersunk x 20 into pilots in oak pillars. Oak front: as cut, untouched.']
for i, t in enumerate(lines):
    label(out, (20, 1060 + 26 * i), t, SMALL)
out.save(os.path.join(D, 'eye-back-split.png'))

# the plate's two machining sides
Rt = cam(view=(0, 0, -1), up=(1, 0, 0))
Rb = cam(view=(0, 0, 1), up=(1, 0, 0))
T = render([(wood, OAK, (0, 0, 0))], Rt, size=(800, 640), scale=5.6, centre=(18, 0, 0), light=(0.4, 0.3, 0.85),
           depth=(-16.5, 1.0))
Bt = render([(wood, OAK, (0, 0, 0))], Rb, size=(800, 640), scale=5.6, centre=(18, 0, 0), light=(0.4, 0.3, -0.85),
            depth=(-1.0, 16.5))
o2 = Image.new('RGB', (1620, 720), 'white')
o2.paste(T, (0, 50)); o2.paste(Bt, (815, 50))
label(o2, (20, 12), 'Side 1, the split face: pockets, slots, side channels, countersinks')
label(o2, (835, 12), 'Side 2, the back (page turn): flat at -15, faced flat under the ring')
label(o2, (20, 690), 'Darker is deeper. x (up the module) is up the page.', SMALL)
o2.save(os.path.join(D, 'eye-back-wood-sides.png'))
print('wrote eye-back-split.png, eye-back-wood-sides.png')

# the cup's two machining sides
Tc = render([(cup, OAK, (0, 0, 0))], Rt, size=(800, 640), scale=5.6, centre=(30, 0, -22), light=(0.4, 0.3, 0.85),
            depth=(-11.0, 7.0))        # depth is measured from the centre: z -33..-15 here
Bc = render([(cup, OAK, (0, 0, 0))], Rb, size=(800, 640), scale=5.6, centre=(30, 0, -22), light=(0.4, 0.3, -0.85),
            depth=(-7.0, 11.0))
o3 = Image.new('RGB', (1620, 720), 'white')
o3.paste(Tc, (0, 50)); o3.paste(Bc, (815, 50))
label(o3, (20, 12), 'Cup side 1, the rim: room, posts, pillars, nut pockets, USB notch')
label(o3, (835, 12), 'Cup side 2, the back (page turn): one face, the fishing eye\'s level land')
label(o3, (20, 690), 'Darker is deeper. x (up the module) is up the page.', SMALL)
o3.save(os.path.join(D, 'eye-back-cup-sides.png'))
print('wrote eye-back-cup-sides.png')

# the flat back plate (eye_backplate_alu.py): its two faces and an oblique, the master's arc-seated one beside it
master_plate = L('ref_back_plate.stl')
cz = -14.39
Fv = render([(plate, PLATE, (0, 0, 0))], Rt, size=(820, 300), scale=8.0, centre=(-20.75, 0, cz), light=(0.4, 0.3, 0.85),
            depth=(-1.6, 1.6))
Rv = render([(plate, PLATE, (0, 0, 0))], cam(view=(0, 0, 1), up=(-1, 0, 0)), size=(820, 300), scale=8.0,
            centre=(-20.75, 0, cz), light=(0.4, 0.3, -0.85), depth=(-1.6, 1.6))
Ro = cam(view=(-0.45, -0.35, -0.82), up=(1, 0, 0))
Ov = render([(plate, PLATE, (0, 0, 0)), (master_plate, (0.75, 0.75, 0.75), (0, 0, -9))], Ro, size=(820, 520),
            scale=6.5, centre=(-20.75, 0, cz - 4))
o4 = Image.new('RGB', (1660, 940), 'white')
o4.paste(Fv, (0, 50)); o4.paste(Rv, (0, 420)); o4.paste(Ov, (830, 50))
label(o4, (20, 12), 'Front (toward the eye): flat; the window 1.5 deep; each ear a 1.7 deg plane under its hub cover')
label(o4, (20, 382), 'Back (on the saddle), flipped: through cuts, the relief strip 1.5 deep, 4 countersinks')
label(o4, (850, 590), "Blue: the flat plate. Grey, behind it: the master's, on the 400 mm arc", SMALL)
lines = ['3.0 mm 6061 sheet as it comes, or printed: one design for both.',
         'Every hole 3.4 (the 3.175 bit bores it), every inside corner R 1.65.',
         'Front: the window pocket, and each ear one shallow ramp pass (3D parallel).',
         'Back: outline, window and holes through, the strip over pod_bias\'s rib, countersinks (T3).',
         'The oak plate is faced flat under the ring to sit on it.']
for i, t in enumerate(lines):
    label(o4, (850, 640 + 26 * i), t, SMALL)
label(o4, (20, 900), 'Darker is deeper. x (up the module) is up the page on the front, down it on the back.', SMALL)
o4.save(os.path.join(D, 'eye-backplate-alu.png'))
print('wrote eye-backplate-alu.png')
