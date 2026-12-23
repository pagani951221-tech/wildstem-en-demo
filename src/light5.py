# Baked light and pictures, made small for the page: round tiles for the front and the back of every petal, pictures whose colours run on past their edge, the shade on the wall.
import sys, os, cv2, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d, gaussian_filter, map_coordinates
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import grade5 as G
COLS = 12
def look(x, exposure): return G.srgb(np.clip(G.film(np.nan_to_num(x.astype(np.float32)), exposure), 0, 1)).astype(np.float32)
def tiles(L, T, exposure=1.28, NA=192, NR=36, BEAD=5):       # L: [2, points, 3] linear light -> tiles [2 n, T, T, 3], graded like the pictures. Ring r of a petal stands at 1 - (1 - r / NR) ** 1.55 from its middle
    n = L.shape[1] // (NA * (NR + BEAD) + 1); L = np.nan_to_num(L.astype(np.float32)).reshape(2, n, -1, 3); c = L[:, :, :1]; g = L[:, :, 1:].reshape(2, n, NR + BEAD, NA, 3)[:, :, :NR]
    g = gaussian_filter1d(g, .28 * NA / T, axis=3, mode='wrap'); g = np.concatenate([np.broadcast_to(c[:, :, :, None], (2, n, 1, NA, 3)), g], 2); g = gaussian_filter1d(g, .55 * NR / T, axis=2, mode='nearest')
    y, x = (np.mgrid[:T, :T] + .5 - T / 2) / (T / 2 - 1.5); r = np.minimum(np.hypot(x, y), 1); a = np.arctan2(x, y) % (2 * np.pi); k = (1 - (1 - r) ** (1 / 1.55)) * NR; g = np.concatenate([g, g[:, :, :, :1]], 3); q = [k.ravel(), (a / (2 * np.pi) * NA).ravel()]
    out = np.stack([[np.stack([map_coordinates(g[s, i, ..., ch], q, order=1, mode='nearest').reshape(T, T) for ch in range(3)], -1) for s in range(2)] for i in range(n)]).reshape(2 * n, T, T, 3); out = look(out, exposure); return np.stack([cv2.bilateralFilter(cv2.medianBlur(t, 3), 7, .10, 1.6) for t in out])
