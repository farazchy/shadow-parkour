import os
import sys
import pygame

from settings import (
    WIDTH, HEIGHT, FPS, TITLE, GROUND_Y, WORLD_LENGTH, CAMERA_LERP, BASE_DIR
)
from player import Player
from level import Level
from effects import EffectManager
from audio import AudioManager


TITLE_SCREENS_DIR = os.path.join(BASE_DIR, "Title screns")


def load_screen_image(filename: str):
    path = os.path.join(TITLE_SCREENS_DIR, filename)
    if not os.path.exists(path):
        return None
    return pygame.image.load(path).convert_alpha()


def scaled(img):
    if img is None:
        s = pygame.Surface((WIDTH, HEIGHT))
        s.fill((0, 0, 0))
        return s
    return pygame.transform.smoothscale(img, (WIDTH, HEIGHT))


def rect_from_pct(x1, y1, x2, y2):
    return pygame.Rect(int(WIDTH * x1), int(HEIGHT * y1), int(WIDTH * (x2 - x1)), int(HEIGHT * (y2 - y1)))


HOME_START = rect_from_pct(0.52, 0.40, 0.88, 0.52)
HOME_LEVELS = rect_from_pct(0.52, 0.54, 0.88, 0.66)
HOME_EXIT = rect_from_pct(0.52, 0.68, 0.88, 0.80)

LVL_CITY1 = rect_from_pct(0.08, 0.28, 0.49, 0.60)
LVL_CITY2 = rect_from_pct(0.51, 0.28, 0.92, 0.60)
LVL_CITY3 = rect_from_pct(0.08, 0.62, 0.49, 0.94)
LVL_CITY4 = rect_from_pct(0.51, 0.62, 0.92, 0.94)

INTRO_PLAY = rect_from_pct(0.38, 0.78, 0.62, 0.92)

INTRO_IMAGE = {
    1: "city one play option.png",
    2: "city two start.png",
    3: "city three start.png",
    4: "city four start.png",
}

MENU_MUSIC = "menu_theme.mp3"
GAME_MUSIC = {
    1: "game_city1.mp3",
    2: "game_city2.mp3",
    3: "game_city3.mp3",
    4: "game_city4.mp3",
}

SFX_HOVER = "ui_hover.mp3"
SFX_CLICK = "ui_click.mp3"


def draw_hover(screen, r: pygame.Rect, active: bool):
    if not active:
        return
    s = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
    s.fill((255, 255, 255, 18))
    screen.blit(s, (r.x, r.y))
    pygame.draw.rect(screen, (255, 255, 255), r, 2, border_radius=10)


def draw_text(screen, text, x, y, size=22):
    font = pygame.font.SysFont("arial", size, bold=True)
    img = font.render(text, True, (255, 255, 255))
    screen.blit(img, (x, y))


def reset_game(level_num: int):
    level = Level(level_num, WIDTH, HEIGHT)
    player = Player(150, GROUND_Y)
    camera_x = 0.0
    effects = EffectManager()
    return level, player, camera_x, effects


