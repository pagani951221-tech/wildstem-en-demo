# The rose of round 5, made for Cycles: 66 petals as fine polar meshes (rays from the middle of the petal to its rim) with a lip that is really rolled back, sepals, hip, stem with thorns, toothed leaves.
# python src/rose5.py <out.npz> <opening 0..1> [rays rings]        Units cm, y up like the page.
import numpy as np, math, sys, os, time
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates, gaussian_filter, zoom
PI = np.pi; GA = math.radians(137.508); NP = 66
ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
lerp = lambda a, b, t: a + (b - a) * t
deg = np.radians
def table(t, rows, xs):                     # smooth lookup down the first axis
    rows = np.array(rows, float); t = float(np.clip(t, xs[0], xs[-1])); i = min(len(xs) - 2, max(0, int(np.searchsorted(xs, t)) - 1)); h = xs[i + 1] - xs[i]; u = (t - xs[i]) / h
    m = lambda k: (rows[min(k + 1, len(xs) - 1)] - rows[max(k - 1, 0)]) / (xs[min(k + 1, len(xs) - 1)] - xs[max(k - 1, 0)]) * h
    return (2*u**3 - 3*u*u + 1) * rows[i] + (u**3 - 2*u*u + u) * m(i) + (3*u*u - 2*u**3) * rows[i + 1] + (u**3 - u*u) * m(i + 1)
# ---- how far a petal leans from upright, in degrees, at five places from foot to tip. Rows: heart .. outermost
SG = [0, .2, .42, .62, .82, 1]; KN = np.array([0, .25, .5, .75, 1.])
BUD = [[16, 2, -2, -8, -20], [30, 9, 0, -14, -34], [44, 16, 1, -26, -72], [54, 21, 1, -33, -90], [61, 24, 0, -36, -100], [65, 26, 0, -37, -104]]
FUL = [[14, 6, 1, -4, -6], [40, 20, 7, 0, 0], [58, 34, 18, 9, 7], [72, 49, 33, 24, 24], [84, 66, 54, 50, 56], [98, 84, 78, 78, 88]]
BLO = [[18, 9, 2, -4, -10], [47, 27, 12, 4, 0], [65, 44, 29, 22, 20], [78, 60, 48, 43, 46], [90, 78, 70, 71, 80], [103, 96, 95, 100, 112]]            # full blown
LEN = [2.25, 2.62, 3.05, 3.5, 3.95, 4.15]; WID = [1.0, 2.0, 3.0, 3.75, 4.45, 4.7]
def make(seed=52, turn=-2.66):
    R = np.random.RandomState(seed); jit = lambda a: R.uniform(-a, a); out = []
    for i in range(NP):
        s = i / (NP - 1); g = max(0, i - 58) / 7
        out.append(dict(i=i, s=s, th=i * GA + jit(.20) + turn, L=table(s, [[v] for v in LEN], SG)[0] * (1 + jit(.06)) * (1 - .10 * g), W=table(s, [[v] for v in WID], SG)[0] * (1 + jit(.08)), rb=.07 + .47 * s, hb=.44 * (1 - s),
            lean=jit(1) * (1.5 + 8 * s * s), cup=R.uniform(.6, 1.4), tw=jit(1), amp=R.uniform(.55, 1.4), tip=jit(1), ph=R.uniform(0, 6.28, 16), am=R.uniform(.5, 1, 16), roll=R.uniform(.50, 1.32), rl=R.uniform(.65, 1.45), h=R.rand(), h2=R.rand(), guard=g,
            fold=[(R.uniform(-2., 2.), R.uniform(.045, .13), R.choice([-1, 1]) * R.uniform(.012, .042)) for _ in range(R.randint(3, 9))], nick=[(R.uniform(-1.9, 1.9), R.uniform(.03, .08), R.uniform(.015, .05)) for _ in range(R.randint(0, 3 if s < .5 else 5))]))
    out[40]['W'] *= .90; out[61].update(amp=.35, fold=[], roll=.7)                     # their corners used to stick out
    return out
def grown(q, o):                            # petals in a bud are smaller, the hidden ones most of all; they stretch while it opens
    k = float(ss(-.12, .55, o)); g = lerp(.42 + .40 * ss(.25, .95, q['s']), 1, k); return dict(q, L=q['L'] * g, W=q['W'] * lerp(g * .92, 1, k), rb=q['rb'] * lerp(.80, 1, k))
WAY = [0, .096, .162, .213, .256, .294, .328, .360, .390, .420, .449, .479, .511, .546, .587, .641, .80, .923, .978, 1.034, 1.2]                              # what the visitor turns (0..1, even steps) -> how far the flower is along its way (bud 0, open .8, full blown 1.2). Measured, so that every step moves the petals equally far
def way(o): return float(np.interp(o, np.linspace(0, 1, len(WAY)), WAY))
def opened(q, w):                           # 0 bud .. 1 open .. 2 full blown, the outer petals first
    s = q['s']; return float(ss(0, 1, w ** 1.15 * 1.75 - .75 * (1 - s)) + ss(0, 1, (w - .80 - .10 * (1 - s)) / .30))
