# Cycles pictures of the round 5 rose.   blender -b -P src/shot5.py -- <geometry.npz> <out without ending> <view> <width> <height> <samples> [jobs]
# views: d, m = the page's own first screen, or 't,a,e,d,x,y' numbers.  jobs: p the rose on nothing, w the light on the wall (or table) behind it, b the light on every point of the mesh, front and back
import bpy, sys, os, json, math, numpy as np
from mathutils import Vector as V
npz, out, view, W, H, spp, *jobs = sys.argv[sys.argv.index('--') + 1:]; W, H, spp = int(W), int(H), int(spp); jobs = (jobs or ['pw'])[0]; D = dict(np.load(npz)); MAPS = os.environ.get('MAPS', os.path.dirname(npz)); O = json.loads(os.environ.get('OPT', '{}'))
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; co = bpy.context.collection; B = lambda p: V((float(p[0]), float(-p[2]), float(p[1]))); hexl = lambda h: tuple(((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]) + (1.,)
def mesh(name, P, F, mats, cols={}, mi=None, uv=None):
    me = bpy.data.meshes.new(name); me.vertices.add(len(P)); me.vertices.foreach_set('co', np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1).astype(np.float32).ravel()); F = F.astype(np.int32); tri = F[:, 0] == F[:, 3]; n = np.where(tri, 3, 4); st = np.concatenate([[0], np.cumsum(n)[:-1]]).astype(np.int32); keep = np.ones(F.shape, bool); keep[tri, 3] = False; li = F[keep]
    me.loops.add(len(li)); me.loops.foreach_set('vertex_index', li); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', st); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool))
    for m in mats: me.materials.append(m)
    if mi is not None: me.polygons.foreach_set('material_index', mi.astype(np.int32))
    for k, a in cols.items():
        if a.ndim == 2: me.attributes.new(k, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', a.astype(np.float32).ravel())
        else: me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', a.astype(np.float32).ravel())
    if uv is not None: me.uv_layers.new(name='u').data.foreach_set('uv', uv[li].astype(np.float32).ravel())
    me.update(); o = bpy.data.objects.new(name, me); co.objects.link(o); return o
class M:                                     # small helper for shader nodes
    def __init__(s, name): s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes['Principled BSDF']; s.o = s.t.nodes['Material Output']
    def put(s, i, v): s.t.links.new(v, i) if isinstance(v, bpy.types.NodeSocket) else setattr(i, 'default_value', v)
    def n(s, k, inp={}, out=0, **a):
        x = s.t.nodes.new('ShaderNode' + k); [setattr(x, q, v) for q, v in a.items()]; [s.put(x.inputs[q], v) for q, v in inp.items()]; return x.outputs[out] if out is not None else x
    def at(s, k, out='Fac'): return s.n('Attribute', out=out, attribute_name=k)
    def f(s, op, *a): return s.n('Math', dict(enumerate(a)), operation=op)
    def mix(s, f, a, b, mode='MIX'): return s.n('MixRGB', {'Fac': f, 'Color1': a, 'Color2': b}, blend_type=mode)
    def ramp(s, v, a, b, c=0., d=1.): return s.n('MapRange', {'Value': v, 'From Min': a, 'From Max': b, 'To Min': c, 'To Max': d}, interpolation_type='SMOOTHSTEP')
    def img(s, f, uv, **k): i = bpy.data.images.load(MAPS + '/' + f, check_existing=True); i.colorspace_settings.name = 'Non-Color'; return s.n('TexImage', {'Vector': uv}, image=i, extension='EXTEND', **k)
    def noise(s, v, sc, det=3., r=.55, out=0): return s.n('TexNoise', {'Vector': v, 'Scale': sc, 'Detail': det, 'Roughness': r}, out=out)
FLIP = []                                    # 1 while the backs are baked: the mesh is turned inside out then, the skin is not
def backside(m): f = m.n('Value'); FLIP.append(f); return m.f('ABSOLUTE', m.f('SUBTRACT', m.n('NewGeometry', out='Backfacing'), f))
# ---------- petals: one thin sheet with a front, a back and a colour of the light that comes through
C = dict(heart='#ec7070', mid='#f5a39c', out='#fee4da', pale='#fff1e9', foot='#e9e2a8', thru='#f0594e', thru2='#fcc0a8', lip='#ea7a7e', guard='#c3cf8c', bruise='#b0835c', glow='#ffc4ae'); C.update(O.get('C', {}))
KIND = dict(pink={}, cream=dict(heart='#f6d5a8', mid='#fbebd2', out='#fff9ee', pale='#fffcf5', foot='#e2e4ae', thru='#f6cc92', thru2='#fdecd0', lip='#f5dab8', glow='#fff0d6'), apricot=dict(heart='#ee8a54', mid='#f6b68a', out='#fcdcc0', pale='#fff0e0', foot='#eadb98', thru='#f07a38', thru2='#fabd8a', lip='#ec9564', glow='#ffc594'))
def petals(kind='pink'):
    C_ = dict(C, **KIND[kind]); return _petals({k: hexl(v) for k, v in C_.items()})
def _petals(C):
    m = M('petal'); s, t, e, h, h2, g, X = [m.at(k) for k in ('s', 't', 'e', 'h', 'h2', 'g', 'X')]; uv = m.n('UVMap', uv_map='u'); pos = m.n('TexCoord', out='Object'); back = backside(m)
    v = m.img('veins.png', uv); fan = m.img('fan.png', uv); big = m.noise(pos, .9, 3.); mid = m.noise(pos, 3.2, 4.); ts = m.f('ADD', t, m.f('MULTIPLY', m.f('SUBTRACT', mid, .5), .30))
    sx = m.n('SeparateXYZ', {0: uv}, None); fx, fy = m.f('SUBTRACT', sx.outputs[0], .5), m.f('ADD', sx.outputs[1], .16); fa = m.f('ARCTAN2', fx, fy); fr = m.f('SQRT', m.f('ADD', m.f('MULTIPLY', fx, fx), m.f('MULTIPLY', fy, fy)))                # fine streaks that fan out from the foot like the veins
    fine = m.noise(m.n('CombineXYZ', {0: m.f('MULTIPLY', fa, 58.), 1: m.f('MULTIPLY', fr, 5.), 2: m.f('MULTIPLY', h, 40.)}), 1., 4., .62); wide = m.noise(m.n('CombineXYZ', {0: m.f('MULTIPLY', fa, 11.), 1: m.f('MULTIPLY', fr, 2.2), 2: m.f('MULTIPLY', h2, 40.)}), 1., 3.)
    body = m.mix(m.ramp(m.f('ADD', s, m.f('MULTIPLY', m.f('SUBTRACT', h, .5), .22)), .10, .55), C['heart'], C['mid']); body = m.mix(m.ramp(m.f('ADD', s, m.f('MULTIPLY', m.f('SUBTRACT', h2, .5), .22)), .50, .98), body, C['out'])
    c = m.mix(m.ramp(ts, .10, .72, .62, 0.), body, C['pale']); c = m.mix(m.f('MULTIPLY', m.ramp(e, .60, .12, 0., .40), m.ramp(big, .40, .62)), c, C['lip'])                                      # paler above the foot, a little deeper towards the lip
    c = m.mix(m.f('MULTIPLY', m.ramp(big, .35, .72), .34), c, C['pale']); c = m.mix(m.f('MULTIPLY', m.ramp(v, .04, .70), m.ramp(s, .55, 1., .36, .25)), c, C['lip']); c = m.mix(m.f('MULTIPLY', m.ramp(fine, .42, .70), m.ramp(s, .55, 1., .34, .22)), c, C['lip']); c = m.mix(m.f('MULTIPLY', m.ramp(wide, .50, .72), .38), c, C['pale']); foot = m.ramp(ts, .30, .02, 0., .85); c = m.mix(foot, c, C['foot'])
    backc = m.mix(.38, c, C['pale']); c = m.mix(back, backc, c)      # the back of a petal is paler (the mesh faces outwards, so the inside of the flower is its back side)
    streak = m.f('MULTIPLY', g, m.f('MULTIPLY', m.ramp(m.f('ADD', m.f('ABSOLUTE', X), m.f('MULTIPLY', m.f('SUBTRACT', mid, .5), .8)), .62, .05), m.ramp(ts, .98, .35))); c = m.mix(m.f('MULTIPLY', streak, .85), c, C['guard'])
    sp = m.ramp(m.noise(pos, 5.5, 5., .7), .66, .76); rim = m.ramp(m.f('ADD', e, m.f('MULTIPLY', m.f('SUBTRACT', m.noise(pos, 9., 4.), .5), .12)), .10, .01); br = m.f('MULTIPLY', m.f('MULTIPLY', rim, m.ramp(m.noise(pos, .70, 2.), .56, .62)), m.f('MULTIPLY', m.ramp(s, .62, .80), m.ramp(h2, .42, .58))); br = m.f('ADD', br, m.f('MULTIPLY', sp, m.f('MULTIPLY', g, .6))); c = m.mix(m.f('MULTIPLY', br, .80), c, C['bruise'])          # a dry edge or a bruise on a few outer petals
    th = m.mix(m.ramp(s, .25, 1.), C['thru'], C['thru2']); th = m.mix(m.ramp(e, .34, .03, 0., .60), th, C['glow']); th = m.mix(m.f('ADD', m.f('MULTIPLY', v, .74), m.f('MULTIPLY', m.ramp(fine, .45, .72), .16)), th, m.mix(1., th, (.62, .30, .30, 1), 'MULTIPLY')); th = m.mix(foot, th, C['foot']); th = m.mix(m.f('MULTIPLY', streak, .6), th, C['guard']); th = m.mix(m.f('MULTIPLY', br, .7), th, C['bruise'])
    cell = m.noise(pos, 95., 2., .6); hgt = m.f('ADD', m.f('MULTIPLY', fan, .8), m.f('ADD', m.f('MULTIPLY', v, O.get('vb', .10)), m.f('MULTIPLY', cell, O.get('cell', .16)))); hgt = m.f('ADD', hgt, m.f('ADD', m.f('MULTIPLY', m.noise(pos, 7., 3.), .45), m.f('MULTIPLY', fine, .42))); nb = m.n('Bump', {'Strength': O.get('bump', .35), 'Distance': .022, 'Height': hgt})
    b = m.b.inputs; m.put(b['Base Color'], c); m.put(b['Roughness'], m.ramp(mid, .3, .7, .54, .70)); b['Specular IOR Level'].default_value = O.get('spec', .30); m.put(b['Sheen Weight'], m.ramp(e, .0, .12, .06, O.get('sheen', .34))); b['Sheen Roughness'].default_value = .45; b['Sheen Tint'].default_value = hexl('#ffd9d2'); m.put(b['Normal'], nb)
    tr = m.n('BsdfTranslucent', {'Color': th, 'Normal': nb}); mx = m.n('MixShader', {0: m.ramp(e, .02, .30, min(.80, O.get('thru', .50) + .24), O.get('thru', .50)), 1: m.b.outputs[0], 2: tr}); m.t.links.new(mx, m.o.inputs[0]); return m.m
uvp = np.stack([.5 + D['X'] * .5 * .95, .5 + (2 * D['t'] - 1) * .5 * .97], -1); SKIN = ('s', 't', 'e', 'h', 'h2', 'g', 'X'); mesh('petals', D['P'], D['F'], [petals()], {k: D[k] for k in SKIN}, uv=uvp)
# ---------- water
if O.get('wet', 1):
    m = M('water'); gl = m.n('BsdfGlass', {'Color': (1, 1, 1, 1), 'Roughness': 0., 'IOR': 1.333}); m.t.links.new(gl, m.o.inputs[0]); dr = mesh('drops', D['dP'], D['dF'], [m.m]); dr.cycles.is_caustics_caster = True; bpy.data.objects['petals'].cycles.is_caustics_receiver = True
# ---------- greens
def green(k):
    m = M('g%d' % k); uv = m.n('UVMap', uv_map='u'); pos = m.n('TexCoord', out='Object'); h = m.at('h'); b = m.b.inputs; n1 = m.noise(pos, 2.2, 4.); n2 = m.noise(pos, 11., 4., .65); back = backside(m); sep = m.n('SeparateXYZ', {0: uv}, None); u, v = sep.outputs[0], sep.outputs[1]; thru = 0
    if k == 5:                              # leaf: two greens, pale raised net, quilted between the side veins, red at the teeth; the underside is grey green
        vn = m.img('leaf.png', uv); q = m.img('quilt.png', uv); c = m.mix(m.ramp(m.f('ADD', m.f('MULTIPLY', n1, .5), m.f('MULTIPLY', h, .75)), .42, .84), hexl('#22452c'), hexl('#6b9340')); c = m.mix(m.f('MULTIPLY', m.ramp(vn, .15, .8), .50), c, hexl('#86a35f')); c = m.mix(m.f('MULTIPLY', m.ramp(n2, .55, .8), .25), c, hexl('#6d7f36')); ed = m.f('ABSOLUTE', m.f('SUBTRACT', m.f('MULTIPLY', u, 2.), 1.)); c = m.mix(m.ramp(ed, .93, 1., 0., .45), c, hexl('#7a4a34')); under = m.mix(m.f('MULTIPLY', m.ramp(vn, .10, .7), .7), hexl('#8ba783'), hexl('#bccfa4')); c = m.mix(back, c, under)
        hg = m.f('ADD', m.f('MULTIPLY', q, .55), m.f('MULTIPLY', vn, -.45)); hg = m.f('ADD', hg, m.f('MULTIPLY', n2, .10)); nb = m.n('Bump', {'Strength': .8, 'Distance': .05, 'Height': hg}); m.put(b['Roughness'], m.ramp(n2, .3, .7, .34, .52)); b['Specular IOR Level'].default_value = .42; tc = m.mix(m.f('MULTIPLY', vn, .6), hexl('#7fa32e'), hexl('#4c6c22')); thru = .30
    elif k == 1:                            # sepal
        c = m.mix(m.ramp(n1, .35, .7), hexl('#5f8440'), hexl('#86a558')); c = m.mix(m.ramp(v, .45, 1., 0., .45), c, hexl('#9a6a4c')); fine = m.n('TexNoise', {'Vector': m.n('VectorMath', {0: uv, 1: (34., 3., 1.)}, operation='MULTIPLY'), 'Scale': 1., 'Detail': 3.}); c = m.mix(m.f('MULTIPLY', fine, .35), c, hexl('#a8c07c')); c = m.mix(back, c, hexl('#b9c79a')); nb = m.n('Bump', {'Strength': .5, 'Distance': .03, 'Height': m.f('ADD', fine, m.f('MULTIPLY', n2, .4))}); b['Roughness'].default_value = .55; b['Specular IOR Level'].default_value = .30; b['Sheen Weight'].default_value = .15; tc = hexl('#a3bd4e'); thru = .28
    else:
        st = m.n('TexNoise', {'Vector': m.n('VectorMath', {0: uv, 1: (22., 1.2, 1.)}, operation='MULTIPLY'), 'Scale': 1., 'Detail': 4.}); c = m.mix(m.ramp(n1, .30, .75), hexl('#5d803f'), hexl('#7b9a4e')); c = m.mix(m.f('MULTIPLY', st, .5), c, hexl('#9db56c')); red = {2: .10, 3: .45, 4: .75, 6: .55}[k]; c = m.mix(m.f('MULTIPLY', m.ramp(m.noise(pos, .55, 3.), .42, .68), red), c, hexl('#8d4a3c'))
        if k == 4: c = m.mix(m.ramp(v, .25, 1.), c, hexl('#a86a4a'))
        nb = m.n('Bump', {'Strength': .35, 'Distance': .02, 'Height': m.f('ADD', st, m.f('MULTIPLY', n2, .5))}); b['Roughness'].default_value = .46; b['Specular IOR Level'].default_value = .38; b['Subsurface Weight'].default_value = .25; b['Subsurface Radius'].default_value = (.5, 1., .25); b['Subsurface Scale'].default_value = .08
    m.put(b['Base Color'], c); m.put(b['Normal'], nb)
    if thru: m.t.links.new(m.n('MixShader', {0: thru, 1: m.b.outputs[0], 2: m.n('BsdfTranslucent', {'Color': tc, 'Normal': nb})}), m.o.inputs[0])
    return m.m
if len(D['gF']): K = D['gK'][D['gF'][:, 0]]; q = K < 4 if O.get('bunch') else K > 0; K = K[q]; G = mesh('greens', D['gP'], D['gF'][q], [green(k) if k else green(2) for k in range(7)], dict(h=D['gH']), mi=K, uv=D['gU'])
# ---------- the rest of the bunch (bunch5.py)
def simple(name, build):                     # a skin with one colour rule; build gives colour, bump height, bump distance, roughness, shine, light through
    m = M(name); uv = m.n('UVMap', uv_map='u'); pos = m.n('TexCoord', out='Object'); sep = m.n('SeparateXYZ', {0: uv}, None); back = backside(m); c, h, d, ro, sp, tc, th = build(m, sep.outputs[0], sep.outputs[1], pos, m.at('h'), back, uv); b = m.b.inputs; m.put(b['Base Color'], c); m.put(b['Roughness'], ro); b['Specular IOR Level'].default_value = sp; nb = m.n('Bump', {'Strength': .8, 'Distance': d, 'Height': h}); m.put(b['Normal'], nb)
    if th: m.t.links.new(m.n('MixShader', {0: th, 1: m.b.outputs[0], 2: m.n('BsdfTranslucent', {'Color': tc, 'Normal': nb})}), m.o.inputs[0])
    return m.m
def euc(m, u, v, pos, h, back, uv):          # round silver leaf: bloom like dust, a pale vein, a reddish rim
    a = m.f('MULTIPLY', m.f('SUBTRACT', u, .5), 6.2832); n = m.noise(pos, 1.6, 4.); x = m.f('MULTIPLY', v, m.f('SINE', a)); y = m.f('MULTIPLY', v, m.f('COSINE', a)); rib = m.ramp(m.f('ABSOLUTE', x), .035, .0); sv = m.f('PINGPONG', m.f('ADD', m.f('MULTIPLY', y, 5.2), m.f('MULTIPLY', m.f('ABSOLUTE', x), -5.)), .5); side = m.f('MULTIPLY', m.ramp(sv, .07, .0), m.ramp(v, 1., .7)); c = m.mix(m.ramp(m.f('ADD', n, m.f('MULTIPLY', h, .4)), .45, .95), hexl('#7f988c'), hexl('#a9bfae')); c = m.mix(m.f('MULTIPLY', m.ramp(m.noise(pos, 9., 4., .65), .4, .7), .35), c, hexl('#c3d2c6')); c = m.mix(m.f('ADD', m.f('MULTIPLY', rib, .55), m.f('MULTIPLY', side, .25)), c, hexl('#cfd9b8')); c = m.mix(m.ramp(v, .95, 1., 0., .55), c, hexl('#b58a76')); return c, m.f('ADD', m.f('MULTIPLY', rib, .5), m.f('MULTIPLY', side, .3)), .03, .62, .25, hexl('#a9bb6a'), .16
def berry(m, u, v, pos, h, back, uv): n = m.noise(pos, 3., 3.); c = m.mix(m.ramp(m.f('ADD', n, m.f('MULTIPLY', m.f('SUBTRACT', h, .5), .5)), .3, .8), hexl('#b8342b'), hexl('#dd6a4a')); c = m.mix(m.ramp(v, .93, .99), c, hexl('#3a2a18')); c = m.mix(m.ramp(v, .12, .03), c, hexl('#8b9a4a')); m.b.inputs['Subsurface Weight'].default_value = .3; m.b.inputs['Subsurface Radius'].default_value = (1., .3, .2); m.b.inputs['Subsurface Scale'].default_value = .12; return c, n, .004, .24, .5, None, 0
def estem(m, u, v, pos, h, back, uv): return m.mix(m.ramp(m.noise(pos, 1.4, 4.), .35, .7), hexl('#8f8b70'), hexl('#8d6b58')), m.noise(pos, 12., 4.), .01, .6, .25, None, 0
def paper(m, u, v, pos, h, back, uv):        # kraft paper: fibres, and the small folds it got from handling
    q = m.n('VectorMath', {0: uv, 1: (41., 26., 1.)}, operation='MULTIPLY'); r1 = m.f('ABSOLUTE', m.f('SUBTRACT', m.noise(q, .22, 2., .5), .5)); r2 = m.f('ABSOLUTE', m.f('SUBTRACT', m.noise(q, .55, 2., .5), .5)); cr = m.f('ADD', m.ramp(r1, .10, .0), m.f('MULTIPLY', m.ramp(r2, .12, .0), .45)); fb = m.n('TexNoise', {'Vector': m.n('VectorMath', {0: q, 1: (3., 34., 1.)}, operation='MULTIPLY'), 'Scale': .5, 'Detail': 5.}); sp = m.noise(q, 16., 3., .7); c = m.mix(m.ramp(fb, .3, .7), hexl('#bd9468'), hexl('#cfa97e')); c = m.mix(m.f('MULTIPLY', m.ramp(sp, .60, .70), .5), c, hexl('#8f6a45')); c = m.mix(m.f('MULTIPLY', cr, .18), c, hexl('#e0c29c')); return c, m.f('ADD', m.f('MULTIPLY', cr, 1.), m.f('MULTIPLY', fb, .08)), .09, .82, .18, hexl('#d79a55'), .10
def string(m, u, v, pos, h, back, uv): n = m.noise(pos, 26., 4., .7); m.b.inputs['Sheen Weight'].default_value = .5; m.b.inputs['Sheen Roughness'].default_value = .5; return m.mix(m.ramp(n, .3, .72), hexl('#a98a5e'), hexl('#dcc7a0')), n, .035, .85, .15, hexl('#e0c090'), .06
def ray(m, u, v, pos, h, back, uv): n = m.n('TexNoise', {'Vector': m.n('VectorMath', {0: uv, 1: (9., .8, 1.)}, operation='MULTIPLY'), 'Scale': 1., 'Detail': 3.}); return m.mix(m.ramp(v, .22, .0), m.mix(m.f('MULTIPLY', n, .25), hexl('#fdfcf6'), hexl('#e9ead9')), hexl('#dfe3a8')), n, .02, .55, .25, hexl('#f6f5dc'), .34
def button(m, u, v, pos, h, back, uv): return m.mix(m.ramp(m.noise(pos, 14., 2.), .35, .7), hexl('#e8a714'), hexl('#fbd34a')), m.noise(pos, 30., 3.), .02, .6, .25, None, 0
if O.get('bunch'):
    A = dict(np.load(O['bunch'])); J = json.load(open(O['bunch'].replace('.npz', '.json'))); skins, shapes = {}, {}; ng = len(J['a'])
    for i, q in enumerate(J['roses']):
        if q['shape'] not in shapes: shapes[q['shape']] = dict(np.load(O['shapes'] + '%g.npz' % q['shape']))
        g = shapes[q['shape']]; col = q['col']; skins[col] = skins.get(col) or petals(col); T4 = np.array(q['M'], float).reshape(4, 4).T; to = lambda p: p @ T4[:3, :3].T + T4[:3, 3]
        mesh('rose%d' % i, to(g['P']), g['F'], [skins[col]], {k: g[k] for k in SKIN}, uv=np.stack([.5 + g['X'] * .475, .5 + (2 * g['t'] - 1) * .485], -1)); k = g['gK'][g['gF'][:, 0]]; w = k < 3; skins['g'] = skins.get('g') or [green(j) if j else green(2) for j in range(3)]; mesh('rgreen%d' % i, to(g['gP']), g['gF'][w], skins['g'], dict(h=g['gH']), mi=k[w], uv=g['gU'])
    mats = {3: green(3), 5: green(5), 6: green(6), 7: simple('berry', berry), 8: simple('estem', estem), 9: simple('euc', euc), 10: simple('paper', paper), 11: simple('string', string), 12: simple('ray', ray), 13: simple('button', button)}; ks = A['K'][A['F'][:, 0]]; gs = A['GI'][A['F'][:, 0]]
    def some(name, w): F = A['F'][w]; used = np.unique(F); at = np.zeros(len(A['P']), int); at[used] = np.arange(len(used)); km = sorted(set(ks[w].tolist())); o = mesh(name, A['P'][used], at[F], [mats[k] for k in km], dict(h=A['H'][used]), mi=np.searchsorted(km, ks[w]), uv=A['U'][used]); o['used'] = 1; return o, used
    USED = {}; small, USED['small'] = some('small', gs < ng); cord1, USED['cord1'] = some('cord1', gs == ng); cord2, USED['cord2'] = some('cord2', gs == ng + 1); sheet, USED['paper'] = some('paper', gs == ng + 2); st = O.get('stage', 'gathered')
    for o, on in ((cord1, st != 'gathered'), (cord2, st == 'wrapped'), (sheet, st == 'wrapped')): o.hide_render = not on
# ---------- camera: the page's own
land = dict(t=(0, 1.0, 0), a=.34, e=.86, d=16.3, x=.226, y=-.012); port = dict(t=(0, 1.1, 0), a=.34, e=.92, d=22.5, x=.03, y=-.128); hero = view in 'dm'
if hero: cam = land if view == 'd' else port
else: v = [float(x) for x in view.split(',')]; cam = dict(t=(v[0], v[1], v[2]), a=v[3], e=v[4], d=v[5], x=v[6], y=v[7])
cam.update(O.get('cam', {})); c = bpy.data.cameras.new('c'); cm = bpy.data.objects.new('c', c); co.objects.link(cm); S.camera = cm; T = np.array(cam['t'], float); di = np.array([math.sin(cam['a']) * math.cos(cam['e']), math.sin(cam['e']), math.cos(cam['a']) * math.cos(cam['e'])]); pos = T + cam['d'] * di; cm.location = B(pos); cm.rotation_euler = (B(T) - B(pos)).to_track_quat('-Z', 'Y').to_euler()
c.sensor_fit = 'VERTICAL'; c.sensor_height = 24; c.lens = 12 / math.tan(math.radians(O.get('half', 14))); c.shift_x = -cam['x'] * W / H; c.shift_y = -cam['y'] * -1; c.clip_end = 5000; c.dof.use_dof = True; c.dof.focus_distance = cam['d'] - O.get('focus', 2.1); c.dof.aperture_fstop = O.get('fstop', .55)
def frame(b): h = b[3] - b[2]; c.lens = 24 / h; c.shift_x = (b[0] + b[1]) / 2 / h; c.shift_y = (b[2] + b[3]) / 2 / h      # picture edges as slopes from the line of sight: left, right, bottom, top
if 'box' in O: frame(O['box'])
right = np.array([math.cos(cam['a']), 0, -math.sin(cam['a'])]); upv = np.cross(di, right); upv = upv if upv[1] > 0 else -upv
# ---------- one big window on the left and a little behind, a weak white card on the right
def area(p, at, w, h, e, c, spread=PI if (PI := math.pi) else 0):
    l = bpy.data.lights.new('w', 'AREA'); l.shape = 'RECTANGLE'; l.size = w; l.size_y = h; l.energy = e; l.color = c; l.spread = spread; o = bpy.data.objects.new('w', l); co.objects.link(o); o.location = B(p); o.rotation_euler = (B(at) - B(p)).to_track_quat('-Z', 'Y').to_euler(); return o
L = dict(key=(-.9, .5, .25), kd=34., ks=(18., 22.), ke=2.2e4, fill=(.95, .10, .55), fd=40., fs=30., fe=7e2, room=.6, roomc='#dfe3f2'); L.update(O.get('L', {})); w3 = lambda v: right * v[0] + upv * v[1] + di * v[2]; mid = np.array([0, 1.6, 0.]); un = lambda v: v / np.linalg.norm(v)
key = area(mid + un(w3(L['key'])) * L['kd'], mid, L['ks'][0], L['ks'][1], L['ke'], (1., .965, .92)); fil = area(mid + un(w3(L['fill'])) * L['fd'], mid, L['fs'], L['fs'], L['fe'], (.95, .97, 1.))
key.data.cycles.is_caustics_light = bool(O.get('wet', 1)); wd = bpy.data.worlds.new('room'); S.world = wd; wd.use_nodes = True; bg = wd.node_tree.nodes['Background']; bg.inputs[0].default_value = hexl(L['roomc']); bg.inputs[1].default_value = L['room']
# ---------- the wall behind: only to learn how much light reaches it (the page has the colour)
wall = 0
def make_wall():
    m = M('wall'); d = m.n('BsdfDiffuse', {'Color': (.8, .8, .8, 1)}); m.t.links.new(d, m.o.inputs[0]); ce = mid - di * O.get('wall', 9.5); q = 400.; fl = O.get('floor'); P = np.array([ce + right * x + upv * y if fl is None else np.array([x, fl, -y]) for x, y in ((-q, -q), (q, -q), (q, q), (-q, q))]); return mesh('wall', P, np.array([[0, 1, 2, 3]]), [m.m])
S.render.engine = 'CYCLES'; P_ = bpy.context.preferences.addons['cycles'].preferences; P_.compute_device_type = 'OPTIX'; P_.get_devices(); [setattr(d, 'use', d.type == 'OPTIX') for d in P_.devices]; cy = S.cycles; cy.device = 'GPU'; cy.use_adaptive_sampling = True; cy.adaptive_threshold = O.get('noise', .02); cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'; cy.denoising_use_gpu = True
cy.max_bounces = 16; cy.diffuse_bounces = 12; cy.transmission_bounces = 12; cy.glossy_bounces = 3; cy.transparent_max_bounces = 6; cy.sample_clamp_indirect = 8; cy.use_light_tree = False; cy.filter_width = 1.3
def shot(f, w, h, n, clear):
    i = S.render.image_settings; i.file_format = 'OPEN_EXR'; i.color_mode = 'RGBA'; i.color_depth = '16'; i.exr_codec = 'ZIP'; S.view_settings.view_transform = 'Standard'; S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = w, h, 100; S.render.film_transparent = clear; cy.denoising_prefilter = 'ACCURATE'; cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; cy.samples = n; S.render.filepath = f + '.exr'; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(f + '.exr'); im.colorspace_settings.name = 'Non-Color'; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); np.save(f + '.npy', a.reshape(h, w, 4)[::-1].astype(np.float16)); bpy.data.images.remove(im); os.remove(f + '.exr')
