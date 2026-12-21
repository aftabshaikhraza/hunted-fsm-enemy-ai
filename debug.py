import pygame
from settings import *


#  HELPERS

def state_of(enemy):
    return enemy.fsm.current.name if enemy.fsm.current else ""


def state_color(name):
    """Color for an FSM state or a boss behavior tree branch."""
    return STATE_COLORS.get(name) or BOSS_COLORS.get(name) or WHITE


def clip_ray(start, end, walls):
    """Shorten a ray so it stops at the first wall it hits."""
    closest = end
    closest_dist = (end - start).length()
    for wall in walls:
        hit = wall.clipline((start.x, start.y), (end.x, end.y))
        if hit:
            for point in hit:
                p = pygame.Vector2(point)
                d = (p - start).length()
                if d < closest_dist:
                    closest = p
                    closest_dist = d
    return closest


def vision_cone_points(enemy, walls, rays=16):
    """Polygon of what the enemy can see: a fan of rays, each cut short by walls."""
    half = enemy.cfg["vision_angle"] / 2
    points = [enemy.center]
    for i in range(rays + 1):
        angle = -half + i * (2 * half / rays)
        direction = enemy.facing.rotate(angle)
        end = enemy.center + direction * enemy.cfg["vision_range"]
        points.append(clip_ray(enemy.center, end, walls))
    return points


def draw_bar(screen, rect, ratio, color):
    pygame.draw.rect(screen, HP_BG, rect)
    pygame.draw.rect(screen, color, (rect.x, rect.y, rect.width * max(0, ratio), rect.height))


#  MAP OVERLAY: drawn UNDER the entities

def draw_debug_under(screen, world):
    # Transparent shapes go on a separate see-through layer
    overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)

    for enemy in world.enemies:
        color = state_color(state_of(enemy))

        # Vision cone (cut off by walls)
        rays = 48 if enemy.cfg["vision_angle"] > 180 else 16     # all-round vision needs more rays
        pygame.draw.polygon(overlay, (*color, 40), vision_cone_points(enemy, world.walls, rays))

        # Hearing range (white), attack range (state color)
        pygame.draw.circle(overlay, (255, 255, 255, 70), enemy.center, enemy.cfg["hearing_range"], 1)
        pygame.draw.circle(overlay, (*color, 110), enemy.center, enemy.cfg["attack_range"], 1)

        # Keep-away distance (ranged enemies only)
        if "keep_away" in enemy.cfg:
            pygame.draw.circle(overlay, (255, 255, 255, 45), enemy.center, enemy.cfg["keep_away"], 1)

    # Expanding alert rings (enemy calling for help)
    for pos, radius, frames_left in world.alerts:
        progress = 1 - frames_left / 30
        alpha = int(200 * (1 - progress))
        pygame.draw.circle(overlay, (255, 255, 255, alpha), pos, max(2, int(radius * progress)), 3)

    screen.blit(overlay, (0, 0))

    for enemy in world.enemies:
        state = state_of(enemy)

        # A* path
        if enemy.path:
            pygame.draw.lines(screen, PATH_COLOR, False, [enemy.center] + enemy.path, 1)
            for point in enemy.path:
                pygame.draw.circle(screen, PATH_COLOR, point, 3)

        # Last known player position
        if state in ("Chase", "Search") and enemy.last_known_pos:
            x, y = enemy.last_known_pos
            pygame.draw.line(screen, MEMORY_COLOR, (x - 6, y - 6), (x + 6, y + 6), 2)
            pygame.draw.line(screen, MEMORY_COLOR, (x - 6, y + 6), (x + 6, y - 6), 2)

        # Patrol route (loop through the waypoints)
        if enemy.route:
            pygame.draw.lines(screen, STATE_COLORS["Patrol"], True, enemy.route, 1)
            for point in enemy.route:
                pygame.draw.circle(screen, STATE_COLORS["Patrol"], point, 4, 1)

        # Ambush post
        elif enemy.cfg["idle_state"] == "Ambush":
            hx, hy = enemy.home
            pygame.draw.rect(screen, STATE_COLORS["Ambush"], (hx - 5, hy - 5, 10, 10), 1)


#  MAP OVERLAY: drawn OVER the entities

def draw_debug_over(screen, world, font):
    for enemy in world.enemies:
        state = state_of(enemy)
        color = state_color(state)

        # Facing direction
        end = enemy.center + enemy.facing * 25
        pygame.draw.line(screen, WHITE, enemy.center, end, 2)

        # State label with time in state, on a dark background
        text = f"{state} {enemy.fsm.time_in_state / 60:.1f}s"
        label = font.render(text, True, color)
        label_rect = label.get_rect(midbottom=(enemy.rect.centerx, enemy.rect.top - 11))
        pygame.draw.rect(screen, (0, 0, 0), label_rect.inflate(6, 2))
        screen.blit(label, label_rect)


