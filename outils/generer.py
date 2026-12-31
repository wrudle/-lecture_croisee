#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
conjuguer — générateur du site statique.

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

def pdfs_commune(commune):
    """PDF stockés pour une commune : {date: [fichiers]}"""
    rep = os.path.join(SITE, "pdf", slug(commune))
    out = defaultdict(list)
    if os.path.isdir(rep):
        for f in sorted(os.listdir(rep)):
            m = re.match(r"(\d{4}-\d{2}-\d{2})", f)
            if m:
                out[m.group(1)].append(f)
    return out

PDFS = {c: pdfs_commune(c) for c in donnees}

# ---- gabarits ----

def select_collectivites(chemin, courante):
    groupes = []
    intercos_opt = []
    for t in territoires:
        sel_i = " selected" if t["nom"] == courante else ""
        intercos_opt.append(f'<option value="{chemin}interco/{t["id"]}/"{sel_i}>{t["nom"]} — conseil communautaire</option>')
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
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titre} — conjuguer</title>
<link rel="stylesheet" href="{chemin}style.css">
</head>
<body>
<header>
<div class="conteneur barre">
<a class="logo" href="{chemin}index.html">conjuguer<span class="sous">lire les conseils municipaux en travers du temps</span></a>
{select_collectivites(chemin, courante)}
</div>
</header>"""

def pied(chemin=""):
    return f"""<footer><div class="conteneur">
<p>« conjuguer » · CC Les Balcons du Dauphiné (47 communes) + CC Lyon Saint-Exupéry en Dauphiné / LYSED (6 communes) + les 2 conseils communautaires.</p>
<p>Site statique, données versionnées dans le dépôt Git · <a href="{chemin}editeur.html">Éditeur JSON</a> · <a href="{chemin}docs/contribuer.html">Contribuer</a></p>
</div></footer>
</body></html>"""

def lien_pdf(commune, date, chemin):
    """Liens vers le(s) PDF d'une séance, ou un libellé si absent."""
    fichiers = PDFS.get(commune, {}).get(date, [])
    if not fichiers:
        return '<span class="pdf-absent" title="PDF à déposer ou lien source à compléter">PDF à venir</span>'
    out = []
    for f in fichiers:
        etiquette = "PDF ↗" if len(fichiers) == 1 else ("PDF a ↗" if "a.pdf" in f else "PDF b ↗")
        out.append(f'<a class="pdf" href="{chemin}pdf/{slug(commune)}/{f}" target="_blank" rel="noopener">{etiquette}</a>')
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

# ---- pages ----

def page_accueil():
    """Page d'accueil versionnée, reprise de la maquette validée."""
    with open(os.path.join(RACINE, "outils", "accueil.html"), encoding="utf-8") as f:
        return f.read()


def page_territoires():
    """Ancien accueil, conservé comme annuaire de toutes les collectivités."""
    lignes = []
    for t in territoires:
        items = []
        for c in t["communes"]:
            s = slug(c)
            if c in donnees:
                n = len(donnees[c]["seances"])
                items.append(f'<li class="ok"><a href="commune/{s}/">{c}</a><span class="badge">{n} séance{"s" if n > 1 else ""}</span></li>')
            else:
                items.append(f'<li><a href="commune/{s}/">{c}</a><span class="badge gris">à alimenter</span></li>')
        lignes.append(f"""
<section>
<h2><a href="interco/{t['id']}/">{t["nom"]}</a> <span class="petit">({t["nb_communes"]} communes)</span></h2>
<ul class="liste-communes">{''.join(items)}</ul>
</section>""")
    return entete("Territoires") + f"""
<main class="conteneur">
<h1>Lire les conseils municipaux en travers du temps</h1>
<p class="intro">Chaque conseil est publié séance par séance. « conjuguer » propose l'autre lecture : par <strong>sujet</strong>, à travers le temps.
Choisissez une collectivité : d'un côté l'ensemble des comptes rendus disponibles, de l'autre les sujets qui y sont traités.
Cliquez sur un sujet : il apparaît à travers toutes les séances, presse comprise.</p>
{''.join(lignes)}
<p class="note">Communes démontrées avec de vraies données : <a href="commune/optevoz/">Optevoz</a> (50 séances, 2018-2025, 51 PDF archivés) et
<a href="commune/morestel/">Morestel</a> (déliérations 2019-2026, dont 2 du conseil communautaire).</p>
</main>""" + pied()

