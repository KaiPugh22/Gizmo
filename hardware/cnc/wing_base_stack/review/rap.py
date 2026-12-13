import sys, glob; sys.path.insert(0,'.')
import rsim
for f in sorted(glob.glob('../nc/*/*.cnc')):
    mv,_,bad,_=rsim.parse(f)
    lowxy=[m['line'] for m in mv if m['kind']==0 and None not in m['a'] and (m['a'][0]!=m['b'][0] or m['a'][1]!=m['b'][1]) and min(m['a'][2],m['b'][2])<2-1e-9]
    downs=sorted(set(round(m['b'][2],3) for m in mv if m['kind']==0 and None not in m['a'] and m['b'][2]<m['a'][2]))
    fs=sorted(set(m['F'] for m in mv if m['kind'] in (1,2,3) and m['F']))
    print(f[-40:], 'low XY rapids', lowxy[:3], 'rapid-down targets', downs, 'F min/max', fs[0], fs[-1], 'n F<100', sum(1 for m in mv if m['kind'] in (1,2,3) and m['F'] and m['F']<100))
