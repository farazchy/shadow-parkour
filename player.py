import os
import pygame
from settings import (
    GRAVITY, PLAYER_SPEED, JUMP_POWER, PLAYER_DIR,
    SHADOW_DURATION_MS, SHADOW_START_CHARGES, COINS_FOR_EXTRA_SHADOW,
    COYOTE_MS, JUMP_BUFFER_MS,
    ATTACK_ACTIVE_MS, ATTACK_HITBOX_W, ATTACK_HITBOX_H
)


def _safe_list_pngs(folder: str):
    if not os.path.isdir(folder):
        return []
    files = [f for f in os.listdir(folder) if f.lower().endswith(".png")]
    files.sort()
    return [os.path.join(folder, f) for f in files]


def load_frames_from_folder(folder_name: str):
    folder = os.path.join(PLAYER_DIR, folder_name)
    frames = []
    for path in _safe_list_pngs(folder):
        try:
            frames.append(pygame.image.load(path).convert_alpha())
        except Exception:
            pass
    return frames


def load_frames(prefix: str, count: int):
    frames = []
    for i in range(1, count + 1):
        path = os.path.join(PLAYER_DIR, f"{prefix}{i}.png")
        if os.path.exists(path):
            frames.append(pygame.image.load(path).convert_alpha())
    return frames


