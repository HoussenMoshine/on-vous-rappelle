# Créer un fork — niveaux et campagnes totalement différents

*Écrit le 14 décembre 2026, en même temps que l'implémentation. Le fork
d'exemple `fork_supermarche.py` est la référence vivante de ce document :
tout ce qui est décrit ici y est utilisé.*

## Principe

Le jeu est découpé en **campagnes**. Une campagne est une suite de niveaux
avec sa progression sauvegardée, son thème, ses dialogues, ses segments et
ses ennemis. La campagne `principal` contient les 20 niveaux historiques
(`levels.py`) ; un **fork** est une campagne supplémentaire, indépendante :
terminer le fork ne débloque rien dans la campagne principale, et
inversement.

```
campaigns.py          registre des campagnes (register_campagne)
forks.py              liste des forks livrés : un import = un fork actif
fork_supermarche.py   exemple complet et commenté
levels.py             niveaux + thèmes de la campagne principale
segments.py           briques de niveau (registre SEGMENTS)
dialogues.py          textes (registre DIALOGUES + génériques par thème)
campaigns.py          fusionne les registres d'un fork dans les tables communes
```

Le moteur (`game.py`) ne connaît que l'interface « campagne » : liste de
niveaux, déblocages, niveau suivant. Il n'y a **rien à modifier dans le
moteur** pour ajouter un fork.

## Fork minimal (données seules)

Un fork peut ne fournir qu'un thème, des dialogues et des niveaux, en
réutilisant tous les segments existants :

```python
# fork_exemple.py
from campaigns import register_campagne
from levels import niveau

THEME = {
    "nom": "Mon univers", "ciel": (30, 30, 40), "mur": (50, 50, 70),
    "sol": (70, 70, 90), "sol_haut": (110, 110, 140),
    "accent": (220, 140, 60), "affiches": ["AFFICHE 1", "AFFICHE 2"],
}

register_campagne(
    "exemple", "Mon fork", "Description courte",
    [niveau("X-1", "Premier niveau", 0, "mon_theme",
            ["flat_sign", ("gap", 1), ("walker", 1), "checkpoint", "flat"],
            ["mon_dialogue"],
            ("Narrateur", ["Bienvenue dans mon fork."]),
            "Niveau terminé. On continue.", 120, "Sortir")],
    themes={"mon_theme": THEME},
    dialogues={"mon_dialogue": ("Panneau", ["Un texte."])},
    generiques={"mon_theme": [("Fallback", ["Texte de repli."])]},
    victoire="mon_dialogue",
)
```

Puis une ligne dans `forks.py` : `import fork_exemple  # noqa: F401`.

C'est tout : le niveau apparaît dans « Sélection des dossiers » (Tab pour
changer de campagne), avec sa progression propre.

## Champs de `niveau()`