#  SIDE PANEL

def draw_panel(screen, world, fonts, flags):
    font, small, title = fonts
    panel = pygame.Rect(SCREEN_WIDTH, 0, PANEL_WIDTH, SCREEN_HEIGHT)
    pygame.draw.rect(screen, PANEL_BG, panel)
    screen.set_clip(panel)            # nothing drawn here can spill onto the map

    x = SCREEN_WIDTH + 12
    y = 8
    gray = (160, 160, 175)

    #  TITLE (letter-spaced with a drop shadow)
    spaced_name = " ".join(GAME_NAME)
    shadow = title.render(spaced_name, True, (0, 0, 0))
    name = title.render(spaced_name, True, ACCENT_COLOR)
    screen.blit(shadow, (x + 2, y + 2))
    screen.blit(name, (x, y))
    y += 34
    screen.blit(small.render(GAME_SUBTITLE, True, gray), (x, y))
    y += 16
    pygame.draw.line(screen, ACCENT_COLOR, (x, y), (SCREEN_WIDTH + PANEL_WIDTH - 12, y), 2)
    y += 8

    #  CONTROLS
    for line in ["Arrow keys move    J / Space attack    Shift roll",
                 "T debug    P / Esc pause    M slow-mo    N new map"]:
        screen.blit(small.render(line, True, gray), (x, y))
        y += 15

    on_off = lambda v: "ON" if v else "off"
    status = f"Debug: {on_off(flags['debug'])}    Paused: {on_off(flags['paused'])}    Slow-mo: {on_off(flags['slow'])}"
    screen.blit(small.render(status, True, WHITE), (x, y + 4))
    y += 26

    #  PLAYER
    player = world.player
    screen.blit(font.render("PLAYER", True, WHITE), (x, y))
    y += 18
    draw_bar(screen, pygame.Rect(x, y, 200, 10), player.hp / player.max_hp, HP_FG)
    screen.blit(small.render(f"{int(player.hp)}/{player.max_hp}", True, WHITE), (x + 210, y - 2))
    y += 22

    #  ENEMIES
    screen.blit(font.render("ENEMIES", True, WHITE), (x, y))
    y += 16
    screen.blit(small.render("HP ticks: red = flee below, blue = recover above", True, gray), (x, y))
    y += 18

    for enemy in world.enemies:
        state = state_of(enemy)
        color = state_color(state)
        screen.blit(font.render(enemy.name, True, WHITE), (x, y))
        screen.blit(font.render(f"{state}  {enemy.fsm.time_in_state / 60:.1f}s", True, color), (x + 110, y))
        y += 16

        bar = pygame.Rect(x, y, 200, 8)
        draw_bar(screen, bar, enemy.hp / enemy.max_hp, HP_FG)
        for key, tick_color in (("flee_below", (235, 60, 60)), ("recover_above", (80, 160, 255))):
            tx = bar.x + bar.width * enemy.cfg[key]
            pygame.draw.line(screen, tick_color, (tx, bar.y - 3), (tx, bar.bottom + 3), 2)
        y += 16

        # Boss: show which behavior tree branch and action are running
        if hasattr(enemy, "bt_branch"):
            trace = f"BT: Root > {enemy.bt_branch} > {enemy.bt_leaf}"
            screen.blit(small.render(trace, True, color), (x, y - 4))
            y += 14

    if not world.enemies:
        screen.blit(font.render("All enemies defeated!", True, VICTORY_COLOR), (x, y))
        y += 18
    y += 6

    #  STATE LEGEND
    screen.blit(font.render("STATES", True, WHITE), (x, y))
    y += 18
    lx = x
    for name, color in STATE_COLORS.items():
        label = small.render(name, True, WHITE)
        if lx + 14 + label.get_width() > SCREEN_WIDTH + PANEL_WIDTH - 10:
            lx = x
            y += 16
        pygame.draw.rect(screen, color, (lx, y + 2, 10, 10))
        screen.blit(label, (lx + 14, y))
        lx += 14 + label.get_width() + 12
    y += 24

    #  TRANSITION LOG
    screen.blit(font.render("TRANSITION LOG", True, WHITE), (x, y))
    y += 18
    for line in world.log:
        screen.blit(small.render(line, True, gray), (x, y))
        y += 15

    screen.set_clip(None)