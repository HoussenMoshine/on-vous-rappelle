# -*- coding: utf-8 -*-
"""Forks livrés avec le jeu : un import = un fork actif.

Chaque module de fork enregistre sa campagne via campaigns.register_campagne
(thème, dialogues, segments, ennemis, niveaux). Ce fichier est importé par
le moteur (game.py) : peu importe par où on lance le jeu, les campagnes
sont là.

  - Désactiver un fork  : commenter/supprimer son import ci-dessous.
  - Créer un fork       : copier fork_supermarche.py, changer les données,
                          puis ajouter un import ici.
"""

import fork_supermarche  # noqa: F401  (campagne « supermarche »)
