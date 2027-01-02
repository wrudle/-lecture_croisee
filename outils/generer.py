#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Génère le site statique depuis les JSON unifiés des collectivités.

Usage : py outils/generer.py depuis la racine du dépôt.
Chaque data/<collectivité>.json contient ses métadonnées, ses sujets et ses
documents. Les fichiers dans docs/pdf et docs/presse sont toujours préservés.
"""
import json
import os
import re
import shutil
import unicodedata
from collections import defaultdict
from urllib.parse import quote

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(RACINE, "data")
SITE = os.path.join(RACINE, "docs")
OUTILS = os.path.join(RACINE, "outils")
OFFICIEL = "comptes_rendus_officiels"
AUTRE = "presse_et_autres_sources"
CATEGORIES = {OFFICIEL, AUTRE}
NATURES = {
    "pdf": "PDF",
    "page_web": "Page web",
    "article_presse": "Article de presse",
    "interview_audio": "Interview audio",
    "image": "Image",
    "video": "Vidéo",
    "autre": "Autre",
}


def slug(txt):
    t = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t


def fmt(d):
    y, m, j = d.split("-")
    return f"{j}/{m}/{y}"


def pluriel(n, singulier, pluriel_=None):
    return singulier if n <= 1 else (pluriel_ or singulier + "s")


def charger(nom):
    with open(os.path.join(DATA, nom + ".json"), encoding="utf-8") as f:
        return json.load(f)


def lire_text(nom):
    with open(os.path.join(OUTILS, nom), encoding="utf-8") as f:
        return f.read()


def est_officiel(doc):
    return doc.get("categorie") == OFFICIEL


def seances_de(d):
    return [
        doc for doc in d.get("documents", [])
        if est_officiel(doc) and doc.get("afficher_dans_seances", True)
    ]


def occurrences_pour_sujet(d, sujet_id):
    trouvees = []
    for doc in d.get("documents", []):
        for occ in doc.get("occurrences", []):
            if occ.get("sujet") == sujet_id:
                trouvees.append((doc, occ))
    return trouvees


def date_occurrence(doc):
    return doc.get("date_evenement") or doc.get("date", "")


def valider_collection(nom, d):
    if d.get("version") != 2 or not isinstance(d.get("documents"), list) or not isinstance(d.get("sujets"), list):
        raise ValueError(f"{nom} : modèle unifié version 2 attendu (sujets + documents).")
    ids = {sujet.get("id") for sujet in d["sujets"]}
    ids_documents = set()
    for doc in d["documents"]:
        if doc.get("categorie") not in CATEGORIES:
            raise ValueError(f"{nom} : catégorie inconnue pour {doc.get('id', '?')}.")
        if not re.match(r"^\d{4}-\d{2}-\d{2}$", doc.get("date", "")):
            raise ValueError(f"{nom} : date invalide pour {doc.get('id', '?')}.")
        if doc.get("id") in ids_documents:
            raise ValueError(f"{nom} : identifiant de document dupliqué {doc.get('id')}.")
        ids_documents.add(doc.get("id"))
        for occ in doc.get("occurrences", []):
            if occ.get("sujet") not in ids:
                raise ValueError(
                    f"{nom} : sujet inconnu « {occ.get('sujet')} » dans {doc.get('id', '?')}."
                )


territoires = charger("territoires")["territoires"]
try:
    config = charger("config")
except FileNotFoundError:
    config = {"repo": ""}
REPO = config.get("repo", "")

# Collectivités documentées.
donnees = {}
for t in territoires:
    for c in t["communes"]:
        p = os.path.join(DATA, slug(c) + ".json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                donnees[c] = json.load(f)
            valider_collection(c, donnees[c])

intercos_donnees = {}
for t in territoires:
    p = os.path.join(DATA, t["id"] + ".json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            intercos_donnees[t["id"]] = json.load(f)
        valider_collection(t["nom"], intercos_donnees[t["id"]])

CLES = [slug(c) for t in territoires for c in t["communes"]] + [t["id"] for t in territoires]


def fichiers_dossier(dossier, cle):
    """Fichiers locaux indexés par leur date initiale AAAA-MM-JJ."""
    rep = os.path.join(SITE, dossier, cle)
    out = defaultdict(list)
    if os.path.isdir(rep):
        for nom in sorted(os.listdir(rep)):
            chemin = os.path.join(rep, nom)
            if not os.path.isfile(chemin) or nom.startswith(".") or nom == "LISEZ-MOI.txt":
                continue
            m = re.match(r"(\d{4}-\d{2}-\d{2})", nom)
            if m:
                out[m.group(1)].append(nom)
    return out


PDFS = {cle: fichiers_dossier("pdf", cle) for cle in CLES}
AUTRES_FICHIERS = {cle: fichiers_dossier("presse", cle) for cle in CLES}


def nombre_fichiers(index):
    return sum(len(fichiers) for dates in index.values() for fichiers in dates.values())


# ---- gabarits communs ----

def select_collectivites(chemin, courante):
    groupes = []
    intercos_opt = []
    for t in territoires:
        sel_i = " selected" if t["nom"] == courante else ""
        intercos_opt.append(
            f'<option value="{chemin}interco/{t["id"]}/"{sel_i}>'
            f'{t["nom"]} · conseil communautaire</option>'
        )
    groupes.append('<optgroup label="Intercommunalités">' + " ".join(intercos_opt) + "</optgroup>")
    for t in territoires:
        options = []
        for c in t["communes"]:
            sel = " selected" if c == courante else ""
            options.append(f'<option value="{chemin}commune/{slug(c)}/"{sel}>{c}</option>')
        groupes.append(
            f'<optgroup label="{t["nom"]} ({t["nb_communes"]} communes)">{" ".join(options)}</optgroup>'
        )
    return (
        '<div class="selecteur"><label for="sel">Collectivité :</label>\n'
        '<select id="sel" onchange="if(this.value)location.href=this.value">\n'
        + "\n".join(groupes) + "\n</select></div>"
    )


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
<a href="{chemin}contribuer.html">Contribuer</a>
</nav>
</div>
<div class="wrap selecteur-bar">{select_collectivites(chemin, courante)}</div>
</header>"""


