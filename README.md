# ON VOUS RAPPELLE

**Plateformer de la galère.** Malo, développeur web, vient d'être remplacé par
une IA qui code en trois secondes. Il traverse guichets, offres pourries et
stages non payés pour décrocher LE grand entretien — face à
**RECROUTE-BOT v9**, l'IA recruteuse générée à partir de son propre CV.

Python + pygame, jouable sur Linux (et ailleurs), **sans navigateur**.
Graphismes et sons **entièrement générés par le code** : aucun asset, rien à
télécharger, le dépôt suffit.

- **20 niveaux longs** (198 à 234 tuiles) en 5 actes, **2 boss**, **118 CVs-or**
- **5 ennemis signatures** télégraphiés (un par acte) et **5 thèmes visuels**
- **~75 minutes** pour un parcours complet, plus la chasse aux CVs
- **Campagnes extensibles** : un fork « Supermarché » est livré en exemple
- **Paquets autonomes** Linux (~27 Mo) et Windows (~16 Mo), Python et pygame
  inclus, construits par `./packager.sh`
- Pensé pour une machine modeste (i3-3240, 8 Go, GT 730) : rendu léger, audio
  synthétisé en mémoire, zéro dépendance hors `pygame`

**Télécharger et jouer (Linux et Windows, sans rien installer) :
<https://houssenmoshine.itch.io/on-vous-rappelle>**

![Écran titre](captures/01-titre.png)

## Sommaire