def hovered_button_id(state: str, mouse_pos):
    if state == "HOME":
        if HOME_START.collidepoint(mouse_pos): return "HOME_START"
        if HOME_LEVELS.collidepoint(mouse_pos): return "HOME_LEVELS"
        if HOME_EXIT.collidepoint(mouse_pos): return "HOME_EXIT"
    elif state == "LEVELS":
        if LVL_CITY1.collidepoint(mouse_pos): return "LVL1"
        if LVL_CITY2.collidepoint(mouse_pos): return "LVL2"
        if LVL_CITY3.collidepoint(mouse_pos): return "LVL3"
        if LVL_CITY4.collidepoint(mouse_pos): return "LVL4"
    elif state == "INTRO":
        if INTRO_PLAY.collidepoint(mouse_pos): return "INTRO_PLAY"
    return None


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()

    audio = AudioManager(BASE_DIR)

    home_img = scaled(load_screen_image("homepage.png"))
    levels_img = scaled(load_screen_image("levels.png"))
    intro_imgs = {k: scaled(load_screen_image(v)) for k, v in INTRO_IMAGE.items()}

    state = "HOME"
    pending_level = 1

    level_num = 1
    level, player, camera_x, effects = reset_game(level_num)

    last_hover = None
    running = True

    while running:
        dt_ms = clock.tick(FPS)
        mouse_pos = pygame.mouse.get_pos()

        if state in ("HOME", "LEVELS", "INTRO"):
            audio.play_music(MENU_MUSIC)
        elif state == "GAME":
            audio.play_music(GAME_MUSIC.get(level_num, MENU_MUSIC))

        hover_id = hovered_button_id(state, mouse_pos)
        if hover_id != last_hover and hover_id is not None:
            audio.play_sfx(SFX_HOVER, cooldown_ms=70)
        last_hover = hover_id

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if state == "HOME":
                if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    mx, my = event.pos
                    if HOME_START.collidepoint((mx, my)):
                        audio.play_sfx(SFX_CLICK)
                        pending_level = 1
                        state = "INTRO"
                    elif HOME_LEVELS.collidepoint((mx, my)):
                        audio.play_sfx(SFX_CLICK)
                        state = "LEVELS"
                    elif HOME_EXIT.collidepoint((mx, my)):
                        audio.play_sfx(SFX_CLICK)
                        running = False

            elif state == "LEVELS":
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    audio.play_sfx(SFX_CLICK)
                    state = "HOME"
                if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    mx, my = event.pos
                    if LVL_CITY1.collidepoint((mx, my)):
                        audio.play_sfx(SFX_CLICK)
                        pending_level = 1
                        state = "INTRO"
                    elif LVL_CITY2.collidepoint((mx, my)):
                        audio.play_sfx(SFX_CLICK)
                        pending_level = 2
                        state = "INTRO"
                    elif LVL_CITY3.collidepoint((mx, my)):
                        audio.play_sfx(SFX_CLICK)
                        pending_level = 3
                        state = "INTRO"
                    elif LVL_CITY4.collidepoint((mx, my)):
                        audio.play_sfx(SFX_CLICK)
                        pending_level = 4
                        state = "INTRO"

            elif state == "INTRO":
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    audio.play_sfx(SFX_CLICK)
                    state = "HOME"
                if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    mx, my = event.pos
                    if INTRO_PLAY.collidepoint((mx, my)):
                        audio.play_sfx(SFX_CLICK)
                        level_num = pending_level
                        level, player, camera_x, effects = reset_game(level_num)
                        state = "GAME"

            elif state == "GAME":
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        audio.play_sfx(SFX_CLICK)
                        state = "HOME"

                    if event.key == pygame.K_r:
                        audio.play_sfx(SFX_CLICK)
                        level, player, camera_x, effects = reset_game(level_num)

                    if event.key == pygame.K_k:
                        player.activate_shadow(audio=audio)

                    # ✅ Press 7: Skip to next level immediately
                    if event.key == pygame.K_7:
                        audio.play_sfx(SFX_CLICK)
                        if level_num < 4:
                            pending_level = level_num + 1
                            state = "INTRO"

                    # ✅ Press 3: Skip checkpoints
                    if event.key == pygame.K_3:
                        audio.play_sfx(SFX_CLICK)
                        level.skip_checkpoints(player, effects=effects, audio=audio)

                    # Continue only if level complete
                    if event.key == pygame.K_RETURN and level.level_complete:
                        if level_num < 4:
                            pending_level = level_num + 1
                            state = "INTRO"

        if state == "HOME":
            screen.blit(home_img, (0, 0))
            draw_hover(screen, HOME_START, HOME_START.collidepoint(mouse_pos))
            draw_hover(screen, HOME_LEVELS, HOME_LEVELS.collidepoint(mouse_pos))
            draw_hover(screen, HOME_EXIT, HOME_EXIT.collidepoint(mouse_pos))
            pygame.display.flip()
            continue

        if state == "LEVELS":
            screen.blit(levels_img, (0, 0))
            draw_hover(screen, LVL_CITY1, LVL_CITY1.collidepoint(mouse_pos))
            draw_hover(screen, LVL_CITY2, LVL_CITY2.collidepoint(mouse_pos))
            draw_hover(screen, LVL_CITY3, LVL_CITY3.collidepoint(mouse_pos))
            draw_hover(screen, LVL_CITY4, LVL_CITY4.collidepoint(mouse_pos))
            pygame.display.flip()
            continue

        if state == "INTRO":
            img = intro_imgs.get(pending_level)
            if img is None:
                img = pygame.Surface((WIDTH, HEIGHT))
                img.fill((0, 0, 0))
            screen.blit(img, (0, 0))
            draw_hover(screen, INTRO_PLAY, INTRO_PLAY.collidepoint(mouse_pos))
            pygame.display.flip()
            continue

        keys = pygame.key.get_pressed()

        if not level.level_complete:
            player.update(keys, dt_ms, effects=effects, audio=audio)
            level.update(player, effects=effects, dt_ms=dt_ms, audio=audio)

            target = max(0, player.rect.centerx - WIDTH * 0.33)
            target = min(target, WORLD_LENGTH - WIDTH)
            camera_x += (target - camera_x) * CAMERA_LERP

        is_running = player.on_ground and abs(player.vx) > 0.1 and (not level.level_complete)
        audio.loop_sfx("run_loop.mp3", enable=is_running)

        effects.update(dt_ms)

        level.draw(screen, int(camera_x))
        ui_font = pygame.font.SysFont("arial", 18, bold=True)
        effects.draw(screen, int(camera_x), ui_font)
        screen.blit(player.image, (player.rect.x - int(camera_x), player.rect.y))

        draw_text(screen, f"LEVEL {level_num} - {level.city_name}", 20, 15, 24)
        draw_text(screen, "ESC: Menu | SPACE: Jump | K: Shadow | R: Restart", 20, 45, 18)
        draw_text(screen, "A: Attack | S: NewAttack | D: NewNewAttack | F: Protect", 20, 65, 18)
        draw_text(screen, "7: Skip Level | 3: Skip Checkpoints", 20, 85, 18)

        draw_text(screen, f"Coins: {player.coins_total}", 20, 112, 20)
        draw_text(screen, f"Shadow: {player.shadow_charges}", 20, 137, 20)
        draw_text(screen, f"Checkpoints: {level.checkpoint_index}/{len(level.checkpoints)}", 20, 162, 20)

        if level.level_num == 4 and level.boss_spawned and level.boss and (not level.boss_defeated):
            draw_text(screen, f"FINAL BOSS LIVES: {level.boss.lives}", 20, 190, 22)

        if player.shadow_active:
            draw_text(screen, "SHADOW ACTIVE", 20, 215, 20)

        if level.level_complete:
            draw_text(screen, "LEVEL COMPLETE!", 360, 220, 36)
            if level_num < 4:
                draw_text(screen, "Press ENTER to Continue", 360, 270, 24)
            else:
                draw_text(screen, "YOU FINISHED ALL LEVELS!", 300, 270, 24)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