def pied(chemin=""):
    return f"""<footer class="site-footer">
<div class="wrap footer-grid">
<div><h2>conjuguer</h2><p>Lire les conseils municipaux et communautaires du Nord-Isère par sujet, à travers le temps.</p></div>
<div><h2>Collectivités</h2><p>53 communes et 2 intercommunalités, chacune avec son propre espace de publication.</p></div>
<div><h2>Ressources</h2><p><a href="{chemin}contribuer.html">Contribuer</a><br><a href="{chemin}contribuer.html#editeur">Formulaire unique</a></p></div>
</div>
<div class="wrap footer-bottom"><span>Site statique, données versionnées dans le dépôt Git.</span><span>Pas de note, pas de classement des communes.</span></div>
</footer>
</body></html>"""


def liens_fichiers(doc, cle, chemin, url_occurrence=None):
    """Construit les liens locaux et en ligne d'un document unifié."""
    officiel = est_officiel(doc)
    dossier = "pdf" if officiel else "presse"
    index = PDFS if officiel else AUTRES_FICHIERS
    fichiers = doc.get("fichiers") or index.get(cle, {}).get(doc.get("date", ""), [])
    if isinstance(fichiers, str):
        fichiers = [fichiers]
    out = []
    total = len(fichiers)
    for i, nom in enumerate(fichiers, 1):
        ext = nom.rsplit(".", 1)[-1].lower() if "." in nom else ""
        etiquette = {
            "pdf": "PDF", "jpg": "Image", "jpeg": "Image", "png": "Image",
            "mp3": "Audio", "wav": "Audio", "ogg": "Audio", "mp4": "Vidéo",
        }.get(ext, ext.upper() or "Fichier")
        if total > 1:
            # Conserver la détection insensible à la casse des suffixes a/b.
            if "a.pdf" in nom.lower():
                etiquette += " a"
            elif "b.pdf" in nom.lower():
                etiquette += " b"
            else:
                etiquette += f" {i}"
        href = f"{chemin}{dossier}/{cle}/{quote(nom)}"
        out.append(
            f'<a class="pdf" href="{href}" target="_blank" rel="noopener" '
            f'title="{nom}">{etiquette} ↗</a>'
        )
    url = url_occurrence or doc.get("url", "")
    if url:
        label = "source ↗" if officiel else "lire en ligne ↗"
        out.append(f'<a class="pdf" href="{url}" target="_blank" rel="noopener">{label}</a>')
    if not out:
        texte = "PDF à venir" if officiel else "Source à venir"
        return f'<span class="pdf-absent">{texte}</span>'
    return " ".join(out)


