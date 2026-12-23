# Packs what Cycles and the shape scripts made into the files of the page.   python src/pack5.py <work folder> <out folder> [shapes] [pictures] [bunch]
# r5.bin: how petals and greens lie at every key, coarse; each key is stored as the turn of every petal since the key before, and the little that is left. b5.bin: the bunch.
# <name>: Cycles pictures, <name>-l the same for screens with many pixels. l-<name>: baked light, a tile for both sides of every petal. w, w-flat: shade on the ground. Each as avif, with webp behind it for browsers that cannot read avif.
import sys, os, json, gzip, struct, cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rose5 as R, light5 as L5; from frames5 import FR
NA, NR, NP = 192, 36, 66; KEYS = [('k03', .03), ('k08', .085), ('k14', .14), ('k19', .19), ('k24', .24), ('k36', .36), ('k50', .5), ('k65', .65), ('k80', .8), ('k99', 1.), ('k200', 2.)]          # k08 and k19 are shapes only: without them petals would cut through each other on the way
HERO = ['a03', 'a14', 'a24', 'a36', 'a50', 'a65', 'a80', 'a99']; ALL = HERO + ['flat', 'bud', 'half', 'bun', 'tie', 'wrap']; EXPO = dict(flat=1.15); DEN = 3000; RI = [[7, 14, 20, 25, 29, 33, 36], [5, 11, 17, 22, 26, 29, 32, 34, 36]]
def grid(i): return (24, 0) if i < 10 else (32, 0) if i < 20 else (32, 1) if i < 34 else (48, 1) if i < 50 else (64, 1)
def rays(all_keys):                         # which of the 192 rays to keep for every petal: half of them evenly, the rest where a nick or a fold of the rim would be cut off, in any key
    out = []
    for i in range(NP):
        na = grid(i)[0]; E = np.stack([P[len(P) // NP * i + 1 + NA * (NR - 1):][:NA] for P in all_keys]); E = np.concatenate([E, E[:, :1]], 1); S = list(range(0, NA + 1, 2 * NA // na))
        def worst(a, b): d = E[:, b] - E[:, a]; v = E[:, a:b + 1] - E[:, a:a + 1]; t = np.clip((v @ d[..., None])[..., 0] / np.maximum((d * d).sum(-1), 1e-12)[:, None], 0, 1); e = np.linalg.norm(v - t[..., None] * d[:, None], axis=-1).max(0); return e.max(), a + int(e.argmax())
        W = {(a, b): worst(a, b) for a, b in zip(S, S[1:])}
        while len(W) < na: (a, b), (_, j) = max(W.items(), key=lambda x: x[1][0]); j = min(max(j, a + 1), b - 1); del W[a, b]; W[a, j] = worst(a, j); W[j, b] = worst(j, b)
        out.append(sorted(a for a, _ in W))
    return out
def coarse(P, RAYS):                        # fine petal points -> middle + rings x rays for every petal
    per = len(P) // NP; out = []
    for i in range(NP): q = P[i * per:(i + 1) * per]; G = q[1:1 + NA * NR].reshape(NR, NA, 3); out.append((q[0], G[[r - 1 for r in RI[grid(i)[1]]]][:, RAYS[i]]))
    return out
def slivers(who, D1, who2, D2, wide=13, near=.15):        # pressed together in the bud, petals cross each other by a hair, also in Blender. Thin or small bits of a petal that lie right on another one and are surrounded by it belong behind it
    A, B = who.copy(), D1.copy(); ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (wide, wide)); speck = np.ones((9, 9), np.uint8); ring = np.ones((7, 7), np.uint8)
    for i in range(NP):
        m = (who == i).astype(np.uint8)
        if not m.any(): continue
        o = cv2.morphologyEx(cv2.copyMakeBorder(m, 20, 20, 20, 20, cv2.BORDER_CONSTANT), cv2.MORPH_CLOSE, speck)           # where two petals coincide the map is full of specks: close those first
        n, l, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(o, cv2.MORPH_OPEN, ker)[20:-20, 20:-20]); big = st[1:, 4].max() if n > 1 else 0
        keep = np.isin(l, [j for j in range(1, n) if st[j, 4] > .5 * big]); n, l, st, _ = cv2.connectedComponentsWithStats(m & (~keep).astype(np.uint8), connectivity=8)
        for j in range(1, n):
            x, y, w, h, a = st[j]; q = (slice(max(y - 4, 0), y + h + 4), slice(max(x - 4, 0), x + w + 4)); c = l[q] == j; u = who2[q][c]; r = who[q][(cv2.dilate(c.astype(np.uint8), ring) > 0) & ~c & (who[q] != i) & (D1[q] > np.median(D1[q][c]) - .1)]
            if not len(r) or not (u >= 0).any(): continue
            under = np.flatnonzero(np.bincount(u[u >= 0], minlength=NP) > .15 * len(u))             # may be two that coincide themselves
            if len(under) and np.isin(r, under).mean() > .7 and np.median((D2[q] - D1[q])[c]) < near: A[q][c] = np.where(u >= 0, u, i); B[q][c] = D2[q][c]
    return A, B
def tuck(C, P, views, deep, gap=.08, reach=.35, near=.15, px=900):
    # Coarse petals cut their corners by more than the thin air between two petals. What lies right behind another petal, seen from the first camera, moves back along the line of sight until there is a clear gap; from the front nothing changes. What the first camera does not see does the same for the other cameras.
    # Where no camera sees a point, nor its surroundings, it may go back further (deep), so that it also stays hidden on the way from one key to the next
    def look_from(v):
        _, t, a, e, d = v[:5]; t = np.array(t, float); z = np.array([np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)]); eye = t + d * z; x = np.cross([0, 1, 0], z); x /= np.linalg.norm(x); y = np.cross(z, x); per = len(P) // NP
        def see(p): v = p - eye; s = -(v @ z); return np.stack([v @ x, v @ y], -1) / s[:, None], s
        s0 = see(P)[0]; lo = s0.min(0) - .01; k = px / (s0.max(0) - lo + .01).max(); pix = lambda s: np.clip(((s - lo) * k).astype(int), 2, px - 3)
        D1 = np.full((px, px), 9e9); D2 = D1.copy(); was = np.full((px, px), -1); who2 = was.copy()
        for i in range(NP):
            g = P[i * per + 1:(i + 1) * per].reshape(-1, NA, 3); g = np.concatenate([g, g[:, :1]], 1); g = np.concatenate([(g[:, :-1] * (1 - u) + g[:, 1:] * u) for u in (0, .5)], 1); g = np.concatenate([g[:-1] * (1 - u) + g[1:] * u for u in (0, .25, .5, .75)] + [g[-1:]]); s, w = see(g.reshape(-1, 3)); m = np.full((px, px), 9e9); np.minimum.at(m, tuple(pix(s).T), w); m = cv2.erode(m, np.ones((5, 5)))
            f = m < D1; b = ~f & (m < D2); who2 = np.where(f, was, np.where(b, i, who2)); D2 = np.where(f, D1, np.minimum(D2, m)); was[f] = i; D1 = np.where(f, m, D1)
        who, D1_ = slivers(was, D1, who2, D2); D2 = np.where(who == was, D2, 9e9)
        def behind(q, i): s, w = see(q); p = tuple(pix(s).T); cut = (was[p] == i) & (who[p] != i); h = w - np.where(who[p] == i, D2[p], D1_[p]); return p, np.where(cut, np.maximum(h, -near), h), (h > 0) | cut          # how far behind the front petal, and whether hidden
        return eye, behind, lambda p, i: np.clip(cv2.distanceTransform((who != i).astype(np.uint8), cv2.DIST_L2, 5)[p] / k * d / reach, 0, 1) if (who == i).any() else 1.
    V = [look_from(v) for v in views]; out, n = [], 0
    for i, (c, G) in enumerate(C):
        X = q = np.concatenate([c[None], G.reshape(-1, 3)]); far = np.ones(len(X)); hid = []
        for _, behind, away in V: p, _, b = behind(X, i); u = away(p, i); hid.append(b); far = np.minimum(far, np.where(b, u * u * (3 - 2 * u), 0))
        want = gap + max(deep - gap, 0) * far
        for (eye, behind, _), b in zip(V, hid): h = behind(q, i)[1]; r = q - eye; q = q + r / np.linalg.norm(r, axis=1, keepdims=True) * np.where(hid[0] & b & (h >= -near) & (h < want), want - h, 0)[:, None]
        n += (q != X).any(1).sum(); out.append((q[0], q[1:].reshape(G.shape)))
    return out, n
