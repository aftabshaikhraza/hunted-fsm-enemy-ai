import pytest
from level_loader import load_level, load_all_levels, level_name
from enemy_types import SPIDER, PIG_FOLK, BOSS

#  A VALID LEVEL TO START FROM (each test breaks one thing)

GOOD = [
    "################",
    "#@.............#",
    "#..............#",
    "#..S1......2...#",
    "#..............#",
    "#..............#",
    "#.......P......#",
    "#..............#",
    "#..............#",
    "#..............#",
    "#.............E#",
    "################",
]


def write(tmp_path, rows, routes=(), name="01_test_level.txt"):
    path = tmp_path / name
    path.write_text("\n".join(list(rows) + list(routes)) + "\n")
    return str(path)


def replace(rows, row, col, char):
    rows = list(rows)
    rows[row] = rows[row][:col] + char + rows[row][col + 1:]
    return rows


def test_every_shipped_level_loads(capsys):
    levels = load_all_levels()
    assert len(levels) >= 7
    assert "Skipping" not in capsys.readouterr().out


def test_level_name_from_file_name():
    assert level_name("02_sniper_gallery.txt") == "Sniper Gallery"
    assert level_name("arena.txt") == "Arena"


def test_good_level_parses(tmp_path):
    level = load_level(write(tmp_path, GOOD, ["route 1 2"]))
    assert level["name"] == "Test Level"
    assert level["player"] == (1, 1)
    assert level["exit"] == (14, 10)
    assert all(ch in "#." for row in level["layout"] for ch in row)


def test_route_goes_to_closest_enemy(tmp_path):
    level = load_level(write(tmp_path, GOOD, ["route 1 2"]))
    routes = {cfg["name"]: route for _, cfg, route in level["spawns"]}
    assert routes["Spider"] == [(4, 3), (11, 3)]
    assert routes["PigFolk"] is None


def test_markers_map_to_enemy_types(tmp_path):
    rows = replace(GOOD, 8, 8, "B")
    level = load_level(write(tmp_path, rows, ["route 1 2"]))
    configs = [cfg for _, cfg, _ in level["spawns"]]
    assert SPIDER in configs and PIG_FOLK in configs and BOSS in configs


def test_no_exit_means_combat_level(tmp_path):
    rows = replace(GOOD, 10, 14, ".")
    assert load_level(write(tmp_path, rows, ["route 1 2"]))["exit"] is None


@pytest.mark.parametrize("rows, routes, message", [
    (GOOD[:-1], ["route 1 2"], "needs 12 rows"),
    (replace(GOOD, 2, 5, "X"), ["route 1 2"], "unknown characters"),
    (replace(GOOD, 0, 5, "."), ["route 1 2"], "border"),
    (replace(GOOD, 2, 2, "@"), ["route 1 2"], "exactly one player"),
    (replace(GOOD, 2, 2, "E"), ["route 1 2"], "at most one exit"),
    (replace(replace(GOOD, 3, 3, "."), 6, 8, "."), ["route 1 2"], "at least one enemy"),
    (GOOD, ["route 1 9"], "isn't on the map"),
    (GOOD, [], "not in any route"),
    (GOOD, ["route 1"], "at least two waypoints"),
])
def test_broken_levels_are_rejected(tmp_path, rows, routes, message):
    with pytest.raises(ValueError, match=message):
        load_level(write(tmp_path, rows, routes))


def test_unreachable_floor_is_rejected(tmp_path):
    # Wall off the bottom-right corner tile
    rows = replace(replace(GOOD, 9, 14, "#"), 10, 13, "#")
    rows = replace(rows, 10, 14, ".")
    with pytest.raises(ValueError, match="can't be reached"):
        load_level(write(tmp_path, rows, ["route 1 2"]))