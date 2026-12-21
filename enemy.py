import pygame
from settings import *
from entity import Entity
from fsm import StateMachine
from pathfinding import astar
from states import (WanderState, AmbushState, PatrolState, SuspiciousState, ChaseState,
                    SearchState, AttackState, FleeState)


class Enemy(Entity):
    """An enemy whose behavior is controlled entirely by a state machine.
    Its personality comes from its config (see enemy_types.py)."""

    count = 0   # used to give each enemy a unique name like "Spider#1"

    def __init__(self, x, y, cfg, route=None):
        super().__init__(x, y, cfg["size"], cfg["wander_speed"], cfg["color"],
                         max_hp=cfg["max_hp"], invuln_frames=10)
        self.cfg = cfg

        Enemy.count += 1
        self.name = f"{cfg['name']}#{Enemy.count}"

        #  AI MEMORY / BOOKKEEPING (used by the states)
        self.facing = pygame.Vector2(1, 0)
        self.direction = pygame.Vector2(0, 0)
        self.timer = 0
        self.lost_timer = 0
        self.search_timer = 0
        self.look_timer = 0
        self.repath_timer = 0
        self.last_known_pos = None
        self.was_hit = False
        self.cornered = False
        self.attack_phase = None
        self.alerted_by = None                          # name of the ally who raised the alarm
        self.alert_pos = None                           # where that ally saw the player
        self.path = []                                  # list of pixel waypoints from A*
        self.home = pygame.Vector2(self.rect.center)    # spawn point = ambush post
        self.suspicion = 0.0                            # stealth detection meter (0 to 1)
        self.suspect_pos = None                         # where it last sensed the player



        #  PATROL (only if the level file gave this enemy a route)
        half = TILE_SIZE / 2
        self.route = [pygame.Vector2(c * TILE_SIZE + half, r * TILE_SIZE + half)
                      for c, r in route] if route else []
        self.route_index = 0
        self.look_base = pygame.Vector2(self.facing)   # direction to sweep around at a waypoint

        self.fsm = StateMachine(
            owner=self,
            states={
                "Wander": WanderState(),
                "Ambush": AmbushState(),
                "Patrol": PatrolState(),
                "Suspicious": SuspiciousState(),
                "Chase": ChaseState(),
                "Search": SearchState(),
                "Attack": AttackState(),
                "Flee": FleeState(),
            },
            start_state="Patrol" if self.route else cfg["idle_state"]
        )

    def take_damage(self, amount, source_pos):
        landed = super().take_damage(amount, source_pos)
        if landed:
            self.was_hit = True      # lets states react to being hit
        return landed

    #  MOVEMENT HELPERS (used by the states)

    def move_in_direction(self, direction, speed, walls):
        """Move along a direction at a given speed, and face that way."""
        if direction.length() > 0:
            direction = direction.normalize()
            self.facing = direction
            self.move(direction.x * speed, direction.y * speed, walls)

    def set_path_to(self, target_pos, world):
        """Plan an A* path to a pixel position. Stored as pixel waypoints."""
        tm = world.tilemap
        start = tm.pixel_to_tile(self.center)
        goal = tm.pixel_to_tile(target_pos)
        tiles = astar(tm, start, goal)
        self.path = [tm.tile_center(t) for t in tiles]

    def follow_path(self, speed, walls):
        """Move toward the next waypoint. Returns True when the path is finished."""
        if not self.path:
            return True

        to_waypoint = self.path[0] - self.center
        if to_waypoint.length() <= speed + 1:
            self.path.pop(0)
            if not self.path:
                return True
            to_waypoint = self.path[0] - self.center

        self.move_in_direction(to_waypoint, speed, walls)
        return False

    def separate(self, world):
        """Separation steering: push away from overlapping enemies."""
        for other in world.enemies:
            if other is self:
                continue
            offset = self.center - other.center
            distance = offset.length()
            min_distance = (self.rect.width + other.rect.width) / 2
            if 0 < distance < min_distance:
                push = offset.normalize() * (min_distance - distance) / 2
                self.move(push.x, push.y, world.walls)

    #  UPDATE + DRAW

    def update(self, world):
        self.update_physics(world.walls)
        self.separate(world)

        # Staggered: can't act while being knocked back
        if self.knockback.length() > 1:
            return

        self.fsm.update(world)

    def draw(self, screen):
        """Draws only what the player would see.
        Vision cones, paths, labels etc. are drawn by debug.py."""
        state_name = self.fsm.current.name if self.fsm.current else ""

        # Body (darker while hiding in Ambush)
        if state_name == "Ambush" and not self.path and "hidden_color" in self.cfg:
            pygame.draw.rect(screen, self.cfg["hidden_color"], self.rect)
        else:
            super().draw(screen)

        # Yellow outline during wind-up = "about to strike"
        if self.attack_phase == "windup":
            pygame.draw.rect(screen, YELLOW, self.rect.inflate(10, 10), 2)