def turn(A, B):                             # best turn and shift of the points A onto B
    a, b = A.mean(0), B.mean(0); U, _, V = np.linalg.svd((A - a).T @ (B - b)); D = np.diag([1, 1, np.sign(np.linalg.det(U @ V))]); M = (U @ D @ V).T; return M, b - M @ a
zig = lambda v: np.where(v >= 0, v * 2, -v * 2 - 1).astype(np.uint32)
class Bits:                                 # numbers go out as low bytes then high bytes, zipped
    def __init__(s): s.v = []
    def put(s, a): s.v.append(zig(np.asarray(a).ravel()))
    def n(s): return sum(len(v) for v in s.v)
    def save(s, f, head):
        v = np.concatenate(s.v); assert v.max() < 65536, v.max(); h = json.dumps(head, separators=(',', ':')).encode(); raw = struct.pack('<I', len(h)) + h + (v & 255).astype(np.uint8).tobytes() + (v >> 8).astype(np.uint8).tobytes(); open(f, 'wb').write(gzip.compress(raw, 9, mtime=0)); return os.path.getsize(f)
def diff(I): D = I.astype(np.int64).copy(); D[2:] = I[2:] - 2 * I[1:-1] + I[:-2]; D[1:2] = I[1:2] - I[0:1]; E = D.copy(); E[:, 1:] = D[:, 1:] - D[:, :-1]; return E          # second differences down the rows, first differences along them
def puts(B, g): [B.put(diff(g[..., k])) for k in range(g.shape[-1])]
def light(B, A, before): X = A // 3 - before // 3; X[:, 3:] -= X[:, :3]; B.put(np.diff(X, axis=0, prepend=0).T)             # colours in steps of 3, as the change against another set; the back against the front; every point against the one before
byte = lambda v: (np.clip(v, 0, 1) * 255 / 3).round().astype(int) * 3
# ---------- greens: name, fine rows x columns, coarse rows x columns, 2 = closes on itself
GREEN = [(1, 120, 25, 50, 5, 0)] * 5 + [(2, 60, 48, 12, 12, 2), (3, 220, 32, 28, 8, 2)] + [(4, 26, 18, 5, 6, 2)] * 8 + [(5, 241, 49, 13, 7, 0)] * 15 + [(6, 90, 16, 9, 6, 2)] * 3
def greens(P):
    out, b = [], 0
    for j, (k, n, m, N, M, w) in enumerate(GREEN):
        g = P[b:b + n * m].reshape(n, m, 3); b += n * m
        if k == 5: out.append(R.leaflet(R.LEAF[j - 15], N, M, True)[0])
        else: i = np.linspace(0, n - 1, N).round().astype(int); c = np.arange(M) * m // M if w else np.linspace(0, m - 1, M).round().astype(int); out.append(g[i][:, c])
    assert b == len(P); return out
