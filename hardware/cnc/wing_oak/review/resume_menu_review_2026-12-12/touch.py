import json, re, os, sys
ROOT = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/wing_oak/nc'
for job, log in (('blocks', 'out/run_blocks.log'), ('servo_caps', 'out/run_servo.log')):
    idx = open(os.path.join(ROOT, job, 'resume', 'INDEX.md')).read()
    rows = {}
    for sec in re.split(r'\n## ', idx)[1:]:
        m = re.match(r'`(\w+)\.cnc`', sec)
        if not m: continue
        prog = m.group(1)
        rr = re.findall(r'\| (\d+) - (\d+) \| [\d.]+ - [\d.]+ \| [\d.]+ - [\d.]+ \| (?:`resume/([^`]+)`|the original)', sec)
        rows[prog] = [(int(a), int(b), f) for a, b, f in rr]
    res = [json.loads(s) for s in open(log) if s.startswith('{"file"')]
    for r in res:
        prog = r['file'].split('_from_')[0]
        rl = rows[prog]
        k = next(i for i, x in enumerate(rl) if x[2] == r['file'])
        end = rl[k][1]
        end2 = rl[k + 1][1] if k + 1 < len(rl) else end
        for tag, cut in (('', r.get('touch_cut_by')), ('eng ', (r.get('with_engraving') or {}).get('touch_cut_by'))):
            if not cut: continue
            ol = cut[1]
            flag = 'FAIL (inside its own row +50)' if ol is not None and ol <= end + 50 else ('WARN (inside the next row: "if unsure take the row before")' if ol is not None and ol <= end2 + 50 else 'ok (later than the next row)')
            print('%s%s: touch spot first cut at original line %s (%s); row %d-%d, next row ends %d -> %s' % (tag, r['file'], ol, cut[2], rl[k][0], end, end2, flag))
