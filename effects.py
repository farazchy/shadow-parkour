import pygame
import random
import math


class AfterImage:
    def __init__(self, img, x, y, life=14):
        self.img = img.copy()
        self.x = x
        self.y = y
        self.life = life
        self.max_life = life

    def alive(self):
        return self.life > 0

    def update(self):
        self.life -= 1

    def draw(self, screen, camera_x):
        alpha = max(0, min(255, int(255 * (self.life / self.max_life))))
        img = self.img.copy()
        img.set_alpha(alpha)
        screen.blit(img, (self.x - camera_x, self.y))


class Spark:
    def __init__(self, x, y, color=(255, 255, 120)):
        self.x = float(x)
        self.y = float(y)
        a = random.uniform(0, math.tau)
        spd = random.uniform(1.6, 5.2)
        self.vx = math.cos(a) * spd
        self.vy = math.sin(a) * spd
        self.life = random.randint(12, 22)
        self.color = color

    def alive(self):
        return self.life > 0

    def update(self):
        self.life -= 1
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.18
        self.vx *= 0.98

    def draw(self, screen, camera_x):
        pygame.draw.circle(screen, self.color, (int(self.x - camera_x), int(self.y)), 2)


class Dust:
    def __init__(self, x, y):
        self.x = float(x + random.randint(-10, 10))
        self.y = float(y + random.randint(-2, 2))
        self.vx = random.uniform(-1.2, 1.2)
        self.vy = random.uniform(-1.0, -2.8)
        self.life = random.randint(10, 18)

    def alive(self):
        return self.life > 0

    def update(self):
        self.life -= 1
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.14
        self.vx *= 0.97

    def draw(self, screen, camera_x):
        pygame.draw.circle(screen, (170, 170, 170), (int(self.x - camera_x), int(self.y)), 2)


class FloatingText:
    def __init__(self, x, y, text, lifetime_ms=650):
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(0, -0.55)
        self.text = str(text)
        self.lifetime_ms = lifetime_ms
        self.spawn = pygame.time.get_ticks()

    def alive(self):
        return pygame.time.get_ticks() - self.spawn < self.lifetime_ms

    def update(self, dt_ms: int):
        self.pos += self.vel * (dt_ms / 16.6667)

    def draw(self, screen, camera_x, font):
        img = font.render(self.text, True, (255, 255, 255))
        screen.blit(img, (int(self.pos.x - camera_x), int(self.pos.y)))


class EffectManager:
    def __init__(self):
        self.afterimages = []
        self.particles = []
        self.dust = []
        self.texts = []

    def add_afterimage(self, img, x, y):
        self.afterimages.append(AfterImage(img, x, y))

    def spawn_spark(self, x, y, color=(255, 255, 120), count=10):
        for _ in range(count):
            self.particles.append(Spark(x, y, color))

    def spawn_dust(self, x, y, count=10):
        for _ in range(count):
            self.dust.append(Dust(x, y))

    def spawn_text(self, x, y, text):
        self.texts.append(FloatingText(x, y, text))

    def update(self, dt_ms: int):
        for a in self.afterimages:
            a.update()
        for p in self.particles:
            p.update()
        for d in self.dust:
            d.update()
        for t in self.texts:
            t.update(dt_ms)

        self.afterimages = [a for a in self.afterimages if a.alive()]
        self.particles = [p for p in self.particles if p.alive()]
        self.dust = [d for d in self.dust if d.alive()]
        self.texts = [t for t in self.texts if t.alive()]

    def draw(self, screen, camera_x, font):
        for a in self.afterimages:
            a.draw(screen, camera_x)
        for p in self.particles:
            p.draw(screen, camera_x)
        for d in self.dust:
            d.draw(screen, camera_x)
        for t in self.texts:
            t.draw(screen, camera_x, font)
