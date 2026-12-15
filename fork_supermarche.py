# -*- coding: utf-8 -*-
"""FORK D'EXEMPLE — Supermarché (campagne « supermarche »).

Ce module prouve qu'on peut ajouter une aventure totalement différente
sans toucher au moteur : un thème (rayons, étiquettes de prix), des
dialogues, deux segments et un niveau, enregistrés via campaigns.py.
Aucun ennemi nouveau : le marcheur générique fait office de client pressé.

Pour essayer : lancer le jeu, « Sélection des dossiers », Tab pour
basculer sur cette campagne. Pour la retirer : supprimer l'import de ce
module dans forks.py. Pour créer VOTRE fork, copiez ce fichier et
changez-y les données.
"""

from campaigns import register_campagne
from levels import niveau
from segments import G

THEME_SUPERMARCHE = {
    "nom": "Supermarché — rayons et prix",
    "ciel": (238, 240, 232), "mur": (214, 222, 208), "sol": (150, 158, 140),
    "sol_haut": (190, 198, 175), "accent": (204, 72, 60),
    "affiches": ["PAIN 12 €", "-50 % (*DE PAIN)", "CADDIE GRATUIT*", "PRIX CHOC"],
    "meubles": "rayons", "musique": 1, "or_nom": "Ticket",
}

DIALOGUES_SUPERMARCHE = {
    "prix_ah": ("Étiquette de rayon", [
        "« Pain au chocolat : 12 €. » Le pain est le même depuis mardi. "
        "Le prix, lui, a suivi une formation certifiante.",
        "Promesse du rayon : -50 %. Sur le prix d'hier, déjà augmenté de 200 %.",
    ]),
    "ticket_caisse": ("Ticket de caisse", [
        "Total : 47,83 €. Dont 12 € de « frais de frais ».",
        "Le caissier te souhaite une bonne journée. C'est la seule chose gratuite du magasin.",
    ]),
    "rayon_info": ("Annonce micro", [
        "« Client Malo, au rayon des regrets. On vous rappelle. »",
        "Personne ne vient. Le haut-parleur raccroche en premier.",
    ]),
}

GENERIQUES_SUPERMARCHE = [
    ("Étiquette", ["« 0,99 € l'unité. » L'unité est un yaourt. Hier, il valait 0,02 €."]),
    ("Client pressé", ["« Pardon, les promotions sont où ? » — Derrière toi, elles te suivent depuis l'entrée."]),
    ("Ticket de caisse", ["Le ticket est plus long que ta liste de courses. Il sert de bookmark."]),
]


def seg_rayon_prix(b, x, d):
    """Un rayon : gondole avec étiquettes, pile 'promotion' au sol à sauter."""
    w = 26
    b.ground(x, w)
    b.deco("comptoir", x + 5, ty=G, texte="12 €")
    b.deco("postit", x + 15, ty=G - 7, texte="-50 %")
    b.hazard(x + 16, 3)
    b.platform(x + 9, G - 4, 4)
    b.cv(x + 10.5, G - 5)           # le « ticket-or » de la campagne
    b.coin_line(x + 19, G - 2, 4)
    b.sign(x + 2)
    return w


def seg_caisse(b, x, d):
    """La caisse : tunnel bas à glisser, néon PROMO, café de consolation."""
    w = 20
    b.ground(x, w)
    bw = 6
    b.rect(x + 7, G - 5, bw, 4, "#")        # le tapis de la caisse, bas à G-1
    b.coin_line(x + 7, G - 1, 5)
    b.deco("neon", x + 15, ty=2, texte="PROMO")
    b.cafe(x + 17, G - 1.4)
    b.sign(x + 3)
    return w


NIVEAUX_SUPERMARCHE = [
    niveau("S-1", "Les prix exorbitants", 0, "supermarche",
           ["flat_sign", "rayon_prix", ("gap", 1), "rayon_prix", "checkpoint",
            "caisse", ("walker", 1)],
           ["prix_ah", "ticket_caisse"],
           ("Annonce micro", ["Bienvenue au supermarché. Les prix ont pris l'escalier, sans toi."]),
           "Tu as payé le pain 12 €. Le pain valait 1,10 €. La différence finance la démo.",
           150, "Passer la caisse (imaginaire)", campagne="supermarche"),
]

register_campagne(
    "supermarche", "Fork — Supermarché",
    "Rayons, étiquettes et prix qui piquent les yeux",
    NIVEAUX_SUPERMARCHE, ordre=10,
    themes={"supermarche": THEME_SUPERMARCHE},
    dialogues=DIALOGUES_SUPERMARCHE,
    generiques={"supermarche": GENERIQUES_SUPERMARCHE},
    segments={"rayon_prix": seg_rayon_prix, "caisse": seg_caisse},
    victoire="ticket_caisse")