def page_head(eyebrow, titre, intro, tags, retour_href, retour_label):
    tags_html = "".join(f"<li>{tag}</li>" for tag in tags)
    return f"""<section class="page-head"><div class="wrap">
<p class="retour"><a href="{retour_href}">← {retour_label}</a></p>
<p class="eyebrow">{eyebrow}</p>
<h1>{titre}</h1>
<p class="intro">{intro}</p>
<ul class="tags">{tags_html}</ul>
</div></section>"""


def bloc_contribution():
    return """<section class="card formulaire-presse"><p class="eyebrow">Formulaire unique</p>
<h2>Ajouter un document ou créer un sujet</h2>
<p class="petit">Le formulaire Contribuer enregistre les comptes rendus officiels, les articles,
les interviews, les images et les autres sources dans le même fichier de collectivité.</p>
<p><a class="btn" href="../../contribuer.html#editeur">Ouvrir le formulaire unique</a></p></section>"""


# ---- pages ----

def page_accueil():
    return lire_text("accueil.html")


def page_territoires():
    sections = []
    for t in territoires:
        items = []
        for c in t["communes"]:
            s = slug(c)
            if c in donnees:
                n = len(seances_de(donnees[c]))
                items.append(
                    f'<li class="ok"><a href="commune/{s}/">{c}</a>'
                    f'<span class="badge">{n} {pluriel(n, "compte rendu")}</span></li>'
                )
            else:
                items.append(f'<li><a href="commune/{s}/">{c}</a><span class="badge gris">à alimenter</span></li>')
        sections.append(f"""<section class="card territoire-card">
<div class="section-heading"><div><p class="eyebrow">Intercommunalité</p><h2><a href="interco/{t['id']}/">{t['nom']}</a></h2>
<p>Un espace propre au conseil communautaire, avec ses séances et ses sujets, distinct des pages de ses communes membres.</p></div>
<a class="button button-secondary" href="interco/{t['id']}/">Ouvrir l'espace</a></div>
<details class="membres"><summary>Voir les {t['nb_communes']} communes membres</summary>
<ul class="liste-communes">{''.join(items)}</ul></details>
</section>""")
    head = page_head(
        "Annuaire du territoire", "Les collectivités",
        "Retrouvez chaque commune et ouvrez les espaces autonomes des deux conseils communautaires.",
        ["53 communes", "2 intercommunalités"], "index.html", "Accueil"
    )
    return entete("Territoires") + f"""<main id="contenu">{head}
<div class="wrap section"><div class="article-list">{''.join(sections)}</div></div>
</main>""" + pied()


def blocs_seances(nom, d, pdf_cle=None):
    cle = pdf_cle or slug(nom)
    documents = sorted(seances_de(d), key=lambda doc: doc["date"], reverse=True)
    if not documents:
        return '<div class="notice">Aucun compte rendu officiel collecté pour le moment.</div>'
    par_annee = defaultdict(list)
    for doc in documents:
        par_annee[doc["date"][:4]].append(doc)
    blocs = []
    for annee, liste in sorted(par_annee.items(), reverse=True):
        lignes = []
        for doc in liste:
            themes = " ".join(f'<span class="etiquette">{t}</span>' for t in doc.get("themes", []))
            liens = liens_fichiers(doc, cle, "../../")
            titre = doc.get("titre") or f"Séance du {fmt(doc['date'])}"
            note = f'<p class="petit">{doc["note"]}</p>' if doc.get("note") else ""
            lignes.append(
                f'<li><span class="date">{fmt(doc["date"])}</span>'
                f'<div class="pdf-zone">{liens}</div>'
                f'<p class="fort titre-seance">{titre}</p>{note}'
                f'<div class="themes">{themes}</div></li>'
            )
        blocs.append(
            f"<h3>{annee} · {len(liste)} {pluriel(len(liste), 'compte rendu')}</h3>"
            f"<ul class='seances'>{''.join(lignes)}</ul>"
        )
    return "".join(blocs)


