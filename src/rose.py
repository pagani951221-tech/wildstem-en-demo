# The garden rose: 66 petals, 5 sepals, hip, stem and leaves as smooth patches, at several stages of opening.
# Run inside Blender:  blender -b -P src/rose.py -- <job> [args]      Units: cm, y up (three.js); Blender gets z up.
import numpy as np, math, sys, os, time
PI = np.pi; GA = math.radians(137.508)
ss = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
lerp = lambda a, b, t: a + (b - a) * t
NP, NS = 66, 5                       # petals, sepals
NU, NV = 17, 17                      # stored grid per patch
KEYS = [0, .12, .24, .36, .48, .62, .8, 1.0]     # then one more: taken apart

def table(t, rows, xs):              # smooth lookup down the first axis
    rows = np.array(rows, float); t = float(np.clip(t, xs[0], xs[-1])); i = min(len(xs) - 2, max(0, np.searchsorted(xs, t) - 1))
    u = (t - xs[i]) / (xs[i + 1] - xs[i]); m = lambda k: (rows[min(k + 1, len(xs) - 1)] - rows[max(k - 1, 0)]) / (xs[min(k + 1, len(xs) - 1)] - xs[max(k - 1, 0)]) * (xs[i + 1] - xs[i])
    return (2*u**3 - 3*u*u + 1) * rows[i] + (u**3 - 2*u*u + u) * m(i) + (3*u*u - 2*u**3) * rows[i + 1] + (u**3 - u*u) * m(i + 1)
SG = [0, .3, .58, .82, 1]            # heart .. outermost
KN = np.array([0, .3, .65, 1.])
BUD = [[20, 0, -8, -24], [38, 6, -12, -40], [52, 12, -16, -52], [60, 16, -18, -60], [65, 19, -18, -62]]   # lean from upright, degrees, at 4 places along the petal
FUL = [[18, -2, -22, -40], [44, 15, -4, -2], [66, 35, 16, 30], [82, 57, 44, 72], [95, 74, 74, 116]]

T0 = -2.66                           # the best side of the first rose is turned to the camera
def make(seed, turn=0):
    R = np.random.RandomState(seed); jit = lambda a: R.uniform(-a, a); PET = []
    for i in range(NP):
        s = i / (NP - 1)
        PET.append(dict(s=s, th=i * GA + jit(.22) + turn, L=lerp(2.30, 4.3, s ** .80) * (1 - .13 * ss(.80, 1, s)) * (1 + jit(.07)), W=lerp(1.75, 4.5, s ** .75) * (1 + jit(.09)),
        rb=.10 + .46 * s, hb=.42 * (1 - s), lean=jit(3.2) * (.3 + s * s * 1.3), cup=jit(1), tw=jit(1), ph=R.uniform(0, 6.28, 6), amp=R.uniform(.6, 1.35), notch=jit(1), roll=R.uniform(.55, 1.4)))
    return PET
PET = make(11, T0)

def grid(n=NU):
    t = np.linspace(-1, 1, n); u = v = .72 * t + .28 * (1.5 * t - .5 * t ** 3)
    U, V = np.meshgrid(u, v); return U * np.sqrt(1 - V * V / 2), V * np.sqrt(1 - U * U / 2)

def warp(p, o, w0=0):                      # folds the whole heart together, so neighbours crease in parallel and never cross
    r = np.hypot(p[..., 0], p[..., 2]); a = np.arctan2(p[..., 0], p[..., 2]) + w0; y = p[..., 1]
    up = ss(.5, 2.6, y); near = np.exp(-(r / 2.3) ** 4); q = o ** .7; core = ss(0, .5, r)
    k = .20 * np.cos(2 * a + .5 + .8 * r) * np.exp(-(r / 1.9) ** 2) * (.3 + .7 * q)
    k += up * near * q * core * (.13 * np.sin(3 * a + 1.1 - 1.6 * r) + .035 * np.sin(5 * a + 2.3 + 1.7 * r)) * ss(.35, 1.3, r)
    a2 = a + up * near * q * (.24 * np.sin(2 * a + 1.9 * r) + .10 * np.sin(3 * a - 2.2 * r + 1))
    r2 = r * (1 + k); y2 = y + q * near * up * (.07 * np.sin(3 * a + 2 * r)) - q * .10 * np.exp(-(r / .9) ** 2) * up
    off = q * .18 * np.exp(-(r / 1.8) ** 2)
    a2 = a2 - w0; return np.stack([r2 * np.sin(a2) + off, y2, r2 * np.cos(a2) - off * .6], -1)

