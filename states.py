import math
import random
import pygame
from settings import (TILE_SIZE, SCREEN_WIDTH, SCREEN_HEIGHT, SUSPICIOUS_AT, SUSPICIOUS_TURN,
                      PATROL_PAUSE, PATROL_LOOK_ANGLE)
from fsm import State
from perception import can_see, has_line_of_sight, update_suspicion
from projectile import Projectile

DIRECTIONS = [
    pygame.Vector2(0, -1),
    pygame.Vector2(0, 1),
    pygame.Vector2(-1, 0),
    pygame.Vector2(1, 0),
    pygame.Vector2(0, 0),   # pause
]

ROOM_CENTER = pygame.Vector2(SCREEN_WIDTH / 2, SCREEN_HEIGHT / 2)
IDLE_STATES = ("Wander", "Ambush", "Patrol", "Suspicious", "Search")


#  HELPER FUNCTIONS

def distance_to_player(enemy, world):
    return (world.player.center - enemy.center).length()


def health_ratio(enemy):
    return enemy.hp / enemy.max_hp


def should_flee(enemy):
    return health_ratio(enemy) <= enemy.cfg["flee_below"]


def idle(enemy):
    """The state this enemy returns to when it has nothing to do.
    Patrol if the level gave it a route, otherwise its type's default."""
    if enemy.route:
        return "Patrol"
    return enemy.cfg["idle_state"]


def notices_player(enemy, world):
    """Combat maps, or after the alarm: instant (vision cone or hearing).
    Stealth levels before the alarm: the suspicion meter has to fill up first."""
    player = world.player
    if not player.alive:
        return False
    if world.stealth and not world.spotted:
        return update_suspicion(enemy, player, world.walls)
    return can_see(enemy, player, world.walls)


def alert_allies(enemy, world):
    """Tell idle allies within alert_radius where the player was spotted.
    Only idle allies listen, and alerted enemies never re-broadcast (no chain reaction)."""
    radius = enemy.cfg["alert_radius"]
    world.alerts.append([enemy.center, radius, 30])     # visual ring for the debug overlay

    for other in world.enemies:
        if other is enemy or not other.alive or other.fsm.current is None:
            continue
        if other.fsm.current.name not in IDLE_STATES:
            continue
        if (other.center - enemy.center).length() <= radius:
            other.alerted_by = enemy.name
            other.alert_pos = world.player.center


def pick_search_spot(enemy, world):
    """A random floor tile within 3 tiles of where the player was last seen."""
    tm = world.tilemap
    center = enemy.last_known_pos if enemy.last_known_pos else enemy.center
    nearby = [t for t in tm.floor_tiles
              if (tm.tile_center(t) - center).length() <= 3 * TILE_SIZE]
    if not nearby:
        return None
    return tm.tile_center(random.choice(nearby))


def pick_flee_spot(enemy, world):
    """The floor tile (within 6 tiles) farthest from the player,
    ignoring tiles that would mean running TOWARD the player."""
    tm = world.tilemap
    player_pos = world.player.center
    away = enemy.center - player_pos

    best_spot = None
    best_score = -1
    for tile in tm.floor_tiles:
        spot = tm.tile_center(tile)
        to_spot = spot - enemy.center
        if to_spot.length() > 6 * TILE_SIZE:
            continue
        if away.length() > 0 and to_spot.length() > 0 and to_spot.dot(away) < 0:
            continue
        score = (spot - player_pos).length()
        if score > best_score:
            best_score = score
            best_spot = spot
    return best_spot


#  STATES

class WanderState(State):
    """Random wandering until the player is noticed. (Spider's idle state)"""

    name = "Wander"

    def enter(self, enemy, world):
        enemy.timer = 0
        enemy.path = []
        enemy.was_hit = False      # forget hits from previous states

    def update(self, enemy, world):
        #  TRANSITION CHECKS
        if should_flee(enemy):
            return "Flee", "low health"
        if enemy.was_hit:
            return "Chase", "got hit"
        if notices_player(enemy, world):
            alert_allies(enemy, world)
            return "Chase", "spotted player"
        if enemy.alerted_by:
            return "Chase", f"alerted by {enemy.alerted_by}"
        if enemy.suspicion >= SUSPICIOUS_AT:
            return "Suspicious", "noticed something"

        #  BEHAVIOR
        enemy.timer -= 1
        if enemy.timer <= 0:
            enemy.direction = random.choice(DIRECTIONS)
            enemy.timer = random.randint(60, 120)

        enemy.move_in_direction(enemy.direction, enemy.cfg["wander_speed"], world.walls)
        return None


