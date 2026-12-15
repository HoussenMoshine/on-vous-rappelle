# -*- coding: utf-8 -*-
"""Segments de niveaux : les briques à partir desquelles on assemble les
niveaux (levels.py).

EXTENSIBILITÉ — ajouter un segment :
  1. écrire une fonction `seg_xxx(b, x, d)` qui dessine dans le Builder
     (sol, plateformes, pièges, objets) et retourne sa largeur en tuiles ;
  2. l'enregistrer dans SEGMENTS ;
  3. l'utiliser dans un niveau. Aucun autre fichier à toucher.

Conventions (tuiles) :
  - le sol principal a son sommet au rang GROUND_ROW ;
  - les objets portent des coordonnées en tuiles (flottantes acceptées) ;
  - `d` (difficulté) est un entier 0..3 ou un dict {"diff": n, "hp": n...}.
Les sauts sont calibrés pour la physique de config.py : trou <= 4 tuiles
à plat, montée <= 2 tuiles par marche.
"""

from config import GROUND_ROW, ROWS

G = GROUND_ROW


def _diff(d):
    if isinstance(d, dict):
        return int(d.get("diff", 0))
    return int(d)


def _opt(d, key, default):
    return d.get(key, default) if isinstance(d, dict) else default


class Builder:
    def __init__(self):
        self.grid = [["."] * 10 for _ in range(ROWS)]
        self.start = (2.0, G - 1.0)
        self.exit = None
        self.exit_locked = False
        self.boss = None
        self.movers = []
        self.springs = []
        self.signs = []
        self.checkpoints = []
        self.collectibles = []
        self.enemies = []
        self.decor = []

    # --- grille -------------------------------------------------------
    def ensure(self, tx):
        tx = int(tx)
        w = len(self.grid[0])
        if tx >= w:
            extra = tx - w + 12
            for row in self.grid:
                row.extend(["."] * extra)

    def put(self, tx, ty, ch):
        if 0 <= ty < ROWS:
            self.ensure(tx)
            if tx >= 0:
                self.grid[ty][tx] = ch

    def rect(self, tx, ty, w, h, ch="#"):
        for yy in range(ty, ty + h):
            for xx in range(tx, tx + w):
                self.put(xx, yy, ch)

    def ground(self, tx, w, ty=G):
        self.rect(tx, ty, w, ROWS - ty, "#")

    def platform(self, tx, ty, w):
        self.rect(tx, ty, w, 1, "=")

    def hazard(self, tx, w, ty=G - 1):
        self.rect(tx, ty, w, 1, "^")

    def crumble(self, tx, ty, w):
        self.rect(tx, ty, w, 1, "C")

    def stairs_up(self, tx, base=G, steps=3, tread=2):
        for i in range(steps):
            self.rect(tx + i * tread, base - (i + 1), tread, i + 1, "#")

    def stairs_down(self, tx, top_row, steps=3, tread=2):
        for i in range(steps):
            h = steps - i
            self.rect(tx + i * tread, top_row + (steps - h), tread, h, "#")

    # --- objets -------------------------------------------------------
    def coin_line(self, tx, ty, n):
        for i in range(n):
            self.collectibles.append({"kind": "coin", "tx": tx + i * 0.9, "ty": ty})

    def coin_arc(self, tx, ty, n):
        for i in range(n):
            frac = i / max(1, n - 1)
            self.collectibles.append({"kind": "coin", "tx": tx + i,
                                      "ty": ty - 1.6 * (1 - (2 * frac - 1) ** 2) + 0.4})

    def cv(self, tx, ty):
        self.collectibles.append({"kind": "cv", "tx": tx, "ty": ty})

    def like(self, tx, ty):
        self.collectibles.append({"kind": "like", "tx": tx, "ty": ty})

    def cafe(self, tx, ty):
        self.collectibles.append({"kind": "cafe", "tx": tx, "ty": ty})

    def spring(self, tx, ty=G):
        self.springs.append({"tx": tx, "ty": ty})

    def sign(self, tx, ty=G):
        self.signs.append({"tx": tx, "ty": ty})

    def checkpoint(self, tx, ty=G):
        self.checkpoints.append({"tx": tx, "ty": ty})

    def walker(self, tx, bottom=G, patrol=4):
        self.enemies.append({"type": "walker", "tx": tx, "ty": bottom, "patrol": patrol})

    def turret(self, tx, bottom=G):
        self.enemies.append({"type": "turret", "tx": tx, "ty": bottom})

    def drone(self, tx, ty):
        self.enemies.append({"type": "drone", "tx": tx, "ty": ty})

    # --- ennemis signatures par acte (mêmes conventions que ci-dessus) --
    def enemy(self, type_, tx, ty=None, **kw):
        """Pose générique : un fork peut poser n'importe quel type enregistré."""
        spec = {"type": type_, "tx": tx, "ty": G if ty is None else ty}
        spec.update(kw)
        self.enemies.append(spec)

    def colere(self, tx, bottom=G, patrol=4):
        self.enemy("colere", tx, bottom, patrol=patrol)

    def chasseur(self, tx, ty):
        self.enemy("chasseur", tx, ty)

    def photocopieuse(self, tx, bottom=G):
        self.enemy("photocopieuse", tx, bottom)

    def assistante(self, tx, bottom=G, patrol=4):
        self.enemy("assistante", tx, bottom, patrol=patrol)

    def scan(self, tx, ty):
        self.enemy("scan", tx, ty)

    def mover(self, tx, ty, w, dx=0.0, dy=0.0, speed=2.0):
        self.movers.append({"tx": tx, "ty": ty, "w": w, "dx": dx, "dy": dy, "speed": speed})

    def poster(self, tx, slogan=0, ty=2):
        self.decor.append({"kind": "poster", "tx": tx, "ty": ty, "slogan": slogan})

    def plant(self, tx, ty=G):
        self.decor.append({"kind": "plant", "tx": tx, "ty": ty})

    def clock(self, tx, ty=2):
        self.decor.append({"kind": "clock", "tx": tx, "ty": ty})

    def deco(self, kind, tx, ty=2, **kw):
        """Décor libre : tout kind est transmis au rendu (repli générique
        si le thème ne le connaît pas). `texte=` permet une étiquette.
        `ty` en tuiles depuis le haut : `G` pour un meuble au sol (le
        défaut 2 vaut pour les affiches/décors muraux)."""
        d = {"kind": kind, "tx": tx, "ty": ty}
        d.update(kw)
        self.decor.append(d)

    def comptoir(self, tx, ty=G):
        """Grand meuble au sol, dessiné selon le thème (guichet, cloison,
        porte, serveur, rayon…) : un même segment marche partout."""
        self.deco("comptoir", tx, ty)

    def neon(self, tx, ty=3):
        self.deco("neon", tx, ty)

    def postit(self, tx, ty=3):
        self.deco("postit", tx, ty)