def petal(q, o, X, Y, extra=0):
    s = q['s']; lag = .75; e = float(ss(0, 1, o ** 1.15 * (1 + lag) - lag * (1 - s))) if o < 1 else 1.
    b = np.radians(lerp(table(s, BUD, SG), table(s, FUL, SG), e)); b[1:] += math.radians(q['lean']) * e
    n = 72; l = np.linspace(0, 1, n + 1); B = np.array([table(x, b[:, None], KN)[0] for x in l]); L = q['L']
    rho = q['rb'] + np.concatenate([[0], np.cumsum((np.sin(B[1:]) + np.sin(B[:-1])) / 2)]) * L / n
    z = q['hb'] + np.concatenate([[0], np.cumsum((np.cos(B[1:]) + np.cos(B[:-1])) / 2)]) * L / n
    rr = np.hypot(X, Y); an = np.arctan2(X, Y); t = (Y + 1) / 2
    t = t * (1 + q['notch'] * .045 * np.exp(-(X / .16) ** 2) * ss(.5, 1, Y) + (.02 + .015 * s) * (np.sin(3 * an + q['ph'][0]) + .6 * np.sin(5 * an + q['ph'][3])) * rr ** 3)
    f = np.interp(t, l, rho); g = np.interp(t, l, z); be = np.interp(t, l, B)
    f = f + np.maximum(t - 1, 0) * L * math.sin(B[-1]); g = g + np.maximum(t - 1, 0) * L * math.cos(B[-1])
    w = q['W'] / 2 * lerp(.62, 1.10, ss(-1, .5, Y)); x = X * w
    # lateral bend: around the axis while upright, nearly flat once it lies down
    fl = ss(math.radians(35), math.radians(80), be); ph = x / np.maximum(f, .16); ph = np.clip(ph, -3.4, 3.4)
    edge = ss(.55, 1, rr); sp = lerp(.028, .5, ss(.30, 1, s)) * lerp(.07, 1, e)
    d = sp * (q['cup'] * .22 - .30) * X * X * ss(-.8, .3, Y)                                       # spoon: sides come forward
    d = d + sp * q['roll'] * edge ** 2 * ss(-.35, .6, Y) * lerp(.45, 1.15, e) * (1 + .7 * q['tw'] * X)                       # lip rolls outward
    d = d + sp * q['amp'] * (.42 + .22 * s + .25 * ss(.8, 1, s)) * edge * sum(c * np.sin(k * an + q['ph'][j]) for j, (k, c) in enumerate([(3, .5), (5, .5), (8, .30), (12, .12)])) * ss(-.7, .2, Y)
    d = d + sp * .10 * q['tw'] * X * (Y + 1) + .05 * s * np.exp(-(X / .10) ** 2) * ss(-1, -.2, Y) * (1 - ss(.3, .95, Y)) * -1
    d = d + (.02 + .05 * s) * X * ss(-.9, 0, Y)                                                      # one edge tucks under the next petal
    d = d + sp * .16 * np.sin(4.3 * X + q['ph'][4]) * np.sin(3.7 * Y + q['ph'][5]) * ss(-.9, -.2, Y)
    N = np.stack([np.cos(be), -np.sin(be)], -1)
    f2 = f + d * N[..., 0]; g2 = g + d * N[..., 1]
    A = q['th'] + ph; shell = np.stack([f2 * np.sin(A), g2, f2 * np.cos(A)], -1)
    c, sn = math.cos(q['th']), math.sin(q['th'])
    fwd = f2 ; flat = np.stack([fwd * sn + x * c, g2, fwd * c - x * sn], -1)
    return lerp(shell, flat, (fl * .55)[..., None])

