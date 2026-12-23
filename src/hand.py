# Uses the page the way a person would: pulls petals with the mouse and a finger, swipes, presses, tabs.     python src/hand.py
import sys, os, http.server, threading, functools
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding='utf8'); D = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')); say = lambda *a: print(*a, flush=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
http.server.ThreadingHTTPServer.request_queue_size = 128
s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=D)); threading.Thread(target=s.serve_forever, daemon=True).start(); bad = 0
def ok(name, good, *more):
    global bad; bad += not good; say('ok  ' if good else 'FAIL', name, *more)
with sync_playwright() as p:
    b = p.chromium.launch(channel='chrome', args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'])
    for w, h, m in ((1440, 900, False), (390, 780, True)):
        say('---', w); c = b.new_context(viewport={'width': w, 'height': h}, is_mobile=m, has_touch=m, device_scale_factor=2 if m else 1); g = c.new_page(); err = []; g.on('pageerror', lambda x: err.append(str(x)[:200])); g.on('console', lambda x: err.append(x.text[:200]) if x.type == 'error' else None)
        g.goto(f'http://127.0.0.1:{s.server_port}/', wait_until='load'); g.wait_for_function("document.querySelector('#rose')?.dataset.ready", timeout=30000); g.wait_for_function('__S.st.wait===0', timeout=30000); G = lambda: g.evaluate('+__S.st.go.toFixed(2)'); g.wait_for_timeout(3200); ok('opens by itself', g.evaluate('__S.st.uo') > .75, G())
        cx, cy = g.evaluate("()=>{const v=new __S.S.cam.position.constructor(0,1.6,0).project(__S.S.cam);return[(v.x+1)/2*innerWidth,(1-v.y)/2*innerHeight]}"); r = min(w, h) * .2; T = c.new_cdp_session(g) if m else None
        def pull(x0, y0, x1, y1, shot=None):
            pts = [(x0 + (x1 - x0) * i / 12, y0 + (y1 - y0) * i / 12) for i in range(13)]
            if m:
                T.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': x0, 'y': y0}]})
                for x, y in pts[1:]: T.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y}]}); g.wait_for_timeout(16)
            else:
                g.mouse.move(x0, y0); g.mouse.down()
                for x, y in pts[1:]: g.mouse.move(x, y); g.wait_for_timeout(16)
            bend = g.evaluate('__S.st.D.length()'); shot and g.screenshot(path=f'{D}/shots/{shot}', type='jpeg', quality=88)
            if m: T.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
            else: g.mouse.up()
            return bend
        bend = pull(cx - r, cy, cx - r * .1, cy + 4); g.wait_for_timeout(700); a = G(); ok('pushing a petal in closes', a < .7, a, 'petal bent %.2f cm' % bend); bend = pull(cx - r * .6, cy, cx - r * 2, cy + 4, f'hand-{"m" if m else "d"}.jpg'); g.wait_for_timeout(1600); ok('pulling a petal out opens', G() > a + .1, G(), 'bent %.2f cm' % bend); ok('petal springs back', g.evaluate('__S.st.D.length()') < .02)
        t0 = g.evaluate("document.querySelector('#open').textContent"); g.locator('#open').tap() if m else g.locator('#open').click(); g.wait_for_timeout(1200); ok('button', g.evaluate("document.querySelector('#open').textContent") != t0, t0, '->', g.evaluate("document.querySelector('#open').textContent"), G())
        if not m: g.keyboard.press('Shift+Tab'); g.keyboard.press('Tab'); ok('keyboard reaches the button', g.evaluate("document.activeElement.id") == 'open'); g.keyboard.press('Enter'); g.wait_for_timeout(900); ok('Enter works', G() > .5, G())
        if m: pull(cx, cy + 80, cx + 4, cy - 240); g.wait_for_timeout(500); ok('a finger moving up on the rose scrolls the page', g.evaluate('scrollY') > 200, g.evaluate('scrollY'))
        seen = []
        for i in range(7):
            g.evaluate("i=>{const r=document.querySelector('.story'),n=__S.S.keys.land.length-1;scrollTo({top:r.offsetTop+(r.offsetHeight-innerHeight)*i/(n+__S.tail),behavior:'instant'})}", i); g.wait_for_timeout(1500); seen.append(g.evaluate("[...document.querySelectorAll('#cap li')].filter(e=>getComputedStyle(e).visibility=='visible').map(e=>e.querySelector('h1,h2').textContent).join('|')"))
        ok('one caption per stop', len(set(seen)) == 7 and not any('|' in x or not x for x in seen), seen)
        g.evaluate("document.querySelector('#bunch').scrollIntoView({behavior:'instant'})"); g.wait_for_timeout(900); price = lambda: g.evaluate("document.querySelector('#price').textContent"); q = price(); g.locator('[data-k=peony]').tap() if m else g.locator('[data-k=peony]').click(); g.wait_for_timeout(500); ok('add a peony', price() != q, q, '->', price(), '|', g.evaluate("document.querySelector('#note').textContent")); g.locator('[data-less=peony]').click(); g.wait_for_timeout(300); ok('take it out', price() == q, price())
        for k in ('whites', 'oranges', ''): g.locator(f'[data-set="{k}"]').click(); g.wait_for_timeout(300); say('    ', k or 'empty', price(), '|', g.evaluate("document.querySelector('#what').textContent")[:60])
        for i in range(32): g.locator('[data-k=tulip]').click()
        ok('stops at 30', '30 stems' in price(), price(), g.evaluate("document.querySelector('#what').textContent")[:44]); ok('when', 'arrives' in g.evaluate("document.querySelector('#when').textContent"), g.evaluate("document.querySelector('#when').textContent")); ok('no errors', not err, err[:3]); c.close()
    b.close()
say('failed:', bad); os._exit(0)