def page_commune(nom, d):
    s = slug(nom)
    seances = sorted(d["seances"], key=lambda x: x["date"], reverse=True)
    par_annee = defaultdict(list)
    for se in seances:
        par_annee[se["date"][:4]].append(se)
    blocs = []
    for annee, liste in sorted(par_annee.items(), reverse=True):
        lignes = []
        for se in liste:
            themes = " ".join(f'<span class="etiquette">{t}</span>' for t in se["themes"])
            pdf = lien_pdf(nom, se["date"], "../../")
            lignes.append(f'<li><span class="date">{fmt(se["date"])}</span>{pdf}<div class="themes">{themes}</div></li>')
        blocs.append(f"<h3>{annee} · {len(liste)} séance{'s' if len(liste) > 1 else ''}</h3><ul class='seances'>{''.join(lignes)}</ul>")
    sujets = []
    for su in d["sujets"]:
        n_delib = len(su["events"])
        n_presse = sum(1 for p in presse if p.get("commune") == nom and p.get("sujet") == su["id"])
        interco = " interco" if any(e.get("org") for e in su["events"]) else ""
        sujets.append(f"""<li>
<a class="carte-sujet{interco}" href="sujet-{su['id']}.html">
<div class="ligne1"><span class="emoji">{su['emoji']}</span> <span class="titre">{su['titre']}</span>
<span class="badge">{n_delib} délib. · {n_presse} article{'s' if n_presse > 1 else ''}</span></div>
<p>{su['desc']}</p>
</a></li>""")
    themes = sorted({t for se in d["seances"] for t in se["themes"]})
    n_pdf = sum(len(v) for v in PDFS.get(nom, {}).values())
    return entete(nom, "../../", nom) + f"""
<main class="conteneur">
<p><a href="../../index.html">← Accueil</a></p>
<h1>{nom}</h1>
<p class="intro">{len(seances)} séance{'s' if len(seances) > 1 else ''} · mode de publication : {d['mode_publication']} · source : {d['source']} · {n_pdf} PDF archivés</p>
{f'<p class="note">{d.get("note", "")}</p>' if d.get('note') else ''}
<div class="deux-colonnes">
<section>
<h2>📚 Les comptes rendus</h2>
<p class="petit">La date de chaque séance est corrigible dans <code>data/{s}.json</code>.</p>
{''.join(blocs)}
</section>
<section>
<h2>🧵 Les sujets, à travers le temps</h2>
<ul class="liste-sujets">{''.join(sujets)}</ul>
<p class="petit">Thèmes rencontrés : {', '.join(themes)}</p>
</section>
</div>
</main>""" + pied("../../")

def page_sujet(nom, d, su):
    events = [{"kind": "delib", **e} for e in su["events"]]
    for p in presse:
        if p.get("commune") == nom and p.get("sujet") == su["id"]:
            events.append({"kind": "presse", **p})
    events.sort(key=lambda e: e["date"])
    items = []
    for e in events:
        if e["kind"] == "presse":
            lien = f'<a href="{e["url"]}" target="_blank" rel="noopener">lire ↗</a>' if e.get("url") else ""
            items.append(f"""<li class="presse"><div class="carte-eve amber">
<div class="ligne1"><span class="date">{fmt(e['date'])}</span><span class="tag amber">📰 presse · {e['source']}</span></div>
<p class="fort">{e['titre']}</p><p class="petit">{e.get('note','')}</p><p>{lien}</p>
</div></li>""")
        else:
            org = f'<span class="tag bleu">{e["org"]}</span>' if e.get("org") else ""
            pdf = lien_pdf(nom, e["date"], "../../")
            ext = (f'<a href="{e["url"]}" target="_blank" rel="noopener">source ↗</a>' if e.get("url") else "")
            items.append(f"""<li><div class="carte-eve">
<div class="ligne1"><span class="date">{fmt(e['date'])}</span>{org}<span class="petit">{'délibération' if e.get('org') else 'séance du conseil'}</span><span class="pdf-zone">{ext} {pdf}</span></div>
<p>{e['text']}</p>
</div></li>""")
    n_delib = sum(1 for e in events if e["kind"] == "delib")
    n_pres = len(events) - n_delib
    dates = [e["date"] for e in events]
    return entete(f"{su['titre']} — {nom}", "../../", nom) + f"""
<main class="conteneur etroit">
<p><a href="index.html">← Retour aux comptes rendus de {nom}</a></p>
<h1>{su['emoji']} {su['titre']}</h1>
<p class="intro">{su['desc']}</p>
<h2>📅 {n_delib} délibérations et {n_pres} article{'s' if n_pres > 1 else ''} ({dates[0][:4]} → {dates[-1][:4]})</h2>
<ol class="frise">{''.join(items)}</ol>
{bloc_presse(nom, su['id'])}
</main>""" + pied("../../")

