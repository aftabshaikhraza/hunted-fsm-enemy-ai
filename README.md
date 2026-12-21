# HUNTED: FSM and Behavior Tree Enemy AI

A top-down 2D action and stealth game where enemies **see, hear, hunt, search, and flee**, built from scratch in Python and Pygame. It started as my Game AI course final project at Northeastern University and grew into a showcase of classic game AI techniques.

Regular enemies are driven by a **finite state machine**: three very different enemy behaviors share the exact same state code, with personalities coming entirely from configuration. The boss is driven by a **behavior tree**, so both approaches can be compared side by side in the same game.

## Features

### Enemy AI (finite state machine)
- **8-state FSM**: Wander, Ambush, Patrol, Suspicious, Chase, Search, Attack, Flee, with enter/update/exit hooks and a logged reason for every transition
- **Perception**: vision cones, line-of-sight checks against walls, and a short hearing radius
- **A\* pathfinding** (8-direction, no corner-cutting), used only when line of sight is blocked
- **Memory and Search**: enemies go to the player's last known position and look around before giving up
- **Hysteresis** everywhere it matters: flee/recover thresholds, ranged attack range, and the suspicion state, so enemies never flicker between states
- **Enemy types from one FSM**
  - **Spider**: wanders, chases, melee attacks with a telegraphed wind-up
  - **Pig Folk**: hides in ambush, kites the player, and shoots with predictive aim
- **Group alerts**: an enemy that spots the player alerts nearby idle allies
- **Separation steering** so enemies don't stack on top of each other

### Boss AI (behavior tree)
- **The Warden** runs a priority-ordered behavior tree (Selector, Sequence, Condition, Action) instead of the FSM
- **Telegraphed attacks**: a charge with an aim line that locks before the dash, a ground slam with a growing ring, and a fan-shaped projectile volley
- **Punishable mistakes**: charging into a pillar stuns the boss and it takes double damage
- **Enrage phase** at half health: it roars, summons Spiders, and attacks faster
- The debug panel shows the active tree path live (`BT: Root > Charge > charge`), and branch changes are logged just like FSM transitions

### Stealth
- **Stealth levels**: reach the exit instead of fighting (attacking is disabled)
- **Detection meter**: suspicion builds while an enemy sees or hears you, faster up close, and drains when it loses you; shown as **?** with a meter, then **!**
- **Suspicious state**: enemies stop and turn toward what they noticed before deciding to hunt or lose interest
- **Sneaking**: hold C to move slower and shrink enemy hearing range
- **Patrol routes**: waypoints and routes are defined in level files; patrollers pause at each waypoint and sweep their view
- **Alarm system**: the first enemy to spot you alerts everyone; the result is rated **Ghost** (never seen) or **Escaped**

### Player
- Sword attack, plus a **dodge roll** with invulnerability frames, a short recovery, and a cooldown
- Rolls pass straight through projectiles and throw off predictive aim

### Game modes and levels
- **Random maps**: a new seeded layout every round with varied pillar shapes, a safe zone around the player, a flood-fill check that every floor tile is reachable, and enemies spawned far away and spread apart
- **Hand-designed levels**: plain text files with spawn markers, exits, and patrol routes, validated on load
- **Campaign progression**: beat a level to unlock the next one
- **Menus**: title screen, level select, controls screen, and a pause menu

### Debug overlay (press T)
Vision cones clipped by walls, hearing and attack ranges, A\* paths, last-known-position markers, patrol routes, alert rings, per-enemy state labels with timers, HP threshold ticks, and a live transition log.

## How to run

```bash
pip install -r requirements.txt
python3 main.py
```

## Controls

| Key | Action |
| --- | --- |
| Arrow keys | Move |
| J / Space | Attack (disabled on stealth levels) |
| Shift / K | Dodge roll |
| C (hold) | Sneak |
| P / Esc | Pause menu |
| N | New random map (random mode) / next level after a win (level mode) |
| R | Retry after winning or dying |
| T | Toggle debug overlay |
| M | Slow motion |

In menus: Up / Down to choose, Enter to select, Esc to go back.

## Levels

| Level | Type | What it shows off |
| --- | --- | --- |
| Crossroads | Combat | Warm-up against two Spiders |
| Sniper Gallery | Combat | Pig Folk ambushing from cover |
| The Maze | Combat | A\* pathfinding and searching in tight corridors |
| Arena | Combat | All four enemies at once |
| Silent Halls | Stealth | A patrolling Spider and gaps you have to time |
| The Vault | Stealth | The exit is inside a guarded room |
| Warden | Boss | The behavior-tree boss fight |

## Make your own level

Levels live in the `levels/` folder as text files with 12 rows of 16 characters, plus optional patrol routes below the map:

```
################
#@.............#
#.###.####.###.#
#.#..........#.#
#.#.S1.....2.#.#
#.#.......P..#.#
#.#..........#.#
#.#..P.........#
#.#........S.#.#
#.#..4.....3.#.#
#.############E#
################
route 1 2 3 4
```

| Character | Meaning |
| --- | --- |
| `#` | Wall |
| `.` | Floor |
| `@` | Player start (exactly one) |
| `S` | Spider |
| `P` | Pig Folk |
| `B` | The Warden (boss; needs open space, it's bigger than one tile) |
| `E` | Exit (makes it a stealth level) |
| `1`–`9` | Patrol waypoints |

Each `route` line lists waypoints in walking order and goes to the enemy standing closest to its first waypoint.

The file name sets the order and the display name: `08_my_level.txt` shows up as "My Level". The loader checks the size, characters, wall border, player start, exits, waypoints and routes, and that every floor tile is reachable. Broken files are skipped with a message in the terminal explaining what's wrong.

## Project structure

| File | Purpose |
| --- | --- |
| `main.py` | Game loop, screen states, stealth rules, win/lose screens |
| `menu.py` | Main menu, level select, pause menu, controls screen |
| `fsm.py` | Generic `State` and `StateMachine` classes |
| `states.py` | All eight FSM behavior states |
| `bt.py` | Behavior tree nodes: Selector, Sequence, Condition, Action |
| `boss.py` | The Warden, built on the behavior tree |
| `perception.py` | Vision cone, hearing, line of sight, stealth suspicion meter |
| `pathfinding.py` | A\* on the tile grid |
| `enemy_types.py` | Spider, Pig Folk, and boss configurations |
| `enemy.py` | Enemy class (movement, path following, separation, patrol route) |
| `player.py` | Player movement, combat, dodge roll, sneaking |
| `entity.py` | Shared movement, collision, health, knockback |
| `shapes.py` | Drawn character shapes |
| `projectile.py` | Ranged attacks |
| `level_gen.py` | Random map generator with connectivity check |
| `level_loader.py` | Reads and validates level files |
| `levels/` | Hand-designed level files |
| `debug.py` | Debug overlay and side panel |
| `tilemap.py`, `world.py`, `settings.py` | Map, shared world state, constants |

## Roadmap

- New enemy types (Brute, Scout, Healer)
- Shifting walls that force enemies to re-plan paths live
- Squad tactics (flanking)
- Sprites, sound, and a playable browser build

## Author

**Aftab Shaikh**: MS in Artificial Intelligence, Northeastern University
[Portfolio](https://portfolio-site-teal-chi.vercel.app/)