"""Hoop sections and snap strain, v66 against a new lid (sections.py)."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, sections as S, lidgeo as g
CL = {  # clip: lid, x range of the section, slot phi, band, bore r, half slot
 'upper -x ear': ('upper', -26.4, -22.7, -103.0, (43, 111), 3.85, 3.25),
 'upper +x ear': ('upper', 22.7, 26.8, -103.0, (43, 111), 3.85, 3.25),
 'lower -x clip': ('lower', -26.5, -22.5, 111.0, (-95, -43), 2.55, 1.95),
 'lower +x clip': ('lower', 22.5, 35.8, 111.0, (-95, -43), 2.55, 1.95),
}
def evaluate(lid_solid, clip, step=3.0):
    lid, xa, xb, phi, band, rt, hw = CL[clip]
    sw = S.sweep(lid_solid, phi, xa, xb, step=step)
    import math
    pfull = math.degrees(math.asin(hw / rt))
    full = [(psi, p['A']) for psi, th, p in sw if p and abs(psi) >= pfull]
    arms = [(psi, a) for psi, a in full if abs(psi) < (180 - (band[1] - band[0]) / 2)]
    res = dict(min_full_section=min(a for _, a in full), min_arm_section=min(a for _, a in arms),
               min_arm_psi=min(arms, key=lambda t: t[1])[0], back=[a for psi, a in full if abs(psi) == 180][0])
    for case in ('free', 'rigid'):
        r = S.snap_strain(sw, band, phi, rt, case=case, half_w=hw)
        res['strain_' + case] = max(v['max_strain'] for v in r.values())
        res['strain_%s_at' % case] = [round(v['at_psi']) for v in r.values()]
    res['profile'] = [(float(psi), round(p['A'], 2) if p else 0.0) for psi, th, p in sw]
    return res
if __name__ == '__main__':
    import strong_lids as D
    out = {}
    for lid in sys.argv[1:]:
        L = g.v66(lid)
        from build123d import import_stl
        _, N, _ = D.build(lid)
        for c in CL:
            if CL[c][0] != lid: continue
            a, b = evaluate(L, c), evaluate(N, c)
            out[c] = dict(v66=a, new=b)
            print('%-14s min arm section %.2f -> %.2f (x%.2f)  min full %.2f -> %.2f  back %.2f -> %.2f   snap strain free %.2f%% -> %.2f%%, rigid band %.2f%% -> %.2f%%' % (
                c, a['min_arm_section'], b['min_arm_section'], b['min_arm_section'] / a['min_arm_section'], a['min_full_section'], b['min_full_section'], a['back'], b['back'],
                100 * a['strain_free'], 100 * b['strain_free'], 100 * a['strain_rigid'], 100 * b['strain_rigid']), flush=True)
            print('     new profile', ' '.join('%d:%.1f' % (p, v) for p, v in b['profile'] if p % 9 == 0))
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'snap_and_sections.json'), 'w'), indent=1)
