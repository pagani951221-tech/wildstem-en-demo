// Build-a-bouquet: live SVG preview, sample price, same-day cutoff by day. Plus "open now" badge.
// Sample prices and schedule for a fictional florist.
(() => {
  const DAY = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  const PAL = {
    blush: { name: 'Blush', c: ['#E7A3B3', '#F3C6D0', '#C9677F', '#FBE4E8', '#D98A9C'] },
    white: { name: 'White & green', c: ['#FFFDF7', '#F1EEE2', '#DCE3CF', '#FFFFFF', '#C8D4B8'] },
    sunset: { name: 'Sunset', c: ['#EE8A4F', '#F4C05E', '#E2603F', '#F7A97A', '#F9D9A0'] },
    wild: { name: 'Wild', c: ['#8C6BB0', '#E4B04A', '#C45A7A', '#F2EBD9', '#6E8FC4'] }
  };
  const SIZE = { petite: { name: 'Petite', n: 7, r: 62, price: 38 }, classic: { name: 'Classic', n: 12, r: 86, price: 58 }, lush: { name: 'Lush', n: 19, r: 112, price: 88 } };
  // same-day cutoff hour and delivery window by weekday (null = no delivery)
  const CUT = { 0: null, 1: [13, '2–\u20606pm'], 2: [13, '2–\u20606pm'], 3: [13, '2–\u20606pm'], 4: [13, '2–\u20606pm'], 5: [13, '2–\u20606pm'], 6: [11, '12–\u20603pm'] };
  const OPEN = { 0: null, 1: [9, 18], 2: [9, 18], 3: [9, 18], 4: [9, 18], 5: [9, 18], 6: [9, 15] };
  const hr = h => `${h % 12 || 12}${h < 12 ? 'am' : 'pm'}`;

  const $ = id => document.getElementById(id);
  const svg = $('bb-svg'), nameEl = $('bb-name'), priceEl = $('bb-price'), msg = $('bb-msg');
  const today = new Date().getDay();
  const state = { pal: 'blush', size: 'classic', day: today === 0 ? 1 : today };

  const rng = seed => () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
  const seedOf = s => [...s].reduce((a, ch) => a * 31 + ch.charCodeAt(0) | 0, 7);

  const draw = () => {
    const P = PAL[state.pal], S = SIZE[state.size], rnd = rng(seedOf(state.pal + state.size));
    const TX = 160, TY = 262, CX = 160, CY = 150 - (S.r - 86) * .35;
    const pts = [];
    for (let i = 0; i < S.n; i++) { // sunflower spiral = an even dome of blooms
      const a = i * 2.39996 + rnd() * .3, d = S.r * Math.sqrt((i + .5) / S.n);
      pts.push([CX + Math.cos(a) * d, CY + Math.sin(a) * d * .72, 15 + rnd() * 9 + (i === 0 ? 8 : 0), Math.floor(rnd() * 3)]);
    }
    let leaves = '', stemsSvg = '', blooms = '';
    for (let i = 0; i < Math.round(S.n * .9); i++) {
      const a = -Math.PI / 2 + (rnd() - .5) * 2.6, d = S.r * (.75 + rnd() * .4);
      const x = CX + Math.cos(a) * d, y = CY + Math.sin(a) * d * .9 + 18, rot = a * 57.3 + 90;
      leaves += `<g class="bl" style="animation-delay:${i * 20}ms"><ellipse cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" rx="9" ry="24" fill="${i % 2 ? '#7E8C6A' : '#9AA886'}" transform="rotate(${rot.toFixed(0)} ${x.toFixed(1)} ${y.toFixed(1)})"/></g>`;
    }
    pts.forEach(([x, y], i) => { stemsSvg += `<path class="sl" pathLength="1" d="M${TX + (i % 5 - 2) * 3} ${TY + 70}L${TX} ${TY}L${x.toFixed(1)} ${y.toFixed(1)}" style="animation-delay:${i * 15}ms"/>`; });
    pts.sort((a, b) => a[1] - b[1]).forEach(([x, y, r, kind], i) => {
      const col = P.c[i % P.c.length], col2 = P.c[(i + 2) % P.c.length], X = x.toFixed(1), Y = y.toFixed(1);
      let g = '';
      if (kind === 0) { // rose: layered circles
        g = `<circle cx="${X}" cy="${Y}" r="${r}" fill="${col}"/><circle cx="${X}" cy="${Y}" r="${(r * .66).toFixed(1)}" fill="${col2}" opacity=".55"/><circle cx="${X}" cy="${Y}" r="${(r * .3).toFixed(1)}" fill="${col}"/>`;
      } else if (kind === 1) { // open bloom: six petals
        for (let k = 0; k < 6; k++) g += `<ellipse cx="${X}" cy="${(y - r * .55).toFixed(1)}" rx="${(r * .42).toFixed(1)}" ry="${(r * .6).toFixed(1)}" fill="${col}" transform="rotate(${k * 60} ${X} ${Y})"/>`;
        g += `<circle cx="${X}" cy="${Y}" r="${(r * .28).toFixed(1)}" fill="${col2}"/>`;
      } else { // spray: small buds
        for (let k = 0; k < 5; k++) { const a = k * 1.26; g += `<circle cx="${(x + Math.cos(a) * r * .55).toFixed(1)}" cy="${(y + Math.sin(a) * r * .55).toFixed(1)}" r="${(r * .36).toFixed(1)}" fill="${col}"/>`; }
      }
      blooms += `<g class="bl" style="animation-delay:${120 + i * 35}ms" stroke="rgba(42,34,37,.18)" stroke-width=".8">${g}</g>`;
    });
    const bow = `<path d="M${TX} ${TY}c-12-14-30-15-31-5s19 9 31 5zm0 0c12-14 30-15 31-5s-19 9-31 5zM${TX} ${TY}c-4 10-9 18-17 25M${TX} ${TY}c4 10 9 18 17 25" fill="none" stroke="#93304F" stroke-width="2.4" stroke-linecap="round"/><circle cx="${TX}" cy="${TY}" r="4" fill="#93304F"/>`;
    svg.innerHTML = `<g stroke="#6F7A5E" stroke-width="1.6" fill="none" stroke-linecap="round">${stemsSvg}</g>${leaves}${blooms}${bow}`;
  };

  const render = () => {
    const P = PAL[state.pal], S = SIZE[state.size], d = state.day;
    document.querySelectorAll('#bb-pal .chip').forEach(c => c.setAttribute('aria-pressed', c.dataset.v === state.pal));
    document.querySelectorAll('#bb-size .chip').forEach(c => c.setAttribute('aria-pressed', c.dataset.v === state.size));
    document.querySelectorAll('#bb-day .chip').forEach(c => c.setAttribute('aria-pressed', +c.dataset.v === d));
    draw();
    svg.setAttribute('aria-label', `Bouquet preview: ${S.name.toLowerCase()} size, ${S.n} stems in ${P.name.toLowerCase()} tones`);
    nameEl.textContent = `${S.name} · ${P.name} · ${S.n} stems`;
    priceEl.textContent = `$${S.price + (state.pal === 'wild' ? 6 : 0)}`;
    const cut = CUT[d];
    if (!cut) { msg.textContent = 'No deliveries on Sundays. Order by Saturday 11am and we’ll bring it Monday afternoon.'; return; }
    const now = new Date(), h = now.getHours() + now.getMinutes() / 60;
    if (d === now.getDay()) {
      if (h < cut[0]) {
        const left = cut[0] - h, hh = Math.floor(left), mm = Math.round((left - hh) * 60);
        msg.textContent = `Same-day: order in the next ${hh ? hh + 'h ' : ''}${mm}m (cutoff ${hr(cut[0])}) and it arrives today, ${cut[1]}.`;
      } else msg.textContent = `Today’s same-day cutoff (${hr(cut[0])}) has passed. Pick another day for a scheduled delivery.`;
    } else msg.textContent = `${DAY[d]}: order by ${hr(cut[0])} that day for same-day delivery, ${cut[1]}. Or book it ahead any time.`;
  };

  const bind = (id, key, num) => $(id).addEventListener('click', e => { const c = e.target.closest('.chip'); if (c) { state[key] = num ? +c.dataset.v : c.dataset.v; render(); } });
  bind('bb-pal', 'pal'); bind('bb-size', 'size'); bind('bb-day', 'day', true);
  render();

  // Open-now badge (visitor's own clock; demo only)
  const now = new Date(), o = OPEN[now.getDay()], h = now.getHours() + now.getMinutes() / 60;
  const badge = $('open-now'), isOpen = o && h >= o[0] && h < o[1];
  badge.classList.toggle('yes', !!isOpen);
  badge.querySelector('span').textContent = isOpen ? `Open now · until ${hr(o[1])}` : 'Closed right now (by your device’s clock)';
  document.querySelectorAll('.hours [data-d]').forEach(r => r.classList.toggle('today', r.dataset.d.split(',').includes(String(now.getDay()))));
})();
