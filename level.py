import os
import random
import pygame
from settings import (
    BG_DIR, CITY_FOLDERS, GROUND_Y, WORLD_LENGTH,
    OTHER_DIR, COIN_IMAGE_FILE, SHADOW_BONUS_FILE,
    LASER_ON_MS, LASER_OFF_MS
)
from enemy import Drone
from final_boss import FinalBoss


def safe_load(path: str):
    if os.path.exists(path):
        return pygame.image.load(path).convert_alpha()
    return None


OBSTACLE_FILES = [
    "Pad_1_3.png", "Pad_1_4.png",
    "Pad_2_3.png", "Pad_2_4.png",
    "Pad_3_3.png", "Pad_3_4.png",
    "Pad_4_3.png", "Pad_4_4.png",
]


class Level:
    def __init__(self, level_num: int, screen_w: int, screen_h: int):
        self.level_num = max(1, min(4, level_num))
        self.city_name = CITY_FOLDERS[self.level_num - 1]
        self.city_path = os.path.join(BG_DIR, self.city_name)

        self.w = screen_w
        self.h = screen_h

        self.sky_img = None
        self.road_img = None
        self._load_backgrounds()

        self.coin_img = safe_load(os.path.join(OTHER_DIR, COIN_IMAGE_FILE))
        self.shadow_bonus_img = safe_load(os.path.join(OTHER_DIR, SHADOW_BONUS_FILE))
        if self.coin_img:
            self.coin_img = pygame.transform.scale(self.coin_img, (28, 28))
        if self.shadow_bonus_img:
            self.shadow_bonus_img = pygame.transform.scale(self.shadow_bonus_img, (32, 32))

        self.obstacle_imgs = []
        for f in OBSTACLE_FILES:
            img = safe_load(os.path.join(OTHER_DIR, f))
            if img:
                img = pygame.transform.scale(img, (95, 60))
                self.obstacle_imgs.append(img)

        self.config = self._level_config(self.level_num)

        self.enemies = pygame.sprite.Group()
        for e in self.config["enemies"]:
            self.enemies.add(Drone(
                x=e["x"], y=GROUND_Y,
                left_limit=e["left"], right_limit=e["right"],
                speed=e["speed"],
                vision_range=e["vision_range"],
                vision_height=e["vision_height"]
            ))

        self.obstacles = []
        for item in self.config["obstacles"]:
            self._add_obstacle(item)

        # floating platforms (bars)
        self.float_platforms = []
        for p in self.config.get("float_platforms", []):
            self._add_floating_platform(p)

        self.wind_zones = self.config.get("wind_zones", [])

        self.coins = []
        for (cx, cy) in self.config["coins"]:
            r = self.coin_img.get_rect(center=(cx, cy)) if self.coin_img else pygame.Rect(cx - 12, cy - 12, 24, 24)
            self.coins.append(r)

        self.shadow_bonuses = []
        for (bx, by) in self.config["shadow_bonuses"]:
            r = self.shadow_bonus_img.get_rect(center=(bx, by)) if self.shadow_bonus_img else pygame.Rect(bx - 14, by - 14, 28, 28)
            self.shadow_bonuses.append(r)

        self.checkpoints = self._make_checkpoints()
        self.checkpoint_index = 0

        self.pits = self.config.get("pits", [])
        self.last_checkpoint_x = 150

        self.lasers = self.config["lasers"]
        self._laser_timer = 0
        self._laser_on = True
        self._played_level_complete = False

        self.level_complete = False

        self.boss = None
        self.boss_spawned = False
        self.boss_defeated = False

    # ---------------- NEW: Skip checkpoints (Key 3) ----------------
    def skip_checkpoints(self, player, effects=None, audio=None):
        self.checkpoint_index = len(self.checkpoints)

        if self.checkpoints:
            self.last_checkpoint_x = self.checkpoints[-1].x - 120
        else:
            self.last_checkpoint_x = 150

        # move player safe to end
        player.rect.midbottom = (self.last_checkpoint_x, GROUND_Y)
        player.fx = float(player.rect.x)
        player.fy = float(player.rect.y)
        player.vy = 0
        player.on_ground = True
        player.hitbox = player.rect.inflate(-player.rect.w * 0.55, -player.rect.h * 0.20)

        if effects:
            effects.spawn_text(player.rect.centerx, player.rect.top - 20, "CHECKPOINTS SKIPPED!")

        if self.level_num < 4:
            self.level_complete = True
            if effects:
                effects.spawn_text(player.rect.centerx, player.rect.top - 45, "LEVEL COMPLETE!")
        else:
            # Level 4: spawn boss now (still must defeat)
            self._spawn_boss_if_needed(effects=effects, audio=audio)

    # ---------------------------------------------------------------
    def _load_backgrounds(self):
        if not os.path.isdir(self.city_path):
            return
        preferred_sky = ["Sky.png", "sky.png", "back.png"]
        preferred_road = ["road.png", "road&border.png", "road&lamps.png", "crosswalk.png"]

        for n in preferred_sky:
            img = safe_load(os.path.join(self.city_path, n))
            if img:
                self.sky_img = img
                break
        for n in preferred_road:
            img = safe_load(os.path.join(self.city_path, n))
            if img:
                self.road_img = img
                break

    def _make_checkpoints(self):
        c1 = int(WORLD_LENGTH * 0.33)
        c2 = int(WORLD_LENGTH * 0.66)
        c3 = WORLD_LENGTH - 250
        gate_w, gate_h = 60, 220
        y = (GROUND_Y - gate_h)
        return [
            pygame.Rect(c1, y, gate_w, gate_h),
            pygame.Rect(c2, y, gate_w, gate_h),
            pygame.Rect(c3, y, gate_w, gate_h),
        ]

    def wind_push(self, player) -> float:
        px = player.hitbox.centerx
        py = player.hitbox.centery
        for rect, force in self.wind_zones:
            if rect.collidepoint(px, py):
                return force
        return 0.0

    def _add_obstacle(self, data):
        x, y, w, h = data[:4]
        move_range, move_speed = (data[4], data[5]) if len(data) > 4 else (0, 0)

        rect = pygame.Rect(x, y, w, h)
        img = random.choice(self.obstacle_imgs) if self.obstacle_imgs else None
        if img:
            rect.size = img.get_size()
            rect.bottom = y + h

        solid = rect.inflate(-rect.w * 0.20, -rect.h * 0.10)
        solid.bottom = rect.bottom

        self.obstacles.append({
            "rect": rect,
            "solid": solid,
            "img": img,
            "base_x": rect.x,
            "move_range": move_range,
            "move_speed": move_speed,
            "dir": 1,
            "fx": float(rect.x),
            "prev_x": rect.x,
        })

    def _add_floating_platform(self, data):
        x, y, w, h = data[0], data[1], data[2], data[3]
        ptype = data[4] if len(data) >= 5 else "stable"

        move_range, move_speed = 0, 0
        collapse_ms = 0

        if ptype == "moving" and len(data) >= 7:
            move_range, move_speed = data[5], data[6]
        if ptype == "collapse" and len(data) >= 6:
            collapse_ms = data[5]

        rect = pygame.Rect(x, y, w, h)
        self.float_platforms.append({
            "rect": rect,
            "solid": rect.copy(),
            "type": ptype,
            "base_x": rect.x,
            "move_range": move_range,
            "move_speed": move_speed,
            "dir": 1,
            "fx": float(rect.x),
            "prev_x": rect.x,
            "touched_at": None,
            "collapse_ms": collapse_ms
        })

    def _update_movers(self, dt_ms: int):
        dt = dt_ms / 16.6667

        for ob in self.obstacles:
            ob["prev_x"] = ob["rect"].x
            if ob["move_range"] <= 0:
                continue
            base_x = ob["base_x"]
            rng = ob["move_range"]
            spd = ob["move_speed"]
            ob["fx"] += spd * ob["dir"] * dt
            ob["rect"].x = int(ob["fx"])

            if ob["rect"].x > base_x + rng:
                ob["rect"].x = base_x + rng
                ob["fx"] = float(ob["rect"].x)
                ob["dir"] *= -1
            elif ob["rect"].x < base_x - rng:
                ob["rect"].x = base_x - rng
                ob["fx"] = float(ob["rect"].x)
                ob["dir"] *= -1

            ob["solid"].centerx = ob["rect"].centerx
            ob["solid"].bottom = ob["rect"].bottom

        now = pygame.time.get_ticks()
        for pf in self.float_platforms[:]:
            pf["prev_x"] = pf["rect"].x

            if pf["type"] == "moving" and pf["move_range"] > 0:
                base_x = pf["base_x"]
                rng = pf["move_range"]
                spd = pf["move_speed"]
                pf["fx"] += spd * pf["dir"] * dt
                pf["rect"].x = int(pf["fx"])

                if pf["rect"].x > base_x + rng:
                    pf["rect"].x = base_x + rng
                    pf["fx"] = float(pf["rect"].x)
                    pf["dir"] *= -1
                elif pf["rect"].x < base_x - rng:
                    pf["rect"].x = base_x - rng
                    pf["fx"] = float(pf["rect"].x)
                    pf["dir"] *= -1

                pf["solid"].topleft = pf["rect"].topleft

            if pf["type"] == "collapse" and pf["touched_at"] is not None:
                if now - pf["touched_at"] >= pf["collapse_ms"]:
                    self.float_platforms.remove(pf)

    def _update_lasers(self, dt_ms: int, audio=None):
        self._laser_timer += dt_ms
        prev = self._laser_on

        if self._laser_on and self._laser_timer >= LASER_ON_MS:
            self._laser_on = False
            self._laser_timer = 0
        elif (not self._laser_on) and self._laser_timer >= LASER_OFF_MS:
            self._laser_on = True
            self._laser_timer = 0

        if (not prev) and self._laser_on and audio:
            audio.play_sfx("laser_on.mp3", cooldown_ms=150)

    def _over_pit(self, player) -> bool:
        for pit in self.pits:
            if pit.x <= player.hitbox.centerx <= pit.right:
                return True
        return False

    def _resolve_solids(self, player, effects=None):
        player.on_ground = False

        # ground
        if (not self._over_pit(player)) and player.rect.bottom >= GROUND_Y:
            player.rect.bottom = GROUND_Y
            player.fy = float(player.rect.y)
            player.vy = 0
            player.on_ground = True
            player.hitbox = player.rect.inflate(-player.rect.w * 0.55, -player.rect.h * 0.20)

        # landing (obstacles/platforms)
        if player.vy >= 0:
            for ob in self.obstacles:
                s = ob["solid"]
                if player.prev_hitbox.bottom <= s.top and player.hitbox.bottom >= s.top:
                    if player.hitbox.right > s.left and player.hitbox.left < s.right:
                        dy = player.rect.bottom - player.hitbox.bottom
                        player.rect.bottom = s.top + dy
                        player.fy = float(player.rect.y)
                        player.vy = 0
                        player.on_ground = True
                        player.hitbox = player.rect.inflate(-player.rect.w * 0.55, -player.rect.h * 0.20)
                        if effects:
                            effects.spawn_dust(player.rect.centerx, player.rect.bottom - 6, count=8)

            for pf in self.float_platforms:
                s = pf["solid"]
                if player.prev_hitbox.bottom <= s.top and player.hitbox.bottom >= s.top:
                    if player.hitbox.right > s.left and player.hitbox.left < s.right:
                        dy = player.rect.bottom - player.hitbox.bottom
                        player.rect.bottom = s.top + dy
                        player.fy = float(player.rect.y)
                        player.vy = 0
                        player.on_ground = True
                        player.hitbox = player.rect.inflate(-player.rect.w * 0.55, -player.rect.h * 0.20)

                        if pf["type"] == "collapse" and pf["touched_at"] is None:
                            pf["touched_at"] = pygame.time.get_ticks()

                        if effects:
                            effects.spawn_dust(player.rect.centerx, player.rect.bottom - 6, count=6)

        # side collision obstacles
        for ob in self.obstacles:
            s = ob["solid"]
            if player.hitbox.colliderect(s):
                if player.vx > 0 and player.prev_hitbox.right <= s.left:
                    shift = player.hitbox.right - s.left
                    player.rect.x -= shift
                    player.fx = float(player.rect.x)
                elif player.vx < 0 and player.prev_hitbox.left >= s.right:
                    shift = s.right - player.hitbox.left
                    player.rect.x += shift
                    player.fx = float(player.rect.x)
                player.hitbox = player.rect.inflate(-player.rect.w * 0.55, -player.rect.h * 0.20)

        # side collision platforms
        for pf in self.float_platforms:
            s = pf["solid"]
            if player.hitbox.colliderect(s):
                if player.vx > 0 and player.prev_hitbox.right <= s.left:
                    shift = player.hitbox.right - s.left
                    player.rect.x -= shift
                    player.fx = float(player.rect.x)
                elif player.vx < 0 and player.prev_hitbox.left >= s.right:
                    shift = s.right - player.hitbox.left
                    player.rect.x += shift
                    player.fx = float(player.rect.x)
                player.hitbox = player.rect.inflate(-player.rect.w * 0.55, -player.rect.h * 0.20)

        # carry on moving platform
        if player.on_ground and player.vy == 0:
            for pf in self.float_platforms:
                s = pf["solid"]
                if abs(player.hitbox.bottom - s.top) <= 3 and player.hitbox.right > s.left and player.hitbox.left < s.right:
                    dx = pf["rect"].x - pf["prev_x"]
                    if dx != 0:
                        player.rect.x += dx
                        player.fx = float(player.rect.x)
                        player.hitbox = player.rect.inflate(-player.rect.w * 0.55, -player.rect.h * 0.20)
                    break

    def _respawn_player(self, player, effects=None, msg="RESPAWN", audio=None):
        if audio:
            audio.play_sfx("respawn.mp3", cooldown_ms=120)

        player.rect.midbottom = (self.last_checkpoint_x, GROUND_Y)
        player.fx = float(player.rect.x)
        player.fy = float(player.rect.y)
        player.vy = 0
        player.hitbox = player.rect.inflate(-player.rect.w * 0.55, -player.rect.h * 0.20)
        if effects:
            effects.spawn_text(player.rect.centerx, player.rect.top - 20, msg)

    def _spawn_boss_if_needed(self, effects=None, audio=None):
        if self.level_num != 4:
            return
        if self.boss_spawned:
            return
        if self.checkpoint_index < len(self.checkpoints):
            return

        bx = WORLD_LENGTH - 260
        self.boss = FinalBoss(bx, GROUND_Y)
        self.boss_spawned = True
        self.boss_defeated = False
        if effects:
            effects.spawn_text(bx, GROUND_Y - 260, "FINAL BOSS!")
        if audio:
            audio.play_sfx("boss_spawn.mp3", cooldown_ms=600)

    def _level_config(self, lvl: int):
        coin_y = GROUND_Y - 120
        bonus_y = GROUND_Y - 155
        obs_y = GROUND_Y - 60

        speed = 2 + (lvl - 1)
        vision = 220 + (lvl - 1) * 50

        enemies = []
        step = 980 - lvl * 60
        x = 900
        while x < WORLD_LENGTH - 800:
            patrol = 320 + lvl * 40
            enemies.append({
                "x": x,
                "left": x - patrol,
                "right": x + patrol,
                "speed": speed + (lvl * 0.25),
                "vision_range": vision,
                "vision_height": 140
            })
            x += step

        obstacles = []
        obs_step = 650 - lvl * 30
        ox = 850
        while ox < WORLD_LENGTH - 500:
            obstacles.append((ox, obs_y, 95, 60))
            ox += obs_step

        coins = []
        coin_step = 240 - lvl * 8
        cx = 650
        while cx < WORLD_LENGTH - 650:
            coins.append((cx, coin_y))
            cx += coin_step

        bonuses = [
            (int(WORLD_LENGTH * 0.33) + 100, bonus_y),
            (int(WORLD_LENGTH * 0.66) + 100, bonus_y),
            (WORLD_LENGTH - 500, bonus_y),
        ]
        bonuses = bonuses[:min(3, 1 + lvl // 2)]

        lasers = []
        if lvl >= 2:
            lasers.append(pygame.Rect(int(WORLD_LENGTH * 0.25), GROUND_Y - 140, 220, 18))

        pits = []
        pits.append(pygame.Rect(int(WORLD_LENGTH * 0.18), GROUND_Y - 10, 220, 30))
        if lvl >= 3:
            pits.append(pygame.Rect(int(WORLD_LENGTH * 0.52), GROUND_Y - 10, 260, 30))

        platforms = []
        px = 1200
        y1 = GROUND_Y - 170
        y2 = GROUND_Y - 240
        while px < WORLD_LENGTH - 1100:
            w = random.choice([140, 160, 180])
            h = 18
            yy = y1 if (px // 400) % 2 == 0 else y2
            platforms.append((px, yy, w, h, "stable"))
            px += 520 - lvl * 20

        if lvl >= 2:
            platforms.append((int(WORLD_LENGTH * 0.36), GROUND_Y - 220, 160, 18, "moving", 120, 2.2))
        if lvl >= 3:
            platforms.append((int(WORLD_LENGTH * 0.58), GROUND_Y - 260, 180, 18, "moving", 150, 2.6))
        if lvl >= 3:
            platforms.append((WORLD_LENGTH - 1400, GROUND_Y - 260, 170, 18, "collapse", 900))

        return {
            "enemies": enemies,
            "obstacles": obstacles,
            "coins": coins,
            "shadow_bonuses": bonuses,
            "lasers": lasers,
            "pits": pits,
            "float_platforms": platforms,
            "wind_zones": []
        }

    def update(self, player, effects=None, dt_ms: int = 16, audio=None):
        self._update_movers(dt_ms)
        self._update_lasers(dt_ms, audio=audio)

        for drone in self.enemies:
            drone.update(dt_ms)

        push = self.wind_push(player)
        if push != 0.0:
            player.fx += push * (dt_ms / 16.6667)
            player.rect.x = int(player.fx)
            player.hitbox = player.rect.inflate(-player.rect.w * 0.55, -player.rect.h * 0.20)

        self._resolve_solids(player, effects)

        for c in self.coins[:]:
            if player.hitbox.colliderect(c):
                self.coins.remove(c)
                player.add_coin(1)
                if audio:
                    audio.play_sfx("coin_collect.mp3", cooldown_ms=40)
                if effects:
                    effects.spawn_text(c.centerx, c.centery - 18, "+1")

        for b in self.shadow_bonuses[:]:
            if player.hitbox.colliderect(b):
                self.shadow_bonuses.remove(b)
                player.add_shadow_bonus(1)
                if audio:
                    audio.play_sfx("shadow_collect.mp3", cooldown_ms=60)
                if effects:
                    effects.spawn_text(b.centerx, b.centery - 18, "+Shadow")

        for drone in self.enemies:
            if drone.check_detection(player.hitbox, player.hidden, dt_ms):
                if drone.just_detected and audio:
                    audio.play_sfx("drone_detected.mp3", cooldown_ms=400)
                self._respawn_player(player, effects, msg="DETECTED!", audio=audio)
                return

        if self._laser_on and (not player.shadow_active):
            for lz in self.lasers:
                if player.hitbox.colliderect(lz):
                    if audio:
                        audio.play_sfx("laser_hit.mp3", cooldown_ms=250)
                    self._respawn_player(player, effects, msg="LASER!", audio=audio)
                    return

        if self.checkpoint_index < len(self.checkpoints):
            gate = self.checkpoints[self.checkpoint_index]
            if player.hitbox.colliderect(gate):
                self.checkpoint_index += 1
                self.last_checkpoint_x = gate.x - 120
                if audio:
                    audio.play_sfx("checkpoint.mp3", cooldown_ms=250)
                if effects:
                    effects.spawn_text(gate.centerx, gate.top + 30, "CHECKPOINT!")

        self._spawn_boss_if_needed(effects=effects, audio=audio)

        if self.level_num == 4 and self.boss_spawned and self.boss and (not self.boss_defeated):
            self.boss.update(dt_ms, player.hitbox)

            if player.attack_active():
                if player.attack_hitbox().colliderect(self.boss.rect):
                    if self.boss.register_strike():
                        if audio:
                            audio.play_sfx("boss_hit.mp3", cooldown_ms=120)
                        if effects:
                            effects.spawn_spark(self.boss.rect.centerx, self.boss.rect.centery, count=14)
                            effects.spawn_text(self.boss.rect.centerx, self.boss.rect.top - 15, "HIT!")

            if self.boss.boss_attack_active() and (not player.shadow_active):
                if self.boss.attack_hitbox().colliderect(player.hitbox):
                    if audio:
                        audio.play_sfx("player_hit.mp3", cooldown_ms=250)
                    self._respawn_player(player, effects, msg="BOSS HIT!", audio=audio)
                    return

            if self.boss.is_dead:
                self.boss_defeated = True
                self.level_complete = True
                if effects:
                    effects.spawn_text(self.boss.rect.centerx, self.boss.rect.top - 30, "BOSS DEFEATED!")
                if audio:
                    audio.play_sfx("boss_dead.mp3", cooldown_ms=600)

        if self.level_num < 4:
            if self.checkpoint_index >= len(self.checkpoints):
                self.level_complete = True

        if self.level_complete and (not self._played_level_complete):
            self._played_level_complete = True
            if audio:
                audio.play_sfx("level_complete.mp3", cooldown_ms=600)

    def draw(self, screen, camera_x: int):
        if self.sky_img:
            sky = pygame.transform.scale(self.sky_img, (self.w, self.h))
            screen.blit(sky, (0, 0))
        else:
            screen.fill((10, 10, 18))

        if self.road_img:
            road = self.road_img
            y = GROUND_Y - road.get_height()
            x = -(camera_x % road.get_width())
            while x < self.w:
                screen.blit(road, (x, y))
                x += road.get_width()

        for i, g in enumerate(self.checkpoints):
            gx = g.x - camera_x
            if -g.w <= gx <= self.w:
                active = i < self.checkpoint_index
                pole_x = gx + g.w // 2
                pole_top = g.y + 40
                pole_bot = GROUND_Y
                pygame.draw.line(screen, (230, 230, 230), (pole_x, pole_top), (pole_x, pole_bot), 4)
                flag_w, flag_h = 42, 22
                flag_y = pole_top + 10
                flag_x = pole_x
                flag_col = (0, 220, 180) if active else (200, 200, 200)
                pygame.draw.rect(screen, flag_col, (flag_x, flag_y, flag_w, flag_h), border_radius=4)
                pygame.draw.rect(screen, (0, 0, 0), (flag_x, flag_y, flag_w, flag_h), 2, border_radius=4)

        for lz in self.lasers:
            x = lz.x - camera_x
            if -lz.w <= x <= self.w:
                if self._laser_on:
                    pygame.draw.rect(screen, (255, 60, 60), (x, lz.y, lz.w, lz.h))
                else:
                    pygame.draw.rect(screen, (140, 140, 140), (x, lz.y, lz.w, lz.h), 1)

        for pf in self.float_platforms:
            r = pf["rect"]
            rx = r.x - camera_x
            if -r.w <= rx <= self.w:
                pygame.draw.rect(screen, (40, 40, 55), (rx, r.y, r.w, r.h), border_radius=6)
                pygame.draw.rect(screen, (200, 200, 220), (rx, r.y, r.w, r.h), 2, border_radius=6)

        for ob in self.obstacles:
            r = ob["rect"]
            img = ob["img"]
            if img:
                screen.blit(img, (r.x - camera_x, r.y))
            else:
                pygame.draw.rect(screen, (150, 50, 200), (r.x - camera_x, r.y, r.w, r.h))

        for c in self.coins:
            if self.coin_img:
                screen.blit(self.coin_img, (c.x - camera_x, c.y))

        for b in self.shadow_bonuses:
            if self.shadow_bonus_img:
                screen.blit(self.shadow_bonus_img, (b.x - camera_x, b.y))

        for drone in self.enemies:
            drone.draw_radar(screen, camera_x)
            screen.blit(drone.image, (drone.rect.x - camera_x, drone.rect.y))
            drone.draw_alert(screen, camera_x)

        if self.boss_spawned and self.boss:
            screen.blit(self.boss.image, (self.boss.rect.x - camera_x, self.boss.rect.y))
