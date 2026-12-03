import pygame

class ShadowZone:
    def __init__(self, rect: pygame.Rect):
        self.rect = rect

    def draw_debug(self, surface, camera_x: int):
        overlay = pygame.Surface((self.rect.width, self.rect.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        surface.blit(overlay, (self.rect.x - camera_x, self.rect.y))
