import sys
import pygame
from settings import *

#  MENU CONTENT (no Quit in the browser build: you just close the tab)
MAIN_MENU_OPTIONS = ["Random map", "Levels", "Controls"]
if sys.platform != "emscripten":
    MAIN_MENU_OPTIONS.append("Quit")

CONTROLS_LIST = [
    ("Arrow keys", "Move"),
    ("J / Space", "Attack"),
    ("Shift / K", "Dodge roll"),
    ("C (hold)", "Sneak"),
    ("P / Esc", "Pause menu"),
    ("N", "New random map / next level after a win"),
    ("R", "Retry after win or death"),
    ("T", "Debug overlay on / off"),
    ("M", "Slow motion"),
]

#  MENU COLORS
MENU_TEXT_COLOR = (170, 170, 185)    # unselected options and hints


def draw_shade(screen, alpha=215):
    """Dim the whole window (map and side panel)."""
    shade = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    shade.fill((0, 0, 0, alpha))
    screen.blit(shade, (0, 0))


def draw_text(screen, font, text, color, center, shadow=False):
    """Draw text centered on a point, with an optional drop shadow."""
    if shadow:
        back = font.render(text, True, BLACK)
        screen.blit(back, back.get_rect(center=(center[0] + 3, center[1] + 3)))
    surf = font.render(text, True, color)
    screen.blit(surf, surf.get_rect(center=center))


def draw_options(screen, font, options, selected, top_y, spacing=55):
    """Vertical option list; the selected one is orange with arrows."""
    cx = WINDOW_WIDTH // 2
    for i, option in enumerate(options):
        y = top_y + i * spacing
        if i == selected:
            draw_text(screen, font, f">  {option}  <", ACCENT_COLOR, (cx, y))
        else:
            draw_text(screen, font, option, MENU_TEXT_COLOR, (cx, y))


def draw_main_menu(screen, fonts, selected):
    """Title screen: game name, subtitle, and the option list."""
    huge_font, option_font, medium_font, small_font = fonts
    cx = WINDOW_WIDTH // 2

    draw_shade(screen)
    draw_text(screen, huge_font, GAME_NAME, ACCENT_COLOR, (cx, 150), shadow=True)
    draw_text(screen, medium_font, GAME_SUBTITLE, WHITE, (cx, 215))

    draw_options(screen, option_font, MAIN_MENU_OPTIONS, selected, 310)

    draw_text(screen, small_font, "Up / Down to choose      Enter to select",
              MENU_TEXT_COLOR, (cx, SCREEN_HEIGHT - 40))


def draw_level_select(screen, fonts, names, selected):
    """List of level files, with Back at the bottom."""
    huge_font, option_font, medium_font, small_font = fonts
    cx = WINDOW_WIDTH // 2

    draw_shade(screen)
    draw_text(screen, huge_font, "LEVELS", ACCENT_COLOR, (cx, 90), shadow=True)

    if not names:
        draw_text(screen, medium_font, "No level files found in the levels folder",
                  WHITE, (cx, 170))
    # Spacing shrinks as levels are added, so Back never runs into the hint at the bottom
    entries = len(names) + 1
    spacing = min(50, (SCREEN_HEIGHT - 90 - 170) // max(1, entries - 1))
    draw_options(screen, option_font, names + ["Back"], selected, 170, spacing=spacing)

    draw_text(screen, small_font, "Up / Down to choose      Enter to play      Esc to go back",
              MENU_TEXT_COLOR, (cx, SCREEN_HEIGHT - 40))


def draw_pause_menu(screen, fonts, options, selected):
    """Pause overlay: lighter shade so the frozen game stays visible."""
    huge_font, option_font, medium_font, small_font = fonts
    cx = WINDOW_WIDTH // 2

    draw_shade(screen, 170)
    draw_text(screen, huge_font, "PAUSED", ACCENT_COLOR, (cx, 130), shadow=True)
    draw_options(screen, option_font, options, selected, 230)

    draw_text(screen, small_font, "Up / Down to choose      Enter to select      Esc to resume",
              MENU_TEXT_COLOR, (cx, SCREEN_HEIGHT - 40))


def draw_controls_screen(screen, fonts):
    """List of keys and what they do."""
    huge_font, option_font, medium_font, small_font = fonts
    cx = WINDOW_WIDTH // 2

    draw_shade(screen)
    draw_text(screen, huge_font, "CONTROLS", ACCENT_COLOR, (cx, 110), shadow=True)

    for i, (key, action) in enumerate(CONTROLS_LIST):
        y = 190 + i * 36
        key_text = medium_font.render(key, True, ACCENT_COLOR)
        screen.blit(key_text, key_text.get_rect(midright=(cx - 20, y)))
        action_text = medium_font.render(action, True, WHITE)
        screen.blit(action_text, action_text.get_rect(midleft=(cx + 20, y)))

    draw_text(screen, small_font, "Enter or Esc to go back",
              MENU_TEXT_COLOR, (cx, SCREEN_HEIGHT - 40))