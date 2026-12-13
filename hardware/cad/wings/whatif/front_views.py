"""Front views, both wings, folded / across the eye / spread, for WINGS_OUT = 0 and the amount given (one process each)."""
import os, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); PY = os.path.expanduser('~/.local/share/crown-cad/bin/python')
AMT = sys.argv[1] if len(sys.argv) > 1 else '8'
CODE = r'''
import os, sys
sys.path.insert(0, %r); sys.path.insert(0, os.path.join(%r, 'tools'))
import wings as Wg, wings_render as R
from render import render, cam, label
A = Wg.Parts(); L = Wg.LeftParts(A); sc = R.master_scene()
from mesh import triangles
for t, tag in ((0.0, 'folded'), (1.0, 'in'), (2.0, 'spread')):
    parts = R.master_parts(sc) + R.wing_tris(A, t) + [(triangles(v, 0.08)[0], R.colour(k)) for k, v in L.crown(t).items()]
    parts.append((R.head_tris(), (0.86, 0.80, 0.74)))
    img = render(parts, cam((0, -1, 0), (0, 0, 1)), size=(900, 620), scale=2.6, centre=(0, 130, 0), min_px=0.01)
    label(img, '%%s, every wing part %%s mm out' %% (tag, os.environ.get('WINGS_OUT', '0')))
    img.save(sys.argv[1] + '_%%s.png' %% tag)
''' % (os.path.join(H, '..'), os.path.join(H, '..'))
for d in ('0', AMT):
    subprocess.run([PY, '-I', '-c', CODE, os.path.join(H, 'front_out%s' % d)], check=True, env=dict(os.environ, WINGS_OUT=d))
from PIL import Image
big = Image.new('RGB', (1800, 1860), 'white')
for r, tag in enumerate(('folded', 'in', 'spread')):
    for c, d in enumerate(('0', AMT)):
        big.paste(Image.open(os.path.join(H, 'front_out%s_%s.png' % (d, tag))), (c * 900, r * 620))
fn = os.path.join(H, '..', 'docs', 'wing-front-out%s.png' % AMT); big.save(fn); print(fn)
