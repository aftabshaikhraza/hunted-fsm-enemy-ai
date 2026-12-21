import pygame
from settings import *


class Projectile:
    """A shot fired by a ranged enemy. Stops at walls and damages the player."""

    def __init__(self, pos, direction, speed, damage):
        self.pos = pygame.Vector2(pos)
        self.velocity = direction.normalize() * speed
        self.damage = damage
        self.life = 180            # frames before it disappears on its own
        self.alive = True

    @property
    def rect(self):
        return pygame.Rect(self.pos.x - 5, self.pos.y - 5, 10, 10)

    def update(self, world):
        self.pos += self.velocity
        self.life -= 1
        if self.life <= 0:
            self.alive = False
            return

        # Hit a wall
        for wall in world.walls:
            if wall.colliderect(self.rect):
                self.alive = False
                return

        # Hit the player (a dodge roll passes straight through)
        player = world.player
        if player.alive and not player.dodging and player.rect.colliderect(self.rect):
            player.take_damage(self.damage, self.pos)
            self.alive = False

    def draw(self, screen):
        pygame.draw.circle(screen, PROJECTILE_COLOR, self.pos, 5)