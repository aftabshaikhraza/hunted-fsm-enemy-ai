from bt import Selector, Sequence, Condition, Action, SUCCESS, FAILURE, RUNNING


class Owner:
    def __init__(self):
        self.bt_branch = None
        self.bt_leaf = None
        self.calls = []


def act(name, result):
    """An action that records that it ran and returns a fixed result."""
    def run(owner, world):
        owner.calls.append(name)
        return result
    return Action(name, run)


def check(value):
    return Condition("check", lambda owner, world: value)


def test_condition():
    assert check(True).tick(Owner(), None) == SUCCESS
    assert check(False).tick(Owner(), None) == FAILURE


def test_selector_returns_first_non_failure_and_skips_the_rest():
    owner = Owner()
    tree = Selector("Root", [act("a", FAILURE), act("b", RUNNING), act("c", SUCCESS)])
    assert tree.tick(owner, None) == RUNNING
    assert owner.calls == ["a", "b"]


def test_selector_fails_if_every_child_fails():
    owner = Owner()
    tree = Selector("Root", [act("a", FAILURE), act("b", FAILURE)])
    assert tree.tick(owner, None) == FAILURE


def test_sequence_stops_at_first_failure():
    owner = Owner()
    tree = Sequence("Seq", [act("a", SUCCESS), act("b", FAILURE), act("c", SUCCESS)])
    assert tree.tick(owner, None) == FAILURE
    assert owner.calls == ["a", "b"]


def test_failed_condition_blocks_its_action():
    owner = Owner()
    tree = Sequence("Attack", [check(False), act("swing", SUCCESS)])
    assert tree.tick(owner, None) == FAILURE
    assert owner.calls == []


def test_running_sequence_becomes_active_branch():
    owner = Owner()
    tree = Selector("Root", [
        Sequence("Charge", [check(False), act("charge", RUNNING)]),
        Sequence("Hunt", [check(True), act("move in", RUNNING)]),
    ])
    assert tree.tick(owner, None) == RUNNING
    assert owner.bt_branch == "Hunt"
    assert owner.bt_leaf == "move in"


def test_priority_order_higher_branch_wins():
    owner = Owner()
    tree = Selector("Root", [
        Sequence("Enrage", [check(True), act("roar", RUNNING)]),
        Sequence("Hunt", [check(True), act("move in", RUNNING)]),
    ])
    tree.tick(owner, None)
    assert owner.bt_branch == "Enrage"
    assert owner.calls == ["roar"]