def outline(q, a):                          # distance from the middle of the petal to its rim, a = 0 towards the tip
    L, W, s = q['L'], q['W'], q['s']; t = np.linspace(0, 1, 400); tm = .60; claw = .16
    lo = claw + (1 - claw) * np.sin(np.clip(t / tm, 0, 1) * PI / 2) ** 2.0; hi = np.sqrt(np.maximum(1 - (np.clip(t - tm, 0, 1) / (1 - tm)) ** 2.15, 0)); hw = W / 2 * np.where(t < tm, lo, hi); hw[0] = 0
    y = t * L; px = np.concatenate([-hw[::-1], hw[1:]]); py = np.concatenate([y[::-1], y[1:]]); y0 = q['y0'] = .56 * L; an = np.unwrap(np.arctan2(px, py - y0)); r = np.hypot(px, py - y0); an = an - an[len(an) // 2] ; an, r = (an, r) if an[-1] > an[0] else (an[::-1], r[::-1])
    b = (a % (2 * PI)); b = np.where(b > PI, b - 2 * PI, b); k = np.where(b >= 0, b - PI, b + PI); rr = np.interp(k, an, r); f = ss(2.3, 1.2, np.abs(b))          # an runs from the tip round the foot to the tip
    p = q['ph']; rr = rr * (1 + f * (.016 * np.sin(2 * b + p[0]) + .013 * np.sin(3 * b + p[1]) + .009 * np.sin(5 * b + p[2]) + .005 * np.sin(9 * b + p[3])))
    rr = rr + f * L * (.016 + .02 * q['tip']) * np.exp(-(b / .20) ** 2)                                        # a small point, or a small notch
    for c, w, d in q['nick']: rr = rr - f * d * np.exp(-((b - c) / w) ** 2) * (.35 + .65 * s)
    return rr
def base(q, e, x, y, fine=False):                       # the sheet before its lip is rolled. Returns points; the back of the petal looks away from the heart
    s, L = q['s'], q['L']; n = 90; l = np.linspace(0, 1, n + 1); b = deg(lerp(table(s, BUD, SG), table(s, FUL, SG), e) if e <= 1 else lerp(table(s, FUL, SG), table(s, BLO, SG), e - 1)); e = min(e, 1); b[1:] += deg(q['lean']) * e; loose = q.get('loose', 0); B = np.array([table(v, b[:, None], KN)[0] for v in l])
    cum = lambda f: np.concatenate([[0], np.cumsum((f[1:] + f[:-1]) / 2)]) * L / n; rho = q['rb'] + cum(np.sin(B)); z = q['hb'] + cum(np.cos(B)); t = y / L
    f, g, be = [np.interp(t, l, v) for v in (rho, z, B)]; ov = np.maximum(t - 1, 0) * L; f = f + ov * math.sin(B[-1]); g = g + ov * math.cos(B[-1]); un = np.minimum(t, 0) * L; f = f + un * math.sin(B[0]); g = g + un * math.cos(B[0])
    fl = lerp(ss(deg(28), deg(80), be) * ss(.05, .6, e), 1.25, loose); rad = np.maximum(f, .13); ph = x / rad; lim = 3.0; ph = lim * np.tanh(ph / lim); X = x / (q['W'] / 2); up = ss(.05, .55, t); p = q['ph']; am = q['am']; an = np.arctan2(x, y - .56 * L); rr = np.clip(np.hypot(X, (t - .56) / .47), 0, 1.3)
    d = -(.03 + .055 * fl * q['cup']) * (1 + 3.0 * loose) * x * x * up * lerp(.3, 1, e)                                            # spoon
    d = d + (.055 + .025 * s) * x * ss(0, .4, t)                                                             # one edge lies under the next petal, the other over it
    w = (.010 + .085 * ss(.25, 1, s)) * lerp(.25, 1, e) * q['amp']
    d = d + w * rr ** 3 * up * sum(am[4 + j] * c * np.sin(k * an + p[4 + j]) for j, (k, c) in enumerate([(2, 1.1), (3, .9), (4, .6), (6, .35), (9, .16)]))      # the rim waves
    d = d + (.012 + .055 * s) * up * lerp(.3, 1, e) * (np.sin(1.35 * x + p[10]) * np.sin(1.1 * y + p[11]) + .5 * np.sin(2.3 * x + p[12] + 1.2 * y) * am[12])          # it is never a clean curve
    d = d + (.012 + .020 * s) * np.exp(-(x / (.14 + .16 * t)) ** 2) * ss(.05, .3, t) * (1 - ss(.40, .85, t))                                                       # the middle rib stands out at the back
    d = d + .06 * s * q['tw'] * X * t * e
    if fine:                                # creases from lying folded in the bud, and a rim that is never smooth
        edge = ss(.52, 1., rr) * up; sm = .06 + .94 * s
        for c, wd, h in q['fold']: d = d + edge * h * 1.35 * sm * lerp(.06, 1, e) * np.exp(-((an - c) / wd) ** 2)
        k = .5 + .5 * np.sin(2 * an + p[6]) * np.sin(3 * an + p[7]); d = d + ss(.70, 1.02, rr) * up * (.006 + .016 * s) * lerp(.3, 1, e) * k * ss(0, .3, s) * (np.sin(17 * an + p[8] + 2 * np.sin(3 * an)) + .7 * np.sin(27 * an + p[9] + 2 * np.sin(4 * an + 1)) + .4 * np.sin(41 * an + p[3]))
        fr = .5 + .5 * np.sin(2 * an + p[4] + np.sin(5 * an + p[5])); d = d + ss(.80, 1.03, rr) ** 2 * up * (.001 + .026 * s) * lerp(.15, 1, e) * q['amp'] * fr * (np.sin(9 * an + p[12] + 1.5 * np.sin(2 * an)) + .6 * np.sin(14 * an + p[1] + np.sin(5 * an)))          # a little frill in the last few millimetres
    N0, N1 = np.cos(be), -np.sin(be); f2 = f + d * N0; g2 = g + d * N1; A = q['th'] + ph + .75 * (1 - e) * s * ss(.45, 1.05, t) ** 1.5; c, sn = math.cos(q['th']), math.sin(q['th'])
    shell = np.stack([f2 * np.sin(A), g2, f2 * np.cos(A)], -1); flat = np.stack([f2 * sn + x * c, g2, f2 * c - x * sn], -1); return lerp(shell, flat, (fl * .62)[..., None])
def warp(p, o):                             # folds the whole heart together, so neighbours crease in parallel and never cross; and it sits a little beside the middle
    r = np.hypot(p[..., 0], p[..., 2]); a = np.arctan2(p[..., 0], p[..., 2]); y = p[..., 1]; up = ss(.5, 2.4, y); q = max(o, .15) ** .7; near = np.exp(-(r / 1.9) ** 4) * up * ss(0, .35, r)
    k = q * near * (.13 * np.sin(2 * a + 1.0 + 1.6 * r) + .075 * np.sin(3 * a + 2.6 - 2.0 * r) + .035 * np.sin(5 * a + 1.3 + 2.1 * r)); a2 = a + q * near * (.20 * np.sin(2 * a + 2.0 * r + .4) + .10 * np.sin(3 * a - 2.4 * r + 1)); r2 = r * (1 + k); y2 = y + q * near * .07 * np.sin(3 * a + 2 * r) - q * .12 * np.exp(-(r / .7) ** 2) * up
    off = q * np.exp(-(r / 2.0) ** 2) * up; return np.stack([r2 * np.sin(a2) + .16 * off, y2, r2 * np.cos(a2) - .10 * off], -1)
def pinch(p, k):                            # the closed bud is the just opening one drawn together: narrow, twisted and pointed. A smooth bend of space, so nothing can cross
    y = p[..., 1]; r = np.hypot(p[..., 0], p[..., 2]) * (1 - k * (.17 + .50 * ss(1.5, 3.3, y))); a = np.arctan2(p[..., 0], p[..., 2]) + k * .9 * ss(1.0, 3.3, y); return np.stack([r * np.sin(a), y + k * .42 * ss(1.3, 3.2, y), r * np.cos(a)], -1)
def lipsize(q, e, a):                       # how much of the rim turns back (cm) and how far round (radians): most of it a little, a few stretches a lot, in places nothing
    s, p, am = q['s'], q['ph'], q['am']; b = np.where(a > PI, a - 2 * PI, a); f = ss(2.45, 1.55, np.abs(b)); k = (q['roll'] - .50) / .82; e = min(e, 1)
    n = .5 + .5 * np.sin(np.sin(2 * b + p[13]) * 1.3 + am[14] * np.sin(3 * b + p[14]) + .6 * am[15] * np.sin(5 * b + p[15]) + .4 * np.sin(9 * b + p[9]) + p[2]); side = ss(.75, 1.5, np.abs(b))
    lam = table(s, [[.16], [.24], [.34], [.46], [.62], [.74]], SG)[0] * q['rl'] * (.62 + .62 * n) * lerp(.30, 1, e); turn = 14 + 46 * ss(.30, .85, n) * (.35 + k) + 62 * k ** 2.2 * ss(.62, .95, n) * (.4 + .6 * side)
    return lam * f + .02, np.clip(deg(turn) * (.75 + .45 * s) * ss(.02, .30, n) * lerp(.34, 1, e), .03, 2.6) * (.15 + .85 * f)
def polar(q, na, nr):
    a = np.arange(na) / na * 2 * PI; k = np.linspace(0, 1, nr + 1)[1:]; r = 1 - (1 - k) ** 1.55; R = outline(q, a); x = r[:, None] * R * np.sin(a); y = q['y0'] + r[:, None] * R * np.cos(a); return a, r, R, x, y
def normals(P):                             # of a polar grid [ring, ray]; pointing to the back of the petal
    da = np.roll(P, -1, 1) - np.roll(P, 1, 1); dr = np.gradient(P, axis=0); n = np.cross(da, dr); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9); return n
