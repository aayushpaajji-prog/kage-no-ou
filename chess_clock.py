from math import isfinite
from time import monotonic

from board import other

PRESETS = {
    "Unlimited": (None, 0, 0),
    "Bullet": (60, 0, 0),
    "Blitz": (300, 3, 0),
    "Rapid": (900, 10, 0),
    "Classical": (5400, 30, 0),
}


class Clock:
    def __init__(self, base=None, increment=0, delay=0, now=monotonic):
        for value in (base, increment, delay):
            if value is not None and (
                not isinstance(value, (int, float))
                or not isfinite(value)
                or value < 0
            ):
                raise ValueError(
                    "Clock values need to be finite nonnegative numbers."
                )
        if increment is None or delay is None:
            raise ValueError("Increment and delay must be specified.")
        if increment and delay:
            raise ValueError(
                "Choose either Fischer increment or Bronstein delay."
            )
        if base == 0:
            raise ValueError("A timed game needs a positive starting time.")
        if base is None and (increment or delay):
            raise ValueError("An unlimited game has no increment or delay.")
        self.base = base
        self.increment = increment
        self.delay = delay
        self.remaining = {"w": base, "b": base}
        self.active = "w"
        self.now = now
        self.started = None
        self.spent = 0

    def resume(self):
        if self.base is not None and self.started is None:
            self.started = self.now()

    def elapsed(self):
        if self.started is None:
            return self.spent
        running_time = self.now() - self.started
        elapsed_time = self.spent + running_time
        return elapsed_time

    def pause(self):
        self.spent = self.elapsed()
        self.started = None

    def time_left(self, side):
        banked_time = self.remaining[side]
        if banked_time is None or side != self.active:
            return banked_time
        time_used = self.elapsed()
        displayed_time = banked_time - time_used
        return max(0, displayed_time)

    def flagged(self):
        if self.base is None:
            return False
        active_time = self.time_left(self.active)
        return active_time <= 0

    def complete_turn(self):
        elapsed_time = self.elapsed()
        moving_side = self.active
        if self.base is not None:
            banked_time = self.remaining[moving_side]
            if elapsed_time >= banked_time:
                raise ValueError("Time expired.")
            charged_time = max(0, elapsed_time - self.delay)
            balance_change = self.increment - charged_time
            balance_after_move = banked_time + balance_change
            self.remaining[moving_side] = balance_after_move
        self.active = other(moving_side)
        self.spent = 0
        if self.started is not None:
            self.started = self.now()

    def snapshot(self):
        recorded_balances = self.remaining.copy()
        recorded_time_used = self.elapsed()
        return {
            "remaining": recorded_balances,
            "active": self.active,
            "spent": recorded_time_used,
        }

    def restore(self, data):
        remaining = data["remaining"]
        if set(remaining) != {"w", "b"} or data["active"] not in ("w", "b"):
            raise ValueError("Invalid clock snapshot.")
        for value in remaining.values():
            if self.base is None:
                if value is not None:
                    raise ValueError(
                        "Unlimited clocks cannot contain a time balance."
                    )
            elif (
                not isinstance(value, (int, float))
                or not isfinite(value)
                or value < 0
            ):
                raise ValueError("Invalid remaining time.")
        spent = data["spent"]
        if (
            not isinstance(spent, (int, float))
            or not isfinite(spent)
            or spent < 0
        ):
            raise ValueError("Invalid elapsed time.")
        self.remaining = remaining.copy()
        self.active = data["active"]
        self.spent = spent
        self.started = None
