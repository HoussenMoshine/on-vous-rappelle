# -*- coding: utf-8 -*-
"""Construction du monde à partir des segments + physique par tuiles.

build_level() assemble les segments d'un niveau (levels.py) en une grille
de tuiles et des listes d'objets en pixels, prêts pour le moteur.
move_entity() est la seule fonction de collision : tout le monde
(joueur, ennemis, boss) passe par elle, en sous-pas anti-tunneling.
"""

import math

from config import GROUND_ROW, PLAYER_H, ROWS, TILE
from dialogues import resoudre
from levels import THEMES
from segments import Builder, SEGMENTS

SOLIDES = {"#", "X"}   # '#' = plein, 'X' = grille verrouillée (boss)


class LevelData:
    def __init__(self, defn, grid, width, builder):
        self.defn = defn
        self.theme_key = defn["theme"]
        # Un fork qui oublie d'enregistrer son thème retombe sur un thème
        # générique plutôt que de planter le chargement du niveau.
        self.theme = THEMES.get(self.theme_key) or {
            "nom": self.theme_key, "ciel": (226, 219, 190), "mur": (205, 192, 158),
            "sol": (150, 128, 92), "sol_haut": (188, 164, 116), "accent": (64, 110, 180),
            "affiches": ["DOSSIER EN COURS"], "meubles": "generique"}
        self.grid = grid                      # list[list[str]]
        self.width_tiles = width
        self.height_tiles = ROWS
        self.mover_specs = builder.movers
        self.enemy_specs = builder.enemies
        self.decor = []
        for d in builder.decor:
            item = {"kind": d["kind"], "x": d["tx"] * TILE, "y": d["ty"] * TILE,
                    "slogan": d.get("slogan", 0), "texte": d.get("texte", "")}
            # tout champ libre d'un décor de fork (prix, couleur…) survit
            for k, v in d.items():
                if k not in ("kind", "tx", "ty"):
                    item[k] = v
            self.decor.append(item)
        self.springs = []
        for s in builder.springs:
            bas = s["ty"] * TILE
            self.springs.append({"x": s["tx"] * TILE + 2, "y": bas - 10, "w": 26, "h": 10,
                                 "tx": s["tx"], "ty": s["ty"]})
        self.checkpoints = []
        for c in builder.checkpoints:
            bas = c["ty"] * TILE
            self.checkpoints.append({"x": c["tx"] * TILE - 3, "y": bas - 54, "w": 36, "h": 54,
                                     "tx": c["tx"], "ty": c["ty"], "active": False})
        self.signs = []
        panneaux = defn.get("panneaux", [])
        for i, s in enumerate(builder.signs):
            bas = s["ty"] * TILE
            cle = panneaux[i] if i < len(panneaux) else None
            loc, lignes = resoudre(cle, self.theme_key, i)
            self.signs.append({"x": s["tx"] * TILE, "y": bas - 42, "w": 30, "h": 42,
                               "tx": s["tx"], "ty": s["ty"],
                               "speaker": loc, "lines": lignes})
        self.collectibles = [{"kind": c["kind"], "x": c["tx"] * TILE, "y": c["ty"] * TILE}
                             for c in builder.collectibles]
        self.cv_total = sum(1 for c in self.collectibles if c["kind"] == "cv")
        self.boss_spec = builder.boss
        self.exit_locked = builder.exit_locked
        ex, ey = builder.exit
        self.exit_x = ex * TILE + 2
        self.exit_y = (ey - 2) * TILE
        self.exit_w = 28
        self.exit_h = 64
        sx, sy = builder.start
        self.start_x = sx * TILE
        self.start_y = (sy + 1) * TILE - PLAYER_H
        self.pixel_w = width * TILE
        self.pixel_h = ROWS * TILE
        # état dynamique des tuiles friables
        self.crumble_broken = set()
        self.crumble_restore = {}             # (tx,ty) -> temps restant
        self.crumble_shake = set()            # tuiles qui tremblent sous les pieds

    def tile(self, tx, ty):
        if tx < 0 or tx >= self.width_tiles:
            return "#"
        if ty < 0:
            return "."
        if ty >= ROWS:
            return "."
        return self.grid[ty][tx]

    def is_solid(self, tx, ty):
        ch = self.tile(tx, ty)
        if ch == "C":
            return (tx, ty) not in self.crumble_broken
        return ch in SOLIDES

    def unlock_exit(self):
        self.exit_locked = False
        for row in self.grid:
            for i, ch in enumerate(row):
                if ch == "X":
                    row[i] = "."


