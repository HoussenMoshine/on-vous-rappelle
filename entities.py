# -*- coding: utf-8 -*-
"""Joueur, plateformes mobiles, projectiles, ennemis et boss.

Chaque entité expose x/y/w/h/vx/vy/on_ground : la physique commune est
dans world.move_entity(). Pour ajouter un type d'ennemi : une classe
avec update(ctx) + une entrée dans spawn_enemy().
"""

import math

from config import (COYOTE_TIME, DASH_COOLDOWN, DASH_SPEED, DASH_TIME,
                    GRAVITY, JUMP_BUFFER, JUMP_CUT, JUMP_VEL, MAX_FALL,
                    MAX_MOTIVATION, MOVE_SPEED, PLAYER_H, PLAYER_H_CROUCH,
                    PLAYER_W, SLIDE_SPEED, TILE)
from world import move_entity


class InputState:
    __slots__ = ("left", "right", "down", "jump_held", "jump_pressed",
                 "jump_released", "dash_pressed", "interact_pressed")

    def __init__(self):
        self.left = self.right = self.down = False
        self.jump_held = self.jump_pressed = self.jump_released = False
        self.dash_pressed = self.interact_pressed = False


def _blank(ent):
    ent.vx = ent.vy = 0.0
    ent.on_ground = False
    ent.hit_wall = False
    ent.hit_ceiling = False
    ent.ground_tile = None
    ent.ground_crumble = None
    ent.ground_platform = None
    return ent


# ======================================================================
# Joueur
# ======================================================================

