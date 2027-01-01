"""Petites images du catalogue, dessinées sans moteur de rendu (numpy) : rapides, et pareilles sur tous les PC."""
import numpy as np

COTE = 96
_a, _b = np.radians(28), np.radians(26)
# regard de trois quarts, un peu d'en haut ; x à droite, y en haut, z vers nous (repère du jeu, meuble face au sud)
VUE = (np.array([[1, 0, 0], [0, np.cos(_b), -np.sin(_b)], [0, np.sin(_b), np.cos(_b)]])
       @ np.array([[np.cos(_a), 0, np.sin(_a)], [0, 1, 0], [-np.sin(_a), 0, np.cos(_a)]]))
LUMIERE = {0: .72, 1: 1., 2: .86}


def dessiner(points, faces, tableau, cote=COTE, fin=2):
    """points [n, 4, 3] placés comme en jeu ; faces : (…, uv, texture, teinte) ; rend [cote, cote, 4], bas en premier."""
    n = cote * fin
    im = np.zeros((n, n, 4), dtype=np.float32)
    if not len(points):
        return im[::fin, ::fin]
    q = points @ VUE.T
    lo, hi = q.min((0, 1)), q.max((0, 1))
    k = n * .92 / max(hi[0] - lo[0], hi[1] - lo[1], 1e-3)
    q = (q - (lo + hi) / 2) * k
    q[:, :, 0] += n / 2
    q[:, :, 1] = n / 2 - q[:, :, 1]
    fond = np.full((n, n), -1e9, dtype=np.float32)
    for i, f in enumerate(faces):
        a = tableau(f[2])
        th, tw = (1, 1) if a is None else a.shape[:2]
        nor = np.cross(points[i, 1] - points[i, 0], points[i, 2] - points[i, 0]) ** 2
        lum = sum(LUMIERE[k] * nor[k] for k in range(3)) / max(nor.sum(), 1e-20)
        uv = np.asarray(f[1], dtype=np.float32)
        for t in ((0, 1, 2), (0, 2, 3)):
            p = q[i, t]
            x0, y0 = np.maximum(np.floor(p[:, :2].min(0)), 0).astype(int)
            x1, y1 = np.minimum(np.ceil(p[:, :2].max(0)) + 1, n).astype(int)
            d = (p[1, 0] - p[0, 0]) * (p[2, 1] - p[0, 1]) - (p[2, 0] - p[0, 0]) * (p[1, 1] - p[0, 1])
            if abs(d) < 1e-6 or x1 <= x0 or y1 <= y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1) + .5 - p[0, 0], np.arange(y0, y1) + .5 - p[0, 1])
            b1 = (gx * (p[2, 1] - p[0, 1]) - gy * (p[2, 0] - p[0, 0])) / d
            b2 = (gy * (p[1, 0] - p[0, 0]) - gx * (p[1, 1] - p[0, 1])) / d
            b0 = 1 - b1 - b2
            z = b0 * p[0, 2] + b1 * p[1, 2] + b2 * p[2, 2]
            ok = (b0 >= -1e-4) & (b1 >= -1e-4) & (b2 >= -1e-4) & (z > fond[y0:y1, x0:x1])
            if not ok.any():
                continue
            u = b0 * uv[t[0], 0] + b1 * uv[t[1], 0] + b2 * uv[t[2], 0]
            v = b0 * uv[t[0], 1] + b1 * uv[t[1], 1] + b2 * uv[t[2], 1]
            if a is None:
                c = np.full((*u.shape, 4), (.5, .5, .5, 1), dtype=np.float32)
            else:
                c = a[np.clip(v * th, 0, th - 1).astype(int), np.clip(u * tw, 0, tw - 1).astype(int)]
            ok &= c[..., 3] > .3
            c = c[ok].copy()
            c[:, :3] *= lum
            if f[3]:
                c[:, :3] *= f[3] if isinstance(f[3], tuple) else (.55, .75, .35)
            c[:, 3] = 1
            im[y0:y1, x0:x1][ok] = c
            fond[y0:y1, x0:x1][ok] = z[ok]
    a = im.reshape(cote, fin, cote, fin, 4).mean((1, 3))
    m = a[..., 3:] > 0
    a[..., :3] = np.where(m, a[..., :3] / np.maximum(a[..., 3:], 1e-6), 0)
    return a[::-1]
