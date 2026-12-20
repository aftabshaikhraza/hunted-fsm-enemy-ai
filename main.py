import random
import pygame
from settings import *
from tilemap import TileMap
from level_gen import generate_level
from player import Player
from enemy import Enemy
from enemy_types import SPIDER, PIG_FOLK
from world import World
from debug import draw_debug_under, draw_debug_over, draw_panel
from menu import MAIN_MENU_OPTIONS, draw_main_menu, draw_controls_screen

#  ENEMIES PER ROUND
ENEMY_LINEUP = [SPIDER, SPIDER, PIG_FOLK, PIG_FOLK]

#  MENU KEYS
CONFIRM_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)
BACK_KEYS = (pygame.K_ESCAPE, pygame.K_BACKSPACE)


def tile_to_spawn(tile, size=36):
    """Top-left pixel position that centers an entity of this size in a tile."""
    offset = (TILE_SIZE - size) // 2
    return tile[0] * TILE_SIZE + offset, tile[1] * TILE_SIZE + offset


def create_world():
    """Build a fresh random level. Called at the start, on restart, and on N."""
    seed = random.randint(0, 999999)
    layout, player_tile, enemy_tiles = generate_level(seed, len(ENEMY_LINEUP))

    tilemap = TileMap(layout)
    player = Player(*tile_to_spawn(player_tile))
    world = World(tilemap, player)
    world.seed = seed

    Enemy.count = 0     # names restart at #1 on every new map
    world.enemies = [
        Enemy(*tile_to_spawn(tile, cfg["size"]), cfg)
        for tile, cfg in zip(enemy_tiles, ENEMY_LINEUP)
    ]
    world.log.append(f"[  0.0s] New map #{seed}")
    return world


def draw_center_message(screen, font, text):
    """Small message in the middle of the map, on a dark background."""
    msg = font.render(text, True, WHITE)
    rect = msg.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
    pygame.draw.rect(screen, (0, 0, 0), rect.inflate(24, 16))
    screen.blit(msg, rect)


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


def main():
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

    world = create_world()      # shown frozen behind the menu
    flags = {"debug": True, "paused": False, "slow": False}

    #  SCREEN STATE ("menu", "controls" or "playing")
    game_state = "menu"
    menu_index = 0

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
                    if choice == "Start":
                        world = create_world()
                        flags["paused"] = False
                        game_state = "playing"
                    elif choice == "Controls":
                        game_state = "controls"
                    elif choice == "Quit":
                        running = False

            #  CONTROLS SCREEN KEYS
            elif game_state == "controls":
                if event.key in CONFIRM_KEYS or event.key in BACK_KEYS:
                    game_state = "menu"

            #  GAMEPLAY KEYS
            elif game_state == "playing":
                if event.key in (pygame.K_j, pygame.K_SPACE) and not flags["paused"]:
                    world.player.start_attack()
                if event.key == pygame.K_t:
                    flags["debug"] = not flags["debug"]
                if event.key == pygame.K_p:
                    flags["paused"] = not flags["paused"]
                if event.key == pygame.K_m:
                    flags["slow"] = not flags["slow"]
                if event.key == pygame.K_r and (not world.player.alive or not world.enemies):
                    world = create_world()
                if event.key == pygame.K_n:
                    world = create_world()      # new random map at any time

        # 2. UPDATE (only while playing and not paused)
        if game_state == "playing" and not flags["paused"]:
            world.frame += 1

            keys = pygame.key.get_pressed()
            world.player.update(keys, world)

            for enemy in world.enemies:
                enemy.update(world)

            for projectile in world.projectiles:
                projectile.update(world)
            world.projectiles = [p for p in world.projectiles if p.alive]

            for alert in world.alerts:
                alert[2] -= 1
            world.alerts = [a for a in world.alerts if a[2] > 0]

            # Remove dead enemies
            for enemy in world.enemies:
                if not enemy.alive:
                    world.log.append(f"[{world.frame / 60:5.1f}s] {enemy.name}: died")
            world.enemies = [e for e in world.enemies if e.alive]
            world.log = world.log[-10:]

            # Record the moment the game was won or lost
            game_over = not world.player.alive or not world.enemies
            if game_over and world.end_time is None:
                world.end_time = world.frame / 60

        # 3. DRAW
        world.tilemap.draw(screen)

        show_debug = flags["debug"] and game_state == "playing"
        if show_debug:
            draw_debug_under(screen, world)

        for enemy in world.enemies:
            enemy.draw(screen)
        world.player.draw(screen)
        for projectile in world.projectiles:
            projectile.draw(screen)

        if show_debug:
            draw_debug_over(screen, world, font)

        draw_panel(screen, world, (font, small_font, title_font), flags)

        if game_state == "menu":
            draw_main_menu(screen, menu_fonts, menu_index)
        elif game_state == "controls":
            draw_controls_screen(screen, menu_fonts)
        elif not world.player.alive:
            draw_end_screen(screen, huge_font, medium_font, "YOU DIED", DEFEAT_COLOR, [
                f"Survived {world.end_time:.1f}s    Enemies left: {len(world.enemies)}",
                "Press R for a new map",
            ])
        elif not world.enemies:
            draw_end_screen(screen, huge_font, medium_font, "YOU WIN!", VICTORY_COLOR, [
                "All enemies died",
                f"Time taken: {world.end_time:.1f}s    HP left: {int(world.player.hp)}/{world.player.max_hp}",
                "Press R for a new map",
            ])
        elif flags["paused"]:
            draw_center_message(screen, big_font, "PAUSED")

        pygame.display.flip()
        slow = flags["slow"] and game_state == "playing"
        clock.tick(15 if slow else FPS)

    pygame.quit()


if __name__ == "__main__":
    main()