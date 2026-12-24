// Press a flower in the list and it goes into the bunch. Prices, names and care notes are on the buttons.
(() => {
  const $ = id => document.getElementById(id), box = $('pieces'), stem = {};
  document.querySelectorAll('#stems [data-k]').forEach(b => { stem[b.dataset.k] = b.dataset; });
  const SETS = {
    pinks: 'garden-rose peony spray-rose garden-rose feverfew eucalyptus spray-rose peony garden-rose feverfew eucalyptus',
    whites: 'white-rose hydrangea white-rose feverfew sea-holly white-rose eucalyptus feverfew poppy sea-holly eucalyptus eucalyptus',
    oranges: 'tulip carnation snapdragon tulip stock carnation hypericum tulip snapdragon carnation eucalyptus stock tulip hypericum',
    '': ''
  };
  const TYING = 6, MOST = 30; // more than 30 stems is too thick to tie as one bunch
  let bunch = [];

  /* the flowers are cut out of photos and gathered in brown paper. One unit for all sizes: the paper is 965 wide. at: 0 tall and at the back, 1 towards the edge, 2 in the middle */
  const CUT = {
    'poppy': { r: 96, at: 1, cuts: [['poppy-1', 233, 223], ['poppy-2', 253, 212], ['poppy-3', 223, 175]] },
    'feverfew': { r: 92, at: 1, cuts: [['feverfew-1', 230, 222], ['feverfew-2', 222, 200]] },
    'white-rose': { r: 86, at: 2, cuts: [['white-rose-1', 186, 254], ['white-rose-2', 177, 188], ['white-rose-3', 233, 168], ['white-rose-4', 183, 170]] },
    'hydrangea': { r: 140, at: 2, cuts: [['hydrangea-1', 338, 350]] },
    'sea-holly': { r: 78, at: 1, cuts: [['sea-holly-1', 196, 160]] },
    'eucalyptus': { r: 108, at: 0, cuts: [['eucalyptus-1', 357, 270], ['eucalyptus-2', 136, 278]] },
    'garden-rose': { r: 116, at: 2, cuts: [['garden-rose-1', 253, 239], ['garden-rose-2', 263, 257], ['garden-rose-3', 268, 257]] },
    'spray-rose': { r: 112, at: 2, cuts: [['spray-rose-1', 262, 262], ['spray-rose-2', 258, 246]] },
    'peony': { r: 66, at: 1, cuts: [['peony-1', 146, 182], ['peony-2', 150, 159], ['peony-3', 140, 159]] },
    'hypericum': { r: 80, at: 1, cuts: [['hypericum-1', 200, 240]] },
    'carnation': { r: 104, at: 2, cuts: [['carnation-1', 273, 205]] },
    'stock': { r: 104, at: 0, cuts: [['stock-1', 233, 283]] },
    'snapdragon': { r: 96, at: 0, cuts: [['snapdragon-1', 207, 357]] },
    'tulip': { r: 60, at: 1, cuts: [['tulip-1', 132, 157], ['tulip-2', 128, 157]] }
  };
  const scene = document.createElement('div'), paper = new Image();
  scene.className = 'scene'; paper.src = 'img/bunch/paper.webp'; paper.alt = ''; paper.className = 'paper';
  // dark leaves from roses.jpg behind the flowers, so no gap shows bare paper: angle, distance, size
  const LEAVES = [[-150, .7, .8], [-95, .72, .9], [-40, .74, .8], [20, .72, .78], [75, .6, .7], [130, .62, .72], [175, .7, .85], [-120, .25, .9], [40, .2, .8]].map(([turn, far, size], i) => {
    const img = new Image(); img.alt = ''; img.src = 'img/bunch/leaf-1.webp'; img.style.cssText = 'width:252px;height:328px;z-index:1';
    return { img, turn, far, size, side: i % 3 === 1 ? -1 : 1, from: i * .9 };
  });
  let heads = [], born = 0;
  const gather = from => {
    if (scene.parentNode !== box) { box.replaceChildren(scene); box.style.height = ''; scene.append(paper, ...LEAVES.map(l => l.img)); }
    box.hidden = false;
    // keep the flowers already there, so the bunch loosens and closes up instead of starting again
    const left = [...heads], now = bunch.map(k => { const i = left.findIndex(h => h.k === k); return i < 0 ? { k } : left.splice(i, 1)[0]; });
    left.forEach(h => { h.img.classList.add('gone'); setTimeout(() => h.img.remove(), 260); });
    heads = now;
    const seen = {}, fresh = [];
    let area = 0;
    heads.forEach(h => {
      seen[h.k] = (seen[h.k] || 0) + 1;
      if (!h.img) {
        const c = CUT[h.k], [file, w, high] = c.cuts[(seen[h.k] - 1) % c.cuts.length], a = ++born * 2.4;
        Object.assign(h, { w, high, at: c.at, r: c.r, flip: seen[h.k] % 2 ? 1 : -1, x: Math.cos(a) * 60 * (3 - c.at), y: Math.sin(a) * 50 * (3 - c.at) - (c.at ? 0 : 160), img: new Image() });
        h.img.alt = ''; h.img.style.width = w + 'px'; h.img.style.height = high + 'px'; h.img.src = `img/bunch/${file}.webp`;
        fresh.push(h); scene.append(h.img);
      }
      area += h.r * h.r;
    });
    const R = Math.max(120, Math.sqrt(area) * .68);
    for (let step = 0; step < 160; step++) {
      heads.forEach((h, i) => {
        // tall stems and leaves look for the back rim, small flowers for the edge, roses for the middle
        const d = Math.hypot(h.x, h.y) || 1, want = [R, R * .55, R * .15][h.at], pull = (d - want) * [.1, .03, .04][h.at] / d;
        h.x -= h.x * pull; h.y -= h.y * pull;
        if (!h.at) h.y -= (h.y + R * .45) * .1;
        for (let j = 0; j < i; j++) {
          const o = heads[j], dx = h.x - o.x || .1, dy = h.y - o.y || .1, gap = Math.hypot(dx, dy);
          const need = (h.r + o.r) * (h.k === o.k ? .84 : .7) * (h.at && o.at ? 1 : .74);
          if (gap < need) { const push = (need - gap) / gap * .3; h.x += dx * push; h.y += dy * push; o.x -= dx * push; o.y -= dy * push; }
        }
      });
    }
    heads.forEach(h => { const d = Math.hypot(h.x / 1.08, h.y), most = h.at ? R * 1.02 - h.r * .55 : R * 1.02; if (d > most) { h.x *= most / d; h.y *= most / d; } });
    const p = Math.max(.6, R / 335);
    const top = Math.min(-560 * p, ...heads.map(h => h.y - h.high / 2)), side = Math.max(520 * p, ...heads.map(h => Math.abs(h.x) + h.w / 2 - 14)), foot = 650 * p;
    const W = box.clientWidth, H = box.clientHeight, s = Math.min(W / 2 / side, H / (foot - top), .62);
    paper.style.transform = `translate(${-540 * p}px,${-590 * p}px) scale(${p})`;
    const put = `translate(${W / 2}px,${(H - (foot + top) * s) / 2}px) scale(${s})`;
    const place = h => { h.img.style.transform = `translate(${h.x - h.w / 2}px,${h.y - h.high / 2}px) scale(${h.flip},1)`; h.img.style.zIndex = h.at * 1000 + 500 + Math.round(h.y); };
    if (from && fresh.length === 1) { // it comes up out of the bucket that was pressed
      const h = fresh[0], b = box.getBoundingClientRect(), y0 = (H - (foot + top) * s) / 2;
      h.img.style.zIndex = 9000;
      h.img.style.transform = `translate(${(from.x - b.left - W / 2) / s - h.w / 2}px,${(from.y - b.top - y0) / s - h.high / 2}px) scale(${h.flip},1)`;
      scene.classList.add('still'); scene.style.transform = put; h.img.getBoundingClientRect(); scene.classList.remove('still');
    }
    scene.style.transform = put;
    LEAVES.forEach(({ img, turn, far, size, side, from: least }) => {
      const a = turn * Math.PI / 180, on = heads.length > least, d = on ? R * far : 0, big = on ? size * Math.min(1.2, R / 210) : 0;
      img.style.transform = `translate(${Math.cos(a) * d - 126}px,${Math.sin(a) * d - 164}px) rotate(${side < 0 ? turn + 240 : turn - 60}deg) scale(${big * side},${big})`;
    });
    heads.forEach(place);
  };

  addEventListener('resize', () => gather());

  const show = (note = '', from) => {
    const count = {};
    bunch.forEach(k => { count[k] = (count[k] || 0) + 1; });
    for (const k in stem) {
      const less = document.querySelector(`[data-less="${k}"]`);
      less.hidden = !count[k]; less.querySelector('i').textContent = count[k] || '';
    }
    const words = Object.entries(count).map(([k, c]) => `${c} ${c > 1 ? stem[k].many : stem[k].one}`.replace(/ /g, '\u00a0'));
    $('what').textContent = note + (words.length ? words.join(', ') + '.' : 'Nothing in it yet.');
    const sum = bunch.reduce((s, k) => s + +stem[k].price, 0) + TYING;
    $('price').innerHTML = bunch.length ? `<b>$${sum % 1 ? sum.toFixed(2) : sum}</b> tied and wrapped, ${bunch.length} ${bunch.length > 1 ? 'stems' : 'stem'}` : '&nbsp;';
    box.setAttribute('aria-label', words.length ? `Your bunch: ${words.join(', ')}` : 'Empty brown paper');
    gather(from);
  };
  $('stems').addEventListener('click', e => {
    const add = e.target.closest('[data-k]'), less = e.target.closest('[data-less]');
    if (add) {
      if (bunch.length >= MOST) return show(`${MOST} stems is as thick as we can tie. `);
      bunch.push(add.dataset.k); $('note').textContent = add.dataset.note;
      const b = add.getBoundingClientRect(); show('', { x: b.left + 28, y: b.top + b.height / 2 });
    } else if (less) {
      bunch.splice(bunch.lastIndexOf(less.dataset.less), 1); show();
      if (less.hidden) less.previousElementSibling.focus({ preventScroll: true });
    }
  });
  document.querySelector('.start').addEventListener('click', e => {
    const b = e.target.closest('[data-set]');
    if (b) { bunch = SETS[b.dataset.set].split(' ').filter(Boolean); show(); }
  });

  // next delivery, from the same times as the delivery table (13:00 on weekdays, 11:00 on Saturday, none on Sunday)
  const next = now => {
    const cut = d => [0, 13, 13, 13, 13, 13, 11][d.getDay()], d = new Date(now);
    if (d.getHours() < cut(d)) return `Order before ${cut(d)}:00 and it arrives today.`;
    do d.setDate(d.getDate() + 1); while (!cut(d));
    return `Order now and it arrives on ${d.toLocaleDateString('en-GB', { weekday: 'long' })}.`;
  };
  console.assert(next(new Date(2026, 0, 3, 12)).endsWith('Monday.') && next(new Date(2026, 0, 2, 9)).endsWith('today.'), 'next delivery');
  $('when').textContent = next(new Date());


  // the pictures are fetched when the section comes near
  const io = new IntersectionObserver(es => { if (es.some(e => e.isIntersecting)) { io.disconnect(); bunch = SETS.pinks.split(' '); show(); } }, { rootMargin: '1200px' });
  io.observe(box);

  // the header gets a solid ground once the story is over

})();
// The change: a flower opens from the middle, petals first, and the next picture is inside it.
const PV = {
  d: 1250,
  // a flower with eight petals, radius 1, as points around 0,0
  petals: Array.from({ length: 144 }, (_, i) => { const t = i / 72 * Math.PI, r = .7 + .3 * Math.abs(Math.cos(4 * t)) ** .6; return [r * Math.cos(t), r * Math.sin(t)]; }),
  swap({ box, a, W, H, mv, el, poly, iris }) {
    // drawn small and scaled up: a flower as large as the screen makes a phone stop for a moment
    const R = Math.hypot(W, H) / 2 / .69, r = R / 4, i = R / 2, fl = q => poly(PV.petals.map(p => [q + q * p[0], q + q * p[1]]));
    const css = `left:${W / 2 - r}px;top:${H / 2 - r}px;width:${2 * r}px;height:${2 * r}px;clip-path:${fl(r)};`, ez = 'cubic-bezier(.6,.02,.3,1)';
    [['#F6D3DB', 0, 34], ['#EDA3B5', .035, 22], ['#D4607F', .07, 11]].forEach(([c, t, a]) => mv(el('fxl', box, css + `background:${c}`), { transform: `rotate(${-a}deg) scale(.001)` }, { transform: `rotate(${a / 2}deg) scale(4.16)` }, t, .9 + t, ez));
    iris(i, `clip-path:${fl(i)}`, u => ({ s: Math.max(.004, u < .5 ? 8 * u ** 3 : 2 - (2 - 2 * u) ** 3) }), .09);
    return a;
  }
};
document.documentElement.style.setProperty('--fl', `polygon(${PV.petals.map(p => `${(50 + 50 * p[0]).toFixed(1)}% ${(50 + 50 * p[1]).toFixed(1)}%`).join(',')})`);
// Photo version: one full-screen photograph per stop. Scrolling, the buttons, a sideways swipe or a tap on the picture bring the next one.
// How it changes is the site's own PV.swap: it puts the moving pieces into box and returns the scene that lies underneath; going back plays the same thing backwards.
(() => {
  const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)], { min, max, abs, round } = Math;
  const RM = matchMedia('(prefers-reduced-motion:reduce)').matches, show = $('.pv'), wall = $('.pw', show), SC = $$('.ps', wall), SAY = $$('.py>*', show), TB = $$('[data-go]', show);
  const N = SC.length - 1, D = PV.d || 1100, EZ = 'cubic-bezier(.66,0,.2,1)';
  let cur = 0, want = 0, busy = false, hold = null, ht = 0, drift = [];
  const el = (c, p, css = '', html = '') => { const e = document.createElement('div'); e.className = c; e.style.cssText = css; e.innerHTML = html; p?.append(e); return e; };
  const poly = P => `polygon(${P.map(p => `${p[0].toFixed(1)}px ${p[1].toFixed(1)}px`).join(',')})`;

  function prep(a, b, back) {
    const W = wall.clientWidth, H = wall.clientHeight, A = [], box = el('fx');
    box.setAttribute('aria-hidden', 'true');
    // a second copy of a whole scene, in the state it is in now
    const copy = (s, p, x = 0, y = 0) => {
      const c = s.cloneNode(true), t = getComputedStyle($('img', s)).transform;
      c.classList.add('on'); c.style.cssText += `;inset:auto;left:${x}px;top:${y}px;width:${W}px;height:${H}px`;
      $$('img', c).forEach(i => { i.style.transform = t; }); p?.append(c); return c;
    };
    // mv(piece, from, to, start 0..1, end 0..1, easing) or mv(piece, whole list of keyframes)
    const mv = (e, f, to, t0 = 0, t1 = 1, ez = EZ) => {
      let K = f;
      if (!Array.isArray(f)) { K = [{ ...f, offset: 0 }]; if (t0) K.push({ ...f, offset: t0 }); K.at(-1).easing = ez; K.push({ ...to, offset: t1 }); if (t1 < 1) K.push({ ...to, offset: 1 }); }
      A.push(e.animate(K, { duration: D, fill: 'both', direction: back ? 'reverse' : 'normal' })); return e;
    };
    // a window of radius R (css gives its shape) that moves and grows over the picture while scene b stands still behind it; f(0..1) gives x, y from the middle and the scale
    const iris = (R, css, f, t0 = 0, t1 = 1) => {
      const k0 = 2 * R / min(W, H), w = el('fxl', box, `left:${W / 2 - R}px;top:${H / 2 - R}px;width:${2 * R}px;height:${2 * R}px;${css}`), i = el('fxh', w), n = 44, K = [], L = [];
      copy(b, i, W / 2 * -1 + R, H / 2 * -1 + R);
      for (let j = 0; j <= n; j++) {
        const { x = 0, y = 0, s } = f(j / n), g = min(1, s * k0), o = t0 + (t1 - t0) * j / n;
        K.push({ transform: `translate(${x}px,${y}px) scale(${s})`, offset: o }); L.push({ transform: `scale(${min(k0, 1 / s)}) translate(${-x * g}px,${-y * g}px)`, offset: o });
      }
      [K, L].forEach(q => { if (t0) q.unshift({ ...q[0], offset: 0 }); if (t1 < 1) q.push({ ...q.at(-1), offset: 1 }); });
      mv(w, K); mv(i, L); return w;
    };
    // for coverings: scene a is there until the middle, then it is gone
    const till = (t = .5) => mv(copy(a, box), [{ opacity: 1, offset: 0 }, { opacity: 1, offset: t }, { opacity: 0, offset: t }, { opacity: 0, offset: 1 }]);
    const under = PV.swap({ box, a, b, W, H, P: W < H, copy, mv, el, poly, till, iris });
    if (!back && under == b) {
      $$('img', b).forEach(i => mv(i, { transform: 'scale(1.12)' }, { transform: 'none' }, .1, 1, 'cubic-bezier(.2,.6,.2,1)'));
      $$('.pt', b).forEach((e, i) => mv(e, { translate: '0 .4em', opacity: 0 }, { translate: '0 0', opacity: 1 }, min(.6, (PV.w ?? .4) + .08 * i), 1, 'cubic-bezier(.2,.7,.2,1)'));
    }
    return { box, A, under };
  }
  async function swing(a, b, back) {
    const { box, A, under } = prep(a, b, back);
    under.classList.add('on'); wall.append(box); (under == b ? a : b).classList.remove('on');
    await Promise.all(A.map(x => x.finished));
    (back ? a : b).classList.add('on'); (back ? b : a).classList.remove('on'); A.forEach(x => x.cancel()); box.remove();
  }
  const ready = s => Promise.race([Promise.all($$('img', s).map(m => { m.loading = 'eager'; return m.decode().catch(() => { }); })), new Promise(r => setTimeout(r, 900))]);
  const ui = i => {
    show.dataset.i = i;
    const s = SC[i].style;
    document.documentElement.style.setProperty('--hk', s.getPropertyValue('--h') || s.getPropertyValue('--k'));
    SAY.forEach((e, k) => e.classList.toggle('on', k == i));
    TB.forEach(e => e.setAttribute('aria-pressed', e.dataset.go == i));
    dispatchEvent(new CustomEvent('stop', { detail: i }));
  };
  // while a picture stands still the camera moves in a little
  const live = () => { drift.forEach(d => d.cancel()); if (!RM) drift = $$('img', SC[cur]).map(i => i.animate([{ transform: 'none' }, { transform: 'scale(1.05)' }], { duration: 9000, easing: 'cubic-bezier(.35,0,.65,1)', fill: 'forwards' })); };
  async function go(i) {
    want = i; ui(i); if (busy) return; busy = true;
    while (cur != want) {
      const a = cur, b = want;
      await ready(SC[b]);
      if (!RM) await swing(SC[min(a, b)], SC[max(a, b)], b < a);
      cur = b; SC.forEach((s, k) => s.classList.toggle('on', k == b)); live();
    }
    busy = false;
  }
  const span = () => show.offsetHeight - innerHeight, at = () => round(min(1, max(0, (scrollY - show.offsetTop) / span())) * N);
  // a button goes straight to its picture; the scroll position follows without playing the ones in between
  const jump = i => {
    hold = show.offsetTop + span() * i / N; clearTimeout(ht); ht = setTimeout(() => { hold = null; }, 1800);
    scrollTo({ top: hold, behavior: RM ? 'instant' : 'smooth' }); go(i);
  };
  addEventListener('scroll', () => {
    if (hold != null) { if (abs(scrollY - hold) < 3) hold = null; return; }
    const i = at(); if (i != want) go(i);
  }, { passive: true });
  ['wheel', 'touchstart'].forEach(e => addEventListener(e, () => { hold = null; }, { passive: true }));
  TB.forEach(b => b.addEventListener('click', () => jump(+b.dataset.go)));
  let x0 = 0, y0 = 0;
  wall.addEventListener('pointerdown', e => { x0 = e.clientX; y0 = e.clientY; });
  wall.addEventListener('pointerup', e => {
    if (e.button || e.target.closest('a,button,label')) return;
    const x = e.clientX - x0, y = e.clientY - y0, i = abs(x) > 44 && abs(x) > 1.4 * abs(y) ? want - Math.sign(x) : abs(x) + abs(y) < 9 ? want + 1 : want;
    if (i != want && i >= 0 && i <= N) jump(i);
  });
  // the first time such layers are drawn costs a hitch: draw the middle of one change once, almost transparent, right after loading
  addEventListener('load', async () => {
    for (const s of SC) await ready(s);
    if (RM || busy || cur) return;
    const { box, A } = prep(SC[0], SC[1]);
    box.style.opacity = .004;
    A.forEach(x => { if (box.contains(x.effect.target)) { x.pause(); x.currentTime = D * .45; } else x.cancel(); });
    wall.append(box); setTimeout(() => { A.forEach(x => x.cancel()); box.remove(); }, 250);
  });
  ui(0); live(); if (at()) go(at());
})();
