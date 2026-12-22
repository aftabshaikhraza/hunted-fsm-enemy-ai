import pygame
from settings import *


class Entity:
    """Base class for anything that moves: the player and all enemies.
    Handles movement, wall collision, health, damage and knockback."""

    def __init__(self, x, y, size, speed, color, max_hp, invuln_frames):
        self.pos = pygame.Vector2(x, y)               # exact position (decimals allowed)
        self.rect = pygame.Rect(x, y, size, size)     # hitbox used for collision and drawing
        self.speed = speed
        self.color = color

        #  HEALTH
        self.max_hp = max_hp
        self.hp = max_hp
        self.invuln_frames = invuln_frames            # frames of protection after being hit
        self.invuln_timer = 0

        #  KNOCKBACK
        self.knockback = pygame.Vector2(0, 0)

        #  HITS THIS FRAME (main.py turns these into sparks and damage numbers)
        self.damage_taken = []

    @property
    def center(self):
        """Center point of the entity. AI uses this for distance checks."""
        return pygame.Vector2(self.rect.center)

    @property
    def alive(self):
        return self.hp > 0

    def move(self, dx, dy, walls):
        """Move by (dx, dy) without going through walls.
        Moving one axis at a time lets the entity slide along walls."""

        #  X AXIS
        self.pos.x += dx
        self.rect.x = round(self.pos.x)
        for wall in walls:
            if self.rect.colliderect(wall):
                if dx > 0:
                    self.rect.right = wall.left
                elif dx < 0:
                    self.rect.left = wall.right
                self.pos.x = self.rect.x

        #  Y AXIS
        self.pos.y += dy
        self.rect.y = round(self.pos.y)
        for wall in walls:
            if self.rect.colliderect(wall):
                if dy > 0:
                    self.rect.bottom = wall.top
                elif dy < 0:
                    self.rect.top = wall.bottom
                self.pos.y = self.rect.y

    def take_damage(self, amount, source_pos):
        """Apply damage and push away from the source. Returns True if the hit landed."""
        if self.invuln_timer > 0 or not self.alive:
            return False

        self.hp = max(0, self.hp - amount)
        self.invuln_timer = self.invuln_frames
        self.damage_taken.append(amount)

        push = self.center - pygame.Vector2(source_pos)
        if push.length() > 0:
            self.knockback = push.normalize() * 8
        return True

    def update_physics(self, walls):
        """Count down invulnerability and apply knockback (fades out each frame)."""
        if self.invuln_timer > 0:
            self.invuln_timer -= 1

        if self.knockback.length() > 0.3:
            self.move(self.knockback.x, self.knockback.y, walls)
            self.knockback *= 0.8
        else:
            self.knockback = pygame.Vector2(0, 0)

    def body_color(self, color=None):
        """The color to draw with: flickers to HIT_FLASH right after being hit."""
        if self.invuln_timer > 0 and (self.invuln_timer // 4) % 2 == 0:
            return HIT_FLASH
        return color if color is not None else self.color

    def draw(self, screen):
        pygame.draw.rect(screen, self.body_color(), self.rect)

    def draw_health_bar(self, screen):
        ratio = self.hp / self.max_hp
        bar = pygame.Rect(self.rect.x, self.rect.top - 9, self.rect.width, 5)
        pygame.draw.rect(screen, HP_BG, bar)
        pygame.draw.rect(screen, HP_FG, (bar.x, bar.y, bar.width * ratio, bar.height))