def skin_to_skin(L, P, near=.055, NA=192, NR=41):       # where another petal lies right on this one there is no light at all; the coarse petals of the page show such spots now and then, so they get the colour from beside them
    from scipy.spatial import cKDTree
    n = len(P) // (NA * NR + 1); g = P.reshape(n, -1, 3)[:, 1:].reshape(n, NR, NA, 3); nm = np.cross(np.roll(g, -1, 2) - np.roll(g, 1, 2), np.gradient(g, axis=1)); nm /= np.linalg.norm(nm, axis=-1, keepdims=True) + 1e-9
    if (nm[-12:, :, :, [0, 2]] * g[-12:, :, :, [0, 2]]).sum() > 0: nm = -nm          # front = the inside, back = the side that looks outwards in the bud
    r, a = np.arange(0, NR, 2), np.arange(0, NA, 3); Q = g[:, r][:, :, a].reshape(n, -1, 3); N = nm[:, r][:, :, a].reshape(n, -1, 3); T = [cKDTree(p.reshape(-1, 3)) for p in g]; lo, hi = g.min((1, 2)) - near, g.max((1, 2)) + near; hid = np.zeros((2, n, Q.shape[1]), bool)
    for i in range(n):
        for j in range(n):
            if i == j or (lo[i] > hi[j]).any() or (lo[j] > hi[i]).any(): continue
            d, k = T[j].query(Q[i], distance_upper_bound=near); ok = d < near
            if ok.any(): s = ((T[j].data[k[ok]] - Q[i][ok]) * N[i][ok]).sum(-1); at = np.flatnonzero(ok); hid[0, i, at[s > .3 * d[ok]]] = True; hid[1, i, at[s < -.3 * d[ok]]] = True
    L = np.nan_to_num(L.astype(np.float32)).copy(); G_ = L.reshape(2, n, -1, 3)[:, :, 1:].reshape(2, n, NR, NA, 3)
    for s in range(2):
        for i in range(n):
            h = hid[s, i].reshape(len(r), len(a))[np.arange(NR) // 2][:, np.arange(NA) // 3]; v = (~h).astype(np.float32)
            if v.mean() < .02 or not h.any(): continue
            o = G_[s, i]; w0 = np.concatenate([v] * 3, 1); m0 = np.concatenate([o * v[..., None]] * 3, 1); left = h.copy()
            for z in (2, 4, 8, 16, 32): w = cv2.GaussianBlur(w0, (0, 0), z)[:, NA:2 * NA]; m = cv2.GaussianBlur(m0, (0, 0), z)[:, NA:2 * NA]; f = left & (w > .06); o[f] = (m / np.maximum(w, 1e-6)[..., None])[f]; left &= ~f
    return L, hid.mean((1, 2))
def sheet(t, cols=COLS): n, T = t.shape[:2]; rows = -(-n // cols); S = np.zeros((rows * T, cols * T, 3), np.float32); [S.__setitem__((slice(i // cols * T, i // cols * T + T), slice(i % cols * T, i % cols * T + T)), v) for i, v in enumerate(t)]; return S
def save(f, a, q, **k): a = (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8); Image.fromarray(a, 'RGBA' if a.shape[-1] == 4 else 'RGB').save(f, quality=q, **k); return os.path.getsize(f)
def both(f, a, q): return save(f + '.avif', a, q - 24, speed=3), save(f + '.webp', a, q, method=6)          # avif is as close to the original as webp at about 24 less
def fit(f, a, kb):                          # the best avif that is not larger than this
    lo, hi = 40, 93
    while hi - lo > 1: q = (lo + hi) // 2; lo, hi = (q, hi) if save(f, a, q, speed=5) <= kb * 1024 else (lo, q)
    return save(f, a, lo, speed=5) // 1024, lo
def crisp(P, k, r=1.2): c = P[..., :3]; return np.concatenate([c + k * (c - cv2.GaussianBlur(c, (0, 0), r)), P[..., 3:]], -1).astype(np.float32)      # a phone draws fewer dots than its screen has and enlarges them: that softens the veins, this makes up for it
def picture(f, exposure=1.28):              # colour bled outwards, so that nothing dark shows where the live edge stands a hair outside; the edge itself is in the fourth channel
    p = G.exr(f + '.npy'); a = np.clip(p[..., 3:], 0, 1); c = look(p[..., :3] / np.maximum(a, 1e-3), exposure); k = (a[..., 0] > .6).astype(np.float32); m = c * k[..., None]; done = k > .5; o = np.where(done[..., None], c, m.sum((0, 1)) / k.sum())
    for s in (1.5, 3, 6, 12, 24, 48): w = cv2.GaussianBlur(k, (0, 0), s); need = ~done & (w > .02); o = np.where(need[..., None], cv2.GaussianBlur(m, (0, 0), s) / np.maximum(w, 1e-6)[..., None], o); done |= need
    return np.concatenate([o, a], -1)
def shade(f, amount, w, h, table=False):    # how much darker the ground gets, as a share of the page colour; .6 .. 1 is stretched to 0 .. 1
    x = G.lin(G.G)[None, None] * G.wall(f + '-w.npy', w, h, amount, table, ramp=False); return (G.srgb(np.clip(x, 0, 1)) / G.G - .6) / .4
def pool(L, n, m, N, M, wrap):              # fine points [n * m, 3] -> averages round N x M points
    g = np.nan_to_num(L.astype(np.float32)).reshape(n, m, 3); w = (g.sum(-1) > 0).astype(np.float32); md = 'wrap' if wrap else 'nearest'; s = (.45 * n / N, .45 * m / M); fl = lambda v: gaussian_filter1d(gaussian_filter1d(v, max(s[0], .01), axis=0, mode='nearest'), max(s[1], .01), axis=1, mode=md)
    b = fl(w); g = np.stack([fl(g[..., k]) for k in range(3)], -1) / np.maximum(b, 1e-3)[..., None]; i = np.linspace(0, n - 1, N).round().astype(int); j = (np.arange(M) * m // M) if wrap == 2 else np.linspace(0, m - 1, M).round().astype(int); return g[i][:, j].reshape(-1, 3)