class AmbushState(State):
    """Return to a hiding post, then wait motionless watching the room. (Pig Folk's idle state)"""

    name = "Ambush"

    def enter(self, enemy, world):
        enemy.was_hit = False      # forget hits from previous states
        enemy.path = []
        if (enemy.home - enemy.center).length() > TILE_SIZE / 2:
            enemy.set_path_to(enemy.home, world)

    def update(self, enemy, world):
        player = world.player

        #  TRANSITION CHECKS
        if should_flee(enemy):
            return "Flee", "low health"
        if enemy.was_hit:
            return "Chase", "got hit"
        if notices_player(enemy, world):
            alert_allies(enemy, world)
            in_range = distance_to_player(enemy, world) <= enemy.cfg["attack_range"]
            if in_range and has_line_of_sight(enemy.center, player.center, world.walls):
                return "Attack", "ambush sprung"
            return "Chase", "spotted player"
        if enemy.alerted_by:
            return "Chase", f"alerted by {enemy.alerted_by}"
        if enemy.suspicion >= SUSPICIOUS_AT:
            return "Suspicious", "noticed something"

        #  BEHAVIOR
        if enemy.path:
            enemy.follow_path(enemy.cfg["wander_speed"], world.walls)
            return None

        to_center = ROOM_CENTER - enemy.center
        if to_center.length() > 0:
            enemy.facing = to_center.normalize()
        return None

class PatrolState(State):
    """Walk a fixed route from the level file, pausing at each waypoint to look around.
    Predictable on purpose: stealth players can learn the pattern and time their moves."""

    name = "Patrol"

    def enter(self, enemy, world):
        enemy.was_hit = False      # forget hits from previous states
        enemy.look_timer = 0
        enemy.set_path_to(enemy.route[enemy.route_index], world)

    def update(self, enemy, world):
        #  TRANSITION CHECKS
        if should_flee(enemy):
            return "Flee", "low health"
        if enemy.was_hit:
            return "Chase", "got hit"
        if notices_player(enemy, world):
            alert_allies(enemy, world)
            return "Chase", "spotted player"
        if enemy.alerted_by:
            return "Chase", f"alerted by {enemy.alerted_by}"
        if enemy.suspicion >= SUSPICIOUS_AT:
            return "Suspicious", "noticed something"

        #  BEHAVIOR: paused at a waypoint, sweeping the view left and right
        if enemy.look_timer > 0:
            enemy.look_timer -= 1
            t = PATROL_PAUSE - enemy.look_timer
            enemy.facing = enemy.look_base.rotate(PATROL_LOOK_ANGLE * math.sin(t * 0.12))
            if enemy.look_timer == 0:
                enemy.route_index = (enemy.route_index + 1) % len(enemy.route)
                enemy.set_path_to(enemy.route[enemy.route_index], world)
            return None

        #  BEHAVIOR: walking to the next waypoint
        if enemy.follow_path(enemy.cfg["wander_speed"], world.walls):
            enemy.look_timer = PATROL_PAUSE
            enemy.look_base = pygame.Vector2(enemy.facing)
        return None


class SuspiciousState(State):
    """Stealth levels only: something caught the enemy's attention.
    Stop, turn toward it, and wait: the meter fills (-> Chase) or drains (-> back to idle).
    Enter at SUSPICIOUS_AT but only leave at 0, so it doesn't flicker (hysteresis)."""

    name = "Suspicious"

    def enter(self, enemy, world):
        enemy.path = []

    def update(self, enemy, world):
        #  TRANSITION CHECKS
        if should_flee(enemy):
            return "Flee", "low health"
        if enemy.was_hit:
            return "Chase", "got hit"
        if notices_player(enemy, world):
            alert_allies(enemy, world)
            return "Chase", "spotted player"
        if enemy.alerted_by:
            return "Chase", f"alerted by {enemy.alerted_by}"
        if enemy.suspicion <= 0:
            return idle(enemy), "lost interest"

        #  BEHAVIOR: turn toward where something was noticed
        if enemy.suspect_pos is not None:
            to_spot = enemy.suspect_pos - enemy.center
            if to_spot.length() > 0:
                angle = (enemy.facing.angle_to(to_spot) + 180) % 360 - 180
                step = max(-SUSPICIOUS_TURN, min(SUSPICIOUS_TURN, angle))
                enemy.facing = enemy.facing.rotate(step)
        return None


