#!/usr/bin/env python3
"""BC-EYE: turn the fit column of parts.csv into KiCad's flags, so the exports are right.

    KiCad's python3 step_dnp.py BOARD.kicad_pcb PARTS.csv [--out OTHER.kicad_pcb] [--dry-run]
                                [--no-backup]

The same mapping as import_to_kicad.py, which is what the README documents:

    fit       DNP flag   out of the position file   out of the BOM
    JLC          -                  -                     -
    CONSIGN      -                  -                     -
    DNP         yes                yes                    -
    HAND         -                 yes                   yes
    PCB          -                 yes                   yes

A board imported with KiCad's own File > Import > Netlist has none of these, because that route
ignores the Fit field. A DNP part stays in the BOM on purpose: the BOM shows it as not fitted.

Touches only those three flags. It refuses, writing nothing, if a footprint has no row in
PARTS.csv or a row has a fit it does not know, any path under the owner's PCB folder and a board
open in KiCad unless KICAD_LIVE_EDIT=1, as apply_moves.py does. A Fit field on the board that
disagrees with PARTS.csv is reported and PARTS.csv wins. Overwriting a board keeps a copy beside
it as <name>.before-dnp-<time>.kicad_pcb, unless --no-backup. A second run changes nothing and
writes nothing. Exit code 0, or 2 if refused, and then the board file is untouched.
"""
import argparse, csv, os, shutil, sys, tempfile, time
import pcbnew

LIVE_DIR = '/Users/kai/Documents/SideProjects/Gizmo/PCB/'   # compared as text, never opened
KNOWN = ('JLC', 'CONSIGN', 'DNP', 'HAND', 'PCB')
keep = []


def hold(x):
    keep.append(x)
    return x


def fits(path):
    with open(path, newline='') as fh:
        rows = csv.DictReader(line for line in fh if not line.startswith('#'))
        return {r['ref'].strip(): r['fit'].strip() for r in rows if r.get('ref')}


def flags(fit):
    """(DNP, out of the position file, out of the BOM)"""
    off = fit in ('HAND', 'PCB')
    return fit == 'DNP', off or fit == 'DNP', off


def have(f):
    return f.IsDNP(), f.IsExcludedFromPosFiles(), f.IsExcludedFromBOM()


def everything_else(board):
    rows = []
    for f in map(hold, board.GetFootprints()):
        p = f.GetPosition()
        rows.append(('fp', f.GetReference(), p.x, p.y, round(f.GetOrientationDegrees(), 3),
                     f.GetLayer(), f.GetValue(), len(f.GraphicalItems())))
        for q in map(hold, f.Pads()):
            c = q.GetPosition()
            rows.append(('pad', f.GetReference(), q.GetNumber(), c.x, c.y, q.GetNetname()))
    for t in map(hold, board.GetTracks()):
        s, e = t.GetStart(), t.GetEnd()
        rows.append(('trk', t.GetClass(), s.x, s.y, e.x, e.y, t.GetLayer(), t.GetNetname()))
    rows.append(('drawings', len(board.GetDrawings())))
    return sorted(rows, key=repr)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('board')
    ap.add_argument('parts')
    ap.add_argument('--out', help='write here instead of over BOARD')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--no-backup', action='store_true')
    a = ap.parse_args()

    path = os.path.abspath(a.board)
    target = os.path.abspath(a.out) if a.out else path
    live = os.environ.get('KICAD_LIVE_EDIT') == '1'
    for p in (path, target):
        if (p.startswith(LIVE_DIR) or os.path.realpath(p).startswith(LIVE_DIR)) and not live:
            print('REFUSED: that is the live project folder. Copy the board out, or use kicad_live.py run')
            return 2
    if not path.endswith('.kicad_pcb') or not os.path.isfile(path):
        print('REFUSED: no such board: ' + path)
        return 2
    lock = os.path.join(os.path.dirname(target), '~' + os.path.basename(target) + '.lck')
    if os.path.exists(lock) and not live:
        print('REFUSED: %s is open in KiCad (lock file present)' % os.path.basename(target))
        return 2

    want = fits(a.parts)
    tmp = tempfile.mkdtemp(prefix='dnp.')
    work = os.path.join(tmp, os.path.basename(path))
    shutil.copyfile(path, work)
    for ext in ('.kicad_pro', '.kicad_dru'):
        side = path[:-len('.kicad_pcb')] + ext
        if os.path.isfile(side):
            shutil.copyfile(side, os.path.join(tmp, os.path.basename(side)))
    board = hold(pcbnew.LoadBoard(work))
    before = everything_else(board)

    fps = list(map(hold, board.GetFootprints()))
    missing = sorted(f.GetReference() for f in fps if f.GetReference() not in want)
    unknown = sorted(r for r, v in want.items() if v not in KNOWN)
    if missing or unknown:
        print('REFUSED: footprints not in %s: %s; fit not known: %s' % (a.parts, missing, unknown))
        return 2

    changed, counts, odd = [], {}, []
    for f in sorted(fps, key=lambda x: x.GetReference()):
        r = f.GetReference()
        fit = want[r]
        counts[fit] = counts.get(fit, 0) + 1
        if f.HasField('Fit') and f.GetFieldText('Fit') != fit:
            odd.append('%s: board Fit %r, parts.csv %r' % (r, f.GetFieldText('Fit'), fit))
        new = flags(fit)
        if have(f) != new:
            f.SetDNP(new[0])
            f.SetExcludedFromPosFiles(new[1])
            f.SetExcludedFromBOM(new[2])
            changed.append(r)

    names = lambda *k: sorted(r for r, v in want.items() if v in k and board.FindFootprintByReference(r))
    print('fit counts', dict(sorted(counts.items())))
    print('DNP flag on', names('DNP'))
    print('out of the position file', names('DNP', 'HAND', 'PCB'))
    print('out of the BOM', names('HAND', 'PCB'))
    print('flags changed on %d footprints' % len(changed))
    for row in odd:
        print('  Fit field disagrees, parts.csv used:', row)
    if a.dry_run:
        print('board file not written')
        return 0
    if changed:
        pcbnew.SaveBoard(work, board, True)
        check = hold(pcbnew.LoadBoard(work))
        if everything_else(check) != before:
            print('REFUSED: something other than the flags changed on save, board file not written')
            return 2
        for f in map(hold, check.GetFootprints()):
            if have(f) != flags(want[f.GetReference()]):
                print('REFUSED: %s does not read back with its flags' % f.GetReference())
                return 2
    elif target == path:
        print('nothing to do, board file not written')
        return 0
    if target == path and not a.no_backup:
        stamp = time.strftime('%Y%m%d-%H%M%S')
        shutil.copyfile(path, '%s.before-dnp-%s.kicad_pcb' % (path[:-len('.kicad_pcb')], stamp))
    side = target + '.dnp-new'
    shutil.copyfile(work, side)
    os.replace(side, target)
    print('wrote', target)
    return 0


if __name__ == '__main__':
    code = 2
    try:
        code = main()
    except Exception as err:
        print('failed, board file not written: %r' % (err,))
    sys.stdout.flush()
    os._exit(code)