def bake(o, n):                              # light on every point of a mesh, seen from the camera: [front, back] x points x 3
    me = o.data; a = me.color_attributes.new('L', 'FLOAT_COLOR', 'POINT'); me.color_attributes.active_color = a; b = S.render.bake; b.target = 'VERTEX_COLORS'; b.view_from = 'ACTIVE_CAMERA'; cy.samples = n; cy.use_adaptive_sampling = False; bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; r = []
    for f in (0., 1.):
        bpy.ops.object.bake(type='COMBINED'); x = np.empty(len(me.vertices) * 4, np.float32); me.color_attributes['L'].data.foreach_get('color', x); r.append(x.reshape(-1, 4)[:, :3].astype(np.float16)); me.flip_normals()
        for v in FLIP: v.default_value = 1. - f
    cy.use_adaptive_sampling = True; return np.array(r)
table = O.get('floor') is not None
if table: wall = make_wall(); wall.visible_camera = False
if 'p' in jobs: shot(out, W, H, spp, True)
if 'b' in jobs:
    more = {}
    if O.get('stage') == 'wrapped':          # the sheet of paper at every fold
        for i, m in enumerate(A['mids'][:-1]):
            n1, n2 = m.shape[:2]; k = np.arange(n1 * n2).reshape(n1, n2); u = np.stack(np.meshgrid(np.linspace(0, 1, n2), np.linspace(0, 1, n1)), -1).reshape(-1, 2); q = mesh('fold%d' % i, m.reshape(-1, 3), np.stack([k[:-1, :-1], k[1:, :-1], k[1:, 1:], k[:-1, 1:]], -1).reshape(-1, 4), [mats[10]], dict(h=np.full(n1 * n2, .5)), uv=u); sheet.hide_render = cord2.hide_render = True; more['fold%d' % i] = bake(q, 24); q.hide_render = True
        sheet.hide_render = cord2.hide_render = False
    np.savez(out + '-b', **more, **{o.name: bake(o, O.get('bs', 24)) for o in list(co.objects) if o.type == 'MESH' and o.name not in ('drops', 'wall') and not o.hide_render and (o.name in O['only'] if 'only' in O else True)}, **({'used_' + k: v for k, v in USED.items()} if O.get('bunch') else {}))
if 'w' in jobs:
    wall = wall or make_wall(); wall.visible_camera = True; [setattr(o, 'visible_camera', False) for o in co.objects if o.type == 'MESH' and o != wall]; k = 2 if table else 4 if W < 1200 else 6; w, h = W // k, H // k
    if 'wbox' in O: b = O['wbox']; frame(b); h = O.get('wh', 200); w = round(h * (b[1] - b[0]) / (b[3] - b[2]))
    shot(out + '-w', w, h, 256, False)
