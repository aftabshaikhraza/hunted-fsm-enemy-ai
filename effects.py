import random
import pygame
from settings import *

#  GAME FEEL
# Purely visual feedback: screen shake, hit sparks, death bursts and floating
# damage numbers. Nothing here changes gameplay or the AI.

SHAKE_DECAY = 0.85              # shake strength is multiplied by this every frame
PLAYER_HIT_SHAKE = 7            # pixels of shake when the player gets hit
ENEMY_HIT_SHAKE = 2.5           # smaller shake when you hit an enemy
DEATH_SHAKE = 5                 # extra shake when something dies
NUMBER_LIFE = 45                # frames a damage number stays on screen
PLAYER_DAMAGE_COLOR = (255, 90, 90)
ENEMY_DAMAGE_COLOR = (255, 255, 255)


class Particle:
    def __init__(self, pos, velocity, color, size, life):
        self.pos = pygame.Vector2(pos)
        self.velocity = pygame.Vector2(velocity)
        self.color = color
        self.size = size
        self.life = life
        self.max_life = life

    def update(self):
        self.pos += self.velocity
        self.velocity *= 0.88           # friction: sparks slow down quickly
        self.life -= 1

    def draw(self, surface):
        radius = self.size * self.life / self.max_life      # shrink as it fades
        if radius >= 0.5:
            pygame.draw.circle(surface, self.color, self.pos, radius)


class DamageNumber:
    def __init__(self, pos, text, color, font):
        self.pos = pygame.Vector2(pos)
        self.image = font.render(text, True, color)
        self.life = NUMBER_LIFE

    def update(self):
        self.pos.y -= 0.7               # float upward
        self.life -= 1

    def draw(self, surface):
        self.image.set_alpha(int(255 * min(1, self.life / (NUMBER_LIFE * 0.5))))
        surface.blit(self.image, self.image.get_rect(center=self.pos))


class Effects:
    """Owned by the World. Main calls hit() for every landed hit, update() every
    frame while playing, draw() on the map, and offset() to shake the view."""

    def __init__(self):
        self.particles = []
        self.numbers = []
        self.trauma = 0.0               # current shake strength in pixels
        self.current_offset = (0, 0)
        self.font = None                # created on first use (needs pygame.init)
        self.big_font = None

    #  TRIGGERS

    def shake(self, strength):
        """Start a shake (a stronger shake replaces a weaker one)."""
        self.trauma = max(self.trauma, strength)

    def sparks(self, pos, color, count, speed, size=3, life=22):
        for _ in range(count):
            velocity = pygame.Vector2(random.uniform(0.3, 1) * speed, 0).rotate(random.uniform(0, 360))
            self.particles.append(Particle(pos, velocity, color, size * random.uniform(0.6, 1.2),
                                           int(life * random.uniform(0.7, 1.2))))

    def burst(self, pos, color):
        """Big burst when something dies."""
        self.sparks(pos, color, 26, 6, size=5, life=34)
        self.sparks(pos, WHITE, 8, 4, size=3, life=20)
        self.shake(DEATH_SHAKE)

    def hit(self, entity, amount, is_player):
        """Called once for each hit that landed on an entity this frame."""
        if self.font is None:
            self.font = pygame.font.Font(None, 26)
            self.big_font = pygame.font.Font(None, 34)

        #  SPARKS (in the color of whoever got hit)
        self.sparks(entity.center, entity.color, 10, 4)

        #  DAMAGE NUMBER (bonus damage, like hitting a stunned boss, is bigger and gold)
        bonus = not is_player and amount > PLAYER_DAMAGE
        color = PLAYER_DAMAGE_COLOR if is_player else (VICTORY_COLOR if bonus else ENEMY_DAMAGE_COLOR)
        font = self.big_font if bonus else self.font
        start = entity.center + pygame.Vector2(random.uniform(-8, 8), -entity.rect.height / 2 - 6)
        self.numbers.append(DamageNumber(start, f"-{int(amount)}", color, font))

        #  SHAKE (getting hit should feel worse than hitting)
        self.shake(PLAYER_HIT_SHAKE if is_player else ENEMY_HIT_SHAKE)

        if not entity.alive:
            self.burst(entity.center, entity.color)

    #  EVERY FRAME

    def update(self):
        for particle in self.particles:
            particle.update()
        self.particles = [p for p in self.particles if p.life > 0]

        for number in self.numbers:
            number.update()
        self.numbers = [n for n in self.numbers if n.life > 0]

        #  SCREEN SHAKE (random offset that fades out)
        if self.trauma > 0.3:
            self.current_offset = (random.uniform(-self.trauma, self.trauma),
                                   random.uniform(-self.trauma, self.trauma))
            self.trauma *= SHAKE_DECAY
        else:
            self.trauma = 0
            self.current_offset = (0, 0)

    def offset(self):
        """How far to move the map view this frame (only changes while playing)."""
        return self.current_offset

    def draw(self, surface):
        for particle in self.particles:
            particle.draw(surface)
        for number in self.numbers:
            number.draw(surface)