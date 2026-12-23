# From light to picture: a soft film curve on the render, the page's ground behind it, darkened where the flower keeps the window off the wall.
# python src/grade5.py <render without ending> <picture.png> [exposure]
import cv2, numpy as np, sys
G = np.array([0xDD, 0xDF, 0xEA]) / 255
lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
def exr(f): return np.load(f).astype(np.float32)
def film(x, exposure=1.):               # straight in the middle, a long soft shoulder, colours bleach a little on the way to white, blacks stay open
    x = np.maximum(x * exposure, 0); k = .68; m = x.max(-1, keepdims=True); s = np.where(m > k, k + (1 - k) * (1 - np.exp(-(m - k) / (1 - k) * .92)), m); y = x * s / np.maximum(m, 1e-6); f = np.clip((m - .80) / 1.6, 0, 1) * .55; y = y + (s - y) * f; return y
def wall(f, w, h, a=1., table=False, ramp=True):
    b = exr(f)[..., :3]; k = max(2, len(b) // 40); b = b / np.maximum(np.median(np.concatenate([b[:k].reshape(-1, 3), b[:, :k].reshape(-1, 3), b[-k:].reshape(-1, 3), b[:, -k:].reshape(-1, 3)]), 0) if table else np.percentile(b.reshape(-1, 3), 97, 0), 1e-6); g = b.mean(-1, keepdims=True); b = g + (b - g) * (1.8 if table else 1)          # on the table the light that came through the petals shows a little more
    b = cv2.GaussianBlur(cv2.resize(b, (w, h), interpolation=cv2.INTER_CUBIC), (0, 0), w / (700 if table else 160)); t = 1. if table or not ramp else np.clip((np.linspace(0, 1, h) - .03) / .30, 0, 1)[:, None, None]; return 1 - a * (1 - np.clip(b, 0, 1)) * t * t * (3 - 2 * t)          # plain ground under the header
def picture(f, exposure=1., shade=.45, ground=True, table=False):
    p = exr(f + '.npy'); h, w = p.shape[:2]; a = np.clip(p[..., 3:], 0, 1); c = film(p[..., :3] / np.maximum(a, 1e-3), exposure); g = lin(G)[None, None] * wall(f + '-w.npy', w, h, shade, table); return srgb(np.clip(c * a + g * (1 - a), 0, 1)) if ground else (srgb(np.clip(c, 0, 1)), a, srgb(g))
def grain(x, k=.0028): r = np.random.RandomState(2); n = cv2.GaussianBlur(r.randn(*x.shape[:2]).astype(np.float32), (0, 0), .6); return x + k * n[..., None] * 2.2
def save(f, x): x = grain(x); cv2.imwrite(f, (np.clip(x, 0, 1)[..., ::-1] * 255 + np.random.RandomState(1).uniform(0, 1, x.shape[:2] + (1,))).clip(0, 255).astype(np.uint8))
if __name__ == '__main__': save(sys.argv[2], picture(sys.argv[1], *[float(v) for v in sys.argv[3:5]], table=len(sys.argv) > 5))
