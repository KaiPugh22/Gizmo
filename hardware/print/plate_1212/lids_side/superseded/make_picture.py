"""Draw lids_side.png: both lids in their print pose on the bed, support-needing faces marked. Why: README.md.

    ~/.local/share/crown-gaze-venv/bin/python -I make_picture.py        (needs pose_side.json and the two STLs)
Faces are classed from the pose in pose_side.json (back to the dome-up frame, then by sphere radius and normal)."""
import os, json, struct, numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.patches import Patch

HERE = os.path.dirname(os.path.abspath(__file__))
J = json.load(open(os.path.join(HERE, 'pose_side.json')))
THR = 25.0                      # the support threshold in settings.json
COL = {'outer': '#8fb8de', 'inner': '#d9d9d9', 'lead': '#f39c12', 'trail': '#8e44ad', 'clip': '#7f8c8d',
       'support': '#e74c3c', 'bed': '#27ae60'}


def read_stl(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[80:84])[0]
    return np.frombuffer(b, np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]), count=n, offset=84)['v'].astype(float)


def classify(V, lid):
    R = np.array(lid['R_domeup_to_print']); t = np.array(lid['translate_after_R_from_sphere_centre']); ri, ro = lid['sphere_radii']
    P = (V - t) @ R                                                   # sphere-centred, dome-up frame
    c = P.mean(1); N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-30
    r = np.linalg.norm(c, axis=1); rad = (N * c).sum(1) / r
    cls = np.full(len(V), 'clip', dtype=object)
    cls[(np.abs(r - ro) < 0.08) & (rad > 0.9)] = 'outer'; cls[(np.abs(r - ri) < 0.08) & (rad < -0.9)] = 'inner'
    edge = (r > ri - 0.05) & (r < ro + 0.05) & (np.abs(rad) < 0.05) & (np.abs(N[:, 0]) < 0.05) & (np.abs(c[:, 0]) < 22)
    cls[edge & (N[:, 1] < 0)] = 'lead'; cls[edge & (N[:, 1] > 0)] = 'trail'     # outward normals: lash edge faces -Y in the dome-up frame
    Np = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0]); Np /= np.linalg.norm(Np, axis=1)[:, None] + 1e-30
    sup = (Np[:, 2] < -np.cos(np.radians(THR))) & (V[:, :, 2].max(1) > 0.2)
    bed = V[:, :, 2].min(1) < 0.2
    return cls, sup, bed


fig = plt.figure(figsize=(16, 10.5))
for row, n in enumerate(['upper_lid', 'lower_lid']):
    lid = J['lids'][n]; V = read_stl(os.path.join(HERE, lid['stl'])); cls, sup, bed = classify(V, lid)
    fc = np.array([COL[c] for c in cls], dtype=object); fc[sup] = COL['support']; fc[bed & (V[:, :, 2].max(1) < 0.6)] = COL['bed']
    ch = lid['candidates']['a_trail_edge_down_tripod (CHOSEN)']
    for col, (elev, azim, title) in enumerate([(22, -125, 'on the bed, from the dome side'), (22, 55, 'from the hollow side'),
                                               (0, -90, 'end view, looking along the pivot axis')]):
        ax = fig.add_subplot(2, 3, row * 3 + col + 1, projection='3d', proj_type='ortho' if col == 2 else 'persp')
        pc = Poly3DCollection(V, facecolors=list(fc), edgecolors='none', linewidths=0); ax.add_collection3d(pc)
        for m, cc in ((sup, COL['support']), (bed & (V[:, :, 2].max(1) < 0.6), COL['bed'])):   # drawn again, outlined, so they show
            ax.add_collection3d(Poly3DCollection(V[m], facecolors=cc, edgecolors=cc, linewidths=1.2))
        mx = V.reshape(-1, 3).max(0); pad = 6
        xx, yy = np.meshgrid([-pad, mx[0] + pad], [-pad, mx[1] + pad])
        ax.plot_surface(xx, yy, np.zeros_like(xx), color='#f4ecd8', alpha=0.5, zorder=-1)
        ax.set_xlim(-pad, mx[0] + pad); ax.set_ylim(-pad, mx[1] + pad); ax.set_zlim(0, mx[2] + 2)
        ax.set_box_aspect((mx[0] + 2 * pad, mx[1] + 2 * pad, mx[2] + 2)); ax.view_init(elev=elev, azim=azim)
        ax.set_xlabel('X'); ax.set_ylabel('Y (pivot axis)'); ax.set_zlabel('Z')
        if col == 2: ax.set_yticks([]); ax.set_ylabel('')
        ax.set_title('%s - %s' % (n.replace('_', ' '), title), fontsize=10)
    fig.text(0.01, 0.535 - row * 0.475,
             '%s: turned %.1f deg about the pivot axis from the dome-up pose; trailing edge %.1f deg below level, lash edge %.1f deg up (top of the print).\n'
             'Stands on 3 spots (green): both ear clips and the middle of the trailing edge. %.1f mm tall, CoM %.1f mm inside the footprint. '
             'Red = down-facing faces flatter than %g deg: support lands on the trailing edge and the clip undersides only\n'
             '(the red inside the clip rings is the bore roof: the plate cannot reach it, it prints as a small arch).'
             % (n.replace('_', ' '), lid['rotation_about_pivot_deg'], -ch['trail_edge_elevation_deg'], ch['lash_edge_elevation_deg'],
                ch['height_mm'], ch['com_inside_footprint_by_mm'], THR), fontsize=9.5, va='top')
fig.legend(handles=[Patch(color=COL[k], label=l) for k, l in [('outer', 'outer dome face (shows)'), ('lead', 'lash edge (shows)'),
                    ('inner', 'inner face (hidden)'), ('trail', 'trailing edge (hidden)'), ('clip', 'ear clips / sleeve / crank'),
                    ('support', 'needs support'), ('bed', 'on the bed (first layer)')]], loc='lower center', ncol=7, fontsize=9)
plt.subplots_adjust(left=0.0, right=1.0, top=0.97, bottom=0.1, hspace=0.3, wspace=0.0)
fig.savefig(os.path.join(HERE, 'lids_side.png'), dpi=110)
print('wrote lids_side.png')
