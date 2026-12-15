# -*- coding: utf-8 -*-
"""Constantes et réglages du moteur d'ON VOUS RAPPELLE.

Tout ce qui est « tuning » (physique, tailles, couleurs de base) vit ici.
Ajouter un niveau ne demande jamais de toucher ce fichier : voir levels.py
et segments.py.
"""

VIEW_W = 960
VIEW_H = 540
TILE = 30
ROWS = 18                 # hauteur du monde, en tuiles
GROUND_ROW = 15           # rang du sol principal (sommet à 450 px)
FPS = 60

# --- Physique du joueur (px/s, px/s²) ---
GRAVITY = 1900.0
MOVE_SPEED = 252.0
JUMP_VEL = 705.0          # hauteur max ≈ 131 px : atteint une plateforme G-4 (120 px) avec marge
JUMP_CUT = 0.42           # relâcher tôt = petit saut
COYOTE_TIME = 0.10
JUMP_BUFFER = 0.12
SLIDE_SPEED = 305.0
DASH_SPEED = 600.0
DASH_TIME = 0.22
DASH_COOLDOWN = 0.55
MAX_FALL = 820.0

PLAYER_W = 22
PLAYER_H = 34
PLAYER_H_CROUCH = 18

MAX_MOTIVATION = 5

DOSSIER = __file__.rsplit("/", 1)[0] if "/" in __file__ else "."
SAVE_FILE = DOSSIER + "/sauvegarde.json"

# Couleurs communes
NOIR = (24, 22, 30)
BLANC = (250, 248, 240)
ROUGE = (199, 61, 55)
ROUGE_CLAIR = (232, 110, 96)
OR = (226, 169, 58)
OR_CLAIR = (246, 205, 105)
VERT = (74, 158, 96)
BLEU = (64, 110, 180)
GRIS = (140, 138, 140)

# Polices système préférées (DejaVu est sur Mint), repli pygame.
FONT_PATHS = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
)
FONT_PATH_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