def bloc_autres_sources(nom, d, pdf_cle=None):
    """Présente les sources non officielles directement sur la page de l'entité."""
    cle = pdf_cle or slug(nom)
    documents = sorted(
        (doc for doc in d.get("documents", []) if not est_officiel(doc)),
        key=lambda doc: (date_occurrence(doc), doc.get("date", "")),
        reverse=True,
    )
    if not documents:
        return ""
    sujets_par_id = {su["id"]: su for su in d.get("sujets", [])}
    lignes = []
    for doc in documents:
        nature = NATURES.get(doc.get("nature"), NATURES["autre"])
        source = doc.get("source") or ""
        meta = " · ".join(part for part in (nature, source) if part)
        date_affichee = date_occurrence(doc)
        if doc.get("date_evenement") and doc["date_evenement"] != doc.get("date"):
            meta += f' · document du {fmt(doc["date"])}'
        titre = doc.get("titre") or "Document sans titre"
        note = f'<p class="petit">{doc["note"]}</p>' if doc.get("note") else ""
        textes = []
        etiquettes = []
        urls = [doc["url"]] if doc.get("url") else []
        vus = set()
        for occ in doc.get("occurrences", []):
            texte = str(occ.get("texte") or "").strip()
            if texte and texte not in textes:
                textes.append(texte)
            url = occ.get("url") or ""
            if url and url not in urls:
                urls.append(url)
            sujet_id = occ.get("sujet")
            su = sujets_par_id.get(sujet_id)
            if not su or sujet_id in vus:
                continue
            vus.add(sujet_id)
            emoji = su.get("emoji", "")
            label = f"{emoji} {su['titre']}" if emoji else su["titre"]
            etiquettes.append(f'<a class="etiquette" href="sujet-{sujet_id}.html">{label}</a>')
        liens = liens_fichiers(doc, cle, "../../", urls[0] if urls else "")
        for url in urls[1:]:
            liens += f' <a class="pdf" href="{url}" target="_blank" rel="noopener">lire en ligne ↗</a>'
        textes_html = "".join(f'<p class="petit">{texte}</p>' for texte in textes)
        themes_html = f'<div class="themes">{"".join(etiquettes)}</div>' if etiquettes else ""
        lignes.append(
            f'<li><span class="date">{fmt(date_affichee)}</span>'
            f'<div class="pdf-zone">{liens}</div>'
            f'<p class="fort titre-seance">{titre}</p>'
            f'<p class="petit source-meta">{meta}</p>'
            f'{textes_html}{note}{themes_html}</li>'
        )
    return f"""<section class="card autres-sources-card" id="autres-sources">
<p class="eyebrow">Presse et autres sources</p><h2>Les autres sources d'information</h2>
<p class="petit">Articles, interviews, images, vidéos et documents complémentaires, avec leurs rattachements aux sujets.</p>
<ul class="seances liste-autres-sources">{"".join(lignes)}</ul></section>"""


def cartes_sujets(nom, d):
    sujets = []
    for su in d.get("sujets", []):
        emoji = su.get("emoji", "")
        emoji_html = f'<span class="emoji">{emoji}</span>' if emoji else ""
        occurrences = occurrences_pour_sujet(d, su["id"])
        n_off = sum(1 for doc, _ in occurrences if est_officiel(doc))
        n_autre = len(occurrences) - n_off
        interco = " interco" if any(occ.get("org") for _, occ in occurrences) else ""
        badge = (
            f'{n_off} {pluriel(n_off, "compte rendu")} · '
            f'{n_autre} {pluriel(n_autre, "autre source")}'
        )
        sujets.append(f"""<li>
<a class="carte-sujet{interco}" href="sujet-{su['id']}.html">
<div class="ligne1">{emoji_html}<span class="titre">{su['titre']}</span>
<span class="badge">{badge}</span></div>
<p>{su.get('desc', '')}</p>
</a></li>""")
    if not sujets:
        return '<div class="notice">Aucun sujet collecté pour le moment.</div>'
    return '<ul class="liste-sujets">' + "".join(sujets) + "</ul>"