class Player:
    def __init__(self, x, y, abilities=None):
        self.x, self.y = float(x), float(y)
        self.w, self.h = PLAYER_W, PLAYER_H
        _blank(self)
        self.dir = 1
        self.coyote = 0.0
        self.buffer = 0.0
        self.crouching = False
        self.dash_timer = 0.0
        self.dash_cd = 0.0
        self.dash_dir = 1
        self.invuln = 0.0
        self.anim = 0.0
        self.motivation = MAX_MOTIVATION
        self.abilities = abilities or {"slide": False, "dash": False}
        self.was_ground = False
        self.fall_speed_at_land = 0.0
        self.squash = 0.0   # + = étiré (saut), − = écrasé (atterrissage)

    @property
    def rect(self):
        import pygame
        return pygame.Rect(self.x, self.y, self.w, self.h)

    @property
    def cx(self):
        return self.x + self.w / 2.0

    @property
    def bottom(self):
        return self.y + self.h

    def _can_stand(self, world):
        bottom = self.y + self.h
        top = bottom - PLAYER_H
        tx0 = int(self.x // TILE)
        tx1 = int((self.x + self.w - 1) // TILE)
        ty0 = int(top // TILE)
        ty1 = int((self.y + 2) // TILE)
        for ty in range(ty0, ty1 + 1):
            for tx in range(tx0, tx1 + 1):
                if world.is_solid(tx, ty):
                    return False
        return True

    def _set_height(self, world, crouch):
        if crouch == self.crouching:
            return
        bottom = self.y + self.h
        if crouch:
            self.h = PLAYER_H_CROUCH
            self.y = bottom - self.h
            self.crouching = True
            self.squash = -0.18
        elif self._can_stand(world):
            self.h = PLAYER_H
            self.y = bottom - self.h
            self.crouching = False

    def update(self, world, inp, dt):
        events = []
        self.squash -= self.squash * min(1.0, 16.0 * dt)
        self.invuln = max(0.0, self.invuln - dt)
        self.dash_cd = max(0.0, self.dash_cd - dt)
        if inp.jump_pressed:
            self.buffer = JUMP_BUFFER
        else:
            self.buffer = max(0.0, self.buffer - dt)
        if self.on_ground:
            self.coyote = COYOTE_TIME
        else:
            self.coyote = max(0.0, self.coyote - dt)

        want_crouch = bool(inp.down and self.on_ground and not self.dash_timer)
        if inp.down and not self.on_ground:
            # descente rapide (slam mou) en l'air
            self.vy = min(MAX_FALL, self.vy + GRAVITY * 1.6 * dt)
        self._set_height(world, want_crouch)

        move_dir = (1 if inp.right else 0) - (1 if inp.left else 0)
        if move_dir != 0 and not self.dash_timer:
            self.dir = move_dir

        # --- dash ---
        if (inp.dash_pressed and self.abilities.get("dash") and self.dash_cd <= 0
                and self.dash_timer <= 0):
            self.dash_timer = DASH_TIME
            self.dash_cd = DASH_COOLDOWN + DASH_TIME
            self.dash_dir = move_dir if move_dir != 0 else self.dir
            self.vy = 0.0
            self.squash = 0.18
            events.append("dash")

        if self.dash_timer > 0:
            self.dash_timer = max(0.0, self.dash_timer - dt)
            self.vx = self.dash_dir * DASH_SPEED
            self.vy = 0.0
            if self.hit_wall:
                self.dash_timer = 0.0
        else:
            # --- horizontal ---
            if self.crouching:
                speed = SLIDE_SPEED if move_dir == self.dir and move_dir != 0 else 160.0
                target = move_dir * speed
            else:
                target = move_dir * MOVE_SPEED
            accel = 2600.0 if self.on_ground else 1700.0
            if self.vx < target:
                self.vx = min(target, self.vx + accel * dt)
            elif self.vx > target:
                self.vx = max(target, self.vx - accel * dt)
            # --- gravité ---
            self.vy = min(MAX_FALL, self.vy + GRAVITY * dt)
            # --- saut ---
            if self.buffer > 0 and (self.on_ground or self.coyote > 0):
                self.vy = -JUMP_VEL
                self.buffer = 0.0
                self.coyote = 0.0
                self.squash = 0.24
                self.on_ground = False
                self._set_height(world, False)
                events.append("jump")
            elif inp.jump_released and self.vy < 0:
                self.vy *= JUMP_CUT
                events.append("jump_cut")

        was_ground = self.on_ground
        fall_before = self.vy
        move_entity(world, self, dt)
        if self.on_ground and not was_ground:
            self.fall_speed_at_land = fall_before
            self.squash = -min(0.34, fall_before / 2200.0)
            events.append("land")
            self.coyote = COYOTE_TIME
        if self.hit_wall and self.dash_timer > 0:
            self.dash_timer = 0.0
        self.anim += dt * (0.4 + abs(self.vx) / 220.0)
        return events


# ======================================================================
# Plateformes mobiles, ramassables, projectiles
# ======================================================================

class MovingPlatform:
    def __init__(self, spec, phase=0.0):
        self.x = spec["tx"] * TILE
        self.y = spec["ty"] * TILE
        self.w = spec["w"] * TILE
        self.h = 12
        self.start_x, self.start_y = self.x, self.y
        dx = spec.get("dx", 0.0) * TILE
        dy = spec.get("dy", 0.0) * TILE
        self.total = math.hypot(dx, dy) or 1.0
        self.ux, self.uy = dx / self.total, dy / self.total
        self.speed = max(10.0, spec.get("speed", 2.0) * TILE)
        self.phase = phase
        self.dist = 0.0
        self.delta_x = 0.0
        self.delta_y = 0.0

    def update(self, dt):
        old_x, old_y = self.x, self.y
        cycle = 2.0 * self.total
        s = (self.phase * self.total + self.dist) % cycle
        along = s if s <= self.total else cycle - s
        self.x = self.start_x + self.ux * along
        self.y = self.start_y + self.uy * along
        self.dist += self.speed * dt
        self.delta_x = self.x - old_x
        self.delta_y = self.y - old_y


class Pickup:
    def __init__(self, spec, idx):
        self.kind = spec["kind"]
        self.cx = spec["x"]
        self.cy = spec["y"]
        self.r = 11 if self.kind == "coin" else 15
        self.taken = False
        self.phase = idx * 0.7

    def rect(self, pad=2):
        import pygame
        return pygame.Rect(self.cx - self.r - pad, self.cy - self.r - pad,
                           (self.r + pad) * 2, (self.r + pad) * 2)


class Projectile:
    def __init__(self, x, y, vx, vy, kind="formulaire"):
        self.x, self.y = float(x), float(y)
        self.vx, self.vy = float(vx), float(vy)
        self.r = 8
        self.kind = kind
        self.life = 4.0
        self.spin = 0.0

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        self.spin += dt * 6.0


# ======================================================================
# Ennemis
# ======================================================================

class Enemy:
    kind = "enemy"

    def __init__(self, x, y, w, h):
        self.x, self.y = float(x), float(y)
        self.w, self.h = w, h
        _blank(self)
        self.dir = 1
        self.hp = 1
        self.max_hp = 1
        self.dead = False
        self.flash = 0.0
        self.squash = 0.0
        self.anim = 0.0

    @property
    def cx(self):
        return self.x + self.w / 2.0

    @property
    def cy(self):
        return self.y + self.h / 2.0

    @property
    def bottom(self):
        return self.y + self.h

    def hurt(self, n=1):
        if self.dead:
            return False
        self.hp -= n
        self.flash = 0.15
        self.squash = -0.35
        if self.hp <= 0:
            self.dead = True
        return self.dead

    def react_hit(self, player, dashing):
        """Réaction à un stomp/dash : 'hit' (dégâts normaux) ou 'blocked'."""
        return "hit"

    def update(self, ctx):
        self.flash = max(0.0, self.flash - ctx.dt)
        self.squash -= self.squash * min(1.0, 14.0 * ctx.dt)
        self.anim += ctx.dt


class Walker(Enemy):
    kind = "walker"

    def __init__(self, spec):
        bottom = spec["ty"] * TILE
        super().__init__(spec["tx"] * TILE, bottom - 30, 28, 30)
        self.home_x = self.x
        self.patrol_px = max(TILE, spec.get("patrol", 4) * TILE)
        self.speed = 78.0

    def update(self, ctx):
        super().update(ctx)
        self.vy = min(700.0, self.vy + 1500.0 * ctx.dt)
        self.vx = self.dir * self.speed
        move_entity(ctx.world, self, ctx.dt)
        ahead_x = self.x + (self.w + 6 if self.dir > 0 else -6)
        foot_tx = int(ahead_x // TILE)
        foot_ty = int((self.bottom + 4) // TILE)
        edge = not (ctx.world.is_solid(foot_tx, foot_ty) or ctx.world.tile(foot_tx, foot_ty) == "=")
        if self.hit_wall or edge or self.x < self.home_x - 4 or self.x > self.home_x + self.patrol_px:
            self.dir *= -1
            if self.x < self.home_x - 4:
                self.x = self.home_x - 4
            if self.x > self.home_x + self.patrol_px:
                self.x = self.home_x + self.patrol_px


class Turret(Enemy):
    kind = "turret"

    def __init__(self, spec):
        bottom = spec["ty"] * TILE
        super().__init__(spec["tx"] * TILE, bottom - 42, 30, 42)
        self.timer = 0.8
        self.reload = 2.3
        self.recoil = 0.0
        self.charged = False

    def update(self, ctx):
        super().update(ctx)
        p = ctx.player
        dx = p.cx - self.cx
        dy = (p.y + p.h / 2.0) - self.cy
        if dx > 0:
            self.dir = 1
        elif dx < 0:
            self.dir = -1
        self.recoil = max(0.0, self.recoil - ctx.dt)
        self.timer -= ctx.dt
        dist = math.hypot(dx, dy)
        if self.timer < 0.3 and dist < 480 and abs(dy) < 200 and not self.charged:
            ctx.audio.play("charge", vol=0.5)
            self.charged = True
        if self.timer <= 0 and dist < 480 and abs(dy) < 200:
            aim = math.atan2(dy, dx)
            speed = 215.0
            ctx.spawn_projectile(self.cx + self.dir * 18, self.cy - 4,
                                 math.cos(aim) * speed, math.sin(aim) * speed,
                                 "formulaire")
            ctx.audio.play("shoot")
            self.timer = self.reload
            self.recoil = 0.14
            self.charged = False
        self.vx = 0.0


class Drone(Enemy):
    kind = "drone"

    def __init__(self, spec):
        cx, cy = spec["tx"] * TILE, spec["ty"] * TILE
        super().__init__(cx - 14, cy - 12, 28, 24)
        self.home_x, self.home_y = self.x, self.y
        self.t = spec["tx"] * 0.37

    def update(self, ctx):
        super().update(ctx)
        self.t += ctx.dt
        p = ctx.player
        dx, dy = p.cx - self.cx, (p.y + p.h / 2.0) - self.cy
        dist = math.hypot(dx, dy)
        if dist < 270:
            sp = 105.0
            self.vx = dx / (dist or 1) * sp
            self.vy = dy / (dist or 1) * sp
            self.dir = 1 if dx >= 0 else -1
        else:
            self.vx = math.cos(self.t * 0.9) * 34.0
            self.vy = math.sin(self.t * 2.1) * 18.0
        nx = self.x + self.vx * ctx.dt
        ny = self.y + self.vy * ctx.dt
        # ne traverse pas les murs pleins
        test_tx = int((nx + (self.w if self.vx > 0 else 0)) // TILE)
        test_ty = int((ny + self.h / 2) // TILE)
        if not ctx.world.is_solid(test_tx, test_ty):
            self.x = nx
        test_tx = int((self.cx) // TILE)
        test_ty = int((ny + (self.h if self.vy > 0 else 0)) // TILE)
        if not ctx.world.is_solid(test_tx, test_ty):
            self.y = ny


def _sol_devant(world, ent):
    ahead_x = ent.x + (ent.w + 6 if ent.dir > 0 else -6)
    foot_tx = int(ahead_x // TILE)
    foot_ty = int((ent.bottom + 4) // TILE)
    return world.is_solid(foot_tx, foot_ty) or world.tile(foot_tx, foot_ty) == "="


def _deplace_volant(ctx, e, vx, vy):
    """Déplace un ennemi volant sans traverser les tuiles pleines (axe par axe)."""
    old_x, old_y = e.x, e.y
    nx = e.x + vx * ctx.dt
    ny = e.y + vy * ctx.dt
    test_tx = int((nx + (e.w if vx > 0 else 0)) // TILE)
    if vx != 0 and not ctx.world.is_solid(test_tx, int((e.y + e.h / 2) // TILE)):
        e.x = nx
    test_ty = int((ny + (e.h if vy > 0 else 0)) // TILE)
    if vy != 0 and not ctx.world.is_solid(int((e.x + e.w / 2) // TILE), test_ty):
        e.y = ny
    return abs(e.x - old_x) > 0.01 or abs(e.y - old_y) > 0.01


class Colere(Enemy):
    """Acte I — Usager en colère : patrouille, puis charge télégraphiée
    (0,35 s immobile et vibrant) dès que le joueur est proche devant lui.
    S'arrête au bord des trous et des murs. Se contourne par un saut."""
    kind = "colere"

    def __init__(self, spec):
        bottom = spec["ty"] * TILE
        super().__init__(spec["tx"] * TILE, bottom - 30, 28, 30)
        self.home_x = self.x
        self.patrol_px = max(TILE, spec.get("patrol", 4) * TILE)
        self.speed = 74.0
        self.state = "patrol"
        self.timer = 0.0
        self.cooldown = 0.0

    def _patrouille(self, ctx):
        self.vy = min(700.0, self.vy + 1500.0 * ctx.dt)
        self.vx = self.dir * self.speed
        move_entity(ctx.world, self, ctx.dt)
        if self.hit_wall or not _sol_devant(ctx.world, self) \
                or self.x < self.home_x - 4 or self.x > self.home_x + self.patrol_px:
            self.dir *= -1
            self.x = max(self.home_x - 4, min(self.x, self.home_x + self.patrol_px))

    def update(self, ctx):
        super().update(ctx)
        self.cooldown = max(0.0, self.cooldown - ctx.dt)
        p = ctx.player
        vers_joueur = (p.cx - self.cx) * self.dir > 0
        proche = abs(p.cx - self.cx) < 185 and abs(p.bottom - self.bottom) < 52
        self.timer -= ctx.dt
        if self.state == "patrol":
            self._patrouille(ctx)
            if proche and vers_joueur and self.cooldown <= 0:
                self.state = "tell"
                self.timer = 0.35
                self.vx = 0.0
                ctx.audio.play("colere")
        elif self.state == "tell":
            self.vy = min(700.0, self.vy + 1500.0 * ctx.dt)
            self.vx = 0.0
            move_entity(ctx.world, self, ctx.dt)
            self.dir = 1 if p.cx >= self.cx else -1
            if self.timer <= 0:
                self.state = "charge"
                self.timer = 0.95
        elif self.state == "charge":
            self.vy = min(700.0, self.vy + 1500.0 * ctx.dt)
            self.vx = self.dir * 252.0
            bord = not _sol_devant(ctx.world, self)
            move_entity(ctx.world, self, ctx.dt)
            if self.timer <= 0 or self.hit_wall or bord:
                self.state = "tired"
                self.timer = 0.85
                self.cooldown = 1.1
        else:  # tired : souffle, vulnérable et lent
            self.vy = min(700.0, self.vy + 1500.0 * ctx.dt)
            self.vx = self.dir * 26.0
            move_entity(ctx.world, self, ctx.dt)
            if self.timer <= 0:
                self.state = "patrol"


class Chasseur(Enemy):
    """Acte II — Chasseur de têtes : stationnaire visé 0,4 s (clignote,
    ligne de visée pointillée), puis plonge en diagonale vers la position
    verrouillée, puis remonte à son poste."""
    kind = "chasseur"

    def __init__(self, spec):
        cx, cy = spec["tx"] * TILE, spec["ty"] * TILE
        super().__init__(cx - 14, cy - 12, 28, 24)
        self.home_x, self.home_y = self.x, self.y
        self.t = spec["tx"] * 0.37
        self.state = "hover"
        self.timer = 0.0
        self.cooldown = 0.4
        self.aim_x, self.aim_y = self.cx, self.cy

    def update(self, ctx):
        super().update(ctx)
        self.t += ctx.dt
        self.cooldown = max(0.0, self.cooldown - ctx.dt)
        p = ctx.player
        self.timer -= ctx.dt
        if self.state == "hover":
            vx = math.cos(self.t * 0.9) * 34.0
            vy = math.sin(self.t * 2.1) * 18.0
            _deplace_volant(ctx, self, vx, vy)
            dx, dy = p.cx - self.cx, (p.y + p.h / 2.0) - self.cy
            if math.hypot(dx, dy) < 270 and self.cooldown <= 0:
                self.state = "tell"
                self.timer = 0.4
                ctx.audio.play("charge", vol=0.6)
        elif self.state == "tell":
            self.aim_x, self.aim_y = p.cx, p.y + p.h / 2.0
            self.dir = 1 if self.aim_x >= self.cx else -1
            _deplace_volant(ctx, self, -self.dir * 55.0, -70.0)
            if self.timer <= 0:
                self.state = "dive"
                self.timer = 0.55
                ctx.audio.play("dash", vol=0.5)
        elif self.state == "dive":
            dx, dy = self.aim_x - self.cx, self.aim_y - self.cy
            dist = math.hypot(dx, dy) or 1.0
            vitesse = 330.0
            self.vx, self.vy = dx / dist * vitesse, dy / dist * vitesse
            _deplace_volant(ctx, self, self.vx, self.vy)
            if self.timer <= 0 or dist < 16:
                self.state = "return"
                self.cooldown = 1.0
        else:  # return
            dx, dy = self.home_x - self.x, self.home_y - self.y
            dist = math.hypot(dx, dy) or 1.0
            _deplace_volant(ctx, self, dx / dist * 170.0, dy / dist * 170.0)
            if dist < 14:
                self.state = "hover"


class Photocopieuse(Enemy):
    """Acte III — Photocopieuse enragée : tourelle fixe en rafales de 3
    feuilles, puis phase vapeur (0,9 s sans tir) : la fenêtre de passage."""
    kind = "photocopieuse"

    def __init__(self, spec):
        bottom = spec["ty"] * TILE
        super().__init__(spec["tx"] * TILE, bottom - 42, 30, 42)
        self.state = "idle"
        self.timer = 0.9
        self.shots_left = 0
        self.recoil = 0.0
        self.charged = False

    def update(self, ctx):
        super().update(ctx)
        p = ctx.player
        dx = p.cx - self.cx
        dy = (p.y + p.h / 2.0) - self.cy
        if dx > 0:
            self.dir = 1
        elif dx < 0:
            self.dir = -1
        self.recoil = max(0.0, self.recoil - ctx.dt)
        self.timer -= ctx.dt
        dist = math.hypot(dx, dy)
        en_rangee = dist < 480 and abs(dy) < 200
        if self.state == "idle":
            if self.timer < 0.3 and en_rangee and not self.charged:
                ctx.audio.play("charge", vol=0.5)
                self.charged = True
            if self.timer <= 0 and en_rangee:
                self.state = "burst"
                self.shots_left = 3
                self.timer = 0.0
                self.charged = False
            elif self.timer <= 0:
                self.timer = 0.3
        elif self.state == "burst":
            if self.timer <= 0 and self.shots_left > 0 and en_rangee:
                aim = math.atan2(dy, dx)
                speed = 215.0
                ctx.spawn_projectile(self.cx + self.dir * 18, self.cy - 4,
                                     math.cos(aim) * speed, math.sin(aim) * speed,
                                     "feuille")
                ctx.audio.play("shoot")
                self.shots_left -= 1
                self.timer = 0.17
                self.recoil = 0.14
            if self.shots_left <= 0:
                self.state = "steam"
                self.timer = 0.9
                ctx.audio.play("vapeur", vol=0.7)
        else:  # steam
            if self.timer <= 0:
                self.state = "idle"
                self.timer = 1.0
        self.vx = 0.0


class Assistante(Enemy):
    """Acte IV — Assistante de Mᵐᵉ Dartmouth : marcheuse au classeur-bouclier.
    Le stomp par devant est bloqué ; par derrière, ou en dash, elle meurt."""
    kind = "assistante"

    def __init__(self, spec):
        bottom = spec["ty"] * TILE
        super().__init__(spec["tx"] * TILE, bottom - 30, 28, 30)
        self.home_x = self.x
        self.patrol_px = max(TILE, spec.get("patrol", 4) * TILE)
        self.speed = 88.0

    def react_hit(self, player, dashing):
        if dashing:
            return "hit"
        devant = (player.cx - self.cx) * self.dir > 0
        return "blocked" if devant else "hit"

    def update(self, ctx):
        super().update(ctx)
        self.vy = min(700.0, self.vy + 1500.0 * ctx.dt)
        self.vx = self.dir * self.speed
        move_entity(ctx.world, self, ctx.dt)
        if self.hit_wall or not _sol_devant(ctx.world, self) \
                or self.x < self.home_x - 4 or self.x > self.home_x + self.patrol_px:
            self.dir *= -1
            self.x = max(self.home_x - 4, min(self.x, self.home_x + self.patrol_px))


class Scan(Enemy):
    """Acte V — Drone-scan : verrouille le joueur au faisceau (0,6 s),
    puis dash droit sur la position verrouillée, puis retour au poste."""
    kind = "scan"

    def __init__(self, spec):
        cx, cy = spec["tx"] * TILE, spec["ty"] * TILE
        super().__init__(cx - 14, cy - 12, 28, 24)
        self.home_x, self.home_y = self.x, self.y
        self.t = spec["tx"] * 0.37
        self.state = "hover"
        self.timer = 0.0
        self.cooldown = 0.5
        self.lock_x, self.lock_y = self.cx, self.cy
        self.dash_tx, self.dash_ty = self.cx, self.cy

    def update(self, ctx):
        super().update(ctx)
        self.t += ctx.dt
        self.cooldown = max(0.0, self.cooldown - ctx.dt)
        p = ctx.player
        self.timer -= ctx.dt
        if self.state == "hover":
            _deplace_volant(ctx, self, math.cos(self.t * 0.9) * 34.0,
                            math.sin(self.t * 2.1) * 18.0)
            dx, dy = p.cx - self.cx, (p.y + p.h / 2.0) - self.cy
            if math.hypot(dx, dy) < 330 and self.cooldown <= 0:
                self.state = "verrou"
                self.timer = 0.6
                ctx.audio.play("scan")
        elif self.state == "verrou":
            self.lock_x, self.lock_y = p.cx, p.y + p.h / 2.0
            self.dir = 1 if self.lock_x >= self.cx else -1
            if self.timer <= 0:
                self.dash_tx, self.dash_ty = self.lock_x, self.lock_y
                self.state = "dash"
                self.timer = 0.55
                ctx.audio.play("dash", vol=0.6)
        elif self.state == "dash":
            dx, dy = self.dash_tx - self.cx, self.dash_ty - self.cy
            dist = math.hypot(dx, dy) or 1.0
            self.vx, self.vy = dx / dist * 400.0, dy / dist * 400.0
            bouge = _deplace_volant(ctx, self, self.vx, self.vy)
            if self.timer <= 0 or dist < 16 or not bouge:
                self.state = "return"
                self.cooldown = 1.1
        else:  # return
            dx, dy = self.home_x - self.x, self.home_y - self.y
            dist = math.hypot(dx, dy) or 1.0
            _deplace_volant(ctx, self, dx / dist * 165.0, dy / dist * 165.0)
            if dist < 14:
                self.state = "hover"


class Boss(Enemy):
    kind = "boss"

    def __init__(self, spec):
        bottom = spec["ty"] * TILE
        super().__init__(spec["tx"] * TILE, bottom - 74, 56, 74)
        self.max_hp = self.hp = int(spec.get("hp", 18))
        self.attack_timer = 1.4
        self.mode_timer = 0.0
        self.mode = "walk"
        self.last_phase = 2
        self.shoot_left = 0
        self.shoot_timer = 0.0

    @property
    def phase(self):
        frac = self.hp / max(1, self.max_hp)
        return 2 if frac > 0.66 else (1 if frac > 0.33 else 0)

    def update(self, ctx):
        super().update(ctx)
        events = []
        ph = self.phase
        if ph < self.last_phase:
            self.last_phase = ph
            events.append("phase%d" % ph)
            self.mode = "summon"
            self.mode_timer = 0.7
        p = ctx.player
        self.dir = 1 if p.cx >= self.cx else -1
        speed = [132.0, 102.0, 76.0][ph]

        if self.mode == "shoot" and self.shoot_left > 0:
            self.shoot_timer -= ctx.dt
            if self.shoot_timer <= 0:
                aim = math.atan2((p.y + p.h / 2.0) - self.cy, p.cx - self.cx)
                for off in ((-0.16, 0.0, 0.16) if ph == 0 else (0.0,)):
                    ctx.spawn_projectile(self.cx + self.dir * 30, self.cy - 8,
                                         math.cos(aim + off) * 250.0,
                                         math.sin(aim + off) * 250.0,
                                         "question")
                ctx.audio.play("shoot")
                self.shoot_left -= 1
                self.shoot_timer = 0.38
            self.vx = 0.0
        elif self.mode == "summon":
            self.mode_timer -= ctx.dt
            self.vx = 0.0
            if self.mode_timer <= 0:
                events.append("summon_done")
                self.mode = "walk"
                self.attack_timer = 0.9
        else:
            self.vx = self.dir * speed
            self.attack_timer -= ctx.dt
            if self.attack_timer <= 0:
                choice = ctx.rng.random()
                if choice < 0.45:
                    self.mode = "shoot"
                    self.shoot_left = 3 if ph < 2 else 2
                    self.shoot_timer = 0.25
                elif choice < 0.7 and self.on_ground:
                    self.vy = -640.0
                    events.append("boss_jump")
                else:
                    self.attack_timer = 0.5
                    self.vx = self.dir * speed * 1.7
        self.vy = min(760.0, self.vy + 1600.0 * ctx.dt)
        # pendant le mode shoot/summon, on ne bouge pas horizontalement
        vx_before = self.vx
        move_entity(ctx.world, self, ctx.dt)
        if self.mode not in ("shoot", "summon"):
            self.vx = vx_before
        return events


ENEMY_CLASSES = {
    "walker": Walker, "turret": Turret, "drone": Drone,
    # signatures par acte (voir documentation/AMELIORATIONS-THEMES.md)
    "colere": Colere, "chasseur": Chasseur, "photocopieuse": Photocopieuse,
    "assistante": Assistante, "scan": Scan,
}


def spawn_enemy(spec):
    if spec["type"] == "boss":
        return Boss(spec)
    cls = ENEMY_CLASSES[spec["type"]]
    return cls(spec)