def smooth(D, k):                           # spreads a field over the petal; round the rays it closes on itself
    for _ in range(k): E = np.concatenate([0 * D[:1] + D[0].mean(0), D, D[-1:]]); D = (E[:-2] + E[2:] + np.roll(D, 1, 1) + np.roll(D, -1, 1) + 2 * D) / 6
    return D
CA, CR = 64, 16                             # the grid on which petals push each other
class Shell:                                # closed petals lie on each other like the skins of an onion: how far out the flower reaches in every direction seen from its middle (a round map, the top of the bud in its centre)
    def __init__(s, c, n=150): s.c, s.n, s.M = np.array(c), n, np.zeros((n, n))
    def at(s, P): v = P - s.c; r = np.linalg.norm(v, axis=-1); t = np.arccos(np.clip(v[..., 1] / r, -1, 1)); a = np.arctan2(v[..., 0], v[..., 2]); return r, np.stack([t * np.sin(a), t * np.cos(a)]) / 3.0 * s.n / 2 + s.n / 2 - .5
    def over(s, P, hold, eps):              # the same petal, eased outwards where it would lie under the skin
        r, g = s.at(P); E = map_coordinates(s.M, g, order=1); E = np.where(E > 0, E + eps, 0); k = .008; d = np.where(E > 0, k * np.log1p(np.exp(np.clip((E - r) / k, -50, 50))), 0); d = np.maximum(smooth(d, 6), E - r) * hold; return s.c + (P - s.c) * ((r + d) / r)[..., None]
    def add(s, P, N):                       # only where the petal faces outwards; at a slant the reading would jump
        F = np.stack([zoom(np.concatenate([P[..., i], P[:, :1, i]], 1), (5, 5), order=1) for i in range(3)], -1); D = np.stack([zoom(np.concatenate([N[..., i], N[:, :1, i]], 1), (5, 5), order=1) for i in range(3)], -1); r, g = s.at(F); ok = (((F - s.c) / r[..., None]) * D).sum(-1) > .30; g = np.clip(np.round(g[:, ok]), 0, s.n - 1).astype(int)
        a, b = np.zeros((2, s.n, s.n)); np.add.at(a, (g[0], g[1]), r[ok]); np.add.at(b, (g[0], g[1]), 1); w = gaussian_filter((b > 0).astype(float), .8); m = gaussian_filter(np.where(b > 0, a / np.maximum(b, 1), 0), .8) / np.maximum(w, 1e-6); s.M = np.where(w > .25, np.maximum(s.M, m), s.M)