def sepal(j, o, X, Y):
    a = j * 2 * PI / 5 * 2 + .3; rs = np.random.RandomState(70 + j); e = float(ss(0, .45, o)); t = (Y + 1) / 2; L = 3.5 * (1 + rs.uniform(-.12, .12))
    b0 = np.radians([62, 20, -13, 8]); b1 = np.radians([92, 112 + rs.uniform(-14, 14), 140 + rs.uniform(-14, 14), 165 + rs.uniform(-20, 40)]); b = lerp(b0, b1, e)
    n = 60; l = np.linspace(0, 1, n + 1); B = np.array([table(x, b[:, None], KN)[0] for x in l])
    rho = lerp(.85, .60, e) + np.concatenate([[0], np.cumsum(np.sin(B[1:]))]) * L / n; z = -.08 + np.concatenate([[0], np.cumsum(np.cos(B[1:]))]) * L / n
    f = np.interp(t, l, rho); g = np.interp(t, l, z); be = np.interp(t, l, B)
    w = .74 * (1 - np.clip(t, 0, 1)) ** 1.25 + .06 * (1 - t) + .02 + .05 * np.sin(t * 26 + j) ** 8 * (t < .7); hw = np.sqrt(np.maximum(1 - Y * Y, 1e-6)); x = X / hw * w * np.minimum(1, hw * 2.2)
    d = lerp(.10, -.05, e) + .0 * x + .25 * x * x * (1 if e < .5 else -1) + .06 * np.sin(5 * Y + j) * e
    f2 = f + d * np.cos(be); g2 = g - d * np.sin(be); ph = x / np.maximum(f, .45) * (1 - e * .6); sx = x * e * .6
    A = a + ph; return np.stack([f2 * np.sin(A) + sx * math.cos(a), g2, f2 * np.cos(A) - sx * math.sin(a)], -1)

def axis(t):                         # stem centre line, t = cm below the flower
    return np.stack([.055 * t + .10 * np.sin(t * .33), -t, .03 * t + .12 * np.sin(t * .21 + .5) - .06], -1)
STEM = 27.
def tube_patch(kind):
    a = np.linspace(-PI, PI, NU); 
    if kind == 'hip':
        prof = np.array([[.01, .16], [.30, .13], [.52, .05], [.62, -.05], [.50, -.16], [.47, -.34], [.52, -.55], [.545, -.78], [.49, -1.0], [.36, -1.2], [.25, -1.36], [.225, -1.6]])
        l = np.linspace(0, 1, len(prof)); v = np.linspace(0, 1, NV); r = np.array([table(x, prof[:, :1], l)[0] for x in v]); y = np.array([table(x, prof[:, 1:], l)[0] for x in v]); c = axis(-y)
    else:
        y = -np.linspace(1.5, STEM, NV); c = axis(-y); r = .225 + .012 * np.sin(np.arange(NV) * 2.4) + .03 * np.linspace(0, 1, NV)
    P = np.zeros((NV, NU, 3)); P[..., 0] = c[:, None, 0] + r[:, None] * np.sin(a)[None]; P[..., 1] = y[:, None]; P[..., 2] = c[:, None, 2] + r[:, None] * np.cos(a)[None]; return P

# leaves: petiole start on the stem, five leaflets each
LEAF = []
for li, (t0, az, up, sc) in enumerate([(4.6, 1.35, .62, 1.0), (8.3, 1.35 + 2.6, .5, 1.12), (12.6, 1.35 + 5.0, .55, 1.05)]):
    rs = np.random.RandomState(100 + li); o = axis(np.array(t0)); D = np.array([math.sin(az) * math.cos(up), math.sin(up), math.cos(az) * math.cos(up)]); S = np.cross([0, 1, 0], D); S /= np.linalg.norm(S); N = np.cross(D, S)
    for k, (al, sd, ln, wd) in enumerate([(2.2, 1, 3.0, 1.9), (2.2, -1, 2.8, 1.8), (4.3, 1, 3.7, 2.4), (4.3, -1, 3.9, 2.5), (5.6, 0, 4.7, 3.0)]):
        LEAF.append(dict(o=o, D=D, S=S, N=N, al=al * sc, sd=sd, L=ln * sc * (1 + rs.uniform(-.08, .08)), W=wd * sc, ph=rs.uniform(0, 6.28, 4), fold=rs.uniform(.25, .5), drop=rs.uniform(.5, 1.1), twist=rs.uniform(-.25, .25)))
