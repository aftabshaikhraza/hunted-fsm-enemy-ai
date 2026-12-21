#  BEHAVIOR TREE
# A tiny behavior tree library, used by the boss (boss.py).
#
# Every frame the tree is "ticked" from the root. Each node answers with:
#   SUCCESS  - done, it worked
#   FAILURE  - can't / didn't
#   RUNNING  - still busy, ask me again next frame
#
# Compared with the FSM (fsm.py): there are no explicit transitions.
# Behavior comes from the ORDER of branches: the first one that doesn't fail wins.

SUCCESS = "success"
FAILURE = "failure"
RUNNING = "running"


class Node:
    def __init__(self, name):
        self.name = name

    def tick(self, owner, world):
        raise NotImplementedError


class Selector(Node):
    """Priority list: try children top to bottom, return the first one that doesn't fail."""

    def __init__(self, name, children):
        super().__init__(name)
        self.children = children

    def tick(self, owner, world):
        for child in self.children:
            status = child.tick(owner, world)
            if status != FAILURE:
                return status
        return FAILURE


class Sequence(Node):
    """Run children in order, stopping at the first one that doesn't succeed.
    A sequence that gets past its conditions becomes the owner's active branch."""

    def __init__(self, name, children):
        super().__init__(name)
        self.children = children

    def tick(self, owner, world):
        for child in self.children:
            status = child.tick(owner, world)
            if status != SUCCESS:
                if status == RUNNING:
                    owner.bt_branch = self.name
                return status
        owner.bt_branch = self.name
        return SUCCESS


class Condition(Node):
    """A yes/no question. SUCCESS if the function returns True, otherwise FAILURE."""

    def __init__(self, name, check):
        super().__init__(name)
        self.check = check

    def tick(self, owner, world):
        return SUCCESS if self.check(owner, world) else FAILURE


class Action(Node):
    """Does something. The function returns SUCCESS, FAILURE or RUNNING."""

    def __init__(self, name, act):
        super().__init__(name)
        self.act = act

    def tick(self, owner, world):
        owner.bt_leaf = self.name
        return self.act(owner, world)