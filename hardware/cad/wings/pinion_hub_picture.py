"""docs/pinion-hub-2026-12-13.png: the swing pinion's section through its axis, old hub against new, with the leaf's
12.4 window, the base plate and the servo's bump and spline (README "Swing pinion hub"). Reads
docs/.pinion_hub_section.json (tools/pinion_hub_section.py).
    ~/.local/share/crown-gaze-venv/bin/python -I pinion_hub_picture.py
"""
import json, os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, 'docs', '.pinion_hub_section.json')))
STYLE = {'leaf': ('#c9ccd3', 'leaf (6061, 3.6)'), 'base plate': ('#a9adb6', 'base plate'),
         'swing servo': ('#3c5a99', 'MG90S bump + spline'), 'leaf screws': ('#77797f', 'leaf screw')}
fig, axs = plt.subplots(1, 2, figsize=(12, 5.2), sharey=True)
for ax, which, title in ((axs[0], 'pinion (old)', 'before: hub r 3.2, 0.7 of wall past the spline grooves'),
                         (axs[1], 'pinion (new)', 'now: hub r 5.3, 2.8 of wall, R 0.5 fillet into the gear')):
    for k, (col, lab) in STYLE.items():
        for i, p in enumerate(D[k]):
            ax.add_patch(Polygon(p, closed=True, fc=col, ec='#444', lw=0.5, label=lab if i == 0 else None))
    for i, p in enumerate(D[which]):
        ax.add_patch(Polygon(p, closed=True, fc='#b5653f', ec='#5a2a14', lw=0.8, alpha=0.95,
                             label='PLA pinion (25T)' if i == 0 else None))
    ax.set_xlim(-15, 15); ax.set_ylim(-9, 5); ax.set_aspect('equal'); ax.set_title(title, fontsize=10)
    ax.set_xlabel('mm from the spline axis'); ax.grid(lw=0.3, alpha=0.4)
axs[0].set_ylabel('mm along the spline (gear face at 3)')
h = D['hub']
axs[1].annotate('0.9 to the window wall\n0.57 to its top edge\n0.5 over the bump', xy=(h['r'] + 0.2, -3.0),
                xytext=(7.5, -7.6), fontsize=8, arrowprops=dict(arrowstyle='->', lw=0.6))
axs[0].legend(loc='upper left', fontsize=7, framealpha=0.9)
fig.suptitle('Swing pinion, section through the spline: the hub grown into the leaf\'s 12.4 window (2026-12-13)', fontsize=11)
fig.tight_layout()
out = os.path.join(HERE, 'docs', 'pinion-hub-2026-12-13.png')
fig.savefig(out, dpi=130)
print(out)
