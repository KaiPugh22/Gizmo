"""
Patch the wing oak originals in nc/<job>/ in place, line for line, so they follow the rules the restarts already keep
(Kai, 2026-12-12, to "Patch those tight moves in the original oak programs too?": "Yeah, do that"). README.md,
"The originals' tight moves (2026-12-12)".

    ~/.local/share/crown-cad/bin/python -I patch_originals.py            both jobs (one process each)
    ~/.local/share/crown-cad/bin/python -I patch_originals.py blocks     one job

Two changes, and line 2's TIME note brought up to date (nc_time.py), nothing else:
  - every rapid that goes below 0.3 over the faced face, other than straight up, becomes a feed (resume_menu's
    convert_low_rapids, measured from the faced face instead of Z0; on the second side of a blank with room to spare, faced
    only round the parts, from its raw face, Z0, which stands to the end): straight down at oak_nc.F_DOWN, any other way at
    1200 or slower so Z stays under oak_nc.Z_MAX. The facings have no rapid below 0.3 over the raw face (checked here),
    so after them the only wood above that height is the flat faced face;
  - a move down after a tool change before the first XY move (the spindle is parked over the tool setter: the
    engravings' line 24) becomes a rapid to the height the bit is already at, so it does nothing.
The line count never changes, so a line or percent the Carvera showed for an unpatched run still points at the same
move, and every restart in nc/<job>/resume/ still starts where its INDEX row says. Each changed file is backed up first
to nc/<job>/superseded/<name>_before_patch_2026-12-12.cnc (never overwritten). It writes only if every check passes:
same line count, same moves (end points, arcs, order), every feed move of the original at its own mode and feed, no Z
feed over Z_MAX, no rapid left below 0.3 over the faced face but straight lifts, no Z move at all after a tool change
before an XY move (oak_nc.xy_first_after_m6 makes the originals so since the review of 2026-12-12; this patch does not
reorder moves), comments one plain (...) at the end of a line with no bracket or ';' inside, and the same wood in
block1's simulation.
Then rebuild the restart menu: resume_menu.py. Running this again changes nothing.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import resume_menu as RM                                   # noqa: E402

STAMP = '2026-12-12'
NOTE_LOW = 'was a rapid: a feed below 0.3 over the faced face'
NOTE_M6 = 'was %s: down over the tool setter right after the tool change, review 2026-12-12'
COMMENT_OK = re.compile(r'^[^();\[\]]*(\([^()\[\];]*\)\s*)?$')    # no brackets or ';' inside either (review 2026-12-12)
TIME_LINE = re.compile(r'^(\(TIME: about )([\d.]+)( min by nc_time\.py,.*)$')


def retime(lines):
    """Line 2's TIME note, made to say what nc_time.py gives for these lines (the feeds run slower than the rapids did)."""
    i = next((k for k, s in enumerate(lines[:5]) if TIME_LINE.match(s)), None)
    if i is None:
        return lines
    d = os.path.join(tempfile.gettempdir(), 'oak_patch_retime')    # one scratch file, overwritten, never deleted
    os.makedirs(d, exist_ok=True)
    tmp = os.path.join(d, 'retime_%d.cnc' % os.getpid())
    open(tmp, 'w').write('\n'.join(lines) + '\n')
    t = RM.nc_time(tmp)
    out = list(lines)
    out[i] = TIME_LINE.sub(lambda m: m.group(1) + '%.1f' % t + m.group(3), lines[i])
    return out


def effective(lines):
    """Per line with a motion word: (mode, feed in force, x, y, z), or None."""
    mode, f, pos, out = 0, None, [None, None, None], []
    for s in lines:
        c = RM.code(s)
        gs = [int(g) for g in re.findall(r'G(\d+)', c) if int(g) in (0, 1, 2, 3)]
        if gs:
            mode = gs[-1]
        w = RM.words(c)
        if 'F' in w:
            f = w['F']
        if not any(k in w for k in 'XYZ') or re.match(r'G(28|53)\b', c):
            out.append(None)
            continue
        pos = [w.get(k, pos[j]) for j, k in enumerate('XYZ')]
        out.append((mode, f, pos[0], pos[1], pos[2]))
    return out


