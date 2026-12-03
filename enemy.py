import os
import pygame
from settings import (
    ENEMY_DIR,
    DETECTION_MS, DETECTION_DECAY_MS, ALERT_THRESHOLD,
    ALERT_SPEED_MULT, ALERT_VISION_MULT
)


def load_enemy_frames(prefix: str, count: int):
    frames = []
    for i in range(1, count + 1):
        path = os.path.join(ENEMY_DIR, f"{prefix}{i}.png")
        if os.path.exists(path):
            frames.append(pygame.image.load(path).convert_alpha())
    return frames


class Drone(pygame.sprite.Sprite):
    def __init__(self, x: int, y: int, left_limit: int, right_limit: int,
                 speed: float = 2, vision_range: int = 220, vision_height: int = 130):
        super().__init__()

        self.idle_frames = load_enemy_frames("drone_idle", 4)
        self.move_frames = load_enemy_frames("drone_move_", 4)

        alert_path = os.path.join(ENEMY_DIR, "alert.png")
        self.alert_img = pygame.image.load(alert_path).convert_alpha() if os.path.exists(alert_path) else None
        if self.alert_img:
            self.alert_img = pygame.transform.scale(self.alert_img, (24, 24))

        self.image = self.idle_frames[0] if self.idle_frames else pygame.Surface((60, 40), pygame.SRCALPHA)
        self.rect = self.image.get_rect(midbottom=(x, y))
        self.fx = float(self.rect.x)

        self.left_limit = min(left_limit, right_limit)
        self.right_limit = max(left_limit, right_limit)
        if self.right_limit - self.left_limit < 140:
            mid = (self.left_limit + self.right_limit) // 2
            self.left_limit = mid - 80
            self.right_limit = mid + 80

        self.base_speed = float(max(1.8, speed))
        self.vx = self.base_speed
        self.facing = 1

        self.base_vision_range = vision_range
        self.base_vision_height = vision_height
        self.vision_range = vision_range
        self.vision_height = vision_height

        self.frame_index = 0
        self.anim_timer_ms = 0

        self.detect_progress = 0.0
        self.detected = False
        self.just_detected = False

    def vision_rect(self):
        if self.facing > 0:
            return pygame.Rect(
                self.rect.right,
                self.rect.centery - self.vision_height // 2,
                self.vision_range,
                self.vision_height
            )
        return pygame.Rect(
            self.rect.left - self.vision_range,
            self.rect.centery - self.vision_height // 2,
            self.vision_range,
            self.vision_height
        )

    def _apply_alert_stats(self, alerted: bool):
        direction = 1 if self.vx >= 0 else -1
        if alerted:
            self.vision_range = int(self.base_vision_range * ALERT_VISION_MULT)
            self.vision_height = self.base_vision_height
            self.vx = direction * (self.base_speed * ALERT_SPEED_MULT)
        else:
            self.vision_range = self.base_vision_range
            self.vision_height = self.base_vision_height
            self.vx = direction * self.base_speed

    def check_detection(self, player_rect: pygame.Rect, player_hidden: bool, dt_ms: int):
        prev_detected = self.detected
        self.just_detected = False

        if player_hidden:
            self.detect_progress = max(0.0, self.detect_progress - (dt_ms / DETECTION_DECAY_MS))
            self.detected = False
            self._apply_alert_stats(self.detect_progress >= ALERT_THRESHOLD)
            return False

        in_vision = self.vision_rect().colliderect(player_rect)
        if in_vision:
            self.detect_progress = min(1.0, self.detect_progress + (dt_ms / DETECTION_MS))
        else:
            self.detect_progress = max(0.0, self.detect_progress - (dt_ms / DETECTION_DECAY_MS))

        self.detected = self.detect_progress >= 1.0
        self._apply_alert_stats(self.detect_progress >= ALERT_THRESHOLD)

        if self.detected and (not prev_detected):
            self.just_detected = True

        return self.detected

    def patrol(self, dt_ms: int):
        dt = dt_ms / 16.6667
        self.fx += self.vx * dt
        self.rect.x = int(self.fx)

        if self.rect.x <= self.left_limit:
            self.rect.x = self.left_limit
            self.fx = float(self.rect.x)
            self.vx = abs(self.vx)
        elif self.rect.x >= self.right_limit:
            self.rect.x = self.right_limit
            self.fx = float(self.rect.x)
            self.vx = -abs(self.vx)

        self.facing = 1 if self.vx > 0 else -1

    def animate(self, dt_ms: int):
        self.anim_timer_ms += dt_ms
        if self.anim_timer_ms < 90:
            return
        self.anim_timer_ms = 0

        frames = self.move_frames if self.move_frames else self.idle_frames
        if not frames:
            return

        self.frame_index = (self.frame_index + 1) % len(frames)
        img = frames[self.frame_index]
        if self.facing < 0:
            img = pygame.transform.flip(img, True, False)
        self.image = img

    def draw_radar(self, surface, camera_x: int):
        vr = self.vision_rect()
        if self.detect_progress < 0.4:
            color = (0, 180, 255, 35)
        elif self.detect_progress < 0.8:
            color = (255, 180, 0, 55)
        else:
            color = (255, 60, 60, 75)

        radar = pygame.Surface((vr.width, vr.height), pygame.SRCALPHA)
        radar.fill(color)
        surface.blit(radar, (vr.x - camera_x, vr.y))
        pygame.draw.rect(surface, (255, 255, 255), (vr.x - camera_x, vr.y, vr.w, vr.h), 1)

    def draw_alert(self, surface, camera_x: int):
        if self.alert_img and self.detect_progress >= ALERT_THRESHOLD:
            x = self.rect.centerx - camera_x - self.alert_img.get_width() // 2
            y = self.rect.top - self.alert_img.get_height() - 6
            surface.blit(self.alert_img, (x, y))

    def update(self, dt_ms: int):
        self.patrol(dt_ms)
        self.animate(dt_ms)
