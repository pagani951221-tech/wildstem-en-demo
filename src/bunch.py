# The finished bunch: where every stem goes, and the light on all of it.   blender -b -P src/bunch.py -- <out folder> [look out.png | bake]
import sys, os, math, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import rose as G
from rose import ss, lerp, PI
UP = np.array([0, 1., 0]); TIE = G.axis(np.array(12.5)); rs = np.random.RandomState(4); D2R = math.radians
nm = lambda v: v / np.linalg.norm(v)
def lean(a, t): return np.array([math.sin(a) * math.sin(t), math.cos(t), math.cos(a) * math.sin(t)])
def stem(a, t, ln, rb, end=-22.6):          # passes the tying point beside its neighbours, all slanting the same way round
    a, t = D2R(a), D2R(t); f = np.array([math.cos(a), 0, -math.sin(a)]); q = TIE + f * rb; t0 = t * .5; d0 = nm(lean(a, t0) + f * .10); d = lean(a, t); H = q + lean(a, (t0 + t) / 2) * ln
    b = q + d0 * (end + rs.uniform(-.5, .5) - q[1]) / d0[1]; c1, c2 = q + d0 * ln * .36, H - d * ln * .36
    def at(s):                              # s 0 cut end .. .4 tie .. 1 head
        if s < .4: return lerp(b, q, s / .4)
        u = (s - .4) / .6; return (1 - u) ** 3 * q + 3 * u * (1 - u) ** 2 * c1 + 3 * u * u * (1 - u) * c2 + u ** 3 * H
    return at, H, d, a
def tube(at, s0, s1, r0, r1, n=9):
    S = np.linspace(s0, s1, n); C = np.array([at(s) for s in S]); T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); an = np.linspace(-PI, PI, 9); x = np.cross(T, [0.31, .1, 1.]); x /= np.linalg.norm(x, axis=1, keepdims=True); y = np.cross(T, x); r = np.linspace(r0, r1, n)[:, None, None]
    return C[:, None] + r * (np.sin(an)[None, :, None] * y[:, None] + np.cos(an)[None, :, None] * x[:, None])
def frame(d, spin=0):                       # shortest turn from upright to d, then a little spin
    v = np.cross(UP, d); c = UP @ d; K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); M = np.eye(3) + K + K @ K / (1 + c); s, k = math.sin(spin), math.cos(spin); return M @ np.array([[k, 0, s], [0, 1, 0], [-s, 0, k]])
X9, Y9 = G.grid(9); X17, Y17 = G.grid()
SMALL, GROUPS, DAISY = [], [], []           # SMALL: (kind, 9 x 9 x 3)
def disc(o, along, n, R, cup=.12, long=1.12, ph=0):       # round leaf held at its edge
    x = np.cross(along, n); x = nm(x); n = np.cross(x, along); hw = 1 - .10 * Y9; l = (Y9 + 1) * R * long; X = X9 * R * hw
    z = cup * R * (X9 ** 2 * 1.3 + (Y9 * .6) ** 2) + .07 * R * np.sin(3 * np.arctan2(X9, Y9) + ph) * np.hypot(X9, Y9) ** 2 - .08 * l * l / R * .5
    return o + along * l[..., None] + x * X[..., None] + n * z[..., None]
def group(**k): GROUPS.append(dict(first=len(SMALL), daisies=[], **k)); return GROUPS[-1]
def done(g): g['n'] = len(SMALL) - g['first']
VAR = G.HEADS
#      angle lean length scale  shape(-1.. = stage of the first rose, 'v0' = other rose)  colour  spin
ROSES = [(22, 33, 14.4, .84, 'v0', 'pink', .3), (96, 35, 14.2, .88, 4, 'cream', -.4), (166, 32, 14.8, .84, 'v1', 'apricot', .5), (236, 35, 14.2, .86, 'v0', 'cream', 2.6), (302, 35, 14.0, .86, 3, 'apricot', 1.2),
         (338, 60, 14.0, .74, 'v1', 'pink', -1.0), (58, 60, 14.2, .72, 2, 'cream', .4), (268, 60, 14.0, .74, 2, 'pink', 2.0)]
CEN = [(np.array([0, 1.4, 0]), 4.5)]        # where the roses are, so nothing else grows through them
RAD = {'v0': 4.3, 'v1': 3.3, 2: 2.3, 3: 2.9, 4: 3.7}
def clear(p, m, d):                          # moves p out of every rose, away from its middle and a little up along d
    for _ in range(6):
        for c, r in CEN:
            v = p - c; l = np.linalg.norm(v)
            if l < r + m: p = c + nm(v / max(l, 1e-6) + d * .35) * (r + m)
    return p
