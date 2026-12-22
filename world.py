from effects import Effects


class World:
    """Everything the AI needs to know about, in one place."""

    def __init__(self, tilemap, player):
        self.tilemap = tilemap
        self.walls = tilemap.walls
        self.player = player
        self.enemies = []
        self.projectiles = []
        self.alerts = []         # [position, radius, frames_left] for the expanding alert ring
        self.log = []            # recent state transitions (shown in the panel)
        self.frame = 0           # frames since start (used for log timestamps)
        self.end_time = None     # seconds when the game was won or lost
        self.seed = None         # map seed (same seed = same layout)
        self.effects = Effects() # screen shake, sparks, damage numbers (visual only)

        #  STEALTH (only used on levels with an exit)
        self.exit_tile = None    # (col, row) of the exit, None on combat maps
        self.spotted = False     # True once the alarm has gone off
        self.escaped = False     # True once the player reaches the exit

    @property
    def stealth(self):
        return self.exit_tile is not None