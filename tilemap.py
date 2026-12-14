import pygame
from settings import *

#  LEVEL LAYOUT
# Each string is one row, and each character is one tile.
# "#" = wall, "." = floor
LEVEL = [
    "################",
    "#..............#",
    "#..............#",
    "#...##....##...#",
    "#...#......#...#",
    "#..............#",
    "#..............#",
    "#...#......#...#",
    "#...##....##...#",
    "#..............#",
    "#..............#",
    "################",
]


class TileMap:
    def __init__(self, layout):
        self.layout = layout
        self.rows = len(layout)
        self.cols = len(layout[0])
        self.walls = []          # pygame.Rect for each wall tile (used for collision)
        self.floor_tiles = []    # (col, row) for each floor tile (used by AI)

        for row_index, row in enumerate(layout):
            for col_index, char in enumerate(row):
                if char == "#":
                    x = col_index * TILE_SIZE
                    y = row_index * TILE_SIZE
                    self.walls.append(pygame.Rect(x, y, TILE_SIZE, TILE_SIZE))
                else:
                    self.floor_tiles.append((col_index, row_index))

    #  GRID HELPERS (used by pathfinding and AI)

    def is_walkable(self, col, row):
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return self.layout[row][col] != "#"
        return False

    def pixel_to_tile(self, pos):
        """Pixel position -> (col, row)"""
        return (int(pos[0] // TILE_SIZE), int(pos[1] // TILE_SIZE))

    def tile_center(self, tile):
        """(col, row) -> pixel position of that tile's center"""
        return pygame.Vector2(tile[0] * TILE_SIZE + TILE_SIZE / 2,
                              tile[1] * TILE_SIZE + TILE_SIZE / 2)

    #  DRAWING

    def draw(self, screen):
        screen.fill(FLOOR_COLOR)

        for col in range(COLS + 1):
            pygame.draw.line(screen, GRID_COLOR, (col * TILE_SIZE, 0), (col * TILE_SIZE, SCREEN_HEIGHT))
        for row in range(ROWS + 1):
            pygame.draw.line(screen, GRID_COLOR, (0, row * TILE_SIZE), (SCREEN_WIDTH, row * TILE_SIZE))

        for wall in self.walls:
            pygame.draw.rect(screen, WALL_COLOR, wall)