class ChaseState(State):
    """Pursue the player. Move directly when the line is clear, use A* when it isn't."""

    name = "Chase"

    def enter(self, enemy, world):
        enemy.lost_timer = 0
        # If alerted, head to where the ALLY saw the player (not the player's true position)
        enemy.last_known_pos = enemy.alert_pos if enemy.alert_pos else world.player.center
        enemy.alert_pos = None
        enemy.alerted_by = None
        enemy.was_hit = False
        enemy.path = []
        enemy.repath_timer = 0

    def update(self, enemy, world):
        player = world.player

        #  PERCEPTION + MEMORY
        if can_see(enemy, player, world.walls) or enemy.was_hit:
            enemy.last_known_pos = player.center
            enemy.lost_timer = 0
            enemy.was_hit = False
            sees_player = True
        else:
            enemy.lost_timer += 1
            sees_player = False

        #  TRANSITION CHECKS
        if should_flee(enemy):
            return "Flee", "low health"
        if not player.alive:
            return idle(enemy), "player is dead"
        if sees_player and distance_to_player(enemy, world) <= enemy.cfg["attack_range"]:
            if has_line_of_sight(enemy.center, player.center, world.walls):
                return "Attack", "in range"
        if not sees_player:
            if (enemy.last_known_pos - enemy.center).length() < 12:
                return "Search", "reached last known position"
            if enemy.lost_timer > enemy.cfg["give_up_time"]:
                return "Search", "chase timed out"

        #  BEHAVIOR
        if has_line_of_sight(enemy.center, enemy.last_known_pos, world.walls):
            enemy.path = []
            to_target = enemy.last_known_pos - enemy.center
            if to_target.length() > 4:
                enemy.move_in_direction(to_target, enemy.cfg["chase_speed"], world.walls)
        else:
            enemy.repath_timer -= 1
            if enemy.repath_timer <= 0 or not enemy.path:
                enemy.set_path_to(enemy.last_known_pos, world)
                enemy.repath_timer = 20
            enemy.follow_path(enemy.cfg["chase_speed"], world.walls)
        return None


class SearchState(State):
    """Player was lost. Look around the last known position before giving up."""

    name = "Search"

    def enter(self, enemy, world):
        enemy.search_timer = enemy.cfg["search_time"]
        enemy.look_timer = 0
        enemy.path = []

    def update(self, enemy, world):
        player = world.player

        #  TRANSITION CHECKS
        if should_flee(enemy):
            return "Flee", "low health"
        if enemy.was_hit:
            return "Chase", "got hit"
        if notices_player(enemy, world):
            alert_allies(enemy, world)
            return "Chase", "found player"
        if enemy.alerted_by:
            return "Chase", f"alerted by {enemy.alerted_by}"

        enemy.search_timer -= 1
        if enemy.search_timer <= 0:
            return idle(enemy), "gave up search"

        #  BEHAVIOR
        if enemy.path:
            enemy.follow_path(enemy.cfg["wander_speed"] * 1.5, world.walls)
        else:
            enemy.look_timer += 1
            enemy.facing = enemy.facing.rotate(4)
            if enemy.look_timer > 45:
                enemy.look_timer = 0
                spot = pick_search_spot(enemy, world)
                if spot:
                    enemy.set_path_to(spot, world)
        return None


