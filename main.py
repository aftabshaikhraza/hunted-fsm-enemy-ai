import asyncio
import random
import sys
import pygame
from settings import *
from tilemap import TileMap
from level_gen import generate_level
from player import Player
from enemy import Enemy
from boss import Boss
from enemy_types import SPIDER, PIG_FOLK
from world import World
from debug import draw_debug_under, draw_debug_over, draw_panel, state_of
from level_loader import load_all_levels
from menu import (MAIN_MENU_OPTIONS, draw_main_menu, draw_level_select,
                  draw_pause_menu, draw_controls_screen)

#  ENEMIES PER ROUND
ENEMY_LINEUP = [SPIDER, SPIDER, PIG_FOLK, PIG_FOLK]

#  MENU KEYS
CONFIRM_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
BACK_KEYS = (pygame.K_ESCAPE, pygame.K_BACKSPACE)
PAUSE_KEYS = (pygame.K_p, pygame.K_ESCAPE)
ROLL_KEYS = (pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_k)

#  BROWSER BUILD (pygbag runs the game in the browser, where "Quit" makes no sense)
WEB = sys.platform == "emscripten"


def tile_to_spawn(tile, size=36):
    """Top-left pixel position that centers an entity of this size in a tile."""
    offset = (TILE_SIZE - size) // 2
    return tile[0] * TILE_SIZE + offset, tile[1] * TILE_SIZE + offset


def create_world(level=None):
    """Build a world: a random map when level is None, otherwise a level from a file."""
    if level is None:
        seed = random.randint(0, 999999)
        layout, player_tile, enemy_tiles = generate_level(seed, len(ENEMY_LINEUP))
        spawns = [(tile, cfg, None) for tile, cfg in zip(enemy_tiles, ENEMY_LINEUP)]
        log_line = f"New map #{seed}"
    else:
        seed = None
        layout, player_tile, spawns = level["layout"], level["player"], level["spawns"]
        log_line = f"Level: {level['name']}"

    tilemap = TileMap(layout)
    player = Player(*tile_to_spawn(player_tile))
    world = World(tilemap, player)
    world.seed = seed
    world.exit_tile = level["exit"] if level else None

    Enemy.count = 0     # names restart at #1 on every new map
    world.enemies = []
    for tile, cfg, route in spawns:
        enemy_class = Boss if cfg.get("boss") else Enemy     # the boss runs a behavior tree
        world.enemies.append(enemy_class(*tile_to_spawn(tile, cfg["size"]), cfg, route))
    world.log.append(f"[  0.0s] {log_line}")
    return world


def current_level(levels, level_index):
    """The level being played, or None in random map mode."""
    return levels[level_index] if level_index is not None else None


def is_won(world):
    """Stealth levels: reached the exit. Everything else: every enemy is dead."""
    if world.stealth:
        return world.escaped
    return world.player.alive and not world.enemies


def raise_alarm(world):
    """Stealth: the first enemy to spot the player sets off an alarm for everyone."""
    world.spotted = True
    world.alerts.append([world.player.center, ALARM_RADIUS, 30])
    world.log.append(f"[{world.frame / 60:5.1f}s] ALARM! Player spotted")
    for enemy in world.enemies:
        if state_of(enemy) in ("Wander", "Ambush", "Patrol", "Suspicious", "Search"):
            enemy.alerted_by = "the alarm"
            enemy.alert_pos = world.player.center


def draw_exit(screen, world, font):
    """Green exit tile with a label (stealth levels only)."""
    if world.exit_tile is None:
        return
    col, row = world.exit_tile
    rect = pygame.Rect(col * TILE_SIZE, row * TILE_SIZE, TILE_SIZE, TILE_SIZE).inflate(-6, -6)
    pygame.draw.rect(screen, (30, 70, 50), rect)
    pygame.draw.rect(screen, EXIT_COLOR, rect, 2)
    label = font.render("EXIT", True, EXIT_COLOR)
    screen.blit(label, label.get_rect(center=rect.center))


