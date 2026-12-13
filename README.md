# OMSI Asset Checker

**Analyseur d'assets pour les maps d'OMSI 2 — The Omnibus Simulator.**

OMSI Asset Checker lit le fichier `global.cfg` d'une map, suit **toutes les
dépendances en cascade** (tuiles → objets `.sco` → modèles `.o3d` →
textures, sons, scripts, véhicules, humains…) et dresse la liste complète
des assets nécessaires à la map, avec leur statut :

| Statut | Couleur | Signification |
|---|---|---|
| Trouvé | Vert | l'asset existe à l'emplacement attendu |
| Trouvé (autre emplacement) | Vert | chemin écrit différent, mais fichier retrouvé dans le jeu |
| Manquant | Rouge | introuvable dans toute l'arborescence du jeu |
| Non vérifiable | Orange | dossier OMSI 2 non configuré, ou référence construite à l'exécution |
| Doublon / ignorée | Gris | même asset atteint par plusieurs chemins, référence dynamique |

## Fonctionnalités

- **Glisser-déposer** du `global.cfg` (ou bouton « Parcourir ») et analyse en un clic ;
- **Analyse en cascade** : chaque fichier trouvé est lui-même analysé
  (`.sco` → `model.cfg` → `.o3d` → textures, `sound.cfg` → `.wav`,
  `.bus` → scripts/sons/textures, `.hum`, `ailists.cfg`, `humans.txt`,
  patchs chrono…), avec détection de boucles et dédoublonnage ;
- **Compteurs** : assets détectés, trouvés, manquants, non vérifiables ;
- **Tableau filtrable** (tous / manquants / trouvés / objets / splines /
  textures / autres) avec **recherche par nom** ;
- **Recherche intelligente des chemins** : règles réelles de résolution
  d'OMSI 2 (dossiers `Sceneryobjects\`, `Splines\`, `Texture\`,
  sous-dossiers `texture\` et `model\`…), puis recherche par nom de
  fichier dans tout le jeu — un chemin écrit différent n'est **pas**
  déclaré manquant tant que le fichier existe ailleurs ;
- **Double-clic ou menu contextuel** : ouvrir directement le dossier de
  l'asset dans l'explorateur ;
- **Exports** : TXT, CSV, Excel (.xlsx coloré), manquants uniquement,
  rapport détaillé de la map ;
- **Historique** des analyses précédentes et **réanalyse** en un clic ;
- Interface **entièrement en français**, thème sombre, fenêtre
  redimensionnable, barre de progression, thread d'analyse séparé.

## Télécharger l'exécutable (.exe)

Le plus simple : le workflow GitHub Actions **build-exe** compile
automatiquement l'exécutable Windows sur chaque push.

- **Releases** : [github.com/letrainjaune2026/omsi-asset-checker/releases](https://github.com/letrainjaune2026/omsi-asset-checker/releases)
  → télécharger `OMSI-Asset-Checker-win64.zip`, décompresser, lancer
  `OMSI-Asset-Checker.exe`. Aucun Python à installer.
- **Actions** : onglet *Actions* → run *build-exe* → *Artifacts* →
  `OMSI-Asset-Checker-win64`.

## Installation (à partir des sources)

Prérequis : [Python 3.10+](https://www.python.org/downloads/) avec
« Add Python to PATH » coché.

```bat
pip install -r requirements.txt
python main.py
```

## Compilation en .exe (Windows 10 / 11)

Le plus simple : double-cliquer sur **`build_exe.bat`** (il installe les
dépendances, lance les tests puis compile).

À la main :

```bat
pip install -r requirements.txt pyinstaller
pyinstaller --clean --noconfirm OMSI_Asset_Checker.spec
```

L'exécutable autonome est généré dans
`dist\OMSI-Asset-Checker\OMSI-Asset-Checker.exe` — à copier tel quel sur
n'importe quel PC Windows 10/11, **sans installer Python**.

## Utilisation

1. Au premier lancement, vérifiez le **dossier principal d'OMSI 2** dans
   l'onglet *Paramètres* (détection automatique de l'installation Steam
   habituelle ; sans dossier configuré, les assets sont signalés
   « Non vérifiables » en orange).
2. Onglet *Analyse* : glissez-déposez le `global.cfg` de la map
   (situé dans `OMSI 2\Maps\<VotreMap>\global.cfg`) ou cliquez
   « Parcourir », puis **« Analyser la map »**.
3. Consultez les résultats dans l'onglet *Résultats* : filtres, recherche,
   couleur par statut, clic droit → « Ouvrir le dossier de l'asset ».
4. Bouton **« Exporter… »** : TXT, CSV, Excel, manquants seuls, rapport détaillé.

## Formats OMSI 2 reconnus

L'analyse s'appuie sur les formats documentés du jeu :

- `global.cfg` et tuiles `tile_x_y.map` : **UTF-16 LE avec BOM**,
  blocs à mots-clés (`[map]`, `[object]`, `[spline]`, `[spline_h]`,
  `[splineAttachement]`, `[splineAttachement_repeater]`, `[attachObj]`,
  `[typ]` des patchs chrono, `[groundtex]`…) ;
- contenus ANSI (Windows-1252) : `.sco`, `.sli`, `model.cfg`, `.bus`,
  `.ovh`, `sound.cfg`, `.hum`, `.cti`, `.oft` ;
- `.o3d` **binaires** : extraction des noms de textures embarqués ;
- scripts `.osc`, listes de variables, `ailists.cfg`, `humans.txt`,
  `parklist_p*.txt` (collecte générique prudente, sans invention de
  références) ;
- fichiers conventionnels de map chargés par OMSI sans y être référencés
  (`ailists.cfg`, `humans.txt`, `parklist_p*.txt`, `Chrono\<date>\*.map`).

## Structure du projet

```
main.py                     Point d'entrée (GUI + mode console --cli)
app/
  models.py                 Types d'assets, statuts, résultats
  encoding.py               Décodage UTF-16 LE / ANSI des fichiers OMSI
  omsi_syntax.py            Format à mots-clés [keyword] + détection de chemins
  parsers.py                Parsers : global.cfg, tuiles, .sco, .sli, .bus,
                            sound.cfg, .o3d binaire, collecte générique
  resolver.py               Résolution des chemins + recherche par nom
  analyzer.py               Analyse en cascade (BFS), dédoublonnage, statuts
  exports.py                TXT / CSV / XLSX / rapport détaillé
  storage.py                Paramètres, détection OMSI 2, historique
gui/
  main_window.py            Fenêtre principale (navigation, tableau, exports)
  workers.py                Thread d'analyse (interface non bloquée)
  theme.py                  Thème sombre (QSS)
tests/                      51 tests (pytest) + jeu d'essai OMSI 2 réaliste
OMSI_Asset_Checker.spec     Compilation PyInstaller
build_exe.bat               Compilation en un double-clic
```

## Mode console

```bat
python main.py --cli "C:\...\OMSI 2\Maps\MaMap\global.cfg" --omsi "C:\...\OMSI 2" --export rapport --missing manquants.txt
```

## Tests

```bat
python -m pytest tests -q
```

Le jeu d'essai (`tests/fixtures/omsi/`) reproduit une mini-installation
OMSI 2 fidèle aux formats réels : encodages, tuiles, patchs chrono,
`.o3d` binaires, arborescence d'addons, assets volontairement manquants,
doublons et chemins mal orthographiés.
