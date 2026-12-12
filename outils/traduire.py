# -*- coding: utf-8 -*-
"""Génère la version française du site (dossier fr/) à partir des pages anglaises.

    python outils/traduire.py                      toutes les pages
    python outils/traduire.py --sauf page.html     toutes sauf une page encore en chantier
    python outils/traduire.py --liste              seulement la liste des textes à traduire

Les pages anglaises (à la racine) sont la seule source : ne jamais modifier fr/*.html à la main.
Les traductions sont dans outils/traduction-fr.json :
  textes     texte anglais -> texte français (<1>…</1> = lien, gras, etc. ; garder les mêmes numéros)
  suffixes   fins de texte communes à plusieurs produits (« …, front view »)
  scripts    phrases des scripts placés dans les pages
  recherche  mots-clés français ajoutés à un produit de search.html (clé = nom anglais du produit)
  inchanges  textes identiques dans les deux langues
Une clé « [tag] mot » s'applique seulement aux étiquettes et aux filtres (« Home » = Accueil, mais Maison en étiquette).
Un texte sans traduction reste en anglais et il est signalé (code de sortie 1).

Le script tient aussi à jour, dans les pages anglaises : le lien « Français » du menu, les balises
hreflang et le numéro de version (?v=) des fichiers CSS et JS.
"""
import hashlib, html, json, re, sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
RACINE = Path(__file__).resolve().parent.parent
FR = RACINE / 'fr'
SITE = 'https://tinytoonstudio.com/'
IGNOREES = {'charte-graphique.html'}
EN_LIGNE = {'a', 'b', 'small', 'i', 'em', 'strong', 'span', 'br'}
ATTRIBUTS = ('alt', 'title', 'aria-label', 'placeholder', 'data-alt')
LETTRES = re.compile(r'[A-Za-zÀ-ÿ]')
JETONS = re.compile(r'<!--.*?-->|<script\b.*?</script>|<svg\b.*?</svg>|<[^>]+>|[^<]+', re.S)

dico = json.loads((RACINE / 'outils' / 'traduction-fr.json').read_text(encoding='utf-8'))


def typographie(t):
    """Espaces insécables : avant « : » et « % », dans les guillemets et les grands nombres."""
    t = re.sub(r' (?=[:»%](?!\w))', '\u00a0', t).replace('« ', '«\u00a0')
    return re.sub(r'(?<=\d) (?=\d{3}(?!\d))', '\u00a0', t)


TEXTES, SUFFIXES = ({k: typographie(v) for k, v in dico[s].items()} for s in ('textes', 'suffixes'))
SCRIPTS, RECHERCHE = {k: typographie(v) for k, v in dico['scripts'].items()}, dico['recherche']
INCHANGES = set(dico['inchanges'])
manquants = {}


def signaler(texte, page):
    manquants.setdefault(texte, page)


def chercher(cle, page, balise=''):
    if '[tag] ' + cle in TEXTES and re.search(r'class="(?:tag|puce)\b', balise):
        return TEXTES['[tag] ' + cle]
    if cle in INCHANGES:
        return cle
    if cle in TEXTES:
        return TEXTES[cle]
    for fin, trad in SUFFIXES.items():
        if cle.endswith(fin):
            debut = chercher(cle[:-len(fin)], page)
            return None if debut is None else debut + trad
    signaler(cle, page)
    return None


def nom_balise(j):
    m = re.match(r'</?([a-zA-Z0-9]+)', j)
    return m.group(1).lower() if m else ''


def traduire_suite(suite, page):
    """Traduit une suite de textes et de balises en ligne (a, b, span…)."""
    pile, paire = [], {}
    for i, j in enumerate(suite):
        if not j.startswith('<') or nom_balise(j) == 'br':
            continue
        if not j.startswith('</'):
            pile.append(i)
        elif pile and nom_balise(suite[pile[-1]]) == nom_balise(j):
            o = pile.pop()
            paire[o], paire[i] = i, o
        else:
            pile = []
    sortie, debut = [], 0
    for i, j in enumerate(suite):
        if j.startswith('<') and nom_balise(j) != 'br' and i not in paire:
            sortie += [morceau(suite[debut:i], page), j]
            debut = i + 1
    sortie.append(morceau(suite[debut:], page))
    return ''.join(sortie)


