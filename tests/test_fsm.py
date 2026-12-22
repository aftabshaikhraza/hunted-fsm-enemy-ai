from fsm import State, StateMachine


class FakeWorld:
    def __init__(self):
        self.frame = 0
        self.log = []


class FakeOwner:
    name = "Tester#1"


class RecordingState(State):
    """A state that records enter/exit calls and switches when told to."""

    def __init__(self, name, events):
        self.name = name
        self.events = events
        self.next = None        # set this to (state_name, reason) to switch

    def enter(self, owner, world):
        self.events.append(f"enter {self.name}")

    def exit(self, owner, world):
        self.events.append(f"exit {self.name}")

    def update(self, owner, world):
        return self.next


def make_machine():
    events = []
    states = {"Idle": RecordingState("Idle", events), "Chase": RecordingState("Chase", events)}
    machine = StateMachine(FakeOwner(), states, start_state="Idle")
    return machine, states, events


def test_starts_in_start_state_on_first_update():
    machine, _, events = make_machine()
    world = FakeWorld()
    assert machine.current is None
    machine.update(world)
    assert machine.current.name == "Idle"
    assert events == ["enter Idle"]
    assert "None->Idle (spawned)" in world.log[-1]


def test_transition_calls_exit_then_enter_and_logs_reason():
    machine, states, events = make_machine()
    world = FakeWorld()
    machine.update(world)
    states["Idle"].next = ("Chase", "spotted player")
    machine.update(world)
    assert machine.current.name == "Chase"
    assert events == ["enter Idle", "exit Idle", "enter Chase"]
    assert world.log[-1].endswith("Tester#1: Idle->Chase (spotted player)")


def test_returning_current_state_does_not_reenter():
    machine, states, events = make_machine()
    world = FakeWorld()
    machine.update(world)
    states["Idle"].next = ("Idle", "no change")
    machine.update(world)
    machine.update(world)
    assert events == ["enter Idle"]


def test_time_in_state_counts_and_resets():
    machine, states, _ = make_machine()
    world = FakeWorld()
    for _ in range(5):
        machine.update(world)
    assert machine.time_in_state == 5
    states["Idle"].next = ("Chase", "go")
    machine.update(world)
    assert machine.time_in_state == 0


def test_log_keeps_only_last_ten():
    machine, states, _ = make_machine()
    world = FakeWorld()
    machine.update(world)
    for i in range(15):
        target = "Chase" if machine.current.name == "Idle" else "Idle"
        machine.current.next = (target, f"switch {i}")
        machine.update(world)
        machine.current.next = None
    assert len(world.log) == 10
    assert "switch 14" in world.log[-1]