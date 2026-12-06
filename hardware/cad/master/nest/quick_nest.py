import json, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import fftconvolve
from scipy.ndimage import binary_dilation
D = json.load(open(sys.argv[1])); OUTPNG = sys.argv[2]
W, MARGIN, GAP, PX = 152.5, 5.0, 6.0, 0.25
keys = ["eye_front","plate1_R","plate1_L","plate2_R","plate2_L","hub_cover_L","hub_cover_R","led_cover_gray","led_cover_green","led_cover_pink","led_cover_yellow"]
parts = {p["key"]: p for p in D["parts"]}
def poly_rot(pts, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a)
    P = np.array(pts); return P @ np.array([[c, s], [-s, c]])
def mask(P):
    mn = P.min(0); sz = np.ceil((P.max(0) - mn) / PX).astype(int) + 1
    im = Image.new("1", (int(sz[0]), int(sz[1])), 0)
    ImageDraw.Draw(im).polygon([tuple(((q - mn) / PX)) for q in P], fill=1)
    return np.array(im, bool).T, mn   # [x, y]
r = int(round(GAP / 2 / PX)); yy, xx = np.mgrid[-r:r+1, -r:r+1]; disk = xx**2 + yy**2 <= r*r
L = 300.0
nx, ny = int(W / PX), int(L / PX)
occ = np.zeros((nx, ny), bool)
lo = int((MARGIN - GAP/2) / PX)
occ[:lo, :] = True; occ[nx-lo:, :] = True; occ[:, :lo] = True
placed = []
for k in keys:
    p = parts[k]; best = None
    rots = [0, 180] if p["grain"] != "free" else [0, 90]
    for rot in rots:
        P = poly_rot(p["outline"], rot); m, mn = mask(P)
        md = binary_dilation(np.pad(m, r), disk)
        ov = fftconvolve(occ.astype(float), md[::-1, ::-1].astype(float), mode="valid")
        ok = ov < 0.5
        if not ok.any(): continue
        xs, ys = np.nonzero(ok)
        top = ys + md.shape[1]
        i = np.lexsort((xs, top))[0]
        cand = (top[i], xs[i], ys[i], rot, P, md, mn)
        if best is None or cand[:2] < best[:2]: best = cand
    _, x0, y0, rot, P, md, mn = best
    occ[x0:x0+md.shape[0], y0:y0+md.shape[1]] |= md
    off = np.array([x0 + r, y0 + r]) * PX - mn
    placed.append((k, rot, P + off))
need = max(Q[:, 1].max() for _, _, Q in placed) + MARGIN
print("block length needed: %.1f mm (width %.1f)" % (need, W))
for k, rot, Q in placed: print(k, rot, Q.min(0).round(1), Q.max(0).round(1))
area = sum(parts[k]["silhouette_area_mm2"] for k in keys); print("parts area %.1f cm2" % (area/100))
S = 4; Lb = max(185.0, need)
img = Image.new("RGB", (int(W*S)+40, int(Lb*S)+80), "white"); dr = ImageDraw.Draw(img)
def T(x, y): return (20 + x*S, 40 + (Lb - y)*S)
dr.rectangle([T(0, Lb), T(W, 0)], outline="black", width=3)
dr.rectangle([T(MARGIN, Lb-MARGIN), T(W-MARGIN, MARGIN)], outline=(180,180,180), width=1)
col = {"eye":(201,150,90),"pla":(140,170,110),"hub":(110,140,190),"led":(190,120,150)}
for k, rot, Q in placed:
    dr.polygon([T(*q) for q in Q], fill=col[k[:3]], outline="black")
    c = Q.mean(0); dr.text(T(c[0]-8, c[1]+2), k.replace("_cover","").replace("led_",""), fill="black")
dr.text((20, 8), "block %.1f x %.0f x 21.5  |  need %.0f long  |  5 mm margin, 6 mm gaps, grain up the page" % (W, Lb, need), fill="black")
img.save(OUTPNG)