def rachis(q, a): return q['o'] + q['D'] * a - np.array([0, 1, 0]) * .022 * a * a + q['S'] * .05 * math.sin(a)
def leaflet(q, X, Y):
    o = rachis(q, q['al']); d = q['D'] * (1 if q['sd'] == 0 else .55) + q['S'] * q['sd'] * .95 - np.array([0, 1, 0]) * .12; d /= np.linalg.norm(d); s = np.cross(q['N'], d); s /= np.linalg.norm(s); n = np.cross(d, s); t = (Y + 1) / 2
    hw = np.sqrt(np.maximum(1 - Y * Y, 1e-6)); w = q['W'] / 2 * np.sin(PI * np.clip(t, 0, 1) ** .78) ** .82 * (1 - .18 * t); x = X / np.maximum(hw, .2) * w; l = t * q['L'] + .18
    z = q['fold'] * np.abs(x) * (1 - .3 * t) - q['drop'] * .085 * l * l * .6 + .10 * np.sin(l * 1.9 + q['ph'][0]) * (np.abs(x)) + .07 * np.sin(l * 3.3 + q['ph'][1] + np.sign(x)) * np.abs(x) + q['twist'] * x * t
    return o + d * l[..., None] + s * x[..., None] + n * z[..., None]
def petiole(k):
    q = LEAF[k * 5]; a = np.linspace(0, q['al'] / 2.2 * 5.7, NV); c = np.array([rachis(q, x) for x in a]); an = np.linspace(-PI, PI, NU); r = np.linspace(.085, .04, NV)
    return c[:, None] + r[:, None, None] * (np.sin(an)[None, :, None] * q['S'] + np.cos(an)[None, :, None] * q['N'])

def apart():                          # every petal laid out in one spiral, smallest in the middle, hollow side up, uncurled
    X, Y = grid(); out = []; area = np.cumsum([q['L'] * q['W'] for q in PET]); rs = np.random.RandomState(5); rr = np.hypot(X, Y); an0 = np.arctan2(X, Y); edge = ss(.5, 1, rr)
    for i, q in enumerate(PET):
        L, w = q['L'], q['W'] / 2 * .92; t = (Y + 1) / 2 * (1 + q['notch'] * .045 * np.exp(-(X / .16) ** 2) * ss(.5, 1, Y) + .02 * np.sin(3 * an0 + q['ph'][0]) * rr ** 3)
        x = X * w * lerp(.62, 1.10, ss(-1, .5, Y)); z = (t - .5) * L * .94; c = lerp(.55, .30, q['s'])
        y = c * (x / w) ** 2 * w * .55 + c * 1.1 * ((t - .45) * L / 2.4) ** 2 * .45 - .34 * q['roll'] * edge ** 2 * ss(0, .8, Y) * (1 + .6 * q['tw'] * X) + .045 * w * q['amp'] * edge * (np.sin(4 * an0 + q['ph'][1]) + .7 * np.sin(7 * an0 + q['ph'][2])) + .05 * np.sin(4.3 * X + q['ph'][4]) * np.sin(3.7 * Y + q['ph'][5])
        ti, tw = rs.uniform(-.30, .30, 2); x, y = x * math.cos(ti) - y * math.sin(ti), x * math.sin(ti) + y * math.cos(ti); y, z = y * math.cos(tw) + z * math.sin(tw), z * math.cos(tw) - y * math.sin(tw)
        R0 = 1.24 * math.sqrt((area[i] - q['L'] * q['W'] * .5) * .52 / PI) + .5; th = i * GA; e = np.array([math.sin(th), 0, math.cos(th)]); f = np.array([e[2], 0, -e[0]])
        out.append(e * R0 + np.array([0, 1.6 + rs.uniform(-.6, .6), 0]) + f * x[..., None] + np.array([0, 1., 0]) * y[..., None] + e * z[..., None])
    return out
