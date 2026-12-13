exec(open('model.py').read().split("out = {}")[0])
R = 3.175 / 2
for name in ['1_TOP_ACROSS', '2a_BOTTOM_faces_ACROSS', '2b_BOTTOM_star_chart_T2_ACROSS', '2c_BOTTOM_outline_free_ACROSS', 'BOTTOM_all_in_one_ACROSS']:
    t = run(ROOT + 'nc_long_side_across/' + name + '.cnc', True)
    face_end = None
    lines = open(ROOT + 'nc_long_side_across/' + name + '.cnc').read().split('\n')
    # facing block: from the '(Face ...' comment to the first G0 Z after it
    fs = next((i for i, l in enumerate(lines) if l.startswith('(Face the top') or l.startswith('(Face this side')), None)
    fe = next((i for i in range(fs + 6, len(lines)) if lines[i].startswith('G0 Z')), None) if fs is not None else None
    worst = 0; at = None; zmin_face = None
    allp = []
    for n, tool, rapid, p in t:
        n2 = n + 1  # file line (header)
        allp.append(p)
        if fs is not None and fs < n2 - 1 <= fe: continue
        c = p[p[:, 2] < 0]
        if not len(c): continue
        out = max(-c[:, 0].min(), c[:, 0].max() - 124.5, -c[:, 1].min(), c[:, 1].max() - 93.3)
        if out > worst: worst, at = out, n2
    a = np.vstack(allp)
    print(name, 'facing lines', fs and fs + 1, fe and fe + 1, '| worst tool-centre excursion outside block below Z0 (non-facing):', round(worst, 3), 'line', at,
          '| all-move XY span', round(a[:, 0].min(), 3), round(a[:, 0].max(), 3), round(a[:, 1].min(), 3), round(a[:, 1].max(), 3), 'Zmax', a[:, 2].max())