def draw_stealth_status(screen, world, font):
    """UNSEEN / ALARM! banner at the top of the map (stealth levels only)."""
    if not world.stealth or is_won(world) or not world.player.alive:
        return
    text, color = ("ALARM!", DEFEAT_COLOR) if world.spotted else ("UNSEEN", EXIT_COLOR)
    label = font.render(text, True, color)
    rect = label.get_rect(center=(SCREEN_WIDTH // 2, TILE_SIZE // 2))
    pygame.draw.rect(screen, (0, 0, 0), rect.inflate(16, 8))
    screen.blit(label, rect)


def draw_suspicion(screen, world, font):
    """Stealth only: a ? with a filling meter while an enemy is suspicious, ! once it hunts."""
    if not world.stealth:
        return
    for enemy in world.enemies:
        hunting = state_of(enemy) in ("Chase", "Attack")
        if not hunting and enemy.suspicion <= 0:
            continue

        x = enemy.rect.right + 9
        mark, color = ("!", DEFEAT_COLOR) if hunting else ("?", YELLOW)
        label = font.render(mark, True, color)
        screen.blit(label, label.get_rect(midbottom=(x, enemy.rect.top + 16)))

        if not hunting:     # vertical meter that fills from the bottom
            bar = pygame.Rect(x - 3, enemy.rect.top + 18, 6, 18)
            filled = int(bar.height * enemy.suspicion)
            pygame.draw.rect(screen, (50, 50, 70), bar)
            pygame.draw.rect(screen, color, (bar.x, bar.bottom - filled, bar.width, filled))


def pause_options(level_index):
    """Pause menu entries. The second one depends on the mode."""
    second = "Restart level" if level_index is not None else "New map"
    options = ["Resume", second, "Controls", "Main menu"]
    return options if WEB else options + ["Quit"]


def draw_end_screen(screen, huge_font, medium_font, heading, color, lines):
    """Dim the map and show a big heading with a few lines underneath."""
    shade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    shade.fill((0, 0, 0, 170))
    screen.blit(shade, (0, 0))

    cx = SCREEN_WIDTH // 2
    cy = SCREEN_HEIGHT // 2

    shadow = huge_font.render(heading, True, (0, 0, 0))
    title = huge_font.render(heading, True, color)
    screen.blit(shadow, shadow.get_rect(center=(cx + 3, cy - 37)))
    screen.blit(title, title.get_rect(center=(cx, cy - 40)))

    for i, line in enumerate(lines):
        text = medium_font.render(line, True, WHITE)
        screen.blit(text, text.get_rect(center=(cx, cy + 20 + i * 28)))


async def main():
    #  SETUP (runs once)
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()

    font = pygame.font.Font(None, LABEL_FONT_SIZE)
    small_font = pygame.font.Font(None, 17)
    title_font = pygame.font.Font(None, 44)
    big_font = pygame.font.Font(None, 44)
    huge_font = pygame.font.Font(None, 96)
    medium_font = pygame.font.Font(None, 30)
    menu_fonts = (huge_font, big_font, medium_font, font)
    view = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))    # the map is drawn here, then shaken

    world = create_world()      # shown frozen behind the menu
    flags = {"debug": True, "paused": False, "slow": False}

    #  LEVELS (from the levels folder)
    levels = load_all_levels()
    level_names = [level["name"] + ("  (stealth)" if level["exit"] else "") for level in levels]
    level_index = None          # None = random map mode, number = playing that level

    #  SCREEN STATE ("menu", "levels", "controls", "playing" or "paused")
    game_state = "menu"
    menu_index = 0
    select_index = 0
    pause_index = 0
    controls_back = "menu"      # where Esc on the controls screen returns to

    #  GAME LOOP (runs 60 times per second)
    running = True
    while running:

        # 1. EVENTS
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type != pygame.KEYDOWN:
                continue

            #  MAIN MENU KEYS
            if game_state == "menu":
                if event.key == pygame.K_UP:
                    menu_index = (menu_index - 1) % len(MAIN_MENU_OPTIONS)
                elif event.key == pygame.K_DOWN:
                    menu_index = (menu_index + 1) % len(MAIN_MENU_OPTIONS)
                elif event.key in CONFIRM_KEYS:
                    choice = MAIN_MENU_OPTIONS[menu_index]
                    if choice == "Random map":
                        level_index = None
                        world = create_world()
                        flags["paused"] = False
                        game_state = "playing"
                    elif choice == "Levels":
                        select_index = 0
                        game_state = "levels"
                    elif choice == "Controls":
                        controls_back = "menu"
                        game_state = "controls"
                    elif choice == "Quit":
                        running = False

            #  LEVEL SELECT KEYS
            elif game_state == "levels":
                entries = len(levels) + 1       # the levels plus Back
                if event.key == pygame.K_UP:
                    select_index = (select_index - 1) % entries
                elif event.key == pygame.K_DOWN:
                    select_index = (select_index + 1) % entries
                elif event.key in BACK_KEYS:
                    game_state = "menu"
                elif event.key in CONFIRM_KEYS:
                    if select_index == len(levels):     # Back
                        game_state = "menu"
                    else:
                        level_index = select_index
                        world = create_world(levels[level_index])
                        flags["paused"] = False
                        game_state = "playing"

            #  PAUSE MENU KEYS
            elif game_state == "paused":
                options = pause_options(level_index)
                if event.key == pygame.K_UP:
                    pause_index = (pause_index - 1) % len(options)
                elif event.key == pygame.K_DOWN:
                    pause_index = (pause_index + 1) % len(options)
                elif event.key in PAUSE_KEYS:
                    flags["paused"] = False
                    game_state = "playing"
                elif event.key in CONFIRM_KEYS:
                    choice = options[pause_index]
                    if choice == "Resume":
                        flags["paused"] = False
                        game_state = "playing"
                    elif choice in ("New map", "Restart level"):
                        world = create_world(current_level(levels, level_index))
                        flags["paused"] = False
                        game_state = "playing"
                    elif choice == "Controls":
                        controls_back = "paused"
                        game_state = "controls"
                    elif choice == "Main menu":
                        flags["paused"] = False
                        menu_index = 0
                        game_state = "menu"
                    elif choice == "Quit":
                        running = False

            #  CONTROLS SCREEN KEYS
            elif game_state == "controls":
                if event.key in CONFIRM_KEYS or event.key in BACK_KEYS:
                    game_state = controls_back

            #  GAMEPLAY KEYS
            elif game_state == "playing":
                game_over = not world.player.alive or is_won(world)
                if event.key in (pygame.K_j, pygame.K_SPACE) and not world.stealth:
                    world.player.start_attack()     # no attacking on stealth levels
                if event.key in ROLL_KEYS:
                    world.player.start_roll()
                if event.key == pygame.K_t:
                    flags["debug"] = not flags["debug"]
                if event.key == pygame.K_m:
                    flags["slow"] = not flags["slow"]
                if event.key == pygame.K_n:
                    if level_index is None:
                        world = create_world()      # random mode: new map anytime
                    elif is_won(world) and level_index < len(levels) - 1:
                        level_index += 1            # levels: next one only after a win
                        world = create_world(levels[level_index])
                if event.key == pygame.K_r and game_over:
                    world = create_world(current_level(levels, level_index))
                if event.key in PAUSE_KEYS and not game_over:
                    flags["paused"] = True
                    pause_index = 0
                    game_state = "paused"
                elif event.key == pygame.K_ESCAPE and game_over:
                    menu_index = 0
                    game_state = "menu"     # Esc on the win/death screen

        # 2. UPDATE (only while playing; the world freezes once you escape)
        if game_state == "playing" and not world.escaped:
            world.frame += 1

            keys = pygame.key.get_pressed()
            world.player.update(keys, world)

            for enemy in world.enemies:
                enemy.update(world)

            #  STEALTH: alarm and exit
            if world.stealth and world.player.alive:
                hunting = any(state_of(e) in ("Chase", "Attack") for e in world.enemies)
                if hunting and not world.spotted:
                    raise_alarm(world)
                if world.tilemap.pixel_to_tile(world.player.center) == world.exit_tile:
                    world.escaped = True

            for projectile in world.projectiles:
                projectile.update(world)
            world.projectiles = [p for p in world.projectiles if p.alive]

            for alert in world.alerts:
                alert[2] -= 1
            world.alerts = [a for a in world.alerts if a[2] > 0]

            #  EFFECTS (turn this frame's hits into sparks, numbers and shake)
            for entity in [world.player] + world.enemies:
                for amount in entity.damage_taken:
                    world.effects.hit(entity, amount, is_player=entity is world.player)
                entity.damage_taken.clear()
            world.effects.update()

            # Remove dead enemies
            for enemy in world.enemies:
                if not enemy.alive:
                    world.log.append(f"[{world.frame / 60:5.1f}s] {enemy.name}: died")
            world.enemies = [e for e in world.enemies if e.alive]
            world.log = world.log[-10:]

            # Record the moment the game was won or lost
            game_over = not world.player.alive or is_won(world)
            if game_over and world.end_time is None:
                world.end_time = world.frame / 60

        # 3. DRAW (the map goes on its own surface so it can shake without moving the panel)
        world.tilemap.draw(view)
        draw_exit(view, world, font)

        show_debug = flags["debug"] and game_state in ("playing", "paused")
        if show_debug:
            draw_debug_under(view, world)

        for enemy in world.enemies:
            enemy.draw(view)
        world.player.draw(view)
        for projectile in world.projectiles:
            projectile.draw(view)

        if show_debug:
            draw_debug_over(view, world, font)
        draw_suspicion(view, world, medium_font)
        world.effects.draw(view)

        screen.fill(BLACK, (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT))
        screen.blit(view, world.effects.offset())

        draw_panel(screen, world, (font, small_font, title_font), flags)
        if game_state in ("playing", "paused"):
            draw_stealth_status(screen, world, big_font)

        #  END SCREEN HINTS (depend on the mode)
        last_level = level_index is not None and level_index == len(levels) - 1
        if level_index is None:
            death_hint = win_hint = "R: new map      Esc: main menu"
        else:
            death_hint = "R: retry      Esc: main menu"
            if last_level:
                win_hint = "R: replay      Esc: main menu"
            else:
                win_hint = "R: replay      N: next level      Esc: main menu"

        if game_state == "menu":
            draw_main_menu(screen, menu_fonts, menu_index)
        elif game_state == "levels":
            draw_level_select(screen, menu_fonts, level_names, select_index)
        elif game_state == "paused":
            draw_pause_menu(screen, menu_fonts, pause_options(level_index), pause_index)
        elif game_state == "controls":
            draw_controls_screen(screen, menu_fonts)
        elif not world.player.alive:
            draw_end_screen(screen, huge_font, medium_font, "YOU DIED", DEFEAT_COLOR, [
                f"Survived {world.end_time:.1f}s    Enemies left: {len(world.enemies)}",
                death_hint,
            ])
        elif is_won(world):
            if world.stealth:
                heading = "ESCAPED" if world.spotted else "GHOST"
                summary = "Spotted, but you got out" if world.spotted else "Reached the exit unseen"
            else:
                heading = "YOU WIN!"
                summary = "All enemies died"
            lines = [summary]
            if last_level:
                lines.append("All levels cleared!")
            lines.append(f"Time taken: {world.end_time:.1f}s    HP left: {int(world.player.hp)}/{world.player.max_hp}")
            lines.append(win_hint)
            draw_end_screen(screen, huge_font, medium_font, heading, VICTORY_COLOR, lines)

        pygame.display.flip()
        slow = flags["slow"] and game_state == "playing"
        clock.tick(15 if slow else FPS)
        await asyncio.sleep(0)      # lets the browser build breathe (does nothing on desktop)

    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())