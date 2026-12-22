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
  let bunch = [];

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
  addEventListener('resize', () => draw());

  const show = (added, note = '') => {
    const count = {};
    bunch.forEach(k => { count[k] = (count[k] || 0) + 1; });
    for (const k in stem) {
      const less = stem[k].btn.nextElementSibling;
      less.hidden = !count[k];
      less.querySelector('i').textContent = count[k] || '';
      stem[k].btn.classList.toggle('in', !!count[k]);
    }
    const words = Object.entries(count).map(([k, c]) => `${c} ${c > 1 ? stem[k].many : stem[k].one}`.replace(/ /g, '\u00a0'));
    $('what').textContent = note + (words.length ? words.join(', ') + '.' : 'Nothing in it yet. Press a flower to add a stem.');
    const sum = bunch.reduce((s, k) => s + stem[k].price, 0) + TYING;
    $('price').textContent = bunch.length ? `$${sum % 1 ? sum.toFixed(2) : sum}, tied and wrapped` : '';
    box.setAttribute('aria-label', `Photos of the stems in your bunch, ${bunch.length} in all`);
    draw(added);
  };

  buckets.addEventListener('click', e => {
    const add = e.target.closest('[data-k]'), less = e.target.closest('[data-less]');
    if (add) {
      if (bunch.length >= MOST) return show(false, `${MOST} stems is as thick as we can tie. `);
      bunch.push(add.dataset.k);
      show(true);
    } else if (less) {
      bunch.splice(bunch.lastIndexOf(less.dataset.less), 1);
      show(false);
      if (less.hidden) stem[less.dataset.less].btn.focus();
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

  bunch = SETS.pinks.split(' ');
  show(false);
})();
