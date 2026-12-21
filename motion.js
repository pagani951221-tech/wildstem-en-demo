// Wildstem motion: intro (once per tab session), reveals, pinned "four stems" bouquet scene,
// lightbox, desktop cursor + magnetic buttons. Scroll work writes only transform/opacity in one rAF.
(() => {
  const R = document.documentElement;
  R.classList.add('js');
  const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const FINE = matchMedia('(hover:hover) and (pointer:fine)').matches;
  const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const ease = t => 1 - Math.pow(1 - t, 3);
  const io3 = t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;

  /* ---------- lightbox (works with or without motion) ---------- */
  const lb = $('#lightbox'), lbImg = $('#lb-img');
  $$('.zoomable').forEach(b => b.addEventListener('click', () => {
    lbImg.src = b.dataset.full; lbImg.alt = b.getAttribute('aria-label').replace('Enlarge photo: ', '');
    lb.showModal();
  }));
  $('.lb-close').addEventListener('click', () => lb.close());
  lb.addEventListener('click', e => { if (e.target === lb) lb.close(); });

  const heroIn = () => $$('.hero .lines, .hero .reveal, .hero-vine').forEach(e => e.classList.add('in'));
  const reveals = $$('.lines, .reveal');
  if (RM || !('IntersectionObserver' in window)) { reveals.forEach(e => e.classList.add('in')); R.classList.remove('pre'); return; }

  /* ---------- intro: only the first visit in this tab session ---------- */
  if (!R.classList.contains('seen')) {
    try { sessionStorage.setItem('wildstem-intro', '1'); } catch (e) {}
    setTimeout(() => {
      R.classList.add('go');
      setTimeout(heroIn, 300);
      setTimeout(() => R.classList.remove('pre', 'go'), 1050);
    }, 2300);
  } else { R.classList.remove('pre'); heroIn(); }

  const io = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting || e.target.closest('.hero')) return;
    e.target.classList.add('in'); io.unobserve(e.target);
  }), { rootMargin: '0px 0px -12% 0px' });
  reveals.forEach(e => io.observe(e));

  /* ---------- scroll scenes ---------- */
  const bar = $('.progress i'), nav = $('.nav'), heroImg = $('.hero-img img');
  const stems = $('.stems'), count = $('.sc-n'), steps = $$('.step'), sts = $$('.st'), lines = $$('.st-line'), bow = $('.bow');
  // scatter spots [dx of vw, dy of vh, rotate deg] relative to the binding point; fan angle + scale for the tied bouquet
  const SCAT_D = [[0, -.04, -4], [-.17, -.3, -12], [.22, -.28, 10], [-.15, .16, 8], [.24, .14, -9], [-.05, .27, 6], [.14, .02, 14]];
  const SCAT_M = [[0, .02, -4], [-.27, -.22, -12], [.27, -.24, 10], [-.26, .1, 8], [.27, .06, -9], [-.02, .19, 6], [.02, -.25, 14]];
  const FAN = [[0, 1.08], [-21, .98], [21, .98], [-41, .92], [41, .92], [-60, .84], [60, .84]];
  const STACK = [0, -3, 4, -6, 6, -8, 9];
  sts[0].style.zIndex = 8;
  let M = {}, lastStep = 0, queued = false;

  const measure = () => {
    const y = scrollY, vw = innerWidth, vh = innerHeight, mob = vw < 860;
    const box = el => { const r = el.getBoundingClientRect(); return { top: r.top + y, h: el.offsetHeight }; };
    M = { vh, max: R.scrollHeight - vh, stems: box(stems),
      scat: (mob ? SCAT_M : SCAT_D).map(([x, yy, r]) => [x * vw, yy * vh, r]), fanK: mob ? .72 : 1 };
    frame();
  };

  const frame = () => {
    queued = false;
    const y = scrollY, vh = M.vh;
    bar.style.transform = `scaleX(${clamp(y / M.max)})`;
    nav.classList.toggle('scrolled', y > 8);
    if (y < vh * 1.3) heroImg.style.transform = `translate3d(0,${y * .08}px,0) scale(${1.1 - clamp(y / vh) * .1})`;

    // four stems: one stem → scattered on the bench → gathered radially around the binding point → tied
    const t = y - M.stems.top, h = M.stems.h - vh;
    if (t > -vh && t < h + vh) {
      const p = clamp(t / h);
      const s = p < .25 ? 0 : p < .5 ? 1 : p < .75 ? 2 : 3;
      if (s !== lastStep) { steps[lastStep].classList.remove('on'); steps[s].classList.add('on'); count.textContent = s + 1; lastStep = s; }
      const sc = io3(clamp((p - .1) / .26)), g = io3(clamp((p - .46) / .32)), b = ease(clamp((p - .8) / .12));
      sts.forEach((el, i) => {
        const [sx, sy, sr] = M.scat[i], [fa, fs] = FAN[i];
        const x = sx * sc * (1 - g), yy = sy * sc * (1 - g);
        const rot = (STACK[i] + (sr - STACK[i]) * sc) * (1 - g) + fa * M.fanK * g;
        const k = (.9 + .1 * sc) * (1 - g) + fs * g;
        el.style.transform = `translate3d(${x}px,${yy}px,0) rotate(${rot}deg) scale(${k})`;
        lines[i].style.opacity = g;
        lines[i].style.transform = `scaleY(${.2 + .8 * g})`;
      });
      bow.style.opacity = b;
      bow.style.transform = `scale(${.3 + .7 * b}) rotate(${(1 - b) * -30}deg)`;
    }
  };
  const onScroll = () => { if (!queued) { queued = true; requestAnimationFrame(frame); } };
  addEventListener('scroll', onScroll, { passive: true });
  addEventListener('resize', () => requestAnimationFrame(measure));
  addEventListener('load', measure);
  measure();

  /* ---------- desktop only: cursor + magnetic buttons ---------- */
  if (!FINE) return;
  const cur = $('.cursor'), dot = $('.c-dot'), ring = $('.c-ring');
  let mx = -100, my = -100, rx = -100, ry = -100, running = false;
  const loop = () => {
    rx += (mx - rx) * .2; ry += (my - ry) * .2;
    ring.style.transform = `translate3d(${rx}px,${ry}px,0)`;
    if (Math.abs(mx - rx) + Math.abs(my - ry) > .3) requestAnimationFrame(loop); else running = false;
  };
  addEventListener('pointermove', e => {
    mx = e.clientX; my = e.clientY;
    dot.style.transform = `translate3d(${mx}px,${my}px,0)`;
    cur.classList.remove('hide');
    if (!running) { running = true; requestAnimationFrame(loop); }
  }, { passive: true });
  document.addEventListener('pointerleave', () => cur.classList.add('hide'));
  $$('.zoomable').forEach(el => {
    el.addEventListener('pointerenter', () => cur.classList.add('big'));
    el.addEventListener('pointerleave', () => cur.classList.remove('big'));
  });
  $$('.mag, .chip').forEach(b => {
    b.addEventListener('pointermove', e => {
      const r = b.getBoundingClientRect();
      b.style.transition = 'background-color .3s, transform .2s';
      b.style.transform = `translate3d(${(e.clientX - r.left - r.width / 2) * .25}px,${(e.clientY - r.top - r.height / 2) * .35}px,0)`;
    });
    b.addEventListener('pointerleave', () => { b.style.transition = 'background-color .3s, transform .7s cubic-bezier(.16,1,.3,1)'; b.style.transform = ''; });
  });
})();
