# Draws the fine surface maps the Cycles rose uses: forked petal veins, the soft ridges between them, leaf veins and the quilting between those.    python src/maps5.py <folder>
import numpy as np, math, sys, os
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as gf, zoom
N = 2048; O = sys.argv[1]; R = np.random.RandomState(3); ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
def lines(L, k=1.5):                    # [(points in 0..1, width px, strength)]
    m = int(N * k); im = Image.new('F', (m, m), 0); d = ImageDraw.Draw(im)
    for P, w, s in sorted(L, key=lambda l: np.max(l[2])):
        w = np.broadcast_to(w, len(P)); s = np.broadcast_to(s, len(P))
        for i in range(len(P) - 1): d.line([tuple(P[i] * m), tuple(P[i + 1] * m)], fill=float(s[i]), width=max(1, int(round(k * w[i]))))
    return np.asarray(im.resize((N, N), Image.BOX)).copy()
def save(n, a): Image.fromarray((np.clip(a, 0, 1)[::-1] * 255 + .5).astype(np.uint8)).save(f'{O}/{n}.png'); print(n, a.min().round(2), a.max().round(2), a.mean().round(3))      # row 0 of the array is the foot
def noise(s, seed): r = np.random.RandomState(seed); k = max(1, int(s / 3)); m = N // k; n = gf(r.randn(m, m), s / k); n = zoom(n, N / m, order=1)[:N, :N]; return n / n.std()
def petal():                            # veins fan out from the foot and fork again and again towards the lip
    L = []; c = np.array([0, -1.32])
    def run(a, l, sp, g, side):
        n = 26; end = l + (.34 + R.uniform(-.09, .09)) * (1 if g else .8); ls = np.linspace(l, end, n); a1 = a + side * sp * .5; wob = R.uniform(0, 6.28, 2); an = a + (a1 - a) * ss(0, 1, (ls - l) / (end - l) * 1.3) + .010 * np.sin(ls * 11 + wob[0]) + .006 * np.sin(ls * 27 + wob[1]); P = np.stack([np.sin(an) * ls, np.cos(an) * ls], 1) + c; L.append((P * .5 + .5, 6.5 * .70 ** g + 1.1, .95 * .84 ** g))
        if end < 2.5 and g < 6: [run(an[-1], end, sp / 2, g + 1, s) for s in (-1, 1)]
    k = 13; sp = 2.0 / k
    for i in range(k): run((i - (k - 1) / 2) * sp, .30, sp, 0, 0)
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N * 2 - 1; r = np.hypot(x, y + 1.32); a = np.arctan2(x, y + 1.32); v = lines(L); v = np.maximum(gf(v, 1.0), .75 * gf(v, 3.)); save('veins', v * (1 - .35 * ss(.8, 1.05, np.hypot(x, y))))
    f = np.zeros((N, N), np.float32)        # ridges: soft folds that follow the fan, never regular
    for q in range(26): k = R.uniform(7, 46); f += R.uniform(.4, 1) * (9 / k) ** .55 * np.sin(k * a + R.uniform(0, 6.28) + R.uniform(-1.2, 1.2) * np.sin(r * R.uniform(1, 4) + R.uniform(0, 6.28))) * np.exp(-((r - R.uniform(.5, 2.3)) / R.uniform(.3, .9)) ** 2)
    f = f / f.std() * .5 + .35 * noise(38, 7) + .16 * noise(13, 8); save('fan', .5 + .20 * f)
def leaf():                             # leaf space: x across, y from foot to tip; the rows of the mesh already slant, so the side veins are nearly level here
    y, x = np.mgrid[0:N, 0:N].astype(np.float32) / N; L = [(np.stack([.5 + .003 * np.sin(np.linspace(0, 9, 90)), np.linspace(0, 1, 90)], 1), np.linspace(26, 5, 90), 1.)]; q = np.zeros((N, N), np.float32); near = np.full((N, N), 9., np.float32)
    for s in (-1, 1):
        t0 = .03 + (.03 if s > 0 else 0)
        while t0 < .95:
            u = np.linspace(0, 1, 50); yy = t0 + .075 * u ** 1.3 + .010 * np.sin(u * 9 + t0 * 40); L.append((np.stack([.5 + s * u * .5, yy], 1), np.linspace(11, 3, 50), .85)); side = (x - .5) * s; uu = np.clip(side * 2, 0, 1); d = np.abs(y - np.interp(uu, u, yy)); near = np.where(side >= 0, np.minimum(near, d), near)
            for k in range(4): u0 = .22 + .19 * k + R.uniform(-.05, .05); w = np.linspace(0, 1, 18); L.append((np.stack([.5 + s * .5 * np.minimum(u0 + w * .16, 1), np.interp(u0, u, yy) + w * .055 + .006 * np.sin(w * 7 + k)], 1), 4., .5))
            t0 += R.uniform(.062, .088)
    v = lines(L); g = (np.stack(np.meshgrid(np.arange(72), np.arange(72)), -1).reshape(-1, 2) - 2) / 68; p = g + R.uniform(-.006, .006, g.shape)
    from scipy.spatial import cKDTree
    m = N // 2; yy, xx = np.mgrid[0:m, 0:m] / m; n1, n2 = [noise(18, s)[::2, ::2] for s in (1, 2)]; dd, _ = cKDTree(p).query(np.stack([xx + .005 * n1, yy + .005 * n2], -1).reshape(-1, 2), k=2); net = zoom((1 - ss(.0, .0030, dd[:, 1] - dd[:, 0])).reshape(m, m), 2, order=1); save('leaf', np.maximum(gf(v, 2.2), gf(net, 1.4) * .28))
    q = ss(0, .036, near) * (.55 + .45 * ss(0, .06, np.abs(x - .5))) + .10 * noise(24, 5) + .07 * gf(1 - net, 5) / .3; save('quilt', gf(q, 5) * .72 + .06)
petal(); leaf()
