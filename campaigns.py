# -*- coding: utf-8 -*-
"""Campagnes (forks) : des suites de niveaux totalement indépendantes.

Une campagne = une progression propre (sauvegardée dans saves.py), une
liste de niveaux (levels.niveau), et optionnellement son propre thème,
ses dialogues, ses segments et ses ennemis. La campagne **principal**
est celle des 20 niveaux codés dans levels.py ; un fork comme
fork_supermarche.py enregistre la sienne en important ce module :

    from campaigns import register_campagne
    register_campagne("supermarche", "Supermarché", "…", niveaux=[…],
                      themes={…}, dialogues={…}, generiques={…},
                      segments={…}, ennemis={…})

Le moteur (game.py) ne connaît que cette interface : changer de campagne
change la liste de niveaux, les déblocages et l'écran de fin — rien
d'autre. Un thème non enregistré retombe sur un thème générique
(world.LevelData) et un mobilier inconnu sur des bureaux (rendering.py),
donc un fork minimal (que des données levels/dialogues) tourne déjà.

Pour désactiver un fork livré avec le jeu : retirer son import dans
forks.py (ou supprimer le fichier et son import).
"""

from dialogues import DIALOGUES, GENERIQUES
from entities import ENEMY_CLASSES
from levels import LEVELS, THEMES
from segments import SEGMENTS

# id -> {"id", "titre", "description", "niveaux", "ordre", "victoire"}
CAMPAGNES = {}


def register_campagne(cid, titre, description, niveaux, ordre=100,
                      themes=None, dialogues=None, generiques=None,
                      segments=None, ennemis=None, victoire=None):
    """Enregistre une campagne et fusionne ses registres dans les tables
    communes (thèmes, dialogues, segments, ennemis). Les clés existantes
    ne sont jamais écrasées : un fork qui recadre un nom signale un conflit."""
    if cid in CAMPAGNES:
        raise ValueError("Campagne déjà enregistrée : %r" % cid)
    for registre, ajouts, nom_registre in (
            (THEMES, themes or {}, "thème"), (DIALOGUES, dialogues or {}, "dialogue"),
            (SEGMENTS, segments or {}, "segment"), (ENEMY_CLASSES, ennemis or {}, "ennemi")):
        for cle in ajouts:
            if cle in registre:
                raise ValueError("Conflit de %s %r (campagne %r)" % (nom_registre, cle, cid))
    codes = [lv["code"] for lv in niveaux]
    if len(set(codes)) != len(codes):
        raise ValueError("Codes dupliqués dans la campagne %r" % cid)
    THEMES.update(themes or {})
    DIALOGUES.update(dialogues or {})
    GENERIQUES.update(generiques or {})
    SEGMENTS.update(segments or {})
    ENEMY_CLASSES.update(ennemis or {})
    for lv in niveaux:
        lv.setdefault("campagne", cid)
    CAMPAGNES[cid] = {"id": cid, "titre": titre, "description": description,
                      "niveaux": list(niveaux), "ordre": ordre, "victoire": victoire}
    return CAMPAGNES[cid]


def campagnes_ordonnees():
    return [CAMPAGNES[k] for k in sorted(CAMPAGNES, key=lambda k: (CAMPAGNES[k]["ordre"], k))]


def campagne(cid):
    return CAMPAGNES.get(cid) or CAMPAGNES["principal"]


def niveaux_de(cid):
    return campagne(cid)["niveaux"]


def codes_de(cid):
    return [lv["code"] for lv in niveaux_de(cid)]


def index_du_code(cid, code):
    for i, lv in enumerate(niveaux_de(cid)):
        if lv["code"] == code:
            return i
    return None


# --- campagne principale : les 20 niveaux de levels.py, ordre 0 ---------
register_campagne(
    "principal", "On vous rappelle", "Malo contre RECROUTE-BOT v9",
    LEVELS, ordre=0, victoire="victoire_ia")