def green_light(W, n, ex):
    A = np.load(f'{W}/{n}-b.npz')['greens']; out, b = [], 0
    for k, a, m, N, M, w in GREEN: out.append(np.concatenate([L5.look(L5.pool(A[s, b:b + a * m], a, m, N, M, w), ex) for s in (0, 1)], -1)); b += a * m
    return byte(np.concatenate(out))
def shapes(W, out):
    q = .005; B = Bits(); T = []; prev = None; err = 0; AP = [np.load(f'{W}/{n}.npz')['P'] for n, _ in KEYS]; RAYS = rays(AP)
    for (n, o), P in zip(KEYS, AP):
        C = coarse(P, RAYS); now = []; tk = []
        if o < 1.5: C, n_ = tuck(C, P, [FR[v] for v in (('a80', 'bud', 'half') if o < .37 else ('a80',))], .3 if o < .2 else 0); print(n, 'points moved back', n_)
        for i, (c, G) in enumerate(C):
            X = np.concatenate([c[None], G.reshape(-1, 3)])
            if prev is None: Y = 0 * X; M, s = np.eye(3), X.mean(0)
            else: M, s = turn(prev[i], X); M = M.round(4); Y = prev[i] @ M.T
            s = s.round(3); tk.append([*M.ravel().round(4).tolist(), *s.tolist()]); I = np.round((X - Y - s) / q).astype(int); g = I[1:].reshape(*G.shape); B.put(I[0]); puts(B, g); X2 = Y + s + I * q; now.append(X2); err = max(err, np.abs(X2 - X).max())
        T.append(tk); prev = now
    before = None
    for n, o in KEYS[:-1]:                  # greens: everything once, then only the sepals, which open with the flower
        g = [np.round(x / q).astype(int) for x in greens(np.load(f'{W}/{n}.npz')['gP'])]
        for j, x in enumerate(g):
            if before is None: puts(B, x)
            elif j < 5: puts(B, x - before[j])
        before = g
    have = [n for n in ALL if n not in ('flat', 'tie') and os.path.exists(f'{W}/{n}-b.npz')]; last = np.zeros((sum(N * M for _, _, _, N, M, _ in GREEN), 6), int)
    for n in have:
        x = green_light(W, n, EXPO.get(n, 1.28)); k = sum(N * M for _, _, _, N, M, _ in GREEN[:7])
        if n in ('bun', 'wrap'): x[k:] = green_light(W, 'a80', 1.28)[k:]                                                     # thorns and leaves are gone from the stem by then, but one sees them fall
        light(B, x, last); last = x
    meta = json.load(open(W + '/frames.json')); fr = {n: dict(o=dict(KEYS)[FR[n][0]], t=FR[n][1], a=FR[n][2], e=FR[n][3], d=FR[n][4], box=[round(v, 5) for v in (meta[n]['box'] if n in meta else FR[n][5])], w=[-.70, .70, -.45, .45] if n != 'flat' else [-.36, .36, -.36, .36]) for n in ALL}
    size = B.save(out + '/r5.bin', dict(q=q, keys=[o for _, o in KEYS], ri=RI, nr=NR, na=NA, grid=[[*grid(i), RAYS[i]] for i in range(NP)], turn=T, green=[[k, N, M, w] for k, _, _, N, M, w in GREEN], lit=have, frames=fr)); print('r5.bin', size, 'petal points', sum(len(x) for x in prev), 'green points', len(last), 'largest error cm', round(err, 4), have)
