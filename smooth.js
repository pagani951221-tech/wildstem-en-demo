// 桌機滑鼠滾輪一格跳 100px，跟著捲動走的動畫會一頓一頓；用 Lenis（MIT，1.3.32）把滾輪補成連續捲動。手機觸控和「減少動態」不套用。
(() => {
  if (!window.Lenis || !matchMedia('(pointer:fine)').matches || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const s = document.createElement('style');
  s.textContent = 'html.lenis,html.lenis body{height:auto}html.lenis.lenis-smooth{scroll-behavior:auto!important}.lenis [data-lenis-prevent]{overscroll-behavior:contain}';
  document.head.append(s);
  window.lenis = new Lenis({ lerp: .11, wheelMultiplier: 1, autoRaf: true, anchors: true });
})();