def page_commune(nom, d):
    s = slug(nom)
    documents = d.get("documents", [])
    seances = seances_de(d)
    sujets = d.get("sujets", [])
    n_autres = sum(1 for doc in documents if not est_officiel(doc))
    t = next((x for x in territoires if x["id"] == d.get("epci")), None)
    epci_nom = t["nom"] if t else "Territoire"
    themes = sorted({theme for doc in seances for theme in doc.get("themes", [])})
    n_pdf = nombre_fichiers({s: PDFS.get(s, {})})
    head = page_head(
        f"Commune · {epci_nom}", nom,
        f"{d.get('mode_publication', 'Publication municipale')} · Source : {d.get('source', 'à préciser')}",
        [
            f"{len(seances)} {pluriel(len(seances), 'compte rendu officiel')}",
            f"{n_autres} {pluriel(n_autres, 'autre source')}",
            f"{len(sujets)} {pluriel(len(sujets), 'sujet')}",
            f"{n_pdf} PDF archivé{'s' if n_pdf > 1 else ''}",
        ],
        "../../territoires.html", "Tous les territoires"
    )
    note = f'<div class="notice">{d["note"]}</div>' if d.get("note") else ""
    themes_html = f'<p class="petit themes-list"><strong>Thèmes rencontrés :</strong> {", ".join(themes)}</p>' if themes else ""
    return entete(nom, "../../", nom) + f"""<main id="contenu">{head}
<div class="wrap section">{note}<div class="grid-2">
<section class="card" id="comptes-rendus"><p class="eyebrow">Archives officielles</p><h2>Les comptes rendus</h2>
<p class="petit">Les dates et les rattachements sont modifiables dans <code>data/{s}.json</code> via le formulaire unique.</p>{blocs_seances(nom, d)}</section>
<section class="card" id="sujets"><p class="eyebrow">Lecture transversale</p><h2>Les sujets, à travers le temps</h2>
{cartes_sujets(nom, d)}{themes_html}</section>
</div>{bloc_autres_sources(nom, d)}</div></main>""" + pied("../../")


def page_sujet(nom, d, su, pdf_cle=None):
    cle = pdf_cle or slug(nom)
    emoji = su.get("emoji", "")
    titre_complet = f"{emoji} {su['titre']}" if emoji else su["titre"]
    occurrences = occurrences_pour_sujet(d, su["id"])
    occurrences.sort(key=lambda couple: (date_occurrence(couple[0]), couple[0].get("date", "")))
    items = []
    for doc, occ in occurrences:
        officiel = est_officiel(doc)
        date_affichee = date_occurrence(doc)
        nature = NATURES.get(doc.get("nature"), NATURES["autre"])
        liens = liens_fichiers(doc, cle, "../../", occ.get("url"))
        precision_date = ""
        if doc.get("date_evenement") and doc["date_evenement"] != doc.get("date"):
            precision_date = f'<span class="petit"> · document du {fmt(doc["date"])}</span>'
        if officiel:
            org = f'<span class="tag bleu">{occ["org"]}</span>' if occ.get("org") else ""
            texte = occ.get("texte") or doc.get("titre", "")
            note = f'<p class="petit">{doc["note"]}</p>' if doc.get("note") else ""
            items.append(f"""<li><div class="carte-eve">
<div class="ligne1"><span class="date">{fmt(date_affichee)}</span>{org}<span class="tag bleu">compte rendu officiel · {nature}</span>{precision_date}<span class="pdf-zone">{liens}</span></div>
<p>{texte}</p>{note}
</div></li>""")
        else:
            source = f' · {doc["source"]}' if doc.get("source") else ""
            texte = f'<p class="petit">{occ["texte"]}</p>' if occ.get("texte") else ""
            note = f'<p class="petit">{doc["note"]}</p>' if doc.get("note") else ""
            items.append(f"""<li class="presse"><div class="carte-eve amber">
<div class="ligne1"><span class="date">{fmt(date_affichee)}</span><span class="tag amber">presse et autres sources · {nature}{source}</span>{precision_date}</div>
<p class="fort">{doc.get('titre', '')}</p>{texte}{note}<p>{liens}</p>
</div></li>""")
    n_off = sum(1 for doc, _ in occurrences if est_officiel(doc))
    n_autre = len(occurrences) - n_off
    dates = [date_occurrence(doc) for doc, _ in occurrences]
    periode = f"{dates[0][:4]} → {dates[-1][:4]}" if dates else "à alimenter"
    head = page_head(
        f"Sujet · {nom}", titre_complet, su.get("desc", ""),
        [
            f"{n_off} {pluriel(n_off, 'compte rendu')}",
            f"{n_autre} {pluriel(n_autre, 'autre source')}",
            periode,
        ],
        "index.html", f"Retour à {nom}"
    )
    frise = '<ol class="frise">' + "".join(items) + "</ol>" if items else '<div class="notice">Aucun événement daté pour ce sujet.</div>'
    return entete(f"{su['titre']} · {nom}", "../../", nom) + f"""<main id="contenu">{head}
<div class="wrap section narrow"><section class="card"><p class="eyebrow">Frise chronologique</p><h2>Les occurrences du sujet</h2>{frise}</section>
{bloc_contribution()}
</div></main>""" + pied("../../")


