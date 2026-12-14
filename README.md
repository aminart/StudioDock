# Studio Dock

Fenêtre Windows et Mac qui lance les applications UX installées sur le poste (SpecGen, AuditErgo, DocAnalyser, ConvertHub,
Mapline…),
affiche leur état et les arrête quand on la ferme. Aucune app n'est écrite dans son code : la liste, les textes,
les icônes et les tutoriels viennent du fichier `apps.json`.

## Pour une équipe : dossier partagé

Studio Dock lit la liste des apps dans un **dossier partagé** que vous gérez, y trouve leurs dernières versions et
les **copie sur le poste** de chacun : les apps ne sont jamais lancées depuis le partage.

```
<dossier partagé>\                      vous seule y écrivez
  catalogue.json                        apps proposées, textes, icônes, sous-dossier et mode de chacune
  icons\                                icônes référencées par le catalogue
  StudioDock\    StudioDock-0.2.0.exe   nouvelles versions de Studio Dock
  SpecGen\       SpecGenerator-1.1.0.exe  SpecGenerator-1.2.0.exe
  Audit\         AuditErgo-1.1.0.exe
  DocAnalyser\   DocAnalyser-2.0.0.exe
  Mapline\       Mapline_1.3.1_x64-setup.exe
  ConvertHub\    ConvertHub-0.4.0.exe
```

- **Publier une version** : déposer le nouvel exe dans le sous-dossier de l'app (les anciennes versions peuvent rester ;
  la plus récente est proposée). Chez chacun, la carte affiche « Version X disponible » ; les apps imposées à l'équipe
  (`"mode": "auto"`) sont mises à jour d'office quand elles ne sont pas lancées.
- **Montrer les nouveautés** : déposer aussi le `CHANGELOG.md` de l'app dans son sous-dossier (format
  [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/), sections `## [1.3.0] — 2026-12-08` puis `### Ajouté`,
  `### Corrigé`…), et le remplacer à chaque version. Sous « Mettre à jour », la carte propose « Voir les nouveautés » :
  toutes les versions entre celle installée et celle proposée. La fiche de l'app les affiche aussi, avec l'historique
  replié. Même chose pour Studio Dock (`StudioDock\CHANGELOG.md`). Sans CHANGELOG, rien ne change.
- **Ajouter une app** : Réglages › Préparer pour l'équipe › « + Ajouter une app » (fiche par formulaire, sans
  écrire de JSON), puis son exe dans son sous-dossier ; elle apparaît chez chacun dans « Disponibles pour vous »,
  avec le badge « Nouveau ». « Créer le catalogue » prépare un dossier vide avec les apps de la suite.
- **Retirer une app de la liste** : `"mode": "masque"`.
- **Tester une version beta** : la déposer avec `-beta` après le numéro (`SpecGenerator-1.3.0-beta.exe`, ou
  `-beta.2`, `-alpha`, `-rc`). Elle n'est proposée qu'aux postes qui ont coché « Recevoir les versions beta »
  (Réglages › Mon espace) ; les autres continuent de voir la dernière version stable. Une beta n'est jamais installée
  d'office, porte un bandeau « Beta » sur son icône, et la fiche de l'app propose « Revenir à la version stable ». Dès que la version
  finale (`1.3.0`) est déposée, elle passe devant la beta. Même chose pour Studio Dock (`StudioDock-0.9.0-beta.exe`).
  Une app entière encore en test : `"mode": "beta"` (« Testeurs seulement »). C'est de la discrétion, pas un contrôle
  d'accès : qui ouvre le dossier partagé voit les fichiers.