def morceau(suite, page, balise=''):
    if not suite:
        return ''
    # Texte au premier niveau ? Alors tout le morceau est une seule phrase.
    niveau, phrase, enfants, depart = 0, False, [], 0
    for i, j in enumerate(suite):
        if nom_balise(j) == 'br' and j.startswith('<'):
            continue
        if j.startswith('</'):
            niveau -= 1
            if niveau == 0:
                enfants.append((depart, i))
        elif j.startswith('<'):
            if niveau == 0:
                depart = i
            niveau += 1
        elif niveau == 0 and LETTRES.search(html.unescape(j)):
            phrase = True
    if not phrase:
        sortie, pos = [], 0
        for a, b in enfants:
            sortie += suite[pos:a + 1] + [morceau(suite[a + 1:b], page, suite[a])]
            pos = b
        return ''.join(sortie + suite[pos:])
    # Les balises deviennent <1>, <2>… ; un nombre seul dans une balise devient #
    cle, vraies, pile, n = [], {}, [], 0
    for j in suite:
        if not j.startswith('<') or nom_balise(j) == 'br':
            cle.append(j)
        elif j.startswith('</'):
            k = pile.pop()
            vraies['</%d>' % k] = j
            cle.append('</%d>' % k)
        else:
            n += 1
            pile.append(n)
            vraies['<%d>' % n] = j
            cle.append('<%d>' % n)
    texte = ''.join(cle)
    nombres = re.findall(r'(?<=>)\d+(?=</\d+>)', texte)
    texte = re.sub(r'(?<=>)\d+(?=</\d+>)', '#', texte)
    avant, coeur, apres = re.match(r'(\s*)(.*?)(\s*)$', texte, re.S).groups()
    trad = chercher(coeur, page, balise)
    if trad is None:
        return ''.join(suite)
    if sorted(re.findall(r'</?\d+>', trad)) != sorted(re.findall(r'</?\d+>', coeur)):
        sys.exit('Balises différentes dans la traduction de : ' + coeur)
    for nb in nombres:
        trad = trad.replace('#', nb, 1)
    return avant + re.sub(r'</?\d+>', lambda m: vraies[m.group(0)], trad) + apres


def traduire_balise(j, page):
    def attribut(m):
        nom, valeur = m.group(1), m.group(2)
        if not LETTRES.search(html.unescape(valeur)):
            return m.group(0)
        t = chercher(valeur, page)
        return m.group(0) if t is None else '%s="%s"' % (nom, t)
    j = re.sub(r'(?<=\s)(%s)="([^"]*)"' % '|'.join(ATTRIBUTS), attribut, j)
    if 'name="_subject"' in j:
        j = re.sub(r'(value)="([^"]*)"', attribut, j)
    return vers_parent(j)


def vers_parent(balise):
    """Les images, styles et scripts restent à la racine : ../assets/…"""
    return re.sub(r'(?<=[",\s])(?=(?:assets/|favicon\.png|apple-touch-icon\.png))', '../', balise)


def traduire_script(j, page):
    tete, corps = re.match(r'(<script\b[^>]*>)(.*)$', j, re.S).groups()
    if ' src=' in tete:
        return vers_parent(tete) + corps

    def chaine(m):
        s = m.group(1)
        if s in SCRIPTS:
            return "'" + SCRIPTS[s] + "'"
        if re.search(r'[A-Za-z]{2,}', s) and re.search(r' |^[A-Z][a-z]+…?$', s) and s not in INCHANGES:
            signaler('[script] ' + s, page)
        return m.group(0)
    return tete + re.sub(r"'((?:[^'\\\n]|\\.)*)'", chaine, corps)


def traduire_page(source, page):
    sortie, suite = [], []
    for j in JETONS.findall(source):
        speciale = j.startswith(('<!--', '<script', '<svg', '<!'))
        if not speciale and j.startswith('<'):
            j = traduire_balise(j, page)
        if not speciale and (not j.startswith('<') or nom_balise(j) in EN_LIGNE):
            suite.append(j)
            continue
        sortie.append(traduire_suite(suite, page))
        suite = []
        sortie.append(traduire_script(j, page) if j.startswith('<script') else j)
    sortie.append(traduire_suite(suite, page))
    t = ''.join(sortie)
    # Prix : $12.50 -> 12,50 $
    t = re.sub(r'\$(\d+)\.(\d\d)(?!\d)', r'\1,\2&nbsp;$', t)
    return t


def adresse(page, langue):
    return SITE + ('fr/' if langue == 'fr' else '') + ('' if page == 'index.html' else page)


def version(nom):
    p = RACINE / 'assets' / nom
    return hashlib.md5(p.read_bytes().replace(b'\r\n', b'\n')).hexdigest()[:8]


