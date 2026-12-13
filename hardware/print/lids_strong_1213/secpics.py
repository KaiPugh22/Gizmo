"""Section outlines (old and new) through each clip, for the pictures: -> secpics.npz"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, sections as S, lidgeo as g
from build123d import import_step
CUTS = {  # clip: lid, x range, slot phi, [psi...]
 'upper -x ear': ('upper', -26.6, -22.5, -103.0, [100, 146, -100, -126, -146, 180]),
 'upper +x ear': ('upper', 22.5, 27.0, -103.0, [100, 146, -100, -126, -146, 180]),
 'lower -x clip': ('lower', -26.7, -22.3, 111.0, [100, 154, -100, -154, 180]),
 'lower +x clip': ('lower', 22.3, 36.2, 111.0, [100, 154, -100, -154, 180]),
}
def main(new_up, new_lo):
    out = {}
    news = {'upper': import_step(new_up).solids()[0], 'lower': import_step(new_lo).solids()[0]}
    olds = {'upper': g.v66('upper'), 'lower': g.v66('lower')}
    for c, (lid, xa, xb, phi, psis) in CUTS.items():
        for psi in psis:
            for tag, sol in (('v66', olds[lid]), ('new', news[lid])):
                tr = S.section(sol, phi + psi, xa, xb, rcut=14.0)
                p = S.props(tr)
                out['%s|%d|%s' % (c, psi, tag)] = np.array(tr) if tr else np.zeros((0, 3, 2))
                out['%s|%d|%s|A' % (c, psi, tag)] = np.array([p['A'] if p else 0.0])
    np.savez_compressed(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build', 'secpics.npz'), **out)
if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