# ======================================================================
# Segments
# ======================================================================

def seg_flat(b, x, d):
    w = 16 + (d % 2) * 2
    b.ground(x, w)
    b.coin_line(x + 3, G - 2, 5)
    b.platform(x + 9, G - 4, 4)
    b.cv(x + 10.5, G - 5)
    if x > 4:
        b.poster(x + 4, d % 3)
        b.neon(x + 6, ty=3)
        b.comptoir(x + 13)
    return w


def seg_flat_sign(b, x, d):
    w = 20
    b.ground(x, w)
    b.sign(x + 3)
    b.coin_line(x + 7, G - 2, 5)
    b.platform(x + 13, G - 3, 4)
    b.cv(x + 14.5, G - 4)
    b.plant(x + 18)
    return w


def seg_gap(b, x, d):
    g = 2 + min(_diff(d), 2)
    b.ground(x, 5)
    b.coin_arc(x + 4.5, G - 1, g + 1)
    b.ground(x + 5 + g, 8)
    return 13 + g


def seg_gap_double(b, x, d):
    g = 2 + min(_diff(d), 2)
    b.ground(x, 5)
    b.ground(x + 5 + g, 3)
    b.coin_arc(x + 4.5, G - 1, g + 1)
    b.ground(x + 8 + 2 * g, 8)
    b.cv(x + 6 + g, G - 4)
    b.coin_arc(x + 7 + g, G - 1, g + 1)
    return 16 + 2 * g


