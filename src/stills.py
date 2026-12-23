# Pictures of the live scene: what shows while it loads, and one per stop for a browser without 3D. With the work folder of frames5.py also the finished bunch, cut out of its Cycles picture.
# python src/stills.py [work folder | start | stems]          start = only the loading pictures, stems = only the round pictures in the flower list
import sys, os, io, re, http.server, threading, functools, numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright
D = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); sys.path.insert(0, D + '/src'); import light5 as L5
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
http.server.ThreadingHTTPServer.request_queue_size = 128
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=D)); threading.Thread(target=s.serve_forever, daemon=True).start()
def put(i, name, w, q): i = i.resize((w, round(w * i.height / i.width)), Image.LANCZOS) if w != i.width else i; i.save(f'{D}/img/{name}.webp', quality=q, method=6); print(name, i.size, os.path.getsize(f'{D}/img/{name}.webp') // 1024, 'KB', flush=True)
if 'stems' in sys.argv:       # the round pictures in the flower list, cut from the 300 x 714 photos beside them: 48 px, 1.12 larger under the mouse, three dots to a pixel. Round in the file: clipping them in CSS made a new browser wait 0.14 s when the list came into view
    disc = Image.new('L', (1200, 1200)); ImageDraw.Draw(disc).ellipse((0, 0, 1199, 1199), fill=255); disc = disc.resize((300, 300), Image.LANCZOS)
    for k in re.findall(r'img/stems/([\w-]+)', open(D + '/index.html', encoding='utf8').read()): i = Image.open(f'{D}/img/stems/{k}.jpg').convert('RGB').crop((0, 207, 300, 507)); i.putalpha(disc); put(i, 'stems/' + k, 168, 84)
    sys.exit()
def save(png, name, w, box=None, q=80, fade=0):       # fade: the lowest part, and half as much at the top, runs out into the colour of the page: no hard edge between two pictures
    i = Image.open(io.BytesIO(png)).convert('RGB'); i = i.crop(box) if box else i
    if fade: a = np.asarray(i).astype(np.float32); y = np.linspace(0, 1, len(a)); t = np.clip(np.maximum((y - 1 + fade) / fade, 1 - y / fade * 2), 0, 1)[:, None, None]; t = t * t * (3 - 2 * t); i = Image.fromarray((a * (1 - t) + np.array([0xDD, 0xDF, 0xEA]) * t + .5).astype(np.uint8))
    put(i, name, w, q)
def page(b, w, h, m, dots=0):
    g = b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dots or (2 if m else 1), is_mobile=m, has_touch=m).new_page(); g.on('pageerror', lambda x: print('PAGE', str(x)[:300], flush=True))
    g.goto(f'http://127.0.0.1:{s.server_port}/', wait_until='load'); g.wait_for_function("document.querySelector('#rose')?.dataset.ready", timeout=30000); g.add_style_tag(content='header,#cap,#cap li,#cap *{visibility:hidden!important;opacity:0!important}.pin::after,header::before{display:none!important}*{transition:none!important}.pin{background:var(--ground)!important}')
    g.wait_for_function('window.__S.B&&Object.values(__S.FR).every(f=>f.pic&&f.ids&&f.r>=1)', timeout=30000); return g
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'])
    # the loading pictures are wider than the screen, so that they can keep the height of the live view on every screen. They have the dots of the live view, 1.75 to a pixel on a phone, so nothing changes when it takes over: avif, webp behind it, -2 for screens with two dots to a pixel
    for w, h, m, n, dots, kb in ((2160, 900, False, 'p-l', 1, 90), (2160, 900, False, 'p-l2', 2, 155), (585, 780, True, 'p-m', 1.75, 128)):
        g = page(b, w, h, m, dots); g.evaluate("(__S.st.intro=9,__S.st.go=__S.st.uo=.36,__S.S.kick())"); g.wait_for_timeout(1500); a = np.asarray(Image.open(io.BytesIO(g.screenshot())).convert('RGB')).astype(np.float32) / 255; f = f'{D}/img/{n}'; print(n, a.shape[1::-1], 'avif', L5.fit(f + '.avif', a, kb), '' if dots == 2 else 'webp %d' % (L5.save(f + '.webp', a, 90, method=6) // 1024), flush=True); g.context.close()
    for w, h, m in ((1600, 900, False), (390, 780, True)) if 'start' not in sys.argv else ():
        g = page(b, w, h, m); g.evaluate("(__S.st.intro=9,__S.st.go=__S.st.uo=.8,__S.S.kick())"); g.wait_for_timeout(500)
        for i in range(7):
            g.evaluate("i=>{const r=document.querySelector('.story'),n=__S.S.keys.land.length-1;scrollTo({top:r.offsetTop+(r.offsetHeight-innerHeight)*i/(n+__S.tail),behavior:'instant'})}", i); g.wait_for_timeout(1700)
            save(g.screenshot(), ('m%d' if m else 's%d') % i, 780 if m else 1600, (0, 100, 780, 940) if m else None, 84, .16)
        g.context.close()
    b.close()
if len(sys.argv) > 1 and os.path.isdir(sys.argv[1]):
    i = Image.fromarray((np.clip(L5.picture(sys.argv[1] + '/wrap', 1.28), 0, 1) * 255 + .5).astype(np.uint8), 'RGBA'); i = i.crop(i.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()); i = i.resize((1000, round(1000 * i.height / i.width)), Image.LANCZOS); put(i, 'bunch', 1000, 84); print('bunch.avif', L5.fit(f'{D}/img/bunch.avif', np.asarray(i).astype(np.float32) / 255, 78), flush=True)
os._exit(0)