- [Lancer le jeu](#lancer-le-jeu)
- [Comment jouer](#comment-jouer)
- [Ce qu'il y a dedans](#ce-quil-y-a-dedans)
- [À quel public](#à-quel-public)
- [Architecture](#architecture)
- [Tests](#tests)
- [Fabriquer les paquets de distribution](#fabriquer-les-paquets-de-distribution)
- [État du projet et limites](#état-du-projet-et-limites)
- [Licence](#licence)

## Lancer le jeu

### Versions prêtes à jouer (sans rien installer)

Pour Linux et Windows, des paquets autonomes sont fournis (construits par
`./packager.sh`, voir plus bas) : le joueur télécharge un zip (~27 Mo pour
Linux, ~16 Mo pour Windows), le décompresse, et lance `lancer.sh` ou
`Lancer le jeu.bat`. Python et pygame sont inclus, aucune installation n'est
nécessaire.

**Téléchargement : <https://houssenmoshine.itch.io/on-vous-rappelle>**
(les zips ne sont pas versionnés dans ce dépôt, trop lourds).

### Depuis les sources

Prérequis unique : **Python 3** et **pygame**.

```bash
# Debian / Ubuntu / Linux Mint
sudo apt install python3-pygame
```

Puis :

```bash
git clone https://github.com/HoussenMoshine/on-vous-rappelle.git
cd on-vous-rappelle
./lancer.sh
```

Sans cloner (si vous avez déjà les fichiers) :

```bash
python3 main.py
```

Options utiles (surtout pour développer ou tester un passage) :

```bash
python3 main.py --niveau 9                        # reprendre au niveau 9, s'il est débloqué
python3 main.py --liste-campagnes                 # campagnes disponibles
python3 main.py --campagne supermarche --niveau 1 # jouer le fork « Supermarché »
```

Sur Windows ou macOS, `pip install pygame` suffit, puis
`python main.py` depuis le dossier du jeu — ou utilisez directement le paquet
Windows ci-dessus, qui ne demande aucune installation.

La progression, les records de CVs-or et les meilleurs temps sont sauvegardés
dans `sauvegarde.json`, créé à côté des sources au premier lancement. Les
niveaux se débloquent en chaîne ; `--niveau` ne triche pas.

## Comment jouer

| Action | Clavier | Manette |
|---|---|---|
| Bouger | Flèches ou ZQSD / WASD | Stick gauche |
| Sauter (variable : relâcher = petit saut) | Espace, Z ou W | A |
| Glisser / s'accroupir (passer *sous* les guichets) | Bas ou S | Stick bas |
| Dash « relance de mail » (dès l'acte III) | Maj, X ou K | B |
| Lire un panneau | E | Y |
| Pause · Son on/off | Échap / P · M | Start (son : M au clavier) |
| Plein écran on/off | F11 ou Alt+Entrée | — |

Tout est rappelé en jeu : **Réglages → Commandes et combat** (et dans le menu
pause), avec les règles de combat. Le plein écran présente l'image 960×540 à
l'échelle de l'écran, avec des barres noires si le format diffère, et la
préférence est conservée.

![Écran Commandes](captures/03-commandes.png)

**La Motivation remplace les vies.** Un refus, un projectile, une chute : elle
baisse. Un café la remonte. À zéro, c'est le burn-out : retour au checkpoint
avec un message personnalisé. Les checkpoints sont des guichets à tamponner.

**Le combat tient en deux gestes** : sauter sur un ennemi (stomp) ou le
traverser en dash. Le dash détruit aussi les projectiles ; le classeur de
l'assistante bloque le stomp de face. Les boss encaissent plusieurs coups.
**Aucun ennemi n'est obligatoire** : l'esquive reste toujours valable.

Capacités débloquées en cours de route : glissade (acte II), dash (acte III).
En mode assisté (« stage payé », dans les Réglages) : +1 Motivation, plateformes
friables plus lentes et soin aux checkpoints.

## Ce qu'il y a dedans

| Acte | Décor | Niveaux | Ennemi signature |
|---|---|---|---|
| I — L'inscription | guichets numérotés, barrières de file | 1-1 → 1-4 | **Usager en colère** : charge télégraphiée, sauter par-dessus |
| II — Les offres de merde | fenêtres navigateur, badges, POSTULER | 2-1 → 2-4 | **Chasseur de têtes** : plongeon en diagonale, bouger après le tell |
| III — Le stage à la con | cubicules, post-its, néons qui vacillent | 3-1 → 3-4 | **Photocopieuse enragée** : rafales de 3 feuilles, puis vapeur |
| IV — Le grand entretien | lambris, horloge, tapis rouge | 4-1 → 4-4 | **Assistante** : classeur-bouclier, passer derrière ou dash |
| V — Le remplacement | baies serveurs, circuits au sol | 5-1 → 5-4 | **Drone-scan** : verrouille puis fonce, le dash l'évite |
| Fork — Supermarché | rayons, étiquettes, prix | S-1 | clients pressés (exemple d'extension) |

![Acte I](captures/04-acte1-guichets.png)
![Acte III](captures/06-acte3-stage.png)
![Boss final](captures/09-boss-final.png)

Côté sensation, le jeu ne fait pas semblant : flash rouge et tremblement à
chaque refus, vignettage qui pulse quand la Motivation s'effondre, tampon
sonore « REFUS ! », musique qui ralentit puis s'enterre… et à l'inverse squash
& stretch, traînée de fantômes pendant le dash, hit-stop sur les éliminations,
confettis, arpèges de combo qui montent, musique qui accélère pendant les boss.

Une campagne se choisit dans « Sélection des dossiers » avec `Tab`. Terminer un
fork ne débloque rien dans la campagne principale : les progressions sont
isolées.

![Sélection des dossiers](captures/02-selection.png)

## À quel public

**Pour qui c'est fait :**

- **Joueurs de plateformes 16-bit** (Mario, Mega Man, Celeste côté exigence)
  qui aiment un jeu où l'on meurt, où l'on recommence, et où le saut est un
  petit peu technique — saut variable, glissade, dash à maîtriser.
- **Adultes francophones** (18 ans et plus) qui ont connu la recherche
  d'emploi, les ATS, LinkedIn, les « nous gardons votre CV », les stages
  « formateurs » non payés, et qui acceptent l'humour noir là-dessus.
- **Gens de la tech** : développeurs, web, data, RH — les blagues sur
  l'automatisation, le remplacement par une IA et les process absurdes sont
  écrites pour eux. Le jeu est aussi lisible comme un exemple d'architecture
  pilotée par les données (voir plus bas).
- **Machines modestes et connexions lentes** : tout est généré par le code,
  aucun asset à charger, ça tourne sur un vieux i3 avec une GT 730, sans
  navigateur ni compte.

**Pour qui ce n'est pas fait :**

- **Les enfants** : pas de contenu graphique, mais le sujet (burn-out,
  précarité, mépris social) et le ton mordant ne sont pas pour eux.
- **Ceux qui veulent une histoire douce ou un jeu sans échec** : la difficulté
  est assumée, et le mode assisté la réduit sans la supprimer.
- **Les non-francophones** : la version originale est en français ; les
  dialogues sont le cœur du jeu et il n'y a pas de traduction.
- **Ceux qui cherchent un jeu fini au pixel près** : voir les limites
  ci-dessous. C'est une v1 publiée honnêtement, pas un blockbuster.

Durée : comptez **~75 minutes** pour finir les 5 actes, plus le temps de
chasser les 118 CVs-or et de battre les temps de référence affichés par niveau.

![Fork Supermarché](captures/10-fork-supermarche.png)

## Architecture

Le jeu est **entièrement écrit en texte** : chaque couche est une donnée ou un
registre, jamais un éditeur visuel. Ajouter du contenu ne demande de toucher au
moteur qu'en dernier recours.

| Fichier | Rôle |
|---|---|
| `levels.py` | **Les niveaux** : liste `LEVELS` (segments, panneaux, textes, thème, temps de référence) + les 5 thèmes |
| `segments.py` | **Les briques de niveau** : registre `SEGMENTS`, fonctions `seg_*(builder, x, difficulté)` |
| `dialogues.py` | **Les textes** : dict `DIALOGUES` + génériques par thème |
| `campaigns.py` | **Les campagnes** : registre, fusion des thèmes/dialogues/segments/ennemis d'un fork |
| `forks.py` | **Les forks actifs** : un import = une campagne livrée |
| `fork_supermarche.py` | Le fork d'exemple, commenté, à copier |
| `world.py` | Assemblage d'un niveau en grille + physique par tuiles |
| `entities.py` | Joueur, plateformes mobiles, projectiles, ennemis, boss |
| `rendering.py` | Tout le dessin procédural (tuiles, personnages, HUD, menus) |
| `game.py` | Boucle, états d'écran, entrées, progression |
| `config.py` | Constantes et réglages physiques (gravité, saut, dash…) |
| `audio_synth.py`, `saves.py` | Sons et musique synthétisés ; sauvegarde JSON versionnée |

Recettes rapides :

- **Un niveau** : une entrée dans `LEVELS`. Sélecteur, déblocage, records et
  temps s'adaptent tout seuls.
- **Un segment** : une fonction `seg_xxx(b, x, d)` + une entrée dans `SEGMENTS`.
  Calibrage sûr : trou ≤ 4 tuiles à plat (≤ 7 avec dash), montée ≤ 2 tuiles par
  marche, plafond de glissade à un rang au-dessus du sol.
- **Un dialogue** : une entrée dans `DIALOGUES`, référencée par les `panneaux`
  du niveau.
- **Un ennemi** : une classe `update(ctx)` dans `entities.py` + une entrée dans
  `ENEMY_CLASSES`, puis un appel dans un segment.
- **Une campagne entière** : un module qui appelle `register_campagne(...)`
  (thème, dialogues, segments, ennemis, niveaux), plus une ligne d'import dans
  `forks.py`. Aucune modification du moteur : progression isolée, sélection par
  `Tab`, écrans génériques. Guide complet :
  [`documentation/FORKS.md`](documentation/FORKS.md).

## Tests

```bash
python3 test_headless.py
```

Sans écran ni carte son, la suite construit les 20 niveaux **et ceux de chaque
fork**, vérifie la complétabilité par parcours en largeur, simule les entrées
clavier, teste la physique (saut, glissade, double dash, plateformes mobiles),
la sauvegarde par campagne, 150 frames par niveau avec rendu, les états des 5
ennemis signatures, les sons et les écrans d'aide. Elle doit finir sur
`TOUT EST OK`. La sauvegarde réelle n'est jamais touchée.

Les captures du README se régénèrent avec `python3 captures.py` (même
principe : pilote SDL factice, aucune fenêtre).

## Fabriquer les paquets de distribution

```bash
./packager.sh                 # Linux + Windows
ONLY=linux ./packager.sh      # un seul paquet
VERSION=1.0.1 ./packager.sh   # change les noms de fichiers
```

Le premier lancement télécharge ~62 Mo (Python 3.11 autonome pour Linux,
Python « embeddable » pour Windows, roue `pygame` 2.6.1) et les met en cache
dans `build/cache/` : les suivants ne re-téléchargent rien. Le script copie le
jeu, écrit un lanceur et un `LISEZ-MOI.txt`, allège le runtime (documentation,
tests et exemples de pygame, tcl/tk, pip, en-têtes, modules natifs inutiles),
puis produit dans `dist/` :

| Paquet | Contenu | Poids |
|---|---|---|
| `on-vous-rappelle-<v>-linux-x86_64.zip` | Python 3.11 + pygame + `lancer.sh` | ~27 Mo |
| `on-vous-rappelle-<v>-windows-x86_64.zip` | Python 3.11 + pygame + `Lancer le jeu.bat` | ~16 Mo |
| `SHA256SUMS.txt` | empreintes des deux zips | — |

Le paquet Linux est validé automatiquement : démarrage réel avec le Python
embarqué, puis la suite `test_headless.py` complète (368 contrôles) exécutée
dans le paquet. Le paquet Windows, lui, ne peut pas être testé sous Linux : le
premier lancement se fait sur une machine Windows — `Diagnostic.bat` ouvre une
console qui affiche les erreurs si rien ne se passe.

## Documentation

- [`documentation/HANDOFF.md`](documentation/HANDOFF.md) — état du projet,
  architecture, bugs corrigés, vérifications, dette technique et plan.
- [`documentation/FORKS.md`](documentation/FORKS.md) — créer des niveaux et des
  campagnes totalement différents.
- [`documentation/AMELIORATIONS-THEMES.md`](documentation/AMELIORATIONS-THEMES.md)
  — spécification des graphismes et ennemis par acte.

## État du projet et limites

Version **1.0** : jouable de bout en bout, suite de tests verte. Limites
connues, assumées et documentées :

- Les **menus** restent clavier/souris ; en jeu, la manette fonctionne
  entièrement (stick, A, B, Y, Start).
- **Windows** : le paquet est construit et vérifié (interpréteur, pygame,
  lanceurs) mais **jamais lancé sur une vraie machine Windows** — c'est le
  premier test à faire avant de l'annoncer.
- L'**équilibrage** des derniers actes (assistante, drone-scan, boss 4-4 et
  5-4) a été validé par tests automatisés et captures, pas encore par un
  playtest humain complet.
- Le fork « Supermarché » est une **démonstration d'extensibilité** (un niveau),
  pas une campagne équilibrée.

## Licence

[MIT](LICENSE). Faites-en ce que vous voulez, y compris vous en plaindre sur
LinkedIn.
