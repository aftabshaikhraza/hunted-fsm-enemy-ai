import random
import pygame
from settings import *
from entity import Entity
from enemy import Enemy
from enemy_types import SPIDER
from bt import Selector, Sequence, Condition, Action, SUCCESS, RUNNING
from perception import can_see, has_line_of_sight
from projectile import Projectile
from pathfinding import astar
from shapes import draw_boss


class _Named:
    def __init__(self, name):
        self.name = name


class BranchInfo:
    """Looks like a state machine to the debug overlay and panel:
    current.name is the active behavior tree branch, time_in_state counts frames in it."""

    def __init__(self, name):
        self.current = _Named(name)
        self.time_in_state = 0


class Boss(Entity):
    """The Warden: a boss driven by a BEHAVIOR TREE instead of a state machine.
    Every frame the tree is checked from the top, and the first branch whose
    conditions pass runs. Priorities replace the FSM's explicit transitions."""

    def __init__(self, x, y, cfg, route=None):
        super().__init__(x, y, cfg["size"], cfg["speed"], cfg["color"],
                         max_hp=cfg["max_hp"], invuln_frames=10)
        self.cfg = cfg
        self.name = cfg["name"]

        #  FIELDS THE DEBUG OVERLAY READS (same names as Enemy)
        self.facing = pygame.Vector2(0, 1)
        self.path = []
        self.route = []
        self.home = pygame.Vector2(self.rect.center)
        self.last_known_pos = None
        self.suspicion = 0.0
        self.attack_phase = None

        #  BOSS MEMORY
        self.enraged = False
        self.action = None          # attack in progress: "enrage", "charge", "slam", "volley"
        self.phase = None           # step inside that attack ("windup", "dash", ...)
        self.timer = 0              # frames left in the current phase
        self.charge_dir = pygame.Vector2(0, 1)
        self.charge_hit = False     # already hit the player during this charge
        self.stun_timer = 0
        self.repath_timer = 0
        self.cooldowns = {"charge": 90, "slam": 0, "volley": 60}

        #  BEHAVIOR TREE
        self.bt_branch = "Idle"
        self.bt_leaf = ""
        self.fsm = BranchInfo("Idle")
        self.tree = Selector("Root", [
            Sequence("Enrage", [
                Condition("below half HP?", Boss.can_enrage),
                Action("roar + summon", Boss.enrage),
            ]),
            Sequence("Stunned", [
                Condition("stunned?", Boss.is_stunned),
                Action("dazed", Boss.stay_stunned),
            ]),
            Sequence("Charge", [
                Condition("far + charge ready?", Boss.can_charge),
                Action("charge", Boss.charge),
            ]),
            Sequence("Slam", [
                Condition("player close?", Boss.can_slam),
                Action("ground slam", Boss.slam),
            ]),
            Sequence("Volley", [
                Condition("clear shot?", Boss.can_volley),
                Action("fire volley", Boss.volley),
            ]),
            Sequence("Hunt", [
                Condition("knows where you are?", Boss.knows_player),
                Action("move in", Boss.hunt),
            ]),
            Sequence("Idle", [
                Action("look around", Boss.idle),
            ]),
        ])

    #  HELPERS

    def free(self):
        """Not in the middle of an attack and not stunned."""
        return self.action is None and self.stun_timer == 0

    def busy(self, action):
        return self.action == action

    def sees_player(self, world):
        player = world.player
        return player.alive and can_see(self, player, world.walls)

    def distance_to_player(self, world):
        return (world.player.center - self.center).length()

    def speed_now(self):
        return self.cfg["speed"] * (self.cfg["enraged_speed_mult"] if self.enraged else 1)

    def start(self, action, phase, frames):
        self.action, self.phase, self.timer = action, phase, frames

    def finish(self, action):
        """End an attack and put it on cooldown (shorter once enraged)."""
        self.action = None
        self.phase = None
        mult = self.cfg["enraged_cooldown_mult"] if self.enraged else 1
        self.cooldowns[action] = int(self.cfg[action + "_cooldown"] * mult)
        return SUCCESS

    def face(self, target):
        to_target = target - self.center
        if to_target.length() > 0:
            self.facing = to_target.normalize()

    def step_toward(self, target, speed, world):
        to_target = target - self.center
        if to_target.length() > 0:
            direction = to_target.normalize()
            self.facing = direction
            self.move(direction.x * speed, direction.y * speed, world.walls)

    def log(self, world, text):
        world.log.append(f"[{world.frame / 60:5.1f}s] {self.name}: {text}")

    #  CONDITIONS (each returns True / False)

    def can_enrage(self, world):
        if self.busy("enrage"):
            return True
        low = self.hp <= self.max_hp * self.cfg["enrage_below"]
        return not self.enraged and self.free() and low

    def is_stunned(self, world):
        return self.stun_timer > 0

    def can_charge(self, world):
        if self.busy("charge"):
            return True
        if not self.free() or self.cooldowns["charge"] > 0 or not self.sees_player(world):
            return False
        return self.distance_to_player(world) >= self.cfg["charge_min_range"]

    def can_slam(self, world):
        if self.busy("slam"):
            return True
        close = self.distance_to_player(world) <= self.cfg["attack_range"] * 0.8
        return self.free() and self.cooldowns["slam"] == 0 and world.player.alive and close

    def can_volley(self, world):
        if self.busy("volley"):
            return True
        return self.free() and self.cooldowns["volley"] == 0 and self.sees_player(world)

    def knows_player(self, world):
        if not world.player.alive:
            return False
        if self.sees_player(world):
            self.last_known_pos = world.player.center
        return self.last_known_pos is not None

    #  ACTIONS (each returns SUCCESS or RUNNING)

    def enrage(self, world):
        """Once, at half health: roar, summon spiders, get faster for the rest of the fight."""
        if not self.busy("enrage"):
            self.enraged = True
            self.start("enrage", "roar", self.cfg["roar_time"])
            world.alerts.append([self.center, 300, 30])
            world.effects.shake(10)
            self.log(world, "ENRAGED, summoning spiders")
            self.summon(world)

        self.timer -= 1
        if self.timer > 0:
            return RUNNING
        self.action = None
        self.phase = None
        return SUCCESS

    def stay_stunned(self, world):
        self.stun_timer -= 1
        return RUNNING if self.stun_timer > 0 else SUCCESS

    def charge(self, world):
        """Wind up (aim follows you for the first half, then locks), then dash in a line.
        Hitting a wall stuns the boss, which is the player's best chance to hit back."""
        player = world.player
        if not self.busy("charge"):
            self.start("charge", "windup", self.cfg["charge_windup"])
            self.charge_hit = False

        if self.phase == "windup":
            if self.timer > self.cfg["charge_windup"] // 2:
                self.face(player.center)
                self.charge_dir = pygame.Vector2(self.facing)
            self.timer -= 1
            if self.timer <= 0:
                self.phase, self.timer = "dash", self.cfg["charge_frames"]
            return RUNNING

        #  DASH
        speed = self.cfg["charge_speed"]
        old_pos = pygame.Vector2(self.pos)
        self.move(self.charge_dir.x * speed, self.charge_dir.y * speed, world.walls)
        if not self.charge_hit and self.rect.colliderect(player.rect):
            self.charge_hit = player.take_damage(self.cfg["charge_damage"], self.center)

        self.timer -= 1
        if (self.pos - old_pos).length() < speed * 0.5:       # slammed into a wall
            self.stun_timer = self.cfg["stun_time"]
            world.effects.shake(12)
            world.effects.sparks(self.center + self.charge_dir * 26, WALL_COLOR, 14, 5, size=4)
            self.log(world, "hit a wall, stunned")
            return self.finish("charge")
        if self.timer <= 0:
            return self.finish("charge")
        return RUNNING

    def slam(self, world):
        """Wind up (the ring grows), then damage everything inside the radius."""
        if not self.busy("slam"):
            self.start("slam", "windup", self.cfg["slam_windup"])

        self.timer -= 1
        if self.timer > 0:
            return RUNNING

        player = world.player
        if player.alive and self.distance_to_player(world) <= self.cfg["attack_range"]:
            player.take_damage(self.cfg["slam_damage"], self.center)
        world.alerts.append([self.center, self.cfg["attack_range"], 20])
        world.effects.shake(8)
        world.effects.sparks(self.center, (200, 120, 255), 20, 6, size=4)
        return self.finish("slam")

    def volley(self, world):
        """Wind up, then fire a fan of projectiles at the player."""
        player = world.player
        if not self.busy("volley"):
            self.start("volley", "windup", self.cfg["volley_windup"])

        self.face(player.center)
        self.timer -= 1
        if self.timer > 0:
            return RUNNING

        count = self.cfg["volley_count_enraged"] if self.enraged else self.cfg["volley_count"]
        spread = self.cfg["volley_spread"]
        for i in range(count):
            angle = -spread / 2 + spread * i / (count - 1)
            world.projectiles.append(Projectile(
                self.center, self.facing.rotate(angle),
                self.cfg["projectile_speed"], self.cfg["projectile_damage"]))
        return self.finish("volley")

    def hunt(self, world):
        """Walk toward the player (straight if the line is clear, A* if not)."""
        sees = self.sees_player(world)
        target = world.player.center if sees else self.last_known_pos
        to_target = target - self.center

        if not sees and to_target.length() < 12:
            self.last_known_pos = None       # got there, nothing found
            return SUCCESS
        if to_target.length() < 45:          # close enough, don't push into the player
            self.face(target)
            return RUNNING

        speed = self.speed_now()
        if has_line_of_sight(self.center, target, world.walls):
            self.path = []
            self.step_toward(target, speed, world)
        else:
            self.repath_timer -= 1
            if self.repath_timer <= 0 or not self.path:
                tm = world.tilemap
                tiles = astar(tm, tm.pixel_to_tile(self.center), tm.pixel_to_tile(target))
                self.path = [tm.tile_center(t) for t in tiles]
                self.repath_timer = 20
            if self.path and (self.path[0] - self.center).length() <= speed + 1:
                self.path.pop(0)
            if self.path:
                self.step_toward(self.path[0], speed, world)
        return RUNNING

    def idle(self, world):
        self.facing = self.facing.rotate(1)
        return RUNNING

    def summon(self, world):
        """Spawn spiders near the boss but away from the player. They join the hunt right away."""
        tm = world.tilemap
        player_pos = world.player.center
        spots = [t for t in tm.floor_tiles
                 if (tm.tile_center(t) - player_pos).length() >= 5 * TILE_SIZE
                 and (tm.tile_center(t) - self.center).length() <= 4 * TILE_SIZE]
        if not spots:
            spots = list(tm.floor_tiles)

        offset = (TILE_SIZE - SPIDER["size"]) // 2
        for col, row in random.sample(spots, min(self.cfg["summon_count"], len(spots))):
            minion = Enemy(col * TILE_SIZE + offset, row * TILE_SIZE + offset, SPIDER)
            minion.alerted_by = self.name
            minion.alert_pos = player_pos
            world.enemies.append(minion)

    #  DAMAGE, UPDATE, DRAW

    def take_damage(self, amount, source_pos):
        """Heavy: barely pushed back. Takes double damage while stunned."""
        if self.stun_timer > 0:
            amount *= 2
        landed = super().take_damage(amount, source_pos)
        if landed:
            self.knockback *= 0.25
        return landed

    def update(self, world):
        self.update_physics(world.walls)
        for name in self.cooldowns:
            if self.cooldowns[name] > 0:
                self.cooldowns[name] -= 1
        if not self.alive:
            return

        self.tree.tick(self, world)

        #  BRANCH BOOKKEEPING (logged like FSM transitions so the two can be compared)
        if self.bt_branch != self.fsm.current.name:
            self.log(world, f"{self.fsm.current.name}->{self.bt_branch} (behavior tree)")
            self.fsm.current = _Named(self.bt_branch)
            self.fsm.time_in_state = 0
        else:
            self.fsm.time_in_state += 1

    def draw(self, screen):
        #  TELEGRAPHS (always visible: they're how the player reads the attacks)
        if self.action == "charge" and self.phase == "windup":
            end = self.center + self.charge_dir * 320
            locked = self.timer <= self.cfg["charge_windup"] // 2
            pygame.draw.line(screen, (255, 80, 60) if locked else (255, 170, 120),
                             self.center, end, 4 if locked else 2)
        if self.action == "slam":
            progress = 1 - self.timer / self.cfg["slam_windup"]
            radius = self.cfg["attack_range"]
            pygame.draw.circle(screen, (200, 120, 255), self.center, radius, 1)
            pygame.draw.circle(screen, (200, 120, 255), self.center, max(4, int(radius * progress)), 3)

        #  BODY
        color = self.cfg["enraged_color"] if self.enraged else self.color
        draw_boss(screen, self.center, self.facing, self.body_color(color),
                  self.enraged, self.stun_timer > 0, self.action == "volley")

        #  HEALTH BAR (below the boss, so the debug label above stays readable)
        bar = pygame.Rect(0, 0, 70, 6)
        bar.midtop = (self.rect.centerx, self.rect.bottom + 6)
        pygame.draw.rect(screen, HP_BG, bar)
        pygame.draw.rect(screen, HP_FG, (bar.x, bar.y, bar.width * self.hp / self.max_hp, bar.height))