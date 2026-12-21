from settings import *


def has_line_of_sight(start, end, walls):
    """True if no wall crosses the straight line between two points."""
    a = (start.x, start.y)
    b = (end.x, end.y)
    for wall in walls:
        if wall.clipline(a, b):
            return False
    return True


def in_vision(enemy, target, walls):
    """True if the target is within range, inside the vision cone, and not behind a wall."""
    to_target = target.center - enemy.center

    #  VISION RANGE
    if to_target.length() > enemy.cfg["vision_range"]:
        return False

    #  VISION CONE
    angle = abs((enemy.facing.angle_to(to_target) + 180) % 360 - 180)
    if angle > enemy.cfg["vision_angle"] / 2:
        return False

    #  LINE OF SIGHT
    return has_line_of_sight(enemy.center, target.center, walls)


def can_see(enemy, target, walls):
    """True if the enemy can sense the target.
    Two ways to notice the player:
      1. Hearing: very close, any direction, even through walls
      2. Vision: within range, inside the vision cone, and no wall in between"""

    #  HEARING (360 degrees, short range)
    if (target.center - enemy.center).length() <= enemy.cfg["hearing_range"]:
        return True

    return in_vision(enemy, target, walls)


def update_suspicion(enemy, player, walls):
    """Stealth detection meter (0 to 1). Fills while the enemy sees or hears the player,
    faster the closer they are, and drains when it senses nothing.
    Returns True once the meter is full (= player spotted)."""
    distance = (player.center - enemy.center).length()
    hearing = enemy.cfg["hearing_range"] * (SNEAK_HEARING if player.sneaking else 1)
    gain = 0

    #  SEEN (closer = faster)
    if in_vision(enemy, player, walls):
        closeness = 1 - distance / enemy.cfg["vision_range"]
        gain += SUSPICION_GAIN * (1 + SUSPICION_CLOSE_BONUS * closeness)
        enemy.suspect_pos = player.center

    #  HEARD (sneaking makes this range much smaller)
    if distance <= hearing:
        gain += HEARD_GAIN
        enemy.suspect_pos = player.center

    if gain > 0:
        enemy.suspicion = min(1, enemy.suspicion + gain)
    else:
        enemy.suspicion = max(0, enemy.suspicion - SUSPICION_DECAY)
    return enemy.suspicion >= 1