def page_interco(t):
    return entete(t["nom"], "../../", t["nom"]) + f"""
<main class="conteneur etroit centre">
<p><a href="../../index.html">← Accueil</a></p>
<div class="gros">🏛️</div>
<h1>{t['nom']}</h1>
<p class="intro">Conseil communautaire · {t['nb_communes']} communes membres</p>
<p class="intro">Les délibérations du conseil communautaire ne sont pas encore collectées.
Elles concernent pourtant souvent directement les communes : c'est ici qu'elles se liront,
dans les mêmes fils que les conseils municipaux.</p>
<div class="encourage">📥 Déposez les délibérations dans <code>docs/pdf/{t['id']}/</code> et créez
<code>data/{t['id']}.json</code> (modèle d'<code>optevoz.json</code>, les événements portent
l'étiquette « Conseil communautaire »), puis relancez le générateur.<br>
<a href="../../docs/contribuer.html">Guide de contribution →</a></div>
<h2>Communes membres</h2>
<ul class="liste-communes membre">""" + "".join(
    f'<li class="ok"><a href="../../commune/{slug(c)}/">{c}</a></li>' for c in t["communes"]) + """</ul>
</main>""" + pied("../../")

def page_commune_vide(nom, epci_id):
    t = [x for x in territoires if x["id"] == epci_id][0]
    return entete(nom, "../../", nom) + f"""
<main class="conteneur etroit centre">
<p><a href="../../index.html">← Accueil</a></p>
<div class="gros">📂</div>
<h1>{nom}</h1>
<p class="intro">Aucun compte rendu collecté pour cette commune pour l'instant.<br>
({t['nom']})</p>
<div class="encourage">📥 Déposez les PDF des comptes rendus dans <code>docs/pdf/{slug(nom)}/</code>,
créez <code>data/{slug(nom)}.json</code>, relancez le générateur : la page se remplira seule.<br>
<a href="../../docs/contribuer.html">Guide de contribution →</a></div>
</main>""" + pied("../../")