def page_interco(t):
    nom = t["nom"]
    d = intercos_donnees.get(t["id"], {"version": 2, "seances": [], "sujets": [], "documents": []})
    documents = d.get("documents", [])
    seances = seances_de(d)
    sujets = d.get("sujets", [])
    n_autres = sum(1 for doc in documents if not est_officiel(doc))
    head = page_head(
        "Intercommunalité · conseil communautaire", nom,
        "Les délibérations communautaires sont suivies ici comme une collectivité à part entière, distincte des pages de ses communes membres.",
        [
            f"{t['nb_communes']} communes membres",
            f"{len(seances)} {pluriel(len(seances), 'compte rendu officiel')}",
            f"{n_autres} {pluriel(n_autres, 'autre source')}",
            f"{len(sujets)} {pluriel(len(sujets), 'sujet')}",
        ],
        "../../territoires.html", "Tous les territoires"
    )
    notice = ""
    if not documents and not sujets:
        notice = f"""<div class="notice"><strong>Espace à alimenter.</strong> Utilisez le <a href="../../contribuer.html#editeur">formulaire unique</a> pour créer les sujets et les documents de <code>data/{t['id']}.json</code>.</div>"""
    elif d.get("note"):
        notice = f'<div class="notice">{d["note"]}</div>'
    membres = "".join(
        f'<li class="{"ok" if c in donnees else ""}"><a href="../../commune/{slug(c)}/">{c}</a><span class="badge{"" if c in donnees else " gris"}">{"documentée" if c in donnees else "à alimenter"}</span></li>'
        for c in t["communes"]
    )
    return entete(nom, "../../", nom) + f"""<main id="contenu">{head}
<div class="wrap section">{notice}<div class="grid-2">
<section class="card" id="conseil"><p class="eyebrow">Conseil communautaire</p><h2>Les comptes rendus communautaires</h2>
<p class="petit">Données unifiées : <code>data/{t['id']}.json</code>.</p>{blocs_seances(nom, d, t['id'])}</section>
<section class="card" id="sujets"><p class="eyebrow">Sujets de territoire</p><h2>Les fils du conseil communautaire</h2>{cartes_sujets(nom, d)}</section>
</div>
{bloc_autres_sources(nom, d, t['id'])}
<section class="card membres-card" id="membres"><div class="section-heading"><div><p class="eyebrow">Second niveau de lecture</p><h2>Les communes membres</h2><p>Les pages communales restent accessibles séparément.</p></div></div>
<details class="membres"><summary>Afficher les {t['nb_communes']} communes membres</summary><ul class="liste-communes">{membres}</ul></details></section>
</div></main>""" + pied("../../")


def page_commune_vide(nom, epci_id):
    t = next(x for x in territoires if x["id"] == epci_id)
    s = slug(nom)
    head = page_head(
        f"Commune · {t['nom']}", nom,
        "Cette page est prête à accueillir les comptes rendus, les articles et les autres sources de la commune.",
        ["À alimenter", t["nom"]], "../../territoires.html", "Tous les territoires"
    )
    return entete(nom, "../../", nom) + f"""<main id="contenu">{head}
<div class="wrap section"><div class="grid-2">
<section class="card" id="comptes-rendus"><p class="eyebrow">Archives</p><h2>Aucun document collecté</h2><p>Les documents et les sujets apparaîtront ici après validation dans le formulaire unique.</p>
<p><a class="text-link" href="../../interco/{epci_id}/">Ouvrir l'espace de {t['nom']}</a></p></section>
<section class="card" id="sujets"><p class="eyebrow">Pour commencer</p><h2>Alimenter cette commune</h2><ol class="steps">
<li><strong>Déposer le fichier</strong><span class="muted">Dans <code>docs/pdf/{s}/</code> pour un compte rendu officiel, ou <code>docs/presse/{s}/</code> pour une autre source.</span></li>
<li><strong>Remplir le formulaire unique</strong><span class="muted">Choisir la collectivité, la catégorie, la nature et les sujets. Un nouveau sujet peut être créé sur place.</span></li>
<li><strong>Remplacer le JSON puis régénérer</strong><span class="muted">Déposer le fichier produit dans <code>data/</code>, puis lancer <code>py outils\\generer.py</code>.</span></li>
</ol><p><a class="button button-secondary" href="../../contribuer.html#editeur">Ouvrir le formulaire</a></p></section>
</div></div></main>""" + pied("../../")


