import json,sys,os
H=os.path.dirname(os.path.abspath(__file__))
for j in sys.argv[1:]:
    d=json.load(open(os.path.join(H,'review_%s.json'%j)))
    print('=====',j,d['blank'],d['islands'])
    for f in d['files']:
        print(f['file'], f['n_issues'], f['issues'][:12], f['travel'], f['stats'])
        for t,st in f['by_tool'].items(): print(' T',t,{k:v for k,v in st.items() if k!='worst'}, st['worst'][:3])
    for p in d['parts']:
        print(json.dumps(p))
