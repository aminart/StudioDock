# Historique des versions de Studio Dock

Format : [Keep a Changelog](https://keepachangelog.com/fr/1.1.0/) ; numéros : [versionnage sémantique](https://semver.org/lang/fr/).

## [Non publié]

### Ajouté

- ConvertHub rejoint les apps de la suite : sa fiche, son icône (rose) et son port réservé (8150) sont dans la liste
  par défaut, et « Préparer pour l'équipe » crée son sous-dossier `ConvertHub` avec les autres. App web sans IA : elle
  met les documents au format qu'attendent SpecGen, DocAnalyser et Mapline, sans connexion.

## [0.10.0] — 2026-12-11

### Ajouté

- Réagencer « Mes applications » : glisser une carte pour la déplacer, ou passer par son menu ⋮ (« Déplacer en
  premier », « vers la gauche »…). L'ordre est retenu sur ce poste (réglages du poste), un message permet d'annuler, et
  « Rétablir l'ordre d'origine » revient à l'ordre du catalogue. Une app ajoutée ensuite se place à la fin.
- Nouveautés des mises à jour : un `CHANGELOG.md` déposé à côté des versions d'une app (ou de Studio Dock) dans le
  partage est lu par Studio Dock. « Voir les nouveautés », sous « Mettre à jour », montre toutes les versions entre
  celle installée et celle proposée ; la fiche de l'app les affiche aussi, avec l'historique replié. « Préparer la mise
  en ligne » met ces fichiers dans `studio-dock-catalogue.zip` pour le catalogue en ligne.

## [0.9.0] — 2026-12-03

### Ajouté

- Versions beta : un exe nommé `…-1.3.0-beta.exe` (ou `-alpha`, `-rc`) déposé dans le partage n'est proposé qu'aux
  postes qui ont coché « Recevoir les versions beta » (Réglages › Mon espace), y compris pour Studio Dock lui-même.
  Une beta ne s'installe jamais d'office, porte un bandeau « Beta » sur son icône, et la fiche de l'app permet de revenir à la
  version stable. Nouveau mode de catalogue « Testeurs seulement » (`"mode": "beta"`) : une app visible seulement
  des testeurs.

### Corrigé

- Un exe `…-1.3.0-beta.exe` déposé dans le partage n'est plus pris pour la version 1.3.0 et n'est plus installé
  d'office chez toute l'équipe.
- Contrat partagé : `contrat/` devient le paquet `studiodock-contrat` (module `studiodock_ia`), installé par les apps
  depuis GitHub au lieu d'en garder une copie.
- Workflow « Mises à jour de la suite » : chaque jour, passe à la dernière version de Night Navy (et, dans les apps,
  du contrat) et ouvre une PR, tests passés. Logique commune à toutes les apps : `suite-mises-a-jour.yml`.

### Modifié

- Publication automatique : fusionner sur `main` une PR qui change de version (`scripts/bump_version.py`) crée le
  tag, la release (notes tirées du CHANGELOG) et y joint l'exe Windows et les zips Mac. Les autres PR ne publient
  rien. Plus de tag ni de release à créer à la main.

## [0.8.5] — 2026-11-29

### Corrigé

- « Ouvrir » (et « Afficher ») montre que ça charge : le bouton passe à « Ouverture… » avec un indicateur et ne se
  reclique pas pendant que le navigateur apparaît. Les clics répétés n'ouvrent plus un onglet de plus chacun.

## [0.8.4] — 2026-11-29

### Corrigé

- Mac : une app web livrée en application Mac (`DocAnalyser.app`) est trouvée et lancée, qu'elle soit déposée dans
  `apps/<id>/` ou installée dans Applications. Un alias Finder déposé à la place du programme est ignoré : il
  provoquait l'erreur « errno 8 » au lancement.

## [0.8.3] — 2026-11-28

### Sécurité

- L'API locale refuse les commandes envoyées par un autre site ouvert dans le navigateur : une page piégée pouvait
  changer de catalogue, installer et lancer un programme, modifier les réglages. Seule l'interface de Studio Dock
  (et le lanceur, sans navigateur) peut encore le faire.
- Nom d'hôte limité à 127.0.0.1 / localhost (« DNS rebinding » : un site pouvait lire les réponses de l'API).
- En-têtes : pas d'affichage de Studio Dock dans une page tierce, pas de lecture de ses fichiers depuis un autre site.