def settle(Q, w, eps=.022, reach=.55, rounds=26, say=True):     # from the heart outwards: a petal that would cut one further in is eased outwards until it lies on it. Returns arrows, rings x rays x 3
    eps = eps * lerp(.45, 1, ss(0, .5, w)); G = [polar(q, CA, CR) for q in Q]; E = [opened(q, w) for q in Q]; B = []; D = []; worst = []; onion = Shell((0, 1.0, 0))
    for i, q in enumerate(Q):
        a, r, R, x, y = G[i]; e = E[i]; hold = ss(.08, .30, y / q['L']); d = np.zeros((CR, CA)); P00 = base(q, e, x, y); shut = float(ss(.55, .25, e)); P0 = P00 + (onion.over(P00, hold, eps) - P00) * shut if shut > 0 else P00; N0 = normals(P0); lam, phi = lipsize(q, e, a); last = 9
        for it in range(rounds):
            P = P0 + N0 * d[..., None]; p = P.reshape(-1, 3); lo, hi = p.min(0) - reach, p.max(0) + reach; push = np.zeros(CR * CA)
            for T, V, M, H, mn, mx, rim in B:
                if (mn > hi).any() or (mx < lo).any(): continue
                dist, c = T.query(p, distance_upper_bound=reach); ok = np.nonzero(dist < reach)[0]
                if not len(ok): continue
                v = p[ok] - V[c[ok]]; sd = (v * M[c[ok]]).sum(1); side = np.sqrt(np.maximum(dist[ok] ** 2 - sd ** 2, 0)); need = eps + H[c[ok]] - sd; f = (need > push[ok]) & (side < np.where(rim[c[ok]], .05, .12 + .3 * np.abs(sd))) & ((N0.reshape(-1, 3)[ok] * M[c[ok]]).sum(1) > .25); push[ok[f]] = need[f]
            u = np.minimum(push.reshape(CR, CA), .30) * (hold > .7);          # the feet stay where they grow, nobody sees them
            last = u.max()
            if last < .006: break
            m = u.copy()
            for _ in range(12): E2 = np.concatenate([0 * m[:1] + m[0].max(), m, m[-1:]]); m = np.maximum(m, .975 * (E2[:-2] + E2[2:] + np.roll(m, 1, 1) + np.roll(m, -1, 1)) / 4)          # a petal is stiff: it gives way over a centimetre, not in one spot
            d = d + smooth(m, 10) * hold
        worst.append(last); P = P0 + N0 * d[..., None]; D.append(P - P00); shut > .5 and onion.add(P, normals(P)); keep = (1 - r)[:, None] * R; rr = lam / np.maximum(phi, .3); H = rr * (1 - np.cos(np.minimum(phi, PI))) * ss(1, .25, keep / np.maximum(lam, .03)) * .6 * lerp(.35, 1, ss(0, .5, w)); there = keep > np.maximum(lam - rr * np.minimum(phi, 1.4), 0) * .9
        V = P[there]; B.append((cKDTree(V), V, normals(P)[there], H[there], V.min(0), V.max(0), (np.arange(CR)[:, None] * np.ones((1, CA)) >= CR - 3)[there]))
    if say: print('settled w=%.2f: moved %s, left over %.3f (%d petals above .02)' % (w, np.round([np.linalg.norm(d, axis=-1).max() for d in D[::8]], 2).tolist(), max(worst), sum(v > .02 for v in worst)), flush=True)
    return np.array(D)