- **Mettre à jour Studio Dock** : déposer `StudioDock-X.Y.Z.exe` dans `StudioDock\` ; chacun voit « Studio Dock X.Y.Z
  est disponible » et le remplace d'un clic (redémarrage automatique). Sur Mac, le bandeau ouvre le dossier.
- **Partage inaccessible** (réseau, VPN) : les apps installées restent utilisables, les cartes s'affichent depuis une copie
  locale du catalogue ; installations et mises à jour reprennent quand le partage revient.

`catalogue.json` a le même format que `apps.json` (voir plus bas), avec trois champs en plus :

| Champ | Rôle |
|---|---|
| `source` | Sous-dossier du partage où sont déposées les versions de l'app (défaut : son `id`). |
| `mode` | `auto` : installée d'office chez tout le monde, ne peut pas être retirée ; `optionnel` (défaut) : chacun l'installe s'il veut ; `beta` : visible seulement des postes qui reçoivent les versions beta ; `masque` : retirée de la liste. |
| `studiodock.source` *(à la racine)* | Sous-dossier des versions de Studio Dock (défaut : `StudioDock`). |

### Deux dossiers distincts

| | Dossier partagé de l'équipe | Dossier d'installation |
|---|---|---|
| Qui le choisit | vous (un seul pour l'équipe) | chaque membre, sur son poste |
| Contenu | catalogue, icônes, exe déposés par vous | `StudioDock.exe` et `apps\<id>\` : les programmes copiés |
| Rôle | dépôt des versions ; rien n'y est lancé | Studio Dock et les apps sont lancés d'ici |

**Installation chez un membre (Windows)** : il ouvre `StudioDock.exe` depuis le sous-dossier `StudioDock\` du partage
(ou après l'avoir téléchargé). Studio Dock demande **dans quel dossier de son poste l'installer** — celui autorisé par
l'entreprise —, s'y copie, ajoute un raccourci « Studio Dock » au menu Démarrer et redémarre depuis ce dossier.
Ouvert depuis le partage, il retient aussi ce dossier partagé : rien d'autre à régler. Ensuite, rouvrir l'exe du
partage lance simplement la copie installée. Le dossier se change dans Réglages (« Changer de dossier ») : Studio Dock
et les apps installées y sont déplacés. Un dossier réseau ou situé dans le partage est refusé.

**Réglages préparés** : un fichier `studiodock.config.json` posé à côté de `StudioDock.exe` dans le partage pré-remplit
les réglages de chacun :

```json
{ "shared_folder": "\\\\serveur\\Equipe UX", "install_folder": "C:\\Users\\%USERNAME%\\Apps\\StudioDock" }
```

`install_folder` est seulement **proposé** : chacun confirme (ou change) au premier lancement. Les chemins acceptent
les variables (`%USERNAME%`, `$HOME`). Le dossier partagé se règle aussi dans Réglages. Sans dossier partagé, Studio
Dock utilise la liste locale `apps.json` (ci-dessous).

Les réglages de chacun sont dans `%LOCALAPPDATA%\StudioDock\config.json` (journaux dans `logs\`), hors du dossier
d'installation.

## Pour une équipe : dossier en ligne (SharePoint, Teams)

Quand le dossier de l'équipe n'existe qu'en ligne, protégé par la connexion de l'entreprise, et ne peut pas être
synchronisé sur les postes : **le navigateur télécharge, Studio Dock installe**. Studio Dock ne se connecte jamais au
site : il ouvre les bons liens dans le navigateur (la connexion de l'entreprise s'y fait toute seule), surveille le
dossier Téléchargements, vérifie ce qui y arrive (nom attendu, téléchargement terminé), le copie dans le dossier
d'installation puis le retire des Téléchargements. Rien n'est lancé depuis Téléchargements.

**Côté administratrice**

1. Gardez sur votre poste une **copie du dossier de l'équipe** (le kit) : `catalogue.json`, `icons/`, un
   sous-dossier par app avec son exe, et `StudioDock/`.
2. Mettez en ligne les sous-dossiers et leurs exe. Pour chaque dossier en ligne, « Copier le lien » avec l'accès
   « Personnes de votre organisation ».
3. Studio Dock → Réglages → **Préparer le catalogue** : choisissez votre copie locale ; Studio Dock lit la version de
   chaque exe, vous collez les liens (un par app, celui de Studio Dock et celui du catalogue), puis **Fabriquer le
   catalogue** : versions et liens sont écrits dans `catalogue.json` et `studio-dock-catalogue.zip` est créé à côté.
   Le `CHANGELOG.md` de chaque sous-dossier, s'il y en a un, part dans le zip : les membres voient les nouveautés.
4. Mettez en ligne `studio-dock-catalogue.zip`.

À chaque nouvelle version : déposez l'exe en ligne (et dans votre copie), refaites « Fabriquer le catalogue » et
remettez le zip en ligne.

**Chez un membre**

1. Il télécharge `StudioDock-x.y.z.exe` et `studio-dock-catalogue.zip`, **déplace l'exe dans le dossier autorisé**
   par l'entreprise (seul geste manuel) et l'ouvre : Studio Dock propose « Installer ici » et reste dans ce dossier.
2. Le catalogue présent dans Téléchargements est importé tout seul : les apps de l'équipe s'affichent.
3. **Installer** une app ouvre son dossier en ligne ; il clique sur Télécharger ; Studio Dock l'installe dès qu'elle
   arrive (la carte affiche « Téléchargement attendu… » en attendant).
4. **Vérifier les mises à jour** ouvre le catalogue en ligne ; une fois téléchargé, les cartes indiquent les mises à
   jour disponibles, installées de la même façon. Studio Dock lui-même se met à jour ainsi (bandeau en haut).

Limites : chaque installation ou mise à jour demande un clic de téléchargement ; les nouvelles versions ne sont
connues qu'après une vérification du catalogue ; les apps « imposées » ne s'installent pas toutes seules ;
les versions beta (`-beta`) ne sont pas reprises dans le catalogue fabriqué.

## Installation sans dossier partagé

1. Télécharger `StudioDock-X.Y.Z.exe` depuis la dernière release (ou le zip) et l'ouvrir.
2. Choisir le dossier d'installation proposé au premier lancement, par exemple `Documents\Studio Dock`.
3. Déposer l'exe de chaque app web dans `apps\<id>\` de ce dossier (bouton « Ouvrir le dossier » de chaque carte) :

```
Studio Dock\
  StudioDock.exe
  apps.json                    créé au premier lancement
  apps\
    specgen\SpecGenerator-1.1.0.exe
    audit-ergo\AuditErgo-1.1.0.exe
    docanalyser\DocAnalyser-2.0.0.exe
    converthub\ConvertHub-0.4.0.exe
  icons\                       (facultatif) icônes personnalisées
