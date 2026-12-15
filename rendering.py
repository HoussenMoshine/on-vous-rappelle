# -*- coding: utf-8 -*-
"""Rendu 100 % procedural : aucun asset image, tout est dessiné au code.

Le monde visible seulement est dessiné (culling par la caméra).
Les personnages sont des silhouettes articulées en rectangles/cercles,
animées par les champs des entités (anim, dir, crouching...).
"""

import math

import pygame

from config import (BLANC, DASH_COOLDOWN, DASH_TIME, FONT_PATH_BOLD,
                    FONT_PATHS, GROUND_ROW, NOIR, OR, OR_CLAIR, ROUGE, ROWS,
                    TILE, VIEW_H, VIEW_W)

_fonts = {}


def font(size, bold=False):
    key = (size, bold)
    if key in _fonts:
        return _fonts[key]
    f = None
    path = FONT_PATH_BOLD if bold else FONT_PATHS[0]
    try:
        f = pygame.font.Font(path, size)
    except (pygame.error, OSError):
        try:
            f = pygame.font.SysFont("dejavu sans", size, bold=bold)
        except pygame.error:
            f = pygame.font.Font(None, size)
    _fonts[key] = f
    return f


def text_width(s, size=18, bold=False):
    return font(size, bold).size(str(s))[0]


def wrap(s, size, max_w, bold=False):
    f = font(size, bold)
    mots = []
    for mot in str(s).split():
        while f.size(mot)[0] > max_w and len(mot) > 1:
            cut = 1
            while cut < len(mot) and f.size(mot[:cut + 1])[0] <= max_w:
                cut += 1
            mots.append(mot[:cut])
            mot = mot[cut:]
        if mot:
            mots.append(mot)
    lignes, courante = [], ""
    for mot in mots:
        essai = (courante + " " + mot).strip()
        if f.size(essai)[0] <= max_w or not courante:
            courante = essai
        else:
            lignes.append(courante)
            courante = mot
    if courante:
        lignes.append(courante)
    return lignes


def draw_text(surf, s, x, y, size=18, color=BLANC, bold=False, align="left", shadow=True):
    f = font(size, bold)
    img = f.render(str(s), True, color)
    if align == "center":
        x = x - img.get_width() // 2
    elif align == "right":
        x = x - img.get_width()
    if shadow:
        ombre = f.render(str(s), True, (20, 18, 26))
        surf.blit(ombre, (x + 2, y + 2))
    surf.blit(img, (x, y))
    return img.get_height()


