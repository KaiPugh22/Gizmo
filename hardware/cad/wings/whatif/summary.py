import json, sys, os
H = os.path.dirname(os.path.abspath(__file__))
def load(d):
    fn = os.path.join(H, '..', 'check.json') if d == 0 else os.path.join(H, 'check_out%g_trim0.json' % d)
    return json.load(open(fn)) if os.path.exists(fn) else None
for d in (0, 4, 8, 12):
    c = load(d)
    if not c: print(d, 'pending'); continue
    cr = c['crown']['least_by_master']
    keys = [k for k in cr if not any(s in k for s in ('eye_backplate', 'arm_straight', 'eye_saddle'))]   # the web's clamp
    swing = [(r['dist'], k, r['part'], r['t']) for k, r in cr.items() if r['part'] not in ('side_plate', 'pad_plate', 'base_frame', 'cap_servo', 'swing_servo', 'leaf', 'pinion24', 'leaf_screws') and not r['part'].startswith('hanger')]
    swing.sort()
    base = [(r['dist'], k, r['part']) for k, r in cr.items() if r['part'] in ('base_frame', 'cap_servo', 'swing_servo', 'leaf', 'pinion24') or r['part'].startswith('hanger')]
    base.sort()
    L = c['left']
    print('== %g mm' % d)
    print('  mech clashes', len(c['mech']['clashes']), 'gears not in mesh', len(c['mech']['gears_not_in_mesh']))
    print('  swinging nearest:', [(round(a, 2), k[:38], p, t) for a, k, p, t in swing[:4]])
    print('  base nearest:', [(round(a, 2), k[:38], p) for a, k, p in base[:3]])
    hm = cr.get('head model'); print('  head model', hm)
    print('  hub cover', cr.get('master/hub_cover_R :: hub_cover_R (wood)'))
    print('  left nearest:', [(k[:38], v['dist'], v['part']) for k, v in list(L['least_by_master'].items()) if not any(s in k for s in ('eye_backplate', 'arm_straight', 'eye_saddle'))][:4])
    print('  pair', [(p['right_t'], p['left_t'], p['dist']) for p in L['pair_brep']])
    print('  orders', {k: v['least'] for k, v in L['orders_point_cloud'].items()})
    print('  eye opening covered', c['coverage']['eye_opening_covered_spread'])
    if 'overshoot' in c: print('  overshoot', [(r['past_deg'], r['least_to_crown'], r['crown_part'][:20]) for r in c['overshoot'] if r['past_deg'] in (0, 3, 6, 7)])
    print('  joint', {s: (c['joint'][s]['nut_seat']['a']['seated_on_both_fillets'], c['joint'][s]['tongue_seat']) for s in c['joint']} if 'joint' in c else '')
