import math
from tilemap import TileMap
from pathfinding import astar, heuristic

#  SMALL TEST MAPS

OPEN_ROOM = [
    "#######",
    "#.....#",
    "#.....#",
    "#.....#",
    "#######",
]

WALL_IN_MIDDLE = [
    "#######",
    "#.....#",
    "#.###.#",
    "#.....#",
    "#######",
]

CORNER = [
    "####",
    "#..#",
    "#.##",
    "####",
]

SEALED = [
    "#######",
    "#..#..#",
    "#..#..#",
    "#######",
]


def path_cost(start, path):
    """Total cost of a path: 1 per straight step, sqrt(2) per diagonal step."""
    cost = 0
    prev = start
    for tile in path:
        dx, dy = abs(tile[0] - prev[0]), abs(tile[1] - prev[1])
        assert max(dx, dy) == 1, "path must move one tile at a time"
        cost += math.sqrt(2) if dx and dy else 1
        prev = tile
    return cost


def test_straight_line():
    path = astar(TileMap(OPEN_ROOM), (1, 1), (5, 1))
    assert path == [(2, 1), (3, 1), (4, 1), (5, 1)]


def test_path_ends_at_goal_and_excludes_start():
    path = astar(TileMap(OPEN_ROOM), (1, 1), (5, 3))
    assert path[-1] == (5, 3)
    assert (1, 1) not in path


def test_diagonal_is_shortest_in_open_room():
    path = astar(TileMap(OPEN_ROOM), (1, 1), (3, 3))
    assert math.isclose(path_cost((1, 1), path), 2 * math.sqrt(2))


def test_goes_around_walls():
    tm = TileMap(WALL_IN_MIDDLE)
    path = astar(tm, (1, 2), (5, 2))
    assert path, "a path around the wall exists"
    assert all(tm.is_walkable(*tile) for tile in path)


def test_no_corner_cutting():
    # (2,1) -> (1,2) is diagonal, but (2,2) is a wall, so it must go through (1,1)
    path = astar(TileMap(CORNER), (2, 1), (1, 2))
    assert path == [(1, 1), (1, 2)]


def test_no_path_returns_empty():
    assert astar(TileMap(SEALED), (1, 1), (5, 1)) == []


def test_start_equals_goal_returns_empty():
    assert astar(TileMap(OPEN_ROOM), (2, 2), (2, 2)) == []


def test_goal_in_wall_returns_empty():
    assert astar(TileMap(WALL_IN_MIDDLE), (1, 1), (3, 2)) == []


def test_heuristic_never_overestimates():
    # Octile distance must equal the real cost in an open room (admissible and exact)
    tm = TileMap(OPEN_ROOM)
    for goal in tm.floor_tiles:
        if goal != (1, 1):
            real = path_cost((1, 1), astar(tm, (1, 1), goal))
            assert heuristic((1, 1), goal) <= real + 1e-9