"""An intervention changes the reference seen by the existing solver exactly once per job."""

from nisayon.engine.contact_rules import require

ACTIONS = ("seat", "search", "lower")


class Request:
    def __init__(self, controller, action):
        require(action in ACTIONS, "unknown action")
        self.action = action
        self.tick = None
        self.fired = None
        self.effective = None
        original = controller.solve

        def solve(*args, **kwargs):
            if self.fired is not None and self.action == "lower":
                self.start()
                kwargs.update(
                    action="lower_load",
                    action_since=self.fired * 0.02,
                    action_elapsed=(self.tick - self.fired + 1) * 0.02,
                )
            return original(*args, **kwargs)

        targets = controller.targets

        def change(*args, **kwargs):
            refs = targets(*args, **kwargs)
            if (
                self.fired is not None
                and self.action != "lower"
                and controller.left_landing_anchor is not None
            ):
                self.start()
                refs[2]["left"][2] -= self.depth()
            return refs

        controller.solve = solve
        controller.targets = change

    def begin(self, tick):
        require(self.tick is None or tick > self.tick, "job repeated")
        self.tick = tick

    def issue(self):
        require(self.tick is not None and self.fired is None, "unbound or duplicate request")
        self.fired = self.tick

    def start(self):
        if self.effective is None:
            self.effective = self.tick

    def depth(self):
        return (
            0.002
            if self.action == "seat"
            else min(0.007, 0.02 * 0.02 * (self.tick - self.effective + 1))
        )