CSS = """*{box-sizing:border-box}body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:#fafaf9;color:#292524;line-height:1.5}
header{background:#fff;border-bottom:1px solid #e7e5e4;position:sticky;top:0;z-index:5}
.barre{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px 0;flex-wrap:wrap}
.logo{font-size:1.4rem;font-weight:700;color:#064e3b;text-decoration:none}
.logo .sous{display:block;font-size:.7rem;font-weight:400;color:#78716c}
.selecteur{margin-left:auto;display:flex;align-items:center;gap:8px;justify-self:flex-end}
.selecteur label{font-size:.78rem;color:#78716c}
.selecteur select{font-size:.85rem;border:1px solid #d6d3d1;border-radius:8px;padding:6px 10px;background:#fff;max-width:260px}
main{padding:24px 16px 48px}
.conteneur{max-width:1080px;margin:0 auto}
.etroit{max-width:820px}
.centre{text-align:center}
h1{color:#052e16;margin:.4em 0}
h2{color:#44403c;margin-top:1.6em;font-size:1.15rem}
h3{color:#065f46;font-size:.9rem;margin:1.2em 0 .4em}
.intro{color:#57534e}
.petit{font-size:.78rem;color:#78716c}
.note{font-size:.8rem;color:#a8a29e;border-left:3px solid #d6d3d1;padding-left:10px}
a{color:#047857}
.deux-colonnes{display:grid;grid-template-columns:1fr 1fr;gap:40px}
@media(max-width:800px){.deux-colonnes{grid-template-columns:1fr}}
.liste-communes{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:6px}
.liste-communes.membre{text-align:left;margin-top:16px}
.liste-communes li{background:#fff;border:1px solid #e7e5e4;border-radius:8px;padding:6px 10px;display:flex;justify-content:space-between;align-items:center;gap:6px}
.liste-communes li.ok{border-color:#a7f3d0}
.badge{font-size:.65rem;background:#ecfdf5;color:#065f46;border-radius:999px;padding:2px 8px;white-space:nowrap}
.badge.gris{background:#f5f5f4;color:#a8a29e}
.seances{list-style:none;padding:0;margin:0}
.seances li{background:#fff;border:1px solid #e7e5e4;border-radius:8px;padding:8px 12px;margin-bottom:6px}
.seances .date{font-weight:600;color:#065f46;font-size:.9rem}
.pdf{float:right;font-size:.65rem;color:#047857;text-decoration:none;margin-left:8px}
.pdf-absent{float:right;font-size:.65rem;color:#d6d3d1}
.pdf-zone{margin-left:auto}
.themes{margin-top:4px}
.etiquette{font-size:.65rem;background:#ecfdf5;color:#065f46;border-radius:4px;padding:1px 6px;margin-right:4px;display:inline-block}
.liste-sujets{list-style:none;padding:0}
.carte-sujet{display:block;background:#fff;border:1px solid #e7e5e4;border-radius:10px;padding:12px 14px;margin-bottom:8px;text-decoration:none;color:inherit}
.carte-sujet:hover{border-color:#10b981;box-shadow:0 1px 3px rgba(0,0,0,.06)}
.carte-sujet.interco{border-left:4px solid #bae6fd}
.ligne1{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.ligne1 .titre{font-weight:600;font-size:.9rem}
.emoji{font-size:1.1rem}
.frise{list-style:none;border-left:2px solid #a7f3d0;margin-left:8px;padding-left:0}
.frise li{position:relative;margin:0 0 12px 28px}
.frise li::before{content:"";position:absolute;left:-33px;top:14px;width:11px;height:11px;border-radius:50%;background:#059669;border:2px solid #fff}
.frise li.presse::before{background:#f59e0b}
.carte-eve{background:#fff;border:1px solid #e7e5e4;border-radius:10px;padding:10px 14px}
.carte-eve.amber{background:#fffbeb;border-color:#fde68a}
.carte-eve .date{font-weight:700;color:#047857;font-size:.8rem}
.carte-eve.amber .date{color:#b45309}
.tag{font-size:.62rem;text-transform:uppercase;letter-spacing:.04em;border-radius:4px;padding:1px 6px}
.tag.amber{background:#fef3c7;color:#92400e}
.tag.bleu{background:#e0f2fe;color:#075985}
.fort{font-weight:600;margin:.3em 0 0}
.gros{font-size:3rem;margin-top:24px}
.encourage{display:inline-block;border:2px dashed #34d399;background:#ecfdf5;border-radius:12px;padding:16px 22px;font-size:.85rem;color:#065f46;margin:12px 0}
code{background:#f5f5f4;border-radius:4px;padding:1px 5px;font-size:.85em}
.formulaire{background:#fff;border:1px solid #e7e5e4;border-radius:10px;padding:14px;display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.formulaire input{font-size:.85rem;border:1px solid #d6d3d1;border-radius:8px;padding:7px 10px;flex:1;min-width:150px}
.btn{font-size:.85rem;background:#047857;color:#fff;border:none;border-radius:8px;padding:8px 14px;cursor:pointer}
.btn:hover{background:#065f46}
#p-sortie{display:block;width:100%;margin-top:10px;font-family:monospace;font-size:.78rem;background:#f5f5f4;border:1px solid #d6d3d1;border-radius:8px;padding:8px;color:#292524}
footer{border-top:1px solid #e7e5e4;margin-top:40px;padding:20px 0;color:#a8a29e;font-size:.75rem}
footer .conteneur{padding:0 16px}
"""