```

Un dossier par app : chaque app lit le `.env` posé à côté de son exe. Plusieurs versions peuvent cohabiter
(`SpecGenerator-1.1.0.exe`, `SpecGenerator-1.2.0.exe`) : la plus récente est lancée.
Les apps de bureau (Mapline) s'installent normalement : Studio Dock les retrouve dans « Applications installées ».

4. Lancer Studio Dock depuis le menu Démarrer.

La fenêtre utilise le moteur Edge WebView2, présent sur Windows 10 et 11. Les exe ne sont pas signés : au premier
lancement, Windows peut demander « Informations complémentaires » puis « Exécuter quand même ».

## Installation sur Mac

Studio Dock existe pour Mac Intel et Mac à puce Apple, macOS 12 (Monterey) ou plus récent. Pour savoir lequel
prendre : menu Pomme > « À propos de ce Mac », ligne « Processeur » (Intel) ou « Puce » (Apple M1, M2…).

1. Télécharger `StudioDock-X.Y.Z-mac-intel.zip` ou `StudioDock-X.Y.Z-mac-apple.zip` depuis la dernière release.
2. Double-cliquer sur le zip, puis glisser « Studio Dock » dans le dossier Applications.
3. Premier lancement : l'application n'est pas signée par Apple.
   - macOS 12 à 14 : clic droit (ou Ctrl + clic) sur Studio Dock > Ouvrir > Ouvrir.
   - macOS 15 et plus : l'ouvrir une fois, puis Réglages Système > Confidentialité et sécurité > « Ouvrir quand même ».
   - En dernier recours, dans le Terminal : `xattr -dr com.apple.quarantine "/Applications/Studio Dock.app"`.

Sur Mac, le dossier de Studio Dock (`apps.json`, `apps/`, `icons/`) est `~/Library/Application Support/StudioDock`
(bouton « Dossier de Studio Dock » en bas de la fenêtre) et les journaux sont dans `~/Library/Logs/StudioDock`.
Les apps web y attendent leur version Mac (`apps/specgen/SpecGenerator-1.1.0`, sans `.exe`), ou leur application Mac
(`DocAnalyser.app`, dans `apps/<id>/` ou dans Applications ; un alias Finder ne suffit pas) ; les applications Mac installées (Mapline) sont retrouvées dans Applications.

## Ce que fait Studio Dock

| | App web (SpecGen, AuditErgo, DocAnalyser, ConvertHub) | App de bureau (Mapline) |
|---|---|---|
| Lancer | `<exe> --port N --no-browser`, prête quand `GET /health` répond | Lance l'exe |
| Une fois lancée | **Ouvrir** (navigateur) et **Arrêter** | **Afficher** (fenêtre au premier plan) |
| État | `/health` sur son port | Processus présent |
| À la fermeture de Studio Dock | Arrêtée (sous Windows, même si Studio Dock plante : groupe de processus) | Continue |

Messages affichés sur la carte : exe introuvable (avec le dossier où le déposer), port pris par une autre application,
arrêt inattendu (fin du journal de l'app). Une app déjà lancée hors de Studio Dock est reconnue et peut être arrêtée.

Journaux : `%LOCALAPPDATA%\StudioDock\logs` sous Windows, `~/Library/Logs/StudioDock` sur Mac (un fichier par app,
plus `studiodock.log`).

## `apps.json`

Créé au premier lancement à partir de `resources/apps.default.json`. Un fichier invalide ne casse rien : la dernière
version valide reste affichée, avec l'erreur.

```json
{
  "apps": [
    {
      "id": "docanalyser",
      "name": "DocAnalyser",
      "kind": "web",
      "port": 8020,
      "ai": true,
      "exe": "DocAnalyser",
      "icon": { "file": "icons/docanalyser.svg", "style": "logo" },
      "tagline": "Des documents aux insights.",
      "description": "Texte de la fiche…",
      "points": ["Point clé 1", "Point clé 2"],
      "tutorial": [{ "title": "Étape", "text": "Détail" }],
      "links": [{ "label": "Documentation", "url": "https://…" }]
    }
  ]
}
```

| Champ | Rôle |
|---|---|
| `id` | Identifiant ; pour une app web, celui que renvoie son `/health` (`specgen`, `audit-ergo`, `docanalyser`). Nom du dossier `apps\<id>\`. |
| `kind` | `web` (contrat commun), `native` (app de bureau) ou `external` (app web d'un tiers : un exe qui s'ouvre sur localhost sans le contrat commun). |
| `address` | *(external, facultatif)* Adresse fixe de l'app, par exemple `http://localhost:5000`. Vide : Studio Dock trouve le port qu'écoute son processus au lancement. |
| `port` | App web : son port réservé (8010 SpecGen, 8501 AuditErgo, 8020 DocAnalyser, 8150 ConvertHub). |
| `exe` | Nom de l'exe sans `.exe` ni version (`SpecGenerator`). |
| `path` | *(facultatif)* Emplacement imposé, fichier ou dossier, relatif au dossier de Studio Dock. |
| `install_name` | *(native, facultatif)* Nom dans « Applications installées », si différent de `name`. |
| `ai` | L'app utilise des modèles d'IA : elle reçoit un modèle dans Réglages › Modèles d'IA. |
| `icon` | Fichier relatif au dossier de Studio Dock (sinon icône livrée) ; `style` : `logo` (l'image remplit la vignette avec son propre fond, cas des icônes de la suite) ou `symbole` (pictogramme posé sur un fond Night Navy). Carré, SVG ou PNG ≥ 256 px. |
| `tagline`, `description`, `points`, `tutorial`, `links` | Carte de l'accueil et fiche de l'app. |

### App web d'un tiers (`external`)

Pour un exe fait ailleurs qui s'ouvre dans le navigateur sur `localhost`, sans `--port` ni `/health` :

- il est copié dans `apps\<id>\` comme une app web, puis lancé tel quel (il ouvre souvent lui-même le navigateur) ;
- il s'arrête avec Studio Dock, et avec le bouton « Arrêter » de sa carte ;
- « Prête » dès que son adresse répond ; « Ouvrir » ouvre le navigateur sur cette adresse ;
- sans `address`, le port est détecté sur son processus au lancement. Une adresse fixe permet en plus de reconnaître
  l'app lancée hors de Studio Dock et de vérifier que son port est libre avant de la lancer.

Studio Dock ne peut pas savoir si elle est « occupée » (pas de `/health`). Pour aller plus loin, rendez-la compatible :

### Rendre une app web compatible

Le contrat commun, déjà en place dans SpecGen, AuditErgo et DocAnalyser :

- `--port N` : port imposé ; s'il est pris par une autre application, l'app s'arrête avec le **code 2** ;
- `--no-browser` : ne pas ouvrir le navigateur ;
- `--version` ;
- `GET /health` → `{"status": "ok", "app": "<id>", "name": "…", "version": "X.Y.Z"}`, dès que le serveur tourne.

## Modèles d'IA communs aux apps

Réglages › **Modèles d'IA** : les connexions aux modèles sont réglées une fois, sur ce poste, et toutes les apps
de la suite (`"ai": true` dans le catalogue) les reprennent. Même modèle que l'écran Réglages de DocAnalyser :

- **services d'IA** compatibles OpenAI (passerelle de l'entreprise, Mistral, OpenAI, Gemini…) : nom, adresse,
  clé facultative, certificat de l'entreprise facultatif, modèles, fenêtre de contexte, test avec diagnostic ;
- **modèles locaux avec Ollama** : détection d'Ollama, modèles installés, téléchargement d'un modèle de la
  bibliothèque d'Ollama, choix des modèles proposés aux apps (connexion « Ollama (ce poste) », sans clé) ;
- **modèle de chaque app** : un modèle par défaut, un autre pour une app donnée, ou « Configuration propre à
  l'app » (l'app garde ses propres réglages).

La clé est chiffrée avec le compte Windows (DPAPI) ; les apps, lancées sous le même compte, la déchiffrent. Elle
n'est jamais renvoyée à l'interface. Sur Mac, comme dans les apps, elle est seulement encodée.

Fichiers, dans `%LOCALAPPDATA%\StudioDock\ia` (Mac : `~/Library/Application Support/StudioDock/ia`) :
`connexions.json` (format 1) et `certificats/<id>.crt`. Studio Dock donne ce dossier aux apps qu'il lance
(variable `STUDIODOCK_IA`) ; une app lancée seule le trouve au même endroit.

**Côté app** : installer le paquet partagé **`studiodock-contrat`** ([`contrat/`](contrat/), module
`studiodock_ia`, bibliothèque standard seulement), épinglé sur le dernier commit de `contrat/`, dans son
`requirements.txt` :

```
studiodock-contrat @ https://github.com/aminart/StudioDock/archive/<commit>.zip#subdirectory=contrat
```

Pas de copie dans l'app : son workflow « Mises à jour de la suite » passe chaque jour au dernier état du contrat
(et à la dernière version de Night Navy) et ouvre une PR, tests passés. Puis, dans l'app, l'utiliser à la place de
ses propres réglages quand Studio Dock fournit une connexion :

```python
import studiodock_ia
choix = studiodock_ia.pour_app("monapp")   # connexion + modèle choisis pour l'app, ou None
if choix:
    base, cle, ca, modele = choix.connexion.api_base, choix.connexion.api_key, choix.connexion.ca_bundle, choix.model
toutes = studiodock_ia.connexions()        # toutes les connexions (app qui propose plusieurs modèles)
```

Ordre suivi par SpecGen, AuditErgo et DocAnalyser : fichier `.env` de l'app > Studio Dock > réglages de l'app.
Dans ces apps, on choisit au lancement un autre des modèles de Studio Dock (DocAnalyser : « Nouvelle analyse » ;
SpecGen et AuditErgo : champ « Modèle d'IA », envoyé dans l'en-tête `X-StudioDock-Model`), et leurs Réglages
fixent le modèle par défaut parmi ceux de Studio Dock.

### Modèle de transcription de l'équipe

Un modèle de transcription (faster-whisper, quelques centaines de Mo) est distribué comme une app : déposé une fois
par l'administratrice, installé chez chacun, sans aucun chemin à régler. Snappy Transcript l'utilise d'office.

1. Réglages › Préparer pour l'équipe › **Modèle de transcription** › « + Proposer un modèle » : nom affiché et
   sous-dossier (défaut `Modeles`). Le catalogue reçoit une section `transcription`.
2. Déposer dans ce sous-dossier le modèle compressé en .zip : le dossier qui contient `config.json` et `model.bin`
   (ou ces fichiers à la racine du zip), par exemple `faster-whisper-small-1.0.0.zip`.
3. Chez chacun, Studio Dock l'installe d'office depuis le dossier partagé, dans `modeles\transcription\` du dossier
   d'installation (déplacé avec lui), et le signale dans Réglages › Modèles d'IA › **Transcription audio**. Une archive
   avec un numéro plus grand remplace la précédente. **Catalogue en ligne** : le modèle a sa ligne dans « Fabriquer le
   catalogue » (lien, taille, empreinte) ; chacun clique sur « Télécharger », Studio Dock vérifie puis installe l'archive.

Une archive sans `config.json` ni `model.bin`, ou avec des chemins sortant du dossier, est refusée (message dans
Réglages, sans nouvelle tentative tant que l'archive n'a pas changé).

**Côté app** : `studiodock_ia.transcription()` donne `name`, `version` et `path` (dossier local du modèle), ou `None`.
Studio Dock l'écrit dans `ia/transcription.json` (format 1).

### Modèle d'identification des intervenants de l'équipe

Même circuit pour le pipeline pyannote qui permet à Snappy Transcript de savoir qui parle :
Réglages › Préparer pour l'équipe › **Modèle d'identification des intervenants** (sous-dossier par défaut
`Modeles-intervenants`, section `intervenants` du catalogue), archive .zip du dossier qui contient `config.yaml`,
`embedding/` et `segmentation/` (par exemple `pyannote-community-1-1.0.0.zip`). Installé dans `modeles\intervenants\`,
signalé dans Réglages › Modèles d'IA › **Identification des intervenants**.

**Côté app** : `studiodock_ia.intervenants()` (fichier `ia/intervenants.json`, format 1), ou `None`.

## Développement

```bash
cd frontend && npm ci && npm run build && cd ..
pip install -r backend/requirements-dev.txt
python backend/launcher.py --browser          # interface dans le navigateur, dossier « local/ » du dépôt
python backend/launcher.py --home C:\Essai    # autre dossier de Studio Dock
cd backend && python -m pytest -q
```

Interface en rechargement à chaud : `python backend/launcher.py --no-window` puis `cd frontend && npm run dev`
(http://localhost:5174, l'API est relayée vers le port 8040).

Structure : `backend/app/catalogue.py` (apps.json), `recherche.py` (trouver les exe et leur version),
`pilote.py` (lancer, suivre, arrêter), `winapi.py` (ce qui dépend de Windows), `main.py` (API) ;
`frontend/src/` (React, Tailwind, design system [Night Navy](https://github.com/aminart/Design-system-)).

## Versions

Le numéro de version vit dans le fichier `VERSION`, l'historique dans `CHANGELOG.md`.

Les PR de travail ne changent pas la version : leurs changements s'ajoutent à la section « Non publié » du
CHANGELOG. Pour publier :

1. Une PR « Version X.Y.Z » : `python scripts/bump_version.py patch|minor|major` (ou un numéro `X.Y.Z`) met à jour
   `VERSION`, `frontend/package.json` et date la section « Non publié » du CHANGELOG.
2. La fusionner sur `main` : c'est tout. Le workflow « Release » crée le tag **`vX.Y.Z`** et la release, avec les
   notes de la section du CHANGELOG, puis y joint `StudioDock-X.Y.Z.exe`, `StudioDock-X.Y.Z-windows.zip`,
   `StudioDock-X.Y.Z-mac-intel.zip` et `StudioDock-X.Y.Z-mac-apple.zip` (une vingtaine de minutes).

Ne pas créer le tag ni la release à la main : le workflow le fait, et un tag posé avant la fusion pointerait sur
l'ancienne version. En secours (workflow échoué, release supprimée) : onglet Actions › Release › *Run workflow*
publie la version de `main` si elle ne l'est pas déjà.