class AttackState(State):
    """Same state for both enemy types. The config's attack_style picks the behavior:
    melee = wind up, strike, recover
    ranged = keep distance (kite), wind up, shoot with predictive aim"""

    name = "Attack"

    def enter(self, enemy, world):
        enemy.attack_phase = "windup"
        enemy.timer = enemy.cfg["attack_windup"]
        enemy.path = []

    def update(self, enemy, world):
        #  SHARED TRANSITION CHECKS
        if should_flee(enemy) and not enemy.cornered:
            return "Flee", "low health"
        if not world.player.alive:
            return idle(enemy), "player is dead"

        if enemy.cfg["attack_style"] == "ranged":
            return self.update_ranged(enemy, world)
        return self.update_melee(enemy, world)

    #  MELEE

    def update_melee(self, enemy, world):
        player = world.player
        distance = distance_to_player(enemy, world)
        enemy.timer -= 1

        if enemy.attack_phase == "windup":
            to_player = player.center - enemy.center
            if to_player.length() > 0:
                enemy.facing = to_player.normalize()

            if enemy.timer <= 0:
                if distance <= enemy.cfg["attack_range"] + 12:
                    player.take_damage(enemy.cfg["attack_damage"], enemy.center)
                enemy.attack_phase = "recover"
                enemy.timer = enemy.cfg["attack_cooldown"]

        elif enemy.attack_phase == "recover":
            if enemy.timer <= 0:
                if distance > enemy.cfg["attack_range"] * 1.5:
                    if enemy.cornered:
                        return "Flee", "escaped corner"
                    return "Chase", "player out of range"
                enemy.attack_phase = "windup"
                enemy.timer = enemy.cfg["attack_windup"]
        return None

    #  RANGED

    def update_ranged(self, enemy, world):
        player = world.player
        to_player = player.center - enemy.center
        distance = to_player.length()
        clear_shot = has_line_of_sight(enemy.center, player.center, world.walls)

        # Range hysteresis: starts shooting at attack_range, stops at 1.2x
        if not clear_shot or distance > enemy.cfg["attack_range"] * 1.2:
            if enemy.cornered:
                return "Flee", "escaped corner"
            return "Chase", "no clear shot"

        # Kiting: back away if the player is too close
        if distance < enemy.cfg["keep_away"]:
            enemy.move_in_direction(-to_player, enemy.cfg["kite_speed"], world.walls)

        # Always face the player while aiming
        if to_player.length() > 0:
            enemy.facing = to_player.normalize()

        enemy.timer -= 1
        if enemy.attack_phase == "windup" and enemy.timer <= 0:
            self.shoot(enemy, world)
            enemy.attack_phase = "recover"
            enemy.timer = enemy.cfg["attack_cooldown"]
        elif enemy.attack_phase == "recover" and enemy.timer <= 0:
            enemy.attack_phase = "windup"
            enemy.timer = enemy.cfg["attack_windup"]
        return None

    def shoot(self, enemy, world):
        """Predictive aim: shoot where the player WILL be when the shot arrives."""
        player = world.player
        speed = enemy.cfg["projectile_speed"]
        travel_time = distance_to_player(enemy, world) / speed
        predicted = player.center + player.velocity * travel_time * enemy.cfg["aim_lead"]

        direction = predicted - enemy.center
        if direction.length() > 0:
            world.projectiles.append(
                Projectile(enemy.center, direction, speed, enemy.cfg["attack_damage"])
            )

    def exit(self, enemy, world):
        enemy.attack_phase = None
        enemy.cornered = False


class FleeState(State):
    """Path to a safe spot away from the player. Rest and heal once safe. Fight back if cornered."""

    name = "Flee"

    def enter(self, enemy, world):
        enemy.path = []
        enemy.repath_timer = 0

    def update(self, enemy, world):
        player = world.player
        away = enemy.center - player.center
        distance = away.length()

        #  TRANSITION CHECKS (hysteresis: only leave Flee once well recovered)
        if health_ratio(enemy) >= enemy.cfg["recover_above"]:
            if player.alive and can_see(enemy, player, world.walls):
                return "Chase", "recovered, sees player"
            return idle(enemy), "recovered"

        #  BEHAVIOR
        if distance > enemy.cfg["safe_distance"] or not player.alive:
            enemy.path = []
            enemy.hp = min(enemy.max_hp, enemy.hp + enemy.cfg["regen_rate"])
            return None

        enemy.repath_timer -= 1
        if enemy.repath_timer <= 0 or not enemy.path:
            spot = pick_flee_spot(enemy, world)
            if spot:
                enemy.set_path_to(spot, world)
            enemy.repath_timer = 30

        old_pos = pygame.Vector2(enemy.pos)
        if enemy.path:
            enemy.follow_path(enemy.cfg["flee_speed"], world.walls)
        else:
            enemy.move_in_direction(away, enemy.cfg["flee_speed"], world.walls)
        moved = (enemy.pos - old_pos).length()

        if moved < 0.5 and distance < enemy.cfg["cornered_range"]:
            enemy.cornered = True
            return "Attack", "cornered"
        return None