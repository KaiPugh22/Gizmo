"""
How thick the oak back's slab has to be: a press on the middle of the plate, the plate resting on the front shell's
rim all round (simply supported over the pocket, 38.7 x 101.4), the grain along the pendant. Navier's double sine
series for an orthotropic plate. README.md beside this file, "How thick, and why", uses these numbers.

    ~/.local/share/crown-cad/bin/python -I plate_strength.py
"""
import numpy as np

A, B = 38.7, 101.4          # pocket, x across, y along: the plate spans it, resting on the rim


def press(t, EL, ET, GLT, nLT, P=20.0, pad=10.0, iso=False):
    """Stress across x and along y at the middle of the bottom face, and the deflection, under P newtons on a pad."""
    if iso:
        E, nu = EL, nLT
        Q11 = Q22 = E / (1 - nu * nu)
        Q12, Q66 = nu * Q11, E / (2 * (1 + nu))
    else:
        nTL = nLT * ET / EL
        den = 1 - nLT * nTL
        Q11, Q22, Q12, Q66 = ET / den, EL / den, nLT * ET / den, GLT
    D11, D22, D12, D66 = [q * t ** 3 / 12 for q in (Q11, Q22, Q12, Q66)]
    H = D12 + 2 * D66
    x0, y0, q = A / 2, B / 2, P / (pad * pad)
    m, n = np.meshgrid(np.arange(1, 400, 2), np.arange(1, 400, 2), indexing='ij')
    am, bn = m * np.pi / A, n * np.pi / B
    qmn = 16 * q / (np.pi ** 2 * m * n) * np.sin(am * x0) * np.sin(bn * y0) * np.sin(am * pad / 2) * np.sin(bn * pad / 2)
    W = qmn / (D11 * am ** 4 + 2 * H * am ** 2 * bn ** 2 + D22 * bn ** 4)
    s = np.sin(am * x0) * np.sin(bn * y0)
    kx, ky = (W * am ** 2 * s).sum(), (W * bn ** 2 * s).sum()
    return t / 2 * (Q11 * kx + Q12 * ky), t / 2 * (Q12 * kx + Q22 * ky), (W * s).sum()


def main():
    # white oak at 12%, Wood Handbook (FPL-GTR-282) tables 5-1 and 5-3a: E_L 12.3 GPa, E_T/E_L 0.072,
    # G_LT/E_L 0.059, nu_LT 0.428; tension across the grain 5.5 MPa, modulus of rupture along it 105 MPa
    EL = 12300.0
    ET, GLT, nLT, across = 0.072 * EL, 0.059 * EL, 0.428, 5.5
    print('oak, flat sawn, grain along the pendant; 20 N on a 10 mm pad in the middle')
    for t in (1.5, 2.0, 2.5, 3.0):
        sx, sy, w = press(t, EL, ET, GLT, nLT)
        print('  %.1f thick: %.1f MPa across the grain, %.1f along it, %.2f mm deflection; cracks along the grain at '
              'about %.0f N' % (t, sx, sy, w, 20 * across / sx))
    sx, sy, w = press(1.5, 3500.0, 0, 0, 0.35, iso=True)
    print('printed PLA, 1.5 thick: %.1f MPa (printed PLA breaks at about 40-50), %.2f mm; about %.0f N' % (sx, w, 20 * 45 / sx))


if __name__ == '__main__':
    main()
