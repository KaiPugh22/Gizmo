"""Pose the v3 lids (eye c2/v2 world meshes, identical to eye/build_v3 parts) lune-up: pivot axis level along X,
the lune turned up so its leading edge leans `lean` deg from vertical, so the whole outer (visible) face faces upward. Trailing edge toward +Y (seam side).
Writes build/posed_<lid>.stl (bare lid, min corner at 0,0,0 in XY, ear bottom on z=0) and prints what sits low."""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import stl_io
HERE = os.path.dirname(os.path.abspath(__file__))
W = os.path.expanduser('~/Downloads/ThirdEye_v6_STL/c2/v2/world/')
# lean = how far the leading edge's plane leans from vertical. Above the 30 deg support threshold, the inner face
# next to the leading edge needs no support, so no tree tip ends at the visible edge; the edge face itself overhangs
# only 90 - lean deg from horizontal (50 and 52), which prints clean. The mesh is faceted, so the lean keeps 8-10 deg of margin over the threshold. The trailing edge takes the rest of the lune.
LIDS = {'upper_lid': dict(lead=43.0, trail=111.0, xsign=+1, lean=40.0), 'lower_lid': dict(lead=-43.0, trail=-95.0, xsign=-1, lean=38.0)}
def frame(lead, trail, xsign, lean):
    tb = np.radians(lead + np.sign(trail - lead) * lean)
    Xp = np.array([xsign, 0, 0.]); Zp = np.array([0, np.sin(tb), np.cos(tb)]); Yp = np.cross(Zp, Xp)
    return np.array([Xp, Yp, Zp])          # rows: print axes in world coords
out = {}
if __name__ == '__main__':
    for n, d in LIDS.items():
        R = frame(**d); V = stl_io.read(W + n + '.stl') @ R.T
        P = V.reshape(-1, 3); t = -P.min(0); V = V + t
        stl_io.write(os.path.join(HERE, 'build', 'posed_%s.stl' % n), V)
        tr = np.dot(R, np.zeros(3)) + t
        out[n] = dict(R=R.round(6).tolist(), t=t.round(4).tolist(), axis_z=float(t[2]), size=(P.max(0) - P.min(0)).round(2).tolist())
        # trailing edge direction check
        tdir = R @ np.array([0, np.sin(np.radians(d['trail'])), np.cos(np.radians(d['trail']))])
        print(n, 'size', out[n]['size'], 'pivot axis at z %.2f' % t[2], 'trail edge dir', tdir.round(2))
        P = V.reshape(-1, 3)
        for zc in [0.05, 0.3, 0.6, 1.0, 1.5]:
            m = P[:, 2] < zc
            print('   z<%.2f: %d verts, x %s' % (zc, m.sum(), np.unique(P[m, 0].round(1))[:20]))
    json.dump(out, open(os.path.join(HERE, 'build', 'pose.json'), 'w'), indent=1)