def outward(G):                      # unit normals of a fine patch, pointing away from the heart
    n = np.cross(np.gradient(G, axis=1), np.gradient(G, axis=0)); n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
    for c in ((0, 0), (0, -1), (-1, 0), (-1, -1)): n[c] = n[2 if c[0] == 0 else -3, 2 if c[1] == 0 else -3]
    return n
def spread(p, k=7):                    # a push is shared with the petal around it, fading out smoothly
    for _ in range(k): e = np.pad(p, 1, mode='edge'); p = np.maximum(p, (e[:-2, 1:-1] + e[2:, 1:-1] + e[1:-1, :-2] + e[1:-1, 2:]) / 4 * .96)
    for _ in range(4): e = np.pad(p, 1, mode='edge'); p = (e[:-2, 1:-1] + e[2:, 1:-1] + e[1:-1, :-2] + e[1:-1, 2:] + 2 * p) / 6
    return p
RIM = np.ones((33, 33), bool); RIM[2:-2, 2:-2] = False; RIM = RIM.reshape(-1)
def crossed(qa, na, b, sg, eps, reach):      # points of petal a on the wrong side of petal b: which, where on b, how far. A lip that curls over b's rim is not a crossing
    k = np.nonzero(((qa > b[3] - reach) & (qa < b[4] + reach)).all(1))[0]
    if not len(k): return k, k, np.zeros(0)
    d, c = b[0].query(qa[k], distance_upper_bound=reach); f = d < reach; k, c, d = k[f], c[f], d[f]; v = ((qa[k] - b[1][c]) * b[2][c]).sum(1); side = np.sqrt(np.maximum(d * d - v * v, 0)); x = eps - sg * v
    f = ((na[k] * b[2][c]).sum(1) > .3) & (x > 0) & (side < np.where(RIM[c], .03, np.maximum(.10, .3 * np.abs(v)))); return k[f], c[f], x[f]
def settle(L, firm, eps=.03, reach=.42, rounds=10, say=''):       # from the heart outwards: a petal that has crossed one further in is eased outwards until it rests on it; a lip that hooks through is drawn back
    from scipy.spatial import cKDTree; X, Y = grid(33); hold = ss(-1, -.65, Y); P = [p.copy() for k, p in L]; P0 = [p for k, p in L]; B = []; n = len(P)
    def body(P): g = fine(P); m = outward(g); q = g.reshape(-1, 3); return cKDTree(q), q, m.reshape(-1, 3), q.min(0), q.max(0)
    near = lambda a, b: not ((b[3] > a[4] + reach).any() or (b[4] < a[3] - reach).any())
    for i in range(n):
        b = body(P[i]); w = firm(i)
        for it in range(rounds if w else 0):
            push = np.zeros(1089)
            for a in B[max(0, i - 14):]:
                if not near(a, b): continue
                k, c, x = crossed(b[1], b[2], a, 1, eps, reach)
                if len(x) > 3: np.maximum.at(push, k, x)
                k, c, x = crossed(a[1], a[2], b, -1, eps, .2)
                if len(x) > 3: np.maximum.at(push, c, x)
            p = push.reshape(33, 33) * hold
            if p.max() < eps * 1.2 or (it and p.max() > last * .85): break
            last = p.max()
            P[i] = P[i] + w * (b[2].reshape(33, 33, 3) * (spread(np.minimum(p, .25)) * hold)[..., None])[::2, ::2]; b = body(P[i])
        for it in range(3):
            for j, a in enumerate(B):
                if j < max(22, i - 14) or not near(a, b): continue
                k, c, x = crossed(a[1], a[2], b, -1, eps, reach)
                if not len(x) or x.max() < eps * 1.6: continue
                p = np.zeros(1089); np.maximum.at(p, k, x); u = -(b[2][c] * x[:, None]).sum(0); u /= np.linalg.norm(u); P[j] = P[j] + (u * (spread(p.reshape(33, 33), 6) * hold)[..., None])[::2, ::2]; B[j] = body(P[j])
        B.append(b)
    deep = []
    for i in range(n):
        for j in range(i):
            if i - 14 <= j and near(B[j], B[i]) and firm(i) and j >= 14: x = np.concatenate([crossed(B[i][1], B[i][2], B[j], 1, eps, reach)[2], crossed(B[j][1], B[j][2], B[i], -1, eps, reach)[2], [0]]); deep.append((x > eps * 2).sum())
    mv = [np.linalg.norm(a - b, axis=-1).max() for a, b in zip(P, P0)]; print(say, np.round(mv[14::4], 2).tolist(), 'moved: most %.2f cm, middle %.2f; points still deeper than %.2f cm: %d in %d pairs' % (max(mv), np.median(mv), eps, sum(deep), sum(d > 0 for d in deep)), flush=True); return [(k, p) for (k, _), p in zip(L, P)]
