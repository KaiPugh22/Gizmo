import sys; sys.argv=['x']
exec(open('model.py').read().split("out = {}")[0])
for name, side in [('2a_BOTTOM_faces','bot'),('1_TOP','top'),('2c_BOTTOM_outline_free','bot')]:
    s = run(ROOT + 'nc/' + name + '.cnc'); t = run(ROOT + 'nc_long_side_across/' + name + '_ACROSS.cnc', True)
    c=0
    for (n1,t1,r1,p1),(n2,t2,r2,p2) in zip(s,t):
        if n1!=n2 or t1!=t2 or r1!=r2 or p1.shape!=p2.shape:
            c+=1
            if c<=3: print(name,n1,n2,t1,t2,r1,r2,p1.shape,p2.shape)
    print(name,c)
