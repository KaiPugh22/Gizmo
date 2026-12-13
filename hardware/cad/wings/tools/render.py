"""Painter's-algorithm renderer with PIL: orthographic, flat shading. Fast enough for ~1M triangles."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
try:
    FONT = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 20)
    SMALL = ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc', 15)
except Exception:
    FONT = SMALL = None

def cam(view, up=(0, 0, 1)):
    v = np.array(view, float); v /= np.linalg.norm(v)
    r = np.cross(v, up); r /= np.linalg.norm(r)
    u = np.cross(r, v)
    return np.array([r, u, -v])

def render(parts, R, size=(1200, 900), scale=4.0, centre=(0, 0, 0), light=(0.3, 0.4, 0.85), bg=(255, 255, 255),
           min_px=0.0, outline=None):
    """parts: list of (tris (n,3,3), rgb 0..1, alpha ignored). Returns PIL image."""
    W, H = size
    L = np.array(light, float); L /= np.linalg.norm(L)
    allP, allZ, allC = [], [], []
    for tris, col in parts:
        if len(tris) == 0:
            continue
        T = (np.asarray(tris, float) - np.array(centre)) @ R.T
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        nn = np.linalg.norm(n, axis=1); ok = nn > 1e-12
        T, n = T[ok], n[ok] / nn[ok][:, None]
        sh = 0.30 + 0.70 * np.abs(n @ L)
        P = np.empty((len(T), 3, 2))
        P[..., 0] = W / 2 + T[..., 0] * scale; P[..., 1] = H / 2 - T[..., 1] * scale
        area = 0.5 * np.abs((P[:, 1, 0] - P[:, 0, 0]) * (P[:, 2, 1] - P[:, 0, 1]) - (P[:, 2, 0] - P[:, 0, 0]) * (P[:, 1, 1] - P[:, 0, 1]))
        inb = (P[..., 0].max(1) >= 0) & (P[..., 0].min(1) < W) & (P[..., 1].max(1) >= 0) & (P[..., 1].min(1) < H) & (area >= min_px)
        P, T, sh = P[inb], T[inb], sh[inb]
        c = (np.clip(np.array(col)[None, :] * sh[:, None], 0, 1) * 255).astype(np.uint8)
        allP.append(P); allZ.append(T[..., 2].mean(1)); allC.append(c)
    img = Image.new('RGB', (W, H), bg)
    if not allP:
        return img
    P = np.concatenate(allP); Z = np.concatenate(allZ); C = np.concatenate(allC)
    o = np.argsort(Z)
    d = ImageDraw.Draw(img)
    for i in o:
        p = P[i]
        col = tuple(int(v) for v in C[i])
        d.polygon([(p[0, 0], p[0, 1]), (p[1, 0], p[1, 1]), (p[2, 0], p[2, 1])], fill=col, outline=col if outline is None else outline)
    return img

def label(img, text, xy=(15, 12), small=False, col=(0, 0, 0)):
    ImageDraw.Draw(img).text(xy, text, fill=col, font=SMALL if small else FONT)
    return img
