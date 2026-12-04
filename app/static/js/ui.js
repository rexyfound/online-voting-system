(function () {
  const nav = document.getElementById('site-nav');
  const bar = document.getElementById('scroll-progress-bar');
  const openBtn = document.getElementById('mobile-menu-open');
  const closeBtn = document.getElementById('mobile-menu-close');
  const overlay = document.getElementById('mobile-overlay');

  function updateScroll() {
    const y = window.scrollY || 0;
    if (nav) nav.classList.toggle('is-solid', y > 40);
    if (bar) {
      const doc = document.documentElement;
      const max = Math.max(1, doc.scrollHeight - doc.clientHeight);
      bar.style.transform = 'scaleX(' + Math.min(1, y / max) + ')';
    }
  }

  window.addEventListener('scroll', updateScroll, { passive: true });
  updateScroll();

  function setOverlay(open) {
    if (!overlay) return;
    overlay.classList.toggle('open', open);
    overlay.setAttribute('aria-hidden', open ? 'false' : 'true');
    if (openBtn) openBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    document.body.style.overflow = open ? 'hidden' : '';
  }

  if (openBtn) openBtn.addEventListener('click', function () { setOverlay(true); });
  if (closeBtn) closeBtn.addEventListener('click', function () { setOverlay(false); });
  if (overlay) {
    overlay.querySelectorAll('a').forEach(function (a) {
      a.addEventListener('click', function () { setOverlay(false); });
    });
  }

  if ('IntersectionObserver' in window) {
    var obs = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) e.target.classList.add('revealed');
      });
    }, { threshold: 0.12 });
    document.querySelectorAll('[data-reveal]').forEach(function (el) { obs.observe(el); });
  } else {
    document.querySelectorAll('[data-reveal]').forEach(function (el) { el.classList.add('revealed'); });
  }
})();
