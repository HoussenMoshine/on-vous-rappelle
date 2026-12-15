#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CAPTURES — ON VOUS RAPPELLE
============================

Génère les captures d'écran du README sans fenêtre ni carte son
(pilote SDL « dummy »), en téléportant le joueur sur des checkpoints
connus puis en laissant tourner quelques frames.

    python3 captures.py                 # écrit dans captures/
    python3 captures.py --dossier out   # autre destination

Aucun fichier du jeu n'est modifié : la sauvegarde utilisée est
temporaire. Les images produites sont en 960×540 (surface logique).
"""

import os
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame

pygame.init()
pygame.display.set_mode((960, 540))

from config import TILE                      # noqa: E402
from entities import InputState              # noqa: E402
from game import Game                        # noqa: E402  (importe main, levels…)

TEMP_SAVE = "/tmp/opencode/sauvegarde_captures_onvousrappelle.json"


def nouvelle_partie():
    if os.path.exists(TEMP_SAVE):
        os.remove(TEMP_SAVE)
    return Game(pygame.display.get_surface(), save_path=TEMP_SAVE)


def avancer(jeu, frames=24, inp=None):
    """Fait tourner la simulation sans toucher aux entrées réelles."""
    inp = inp or InputState()
    for _ in range(frames):
        jeu.update(1.0 / 60.0, inp)
        jeu.draw()


def teleporter(jeu, idx_checkpoint):
    """Place le joueur debout sur un checkpoint du niveau courant."""
    cp = jeu.world.checkpoints[idx_checkpoint]
    jeu.player.x = cp["x"] - 6
    jeu.player.y = cp["y"] - jeu.player.h + cp["h"]
    jeu.player.vx = jeu.player.vy = 0.0
    jeu.player.on_ground = False
    jeu.cam_x = max(0.0, jeu.player.x - 360)


def capture_niveau(jeu, niveau, checkpoint, cible, frames=30):
    jeu.load_level(niveau)
    jeu.start_play()
    avancer(jeu, 10)
    if checkpoint is not None:
        teleporter(jeu, checkpoint)
        avancer(jeu, frames)
    pygame.image.save(jeu.screen, cible)
    print("  %s" % cible)


def main():
    dossier = "captures"
    if "--dossier" in sys.argv:
        dossier = sys.argv[sys.argv.index("--dossier") + 1]
    os.makedirs(dossier, exist_ok=True)
    chem = lambda nom: os.path.join(dossier, nom + ".png")   # noqa: E731

    jeu = nouvelle_partie()

    # écrans de menu
    avancer(jeu, 30)
    pygame.image.save(jeu.screen, chem("01-titre"))
    jeu.state = "SELECT"
    avancer(jeu, 6)
    pygame.image.save(jeu.screen, chem("02-selection"))
    jeu.state = "CONTROLS"
    avancer(jeu, 6)
    pygame.image.save(jeu.screen, chem("03-commandes"))

    # actes (un point milieu de niveau par acte)
    jeu.state = "PLAY"
    capture_niveau(jeu, 0, 1, chem("04-acte1-guichets"))
    capture_niveau(jeu, 5, 1, chem("05-acte2-offres"))
    capture_niveau(jeu, 10, 1, chem("06-acte3-stage"))
    capture_niveau(jeu, 13, 1, chem("07-acte4-entretien"))
    capture_niveau(jeu, 18, 1, chem("08-acte5-ia"))

    # boss final (5-4) : au milieu de l'arène, quelques frames d'attaque
    jeu.load_level(19)
    jeu.start_play()
    avancer(jeu, 10)
    teleporter(jeu, len(jeu.world.checkpoints) - 1)
    jeu.player.x += 13 * TILE
    jeu.cam_x = max(0.0, jeu.player.x - 300)
    avancer(jeu, 75)
    pygame.image.save(jeu.screen, chem("09-boss-final"))

    # fork supermarché
    if jeu.set_campagne("supermarche"):
        jeu.load_level(0)
        jeu.start_play()
        avancer(jeu, 10)
        teleporter(jeu, 1)
        avancer(jeu, 30)
        pygame.image.save(jeu.screen, chem("10-fork-supermarche"))
    else:
        print("  (fork supermarché indisponible)")

    print("Terminé.")


if __name__ == "__main__":
    main()
