import os
from settings import *
from enemy_types import SPIDER, PIG_FOLK
from level_gen import is_connected

#  LEVEL FILE FORMAT
# One text file per level in the levels/ folder: 12 rows of 16 characters.
#   #  wall          .  floor          @  player start
#   S  Spider        P  Pig Folk         E  exit (makes it a stealth level)
# The file name sets the order and the name: 01_crossroads.txt -> "Crossroads"

LEVELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "levels")
ENEMY_MARKERS = {"S": SPIDER, "P": PIG_FOLK}
VALID_CHARS = set("#.@E") | set(ENEMY_MARKERS)


def level_name(filename):
    """01_sniper_gallery.txt -> "Sniper Gallery" """
    stem = os.path.splitext(filename)[0]
    number, _, rest = stem.partition("_")
    if number.isdigit() and rest:
        stem = rest
    return stem.replace("_", " ").title()


def load_level(path):
    """Read one level file. Returns a dict with name, layout (walls and floor only),
    player tile, and enemy spawns as (tile, config). Raises ValueError if broken."""
    with open(path) as f:
        rows = [line.rstrip() for line in f if line.strip()]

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
    spawns = []
    for r, row in enumerate(rows):
        for c, char in enumerate(row):
            if char == "@":
                player_tiles.append((c, r))
            elif char == "E":
                exit_tiles.append((c, r))
            elif char in ENEMY_MARKERS:
                spawns.append(((c, r), ENEMY_MARKERS[char]))

    if len(player_tiles) != 1:
        raise ValueError(f"needs exactly one player start (@), found {len(player_tiles)}")
    if len(exit_tiles) > 1:
        raise ValueError(f"can have at most one exit (E), found {len(exit_tiles)}")
    if not spawns:
        raise ValueError("needs at least one enemy (S or P)")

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