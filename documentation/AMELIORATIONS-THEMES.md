# Améliorations reportées — graphismes thématiques et ennemis par thème

*Spécification rédigée le 13 décembre 2026. **Implémentée le 14 décembre 2026**
(voir `HANDOFF.md` pour l'état, `FORKS.md` pour l'extension). Ce document
reste la référence de conception : les cases cochées disent ce qui est livré,
les notes en italique ce qui a été tranché à l'implémentation.*

## 1. Graphismes distincts par thème — ✅ livré

Objectif : chaque acte doit se lire à l'œil en une capture. C'est le cas :
captures relues pour les 5 actes.

### Par thème

| Thème | Signature livrée | État |
|---|---|---|
| `pole` (acte I) | Fenêtres de guichet numérotées, barrières de file (poteaux + sangle), sol carrelage clair, néon « GUICHET n° » clignotant | ✅ |
| `offres` (acte II) | Fenêtres de navigateur flottantes, boutons « POSTULER », badges de notification rouges, lignes de contenu qui changent | ✅ |
| `stage` (acte III) | Cubicules et cloisons, post-its jaunes, néons blafards qui vacillent, plantes, sol moquette mouchetée | ✅ |
| `entretien` (acte IV) | Lambris bois, grande porte, horloge murale géante, tapis rouge en bande sur le haut du sol | ✅ |
| `ia` (acte V) | Baies serveurs à LEDs animées, circuits lumineux au sol, scanlines, palette violet/cyan | ✅ |

*Les piles de formulaires et la pluie de likes en parallaxe lointaine n'ont
pas été ajoutées : les couches retenues suffisent à distinguer les actes et
respectent le budget de performance. Faciles à ajouter dans
`rendering._draw_midground` si souhaité.*

### Points d'accroche (réalisés)

- `levels.THEMES` : champs `meubles`, `musique`, `or_nom` optionnels — pure
  donnée, aucun impact sauvegarde. ✅
- `rendering.draw_background` : appelle `_draw_midground(surf, world, cam_x,
  t, horizon)` qui branche sur `theme["meubles"]` (`guichets`, `navigateurs`,
  `cubicules`, `salon`, `serveurs`, `rayons`, repli `generique`). ✅
- Décors de segments : `Builder.deco/comptoir/neon/postit`, conversion en
  pixels dans `world.LevelData` (champs libres conservés), dessin dans
  `rendering._draw_decor_theme` selon le thème. ✅
- `rendering.draw_tiles` : variantes par thème (joints de carrelage, moucheture
  de moquette, parquet + tapis rouge, circuits, dalles de rayon) et par hash
  `(tx, ty)`. ✅
- Contraintes : culling conservé, aucune allocation lourde par frame (les
  scanlines sont des lignes, les surfaces cachées déjà en place). Budget
  mesuré après chantier : **8,4–10,8 ms/frame** (cible < 12 ms). ✅

*Un thème inconnu (fork) est toléré : `world.LevelData` fabrique un thème
générique, le mobilier retombe sur des bureaux, la musique sur une gamme
dérivée du nom. C'est ce qui permet à un fork de tourner avant d'avoir son
art.*

## 2. Ennemis spécifiques au thème — ✅ livré

Un ennemi signature par acte, comportement lisible nouveau, introduit dans
le niveau d'ouverture puis diffusé.

| Acte | Ennemi | Comportement livré | État |
|---|---|---|---|
| I `pole` | **Usager en colère** | Patrouille ; à moins de 185 px devant le joueur : **tell** 0,35 s (tremble, `!`, son) puis charge à 252 px/s ; s'arrête au bord des trous/murs ; fin de charge = 0,85 s essoufflé (vulnérable). Se contourne au saut. | ✅ |
| II `offres` | **Chasseur de têtes** | Vol stationnaire ; **tell** 0,4 s avec ligne de visée pointillée vers la position verrouillée, recule puis **plonge en diagonale** (330 px/s), remonte à son poste. | ✅ |
| III `stage` | **Photocopieuse enragée** | Tourelle fixe : **rafales de 3 feuilles** (projectile `feuille`), puis **vapeur** 0,9 s (fenêtre de passage), recharge. Voyant et son de charge avant la rafale. | ✅ |
| IV `entretien` | **Assistante de Mᵐᵉ Dartmouth** | Marcheuse **classeur-bouclier devant** : `react_hit` bloque le stomp frontal (rebond, son `shield`) ; mortelle par derrière ou en dash. | ✅ |
| V `ia` | **Drone-scan** | **Verrouille** le joueur (faisceau + réticule, 0,6 s, son `scan`) puis **dash** vers la position verrouillée ; le dash du joueur l'évite et le détruit au passage. | ✅ |

### Garde-fous respectés

- Un seul nouvel ennemi à la fois, testé dans le niveau d'introduction de son
  acte avant diffusion. ✅ (1-2 → 1-4, 2-2 → 2-4, etc.)
- Conventions : 1 PV, stomp = rebond, dash = dégâts, **tell** avant toute
  attaque, aucun coup caché. ✅
- Anciens ennemis conservés en soutien (walker/turret/drone restent présents
  dans les actes tardifs). ✅

### Ordre réellement suivi

1. Classes et constantes d'équilibrage dans `entities.py`. ✅
2. Segments dédiés (`seg_colere`, `seg_chasseur`, `seg_photocopieuse`,
   `seg_assistante`, `seg_scan`) de même largeur que leurs donneurs. ✅
3. Rendu avec télégraphes distincts + sons (`colere`, `vapeur`, `scan`,
   `shield`). ✅
4. Tests d'états automatisés (`[6] Ennemis signatures`). ✅

*Les « reskins paramétrés » (vitesses/PV différenciés par thème via le spec)
n'ont pas été nécessaires : les signatures apportent la variété demandée.*

## 3. Critères d'acceptation

- ✅ `python3 test_headless.py` vert : les nouveaux types sont construits
  dans les niveaux concernés, leurs états sont testés, le BFS reste inchangé
  (les ennemis ne sont pas des obstacles de grille).
- ✅ Captures de chaque acte : le thème est reconnaissable sans lire le HUD.
- ⏳ Aucun niveau ne devient impossible au playtest humain : **reste à faire**
  (les motifs sont calibrés et les tests de construction passent, mais les
  signatures doivent être jouées, en particulier l'assistante et le scan).
- ✅ Budget performance mesuré : 8,4–10,8 ms/frame < 12 ms.
- ✅ Documentation mise à jour dans la même session (HANDOFF, ce fichier,
  README, FORKS.md).

## Hors périmètre de ce chantier

Playtest d'équilibrage complet, packaging Windows/itch.io : sujets séparés,
listés dans `HANDOFF.md` (« Limites connues et dettes »).
