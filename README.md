# conjuguer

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
  editeur.html       gabarit de la page unique Contribuer (guide + formulaire JSON)
docs/                ← site généré ET publié par GitHub Pages (ne pas éditer à la main)
  index.html         accueil à rails, généré depuis outils/accueil.html
  territoires.html   annuaire de toutes les collectivités
  contribuer.html    guide de contribution et éditeur JSON réunis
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

Voir `docs/contribuer.html` : le guide et l'éditeur JSON sont réunis sur cette page.
Les anciennes adresses `docs/editeur.html` et `docs/docs/contribuer.html` redirigent vers elle.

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