## [0.8.2] — 2026-11-26

### Corrigé

- Le tutoriel d'accueil s'affiche bien à la première installation, même quand l'équipe impose des apps : Studio
  Dock les installait d'office dès qu'il voyait le dossier de l'équipe, et le tutoriel, réservé aux postes sans app,
  n'apparaissait jamais. Seules les apps choisies par la personne, ou une connexion d'IA déjà enregistrée, indiquent
  désormais un poste déjà en service.
- Fin du tutoriel : une app cochée qui ne peut pas s'installer est signalée sur « C'est prêt », avec la raison,
  au lieu d'être ignorée sans rien dire (il fallait la réinstaller depuis sa carte sans savoir pourquoi). Le
  tutoriel reste affiché jusqu'à ce qu'on le quitte, même quand une app s'installe entre-temps.
- Chaque installation d'app, lancée, refusée ou en échec, est notée dans studiodock.log (« Signaler un problème »).

## [0.8.1] — 2026-11-26

### Corrigé

- Cliquer sur Studio Dock alors qu'il est déjà ouvert (par exemple réduit dans la barre des tâches) ramène sa
  fenêtre au premier plan, au lieu d'ouvrir l'interface en plus dans le navigateur. Un double-clic pendant
  l'ouverture n'ouvre plus le navigateur non plus.

## [0.8.0] — 2026-11-26

### Ajouté

- Modèle de transcription de l'équipe : déclaré dans Préparer pour l'équipe (section `transcription` du catalogue),
  déposé en .zip dans le dossier partagé, installé d'office chez chacun (ou téléchargé par le navigateur avec un
  catalogue en ligne, puis vérifié). Visible dans Réglages › Modèles d'IA › Transcription audio. Les apps le lisent
  avec `studiodock_ia.transcription()` (contrat mis à jour) : Snappy Transcript n'a plus de chemin à régler.
