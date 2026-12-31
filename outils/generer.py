#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
conjuguer · générateur du site statique.

Usage : python3 outils/generer.py   (depuis la racine du dépôt)
Lit data/*.json et produit docs/ (HTML + CSS + un peu de JS, aucune dépendance).

Pour ajouter un compte rendu :
  1. déposer le PDF dans docs/pdf/<commune>/YYYY-MM-DD.pdf ;
  2. ajouter la séance et ses sujets dans data/<commune>.json ;
  3. relancer ce script : tout le site se régénère (les PDF ne sont PAS effacés).
"""
import glob, json, os, re, shutil, unicodedata
from collections import defaultdict

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(RACINE, "data")
SITE = os.path.join(RACINE, "docs")  # GitHub Pages publie nativement le dossier /docs

def slug(txt):
    t = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t

def fmt(d):
    y, m, j = d.split("-")
    return f"{j}/{m}/{y}"

def charger(nom):
    with open(os.path.join(DATA, nom + ".json"), encoding="utf-8") as f:
        return json.load(f)

territoires = charger("territoires")["territoires"]
presse = charger("presse")["articles"]
try:
    config = charger("config")
except FileNotFoundError:
    config = {"repo": ""}
REPO = config.get("repo", "")

# ---- communes disponibles ----
donnees = {}
for t in territoires:
    for c in t["communes"]:
        p = os.path.join(DATA, slug(c) + ".json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                donnees[c] = json.load(f)

intercos_donnees = {}
for t in territoires:
    p = os.path.join(DATA, t["id"] + ".json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            intercos_donnees[t["id"]] = json.load(f)


def pdfs_dossier(dossier):
    """PDF stockés dans un dossier de collectivité : {date: [fichiers]}."""
    rep = os.path.join(SITE, "pdf", dossier)
    out = defaultdict(list)
    if os.path.isdir(rep):
        for f in sorted(os.listdir(rep)):
            m = re.match(r"(\d{4}-\d{2}-\d{2})", f)
            if m:
                out[m.group(1)].append(f)
    return out


PDFS = {slug(c): pdfs_dossier(slug(c)) for c in donnees}
for t in territoires:
    PDFS[t["id"]] = pdfs_dossier(t["id"])


# ---- gabarits ----

def select_collectivites(chemin, courante):
    groupes = []
    intercos_opt = []
    for t in territoires:
        sel_i = " selected" if t["nom"] == courante else ""
        intercos_opt.append(f'<option value="{chemin}interco/{t["id"]}/"{sel_i}>{t["nom"]} · conseil communautaire</option>')
    groupes.append('<optgroup label="Intercommunalités">' + " ".join(intercos_opt) + "</optgroup>")
    for t in territoires:
        options = []
        for c in t["communes"]:
            sel = " selected" if c == courante else ""
            options.append(f'<option value="{chemin}commune/{slug(c)}/"{sel}>{c}</option>')
        groupes.append(f'<optgroup label="{t["nom"]} ({t["nb_communes"]} communes)">{" ".join(options)}</optgroup>')
    return ("""<div class="selecteur"><label for="sel">Collectivité :</label>
<select id="sel" onchange="if(this.value)location.href=this.value">
""" + "\n".join(groupes) + """</select></div>""")

def entete(titre, chemin="", courante=None):
    territories_current = ' aria-current="page"' if titre == "Territoires" else ""
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titre} · conjuguer</title>
<link rel="stylesheet" href="{chemin}style.css">
</head>
<body>
<a class="skip-link" href="#contenu">Aller au contenu</a>
<header class="site-header">
<div class="wrap header-inner">
<a class="brand" href="{chemin}index.html" aria-label="conjuguer, accueil">
<span class="brand-mark" aria-hidden="true">co</span>
<span><strong>conjuguer</strong><small>Conseils municipaux · Nord-Isère</small></span>
</a>
<nav class="main-nav" aria-label="Navigation principale">
<a href="{chemin}index.html">Accueil</a>
<a href="{chemin}index.html#rail-sujets">Sujets</a>
<a href="{chemin}territoires.html"{territories_current}>Territoires</a>
<a href="{chemin}index.html#methode">Méthode</a>
<a href="{chemin}docs/contribuer.html">Contribuer</a>
</nav>
</div>
<div class="wrap selecteur-bar">{select_collectivites(chemin, courante)}</div>
</header>"""


def pied(chemin=""):
    return f"""<footer class="site-footer">
<div class="wrap footer-grid">
<div><h2>conjuguer</h2><p>Lire les conseils municipaux et communautaires du Nord-Isère par sujet, à travers le temps.</p></div>
<div><h2>Collectivités</h2><p>53 communes et 2 intercommunalités, chacune avec son propre espace de publication.</p></div>
<div><h2>Ressources</h2><p><a href="{chemin}editeur.html">Éditeur JSON</a><br><a href="{chemin}docs/contribuer.html">Guide de contribution</a></p></div>
</div>
<div class="wrap footer-bottom"><span>Site statique, données versionnées dans le dépôt Git.</span><span>Pas de note, pas de classement des communes.</span></div>
</footer>
</body></html>"""


def lien_pdf(nom, date, chemin, cle=None, masquer_absent=False):
    """Liens vers les PDF d'une séance, avec un dossier stable pour chaque entité."""
    cle = cle or slug(nom)
    fichiers = PDFS.get(cle, {}).get(date, [])
    if not fichiers:
        if masquer_absent:
            return ""
        return '<span class="pdf-absent" title="PDF à déposer ou lien source à compléter">PDF à venir</span>'
    out = []
    for f in fichiers:
        etiquette = "PDF ↗" if len(fichiers) == 1 else ("PDF a ↗" if "a.pdf" in f else "PDF b ↗")
        out.append(f'<a class="pdf" href="{chemin}pdf/{cle}/{f}" target="_blank" rel="noopener">{etiquette}</a>')
    return " ".join(out)


FORM_PRESSE_JS = """
function cjson(){
  var d=document.getElementById('p-date').value;
  var s=document.getElementById('p-source').value;
  var t=document.getElementById('p-titre').value;
  var u=document.getElementById('p-url').value;
  if(!/^\\d{4}-\\d{2}-\\d{2}$/.test(d)||!t){alert('Date (AAAA-MM-JJ) et titre sont obligatoires.');return;}
  var ligne={commune:COMMUNE,sujet:SUJET_ID,date:d,source:s||'Source à préciser',titre:t,url:u||'',note:'Article ajouté depuis le site.'};
  document.getElementById('p-sortie').value='    '+JSON.stringify(ligne)+',';
  document.getElementById('p-sortie').style.display='block';
  document.getElementById('p-copier').style.display='inline-block';
  document.getElementById('p-gh').style.display='inline-block';
}
function ccopier(){
  var el=document.getElementById('p-sortie');el.select();document.execCommand('copy');
  document.getElementById('p-copier').textContent='Copié ✓';
}
"""

def bloc_presse(commune, sujet_id):
    gh = (f'<a id="p-gh" style="display:none" class="btn" href="https://github.com/{REPO}/edit/main/data/presse.json" '
          f'target="_blank" rel="noopener">✎ Coller dans presse.json sur GitHub</a>') if REPO else ""
    return f"""
<h2>📰 Ajouter un article de presse à ce sujet</h2>
<p class="petit">Remplissez les champs : la ligne de données prêt-à-coller est générée, à copier dans
<code>data/presse.json</code> (section <code>articles</code>), puis relancez <code>outils/generer.py</code> :
l'article se rangera automatiquement dans la frise, à sa date. Le PDF ou l'URL de l'article sert de source.</p>
<div class="formulaire">
<input type="date" id="p-date" placeholder="Date de l'article">
<input type="text" id="p-source" placeholder="Source (Dauphiné Libéré, France Bleu…)">
<input type="text" id="p-titre" placeholder="Titre de l'article">
<input type="text" id="p-url" placeholder="URL de l'article (optionnel)">
<button class="btn" onclick="cjson()">Générer la ligne</button>
<button id="p-copier" class="btn" style="display:none" onclick="ccopier()">Copier</button>
{gh}
</div>
<textarea id="p-sortie" rows="2" style="display:none" readonly></textarea>
<script>
var COMMUNE={json.dumps(commune, ensure_ascii=False)};
var SUJET_ID={json.dumps(sujet_id)};
{FORM_PRESSE_JS}
</script>"""

def blocs_seances(nom, d, pdf_cle=None):
    seances = sorted(d.get("seances", []), key=lambda x: x["date"], reverse=True)
    if not seances:
        return '<div class="notice">Aucune séance collectée pour le moment.</div>'
    par_annee = defaultdict(list)
    for se in seances:
        par_annee[se["date"][:4]].append(se)
    blocs = []
    for annee, liste in sorted(par_annee.items(), reverse=True):
        lignes = []
        for se in liste:
            themes = " ".join(f'<span class="etiquette">{t}</span>' for t in se.get("themes", []))
            pdf = lien_pdf(nom, se["date"], "../../", pdf_cle, bool(se.get("url")))
            source = f'<a class="pdf" href="{se["url"]}" target="_blank" rel="noopener">source ↗</a>' if se.get("url") else ""
            lignes.append(f'<li><span class="date">{fmt(se["date"])}</span>{source}{pdf}<div class="themes">{themes}</div></li>')
        blocs.append(f"<h3>{annee} · {len(liste)} séance{'s' if len(liste) > 1 else ''}</h3><ul class='seances'>{''.join(lignes)}</ul>")
    return "".join(blocs)


def cartes_sujets(nom, d):
    sujets = []
    for su in d.get("sujets", []):
        events = su.get("events", [])
        n_delib = len(events)
        n_presse = sum(1 for p in presse if p.get("commune") == nom and p.get("sujet") == su["id"])
        interco = " interco" if any(e.get("org") for e in events) else ""
        sujets.append(f"""<li>
<a class="carte-sujet{interco}" href="sujet-{su['id']}.html">
<div class="ligne1"><span class="emoji">{su['emoji']}</span><span class="titre">{su['titre']}</span>
<span class="badge">{n_delib} délib. · {n_presse} article{'s' if n_presse > 1 else ''}</span></div>
<p>{su.get('desc', '')}</p>
</a></li>""")
    if not sujets:
        return '<div class="notice">Aucun sujet collecté pour le moment.</div>'
    return '<ul class="liste-sujets">' + "".join(sujets) + '</ul>'


def nombre_pdf(cle):
    return sum(len(v) for v in PDFS.get(cle, {}).values())


def page_head(eyebrow, titre, intro, tags, retour_href, retour_label):
    tags_html = "".join(f'<li>{tag}</li>' for tag in tags)
    return f"""<section class="page-head"><div class="wrap">
<p class="retour"><a href="{retour_href}">← {retour_label}</a></p>
<p class="eyebrow">{eyebrow}</p>
<h1>{titre}</h1>
<p class="intro">{intro}</p>
<ul class="tags">{tags_html}</ul>
</div></section>"""


# ---- pages ----

def page_accueil():
    """Page d'accueil versionnée, reprise de la maquette validée."""
    with open(os.path.join(RACINE, "outils", "accueil.html"), encoding="utf-8") as f:
        return f.read()


def page_territoires():
    """Annuaire des communes et accès aux espaces propres aux intercommunalités."""
    sections = []
    for t in territoires:
        items = []
        for c in t["communes"]:
            s = slug(c)
            if c in donnees:
                n = len(donnees[c].get("seances", []))
                items.append(f'<li class="ok"><a href="commune/{s}/">{c}</a><span class="badge">{n} séance{"s" if n > 1 else ""}</span></li>')
            else:
                items.append(f'<li><a href="commune/{s}/">{c}</a><span class="badge gris">à alimenter</span></li>')
        sections.append(f"""<section class="card territoire-card">
<div class="section-heading"><div><p class="eyebrow">Intercommunalité</p><h2><a href="interco/{t['id']}/">{t['nom']}</a></h2>
<p>Un espace propre au conseil communautaire, avec ses séances et ses sujets, distinct des pages communales.</p></div>
<a class="button button-secondary" href="interco/{t['id']}/">Ouvrir l'espace</a></div>
<details class="membres"><summary>Voir les {t['nb_communes']} communes membres</summary>
<ul class="liste-communes">{''.join(items)}</ul></details>
</section>""")
    head = page_head("Annuaire du territoire", "Les collectivités", "Retrouvez chaque commune et ouvrez les espaces autonomes des deux conseils communautaires.", ["53 communes", "2 intercommunalités"], "index.html", "Accueil")
    return entete("Territoires") + f"""<main id="contenu">{head}
<div class="wrap section"><div class="article-list">{''.join(sections)}</div></div>
</main>""" + pied()


def page_commune(nom, d):
    s = slug(nom)
    seances = d.get("seances", [])
    sujets = d.get("sujets", [])
    t = next((x for x in territoires if x["id"] == d.get("epci")), None)
    epci_nom = t["nom"] if t else "Territoire"
    themes = sorted({theme for se in seances for theme in se.get("themes", [])})
    head = page_head(
        f"Commune · {epci_nom}", nom,
        f"{d.get('mode_publication', 'Publication municipale')} · Source : {d.get('source', 'à préciser')}",
        [f"{len(seances)} séance{'s' if len(seances) > 1 else ''}", f"{len(sujets)} sujet{'s' if len(sujets) > 1 else ''}", f"{nombre_pdf(s)} PDF archivé{'s' if nombre_pdf(s) > 1 else ''}"],
        "../../territoires.html", "Tous les territoires")
    note = f'<div class="notice">{d["note"]}</div>' if d.get("note") else ""
    themes_html = f'<p class="petit themes-list"><strong>Thèmes rencontrés :</strong> {", ".join(themes)}</p>' if themes else ""
    return entete(nom, "../../", nom) + f"""<main id="contenu">{head}
<div class="wrap section">{note}<div class="grid-2">
<section class="card" id="comptes-rendus"><p class="eyebrow">Archives</p><h2>Les comptes rendus</h2>
<p class="petit">Les dates sont corrigibles dans <code>data/{s}.json</code>.</p>{blocs_seances(nom, d)}</section>
<section class="card" id="sujets"><p class="eyebrow">Lecture transversale</p><h2>Les sujets, à travers le temps</h2>
{cartes_sujets(nom, d)}{themes_html}</section>
</div></div></main>""" + pied("../../")


def page_sujet(nom, d, su, pdf_cle=None):
    events = [{"kind": "delib", **e} for e in su.get("events", [])]
    for p in presse:
        if p.get("commune") == nom and p.get("sujet") == su["id"]:
            events.append({"kind": "presse", **p})
    events.sort(key=lambda e: e["date"])
    items = []
    for e in events:
        if e["kind"] == "presse":
            lien = f'<a href="{e["url"]}" target="_blank" rel="noopener">lire ↗</a>' if e.get("url") else ""
            items.append(f"""<li class="presse"><div class="carte-eve amber">
<div class="ligne1"><span class="date">{fmt(e['date'])}</span><span class="tag amber">presse · {e['source']}</span></div>
<p class="fort">{e['titre']}</p><p class="petit">{e.get('note', '')}</p><p>{lien}</p>
</div></li>""")
        else:
            org = f'<span class="tag bleu">{e["org"]}</span>' if e.get("org") else ""
            pdf = lien_pdf(nom, e["date"], "../../", pdf_cle, bool(e.get("url")))
            ext = f'<a href="{e["url"]}" target="_blank" rel="noopener">source ↗</a>' if e.get("url") else ""
            items.append(f"""<li><div class="carte-eve">
<div class="ligne1"><span class="date">{fmt(e['date'])}</span>{org}<span class="petit">{'délibération' if e.get('org') else 'séance du conseil'}</span><span class="pdf-zone">{ext} {pdf}</span></div>
<p>{e['text']}</p>
</div></li>""")
    n_delib = sum(1 for e in events if e["kind"] == "delib")
    n_pres = len(events) - n_delib
    dates = [e["date"] for e in events]
    periode = f"{dates[0][:4]} → {dates[-1][:4]}" if dates else "à alimenter"
    head = page_head(
        f"Sujet · {nom}", f"{su['emoji']} {su['titre']}", su.get("desc", ""),
        [f"{n_delib} délibération{'s' if n_delib > 1 else ''}", f"{n_pres} article{'s' if n_pres > 1 else ''}", periode],
        "index.html", f"Retour à {nom}")
    frise = '<ol class="frise">' + "".join(items) + '</ol>' if items else '<div class="notice">Aucun événement daté pour ce sujet.</div>'
    return entete(f"{su['titre']} · {nom}", "../../", nom) + f"""<main id="contenu">{head}
<div class="wrap section narrow"><section class="card"><p class="eyebrow">Frise chronologique</p><h2>Les occurrences du sujet</h2>{frise}</section>
<section class="card formulaire-presse">{bloc_presse(nom, su['id'])}</section>
</div></main>""" + pied("../../")


def page_interco(t):
    """Page autonome d'une intercommunalité, alimentée par data/<id>.json."""
    nom = t["nom"]
    d = intercos_donnees.get(t["id"], {"seances": [], "sujets": []})
    seances = d.get("seances", [])
    sujets = d.get("sujets", [])
    head = page_head(
        "Intercommunalité · conseil communautaire", nom,
        "Les délibérations communautaires sont suivies ici comme une collectivité à part entière, distincte des pages de ses communes membres.",
        [f"{t['nb_communes']} communes membres", f"{len(seances)} séance{'s' if len(seances) > 1 else ''} communautaire{'s' if len(seances) > 1 else ''}", f"{len(sujets)} sujet{'s' if len(sujets) > 1 else ''}", f"{nombre_pdf(t['id'])} PDF"],
        "../../territoires.html", "Tous les territoires")
    notice = ""
    if not seances and not sujets:
        notice = f"""<div class="notice"><strong>Espace à alimenter.</strong> Ajoutez les données propres au conseil communautaire dans <code>data/{t['id']}.json</code> et les PDF dans <code>docs/pdf/{t['id']}/</code>. <a href="../../docs/contribuer.html">Voir le guide</a>.</div>"""
    elif d.get("note"):
        notice = f'<div class="notice">{d["note"]}</div>'
    membres = "".join(
        f'<li class="{"ok" if c in donnees else ""}"><a href="../../commune/{slug(c)}/">{c}</a><span class="badge{"" if c in donnees else " gris"}">{"documentée" if c in donnees else "à alimenter"}</span></li>'
        for c in t["communes"])
    return entete(nom, "../../", nom) + f"""<main id="contenu">{head}
<div class="wrap section">{notice}<div class="grid-2">
<section class="card" id="conseil"><p class="eyebrow">Conseil communautaire</p><h2>Les comptes rendus communautaires</h2>
<p class="petit">Données propres à l'intercommunalité : <code>data/{t['id']}.json</code>.</p>{blocs_seances(nom, d, t['id'])}</section>
<section class="card" id="sujets"><p class="eyebrow">Sujets de territoire</p><h2>Les fils du conseil communautaire</h2>{cartes_sujets(nom, d)}</section>
</div>
<section class="card membres-card" id="membres"><div class="section-heading"><div><p class="eyebrow">Second niveau de lecture</p><h2>Les communes membres</h2><p>Les pages communales restent accessibles séparément.</p></div></div>
<details class="membres"><summary>Afficher les {t['nb_communes']} communes membres</summary><ul class="liste-communes">{membres}</ul></details></section>
</div></main>""" + pied("../../")


def page_commune_vide(nom, epci_id):
    t = next(x for x in territoires if x["id"] == epci_id)
    s = slug(nom)
    head = page_head(
        f"Commune · {t['nom']}", nom,
        "Cette page est prête à accueillir les comptes rendus et les sujets de la commune.",
        ["À alimenter", t["nom"]], "../../territoires.html", "Tous les territoires")
    return entete(nom, "../../", nom) + f"""<main id="contenu">{head}
<div class="wrap section"><div class="grid-2">
<section class="card"><p class="eyebrow">Archives</p><h2>Aucun compte rendu collecté</h2><p>Les séances et les sujets apparaîtront ici après ajout des données validées.</p>
<p><a class="text-link" href="../../interco/{epci_id}/">Ouvrir l'espace de {t['nom']}</a></p></section>
<section class="card"><p class="eyebrow">Pour commencer</p><h2>Alimenter cette commune</h2><ol class="steps">
<li><strong>Déposer les PDF</strong><span class="muted">Dans <code>docs/pdf/{s}/</code>.</span></li>
<li><strong>Créer les données</strong><span class="muted">Dans <code>data/{s}.json</code>, sur le modèle des communes déjà documentées.</span></li>
<li><strong>Régénérer</strong><span class="muted">Lancer <code>py outils\\generer.py</code> depuis la racine du dépôt.</span></li>
</ol><p><a class="button button-secondary" href="../../docs/contribuer.html">Lire le guide</a></p></section>
</div></div></main>""" + pied("../../")


def style_accueil():
    with open(os.path.join(RACINE, "outils", "accueil.html"), encoding="utf-8") as f:
        html = f.read()
    match = re.search(r"<style>(.*?)</style>", html, re.S)
    if not match:
        raise ValueError("Style introuvable dans outils/accueil.html")
    return match.group(1)


CSS = style_accueil() + r"""
/* Composants des pages de données, alignés sur la page d'accueil. */
.selecteur-bar{display:flex;justify-content:flex-end;padding-block:.6rem;border-top:1px solid var(--ligne)}
.selecteur{display:flex;align-items:center;gap:.6rem;max-width:100%}
.selecteur label{color:var(--encre-douce);font-size:.8rem;font-weight:700;white-space:nowrap}
.selecteur select{width:min(620px,75vw);padding:.55rem .7rem;border:1px solid var(--ligne);border-radius:8px;background:var(--blanc);color:var(--encre);font:inherit;font-size:.86rem}
.page-head .retour{margin-bottom:1.2rem;font-size:.86rem}
.page-head .eyebrow{color:var(--sarcelle);font-size:.76rem;font-weight:800;letter-spacing:.12em;text-transform:uppercase}
.page-head .intro{max-width:52rem;color:var(--encre-douce);font-size:1.05rem}
.page-head .tags{margin-bottom:0}
.section .card{min-width:0}
.section .card>h2{margin-top:0}
.narrow{max-width:880px}
.notice{margin-bottom:1.25rem}
.territoire-card .section-heading{align-items:center}
.territoire-card h2 a{color:var(--marine);text-decoration:none}
.territoire-card h2 a:hover{color:var(--sarcelle)}
.membres{margin-top:1rem}
.membres summary{cursor:pointer;color:var(--marine);font-weight:750}
.membres[open] summary{margin-bottom:1rem;color:var(--sarcelle)}
.membres-card{margin-top:1.25rem}
.liste-communes{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:.55rem;margin:0;padding:0;list-style:none}
.liste-communes li{display:flex;align-items:center;justify-content:space-between;gap:.5rem;padding:.55rem .7rem;border:1px solid var(--ligne);border-radius:8px;background:var(--blanc);font-size:.86rem}
.liste-communes li.ok{border-left:4px solid var(--sarcelle)}
.liste-communes a{color:var(--marine);font-weight:650;text-decoration:none}
.liste-communes a:hover{color:var(--sarcelle);text-decoration:underline}
.badge{display:inline-block;flex:0 0 auto;padding:.15rem .5rem;border-radius:999px;background:var(--sarcelle-pale);color:#176561;font-size:.68rem;font-weight:750;white-space:nowrap}
.badge.gris{background:#eef0f1;color:var(--encre-douce)}
.seances{margin:0;padding:0;list-style:none}
.seances li{margin-bottom:.55rem;padding:.75rem .85rem;border:1px solid var(--ligne);border-radius:9px;background:#fbfcfa}
.seances .date{color:var(--marine);font-size:.9rem;font-weight:800}
.pdf{float:right;margin-left:.5rem;color:var(--sarcelle);font-size:.74rem;font-weight:750;text-decoration:none}
.pdf-absent{float:right;margin-left:.5rem;color:#8a969d;font-size:.72rem}
.themes{clear:both;padding-top:.45rem}
.etiquette{display:inline-block;margin:0 .25rem .25rem 0;padding:.12rem .45rem;border-radius:5px;background:var(--sarcelle-pale);color:#176561;font-size:.68rem}
.themes-list{margin-top:1rem;overflow-wrap:anywhere}
.liste-sujets{margin:0;padding:0;list-style:none}
.carte-sujet{display:block;margin-bottom:.75rem;padding:1rem;border:1px solid var(--ligne);border-top:4px solid var(--sarcelle);border-radius:10px;background:var(--blanc);color:inherit;text-decoration:none;box-shadow:0 4px 14px rgba(23,50,77,.04)}
.carte-sujet:hover{border-color:var(--sarcelle);box-shadow:var(--ombre);color:inherit}
.carte-sujet.interco{border-top-color:var(--or)}
.carte-sujet p{margin:.55rem 0 0;color:var(--encre-douce);font-size:.88rem}
.ligne1{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem}
.ligne1 .titre{color:var(--marine);font-weight:800}
.ligne1 .badge{margin-left:auto}
.emoji{font-size:1.15rem}
.frise{margin:1rem 0 0;padding:0 0 0 1.5rem;border-left:2px solid var(--sarcelle);list-style:none}
.frise li{position:relative;margin:0 0 1rem 1rem}
.frise li::before{position:absolute;top:1.25rem;left:-2.05rem;width:.75rem;height:.75rem;border:3px solid var(--papier);border-radius:50%;background:var(--sarcelle);content:""}
.frise li.presse::before{background:var(--or)}
.carte-eve{padding:1rem 1.1rem;border:1px solid var(--ligne);border-radius:10px;background:var(--blanc)}
.carte-eve.amber{border-color:#ead7a7;background:var(--or-pale)}
.carte-eve .date{color:var(--marine);font-size:.82rem;font-weight:800}
.carte-eve p{margin:.55rem 0 0}
.pdf-zone{margin-left:auto;font-size:.75rem}
.tag{display:inline-block;padding:.15rem .45rem;border-radius:5px;font-size:.66rem;font-weight:750;text-transform:uppercase;letter-spacing:.04em}
.tag.amber{background:var(--or-pale);color:#6b4a0d}
.tag.bleu{background:var(--sarcelle-pale);color:#176561}
.fort{font-weight:750}
.formulaire-presse{margin-top:1.25rem}
.formulaire{display:flex;flex-wrap:wrap;gap:.6rem;align-items:center;margin-top:1rem;padding:1rem;border:1px solid var(--ligne);border-radius:10px;background:#fbfcfa}
.formulaire input{flex:1;min-width:150px;padding:.6rem .7rem;border:1px solid var(--ligne);border-radius:8px;background:var(--blanc);color:var(--encre);font:inherit;font-size:.86rem}
.btn{display:inline-block;padding:.6rem .9rem;border:1px solid var(--marine);border-radius:8px;background:var(--marine);color:var(--blanc);cursor:pointer;font:inherit;font-size:.85rem;font-weight:750;text-decoration:none}
.btn:hover{border-color:var(--sarcelle);background:var(--sarcelle);color:var(--blanc)}
#p-sortie{display:block;width:100%;min-height:70px;margin-top:.7rem;padding:.7rem;border:1px solid var(--ligne);border-radius:8px;background:var(--blanc);color:var(--encre);font-family:ui-monospace,monospace;font-size:.78rem}
code{padding:.1rem .3rem;border-radius:4px;background:#eef1f2;color:var(--marine);font-size:.86em;overflow-wrap:anywhere}
pre{max-width:100%;overflow:auto;padding:1rem;border-radius:9px;background:var(--marine);color:var(--blanc)}
pre code{background:transparent;color:inherit}
.petit{color:var(--encre-douce);font-size:.8rem}
.intro{color:var(--encre-douce)}
@media(max-width:900px){.grid-2{grid-template-columns:1fr}.selecteur-bar{justify-content:flex-start}.territoire-card .section-heading{align-items:flex-start;flex-direction:column}}
@media(max-width:600px){.selecteur{align-items:stretch;flex-direction:column;width:100%}.selecteur select{width:100%}.ligne1 .badge,.pdf-zone{margin-left:0}.pdf,.pdf-absent{float:none;display:inline-block;margin:.35rem 0 0}.frise{margin-left:.4rem;padding-left:.8rem}.frise li{margin-left:.8rem}}
"""


def page_contribuer():
    head = page_head("Guide pratique", "Comment ajouter un compte rendu ?", "Ajouter un document, valider ses données, puis régénérer le site. Les PDF déjà déposés sont préservés.", ["4 étapes", "Données versionnées"], "../index.html", "Accueil")
    return entete("Contribuer", "../") + f"""<main id="contenu">{head}
<div class="wrap section narrow"><div class="article-list">
<section class="card"><p class="eyebrow">Le cycle de publication</p><h2>Les 4 étapes</h2><ol class="steps">
<li><strong>Déposer le PDF</strong><span class="muted">Dans <code>docs/pdf/&lt;collectivité&gt;/AAAA-MM-JJ.pdf</code>. Pour plusieurs fichiers à la même date, utilisez les suffixes <code>a</code> et <code>b</code>.</span></li>
<li><strong>Extraire et étiqueter</strong><span class="muted">Relevez la date, le numéro et les sujets dans le lexique existant. Signalez tout sujet nouveau au lieu de créer un doublon.</span></li>
<li><strong>Valider</strong><span class="muted">Corrigez le fichier <code>data/&lt;collectivité&gt;.json</code>. Les dates relues par un humain priment sur la proposition automatique.</span></li>
<li><strong>Régénérer</strong><span class="muted">Lancez <code>py outils\\generer.py</code> depuis la racine du dépôt. Les pages sont reconstruites et les PDF conservés.</span></li>
</ol></section>
<section class="card"><p class="eyebrow">Format des données</p><h2>Une séance et ses sujets</h2><pre>{{
  "date": "2025-06-10",
  "themes": ["Budget", "École"]
}}</pre><p>Une séance peut aussi porter une <code>url</code> source. Un sujet possède une clé stable, un titre, une description et des événements datés, chacun avec sa propre URL facultative.</p></section>
<section class="card"><p class="eyebrow">Entités à part entière</p><h2>Alimenter une intercommunalité</h2><p>Les deux conseils communautaires ont leurs propres fichiers <code>data/ccbd.json</code> et <code>data/lysed.json</code>, leurs pages, leurs sujets et leurs dossiers PDF. Leurs communes membres restent dans des pages séparées.</p><p>Pour la presse, ajoutez une ligne dans <code>data/presse.json</code> avec le nom exact de la collectivité et la clé du sujet.</p></section>
<section class="card"><p class="eyebrow">Règles de contenu</p><h2>Sources et validation</h2><ul><li>Chaque délibération renvoie à un PDF archivé ou à sa source officielle.</li><li>Les montants, votes et dates incertains restent signalés comme à vérifier.</li><li>La page d'accueil et ses rails sont versionnés dans <code>outils/accueil.html</code> ; les pages de collectivités sont générées depuis les JSON.</li></ul></section>
</div></div></main>""" + pied("../")


DOCS = page_contribuer()


README = """# conjuguer

Lire les conseils municipaux **en travers du temps** : chaque collectivité publie ses comptes rendus
séance par séance ; ce site propose l'autre lecture, par sujet, à travers le temps.

## Périmètre
- CC Les Balcons du Dauphiné (47 communes)
- CC Lyon Saint-Exupéry en Dauphiné / LYSED (6 communes)
- + les 2 conseils communautaires

## Structure du dépôt
```
data/                ← les données (la source de vérité)
  territoires.json   liste des intercos et communes
  optevoz.json       1 commune = 1 fichier (séances + sujets)
  morestel.json
  ccbd.json        données propres au conseil communautaire CCBD
  lysed.json       données propres au conseil communautaire LYSED
  presse.json        articles de presse rattachés aux sujets
  config.json        "repo": "utilisateur/depot" (active le bouton d'édition GitHub)
outils/
  generer.py         le générateur (python3, aucune dépendance)
  accueil.html       gabarit de l'accueil et source des styles communs
docs/                ← site généré ET publié par GitHub Pages (ne pas éditer à la main)
  index.html         accueil à rails, généré depuis outils/accueil.html
  territoires.html   annuaire de toutes les collectivités
  docs/pdf/<commune>/   les PDF archivés (préservés par la régénération)
```

## Déployer sur GitHub Pages
1. Créez un dépôt et poussez ce contenu (interface web ou GitHub Desktop).
2. Settings → Pages → Source : branche `main`, dossier `/docs`.
3. Le site est servi sur `https://<user>.github.io/<repo>/`.
4. Renseignez `data/config.json` (`"repo": "utilisateur/depot"`) pour activer le bouton
   « Coller dans presse.json sur GitHub », puis régénérez.

## Ajouter un compte rendu (le cycle en 4 temps)
1. **Dépôt du PDF** (manuel) : `docs/pdf/<commune>/AAAA-MM-JJ.pdf`
   (plusieurs PDF pour une même date : `AAAA-MM-JJ a.pdf` / `… b.pdf`).
2. **Extraction & étiquetage** (assisté par IA) : date, numéro, sujets pris dans le lexique existant.
3. **Validation** (humaine) : corrigez `data/<commune>.json` si besoin.
4. **Régénération** (automatique) : `python3 outils/generer.py` → tout le site se reconstruit.
   Les pages ne s'éditent jamais à la main ; les PDF déjà déposés ne sont jamais effacés.

Voir `docs/docs/contribuer.html` pour le détail (format de fichier, lexique de sujets, presse).

## Ajouter un article de presse
Chaque page sujet embarque un formulaire qui génère la ligne JSON prête à coller dans
`data/presse.json` ; le bouton GitHub (si `config.json` renseigné) ouvre l'édition dans le navigateur.
L'article se range automatiquement dans la frise du sujet, à sa date.

## Intégrer une nouvelle commune
Chaque commune du territoire a déjà sa page (statut « à alimenter »). Créez `data/<commune>.json`
sur le modèle d'`optevoz.json` (comptes rendus intégraux) ou `morestel.json` (délibérations
individuelles), puis régénérez : la page se remplit seule.

## Alimenter une intercommunalité
Les intercommunalités sont des collectivités à part entière. Leurs séances, sujets et événements
sont saisis dans `data/ccbd.json` ou `data/lysed.json`, et leurs PDF dans `docs/pdf/ccbd/` ou
`docs/pdf/lysed/`. La liste des communes membres reste accessible dans un second niveau de page.

## Stockage
- **Site** (HTML + JSON) : quelques centaines de Ko.
- **PDF** : les PDF d'Optevoz (48 Mo, 51 fichiers 2018-2025) sont archivés dans `docs/pdf/optevoz/`
  et servis par le site. Limite GitHub Pages : 1 Go publiés, 100 Go/mois de bande passante —
  de la marge pour d'autres communes ; au-delà, on passe au lien vers la source officielle
  (modèle appliqué à Morestel, dont chaque délibération renvoie à mairie.morestel.fr ou Pappers).

## Données actuelles
- Optevoz : 50 séances (2018-2025), 11 sujets, 51 PDF archivés (dont deux pour le conseil du
  06/10/2020). Contenu issu des résumés d'indexation, à consolider par lecture du texte intégral.
- Morestel : 6 conseils (2019-2025) + 2 délibérations du conseil communautaire (2022, 2026),
  dont la centrale photovoltaïque sur l'ancienne carrière. Sources : mairie.morestel.fr,
  balconsdudauphine.fr, Pappers.
- Presse : 4 articles de démonstration montrant le classement automatique par date.
"""

def main():
    pdf_rep = os.path.join(SITE, "pdf")
    if os.path.exists(SITE):
        # régénérer sans jamais toucher aux PDF archivés
        for item in os.listdir(SITE):
            if item != "pdf":
                shutil.rmtree(os.path.join(SITE, item)) if os.path.isdir(os.path.join(SITE, item)) else os.remove(os.path.join(SITE, item))
    else:
        os.makedirs(SITE)
    os.makedirs(pdf_rep, exist_ok=True)
    shutil.copytree(DATA, os.path.join(SITE, "data"))

    with open(os.path.join(SITE, "style.css"), "w", encoding="utf-8") as f:
        f.write(CSS)
    with open(os.path.join(SITE, "index.html"), "w", encoding="utf-8") as f:
        f.write(page_accueil())
    with open(os.path.join(SITE, "territoires.html"), "w", encoding="utf-8") as f:
        f.write(page_territoires())
    for t in territoires:
        rep = os.path.join(SITE, "interco", t["id"])
        os.makedirs(rep, exist_ok=True)
        with open(os.path.join(rep, "index.html"), "w", encoding="utf-8") as f:
            f.write(page_interco(t))
        d_interco = intercos_donnees.get(t["id"])
        if d_interco:
            for su in d_interco.get("sujets", []):
                with open(os.path.join(rep, f"sujet-{su['id']}.html"), "w", encoding="utf-8") as f:
                    f.write(page_sujet(t["nom"], d_interco, su, t["id"]))
    os.makedirs(os.path.join(SITE, "docs"), exist_ok=True)
    with open(os.path.join(SITE, "docs", "contribuer.html"), "w", encoding="utf-8") as f:
        f.write(DOCS)

    # éditeur JSON (copié depuis outils/, liste des collectivités injectée)
    toutes = [c for t in territoires for c in t["communes"]] + [t["nom"] for t in territoires]
    ed = open(os.path.join(RACINE, "outils", "editeur.html"), encoding="utf-8").read()
    ed = ed.replace("%%COMMUNES%%", "".join(f'<option value="{c}">' for c in toutes))
    ed = ed.replace("%%COMMUNES_JS%%", ",".join(json.dumps(c, ensure_ascii=False) for c in toutes))
    with open(os.path.join(SITE, "editeur.html"), "w", encoding="utf-8") as f:
        f.write(ed)
    with open(os.path.join(RACINE, "README.md"), "w", encoding="utf-8") as f:
        f.write(README)

    stats = {"communes": 0, "pages": 0}
    for t in territoires:
        for c in t["communes"]:
            rep = os.path.join(SITE, "commune", slug(c))
            os.makedirs(rep, exist_ok=True)
            if c in donnees:
                with open(os.path.join(rep, "index.html"), "w", encoding="utf-8") as f:
                    f.write(page_commune(c, donnees[c]))
                for su in donnees[c]["sujets"]:
                    with open(os.path.join(rep, f"sujet-{su['id']}.html"), "w", encoding="utf-8") as f:
                        f.write(page_sujet(c, donnees[c], su))
                stats["communes"] += 1
            else:
                with open(os.path.join(rep, "index.html"), "w", encoding="utf-8") as f:
                    f.write(page_commune_vide(c, t["id"]))
            stats["pages"] += 1
    n_pdf = sum(len(files) for d_ in PDFS.values() for files in d_.values())
    tous_sujets = list(donnees.values()) + list(intercos_donnees.values())
    print(f"Site généré : {stats['pages']} communes ({stats['communes']} alimentées), "
          f"{len(territoires)} intercommunalités ({sum(1 for d in intercos_donnees.values() if d.get('seances') or d.get('sujets'))} avec contenu), "
          f"{sum(len(d.get('sujets', [])) for d in tous_sujets)} sujets, "
          f"{sum(len(d.get('seances', [])) for d in tous_sujets)} séances, {len(presse)} articles de presse, "
          f"{n_pdf} PDF archivés.")

if __name__ == "__main__":
    main()
