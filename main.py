#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ON VOUS RAPPELLE — plateformer de la galère
============================================

Malo, développeur web, vient d'être remplacé par une IA. Il doit traverser
guichets, offres de merde et stages non payés pour décrocher LE grand
entretien — face à RECROUTE-BOT v9, l'IA recruteuse générée à partir de
son propre CV.

- 20 niveaux longs en 5 actes, boss final, environ 1 h de jeu (plus les CVs)
- 100 % codé par IA, 100 % dessiné et synthétisé par le code (zéro asset)
- Architecture extensible : niveaux = données (levels.py), segments =
  briques réutilisables (segments.py), dialogues = données (dialogues.py)

Lancer : ./lancer.sh   (ou : python3 main.py [--niveau N] [--campagne ID])

Architecture : le jeu est découpé en campagnes (campaigns.py). La campagne
« principal » contient les 20 niveaux de levels.py ; chaque fork (ex.
fork_supermarche.py, déclaré dans forks.py) ajoute une aventure totalement
indépendante, avec son thème, ses dialogues et sa progression propre.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pygame

from audio_synth import AudioSynth
from config import VIEW_H, VIEW_W
from game import Game
from saves import est_debloque


def main():
    pygame.init()
    pygame.display.set_caption("ON VOUS RAPPELLE — plateformer de la galère")
    screen = pygame.display.set_mode((VIEW_W, VIEW_H))
    audio = AudioSynth()
    jeu = Game(screen, audio)

    args = sys.argv[1:]
    if "--campagne" in args:
        try:
            cid = args[args.index("--campagne") + 1]
            if jeu.set_campagne(cid):
                print("Campagne : %s" % cid)
            else:
                print("Campagne inconnue : %s" % cid)
        except IndexError:
            pass
    if "--liste-campagnes" in args:
        from campaigns import campagnes_ordonnees
        for meta in campagnes_ordonnees():
            print("%-12s %-28s %2d niveau(x)" % (meta["id"], meta["titre"], len(meta["niveaux"])))
        pygame.quit()
        return
    if "--niveau" in args:
        try:
            n = int(args[args.index("--niveau") + 1])
            idx = max(0, n - 1)
            codes = [lv["code"] for lv in jeu.niveaux]
            if 0 <= idx < len(codes) and est_debloque(jeu.save, jeu.campagne_id, codes[idx], idx, codes):
                jeu.load_level(idx)
                jeu.start_play()
        except (ValueError, IndexError):
            pass

    try:
        jeu.run()
    finally:
        jeu._persist()
        pygame.quit()


if __name__ == "__main__":
    main()
