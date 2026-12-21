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
| `.` | Floor |
| `@` | Player start (exactly one) |
| `S` | Spider |
| `P` | Pig Folk |

The file name sets the order and the display name: `05_my_level.txt` shows up as "My Level". The loader checks the size, characters, wall border, player start, at least one enemy, and that every floor tile is reachable. Broken files are skipped with a message in the terminal explaining what's wrong.

Included levels: **Crossroads**, **Sniper Gallery**, **The Maze**, and **Arena**.

## Project structure

| File | Purpose |
| --- | --- |
| `main.py` | Game loop, screen states, win/lose screens |
| `menu.py` | Main menu, level select, pause menu, controls screen |
| `fsm.py` | Generic `State` and `StateMachine` classes |
| `states.py` | All six behavior states |
| `perception.py` | Vision cone, hearing, line of sight |
| `pathfinding.py` | A\* on the tile grid |
| `enemy_types.py` | Spider and Pig Folk configurations |
| `enemy.py` | Enemy class (movement, path following, separation) |
| `player.py` | Player movement and combat |
| `entity.py` | Shared movement, collision, health, knockback |
| `projectile.py` | Ranged attacks |
| `level_gen.py` | Random map generator with connectivity check |
| `level_loader.py` | Reads and validates level files |
| `levels/` | Hand-designed level files |
| `debug.py` | Debug overlay and side panel |
| `tilemap.py`, `world.py`, `settings.py` | Map, shared world state, constants |

## Roadmap

- Dodge roll with brief invulnerability
- Stealth mode: reach the exit without being seen
- A behavior-tree boss for comparison with the FSM
- New enemy types (Brute, Scout, Healer)
- Shifting walls that force enemies to re-plan paths live
- Sprites, sound, and a playable browser build

## Author

**Aftab Shaikh**: MS in Artificial Intelligence, Northeastern University
[Portfolio](https://portfolio-site-teal-chi.vercel.app/)
