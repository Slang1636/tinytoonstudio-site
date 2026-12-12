// Panier de la boutique : gardé dans le navigateur du visiteur (localStorage), aucun paiement.
(function () {
  var CLE = 'toonie-panier', MAX = 20, memoire = [];

  // ---- Données ----
  function lire() {
    try {
      var t = JSON.parse(localStorage.getItem(CLE) || '[]');
      return Array.isArray(t) ? t.filter(function (a) { return a && a.id && a.nom && a.q > 0; }) : [];
    } catch (e) { return memoire; }
  }
  function ecrire(t) {
    memoire = t;
    try { localStorage.setItem(CLE, JSON.stringify(t)); } catch (e) { /* navigation privée : panier gardé le temps de la page */ }
    afficher();
  }
  function trouver(t, id) { return t.filter(function (a) { return a.id === id; })[0]; }
  function ajouter(article, q) {
    var t = lire(), deja = trouver(t, article.id);
    // Un fichier numérique s'achète une seule fois : on peut l'imprimer autant qu'on veut
    if (deja) deja.q = deja.fichier ? 1 : Math.min(MAX, deja.q + q);
    else { article.q = article.fichier ? 1 : Math.min(MAX, q); t.push(article); }
    ecrire(t);
  }
  function changer(id, delta) {
    var t = lire(), a = trouver(t, id);
    if (!a) return;
    a.q = Math.max(1, Math.min(MAX, a.q + delta));
    ecrire(t);
  }
  function retirer(id) { ecrire(lire().filter(function (a) { return a.id !== id; })); }
  function cents(a) { return Math.round((a.prix || 0) * 100) * a.q; }
  function argent(c) { return '$' + (c / 100).toFixed(2) + ' CAD'; }
  function total(t) { return t.reduce(function (s, a) { return s + cents(a); }, 0); }

  // ---- Petits outils ----
  function el(nom, classe, texte) {
    var e = document.createElement(nom);
    if (classe) e.className = classe;
    if (texte != null) e.textContent = texte;
    return e;
  }
  function texte(racine, sel) { var e = racine.querySelector(sel); return e ? e.textContent.trim() : ''; }
  function slug(s) { return s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }

  // Lit un produit dans la page : carte du catalogue, fiche produit ou produit vedette
  function produit(racine) {
    var img = racine.querySelector('img'), tag = racine.querySelector('.tag.stl, .tag.physique') || racine.querySelector('.tag');
    var nom = texte(racine, 'h1, h2, h3'), fichier = !!racine.querySelector('.tag.stl');
    var lien = racine.matches('a[href]') ? racine : racine.querySelector('a[href$="product.html"], a[href^="fiche-produit"]');
    return {
      id: slug(nom), nom: nom, fichier: fichier,
      prix: parseFloat(texte(racine, '.prix-gros, .prix').replace(/[^0-9.]/g, '')) || 0,
      image: img ? img.getAttribute('src') : '', photo: !!img && img.classList.contains('photo'),
      lien: lien ? lien.getAttribute('href') : location.pathname.split('/').pop(),
      tag: tag ? tag.textContent.trim() : '',
      meta: fichier ? 'Personal use license · instant download' : 'Shipped to you'
    };
  }

  // ---- Message de confirmation ----
  var avis, minuterie;
  function annoncer(nom) {
    if (!avis) { avis = el('div', 'avis-panier'); avis.setAttribute('role', 'status'); document.body.appendChild(avis); }
    avis.textContent = '';
    avis.appendChild(el('span', '', '✓ ' + nom + ' is in your cart'));
    var l = el('a', '', 'View cart'); l.href = 'cart.html'; avis.appendChild(l);
    avis.classList.add('visible');
    clearTimeout(minuterie); minuterie = setTimeout(function () { avis.classList.remove('visible'); }, 5000);
  }

  // ---- Boutons d'ajout ----
  var boutons = [];
  function brancher(b, lireProduit, quantite) {
    var initial = b.textContent;
    if (b.tagName !== 'A') { b.setAttribute('role', 'button'); b.tabIndex = 0; }
    function agir(e) {
      var p = lireProduit(), deja = trouver(lire(), p.id);
      if (deja && p.fichier && b.tagName === 'A') return; // déjà au panier : le lien mène au panier
      e.preventDefault(); e.stopPropagation();
      ajouter(p, quantite ? quantite() : 1); annoncer(p.nom);
    }
    b.addEventListener('click', agir);
    b.addEventListener('keydown', function (e) { if (b.tagName !== 'A' && (e.key === 'Enter' || e.key === ' ')) agir(e); });
    boutons.push(function (t) {
      var p = lireProduit(), dedans = p.fichier && !!trouver(t, p.id);
      b.textContent = !dedans ? initial : b.tagName === 'A' ? '✓ In your cart · view cart' : '✓ Added';
    });
  }
  [].forEach.call(document.querySelectorAll('.carte .ligne .btn'), function (b) {
    var c = b.closest('.carte'); brancher(b, function () { return produit(c); });
  });
  var achat = document.querySelector('.fiche .achat a.btn-primaire[href="cart.html"]');
  if (achat) {
    var fiche = achat.closest('.fiche'), q = fiche.querySelector('.achat .quantite'), n = 1;
    if (q) {
      var s = q.querySelectorAll('span'), v = q.querySelector('b');
      [[s[0], -1, 'Decrease quantity'], [s[1], 1, 'Increase quantity']].forEach(function (x) {
        x[0].setAttribute('role', 'button'); x[0].setAttribute('aria-label', x[2]); x[0].tabIndex = 0; x[0].style.cursor = 'pointer';
        function bouger() { n = Math.max(1, Math.min(MAX, n + x[1])); v.textContent = n; }
        x[0].addEventListener('click', bouger);
        x[0].addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); bouger(); } });
      });
    }
    brancher(achat, function () {
      var p = produit(fiche); p.lien = location.pathname.split('/').pop() || 'index.html'; return p;
    }, function () { return n; });
  }
  var vedette = document.querySelector('.vedette a.btn-primaire[href="cart.html"]');
  if (vedette) brancher(vedette, function () { return produit(vedette.closest('.vedette')); });

  // ---- Affichage : compteur, page Cart, page Checkout ----
  function ligne(a) {
    var l = el('div', 'ligne-panier'), ph = el('div', 'ph sable'), img = el('img', a.photo ? 'photo' : 'buste');
    img.src = a.image; img.alt = ''; ph.appendChild(img); l.appendChild(ph);
    var d = el('div'); d.appendChild(el('span', 'tag ' + (a.fichier ? 'stl' : 'physique'), a.tag));
    var h = el('h3'), lien = el('a', '', a.nom); lien.href = a.lien; h.style.marginTop = '6px'; h.appendChild(lien);
    d.appendChild(h); d.appendChild(el('span', 'meta', a.meta)); l.appendChild(d);
    if (a.fichier) l.appendChild(el('span', 'meta une-fois', 'Qty 1'));
    else {
      var qte = el('div', 'quantite petit');
      [['−', -1, 'Decrease quantity of '], null, ['+', 1, 'Increase quantity of ']].forEach(function (x) {
        if (!x) { qte.appendChild(el('b', '', a.q)); return; }
        var b = el('button', '', x[0]); b.type = 'button'; b.setAttribute('aria-label', x[2] + a.nom);
        b.disabled = x[1] < 0 ? a.q <= 1 : a.q >= MAX;
        b.addEventListener('click', function () { changer(a.id, x[1]); }); qte.appendChild(b);
      });
      l.appendChild(qte);
    }
    l.appendChild(el('b', 'prix', argent(cents(a))));
    var r = el('button', 'retirer', '✕'); r.type = 'button'; r.title = 'Remove'; r.setAttribute('aria-label', 'Remove ' + a.nom);
    r.addEventListener('click', function () { retirer(a.id); }); l.appendChild(r);
    return l;
  }
  function mettre(attr, valeur) { [].forEach.call(document.querySelectorAll('[data-panier=' + attr + ']'), function (e) { e.textContent = valeur; }); }
  function afficher() {
    var t = lire(), nb = t.reduce(function (s, a) { return s + a.q; }, 0), tot = argent(total(t)), colis = t.some(function (a) { return !a.fichier; });
    [].forEach.call(document.querySelectorAll('.icone .badge'), function (b) { b.textContent = nb; b.hidden = !nb; });
    boutons.forEach(function (f) { f(t); });
    var liste = document.getElementById('lignes-panier');
    if (liste) { liste.textContent = ''; t.forEach(function (a) { liste.appendChild(ligne(a)); }); }
    var resume = document.getElementById('resume-commande');
    if (resume) {
      resume.textContent = '';
      t.forEach(function (a) {
        var r = el('div', 'recap-ligne'); r.appendChild(el('span', '', a.nom + (a.fichier ? ' (' + a.tag + ')' : '') + ' × ' + a.q)); r.appendChild(el('b', '', argent(cents(a)))); resume.appendChild(r);
      });
      if (!t.length) resume.appendChild(el('p', 'meta', 'Your cart is empty.'));
    }
    [].forEach.call(document.querySelectorAll('[data-si-vide]'), function (e) { e.hidden = !!t.length; });
    [].forEach.call(document.querySelectorAll('[data-si-plein]'), function (e) { e.hidden = !t.length; });
    mettre('sous-total', tot); mettre('total', tot);
    mettre('livraison', colis ? 'Calculated at checkout' : 'Free, digital download');
  }
  window.addEventListener('storage', function (e) { if (e.key === CLE || e.key === null) afficher(); });
  window.addEventListener('pageshow', afficher);
  afficher();
})();
