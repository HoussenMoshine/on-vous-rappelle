# HANDOFF — ON VOUS RAPPELLE

*Dernière mise à jour : 15 décembre 2026. Statut : **publié (v1.0)**,
suite headless verte (`TOUT EST OK`, **368 contrôles**). La session du 14 a
livré les deux chantiers reportés (`AMELIORATIONS-THEMES.md`), l'architecture
campagnes/forks (`documentation/FORKS.md`), l'aide en jeu et le correctif des
plateformes mobiles (bug n° 8). La session du 15 a publié le jeu sur GitHub
(dépôt dédié, README public, licence MIT, captures d'écran), l'a mis en avant
sur `houssenmoshine.github.io` et a construit les **paquets autonomes Linux
(27 Mo) et Windows (16 Mo)** avec `packager.sh`.*

## Résumé en 30 secondes

Plateformer 2D Python/Pygame, entièrement codé par IA, dessiné et sonorisé par
le code (zéro asset). Un chômeur (Malo, dev web remplacé par une IA) traverse
guichets, offres pièges et stages non payés pour affronter l'IA recruteuse
finale. **20 niveaux longs** (198–234 tuiles), **118 CVs-or**, 5 actes, 2 boss,
dialogues cyniques, sauvegarde, réglages, manette ; **5 ennemis signatures**
(un par acte) et **5 thèmes visuellement distincts**. Une **campagne fork**
« Supermarché » (S-1) sert de modèle d'extension. Le personnage **combat**
(stomp + dash) ou évite, au choix ; l'aide en jeu rappelle les commandes.
Cible : itch.io (page FR), machine modeste (i3-3240 / 8 Go / GT 730), Linux Mint.

```bash
cd on-vous-rappelle
./lancer.sh                                  # jouer
python3 main.py --liste-campagnes            # campagnes disponibles
python3 main.py --campagne supermarche       # lancer directement un fork
python3 test_headless.py                     # suite complète, doit finir sur TOUT EST OK
```

Dépôt public : <https://github.com/HoussenMoshine/on-vous-rappelle> — v1.0
publiée le 15 décembre 2026 (README public, licence MIT, captures
régénérables avec `python3 captures.py`). Voir « Session 5 — publication »
dans le plan des prochaines sessions pour ce qui reste à faire (itch.io,
exe Windows).

## Contenu livré

| Acte | Thème / mobilier | Niveaux | Ennemi signature |
|---|---|---|---|
| I | `pole` — guichets numérotés, barrières de file | 1-1 → 1-4 | **Usager en colère** (charge télégraphiée) |
| II | `offres` — fenêtres navigateur, badges, POSTULER | 2-1 → 2-4 | **Chasseur de têtes** (plongeon en diagonale) |
| III | `stage` — cubicules, post-its, néons qui vacillent | 3-1 → 3-4 | **Photocopieuse enragée** (rafales de 3 + vapeur) |
| IV | `entretien` — lambris, porte, horloge, tapis rouge | 4-1 → 4-4 | **Assistante** (classeur-bouclier) |
| V | `ia` — baies serveurs à LEDs, circuits au sol | 5-1 → 5-4 | **Drone-scan** (verrou + dash) |
| Fork | `supermarche` — rayons, étiquettes, prix | S-1 | clients pressés (marcheur) |

Mécaniques transverses : Motivation, checkpoints tamponnés, combos, dash,
glissade, musique réactive. Le **combat** repose sur deux gestes : sauter sur
un ennemi (stomp) ou le traverser en dash. Le dash détruit aussi les
projectiles ; le classeur de l'assistante bloque le stomp de face. Les boss
encaissent plusieurs coups. Aucun ennemi n'est obligatoire : l'esquive reste
toujours valable.

Nouveautés de cette session :

- **Graphismes thématiques** : couche midground par thème, variantes de tuiles
  (carrelage, moquette, parquet + tapis, circuits, dalles de rayon), décors
  posés par les segments (`comptoir`, `neon`, `postit`) interprétés selon le
  thème. Un thème inconnu retombe proprement sur un rendu générique.
- **Ennemis signatures** avec télégraphes lisibles et sons dédiés
  (`colere`, `vapeur`, `scan`, `shield`), sans coup caché.
- **Campagnes / forks** : progression isolée par campagne, déblocage par codes
  (branchements possibles), sélection par Tab, capacités déclarées par les
  données (`niveau(capacites=…)`), écrans intro/outro/victoire génériques.
- **Ramassable rare renommable** par thème (`or_nom`, ex. « Ticket »).
- **Aide en jeu** : écran « Commandes et combat » (clavier, manette, règles de
  combat, état du dash) accessible depuis les Réglages et le menu pause.
- **Retour explicite du dash verrouillé** : Maj avant le niveau 3-1, ou dans
  une campagne sans dash, affiche un message au lieu de ne rien faire.

## Décisions actées (ne pas rouvrir sans raison)

1. **Combat = stomp + dash**, pas de bouton d'attaque séparé. Les ennemis
   normaux ont 1 PV ; les boss plusieurs. L'esquive reste une option.
2. **Dash débloqué au niveau 3-1**, conservé ensuite ; absent des campagnes qui
   ne le déclarent pas (le fork supermarché). Décision confirmée par
   l'utilisateur (« parfait comme ça, du moment qu'il fonctionne »).
