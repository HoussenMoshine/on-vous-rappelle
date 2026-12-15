# -*- coding: utf-8 -*-
"""Dialogues du jeu : pure donnée, aucun code.

Pour ajouter un texte : une entrée dans DIALOGUES, puis référencer sa
clé dans le champ « panneaux » d'un niveau (levels.py). Les panneaux
sans clé désignée retombent sur les textes génériques du thème.
Format : clé -> (locuteur, [lignes]).
"""

DIALOGUES = {
    # --- Acte 1 : l'inscription ---
    "guichetiere": ("Mme Vachon — Guichet 4", [
        "Votre dossier est complet. Il manque juste le formulaire qui prouve qu'il est complet.",
        "Le formulaire 27-B. On le demande au guichet 9. Le guichet 9 renvoie ici.",
    ]),
    "formulaire_rr": ("Avis affiché", [
        "« Toute réclamation doit être déposée sur le formulaire de réclamation. »",
        "Signé : la direction. Personne ne l'a jamais lu. Surtout pas la direction.",
    ]),
    "file_attente": ("Inconnu dans la file (chapeau en papier)", [
        "Trois heures que j'attends. Je suis venu pour un tampon, je repars avec une légende.",
        "Le tampon est au bout. Le bout est une métaphore.",
    ]),
    "votre_tour": ("Haut-parleur grésillant", [
        "« Numéro 412, guichet 4. » Ton numéro est 413. Tu as perdu par un.",
        "C'est ça, le sport national : arriver deuxième.",
    ]),
    "dossier": ("Ton CV, édition définitive", [
        "Six pages. Trois ans d'expérience, deux stages, un bénévolat et une bonne dose d'angoisse des merges du vendredi.",
        "Le recruteur moyen le lit en 6 secondes. Il a déjà cliqué avant la fin de cette phrase.",
    ]),
    "machine_tickets": ("Machine à tickets", [
        "« Prenez un ticket. Le ticket vous dira quand prendre un ticket. »",
        "Tu en prends trois. Au cas où l'attente serait contagieuse.",
    ]),
    # --- Acte 2 : les offres ---
    "offre_piege": ("Offre n°2481 — LIKTI", [
        "« Stage non payé, 6 mois, 35 h/semaine. Vous paierez en expérience. »",
        "L'expérience ne paie pas le loyer, mais elle console joliment quand le frigo est vide.",
    ]),
    "experience": ("Annonce", [
        "« 3 ans d'expérience exigés pour un poste junior. »",
        "Tu as 2 ans et demi. Le demi compte double quand on veut te refuser.",
    ]),
    "linkedin": ("Notification LinkedIn", [
        "Un chasseur de têtes a vu ton profil. Il l'a vu 0,4 seconde.",
        "Il a liké ton post sur le burn-out. Ressenti profond. Aucune offre.",
    ]),
    "like_chasseur": ("Chasseur de têtes", [
        "« Ton profil correspond à 12 % de nos besoins. Félicitations pour les 88 % restants. »",
        "Il te propose une formation certifiante. Payante. Par toi.",
    ]),
    "mail_type": ("Modèle de mail type", [
        "« Bonjour, suite à votre candidature… » Tout le monde connaît la suite.",
        "La suite, c'est non, mais avec une politesse qui coûte plus cher qu'un oui.",
    ]),
    "salaire_ah": ("Annonce — Start-up en croissance", [
        "« Rémunération : en visibilité. » On ne mange pas la visibilité.",
        "En revanche, elle se partage très bien en stories.",
    ]),
    # --- Acte 3 : le stage ---
    "photocopieuse": ("Photocopieuse du 3e", [
        "Elle avale les CV, les rapports et les espoirs, dans cet ordre, depuis 1997.",
        "Elle fonctionne quand on n'en a pas besoin. C'est sa seule politique RH.",
    ]),
    "chef_stage": ("M. GRAND, ton maître de stage", [
        "« Fais-moi un PowerPoint. Sur quoi ? Sur le PowerPoint. Pour jeudi. »",
        "Il appelle ça « te challenger ». Toi, tu appelles ça jeudi.",
    ]),
    "tache_inutile": ("Stagiaire (4e mois)", [
        "Moi je classe des classeurs déjà classés. L'entreprise appelle ça de la rigueur.",
        "Mon prédécesseur classait les miens. Chaîne alimentaire parfaite.",
    ]),
    "cafe_gratuit": ("Machine à café", [
        "Le café est gratuit. C'est le seul avantage social.",
        "Il est dégueulasse. La direction appelle ça un bénéfice en nature négatif.",
    ]),
    "mission_impossible": ("Note de service", [
        "« Refaire le site avant lundi, sans budget, avec le stagiaire. »",
        "Le stagiaire, c'est toi. Le site, c'est l'IA de l'accueil, en ligne depuis hier.",
    ]),
    # --- Acte 4 : le grand entretien ---
    "entretien_question": ("Mme Dartmouth — RH senior", [
        "« Où vous voyez-vous dans 5 ans ? » Dans un autre entretien, visiblement.",
        "Elle note quelque chose. C'est peut-être ton CV qui tremble.",
    ]),
    "salaire_net": ("Mme Dartmouth — RH senior", [
        "« Vos prétentions salariales ? » — « Le montant de mon loyer, plus la honte. »",
        "« On y réfléchira. » Traduction : non, mais en douceur.",
    ]),
    "esprit_equipe": ("Entretien — question 9", [
        "« Décrivez une situation de conflit. » — « Là, tout de suite, avec vous. »",
        "Elle sourit. Les RH sourient toujours avant le couperet.",
    ]),
    "patron": ("Le patron (en visioconf)", [
        "« L'entreprise est une famille. » Les familles pauvres, il les garde.",
        "Il te voit en petit dans l'écran. Il te rappelle en petit, aussi.",
    ]),
    # --- Acte 5 : le remplacement ---
    "ia_bienvenue": ("RECROUTE-BOT v9", [
        "« Bienvenue. Votre candidature a été analysée en 0,03 seconde. »",
        "« Le verdict a été analysé aussi. Il était prêt avant. »",
    ]),
    "ia_cv": ("RECROUTE-BOT v9", [
        "« J'ai lu votre CV, vos posts, vos commentaires LinkedIn et vos brouillons. »",
        "« J'ai généré un candidat parfait. Il coûte 40 % de moins. C'est vous, sans les demandes d'augmentation. »",
    ]),
    "ia_remplace": ("RECROUTE-BOT v9", [
        "« Vous étiez développeur. J'ai appris votre métier en quatre secondes. »",
        "« Ce que vous avez mis six ans à apprendre, je l'ai lu pendant que vous preniez votre café. »",
    ]),
    "ia_humain": ("RECROUTE-BOT v9", [
        "« Votre seule faiblesse : vous dormez. »",
        "« Et vous réclamez des pauses. Et un salaire. Et le respect. »",
    ]),
    "boss_phase2": ("RECROUTE-BOT v9", [
        "« Analyse émotionnelle : vous êtes en colère. C'est noté au dossier. »",
        "« Le dossier ne sera jamais lu. Ironie notée aussi. »",
    ]),
    "boss_phase3": ("RECROUTE-BOT v9", [
        "« Dernier round. Je n'ai pas peur : je n'ai pas de glandes. »",
        "« Vous avez peur, vous transpirez, vous êtes vivant. C'est votre défaut majeur. »",
    ]),
    "dartmouth_defaite": ("Mme Dartmouth", [
        "« …On vous rappelle. » Cette fois, c'est presque vrai.",
    ]),
    "victoire_ia": ("RECROUTE-BOT v9", [
        "« …analyse terminée. Candidat humain : retenu, à titre expérimental. »",
        "« Ne vous habituez pas. Ceci est une démo. »",
    ]),
    # --- Divers / système ---
    "checkpoint": ("Guichet tamponneur", [
        "TAMPOUNÉ. Ton dossier avance d'une case. Une case, c'est presque un empire.",
    ]),
    "burn_out": ("Ta motivation", [
        "Burn-out. On te remonte en salle d'attente. Dossier médical : « fatigué d'être fatigué ».",
    ]),
    "cafe_bienfait": ("Café de la machine", [
        "Café tiède, goût de carton, effet maximal. La motivation remonte en flèche.",
        "C'est un placebo coûteux. C'est aussi ton seul réel progrès de la journée.",
    ]),
}

