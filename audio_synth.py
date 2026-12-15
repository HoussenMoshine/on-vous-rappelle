# -*- coding: utf-8 -*-
"""Audio 100 % synthétisé (bibliothèque standard + pygame.mixer).

Aucun fichier audio, aucune dépendance numpy : les sons sont générés au
démarrage dans des buffers `array('h')`, comme dans tes autres jeux.
La musique est un petit séquenceur : une ligne de basse carrée jouée
en boucle, dont la gamme dépend du thème du niveau.
"""

import array
import math
import random

import pygame

SR = 22050


def _tone(f0, f1, dur, wave="sine", vol=0.5, decay=3.0):
    n = int(SR * dur)
    out = array.array("h")
    phase = 0.0
    for i in range(n):
        t = i / SR
        frac = i / max(1, n - 1)
        freq = f0 + (f1 - f0) * frac
        phase += 2.0 * math.pi * freq / SR
        if wave == "square":
            v = 1.0 if math.sin(phase) >= 0 else -1.0
            v *= 0.55
        elif wave == "noise":
            v = random.uniform(-1.0, 1.0)
        else:
            v = math.sin(phase)
        env = math.exp(-decay * frac * 3.0)
        out.append(int(32767 * vol * v * env * 0.9))
    return out


def _mix(*parts):
    """parts : liste de (buffer, offset_en_secondes)."""
    total = 0
    for buf, off in parts:
        total = max(total, int(off * SR) + len(buf))
    out = array.array("h", bytes(2 * total))
    for part in parts:
        if isinstance(part, tuple) and len(part) == 2:
            buf, off = part
        else:
            buf, off = part, 0.0
        start = int(off * SR)
        for i, v in enumerate(buf):
            j = start + i
            if 0 <= j < total:
                out[j] = max(-32767, min(32767, int(out[j]) + int(v)))
    return out


