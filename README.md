# conjuguer

Lire les conseils municipaux **en travers du temps** : chaque collectivité publie ses comptes rendus
séance par séance ; ce site propose l'autre lecture, par sujet, à travers le temps.

## Périmètre
- CC Les Balcons du Dauphiné (47 communes)
- CC Lyon Saint-Exupéry en Dauphiné / LYSED (6 communes)
- + les 2 conseils communautaires (leurs délibérations peuvent nourrir les fils des communes)

## Structure du dépôt
```
data/                ← les données (la source de vérité)
  territoires.json   liste des intercos et communes
  optevoz.json       1 commune = 1 fichier (séances + sujets)
  morestel.json
  presse.json        articles de presse rattachés aux sujets
outils/
  generer.py         le générateur (python3, aucune dépendance)
site/                ← site généré (ne pas éditer à la main) : c'est ce dossier que GitHub Pages publie
docs/ (dans site/)   guide de contribution, généré
```

## Déployer sur GitHub Pages
1. Créez un dépôt et poussez ce contenu (interface web ou GitHub Desktop).
2. Settings → Pages → Source : branche `main`, dossier `/site`.
3. Le site est servi sur `https://<user>.github.io/<repo>/`.

## Ajouter un compte rendu (le cycle en 4 temps)
1. **Dépôt du PDF** (manuel) : téléchargez le compte rendu depuis le site de la commune ou Pappers.
   Facultatif si le document reste en ligne : notez alors son URL officielle dans les données.
2. **Extraction & étiquetage** (assisté par IA) : date, numéro, sujets pris dans le lexique existant.
3. **Validation** (humaine) : corrigez `data/<commune>.json` si besoin.
4. **Régénération** (automatique) : `python3 outils/generer.py` → tout le site se reconstruit.
   Les pages ne s'éditent jamais à la main.

Voir `site/docs/contribuer.html` pour le détail (format de fichier, lexique de sujets, presse).

## Intégrer une nouvelle commune
Chaque commune du territoire a déjà sa page (statut « à alimenter »). Créez `data/<commune>.json`
sur le modèle d'`optevoz.json` (comptes rendus intégraux) ou `morestel.json` (délibérations
individuelles), puis régénérez : la page se remplit seule.

## Stockage
Les PDF ne sont pas stockés dans le dépôt du site : chaque délibération renvoie à sa source
officielle (site de la commune, ou Pappers comme miroir de préfecture). Le site (HTML + JSON)
reste très en dessous des limites GitHub Pages (1 Go publiés, 100 Go/mois de bande passante).
Une éventuelle archive locale des PDF vivrait dans un dépôt séparé, non publié.

## Données actuelles
- Optevoz : 50 séances (2018-2025), 11 sujets. Source : comptes rendus de la commune ;
  contenu issu des résumés d'indexation, à consolider par lecture du texte intégral.
- Morestel : 6 conseils (2019-2025) + 2 délibérations du conseil communautaire (2022, 2026),
  dont la centrale photovoltaïque sur l'ancienne carrière. Sources : mairie.morestel.fr,
  balconsdudauphine.fr, Pappers.
- Presse : 4 articles de démonstration montrant le classement automatique par date.
