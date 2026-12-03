import numpy as np, cblib as C

rng = np.random.default_rng(1)

# ---------- BLINK: blocks-20261202-153301, 10x(5s rest, 5s blink) ----------
x = C.load_single("blocks-20261202-153301")
print("blink rec: n=%d  dur=%.2f s" % (len(x), len(x) / C.FS))
bb, ib = C.floors(x)
print("  floor broadband=%.1f uV  in-band(post-notch)=%.1f uV" % (bb, ib))

def blink_blocks(x, blk=5.0, guard=0.5):
    """Non-overlapping 5 s blocks, middle (blk-2*guard) s used. even=rest odd=blink."""
    y = C.notch(C.bandpass(x, 0.5, 45.0), 50.0, 30.0)
    n = int(round(blk * C.FS)); g = int(round(guard * C.FS))
    nb = min(20, len(y) // n)
    bp = []
    for i in range(nb):
        seg = y[i * n + g: (i + 1) * n - g]
        bp.append(C.bandpower(seg, 1.0, 4.0))
    bp = np.array(bp)
    return bp[1::2], bp[0::2]   # blink, rest

blinkbp, restbp = blink_blocks(x)
print("  blink 1-4Hz power median=%.0f uV^2  rest median=%.0f uV^2  ratio=%.1fx"
      % (np.median(blinkbp), np.median(restbp), np.median(blinkbp)/np.median(restbp)))
p, auc = C.ranksum_perm(blinkbp, restbp, 200000, rng)
print("  rank-sum perm p=%.6g  AUC=%.3f  (n=%d vs %d)" % (p, auc, len(blinkbp), len(restbp)))
print("  blink:", np.round(blinkbp,0))
print("  rest :", np.round(restbp,0))

# ---------- GAZE: gaze-20261202-154540 CH7, 10x(3s LEFT, 3s RIGHT) ----------
g = C.load_single("gaze-20261202-154540")
print("\ngaze rec: n=%d  dur=%.2f s" % (len(g), len(g) / C.FS))
bbg, ibg = C.floors(g)
print("  floor broadband=%.1f uV  in-band=%.1f uV" % (bbg, ibg))

def gaze_blocks(x, blk=3.0, guard=0.5, hp=0.05):
    y = C.notch(C.bandpass(x, hp, 40.0), 50.0, 30.0)
    n = int(round(blk * C.FS)); gu = int(round(guard * C.FS))
    nb = min(20, len(y) // n)
    lv = [np.median(y[i*n+gu:(i+1)*n-gu]) for i in range(nb)]
    lv = np.array(lv)
    return lv[0::2], lv[1::2]   # left, right

L, R = gaze_blocks(g)
print("  LEFT medians :", np.round(L,0))
print("  RIGHT medians:", np.round(R,0))
print("  step = %.0f uV" % (np.median(R)-np.median(L)))
for alt in ("greater","less"):
    p,auc = C.ranksum_perm(R, L, 200000, rng, alt)
    print("  R vs L %s: p=%.6g AUC=%.3f" % (alt,p,auc))