3. **Toutes les commandes sont dans Réglages → Commandes et combat** (et dans
   le menu pause) : c'est la référence, pas seulement le README.
4. **Progression isolée par campagne** ; un fork terminé ne débloque rien dans
   la campagne principale. Un fork s'active par un import dans `forks.py`.
5. **Zéro asset** : graphismes et sons synthétisés par le code. Aucun
   téléchargement lourd sans confirmation (contrainte bande passante).
6. **La campagne principale garde ses 20 niveaux** ; les forks vivent dans des
   modules séparés (`fork_*.py`).

## Architecture (où toucher quoi)

| Fichier | Rôle | Pour ajouter… |
|---|---|---|
| `levels.py` | 20 niveaux = données (`LEVELS`), 5 thèmes (`THEMES`), actes, `niveau()` | un niveau : une entrée |
| `campaigns.py` | registre des campagnes (`register_campagne`), fusion des registres | une campagne : voir FORKS.md |
| `forks.py` | liste des forks livrés (un import = un fork actif) | activer/désactiver un fork |
| `fork_supermarche.py` | fork d'exemple complet et commenté | modèle à copier |
| `segments.py` | Briques de niveau (`SEGMENTS`), `Builder` (sol, objets, décors, ennemis) | un segment : `seg_*(b, x, d)` + entrée |
| `dialogues.py` | Textes (`DIALOGUES`) + génériques par thème | un dialogue : une entrée |
| `world.py` | Assemblage tuiles + physique `move_entity` partagée | — |
| `entities.py` | Joueur, plateformes, ennemis, boss (`ENEMY_CLASSES`) | un ennemi : classe + entrée |
| `rendering.py` | Tout le dessin procédural, HUD, menus, midground thématique | un type de décor / visuel |
| `game.py` | Boucle, états, entrées, campagnes, progression, écrans d'aide | une règle de jeu |
| `config.py` | Tuning physique et constantes | régler saut/dash/gravité |
| `audio_synth.py` | Sons synthétisés + séquenceur (gamme par thème) | un son : `_mk(...)` |
| `saves.py` | Sauvegarde JSON par campagne (branches inconnues conservées) | un champ : avec défaut |
| `captures.py` | Captures du README (`captures/`), sans fenêtre : SDL `dummy` | rien (outil de documentation) |
| `packager.sh` | Paquets autonomes Linux/Windows dans `dist/` (runtime embarqué) | rien (outil de distribution) |

Calibrage segments (vérifié par la pratique) : trou ≤ 4 tuiles à plat
(≤ 7 avec dash enchaîné au saut), montée ≤ 2 tuiles par marche, plateforme
`G-4` atteignable au saut (131 px), plafond de glissade à 1 rang au-dessus du
sol. Tout segment commence et finit sur un sol continu, sauf franchissement
explicite.

## Ce qui a changé la session du 14 déc.

