# -*- coding: utf-8 -*-
"""Boucle de jeu, états d'écran, entrées et faits de partie.

États : TITLE (menu principal), SELECT, SETTINGS, INTRO, PLAY, PAUSE,
OUTRO, WIN. Le dialogue est un sur-état de PLAY qui fige le monde.

Extensibilité : les niveaux vivent dans levels.py, les segments dans
segments.py, les textes dans dialogues.py. Ce fichier ne connaît que
l'interface commune (build_level, entités, rendu).
"""

import math
import random
import types

import pygame

from audio_synth import AudioSynth
from config import (FPS, MAX_MOTIVATION, NOIR, SAVE_FILE, TILE, VIEW_H,
                    VIEW_W)
from dialogues import DIALOGUES
from entities import (InputState, MovingPlatform, Pickup, Player,
                      Projectile, spawn_enemy)
from campaigns import (CAMPAGNES, campagnes_ordonnees, codes_de,
                       index_du_code, niveaux_de)
import forks  # noqa: F401  (enregistre les campagnes/forks livrés)
from levels import THEMES, THEME_ORDER
from rendering import (draw_background, draw_button, draw_checkpoints_signs,
                       draw_dialogue, draw_edge_glow, draw_enemy, draw_exit,
                       draw_hud, draw_movers, draw_panel, draw_particles,
                       draw_pickups, draw_player, draw_popups, draw_projectile,
                       draw_shadow, draw_text, draw_tiles, fmt_time, font,
                       text_width, wrap)
from saves import (campagne_de, est_debloque, index_continue, load_save,
                   record_level, save_save)
from world import build_level, move_entity, overlaps

JUMP_KEYS = {pygame.K_SPACE, pygame.K_UP, pygame.K_w, pygame.K_z}
LEFT_KEYS = {pygame.K_LEFT, pygame.K_a, pygame.K_q}
RIGHT_KEYS = {pygame.K_RIGHT, pygame.K_d}
DOWN_KEYS = {pygame.K_DOWN, pygame.K_s}
DASH_KEYS = {pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_x, pygame.K_k, pygame.K_l}
INTERACT_KEYS = {pygame.K_e, pygame.K_f, pygame.K_RETURN, pygame.K_KP_ENTER}


