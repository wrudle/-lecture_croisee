# OCR dans le clic droit Windows

Pack pour le projet **conjuguer / lecture croisée**. Il ajoute deux commandes au menu contextuel de l’Explorateur Windows, pour l’utilisateur courant, sans droit administrateur.

## Ce que font les commandes

- Sur un **PDF** (`.pdf`) : `OCR : ajouter une couche texte (copie -ocr.pdf)`.
  - `scan.pdf` devient `scan-ocr.pdf`.
  - Si ce nom existe, le script essaie `scan-ocr-2.pdf`, puis `scan-ocr-3.pdf`, etc.
  - Le PDF original n’est jamais modifié.
  - La commande utilise OCRmyPDF avec `-l fra --skip-text --output-type pdf`.
- Sur une **image** (`.jpg`, `.jpeg`, `.png`, `.tif`, `.tiff`, `.bmp`) : `OCR : créer le fichier texte (.txt)`.
  - `photo.jpg` produit `photo.txt` dans le même dossier.
  - Si `photo.txt` existe déjà, le script s’arrête sans l’écraser.
  - La commande utilise Tesseract en français, avec segmentation automatique de la page.

Le PDF produit est un PDF standard avec couche texte, pas une conversion PDF/A. L’OCR peut se tromper : relire surtout les dates, montants, noms propres et numéros de délibérations. Ces commandes ne créent pas les JSON du site et ne publient rien.

## 1. Installer les moteurs OCR sur l’ordinateur

Cette partie n’est à faire qu’une fois par ordinateur. Ouvrir un terminal Windows, puis lancer :

```powershell
winget install -e --id tesseract-ocr.tesseract
winget install -e --id astral-sh.uv
```

Fermer et rouvrir le terminal, puis :

```powershell
uv tool install ocrmypdf
ocrmypdf --version
tesseract --list-langs
```

La liste des langues doit contenir `fra`. Si une commande n’est pas reconnue après l’installation de `uv`, lancer `uv tool update-shell`, puis ouvrir un nouveau terminal.

Ghostscript 64 bits peut être nécessaire selon le PDF et les options demandées. Si OCRmyPDF signale son absence, l’installer puis rouvrir la session Windows.

Références officielles :

- Installation d’OCRmyPDF : https://github.com/ocrmypdf/OCRmyPDF/blob/main/docs/installation.md
- Commandes OCRmyPDF : https://github.com/ocrmypdf/OCRmyPDF#readme
- Données de langue française Tesseract : https://github.com/tesseract-ocr/tessdata/blob/main/fra.traineddata

## 2. Activer les menus du clic droit

1. Ouvrir ce dossier dans l’Explorateur Windows.
2. Double-cliquer sur `installer-clic-droit.bat`.
3. Lire le message de fin, puis fermer la fenêtre.
4. Faire un clic droit sur un PDF ou une image pour vérifier la présence de la commande OCR.

L’installateur copie uniquement `ocr-clic-droit.ps1` et `ocr-clic-droit.bat` dans :

```text
%LOCALAPPDATA%\LectureCroisee\OCR
```

Il crée ensuite les menus dans `HKCU\Software\Classes\SystemFileAssociations`, pour l’utilisateur courant. Les menus continuent donc de fonctionner si le dépôt GitHub est déplacé. Une réinstallation depuis le pack remplace ces deux copies et met les menus à jour.

Si un menu n’apparaît pas immédiatement, fermer puis rouvrir l’Explorateur Windows, ou fermer et rouvrir la session Windows.

Pour le premier essai, utiliser de préférence une copie d’un PDF et une image de test. Le pack a été contrôlé statiquement, mais le traitement OCR réel doit être validé sur ton installation Windows.

## 3. Utiliser les commandes

### PDF scanné

1. Clic droit sur le PDF.
2. Choisir `OCR : ajouter une couche texte (copie -ocr.pdf)`.
3. Laisser la fenêtre ouverte pendant le traitement.
4. À la fin, ouvrir le nouveau fichier portant le suffixe `-ocr` et vérifier le texte avec Ctrl+F ou copier-coller.

`--skip-text` conserve les pages qui contiennent déjà du texte et ne fait l’OCR que sur les pages qui en ont besoin. Pour des scans de travers ou mal orientés, les options `--deskew` et `--rotate-pages` pourront être ajoutées plus tard après essai sur une copie.

### Photo ou image de texte

1. Clic droit sur l’image.
2. Choisir `OCR : créer le fichier texte (.txt)`.
3. Ouvrir le `.txt` créé à côté de l’image et le relire.

Pour obtenir un meilleur résultat, utiliser une image nette, droite, bien éclairée et suffisamment grande. Si le `.txt` existe déjà, le renommer ou le déplacer avant de relancer.

## 4. Désinstaller les menus

Double-cliquer sur `desinstaller-clic-droit.bat`.

Le désinstallateur retire les menus et le dossier `%LOCALAPPDATA%\LectureCroisee\OCR`. Il conserve :

- ce pack source ;
- les PDF originaux et les PDF `-ocr` produits ;
- les images et les fichiers `.txt` produits.

## 5. Réinstaller sur un autre ordinateur

1. Copier tout le dossier `ocr-clic-droit` sur le nouvel ordinateur.
2. Installer Tesseract, `uv`, OCRmyPDF et, si nécessaire, Ghostscript comme dans la partie 1.
3. Vérifier que `tesseract --list-langs` affiche `fra`.
4. Double-cliquer sur `installer-clic-droit.bat`.

## Dépannage

- **OCRmyPDF est introuvable** : ouvrir un nouveau terminal et lancer `uv tool install ocrmypdf`. Le script recherche aussi `%USERPROFILE%\.local\bin\ocrmypdf.exe`.
- **Tesseract est introuvable** : vérifier son installation dans `C:\Program Files\Tesseract-OCR`.
- **La langue `fra` est absente** : ajouter le fichier officiel `fra.traineddata` dans le dossier `tessdata` indiqué par `tesseract --list-langs`.
- **Ghostscript est signalé manquant** : installer Ghostscript 64 bits, puis rouvrir la session Windows.
- **Le fichier TXT existe déjà** : c’est une protection volontaire. Renommer ou déplacer l’ancien fichier, puis relancer.
- **PowerShell est bloqué par l’organisation** : demander l’autorisation à l’administrateur. Les lanceurs utilisent `-ExecutionPolicy Bypass` seulement pour le processus de ce script local, sans modifier la stratégie Windows générale.

## Fichiers du pack

- `installer-clic-droit.bat` : point d’entrée de l’installation.
- `installer-clic-droit.ps1` : copie des scripts et création des menus.
- `desinstaller-clic-droit.bat` : point d’entrée de la désinstallation.
- `desinstaller-clic-droit.ps1` : suppression des menus et des copies installées.
- `ocr-clic-droit.bat` : lanceur utilisé par les menus.
- `ocr-clic-droit.ps1` : traitement PDF ou image. La langue est réglée par `$language = 'fra'`.