def lerp_color(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(color, factor):
    return tuple(max(0, min(255, int(c * factor))) for c in color)


def _meubles(world):
    """Style de mobilier du thème ; thème inconnu ou muet = 'generique'."""
    return world.theme.get("meubles", "generique")


def _slots(cam_x, spacing, facteur=0.65):
    """Parallaxe : rend (x_écran, index_monotone) pour les répétitions."""
    off = -(int(cam_x * facteur) % spacing)
    premier = int(cam_x * facteur // spacing)
    return [(x, premier - 1 + i) for i, x in enumerate(range(off - spacing, VIEW_W + spacing, spacing))]


def _draw_midground(surf, world, cam_x, t, horizon):
    th = world.theme
    mur, accent = th["mur"], th["accent"]
    kind = _meubles(world)
    col_mob = shade(mur, 0.68)
    clair = lerp_color(mur, (255, 255, 255), 0.35)
    if kind == "guichets":
        poteaux = []
        for x, k in _slots(cam_x, 230):
            n = k % 9 + 1
            pygame.draw.rect(surf, col_mob, (x + 30, horizon - 150, 130, 112))
            pygame.draw.rect(surf, clair, (x + 37, horizon - 143, 116, 98))
            if math.sin(t * 3 + k * 1.7) > 0:
                draw_text(surf, "GUICHET %d" % n, x + 95, horizon - 168, 12, accent, True, "center", False)
            draw_text(surf, str(n), x + 95, horizon - 132, 22, shade(mur, 0.55), True, "center", False)
            pygame.draw.rect(surf, shade(mur, 0.55), (x + 22, horizon - 38, 146, 38))
            pygame.draw.rect(surf, accent, (x + 22, horizon - 38, 146, 5))
            poteaux.append(x + 8)
            poteaux.append(x + 222)
        for i in range(len(poteaux) - 1):
            x0, x1 = poteaux[i], poteaux[i + 1]
            pygame.draw.rect(surf, col_mob, (x0 - 3, horizon - 26, 6, 26))
            mid1, mid2 = x0 + (x1 - x0) // 3, x0 + 2 * (x1 - x0) // 3
            pts = [(x0, horizon - 24), (mid1, horizon - 15), (mid2, horizon - 15), (x1, horizon - 24)]
            pygame.draw.lines(surf, shade(accent, 0.7), False, pts, 4)
    elif kind == "navigateurs":
        for x, k in _slots(cam_x, 260):
            y = 105 + (k % 2) * 65 + int(math.sin(t * 1.4 + k * 2.1) * 3)
            w, h = 175, 118
            pygame.draw.rect(surf, shade(mur, 0.6), (x + 34, y + 4, w, h))
            pygame.draw.rect(surf, (248, 250, 248), (x + 30, y, w, h))
            pygame.draw.rect(surf, accent, (x + 30, y, w, 20))
            for j, coul in enumerate(((220, 80, 70), (230, 170, 60), (90, 190, 110))):
                pygame.draw.circle(surf, coul, (x + 44 + j * 14, y + 10), 4)
            for j in range(3):
                larg = 90 - ((k + j + int(t * 0.4)) % 3) * 22
                pygame.draw.rect(surf, shade(mur, 1.12), (x + 42, y + 34 + j * 18, larg, 8))
            pygame.draw.rect(surf, (214, 84, 128), (x + 118, y + h - 26, 74, 17))
            draw_text(surf, "POSTULER", x + 155, y + h - 24, 9, BLANC, True, "center", False)
            pygame.draw.circle(surf, (214, 60, 60), (x + 30 + w, y), 10)
            draw_text(surf, "1", x + 30 + w, y - 8, 11, BLANC, True, "center", False)
    elif kind == "cubicules":
        for x, k in _slots(cam_x, 250):
            pygame.draw.rect(surf, shade(mur, 0.74), (x + 20, horizon - 105, 175, 105))
            pygame.draw.rect(surf, shade(mur, 0.9), (x + 20, horizon - 105, 175, 10))
            pygame.draw.rect(surf, col_mob, (x + 34, horizon - 34, 120, 8))
            pygame.draw.rect(surf, col_mob, (x + 42, horizon - 26, 6, 26))
            pygame.draw.rect(surf, col_mob, (x + 136, horizon - 26, 6, 26))
            for px, py in ((52, -88), (74, -76), (58, -64)):
                pygame.draw.rect(surf, (240, 210, 70), (x + px, horizon + py, 13, 13))
            if k % 2 == 0:
                tube = (245, 240, 210) if math.sin(t * 19 + k * 7) > -0.55 else shade(mur, 1.05)
                pygame.draw.rect(surf, tube, (x + 55, horizon - 150, 100, 6))
            pygame.draw.rect(surf, (130, 86, 58), (x + 168, horizon - 14, 20, 14))
            for a in (-0.6, 0.0, 0.6):
                pygame.draw.line(surf, (90, 140, 90), (x + 178, horizon - 12),
                                 (x + 178 + int(16 * math.sin(a)), horizon - 12 - int(20 * math.cos(a))), 3)
    elif kind == "salon":
        pygame.draw.rect(surf, shade(mur, 0.88), (0, horizon - 80, VIEW_W, 80))
        off = -(int(cam_x * 0.65) % 46)
        for x in range(off, VIEW_W + 46, 46):
            pygame.draw.line(surf, shade(mur, 0.72), (x, horizon - 80), (x, horizon), 2)
        for x, k in _slots(cam_x, 480):
            dx = x + 60
            pygame.draw.rect(surf, (112, 78, 50), (dx, horizon - 195, 118, 195))
            pygame.draw.rect(surf, (132, 96, 64), (dx + 10, horizon - 185, 98, 175))
            pygame.draw.rect(surf, (210, 200, 170), (dx + 34, horizon - 168, 50, 55))
            pygame.draw.circle(surf, OR, (dx + 96, horizon - 92), 6)
            cx, cy = dx + 300, horizon - 225
            pygame.draw.circle(surf, (245, 240, 225), (cx, cy), 34)
            pygame.draw.circle(surf, accent, (cx, cy), 34, 4)
            a1, a2 = t * 0.05, t * 0.6
            pygame.draw.line(surf, NOIR, (cx, cy), (cx + int(20 * math.cos(a1)), cy + int(20 * math.sin(a1))), 4)
            pygame.draw.line(surf, NOIR, (cx, cy), (cx + int(27 * math.cos(a2)), cy + int(27 * math.sin(a2))), 3)
    elif kind == "serveurs":
        for x, k in _slots(cam_x, 200):
            larg = 118 if k % 2 == 0 else 92
            pygame.draw.rect(surf, (30, 28, 44), (x + 34, horizon - 192, larg, 192))
            pygame.draw.rect(surf, shade(accent, 0.75), (x + 34, horizon - 192, 4, 192))
            for rang in range(6):
                for col in range(4):
                    allume = ((k * 13 + rang * 7 + col * 3 + int(t * 2)) % 5) < 2
                    coul = accent if allume else (72, 70, 92)
                    pygame.draw.circle(surf, coul, (x + 52 + col * 22, horizon - 168 + rang * 28), 4)
            pygame.draw.rect(surf, (52, 50, 72), (x + 46, horizon - 24, larg - 24, 6))
    elif kind == "rayons":
        palette = [(214, 96, 80), (240, 180, 70), (110, 180, 120), (100, 150, 220), (232, 120, 170)]
        prix = ["12 €", "-50 %", "3 €", "PROMO", "9,99 €", "+2 €"]
        for x, k in _slots(cam_x, 240):
            for mont in (x + 36, x + 196):
                pygame.draw.rect(surf, shade(mur, 0.62), (mont, horizon - 138, 8, 138))
            for rang in range(3):
                yy = horizon - 46 - rang * 44
                pygame.draw.rect(surf, shade(mur, 0.8), (x + 30, yy, 172, 9))
                for j in range(6):
                    coul = palette[(k * 3 + j + rang) % len(palette)]
                    pygame.draw.rect(surf, coul, (x + 42 + j * 26, yy - 24, 18, 24))
                pygame.draw.rect(surf, BLANC, (x + 44 + (k % 3) * 52, yy + 10, 34, 14))
                draw_text(surf, prix[(k + rang) % len(prix)], x + 61 + (k % 3) * 52, yy + 11, 9, ROUGE, True, "center", False)
    else:  # generique : bureaux — repli des thèmes sans mobilier propre
        for x, k in _slots(cam_x, 230):
            pygame.draw.rect(surf, col_mob, (x + 36, horizon - 30, 92, 7))
            pygame.draw.rect(surf, col_mob, (x + 44, horizon - 23, 6, 23))
            pygame.draw.rect(surf, col_mob, (x + 110, horizon - 23, 6, 23))
            pygame.draw.rect(surf, col_mob, (x + 138, horizon - 38, 26, 7))
            pygame.draw.rect(surf, col_mob, (x + 140, horizon - 31, 5, 31))
            pygame.draw.rect(surf, col_mob, (x + 156, horizon - 31, 5, 31))


# ======================================================================
# Fond et décor
# ======================================================================

def _draw_decor_theme(surf, world, d, sx, sy, t):
    """Décors posés par les segments (comptoir/neon/postit), interprétés
    selon `meubles` du thème. Thème inconnu : meuble de bureau générique."""
    th = world.theme
    mur, accent = th["mur"], th["accent"]
    kind = _meubles(world)
    clair = lerp_color(mur, (255, 255, 255), 0.35)
    graine = int(d["x"] // TILE)
    if d["kind"] == "comptoir":
        base = sy  # ty=G par défaut : le meuble monte depuis le haut du sol
        if kind == "guichets":
            pygame.draw.rect(surf, shade(mur, 0.6), (sx - 12, base - 98, 112, 82))
            pygame.draw.rect(surf, clair, (sx - 5, base - 91, 98, 68))
            draw_text(surf, str(graine % 9 + 1), sx + 44, base - 82, 20, shade(mur, 0.55), True, "center", False)
            pygame.draw.rect(surf, shade(mur, 0.55), (sx - 18, base - 22, 124, 22))
            pygame.draw.rect(surf, accent, (sx - 18, base - 22, 124, 4))
        elif kind == "navigateurs":
            pygame.draw.rect(surf, (248, 250, 248), (sx - 16, base - 122, 132, 98))
            pygame.draw.rect(surf, accent, (sx - 16, base - 122, 132, 18))
            for j in range(3):
                pygame.draw.rect(surf, shade(mur, 1.12), (sx - 4, base - 94 + j * 16, 84 - j * 14, 7))
            pygame.draw.rect(surf, (214, 84, 128), (sx + 52, base - 40, 56, 15))
            draw_text(surf, "POSTULER", sx + 80, base - 39, 9, BLANC, True, "center", False)
        elif kind == "cubicules":
            pygame.draw.rect(surf, shade(mur, 0.74), (sx - 16, base - 86, 124, 86))
            pygame.draw.rect(surf, shade(mur, 0.9), (sx - 16, base - 86, 124, 9))
            pygame.draw.rect(surf, shade(mur, 0.62), (sx - 8, base - 26, 96, 7))
            for px, py in ((6, -68), (26, -56), (12, -44)):
                pygame.draw.rect(surf, (240, 210, 70), (sx + px, base + py, 13, 13))
        elif kind == "salon":
            pygame.draw.rect(surf, (112, 78, 50), (sx - 14, base - 142, 84, 142))
            pygame.draw.rect(surf, (132, 96, 64), (sx - 6, base - 134, 68, 134))
            pygame.draw.rect(surf, (210, 200, 170), (sx + 12, base - 122, 32, 40))
            pygame.draw.circle(surf, OR, (sx + 54, base - 64), 5)
        elif kind == "serveurs":
            pygame.draw.rect(surf, (30, 28, 44), (sx - 14, base - 122, 88, 122))
            pygame.draw.rect(surf, shade(accent, 0.75), (sx - 14, base - 122, 4, 122))
            for rang in range(5):
                for col in range(3):
                    coul = accent if ((graine + rang * 7 + col * 3 + int(t * 2)) % 5) < 2 else (72, 70, 92)
                    pygame.draw.circle(surf, coul, (sx + 2 + col * 22, base - 102 + rang * 22), 4)
        elif kind == "rayons":
            palette = [(214, 96, 80), (240, 180, 70), (110, 180, 120), (100, 150, 220)]
            for rang in range(3):
                yy = base - 30 - rang * 36
                pygame.draw.rect(surf, shade(mur, 0.8), (sx - 16, yy, 124, 8))
                for j in range(4):
                    pygame.draw.rect(surf, palette[(graine + j + rang) % 4], (sx - 8 + j * 28, yy - 22, 20, 22))
            pygame.draw.rect(surf, BLANC, (sx + 6, base - 52, 52, 18))
            draw_text(surf, d.get("texte") or "9,99 €", sx + 32, base - 50, 11, ROUGE, True, "center", False)
        else:
            pygame.draw.rect(surf, shade(mur, 0.62), (sx - 14, base - 30, 110, 8))
            pygame.draw.rect(surf, shade(mur, 0.62), (sx - 6, base - 22, 6, 22))
            pygame.draw.rect(surf, shade(mur, 0.62), (sx + 78, base - 22, 6, 22))
            pygame.draw.rect(surf, shade(mur, 0.62), (sx + 62, base - 46, 24, 16))
    elif d["kind"] == "neon":
        allume = math.sin(t * 2.2 + graine) > -0.35
        coul = accent if allume else shade(accent, 0.45)
        if kind == "guichets":
            pygame.draw.rect(surf, (36, 34, 48), (sx - 8, sy, 126, 26))
            draw_text(surf, "GUICHET n°%d" % (graine % 9 + 1), sx + 55, sy + 5, 13, coul, True, "center", False)
        elif kind == "navigateurs":
            pygame.draw.circle(surf, (214, 60, 60), (sx + 4, sy + 10), 12)
            draw_text(surf, "1", sx + 4, sy + 1, 13, BLANC, True, "center", False)
            draw_text(surf, "NOUVEAU", sx + 22, sy + 3, 11, accent if allume else shade(accent, 0.5), True, "left", False)
        elif kind == "cubicules":
            claire = (245, 240, 210) if math.sin(t * 17 + graine) > -0.6 else shade(mur, 1.05)
            pygame.draw.rect(surf, claire, (sx - 10, sy, 92, 7))
        elif kind == "salon":
            pygame.draw.rect(surf, (170, 140, 84), (sx - 8, sy, 104, 24))
            draw_text(surf, "SALLE N°3", sx + 44, sy + 4, 13, NOIR, True, "center", False)
        elif kind == "serveurs":
            pygame.draw.circle(surf, coul, (sx + 12, sy + 14), 15, 3)
            px = sx + 12 + int(math.sin(t * 0.9 + graine) * 5)
            pygame.draw.circle(surf, coul, (px, sy + 14), 5)
        elif kind == "rayons":
            pygame.draw.rect(surf, (36, 34, 48), (sx - 8, sy, 110, 26))
            draw_text(surf, d.get("texte") or "PROMO", sx + 47, sy + 5, 14,
                      (232, 80, 70) if allume else (120, 60, 56), True, "center", False)
        else:
            pygame.draw.circle(surf, coul, (sx + 10, sy + 12), 9, 3)
    elif d["kind"] == "postit":
        if kind == "cubicules":
            for px, py, coul in ((0, 0, (240, 210, 70)), (20, 12, (240, 210, 70)), (8, 26, (232, 150, 170))):
                pygame.draw.rect(surf, coul, (sx + px, sy + py, 16, 16))
        elif kind == "navigateurs":
            pygame.draw.circle(surf, (214, 84, 128), (sx + 10, sy + 10), 12)
            draw_text(surf, "♥", sx + 10, sy + 1, 14, BLANC, True, "center", False)
        elif kind == "serveurs":
            for col in range(4):
                coul = accent if ((graine + col * 3 + int(t * 2)) % 4) < 2 else (72, 70, 92)
                pygame.draw.circle(surf, coul, (sx + col * 16, sy + 8), 4)
        elif kind == "rayons":
            pygame.draw.rect(surf, BLANC, (sx - 6, sy, 62, 22))
            draw_text(surf, d.get("texte") or "-50 %", sx + 25, sy + 4, 12, ROUGE, True, "center", False)
        elif kind == "salon":
            pygame.draw.rect(surf, (170, 140, 84), (sx, sy, 56, 20))
            draw_text(surf, "DRH", sx + 28, sy + 3, 12, NOIR, True, "center", False)
        else:  # guichets et repli : avis punaisé
            pygame.draw.rect(surf, (244, 238, 214), (sx, sy, 46, 34))
            for j in range(3):
                pygame.draw.line(surf, shade(mur, 0.6), (sx + 6, sy + 10 + j * 8), (sx + 40 - j * 6, sy + 10 + j * 8), 2)


def draw_background(surf, world, cam_x, t):
    th = world.theme
    ciel, mur = th["ciel"], th["mur"]
    bandes = 24
    for i in range(bandes):
        y = i * VIEW_H // bandes
        col = lerp_color(ciel, mur, i / (bandes - 1))
        pygame.draw.rect(surf, col, (0, y, VIEW_W, VIEW_H // bandes + 1))
    # fenêtres en parallaxe
    spacing = 170
    off = -(int(cam_x * 0.35) % spacing)
    clair = lerp_color(mur, (255, 255, 255), 0.35)
    fonce = shade(mur, 0.82)
    for i, x in enumerate(range(off - spacing, VIEW_W + spacing, spacing)):
        for ligne in range(3):
            y = 56 + ligne * 78
            pygame.draw.rect(surf, fonce, (x + 14, y - 4, 104, 58))
            pygame.draw.rect(surf, clair, (x + 20, y, 92, 50))
            pygame.draw.line(surf, fonce, (x + 66, y), (x + 66, y + 50), 3)
    # ruban de néons (thème IA) / impostes (autres thèmes)
    for x in range(off, VIEW_W + spacing, spacing):
        if _meubles(world) == "serveurs":
            pygame.draw.circle(surf, th["accent"], (x + 85, 34), 5)
        else:
            pygame.draw.rect(surf, fonce, (x + 30, 24, 110, 10))
    # mobilier en parallaxe intermédiaire, propre à chaque thème
    # (repli « generique » pour tout thème de fork qui ne fournit pas le sien)
    horizon = GROUND_ROW * TILE
    _draw_midground(surf, world, cam_x, t, horizon)
    if world.theme.get("meubles") == "serveurs":
        for yy in range(0, 320, 4):
            pygame.draw.line(surf, shade(mur, 0.8), (0, yy), (VIEW_W, yy), 1)
    # affiches du monde (décor placé par les segments)
    for d in world.decor:
        sx = int(d["x"] - cam_x)
        if sx < -160 or sx > VIEW_W + 40:
            continue
        sy = int(d["y"])
        if d["kind"] == "poster":
            slogans = th["affiches"]
            txt = slogans[d.get("slogan", 0) % len(slogans)]
            w, h = 132, 84
            pygame.draw.rect(surf, (245, 240, 225), (sx, sy, w, h))
            pygame.draw.rect(surf, th["accent"], (sx, sy, w, 16))
            pygame.draw.rect(surf, shade(th["accent"], 0.55), (sx, sy, w, h), 3)
            lignes = wrap(txt, 15, w - 14, bold=True)
            for j, ln in enumerate(lignes[:3]):
                draw_text(surf, ln, sx + w // 2, sy + 24 + j * 19, 15, NOIR, True, "center", False)
        elif d["kind"] == "plant":
            base_y = sy + 30
            pygame.draw.rect(surf, (120, 78, 52), (sx - 8, base_y - 14, 20, 16))
            for k in range(5):
                ang = -0.9 + k * 0.45
                pygame.draw.line(surf, (70, 140, 80),
                                 (sx + 2, base_y - 12),
                                 (sx + 2 + int(18 * math.sin(ang)), base_y - 12 - int(20 * math.cos(ang))), 3)
        elif d["kind"] == "clock":
            pygame.draw.circle(surf, (245, 240, 225), (sx + 16, sy + 16), 16)
            pygame.draw.circle(surf, th["accent"], (sx + 16, sy + 16), 16, 3)
            a = t * 0.3
            pygame.draw.line(surf, NOIR, (sx + 16, sy + 16),
                             (sx + 16 + int(11 * math.cos(a)), sy + 16 + int(11 * math.sin(a))), 3)
            pygame.draw.line(surf, NOIR, (sx + 16, sy + 16),
                             (sx + 16 + int(7 * math.cos(-a * 2)), sy + 16 + int(7 * math.sin(-a * 2))), 3)
        elif d["kind"] in ("comptoir", "neon", "postit"):
            _draw_decor_theme(surf, world, d, sx, sy, t)


# ======================================================================
# Tuiles
# ======================================================================

def draw_tiles(surf, world, cam_x, t):
    th = world.theme
    tx0 = max(0, int(cam_x // TILE) - 1)
    tx1 = min(world.width_tiles - 1, int((cam_x + VIEW_W) // TILE) + 1)
    shaking = getattr(world, "crumble_shake", set())
    for ty in range(world.height_tiles):
        for tx in range(tx0, tx1 + 1):
            ch = world.grid[ty][tx]
            if ch == ".":
                continue
            if ch == "C" and (tx, ty) in world.crumble_broken:
                continue
            x = int(tx * TILE - cam_x)
            y = ty * TILE
            if ch == "#":
                pygame.draw.rect(surf, th["sol"], (x, y, TILE, TILE))
                above = world.tile(tx, ty - 1)
                if above not in ("#", "X"):
                    pygame.draw.rect(surf, th["sol_haut"], (x, y, TILE, 9))
                    pygame.draw.rect(surf, shade(th["sol_haut"], 0.75), (x, y + 9, TILE, 2))
                if (tx * 7 + ty * 13) % 5 == 0 and above != "#":
                    pygame.draw.rect(surf, shade(th["sol"], 0.82), (x + 8, y + 14, 13, 3))
                if world.tile(tx, ty + 1) == "#":
                    pygame.draw.rect(surf, shade(th["sol"], 0.78), (x, y + TILE - 3, TILE, 2))
                if above != "#" and (tx * 11 + ty * 5) % 7 == 0:
                    pygame.draw.rect(surf, (238, 232, 212), (x + 5, y + 11, 8, 2))
                # variantes de sol par thème (aucun asset : formes simples)
                meub = th.get("meubles", "generique")
                exposition = above not in ("#", "X")
                if meub == "guichets":
                    pygame.draw.line(surf, shade(th["sol"], 0.78), (x + TILE - 1, y), (x + TILE - 1, y + TILE), 2)
                    pygame.draw.line(surf, shade(th["sol"], 0.78), (x, y + TILE - 1), (x + TILE, y + TILE - 1), 2)
                elif meub == "cubicules" and (tx * 31 + ty * 17) % 5 == 0:
                    pygame.draw.rect(surf, shade(th["sol"], 0.7), (x + 6 + (tx * 7) % 16, y + 6 + (ty * 11) % 16, 3, 2))
                elif meub == "navigateurs" and exposition and (tx + ty) % 2 == 0:
                    pygame.draw.circle(surf, shade(th["sol_haut"], 0.85), (x + 15, y + 18), 2)
                elif meub == "salon":
                    pygame.draw.line(surf, shade(th["sol"], 0.72), (x, y + 18), (x + TILE, y + 18), 2)
                    if exposition:
                        pygame.draw.rect(surf, (148, 42, 42), (x, y, TILE, 11))
                        pygame.draw.rect(surf, OR, (x, y + 11, TILE, 2))
                elif meub == "serveurs" and exposition and (tx * 13 + ty * 7) % 3 == 0:
                    pygame.draw.line(surf, th["accent"], (x + 3, y + 19), (x + TILE - 3, y + 19), 2)
                    pygame.draw.circle(surf, th["accent"], (x + 15, y + 19), 3)
                elif meub == "rayons":
                    pygame.draw.line(surf, shade(th["sol"], 0.78), (x + TILE - 1, y), (x + TILE - 1, y + TILE), 2)
                    if exposition and tx % 6 == 0:
                        pygame.draw.rect(surf, th["accent"], (x, y + 12, TILE, 3))
                # sous-face d'une mezzanine à glissade : indiquer la manœuvre
                if above == "#" and world.tile(tx, ty + 1) == "." and world.tile(tx, ty + 2) == "#" and tx % 3 == 0:
                    draw_text(surf, "GLISSER", x + TILE // 2, y + 9, 10, BLANC, True, "center")
            elif ch == "X":
                pygame.draw.rect(surf, shade(th["sol"], 0.6), (x, y, TILE, TILE))
                for bx in (5, 14, 23):
                    pygame.draw.rect(surf, th["accent"], (x + bx, y, 3, TILE))
                pygame.draw.rect(surf, th["accent"], (x, y + 12, TILE, 4))
            elif ch == "=":
                pygame.draw.rect(surf, (154, 108, 66), (x, y, TILE, 10))
                pygame.draw.rect(surf, (190, 144, 96), (x, y, TILE, 4))
            elif ch == "C":
                off = 1 if (tx, ty) in shaking and int(t * 24) % 2 else 0
                pygame.draw.rect(surf, (206, 122, 52), (x + off, y, TILE, 12))
                pygame.draw.line(surf, (120, 62, 24), (x + 6 + off, y + 2), (x + 14 + off, y + 10), 2)
                pygame.draw.line(surf, (120, 62, 24), (x + 20 + off, y + 1), (x + 15 + off, y + 9), 2)
            elif ch == "^":
                pygame.draw.rect(surf, (120, 44, 44), (x, y + TILE - 10, TILE, 10))
                n = 3
                for i in range(n):
                    x0 = x + i * (TILE // n)
                    pygame.draw.polygon(surf, (224, 84, 74),
                                        [(x0, y + TILE - 8), (x0 + TILE // n // 2, y + 6), (x0 + TILE // n, y + TILE - 8)])
                if tx % 4 == 0:
                    draw_text(surf, "NON", x + TILE // 2, y + TILE - 22, 11, BLANC, True, "center")


# ======================================================================
# Objets du monde
# ======================================================================

def draw_exit(surf, world, cam_x, t):
    x = int(world.exit_x - cam_x)
    if x < -80 or x > VIEW_W + 80:
        return
    y = world.exit_y
    lock = world.exit_locked
    col_porte = (96, 84, 92) if lock else shade(world.theme["accent"], 0.85)
    pygame.draw.rect(surf, col_porte, (x, y, world.exit_w, world.exit_h))
    pygame.draw.rect(surf, BLANC, (x + 4, y + 6, world.exit_w - 8, 20))
    obj = world.defn.get("objectif", "Sortie")
    pygame.draw.rect(surf, (245, 240, 225), (x - 16, y - 24, world.exit_w + 32, 40))
    pygame.draw.rect(surf, world.theme["accent"], (x - 16, y - 24, world.exit_w + 32, 40), 2)
    for j, ln in enumerate(wrap(obj, 11, world.exit_w + 26, bold=True)[:2]):
        draw_text(surf, ln, x + world.exit_w // 2, y - 18 + j * 13, 11, NOIR, True, "center")
    pygame.draw.circle(surf, OR, (x + world.exit_w - 7, y + 34), 3)
    if lock:
        draw_text(surf, "X", x + world.exit_w // 2, y + 30, 22, ROUGE, True, "center")
    else:
        bob = int(math.sin(t * 5) * 2)
        draw_text(surf, "▶", x + world.exit_w // 2, y + 26 + bob, 18, BLANC, True, "center")


def draw_checkpoints_signs(springs, checkpoints, signs, surf, world, cam_x, t, near_sign=False):
    for c in checkpoints:
        x = int(c["x"] - cam_x)
        if x < -70 or x > VIEW_W + 70:
            continue
        bas = c["y"] + c["h"]
        pygame.draw.rect(surf, (120, 104, 84), (x + 16, bas - 6, 5, 6))
        pygame.draw.rect(surf, (238, 232, 212), (x, c["y"] + 10, c["w"], 40))
        pygame.draw.rect(surf, world.theme["accent"], (x, c["y"] + 10, c["w"], 40), 3)
        pygame.draw.rect(surf, world.theme["accent"], (x, c["y"] + 10, c["w"], 12))
        if c.get("active"):
            draw_text(surf, "OK", x + c["w"] // 2, c["y"] + 26, 15, (52, 140, 80), True, "center")
            pygame.draw.circle(surf, (90, 220, 130), (x + c["w"] // 2, c["y"] + 4), 4)
        else:
            draw_text(surf, "SUIVANT", x + c["w"] // 2, c["y"] + 26, 10, (130, 124, 110), True, "center")
    for s in signs:
        x = int(s["x"] - cam_x)
        if x < -60 or x > VIEW_W + 60:
            continue
        est_proche = near_sign is True or near_sign is s
        bas = s["y"] + s["h"]
        pygame.draw.rect(surf, (110, 90, 66), (x + 12, bas - 30, 5, 30))
        pygame.draw.rect(surf, (250, 244, 214), (x, bas - 52, 30, 26))
        pygame.draw.rect(surf, world.theme["accent"] if est_proche else (150, 120, 80),
                         (x, bas - 52, 30, 26), 3 if est_proche else 2)
        draw_text(surf, "?", x + 15, bas - 50, 17, world.theme["accent"], True, "center")
        if est_proche:
            bob = int(math.sin(t * 6) * 2)
            draw_text(surf, "E", x + 15, bas - 74 + bob, 15, OR, True, "center")
    for sp in springs:
        x = int(sp["x"] - cam_x)
        if x < -50 or x > VIEW_W + 50:
            continue
        bas = sp["y"] + sp["h"]
        anim = sp.get("anim", 0.0)
        hauteur = 12 if anim > 0 else 18
        pygame.draw.rect(surf, (90, 84, 100), (x, bas - 4, sp["w"], 4))
        points = []
        for i in range(6):
            sx = x + 4 if i % 2 == 0 else x + sp["w"] - 4
            sy = bas - 4 - (hauteur * i // 5)
            points.append((sx, sy))
        if len(points) > 1:
            pygame.draw.lines(surf, (210, 90, 70), False, points, 3)
        pygame.draw.rect(surf, ROUGE, (x - 2, bas - 4 - hauteur, sp["w"] + 4, 6))


def draw_movers(surf, movers, cam_x):
    for m in movers:
        x = int(m.x - cam_x)
        if x < -m.w - 40 or x > VIEW_W + 40:
            continue
        pygame.draw.rect(surf, (96, 94, 110), (x, int(m.y), int(m.w), int(m.h)))
        pygame.draw.rect(surf, (170, 168, 180), (x, int(m.y), int(m.w), 4))
        pygame.draw.circle(surf, OR, (x + 10, int(m.y + m.h / 2)), 3)
        pygame.draw.circle(surf, OR, (x + int(m.w) - 10, int(m.y + m.h / 2)), 3)


def draw_pickups(surf, pickups, cam_x, t):
    for p in pickups:
        if p.taken:
            continue
        x = int(p.cx - cam_x)
        y = int(p.cy + math.sin(t * 3 + p.phase) * 2)
        if x < -40 or x > VIEW_W + 40:
            continue
        if p.kind == "coin":
            s = abs(math.cos(t * 4 + p.phase)) * 0.75 + 0.25
            pygame.draw.ellipse(surf, OR, (x - 8 * s - 1, y - 9, 16 * s + 2, 18))
            pygame.draw.ellipse(surf, (250, 220, 130), (x - 8 * s, y - 8, 16 * s, 16))
            draw_text(surf, "€", x, y - 7, 12, (146, 98, 20), True, "center", False)
        elif p.kind == "cv":
            pygame.draw.rect(surf, BLANC, (x - 10, y - 13, 20, 26))
            pygame.draw.rect(surf, (150, 140, 120), (x - 10, y - 13, 20, 26), 2)
            for i in range(3):
                pygame.draw.line(surf, (120, 118, 110), (x - 6, y - 6 + i * 6), (x + 6, y - 6 + i * 6), 2)
            draw_text(surf, "CV", x, y - 24, 11, ROUGE, True, "center")
        elif p.kind == "like":
            pygame.draw.circle(surf, (214, 84, 128), (x, y), 13)
            pygame.draw.circle(surf, (232, 110, 150), (x, y), 11)
            draw_text(surf, "♥", x, y - 10, 17, BLANC, True, "center", False)
        elif p.kind == "cafe":
            pygame.draw.rect(surf, (240, 236, 224), (x - 9, y - 4, 18, 13))
            pygame.draw.arc(surf, (180, 120, 80), (x + 7, y - 2, 10, 10), -1.2, 1.4, 3)
            pygame.draw.rect(surf, (120, 70, 40), (x - 10, y - 8, 20, 5))
            for sx_off in (-4, 3):
                vapeur = int((t * 14 + p.phase * 6) % 10)
                pygame.draw.line(surf, (200, 200, 200), (x + sx_off, y - 10 - vapeur), (x + sx_off + 2, y - 16 - vapeur), 2)


# ======================================================================
# Personnages
# ======================================================================

def _flash(surf, rect, ent):
    if getattr(ent, "flash", 0) > 0:
        overlay = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        overlay.fill((255, 255, 255, 150))
        surf.blit(overlay, rect.topleft)


def draw_player(surf, p, cam_x, t, dashing=False):
    if p.invuln > 0 and int(t * 18) % 2 == 0:
        return
    x = int(p.x - cam_x)
    y = int(p.y)
    d = p.dir
    cx = x + p.w // 2
    bas = y + p.h
    costume = (52, 62, 92)
    if p.crouching:
        # corps bas, jambes en avant : pose de glissade
        pygame.draw.rect(surf, costume, (cx - 12, bas - 13, 20, 9))
        pygame.draw.line(surf, costume, (cx + 2, bas - 5), (cx + 15 * d, bas - 3), 5)
        pygame.draw.line(surf, shade(costume, 0.8), (cx - 4, bas - 4), (cx + 13 * d, bas - 2), 4)
        pygame.draw.circle(surf, (232, 190, 150), (cx + 9 * d, bas - 16), 7)
        pygame.draw.arc(surf, (60, 44, 30), (cx + 2 * d, bas - 20, 12, 8), 0, 3.1, 4)
        pygame.draw.rect(surf, BLANC, (cx + 13 * d - 4, bas - 22, 12, 15))
        pygame.draw.rect(surf, (150, 140, 120), (cx + 13 * d - 4, bas - 22, 12, 15), 2)
        return
    # squash & stretch autour des pieds (saut = étiré, atterrissage = écrasé)
    sq = max(-0.32, min(0.30, getattr(p, "squash", 0.0)))
    sy = 1.0 + sq
    sx = max(0.72, min(1.34, 2.0 - sy))
    if dashing:
        sx = max(sx, 1.22)
        sy = min(sy, 1.08)

    def PX(dx):
        return cx + dx * sx

    def PY(up):
        return bas - up * sy

    course = math.sin(p.anim * 11) if p.on_ground and abs(p.vx) > 20 else 0.0
    # jambes
    pygame.draw.line(surf, shade(costume, 0.75), (PX(-3), PY(15)), (PX(-3 + course * 7), PY(1)), 5)
    pygame.draw.line(surf, shade(costume, 0.65), (PX(3), PY(15)), (PX(3 - course * 7), PY(1)), 5)
    pygame.draw.rect(surf, (40, 30, 24), (PX(-6 + course * 7), PY(3), 7 * sx, 3 * sy))
    pygame.draw.rect(surf, (40, 30, 24), (PX(1 - course * 7), PY(3), 7 * sx, 3 * sy))
    # torse costume + chemise + cravate
    pygame.draw.rect(surf, costume, (PX(-10), PY(23), 20 * sx, 18 * sy))
    pygame.draw.polygon(surf, BLANC, [(PX(-4), PY(22)), (PX(4), PY(22)), (PX(0), PY(12))])
    pygame.draw.polygon(surf, ROUGE, [(PX(-2), PY(21)), (PX(2), PY(21)), (PX(0), PY(10))])
    # bras arrière + serviette
    pygame.draw.line(surf, costume, (PX(-8 * d), PY(19)), (PX(-11 * d), PY(9)), 4)
    pygame.draw.rect(surf, (130, 92, 58), (PX(-15 * d - 4), PY(10), 11 * sx, 8 * sy))
    # bras avant tenant un CV
    pygame.draw.line(surf, costume, (PX(8 * d), PY(19)), (PX(12 * d), PY(11)), 4)
    pygame.draw.rect(surf, BLANC, (PX(11 * d - 3), PY(15), 9 * sx, 12 * sy))
    pygame.draw.rect(surf, (150, 140, 120), (PX(11 * d - 3), PY(15), 9 * sx, 12 * sy), 1)
    # tête
    rayon = max(5, int(8 * min(sx, sy)))
    pygame.draw.circle(surf, (232, 190, 150), (PX(0), PY(27)), rayon)
    pygame.draw.arc(surf, (60, 44, 30), (PX(-8), PY(36), 16 * sx, 10 * sy), 0, 3.1, 5)
    pygame.draw.circle(surf, NOIR, (PX(4 * d), PY(27)), 1)
    if dashing:
        for i in range(1, 4):
            pygame.draw.line(surf, (180, 220, 255), (PX(-d * (12 + i * 8)), PY(24 - i * 5)),
                             (PX(-d * (22 + i * 8)), PY(24 - i * 5)), 3)


def draw_enemy(surf, e, cam_x, t):
    if e.dead:
        return
    x = int(e.x - cam_x)
    y = int(e.y)
    rect = pygame.Rect(x, y, int(e.w), int(e.h))
    if e.kind == "walker":
        d = e.dir
        cx = x + e.w // 2
        pas = math.sin(e.anim * 10) * 5
        pygame.draw.line(surf, (70, 66, 78), (cx - 3, y + 18), (cx - 3 + int(pas), y + 29), 5)
        pygame.draw.line(surf, (58, 54, 66), (cx + 3, y + 18), (cx + 3 - int(pas), y + 29), 5)
        pygame.draw.rect(surf, (88, 84, 100), (x + 4, y + 8, 20, 14))
        pygame.draw.rect(surf, BLANC, (x + 15 * (d > 0) - (6 if d > 0 else -2), y + 11, 10, 13))
        pygame.draw.rect(surf, (150, 140, 120), (x + 15 * (d > 0) - (6 if d > 0 else -2), y + 11, 10, 13), 1)
        pygame.draw.circle(surf, (232, 196, 160), (cx, y + 6), 7)
        pygame.draw.arc(surf, (40, 36, 44), (cx - 7, y - 2, 14, 9), 0, 3.1, 4)
        pygame.draw.line(surf, ROUGE, (cx, y + 10), (cx + 3 * d, y + 20), 3)
    elif e.kind == "turret":
        pygame.draw.rect(surf, (96, 92, 112), (x + 3, y + 16, 24, 26))
        pygame.draw.rect(surf, (200, 196, 210), (x, y + 14, 30, 8))
        pygame.draw.circle(surf, (232, 196, 160), (x + 15, y + 11), 8)
        pygame.draw.arc(surf, (40, 36, 44), (x + 7, y + 2, 16, 10), 0, 3.1, 4)
        en_charge = getattr(e, "timer", 9) < 0.3
        if en_charge:
            pygame.draw.circle(surf, (232, 80, 60), (x + 15 + e.dir * 3, y + 11), 11, 2)
        pygame.draw.circle(surf, ROUGE if en_charge else NOIR, (x + 15 + e.dir * 3, y + 11), 2)
        bout = x + 15 + e.dir * (22 - getattr(e, "recoil", 0.0) * 90)
        pygame.draw.rect(surf, (50, 48, 60), (min(x + 15, bout), y + 17, 22, 5))
        draw_text(surf, "CV?", x + 15, y + 26, 10, BLANC, True, "center")
    elif e.kind == "drone":
        cx, cy = x + e.w // 2, y + e.h // 2
        for sgn in (-1, 1):
            rot = int(math.sin(t * 40 + sgn) * 10)
            pygame.draw.line(surf, (160, 160, 175), (cx + sgn * 10, y + 2), (cx + sgn * 10 + rot, y - 2), 3)
            pygame.draw.line(surf, (160, 160, 175), (cx + sgn * 10, y + 2), (cx + sgn * 10 - rot, y - 2), 3)
        pygame.draw.ellipse(surf, (56, 54, 78), (x, y + 5, e.w, 16))
        pygame.draw.circle(surf, (220, 70, 60), (cx + e.dir * 5, cy + 1), 5)
        pygame.draw.circle(surf, BLANC, (cx + e.dir * 5, cy + 1), 2)
        pygame.draw.rect(surf, BLANC, (cx - 6, cy + 10, 12, 9))
        pygame.draw.rect(surf, (150, 140, 120), (cx - 6, cy + 10, 12, 9), 1)
    elif e.kind == "colere":
        d = e.dir
        tremble = int(math.sin(t * 55) * 2) if e.state == "tell" else 0
        cx = x + e.w // 2 + tremble
        pas = math.sin(e.anim * 10) * 5 if e.state == "patrol" else 0
        pygame.draw.line(surf, (70, 66, 78), (cx - 3, y + 18), (cx - 3 + int(pas), y + 29), 5)
        pygame.draw.line(surf, (58, 54, 66), (cx + 3, y + 18), (cx + 3 - int(pas), y + 29), 5)
        corps = (196, 70, 58) if e.state == "tell" else (168, 84, 70)
        pygame.draw.rect(surf, corps, (x + 4 + tremble, y + 8, 20, 14))
        pygame.draw.circle(surf, (232, 196, 160), (cx, y + 6 + (2 if e.state == "tired" else 0)), 7)
        pygame.draw.arc(surf, (150, 40, 30), (cx - 7, y - 2, 14, 9), 0, 3.1, 4)
        pygame.draw.line(surf, NOIR, (cx + 1, y + 4), (cx + 5 * d, y + 3), 2)
        pygame.draw.line(surf, NOIR, (cx - 1, y + 4), (cx - 5 * d, y + 3), 2)
        if e.state == "tell":
            draw_text(surf, "!", cx, y - 22 + int(math.sin(t * 12) * 2), 20, (232, 60, 50), True, "center")
        elif e.state == "charge":
            for sgn in (-1, 1):
                pygame.draw.line(surf, (250, 248, 240), (cx - d * 16, y + 8 + sgn * 6),
                                 (cx - d * 30, y + 8 + sgn * 6), 3)
        elif e.state == "tired":
            draw_text(surf, "…", cx, y - 16, 14, (120, 118, 130), True, "center", False)
    elif e.kind == "chasseur":
        cx, cy = x + e.w // 2, y + e.h // 2
        if e.state == "tell":
            ax, ay = int(e.aim_x - cam_x), int(e.aim_y)
            for pas in range(1, 12):
                f = pas / 12.0
                pygame.draw.circle(surf, (232, 70, 60), (int(cx + (ax - cx) * f), int(cy + (ay - cy) * f)), 2)
        for sgn in (-1, 1):
            rot = int(math.sin(t * 40 + sgn) * 10)
            pygame.draw.line(surf, (160, 160, 175), (cx + sgn * 10, y + 2), (cx + sgn * 10 + rot, y - 2), 3)
        cligne = e.state == "tell" and int(t * 16) % 2 == 0
        pygame.draw.ellipse(surf, (200, 80, 70) if cligne else (56, 54, 78), (x, y + 5, e.w, 16))
        pygame.draw.polygon(surf, BLANC, [(cx - 4, cy - 4), (cx + 4, cy - 4), (cx, cy + 7)])
        pygame.draw.line(surf, ROUGE, (cx, cy - 3), (cx, cy + 6), 3)
        pygame.draw.circle(surf, (220, 70, 60), (cx + e.dir * 5, cy + 1), 5)
        pygame.draw.rect(surf, (110, 76, 44), (cx - 12, cy + 10, 16, 10))
    elif e.kind == "photocopieuse":
        pygame.draw.rect(surf, (196, 192, 204), (x + 2, y + 18, 26, 24))
        pygame.draw.rect(surf, (120, 116, 136), (x, y + 12, 30, 9))
        pygame.draw.rect(surf, BLANC, (x + 8, y + 2, 14, 12))
        pygame.draw.rect(surf, (150, 140, 120), (x + 8, y + 2, 14, 12), 2)
        for j in range(3):
            pygame.draw.line(surf, (150, 140, 120), (x + 11, y + 5 + j * 3), (x + 19, y + 5 + j * 3), 1)
        voyant = e.state == "burst" or (e.state == "idle" and e.timer < 0.3)
        pygame.draw.circle(surf, (232, 70, 60) if voyant else (90, 90, 105), (x + 15 + e.dir * 6, y + 15), 4)
        draw_text(surf, "COPIE", x + 15, y + 27, 9, shade((120, 116, 136), 0.8), True, "center", False)
        bout = x + 15 + e.dir * 16
        pygame.draw.rect(surf, (50, 48, 60), (min(x + 15, bout), y + 13, 16, 4))
        if e.state == "steam":
            for k in range(3):
                montant = ((t * 30 + k * 9) % 26)
                pygame.draw.circle(surf, (235, 238, 242), (x + 6 + k * 9, y - 4 - int(montant)), 5 + k)
    elif e.kind == "assistante":
        d = e.dir
        cx = x + e.w // 2
        pas = math.sin(e.anim * 10) * 5
        pygame.draw.line(surf, (70, 66, 78), (cx - 3, y + 18), (cx - 3 + int(pas), y + 29), 5)
        pygame.draw.line(surf, (58, 54, 66), (cx + 3, y + 18), (cx + 3 - int(pas), y + 29), 5)
        pygame.draw.rect(surf, (104, 72, 120), (x + 4, y + 8, 20, 14))
        pygame.draw.circle(surf, (232, 196, 160), (cx, y + 6), 7)
        pygame.draw.circle(surf, (60, 44, 30), (cx - 2 * d, y - 2), 4)
        pygame.draw.line(surf, NOIR, (cx - 5, y + 5), (cx + 7, y + 5), 1)
        pygame.draw.line(surf, NOIR, (cx + 1, y + 11), (cx + 5 * d, y + 11), 2)
        # classeur-bouclier côté face
        bx = x + e.w - 2 if d > 0 else x - 12
        pygame.draw.rect(surf, (140, 96, 52), (bx, y + 2, 14, 30))
        pygame.draw.rect(surf, BLANC, (bx + 3, y + 8, 8, 10))
        pygame.draw.rect(surf, OR, (bx, y + 2, 14, 3))
    elif e.kind == "scan":
        cx, cy = x + e.w // 2, y + e.h // 2
        if e.state == "verrou":
            lx, ly = int(e.lock_x - cam_x), int(e.lock_y)
            pygame.draw.line(surf, (232, 60, 50), (cx, cy), (lx, ly), 2)
            pygame.draw.circle(surf, (232, 60, 50), (lx, ly), 9, 2)
            pygame.draw.line(surf, (232, 60, 50), (lx - 13, ly), (lx - 6, ly), 2)
            pygame.draw.line(surf, (232, 60, 50), (lx + 6, ly), (lx + 13, ly), 2)
            pygame.draw.line(surf, (232, 60, 50), (lx, ly - 13), (lx, ly - 6), 2)
            pygame.draw.line(surf, (232, 60, 50), (lx, ly + 6), (lx, ly + 13), 2)
        if e.state == "dash":
            vx, vy = getattr(e, "vx", 0.0), getattr(e, "vy", 0.0)
            for sgn in (-1, 0, 1):
                pygame.draw.line(surf, (160, 230, 245),
                                 (cx - vx * 0.05 + sgn * 5, cy - vy * 0.05),
                                 (cx - vx * 0.13 + sgn * 5, cy - vy * 0.13), 3)
        for sgn in (-1, 1):
            rot = int(math.sin(t * 40 + sgn) * 10)
            pygame.draw.line(surf, (160, 160, 175), (cx + sgn * 10, y + 2), (cx + sgn * 10 + rot, y - 2), 3)
        pygame.draw.ellipse(surf, (44, 42, 66), (x, y + 5, e.w, 16))
        pygame.draw.circle(surf, (120, 205, 220), (cx + e.dir * 4, cy + 1), 7, 3)
        pygame.draw.circle(surf, (232, 80, 60) if e.state == "verrou" else (120, 205, 220),
                           (cx + e.dir * 4, cy + 1), 3)
    elif e.kind == "boss":
        d = e.dir
        cx = x + e.w // 2
        bas = y + e.h
        costume = (74, 58, 104)
        pygame.draw.line(surf, shade(costume, 0.7), (cx - 10, bas - 26), (cx - 14, bas - 2), 8)
        pygame.draw.line(surf, shade(costume, 0.6), (cx + 10, bas - 26), (cx + 15, bas - 2), 8)
        pygame.draw.rect(surf, costume, (cx - 24, y + 22, 48, 34))
        pygame.draw.polygon(surf, BLANC, [(cx - 8, y + 24), (cx + 8, y + 24), (cx, y + 42)])
        pygame.draw.polygon(surf, (120, 205, 220), [(cx - 4, y + 25), (cx + 4, y + 25), (cx, y + 48)])
        pygame.draw.line(surf, costume, (cx + 20 * d, y + 28), (cx + 30 * d, y + 40), 7)
        pygame.draw.rect(surf, (40, 38, 54), (cx + 26 * d - 8, y + 36, 20, 14))
        # tête-écran
        pygame.draw.rect(surf, (34, 32, 48), (cx - 17, y + 2, 34, 24))
        pygame.draw.rect(surf, (120, 205, 220), (cx - 13, y + 6, 26, 16))
        for ex in (-6, 6):
            pygame.draw.circle(surf, NOIR, (cx + ex + d * 2, y + 12), 3)
        pygame.draw.line(surf, NOIR, (cx - 7, y + 19), (cx + 7, y + 19), 2)
        pygame.draw.rect(surf, OR, (cx + 22 * d - 9, y + 52, 18, 13))
        draw_text(surf, "CV", cx + 22 * d, y + 53, 10, NOIR, True, "center", False)
    _flash(surf, rect, e)


def draw_projectile(surf, p, cam_x):
    x = int(p.x - cam_x)
    y = int(p.y)
    if p.kind == "feuille":
        ux, uy = math.cos(p.spin * 0.7), math.sin(p.spin * 0.7)
        vx_, vy_ = -uy, ux
        pts = [(x + int(11 * ux + 8 * vx_), y + int(11 * uy + 8 * vy_)),
               (x + int(11 * ux - 8 * vx_), y + int(11 * uy - 8 * vy_)),
               (x + int(-11 * ux - 8 * vx_), y + int(-11 * uy - 8 * vy_)),
               (x + int(-11 * ux + 8 * vx_), y + int(-11 * uy + 8 * vy_))]
        pygame.draw.polygon(surf, BLANC, pts)
        pygame.draw.polygon(surf, (150, 140, 120), pts, 1)
        for off in (-3, 0, 3):
            pygame.draw.line(surf, (170, 166, 150),
                             (x + int(-7 * ux + off * vx_), y + int(-7 * uy + off * vy_)),
                             (x + int(7 * ux + off * vx_), y + int(7 * uy + off * vy_)), 1)
    elif p.kind == "question":
        pygame.draw.circle(surf, (120, 205, 220), (x, y), 10)
        pygame.draw.circle(surf, (74, 58, 104), (x, y), 10, 2)
        draw_text(surf, "?", x, y - 9, 15, NOIR, True, "center", False)
    else:
        pts = []
        for i in range(4):
            a = p.spin + i * math.pi / 2 + 0.4
            pts.append((x + int(10 * math.cos(a)), y + int(8 * math.sin(a))))
        pygame.draw.polygon(surf, BLANC, pts)
        pygame.draw.polygon(surf, (150, 140, 120), pts, 1)


def draw_particles(surf, particles, cam_x):
    """Particules par formes : cercle, confetti (rect tourné), étincelle, anneau."""
    for pt in particles:
        x = int(pt["x"] - cam_x)
        y = int(pt["y"])
        if x < -60 or x > VIEW_W + 60 or y < -60 or y > VIEW_H + 60:
            continue
        prog = max(0.0, min(1.0, pt["life"] / pt["max_life"])) if pt["max_life"] else 0.0
        col = shade(pt["color"], 0.35 + 0.65 * prog)
        shape = pt.get("shape", "circle")
        size = pt["size"]
        if shape == "ring":
            rayon = int(size + (1.0 - prog) * 52)
            if rayon > 1:
                pygame.draw.circle(surf, col, (x, y), rayon, 3)
        elif shape == "rect":
            w = max(2.0, size * 1.9 * (0.4 + 0.6 * prog))
            h = max(2.0, size * 1.1 * (0.4 + 0.6 * prog))
            a = pt.get("rot", 0.0)
            ca, sa = math.cos(a), math.sin(a)
            pts = []
            for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)):
                pts.append((x + dx * ca - dy * sa, y + dx * sa + dy * ca))
            pygame.draw.polygon(surf, col, pts)
        elif shape == "spark":
            pygame.draw.line(surf, col, (x, y),
                             (x - pt.get("vx", 0) * 0.045, y - pt.get("vy", 0) * 0.045), 2)
        else:
            rayon = max(1, int(size * (0.35 + 0.65 * prog)))
            pygame.draw.circle(surf, col, (x, y), rayon)


def draw_popups(surf, popups, cam_x, t):
    """Textes flottants de score/feedback (montrent puis rétrécissent)."""
    for pp in popups:
        x = int(pp["x"] - cam_x)
        y = int(pp["y"])
        prog = max(0.0, min(1.0, pp["life"] / pp["max_life"])) if pp["max_life"] else 0.0
        age = 1.0 - prog
        scale = 1.45 - 0.45 * min(1.0, age * 4)
        size = max(10, int(pp["size"] * scale))
        col = shade(pp["color"], 0.45 + 0.55 * prog)
        draw_text(surf, pp["text"], x, y, size, col, True, "center")


def draw_shadow(surf, world, cam_x, cx, bottom, w):
    """Ombre portée douce sous une entité, projetée sur le sol dessous."""
    tx = int(cx // TILE)
    gy = None
    for ty in range(int(bottom // TILE), ROWS):
        ch = world.tile(tx, ty)
        if world.is_solid(tx, ty) or ch == "=":
            gy = ty * TILE
            break
    if gy is None:
        return
    dist = gy - bottom
    if dist < -4 or dist > 230:
        return
    largeur = max(10, int(w * (1.15 - dist / 600.0)))
    alpha = max(25, int(130 * (1.0 - dist / 270.0)))
    tmp = pygame.Surface((largeur, 12), pygame.SRCALPHA)
    pygame.draw.ellipse(tmp, (10, 8, 16, alpha), (0, 2, largeur, 8))
    surf.blit(tmp, (int(cx - cam_x - largeur / 2), int(gy - 6)))


_edges_cache = {}


def _edge_surface(color):
    if color in _edges_cache:
        return _edges_cache[color]
    img = pygame.Surface((VIEW_W, VIEW_H), pygame.SRCALPHA)
    for layer in range(18):
        inset = layer * 6
        alpha = int(85 * (1.0 - layer / 18.0))
        pygame.draw.rect(img, color + (alpha,),
                         (inset, inset, VIEW_W - 2 * inset, VIEW_H - 2 * inset), 6)
    _edges_cache[color] = img
    return img


def draw_edge_glow(surf, color, strength):
    """Vignettage coloré en bord d'écran (cache, coût nul par frame)."""
    if strength <= 0.01:
        return
    img = _edge_surface(color)
    img.set_alpha(max(0, min(255, int(255 * strength))))
    surf.blit(img, (0, 0))


# ======================================================================
# HUD / dialogues / menus
# ======================================================================

def fmt_time(sec):
    sec = int(max(0, sec))
    return "%d:%02d" % (sec // 60, sec % 60)


def draw_hud(surf, game):
    bar = pygame.Surface((VIEW_W, 46), pygame.SRCALPHA)
    bar.fill((22, 20, 30, 178))
    surf.blit(bar, (0, 0))
    p = game.player
    # motivation : 5 serviettes
    draw_text(surf, "MOTIVATION", 14, 6, 12, OR_CLAIR, True)
    for i in range(game.max_motivation):
        x = 14 + i * 30
        rempli = i < int(math.ceil(p.motivation))
        col = (232, 96, 84) if rempli else (80, 76, 90)
        pygame.draw.rect(surf, col, (x, 24, 24, 16))
        pygame.draw.rect(surf, shade(col, 0.7), (x + 6, 19, 12, 6), 2)
        pygame.draw.rect(surf, OR, (x + 10, 30, 4, 5))
    # compteurs
    y = 8
    pygame.draw.rect(surf, BLANC, (212, y, 16, 20))
    pygame.draw.rect(surf, (150, 140, 120), (212, y, 16, 20), 2)
    or_nom = game.world.theme.get("or_nom", "CV") if game.world else "CV"
    draw_text(surf, "%s %d/%d" % (or_nom, game.cv_count, game.world.cv_total), 234, y + 2, 16, BLANC, True)
    draw_text(surf, "€ %d" % game.coins, 360, y + 2, 16, OR_CLAIR, True)
    draw_text(surf, "SCORE %d" % game.score, 470, y + 2, 16, BLANC, True)
    if game.combo > 1:
        s = 17 + int(3 * math.sin(game.time * 10))
        draw_text(surf, "COMBO x%d" % game.combo, VIEW_W - 14, 44, s, (255, 160, 90), True, "right")
    if p.abilities.get("dash"):
        frac = 1.0 if p.dash_cd <= 0 else max(0.0, 1.0 - p.dash_cd / (DASH_COOLDOWN + DASH_TIME))
        pygame.draw.rect(surf, (80, 76, 90), (212, 34, 110, 7))
        pygame.draw.rect(surf, (120, 205, 220), (212, 34, int(110 * frac), 7))
        draw_text(surf, "DASH", 328, 30, 11, (160, 220, 240), True)
    tele = game.level.get("code", "") + " " + game.level.get("titre", "")
    draw_text(surf, tele, VIEW_W - 14, 8, 15, BLANC, True, "right")
    par = game.level.get("par", 0)
    txt_t = fmt_time(game.level_time) + ("  (par %s)" % fmt_time(par) if par else "")
    draw_text(surf, txt_t, VIEW_W - 14, 27, 13, (190, 186, 200), True, "right")
    if game.boss is not None and not game.boss.dead:
        frac = max(0.0, game.boss.hp / game.boss.max_hp)
        w = 420
        x = (VIEW_W - w) // 2
        draw_text(surf, "RECROUTE-BOT v9", VIEW_W // 2, 50, 14, (160, 230, 245), True, "center")
        pygame.draw.rect(surf, (40, 38, 54), (x, 70, w, 12))
        pygame.draw.rect(surf, (120, 205, 220), (x, 70, int(w * frac), 12))


def draw_dialogue(surf, speaker, lines, line_idx, visible_chars, t):
    lignes = wrap(lines[line_idx], 19, 800)
    # hauteur selon lignes visibles (on réserve 3 lignes max)
    x, y, w, h = 50, VIEW_H - 128, VIEW_W - 100, 112
    box = pygame.Surface((w, h), pygame.SRCALPHA)
    box.fill((24, 22, 34, 238))
    surf.blit(box, (x, y))
    pygame.draw.rect(surf, OR, (x, y, w, h), 3)
    if speaker:
        pygame.draw.rect(surf, OR, (x + 14, y - 14, text_width(speaker, 16, True) + 22, 26))
        draw_text(surf, speaker, x + 25, y - 11, 16, NOIR, True, "left", False)
    texte = lines[line_idx][:visible_chars] if visible_chars is not None else lines[line_idx]
    yy = y + 16
    for ln in wrap(texte, 19, w - 36):
        draw_text(surf, ln, x + 18, yy, 19, BLANC, False, "left", False)
        yy += 25
    fleche = "▼" if int(t * 2) % 2 == 0 else "▽"
    draw_text(surf, "E " + fleche, x + w - 58, y + h - 24, 15, OR_CLAIR, True, "left", False)
    draw_text(surf, "%d/%d" % (line_idx + 1, len(lines)), x + w - 58, y + 12, 12, (170, 166, 180), True, "left", False)


def draw_button(surf, rect, label, selected=False, disabled=False, size=19):
    x, y, w, h = rect
    col = (210, 176, 92) if selected else (52, 50, 68)
    if disabled:
        col = (40, 38, 48)
    pygame.draw.rect(surf, col, rect)
    pygame.draw.rect(surf, BLANC if selected else OR, rect, 2)
    draw_text(surf, label, x + w // 2, y + h // 2 - 11, size, NOIR if selected else (BLANC if not disabled else (120, 118, 130)), True, "center")


def draw_panel(surf, x, y, w, h):
    box = pygame.Surface((w, h), pygame.SRCALPHA)
    box.fill((24, 22, 34, 242))
    surf.blit(box, (x, y))
    pygame.draw.rect(surf, OR, (x, y, w, h), 3)