class Game:
    def __init__(self, screen, audio=None, save_path=SAVE_FILE):
        # screen = surface d'affichage réelle (main.py) ou simple surface
        # de dessin (tests) ; le dessin du jeu se fait toujours sur une
        # surface logique 960×540, présentée telle quelle en fenêtre ou
        # mise à l'échelle en plein écran (voir _present).
        self._display = screen
        self.screen = pygame.Surface((VIEW_W, VIEW_H))
        self.audio = audio or AudioSynth()
        self.save_path = save_path
        self.save = load_save(save_path)
        self._fullscreen = bool(self.save["settings"].get("fullscreen", False))
        if self._fullscreen:
            self._apply_display_mode()
        self.rng = random.Random(1234)
        self.state = "TITLE"
        self.time = 0.0
        self.quit_requested = False
        self.buttons = []          # (rect, action) remplis à chaque draw menu
        self.menu_index = 0
        self.settings_index = 0
        self.controls_back = "TITLE"   # écran d'où l'on a ouvert les commandes
        # campagne courante (principal par défaut ; un fork la change)
        demandee = self.save.get("derniere_campagne", "principal")
        self.campagne_id = demandee if demandee in CAMPAGNES else "principal"
        for meta in campagnes_ordonnees():
            campagne_de(self.save, meta["id"], [lv["code"] for lv in meta["niveaux"]])
        self.niveaux = niveaux_de(self.campagne_id)
        self.select_index = index_continue(self.save, self.campagne_id, codes_de(self.campagne_id))
        self.select_msg = ""
        self.select_msg_timer = 0.0
        # apercu anime derriere le titre
        self.title_world = build_level(self.niveaux[0])
        # etat de partie
        self._world_surface = pygame.Surface((VIEW_W, VIEW_H))
        self.level = None
        self.level_idx = 0
        self.world = None
        self.player = None
        self.movers = []
        self.pickups = []
        self.enemies = []
        self.projectiles = []
        self.boss = None
        self.boss_done = False
        self.particles = []
        self.popups = []
        self.ghosts = []
        self.hurt_flash = 0.0
        self.burnout_flash = 0.0
        self.hitstop = 0.0
        self.menu_particles = []
        self.cam_x = 0.0
        self.shake = 0.0
        self.score = 0
        self.coins = 0
        self.cv_count = 0
        self.combo = 0
        self.combo_timer = 0.0
        self.level_time = 0.0
        self.falls = 0
        self.burnouts = 0
        self.dialogue = None
        self.near_sign = None
        self.banner = None
        self.banner_timer = 0.0
        self.toast = ""
        self.toast_timer = 0.0
        self.respawn_x = 0.0
        self.respawn_y = 0.0
        self.crumble_timers = {}
        self.last_stats = {}
        self.last_record = False
        self.max_motivation = MAX_MOTIVATION
        self._prev_jump = False
        self._prev_dash = False
        self._prev_interact = False
        self._joy = None
        try:
            if pygame.joystick.get_count() > 0:
                self._joy = pygame.joystick.Joystick(0)
                self._joy.init()
        except pygame.error:
            self._joy = None
        self._apply_settings()

    # ------------------------------------------------------------------
    # sauvegarde / réglages
    # ------------------------------------------------------------------
    def _apply_settings(self):
        st = self.save["settings"]
        self.audio.set_volume(st.get("volume", 0.8))
        self.max_motivation = MAX_MOTIVATION + (1 if st.get("assist") else 0)

    def _persist(self):
        save_save(self.save_path, self.save)

    # ------------------------------------------------------------------
    # affichage : fenêtre 960×540 ou plein écran mis à l'échelle
    # ------------------------------------------------------------------
    def _display_is_real(self):
        try:
            return self._display is not None and self._display is pygame.display.get_surface()
        except pygame.error:
            return False

    def _apply_display_mode(self):
        """Bascule la fenêtre réelle (ignorée hors affichage, ex. tests)."""
        if not self._display_is_real():
            return
        if self._fullscreen:
            self._display = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self._display = pygame.display.set_mode((VIEW_W, VIEW_H))
        pygame.display.set_caption("ON VOUS RAPPELLE — plateformer de la galère")

    def _set_fullscreen(self, on):
        self._fullscreen = bool(on)
        self.save["settings"]["fullscreen"] = self._fullscreen
        self._apply_display_mode()
        self._persist()

    def _fit_rect(self):
        """Rectangle centré où l'image logique 960×540 est présentée."""
        dw, dh = self._display.get_size() if self._display is not None else (VIEW_W, VIEW_H)
        scale = min(dw / VIEW_W, dh / VIEW_H)
        if scale <= 0:
            return pygame.Rect(0, 0, VIEW_W, VIEW_H)
        w, h = max(1, int(VIEW_W * scale)), max(1, int(VIEW_H * scale))
        return pygame.Rect((dw - w) // 2, (dh - h) // 2, w, h)

    def _to_logical(self, pos):
        """Convertit un point d'affichage en coordonnées logiques 960×540."""
        r = self._fit_rect()
        if r.w <= 0 or r.h <= 0:
            return pos
        return (int((pos[0] - r.x) * VIEW_W / r.w), int((pos[1] - r.y) * VIEW_H / r.h))

    def _present(self):
        """Présente la surface logique sur l'affichage (barres noires
        si le format de l'écran diffère du 16:9), puis flip."""
        disp = self._display
        if disp is not None:
            dw, dh = disp.get_size()
            if (dw, dh) == (VIEW_W, VIEW_H):
                disp.blit(self.screen, (0, 0))
            else:
                r = self._fit_rect()
                disp.fill((0, 0, 0))
                disp.blit(pygame.transform.scale(self.screen, (r.w, r.h)), (r.x, r.y))
        pygame.display.flip()

    # ------------------------------------------------------------------
    # campagnes / forks
    # ------------------------------------------------------------------
    def set_campagne(self, cid):
        if cid not in CAMPAGNES:
            return False
        self.campagne_id = cid
        self.niveaux = niveaux_de(cid)
        campagne_de(self.save, cid, codes_de(cid))
        self.save["derniere_campagne"] = cid
        self.select_index = index_continue(self.save, cid, codes_de(cid))
        self._persist()
        return True

    def cycle_campagne(self, delta):
        ids = [m["id"] for m in campagnes_ordonnees()]
        if len(ids) < 2:
            return
        i = ids.index(self.campagne_id) if self.campagne_id in ids else 0
        self.set_campagne(ids[(i + delta) % len(ids)])
        self.audio.play("blip")

    def _a_un_suivant(self):
        if self.level is None:
            return False
        if self.level.get("suivant") is not None:
            return index_du_code(self.campagne_id, self.level["suivant"]) is not None
        return self.level_idx < len(self.niveaux) - 1

    def _index_suivant(self):
        if self.level is not None and self.level.get("suivant") is not None:
            idx = index_du_code(self.campagne_id, self.level["suivant"])
            if idx is not None:
                return idx
        return min(self.level_idx + 1, len(self.niveaux) - 1)

    # ------------------------------------------------------------------
    # chargement de niveau
    # ------------------------------------------------------------------
    def load_level(self, idx):
        idx = max(0, min(len(self.niveaux) - 1, idx))
        self.level_idx = idx
        self.level = self.niveaux[idx]
        # capacités : celles déclarées par ce niveau et les précédents de
        # la campagne (levels.niveau(capacites=…)), conservées ensuite.
        for lv in self.niveaux[:idx + 1]:
            for cap in lv.get("capacites") or []:
                self.save["abilities"][cap] = True
        self.save["derniere_campagne"] = self.campagne_id
        self.world = build_level(self.level)
        w = self.world
        self.player = Player(w.start_x, w.start_y, dict(self.save["abilities"]))
        self.player.motivation = self.max_motivation
        self.movers = [MovingPlatform(s, phase=i * 0.23) for i, s in enumerate(w.mover_specs)]
        self.pickups = [Pickup(s, i) for i, s in enumerate(w.collectibles)]
        self.enemies = []
        self.boss = None
        for spec in w.enemy_specs:
            e = spawn_enemy(spec)
            self.enemies.append(e)
            if e.kind == "boss":
                self.boss = e
        if w.boss_spec is not None and self.boss is None:
            self.boss = spawn_enemy(dict(w.boss_spec, type="boss"))
            self.enemies.append(self.boss)
        self.projectiles = []
        self.particles = []
        self.popups = []
        self.ghosts = []
        self.hurt_flash = 0.0
        self.burnout_flash = 0.0
        self.hitstop = 0.0
        self.cam_x = 0.0
        self.shake = 0.0
        self.score = 0
        self.coins = 0
        self.cv_count = 0
        self.combo = 0
        self.combo_timer = 0.0
        self.level_time = 0.0
        self.falls = 0
        self.burnouts = 0
        self.dialogue = None
        self.near_sign = None
        self.banner = None
        self.toast = ""
        self.crumble_timers = {}
        self.boss_done = False
        self.respawn_x = w.start_x
        self.respawn_y = w.start_y
        for c in w.checkpoints:
            c["active"] = False
        self.state = "INTRO"
        self.menu_index = 0
        self._persist()

    def start_play(self):
        if self.world is not None:
            self.state = "PLAY"
            # éviter qu'une touche du menu compte comme impulsion de jeu
            self._sync_prev_input()

    def _to_title(self):
        self.state = "TITLE"
        self.menu_index = 0
        self.dialogue = None
        self.audio._beat = 0

    # ------------------------------------------------------------------
    # effets
    # ------------------------------------------------------------------
    def burst(self, x, y, n=10, color=(226, 169, 58), speed=150.0, life=0.55, size=3, shape="circle"):
        palette = color if color and isinstance(color[0], (list, tuple)) else None
        for _ in range(n):
            a = self.rng.uniform(0, math.tau)
            sp = self.rng.uniform(speed * 0.3, speed)
            vie = life * self.rng.uniform(0.6, 1.15)
            self.particles.append({
                "x": x, "y": y, "vx": math.cos(a) * sp, "vy": math.sin(a) * sp - 40,
                "life": vie, "max_life": vie,
                "color": self.rng.choice(palette) if palette else color,
                "size": size, "grav": 320.0, "shape": shape,
                "rot": self.rng.uniform(0, math.tau), "vr": self.rng.uniform(-7, 7)})

    def confetti(self, x, y, n=22):
        palette = [(226, 169, 58), (232, 110, 96), (120, 205, 220),
                   (140, 230, 170), (250, 248, 240), (232, 110, 150)]
        self.burst(x, y, n, palette, speed=230.0, life=0.9, size=4, shape="rect")

    def ring(self, x, y, color=(255, 255, 255), size=8):
        self.particles.append({
            "x": x, "y": y, "vx": 0.0, "vy": 0.0, "life": 0.45, "max_life": 0.45,
            "color": color, "size": size, "grav": 0.0, "shape": "ring",
            "rot": 0.0, "vr": 0.0})

    def popup(self, x, y, text, color=(250, 220, 140), size=18, life=0.9):
        self.popups.append({"x": x, "y": y, "text": text, "color": color,
                            "size": size, "life": life, "max_life": life, "vy": -58.0})

    def show_banner(self, speaker, lines, dur=3.0):
        self.banner = (speaker, list(lines))
        self.banner_timer = dur

    def show_toast(self, txt, dur=1.4):
        self.toast = txt
        self.toast_timer = dur

    def add_shake(self, amt):
        if self.save["settings"].get("shake", True):
            self.shake = max(self.shake, amt)

    # ------------------------------------------------------------------
    # entrées
    # ------------------------------------------------------------------
    def _joy_state(self):
        cur = {"left": False, "right": False, "down": False, "jump": False,
               "dash": False, "interact": False}
        if self._joy is None:
            return cur
        try:
            ax = self._joy.get_axis(0) if self._joy.get_numaxes() > 0 else 0.0
            ay = self._joy.get_axis(1) if self._joy.get_numaxes() > 1 else 0.0
            cur["left"] = ax < -0.35
            cur["right"] = ax > 0.35
            cur["down"] = ay > 0.5
            n = self._joy.get_numbuttons()
            cur["jump"] = bool(n > 0 and self._joy.get_button(0))
            cur["dash"] = bool(n > 1 and self._joy.get_button(1))
            cur["interact"] = bool(n > 2 and self._joy.get_button(2))
        except pygame.error:
            pass
        return cur

    def _keys_down(self):
        """État courant des touches, indexé par keycodes K_*.

        Attention : pygame.key.get_pressed() se lit par keycode
        (pressed[K_LEFT]) — énumérer le wrapper donne des indices de
        scancodes SDL (0..511), sans rapport avec les constantes K_*,
        ce qui rendait toutes les touches de jeu inopérantes.
        """
        pressed = pygame.key.get_pressed()

        def any_down(codes):
            for c in codes:
                try:
                    if pressed[c]:
                        return True
                except (IndexError, TypeError):
                    pass
            return False

        return {
            "left": any_down(LEFT_KEYS),
            "right": any_down(RIGHT_KEYS),
            "down": any_down(DOWN_KEYS),
            "jump": any_down(JUMP_KEYS),
            "dash": any_down(DASH_KEYS),
            "interact": any_down(INTERACT_KEYS),
        }

    def _sync_prev_input(self):
        cur = self._keys_down()
        joy = self._joy_state()
        self._prev_jump = cur["jump"] or joy["jump"]
        self._prev_dash = cur["dash"] or joy["dash"]
        self._prev_interact = cur["interact"] or joy["interact"]

    def build_input(self):
        inp = InputState()
        cur = self._keys_down()
        joy = self._joy_state()
        inp.left = cur["left"] or joy["left"]
        inp.right = cur["right"] or joy["right"]
        inp.down = cur["down"] or joy["down"]
        jump_now = cur["jump"] or joy["jump"]
        inp.jump_held = jump_now
        inp.jump_pressed = jump_now and not self._prev_jump
        inp.jump_released = (not jump_now) and self._prev_jump
        dash_now = cur["dash"] or joy["dash"]
        inp.dash_pressed = dash_now and not self._prev_dash
        inter_now = cur["interact"] or joy["interact"]
        inp.interact_pressed = inter_now and not self._prev_interact
        self._prev_jump = jump_now
        self._prev_dash = dash_now
        self._prev_interact = inter_now
        return inp

    # ------------------------------------------------------------------
    # événements (menus, écrans)
    # ------------------------------------------------------------------
    def menu_items(self):
        if self.state == "TITLE":
            campagne = campagne_de(self.save, self.campagne_id)
            cont = "Continuer le cauchemar" if campagne["finis"] else "▶ En recherche active"
            return [(cont, "continue"), ("Sélection des dossiers", "select"),
                    ("Réglages", "settings"), ("Quitter", "quit")]
        if self.state == "PAUSE":
            return [("Reprendre", "resume"), ("Recommencer le niveau", "restart"),
                    ("Commandes", "controls"), ("Sélection des dossiers", "select"),
                    ("Menu principal", "title")]
        return []

    def activate_menu(self, action):
        self.audio.play("click")
        if action == "controls":
            self.controls_back = self.state if self.state in ("SETTINGS", "PAUSE", "TITLE") else "TITLE"
            self.state = "CONTROLS"
        elif action == "controls_back":
            self.state = self.controls_back
        elif action == "continue":
            self.load_level(index_continue(self.save, self.campagne_id, codes_de(self.campagne_id)))
        elif action == "select":
            self.state = "SELECT"
            self.select_index = index_continue(self.save, self.campagne_id, codes_de(self.campagne_id))
        elif action == "settings":
            self.state = "SETTINGS"
            self.settings_index = 0
        elif action == "quit":
            self.quit_requested = True
        elif action == "resume":
            self.state = "PLAY"
        elif action == "restart":
            self.load_level(self.level_idx)
        elif action == "title":
            self._to_title()

    def _settings_adjust(self, dirn):
        st = self.save["settings"]
        i = self.settings_index
        if i == 0:
            st["volume"] = max(0.0, min(1.0, st.get("volume", 0.8) + dirn * 0.1))
            self.audio.set_volume(st["volume"])
            self.audio.play("click")
        elif i == 1:
            st["music"] = not st.get("music", True)
        elif i == 2:
            st["assist"] = not st.get("assist", False)
            self.max_motivation = MAX_MOTIVATION + (1 if st["assist"] else 0)
            if self.player:
                self.player.motivation = min(self.player.motivation, self.max_motivation)
        elif i == 3:
            st["shake"] = not st.get("shake", True)
        self._persist()

    def handle_event(self, ev):
        if ev.type == pygame.JOYBUTTONDOWN:
            # Start/Back : pause ou reprise ; B referme l'écran Commandes.
            if ev.button in (6, 7, 9):
                if self.state == "PLAY":
                    if self.dialogue is not None:
                        self.dialogue = None
                    else:
                        self.state = "PAUSE"
                        self.menu_index = 0
                elif self.state == "PAUSE":
                    self.state = "PLAY"
                elif self.state == "CONTROLS":
                    self.activate_menu("controls_back")
            elif ev.button == 1 and self.state == "CONTROLS":
                self.activate_menu("controls_back")
            return
        if ev.type == pygame.KEYDOWN and ev.key == pygame.K_m:
            self.audio.muted = not self.audio.muted
            return
        if ev.type == pygame.KEYDOWN and (ev.key == pygame.K_F11 or (
                ev.key == pygame.K_RETURN and getattr(ev, "mod", 0) & pygame.KMOD_ALT)):
            self._set_fullscreen(not self._fullscreen)
            return
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            pos = self._to_logical(ev.pos)
            for rect, action in self.buttons:
                if rect.collidepoint(pos):
                    if isinstance(action, tuple) and action and action[0] == "setting":
                        self.settings_index = action[1]
                        self._settings_adjust(action[2])
                    elif isinstance(action, tuple) and action and action[0] == "level":
                        self._try_select_level(action[1])
                    elif isinstance(action, tuple) and action and action[0] == "campagne":
                        self.cycle_campagne(action[1])
                    elif action == "next":
                        self.audio.play("click")
                        self.load_level(self._index_suivant())
                    else:
                        self.activate_menu(action)
                    return
            if self.state == "SELECT":
                pass
            return
        if ev.type != pygame.KEYDOWN:
            return
        # écrans simples
        if self.state == "INTRO":
            if ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e):
                self.audio.play("click")
                self.start_play()
            elif ev.key == pygame.K_ESCAPE:
                self._to_title()
            return
        if self.state == "OUTRO":
            if ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e):
                self.load_level(self._index_suivant())
            elif ev.key == pygame.K_ESCAPE:
                self._to_title()
            return
        if self.state == "WIN":
            if ev.key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_e):
                self._to_title()
            return
        if self.state == "PLAY":
            if self.dialogue is not None and ev.key == pygame.K_ESCAPE:
                self.dialogue = None
            elif ev.key in (pygame.K_ESCAPE, pygame.K_p):
                self.state = "PAUSE"
                self.menu_index = 0
            return
        if self.state == "PAUSE":
            items = self.menu_items()
            if ev.key in (pygame.K_UP, pygame.K_w, pygame.K_z):
                self.menu_index = (self.menu_index - 1) % len(items)
            elif ev.key in (pygame.K_DOWN, pygame.K_s):
                self.menu_index = (self.menu_index + 1) % len(items)
            elif ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.activate_menu(items[self.menu_index][1])
            elif ev.key == pygame.K_ESCAPE:
                self.state = "PLAY"
            return
        if self.state == "TITLE":
            items = self.menu_items()
            if ev.key in (pygame.K_UP, pygame.K_w, pygame.K_z):
                self.menu_index = (self.menu_index - 1) % len(items)
                self.audio.play("blip")
            elif ev.key in (pygame.K_DOWN, pygame.K_s):
                self.menu_index = (self.menu_index + 1) % len(items)
                self.audio.play("blip")
            elif ev.key in (pygame.K_RETURN, pygame.K_SPACE):
                self.activate_menu(items[self.menu_index][1])
            return
        if self.state == "SETTINGS":
            if ev.key in (pygame.K_UP, pygame.K_w, pygame.K_z):
                self.settings_index = (self.settings_index - 1) % 6
            elif ev.key in (pygame.K_DOWN, pygame.K_s):
                self.settings_index = (self.settings_index + 1) % 6
            elif ev.key in (pygame.K_LEFT, pygame.K_a, pygame.K_q):
                self._settings_adjust(-1)
            elif ev.key in (pygame.K_RIGHT, pygame.K_d, pygame.K_RETURN, pygame.K_SPACE):
                if self.settings_index == 4:
                    self.activate_menu("controls")
                elif self.settings_index == 5:
                    self.activate_menu("title")
                else:
                    self._settings_adjust(1)
            elif ev.key == pygame.K_ESCAPE:
                self._to_title()
            return
        if self.state == "CONTROLS":
            if ev.key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE, pygame.K_e):
                self.activate_menu("controls_back")
            return
        if self.state == "SELECT":
            if ev.key == pygame.K_TAB:
                self.cycle_campagne(1)
                return
            n = len(self.niveaux)
            cols = 4
            if ev.key in (pygame.K_LEFT, pygame.K_a, pygame.K_q):
                self.select_index = max(0, self.select_index - 1)
            elif ev.key in (pygame.K_RIGHT, pygame.K_d):
                self.select_index = min(n - 1, self.select_index + 1)
            elif ev.key in (pygame.K_UP, pygame.K_w, pygame.K_z):
                self.select_index = max(0, self.select_index - cols)
            elif ev.key in (pygame.K_DOWN, pygame.K_s):
                self.select_index = min(n - 1, self.select_index + cols)
            elif ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e):
                self._try_select_level(self.select_index)
            elif ev.key == pygame.K_ESCAPE:
                self._to_title()
            return

    def _try_select_level(self, idx):
        codes = codes_de(self.campagne_id)
        if 0 <= idx < len(codes) and est_debloque(self.save, self.campagne_id, codes[idx], idx, codes):
            self.audio.play("click")
            self.load_level(idx)
        else:
            self.audio.play("hurt")
            self.select_msg = "DOSSIER REFUSÉ — termine le niveau précédent."
            self.select_msg_timer = 2.2

    # ------------------------------------------------------------------
    # dialogue
    # ------------------------------------------------------------------
    def start_dialogue(self, speaker, lines):
        if not lines:
            return
        self.dialogue = {"speaker": speaker, "lines": list(lines), "idx": 0, "chars": 0}
        self.audio.play("blip%d" % self.rng.randrange(3))

    def advance_dialogue(self):
        d = self.dialogue
        if d is None:
            return
        ligne = d["lines"][d["idx"]]
        if d["chars"] < len(ligne):
            d["chars"] = len(ligne)
        elif d["idx"] < len(d["lines"]) - 1:
            d["idx"] += 1
            d["chars"] = 0
            self.audio.play("blip%d" % self.rng.randrange(3))
        else:
            self.dialogue = None

    def update_dialogue(self, dt, inp):
        d = self.dialogue
        ligne = d["lines"][d["idx"]]
        d["chars"] = min(len(ligne), d["chars"] + dt * 55)
        if inp is not None and inp.interact_pressed:
            self.advance_dialogue()
            return True
        return False

    # ------------------------------------------------------------------
    # dégâts / respawn
    # ------------------------------------------------------------------
    def respawn_player(self):
        p = self.player
        p.x, p.y = self.respawn_x, self.respawn_y
        p.vx = p.vy = 0.0
        move_entity(self.world, p, 0.001)
        p.y = min(p.y, self.respawn_y)
        self.cam_x = max(0.0, min(self.world.pixel_w - VIEW_W, p.cx - VIEW_W / 2))
        self.crumble_timers.clear()

    def hurt_player(self, src_x=None, pit=False, sound=None):
        p = self.player
        if p.invuln > 0 and not pit:
            return False
        p.motivation -= 1
        self.combo = 0
        self.hurt_flash = 1.0
        p.squash = -0.3
        if sound is None:
            sound = "hurt_low" if p.motivation <= 1 else "hurt"
        self.audio.play(sound)
        self.add_shake(5.0)
        self.burst(p.cx, p.y + 10, 8, (232, 96, 84), 170.0, 0.4, 3)
        self.popup(p.cx, p.y - 14, "CHUTE !" if pit else "REFUS !", (255, 130, 110), 19, 0.8)
        if p.motivation <= 0:
            self.burnouts += 1
            self.burnout_flash = 1.0
            self.save["stats_globales"]["burnouts"] = self.save["stats_globales"].get("burnouts", 0) + 1
            self._persist()
            self.audio.play("death")
            self.ring(p.cx, p.y + 14, (170, 170, 180), 10)
            loc, lignes = DIALOGUES["burn_out"]
            self.show_banner(loc, lignes, 2.6)
            p.motivation = self.max_motivation
            self.respawn_player()
            p.invuln = 1.4
            return True
        if not pit:
            src = src_x if src_x is not None else p.cx
            p.vx = -260.0 if p.cx < src else 260.0   # repoussé à l'opposé de la source
            p.vy = -320.0
            p.invuln = 1.1
        else:
            self.respawn_player()
            p.invuln = 1.2
        return True

    # ------------------------------------------------------------------
    # interactions
    # ------------------------------------------------------------------
    def collect(self, pk):
        pk.taken = True
        self.combo += 1
        self.combo_timer = 2.0
        p = self.player
        if self.combo in (5, 10, 15, 20, 30, 40, 50):
            self.popup(p.cx, p.y - 34, "COMBO x%d !" % self.combo, (255, 170, 80), 24, 0.8)
            self.audio.play("combo%d" % min(2, self.combo // 10))
            self.burst(p.cx, p.y + 12, 12, (246, 205, 105), 210.0, 0.5, 3, shape="spark")
        if pk.kind == "coin":
            gained = 10 + min(40, self.combo * 2)
            self.coins += 1
            self.score += gained
            self.audio.coin(self.combo)
            self.burst(pk.cx, pk.cy, 5, (246, 205, 105), 110.0, 0.35, 2)
            if self.coins % 10 == 0:
                self.popup(pk.cx, pk.cy - 22, "ALLOCATION +%d € !" % self.coins, (250, 220, 140), 19, 1.0)
                self.ring(pk.cx, pk.cy, (246, 205, 105), 6)
        elif pk.kind == "cv":
            gained = 50 + min(100, self.combo * 3)
            self.cv_count += 1
            self.score += gained
            self.audio.cv(self.combo)
            self.burst(pk.cx, pk.cy, 10, (250, 248, 240), 130.0, 0.5, 3)
            or_nom = self.world.theme.get("or_nom", "CV") if self.world else "CV"
            self.popup(pk.cx, pk.cy - 18, "%s +%d" % (or_nom, gained), (250, 248, 240), 18, 0.9)
            self.show_toast("%s RAMASSÉ +%d" % (or_nom, gained), 1.0)
        elif pk.kind == "like":
            self.score += 150
            self.audio.play("like")
            self.burst(pk.cx, pk.cy, 16, (232, 110, 150), 190.0, 0.7, 3)
            self.confetti(pk.cx, pk.cy, 12)
            self.ring(pk.cx, pk.cy, (232, 110, 150), 8)
            self.popup(pk.cx, pk.cy - 20, "+150 LIKE !", (255, 150, 190), 21, 1.0)
            self.show_toast("LIKE LINKEDIN ! +150", 1.3)
        elif pk.kind == "cafe":
            if p.motivation < self.max_motivation:
                p.motivation += 1
                self.show_toast("CAFÉ : MOTIVATION +1", 1.2)
                self.popup(pk.cx, pk.cy - 18, "+MOTIVATION", (150, 240, 170), 18, 0.9)
            else:
                self.score += 40
                self.show_toast("CAFÉ : +40 (déjà au max, courageux)", 1.2)
                self.popup(pk.cx, pk.cy - 18, "+40", (250, 248, 240), 16, 0.8)
            self.audio.play("cafe")
            self.burst(pk.cx, pk.cy, 8, (190, 140, 90), 110.0, 0.5, 3)

    def finish_level(self):
        w = self.world
        rec = record_level(self.save, self.level["code"], self.level_idx,
                           len(self.niveaux), self.cv_count, self.level_time, self.score,
                           campagne=self.campagne_id, codes=codes_de(self.campagne_id),
                           suivant=self.level.get("suivant"))
        self.last_record = rec
        self.last_stats = {"cv": self.cv_count, "cv_total": w.cv_total,
                           "score": self.score, "temps": self.level_time,
                           "par": self.level.get("par", 0), "chutes": self.falls,
                           "burnouts": self.burnouts}
        self._persist()
        self.audio.play("victory")
        if self.player is not None:
            self.confetti(self.player.cx, self.player.y + 10, 30)
            self.ring(self.player.cx, self.player.y + 14, (246, 205, 105), 10)
            self.popup(self.player.cx, self.player.y - 24, "DOSSIER VALIDÉ !", (160, 230, 175), 24, 1.2)
        if not self._a_un_suivant():
            self.state = "WIN"
        else:
            self.state = "OUTRO"

    def spawn_projectile(self, x, y, vx, vy, kind="formulaire"):
        self.projectiles.append(Projectile(x, y, vx, vy, kind))

    # ------------------------------------------------------------------
    # mise à jour du jeu
    # ------------------------------------------------------------------
    def update(self, dt, inp=None):
        self.time += dt
        if inp is None and self.state == "PLAY":
            inp = self.build_input()
        elif inp is None:
            inp = InputState()
            # resynchroniser les impulsions pour éviter les déclenchements
            # parasites au retour en jeu
            self._sync_prev_input()
        if self.select_msg_timer > 0:
            self.select_msg_timer -= dt
        if self.state in ("TITLE", "SELECT", "SETTINGS", "CONTROLS", "WIN"):
            self._update_menu_particles(dt)
            return
        if self.state != "PLAY" or self.world is None or self.player is None:
            self._update_particles(dt)
            self._update_particles(dt, menu=True)
            return
        # --- PLAY ---
        if self.hitstop > 0:
            self.hitstop -= dt
            return
        self.hurt_flash = max(0.0, self.hurt_flash - dt * 1.6)
        self.burnout_flash = max(0.0, self.burnout_flash - dt * 1.1)
        if self.banner_timer > 0:
            self.banner_timer -= dt
            if self.banner_timer <= 0:
                self.banner = None
        if self.toast_timer > 0:
            self.toast_timer -= dt
        if self.dialogue is not None:
            self.update_dialogue(dt, inp)
            self._update_particles(dt)
            self._music(dt, active=False)
            return

        self.level_time += dt
        if self.combo_timer > 0:
            self.combo_timer -= dt
            if self.combo_timer <= 0:
                self.combo = 0
        p = self.player
        w = self.world

        # Dash verrouillé : le dire au lieu de ne rien faire (Maj semble morte)
        if inp.dash_pressed and not p.abilities.get("dash"):
            if any("dash" in (lv.get("capacites") or []) for lv in self.niveaux):
                self.toast = "Dash : débloqué au niveau 3-1 (acte III)."
            else:
                self.toast = "Dash : non débloqué dans cette campagne."
            self.toast_timer = 2.2
            self.audio.play("blip")

        # plateformes mobiles + transport du joueur
        standing_mover = p.ground_platform
        for m in self.movers:
            m.update(dt)
        if standing_mover is not None:
            p.x += standing_mover.delta_x
            p.y += standing_mover.delta_y
        p.ground_platform = None

        # tuiles friables : restauration
        for pos in list(w.crumble_restore.keys()):
            w.crumble_restore[pos] -= dt
            if w.crumble_restore[pos] <= 0:
                w.crumble_broken.discard(pos)
                del w.crumble_restore[pos]
                w.crumble_shake.discard(pos)

        # joueur (prev_bottom : bas avant le déplacement, pour tester le
        # franchissement du haut d'une plateforme mobile ci-dessous)
        was_ground = p.on_ground
        prev_bottom = p.bottom
        events = p.update(w, inp, dt)
        # plateforme mobile : surface solide d'un seul côté. move_entity()
        # ne connaît que les tuiles, donc sans ce test le joueur traverse
        # la plateforme au-dessus d'une fosse et tombe dans le vide.
        # On traverse en sautant dessous (vy < 0), on atterrit dessus
        # en retombant (même tolérance de 2 px que les tuiles "=").
        if p.vy >= 0:
            for m in self.movers:
                if (p.x < m.x + m.w and p.x + p.w > m.x
                        and prev_bottom <= m.y + 2 and p.bottom >= m.y):
                    if not was_ground and not p.on_ground:
                        p.fall_speed_at_land = p.vy
                        p.squash = -min(0.34, p.vy / 2200.0)
                        events.append("land")
                    p.y = m.y - p.h
                    p.vy = 0.0
                    p.on_ground = True
                    p.ground_platform = m
                    break
        for ev in events:
            if ev == "jump":
                self.audio.play("jump")
                self.burst(p.cx, p.bottom, 5, (205, 195, 175), 75.0, 0.3, 2)
            elif ev == "dash":
                self.audio.play("dash")
                self.burst(p.cx, p.y + p.h / 2, 7, (140, 210, 255), 180.0, 0.3, 3, shape="spark")
            elif ev == "land":
                if p.fall_speed_at_land > 300:
                    self.audio.play("land", vol=min(1.0, p.fall_speed_at_land / 900.0))
                    self.burst(p.cx, p.bottom, 8, (205, 195, 175), 130.0, 0.32, 2)
                if p.fall_speed_at_land > 620:
                    self.add_shake(2.5)
        if p.dash_timer > 0:
            if not self.ghosts or abs(p.x - self.ghosts[-1]["x"]) > 26:
                self.ghosts.append({
                    "x": p.x, "y": p.y, "w": p.w, "h": p.h, "dir": p.dir,
                    "crouching": p.crouching, "anim": p.anim, "on_ground": p.on_ground,
                    "vx": p.vx, "squash": p.squash, "life": 0.28, "max_life": 0.28})
                if len(self.ghosts) > 26:
                    self.ghosts.pop(0)
            self.particles.append({"x": p.cx, "y": p.y + p.h / 2, "vx": -p.dash_dir * 40,
                                   "vy": 0, "life": 0.25, "max_life": 0.25,
                                   "color": (140, 210, 255), "size": 7, "grav": 0.0,
                                   "shape": "circle", "rot": 0.0, "vr": 0.0})
        elif p.on_ground and abs(p.vx) > 190 and self.rng.random() < dt * 9:
            self.burst(p.cx - p.dir * 8, p.bottom - 1, 1, (205, 195, 175), 35.0, 0.3, 2)
        # tuile friable sous les pieds
        if p.ground_crumble is not None and p.on_ground:
            seuil = 0.75 if self.save["settings"].get("assist") else 0.45
            pos = p.ground_crumble
            self.crumble_timers[pos] = self.crumble_timers.get(pos, 0.0) + dt
            w.crumble_shake.add(pos)
            if self.crumble_timers[pos] >= seuil:
                w.crumble_broken.add(pos)
                w.crumble_restore[pos] = 1.8
                w.crumble_shake.discard(pos)
                del self.crumble_timers[pos]
                self.audio.play("stomp")
        else:
            self.crumble_timers.clear()
            w.crumble_shake.clear()

        # ressorts
        for sp in w.springs:
            if sp.get("anim", 0) > 0:
                sp["anim"] -= dt
            if overlaps(p.x, p.y, p.w, p.h, sp["x"], sp["y"], sp["w"], sp["h"]) and p.vy >= 0:
                p.vy = -980.0
                p.on_ground = False
                sp["anim"] = 0.25
                self.audio.play("spring")
                self.burst(p.cx, sp["y"], 6, (232, 110, 96), 120.0, 0.35, 2)
                self.popup(p.cx, sp["y"] - 16, "BOING !", (255, 170, 130), 16, 0.6)

        # chutes dans le vide
        if p.y > w.pixel_h + 60:
            self.falls += 1
            self.hurt_player(pit=True, sound="fall")

        # ramassables : léger magnétisme (la dopamine vient à toi)
        for pk in self.pickups:
            if pk.taken:
                continue
            dx = p.cx - pk.cx
            dy = (p.y + p.h / 2) - pk.cy
            dist = math.hypot(dx, dy)
            if 4 < dist < 80:
                pk.cx += dx / dist * 330.0 * dt
                pk.cy += dy / dist * 330.0 * dt
            if pk.rect().colliderect(p.rect):
                self.collect(pk)

        # checkpoints
        for c in w.checkpoints:
            if c.get("stamp_anim", 0) > 0:
                c["stamp_anim"] -= dt
            if overlaps(p.x, p.y, p.w, p.h, c["x"], c["y"], c["w"], c["h"]):
                if not c["active"]:
                    c["active"] = True
                    c["stamp_anim"] = 0.3
                    self.audio.play("checkpoint")
                    self.show_toast("TAMPONNÉ : checkpoint", 1.2)
                    self.burst(c["x"] + c["w"] / 2, c["y"] + 16, 10, (140, 230, 170), 130.0, 0.5, 3)
                    self.ring(c["x"] + c["w"] / 2, c["y"] + 22, (140, 230, 170), 8)
                    self.popup(c["x"] + c["w"] / 2, c["y"] - 8, "TAMPONNÉ !", (150, 240, 170), 20, 1.0)
                    if self.save["settings"].get("assist") and p.motivation < self.max_motivation:
                        p.motivation += 1
                resp_x = c["x"] + c["w"] / 2 - p.w / 2
                if resp_x >= self.respawn_x - 4:
                    self.respawn_x = resp_x
                    self.respawn_y = c["y"] + c["h"] - p.h

        # pièges (dents de déchiqueteuse)
        if p.invuln <= 0:
            tx0 = int(p.x // TILE); tx1 = int((p.x + p.w - 1) // TILE)
            ty0 = int(p.y // TILE); ty1 = int((p.y + p.h - 1) // TILE)
            for ty in range(ty0, ty1 + 1):
                for tx in range(tx0, tx1 + 1):
                    if w.tile(tx, ty) == "^":
                        self.hurt_player((tx + 0.5) * TILE, sound="refus")
                        p.vy = -450.0
                        break

        # panneaux
        self.near_sign = None
        for s in w.signs:
            if overlaps(p.x - 6, p.y, p.w + 12, p.h, s["x"] - 6, s["y"], s["w"] + 12, s["h"]):
                self.near_sign = s
                break
        if self.near_sign is not None and inp.interact_pressed:
            self.start_dialogue(self.near_sign["speaker"], self.near_sign["lines"])

        self._update_enemies(dt, inp)
        self._update_projectiles(dt)

        # sortie
        if overlaps(p.x, p.y, p.w, p.h, w.exit_x, w.exit_y, w.exit_w, w.exit_h):
            if w.exit_locked:
                if self.toast_timer <= 0:
                    self.show_toast("VERROUILLÉ : bats-toi d'abord.", 1.2)
                    self.audio.play("blip")
            else:
                self.finish_level()
                return

        # caméra
        target = p.cx - VIEW_W / 2
        target = max(0.0, min(w.pixel_w - VIEW_W, target))
        self.cam_x += (target - self.cam_x) * min(1.0, 1 - math.exp(-7.0 * dt))
        if self.shake > 0:
            self.shake = max(0.0, self.shake - dt * 22.0)
        self._update_particles(dt)
        self._music(dt, active=True)

    def _music(self, dt, active):
        if not self.save["settings"].get("music", True):
            return
        if not self.level:
            idx = 0
        else:
            cle = self.level["theme"]
            theme = THEMES.get(cle, {})
            if "musique" in theme:
                idx = theme["musique"]
            elif cle in THEME_ORDER:
                idx = THEME_ORDER.index(cle)
            else:  # thème de fork sans gamme déclarée : dérivée stable du nom
                idx = sum(ord(c) for c in cle) % 5
        intensite = 1.0
        if self.boss is not None and not self.boss.dead:
            intensite = 1.3
        elif self.combo >= 5:
            intensite = 1.15
        if self.player is not None and self.player.motivation <= 2 and intensite < 1.3:
            intensite = 0.8
        self.audio.update_music(dt, active, idx, intensity=intensite)

    def _update_enemies(self, dt, inp):
        p = self.player
        w = self.world
        ctx = types.SimpleNamespace(world=w, player=p, dt=dt, audio=self.audio,
                                    rng=self.rng, spawn_projectile=self.spawn_projectile)
        for e in list(self.enemies):
            if e.dead:
                continue
            events = e.update(ctx) or []
            for ev in events:
                if ev == "phase1":
                    loc, lignes = DIALOGUES["boss_phase2"]
                    self.show_banner(loc, lignes, 3.2)
                    self.audio.play("alarm")
                    self.ring(e.cx, e.cy, (255, 120, 90), 14)
                    self.add_shake(6.0)
                elif ev == "phase0":
                    loc, lignes = DIALOGUES["boss_phase3"]
                    self.show_banner(loc, lignes, 3.2)
                    self.audio.play("alarm")
                    self.ring(e.cx, e.cy, (255, 90, 70), 18)
                    self.add_shake(8.0)
                elif ev == "summon_done":
                    drones = sum(1 for x in self.enemies
                                 if x.kind in ("drone", "chasseur", "scan") and not x.dead)
                    if drones < 2 and self.boss is not None:
                        from entities import Drone
                        spec = {"tx": (self.boss.cx + (180 if self.rng.random() < .5 else -180)) / TILE,
                                "ty": (self.boss.y + 30) / TILE}
                        d = Drone(spec)
                        self.enemies.append(d)
                        self.burst(d.cx, d.cy, 10, (120, 205, 220), 150.0, 0.4, 3)
                        self.audio.play("alarm", vol=0.6)
                        self.ring(d.cx, d.cy, (120, 205, 220), 8)
                        if self.boss.mode == "summon":
                            self.boss.mode = "walk"
                elif ev == "boss_jump":
                    self.audio.play("jump")
            if e.dead or not overlaps(p.x, p.y, p.w, p.h, e.x, e.y, e.w, e.h):
                continue
            # contact
            stomp = p.vy > 40 and (p.bottom - e.y) < (30 if e.kind == "boss" else 20)
            dash_hit = p.dash_timer > 0
            if (stomp or dash_hit) and e.react_hit(p, dash_hit) == "blocked":
                # bouclier (assistante) : rebond sec, aucun dégât de part et d'autre
                self.audio.play("shield")
                self.add_shake(2.0)
                p.vy = -380.0
                p.vx = e.dir * 240.0
                p.invuln = max(p.invuln, 0.5)
                self.burst(e.cx + e.dir * 18, e.cy, 7, (200, 210, 225), 140.0, 0.35, 2, shape="spark")
                self.popup(e.cx + e.dir * 18, e.y - 14, "BLOQUÉ !", (190, 220, 255), 17, 0.7)
                continue
            if stomp or dash_hit:
                died = e.hurt(1)
                self.audio.play("boss_hit" if e.kind == "boss" else "stomp")
                self.burst(e.cx, e.cy, 10, (255, 210, 120), 180.0, 0.45, 3)
                self.add_shake(3.0 if e.kind != "boss" else 6.0)
                p.vy = -540.0 if (inp is not None and inp.jump_held) else -400.0
                if dash_hit and not stomp:
                    p.vy = -260.0
                self.combo += 1
                self.combo_timer = 2.0
                gain = 150 if e.kind == "boss" else 100
                self.score += gain
                if died:
                    self.audio.play("kill", vol=0.8)
                    self.popup(e.cx, e.y - 12, "+%d" % gain, (255, 220, 130), 19, 0.8)
                    self.ring(e.cx, e.cy, (255, 210, 120), 9)
                    self.hitstop = 0.05
                elif e.kind == "boss":
                    self.popup(e.cx, e.y - 14, "CRAC !", (255, 170, 100), 18, 0.7)
                    self.hitstop = 0.035
                if died and e.kind == "boss" and not self.boss_done:
                    self.boss_done = True
                    self.world.unlock_exit()
                    self.audio.play("boss_die")
                    self.hitstop = 0.12
                    self.burst(e.cx, e.cy, 34, (120, 205, 220), 280.0, 0.9, 4)
                    self.confetti(e.cx, e.cy, 26)
                    self.ring(e.cx, e.cy, (120, 205, 220), 16)
                    self.popup(e.cx, e.y - 24, "DÉMONTÉ !", (160, 230, 245), 24, 1.2)
                    cle_boss = self.level.get("boss_defaite")
                    if cle_boss and cle_boss in DIALOGUES:
                        loc, lignes = DIALOGUES[cle_boss]
                    elif not self._a_un_suivant():
                        cle_v = CAMPAGNES[self.campagne_id].get("victoire")
                        loc, lignes = DIALOGUES.get(cle_v, ("Boss vaincu", ["Dossier tamponné. On avance."]))
                    else:
                        loc, lignes = ("Boss vaincu", ["Dossier tamponné. On avance."])
                    self.show_banner(loc, lignes, 3.6)
            else:
                self.hurt_player(e.cx)

    def _update_projectiles(self, dt):
        p = self.player
        w = self.world
        for pr in list(self.projectiles):
            pr.update(dt)
            tx, ty = int(pr.x // TILE), int(pr.y // TILE)
            if pr.life <= 0 or w.is_solid(tx, ty):
                self.burst(pr.x, pr.y, 4, (200, 200, 210), 90.0, 0.3, 2)
                self.projectiles.remove(pr)
                continue
            if overlaps(pr.x - pr.r, pr.y - pr.r, pr.r * 2, pr.r * 2, p.x, p.y, p.w, p.h):
                if p.dash_timer > 0:
                    self.score += 25
                    self.audio.play("stomp")
                    self.burst(pr.x, pr.y, 8, (160, 220, 255), 150.0, 0.35, 3, shape="spark")
                    self.popup(pr.x, pr.y - 14, "+25", (170, 220, 255), 15, 0.6)
                else:
                    self.hurt_player(pr.x - 20)
                self.projectiles.remove(pr)

    def _update_particles(self, dt, menu=False):
        lst = self.menu_particles if menu else self.particles
        for pt in list(lst):
            pt["life"] -= dt
            if pt["life"] <= 0:
                lst.remove(pt)
                continue
            pt["vy"] += pt.get("grav", 0.0) * dt
            pt["x"] += pt["vx"] * dt
            pt["y"] += pt["vy"] * dt
            if "rot" in pt:
                pt["rot"] += pt.get("vr", 0.0) * dt
        if not menu:
            for gh in list(self.ghosts):
                gh["life"] -= dt
                if gh["life"] <= 0:
                    self.ghosts.remove(gh)
            for pp in list(self.popups):
                pp["life"] -= dt
                if pp["life"] <= 0:
                    self.popups.remove(pp)
                else:
                    pp["y"] += pp.get("vy", -58.0) * dt

    def _update_menu_particles(self, dt):
        if self.rng.random() < dt * 6:
            self.menu_particles.append({
                "x": self.rng.uniform(0, VIEW_W), "y": -20,
                "vx": self.rng.uniform(-18, 18), "vy": self.rng.uniform(24, 60),
                "life": 5.0, "max_life": 5.0, "color": (238, 232, 212),
                "size": 4, "grav": 0.0})
        self._update_particles(dt, menu=True)

    # ------------------------------------------------------------------
    # rendu
    # ------------------------------------------------------------------
    def draw(self):
        s = self.screen
        self.buttons = []
        if self.state == "TITLE":
            self._draw_title()
        elif self.state == "SELECT":
            self._draw_title_bg()
            self._draw_select()
        elif self.state == "SETTINGS":
            self._draw_title_bg()
            self._draw_settings()
        elif self.state == "CONTROLS":
            self._draw_title_bg()
            self._draw_controls()
        elif self.state == "INTRO":
            self._draw_world()
            self._draw_intro()
        elif self.state == "PLAY":
            self._draw_world()
            if self.hurt_flash > 0:
                draw_edge_glow(s, (205, 35, 28), self.hurt_flash * 0.95)
            if self.burnout_flash > 0:
                draw_edge_glow(s, (130, 130, 140), self.burnout_flash * 0.85)
            if self.player is not None and self.player.motivation <= 2:
                pulse = 0.4 + 0.25 * math.sin(self.time * 5.0)
                draw_edge_glow(s, (10, 8, 16), pulse)
            draw_hud(s, self)
            if self.banner is not None:
                self._draw_banner()
            if self.toast_timer > 0 and self.toast:
                draw_text(s, self.toast, VIEW_W // 2, 96, 18, (250, 220, 140), True, "center")
            if self.dialogue is not None:
                d = self.dialogue
                draw_dialogue(s, d["speaker"], d["lines"], d["idx"], int(d["chars"]), self.time)
            if self.audio.muted:
                draw_text(s, "MUET (M)", VIEW_W - 12, VIEW_H - 24, 13, (180, 176, 190), True, "right")
        elif self.state == "PAUSE":
            self._draw_world()
            s2 = pygame.Surface((VIEW_W, VIEW_H), pygame.SRCALPHA)
            s2.fill((16, 14, 24, 170))
            s.blit(s2, (0, 0))
            self._draw_menu_panel("PAUSE — dossier mis en attente", self.menu_items())
        elif self.state == "OUTRO":
            self._draw_world()
            self._draw_outro()
        elif self.state == "WIN":
            self._draw_title_bg()
            self._draw_win()
        self._draw_menu_particles()

    def _draw_menu_particles(self):
        for pt in self.menu_particles:
            pygame.draw.rect(self.screen, pt["color"], (int(pt["x"]), int(pt["y"]), 9, 12))
            pygame.draw.line(self.screen, (150, 140, 120), (int(pt["x"]) + 2, int(pt["y"]) + 5), (int(pt["x"]) + 7, int(pt["y"]) + 5), 1)

    def _draw_title_bg(self):
        s = self.screen
        w = self.title_world
        cam = (self.time * 26) % max(1, w.pixel_w - VIEW_W)
        draw_background(s, w, cam, self.time)
        draw_tiles(s, w, cam, self.time)
        voile = pygame.Surface((VIEW_W, VIEW_H), pygame.SRCALPHA)
        voile.fill((18, 16, 28, 120))
        s.blit(voile, (0, 0))

    def _draw_title(self):
        self._draw_title_bg()
        s = self.screen
        draw_text(s, "ON VOUS", VIEW_W // 2, 44, 62, (250, 248, 240), True, "center")
        draw_text(s, "RAPPELLE", VIEW_W // 2, 112, 62, (226, 169, 58), True, "center")
        draw_text(s, "plateformer de la galère — CV, guichets et IA recruteuse", VIEW_W // 2, 186, 17, (220, 216, 230), False, "center")
        if len(CAMPAGNES) > 1:
            meta = CAMPAGNES[self.campagne_id]
            draw_text(s, "Campagne : %s" % meta["titre"], VIEW_W // 2, 208, 14,
                      (190, 196, 210), True, "center")
        rects = self._menu_rects(self.menu_items(), top=230)
        for i, (label, action) in enumerate(self.menu_items()):
            r = rects[i]
            draw_button(s, r, label, selected=(i == self.menu_index))
            self.buttons.append((pygame.Rect(r), action))
        draw_text(s, "Flèches/ZQSD bouger · Espace sauter · E lire · Maj dash · Échap pause · M son",
                  VIEW_W // 2, VIEW_H - 34, 15, (200, 196, 212), True, "center")
        draw_text(s, "« L'entreprise est une famille. » — Le patron, en visioconf", VIEW_W // 2, VIEW_H - 60, 14, (240, 180, 170), False, "center")

    def _menu_rects(self, items, top=200):
        rects = []
        y = top
        for _ in items:
            rects.append((VIEW_W // 2 - 210, y, 420, 44))
            y += 56
        return rects

    def _draw_menu_panel(self, title, items):
        s = self.screen
        x, y, w = VIEW_W // 2 - 280, 130, 560
        h = 90 + len(items) * 52
        draw_panel(s, x, y, w, h)
        draw_text(s, title, VIEW_W // 2, y + 22, 26, (250, 248, 240), True, "center")
        for i, (label, action) in enumerate(items):
            r = (VIEW_W // 2 - 200, y + 78 + i * 52, 400, 42)
            draw_button(s, r, label, selected=(i == self.menu_index))
            self.buttons.append((pygame.Rect(r), action))

    def _cv_total_campagne(self):
        """Nombre de ramassables rares (CV-or) de la campagne, calculé une fois."""
        cache = getattr(self, "_cv_totaux", None)
        if cache is None:
            self._cv_totaux = cache = {}
        if self.campagne_id not in cache:
            cache[self.campagne_id] = sum(build_level(lv).cv_total
                                          for lv in self.niveaux)
        return cache[self.campagne_id]

    def _draw_select(self):
        s = self.screen
        meta = CAMPAGNES[self.campagne_id]
        draw_text(s, "SÉLECTION DES DOSSIERS", VIEW_W // 2, 26, 34, (250, 248, 240), True, "center")
        entree = campagne_de(self.save, self.campagne_id, codes_de(self.campagne_id))
        premier = self.niveaux[0] if self.niveaux else None
        or_nom = THEMES.get(premier["theme"], {}).get("or_nom", "CV") if premier else "CV"
        draw_text(s, "%s · %d niveaux · %d/%d %s" % (
            meta["titre"], len(self.niveaux),
            sum(f.get("cv", 0) for f in entree["finis"].values()),
            self._cv_total_campagne(), or_nom),
                  VIEW_W // 2, 68, 16, (210, 206, 220), True, "center")
        if len(CAMPAGNES) > 1:
            for rect, delta, etiquette in (((52, 96, 210, 30), -1, "◀ campagne"),
                                           ((VIEW_W - 262, 96, 210, 30), 1, "campagne ▶")):
                draw_button(s, rect, etiquette, selected=False)
                self.buttons.append((pygame.Rect(rect), ("campagne", delta)))
            draw_text(s, "Tab : changer de campagne", VIEW_W // 2, 102, 13, (190, 196, 210), True, "center")
        cols, cw = 4, 216
        lignes = max(1, (len(self.niveaux) + cols - 1) // cols)
        x0 = (VIEW_W - cols * cw - (cols - 1) * 12) // 2
        y0 = 136 if len(CAMPAGNES) > 1 else 104
        chh = 74
        if y0 + lignes * (chh + 12) - 12 > VIEW_H - 14:
            chh = max(50, (VIEW_H - 14 - y0) // lignes - 12)
        codes = codes_de(self.campagne_id)
        for i, lv in enumerate(self.niveaux):
            cx = x0 + (i % cols) * (cw + 12)
            cy = y0 + (i // cols) * (chh + 12)
            locked = not est_debloque(self.save, self.campagne_id, lv["code"], i, codes)
            sel = i == self.select_index
            rect = pygame.Rect(cx, cy, cw, chh)
            col = (52, 50, 68) if not sel else (210, 176, 92)
            if locked:
                col = (38, 36, 48)
            pygame.draw.rect(s, col, rect)
            pygame.draw.rect(s, (250, 248, 240) if sel else (226, 169, 58), rect, 3 if sel else 2)
            fin = entree["finis"].get(lv["code"])
            if locked:
                draw_text(s, "🔒 %s" % lv["code"], cx + 12, cy + 8, 17, (150, 146, 160), True)
                draw_text(s, "Dossier refusé", cx + 12, cy + 34, 14, (130, 126, 140), True)
            else:
                titre = "%s  %s" % (lv["code"], lv["titre"])
                taille = 16
                while taille > 12 and text_width(titre, taille, True) > cw - 24:
                    taille -= 1
                if text_width(titre, taille, True) > cw - 24:
                    while len(titre) > 6 and text_width(titre + "…", taille, True) > cw - 24:
                        titre = titre[:-1]
                    titre += "…"
                draw_text(s, titre, cx + 12, cy + 8, taille, NOIR if sel else (250, 248, 240), True)
                or_nom = THEMES.get(lv["theme"], {}).get("or_nom", "CV")
                sous = "%s-or : %s · meilleur : %s" % (
                    or_nom,
                    (str(fin["cv"]) if fin else "—"),
                    (fmt_time(fin["temps"]) if fin else "—"))
                draw_text(s, sous, cx + 12, cy + 34, 13, NOIR if sel else (196, 192, 208), False)
                if fin:
                    draw_text(s, "✓", cx + cw - 26, cy + 8, 20, (140, 240, 170) if not sel else NOIR, True)
            self.buttons.append((rect, ("level", i)))
        if self.select_msg_timer > 0:
            draw_text(s, self.select_msg, VIEW_W // 2, VIEW_H - 58, 17, (240, 150, 140), True, "center")
        draw_text(s, "Flèches pour naviguer · Entrée pour ouvrir · Échap retour", VIEW_W // 2, VIEW_H - 32, 15, (210, 206, 220), True, "center")

    def _draw_settings(self):
        s = self.screen
        x, y, w, h = VIEW_W // 2 - 320, 72, 640, 438
        draw_panel(s, x, y, w, h)
        draw_text(s, "RÉGLAGES DU DOSSIER", VIEW_W // 2, y + 18, 28, (250, 248, 240), True, "center")
        st = self.save["settings"]
        lignes = [
            ("Volume : %d %%" % int(st.get("volume", 0.8) * 100), ""),
            ("Musique : %s" % ("ON" if st.get("music", True) else "OFF"), "◀ ▶ / Entrée"),
            ("Mode assisté : %s" % ("ON" if st.get("assist") else "OFF"), "◀ ▶ / Entrée"),
            ("Tremblement d'écran : %s" % ("ON" if st.get("shake", True) else "OFF"), "◀ ▶ / Entrée"),
            ("Commandes et combat", "Entrée"),
            ("Retour au menu", ""),
        ]
        for i, (label, hint) in enumerate(lignes):
            ry = y + 62 + i * 46
            sel = i == self.settings_index
            r = (x + 40, ry, w - 80, 40)
            draw_button(s, r, label, selected=sel, size=17)
            if hint:
                draw_text(s, hint, x + w - 56, ry + 12, 13, (170, 166, 180), True, "right")
            if i < 4:
                for dx, action in ((-1, -1), (1, 1)):
                    brect = pygame.Rect(x + 40 + (w - 80 if dx > 0 else 0) - (46 if dx > 0 else -6), ry + 6, 42, 28)
                    self.buttons.append((brect, ("setting", i, action)))
            elif i == 4:
                self.buttons.append((pygame.Rect(r), "controls"))
            else:
                self.buttons.append((pygame.Rect(r), "title"))
        note = ("Mode assisté (stage payé) : +1 Motivation, plateformes friables "
                "plus lentes, soin aux checkpoints.")
        ny = y + 344
        for ln in wrap(note, 13, w - 100):
            draw_text(s, ln, VIEW_W // 2, ny, 13, (180, 176, 194), False, "center")
            ny += 17
        draw_text(s, "Haut/Bas + gauche/droite · Échap retour", VIEW_W // 2, y + h - 24, 14, (190, 186, 200), True, "center")

    def _draw_controls(self):
        """Aide-mémoire : touches, manette et règles de combat."""
        s = self.screen
        x, y, w, h = VIEW_W // 2 - 390, 44, 780, 452
        draw_panel(s, x, y, w, h)
        draw_text(s, "COMMANDES", VIEW_W // 2, y + 16, 30, (250, 248, 240), True, "center")
        declare = any("dash" in (lv.get("capacites") or []) for lv in self.niveaux)
        if self.save["abilities"].get("dash"):
            etat_dash = "débloqué"
        elif declare:
            etat_dash = "verrouillé (niveau 3-1)"
        else:
            etat_dash = "absent de cette campagne"
        draw_text(s, "Clavier · manette · Dash : %s · Échap : retour" % etat_dash,
                  VIEW_W // 2, y + 50, 14, (200, 196, 212), True, "center")
        colonnes = (
            ("CLAVIER", x + 36, [
                ("Déplacer", "Flèches, ZQSD ou WASD"),
                ("Sauter", "Espace, Z, W ou haut"),
                ("Glisser", "Bas ou S"),
                ("Dash", "Maj, X, K ou L (acte III)"),
                ("Lire un panneau", "E, F ou Entrée"),
                ("Pause", "Échap ou P"),
                ("Son", "M (couper / réactiver)"),
                ("Plein écran", "F11 ou Alt+Entrée"),
            ]),
            ("MANETTE", x + 408, [
                ("Déplacer", "Stick gauche"),
                ("Sauter", "A"),
                ("Glisser", "Stick vers le bas"),
                ("Dash", "B (acte III)"),
                ("Lire un panneau", "Y"),
                ("Pause", "Start (en jeu)"),
                ("Son", "clavier uniquement"),
            ]),
        )
        for titre, cx, lignes in colonnes:
            draw_text(s, titre, cx, y + 78, 16, (226, 169, 58), True)
            for i, (quoi, comment) in enumerate(lignes):
                yy = y + 104 + i * 24
                draw_text(s, quoi, cx, yy, 14, (235, 232, 244), True)
                draw_text(s, comment, cx + 142, yy, 14, (200, 198, 212), False)
        pygame.draw.line(s, (120, 116, 140), (x + 36, y + 292), (x + w - 36, y + 292), 1)
        draw_text(s, "COMBAT", x + 36, y + 302, 16, (226, 169, 58), True)
        conseils = [
            "Sauter sur un ennemi ou le traverser en dash l'élimine.",
            "Le dash détruit les projectiles ; le classeur de l'assistante bloque de face.",
            "Fuir reste possible : aucun ennemi n'est obligatoire.",
        ]
        yy = y + 326
        for txt in conseils:
            draw_text(s, txt, x + 36, yy, 14, (225, 222, 235), False)
            yy += 20
        draw_button(s, (x + w // 2 - 120, y + h - 58, 240, 42), "Retour", selected=True)
        self.buttons.append((pygame.Rect(x + w // 2 - 120, y + h - 58, 240, 42), "controls_back"))

    def _draw_ghosts(self, s, cam):
        """Silhouettes fantômes laissées derrière le joueur pendant un dash."""
        for gh in self.ghosts:
            clone = types.SimpleNamespace(
                x=16, y=10, w=gh["w"], h=gh["h"],
                dir=gh["dir"], crouching=gh["crouching"], anim=gh["anim"],
                on_ground=gh["on_ground"], vx=gh["vx"], squash=gh["squash"],
                invuln=0.0, dash_timer=0.0)
            tmp = pygame.Surface((54, 58), pygame.SRCALPHA)
            draw_player(tmp, clone, 0, self.time, dashing=False)
            tmp.set_alpha(max(0, int(140 * gh["life"] / gh["max_life"])))
            s.blit(tmp, (int(gh["x"] - cam - 16), int(gh["y"] - 10)))

    def _draw_world(self):
        # Rendu du monde dans une surface tampon, puis zoom x1,3 centré
        # joueur vers l'écran : le personnage passe de 34 à ~44 px.
        s = self._world_surface
        w = self.world
        if w is None:
            s.fill((30, 28, 40))
            self.screen.blit(s, (0, 0))
            return
        cam = self.cam_x
        if self.shake > 0:
            cam += self.rng.uniform(-self.shake, self.shake)
        draw_background(s, w, cam, self.time)
        draw_exit(s, w, cam, self.time)
        draw_checkpoints_signs(w.springs, w.checkpoints, w.signs, s, w, cam, self.time,
                               near_sign=self.near_sign)
        draw_tiles(s, w, cam, self.time)
        if self.player is not None:
            draw_shadow(s, w, cam, self.player.cx, self.player.bottom, self.player.w + 18)
        for e in self.enemies:
            if not e.dead:
                draw_shadow(s, w, cam, e.cx, e.bottom, e.w + 12)
        draw_movers(s, self.movers, cam)
        draw_pickups(s, self.pickups, cam, self.time)
        for e in self.enemies:
            draw_enemy(s, e, cam, self.time)
        for pr in self.projectiles:
            draw_projectile(s, pr, cam)
        self._draw_ghosts(s, cam)
        if self.player is not None:
            draw_player(s, self.player, cam, self.time, dashing=self.player.dash_timer > 0)
        draw_particles(s, self.particles, cam)
        draw_popups(s, self.popups, cam, self.time)
        # zoom centré joueur
        if self.player is not None:
            zw, zh = int(VIEW_W / 1.3), int(VIEW_H / 1.3)
            px = self.player.cx - self.cam_x
            py = self.player.y + self.player.h / 2
            sx = max(0, min(VIEW_W - zw, int(px - zw / 2)))
            sy = max(0, min(VIEW_H - zh, int(py - zh / 2)))
            cropped = s.subsurface(pygame.Rect(sx, sy, zw, zh))
            self.screen.blit(pygame.transform.scale(cropped, (VIEW_W, VIEW_H)), (0, 0))
        else:
            self.screen.blit(s, (0, 0))
        draw_edge_glow(self.screen, (8, 6, 12), 0.55)

    def _draw_banner(self):
        s = self.screen
        speaker, lines = self.banner
        w = 680
        x = (VIEW_W - w) // 2
        y = 92
        h = 44 + 22 * max(1, min(2, len(wrap(" ".join(lines), 16, w - 30))))
        box = pygame.Surface((w, h), pygame.SRCALPHA)
        box.fill((24, 22, 34, 232))
        s.blit(box, (x, y))
        pygame.draw.rect(s, (120, 205, 220) if "RECROUTE" in speaker else (226, 169, 58), (x, y, w, h), 2)
        if speaker:
            draw_text(s, speaker, x + 14, y + 8, 14, (160, 230, 245) if "RECROUTE" in speaker else (246, 205, 105), True)
        yy = y + 28
        for ln in wrap(" ".join(lines), 16, w - 28)[:2]:
            draw_text(s, ln, x + 14, yy, 16, (250, 248, 240), False)
            yy += 21

    def _draw_intro(self):
        s = self.screen
        lv = self.level
        voile = pygame.Surface((VIEW_W, VIEW_H), pygame.SRCALPHA)
        voile.fill((16, 14, 24, 140))
        s.blit(voile, (0, 0))
        x, y, w, h = 60, 130, 560, 270
        draw_panel(s, x, y, w, h)
        from levels import ACTES
        libelle = ACTES.get(lv.get("acte")) or CAMPAGNES[self.campagne_id]["titre"]
        draw_text(s, libelle, x + 24, y + 18, 15, (246, 205, 105), True)
        draw_text(s, "%s — %s" % (lv["code"], lv["titre"]), x + 24, y + 44, 30, (250, 248, 240), True)
        speaker, lignes = lv["intro"]
        yy = y + 92
        if speaker:
            draw_text(s, speaker, x + 24, yy, 15, (120, 205, 220), True)
            yy += 22
        for ln in wrap(" ".join(lignes), 17, w - 48):
            draw_text(s, ln, x + 24, yy, 17, (235, 232, 244), False)
            yy += 23
        draw_text(s, "Objectif : %s" % lv.get("objectif", "Guichet suivant"), x + 24, y + h - 74, 16, (160, 230, 175), True)
        or_nom = self.world.theme.get("or_nom", "CV") if self.world else "CV"
        draw_text(s, "Temps indicatif : %s · %s à trouver : %d" % (fmt_time(lv.get("par", 0)), or_nom, self.world.cv_total if self.world else 0),
                  x + 24, y + h - 50, 14, (190, 186, 200), True)
        draw_text(s, "ENTRÉE / ESPACE pour commencer", x + 24, y + h - 28, 14, (246, 205, 105), True)

    def _draw_outro(self):
        s = self.screen
        voile = pygame.Surface((VIEW_W, VIEW_H), pygame.SRCALPHA)
        voile.fill((16, 14, 24, 150))
        s.blit(voile, (0, 0))
        st = self.last_stats
        x, y, w, h = VIEW_W // 2 - 300, 110, 600, 330
        draw_panel(s, x, y, w, h)
        draw_text(s, "DOSSIER VALIDÉ ✓", VIEW_W // 2, y + 22, 30, (160, 230, 175), True, "center")
        draw_text(s, "%s — %s" % (self.level["code"], self.level["titre"]), VIEW_W // 2, y + 60, 18, (250, 248, 240), True, "center")
        or_nom = self.world.theme.get("or_nom", "CV") if self.world else "CV"
        lignes = [
            "%s-or : %d / %d%s" % (or_nom, st.get("cv", 0), st.get("cv_total", 0), "  (NOUVEAU RECORD)" if self.last_record else ""),
            "Temps : %s  (par : %s)" % (fmt_time(st.get("temps", 0)), fmt_time(st.get("par", 0))),
            "Score : %d" % st.get("score", 0),
            "Chutes : %d · Burn-outs : %d" % (st.get("chutes", 0), st.get("burnouts", 0)),
        ]
        yy = y + 104
        for ln in lignes:
            draw_text(s, ln, VIEW_W // 2, yy, 18, (235, 232, 244), True, "center")
            yy += 30
        for ln in wrap(self.level.get("outro", ""), 16, w - 60):
            draw_text(s, ln, VIEW_W // 2, yy + 4, 16, (246, 205, 105), False, "center")
            yy += 22
        draw_button(s, (VIEW_W // 2 - 170, y + h - 58, 340, 42),
                    "Niveau suivant : Entrée" if self._a_un_suivant() else "Voir la fin : Entrée", selected=True)
        self.buttons.append((pygame.Rect(VIEW_W // 2 - 170, y + h - 58, 340, 42), "next"))
        draw_text(s, "Échap : menu principal", VIEW_W // 2, y + h - 20, 13, (170, 166, 180), True, "center")

    def _draw_win(self):
        s = self.screen
        meta = CAMPAGNES[self.campagne_id]
        principal = self.campagne_id == "principal"
        x, y, w, h = VIEW_W // 2 - 340, 86, 680, 380
        draw_panel(s, x, y, w, h)
        draw_text(s, "ON VOUS RAPPELLE." if principal else "FIN DE CAMPAGNE.", VIEW_W // 2, y + 26, 36, (250, 248, 240), True, "center")
        draw_text(s, "(Cette fois, c'était vrai.)" if principal else meta["titre"],
                  VIEW_W // 2, y + 72, 17, (246, 205, 105), True, "center")
        cle_victoire = meta.get("victoire") or "victoire_ia"
        loc, lignes = DIALOGUES.get(cle_victoire, ("Dossier validé", ["Le dossier est validé. Il ne sert à rien, mais il est validé."]))
        yy = y + 112
        for ln in lignes:
            for sub in wrap(ln, 17, w - 70):
                draw_text(s, sub, VIEW_W // 2, yy, 17, (235, 232, 244), False, "center")
                yy += 24
        yy += 12
        draw_text(s, "Parties terminées : %d" % self.save["stats_globales"].get("parties_terminees", 0), VIEW_W // 2, yy, 16, (210, 206, 220), True, "center")
        yy += 26
        draw_text(s, "Motivation restante : intacte, par miracle.", VIEW_W // 2, yy, 16, (160, 230, 175), True, "center")
        draw_button(s, (VIEW_W // 2 - 180, y + h - 62, 360, 44), "Retour au menu", selected=True)
        self.buttons.append((pygame.Rect(VIEW_W // 2 - 180, y + h - 62, 360, 44), "title"))
        draw_text(s, "Merci d'avoir joué. L'IA de l'accueil te salue." if principal
                  else "Campagne terminée. Tab pour changer de campagne.",
                  VIEW_W // 2, yy + 34, 14, (170, 166, 180), False, "center")

    # ------------------------------------------------------------------
    def run(self):
        clock = pygame.time.Clock()
        while not self.quit_requested:
            dt = min(0.033, clock.tick(FPS) / 1000.0)
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    self.quit_requested = True
                    break
                self.handle_event(ev)
            if self.quit_requested:
                break
            self.update(dt)
            self.draw()
            self._present()
