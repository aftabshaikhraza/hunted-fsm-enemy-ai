import os
from settings import *
from enemy_types import SPIDER, PIG_FOLK, BOSS
from level_gen import is_connected

#  LEVEL FILE FORMAT
# One text file per level in the levels/ folder: 12 rows of 16 characters.
#   #  wall          .  floor          @  player start
#   S  Spider        P  Pig Folk         E  exit (makes it a stealth level)
#   B  boss (the Warden; needs open space, it's bigger than one tile)
#   1-9  patrol waypoints (on floor)
# Below the map, one line per patrol route, listing waypoints in walking order:
#   route 1 2 3 4
# Each route goes to the enemy standing closest to its first waypoint.
# The file name sets the order and the name: 01_crossroads.txt -> "Crossroads"

LEVELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "levels")
ENEMY_MARKERS = {"S": SPIDER, "P": PIG_FOLK, "B": BOSS}
WAYPOINT_CHARS = set("123456789")
VALID_CHARS = set("#.@E") | set(ENEMY_MARKERS) | WAYPOINT_CHARS


def level_name(filename):
    """01_sniper_gallery.txt -> "Sniper Gallery" """
    stem = os.path.splitext(filename)[0]
    number, _, rest = stem.partition("_")
    if number.isdigit() and rest:
        stem = rest
    return stem.replace("_", " ").title()


def parse_routes(route_lines, waypoints):
    """Turn lines like "route 1 2 3" into lists of waypoint tiles."""
    routes = []
    used = set()
    for line in route_lines:
        names = line.split()[1:]
        if len(names) < 2:
            raise ValueError(f"'{line}' needs at least two waypoints")
        for name in names:
            if name not in waypoints:
                raise ValueError(f"'{line}' uses waypoint {name}, which isn't on the map")
            if name in used:
                raise ValueError(f"waypoint {name} is in more than one route")
            used.add(name)
        routes.append([waypoints[name] for name in names])

    unused = sorted(set(waypoints) - used)
    if unused:
        raise ValueError(f"waypoints not in any route: {' '.join(unused)}")
    return routes


def assign_routes(enemies, routes):
    """Give each route to the closest enemy (to its first waypoint) that has no route yet.
    Returns spawns as (tile, config, route or None)."""
    if len(routes) > len(enemies):
        raise ValueError(f"{len(routes)} routes but only {len(enemies)} enemies")

    assigned = [None] * len(enemies)
    for route in routes:
        first = route[0]
        free = [i for i in range(len(enemies)) if assigned[i] is None]
        closest = min(free, key=lambda i: (enemies[i][0][0] - first[0]) ** 2
                                          + (enemies[i][0][1] - first[1]) ** 2)
        assigned[closest] = route
    return [(tile, cfg, route) for (tile, cfg), route in zip(enemies, assigned)]


def load_level(path):
    """Read one level file. Returns a dict with name, layout (walls and floor only),
    player tile, and enemy spawns as (tile, config). Raises ValueError if broken."""
    with open(path) as f:
        lines = [line.rstrip() for line in f if line.strip()]
    rows = [line for line in lines if not line.startswith("route")]
    route_lines = [line for line in lines if line.startswith("route")]

    #  SIZE AND CHARACTERS
    if len(rows) != ROWS:
        raise ValueError(f"needs {ROWS} rows, found {len(rows)}")
    for r, row in enumerate(rows):
        if len(row) != COLS:
            raise ValueError(f"row {r + 1} needs {COLS} characters, found {len(row)}")
        bad = set(row) - VALID_CHARS
        if bad:
            raise ValueError(f"row {r + 1} has unknown characters: {' '.join(sorted(bad))}")

    #  BORDER MUST BE WALL
    border = rows[0] + rows[-1] + "".join(row[0] + row[-1] for row in rows)
    if set(border) != {"#"}:
        raise ValueError("the outer border must be all walls (#)")

    #  MARKERS -> PLAYER TILE AND ENEMY SPAWNS
    player_tiles = []
    exit_tiles = []
    enemies = []        # (tile, config)
    waypoints = {}      # "1" -> tile
    for r, row in enumerate(rows):
        for c, char in enumerate(row):
            if char == "@":
                player_tiles.append((c, r))
            elif char == "E":
                exit_tiles.append((c, r))
            elif char in ENEMY_MARKERS:
                enemies.append(((c, r), ENEMY_MARKERS[char]))
            elif char in WAYPOINT_CHARS:
                if char in waypoints:
                    raise ValueError(f"waypoint {char} is used more than once")
                waypoints[char] = (c, r)

    if len(player_tiles) != 1:
        raise ValueError(f"needs exactly one player start (@), found {len(player_tiles)}")
    if len(exit_tiles) > 1:
        raise ValueError(f"can have at most one exit (E), found {len(exit_tiles)}")
    if not enemies:
        raise ValueError("needs at least one enemy (S, P or B)")

    #  PATROL ROUTES
    routes = parse_routes(route_lines, waypoints)
    spawns = assign_routes(enemies, routes)

    #  LAYOUT WITHOUT MARKERS (markers stand on floor)
    layout = ["".join("#" if ch == "#" else "." for ch in row) for row in rows]
    if not is_connected(layout, player_tiles[0]):
        raise ValueError("some floor can't be reached from the player start")

    return {
        "name": level_name(os.path.basename(path)),
        "layout": layout,
        "player": player_tiles[0],
        "spawns": spawns,
        "exit": exit_tiles[0] if exit_tiles else None,     # None = normal combat level
    }


def load_all_levels():
    """Load every .txt file in levels/, in file name order.
    Broken files are skipped with a message in the terminal."""
    if not os.path.isdir(LEVELS_DIR):
        return []

    levels = []
    for filename in sorted(os.listdir(LEVELS_DIR)):
        if not filename.endswith(".txt"):
            continue
        try:
            levels.append(load_level(os.path.join(LEVELS_DIR, filename)))
        except ValueError as error:
            print(f"Skipping level {filename}: {error}")
    return levels