def seg_stairs(b, x, d):
    b.ground(x, 5)
    b.stairs_up(x + 5, steps=3)
    b.ground(x + 11, 4)  # palier haut (le sommet des marches y débouche)
    b.rect(x + 11, G - 3, 4, 3, "#")
    b.cv(x + 12.5, G - 5)
    b.stairs_down(x + 15, G - 3, steps=3)
    b.ground(x + 21, 6)
    b.coin_line(x + 21, G - 2, 3)
    return 27


def seg_plateformes(b, x, d):
    b.ground(x, 5)
    for i in range(3):
        px = x + 6 + i * 5
        py = G - 3 - (1 if i == 1 else 0)
        b.platform(px, py, 3)
        b.coin_line(px, py - 1, 2)
    b.cv(x + 11, G - 6)
    b.ground(x + 19, 7)
    return 26


def seg_walker(b, x, d):
    w = 22
    b.ground(x, w)
    b.walker(x + 11, patrol=4 + (_diff(d) % 2))
    b.platform(x + 6, G - 4, 4)
    b.cafe(x + 7.5, G - 5)
    b.coin_line(x + 16, G - 2, 4)
    b.sign(x + 2)
    return w


def seg_turret(b, x, d):
    w = 22
    b.ground(x, w)
    b.rect(x + 12, G - 2, 2, 2, "#")
    b.turret(x + 12, bottom=G - 2)
    b.hazard(x + 6, 2 + min(_diff(d), 1))
    b.coin_line(x + 16, G - 2, 4)
    b.cv(x + 2, G - 3)
    b.sign(x + 3)
    return w


def seg_hazard(b, x, d):
    w = 20
    b.ground(x, w)
    hw = 3 + min(_diff(d), 2)
    b.hazard(x + 8, hw)
    b.coin_arc(x + 7.5, G - 1, hw + 2)
    b.platform(x + 14, G - 4, 4)
    b.like(x + 15.5, G - 5)
    return w


def seg_crumble(b, x, d):
    b.ground(x, 6)
    b.crumble(x + 6, G - 1, 8)
    b.coin_line(x + 7, G - 4, 6)
    b.platform(x + 9, G - 5, 3)
    b.cv(x + 10, G - 6)
    b.ground(x + 14, 7)
    return 21


def seg_mover_h(b, x, d):
    b.ground(x, 6)
    b.mover(x + 7, G, 4, dx=7.0, speed=1.8 + 0.25 * _diff(d))
    b.coin_arc(x + 6, G - 2, 8)
    b.ground(x + 17, 8)
    b.sign(x + 2)
    return 25


def seg_mover_v(b, x, d):
    b.ground(x, 7)
    b.mover(x + 8, G, 3, dy=-6.0, speed=1.6)
    b.rect(x + 14, G - 6, 7, 1, "#")          # plate-forme haute (solide)
    b.like(x + 17, G - 8)
    b.coin_line(x + 9, G - 4, 3)
    b.ground(x + 21, 7)                        # chute douce à droite
    return 28


def seg_slide(b, x, d):
    w = 22
    bw = 5 + min(_diff(d), 3)
    b.ground(x, w)
    b.sign(x + 3)
    b.rect(x + 8, G - 5, bw, 4, "#")           # mezzanine : bas à G-1, on glisse dessous
    b.coin_line(x + 8, G - 1, min(5, bw))
    b.cv(x + 8 + bw + 2, G - 3)
    b.poster(x + 15, 1)
    return w


def seg_spring(b, x, d):
    w = 20
    b.ground(x, w)
    b.spring(x + 7)
    b.rect(x + 11, G - 7, 6, 1, "#")
    b.like(x + 13.5, G - 9)
    b.cafe(x + 15.5, G - 8.2)
    b.coin_line(x + 3, G - 2, 3)
    b.sign(x + 14)
    return w


