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
  const head = $('head'), story = document.querySelector('.story'), ground = () => head.classList.toggle('past', scrollY > story.offsetTop + story.offsetHeight - 90);
  addEventListener('scroll', ground, { passive: true }); ground();
})();
