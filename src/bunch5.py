# The finished bunch of round 5: the same places as before (bunch.py), new flowers and finer parts. Every part exists twice: fine for Cycles, coarse for the page.
# python src/bunch5.py <out.npz>
import numpy as np, math, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bunch as B, rose5 as R
PI = np.pi; nm = B.nm
class Two:                                  # coarse and fine grid of one part, handled together
    def __init__(s, a, b): s.a, s.b = a, b
    def __getitem__(s, k): return Two(s.a[k], s.b[k])
def tube(at, s0, s1, r0, r1, n=9):
    def one(n, m):
        S = np.linspace(s0, s1, n); C = np.array([at(s) for s in S]); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); an = np.linspace(-PI, PI, m); x = np.cross(T, [.31, .1, 1.]); x /= np.linalg.norm(x, axis=1, keepdims=True); y = np.cross(T, x); r = np.linspace(r0, r1, n)[:, None, None]
        return C[:, None] + r * (np.sin(an)[None, :, None] * y[:, None] + np.cos(an)[None, :, None] * x[:, None])
    return Two(one(n, 9), one(n * 6, 25))
def disc(o, along, n, r, cup=.12, long=1.12, ph=0):       # round leaf held at its edge
    x = nm(np.cross(along, n)); n = np.cross(x, along)
    def one(k, m):
        a = np.linspace(-PI, PI, m)[None]; q = np.linspace(0, 1, k)[:, None]; X = q * np.sin(a) * (1 - .10 * np.cos(a)); Y = q * np.cos(a); l = (Y + 1) * r * long; z = cup * r * (X ** 2 * 1.3 + (Y * .6) ** 2) + .07 * r * np.sin(3 * a + ph) * q ** 2 - .08 * l * l / r * .5 - .03 * r * np.exp(-(X / .07) ** 2) * (q > 0)
        return o + along * l[..., None] + x * (X * r)[..., None] + n * z[..., None]
    return Two(one(4, 17), one(20, 65))
def leaflet(q, X, Y): q = dict(q, curl=0); return Two(R.leaflet(q, 13, 7, True)[0], R.leaflet(q, 161, 33)[0])
def daisy(n1, n2, m1, m2, fine=False):      # white rays in two layers, a yellow button. Returns grids; one flower, used many times
    rs = np.random.RandomState(5); L = []; N = 19
    for j in range(N):
        a = j / N * 2 * PI + rs.uniform(-.07, .07); ln = .95 + rs.uniform(0, .12); w = .162 + rs.uniform(-.012, .02); dr = -.04 - rs.uniform(0, .15); up = .03 * (j % 2); tw = rs.uniform(-.25, .25); s = np.linspace(0, 1, n1)[:, None]; u = np.linspace(-1, 1, n2)[None]
        hw = w * np.sin(PI * (.20 + .66 * s)) ** .75 * np.sqrt(np.maximum(1 - np.maximum(s - .86, 0) ** 2 / .14 ** 2 * .82, 0)); z = .24 + (ln - .24) * s - (.035 * (1 - np.cos(u * PI * 3)) / 2 * ss(.9, 1, s) if fine else 0) - .05 * u * u * s ** 8; x = u * hw; y = up + dr * s * s + .05 * (1 - u * u) + tw * x * s - (.012 * np.abs(np.sin(u * PI * 1.5)) if fine else 0); L.append((12, np.stack([x * math.cos(a) + z * math.sin(a), np.broadcast_to(y, x.shape), z * math.cos(a) - x * math.sin(a)], -1), rs.rand()))
    v = np.linspace(1e-3, 1, m1)[:, None] * PI / 2; a = np.linspace(-PI, PI, m2)[None]; rr = .30 * np.sin(v); y = .03 + .185 * np.cos(v) - .05 * np.exp(-((np.sin(v) * 3.2) ** 2)); x, z = rr * np.sin(a), rr * np.cos(a); y = y * np.ones_like(a)
    if fine:                                # florets
        k = np.arange(170); r = .30 * np.sqrt((k + .5) / 170); c = np.stack([r * np.sin(k * 2.39996), r * np.cos(k * 2.39996)], -1); d = np.min((x[..., None] - c[:, 0]) ** 2 + (z[..., None] - c[:, 1]) ** 2, -1); b = .022 * np.sqrt(np.maximum(1 - d / .0135 ** 2, 0)); f = np.cos(v); y = y + b * (.4 + .6 * f); x = x * (1 + b * 2.2); z = z * (1 + b * 2.2)
    L.append((13, np.stack([x, y, z], -1), .5)); return L
