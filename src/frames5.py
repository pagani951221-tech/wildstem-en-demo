# All Cycles pictures of round 5, one after the other: what stands in front of the camera, from where, how large.
# python src/frames5.py <work folder> [names ...] [fast] [pic]     pic = only the pictures, the light stays as it is. Writes <name>.npy (picture), <name>-w.npy (light on wall or table), <name>-b.npz (light on every point), frames.json
import sys, os, json, math, subprocess, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); W = sys.argv[1].replace('\\', '/'); ROOM = 'C:/Users/User/Desktop/高單價國外十家/_shared/3d/room.py'; BL = 'C:/Users/User/Desktop/blender-5.2.6/blender-5.2.6-windows-x64/blender.exe'
TAN = math.tan(math.radians(14)); FLAT = dict(floor=-.01, L=dict(key=[-.78, .40, .50], kd=260, ks=[74, 84], ke=1450000, room=.46), focus=0, fstop=4); BUN = dict(bunch=W + '/bunch5.npz', shapes=W + '/s', fstop=1.6, L=dict(key=[-.86, .46, .34], kd=120, ks=[64, 78], ke=300000, fd=140, fs=105, fe=9000), wall=26)
# name: shape, target, turn, height, distance, window (left, right, bottom, top as slopes), options
A = [0, 1.0, 0], .34, .86, 16.3, [-.30, .30, -.28, .24]                # no screen ever shows more of the opening flower
FR = {**{'a%02d' % min(99, round(o * 100)): (g, *A, {}) for o, g in ((.03, 'k03'), (.14, 'k14'), (.24, 'k24'), (.36, 'k36'), (.50, 'k50'), (.65, 'k65'), (.80, 'k80'), (1, 'k99'))},
      'bud': ('k03', [.1, -.6, 0], -.50, .12, 21, [-.40, .40, -.36, .26], {}), 'half': ('k36', [0, .6, 0], -.35, .62, 18.5, [-.42, .42, -.36, .26], {}), 'flat': ('k200', [0, 0, 0], 0, 1.36, 59, [-.30, .30, -.30, .30], FLAT),
      'bun': ('k80', [.5, -6.2, .3], .55, .12, 62, [-.30, .30, -.30, .27], dict(BUN, stage='gathered')), 'tie': ('k80', [.6, -13.6, .3], .12, .10, 23, [-.36, .36, -.30, .26], dict(BUN, stage='tied', only=['cord1'])), 'wrap': ('k80', [.5, -6.0, .3], .28, .50, 56, [-.32, .32, -.30, .28], dict(BUN, stage='wrapped'))}
DRY = ('a03', 'a14', 'a24', 'a36', 'bud', 'half', 'flat')             # in a closed flower the drops press through the next petal and look like stains
def basis(a, e): d = np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)]); r = np.array([math.cos(a), 0, -math.sin(a)]); return r, np.cross(d, r), d
def seen(P, t, a, e, d): r, u, n = basis(a, e); v = P - (np.array(t, float) + d * n); z = -(v @ n); return np.stack([v @ r, v @ u], -1) / z[:, None]
def box(name):
    g, t, a, e, d, win, o = FR[name]
    if 'bunch' in o: return win
    G = np.load(f'{W}/{g}.npz'); q = np.concatenate([seen(G[k], t, a, e, d) for k in ('P', 'gP') if len(G[k])]); q = q[(q[:, 0] > win[0]) & (q[:, 0] < win[1]) & (q[:, 1] > win[2]) & (q[:, 1] < win[3])]; lo, hi = q.min(0) - .006, q.max(0) + .006; return [max(lo[0], win[0]), min(hi[0], win[1]), max(lo[1], win[2]), min(hi[1], win[3])]
if __name__ == '__main__':
    fast, pic = 'fast' in sys.argv, 'pic' in sys.argv; names = [n for n in sys.argv[2:] if n in FR] or list(FR); meta = json.load(open(W + '/frames.json')) if os.path.exists(W + '/frames.json') else {}
    for n in names:
        g, t, a, e, d, win, o = FR[n]; b = box(n); den = 900 if fast else 3000; w, h = [int(round(x * den / 8)) * 8 for x in (b[1] - b[0], b[3] - b[2])]; b[1] = b[0] + w / den; b[2] = b[3] - h / den; opt = dict(o, box=b, wbox=[-.70, .70, -.45, .45] if n != 'flat' else [-.36, .36, -.36, .36], wh=180 if n != 'flat' else 720, bs=24 if fast else 48, wet=int(n not in DRY))
        env = dict(os.environ, OPT=json.dumps(opt), MAPS=W); r = subprocess.run([sys.executable, ROOM, BL, '-b', '--factory-startup', '-P', HERE + '/shot5.py', '--', f'{W}/{g}.npz', f'{W}/{n}', f'{t[0]},{t[1]},{t[2]},{a},{e},{d},0,0', str(w), str(h), str(50 if fast else 140), 'p' if pic else 'pw' if fast else 'pwb'], env=env, capture_output=True, text=True, encoding='utf8', errors='replace'); bad = [l for l in (r.stdout + r.stderr).splitlines() if ('Error' in l or 'Traceback' in l or 'line ' in l) and 'HIPEW' not in l]
        meta[n] = dict(shape=g, t=t, a=a, e=e, d=d, box=b, wbox=opt['wbox'], size=[w, h]); json.dump(meta, open(W + '/frames.json', 'w')); print(n, (w, h), 'code', r.returncode, bad[:6], flush=True)
