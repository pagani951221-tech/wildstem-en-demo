# Puts the Cycles pictures into the page's own first screen, old left, new right.     python src/look5.py <d.png> <m.png> <out prefix>
import sys, os, io, threading, functools, http.server, base64
from PIL import Image
from playwright.sync_api import sync_playwright
D = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/..'); P = dict(d=sys.argv[1], m=sys.argv[2])
def data(f): o = io.BytesIO(); Image.open(f).convert('RGB').save(o, 'WEBP', quality=93); return 'data:image/webp;base64,' + base64.b64encode(o.getvalue()).decode()
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=D)); threading.Thread(target=s.serve_forever, daemon=True).start()
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'])
    for k, w, h in (('d', 1440, 900), ('m', 390, 844)):
        g = b.new_context(viewport={'width': w, 'height': h}, is_mobile=k == 'm', has_touch=k == 'm', device_scale_factor=2 if k == 'm' else 1).new_page(); g.goto(f'http://127.0.0.1:{s.server_port}/'); g.wait_for_selector('#rose[data-ready]', state='attached', timeout=40000); g.wait_for_timeout(4500); A = [g.screenshot()]
        g.evaluate("u=>new Promise(r=>{const c=document.querySelector('#rose'),i=new Image();i.style.cssText='position:absolute;inset:0;width:100%;height:100%;object-fit:cover';i.onload=()=>{c.style.visibility='hidden';setTimeout(r,300)};c.after(i);i.src=u})", data(P[k])); A.append(g.screenshot()); g.close()
        I = [Image.open(io.BytesIO(a)).convert('RGB') for a in A]; o = Image.new('RGB', (I[0].width * 2 + 8, I[0].height), '#fff'); o.paste(I[0], (0, 0)); o.paste(I[1], (I[0].width + 8, 0)); o.save(f'{sys.argv[3]}-{k}.jpg', quality=93); print(k, o.size, flush=True)
os._exit(0)
