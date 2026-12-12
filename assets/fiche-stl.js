// Fiche STL : bascule entre les vues du modèle et la vidéo 360° (facultative)
(function () {
  var g = document.getElementById('galerie');
  if (!g) return;
  var FR = document.documentElement.lang.slice(0, 2) === 'fr';
  var video = g.querySelector('video'), lien = g.querySelector('a[data-panneau=image]'), image = lien.querySelector('img'), pause = document.getElementById('pause-video');
  var boutons = [].slice.call(g.querySelectorAll('[data-vue]')), panneaux = [].slice.call(g.querySelectorAll('[data-panneau]'));
  var calme = window.matchMedia('(prefers-reduced-motion: reduce)').matches, arret = calme;
  function etat() { pause.textContent = video.paused ? '▶' : '❚❚'; pause.setAttribute('aria-label', video.paused ? (FR ? 'Lire la vidéo' : 'Play the video') : (FR ? 'Mettre la vidéo en pause' : 'Pause the video')); }
  function lire() { var p = video.play(); if (p) p.catch(etat); }
  function montrer(b) {
    var vue = b.dataset.vue;
    if (vue === 'image') { image.src = b.dataset.src; image.alt = b.dataset.alt; lien.href = b.dataset.src.replace('.webp', '-full.jpg'); }
    panneaux.forEach(function (p) { p.hidden = p.dataset.panneau !== vue; });
    boutons.forEach(function (x) {
      var on = x === b || (x.dataset.vue === vue && vue !== 'image');
      x.classList.toggle('on', on); x.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    if (!video) return;
    pause.hidden = vue !== 'video';
    if (vue === 'video' && !arret) lire(); else video.pause();
  }
  boutons.forEach(function (b) { b.addEventListener('click', function () { montrer(b); }); });
  if (!video) return;
  pause.addEventListener('click', function () { arret = !video.paused; if (arret) video.pause(); else lire(); });
  video.addEventListener('play', etat); video.addEventListener('pause', etat);
  if (!calme) lire();
  etat();
})();