- Modèle d'identification des intervenants de l'équipe (pipeline pyannote, pour savoir qui parle), distribué de la
  même façon : section `intervenants` du catalogue, archive .zip contenant `config.yaml`, `embedding/` et
  `segmentation/`, installée dans `modeles\intervenants\`. Visible dans Réglages › Modèles d'IA › Identification des
  intervenants. Les apps le lisent avec `studiodock_ia.intervenants()`.

## [0.7.0] — 2026-11-24

### Ajouté

- Nouveau type d'app « App web d'un tiers » (`external`) : un .exe fait ailleurs qui s'ouvre dans le navigateur sur
  localhost, sans le contrat commun.
  - Studio Dock le copie comme une app web et le lance tel quel. Il l'arrête avec le bouton « Arrêter » et quand on
    ferme Studio Dock, après confirmation comme les autres.
  - « Prête » dès que l'app répond. « Ouvrir » ouvre le navigateur sur son adresse.
  - Adresse facultative dans le formulaire du catalogue : vide, Studio Dock trouve tout seul le port de l'app au
    lancement. Une adresse fixe permet de vérifier que le port est libre et de reconnaître l'app lancée à côté.

## [0.6.2] — 2026-11-21

### Modifié

- Cases à cocher et boutons radio aux couleurs de Night Navy, en clair comme en sombre : contour gris foncé,
  coché en bleu marine (coche blanche, point central pour les radios), survol en bleu, anneau de focus du design
  system au clavier. Ils remplacent les contrôles par défaut de Windows, partout dans Studio Dock (Mon espace,
  tutoriel, Modèles d'IA, fiches du catalogue).
- Design system Night Navy 1.2.1 (au lieu de 1.0.0) : ce style des cases et des radios vient désormais du design
  system, commun à SpecGen, AuditErgo et DocAnalyser.
- Tutoriel allégé :
  - Bienvenue : textes des points raccourcis.
  - Applications de l'équipe : trois choix côte à côte aux libellés courts, et le bouton « Continuer ».
  - Modèles d'IA : introduction plus courte.
  - C'est prêt : une confirmation, les apps qui s'installent et un seul rappel, sans les cartes d'exemple. Le pied
    de page n'a plus « Passer le tutoriel ». Ses boutons deviennent « Visite guidée » et « Voir mes applications ».
- « Je gère le catalogue de l'équipe » (Réglages › Mon espace) est décoché par défaut sur tous les postes, même
  ceux qui ont déjà préparé un catalogue : la personne qui le tient le coche une fois pour retrouver l'onglet
  « Préparer pour l'équipe ».

## [0.6.1] — 2026-11-20

### Modifié

- Réglages › Mon espace en deux parties : « 1 · Mes applications » (votre dossier sur ce poste, avec le dossier
  de chaque app) et « 2 · Les applications de l'équipe », avec le choix dossier réseau Windows (par défaut) ou
  dossier en ligne ; la source utilisée est signalée, et choisir le dossier en ligne retire le dossier réseau.
- L'onglet « Préparer pour l'équipe » n'apparaît que pour la personne qui tient le catalogue : case « Je gère le
  catalogue de l'équipe » dans Réglages › Mon espace (cochée d'office si un dossier de préparation a déjà servi).
  Les autres membres ne voient que Mon espace et Modèles d'IA.
- Le lien « Dossier d'installation » quitte le pied de page : votre dossier se présente et s'ouvre dans
  Réglages › Mon espace › Mes applications.
- Mise à jour d'une app : un seul bouton « Mettre à jour · 1.4.0 », en couleur d'accent, sous les boutons de la
  carte et à côté de « Lancer » sur la fiche (fini le bouton « ↻ 1.4.0 » sans verbe et le bandeau jaune). La ligne
  d'état garde l'état de l'app (« Prête », « Ouverte ») au lieu d'afficher « Mise à jour disponible ».
- Le bouton ■ des cartes porte son libellé « Arrêter ».
- « Journaux » devient « Signaler un problème » : le dossier des journaux s'ouvre et Studio Dock dit quels
  fichiers envoyer (studiodock.log et celui de l'app).
- Mots plus courants : « s'ouvre dans le navigateur » et « application Windows » au lieu de « app web » et
  « app de bureau », « Pas encore publiée » au lieu de « Indisponible », « Installée à votre demande »,
  « Version 1.3.0 (1.4.0 disponible) ». Les chemins longs sont abrégés à leurs deux derniers dossiers
  (chemin complet au survol).
- Fiches par défaut : l'étape « Vérifiez la connexion au modèle » de SpecGen, AuditErgo et DocAnalyser renvoie à
  Réglages › Modèles d'IA de Studio Dock. « En bref » indique le modèle utilisé par l'app, avec un lien
  « Changer ».
- Le bouton « Réglages » de l'en-tête montre qu'on est dans les réglages.
- « Ouvrir » et « Afficher » prennent le même style que « Lancer » : un seul bouton principal par carte.
- Accueil : les pastilles de résumé passent sous le titre ; « 1 mise à jour : SpecGen » mène à la carte et à son
  bouton « Mettre à jour ». Les apps de l'équipe sans version publiée ne prennent plus une carte : une ligne
  « Bientôt dans l'équipe : Mapline » les regroupe.
- Modèles d'IA : sections numérotées dans l'ordre où on les règle (1 · Services d'IA, 2 · Ollama, 3 · Modèle
  utilisé par les apps) ; le choix des modèles n'apparaît qu'une fois un service ou Ollama réglé.
- Préparer pour l'équipe : avec le dossier réseau, l'étape « Catalogue en ligne » est repliée derrière
  « Publier aussi un catalogue en ligne… » ; elle reste ouverte pour un catalogue en ligne.
- Mon espace : les liens vers la visite et le tutoriel sont regroupés dans un bloc « Aide » en bas de page, et la
  case « Je gère le catalogue de l'équipe » est présentée comme option avancée.
- Les exemples de saisie (chemins, liens) sont écrits sous les champs, et le texte indicatif des champs passe
  au contraste AA.

### Corrigé

- Une app web occupée (longue génération, gros document) était arrêtée par Studio Dock avec « … ne répond pas
  après 120 secondes » : le délai de 120 s, prévu pour le démarrage, s'appliquait aussi après, dès qu'un contrôle
  de /health tardait. Une app démarrée n'est plus jamais arrêtée parce qu'elle tarde à répondre : sa carte
  indique « Ouverte · occupée ». Le contrôle attend aussi plus longtemps (2 s au lieu de 0,6 s).

### Ajouté

- Fermer Studio Dock alors que des apps web sont ouvertes demande d'abord : « Réduire Studio Dock » (proposé
  d'office, les apps continuent) ou « Tout fermer ». Sans app ouverte, la fenêtre se ferme comme avant.
- Tutoriel en cinq étapes : le dossier de vos applications est rappelé dans « Bienvenue ». Le formulaire de
  connexion à l'IA y est réduit à l'adresse, la clé, le certificat de l'entreprise (.crt) et les modèles ; nom et
  fenêtre de contexte sont dans « Plus d'options ». Sans nom, le service prend celui de son serveur.
- Confirmation avant d'arrêter une app, de la mettre à jour pendant qu'elle est ouverte, ou de la retirer de ce
  poste. Pour le retrait, la boîte dit ce qui part (le programme) et ce qui reste (documents, historique,
  réglages).
- Menu ⋮ des cartes au clavier : focus sur le premier choix à l'ouverture, flèches haut et bas, Début, Fin,
  Échap rend le focus au bouton.
- Tutoriel de première connexion, qui fait toute la configuration : ce qu'est Studio Dock, où sont vos
  applications (votre dossier), où sont celles de l'équipe (dossier réseau Windows, dossier en ligne ou plus tard),
  la connexion aux modèles d'IA (service de l'entreprise avec test, ou modèles Ollama du poste), les premières
  apps à installer (cochées, installées à la fin du tutoriel), et comment se servir des cartes. Il s'affiche tant qu'aucune app n'est installée et qu'il n'a pas été vu ; il se
  revoit depuis le pied de page (« Revoir le tutoriel ») ou Réglages › Mon espace.
- Visite guidée de l'accueil, sans rien régler : un projecteur passe sur les vrais éléments (carte d'une app, sa
  fiche, ses boutons, le menu ⋮, les apps disponibles, Réglages, le pied de page) avec une bulle d'explication ;
  les éléments absents sont sautés ; clavier ← → et Échap. Elle se relance à tout moment (« Visite guidée » en
  bas de page, Réglages › Mon espace) et se propose à la fin du tutoriel, qui reste celui de la première connexion.
- Journal de session (logs\studiodock.log) : démarrages et arrêts de Studio Dock, lancement de chaque app, arrêt
  imprévu d'une app avec la fin de son journal, erreurs non rattrapées ; plantages brutaux dans plantages.log.
  Le journal d'une app est gardé au lancement suivant (<app>.precedent.log).

## [0.6.0] — 2026-11-19

### Ajouté

- Préparer pour l'équipe › Applications : le catalogue de l'équipe s'édite par formulaire, sans écrire de JSON.
  « Créer le catalogue » le crée avec les apps de la suite (fiches, icônes, un sous-dossier par app) ; chaque app
  se modifie (nom, type, IA, mode pour l'équipe, icône importée, accroche, description, points forts, prise en
  main, liens), s'ajoute, se déplace ou se retire. Identifiant, programme, sous-dossier et port libre sont déduits
  du nom. Chaque enregistrement est validé avant d'écrire catalogue.json (copie de la version précédente en
  catalogue.json.bak). Fonctionne pour le dossier partagé Windows (changements visibles tout de suite) comme
  pour la copie locale du catalogue en ligne.

### Modifié

- Le dossier partagé Windows de l'équipe (lecteur réseau, par exemple Q:) se règle à nouveau dans Réglages ›
  Mon espace. Quand il est réglé, il passe avant le catalogue en ligne.

## [0.5.0] — 2026-11-17

### Ajouté

- Réglages › Modèles d'IA : connexions aux modèles réglées une fois et reprises par toutes les apps de la suite
  (SpecGen, AuditErgo, DocAnalyser). Même modèle que DocAnalyser : services compatibles OpenAI avec clé chiffrée,
  certificat de l'entreprise, modèles et test de connexion. Modèles locaux avec Ollama : détection, modèles
  installés, téléchargement d'un modèle, choix des modèles proposés. Modèle par défaut, modèle propre à une app,
  ou configuration propre à l'app. Les apps lisent ces réglages avec `contrat/studiodock_ia.py`.

## [0.4.2] — 2026-11-12

### Modifié

- Réglages séparés en deux onglets : « Mon espace » (ce poste uniquement : lien du catalogue, dossier
  d'installation) et « Préparer pour l'équipe » (le catalogue publié pour tous). Chaque onglet rappelle la portée
  de ce qu'on y modifie.
- Le dossier partagé Windows est désactivé pour l'instant : l'équipe n'a pas d'emplacement réseau commun et
  utilise le catalogue en ligne. Un dossier réglé auparavant reste retirable.
- L'en-tête reste visible au défilement.

## [0.4.1] — 2026-11-09

### Corrigé

- Catalogue en ligne : une app pouvait être installée à partir d'un fichier encore en cours d'écriture (copie par
  l'Explorateur, qui garde la date d'origine), d'où « Could not load PyInstaller's embedded PKG archive » au
  lancement. Studio Dock attend désormais que plus aucun programme n'écrive dans le fichier, vérifie que la copie est
  complète, et contrôle la taille et l'empreinte (SHA-256) du fichier publié, ajoutées au catalogue par « Fabriquer
  le catalogue ». Un fichier incomplet ou différent est signalé sur la carte et n'est pas installé.

## [0.4.0] — 2026-11-09

### Ajouté

- Catalogue en ligne, pour une équipe dont le dossier n'existe qu'en ligne (SharePoint, Teams) : le navigateur
  télécharge, Studio Dock installe. Le catalogue (`studio-dock-catalogue.zip`) est importé dès qu'il arrive dans
  Téléchargements ; « Installer » et les mises à jour ouvrent le dossier en ligne de l'app, puis Studio Dock copie
  l'exe téléchargé dans le dossier d'installation et le retire des Téléchargements. « Vérifier les mises à jour »,
  mise à jour de Studio Dock lui-même par le même chemin.
- Écran « Préparer le catalogue » (Réglages) : versions lues dans une copie locale du dossier, liens des dossiers en
  ligne, fabrication de `studio-dock-catalogue.zip`.
- Premier lancement : un exe déjà posé dans un dossier de ce poste (hors Téléchargements et dossier partagé) y reste,
  sans copie ni redémarrage.

## [0.3.1] — 2026-11-09

### Corrigé

- Windows : Studio Dock pouvait planter en redémarrant juste après son installation (ou après une mise à jour),
  avec « No module named '_multiprocessing' » : la nouvelle copie réutilisait le dossier temporaire de l'ancienne,
  effacé à sa fermeture. Les programmes lancés par Studio Dock (lui-même, les apps) démarrent désormais avec un
  environnement propre.

### Modifié

- Bouton Réglages de l'en-tête : icône en roue crantée.

## [0.3.0] — 2026-11-08

### Modifié


- Refonte visuelle de l'accueil : cartes plus compactes (4 par ligne), phrase d'accroche sur deux lignes, état en
  langage courant (Ouverte, Prête, Mise à jour disponible, À installer), une seule action principale et un bouton de
  mise à jour à côté. L'app ouverte est encadrée. Pastilles de résumé en haut de page. Fiche, dossier et retrait
  dans le menu ⋮ de chaque carte.
- Fiche d'une app : bandeau avec pastille d'état, fonctionnalités en blocs, encart « En bref » en langage simple,
  détails techniques (adresse, emplacement, journaux) repliés.
- Logo de l'en-tête contouré pour rester visible sur fond blanc.

## [0.2.0] — 2026-11-07

### Ajouté

- Windows : dossier d'installation choisi par chaque membre, distinct du dossier partagé. Au premier lancement, Studio
  Dock demande où s'installer, s'y copie, ajoute un raccourci au menu Démarrer et redémarre depuis ce dossier ; les apps
  y sont installées dans `apps\<id>\`. Ouvert depuis le partage, il retient le dossier partagé. Réglages : « Changer de
  dossier » déplace Studio Dock et les apps. Dossier réseau ou dans le partage refusé. `install_folder` dans
  `studiodock.config.json` propose un dossier par défaut.
- Nouvelles icônes de la suite : Studio Dock (exe Windows, app Mac, en-tête, onglet) et icônes des apps du
  catalogue (SpecGen sarcelle, AuditErgo vert, DocAnalyser violet, Mapline bleu), en tuiles pleines (`style: logo`).
  Script `scripts/fabriquer_icones.py` pour régénérer les `.ico` et `.icns`.
- Fenêtre Windows Studio Dock (pywebview) : accueil « Mes applications » et fiche de chaque app avec sa prise en main.
- Apps web (contrat commun : `--port`, `--no-browser`, `/health`) : Lancer, Ouvrir, Arrêter ; arrêt de toutes les apps
  lancées à la fermeture de Studio Dock, même en cas de plantage.
- Apps natives (ex. Mapline) : détection de l'installation Windows, lancement, mise au premier plan.
- Liste des apps dans `apps.json` à côté de l'exe (créé au premier lancement) ; exe rangés dans `apps\<id>\`,
  plusieurs versions côte à côte acceptées (la plus récente est lancée).
- Messages : app introuvable (avec le dossier où déposer l'exe), port occupé, arrêt inattendu avec la fin du journal.
- Design system Night Navy, mode clair et sombre.
- Catalogue d'équipe : `catalogue.json` dans un dossier partagé réglé dans Studio Dock (écran Réglages, ou
  `studiodock.config.json` livré à côté de l'exe). Les apps sont copiées depuis le sous-dossier de chaque projet vers
  `apps\<id>\` sur le poste, jamais lancées depuis le partage ; installation, mise à jour (arrêt de l'app si lancée)
  et retrait ; apps `auto` installées et mises à jour d'office, `optionnel` dans « Disponibles pour vous » avec le badge
  « Nouveau », `masque` cachées ; copie locale du catalogue quand le partage est inaccessible.
- Mise à jour de Studio Dock depuis le sous-dossier `StudioDock\` du partage : remplacement de l'exe et redémarrage
  (Windows) ; sur Mac, ouverture du dossier.
- Version Mac : « Studio Dock.app » pour Mac Intel et Mac à puce Apple (macOS 12 et plus), dossier dans
  `~/Library/Application Support/StudioDock` ; applications Mac retrouvées dans Applications.

### Corrigé

- Exe Windows : lecture de la version d'un exe sans numéro dans son nom (la liste des apps renvoyait une erreur dès
  qu'un tel exe était dans le dossier partagé).
