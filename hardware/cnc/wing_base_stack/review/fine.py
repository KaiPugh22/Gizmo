import sys; sys.path.insert(0,'.')
import rsim
for f,W,L,lines in (('../nc/layers2/layers2_2_right_mid_alone_T2_T1.cnc',52.1,82.6,(885,)),('../nc/layers2/layers2_4_left_mid_alone_T2_T1.cnc',73.2,83.1,(561,670,994))):
    for px in (0.03,0.015):
        G,rep,moves,_,_,_=rsim.run(f,W,L,2.0,px=px)
        d={l[1]:l for l in rep['loads']}
        print(f[-30:],px,[(ln, round(d[ln][0],4), d[ln][2], round(d[ln][3],4), round(d[ln][4],3)) for ln in lines if ln in d], 'max', round(max(l[0] for l in rep['loads']),4))