def seg_drone(b, x, d):
    w = 24
    b.ground(x, w)
    b.drone(x + 8, G - 4)
    if _diff(d) >= 1:
        b.drone(x + 16, G - 5)
    b.platform(x + 5, G - 3, 4)
    b.platform(x + 13, G - 3, 4)
    b.cv(x + 14, G - 4)
    b.coin_line(x + 19, G - 2, 4)
    return w


def seg_checkpoint(b, x, d):
    w = 16
    b.ground(x, w)
    b.checkpoint(x + 4)
    b.sign(x + 8)
    b.cafe(x + 12, G - 1.4)
    b.postit(x + 11, ty=3)
    b.coin_line(x + 2, G - 2, 2)
    return w


def seg_descent(b, x, d):
    # montée par marches, puis longue chute par paliers
    b.ground(x, 4)
    b.stairs_up(x + 4, steps=3)
    b.rect(x + 10, G - 3, 5, 3, "#")
    b.platform(x + 16, G - 2, 3)
    b.coin_arc(x + 15, G - 3, 4)
    b.platform(x + 20, G - 3, 3)
    b.cv(x + 20.5, G - 5)
    b.ground(x + 24, 6)
    b.sign(x + 26)
    return 30


def seg_spike_steps(b, x, d):
    b.ground(x, 5)
    b.hazard(x + 5, 3)
    b.platform(x + 8, G - 2, 3)
    b.hazard(x + 11, 3)
    b.platform(x + 14, G - 2, 3)
    b.coin_line(x + 8, G - 3, 2)
    b.coin_line(x + 14, G - 3, 2)
    b.ground(x + 17, 7)
    b.cv(x + 19, G - 3)
    return 24


def seg_collect_loop(b, x, d):
    w = 26
    b.ground(x, w)
    b.hazard(x + 6, 4)
    b.hazard(x + 16, 4)
    b.platform(x + 5, G - 4, 4)
    b.platform(x + 11, G - 6, 4)
    b.platform(x + 17, G - 4, 4)
    b.cv(x + 12, G - 8)
    b.like(x + 18.5, G - 5)
    b.cafe(x + 6.5, G - 5.2)
    return w


def seg_final_run(b, x, d):
    w = 28
    b.ground(x, 7)
    b.hazard(x + 7, 3)
    b.ground(x + 10, 6)
    b.walker(x + 12, patrol=3)
    b.rect(x + 20, G - 2, 2, 2, "#")
    b.turret(x + 20, bottom=G - 2)
    b.ground(x + 16, 12)
    b.coin_line(x + 17, G - 2, 4)
    b.cv(x + 25, G - 3)
    return w


def seg_gauntlet(b, x, d):
    w = 30
    b.ground(x, w)
    b.rect(x + 7, G - 2, 2, 2, "#")
    b.turret(x + 7, bottom=G - 2)
    b.drone(x + 14, G - 4)
    b.walker(x + 19, patrol=4)
    b.hazard(x + 24, 3)
    b.platform(x + 12, G - 4, 5)
    b.cv(x + 13.5, G - 5.5)
    b.cafe(x + 27, G - 1.4)
    b.sign(x + 2)
    return w


def seg_double_walker(b, x, d):
    w = 24
    b.ground(x, w)
    b.walker(x + 7, patrol=3)
    b.walker(x + 16, patrol=3)
    b.platform(x + 10, G - 4, 5)
    b.coin_line(x + 11, G - 5, 3)
    b.cv(x + 22, G - 3)
    return w


def seg_dash_gap(b, x, d):
    # Trou de 7 tuiles : infranchissable au saut simple (≈6,2 tuiles),
    # franchissable avec un dash. Checkpoint au bord pour boucler vite.
    b.ground(x, 6)
    b.checkpoint(x + 5)
    b.sign(x + 2)
    b.coin_arc(x + 6, G - 2, 7)
    b.ground(x + 13, 8)
    b.cv(x + 16, G - 3)
    return 21