def fix_post_m6(lines):
    """A move down after a tool change, before the first XY move: made a rapid to the height already reached."""
    out, done = list(lines), []
    for n, s in RM.post_m6_below(lines):
        i, zt = n - 1, None
        for q in range(i - 1, -1, -1):
            c = RM.code(lines[q])
            m = re.search(r'Z([-+]?\d*\.?\d+)', c)
            if m:
                zt = m.group(1)
                break
            if re.match(r'T\d+M6', c):
                break
        if zt is None or float(zt) < RM.POST_M6_Z - 1e-9:
            raise SystemExit('line %d: no safe height before it to stay at' % n)
        out[i] = 'G0 Z%s (%s)' % (zt, NOTE_M6 % re.sub(r'[()]', '', RM.code(s)))
        done.append(i)
    return out, done


def keep_modes(orig, new, skip):
    """Every line that was a feed move in the original keeps its mode and feed (a G or F word is added where a line
    before it changed what it would inherit). One pass, in order."""
    a, out, mode, f = effective(orig), [], 0, None
    for i, s in enumerate(new):
        c = RM.code(s)
        gs = [int(g) for g in re.findall(r'G(\d+)', c) if int(g) in (0, 1, 2, 3)]
        w = RM.words(c)
        p = a[i]
        if i not in skip and p is not None and p[0] != 0 and any(k in w for k in 'XYZ'):
            if not gs and mode != p[0]:
                s = 'G%d %s' % (p[0], s.strip())
            if p[1] is not None and w.get('F', f) != p[1]:
                s = RM.set_f(s, p[1])
            c = RM.code(s)
            gs = [int(g) for g in re.findall(r'G(\d+)', c) if int(g) in (0, 1, 2, 3)]
            w = RM.words(c)
        if gs:
            mode = gs[-1]
        if 'F' in w:
            f = w['F']
        out.append(s)
    return out


def checks(orig, new, side, face, skip, converted):
    bad = []
    if len(orig) != len(new):
        bad.append('line count %d -> %d' % (len(orig), len(new)))
        return bad
    ma, mb = RM.move_list(orig), RM.move_list(new)
    ka = [(m[0], m[1], m[2], m[3], m[4], m[6]) for m in ma if m[6] not in skip]
    kb = [(m[0], m[1], m[2], m[3], m[4], m[6]) for m in mb if m[6] not in skip]
    if ka != kb:
        bad.append('the moves differ')
    a, b = effective(orig), effective(new)
    for i, (p, q) in enumerate(zip(a, b)):
        if i in skip or p is None:
            continue
        if p[0] != 0 and (q is None or (q[0], q[1]) != (p[0], p[1])):
            bad.append('line %d: feed move ran %s, now %s' % (i + 1, p[:2], None if q is None else q[:2]))
        if p[0] == 0 and q is not None and q[0] != 0 and i not in converted:
            bad.append('line %d: a rapid became a feed but is not in the converted list' % (i + 1))
    prev = None
    for i, q in enumerate(b):
        if q is None:
            continue
        if prev is not None and q[0] == 1 and q[1] and None not in prev[2:] and None not in q[2:]:
            dl = sum((u - v) ** 2 for u, v in zip(q[2:], prev[2:])) ** 0.5
            dz = abs(q[4] - prev[4])
            if dl > 1e-9 and q[1] * dz / dl > RM.ONC.Z_MAX + 0.5:
                pz = a[i]
                was = pz is not None and pz[0] == 1 and pz[1] * dz / dl > RM.ONC.Z_MAX + 0.5
                if not was:
                    bad.append('line %d: Z at %.0f mm/min' % (i + 1, q[1] * dz / dl))
        prev = q
    low = RM.low_rapids(new, -face)
    if low:
        bad.append('rapids still below 0.3 over the faced face: %s' % low[:5])
    m6 = RM.post_m6_low(new)
    if m6:
        bad.append('down after a tool change: %s' % m6)
    for i, s in enumerate(new):
        if s != orig[i] and not COMMENT_OK.match(s):
            bad.append('line %d: comment form: %s' % (i + 1, s))
    sa, ca, _ = RM.EC.simulate(orig, RM.to_model_of(side))
    ra = sorted(RM.N.RAPID_CUTS)
    sb, cb, _ = RM.EC.simulate(new, RM.to_model_of(side))
    if not RM.np.array_equal(sa, sb):
        bad.append('the simulated wood differs: %.4f' % float(abs(sa - sb).max()))
    return bad


