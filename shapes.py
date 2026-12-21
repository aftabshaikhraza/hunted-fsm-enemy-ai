import math
import pygame
from settings import *

#  SHAPES
# Simple drawn characters (no image files). Each one points the way it's facing.
# Collision still uses the square rect; these are only looks.

EYE_DARK = (30, 20, 25)
EYE_GLOW = (255, 230, 120)


def shade(color, factor):
    """Darker (factor < 1) version of a color."""
    return tuple(max(0, min(255, int(c * factor))) for c in color)


def unit(facing):
    """Facing as a length-1 vector (falls back to 'down' if it's zero)."""
    if facing.length() == 0:
        return pygame.Vector2(0, 1)
    return facing.normalize()


def draw_player(screen, center, facing, color):
    """Round body with a pointed nose showing which way you face."""
    facing = unit(facing)
    side = facing.rotate(90)
    radius = 16

    nose_tip = center + facing * (radius + 7)
    nose_base = center + facing * (radius - 4)
    pygame.draw.polygon(screen, color, [nose_tip, nose_base + side * 7, nose_base - side * 7])
    pygame.draw.circle(screen, color, center, radius)
    pygame.draw.circle(screen, shade(color, 0.35), center, radius, 2)


def draw_spider(screen, center, facing, color, moving):
    """Round body, small head, two eyes, and 8 jointed legs that wiggle while walking."""
    facing = unit(facing)
    side = facing.rotate(90)
    leg_color = shade(color, 0.55)
    wiggle = math.sin(pygame.time.get_ticks() * 0.025) * 12 if moving else 0

    #  LEGS (4 per side, each with a knee)
    for s in (-1, 1):
        for i, angle in enumerate((40, 75, 105, 140)):
            swing = wiggle if i % 2 == 0 else -wiggle
            direction = facing.rotate(s * (angle + swing))
            knee = center + direction * 12
            foot = knee + direction.rotate(-s * 35) * 9
            pygame.draw.line(screen, leg_color, center, knee, 2)
            pygame.draw.line(screen, leg_color, knee, foot, 2)

    #  BODY + HEAD
    pygame.draw.circle(screen, color, center - facing * 3, 11)
    head = center + facing * 9
    pygame.draw.circle(screen, shade(color, 0.8), head, 6)

    #  EYES
    for s in (-1, 1):
        pygame.draw.circle(screen, EYE_GLOW, head + facing * 2 + side * s * 2.5, 1.5)


def draw_pig(screen, center, facing, color, hidden):
    """Round head, pointy ears, a snout with nostrils, and eyes (they glow while hiding)."""
    facing = unit(facing)
    side = facing.rotate(90)
    radius = 15

    #  EARS (behind the head, to the sides)
    for s in (-1, 1):
        base = center - facing * 3 + side * s * 9
        tip = center - facing * 13 + side * s * 16
        pygame.draw.polygon(screen, shade(color, 0.8),
                            [base + facing * 5, base - facing * 5, tip])

    #  HEAD
    pygame.draw.circle(screen, color, center, radius)
    pygame.draw.circle(screen, shade(color, 0.5), center, radius, 2)

    #  SNOUT
    snout = center + facing * 10
    pygame.draw.circle(screen, shade(color, 0.8), snout, 6)
    for s in (-1, 1):
        pygame.draw.circle(screen, shade(color, 0.45), snout + side * s * 2.5, 1.5)

    #  EYES
    eye_color = EYE_GLOW if hidden else EYE_DARK
    for s in (-1, 1):
        pygame.draw.circle(screen, eye_color, center + facing * 2 + side * s * 7, 2)


def draw_boss(screen, center, facing, color, enraged, stunned, aiming):
    """Armored octagon body with two horns and glowing eyes.
    Eyes turn red when enraged, stars circle its head while stunned."""
    facing = unit(facing)
    side = facing.rotate(90)
    radius = 25

    #  HORNS
    for s in (-1, 1):
        base_a = center + facing * 6 + side * s * 12
        base_b = center + facing * 14 + side * s * 20
        tip = center + facing * 32 + side * s * 16
        pygame.draw.polygon(screen, (230, 220, 200), [base_a, base_b, tip])

    #  BODY (octagon, rotated with the facing)
    points = [center + facing.rotate(22.5 + 45 * i) * radius for i in range(8)]
    pygame.draw.polygon(screen, color, points)
    pygame.draw.polygon(screen, shade(color, 0.4), points, 3)
    plate = center - facing * 7
    pygame.draw.line(screen, shade(color, 0.6), plate - side * 17, plate + side * 17, 3)

    #  EYES (brighter while aiming a volley)
    eye_color = (255, 60, 60) if enraged else EYE_GLOW
    eye_size = 4 if aiming else 3
    for s in (-1, 1):
        pygame.draw.circle(screen, eye_color, center + facing * 10 + side * s * 8, eye_size)

    #  STUNNED: stars circling above the head
    if stunned:
        t = pygame.time.get_ticks() * 0.006
        for i in range(3):
            a = t + i * 2.09
            star = center + pygame.Vector2(math.cos(a) * 18, -36 + math.sin(a) * 6)
            pygame.draw.circle(screen, YELLOW, star, 4)