ss, lerp = R.ss, R.lerp
def rom(P, n):                              # smooth line through points (centripetal, like three.js), n points evenly by number
    P = np.array(P, float); P = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); out = []
    for t in np.linspace(0, len(P) - 3 - 1e-9, n):
        i = int(t); u = t - i; p = P[i:i + 4]; d = np.maximum(np.linalg.norm(np.diff(p, axis=0), axis=1) ** .5, 1e-4); a = [((p[k + 1] - p[k]) / d[k]) for k in range(3)]; m1 = (a[0] - (p[2] - p[0]) / (d[0] + d[1]) + a[1]) * d[1]; m2 = (a[1] - (p[3] - p[1]) / (d[1] + d[2]) + a[2]) * d[1]
        out.append((2 * u**3 - 3 * u * u + 1) * p[1] + (u**3 - 2 * u * u + u) * m1 + (3 * u * u - 2 * u**3) * p[2] + (u**3 - u * u) * m2)
    return np.array(out)
def around(P, y, a, rr):                    # where a tight string runs round these points at height y, in direction a
    from scipy.spatial import ConvexHull
    q = P[np.abs(P[:, 1] - y) < .12][:, [0, 2]] - B.TIE[[0, 2]]; h = ConvexHull(q); d = np.array([math.sin(a), math.cos(a)]); e = h.equations; k = e[:, :2] @ d; k = np.where(k > 1e-6, (-e[:, 2] + rr * .85) / np.maximum(k, 1e-6), 9e9); return k.min()
def rope(C, rr, k, m, fine):                # two strands twisted together
    n = len(C); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); x = np.cross(T, [.3, .9, .2]); x /= np.linalg.norm(x, axis=1, keepdims=True); y = np.cross(T, x); a = np.linspace(-PI, PI, m); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); r = rr * np.ones((n, m))
    if fine: ph = l[:, None] / (rr * 5.2) * 2 * PI / 2; r = rr * (.62 + .42 * np.abs(np.cos(a[None] - ph)) + .05 * np.sin(l[:, None] * 41 + a * 3) * np.sin(l[:, None] * 13))
    return C[:, None] + r[..., None] * (np.cos(a)[None, :, None] * x[:, None] + np.sin(a)[None, :, None] * y[:, None])
def cord(P, turns, y0, y1, rr, a0, ends):   # the winding, then its ends
    n = turns * 40; C = []
    for i in range(n + 1): t = i / n; a = a0 + t * turns * 2 * PI; y = lerp(y0, y1, t) + .03 * math.sin(a * 2.3) + B.TIE[1]; r = around(P, y, a, rr); C.append([math.sin(a) * r + B.TIE[0], y, math.cos(a) * r + B.TIE[2]])
    f = np.array([math.sin(a0), 0, math.cos(a0)]); s = np.array([math.cos(a0), 0, -math.sin(a0)]); r0 = around(P, B.TIE[1], a0, rr) + rr * 1.6; L = [np.array(C)]
    for e in ends + [KNOT]: L.append(rom([B.TIE + s * x + np.array([0, y, 0]) + f * (r0 + z) for x, y, z in e], 60 if len(e) < 8 else 44))
    return L
