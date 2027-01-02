# conjuguer

Lire les conseils municipaux **en travers du temps** : chaque collectivité publie ses comptes rendus
séance par séance ; ce site propose l'autre lecture, par sujet, à travers le temps.

## Périmètre
- CC Les Balcons du Dauphiné (47 communes)
- CC Lyon Saint-Exupéry en Dauphiné / LYSED (6 communes)
- + les 2 conseils communautaires

## Structure du dépôt
```
data/                ← les données, source de vérité
  territoires.json   liste des intercos et communes
  config.json        paramètres facultatifs du dépôt
  optevoz.json       modèle unifié : métadonnées + sujets + documents
  morestel.json
  ccbd.json
  lysed.json
outils/
  generer.py         générateur Python sans dépendance
  editeur.html       gabarit du formulaire unique
  accueil.html       gabarit de l'accueil et styles communs
  composants.css     styles des pages générées
  README.md          source de ce document
docs/                ← site généré et publié par GitHub Pages, ne pas éditer à la main
  pdf/<collectivité>/    comptes rendus officiels locaux
  presse/<collectivité>/ articles, images, audio, vidéo et autres sources locales
```

Les versions antérieures à l'unification sont conservées hors publication dans
`outils/archives-avant-unification-2027-01-02/`.

## Modèle unifié, version 2

Chaque collectivité possède **un seul fichier JSON** contenant ses métadonnées, ses sujets et tous
ses documents. Il n'y a plus de `presse.json` séparé.

```json
{
  "version": 2,
  "nom": "CC Les Balcons du Dauphiné",
  "type": "intercommunalité",
  "epci": "ccbd",
  "sujets": [
    {"id": "cc-eau-climat", "emoji": "💧", "titre": "Eau et climat", "desc": "…"}
  ],
  "documents": [
    {
      "id": "article-eau-climat-2026-09-26",
      "categorie": "presse_et_autres_sources",
      "nature": "article_presse",
      "date": "2026-09-26",
      "date_evenement": "2026-09-24",
      "titre": "Signature d'un contrat Eau et Climat",
      "source": "Média à préciser",
      "url": "https://…",
      "fichiers": ["2026-09-26.pdf"],
      "occurrences": [
        {"sujet": "cc-eau-climat", "texte": "…"}
      ]
    }
  ]
}
```

### Deux catégories seulement

- `comptes_rendus_officiels` : séances, délibérations et procès-verbaux.
- `presse_et_autres_sources` : articles, interviews audio, images, vidéos et autres sources.

La `nature` précise le document : `pdf`, `page_web`, `article_presse`, `interview_audio`, `image`,
`video` ou `autre`. Elle ne crée pas une catégorie supplémentaire.

### Sujets, documents et occurrences

- L'émoticône d'un sujet est facultative. Elle peut être choisie dans une liste, sélectionnée avec
  les boutons rapides, saisie librement ou effacée avec le bouton ×, y compris pour un sujet existant.
  Sans émoticône, seul le titre est affiché.
- `date` est la date du document ou de la séance.
- `date_evenement` est facultative lorsqu'elle diffère, par exemple une signature avant la publication
  de l'article. La frise utilise la date de l'événement et affiche aussi la date du document.
- `occurrences` relie le document à un ou plusieurs sujets. Le texte, l'URL et la mention
  `org` peuvent être propres à chaque occurrence.
- Les comptes rendus officiels peuvent avoir `themes` et `afficher_dans_seances`.
- `fichiers` contient les noms locaux explicites. S'il est absent ou vide, le générateur recherche
  les fichiers dont le nom commence par la date du document.

## Ajouter ou modifier un document

1. Déposez le fichier dans `docs/pdf/<collectivité>/` ou `docs/presse/<collectivité>/`.
   Commencez son nom par `AAAA-MM-JJ`. Pour plusieurs fichiers à la même date, utilisez des suffixes
   comme `AAAA-MM-JJ a.pdf` et `AAAA-MM-JJ b.pdf`.
2. Ouvrez `docs/contribuer.html#editeur` et choisissez la collectivité.
3. Choisissez la catégorie et la nature, remplissez les dates et les sources. Recherchez dans **tous
   les sujets du site**, toutes collectivités confondues, puis réutilisez un sujet existant ou créez-en
   un nouveau. Le bouton **Ajouter et cocher** copie seulement la définition du sujet, pas les
   occurrences des autres collectivités. Le filtre **Sans occurrence** aide à repérer les sujets à
   nettoyer, sans les supprimer automatiquement.
4. Cliquez sur **Enregistrer le document dans le JSON**. Le récapitulatif de tous les sujets et de
   toutes leurs occurrences déjà enregistrées est alors actualisé.
5. Cliquez sur **Enregistrer sur l'ordinateur…** et choisissez le fichier `data/<collectivité>.json`
   à remplacer. Si le navigateur ne propose pas l'enregistrement direct, utilisez **Télécharger le
   fichier**, puis remplacez manuellement le fichier correspondant dans `data/`.
6. Depuis la racine du dépôt, lancez :

```
py outils\generer.py
```

Le formulaire fonctionne entièrement dans le navigateur. Les champs JSON non reconnus sont conservés
lors d'un import et d'une modification. L'enregistrement direct utilise le sélecteur de fichiers de
Chrome ou Edge : vous choisissez vous-même le fichier à écraser et Windows demande confirmation.
Aucun chemin n'est imposé silencieusement. Vérifiez les droits de reproduction avant de publier une
copie intégrale d'un article, d'une image ou d'une interview.

## Régénération et déploiement

Le générateur reconstruit les pages HTML, copie les JSON dans `docs/data/` et préserve toujours
`docs/pdf/` et `docs/presse/`. Il valide les catégories, les dates, les identifiants et les liens entre
documents et sujets. Les pages des communes et intercommunalités affichent aussi une section **Presse
et autres sources** lorsqu'elles contiennent des documents non officiels : date, titre, média, liens,
texte des occurrences et rattachements cliquables aux sujets.

Pour GitHub Pages : **Settings → Pages → Source : branche `main`, dossier `/docs`**. Committez et
poussez avec GitHub Desktop ou Git. Une modification locale n'est pas publiée tant qu'elle n'est pas
poussée.

## Données actuelles après migration

- 4 collectivités documentées : Optevoz, Morestel, CCBD et LYSED.
- 19 sujets et 66 documents : 62 comptes rendus officiels et 4 autres sources.
- 82 occurrences rattachées à des sujets.
- Les séances, événements, URL et articles de l'ancien modèle ont été comparés champ par champ avec
  le modèle unifié avant activation.
