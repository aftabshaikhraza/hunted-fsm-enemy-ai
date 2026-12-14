# HUNTED: Finite State Enemy AI

A top-down 2D action game where enemies **see, hunt, search, and flee**, built from scratch in Python and Pygame for a Game AI course at Northeastern University.

Every enemy is driven by a **finite state machine**. Two very different enemy types share the exact same state code; their personalities come entirely from configuration.

## Features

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
| T | Toggle debug overlay |
| P | Pause |
| M | Slow motion |
| R | Restart (after winning or dying) |

## Project structure

| File | Purpose |
| --- | --- |
| `main.py` | Game loop, win/lose screens |
| `fsm.py` | Generic `State` and `StateMachine` classes |
| `states.py` | All six behavior states |
| `perception.py` | Vision cone, hearing, line of sight |
| `pathfinding.py` | A\* on the tile grid |
| `enemy_types.py` | Spider and Pig Folk configurations |
| `enemy.py` | Enemy class (movement, path following, separation) |
| `player.py` | Player movement and combat |
| `entity.py` | Shared movement, collision, health, knockback |
| `projectile.py` | Ranged attacks |
| `debug.py` | Debug overlay and side panel |
| `tilemap.py`, `world.py`, `settings.py` | Map, shared world state, constants |

## Roadmap

- Multiple levels and procedural dungeons
- Stealth and wave-survival modes
- A behavior-tree boss for comparison with the FSM
- Sprites, sound, and a playable browser build

## Author

**Aftab Shaikh**: MS in Artificial Intelligence, Northeastern University
[Portfolio](https://portfolio-site-teal-chi.vercel.app/)