| Champ | Rôle |
|---|---|
| `code` | identifiant unique (affiché dans le HUD et la sélection) |
| `titre`, `acte` | texte ; `acte` est un index libre (0 = pas d'acte nommé) |
| `theme` | clé de thème ; non enregistrée = thème générique (le niveau tourne quand même) |
| `chunks` | liste de segments : `"nom"`, `("nom", diff)` ou `("nom", {"diff": n, ...})` |
| `panneaux` | clés de `DIALOGUES`, dans l'ordre des panneaux du niveau |
| `intro`, `outro` | `(locuteur, [lignes])` respectivement `str` |
| `par` | temps indicatif en secondes |
| `objectif` | libellé affiché au-dessus de la sortie |
| `capacites` | ex. `["slide"]` / `["dash"]` : débloquées à ce niveau **et conservées** ensuite |
| `suivant` | code du niveau suivant (branchement) ; `None` = ordre de la liste |
| `boss_defaite` | clé de dialogue jouée à la mort du boss du niveau |
| `campagne` | renseigné automatiquement par `register_campagne` |

`suivant` permet déjà des embranchements (deux sorties = deux niveaux) :
placez un `boss_arena`/`desordre` qui définit `b.exit`, ou plusieurs niveaux
qui pointent vers le même `suivant`.

## Thème : champs facultatifs

| Champ | Défaut | Effet |
|---|---|---|
| `nom` | — | affiché dans l'intro si le niveau n'a pas d'acte |
| `ciel`, `mur`, `sol`, `sol_haut`, `accent` | — | palette |
| `affiches` | `["DOSSIER EN COURS"]` | slogans des affiches |
| `meubles` | `generique` | couche midground : `guichets`, `navigateurs`, `cubicules`, `salon`, `serveurs`, `rayons` |
| `musique` | dérivé du nom | index de gamme (0–4) pour le séquenceur |
| `or_nom` | `CV` | libellé du ramassable rare dans le HUD/menus |

Un thème inconnu est **toléré** : `world.LevelData` fabrique un thème
générique et le mobilier retombe sur des bureaux. Un fork peut donc être
testé avant d'avoir son thème.

## Segments dédiés

Un fork peut ajouter ses propres briques sans toucher au moteur :

```python
from config import GROUND_ROW
from segments import G

def seg_mon_truc(b, x, d):
    w = 22
    b.ground(x, w)                    # sol continu
    b.deco("comptoir", x + 6, ty=G, texte="12 €")   # meuble au sol du thème
    b.cafe(x + 16, G - 1.4)
    b.cv(x + 10, G - 4)               # ramassable rare
    return w
```

et `segments={"mon_truc": seg_mon_truc}` dans `register_campagne`.

`ty` est en tuiles depuis le haut de la grille : `G` = rang du sol (un meuble
`ty=G` repose au sol), `ty=G-7` flotte au-dessus d'un rayon, `ty=2` est une
décoration murale/haute. Le défaut de `deco()` (`ty=2`) convient aux affiches,
pas aux meubles au sol.

Règles de calibrage (inchangées) : trou ≤ 4 tuiles à plat (≤ 7 avec dash),
montée ≤ 2 tuiles par marche, début et fin du segment sur un sol continu,
et **la largeur retournée doit couvrir tout ce qui est dessiné** (un objet
posé au-delà de `w` appartient au segment suivant).

Décors disponibles via `Builder` : `poster`, `plant`, `clock`, `comptoir`,
`neon`, `postit`, plus `deco(kind, tx, ty, **champs)` pour un décor libre.
Tout champ libre (`texte`, `prix`, `couleur`…) survit jusqu'au rendu.

## Ennemis dédiés

`Builder.enemy(type_, tx, ty, **options)` accepte tout type enregistré dans
`ENEMY_CLASSES`. Pour un nouvel ennemi : une classe avec `update(ctx)` dans
`entities.py` (ou dans le module du fork), puis `ennemis={"mon_ennemi": MaClasse}`
dans `register_campagne` et `b.enemy("mon_ennemi", x, G)` dans un segment.

Conventions : 1 PV sauf boss, stomp = rebond, dash = dégâts, un **tell**
visuel/sonore avant toute attaque nouvelle, jamais de coup caché.
Pour un ennemi blindé de face (classeur), surcharger `react_hit(player,
dashing)` et retourner `"blocked"` : le moteur gère le rebond et le son.

## Sauvegarde

Chaque campagne a son entrée dans `sauvegarde.json` :

```json
"campagnes": {
  "principal": {"debloque": 7, "finis": {...}, "codes_debloques": ["1-1", ...]},
  "supermarche": {"debloque": 1, "finis": {}, "codes_debloques": ["S-1"]}
}
```

Les champs racine `debloque`/`finis` restent le miroir de `principal`
(compatibilité avec les sauvegardes existantes). `codes_debloques` gère les
branchements que le compteur ne sait pas représenter. Aucun champ à ajouter
pour un nouveau fork : `campagne_de()` crée l'entrée à la volée.

## Vérifier et livrer

```bash
python3 test_headless.py          # construit et simule chaque niveau de chaque campagne
python3 main.py --liste-campagnes
python3 main.py --campagne supermarche --niveau 1
```

Le test `[5] Campagnes et forks` construit **tous** les niveaux de **toutes**
les campagnes (BFS de complétabilité, panneaux, sortie), vérifie l'isolation
des progressions et le rendu. Un fork cassé fait échouer la suite : c'est
volontaire.

## Idées de forks (non implémentés)

- **Supermarché** (livré en exemple) : étiquettes et prix exorbitants.
- **Agence immobilière** : loyers, visites, ascenseurs en panne.
- **Administration en ligne** : CAPTCHA, mots de passe expirés, files.
- **Transport / embouteillages** : niveaux horizontaux, timing.
- **Usine** : tapis roulants, machines, rythme.

Chaque fork réutilise la physique, le HUD, la sauvegarde et les effets :
seules les données changent.