1. **Ennemis signatures** (5 classes dans `entities.py`, segments dédiés,
   rendu avec télégraphes, sons, `react_hit` pour le bouclier).
   Introduits dans les niveaux d'ouverture de leur acte, puis diffusés :
   1-2/1-4, 2-2/2-4, 3-2/3-3, 4-1/4-2, 5-1/5-2.
2. **Graphismes par thème** : `THEMES` gagne `meubles`/`musique`, midground
   dédié par thème, variantes de tuiles, décors `comptoir`/`neon`/`postit`.
3. **Campagnes/forks** : `campaigns.py`, `forks.py`, `fork_supermarche.py`,
   sauvegarde par campagne avec migration de l'ancien format, capacités et
   enchaînement pilotés par les données, sélection multi-campagnes, écrans
   génériques.
4. **Aide en jeu** : écran « Commandes et combat » (clavier, manette, règles de
   combat, état du dash), accessible depuis les Réglages et le menu pause. Le
   bouton Start de la manette met réellement en pause / reprend.
5. **Dash verrouillé expliqué** : Maj avant le niveau 3-1 affiche « Dash :
   débloqué au niveau 3-1 (acte III) » ; dans un fork sans dash, « Dash : non
   débloqué dans cette campagne ». L'aide affiche l'état réel (débloqué,
   verrouillé niveau 3-1, absent de la campagne).
6. **HUD** : libellé du ramassable rare par thème ; `COMBO` déplacé à droite
   pour ne plus chevaucher le titre du niveau.
7. **Tests** : `[5] Campagnes et forks` (tous les niveaux de toutes les
   campagnes, isolation des progressions, rendu du fork), `[6] Ennemis
   signatures` (états, bouclier face/dos/dash, projectile feuille) et
   `[7] Commandes et aide` (Réglages → aide, rendu, pause manette, messages de
   dash verrouillé).
8. **Playtest (correctifs suivants)** : plateformes mobiles rendues solides
   (voir bug n° 8) et **plein écran F11 / Alt+Entrée** : le dessin reste en
   surface logique 960×540, présentée à l'échelle de l'écran avec barres
   noires si besoin (`Game._present`, `_fit_rect`, `_to_logical` pour la
   souris) ; préférence `settings.fullscreen` sauvegardée et réappliquée au
   lancement. Couvert par `[4]` (movers) et `[7]` (bascule, letterbox,
   conversion souris).

## Ce qui a changé cette session (15 déc. — publication)

1. **Dépôt public dédié** : <https://github.com/HoussenMoshine/on-vous-rappelle>
   (public, MIT, thème/topics pygame/python/platformer/linux/satire/french).
   Ancien état : le dossier vivait non suivi dans le dépôt `jeux`. Ce dernier
   l'ignore désormais (`on-vous-rappelle/` dans son `.gitignore`) et son README
   pointe vers le dépôt dédié — plus de risque de commit d'un dépôt imbriqué.
2. **README public réécrit** (l'ancien était une doc interne avec chemins
   `Jeux/…`) : pitch, 7 captures, installation (`python3-pygame`), lancement
   `./lancer.sh`, options CLI, commandes clavier/manette, Motivation/combat,
   contenu par acte, **section « À quel public »** (pour qui / pas pour qui,
   ~75 min), architecture et recettes d'extension, tests, limites, licence.
   Créé aussi : `LICENSE` (MIT) et `.gitignore` (`sauvegarde.json`,
   `sauvegarde.json.tmp`, `__pycache__`).