def petal(q, o, d, na, nr, bead=5, shut=0.):         # the finished sheet: rings x rays x 3, and what the skin needs to know about every point
    e = opened(q, o); a, r, R, x, y = polar(q, na, nr); P = base(q, e, x, y, True)
    if d is not None:
        k = 1 - (1 - np.clip(r, 0, 1)) ** (1 / 1.55); yy = np.broadcast_to((k * CR - 1)[:, None], x.shape); xx = np.broadcast_to((a / (2 * PI) * CA)[None], x.shape); D = np.concatenate([np.roll(d[:1], CA // 2, 1), 0 * d[:1] + d[0].mean(0), d]); D = np.concatenate([D[:, -3:], D, D[:, :3]], 1); P = P + np.stack([map_coordinates(D[..., c], [yy + 2, xx + 3], order=3, mode='nearest') for c in range(3)], -1)          # the middle of the petal belongs to all its rays
    P = P if 'loose' in q else pinch(warp(P, o), shut); N = normals(P); T = np.gradient(P, axis=0); T /= np.maximum(np.linalg.norm(T, axis=-1, keepdims=True), 1e-9); w = np.exp(-(np.arange(-9, 10) / (na / 64)) ** 2); w /= w.sum(); soft = lambda v: (lambda m: m / np.maximum(np.linalg.norm(m, axis=-1, keepdims=True), 1e-9))(sum(c * np.roll(v, k, 1) for c, k in zip(w, range(-9, 10)))); T, N = soft(T), soft(N)
    lam, phi = lipsize(q, e, a); edge = (1 - r)[:, None] * R; u = np.clip((lam - edge) / lam, 0, 1); F = phi * u ** 1.75; step = np.linalg.norm(np.diff(P, axis=0), axis=-1); out = P.copy()
    for k in range(1, nr):                  # bend the last bit back: same length, turned a little more at every step
        f = (F[k] + F[k - 1])[:, None] / 2; t = T[k] + T[k - 1]; n = N[k] + N[k - 1]; t /= np.linalg.norm(t, axis=-1, keepdims=True); n -= t * (n * t).sum(-1, keepdims=True); n /= np.linalg.norm(n, axis=-1, keepdims=True); out[k] = np.where((u[k] > 0)[:, None], out[k - 1] + step[k - 1][:, None] * (t * np.cos(f) + n * np.sin(f)), P[k])
    b = (.0035 + .0022 * q['s']) * (1 + .35 * np.sin(4 * a + q['ph'][0]))[:, None]; L = [out]; t, n = T[-1], N[-1]; n = n - t * (n * t).sum(-1, keepdims=True); n /= np.linalg.norm(n, axis=-1, keepdims=True); c = out[-1]; f = F[-1][:, None]
    for k in range(bead): f = f + (.5 if k == 0 else 1) * deg(300 / bead); c = c + b * .95 * (t * np.cos(f) + n * np.sin(f)); L.append(c[None])                 # and it ends in a thin round hem, not in a cut
    P = np.concatenate(L); pad = lambda v: np.concatenate([v, np.repeat(v[-1:], bead, 0)]); o1 = np.ones_like(x)
    return P, dict(t=pad(y / q['L']), e=np.concatenate([edge, np.zeros((bead, na))]), X=pad(x / (q['W'] / 2)), s=pad(o1 * q['s']), h=pad(o1 * q['h']), h2=pad(o1 * q['h2']), g=pad(o1 * q['guard']))
# drops of water, each tied to a place on a petal so that it travels with it: petal, ring 0..1, ray, radius
WET = [(61, 0.517, 0.049, 0.105), (61, 0.8, 0.0, 0.06), (61, 0.5, 6.16, 0.038), (61, 0.767, 0.614, 0.03), (61, 0.617, 0.393, 0.05), (61, 0.75, 0.859, 0.045), (61, 0.567, 1.055, 0.028), (56, 0.45, 0.417, 0.12), (56, 0.683, 0.368, 0.07), (56, 0.183, 4.688, 0.034), (56, 0.883, 5.792, 0.044), (56, 0.2, 1.473, 0.052), (56, 0.633, 0.933, 0.03), (59, 0.5, 5.031, 0.095), (59, 0.183, 4.835, 0.055), (59, 0.5, 5.841, 0.04), (59, 0.133, 4.786, 0.028), (54, 0.667, 5.841, 0.075), (54, 0.783, 5.817, 0.036), (54, 0.567, 0.147, 0.03), (45, 0.5, 0.589, 0.06), (45, 0.483, 0.0, 0.032), (53, 0.867, 0.957, 0.04), (49, 0.583, 5.424, 0.055), (49, 0.333, 0.123, 0.03)]
def drop(P, N, r, k, n=20, m=36):          # a flattened cap, not quite round
    c = math.radians(82 - 90 * min(r, .10)); th = np.linspace(0, c, n)[:, None]; a = np.arange(m) / m * 2 * PI; w = 1 + .10 * np.sin(2 * a + k) + .06 * np.sin(3 * a + 2 * k); x = np.sin(th) / math.sin(c) * r * w * np.sin(a); y = np.sin(th) / math.sin(c) * r * w * np.cos(a); z = (np.cos(th) - math.cos(c)) / math.sin(c) * r * .92 - .004
    u = np.cross(N, [.3, .9, .2]); u /= np.linalg.norm(u); v = np.cross(N, u); return P + u * x[..., None] + v * y[..., None] + N * (z * np.ones_like(x))[..., None]
def flower(o, na=128, nr=32, seed=52, D=None):
    w = way(o); o = max(w, .17); shut = float(ss(.17, .05, w)); Q = [grown(q, o) for q in make(seed)]; D = settle(Q, o) if D is None else D; return join([petal(q, o, d, na, nr, shut=shut) for q, d in zip(Q, D)], na, nr)
def join(L, na, nr):                        # petals and their drops as one mesh each
    V, A, F, b = [], {}, [], 0; dP, dF, db = [], [], 0
    for i_, (P, at) in enumerate(L):
        m = P.shape[0]; NI = -normals(P[:nr])
        for j, (i, k, an, rad) in enumerate(WET):
            if i == i_: at_ = (int(k * nr), int(an / 2 / PI * na) % na); w = drop(P[at_], NI[at_], rad, j); dP.append(w.reshape(-1, 3)); dF.append(quads(*w.shape[:2], db, True)); db += w.shape[0] * w.shape[1]
        c = P[0].mean(0); V += [c[None], P.reshape(-1, 3)]
        for k, v in at.items(): A.setdefault(k, []).extend([[v[0].mean()], v.reshape(-1)])
        i = np.arange(m * na).reshape(m, na) + b + 1; j = np.roll(i, -1, 1); F.append(np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4)); z = np.full(na, b); F.append(np.stack([z, i[0], j[0], z], -1)); b += m * na + 1
    return dict(P=np.concatenate(V), F=np.concatenate(F), dP=np.concatenate(dP), dF=np.concatenate(dF), **{k: np.concatenate(v) for k, v in A.items()})
# ---- all petals laid out on a table in the order they open, the small ones of the heart in the middle
def rest(P, up):                            # turns a petal until it lies on three of its own points; up = hollow side up
    from scipy.spatial import ConvexHull
    X = P.reshape(-1, 3)[::3]; m = P.reshape(-1, 3).mean(0); F = -normals(P).mean((0, 1)); F /= np.linalg.norm(F); H = ConvexHull(X); T = X[H.simplices]; n = H.equations[:, :3]; h = -(n @ m + H.equations[:, 3]); foot = m + n * h[:, None]
    side = np.stack([(np.cross(T[:, (k + 1) % 3] - T[:, k], foot - T[:, k]) * n).sum(-1) for k in range(3)]); ok = (side > -1e-9).all(0) | (side < 1e-9).all(0); lean = -(n @ F) * (1 if up else -1); ok &= lean > .35
    if not ok.any(): ok = lean > .35
    k = np.nonzero(ok)[0]; k = k[np.argmin(h[k] - .25 * lean[k])]; u = -n[k]; x = np.cross(u, [.2, .1, 1.]); x /= np.linalg.norm(x); R = np.stack([x, u, np.cross(x, u)]); q = (P - m) @ R.T; q[..., 1] += h[k]; return q
def laid(na, nr, seed=52):                  # list of petals like petal() gives them
    rs = np.random.RandomState(11); out = []; Q = make(seed); C = np.zeros((NP, 2)); r = np.zeros(NP)
    for i, q in enumerate(Q):
        q = dict(grown(q, .8), loose=.12 + .42 * rs.rand(), th=0., lean=0.); P, at = petal(q, .8, None, na, nr); P = rest(P, rs.rand() < .62); d = P[nr - 1, 0] - P[nr - 1, na // 2]; a = math.atan2(d[0], d[2]); t = i * GA + rs.uniform(-.7, .7); c, n = math.cos(t - a), math.sin(t - a); P = np.stack([P[..., 0] * c + P[..., 2] * n, P[..., 1], P[..., 2] * c - P[..., 0] * n], -1)
        w = np.ptp(P.reshape(-1, 3), 0); mid = (P.reshape(-1, 3).min(0) + P.reshape(-1, 3).max(0)) / 2; P = P - [mid[0], 0, mid[2]]; r[i] = np.sqrt(w[0] * w[2]) / 2; out.append([P, at])
    R0 = np.sqrt(np.cumsum(r ** 2) - r ** 2 * .5) * 1.10; C = np.stack([R0 * np.sin(np.arange(NP) * GA), R0 * np.cos(np.arange(NP) * GA)], -1)
    for _ in range(400):                    # nobody lies on anybody
        d = C[:, None] - C[None]; l = np.linalg.norm(d, axis=-1) + np.eye(NP) * 9; o = np.maximum((r[:, None] + r[None]) * 1.03 + .10 - l, 0) * (1 - np.eye(NP)); C += (d / l[..., None] * o[..., None]).sum(1) * .25; C *= .9995
    for i in range(NP): out[i][0] = out[i][0] + [C[i, 0], 0, C[i, 1]]
    return out
# ---- the green parts
def axis(t): return np.stack([.055 * t + .10 * np.sin(t * .33), -t, .03 * t + .12 * np.sin(t * .21 + .5) - .06], -1)      # stem centre line, t = cm below the flower
def quads(n, m, b=0, wrap=False):
    i = np.arange(n * m).reshape(n, m) + b; j = np.roll(i, -1, 1) if wrap else i[:, 1:]; i = i if wrap else i[:, :-1]; return np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4)
def tube(C, r, na=28):                      # C n x 3, r n
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); u = np.cross(T, [.3, .1, 1.]); u /= np.linalg.norm(u, axis=1, keepdims=True); v = np.cross(T, u); a = np.arange(na) / na * 2 * PI; return C[:, None] + r[:, None, None] * (u[:, None] * np.cos(a)[None, :, None] + v[:, None] * np.sin(a)[None, :, None])
def sepal(j, o, pet=None, n=120, m=25):
    rs = np.random.RandomState(70 + j); a = j * 4 * PI / 5 + .97; e = float(ss(0, .45, o)); L = 3.0 * (1 + rs.uniform(-.12, .14)); t = np.linspace(0, 1, n); l = np.linspace(0, 1, 61)
    b0 = deg([62, 26, 2, -9, 12]); b1 = deg([92, 108 + rs.uniform(-12, 12), 122 + rs.uniform(-14, 14), 146 + rs.uniform(-18, 18), 150 + rs.uniform(-20, 40)]); B = np.array([table(v, lerp(b0, b1, e)[:, None], KN)[0] for v in l]); cum = lambda f: np.concatenate([[0], np.cumsum((f[1:] + f[:-1]) / 2)]) * L / 60
    f, g, be = [np.interp(t, l, v)[:, None] for v in (lerp(.72, .58, e) + cum(np.sin(B)), -.10 + cum(np.cos(B)), B)]; w = .47 * (1 - t) ** 1.05 * (1 + .5 * np.sin(PI * np.clip(t / .45, 0, 1))) + .035 * (1 - t) + .012
    lobe = np.zeros((n, 2))
    if j % 5 in (0, 1, 3):                  # three of the five carry narrow side lobes
        for sd in ((0, 1) if j % 5 != 3 else (0,)):
            for c in rs.uniform(.22, .62, 3): lobe[:, sd] += rs.uniform(.16, .34) * np.exp(-((t - c) / .016) ** 2)
    U = np.linspace(-1, 1, m)[None]; hw = w[:, None] + np.where(U < 0, lobe[:, :1], lobe[:, 1:]) * np.abs(U) ** 3; x = U * hw; wob = .05 * np.sin(9 * t + j)[:, None] * e; d = .06 + (.30 if e < .5 else .30 * (1 - 2 * e)) * x * x + wob - .05 * np.exp(-(U / .16) ** 2) * (1 - t[:, None]); y = np.abs(U) ** 3 * np.where(U < 0, lobe[:, :1], lobe[:, 1:]) * .8
    f2 = f + d * np.cos(be) + y * np.sin(be); g2 = g - d * np.sin(be) + y * np.cos(be); ph = x / np.maximum(f, .5) * (1 - .6 * e); A = a + ph; sx = x * .6 * e
    if pet is not None and e < .9:          # how far the petals reach at this height and direction; the sepal keeps just outside
        k = (pet[:, 1] > -.3) & (pet[:, 1] < g2.max() + .3); q = pet[k]; ia = ((np.arctan2(q[:, 0], q[:, 2]) / (2 * PI)) % 1 * 72).astype(int) % 72; iy = np.clip(((q[:, 1] + .3) / .12).astype(int), 0, 59); M_ = np.zeros((60, 72)); np.maximum.at(M_, (iy, ia), np.hypot(q[:, 0], q[:, 2])); M_ = np.maximum(M_, np.maximum(np.roll(M_, 1, 1), np.roll(M_, -1, 1)))
        M_ = gaussian_filter(M_, (1.2, 1.5), mode=('nearest', 'wrap')); mr = map_coordinates(M_, [(g2 + .3) / .12 - .5, (A / (2 * PI) % 1) * 72 - .5], order=1, mode='grid-wrap') + .05; f2 = lerp(np.maximum(f2, mr * ss(-.05, .5, g2)), f2, float(ss(.25, .9, e)))
    return np.stack([f2 * np.sin(A) + sx * math.cos(a), g2, f2 * np.cos(A) - sx * math.sin(a)], -1), np.broadcast_to(t[:, None], x.shape), np.broadcast_to(U, x.shape)
LEAF = []
for li, (t0, az, up, sc) in enumerate([(4.6, 1.35, .62, 1.0), (8.3, 1.35 + 2.6, .5, 1.12), (12.6, 1.35 + 5.0, .55, 1.05)]):
    rs = np.random.RandomState(100 + li); o_ = axis(np.array(t0)); D_ = np.array([math.sin(az) * math.cos(up), math.sin(up), math.cos(az) * math.cos(up)]); S_ = np.cross([0, 1, 0], D_); S_ /= np.linalg.norm(S_); N_ = np.cross(D_, S_)
    for k, (al, sd, ln, wd) in enumerate([(2.2, 1, 3.0, 1.9), (2.2, -1, 2.8, 1.8), (4.3, 1, 3.7, 2.4), (4.3, -1, 3.9, 2.5), (5.6, 0, 4.7, 3.0)]): LEAF.append(dict(o=o_, D=D_, S=S_, N=N_, al=al * sc, sd=sd, L=ln * sc * (1 + rs.uniform(-.08, .08)), W=wd * sc, ph=rs.uniform(0, 6.28, 6), fold=rs.uniform(.18, .42), drop=rs.uniform(.5, 1.2), twist=rs.uniform(-.25, .25), h=rs.rand()))
for k, q in enumerate(LEAF): q['h'] = (.62 if k < 5 else 0) + .38 * q['h']; q['curl'] = {0: -1.1, 3: 2.2, 9: -2.3, 12: 2.0}.get(k, 0)          # the leaf next to the flower is young and light, the others dark; a few turn over towards the tip
def rachis(q, a): return q['o'] + q['D'] * np.asarray(a)[..., None] - np.array([0, 1, 0]) * (.022 * np.asarray(a) ** 2)[..., None] + q['S'] * (.05 * np.sin(a))[..., None]
def leaflet(q, n=241, m=49, whole=False):   # rows run slantwise to the edge like the side veins do, and end in teeth. whole: the outline over the tips of the teeth, for the page
    o = rachis(q, q['al']); d = q['D'] * (1 if q['sd'] == 0 else .55) + q['S'] * q['sd'] * .95 - np.array([0, 1, 0]) * .12; d /= np.linalg.norm(d); s = np.cross(q['N'], d); s /= np.linalg.norm(s); nn = np.cross(d, s); L = q['L']; t = np.linspace(0, 1, n)[:, None]; U = np.linspace(-1, 1, m)[None]; au = np.abs(U)
    w = q['W'] / 2 * np.sin(PI * np.clip(t, 1e-4, 1) ** .80) ** .80 * (1 - .15 * t); k = 23 if L > 3.4 else 19; f = (t * k + .13 * np.sin(7 * t + q['ph'][2]) + np.where(U < 0, .4, 0)) % 1; tooth = .5 if whole else (f ** 1.25 - .5) * ss(1, .985, f); dep = .085 * (1 + .3 * np.sin(11 * t + q['ph'][3])) * ss(0, .06, t) * ss(1, .93, t)
    x = U * (w + tooth * dep * au ** 6 * 1.3); l = t * L + .18 + .34 * au ** 1.2 * w * (1 - t) + tooth * dep * au ** 6 * 1.1; z = q['fold'] * np.abs(x) * (1 - .3 * t) + .10 * np.sin(l * 1.9 + q['ph'][0]) * np.abs(x) + .055 * np.sin(l * 3.3 + q['ph'][1] + np.sign(U)) * np.abs(x) + q['twist'] * x * t; c = q['curl'] * ss(.25, 1, t); x, z = x * np.cos(c) - z * np.sin(c), x * np.sin(c) + z * np.cos(c) - q['drop'] * .051 * l * l
    return o + d * l[..., None] + s * x[..., None] + nn * z[..., None], np.stack([.5 + .5 * U * np.ones_like(t), t * np.ones_like(U)], -1)
def greens(o, pet=None, STEM=27.):
    parts = []; add = lambda k, P, u, h=0., wrap=False: parts.append((k, P, u, h, wrap)); full = lambda P, w=1.: np.stack(np.meshgrid(np.linspace(0, 1, P.shape[1]), np.linspace(0, w, P.shape[0])), -1)
    for j in range(5): P, t, U = sepal(j, o, pet); add(1, P, np.stack([.5 + .5 * U, t], -1), (j * .37) % 1)
    prof = np.array([[.01, .20], [.30, .16], [.50, .07], [.60, -.05], [.52, -.17], [.48, -.34], [.53, -.55], [.55, -.78], [.49, -1.0], [.36, -1.2], [.25, -1.36], [.215, -1.6]]); l = np.linspace(0, 1, 12); v = np.linspace(0, 1, 60); r, y = [np.array([table(x, prof[:, k:k + 1], l)[0] for x in v]) for k in (0, 1)]; P = tube(axis(-y), r, 48); P[:, :, 1] = y[:, None]; add(2, P, full(P), 0, True)
    ty = np.linspace(1.5, STEM, 220); r = .212 + .012 * np.sin(ty * 1.7) + .03 * ty / STEM + sum(.05 * np.exp(-((ty - q['al'] * 0 - t0) / .16) ** 2) for t0, q in zip((4.6, 8.3, 12.6), LEAF[::5])); P = tube(axis(ty), r, 32); add(3, P, full(P, 6), 0, True)
    rs = np.random.RandomState(8)
    for t0 in (2.9, 3.7, 6.1, 7.2, 9.6, 11.3, 14.5, 17.2):      # thorns: a flat foot, bent downwards
        az = rs.uniform(0, 6.28); u = np.linspace(0, 1, 26); dr = np.array([math.sin(az), 0, math.cos(az)]); L = rs.uniform(.42, .62); C = axis(np.array(t0)) + dr * (.17 + L * u)[:, None] - np.array([0, 1, 0]) * (.34 * L * u ** 2.2)[:, None]; P = tube(C, .105 * (1 - u) ** 1.15 + .004, 18); c = C[:, None]; P = c + (P - c) * np.array([1, 1, 1]) + np.array([0, 1, 0]) * ((P - c)[..., 1:2] * (1.5 * (1 - u) ** 2)[:, None, None]); add(4, P, full(P), rs.rand(), True)
    for k, q in enumerate(LEAF): P, u = leaflet(q); add(5, P, u, q['h'])
    for k in range(3): q = LEAF[k * 5]; a = np.linspace(0, q['al'] / 2.2 * 5.75, 90); P = tube(rachis(q, a), np.linspace(.085, .036, 90), 16); add(6, P, full(P, 3), q['h'], True)
    V, F, K, UV, H, b = [], [], [], [], [], 0
    for k, P, u, h, w in parts: n, m = P.shape[:2]; V.append(P.reshape(-1, 3)); F.append(quads(n, m, b, w)); K.append(np.full(n * m, k, np.int32)); UV.append(u.reshape(-1, 2)); H.append(np.full(n * m, h, np.float32)); b += n * m
    return dict(gP=np.concatenate(V), gF=np.concatenate(F), gK=np.concatenate(K), gU=np.concatenate(UV), gH=np.concatenate(H))
if __name__ == '__main__':                  # opening 2 = laid out, without stem
    t0 = time.time(); f, o = sys.argv[1], float(sys.argv[2]); na, nr = [int(v) for v in sys.argv[3:5]] or (128, 32)
    if o == 2: g = join(laid(na, nr), na, nr); g.update({k: np.zeros((0, n)) if n else np.zeros(0) for k, n in dict(gP=3, gU=2, gH=0).items()}, gF=np.zeros((0, 4), int), gK=np.zeros(0, int))
    else: g = flower(o, na, nr, *[int(v) for v in sys.argv[5:6]]); g.update(greens(way(o), g['P']))
    np.savez(f, o=o, **{k: v.astype(np.float32) if v.dtype.kind == 'f' else v.astype(np.int32) for k, v in g.items()}); print('rose', o, g['P'].shape, 'height', g['P'].min(0).round(2), g['P'].max(0).round(2), 'sec', round(time.time() - t0, 1), flush=True)
