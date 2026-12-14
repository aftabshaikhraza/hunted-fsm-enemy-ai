class State:
    """Base class for every behavior state.
    Each state can react when it starts (enter), every frame (update), and when it ends (exit)."""

    name = "Base"

    def enter(self, enemy, world):
        pass

    def update(self, enemy, world):
        """Run one frame of behavior.
        Return None to stay in this state, or (next_state_name, reason) to switch."""
        return None

    def exit(self, enemy, world):
        pass


class StateMachine:
    """Holds an enemy's states and handles switching between them."""

    def __init__(self, owner, states, start_state):
        self.owner = owner              # the enemy this machine controls
        self.states = states            # dict: state name -> State object
        self.start_state = start_state
        self.current = None
        self.time_in_state = 0          # frames spent in the current state

    def change_state(self, new_name, world, reason=""):
        old_name = self.current.name if self.current else "None"

        if self.current:
            self.current.exit(self.owner, world)

        self.current = self.states[new_name]
        self.time_in_state = 0
        self.current.enter(self.owner, world)

        # Record the transition so it can be shown on screen
        seconds = world.frame / 60
        world.log.append(f"[{seconds:5.1f}s] {self.owner.name}: {old_name}->{new_name} ({reason})")
        world.log = world.log[-10:]     # keep only the 10 most recent

    def update(self, world):
        if self.current is None:
            self.change_state(self.start_state, world, "spawned")

        self.time_in_state += 1
        result = self.current.update(self.owner, world)

        if result:
            next_name, reason = result
            if next_name != self.current.name:
                self.change_state(next_name, world, reason)