def patch(job):
    RM.init(job)
    lay = RM.N.LAY
    rep = {}
    for pg in RM.programs(job):
        path, side, key = pg['path'], pg['side'], pg['key']
        face = lay['face_top'] if side == 'top' else lay['face_bottom']
        note = NOTE_LOW
        if side == 'bottom' and lay.get('free_blank'):
            # the second side of a blank with room to spare is faced only round the parts: its raw face stands to the end,
            # so the height to keep rapids 0.3 over is that face, Z0 (README, "A blank with room to spare")
            face, note = 0.0, NOTE_LOW.replace('the faced face', 'the raw face, Z0')
        orig = open(path).read().splitlines()
        r = dict(lines=len(orig), md5_before=RM.md5(path))
        if key in ('TOP', 'BOTTOM_page'):                   # the facing: nothing low but lifts, over the raw face too
            pts, _, _ = RM.pick(orig, key)
            raw = RM.low_rapids(orig[:pts[0][0]], 0.0)
            if raw:
                raise SystemExit('%s: rapids below 0.3 over the raw face inside the facing: %s' % (path, raw[:5]))
        step, skip = fix_post_m6(orig)
        RM.MARGIN, RM.LOW_NOTE = -face + 0.3, note
        step2, n = RM.convert_low_rapids(step)
        RM.MARGIN = 0.3
        conv = set(i for i, (u, v) in enumerate(zip(step, step2)) if RM.code(u).startswith('G0') and RM.code(v).startswith('G1')
                   and note in v)
        new = retime(keep_modes(orig, step2, set(skip)))
        r.update(converted=n, setter_lines=[i + 1 for i in skip], lines_changed=sum(1 for u, v in zip(orig, new) if u != v))
        if new == orig:
            r.update(status='already patched, nothing to change')
            rep[pg['name']] = r
            print('%-28s nothing to change' % pg['name'], flush=True)
            continue
        bad = checks(orig, new, side, face, set(skip), conv)
        if bad:
            r.update(status='NOT WRITTEN', fails=bad[:20])
            rep[pg['name']] = r
            print('%-28s NOT WRITTEN: %s' % (pg['name'], bad[:5]), flush=True)
            continue
        sup = os.path.join(os.path.dirname(path), 'superseded')
        os.makedirs(sup, exist_ok=True)
        bk = os.path.join(sup, '%s_before_patch_%s.cnc' % (pg['name'], STAMP))
        if not os.path.exists(bk):
            shutil.copy2(path, bk)
        if RM.md5(bk) != r['md5_before'] and open(bk).read().splitlines() != orig:
            r['note'] = 'the backup there is an older file; this run patched the current one'
        t0 = RM.nc_time(path)
        open(path, 'w').write('\n'.join(new) + '\n')
        r.update(status='patched', backup=os.path.relpath(bk, HERE), md5_after=RM.md5(path), minutes_before=t0,
                 minutes_after=RM.nc_time(path))
        rep[pg['name']] = r
        print('%-28s patched: %d rapids made feeds, setter lines %s, %d lines changed, %.1f -> %.1f min'
              % (pg['name'], n, r['setter_lines'], r['lines_changed'], t0, r['minutes_after']), flush=True)
    return rep


def summary(job):
    """What the patch changed, always against the backup (a second run changes nothing, so its own counts are empty)."""
    out = {}
    for pg in RM.programs(job):
        bk = os.path.join(os.path.dirname(pg['path']), 'superseded', '%s_before_patch_%s.cnc' % (pg['name'], STAMP))
        if not os.path.exists(bk):
            continue
        old, cur = open(bk).read().splitlines(), open(pg['path']).read().splitlines()
        out[pg['name']] = dict(
            lines=len(cur), same_line_count=len(old) == len(cur), backup=os.path.relpath(bk, HERE),
            md5_before=RM.md5(bk), md5_now=RM.md5(pg['path']),
            rapids_made_feeds=sum(1 for s in cur if 'was a rapid: a feed below 0.3 over' in s and not s.startswith('(')),
            setter_lines=[i + 1 for i, s in enumerate(cur) if 'down over the tool setter right after the tool change' in s],
            lines_changed=sum(1 for u, v in zip(old, cur) if u != v),
            minutes_before=RM.nc_time(bk), minutes_now=RM.nc_time(pg['path']))
    return out


def main():
    jobs = sys.argv[1:] or ['blocks', 'servo_caps']
    if len(jobs) > 1:                                      # nc_sim reads its blank when imported: one job a process
        sys.exit(max(subprocess.run([sys.executable, '-I', os.path.abspath(__file__), j]).returncode for j in jobs))
    job = jobs[0]
    rep = patch(job)
    out = os.path.join(HERE, 'review', 'patch_originals_%s_%s.json' % (job, STAMP))
    json.dump(dict(this_run=rep, against_the_backups=summary(job)), open(out, 'w'), indent=1)
    sys.exit(1 if any(v.get('status') == 'NOT WRITTEN' for v in rep.values()) else 0)


if __name__ == '__main__':
    main()
