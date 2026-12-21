import pygame
from settings import *
from entity import Entity
from shapes import draw_player


class Player(Entity):

    def __init__(self, x, y):
        super().__init__(x, y, size=36, speed=4, color=WHITE,
                         max_hp=PLAYER_MAX_HP, invuln_frames=45)
        self.facing = pygame.Vector2(0, 1)
        self.velocity = pygame.Vector2(0, 0)   # current movement (used by enemy aim prediction)
        self.attack_timer = 0                  # > 0 while the sword hitbox is active
        self.attack_cooldown = 0               # > 0 while waiting to swing again
        self.hit_this_swing = []               # enemies already hit (one hit per swing)

        self.sneaking = False                  # holding C: slower and much quieter

        #  DODGE ROLL
        self.move_direction = pygame.Vector2(0, 0)   # arrow keys held last frame
        self.roll_direction = pygame.Vector2(0, 0)
        self.roll_timer = 0                    # > 0 while rolling
        self.roll_cooldown = 0                 # > 0 while waiting to roll again
        self.trail = []                        # recent positions for the afterimage

    @property
    def rolling(self):
        return self.roll_timer > 0

    @property
    def dodging(self):
        """True during the invulnerable part of a roll (the start, not the recovery)."""
        return self.roll_timer > ROLL_FRAMES - ROLL_IFRAMES

    def start_attack(self):
        if self.alive and self.attack_cooldown == 0 and not self.rolling:
            self.attack_timer = PLAYER_ATTACK_DURATION
            self.attack_cooldown = PLAYER_ATTACK_COOLDOWN
            self.hit_this_swing = []

    def start_roll(self):
        """Dash in the direction you're moving (or facing, if standing still)."""
        if not self.alive or self.rolling or self.roll_cooldown > 0:
            return
        if self.move_direction.length() > 0:
            self.roll_direction = pygame.Vector2(self.move_direction)
        else:
            self.roll_direction = pygame.Vector2(self.facing)
        self.facing = pygame.Vector2(self.roll_direction)
        self.roll_timer = ROLL_FRAMES
        self.roll_cooldown = ROLL_COOLDOWN
        self.attack_timer = 0                  # rolling cancels a swing

    def take_damage(self, amount, source_pos):
        if self.dodging:
            return False                       # rolled through the hit
        return super().take_damage(amount, source_pos)

    def attack_rect(self):
        """Sword hitbox: a square just in front of the player."""
        c = self.center + self.facing * 38
        return pygame.Rect(c.x - 22, c.y - 22, 44, 44)

    def update(self, keys, world):
        self.update_physics(world.walls)

        if self.attack_cooldown > 0:
            self.attack_cooldown -= 1
        if self.roll_cooldown > 0:
            self.roll_cooldown -= 1

        if not self.alive:
            self.velocity = pygame.Vector2(0, 0)
            self.sneaking = False
            self.roll_timer = 0
            self.trail = []
            return

        #  MOVEMENT INPUT (arrow keys)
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
        self.move_direction = direction
        self.sneaking = keys[pygame.K_c]

        #  ROLL (overrides normal movement)
        if self.rolling:
            self.roll_timer -= 1
            self.trail.append(self.rect.copy())
            self.trail = self.trail[-ROLL_TRAIL:]
            self.velocity = self.roll_direction * ROLL_SPEED
            self.move(self.velocity.x, self.velocity.y, world.walls)
            return

        #  NORMAL MOVEMENT
        if self.trail:
            self.trail.pop(0)                  # let the afterimage fade out
        if direction.length() > 0:
            self.facing = direction
        speed = SNEAK_SPEED if self.sneaking else self.speed
        self.velocity = direction * speed
        self.move(self.velocity.x, self.velocity.y, world.walls)

        #  ATTACK
        if self.attack_timer > 0:
            self.attack_timer -= 1
            hitbox = self.attack_rect()
            for enemy in world.enemies:
                if enemy not in self.hit_this_swing and hitbox.colliderect(enemy.rect):
                    if enemy.take_damage(PLAYER_DAMAGE, self.center):
                        self.hit_this_swing.append(enemy)

    def draw(self, screen):
        #  AFTERIMAGE TRAIL (older = fainter)
        for i, rect in enumerate(self.trail):
            alpha = int(120 * (i + 1) / (len(self.trail) + 1))
            ghost = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.circle(ghost, (*ROLL_COLOR, alpha), (rect.width // 2, rect.height // 2), 16)
            screen.blit(ghost, rect.topleft)

        #  BODY (light blue while invulnerable, dimmer while sneaking)
        if self.dodging:
            color = ROLL_COLOR
        elif self.sneaking:
            color = self.body_color(SNEAK_COLOR)
        else:
            color = self.body_color()
        draw_player(screen, self.center, self.facing, color)

        if self.attack_timer > 0:
            pygame.draw.rect(screen, YELLOW, self.attack_rect(), 2)

        #  ROLL COOLDOWN BAR (under the player, only while recharging)
        if self.alive and self.roll_cooldown > 0:
            ratio = 1 - self.roll_cooldown / ROLL_COOLDOWN
            bar = pygame.Rect(self.rect.x, self.rect.bottom + 4, self.rect.width, 3)
            pygame.draw.rect(screen, (50, 50, 70), bar)
            pygame.draw.rect(screen, ROLL_COLOR, (bar.x, bar.y, bar.width * ratio, bar.height))