class AudioSynth:
    def __init__(self, volume=0.8):
        self.volume = volume
        self.muted = False
        self.ok = False
        self.sounds = {}
        self._note_cache = {}
        self._beat = 0
        self._beat_timer = 0.0
        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self.ok = True
        except pygame.error:
            self.ok = False
        if self.ok:
            self._build()

    # ------------------------------------------------------------------
    def _mk(self, key, buf):
        try:
            snd = pygame.mixer.Sound(buffer=buf.tobytes())
            snd.set_volume(self.volume)
            self.sounds[key] = snd
        except (pygame.error, TypeError):
            pass

    def _build(self):
        self._mk("jump", _tone(320, 640, 0.16, "square", 0.35, 2.0))
        self._mk("dash", _tone(900, 300, 0.18, "noise", 0.35, 2.0))
        self._mk("hurt", _mix((_tone(220, 70, 0.25, "square", 0.5, 2.5), 0.0),
                              (_tone(0, 0, 0.2, "noise", 0.3, 2.0), 0.02)))
        # checkpoint : trois notes montantes (petite victoire administrative)
        self._mk("checkpoint", _mix((_tone(880, 880, 0.12, "sine", 0.45, 3.0), 0.0),
                                    (_tone(1318, 1318, 0.14, "sine", 0.45, 3.0), 0.09),
                                    (_tone(1760, 1760, 0.22, "sine", 0.42, 3.0), 0.18)))
        self._mk("death", _tone(500, 60, 0.55, "square", 0.45, 1.6))
        self._mk("stomp", _tone(500, 120, 0.12, "square", 0.45, 3.0))
        self._mk("shoot", _tone(700, 180, 0.12, "square", 0.3, 3.0))
        self._mk("boss_hit", _mix((_tone(180, 90, 0.15, "square", 0.5, 3.0), 0.0),
                                  (_tone(0, 0, 0.12, "noise", 0.35, 3.0), 0.02)))
        self._mk("click", _tone(660, 660, 0.05, "sine", 0.35, 4.0))
        self._mk("blip", _tone(520, 520, 0.04, "square", 0.22, 4.0))
        self._mk("spring", _tone(300, 980, 0.2, "sine", 0.4, 2.0))
        self._mk("cafe", _mix((_tone(660, 660, 0.1, "sine", 0.4, 3.0), 0.0),
                               (_tone(990, 990, 0.18, "sine", 0.4, 3.0), 0.08)))
        self._mk("victory", _mix(*[(_tone(f, f, 0.16, "square", 0.4, 2.5), i * 0.11)
                                   for i, f in enumerate([523, 659, 784, 1046, 784, 1046])]))
        self._mk("boss_die", _mix(*[(_tone(f, f * 0.9, 0.2, "square", 0.45, 2.0), i * 0.13)
                                    for i, f in enumerate([392, 330, 262, 196])]))
        # --- effets frustration ---
        self._mk("fall", _mix((_tone(950, 140, 0.5, "sine", 0.42, 1.2), 0.0),
                              (_tone(300, 80, 0.5, "square", 0.16, 1.2), 0.0)))
        self._mk("refus", _mix((_tone(110, 45, 0.22, "square", 0.6, 2.0), 0.0),
                               (_tone(0, 0, 0.12, "noise", 0.4, 2.5), 0.01)))
        self._mk("hurt_low", _mix((_tone(170, 50, 0.35, "square", 0.55, 2.0), 0.0),
                                  (_tone(0, 0, 0.25, "noise", 0.3, 2.0), 0.02)))
        self._mk("land", _mix((_tone(150, 70, 0.09, "square", 0.5, 3.0), 0.0),
                              (_tone(0, 0, 0.07, "noise", 0.35, 3.0), 0.01)))
        self._mk("kill", _mix((_tone(400, 60, 0.18, "square", 0.45, 2.5), 0.0),
                              (_tone(0, 0, 0.15, "noise", 0.4, 2.5), 0.02)))
        self._mk("alarm", _mix((_tone(180, 720, 0.35, "square", 0.38, 1.5), 0.0),
                               (_tone(90, 360, 0.35, "square", 0.25, 1.5), 0.0)))
        self._mk("charge", _tone(300, 900, 0.18, "sine", 0.3, 2.0))
        # --- ennemis signatures par acte ---
        self._mk("colere", _mix((_tone(330, 85, 0.28, "square", 0.5, 1.8), 0.0),
                                (_tone(0, 0, 0.16, "noise", 0.3, 2.0), 0.03)))
        self._mk("vapeur", _tone(0, 0, 0.45, "noise", 0.4, 1.6))
        self._mk("scan", _mix((_tone(1250, 1250, 0.09, "sine", 0.35, 2.5), 0.0),
                              (_tone(1250, 1250, 0.09, "sine", 0.35, 2.5), 0.16),
                              (_tone(1600, 1600, 0.12, "sine", 0.4, 2.5), 0.32)))
        self._mk("shield", _mix((_tone(820, 210, 0.13, "square", 0.45, 3.0), 0.0),
                                (_tone(0, 0, 0.08, "noise", 0.3, 3.0), 0.01)))
        # --- effets dopamine ---
        self._mk("like", _mix(*[(_tone(f, f, 0.13, "sine", 0.42, 3.0), i * 0.06)
                                for i, f in enumerate([880, 1108, 1318, 1760])]))
        for ci, racine in enumerate([440, 523, 659]):
            self._mk("combo%d" % ci, _mix(*[(_tone(racine * m, racine * m, 0.12, "square", 0.4, 2.8), i * 0.07)
                                            for i, m in enumerate([1.0, 1.25, 1.5, 2.0])]))
        for bi, freq in enumerate([440, 560, 700]):
            self._mk("blip%d" % bi, _tone(freq, freq, 0.045, "square", 0.22, 4.0))
        self._mk("hat", _tone(0, 0, 0.05, "noise", 0.5, 5.0))
        # pièces : variantes selon combo (montée en hauteur = dopamine)
        for i in range(8):
            base = 880 * (2 ** (i / 12.0))
            self._mk("coin%d" % i, _mix((_tone(base, base, 0.07, "sine", 0.4, 4.0), 0.0),
                                        (_tone(base * 1.5, base * 1.5, 0.12, "sine", 0.4, 4.0), 0.05)))
        for i in range(4):
            base = 700 + i * 120
            self._mk("cv%d" % i, _tone(base, base * 1.25, 0.14, "sine", 0.42, 3.0))

    # ------------------------------------------------------------------
    def play(self, key, vol=None):
        if not self.ok or self.muted:
            return
        snd = self.sounds.get(key)
        if snd is None:
            return
        try:
            snd.set_volume(max(0.0, min(1.0, self.volume * (vol if vol is not None else 1.0))))
            snd.play()
        except pygame.error:
            pass

    def coin(self, combo):
        self.play("coin%d" % min(7, combo // 3))

    def cv(self, combo):
        self.play("cv%d" % min(3, combo // 4))

    def set_volume(self, volume):
        self.volume = max(0.0, min(1.0, volume))
        for snd in self.sounds.values():
            try:
                snd.set_volume(self.volume)
            except pygame.error:
                pass

    def note(self, freq, dur=0.16, vol=0.16):
        if not self.ok or self.muted:
            return
        key = (round(freq), round(dur, 2))
        snd = self._note_cache.get(key)
        if snd is None:
            try:
                snd = pygame.mixer.Sound(buffer=_tone(freq, freq, dur, "square", vol, 1.4).tobytes())
                self._note_cache[key] = snd
            except pygame.error:
                return
        try:
            snd.set_volume(self.volume)
            snd.play()
        except pygame.error:
            pass

    def update_music(self, dt, active, scale_index=0, intensity=1.0):
        """Petit séquenceur : basse + arpège + hat clairsemé.

        intensity > 1 accélère (boss, gros combo), < 1 ralentit
        (motivation basse : tension, pas de panique).
        """
        if not self.ok or self.muted or not active:
            return
        scales = [
            [110.0, 130.8, 146.8, 164.8, 196.0, 220.0],   # La mineur
            [98.0, 116.5, 130.8, 146.8, 174.6, 196.0],    # Sol mineur
            [87.3, 103.8, 116.5, 130.8, 155.6, 174.6],    # Fa mineur
            [130.8, 155.6, 174.6, 196.0, 233.1, 261.6],   # Do mineur
            [82.4, 98.0, 110.0, 123.5, 146.8, 164.8],     # Mi mineur
        ]
        scale = scales[scale_index % len(scales)]
        self._beat_timer += dt
        interval = 0.24 / max(0.5, min(1.6, intensity))
        if self._beat_timer >= interval:
            self._beat_timer -= interval
            b = self._beat % 16
            self._beat += 1
            if b % 4 == 0:
                self.note(scale[(b // 4) % len(scale)], 0.2, 0.20)
            if b % 2 == 1 and random.random() < 0.65:
                self.note(scale[random.randrange(len(scale))] * 2, 0.12, 0.10)
            if b % 2 == 0 and random.random() < 0.7:
                self.play("hat", vol=0.12)
            if b == 14:
                self.note(scale[0] * 3, 0.22, 0.12)
