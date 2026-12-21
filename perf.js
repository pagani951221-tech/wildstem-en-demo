// 手機效能：畫面外的循環動畫和影片先停下來，捲回來再繼續。
// 只停「無限循環」的裝飾動畫；跟著捲動走的動畫不碰。
(() => {
  if (!('IntersectionObserver' in window)) return;
  const io = new IntersectionObserver(es => es.forEach(e => {
    const el = e.target, on = e.isIntersecting;
    if (el.tagName === 'VIDEO') {
      if (!on) { if (!el.paused) { el.dataset.resume = '1'; el.pause() } }
      else if (el.dataset.resume) { delete el.dataset.resume; const p = el.play(); p && p.catch(() => {}) }
    } else el.style.animationPlayState = on ? '' : 'paused';
  }), { rootMargin: '100px 0px' });
  const start = () => {
    document.querySelectorAll('video').forEach(v => io.observe(v));
    document.querySelectorAll('body *').forEach(el => {
      const cs = getComputedStyle(el);
      if (cs.animationIterationCount.includes('infinite') && !/view|scroll|--/.test(cs.animationTimeline || '')) io.observe(el);
    });
  };
  'requestIdleCallback' in window ? requestIdleCallback(start, { timeout: 1500 }) : setTimeout(start, 500);
})();
