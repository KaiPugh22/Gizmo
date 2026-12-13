import json,sys; d=json.load(sys.stdin)
for k,v in d.items():
    if k in 'RL': print(k, 'over',v['overcut_mm'],v['overcut_cells'],v['overcut_at'],'left',v['left_mm'],v['left_cells'],[(b['x'],b['y'],b['max_mm'],b['cells']) for b in v['left_blobs'][:4]], [ (h['through'],h.get('inscribed_dia')) for h in v['holes']])
print(d['components'], d['n_components'])
