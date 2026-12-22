// Press a flower in the buckets and it goes into the bunch. Prices and names are on the buttons.
(() => {
  const $ = id => document.getElementById(id);
  const buckets = $('buckets'), box = $('pieces');
  const stem = {};
  buckets.querySelectorAll('[data-k]').forEach(b => { stem[b.dataset.k] = { btn: b, one: b.dataset.one, many: b.dataset.many, price: +b.dataset.price, y: b.dataset.y.split(' ') }; });
  const SETS = {
    pinks: 'garden-rose peony spray-rose garden-rose feverfew eucalyptus spray-rose peony garden-rose feverfew eucalyptus',
    whites: 'white-rose hydrangea white-rose feverfew sea-holly white-rose eucalyptus feverfew poppy sea-holly eucalyptus eucalyptus',
    oranges: 'tulip carnation snapdragon tulip stock carnation hypericum tulip snapdragon carnation eucalyptus stock tulip hypericum',
    '': ''
  };
  const TYING = 6, MOST = 30; // more than 30 stems is too thick to tie as one bunch
  let bunch = [], used = false;

  /* one photo per stem, in columns that fill from the middle outwards */
  const WIDE = [1, 1.26, .86, 1.14, .82, 1.2, .94], TALL = [1.15, 1.5, .95, 1.35, 1.1, 1.55, 1, 1.3, .9, 1.45, 1.2];
  const GAP = 3, LARGEST = 100;
  const draw = added => {
    box.hidden = !bunch.length;
    box.style.height = ''; // back to the full height from the stylesheet, to measure it
    const W = box.clientWidth, H = box.clientHeight;
    const seen = {}, pieces = bunch.map((k, i) => {
      seen[k] = (seen[k] || 0) + 1;
      return { k, y: stem[k].y[seen[k] % 2 ? 0 : 1], tall: TALL[i % TALL.length], last: i === bunch.length - 1 };
    });
    // try every number of columns and keep the one with large photos in a compact shape
    let best = { score: 0, cols: [], high: 0 };
    for (let c = 1; c <= pieces.length; c++) {
      const cols = Array.from({ length: c }, (_, j) => ({ off: Math.abs(j - (c - 1) / 2), wide: WIDE[j % WIDE.length], pieces: [] }));
      const middleFirst = [...cols].sort((p, q) => p.off - q.off);
      pieces.forEach((p, i) => middleFirst[i % c].pieces.push(p));
      const wide = cols.reduce((s, col) => s + col.wide, 0), sums = cols.map(col => col.pieces.reduce((s, p) => s + p.tall, 0));
      const mean = sums.reduce((s, t) => s + t, 0) / c;
      cols.forEach((col, j) => { col.fit = (mean / sums[j]) ** .75; }); // nearly even columns, so none sticks out
      const tall = sums.map((t, j) => t * cols[j].fit);
      const size = Math.min(LARGEST, (W - GAP * (c - 1)) / wide, ...tall.map((t, j) => (H - GAP * (cols[j].pieces.length - 1)) / t));
      const high = Math.max(...tall.map((t, j) => t * size + GAP * (cols[j].pieces.length - 1))), shape = wide * size / high;
      const score = size * Math.min(shape, 1 / shape) ** .25;
      if (score > best.score) best = { score, size, cols, high };
    }
    box.style.height = best.high + 'px';
    box.replaceChildren(...best.cols.map(col => {
      const div = document.createElement('div');
      div.append(...col.pieces.map(p => {
        const img = new Image();
        img.decoding = 'sync'; img.alt = ''; img.src = `img/stems/${p.k}.jpg`;
        img.style.cssText = `width:${col.wide * best.size}px;height:${p.tall * col.fit * best.size}px;object-position:50% ${p.y}%`;
        if (added && p.last) img.className = 'new';
        return img;
      }));
      return div;
    }));
  };

  /* On phones the bunch is the flowers themselves, cut out of the photos, gathered in the brown paper from wrapped.jpg.
     Sizes are in one unit: the paper is 965 wide. at: 0 tall and at the back, 1 towards the edge, 2 in the middle. */
  const still = matchMedia('(prefers-reduced-motion:reduce)');
  const phone = matchMedia('(max-width:820px),(max-height:500px)');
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

  const paint = (added, from) => phone.matches ? gather(from) : draw(added);
  addEventListener('resize', () => paint());

  const show = (added, note = '', from) => {
    const count = {};
    bunch.forEach(k => { count[k] = (count[k] || 0) + 1; });
    for (const k in stem) {
      document.querySelectorAll(`[data-less="${k}"]`).forEach(less => {
        less.hidden = !count[k];
        less.querySelector('i').textContent = count[k] || '';
        less.previousElementSibling.classList.toggle('in', !!count[k]);
      });
    }
    const words = Object.entries(count).map(([k, c]) => `${c} ${c > 1 ? stem[k].many : stem[k].one}`.replace(/ /g, '\u00a0'));
    $('what').textContent = note + (words.length ? words.join(', ') + '.' : 'Nothing in it yet. Press a flower to add a stem.');
    const sum = bunch.reduce((s, k) => s + stem[k].price, 0) + TYING;
    const dollars = `$${sum % 1 ? sum.toFixed(2) : sum}`;
    $('price').innerHTML = bunch.length ? `<b>${dollars}<i>,</i></b> tied and wrapped` : '';
    document.body.classList.toggle('used', used && bunch.length > 0); // the hint on phones goes after the first stem
    box.setAttribute('aria-label', `Photos of the stems in your bunch, ${bunch.length} in all`);
    paint(added, from);
    $('mini-t').textContent = bunch.length ? `${bunch.length} ${bunch.length > 1 ? 'stems' : 'stem'}, ${dollars}` : 'Nothing in your bunch';
    if (phone.matches) setTimeout(() => { // the same scene, small
      const c = scene.cloneNode(true), f = +scene.style.transform.match(/scale\((.+)\)/)[1], z = 62 / box.clientHeight;
      c.classList.add('still'); c.querySelectorAll('.gone').forEach(i => i.remove());
      c.style.transform = `translate(35px,0) scale(${z}) ${scene.style.transform.replace(/translate\([^,]+,/, 'translate(0px,')}`;
      $('mini-b').replaceChildren(c);
    });
  };

  // the strip of buckets, and on phones the pictures in the stem list too
  document.querySelector('main').addEventListener('click', e => {
    const add = e.target.closest('[data-k],[data-add]'), less = e.target.closest('[data-less]');
    if (add) {
      if (bunch.length >= MOST) return show(false, `${MOST} stems is as thick as we can tie. `);
      bunch.push(add.dataset.k || add.dataset.add);
      used = true;
      const b = add.getBoundingClientRect();
      show(true, '', add.dataset.k && { x: b.left + b.width / 2, y: b.top + b.height / 3 });
      if (phone.matches && !still.matches) navigator.vibrate?.(8);
    } else if (less) {
      bunch.splice(bunch.lastIndexOf(less.dataset.less), 1);
      show(false);
      if (less.hidden) less.previousElementSibling.focus({ preventScroll: true });
    }
  });
  document.querySelector('.start').addEventListener('click', e => {
    const b = e.target.closest('[data-set]');
    if (b) { bunch = SETS[b.dataset.set].split(' ').filter(Boolean); show(false); }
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

  // while the stem list is on screen and the bunch is not, a small copy of it waits at the bottom
  const mini = $('mini'), on = new Map(), watch = new IntersectionObserver(es => {
    es.forEach(e => on.set(e.target, e.isIntersecting));
    mini.classList.toggle('up', on.get($('list')) && !on.get(box) && !on.get(buckets) && !on.get($('weddings')));
  });
  [$('list'), box, buckets, $('weddings')].forEach(el => watch.observe(el));

  bunch = SETS.pinks.split(' ');
  show(false);
  // the other flowers are fetched once the page has settled, so they are there when pressed
  addEventListener('load', () => phone.matches && setTimeout(() => Object.values(CUT).forEach(c => c.cuts.forEach(([f]) => { new Image().src = `img/bunch/${f}.webp`; })), 1200));
})();
