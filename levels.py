# -*- coding: utf-8 -*-
"""Définition des niveaux : pure donnée, aucun code moteur.

EXTENSIBILITÉ — ajouter un niveau :
  1. ajouter une entrée dans LEVELS (chunks = noms de segments de
     segments.py, panneaux = clés de dialogues.py) ;
  2. c'est tout. La sauvegarde, le sélecteur de niveaux, les records et
     les dialogues de repli s'adaptent automatiquement.

Format d'un chunk : "nom" | ("nom", difficulté) | ("nom", {"diff": n, ...})
`par` = temps indicatif en secondes pour un joueur qui connaît le niveau.

Champs optionnels d'un niveau (défauts pensés pour les forks, voir
campaigns.py et fork_supermarche.py) :
  capacites    : ["slide"] / ["dash"] débloquées à partir de ce niveau
                 (cumulées dans l'ordre de la campagne) ;
  suivant      : code du niveau débloqué/suivi après celui-ci (branchement) ;
  boss_defaite : clé de dialogue affichée quand le boss du niveau meurt ;
  campagne     : identifiant de campagne (défaut "principal").
"""

THEMES = {
    # "meubles"             : couche midground + mobilier thématique (rendering.py)
    # "musique"             : index de gamme (audio_synth) ; défaut = THEME_ORDER
    # "or_nom"              : libellé affiché du ramassable rare (défaut "CV")
    # Tout thème de fork peut omettre ces champs : repli générique automatique.
    "pole": {
        "nom": "Pôle Emploi — guichets",
        "ciel": (226, 219, 190), "mur": (205, 192, 158), "sol": (150, 128, 92),
        "sol_haut": (188, 164, 116), "accent": (64, 110, 180),
        "affiches": ["RE-CLAMATION", "NOUS VOUS RAPPELLE", "FORMULAIRE 27-B", "FILE SUIVANTE"],
        "meubles": "guichets", "musique": 0,
    },
    "offres": {
        "nom": "Offres & LinkedIn",
        "ciel": (196, 226, 224), "mur": (168, 208, 204), "sol": (112, 148, 146),
        "sol_haut": (142, 182, 178), "accent": (35, 150, 145),
        "affiches": ["STAGE NON PAYÉ", "3 ANS D'EXPÉRIENCE", "POSTE POURVU", "VISIBILITÉ +"],
        "meubles": "navigateurs", "musique": 1,
    },
    "stage": {
        "nom": "Bureaux du stage",
        "ciel": (214, 210, 198), "mur": (186, 180, 162), "sol": (132, 122, 102),
        "sol_haut": (164, 150, 124), "accent": (226, 169, 58),
        "affiches": ["CHAÎNE ALIMENTAIRE", "CLASSE LES CLASSEURS", "CAFÉ = AVANTAGE", "JEUDI"],
        "meubles": "cubicules", "musique": 2,
    },
    "entretien": {
        "nom": "Le grand entretien",
        "ciel": (232, 214, 184), "mur": (204, 182, 146), "sol": (146, 120, 88),
        "sol_haut": (178, 150, 112), "accent": (160, 90, 40),
        "affiches": ["ON VOUS RAPPELLE", "ESPRIT D'ÉQUIPE", "5 ANS = ICI ?", "SOURIRE"],
        "meubles": "salon", "musique": 3,
    },
    "ia": {
        "nom": "RECROUTE-BOT — zone IA",
        "ciel": (40, 34, 66), "mur": (54, 46, 88), "sol": (84, 70, 124),
        "sol_haut": (120, 205, 220), "accent": (120, 205, 220),
        "affiches": ["L'IA NE DORT JAMAIS", "CANDIDAT 40 % MOINS CHER", "DÉMO", "0,03 SECONDE"],
        "meubles": "serveurs", "musique": 4,
    },
}

ACTES = {
    1: "Acte I — L'inscription",
    2: "Acte II — Les offres de merde",
    3: "Acte III — Le stage à la con",
    4: "Acte IV — Le grand entretien",
    5: "Acte V — Le remplacement",
}