DOCS = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Contribuer — conjuguer</title><link rel="stylesheet" href="../style.css"></head><body>
<header><div class="conteneur barre"><a class="logo" href="../index.html">conjuguer<span class="sous">lire les conseils municipaux en travers du temps</span></a></div></header>
<main class="conteneur etroit">
<h1>Comment ajouter un compte rendu ?</h1>
<p class="intro">Le site n'est jamais édité à la main : il est fabriqué à partir de données. Ajouter un compte rendu = ajouter des données, tout le reste s'agglomère seul.</p>
<h2>Les 4 étapes</h2>
<ol>
<li><strong>Dépôt du PDF</strong> (manuel) : téléchargez le compte rendu depuis le site de la commune (ou Pappers) et déposez-le dans <code>docs/pdf/&lt;commune&gt;/AAAA-MM-JJ.pdf</code>. Les PDF sont servis par le site lui-même (dans la limite de taille du dépôt) ; pour un volume important ou une commune qui publie en ligne, préférez le lien source dans les données.</li>
<li><strong>Extraction & étiquetage</strong> (assisté par IA) : le texte est extrait, découpé en points, chaque point reçoit date, numéro et sujets <em>pris dans le lexique existant</em>. Un sujet inconnu est signalé comme « à créer ».</li>
<li><strong>Validation</strong> (humaine) : date correcte ? sujets bien attribués ? Corrigez directement <code>data/&lt;commune&gt;.json</code> ; la proposition automatique reste en commentaire.</li>
<li><strong>Régénération</strong> (automatique) : lancez <code>python3 outils/generer.py</code> (ou poussez : une GitHub Action peut le faire). La séance apparaît dans la liste, les frises des sujets s'allongent d'un maillon, la page commune se met à jour. Les PDF déjà déposés ne sont jamais effacés.</li>
</ol>
<h2>Format d'une séance</h2>
<pre>{
  "date": "2025-06-10",
  "themes": ["Budget", "École"]
}</pre>
<p class="petit">Un sujet est une clé stable (<code>salle</code>, <code>plu</code>, <code>eclairage</code>…) avec ses alias : « salle des fêtes » = « salle polyvalente » = « salle communale ». Le lexique vit dans <code>data/&lt;commune&gt;.json</code>, section <code>sujets</code>. Rattachez à l'existant plutôt que de créer un doublon. Un événement peut porter une URL source (<code>"url": "…"</code>) pour un lien direct vers la délibération officielle.</p>
<h2>Ajouter un article de presse</h2>
<p>Chaque page sujet contient un <strong>formulaire</strong> (date, source, titre, URL) : il génère la ligne de données prête à coller dans <code>data/presse.json</code> — le bouton d'édition GitHub apparaît si <code>data/config.json</code> renseigne le dépôt (<code>"repo": "utilisateur/depot"</code>). L'article se range ensuite automatiquement dans la frise, à sa date. Troisième voie : donner l'article à l'assistant qui intègre et régénère.</p>
<h2>Intégrer une nouvelle commune</h2>
<p>Créez <code>data/&lt;commune&gt;.json</code> sur le modèle d'<a href="../data/optevoz.json">optevoz.json</a> ou de <a href="../data/morestel.json">morestel.json</a>, ajoutez le nom dans <code>data/territoires.json</code> si nécessaire, régénérez. La page de la commune existe déjà : elle affiche « à alimenter » tant que son fichier de données est absent.</p>
<h2>Règles de contenu</h2>
<ul>
<li>Chaque délibération renvoie à sa source : PDF archivé dans le dépôt ou lien vers l'officiel (site de la commune, Pappers).</li>
<li>Les dates corrigées à la main priment sur la proposition automatique.</li>
<li>Les sujets d'intérêt intercommunal (carières, ENR, PLU de territoire) peuvent apparaître dans plusieurs collectivités : c'est la même clé de sujet qui les relie.</li>
</ul>
</main>
<footer><div class="conteneur"><p>« conjuguer » — site statique, données versionnées dans un dépôt Git.</p></div></footer>
</body></html>"""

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
  presse.json        articles de presse rattachés aux sujets
  config.json        "repo": "utilisateur/depot" (active le bouton d'édition GitHub)
outils/
  generer.py         le générateur (python3, aucune dépendance)
  accueil.html       gabarit de la page d'accueil et de ses rails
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
    print(f"Site généré : {stats['pages']} communes ({stats['communes']} alimentées), "
          f"{sum(len(d['sujets']) for d in donnees.values())} sujets, "
          f"{sum(len(d['seances']) for d in donnees.values())} séances, {len(presse)} articles de presse, "
          f"{n_pdf} PDF archivés.")

if __name__ == "__main__":
    main()
