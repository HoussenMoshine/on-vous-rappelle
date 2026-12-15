#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TESTS HEADLESS — ON VOUS RAPPELLE
==================================

Sans fenêtre ni carte son : construit les 20 niveaux, vérifie leur
complétabilité structurelle (BFS), simule des parties sur chaque
niveau et teste la physique de base. La sauvegarde réelle n'est
jamais touchée (fichier temporaire).

    python3 test_headless.py
"""

import os
import sys
import traceback
from collections import deque

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame

pygame.init()
pygame.display.set_mode((960, 540))

import main as _main  # noqa: F401  (vérifie que l'entrée charge)
import saves
from audio_synth import AudioSynth
from config import ROWS, TILE
from dialogues import DIALOGUES
from entities import InputState
from game import Game
from levels import LEVELS
from world import build_level

TEMP_SAVE = "/tmp/opencode/sauvegarde_test_onvousrappelle.json"
ECHECS = []


def verifier(cond, message):
    if cond:
        print("  ok   %s" % message)
    else:
        print("  ECHEC %s" % message)
        ECHECS.append(message)


def bfs_atteignables(world, boss_ok=False):
    sx = int(world.start_x // TILE)
    sy = int((world.start_y + 33) // TILE)
    vus = {(sx, sy)}
    file = deque([(sx, sy)])
    while file:
        x, y = file.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if (nx, ny) in vus or not (0 <= nx < world.width_tiles and 0 <= ny < ROWS):
                continue
            ch = world.grid[ny][nx]
            if ch == "#" or (ch == "X" and not boss_ok):
                continue
            vus.add((nx, ny))
            file.append((nx, ny))
    return vus


def test_niveaux():
    print("\n[1] Construction et structure des niveaux")
    verifier(len(LEVELS) == 20, "20 niveaux définis (%d)" % len(LEVELS))
    codes = [lv["code"] for lv in LEVELS]
    verifier(len(set(codes)) == 20, "codes uniques")
    for lv in LEVELS:
        for cle in lv["panneaux"]:
            verifier(cle in DIALOGUES, "%s : dialogue %r existe" % (lv["code"], cle))
    total_cv = 0
    for lv in LEVELS:
        try:
            w = build_level(lv)
        except Exception:
            verifier(False, "%s : construction (%s)" % (lv["code"], lv["titre"]))
            traceback.print_exc()
            continue
        total_cv += w.cv_total
        etx, ety = int(w.exit_x // TILE), int((w.exit_y + 40) // TILE)
        ok_sol = w.grid[min(ROWS - 1, ety + 2)][etx] == "#" if 0 <= etx < w.width_tiles else False
        verifier(w.width_tiles >= 100, "%s largeur %d tuiles" % (lv["code"], w.width_tiles))
        verifier(len(w.checkpoints) >= 2, "%s : %d checkpoints" % (lv["code"], len(w.checkpoints)))
        verifier(len(w.signs) >= 1, "%s : %d panneaux" % (lv["code"], len(w.signs)))
        verifier(w.cv_total >= 3, "%s : %d CVs-or" % (lv["code"], w.cv_total))
        verifier(ok_sol, "%s : sol sous la sortie" % lv["code"])
        vus = bfs_atteignables(w, boss_ok=w.boss_spec is not None)
        verifier((etx, ety) in vus, "%s : sortie atteignable (BFS)" % lv["code"])
        print("       %s %-28s %4d tuiles · %2d CVs · par %ss" %
              (lv["code"], lv["titre"], w.width_tiles, w.cv_total, lv["par"]))
    print("  TOTAL CVs-or dans le jeu : %d" % total_cv)


def test_save():
    print("\n[2] Sauvegarde")
    data = saves.default_save()
    saves.record_level(data, LEVELS[0]["code"], 0, len(LEVELS), 5, 100.0, 500)
    verifier(data["debloque"] == 2, "niveau suivant débloqué")
    saves.record_level(data, LEVELS[0]["code"], 0, len(LEVELS), 3, 80.0, 300)
    verifier(data["finis"]["1-1"]["cv"] == 5, "record CV conservé")
    verifier(data["finis"]["1-1"]["temps"] == 80.0, "meilleur temps conservé")
    sends = saves.save_save(TEMP_SAVE, data)
    relu = saves.load_save(TEMP_SAVE)
    verifier(relu["debloque"] == 2 and relu["finis"]["1-1"]["cv"] == 5, "aller-retour JSON")


def _inp(**kw):
    i = InputState()
    for k, v in kw.items():
        setattr(i, k, v)
    return i


def test_entrees_clavier():
    """Regression : get_pressed() se lit par keycode, pas en enumerant."""
    print("\n[Ent] Entrees clavier reelles (keycodes simules)")

    class FauxPressed:
        def __init__(self, codes):
            self.codes = set(codes)

        def __getitem__(self, code):
            return code in self.codes

    screen = pygame.Surface((960, 540))
    jeu = Game(screen, AudioSynth(volume=0.0), TEMP_SAVE)
    jeu.load_level(0)
    jeu.start_play()
    original = pygame.key.get_pressed
    try:
        pygame.key.get_pressed = lambda: FauxPressed({pygame.K_RIGHT, pygame.K_SPACE})
        inp = jeu.build_input()
        verifier(inp.right and inp.jump_pressed and inp.jump_held, "fleche droite + espace : impulsion saut")
        inp = jeu.build_input()
        verifier(inp.right and not inp.jump_pressed and not inp.jump_released, "maintien : pas de reimpulsion")
        pygame.key.get_pressed = lambda: FauxPressed(set())
        inp = jeu.build_input()
        verifier(not inp.right and inp.jump_released, "relachement detecte")
        pygame.key.get_pressed = lambda: FauxPressed(
            {pygame.K_q, pygame.K_z, pygame.K_e, pygame.K_LSHIFT})
        inp = jeu.build_input()
        verifier(inp.left, "Q AZERTY (position gauche) reconnu a gauche")
        verifier(inp.jump_pressed and inp.dash_pressed and inp.interact_pressed,
                 "Z AZERTY saut, Maj dash, E interaction")
        # integration : le joueur avance vraiment avec le polling corrige
        pygame.key.get_pressed = lambda: FauxPressed({pygame.K_RIGHT})
        jeu.load_level(0)
        jeu.start_play()
        x0 = jeu.player.x
        for _ in range(30):
            jeu.update(1.0 / 60.0)
        verifier(jeu.player.x - x0 > 50, "deplacement reel via build_input : +%d px en 0,5 s" % int(jeu.player.x - x0))
    finally:
        pygame.key.get_pressed = original


def test_simulation():
    print("\n[3] Simulation de partie sur chaque niveau")
    screen = pygame.Surface((960, 540))
    for idx, lv in enumerate(LEVELS):
        jeu = Game(screen, AudioSynth(volume=0.0), TEMP_SAVE)
        try:
            jeu.load_level(idx)
            verifier(jeu.state == "INTRO", "%s demarre en INTRO" % lv["code"])
            jeu.start_play()
            for f in range(150):
                inp = _inp(right=True)
                if f % 45 == 10:
                    inp.jump_pressed = True
                    inp.jump_held = True
                if f % 45 in (11, 12, 13):
                    inp.jump_held = True
                if jeu.state != "PLAY":
                    break
                jeu.update(1.0 / 60.0, inp)
            jeu.draw()
            verifier(jeu.world is not None, "%s : 150 frames + rendu sans crash" % lv["code"])
        except Exception:
            verifier(False, "%s : simulation" % lv["code"])
            traceback.print_exc()
    print("  (la sauvegarde de test ne contient que des records factices)")


def test_physique():
    print("\n[4] Physique du joueur")
    screen = pygame.Surface((960, 540))
    jeu = Game(screen, AudioSynth(volume=0.0), TEMP_SAVE)
    jeu.load_level(0)
    jeu.start_play()
    p = jeu.player
    for _ in range(60):
        jeu.update(1.0 / 60.0, _inp())
    verifier(p.on_ground, "joueur posé au sol après 1 s")
    y0 = p.y
    jeu.update(1.0 / 60.0, _inp(jump_pressed=True, jump_held=True))
    hauteur = 0.0
    for _ in range(60):
        jeu.update(1.0 / 60.0, _inp(jump_held=True))
        hauteur = max(hauteur, y0 - p.y)
    verifier(100 <= hauteur <= 145, "hauteur de saut %.0f px (attendu ~115)" % hauteur)
    # glissade : niveau 5 (index 4) débloque le slide
    jeu.load_level(4)
    jeu.start_play()
    verifier(jeu.player.abilities.get("slide"), "slide débloqué en acte II")
    for _ in range(30):
        jeu.update(1.0 / 60.0, _inp(right=True))
    jeu.update(1.0 / 60.0, _inp(right=True, down=True))
    verifier(jeu.player.crouching, "accroupi/glissade avec Bas")
    # dash : niveau 9 (index 8)
    jeu.load_level(8)
    jeu.start_play()
    verifier(jeu.player.abilities.get("dash"), "dash débloqué en acte III")
    x0 = jeu.player.x
    jeu.update(1.0 / 60.0, _inp(right=True, dash_pressed=True))
    for _ in range(10):
        jeu.update(1.0 / 60.0, _inp(right=True))
    verifier(jeu.player.x - x0 > 60, "dash : +%d px sur la fenêtre" % int(jeu.player.x - x0))
    # régression : le dash doit pouvoir être réutilisé après son cooldown
    for _ in range(70):
        jeu.update(1.0 / 60.0, _inp(right=True))
    jeu.update(1.0 / 60.0, _inp(right=True, dash_pressed=True))
    verifier(jeu.player.dash_timer > 0, "second dash possible après cooldown")
    # plateformes mobiles : atterrissage, transport, saut depuis le mover
    # (régression 2-2 : le joueur traversait la plateforme au-dessus d'une
    # fosse, car move_entity ne connaît que les tuiles)
    jeu.set_campagne("principal")
    jeu.load_level(5)   # 2-2 : mover_h au-dessus d'une fosse
    jeu.start_play()
    m = jeu.movers[0]
    p = jeu.player
    p.x, p.y = m.x + 50, m.y - p.h - 30
    p.vx = p.vy = 0.0
    for _ in range(40):
        p.invuln = 60.0
        jeu.update(1.0 / 60.0, _inp())
    verifier(p.ground_platform is m and p.on_ground and abs(p.bottom - m.y) < 1,
             "mover_h (2-2) : chute dessus = atterrissage, pas traversée")
    x_pose = p.x
    for _ in range(180):
        p.invuln = 60.0
        jeu.update(1.0 / 60.0, _inp())
    verifier(p.ground_platform is m and abs(p.bottom - m.y) < 1 and p.x - x_pose > 80,
             "mover_h : le joueur est transporté (%+d px en 3 s)" % int(p.x - x_pose))
    jeu.update(1.0 / 60.0, _inp(jump_pressed=True, jump_held=True))
    verifier(p.vy < 0 and p.ground_platform is None,
             "mover_h : saut depuis la plateforme")
    jeu.load_level(7)   # 2-4 : mover_v, monte et descend
    jeu.start_play()
    m = jeu.movers[0]
    p = jeu.player
    p.x, p.y = m.x + 30, m.y - p.h - 30
    p.vx = p.vy = 0.0
    y_min = m.y
    for _ in range(540):
        p.invuln = 60.0
        jeu.update(1.0 / 60.0, _inp())
        y_min = min(y_min, m.y)
    verifier(p.ground_platform is m and abs(p.bottom - m.y) < 1 and y_min < 320,
             "mover_v (2-4) : transporté sur un cycle complet (haut %d px)" % int(y_min))
    jeu.update(1.0 / 60.0, _inp(jump_pressed=True, jump_held=True))
    for _ in range(120):
        p.invuln = 60.0
        jeu.update(1.0 / 60.0, _inp())
    verifier(p.ground_platform is m and abs(p.bottom - m.y) < 1,
             "mover_v : repose dessus après un saut")
    jeu.draw()  # fantômes de dash + squash : le rendu ne doit pas planter
    for cle in ("fall", "refus", "kill", "land", "alarm", "charge", "like", "combo0", "hat"):
        verifier(cle in jeu.audio.sounds, "son synthétisé %s" % cle)


def test_campagnes():
    print("\n[5] Campagnes et forks")
    from campaigns import CAMPAGNES, campagnes_ordonnees, codes_de
    ids = [m["id"] for m in campagnes_ordonnees()]
    verifier(ids[0] == "principal", "campagne principale en première position")
    verifier("supermarche" in CAMPAGNES, "fork supermarché enregistré (forks.py)")
    verifier(len(codes_de("principal")) == len(LEVELS), "campagne principale = les 20 niveaux")
    # chaque niveau de fork se construit et reste jouable structurellement
    for cid, meta in CAMPAGNES.items():
        for i, lv in enumerate(meta["niveaux"]):
            try:
                w = build_level(lv)
            except Exception:
                verifier(False, "%s/%s : construction" % (cid, lv["code"]))
                traceback.print_exc()
                continue
            verifier(w.width_tiles >= 40, "%s/%s largeur %d tuiles" % (cid, lv["code"], w.width_tiles))
            etx, ety = int(w.exit_x // TILE), int((w.exit_y + 40) // TILE)
            vus = bfs_atteignables(w, boss_ok=w.boss_spec is not None)
            verifier((etx, ety) in vus, "%s/%s : sortie atteignable" % (cid, lv["code"]))
            verifier(len(w.signs) >= 1, "%s/%s : %d panneaux" % (cid, lv["code"], len(w.signs)))
            verifier(w.cv_total >= 1, "%s/%s : %d ramassables rares" % (cid, lv["code"], w.cv_total))
    screen = pygame.Surface((960, 540))
    # progression isolée : finir le fork n'ouvre rien dans la principale
    jeu = Game(screen, AudioSynth(volume=0.0), TEMP_SAVE)
    avant = jeu.save["debloque"]
    verifier(jeu.set_campagne("supermarche"), "bascule vers le fork")
    verifier(jeu.niveaux[0]["code"] == "S-1", "niveaux du fork chargés")
    jeu.load_level(0)
    jeu.start_play()
    jeu.player.x, jeu.player.y = jeu.world.exit_x, jeu.world.exit_y
    for _ in range(4):
        jeu.update(1.0 / 60.0, _inp())
        if jeu.state != "PLAY":
            break
    verifier(jeu.state == "WIN", "fin du fork -> écran de victoire de campagne")
    verifier(jeu.save["debloque"] == avant, "fork terminé : progression principale intacte")
    verifier("S-1" in jeu.save["campagnes"]["supermarche"]["finis"], "record du fork enregistré")
    jeu.draw()
    jeu.state = "SELECT"
    jeu.draw()
    verifier(True, "rendu sélection multi-campagnes sans crash")
    # rendu du niveau de fork (thème « rayons », segments dédiés)
    jeu.load_level(0)
    jeu.start_play()
    jeu.player.invuln = 60.0
    for f in range(90):
        jeu.player.invuln = 60.0
        inert = _inp(right=(f < 60))
        if f % 30 == 5:
            inert.jump_pressed = True
            inert.jump_held = True
        jeu.update(1 / 60.0, inert)
        if jeu.state != "PLAY":
            break
    jeu.draw()
    verifier(jeu.world.theme.get("meubles") == "rayons", "fork : thème rayons rendu sans crash")
    jeu.cycle_campagne(1)
    verifier(jeu.campagne_id == "principal", "Tab/cycle revient à la principale")
    jeu.cycle_campagne(-1)
    verifier(jeu.campagne_id == "supermarche", "cycle inverse revient au fork")
    # capacités pilotées par les données, pas par l'index
    jeu.set_campagne("principal")
    jeu.save["abilities"] = {"slide": False, "dash": False}
    jeu.load_level(0)
    verifier(not jeu.player.abilities.get("dash"), "acte I sans dash")
    jeu.load_level(4)
    verifier(jeu.player.abilities.get("slide") and not jeu.player.abilities.get("dash"),
             "acte II : slide par niveau.capacites")
    jeu.load_level(8)
    verifier(jeu.player.abilities.get("dash"), "acte III : dash par niveau.capacites")
    # navigation par champ `suivant` (branchement de fork)
    jeu.niveaux[0]["suivant"] = "1-3"
    jeu.load_level(0)
    verifier(jeu._index_suivant() == 2, "champ suivant respecté (1-1 -> 1-3)")
    jeu.niveaux[0]["suivant"] = None


def test_ennemis_signatures():
    print("\n[6] Ennemis signatures par acte")
    import entities
    from entities import (Assistante, Chasseur, Colere, Photocopieuse, Scan,
                          spawn_enemy)
    from types import SimpleNamespace
    screen = pygame.Surface((960, 540))
    jeu = Game(screen, AudioSynth(volume=0.0), TEMP_SAVE)
    for cle in ("colere", "chasseur", "photocopieuse", "assistante", "scan"):
        verifier(cle in entities.ENEMY_CLASSES, "ennemi %s enregistré" % cle)
    for cle in ("colere", "vapeur", "scan", "shield"):
        verifier(cle in jeu.audio.sounds, "son signature %s synthétisé" % cle)

    def ctx(jeu, dt=1 / 60.0):
        return SimpleNamespace(world=jeu.world, player=jeu.player, dt=dt,
                               audio=jeu.audio, rng=jeu.rng,
                               spawn_projectile=jeu.spawn_projectile)

    # Usager en colère : patrouille -> tell -> charge -> tired
    jeu.load_level(1)
    jeu.start_play()
    e = Colere({"tx": 40, "ty": 15, "patrol": 4})
    jeu.player.x, jeu.player.y = e.x + 120, e.bottom - jeu.player.h
    etats = set()
    for _ in range(180):
        e.update(ctx(jeu))
        etats.add(e.state)
    verifier({"tell", "charge"} <= etats, "usager : télégraphe puis charge (%s)" % ",".join(sorted(etats)))

    # Chasseur : plonge puis remonte
    e = Chasseur({"tx": 40, "ty": 11})
    jeu.player.x, jeu.player.y = e.x + 100, 420 - jeu.player.h
    etats = set()
    for _ in range(180):
        e.update(ctx(jeu))
        etats.add(e.state)
    verifier({"tell", "dive", "return"} <= etats, "chasseur : visée, plongeon, retour (%s)" % ",".join(sorted(etats)))

    # Photocopieuse : rafale de 3 feuilles puis vapeur
    jeu.projectiles = []
    e = Photocopieuse({"tx": 40, "ty": 15})
    jeu.player.x, jeu.player.y = e.x + 90, e.bottom - jeu.player.h
    etats, tirs = set(), 0
    for _ in range(360):
        avant = len(jeu.projectiles)
        e.update(ctx(jeu))
        tirs += len(jeu.projectiles) - avant
        etats.add(e.state)
    verifier("steam" in etats, "photocopieuse : fenêtre vapeur après rafale")
    verifier(tirs >= 3, "photocopieuse : %d feuilles tirées" % tirs)
    verifier(all(p.kind == "feuille" for p in jeu.projectiles), "projectile feuille")
    jeu.projectiles = []

    # Assistante : bouclier de face, vulnérable de dos et en dash
    e = Assistante({"tx": 40, "ty": 15, "patrol": 4})
    e.dir = 1
    devant = SimpleNamespace(cx=e.cx + 20)
    derriere = SimpleNamespace(cx=e.cx - 20)
    verifier(e.react_hit(devant, False) == "blocked", "assistante : stomp de face bloqué")
    verifier(e.react_hit(derriere, False) == "hit", "assistante : stomp de dos mortel")
    verifier(e.react_hit(devant, True) == "hit", "assistante : dash perce le classeur")

    # Drone-scan : verrouille puis dash
    e = Scan({"tx": 40, "ty": 8})
    jeu.player.x, jeu.player.y = e.x + 80, 420 - jeu.player.h
    etats = set()
    for _ in range(240):
        e.update(ctx(jeu))
        etats.add(e.state)
    verifier({"verrou", "dash"} <= etats, "drone-scan : verrou puis dash (%s)" % ",".join(sorted(etats)))

    # rendu des cinq signatures + du projectile feuille
    jeu.load_level(16)
    jeu.start_play()
    for cle in ("colere", "chasseur", "photocopieuse", "assistante", "scan"):
        jeu.enemies.append(spawn_enemy({"type": cle, "tx": 300, "ty": 15}))
    jeu.spawn_projectile(300, 300, 10, 0, "feuille")
    try:
        for _ in range(3):
            jeu.update(1 / 60.0, _inp())
            jeu.draw()
        verifier(True, "rendu des ennemis signatures sans crash")
    except Exception:
        verifier(False, "rendu des ennemis signatures")
        traceback.print_exc()


def test_aide_commandes():
    print("\n[7] Commandes et aide")
    screen = pygame.Surface((960, 540))
    jeu = Game(screen, AudioSynth(volume=0.0), TEMP_SAVE)
    # la ligne « Commandes et combat » des réglages ouvre l'aide
    jeu.state = "SETTINGS"
    jeu.settings_index = 4
    jeu.draw()
    verifier(any(a == "controls" for _, a in jeu.buttons),
             "réglages : ligne Commandes cliquable")
    jeu.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    verifier(jeu.state == "CONTROLS", "Entrée ouvre l'écran Commandes")
    try:
        jeu.draw()
        verifier(True, "écran Commandes rendu sans crash")
    except Exception:
        verifier(False, "écran Commandes")
        traceback.print_exc()
    jeu.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE))
    verifier(jeu.state == "SETTINGS", "Échap referme les Commandes")
    # pause accessible depuis le menu pause (5 entrées) et Start manette
    jeu.load_level(0)
    jeu.start_play()
    jeu.handle_event(pygame.event.Event(pygame.JOYBUTTONDOWN, button=7))
    verifier(jeu.state == "PAUSE", "Start manette met en pause")
    try:
        jeu.draw()
        verifier(True, "menu pause à 5 entrées rendu sans crash")
    except Exception:
        verifier(False, "menu pause")
        traceback.print_exc()
    jeu.handle_event(pygame.event.Event(pygame.JOYBUTTONDOWN, button=7))
    verifier(jeu.state == "PLAY", "Start manette reprend la partie")
    # dash verrouillé : le jeu explique au lieu de ne rien faire
    jeu.set_campagne("principal")
    jeu.save["abilities"] = {"slide": False, "dash": False}
    jeu.load_level(0)
    jeu.start_play()
    inp = _inp()
    inp.dash_pressed = True
    jeu._prev_dash = False
    jeu.update(1 / 60.0, inp)
    verifier(jeu.player.dash_timer == 0 and "3-1" in jeu.toast,
             "dash verrouillé : message « débloqué au niveau 3-1 »")
    jeu.set_campagne("supermarche")
    jeu.load_level(0)
    jeu.start_play()
    jeu._prev_dash = False
    jeu.update(1 / 60.0, inp)
    verifier(jeu.player.dash_timer == 0 and "campagne" in jeu.toast,
             "dash absent du fork : message « non débloqué dans cette campagne »")
    # plein écran : bascule F11 / Alt+Entrée, préférence sauvegardée,
    # présentation letterbox et conversion des coordonnées souris
    jeu._set_fullscreen(False)
    jeu.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F11, mod=0))
    verifier(jeu._fullscreen and jeu.save["settings"].get("fullscreen") is True,
             "F11 : plein écran activé et préférence sauvegardée")
    jeu.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN,
                                         mod=pygame.KMOD_ALT))
    verifier(not jeu._fullscreen and jeu.save["settings"].get("fullscreen") is False,
             "Alt+Entrée : retour en fenêtre")
    jeu._display = pygame.Surface((1920, 1200))   # 16:10 : barres haut/bas
    rect = jeu._fit_rect()
    verifier((rect.x, rect.y, rect.w, rect.h) == (0, 60, 1920, 1080),
             "letterbox 1920×1200 : image 1920×1080 centrée")
    verifier(jeu._to_logical((960, 600)) == (480, 270),
             "souris plein écran convertie en coordonnées logiques")
    jeu.screen.fill((10, 200, 30))
    jeu._present()
    verifier(tuple(jeu._display.get_at((960, 600)))[:3] == (10, 200, 30)
             and tuple(jeu._display.get_at((5, 5)))[:3] == (0, 0, 0),
             "présentation : image à l'échelle centrée, barres noires")
    jeu._set_fullscreen(False)


def main():
    if os.path.exists(TEMP_SAVE):
        os.remove(TEMP_SAVE)
    test_niveaux()
    test_save()
    test_entrees_clavier()
    test_simulation()
    test_physique()
    test_campagnes()
    test_ennemis_signatures()
    test_aide_commandes()
    print("\n%s" % ("TOUT EST OK" if not ECHECS else "ECHECS : %d" % len(ECHECS)))
    for msg in ECHECS:
        print("  -", msg)
    sys.exit(1 if ECHECS else 0)


if __name__ == "__main__":
    main()
