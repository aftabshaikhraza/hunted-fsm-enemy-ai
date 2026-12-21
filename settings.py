#  SCREEN
TILE_SIZE = 48                       # each tile is 48x48 pixels
COLS = 16                            # tiles across
ROWS = 12                            # tiles down
SCREEN_WIDTH = TILE_SIZE * COLS      # 768 pixels
SCREEN_HEIGHT = TILE_SIZE * ROWS     # 576 pixels
FPS = 60                             # frames per second
TITLE = "HUNTED - Finite State Enemy AI"
GAME_NAME = "HUNTED"
GAME_SUBTITLE = "Enemies that see, hunt, search & flee"
ACCENT_COLOR = (255, 150, 50)        # orange accent for the title
VICTORY_COLOR = (255, 210, 80)       # gold
DEFEAT_COLOR = (235, 60, 60)         # red

#  COLORS (Red, Green, Blue)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

#  MAP COLORS
FLOOR_COLOR = (34, 32, 52)       # dark purple-grey
WALL_COLOR = (90, 90, 110)       # lighter grey
GRID_COLOR = (45, 43, 65)        # faint grid lines 

# ENTITY COLORS
ENEMY_COLOR = (200, 60, 60)  #RED 

# UI
LABEL_FONT_SIZE = 20

#  COMBAT COLORS
YELLOW = (255, 220, 80)
HIT_FLASH = (255, 120, 120)
HP_BG = (90, 20, 20)
HP_FG = (80, 200, 90)

#  PLAYER COMBAT
PLAYER_MAX_HP = 100
PLAYER_DAMAGE = 20
PLAYER_ATTACK_DURATION = 10      # frames the sword hitbox is active
PLAYER_ATTACK_COOLDOWN = 25      # frames between swings

#  AI DEBUG COLORS
PATH_COLOR = (90, 200, 255)      # blue dots = planned A* path
MEMORY_COLOR = (255, 160, 60)    # orange X = last known player position

#  PROJECTILES
PROJECTILE_COLOR = (255, 180, 80)

#  DEBUG PANEL
PANEL_WIDTH = 360
WINDOW_WIDTH = SCREEN_WIDTH + PANEL_WIDTH    # map + side panel
PANEL_BG = (18, 18, 26)

#  STATE COLORS (used for labels, vision cones, legend)
STATE_COLORS = {
    "Wander": (120, 200, 120),   # green
    "Ambush": (170, 110, 220),   # purple
    "Chase":  (255, 150, 50),    # orange
    "Search": (240, 220, 80),    # yellow
    "Attack": (235, 60, 60),     # red
    "Flee":   (80, 160, 255),    # blue
    "Suspicious": (90, 220, 200),    # teal (stealth levels only)
    "Patrol": (240, 140, 200),   # pink (enemies with a route in the level file)
}

#  RANDOM MAP GENERATION
PILLARS_MIN = 6
PILLARS_MAX = 9
PLAYER_SAFE_RADIUS = 2      # tiles kept clear around the player spawn
MIN_ENEMY_DISTANCE = 6      # enemies spawn at least this many tiles from the player
ENEMY_SPACING = 3           # enemies spawn at least this many tiles apart


#  DODGE ROLL
ROLL_SPEED = 9                  # pixels per frame while rolling (walking is 4)
ROLL_FRAMES = 14                # how long a roll lasts
ROLL_IFRAMES = 11               # invulnerable for the first 11 frames, then a short recovery
ROLL_COOLDOWN = 50              # frames before you can roll again
ROLL_TRAIL = 6                  # afterimages drawn behind a roll
ROLL_COLOR = (120, 220, 255)    # light blue

#  STEALTH
EXIT_COLOR = (80, 220, 140)     # green exit tile
ALARM_RADIUS = 400              # size of the alarm ring drawn around the player

#  DETECTION (stealth levels: suspicion builds up before an enemy spots you)
SUSPICION_GAIN = 1 / 90         # per frame at the edge of vision (1.5 s to fill)
SUSPICION_CLOSE_BONUS = 3       # point-blank it fills up to 4x faster
HEARD_GAIN = 1 / 40             # per frame while an enemy can hear you
SUSPICION_DECAY = 1 / 240       # per frame while the enemy senses nothing (4 s to drain)
SUSPICIOUS_AT = 0.35            # above this the enemy stops to investigate
SUSPICIOUS_TURN = 3             # degrees per frame a suspicious enemy turns toward you

#  SNEAK
SNEAK_SPEED = 2                 # walking is 4
SNEAK_HEARING = 0.3             # sneaking shrinks enemy hearing range to 30%
SNEAK_COLOR = (140, 140, 160)   # player looks dimmer while sneaking

#  PATROL
PATROL_PAUSE = 50               # frames spent looking around at each waypoint
PATROL_LOOK_ANGLE = 50          # how far (degrees) the view sweeps left and right while paused

#  BOSS BRANCH COLORS (behavior tree branches, shown like FSM states)
BOSS_COLORS = {
    "Enrage": (255, 60, 120),
    "Stunned": (255, 230, 120),
    "Charge": (255, 90, 60),
    "Slam": (200, 120, 255),
    "Volley": (255, 170, 80),
    "Hunt": (255, 150, 50),
    "Idle": (160, 160, 175),
}