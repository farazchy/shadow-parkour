import os
import random
import pygame
from settings import ENEMY_DIR, GROUND_Y


def _safe_list_pngs(folder: str):
    if not os.path.isdir(folder):
        return []
    files = [f for f in os.listdir(folder) if f.lower().endswith(".png")]
    files.sort()
    return [os.path.join(folder, f) for f in files]


def load_boss_frames(folder_name: str):
    base = os.path.join(ENEMY_DIR, "final boss", folder_name)
    frames = []
    for p in _safe_list_pngs(base):
        try:
            frames.append(pygame.image.load(p).convert_alpha())
        except Exception:
            pass
    return frames


class FinalBoss(pygame.sprite.Sprite):
    def __init__(self, x: int, y_ground: int):
        super().__init__()

        self.idle = load_boss_frames("Idle")
        self.walk = load_boss_frames("Walk")
        self.run = load_boss_frames("Run")

        self.attack = load_boss_frames("Attack")
        self.second_attack = load_boss_frames("secondAttack")
        self.special_attack = load_boss_frames("ddsddAttack")

        self.protect = load_boss_frames("Protection")
        self.hurt = load_boss_frames("Hurt")
        self.dead = load_boss_frames("Dead")

        self.state = "idle"
        self.frames = self._frames(self.state)
        self.frame_i = 0
        self.anim_ms = 0

        self.image = self.frames[0] if self.frames else pygame.Surface((60, 80), pygame.SRCALPHA)
        self.rect = self.image.get_rect(midbottom=(x, y_ground))

        self._scale_all(1.8)

        self.fx = float(self.rect.x)
        self.vx = 0.0
        self.facing = -1

        self.lives = 5
        self.strikes_taken = 0
        self.is_dead = False

        self.hit_cooldown_end = 0
        self.invuln_end_time = 0

        self.next_action_time = pygame.time.get_ticks() + 900
        self.action_end_time = 0

        self.attack_kind = None
        self.attack_hit_end = 0
        self.attack_rect = pygame.Rect(0, 0, 110, 70)

    def _scale_all(self, factor: float):
        def scale_list(lst):
            out = []
            for img in lst:
                w, h = img.get_size()
                out.append(pygame.transform.scale(img, (int(w * factor), int(h * factor))))
            return out

        self.idle = scale_list(self.idle)
        self.walk = scale_list(self.walk)
        self.run = scale_list(self.run)
        self.attack = scale_list(self.attack)
        self.second_attack = scale_list(self.second_attack)
        self.special_attack = scale_list(self.special_attack)
        self.protect = scale_list(self.protect)
        self.hurt = scale_list(self.hurt)
        self.dead = scale_list(self.dead)

        cx = self.rect.centerx
        bottom = self.rect.bottom
        self.frames = self._frames(self.state)
        if self.frames:
            self.image = self.frames[0]
            self.rect = self.image.get_rect(midbottom=(cx, bottom))
            self.fx = float(self.rect.x)

    def _frames(self, state: str):
        if state == "idle":
            return self.idle or self.walk or self.run
        if state == "walk":
            return self.walk or self.run or self.idle
        if state == "run":
            return self.run or self.walk or self.idle
        if state == "attack":
            return self.attack or self.second_attack or self.special_attack
        if state == "second":
            return self.second_attack or self.attack or self.special_attack
        if state == "special":
            return self.special_attack or self.attack or self.second_attack
        if state == "protect":
            return self.protect or self.idle
        if state == "hurt":
            return self.hurt or self.idle
        if state == "dead":
            return self.dead or self.idle
        return self.idle or self.walk or self.run

    def _set_state(self, state: str):
        if self.state == state:
            return
        self.state = state
        self.frames = self._frames(state)
        self.frame_i = 0
        self.anim_ms = 0

    def register_strike(self) -> bool:
        now = pygame.time.get_ticks()
        if self.is_dead:
            return False
        if now < self.invuln_end_time or now < self.hit_cooldown_end:
            return False

        self.hit_cooldown_end = now + 220
        self.strikes_taken += 1
        self._set_state("hurt")
        self.action_end_time = now + 240

        if self.strikes_taken >= 2:
            self.strikes_taken = 0
            self.lives -= 1
            self.invuln_end_time = now + 520
            self._set_state("protect")
            self.action_end_time = now + 520

            if self.lives <= 0:
                self.lives = 0
                self.is_dead = True
                self._set_state("dead")
                self.action_end_time = now + 9999999

        return True

    def _start_attack(self, kind: str, duration_ms: int, hit_active_ms: int):
        now = pygame.time.get_ticks()
        self.attack_kind = kind
        self._set_state(kind)
        self.action_end_time = now + duration_ms
        self.attack_hit_end = now + hit_active_ms

    def boss_attack_active(self):
        return (self.attack_kind is not None) and (pygame.time.get_ticks() < self.attack_hit_end)

    def attack_hitbox(self):
        if self.facing > 0:
            self.attack_rect.topleft = (self.rect.right - 10, self.rect.centery - 35)
        else:
            self.attack_rect.topleft = (self.rect.left - self.attack_rect.w + 10, self.rect.centery - 35)
        return self.attack_rect

    def update(self, dt_ms: int, player_rect: pygame.Rect):
        now = pygame.time.get_ticks()

        if self.is_dead:
            self._animate(dt_ms, stop_at_last=True)
            return

        if now < self.action_end_time:
            self._animate(dt_ms)
            return

        if now >= self.next_action_time:
            low = self.lives <= 2
            r = random.random()
            if low and r < 0.35:
                self._start_attack("special", 650, 320)
            elif r < 0.65:
                self._start_attack("second", 600, 280)
            else:
                self._start_attack("attack", 560, 260)
            self.next_action_time = now + random.randint(850, 1250)
            self._animate(dt_ms)
            return

        dx = player_rect.centerx - self.rect.centerx
        dist = abs(dx)
        if dist > 230:
            self._set_state("run")
            spd = 3.2
        elif dist > 95:
            self._set_state("walk")
            spd = 1.9
        else:
            self._set_state("idle")
            spd = 0.0

        self.facing = 1 if dx > 0 else -1
        self.vx = spd * self.facing

        dt = dt_ms / 16.6667
        self.fx += self.vx * dt
        self.rect.x = int(self.fx)
        self.rect.bottom = GROUND_Y

        self._animate(dt_ms)

    def _animate(self, dt_ms: int, stop_at_last: bool = False):
        self.anim_ms += dt_ms
        if self.anim_ms < 90:
            return
        self.anim_ms = 0
        if not self.frames:
            return

        if stop_at_last:
            self.frame_i = min(self.frame_i + 1, len(self.frames) - 1)
        else:
            self.frame_i = (self.frame_i + 1) % len(self.frames)

        img = self.frames[self.frame_i]
        if self.facing < 0:
            img = pygame.transform.flip(img, True, False)
        self.image = img
