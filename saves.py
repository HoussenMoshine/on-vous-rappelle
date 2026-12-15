# -*- coding: utf-8 -*-
"""Sauvegarde JSON — schéma versionné et extensible.

Chaque niveau terminé débloque le suivant, **par campagne** : la campagne
principale (levels.LEVELS) garde ses champs hérités `debloque`/`finis`
(compatibilité avec les sauvegardes existantes), chaque fork a son entrée
dans `campagnes` : {"debloque": n, "finis": {code: {...}},
"codes_debloques": [codes]}. `codes_debloques` permet les branchements
(niveau.suivant) qu'un simple compteur ne sait pas représenter.

Les branches inconnues du JSON sont conservées telles quelles.
"""

import json
import os

SCHEMA = 1


def default_save():
    return {
        "schema": SCHEMA,
        "debloque": 1,                 # hérité : campagnes.principal.debloque
        "finis": {},                   # hérité : campagnes.principal.finis
        "campagnes": {},               # id -> entrée de campagne
        "derniere_campagne": "principal",
        "abilities": {"slide": False, "dash": False},
        "settings": {"volume": 0.8, "music": True, "assist": False, "shake": True,
                     "fullscreen": False},
        "stats_globales": {"morts": 0, "burnouts": 0, "parties_terminees": 0},
    }


def _sync_legacy(data):
    """Les champs racine restent le miroir de la campagne principale."""
    principal = (data.get("campagnes") or {}).get("principal")
    if principal is not None:
        data["debloque"] = principal.get("debloque", 1)
        data["finis"] = principal.get("finis", {})


def load_save(path):
    data = default_save()
    try:
        with open(path, "r", encoding="utf-8") as f:
            brut = json.load(f)
        if isinstance(brut, dict):
            for key, val in brut.items():
                data[key] = val
            # fusion superficielle des sous-dicts connus
            for sub in ("abilities", "settings", "stats_globales"):
                if isinstance(brut.get(sub), dict):
                    defaut = default_save()[sub]
                    for k, v in brut[sub].items():
                        defaut[k] = v
                    data[sub] = defaut
            if not isinstance(data.get("finis"), dict):
                data["finis"] = {}
            if not isinstance(data.get("campagnes"), dict):
                data["campagnes"] = {}
            if not isinstance(data.get("debloque"), int) or data["debloque"] < 1:
                data["debloque"] = 1
            # sauvegarde héritée sans campagnes : graine depuis la racine,
            # puis la racine redevient le miroir de l'entrée principal.
            if "principal" not in data["campagnes"]:
                data["campagnes"]["principal"] = {
                    "debloque": data["debloque"], "finis": data["finis"],
                    "codes_debloques": []}
            _sync_legacy(data)
    except (OSError, ValueError):
        pass
    return data


def save_save(path, data):
    try:
        dossier = os.path.dirname(os.path.abspath(path))
        tmp = os.path.join(dossier, ".sauvegarde_tmp.json")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    except OSError:
        pass


def campagne_de(data, cid="principal", codes=None):
    """Entrée de sauvegarde d'une campagne, créée/migrée au besoin."""
    camps = data.setdefault("campagnes", {})
    if cid not in camps:
        if cid == "principal":
            entree = {"debloque": data.get("debloque", 1),
                      "finis": data.get("finis", {}), "codes_debloques": []}
        else:
            entree = {"debloque": 1, "finis": {}, "codes_debloques": []}
        camps[cid] = entree
    entree = camps[cid]
    entree.setdefault("debloque", 1)
    entree.setdefault("finis", {})
    entree.setdefault("codes_debloques", [])
    if codes:
        # amorce : le premier niveau (et le compteur hérité pour principal)
        if not entree["codes_debloques"]:
            n = entree["debloque"] if cid == "principal" else 1
            entree["codes_debloques"] = list(codes[:max(1, n)])
        for code in codes[:1]:
            if code not in entree["codes_debloques"]:
                entree["codes_debloques"].insert(0, code)
    if cid == "principal":
        _sync_legacy(data)
    return entree


def est_debloque(data, cid, code, index, codes):
    entree = campagne_de(data, cid, codes)
    if entree["codes_debloques"]:
        return code in entree["codes_debloques"] or index == 0
    return index < entree.get("debloque", 1)


def index_continue(data, cid, codes):
    """Dernier niveau débloqué de la campagne (0 si aucun code connu)."""
    indices = [i for i, code in enumerate(codes) if est_debloque(data, cid, code, i, codes)]
    return max(indices) if indices else 0


def record_level(data, level_id, level_index, nb_levels, cv, temps, score,
                 campagne="principal", codes=None, suivant=None):
    """Enregistre une fin de niveau, retourne True si record CV."""
    entree = campagne_de(data, campagne, codes)
    ancien = entree["finis"].get(level_id, {})
    record = cv > ancien.get("cv", -1)
    entree["finis"][level_id] = {
        "cv": max(cv, ancien.get("cv", 0)),
        "temps": temps if ancien.get("temps") is None else min(temps, ancien["temps"]),
        "score": max(score, ancien.get("score", 0)),
    }
    # successeur : niveau.suivant explicite, sinon le suivant dans la liste
    successeur = suivant
    if successeur is None and codes is not None and level_index + 1 < len(codes):
        successeur = codes[level_index + 1]
    if successeur is not None:
        if successeur not in entree["codes_debloques"]:
            entree["codes_debloques"].append(successeur)
        if codes and successeur in codes:
            entree["debloque"] = max(entree.get("debloque", 1), codes.index(successeur) + 1)
        else:
            entree["debloque"] = max(entree.get("debloque", 1), level_index + 2)
    else:
        entree["debloque"] = max(entree.get("debloque", 1), min(nb_levels, level_index + 2))
        if level_index >= nb_levels - 1:
            data["stats_globales"]["parties_terminees"] = data["stats_globales"].get("parties_terminees", 0) + 1
    if campagne == "principal":
        _sync_legacy(data)
    return record


def total_cv(data, campagne=None):
    if campagne is None:
        return sum(v.get("cv", 0) for v in data.get("finis", {}).values())
    entree = (data.get("campagnes") or {}).get(campagne, {})
    return sum(v.get("cv", 0) for v in entree.get("finis", {}).values())
