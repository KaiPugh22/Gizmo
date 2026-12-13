"""
Can the Z1's cutters make `back_plate_oak()` as drawn, and does it fit the milled front and the module? The same
swept-cutter test as hardware/cad/pendant/mill_check.py (whose raster, reach and places it imports), on the oak back.

    ~/.local/share/crown-cad/bin/python -I cad_check.py

README.md beside this file, "The CAD check", gives the numbers it printed.
"""
import math
import os
import runpy
import sys

import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
PENDANT = os.path.normpath(os.path.join(HERE, '..', '..', 'cad', 'pendant'))
sys.path.insert(0, PENDANT)
import mill_check as M  # noqa: E402


def load():
    old = sys.argv
    path = os.path.join(PENDANT, 'pendant.py')
    sys.argv = [path, '--oak-back']
    try:
        return runpy.run_path(path, run_name='pendant')
    finally:
        sys.argv = old


def main():
    g = load()
    tools = M.load_tools()
    problems = []
    front = g['front_shell_milled']()
    back = g['back_plate_oak']()
    from build123d import Align, Box, Pos
    lo = (Align.CENTER, Align.MIN, Align.MIN)
    board = Pos(0, g['Y_PCB_BOT'], g['Z_PCB_BACK']) * Box(g['PCB_W'], g['PCB_L'], g['PCB_T'], align=lo)
    glass = Pos(0, g['Y_GLASS_BOT'], g['Z_PCB_FRONT']) * Box(g['GLASS_W'], g['GLASS_L'], g['GLASS_T'], align=lo)
    bb = back.bounding_box()
    print('oak back: %.1f x %.1f x %.2f mm, %.2f cm3, outer face z %.2f, parting plane %.2f, standoff tops %.2f' % (
        bb.size.X, bb.size.Y, bb.size.Z, back.volume / 1000, bb.min.Z, g['Z_BACK_IN'], bb.max.Z))
    print('case with it: %.2f thick (printed back: %.2f)' % (g['Z_FRONT'] - bb.min.Z, g['Z_FRONT']))

    print('1  the parts as drawn')
    M.overlap('front x oak back', front, back, problems)
    M.overlap('oak back x board', back, board, problems)
    M.overlap('oak back x glass', back, glass, problems)

    xs, ys, zmin, zmax, hits, _ = M.raster(back)
    mat = np.isfinite(zmax)
    XX, YY = np.meshgrid(xs, ys)
    zlo, zhi = bb.min.Z, bb.max.Z

    print('2  hidden from straight above and below')
    under = mat & (hits > 2)
    spots = M.places(under, xs, ys)
    print('  nothing' if not spots else '  %d places' % len(spots))
    if spots:
        problems.append('undercut in the oak back')

    print('3  what the cutters cannot remove')
    BIG = 50.0
    edge = g['EDGE_R']
    # the chamfer is T3's: leave the outer EDGE_R band out of the flat cutters' test, test the cone's height instead
    rim = mat & ~ndi.binary_erosion(mat, iterations=int(math.ceil((edge + 0.1) / M.RES)))
    # and so are the counterbore mouths' OAK_MOUTH chamfers (review finding 7): the band round each bore, outside only
    mouth = g['OAK_MOUTH']
    for hx, hy in g['MHOLES']:
        rr = np.hypot(XX - hx, YY - hy)
        rim |= mat & (rr <= g['BOLT_HEAD_D'] / 2 + mouth + 0.1)
    for side, plan in (('inside', (20,)), ('outside', (20, 9))):
        depth = np.where(mat, (zhi - zmax) if side == 'inside' else (zmin - zlo), BIG)
        cut = np.zeros_like(depth)
        for n in plan:
            t = dict(tools[n])
            cut = np.maximum(cut, M.reach(depth, t))
        cut = np.minimum(cut, depth)
        left = (depth - cut > 0.03) & mat & ~(rim if side == 'outside' else np.zeros_like(mat))
        sp = M.places(left, xs, ys)
        print('  from the %s, %s: deepest %.2f; %s' % (side, ' + '.join('T%d %.4g' % (n, tools[n]['dia']) for n in plan),
                                                       depth[mat].max(), 'nothing left' if not sp else '%d places' % len(sp)))
        for a, xa, xb, ya, yb, m, sl in sp:
            print('     %.2f mm2 at x %.1f..%.1f y %.1f..%.1f' % (a, xa, xb, ya, yb))
        if sp:
            problems.append('cutters leave wood from the %s' % side)
    print('  edge chamfer %.2f and counterbore mouth chamfers %.2f: T3 cuts %.2f of cone' % (edge, mouth, tools[3]['flute']))
    if edge + 0.25 > tools[3]['flute']:
        problems.append('chamfer past T3')

    print('4  the module and the front against the oak back')
    pcb = (np.abs(XX) <= g['PCB_W'] / 2 + 0.3) & (YY >= g['Y_PCB_BOT'] - 0.3) & (YY <= g['Y_PCB_TOP'] + 0.3)
    hi = np.where(mat, zmax, -np.inf)
    print('  under the board, 0.3 bigger all round: highest wood z %.3f, the board\'s back at %.3f' % (
        hi[pcb].max(), g['Z_PCB_BACK']))
    if hi[pcb].max() > g['Z_PCB_BACK'] + 1e-3:
        problems.append('oak back stands into the board')
    seat = pcb & (np.abs(hi - g['Z_PCB_BACK']) < 1e-3)
    lab, n = ndi.label(seat)
    areas = ndi.sum(seat, lab, range(1, n + 1)) * M.RES * M.RES
    print('  the board sits on %d standoff tops, %s mm2 each' % (n, ', '.join('%.1f' % a for a in sorted(areas))))
    if n != 4:
        problems.append('board seats on %d standoffs' % n)
    # standoffs against the front's pocket walls, in plan, in the band they share
    fx, fy, fzmin, fzmax, _, _ = M.raster(front)
    z = (g['Z_BACK_IN'] + g['Z_PCB_BACK']) / 2
    fmat = np.isfinite(fzmax) & (fzmin <= z)
    # the two rasters share the grid's offsets (both start 4 mm out from their parts' boxes): put them on one grid
    ox = int(round((xs[0] - fx[0]) / M.RES))
    oy = int(round((ys[0] - fy[0]) / M.RES))
    bm = np.zeros_like(fmat)
    sub = (mat & (zmax >= z)) & (zmin <= z)
    bm[oy:oy + sub.shape[0], ox:ox + sub.shape[1]] = sub[:fmat.shape[0] - oy, :fmat.shape[1] - ox]
    gap = ndi.distance_transform_edt(~fmat) * M.RES
    print('  standoffs to the front\'s walls at z %.1f: %.2f mm at the closest (drawn 0.15)' % (z, gap[bm].min()))
    if gap[bm].min() < 0.1:
        problems.append('standoffs touch the front')
    # cord slot mouths: the oak back's parting face covers them
    covered = True
    for sx in (-1, 1):
        m = (np.abs(XX - sx * g['CORD_X']) <= g['CORD_D'] / 2) & (YY >= g['POCKET_Y1']) & (YY <= g['CASE_L'] - 0.2)
        covered &= bool((hi[m] >= g['Z_BACK_IN'] - 1e-3).all())
    print('  cord slot mouths closed by the parting face: %s' % ('yes' if covered else 'NO'))
    if not covered:
        problems.append('cord slots open')

    print('5  screws')
    zo = bb.min.Z
    print('  head seat z %.2f, %.2f below the outer face: an M2 cap head 2.0 tall sits %.2f under the face' % (
        g['BOLT_HEAD_H'], g['BOLT_HEAD_H'] - zo, g['BOLT_HEAD_H'] - zo - 2.0))
    print('  M2 x 6: tip at z %.2f, %.2f of thread in the post, pilot to %.2f' % (
        g['MILL_BOLT_TIP'], g['MILL_BOLT_TIP'] - g['Z_PCB_FRONT'], g['MILL_PILOT_TOP']))
    print('  oak under the head: %.2f, between the head seat and the standoff top' % (g['Z_PCB_BACK'] - g['BOLT_HEAD_H']))

    print('6  thinnest oak')
    worst = (9.0, 0, 0, 0)
    for zz in np.arange(zlo + 0.25, zhi, 0.5):
        sec = mat & (zmin <= zz) & (zmax >= zz)
        edt = ndi.distance_transform_edt(sec) * M.RES
        ridge = sec & (edt >= ndi.maximum_filter(edt, size=3) - 1e-9) & (edt > 2 * M.RES)
        if ridge.any():
            jj, ii = np.nonzero(ridge)
            k = np.argmin(edt[ridge])
            w = 2 * edt[ridge][k]
            print('  z %5.2f: thinnest %.2f mm, at (%.1f, %.1f)' % (zz, w, xs[ii[k]], ys[jj[k]]))
    print()
    if problems:
        for p in problems:
            print('FAIL', p)
        raise SystemExit(1)
    print('all clear')


if __name__ == '__main__':
    main()