inside = lambda p, m=0: any(np.linalg.norm(p - c) < r + m for c, r in CEN)
def build():
    k = 0; rb = lambda: .32 + .86 * ((k * .618) % 1) ** .6
    for a, t, ln, sc, sh, col, spin in ROSES:
        k += 1; g = group(type='rose', shape=sh, col=col); at, H, d, _ = stem(a, t, ln, rb()); CEN.append((H + d * 1.3 * sc, RAD[sh] * sc)); M = np.eye(4); M[:3, :3] = frame(d, spin) * sc; M[:3, 3] = H; g['M'] = M.round(4).T.reshape(-1).tolist(); g['a'] = a
        foot = H - d * 1.3 * sc; b2 = at; SMALL.append((2, tube(lambda s: b2(s) if s < .93 else lerp(b2(.93), foot, (s - .93) / .07), .4, 1, .19, .17))); SMALL.append((2, tube(at, 0, .42, .20, .19))); done(g)
    for a, t, ln, n in [(60, 27, 16.4, 7), (200, 28, 16.6, 7), (318, 48, 16.2, 6), (128, 52, 16.0, 5)]:                      # feverfew
        k += 1; g = group(type='sprig', a=a); at, H, d, _ = stem(a, t, ln, rb()); node = at(.74); SMALL.append((2, tube(at, 0, .74, .13, .10)))
        for j in range(n):
            w = j * 2.4 + a; r = 2.9 * math.sqrt((j + .5) / n); e = np.array([math.cos(w), 0, math.sin(w)]); e = e - d * (e @ d); p = clear(H + e * r + d * rs.uniform(-1.0, .6), .9, d); u = nm(d * 1.0 + e * r * .16 + UP * .3 + rs.uniform(-.2, .2, 3)); m = (node + p) / 2 + d * 1.0
            SMALL.append((2, tube(lambda s: (1 - s) ** 2 * node + 2 * s * (1 - s) * m + s * s * p, 0, 1, .055, .045))); R = rs.uniform(1.0, 1.3); f = frame(u, rs.uniform(0, 6)); g['daisies'].append([*(p + u * .10).round(3).tolist(), *u.round(3).tolist(), round(R, 3), round(rs.uniform(0, 6), 2), len(SMALL)])
            q = np.stack([X9 * R, .16 * R * np.hypot(X9, Y9) ** 2, Y9 * R], -1) @ f.T + p + u * .10; SMALL.append((7, q[:, ::-1]))
        done(g)
    for a, t, ln in [(130, 28, 17.0), (274, 30, 17.2), (2, 50, 16.0)]:                                                       # hypericum berries
        k += 1; g = group(type='sprig', a=a); at, H, d, _ = stem(a, t, ln, rb()); node = at(.80); SMALL.append((2, tube(at, 0, .80, .12, .09)))
        for j in range(9):
            w = j * 2.4 + a; r = 1.55 * math.sqrt((j + .3) / 9); e = np.array([math.cos(w), 0, math.sin(w)]); e = e - d * (e @ d); p0 = H + e * r - d * (r * .5 + rs.uniform(0, .5)); p = clear(p0, .5, d);
            if np.linalg.norm(p - p0) > .9: continue
            u = nm(p - node); m = (node + p) / 2 - e * .2
            SMALL.append((2, tube(lambda s: (1 - s) ** 2 * node + 2 * s * (1 - s) * m + s * s * p, 0, 1, .06, .05))); f = frame(u, w); th = np.linspace(-PI, PI, 9)[None]; v = np.linspace(0, PI, 9)[:, None]; R = rs.uniform(.36, .43)
            SMALL.append((6, np.stack([R * np.sin(v) * np.sin(th), R * 1.30 * (1 - np.cos(v)) - .02 + 0 * th, R * np.sin(v) * np.cos(th)], -1) @ f.T + p))
        for s, w in ((.70, 0), (.70, PI), (.78, 1.4)):
            c = at(s); e = nm(np.cross(d, [math.cos(w + a), .2, math.sin(w + a)])); SMALL.append((3, disc(c, nm(e + d * .5), nm(d - e * .4), .95, .1, 1.7, w)[:, ::-1]))
        done(g)
    for a, t, ln in [(38, 50, 18.6), (112, 47, 19.0), (182, 48, 19.6), (222, 54, 18.8), (290, 50, 18.6), (350, 66, 16.5)]:         # silver dollar eucalyptus
        k += 1; g = group(type='sprig', a=a); at, H, d, _ = stem(a, t, ln, rb()); SMALL.append((8, tube(at, 0, .46, .15, .13))); SMALL.append((8, tube(at, .44, 1, .13, .05))); m = 9
        for j in range(m):
            s = lerp(.60, 1, j / (m - 1)); c = at(s); T = nm(at(min(1, s + .01)) - at(s - .01)); w = j * 1.45 + a; R = lerp(1.95, .85, (j / (m - 1)) ** 1.4) * rs.uniform(.92, 1.08)
            for z in (0, PI) if j < m - 1 else (0,):
                e = nm(np.cross(T, [math.cos(w + z), .15, math.sin(w + z)]))
                v = c + e * R * 1.6 - TIE
                if inside(c + e * R, .1) or (v[1] < 8.5 and math.hypot(v[0], v[2]) > 1.7 + .92 * max(v[1], 0)): continue
                al = nm(e + T * rs.uniform(.25, .75) + UP * .1); SMALL.append((5, disc(c + e * .1, al, nm(T - e * .3), R, rs.uniform(.05, .2), 1.05, rs.uniform(0, 6))))
        done(g)
    for a, t, up in [(16, 56, 9.6), (84, 47, 9.6), (150, 44, 10), (208, 45, 10), (252, 47, 9.6), (322, 74, 7.0)]:            # rose leaves round the edge
        g = group(type='sprig', a=a); A, t = D2R(a), D2R(t); D = lean(A, t); o = TIE + lean(A, t * .45) * up; S = nm(np.cross(UP, D)); N = np.cross(D, S); q0 = dict(o=o, D=D, S=S, N=N); f = np.array([math.cos(A), 0, -math.sin(A)]); q = TIE + f * 1.25; b = q - nm(o - q) * 10.5
        SMALL.append((2, tube(lambda s: lerp(b, q, s / .5) if s < .5 else lerp(q, o, (s - .5) / .5), 0, 1, .13, .10)))
        P = [(1.6, 1, 3.1, 2.0), (1.6, -1, 3.0, 2.0), (3.7, 1, 4.0, 2.6), (3.7, -1, 4.1, 2.6), (5.0, 0, 5.0, 3.2)]
        for al, sd, L, W in P: SMALL.append((3, G.leaflet(dict(q0, al=al, sd=sd, L=L, W=W, ph=rs.uniform(0, 6.28, 4), fold=rs.uniform(.2, .45), drop=rs.uniform(.6, 1.2), twist=rs.uniform(-.25, .25)), X9, Y9)))
        SMALL.append((4, tube(lambda s: G.rachis(q0, s * 5.2), 0, 1, .09, .045))); done(g)
    return GROUPS, SMALL