def _n(code, titre, acte, theme, chunks, panneaux, intro, outro, par,
       objectif="Guichet suivant", capacites=None, suivant=None,
       boss_defaite=None, campagne="principal"):
    return {"code": code, "titre": titre, "acte": acte, "theme": theme,
            "chunks": chunks, "panneaux": panneaux, "intro": intro,
            "outro": outro, "par": par, "objectif": objectif,
            "capacites": list(capacites or []), "suivant": suivant,
            "boss_defaite": boss_defaite, "campagne": campagne}


# Nom public pour les modules de fork (ils n'ont pas à connaître le privé).
niveau = _n


LEVELS = [
    # ---------------- Acte I : l'inscription ----------------
    _n("1-1", "Première inscription", 1, "pole",
       ["flat_sign", "flat", ("gap", 0), ("walker", 0), "checkpoint", "flat",
        ("gap_double", 0), ("walker", 0), "stairs", ("gap", 0)],
       ["guichetiere", "file_attente", "machine_tickets"],
       ("Mme Vachon — Guichet 4", ["Bienvenue sur la plateforme. Plateforme au sens propre : il va falloir sauter."]),
       "Dossier créé. Numéro 413. Il en reste 412 avant toi.", 150),
    _n("1-2", "Le formulaire 27-B", 1, "pole",
       ["flat", ("gap", 1), "stairs", ("walker", 0), "flat_sign", "checkpoint",
        "plateformes", ("colere", 1), ("gap", 1), ("hazard", 0)],
       ["formulaire_rr", "dossier"],
       ("Haut-parleur grésillant", ["Le formulaire 27-B se demande au guichet 9. Le guichet 9 est en pause."]),
       "Tu as le formulaire. Il fallait le formulaire pour demander le formulaire.", 170),
    _n("1-3", "Salle d'attente", 1, "pole",
       ["flat_sign", "plateformes", ("gap_double", 0), ("walker", 1), "checkpoint", "flat",
        ("hazard", 0), "stairs", ("turret", 0), ("gap", 1)],
       ["file_attente", "votre_tour"],
       ("Inconnu au chapeau en papier", ["Assis-toi. Le temps passe moins vite quand on ne le regarde pas. C'est faux, mais assieds-toi."]),
       "Le haut-parleur vient d'appeler le numéro 412. Tu es prêt à perdre par un.", 180),
    _n("1-4", "Le tampon", 1, "pole",
       ["flat", ("turret", 0), ("gap", 1), "stairs", ("walker", 1), "checkpoint",
        ("hazard", 1), "plateformes", ("colere", 1), "flat_sign"],
       ["guichetiere", "checkpoint"],
       ("Mme Vachon — Guichet 4", ["Dernier obstacle avant le tampon : un recruteur de formulaires. Ils se reproduisent."]),
       "TAMPOUNÉ. Officiellement demandeur d'emploi. C'est un titre, ça se félicite.", 190, "Obtenir le tampon"),

    # ---------------- Acte II : les offres ----------------
    _n("2-1", "LinkedIn", 2, "offres",
       ["flat_sign", ("slide", 1), ("gap", 1), ("walker", 1), "flat", "checkpoint",
        ("turret", 1), "collect_loop", ("gap", 2), ("gap_double", 1)],
       ["linkedin", "like_chasseur", "machine_tickets"],
       ("Notification LinkedIn", ["Tu as 1 nouvelle connexion. C'est un bot. Mais émotionnellement, ça compte."]),
       "Profil vu 14 fois. Offres : zéro. On ne lâche rien.", 190, "Chercher une offre",
       capacites=["slide"]),
    _n("2-2", "Offres pièges", 2, "offres",
       [("turret", 1), ("hazard", 1), ("slide", 2), ("gap_double", 1), ("walker", 1),
        "flat_sign", "mover_h", ("chasseur", 1), "flat", "checkpoint"],
       ["offre_piege", "experience"],
       ("Annonce n°2481", ["Stage non payé, 6 mois. Vous paierez en expérience. L'expérience ne paie pas le loyer."]),
       "Tu as postulé à 9 offres. 8 exigent 3 ans d'expérience, la 9e est un stage qui paie en visibilité.", 210),
    _n("2-3", "Mails de refus", 2, "offres",
       ["crumble", "flat_sign", ("turret", 1), "plateformes", ("hazard", 2), ("walker", 2),
        "checkpoint", ("slide", 1), "spring", ("gap", 2)],
       ["mail_type", "salaire_ah"],
       ("Boîte mail", ["Objet : suite à votre candidature… Tu connais la suite. Tout le monde connaît la suite."]),
       "Neuvième refus poli. Au dixième, tu collectionnes les formules de politesse.", 220),
    _n("2-4", "Le chasseur de têtes", 2, "offres",
       [("slide", 2), ("chasseur", 1), ("double_walker", 2), ("gap", 2), ("turret", 2),
        "checkpoint", "mover_v", ("final_run", 2), "collect_loop"],
       ["like_chasseur", "experience"],
       ("Chasseur de têtes", ["Ton profil correspond à 12 % de nos besoins. Félicitations pour les 88 % restants."]),
       "Il te propose une formation certifiante. Payante. Par toi. Inscrit.", 230, "Passer l'entretien téléphonique"),

    # ---------------- Acte III : le stage ----------------
    _n("3-1", "Premier jour de stage", 3, "stage",
       ["flat_sign", ("dash_gap", 2), ("walker", 2), "mover_h", "checkpoint",
        ("gap_double", 2), ("turret", 2), "crumble", ("walker", 2), "flat"],
       ["chef_stage", "cafe_gratuit"],
       ("M. Grand — maître de stage", ["Bienvenue. Tu feras un PowerPoint sur le PowerPoint. Pour jeudi. On est lundi."]),
       "Technique acquise : la relance éclair. Elle servira à fuir les réunions inutiles.", 210, "Rejoindre l'open-space",
       capacites=["dash"]),
    _n("3-2", "La photocopieuse", 3, "stage",
       ["mover_v", ("photocopieuse", 2), "flat", ("hazard", 2), "checkpoint", "plateformes",
        ("drone", 2), ("gap_double", 2), ("gap", 2), "flat_sign"],
       ["photocopieuse", "tache_inutile"],
       ("Photocopieuse du 3e", ["Elle avale les rapports depuis 1997. Elle est lente, mais elle a du nez."]),
       "Tu as réparé la photocopieuse. C'était ta seule victoire mesurable du trimestre.", 230),
    _n("3-3", "Tâches inutiles", 3, "stage",
       ["crumble", ("drone", 2), ("slide", 2), ("double_walker", 2), "spring", "checkpoint",
        "flat", ("photocopieuse", 2), ("gap_double", 2), "collect_loop"],
       ["tache_inutile", "mission_impossible"],
       ("Stagiaire (4e mois)", ["Je classe des classeurs déjà classés. L'entreprise appelle ça de la rigueur."]),
       "4e mois de stage. Tu classes aussi tes propres émotions, maintenant, par ordre alphabétique.", 250),
    _n("3-4", "Le maître de stage", 3, "stage",
       ["final_run", ("gauntlet", 2), "checkpoint", "mover_h", ("hazard", 2),
        ("slide", 3), "mover_v", ("turret", 2), "flat_sign"],
       ["chef_stage", "cafe_gratuit"],
       ("M. Grand", ["« Ce mail partira quand je l'aurai relu. » Il ne relit jamais. Le mail est un mythe."]),
       "Convention signée. Gratification : 4 € par jour. On vit comme des rois. Envisageables.", 260, "Obtenir la convention signée"),

    # ---------------- Acte IV : le grand entretien ----------------
    _n("4-1", "Salle d'attente du DRH", 4, "entretien",
       ["flat_sign", "descent", ("assistante", 2), ("turret", 2), "checkpoint",
        ("dash_gap", 3), "spring", ("walker", 2), ("gap_double", 2), "collect_loop"],
       ["entretien_question", "esprit_equipe"],
       ("Salle d'attente", ["La plante est morte en 2017. On continue de l'arroser. C'est un message."]),
       "On t'appelle dans 20 minutes. Tu as répété tes réponses. Elles étaient meilleures sans toi.", 240, "Entrer en salle d'entretien"),
    _n("4-2", "Questions pièges", 4, "entretien",
       [("slide", 3), ("drone", 2), "crumble", ("assistante", 3), "checkpoint",
        "mover_h", ("turret", 3), "flat", "spike_steps", "flat_sign"],
       ["entretien_question", "salaire_net"],
       ("Mme Dartmouth — RH senior", ["Où vous voyez-vous dans 5 ans ? Dans un autre entretien, visiblement."]),
       "Question 9 terminée. Elle sourit. Les RH sourient toujours avant le couperet.", 260),
    _n("4-3", "Le salaire", 4, "entretien",
       ["mover_v", "spring", ("gauntlet", 3), "checkpoint", ("slide", 3),
        "spike_steps", "checkpoint", "final_run", ("gap_double", 3)],
       ["salaire_net", "patron"],
       ("Mme Dartmouth", ["Vos prétentions salariales ? — Le montant de mon loyer, plus la honte."]),
       "« On y réfléchira. » Traduction apprise au guichet : non, mais en douceur.", 270),
    _n("4-4", "M. Dartmouth", 4, "entretien",
       ["flat_sign", ("walker", 2), ("gap_double", 2), ("turret", 2), ("hazard", 2),
        "checkpoint", ("walker", 3), "plateformes", ("boss_arena", {"diff": 2, "hp": 12})],
       ["patron", "esprit_equipe"],
       ("Le patron (en visioconf)", ["L'entreprise est une famille. Les familles pauvres, il les garde."]),
       "Mollement victorieux. Elle te rappelle « dans les plus brefs délais ». C'est la formule du oui.", 240, "Réussir le grand entretien",
       boss_defaite="dartmouth_defaite"),

    # ---------------- Acte V : le remplacement ----------------
    _n("5-1", "L'IA de l'accueil", 5, "ia",
       ["flat_sign", ("scan", 3), ("dash_gap", 3), ("turret", 3), "checkpoint",
        ("gap_double", 3), ("gauntlet", 3), "mover_h", ("walker", 3)],
       ["ia_bienvenue", "ia_cv"],
       ("RECROUTE-BOT v9", ["Bienvenue. Votre candidature a été analysée en 0,03 seconde. Le verdict aussi."]),
       "L'IA de l'accueil t'a remplacé à l'accueil. Elle répond plus vite, et elle ne tousse pas.", 250),
    _n("5-2", "Apprendre en 4 secondes", 5, "ia",
       [("gauntlet", 3), "mover_h", ("scan", 3), ("slide", 3), "checkpoint",
        ("dash_gap", 3), ("final_run", 3), "collect_loop", "flat"],
       ["ia_remplace", "ia_cv"],
       ("RECROUTE-BOT v9", ["Ce que vous avez mis six ans à apprendre, je l'ai lu pendant votre café."]),
       "Tu as couru plus vite que jamais. Le serveur a quand même fini avant toi.", 280),
    _n("5-3", "La file des candidats", 5, "ia",
       [("double_walker", 3), ("hazard", 3), "descent", ("dash_gap", 3), ("turret", 3),
        "checkpoint", "mover_v", ("slide", 3), "final_run"],
       ["ia_humain", "ia_bienvenue"],
       ("Journal système", ["10 000 candidatures traitées. La vôtre est la 10 001e. Elle attendra."]),
       "Devant toi, la file entière. Derrière, une IA qui imprime les CV en papier recyclé.", 290),
    _n("5-4", "On vous rappelle", 5, "ia",
       [("gauntlet", 3), "mover_v", "checkpoint", "collect_loop", "checkpoint",
        ("final_run", 3), "plateformes", "flat_sign",
        ("boss_arena", {"diff": 3, "hp": 26})],
       ["ia_humain", "boss_phase2"],
       ("RECROUTE-BOT v9", ["Dernier entretien. Je n'ai pas peur : je n'ai pas de glandes."]),
       "Candidat humain retenu, à titre expérimental. Ne t'habitue pas. Ceci était une démo.", 270, "Obtenir le CDI (rêve)",
       boss_defaite="victoire_ia"),
]

# ordre des thèmes pour la musique (index -> gamme)
THEME_ORDER = ["pole", "offres", "stage", "entretien", "ia"]
