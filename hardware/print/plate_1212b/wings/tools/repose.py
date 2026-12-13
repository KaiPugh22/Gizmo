# re-pose every wing part with each plate's own place_parts.py into scratch, compare against the plate's posed STLs
import os, sys, hashlib, numpy as np, io, contextlib
P='/Users/kai/Documents/SideProjects/Gizmo/hardware/print'; S=sys.argv[1]
def md5(p): return hashlib.md5(open(p,'rb').read()).hexdigest()
dt = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
def tris(p):
    b=open(p,'rb').read(); n=int.from_bytes(b[80:84],'little'); return np.frombuffer(b,dt,count=n,offset=84)['v']
def load(plate):
    src=open(os.path.join(P,plate,'place_parts.py')).read()
    out=os.path.join(S,'repose',plate); os.makedirs(out,exist_ok=True)
    g={'__file__':os.path.join(P,plate,'place_parts.py'),'__name__':'x'}
    src=src.replace("OUT = os.path.join(HERE, 'build', 'c2', 'print', 'parts'); os.makedirs(OUT, exist_ok=True)", "OUT = %r"%out)
    assert ('OUT = %r'%out) in src
    exec(compile(src,'pp','exec'),g); return g,out
mods={pl:load(pl) for pl in ('wings_1209','wings_parallel_1211','rack_1211')}
fresh={}
for pl,(g,out) in mods.items():
    for k in g['PARTS']:
        if k.startswith('base_frame') or k.startswith('follower'): continue
        with contextlib.redirect_stdout(io.StringIO()): g['pose'](k)
        fresh[(pl,k)]=os.path.join(out,k+'.stl')
# compare each plate STL to the re-pose of the same name (geometry bytes, header ignored), from the plate with that script,
# and for short/overnight (no script) against the wings_1209 / parallel re-poses
def cmp(a,b):
    A,B=tris(a),tris(b)
    if A.shape!=B.shape: return 'DIFF shape %s vs %s'%(A.shape,B.shape)
    d=np.abs(A.astype(float)-B.astype(float)).max(); return 'same bytes' if A.tobytes()==B.tobytes() else 'max dev %.4g'%d
for pl in ('wings_1209','short_1210','overnight_1211','wings_parallel_1211','rack_1211'):
    d=os.path.join(P,pl,'build/c2/print/parts')
    for f in sorted(os.listdir(d)):
        k=f[:-4]
        if k.startswith(('base_frame','follower','band','cradle')): continue
        res=[]
        for ref in ('wings_1209','wings_parallel_1211','rack_1211'):
            if (ref,k) in fresh: res.append('%s:%s'%(ref,cmp(os.path.join(d,f),fresh[(ref,k)])))
        print('%-20s %-18s %s  %s'%(pl,k,md5(os.path.join(d,f)),' | '.join(res)))