# paper: a square sheet behind the bunch folds round to the front.  w 0 flat .. 1 wrapped
PU, PV = 41, 25
def paper(w):
    u = np.linspace(-1, 1, PU)[None]; v = np.linspace(0, 1, PV)[:, None]; A = D2R(205); W = 24; au = np.abs(u)
    tri = lambda x: np.abs((x % 1) - .5) * 4 - 1; pk = lambda c, w_: np.maximum(0, 1 - np.abs(au - c) / w_)
    top = 8.8 + 4.4 * pk(0, .30) + 3.6 * pk(.56, .24) - 3.6 * np.maximum(0, au - .78) / .22 + .25 * np.sin(u * 17 + 1); y = lerp(-8.4 - 1.3 * pk(0, .5) + .3 * np.sin(u * 9), top, v); h = np.maximum(y, 0); d = np.maximum(-y, 0)
    R1 = 1.98 + 1.02 * h - .012 * h * h + .56 * d; A1 = np.minimum(A, W / R1); th = u * A1; near = np.exp(-(y / 3.2) ** 2)
    R1 = R1 + .06 * th * near + .30 * tri(u * 6 + .25) * ss(-.5, 2.5, h) * (1 - .55 * ss(5, 11, h)) + .24 * tri(u * 5 + .1) * ss(.5, 5, d) + .14 * np.cos(u * 26 + 1) * near
    ww = max(w, .02) ** .9; Rr = lerp(W / A1, R1, ss(0, 1, w)); ph = th * ww; r = Rr / ww; x = r * np.sin(ph); z = -Rr + r * (1 - np.cos(ph)) - lerp(4.0, 0, ss(0, .8, w)) + (1 - w) * np.sin(u * 5) * .3
    crease = .12 * np.abs(np.sin(u * 11 + v * 7)) + .09 * np.abs(np.sin(u * 19 - v * 13)); z = z - crease * np.cos(ph); x = x + crease * np.sin(ph)
    return np.stack([x + TIE[0], y + TIE[1], z + TIE[2]], -1)