class Player(pygame.sprite.Sprite):
    def __init__(self, x: int, y: int):
        super().__init__()

        self.idle_frames = load_frames("Idle", 5)
        self.run_frames = load_frames("Run", 8)
        self.jump_frames = load_frames("Jump", 6)

        self.attack_frames = load_frames_from_folder("PlayerAttack")
        self.newattack_frames = load_frames_from_folder("PlayerNewAttack")
        self.newnewattack_frames = load_frames_from_folder("PlayernewnewAttack")
        self.protect_frames = load_frames_from_folder("PlayerProtect")

        self.image = self.idle_frames[0] if self.idle_frames else pygame.Surface((60, 90), pygame.SRCALPHA)
        self.rect = self.image.get_rect(midbottom=(x, y))

        self.fx = float(self.rect.x)
        self.fy = float(self.rect.y)

        self.hitbox = self.rect.inflate(-self.rect.w * 0.55, -self.rect.h * 0.20)
        self.prev_rect = self.rect.copy()
        self.prev_hitbox = self.hitbox.copy()

        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = True

        self.last_ground_time = pygame.time.get_ticks()
        self.jump_buffer_time = -10_000
        self._space_was_down = False

        self.shadow_active = False
        self.shadow_end_time = 0
        self.shadow_charges = SHADOW_START_CHARGES

        self.coins_total = 0
        self._coin_bundles_counted = 0

        self.state = "idle"
        self.frame = 0
        self.timer_ms = 0
        self.facing = 1

        self.action = None
        self.action_end_time = 0
        self.action_start_time = 0

    @property
    def hidden(self) -> bool:
        return self.shadow_active

    def activate_shadow(self, audio=None):
        now = pygame.time.get_ticks()
        if self.shadow_charges > 0 and not self.shadow_active:
            self.shadow_charges -= 1
            self.shadow_active = True
            self.shadow_end_time = now + SHADOW_DURATION_MS
            if audio:
                audio.play_sfx("shadow_on.mp3", cooldown_ms=150)

    def add_coin(self, amount: int = 1):
        self.coins_total += amount
        bundles = self.coins_total // COINS_FOR_EXTRA_SHADOW
        if bundles > self._coin_bundles_counted:
            gained = bundles - self._coin_bundles_counted
            self.shadow_charges += gained
            self._coin_bundles_counted = bundles

    def add_shadow_bonus(self, amount: int = 1):
        self.shadow_charges += amount

    def _is_attack_action(self) -> bool:
        return self.action in ("attack", "newattack", "newnewattack")

    def attack_active(self) -> bool:
        if not self._is_attack_action():
            return False
        now = pygame.time.get_ticks()
        return (now - self.action_start_time) < ATTACK_ACTIVE_MS

    def attack_hitbox(self) -> pygame.Rect:
        hb = pygame.Rect(0, 0, ATTACK_HITBOX_W, ATTACK_HITBOX_H)
        hb.centery = self.hitbox.centery
        if self.facing > 0:
            hb.left = self.hitbox.right - 5
        else:
            hb.right = self.hitbox.left + 5
        return hb

    def _start_action(self, name: str, duration_ms: int, audio=None):
        now = pygame.time.get_ticks()
        self.action = name
        self.action_start_time = now
        self.action_end_time = now + duration_ms
        self.frame = 0
        self.timer_ms = 0

        if audio and name in ("attack", "newattack", "newnewattack"):
            audio.play_sfx("attack.mp3", cooldown_ms=60)

    def _action_active(self):
        if self.action is None:
            return False
        return pygame.time.get_ticks() < self.action_end_time

    def _try_jump(self):
        now = pygame.time.get_ticks()
        can_coyote = (now - self.last_ground_time) <= COYOTE_MS
        buffered = (now - self.jump_buffer_time) <= JUMP_BUFFER_MS
        if (self.on_ground or can_coyote) and buffered:
            self.vy = JUMP_POWER
            self.on_ground = False
            self.jump_buffer_time = -10_000
            return True
        return False

    def update(self, keys, dt_ms: int, effects=None, audio=None):
        self.prev_rect = self.rect.copy()
        self.prev_hitbox = self.hitbox.copy()

        now = pygame.time.get_ticks()

        if self.shadow_active and now >= self.shadow_end_time:
            self.shadow_active = False
            if audio:
                audio.play_sfx("shadow_off.mp3", cooldown_ms=150)

        if self.action is not None and (not self._action_active()):
            self.action = None

        space_down = keys[pygame.K_SPACE]
        if space_down and not self._space_was_down:
            self.jump_buffer_time = now
        self._space_was_down = space_down

        if self.action is None:
            if keys[pygame.K_a] and self.attack_frames:
                self._start_action("attack", 520, audio=audio)
            elif keys[pygame.K_s] and self.newattack_frames:
                self._start_action("newattack", 520, audio=audio)
            elif keys[pygame.K_d] and self.newnewattack_frames:
                self._start_action("newnewattack", 520, audio=audio)
            elif keys[pygame.K_f] and self.protect_frames:
                self._start_action("protect", 520, audio=audio)

        dt = dt_ms / 16.6667
        movement_locked = (self.action == "protect")

        self.vx = 0.0
        if not movement_locked:
            if keys[pygame.K_LEFT]:
                self.vx = -PLAYER_SPEED
            if keys[pygame.K_RIGHT]:
                self.vx = PLAYER_SPEED

        if self.vx > 0:
            self.facing = 1
        elif self.vx < 0:
            self.facing = -1

        if not movement_locked:
            if self._try_jump():
                if audio:
                    audio.play_sfx("jump.mp3", cooldown_ms=120)

        self.vy += GRAVITY * dt
        self.fx += self.vx * dt
        self.fy += self.vy * dt

        self.rect.x = int(self.fx)
        self.rect.y = int(self.fy)
        self.hitbox = self.rect.inflate(-self.rect.w * 0.55, -self.rect.h * 0.20)

        if self.on_ground:
            self.last_ground_time = now

        if self.action is not None:
            self.state = self.action
        else:
            if not self.on_ground:
                self.state = "jump"
            elif self.vx != 0:
                self.state = "run"
            else:
                self.state = "idle"

        self.animate(dt_ms)

    def _frames_for_state(self):
        if self.state == "attack":
            return self.attack_frames
        if self.state == "newattack":
            return self.newattack_frames
        if self.state == "newnewattack":
            return self.newnewattack_frames
        if self.state == "protect":
            return self.protect_frames
        if self.state == "idle":
            return self.idle_frames
        if self.state == "run":
            return self.run_frames
        return self.jump_frames

    def animate(self, dt_ms: int):
        self.timer_ms += dt_ms
        if self.timer_ms < 85:
            return
        self.timer_ms = 0

        frames = self._frames_for_state()
        if not frames:
            return

        self.frame = (self.frame + 1) % len(frames)
        img = frames[self.frame]

        if self.facing < 0:
            img = pygame.transform.flip(img, True, False)

        if self.hidden:
            tinted = img.copy()
            tinted.fill((35, 0, 70, 0), special_flags=pygame.BLEND_RGBA_ADD)
            tinted.fill((0, 0, 0, 90), special_flags=pygame.BLEND_RGBA_SUB)
            img = tinted

        self.image = img
