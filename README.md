# HUNTED: Finite State Enemy AI

A top-down 2D action game where enemies **see, hunt, search, and flee**, built from scratch in Python and Pygame for a Game AI course at Northeastern University.

Every enemy is driven by a **finite state machine**. Two very different enemy types share the exact same state code; their personalities come entirely from configuration.

## Features

### Enemy AI
- **6-state FSM**: Wander, Ambush, Chase, Search, Attack, Flee, with enter/update/exit hooks and a logged reason for every transition
- **Perception**: vision cones, line-of-sight checks against walls, and a short hearing radius
- **A\* pathfinding** (8-direction, no corner-cutting), used only when line of sight is blocked
- **Memory and Search**: enemies go to the player's last known position and look around before giving up
- **Hysteresis**: enemies flee at low health but only return once well recovered, preventing state flicker
- **Two enemy types from one FSM**
  - **Spider**: wanders, chases, melee attacks with a telegraphed wind-up
  - **Pig Folk**: hides in ambush, kites the player, and shoots with predictive aim
- **Group alerts**: an enemy that spots the player alerts nearby idle allies
- **Separation steering** so enemies don't stack on top of each other
- **Live debug overlay**: vision cones, A\* paths, memory markers, per-enemy state timers, HP threshold ticks, and a transition log

### Game modes and levels
- **Random maps**: a new seeded layout every round with varied pillar shapes, a safe zone around the player, a flood-fill check that every floor tile is reachable, and enemies spawned far away and spread apart
- **Hand-designed levels**: plain text files with spawn markers, validated on load
- **Campaign progression**: beat a level to unlock the next one
- **Menus**: title screen, level select, controls screen, and a pause menu

## How to run

```bash
pip install -r requirements.txt
python3 main.py
```

## Controls

| Key | Action |
| --- | --- |
| Arrow keys | Move |
| J / Space | Attack |
| P / Esc | Pause menu |
| N | New random map (random mode) / next level after a win (level mode) |
| R | Retry after winning or dying |
| T | Toggle debug overlay |
| M | Slow motion |

In menus: Up / Down to choose, Enter to select, Esc to go back.

## Make your own level

Levels live in the `levels/` folder as text files with 12 rows of 16 characters:

```
################
#..............#
#.@............#
#...##....##...#
#...#......#...#
#.......S......#
#..............#
#...#......#...#
#...##....##.S.#
#..............#
#..............#
################
```

| Character | Meaning |
| --- | --- |
| `#` | Wall |
| `.` |