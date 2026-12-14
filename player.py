import pygame
from settings import *
from entity import Entity


class Player(Entity):

    def __init__(self, x, y):
        super().__init__(x, y, size=36, speed=4, color=WHITE,
                         max_hp=PLAYER_MAX_HP, invuln_frames=45)
        self.facing = pygame.Vector2(0, 1)
        self.velocity = pygame.Vector2(0, 0)   # current movement (used by enemy aim prediction)
        self.attack_timer = 0                  # > 0 while the sword hitbox is active
        self.attack_cooldown = 0               # > 0 while waiting to swing again
        self.hit_this_swing = []               # enemies already hit (one hit per swing)

    def start_attack(self):
        if self.alive and self.attack_cooldown == 0:
            self.attack_timer = PLAYER_ATTACK_DURATION
            self.attack_cooldown = PLAYER_ATTACK_COOLDOWN
            self.hit_this_swing = []

    def attack_rect(self):
        """Sword hitbox: a square just in front of the player."""
        c = self.center + self.facing * 38
        return pygame.Rect(c.x - 22, c.y - 22, 44, 44)

    def update(self, keys, world):
        self.update_physics(world.walls)

        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1

        if not self.alive:
            self.velocity = pygame.Vector2(0, 0)
            return

        #  MOVEMENT (arrow keys)
        direction = pygame.Vector2(0, 0)
        if keys[pygame.K_UP]:
            direction.y -= 1
        if keys[pygame.K_DOWN]:
            direction.y += 1
        if keys[pygame.K_LEFT]:
            direction.x -= 1
        if keys[pygame.K_RIGHT]:
            direction.x += 1

        if direction.length() > 0:
            direction = direction.normalize()
            self.facing = direction

        self.velocity = direction * self.speed
        self.move(direction.x * self.speed, direction.y * self.speed, world.walls)

        #  ATTACK
        if self.attack_timer > 0:
            self.attack_timer -= 1
            hitbox = self.attack_rect()
            for enemy in world.enemies:
                if enemy not in self.hit_this_swing and hitbox.colliderect(enemy.rect):
                    if enemy.take_damage(PLAYER_DAMAGE, self.center):
                        self.hit_this_swing.append(enemy)

    def draw(self, screen):
        super().draw(screen)
        if self.attack_timer > 0:
            pygame.draw.rect(screen, YELLOW, self.attack_rect(), 2)