def entretenir(s, page):
    """Lien de langue, hreflang et versions dans la page anglaise (sans effet si déjà à jour)."""
    s = re.sub(r'<link rel="alternate" hreflang="[^>]*>', '', s)
    if page != '404.html':
        liens = ''.join('<link rel="alternate" hreflang="%s" href="%s">' % (h, adresse(page, l))
                        for h, l in (('en', 'en'), ('fr', 'fr'), ('x-default', 'en')))
        s = s.replace('</head>', liens + '</head>', 1)
    s = re.sub(r'<a class="langue"[^>]*>[^<]*</a>', '', s)
    s, n = re.subn(r'(<nav class="principale".*?)(</nav>)',
                   lambda m: '%s<a class="langue" href="fr/%s" lang="fr" hreflang="fr">Français</a>%s' % (m.group(1), page, m.group(2)),
                   s, count=1, flags=re.S)
    if not n:
        sys.exit('Menu principal introuvable dans ' + page)
    return versions(s)


def versions(s):
    return re.sub(r'assets/([\w-]+\.(?:css|js))(?:\?v=[^"]*)?"', lambda m: 'assets/%s?v=%s"' % (m.group(1), version(m.group(1))), s)


def mots_cles(s):
    """search.html : chaque produit se trouve avec ses mots anglais et français."""
    def produit(m):
        nom = m.group(2)
        ajout = ' '.join(x for x in (TEXTES.get(nom, ''), RECHERCHE.get(nom, '')) if x)
        return re.sub(r'data-nom="([^"]*)"', lambda a: 'data-nom="%s"' % (a.group(1) + ' ' + ajout).replace('\u00a0', ' ').strip().lower(), m.group(1), count=1) + m.group(2)
    return re.sub(r'(<a class="resultat"[^>]*>(?:(?!</a>).)*?<b>)([^<]*)', produit, s, flags=re.S)


def noms_panier(sources):
    """Noms et étiquettes des produits, pour que le panier suive d'une langue à l'autre."""
    noms = []
    for page, s in sources.items():
        noms += re.findall(r'<div class="infos">.*?<h3>(.*?)</h3>', s, re.S)
        noms += re.findall(r'<div class="vedette">.*?<h2[^>]*>(.*?)</h2>', s, re.S)
        noms += re.findall(r'<div class="achat">.*?<h1[^>]*>(.*?)</h1>', s, re.S)
        noms += re.findall(r'<span class="tag (?:stl|physique|nouveau)">([^<]*)</span>', s)
    table = {}
    for n in sorted(set(noms)):
        fr = TEXTES.get('[tag] ' + n, TEXTES.get(n, n))
        if fr != n:
            table[html.unescape(n)] = html.unescape(fr)
    if len(set(table.values())) != len(table):
        sys.exit('Deux produits différents ont le même nom français : le panier les confondrait.')
    return table


def ecrire(chemin, texte):
    if chemin.exists() and chemin.read_bytes().decode('utf-8') == texte:
        return False
    chemin.write_bytes(texte.encode('utf-8'))
    return True


def main():
    args = sys.argv[1:]
    sauf = {a for a in args if a.endswith('.html')} if '--sauf' in args else set()
    pages = sorted(p.name for p in RACINE.glob('*.html') if p.name not in IGNOREES | sauf)
    sources = {p: (RACINE / p).read_bytes().decode('utf-8') for p in pages}
    liste = '--liste' in args
    if not liste:
        FR.mkdir(exist_ok=True)
        table = json.dumps(noms_panier(sources), ensure_ascii=False, indent=1, sort_keys=True)
        ecrire(RACINE / 'assets' / 'fr.js', '// Généré par outils/traduire.py : noms des produits, anglais -> français\nwindow.TOONIE_FR = ' + table + ';\n')
    for page, s in sources.items():
        if not liste:
            s = entretenir(s, page)
            if ecrire(RACINE / page, s):
                print('mis à jour :', page)
        t = re.sub(r'<a class="langue"[^>]*>[^<]*</a>', '<!--langue-->', s)
        if page == 'search.html':
            t = mots_cles(t)
        t = traduire_page(t, page)
        t = t.replace('<html lang="en">', '<html lang="fr-CA">', 1).replace('<base href="/">', '<base href="/fr/">', 1)
        t = t.replace('<!--langue-->', '<a class="langue" href="../%s" lang="en" hreflang="en">English</a>' % page, 1)
        t = re.sub(r'(<script src="\.\./assets/panier\.js)', lambda m: '<script src="../assets/fr.js?v=%s" defer></script>\n%s' % ('0' if liste else version('fr.js'), m.group(1)), t, count=1)
        if not liste and ecrire(FR / page, t):
            print('généré     : fr/' + page)
    if not liste and not sauf:
        for p in FR.glob('*.html'):
            if p.name not in sources:
                print('À SUPPRIMER (la page anglaise n’existe plus) : fr/' + p.name)
    if manquants:
        print('\n%d texte(s) sans traduction :' % len(manquants))
        print(json.dumps(manquants, ensure_ascii=False, indent=1))
        sys.exit(1)
    print('Traduction complète : %d pages.' % len(pages))


main()