KNOT = [[-.20, .05, .0], [-.10, .17, .10], [.08, .13, .20], [.17, -.02, .20], [.06, -.15, .19], [-.10, -.10, .23], [-.13, .06, .25], [.02, .14, .22], [.18, .06, .02]]          # what holds the ends
LOOP = lambda s: [[0, .05, 0], [.5 * s, .35, .35], [1.5 * s, .75, .35], [2.1 * s, .1, .2], [1.2 * s, -.25, .30], [.1 * s, 0, .10]]; END = lambda s: [[0, 0, .06], [.35 * s, -.4, .22], [.7 * s, -1.5, .30], [.5 * s, -2.8, .5], [.95 * s, -3.9, .62]]
SHAPE = {'v0': .8, 'v1': .5, 2: .24, 3: .36, 4: .65}; WS = [.42, .54, .66, .78, .89, 1.0]
def build():                                # parts: kind, coarse grid, fine grid, closed round, random, group
    B.tube, B.disc, B.G.leaflet = tube, disc, leaflet; G, S = B.build(); kind = {2: 3, 3: 5, 4: 6, 5: 9, 6: 7, 8: 8}; rs = np.random.RandomState(3); parts = []; D1, D2 = daisy(5, 3, 4, 13), daisy(22, 9, 40, 90, True)
    for gi, g in enumerate(G):
        for k, P in S[g['first']:g['first'] + g['n']]:
            if k == 7: continue
            if not isinstance(P, Two): P = Two(P[::2, ::1] if k == 6 else P, B.G.fine(P, 5, 5))
            parts.append((kind[k], P.a, P.b, k in (2, 4, 6, 8) or k == 5, rs.rand(), gi))
        for x, y, z, a, b, c, s, w, _ in g['daisies']:
            M = B.frame(np.array([a, b, c]), w) * s; h = rs.rand()
            for (k, p, r), (_, q, _) in zip(D1, D2): parts.append((k, p @ M.T + [x, y, z], q @ M.T + [x, y, z], k == 13, (h + r) % 1, gi))
    st = np.concatenate([p[2].reshape(-1, 3) for p in parts if p[0] in (3, 8)]); B.PU, B.PV = 41, 25; flat = [B.turn(B.paper(w), B.PTURN) for w in WS]; B.PU, B.PV = 281, 171; pap = B.turn(B.paper(1.), B.PTURN); B.PU, B.PV = 41, 25; ng = len(G); B.PU, B.PV = 121, 73; mids = [B.turn(B.paper(w), B.PTURN) for w in WS]; B.PU, B.PV = 41, 25
    c1 = cord(st, 5, -.40, .42, .075, .1, [END(1), END(-.8)]); c2 = cord(pap.reshape(-1, 3), 3, -.30, .32, .115, .30, [LOOP(1), LOOP(-1), END(1), END(-.9)])
    for gi, (L, rr) in enumerate(((c1, .075), (c2, .115))):
        for C in L: s = np.linspace(0, len(C) - 1, len(C) * 9); F = np.stack([np.interp(s, np.arange(len(C)), C[:, k]) for k in range(3)], -1); w = np.exp(-(np.arange(-9, 10) / 4.5) ** 2); w /= w.sum(); F[9:-9] = np.stack([np.convolve(F[:, k], w, 'same') for k in range(3)], -1)[9:-9]; parts.append((11, rope(C, rr, 0, 7, False), rope(F, rr, 0, 22, True), True, .5, ng + gi))
    parts.append((10, flat[-1], pap, False, .5, ng + 2)); return G, parts, flat, mids
if __name__ == '__main__':
    G, parts, flat, mids = build(); V, F, K, U, H, GI, b = [], [], [], [], [], [], 0; CP, CS = [], []
    for k, a, f, wrap, h, gi in parts:
        n, m = f.shape[:2]; V.append(f.reshape(-1, 3)); F.append(R.quads(n, m, b)); K.append(np.full(n * m, k)); U.append(np.stack(np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 6 if k in (3, 8) else 1, n)), -1).reshape(-1, 2)); H.append(np.full(n * m, h)); GI.append(np.full(n * m, gi)); b += n * m; CP.append(a.reshape(-1, 3)); CS.append((k, *a.shape[:2], gi, h))
    np.savez(sys.argv[1], P=np.concatenate(V).astype(np.float32), F=np.concatenate(F).astype(np.int32), K=np.concatenate(K).astype(np.int32), U=np.concatenate(U).astype(np.float32), H=np.concatenate(H).astype(np.float32), GI=np.concatenate(GI).astype(np.int32), cP=np.concatenate(CP).astype(np.float32), cS=np.array(CS, np.float32), flat=np.array(flat, np.float32), mids=np.array(mids, np.float32))
    json.dump(dict(roses=[dict(M=g['M'], shape=SHAPE[g['shape']], col=g['col'], group=i) for i, g in enumerate(G) if g['type'] == 'rose'], a=[g['a'] for g in G], tie=B.TIE.tolist(), ws=WS), open(sys.argv[1].replace('.npz', '.json'), 'w')); print('parts', len(parts), 'fine points', b, 'coarse points', sum(len(c) for c in CP), 'groups', len(G))
