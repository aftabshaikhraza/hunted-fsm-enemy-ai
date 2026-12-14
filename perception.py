def has_line_of_sight(start, end, walls):
    """True if no wall crosses the straight line between two points."""
    a = (start.x, start.y)
    b = (end.x, end.y)
    for wall in walls:
        if wall.clipline(a, b):
            return False
    return True


def can_see(enemy, target, walls):
    """True if the enemy can sense the target.
    Two ways to notice the player:
      1. Hearing: very close, any direction, even through walls
      2. Vision: within range, inside the vision cone, and no wall in between"""

    to_target = target.center - enemy.center
    distance = to_target.length()

    #  HEARING (360 degrees, short range)
    if distance <= enemy.cfg["hearing_range"]:
        return True

    #  VISION RANGE
    if distance > enemy.cfg["vision_range"]:
        return False

    #  VISION CONE
    angle = abs((enemy.facing.angle_to(to_target) + 180) % 360 - 180)
    if angle > enemy.cfg["vision_angle"] / 2:
        return False

    #  LINE OF SIGHT
    return has_line_of_sight(enemy.center, target.center, walls)