import pygame
import main
from level_loader import load_all_levels
from debug import state_of


def warden_world():
    level = next(l for l in load_all_levels() if l["name"] == "Warden")
    world = main.create_world(level)
    return world, world.enemies[0]


def tick(world, boss, frames=1):
    for _ in range(frames):
        world.frame += 1
        boss.update(world)


def test_boss_uses_behavior_tree_not_fsm():
    world, boss = warden_world()
    assert boss.name == "Warden"
    assert hasattr(boss, "tree")
    tick(world, boss)
    assert boss.bt_branch in ("Hunt", "Volley", "Charge", "Slam", "Idle")


def test_enrage_at_half_health_summons_spiders_once():
    world, boss = warden_world()
    boss.hp = boss.max_hp * 0.4
    tick(world, boss)
    assert boss.enraged and state_of(boss) == "Enrage"
    assert len(world.enemies) == 3          # the boss plus two spiders

    tick(world, boss, 200)
    assert len(world.enemies) == 3          # enrage only happens once


def test_stunned_beats_attacking():
    world, boss = warden_world()
    boss.stun_timer = 30
    boss.cooldowns = {"charge": 0, "slam": 0, "volley": 0}
    tick(world, boss)
    assert state_of(boss) == "Stunned"


def test_double_damage_while_stunned():
    world, boss = warden_world()
    boss.take_damage(20, boss.center + pygame.Vector2(10, 0))
    normal = boss.max_hp - boss.hp

    world, boss = warden_world()
    boss.stun_timer = 30
    boss.take_damage(20, boss.center + pygame.Vector2(10, 0))
    assert boss.max_hp - boss.hp == 2 * normal


def test_charge_into_wall_stuns_the_boss():
    world, boss = warden_world()
    wall_side = pygame.Vector2(-1, 0)
    boss.action, boss.phase, boss.timer = "charge", "dash", 60
    boss.charge_dir = wall_side
    for _ in range(80):
        tick(world, boss)
        if boss.stun_timer > 0:
            break
    assert boss.stun_timer > 0