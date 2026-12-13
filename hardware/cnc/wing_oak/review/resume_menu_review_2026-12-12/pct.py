import re, os, math
ROOT = '/Users/kai/Documents/SideProjects/Gizmo/hardware/cnc/wing_oak/nc'
for job in ('blocks', 'servo_caps'):
    idx = open(os.path.join(ROOT, job, 'resume', 'INDEX.md')).read()
    for sec in re.split(r'\n## ', idx)[1:]:
        m = re.match(r'`(\w+)\.cnc`', sec)
        if not m: continue
        prog = m.group(1)
        rows = re.findall(r'\| (\d+) - (\d+) \| ([\d.]+) - ([\d.]+) \| ([\d.]+) - ([\d.]+) \| (.+?) \|', sec)
        path = os.path.join(ROOT, job, prog + '.cnc')
        raw = open(path, 'rb').read(); lines = raw.split(b'\n')
        N = len(raw.decode().splitlines()); B = len(raw)
        starts = [int(r[0]) for r in rows]
        def row_of(line):
            k = 0
            for i, s in enumerate(starts):
                if line >= s: k = i
            return k
        worst = (0, None)
        for p10 in range(0, 1001):
            p = p10 / 10
            lb = max(1, int(N * p / 100))
            bb = raw[:int(B * p / 100)].count(b'\n') + 1
            rl, rb = row_of(lb), row_of(bb)
            if rl != rb:
                # if the Carvera meant the earlier position, choosing the later row skips lines
                early, late = min(lb, bb), max(lb, bb)
                rlate = starts[max(rl, rb)]
                skip = rlate - early
                if skip > worst[0]: worst = (skip, (p, lb, bb, starts[min(rl, rb)], rlate))
        print(job, prog, 'N', N, 'worst lines skipped if the later column is read:', worst)