WS = [0, .16, .33, .5, .66, .82, 1.0]
def turn(P, a): c, s = math.cos(a), math.sin(a); x, z = P[..., 0] - TIE[0], P[..., 2] - TIE[2]; return np.stack([x * c + z * s + TIE[0], P[..., 1], z * c - x * s + TIE[2]], -1)
PTURN = .30                                  # the opening faces the camera of the last picture
def heads():                                 # patches of every shape used by a rose in the bunch
    return {'v0': G.head(VAR[0][1], VAR[0][0], VAR[0][2]), 'v1': G.head(VAR[1][1], VAR[1][0], VAR[1][2]), **{k: [p for p in G.patches(G.KEYS[k])[:72]] for k in (2, 3, 4)}}
def world(P, M): m = np.array(M).reshape(4, 4).T; return P @ m[:3, :3].T + m[:3, 3]
HERO = .80; TILE, CO, RO = 28, 34, 26
if __name__ == '__main__':
    import bpy, preview as V, bake as B
    from mathutils import Vector
    a = sys.argv[sys.argv.index('--') + 1:]; out, job = a[0], a[1]; build(); H = heads(); os.makedirs(out, exist_ok=True); big = []
    for g in GROUPS:
        if g['type'] == 'rose': g['tile'] = len(big); big += [(k, world(P, g['M'])) for k, P in H[g['shape']]]
    base = len(big); ALL = big + SMALL; hero = [(k, P) for k, P in G.patches(HERO)]; pap = [turn(paper(w), PTURN) for w in WS]; assert len(ALL) <= CO * RO, len(ALL)
    print('tiles', len(ALL), 'small', len(SMALL)); s = V.scene(); V.light(s)
    if job == 'look':
        C = dict(pink=(.86, .30, .34), cream=(.88, .78, .62), apricot=(.90, .50, .30)); cols = {k: V.leafy(k, c, tuple(x ** 1.3 for x in c)) for k, c in C.items()}
        M = {1: V.leafy('s', (.12, .22, .06), (.2, .36, .05), .25), 2: V.leafy('t', (.12, .23, .06), (.1, .2, .04), .05), 3: V.leafy('l', (.04, .12, .03), (.12, .28, .03), .3), 5: V.leafy('e', (.22, .33, .28), (.25, .38, .2), .25), 6: V.leafy('b', (.8, .28, .17), (.8, .2, .1), .2), 7: V.leafy('d', (.85, .85, .82), (.8, .8, .7), .3), 8: V.leafy('es', (.28, .17, .12), (.2, .1, .1), .05)}; M[4] = M[2]
        for g in GROUPS:
            if g['type'] == 'rose':
                for i, (k, P) in enumerate(H[g['shape']]): V.mesh('r', G.fine(world(P, g['M']), 2, 2), cols[g['col']] if k == 0 else M[k])
        for k, P in SMALL: V.mesh('s', G.fine(P, 2, 2), M[k])
        for i, (k, P) in enumerate(hero):
            if not (k in (3, 4)) : V.mesh('h', G.fine(P, 2, 2), cols['pink'] if k == 0 else M[k])
        if len(a) > 4 and a[4] != 'no': V.mesh('p', G.fine(turn(paper(float(a[4])), PTURN), 3, 3), V.leafy('paper', (.58, .38, .21), (.5, .3, .15), .15))
        VW = {'f': ((.4, -3.5, .3), .25, .62, 62), 't': ((.4, -2, .3), .2, 1.2, 55), 'l': ((.4, -9, .3), .3, .05, 62)}; t, az, el, d = VW[a[3]]; c = bpy.data.cameras.new('c'); c.angle = math.radians(28); o = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(o); s.camera = o; t = Vector((t[0], -t[2], t[1])); p = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * d + t; o.location = p; o.rotation_euler = (t - p).to_track_quat('-Z', 'Y').to_euler()
        s.render.resolution_x = s.render.resolution_y = 900; s.cycles.samples = 64; s.cycles.use_denoising = True; s.render.filepath = a[2]; s.render.image_settings.file_format = 'JPEG'; s.render.image_settings.quality = 90; bpy.ops.render.render(write_still=True)
    if job == 'bake':                        # the whole bunch is in the scene; light is written for the bunch, then the first rose, then the paper
        s.cycles.max_bounces = 14; s.cycles.diffuse_bounces = 12; s.cycles.transmission_bounces = 12; s.cycles.use_adaptive_sampling = False; s.render.bake.margin = 3; s.render.bake.margin_type = 'EXTEND'
        HI = {0: .93, 5: .55, 6: .80, 7: .85, 9: .80}; LO = {0: .30, 5: .15, 6: .20, 7: .30, 9: .20}; MX = {0: .38, 1: .25, 2: .03, 3: .30, 4: .03, 5: .22, 6: .15, 7: .30, 8: .03, 9: .16}; hi = lambda k: HI.get(k, .50); lo = lambda k: LO.get(k, .12); objs = {}
        def joined(name, L, T, co, ro):
            M = {k: V.leafy(name + str(k), (1, 1, 1), (1, 1, 1), MX[k]) for k in sorted({k for k, P in L if P is not None})}; idx = {k: i for i, k in enumerate(M)}; img = bpy.data.images.new(name, T * co, T * ro, float_buffer=True, is_data=True); vs, fs, uv, mi, b = [], [], [], [], 0
            for m in M.values(): n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img; m.node_tree.nodes.active = n
            for i, (k, P) in enumerate(L):
                if P is None: continue
                F = G.fine(P, 2, 2); n, m = F.shape[:2]; vs.append(F.reshape(-1, 3)[:, [0, 2, 1]] * [1, -1, 1]); q = np.arange(n * m).reshape(n, m) + b; f = np.stack([q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]], -1).reshape(-1, 4); fs.append(f); cx, cy = i % co, i // co
                u = (cx * T + .5 + np.linspace(0, 1, m) * (T - 1)) / (T * co); v = (cy * T + .5 + np.linspace(0, 1, n) * (T - 1)) / (T * ro); uv.append(np.stack(np.meshgrid(u, v), -1).reshape(-1, 2)); mi += [idx[k]] * len(f); b += n * m
            vs, fs, uv = np.concatenate(vs), np.concatenate(fs), np.concatenate(uv); e = bpy.data.meshes.new(name); e.from_pydata(vs.tolist(), [], fs.tolist()); e.polygons.foreach_set('material_index', mi); e.polygons.foreach_set('use_smooth', [True] * len(fs)); [e.materials.append(m) for m in M.values()]
            l = e.uv_layers.new(name='u'); l.data.foreach_set('uv', uv[fs.reshape(-1)].reshape(-1)); o = bpy.data.objects.new(name, e); bpy.context.collection.objects.link(o); objs[name] = (o, img, M)
        joined('bunch', ALL, TILE, CO, RO); joined('hero', [(k, None if k in (3, 4) else P) for k, P in hero], B.T, B.CO, B.RO); joined('paper', [(9, pap[-1])], 160, 1, 1); res = {n: [] for n in objs}
        for f in (hi, lo):
            for o, img, M in objs.values():
                for k, m in M.items():
                    for n in m.node_tree.nodes:
                        if n.type == 'BSDF_DIFFUSE': n.inputs[0].default_value = (f(k),) * 3 + (1,)
                        if n.type == 'BSDF_TRANSLUCENT': n.inputs[0].default_value = (f(k) ** 1.25,) * 3 + (1,)
            for name, (o, img, M) in objs.items():
                s.cycles.samples = {'bunch': 110, 'hero': 160, 'paper': 200}[name]; s.render.bake.margin = 3; objs['paper'][0].hide_render = name != 'paper'          # flowers are lit as before the paper goes on
                for side in (0, 1):
                    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
                    if side: o.data.flip_normals()
                    bpy.ops.object.bake(type='COMBINED', use_clear=True, margin=3); w, h = img.size; a4 = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a4); res[name].append(a4.reshape(h, w, 4)[..., 1].copy())
                    if side: o.data.flip_normals()
            print('pass', flush=True)
        for n, r in res.items(): np.save(f'{out}/b-{n}.npy', np.array([r[0], r[1], r[2], r[3]])[[0, 2, 1, 3]])     # front bright, front dark, back bright, back dark
        np.savez(out + '/bunch.npz', v0=np.array([P for _, P in H['v0']]), v1=np.array([P for _, P in H['v1']]), small=np.array([P for _, P in SMALL]), paper=np.array(pap)); json.dump(dict(groups=GROUPS, kinds=[k for k, _ in SMALL], tile=[TILE, CO, RO], base=base, tie=TIE.round(3).tolist(), hero=HERO, ws=WS), open(out + '/bunch.json', 'w')); print('done')