3. **`captures.py`** (nouveau, à la racine) : génère les 10 captures du README
   sans fenêtre ni carte son (pilotes SDL `dummy`, sauvegarde temporaire dans
   `/tmp/opencode`). Titre, sélection, commandes, un point par acte, boss final
   (joueur téléporté dans l'arène), fork supermarché. Sortie dans `captures/`
   (960×540, ~350 Ko au total), donc versionnée avec le dépôt.
4. **Portfolio `houssenmoshine.github.io`** : carte mise en avant en tête de la
   grille « Tous mes projets » (classe `.carte-large` : capture à gauche, texte
   à droite, empilée sous 44 rem ; `.carte-vignette` en 16/9), vignette
   `images/on-vous-rappelle.png`, badge « Nouveau », lien vers le dépôt.
5. **Exactitude et affichage** : le total réel est **118 CVs-or** (le 119 des
   docs était faux) ; l'écran « Sélection des dossiers » affiche désormais
   `n/total CV` au lieu du libellé ambigu « n or au total », avec le total de la
   campagne calculé une seule fois (`Game._cv_total_campagne`, cache mémoire).
6. **Vérification** : suite relancée après ces changements →
   `TOUT EST OK`, **368 contrôles** inchangés.
7. **Paquets autonomes** (`packager.sh`, voir la section dédiée) : zips Linux
   et Windows avec Python 3.11 + pygame 2.6.1 embarqués, validés côté Linux
   par la suite complète.

## Paquets autonomes (`packager.sh`, 15 déc.)

Objectif : le joueur télécharge, décompresse, lance — sans Python ni pygame
installés. Deux cibles, deux runtimes officiels :

| Paquet | Runtime embarqué | Lanceur | Poids |
|---|---|---|---|
| `dist/on-vous-rappelle-<v>-linux-x86_64.zip` | python-build-standalone 3.11.18 (build `install_only_stripped`) | `lancer.sh` (→ `python/bin/python3 main.py`) | **27 Mo** (79 Mo décompressé) |
| `dist/on-vous-rappelle-<v>-windows-x86_64.zip` | Python 3.11.9 « embeddable » officiel | `Lancer le jeu.bat` (→ `python\pythonw.exe`) + `Diagnostic.bat` | **16 Mo** (32 Mo décompressé) |

Choix techniques et pourquoi :

- **Pas de PyInstaller** : il ne cross-compile pas (il faut l'OS cible), et
  l'embarquement direct du runtime donne un résultat plus petit, plus lisible
  (`python/` à côté du jeu) et sans extraction temporaire au lancement.
  Aucune compilation, donc aucun besoin de Wine ni de VM Windows.
- **Python 3.11 partout** : même ABI que la roue `pygame` 2.6.1 (cp311), et
  interpréteur plus récent que le 3.10 de la machine de dev.
- **Windows** : `python311._pth` réécrit en `python311.zip / . / Lib\site-packages`
  (sans ça, pas de pygame) ; la roue est dézippée dans `Lib/site-packages` ;
  `pythonw.exe` évite la console, `Diagnostic.bat` la remontre pour déboguer.
- **Allègement** : suppression de `pygame/docs` (9 Mo), `tests`, `examples`,
  tcl/tk (11 Mo), pip/setuptools, en-têtes, `config-*` et de modules natifs
  inutiles (`_sqlite3`, `_dbm`, `_ssl`, `_curses`, `readline`, `_lzma`…).
  La `libpython3.11.so` partagée est retirée : le binaire est lié
  statiquement. Gain : 95 Mo → 67 Mo de runtime Linux, et un zip -9.
- **Cache** : `build/cache/` garde les 4 archives (runtime Linux, runtime
  Windows, deux roues pygame) ; relancer `./packager.sh` ne re-télécharge
  rien. `dist/` et `build/` sont dans `.gitignore`.
- **Validation automatique** : le script exécute `lancer.sh --liste-campagnes`
  avec le Python embarqué, puis copie `test_headless.py` dans le paquet et
  lance la **suite complète** avec l'interpréteur embarqué → 368 contrôles OK
  à chaque build. Le zip est relu pour vérifier qu'il ne contient ni
  `sauvegarde.json`, ni `__pycache__`, ni tests, ni captures.
- **Empreintes** : `dist/SHA256SUMS.txt` est régénéré à chaque build.

Limite : le paquet Windows n'est **pas exécutable sous Linux**. Structure
vérifiée (interpréteur, DLL SDL de pygame, `_pth`, lanceurs), mais le premier
lancement réel doit se faire sur Windows.

## Bugs corrigés pendant la création (à ne pas régresser)

1. **Entrées clavier (critique)** : `pygame.key.get_pressed()` s'indexe par
   **keycode** (`pressed[K_LEFT]`). Énumérer le wrapper donne des indices de
   scancodes SDL (0–511) sans rapport avec les `K_*` → toutes les touches de
   jeu mortes, menus/Échap seuls fonctionnels. Corrigé par `_keys_down()` +
   booléens d'impulsion précédents ; couvert par `test_entrees_clavier()`.
2. **Dash à usage unique** : `dash_timer` passait à −0,01 et la condition
   `not self.dash_timer` restait fausse à vie. Corrigé (`<= 0` + clamp).
3. **Plateformes inatteignables** : hauteur de saut initiale 115 px < montée
   `G-4` (120 px). Saut relevé à 705 px/s (≈131 px), plateformes fautives
   redescendues, trou de dash élargi à 7 tuiles.
4. **Audio** : appels `_mix()` avec des buffers bruts au lieu de tuples
   `(buffer, offset)` → `ValueError` au démarrage. `_mix` tolère les deux.
5. **Rendu** : `draw.line` à 4 valeurs, `Board.get_width` inexistant,
   constantes non importées, zoom par `blit` → `transform.scale`,
   `crumble_shake` non initialisé, `on_ground` écrasé par les sous-pas.
6. **Nommage `Builder.decor`** : la méthode `decor()` masquait l'attribut liste
   `decor`. Renommée `deco()` ; les segments appellent désormais
   `deco`/`comptoir`/`neon`/`postit`.
7. **Dash apparemment mort (UX)** : la touche Maj était bien lue, mais la
   capacité verrouillée ne produisait aucun retour avant 3-1. Corrigé par le
   message en jeu + l'état affiché dans l'aide ; couvert par `[7]`. Ce n'était
   pas une panne de la touche (vérifié en simulant Shift).
8. **Plateformes mobiles traversées (playtest 2-2)** : `move_entity()`
   ne connaît que les tuiles, et l'ancien test de pose dans `game.py`
   exigeait déjà `on_ground` (venu d'une tuile) pour déclarer la
   plateforme sous les pieds. Au-dessus d'une fosse, le joueur ne
   devenait jamais `on_ground` : il traversait le mover visuel et
   tombait dans le vide, sans jamais déclencher le transport. Corrigé
   par une résolution d'atterrissage dans `game.py` (surface d'un seul
   côté, même tolérance de 2 px que les tuiles `=` : franchissement du
   haut en retombant, traversée en sautant dessous, `land` synthétisé).
   Couvert par `[4]` (mover_h 2-2 et mover_v 2-4 : chute, transport,
   saut et repose) ; balayage des 12 movers de toutes les campagnes OK.

## Vérifications effectuées

- `test_headless.py` : **TOUT EST OK**, **368 contrôles** — construction des
  20 niveaux + du fork, BFS de complétabilité, entrées clavier simulées,
  physique (saut, glissade, double dash, plateformes mobiles), sauvegarde
  par campagne (migration + isolation + aller-retour), 150 frames simulées
  + rendu par niveau, rendu du fork, états des 5 ennemis signatures, tous
  les sons, écrans d'aide et
  messages de dash verrouillé.
- Captures relues : les 5 actes, les 5 ennemis (dont télégraphes `tell` /
  `verrou`), le boss final, la sélection multi-campagnes, le fork supermarché,
  les Réglages, l'écran Commandes (clavier/manette/combat), le menu pause et
  le message de dash verrouillé. Chaque acte se reconnaît sans lire le HUD.
- Performance mesurée (update + rendu, headless, machine cible) :
  **8,6 ms** (boss final), **10,8 ms** (4-1 entretien), **8,4 ms** (fork
  supermarché) — sous le budget de 12 ms, marge sous les 16,7 ms du 60 fps.
- Test utilisateur réel : déplacement, fluidité et sons confirmés ; le retour
  sur Maj a permis de corriger le silence du dash verrouillé.
- Publication (15 déc.) : captures régénérées par `captures.py` et relues une
  par une (titre, sélection, commandes, 5 actes, boss final, fork) ; README
  public rendu sur GitHub (vignettes en HTTP 200) ; page du portfolio
  vérifiée en 1100 px et 480 px avant et après déploiement Pages, vignette et
  CSS servis en production.

## Limites connues et dettes

- **Playtest humain d'équilibrage non terminé** : les ennemis signatures n'ont
  été validés que par tests d'états et captures. À jouer en priorité :
  l'assistante (4-1/4-2), le drone-scan (5-1/5-2) et les boss 4-4 / 5-4.
  Anciens points ouverts : tourelles enchaînées, boss final.
- **Menus à la manette incomplets** : le stick et A/B/Y servent en jeu, Start
  met en pause, mais la navigation dans les menus (titre, sélection, réglages,
  aide) reste clavier/souris. À traiter en session 2 (voir plan).
- **Publication itch.io non faite** : le dépôt GitHub est public depuis le
  15 déc. et les zips Linux/Windows sont prêts dans `dist/`, mais ils ne sont
  pas encore téléversés sur une page itch.io.
- **Paquet Windows jamais lancé** : construit et inspecté, pas exécuté sur une
  machine Windows. À tester avant de l'annoncer.
- **Boss arena contournable au bord** : la grille `X` fait 120 px, sautable
  (131 px) ; la sortie reste verrouillée tant que le boss vit — simple zone
  de repli, pas de finish triché. À durcir éventuellement.
- **Reskins paramétrés d'ennemis** (vitesses/PV par thème via le spec) non
  faits : les signatures couvrent le besoin de variété par acte.
- Le fork supermarché est un **niveau d'exemple**, pas une campagne équilibrée
  ni jouée : il démontre l'extensibilité.
- `sauvegarde.json` est créé dans le dossier du jeu dès le premier chargement
  de niveau ; sans danger mais à exclure des archives.

## Plan des prochaines sessions

Ordre proposé : jouer et corriger avant de packager ; le contenu ensuite.
Chaque session se termine par `python3 test_headless.py` → « TOUT EST OK ».
La session 5 (dépôt GitHub, README public, captures, portfolio) est faite ;
la session 3 se réduit donc au packaging et à la page itch.io, qui dépendent
du playtest de la session 1.

| Session | Objectif | Priorité | État |
|---|---|---|---|
| 1 | Playtest et équilibrage | 1 (bloquant) | à faire |
| 2 | Manette complète dans les menus | 2 | à faire |
| 3 | Packaging Linux/Windows + itch.io | 3 | paquets prêts, page itch.io à faire |
| 4 | Finir le fork ou créer un branchement | 4 | à faire |
| 5 | Dépôt GitHub, README public, captures, portfolio | 3 | **fait le 15/12** |

### Session 1 — Playtest et équilibrage (priorité 1, bloquant pour publier)

Objectif : aucun dégât inévitable, chaque ennemi signature lisible et juste,
boss finissables sans chance excessive.

- [ ] Jouer les 20 niveaux d'affilée (sauvegarde réelle ou profil de test).
- [ ] Pour chaque signature (1-2, 2-2, 3-2, 4-1, 5-1), noter : lisible ?
      évitable ? punition juste ? trop-plein d'ennemis ? temps au par ?
- [ ] Rejouer les passages signalés : tourelles enchaînées, 3-3, 4-4, 5-4.
- [ ] Ajuster uniquement les constantes en tête de classe (`entities.py`) :
      vitesses, télégraphes, cadences, portées. Éviter de déplacer les
      niveaux sauf nécessité.
- [ ] Consigner les réglages retenus dans ce HANDOFF (section « Équilibrage »).
- [ ] Relancer la suite ; vérifier qu'aucune largeur de segment n'a changé.

Critères de sortie : parcours complet terminé, aucun blocage, aucun boss
impossible, suite verte, captures des passages modifiés.

### Session 2 — Manette complète et confort des menus (priorité 2)

Objectif : jouer et naviguer entièrement à la manette, cohérent avec l'aide.

- [ ] Lire le stick/D-pad dans les menus avec zone morte et répétition.
- [ ] A = valider, B = retour, Start = pause/reprendre (déjà partiel).
- [ ] Parcourir titre, sélection (campagnes + niveaux), réglages, aide, pause,
      outro/victoire.
- [ ] Mettre à jour l'écran Commandes (une ligne « menus »).
- [ ] Tester par événements simulés dans `test_headless.py` (section dédiée).
- [ ] Ne pas casser les entrées clavier/souris existantes.

Critères de sortie : aucune action de menu indisponible à la manette ; pas de
double déclenchement ; suite verte.

### Session 3 — Packaging et publication itch.io (priorité 3, réseau)

Objectif : archives propres, paquet Windows vérifié, page FR.

- [x] Script `packager.sh` : zips Linux et Windows sans `sauvegarde.json`, ni
      `__pycache__`, ni fichiers de test ; lanceurs exécutables.
- [x] Tester l'archive Linux dans un dossier vierge (`/tmp/opencode/essai-linux`)
      puis lancer la suite complète avec le Python embarqué (368 contrôles).
- [x] Runtimes embarqués plutôt que PyInstaller : aucun téléchargement lourd
      (55 Mo de runtimes + roues, mis en cache), aucune compilation.
- [ ] **Tester le paquet Windows sur une vraie machine Windows** (ou VM
      prêtée) : premier lancement, `Diagnostic.bat` en cas de problème,
      manette et audio.
- [ ] Rédiger la page itch.io FR à partir du README public (pitch, public
      visé, contrôles, « zéro asset », configuration minimale) et des images
      de `captures/` — les deux existent déjà depuis le 15/12.
- [ ] Publier la version 1.0 sur itch.io (canaux `linux` et `windows`,
      `butler` ou téléversement web) et noter le numéro dans ce fichier
      (le dépôt GitHub, lui, est publié en v1.0 depuis le 15/12).

Critères de sortie : archive qui démarre ailleurs, sauvegarde absente,
instructions de contrôle identiques à l'écran Commandes.

### Session 4 — Contenu : fork complet ou branchement réel (priorité 4)

Deux options, à trancher au début de la session.

**Option A — finir le fork supermarché** (3 niveaux, 1 boss) :

- [ ] S-2 « La caisse » (tapis, files, prix qui changent) ;
- [ ] S-3 « La réserve » (boss : le gérant ou le rayon surgelé) ;
- [ ] dialogues et victoire de campagne dédiés ;
- [ ] tests : BFS des 3 niveaux, progression isolée, écran de victoire.

**Option B — branchement réel dans la campagne principale** :

- [ ] un niveau à deux sorties (choix explicite, pas un simple `suivant`) ;
- [ ] deux niveaux suivants, puis convergence ;
- [ ] `codes_debloques` déjà prêt : vérifier qu'aucun chemin ne bloque l'autre ;
- [ ] test : les deux branches sont jouables et débloquent la convergence.

Critères de sortie (A ou B) : tout se construit, BFS vert, sauvegarde
compatible, documentation FORKS/HANDOFF à jour.

### Backlog non planifié (idées, à ne pas commencer sans demande)

- Remapping des touches et volume par canal.
- Accessibilité : taille de texte, contraste, mode sans tremblement (déjà un
  réglage), option « dash dès le début » (décision contraire actuelle).
- Nouveaux ennemis ou variantes paramétrées par thème.
- Traductions (la VO est française).
- Mode speedrun / chronos par niveau.

## Reprise rapide (prochaine session)

1. `python3 test_headless.py` → « TOUT EST OK » avant toute modification.
2. `./lancer.sh` : jouer 1-1, 3-1 (dash), une signature de chaque acte, puis
   ouvrir Réglages → Commandes et combat pour vérifier l'aide.
3. Attaquer la session 1 : playtest et notes d'équilibrage — c'est la seule
   dette bloquante avant une page itch.io.
4. Après toute modification visuelle : `python3 captures.py` puis relire les
   images de `captures/` (elles sont versionnées et servent au README public
   comme à la carte du portfolio).
5. Pour un nouveau fork : lire `documentation/FORKS.md`, copier
   `fork_supermarche.py`, l'ajouter à `forks.py`.
6. Publication : le dépôt dédié est la référence (`git push` sur `main`) ;
   le dossier `jeux` ne le suit plus. La carte du portfolio vit dans
   `houssenmoshine.github.io` (`index.html` + `styles.css`, `.carte-large`).
7. Distribution : `./packager.sh` (cache dans `build/cache/`) produit
   `dist/*.zip` + `SHA256SUMS.txt` ; tester le zip Windows avant tout
   téléversement itch.io.
