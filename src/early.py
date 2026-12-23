# Somebody who scrolls at once: new browser, open, wait 1.5 s, scroll down at a normal speed. In no frame may two captions be visible, or words stand there without what they talk about.     python src/early.py
import sys, os, time, http.server, threading, functools
from playwright.sync_api import sync_playwright
D = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); bad = 0
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
http.server.ThreadingHTTPServer.request_queue_size = 128
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=D)); threading.Thread(target=s.serve_forever, daemon=True).start()
WATCH = """window.REC=[];(function w(){const c=document.querySelector('#rose');if(c)REC.push([Math.round(performance.now()),[...document.querySelectorAll('#cap li')].map(e=>{const c=getComputedStyle(e);return c.visibility=='hidden'?0:+c.opacity}).map((v,k)=>v>.04?k:-1).filter(k=>k>=0),!!c.dataset.ready,!!window.__S?.B&&__S.B.all.visible,window.__S?Object.values(__S.FR).filter(f=>f.pic&&f.ids).length:0]);requestAnimationFrame(w)})()"""
with sync_playwright() as p:
    for w, h, v in ((1440, 900, 1000), (390, 780, 800)):
        b = p.chromium.launch(channel='chrome', args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist']); m = w < 800; g = b.new_context(viewport={'width': w, 'height': h}, is_mobile=m, has_touch=m, device_scale_factor=1).new_page(); g.add_init_script(WATCH)
        g.on('pageerror', lambda x: print('PAGE', str(x)[:300], flush=True)); g.goto(f'http://127.0.0.1:{s.server_port}/index.html', wait_until='commit'); g.wait_for_timeout(1500); t0 = time.time(); y = 0; end = g.evaluate("(()=>{const r=document.querySelector('.story');return r.offsetTop+r.offsetHeight-innerHeight})()")
        while y < end: y = (time.time() - t0) * v; g.evaluate(f"scrollTo({{top:{y},behavior:'instant'}})"); g.wait_for_timeout(16)
        g.wait_for_timeout(1500); R = g.evaluate('REC'); b.close()
        # one frame alone is only the moment in which the page draws its maps
        two = [r for r in R if len(r[1]) > 1]; alone = lambda r: r[1] and (max(r[1]) > 0 and not r[2] or max(r[1]) > 3 and not r[3]); lone = [r for r, n in zip(R, R[1:]) if alone(r) and alone(n)]; first = lambda k: next((r[0] for r in R if r[k]), 0); full = next((r[0] for r in R if r[4] == 14), 0); done = R[-1][1] == [6]; bad += len(two) + len(lone) + (not done) + (not full)
        G = max((b[0] - a[0], a[0]) for a, b in zip(R, R[1:]) if a[2]); print(f'{w}: {len(R)} frames (longest wait once live {G[0]} ms at {G[1]}), two captions together {len(two)}, words without their picture {len(lone)}, last caption there at the end {done} | live {first(2)} ms, bunch seen {first(3)} ms, all 14 pictures {full} ms', (two + lone)[:3] or '', flush=True)
print('ALL FINE' if not bad else f'{bad} WRONG', flush=True); os._exit(bad > 0)