def petal_light(W, n, f):
    L = np.load(f)['petals']; k = FR[n][0]
    if dict(KEYS)[k] < .37: L, h = L5.skin_to_skin(L, np.load(f'{W}/{k}.npz')['P']); print('   lies under another petal', n, h.round(2))
    return L
# most KB, and dots per slope: what a phone loads (it shows 2150 of them), and the larger one for screens with two dots to a pixel
SIZE = dict(a80=(135, 2600), a36=(85, 2300), half=(80, 2200), flat=(80, 2200), wrap=(80, 2000), bun=(75, 2000), tie=(75, 2200), a99=(65, 2200), bud=(60, 2200), a24=(60, 2200), a14=(55, 2200), a03=(50, 2200)); OTHER = (70, 2200); LARGE = 1.9
def pictures(W, out):
    meta = json.load(open(W + '/frames.json')); new = lambda f, src: not os.path.exists(f) or os.path.getmtime(f) < os.path.getmtime(src)
    for n in ALL:
        ex = EXPO.get(n, 1.28); f = f'{W}/{n}-b.npz'; kb, den = SIZE.get(n, OTHER)
        if n in meta and new(f'{out}/{n}-l.avif', f'{W}/{n}.npy'):
            P = L5.picture(f'{W}/{n}', ex); small = L5.crisp(cv2.resize(P, None, fx=den / DEN, fy=den / DEN, interpolation=cv2.INTER_AREA), .8); print(n, small.shape[1::-1], 'avif', L5.fit(f'{out}/{n}.avif', small, kb), 'webp', L5.save(f'{out}/{n}.webp', small, 84 if n == 'a80' else 72, method=6, exact=True, alpha_quality=50), 'large', P.shape[1::-1], L5.fit(f'{out}/{n}-l.avif', L5.crisp(P, .4), kb * LARGE), flush=True)
        if os.path.exists(f) and n != 'tie' and new(f'{out}/l-{n}.avif', f): print('l-' + n, L5.both(f'{out}/l-{n}', L5.sheet(L5.tiles(petal_light(W, n, f), 48, ex)), 80), flush=True)
    w, h = 280, 180; S = np.ones((4 * h, 4 * w, 3), np.float32)
    for i, n in enumerate(ALL):
        if n != 'flat' and os.path.exists(f'{W}/{n}-w.npy'): S[i // 4 * h:i // 4 * h + h, i % 4 * w:i % 4 * w + w] = L5.shade(f'{W}/{n}', .45, w, h)
    print('w', L5.both(out + '/w', S, 86))
    if os.path.exists(f'{W}/flat-w.npy'): print('w-flat', L5.both(out + '/w-flat', L5.shade(f'{W}/flat', .75, 720, 720, True), 80))
def bunch(W, out):
    A = np.load(W + '/bunch5.npz'); J = json.load(open(W + '/bunch5.json')); q = .005; B = Bits(); bun, tie, wrap = [np.load(f'{W}/{n}-b.npz') for n in ('bun', 'tie', 'wrap')]; N = len(A['P']); H, U, cS = A['H'], A['U'], A['cS']; flat, mids = A['flat'], A['mids']
    cut_ = np.concatenate([[0], np.flatnonzero((np.diff(H) != 0) | (np.diff(A['GI']) != 0) | (np.diff(A['K']) != 0) | (np.diff(U[:, 1]) < -.5)) + 1, [N]]); assert len(cut_) == len(cS) + 1, (len(cut_), len(cS)); m_ = [int(np.argmax(np.diff(U[a:b, 1]) != 0)) + 1 for a, b in zip(cut_, cut_[1:])]          # where every fine part starts, and its columns
    def full(*z): F = np.zeros((2, N, 3), np.float32); [F.__setitem__((slice(None), d['used_' + n]), d[n]) for d, n in z]; return F
    S1, S2 = full((bun, 'small'), (tie, 'cord1'), (wrap, 'cord2')), full((wrap, 'small'), (tie, 'cord1'), (wrap, 'cord2')); b = 0; L1, L2, P = [], [], []
    for (k, cn, cm, g, _), p, e, m in list(zip(cS, cut_, cut_[1:], m_))[:-1]:
        k, cn, cm, g = int(k), int(cn), int(cm), int(g); n = (e - p) // m; wr = 1 if k in (3, 6, 7, 8, 9, 11, 13) else 0; side = (1, 1) if k in (3, 6, 7, 8, 11) else (0, 0) if k == 13 else (0, 1)          # round things show only their outside, which is the back of tubes and berries
        for S, L in ((S1, L1), (S2, L2)): L.append(np.concatenate([L5.look(L5.pool(S[s, p:e], n, m, cn, cm, wr), 1.28) for s in side], -1))
        puts(B, np.round(A['cP'][b:b + cn * cm].reshape(cn, cm, 3) / q).astype(int)); b += cn * cm; P.append([k, cn, cm, 0, g])
    L1, L2 = byte(np.concatenate(L1)), byte(np.concatenate(L2)); a = B.n(); light(B, L1, L1 * 0); light(B, L2, L1); c = B.n(); b = 0; g6 = []
    for k, n, m, N_, M_, w in GREEN[:6]: g6.append(np.concatenate([np.mean([L5.look(L5.pool(bun[f'rgreen{r}'][s, b:b + n * m], n, m, N_, M_, w), 1.28) for r in range(8)], 0) for s in (0, 1)], -1)); b += n * m
    g6 = byte(np.concatenate(g6)); light(B, g6, g6 * 0); last = None
    for f in flat: x = np.round(f / q).astype(int); puts(B, x - (0 if last is None else last)); last = x
    last = None
    for i in range(len(flat)):              # paper: its light at every fold
        z, (n, m) = (wrap[f'fold{i}'], mids[0].shape[:2]) if i < len(flat) - 1 else (wrap['paper'], ((cut_[-1] - cut_[-2]) // m_[-1], m_[-1])); x = byte(np.concatenate([L5.look(L5.pool(z[s], n, m, *flat[0].shape[:2], 0), 1.28) for s in (0, 1)], -1)); light(B, x, 0 * x if last is None else last); last = x
    who = {r['group']: i for i, r in enumerate(J['roses'])}; head = dict(q=q, parts=P, tie=J['tie'], ws=J['ws'], folds=flat[0].shape[:2], green=len(g6), groups=[dict(a=v, **(dict(rose=who[i]) if i in who else {})) for i, v in enumerate(J['a'])], roses=[dict(M=r['M'], key=r['shape']) for r in J['roses']])
    print('b5.bin', B.save(out + '/b5.bin', head), 'points', len(L1), 'numbers for shapes', a, 'and light', c - a)
    for n, z in (('bun', bun), ('wrap', wrap)): t = np.concatenate([L5.tiles(z[f'rose{r}'], 24, 1.28, 96, 26) for r in range(8)]); print('bl-' + n, L5.both(f'{out}/bl-{n}', L5.sheet(t, 36), 78))
if __name__ == '__main__':
    W, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True); do = sys.argv[3:] or ['shapes', 'pictures']
    if 'shapes' in do: shapes(W, out)
    if 'pictures' in do: pictures(W, out)
    if 'bunch' in do: bunch(W, out)