def seg_boss_arena(b, x, d):
    w = 36
    hp = _opt(d, "hp", 18)
    b.ground(x, w)
    b.rect(x, G - 7, 1, 7, "#")                # mur gauche
    b.rect(x + w - 1, G - 7, 1, 7, "#")        # mur droit
    b.checkpoint(x + 3)
    b.sign(x + 6)
    b.platform(x + 10, G - 4, 5)
    b.platform(x + 22, G - 3, 5)
    b.cafe(x + 12, G - 5.2)
    b.cv(x + 12, G - 5.5)
    b.cv(x + 24, G - 4.5)
    b.coin_line(x + 16, G - 2, 5)
    b.boss = {"tx": x + 26, "ty": G, "hp": hp}
    b.rect(x + 31, G - 4, 1, 4, "X")           # grille verrouillée devant la sortie
    b.exit = (x + 33, G)
    b.exit_locked = True
    b.poster(x + 18, 2, ty=4)
    b.clock(x + 15, ty=3)
    b.neon(x + 21, ty=2)
    return w


def seg_colere(b, x, d):
    w = 22
    b.ground(x, w)
    b.colere(x + 11, patrol=4 + (_diff(d) % 2))
    b.platform(x + 6, G - 4, 4)
    b.cafe(x + 7.5, G - 5)
    b.coin_line(x + 16, G - 2, 4)
    b.sign(x + 2)
    return w


def seg_chasseur(b, x, d):
    w = 24
    b.ground(x, w)
    b.chasseur(x + 9, G - 4)
    if _diff(d) >= 3:
        b.drone(x + 17, G - 5)
    b.platform(x + 5, G - 3, 4)
    b.platform(x + 13, G - 3, 4)
    b.cv(x + 14, G - 4)
    b.coin_line(x + 19, G - 2, 4)
    return w


def seg_photocopieuse(b, x, d):
    w = 22
    b.ground(x, w)
    b.rect(x + 12, G - 2, 2, 2, "#")
    b.photocopieuse(x + 12, bottom=G - 2)
    b.hazard(x + 6, 2 + min(_diff(d), 1))
    b.coin_line(x + 16, G - 2, 4)
    b.cv(x + 2, G - 3)
    b.sign(x + 3)
    b.postit(x + 17, ty=4)
    return w


def seg_assistante(b, x, d):
    w = 24
    b.ground(x, w)
    b.assistante(x + 11, patrol=4 + (_diff(d) % 2))
    b.platform(x + 6, G - 4, 4)
    b.cafe(x + 7.5, G - 5)
    b.coin_line(x + 17, G - 2, 4)
    b.sign(x + 2)
    return w


def seg_scan(b, x, d):
    w = 24
    b.ground(x, w)
    b.scan(x + 12, G - 4)
    b.platform(x + 5, G - 3, 4)
    b.platform(x + 13, G - 3, 4)
    b.cv(x + 14, G - 4)
    b.coin_line(x + 19, G - 2, 4)
    return w


SEGMENTS = {
    "flat": seg_flat,
    "flat_sign": seg_flat_sign,
    "gap": seg_gap,
    "gap_double": seg_gap_double,
    "stairs": seg_stairs,
    "plateformes": seg_plateformes,
    "walker": seg_walker,
    "turret": seg_turret,
    "hazard": seg_hazard,
    "crumble": seg_crumble,
    "mover_h": seg_mover_h,
    "mover_v": seg_mover_v,
    "slide": seg_slide,
    "spring": seg_spring,
    "drone": seg_drone,
    "checkpoint": seg_checkpoint,
    "descent": seg_descent,
    "spike_steps": seg_spike_steps,
    "collect_loop": seg_collect_loop,
    "final_run": seg_final_run,
    "gauntlet": seg_gauntlet,
    "double_walker": seg_double_walker,
    "dash_gap": seg_dash_gap,
    "boss_arena": seg_boss_arena,
    # ennemis signatures par acte
    "colere": seg_colere,
    "chasseur": seg_chasseur,
    "photocopieuse": seg_photocopieuse,
    "assistante": seg_assistante,
    "scan": seg_scan,
}