SOLVED = {}                          # shapes worked out beforehand by  python src/rose.py <file.npz>
def solved(name, make_, firm):
    if not SOLVED and os.environ.get('ROSE'): SOLVED.update(np.load(os.environ['ROSE']))
    L = make_()
    if name in SOLVED: it = iter(SOLVED[name]); return [(k, next(it)) if k == 0 else (k, p) for k, p in L]
    return settle(L, firm, say=name)
firm = lambda o: lambda i: i >= 14      # the heart is kept apart by warp()
def head(o, seed, w0):                # another rose, petals and sepals and hip only
    X, Y = grid(); return solved(f'h{seed}', lambda: [(0, warp(petal(q, o, X, Y), o, w0)) for q in make(seed)], firm(o)) + [(1, sepal(j, o, X, Y)) for j in range(NS)] + [(2, tube_patch('hip'))]
def patches(o):                      # list of (kind, NV x NU x 3); kinds: 0 petal, 1 sepal, 2 stem or hip, 3 leaflet, 4 petiole
    X, Y = grid(); out = [(0, P) for P in apart()] if o > 1 else solved(f'o{o:.2f}', lambda: [(0, warp(petal(q, o, X, Y), o, -T0)) for q in PET], firm(o)); o = min(o, 1)
    return out + [(1, sepal(j, o, X, Y)) for j in range(NS)] + [(2, tube_patch('hip')), (2, tube_patch('stem'))] + [(3, leaflet(q, X, Y)) for q in LEAF] + [(4, petiole(k)) for k in range(3)]
def fine(P, fu=2, fv=2):             # Catmull-Rom refinement of a stored patch, same as the page does
    def up(a, f):
        n = a.shape[0]; k = np.arange((n - 1) * f + 1) / f; i = np.minimum(k.astype(int), n - 2); t = (k - i).reshape((-1,) + (1,) * (a.ndim - 1)); g = lambda j: a[np.clip(j, 0, n - 1)]
        p0, p1, p2, p3 = g(i - 1), g(i), g(i + 1), g(i + 2); p0 = np.where((i == 0).reshape(t.shape), 2 * p1 - p2, p0); p3 = np.where((i + 2 > n - 1).reshape(t.shape), 2 * p2 - p1, p3)
        return .5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)
    return np.swapaxes(up(np.swapaxes(up(P, fv), 0, 1), fu), 0, 1)

HEADS = [(23, .70, 1.9), (37, .42, 4.0)]      # two more roses for the bunch: seed, how open, turn of the heart folds
if __name__ == '__main__':            # python src/rose.py <file.npz> [only these openings]
    X, Y = grid(); f = sys.argv[1]; only = [float(x) for x in sys.argv[2:]]; R = dict(np.load(f)) if os.path.exists(f) else {}
    for o in only or KEYS: R[f'o{o:.2f}'] = np.array([p for k, p in settle([(0, warp(petal(q, o, X, Y), o, -T0)) for q in PET], firm(o), say=f'o{o:.2f}')])
    for sd, o, w in [] if only else HEADS: R[f'h{sd}'] = np.array([p for k, p in settle([(0, warp(petal(q, o, X, Y), o, w)) for q in make(sd)], firm(o), say=f'h{sd}')])
    np.savez(f, **R)
