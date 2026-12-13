"""How far each clip's hoop runs across the print layers, per print pose.  The hoop direction at lid angle theta is
the tangent (0, cos theta, -sin theta) in the eye frame; across the layers = its angle to the bed plane."""
import json, numpy as np
POSE_DOMEUP = {'upper': np.array([[1, 0, 0], [0, 0.121869, -0.992546], [0, 0.992546, 0.121869]]),
               'lower': np.array([[-1, 0, 0], [0, -0.156434, -0.987688], [0, -0.987688, 0.156434]])}
side = json.load(open('/Users/kai/Documents/SideProjects/Gizmo/hardware/print/plate_1212/lids_side/pose_side.json'))['lids']
POSE_SIDE = {q: np.array(side['%s_lid' % q]['R_domeup_to_print']) @ POSE_DOMEUP[q] for q in ('upper', 'lower')}
POSE_AXISV = {q: np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0.]]) for q in ('upper', 'lower')}     # pivot axis straight up
def tilt(alpha):   # pivot axis tilted alpha from vertical, the tilt about the print y axis
    a = np.radians(alpha); Ry = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    return {q: Ry @ POSE_AXISV[q] for q in ('upper', 'lower')}
SPOTS = {  # clip: (lid, [(label, theta)])
 'upper': [('leading arm root (psi +146)', 43.0), ('mid leading arm (psi +100)', -3.0), ('trailing arm root (psi -146, the teardrop-thinned spot)', 111.0),
           ('mid trailing arm (psi -100)', 157.0), ('back (psi 180)', 77.0)],
 'lower': [('arm root, band side A (psi +154)', -95.0), ('mid arm A (psi +100)', -149.0), ('arm root, band side B (psi -154)', -43.0),
           ('mid arm B (psi -100)', 11.0), ('back (psi 180)', -69.0)],
}
def across(R, th):
    t = np.radians(th); tan = np.array([0.0, np.cos(t), -np.sin(t)])
    v = R @ tan; return float(np.degrees(np.arcsin(min(1.0, abs(v[2])))))
if __name__ == '__main__':
    poses = [('dome up (lids_1210)', POSE_DOMEUP), ('on its side (plate_1212, lid_lower_1213)', POSE_SIDE), ('pivot axis vertical', POSE_AXISV),
             ('pivot axis 30 deg off vertical', tilt(30))]
    out = {}
    for q in ('upper', 'lower'):
        for lab, th in SPOTS[q]:
            row = {pn: round(across(P[q], th), 0) for pn, P in poses}
            out['%s lid: %s' % (q, lab)] = row
            print('%-62s %s' % ('%s lid: %s' % (q, lab), '  '.join('%s %3.0f' % (pn[:12], v) for pn, v in row.items())))
        allth = np.arange(0, 360, 2.0)
        for pn, P in poses:
            print('   %s lid, %-45s worst anywhere on the hoop: %.0f deg' % (q, pn, max(across(P[q], t) for t in allth)))
    import os; json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'layers.json'), 'w'), indent=1)
