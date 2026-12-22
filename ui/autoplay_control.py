
from time import monotonic

MOVE_PREVIEW_SECONDS = 0.55
MINIMUM_CLOCK_RESERVE = 0.34


class AutoplayControl:
    def __init__(self, table, now=monotonic):
        self.table = table
        self.now = now
        self.allowed = table.game.mode in ("Computer", "Practice")
        self.enabled = False
        self.after_id = None
        self.next_move = 0

    def toggle(self):
        table = self.table
        if (
            not self.allowed
            or table.game.over
            or table.choosing
            or table.expired()
        ):
            return
        self.enabled = not self.enabled
        table.selected = None
        self.cancel_delay()
        if self.enabled:
            table.review = None
            self.next_move = self.now()
        else:
            
            if not table.game.bot_turn():
                table.cancel_search()
        table.refresh()
        table.app.queue_bot()

    def cancel_delay(self):
        if self.after_id is not None:
            self.table.app.root.after_cancel(self.after_id)
            self.after_id = None

    def stop(self):
        self.enabled = False
        self.cancel_delay()

    def after_move(self):
        if self.enabled:
            moved_at = self.now()
            self.next_move = moved_at + MOVE_PREVIEW_SECONDS

    def wait_for_board(self):
        
        if not self.enabled:
            return False
        table = self.table
        moving_side = table.game.board.turn
        remaining_seconds = table.game.clock.time_left(moving_side)
        if table.goal and table.goal.timed and not table.game.bot_turn():
            remaining_seconds = table.goal.remaining_time()
        preview_left = self.next_move - self.now()
        delay = preview_left
        if remaining_seconds is not None:
            usable_delay = max(0, remaining_seconds - MINIMUM_CLOCK_RESERVE)
            delay = min(preview_left, usable_delay)
        if delay <= 0:
            return False
        if self.after_id is None:
            delay_milliseconds = max(1, round(delay * 1000))
            self.after_id = table.app.root.after(
                delay_milliseconds, self.resume_queue
            )
        return True

    def resume_queue(self):
        self.after_id = None
        self.table.app.queue_bot()

    def active_for_player(self):
        table = self.table
        return (
            self.enabled and not table.game.bot_turn() and table.review is None
        )
