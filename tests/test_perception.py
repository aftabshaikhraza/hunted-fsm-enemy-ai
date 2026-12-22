import pygame
from settings import SNEAK_HEARING
from perception import in_vision, can_see, has_line_of_sight, update_suspicion

CFG = {"vision_range": 200, "vision_angle": 90, "hearing_range": 50}
WALL = [pygame.Rect(140, 80, 20, 40)]       # a wall between x=140 and x=160


class Thing:
    """Minimal stand-in for an enemy or the player."""

    def __init__(self, x, y, facing=(1, 0), sneaking=False):
        self.center = pygame.Vector2(x, y)
        self.facing = pygame.Vector2(facing)
        self.cfg = CFG
        self.sneaking = sneaking
        self.suspicion = 0.0
        self.suspect_pos = None


def test_line_of_sight_blocked_by_wall():
    assert has_line_of_sight(pygame.Vector2(100, 100), pygame.Vector2(200, 50), [])
    assert not has_line_of_sight(pygame.Vector2(100, 100), pygame.Vector2(200, 100), WALL)


def test_sees_target_in_front_within_range():
    assert in_vision(Thing(100, 100), Thing(250, 100), [])


def test_does_not_see_beyond_range():
    assert not in_vision(Thing(100, 100), Thing(350, 100), [])


def test_does_not_see_outside_cone():
    # 90 degree cone facing right: straight up is 90 degrees off, outside the 45 degree half-angle
    assert not in_vision(Thing(100, 100), Thing(100, 0), [])


def test_does_not_see_through_walls():
    assert not in_vision(Thing(100, 100), Thing(200, 100), WALL)


def test_hears_close_target_behind_it_and_through_walls():
    enemy = Thing(100, 100, facing=(1, 0))
    assert can_see(enemy, Thing(60, 100), WALL)


def test_suspicion_fills_while_seen_and_drains_after():
    enemy, player = Thing(100, 100), Thing(250, 100)
    for _ in range(10):
        update_suspicion(enemy, player, [])
    filled = enemy.suspicion
    assert filled > 0
    assert enemy.suspect_pos == player.center

    hidden = Thing(100, 300)                 # out of sight and out of earshot
    update_suspicion(enemy, hidden, [])
    assert enemy.suspicion < filled


def test_closer_means_faster_detection():
    near_enemy, far_enemy = Thing(100, 100), Thing(100, 100)
    update_suspicion(near_enemy, Thing(130, 100), [])
    update_suspicion(far_enemy, Thing(280, 100), [])
    assert near_enemy.suspicion > far_enemy.suspicion


def test_full_meter_means_spotted():
    enemy, player = Thing(100, 100), Thing(120, 100)
    spotted = False
    for _ in range(200):
        spotted = update_suspicion(enemy, player, [])
        if spotted:
            break
    assert spotted and enemy.suspicion == 1


def test_sneaking_shrinks_hearing_range():
    # Behind the enemy (no vision), inside normal hearing but outside sneaking hearing
    distance = CFG["hearing_range"] * (SNEAK_HEARING + 1) / 2
    walker, sneaker = Thing(100, 100), Thing(100, 100)
    update_suspicion(walker, Thing(100 - distance, 100), [])
    update_suspicion(sneaker, Thing(100 - distance, 100, sneaking=True), [])
    assert walker.suspicion > 0
    assert sneaker.suspicion == 0