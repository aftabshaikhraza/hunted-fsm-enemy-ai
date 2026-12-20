import random
from collections import deque
from settings import *

#  PILLAR SHAPES
# Each shape is a list of (col, row) offsets from its top-left tile
SHAPES = [
    [(0, 0)],                                   # single block
    [(0, 0), (1, 0)],                           # short bar (horizontal)
    [(0, 0), (0, 1)],                           # short bar (vertical)
    [(0, 0), (1, 0), (2, 0)],                   # long bar (horizontal)
    [(0, 0), (0, 1), (0, 2)],                   # long bar (vertical)
    [(0, 0), (1, 0), (0, 1), (1, 1)],           # 2x2 block
    [(0, 0), (1, 0), (0, 1)],                   # L shapes (four rotations)
    [(0, 0), (1, 0), (1, 1)],
    [(0, 0), (0, 1), (1, 1)],
    [(1, 0), (0, 1), (1, 1)],
]


def empty_grid():
    """Floor everywhere, with a wall border around the edge."""
    grid = [["." for _ in range(COLS)] for _ in range(ROWS)]
    for col in range(COLS):
        grid[0][col] = "#"
        grid[ROWS - 1][col] = "#"
    for row in range(ROWS):
        grid[row][0] = "#"
        grid[row][COLS - 1] = "#"
    return grid


def in_safe_zone(tile, player_tile):
    """True if the tile is within PLAYER_SAFE_RADIUS of the player spawn."""
    return (abs(tile[0] - player_tile[0]) <= PLAYER_SAFE_RADIUS and
            abs(tile[1] - player_tile[1]) <= PLAYER_SAFE_RADIUS)


def can_place(grid, tiles, player_tile):
    """A pillar fits only if it stays off the border corridor, out of the
    player's safe zone, and doesn't touch any existing wall (even diagonally)."""
    for col, row in tiles:
        if not (2 <= col <= COLS - 3 and 2 <= row <= ROWS - 3):
            return False
        if in_safe_zone((col, row), player_tile):
            return False
        for dc in (-1, 0, 1):
            for dr in (-1, 0, 1):
                neighbor = (col + dc, row + dr)
                if neighbor in tiles:
                    continue
                if grid[neighbor[1]][neighbor[0]] == "#":
                    return False
    return True


def is_connected(grid, start):
    """Flood fill from start. True if every floor tile can be reached."""
    total_floor = sum(row.count(".") for row in grid)
    seen = {start}
    queue = deque([start])
    while queue:
        col, row = queue.popleft()
        for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nxt = (col + dc, row + dr)
            if nxt not in seen and grid[nxt[1]][nxt[0]] == ".":
                seen.add(nxt)
                queue.append(nxt)
    return len(seen) == total_floor


def pick_enemy_tiles(rng, grid, player_tile, count):
    """Choose spawn tiles far from the player and spread out from each other."""
    candidates = []
    for row in range(ROWS):
        for col in range(COLS):
            if grid[row][col] != ".":
                continue
            dist = ((col - player_tile[0]) ** 2 + (row - player_tile[1]) ** 2) ** 0.5
            if dist >= MIN_ENEMY_DISTANCE:
                candidates.append((col, row))

    rng.shuffle(candidates)
    chosen = []
    for tile in candidates:
        far_enough = all(((tile[0] - c[0]) ** 2 + (tile[1] - c[1]) ** 2) ** 0.5 >= ENEMY_SPACING
                         for c in chosen)
        if far_enough:
            chosen.append(tile)
            if len(chosen) == count:
                return chosen
    return None     # not enough room, the caller will try again


def generate_level(seed, enemy_count):
    """Build a random map from a seed.
    Returns (layout as list of strings, player tile, list of enemy tiles)."""
    rng = random.Random(seed)    # same seed = same map every time

    while True:
        grid = empty_grid()
        player_tile = (rng.randint(1, COLS - 2), rng.randint(1, ROWS - 2))

        #  PLACE PILLARS
        target = rng.randint(PILLARS_MIN, PILLARS_MAX)
        placed = 0
        attempts = 0
        while placed < target and attempts < 500:
            attempts += 1
            shape = rng.choice(SHAPES)
            ox = rng.randint(2, COLS - 3)
            oy = rng.randint(2, ROWS - 3)
            tiles = [(ox + dc, oy + dr) for dc, dr in shape]
            if can_place(grid, tiles, player_tile):
                for col, row in tiles:
                    grid[row][col] = "#"
                placed += 1

        #  SAFETY CHECKS (try again if anything fails)
        if not is_connected(grid, player_tile):
            continue
        enemy_tiles = pick_enemy_tiles(rng, grid, player_tile, enemy_count)
        if enemy_tiles is None:
            continue

        layout = ["".join(row) for row in grid]
        return layout, player_tile, enemy_tiles