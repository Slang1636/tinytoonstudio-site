// Menu « hamburger » (mobile)
(function () {
  var b = document.querySelector('.burger'), h = document.querySelector('header.site');
  if (!b || !h) return;
  b.addEventListener('click', function () {
    var o = h.classList.toggle('menu-ouvert');
    b.setAttribute('aria-expanded', o ? 'true' : 'false');
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && h.classList.contains('menu-ouvert')) { h.classList.remove('menu-ouvert'); b.setAttribute('aria-expanded', 'false'); b.focus(); }
  });
})();
