import math
import pytest
from settings import COLS, ROWS, MIN_ENEMY_DISTANCE, ENEMY_SPACING
from level_gen import generate_level, is_connected

SEEDS = range(40)


def test_same_seed_same_map():
    assert generate_level(1234, 4) == generate_level(1234, 4)


def test_different_seeds_give_different_maps():
    layouts = {tuple(generate_level(seed, 4)[0]) for seed in range(10)}
    assert len(layouts) > 1


@pytest.mark.parametrize("seed", SEEDS)
def test_generated_map_is_valid(seed):
    layout, player, enemies = generate_level(seed, 4)

    #  SIZE AND BORDER
    assert len(layout) == ROWS and all(len(row) == COLS for row in layout)
    assert set(layout[0]) == set(layout[-1]) == {"#"}
    assert all(row[0] == row[-1] == "#" for row in layout)

    #  EVERY FLOOR TILE REACHABLE FROM THE PLAYER
    assert layout[player[1]][player[0]] == "."
    assert is_connected(layout, player)

    #  ENEMIES ON FLOOR, FAR FROM THE PLAYER, SPREAD OUT
    assert len(enemies) == 4
    for i, (col, row) in enumerate(enemies):
        assert layout[row][col] == "."
        assert math.dist((col, row), player) >= MIN_ENEMY_DISTANCE
        for other in enemies[i + 1:]:
            assert math.dist((col, row), other) >= ENEMY_SPACING