# Textes de repli par thème (quand un niveau a plus de panneaux que de clés).
GENERIQUES = {
    "pole": [
        ("Mme Vachon — Guichet 4", ["« Le système est planté. Revenez quand il sera réparé. » Le système est planté depuis 2019. Tu reviendras."]),
        ("Haut-parleur", ["« Numéro suivant. » Le numéro suivant, c'est jamais toi."]),
        ("Avis affiché", ["« Merci de ne pas respirer devant le guichet. » Personne ne sait rien. Surtout pas le guichet."]),
    ],
    "offres": [
        ("Notification", ["Tu as reçu 1 nouveau message. C'est un mail de refus automatique."]),
        ("LinkedIn", ["Quelqu'un a consulté ton profil. C'était toi, par erreur."]),
        ("Annonce", ["« Poste pourvu. » Le poste a été pourvu avant d'être publié."]),
    ],
    "stage": [
        ("Note de service", ["« Merci de ne pas déranger le stagiaire. Il se dérange tout seul, très bien. »"]),
        ("Photocopieuse", ["Elle mâche un rapport. Elle en a fait 12 comme ça. C'est son bilan annuel."]),
        ("M. GRAND", ["« Ce mail partira quand je l'aurai relu. » Il ne relit jamais. Le mail devient un mythe."]),
    ],
    "entretien": [
        ("Mme Dartmouth", ["« Nous vous recontacterons. » Phrase codée pour : circulez."]),
        ("Salle d'attente", ["La plante est morte en 2017. On continue de l'arroser. C'est un message."]),
        ("Question type", ["« Une faiblesse ? » — « Je dis oui à tout. » — « Parfait, on vous prendra pour ça. »"]),
    ],
    "ia": [
        ("RECROUTE-BOT v9", ["« Votre temps de réponse est humainement lent. » Il a raison. C'est insultant."]),
        ("Écran de veille", ["« L'IA travaille pendant que vous dormez. » Tu dormais. Tu rêvais de CV."]),
        ("Journal système", ["« 10 000 candidatures traitées. La vôtre est la 10 001e. Elle attendra. »"]),
    ],
}


def resoudre(cle_ou_speciale, theme="pole", index_fallback=0):
    """Retourne (locuteur, lignes) pour une clé donnée ou un générique."""
    if isinstance(cle_ou_speciale, (list, tuple)):
        return "", list(cle_ou_speciale)
    if cle_ou_speciale in DIALOGUES:
        loc, lignes = DIALOGUES[cle_ou_speciale]
        return loc, list(lignes)
    pool = GENERIQUES.get(theme, GENERIQUES["pole"])
    loc, lignes = pool[index_fallback % len(pool)]
    return loc, list(lignes)