def _chunk_param(spec):
    if isinstance(spec, str):
        return spec, 0
    if isinstance(spec, (tuple, list)):
        return spec[0], (spec[1] if len(spec) > 1 else 0)
    return spec["nom"], spec.get("params", spec.get("diff", 0))


def build_level(defn):
    b = Builder()
    cursor = 0
    for spec in defn["chunks"]:
        nom, param = _chunk_param(spec)
        if nom not in SEGMENTS:
            raise KeyError("Segment inconnu: %r (niveau %s)" % (nom, defn.get("code")))
        cursor += SEGMENTS[nom](b, cursor, param)
    if b.exit is None:
        b.ground(cursor, 9)
        b.checkpoint(cursor + 1)
        b.exit = (cursor + 5, GROUND_ROW)
        cursor += 9
    width = cursor
    grid = [row[:width] for row in b.grid]
    return LevelData(defn, grid, width, b)


# ======================================================================
# Physique
# ======================================================================

def _span(start, size):
    lo = int(math.floor(start / TILE))
    hi = int(math.floor((start + size - 0.01) / TILE))
    return range(lo, hi + 1)


def move_entity(world, ent, dt):
    """Déplace ent (x,y,w,h,vx,vy) avec collisions tuiles, en sous-pas."""
    if dt <= 0:
        return
    steps = max(1, int(math.ceil(dt / (1.0 / 240.0))))
    h = dt / steps
    for _ in range(steps):
        _step(world, ent, h)


def _step(world, ent, dt):
    ent.hit_wall = False
    ent.ground_crumble = None
    # --- horizontal ---
    if ent.vx != 0:
        ent.x += ent.vx * dt
        for ty in _span(ent.y, ent.h):
            for tx in _span(ent.x, ent.w):
                if world.is_solid(tx, ty):
                    if ent.vx > 0:
                        ent.x = min(ent.x, tx * TILE - ent.w - 0.01)
                    else:
                        ent.x = max(ent.x, (tx + 1) * TILE + 0.01)
                    ent.hit_wall = True
        if ent.hit_wall:
            ent.vx = 0.0
    # --- vertical ---
    prev_bottom = ent.y + ent.h
    was_on_ground = ent.on_ground
    ent.y += ent.vy * dt
    ent.on_ground = False
    ent.hit_ceiling = False
    ground_tile = None
    if ent.vy >= 0:
        for ty in _span(ent.y, ent.h):
            for tx in _span(ent.x, ent.w):
                ch = world.tile(tx, ty)
                top = ty * TILE
                if world.is_solid(tx, ty):
                    if ent.y + ent.h > top and prev_bottom <= top + TILE:
                        ent.y = top - ent.h
                        ent.vy = 0.0
                        ent.on_ground = True
                        ground_tile = (tx, ty)
                        if ch == "C":
                            ent.ground_crumble = (tx, ty)
                elif ch == "=" and prev_bottom <= top + 2 and ent.y + ent.h >= top:
                    ent.y = top - ent.h
                    ent.vy = 0.0
                    ent.on_ground = True
                    ground_tile = (tx, ty)
    else:
        for ty in _span(ent.y, ent.h):
            for tx in _span(ent.x, ent.w):
                if world.is_solid(tx, ty):
                    ent.y = max(ent.y, (ty + 1) * TILE + 0.01)
                    ent.vy = 0.0
                    ent.hit_ceiling = True
    # Sonde de sol : les sous-pas suivants écraseraient on_ground quand
    # le bas de l'entité tombe exactement sur la frontière d'une tuile.
    if not ent.on_ground and was_on_ground and ent.vy >= 0:
        bottom = ent.y + ent.h
        ty_below = int((bottom + 1) // TILE)
        if abs(ty_below * TILE - bottom) <= 1.5:
            for tx in _span(ent.x, ent.w):
                ch = world.tile(tx, ty_below)
                if world.is_solid(tx, ty_below) or ch == "=":
                    ent.on_ground = True
                    ground_tile = (tx, ty_below)
                    if ch == "C":
                        ent.ground_crumble = (tx, ty_below)
                    break
    ent.ground_tile = ground_tile


def overlaps(ax, ay, aw, ah, bx, by, bw, bh):
    return ax < bx + bw and ax + aw > bx and ay < by + bh and ay + ah > by