def style_accueil():
    html = lire_text("accueil.html")
    match = re.search(r"<style>(.*?)</style>", html, re.S)
    if not match:
        raise ValueError("Style introuvable dans outils/accueil.html")
    return match.group(1)


CSS = style_accueil() + "\n" + lire_text("composants.css")


def page_redirection(cible, ancre):
    destination = cible + "#" + ancre
    return f"""<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="0; url={destination}">
<title>Redirection · conjuguer</title></head>
<body><p>Cette page a été réunie avec le guide de contribution.
<a href="{destination}">Ouvrir la page Contribuer</a>.</p>
<script>window.location.replace({json.dumps(destination)});</script>
</body></html>"""


def js_json(valeur):
    return json.dumps(valeur, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def main():
    pdf_rep = os.path.join(SITE, "pdf")
    presse_rep = os.path.join(SITE, "presse")
    if os.path.exists(SITE):
        # Seuls les fichiers générés sont remplacés. Les documents locaux sont préservés.
        for item in os.listdir(SITE):
            if item not in ("pdf", "presse"):
                chemin = os.path.join(SITE, item)
                shutil.rmtree(chemin) if os.path.isdir(chemin) else os.remove(chemin)
    else:
        os.makedirs(SITE)
    os.makedirs(pdf_rep, exist_ok=True)
    os.makedirs(presse_rep, exist_ok=True)
    for cle in CLES:
        os.makedirs(os.path.join(pdf_rep, cle), exist_ok=True)
        os.makedirs(os.path.join(presse_rep, cle), exist_ok=True)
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

    collectivites_editeur = []
    donnees_editeur = {}
    for t in territoires:
        for c in t["communes"]:
            collectivites_editeur.append({
                "nom": c, "type": "commune", "epci": t["id"], "fichier": slug(c) + ".json"
            })
            if c in donnees:
                donnees_editeur[c] = donnees[c]
        collectivites_editeur.append({
            "nom": t["nom"], "type": "intercommunalité", "epci": t["id"], "fichier": t["id"] + ".json"
        })
        if t["id"] in intercos_donnees:
            donnees_editeur[t["nom"]] = intercos_donnees[t["id"]]

    ed = lire_text("editeur.html")
    ed = ed.replace("%%SELECTEUR%%", select_collectivites("", None))
    ed = ed.replace("%%COLLECTIVITES_JS%%", js_json(collectivites_editeur))
    ed = ed.replace("%%DONNEES_JS%%", js_json(donnees_editeur))
    with open(os.path.join(SITE, "contribuer.html"), "w", encoding="utf-8") as f:
        f.write(ed)
    os.makedirs(os.path.join(SITE, "docs"), exist_ok=True)
    with open(os.path.join(SITE, "docs", "contribuer.html"), "w", encoding="utf-8") as f:
        f.write(page_redirection("../contribuer.html", "guide"))
    with open(os.path.join(SITE, "editeur.html"), "w", encoding="utf-8") as f:
        f.write(page_redirection("contribuer.html", "editeur"))
    with open(os.path.join(RACINE, "README.md"), "w", encoding="utf-8") as f:
        f.write(lire_text("README.md"))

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

    toutes_donnees = list(donnees.values()) + list(intercos_donnees.values())
    documents = [doc for d in toutes_donnees for doc in d.get("documents", [])]
    n_off = sum(1 for doc in documents if est_officiel(doc))
    n_autre = len(documents) - n_off
    n_sujets = sum(len(d.get("sujets", [])) for d in toutes_donnees)
    print(
        f"Site généré : {stats['pages']} communes ({stats['communes']} alimentées), "
        f"{len(territoires)} intercommunalités, {n_sujets} sujets, "
        f"{len(documents)} documents ({n_off} comptes rendus officiels, {n_autre} autres sources), "
        f"{nombre_fichiers(PDFS)} PDF officiels et {nombre_fichiers(AUTRES_FICHIERS)} autres fichiers archivés."
    )


if __name__ == "__main__":
    main()
