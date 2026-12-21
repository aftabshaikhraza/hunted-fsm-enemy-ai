# FSM vs. Behavior Tree: What I Learned Building HUNTED

HUNTED uses both classic game AI architectures. Regular enemies (Spider, Pig Folk) run a **finite state machine**, and the boss (the Warden) runs a **behavior tree**. Building both in the same game made the tradeoffs very concrete. This document compares them using the actual code.

## How each one works here

### Finite state machine (`fsm.py`, `states.py`)

An enemy is always in exactly one state. Each state's `update()` checks its own exit conditions and returns the next state plus a reason:

```python
class WanderState(State):
    def update(self, enemy, world):
        #  TRANSITION CHECKS
        if should_flee(enemy):
            return "Flee", "low health"
        if enemy.was_hit:
            return "Chase", "got hit"
        if notices_player(enemy, world):
            alert_allies(enemy, world)
            return "Chase", "spotted player"
        if enemy.alerted_by:
            return "Chase", f"alerted by {enemy.alerted_by}"
        if enemy.suspicion >= SUSPICIOUS_AT:
            return "Suspicious", "noticed something"

        #  BEHAVIOR
        ...
```

The `StateMachine` logs every change as `Spider#1: Wander->Chase (spotted player)`.

### Behavior tree (`bt.py`, `boss.py`)

There is no "current state" stored between frames. Every frame the tree is evaluated from the top, and the first branch whose conditions pass runs:

```python
self.tree = Selector("Root", [
    Sequence("Enrage",  [Condition("below half HP?", Boss.can_enrage),  Action("roar + summon", Boss.enrage)]),
    Sequence("Stunned", [Condition("stunned?", Boss.is_stunned),         Action("dazed", Boss.stay_stunned)]),
    Sequence("Charge",  [Condition("far + charge ready?", Boss.can_charge), Action("charge", Boss.charge)]),
    Sequence("Slam",    [Condition("player close?", Boss.can_slam),      Action("ground slam", Boss.slam)]),
    Sequence("Volley",  [Condition("clear shot?", Boss.can_volley),      Action("fire volley", Boss.volley)]),
    Sequence("Hunt",    [Condition("knows where you are?", Boss.knows_player), Action("move in", Boss.hunt)]),
    Sequence("Idle",    [Action("look around", Boss.idle)]),
])
```

Nodes return `SUCCESS`, `FAILURE`, or `RUNNING`. **Order is the design**: Enrage beats everything, Stunned beats attacking, attacking beats walking.

## Same idea, two shapes

"React to danger" looks very different in each:

- **FSM:** the same block of checks (flee, got hit, noticed player, alerted) is repeated at the top of **five** states: Wander, Ambush, Patrol, Suspicious, and Search. Each copy has to stay in sync.
- **BT:** "is something more important happening?" is answered once, by position in the tree. A branch higher up automatically interrupts everything below it.

## Adding a new behavior

This was the clearest difference in practice.

**Adding Patrol to the FSM** touched a lot of places: a new `PatrolState` with its own copy of the transition checks, the `idle()` helper (so other states return to Patrol instead of Wander), the `IDLE_STATES` tuple (so patrollers hear ally alerts), the enemy's state dictionary and start state, the alarm code in `main.py`, and the state colors. Adding **Suspicious** was similar, and it also needed new exit checks added *into* Wander, Ambush, and Patrol.

**Adding an attack to the boss** is one new `Sequence` with a condition and an action, inserted at the right priority. No other branch needs to know it exists.

The FSM's cost grows with the number of *connections between states*. The BT's cost grows with the number of *behaviors*.

## Debugging

- **FSM wins on explanations.** Every transition carries a human-readable reason, so the log answers "why did it do that?" directly: `PigFolk#2: Ambush->Attack (ambush sprung)`.
- **The BT is easier to see live.** The panel shows the active path (`BT: Root > Charge > charge`), but the tree has no built-in "reason" for leaving a branch. A branch simply stops winning. I logged branch changes in the same format as FSM transitions to make the two comparable, but the BT entries can only say `(behavior tree)`.

## Weak spots I ran into

**FSM:**
- **Duplicated transition logic** across states, as described above. Every new "global" reaction has to be added to each state by hand.
- **State explosion risk.** Eight states is still readable, but each new one adds connections to most of the others.

**Behavior tree:**
- **Multi-frame actions need extra bookkeeping.** A charge lasts about 95 frames (wind-up plus dash), but the tree is re-evaluated every frame, so a higher-priority branch could interrupt it halfway. I solved this with an `action` field and a `busy()` check in each condition:

  ```python
  def can_charge(self, world):
      if self.busy("charge"):
          return True          # keep charging until it finishes
      ...
  ```

  That works, but it's essentially a small state machine hiding inside the tree.
- **Re-evaluating everything every frame** is wasteful for big trees. It's fine for one boss, but it wouldn't scale to dozens of complex agents without caching or event-driven updates.

## When I'd use which

| Situation | Better fit | Why |
| --- | --- | --- |
| Simple enemies with a few clear modes | FSM | Easy to read, easy to explain, great logs |
| Many enemy types sharing behavior | FSM + config | HUNTED's enemies share all state code; personality is just numbers in `enemy_types.py` |
| A complex character with many priorities | Behavior tree | New behaviors slot in without rewiring existing ones |
| Bosses and attack patterns | Behavior tree | Priority order maps naturally to "what matters most right now" |

## What I'd do next

A **hybrid**: use a behavior tree for high-level decisions (fight, flee, investigate) and keep small state machines *inside* long actions like the charge (wind-up, dash, recover). That's roughly what the boss already does informally with `action` and `phase`, so formalizing it would remove the `busy()` workaround and keep both the BT's flexibility and the FSM's clear logs.