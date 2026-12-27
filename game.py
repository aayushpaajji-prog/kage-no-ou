from collections import Counter
from datetime import datetime
from uuid import uuid4

from board import Board, START, other, read_uci, uci
from chess_clock import Clock
from notation import san
from rules import DRAW, WIN, claim_reason, can_mate, dead
from mate_reachability import position_outcome, adjudicate_flag


class Game:
    def __init__(
        self,
        initial=START,
        white="White",
        black="Black",
        mode="Local",
        level="Ashigaru",
        human="w",
        control=(None, 0, 0),
    ):
        if mode not in ("Local", "Computer", "Practice"):
            raise ValueError("Invalid game mode.")
        if level not in ("Ashigaru", "Samurai", "Shōgun") or human not in (
            "w",
            "b",
        ):
            raise ValueError("Invalid computer configuration.")
        for name in (white, black):
            if not isinstance(name, str) or not name.strip() or len(name) > 80:
                raise ValueError(
                    "Each player needs a name of 1–80 characters."
                )
        self.board = Board.from_fen(initial)
        self.initial = self.board.fen()
        self.finished_at = None
        self.names = {"w": white, "b": black}
        self.mode = mode
        self.level = level
        self.human = human
        self.clock = Clock(*control)
        self.clock.active = self.board.turn
        self.control = tuple(control)
        self.id = uuid4().hex
        self.date = datetime.now().astimezone().isoformat(timespec="seconds")
        self.moves = []
        self.notations = []
        self.captures = []
        self.positions = [self.initial]
        start_position_key = self.board.repetition_key()
        self.counts = Counter()
        self.counts[start_position_key] = 1
        self.keys = [start_position_key]
        self.clock_before = []
        self.redo_moves = []
        self.draw_offer = None
        self.result, self.reason = position_outcome(self.board, 1)
        if self.over:
            self.finished_at = self.date

    @property
    def over(self):
        return self.result != "*"

    def bot_turn(self):
        return (
            self.mode in ("Computer", "Practice")
            and self.human != self.board.turn
            and not self.over
        )

    def set_result(self, result, reason):
        self.result, self.reason = result, reason
        self.finished_at = (
            datetime.now().astimezone().isoformat(timespec="seconds")
        )
        self.draw_offer = None
        self.clock.pause()

    def check_clock(self):
        if self.over or not self.clock.flagged():
            return False
        winner = other(self.board.turn)
        if adjudicate_flag(self.board, winner):
            self.set_result(DRAW, "Timeout · opponent cannot mate")
        else:
            self.set_result(WIN[winner], "Timeout")
        return True

    def play(self, move, replay=False):
        if self.over or self.check_clock():
            raise ValueError("This game has ended.")
        legal = self.board.legal_moves(move.start)
        if move not in legal:
            raise ValueError("That move is illegal.")
        notation = san(self.board, move)
        capture = self.board.captured(move)
        previous_clock = self.clock.snapshot()
        try:
            self.clock.complete_turn()
        except ValueError:
            self.check_clock()
            raise
        self.clock_before.append(previous_clock)
        self.board.push(move)
        key = self.board.repetition_key()
        self.counts[key] += 1
        self.keys.append(key)
        self.positions.append(self.board.fen())
        self.moves.append(move)
        self.notations.append(notation)
        self.captures.append(capture)
        if self.draw_offer == self.board.turn:
            self.draw_offer = None
        if not replay:
            self.redo_moves.clear()
        result, reason = position_outcome(self.board, self.counts[key])
        if result != "*":
            self.set_result(result, reason)

    def claim(self, intended=None):
        if self.over or self.check_clock():
            return ""
        if intended is None:
            reason = claim_reason(self.board, self.counts[self.keys[-1]])
        else:
            if intended not in self.board.legal_moves(intended.start):
                return ""
            state = self.board.push(intended)
            try:
                reason = claim_reason(
                    self.board, self.counts[self.board.repetition_key()] + 1
                )
            finally:
                self.board.pop(state)
        if reason:
            self.set_result(DRAW, reason)
        return reason

    def claim_moves(self):
        if self.over or (
            self.board.halfmove < 99 and max(self.counts.values()) < 2
        ):
            return []
        qualifying = []
        for move in self.board.legal_moves():
            state = self.board.push(move)
            if claim_reason(
                self.board, self.counts[self.board.repetition_key()] + 1
            ):
                qualifying.append(move)
            self.board.pop(state)
        return qualifying

    def offer(self, side):
        if (
            self.over
            or self.mode != "Local"
            or self.check_clock()
            or side != self.board.turn
        ):
            return False
        self.draw_offer = side
        return True

    def accept(self, side):
        if (
            self.over
            or self.check_clock()
            or self.draw_offer != other(side)
            or side != self.board.turn
        ):
            return False
        self.set_result(DRAW, "Draw by agreement")
        return True

    def resign(self, side):
        if self.over or self.check_clock():
            return
        winner = other(side)
        if can_mate(self.board, winner) and not dead(self.board):
            self.set_result(WIN[winner], f"{self.names[side]} resigned")
        else:
            self.set_result(DRAW, "Resignation · opponent cannot mate")

    def undo(self):
        if not self.moves:
            return False
        after = self.clock.snapshot()
        self.redo_moves.append(
            (self.moves.pop(), after, self.result, self.reason)
        )
        self.notations.pop()
        self.captures.pop()
        self.positions.pop()
        key = self.keys.pop()
        self.counts[key] -= 1
        if not self.counts[key]:
            del self.counts[key]
        self.board = Board.from_fen(self.positions[-1])
        self.clock.restore(self.clock_before.pop())
        self.result, self.reason, self.draw_offer = "*", "", None
        self.finished_at = None
        return True

    def redo(self):
        if not self.redo_moves or self.over:
            return False
        move, after, result, reason = self.redo_moves.pop()
        self.play(move, replay=True)
        self.clock.restore(after)
        if result != "*":
            self.set_result(result, reason)
        return True

    def rematch(self, swap=False):
        white, black = self.names["w"], self.names["b"]
        human = self.human
        if swap:
            white, black = black, white
            human = other(human)
        return Game(
            self.initial,
            white,
            black,
            self.mode,
            self.level,
            human,
            self.control,
        )

    def record(self):
        written_moves = []
        for move in self.moves:
            written_move = uci(move)
            written_moves.append(written_move)
        return {
            "version": 1,
            "id": self.id,
            "date": self.date,
            "initial": self.initial,
            "moves": written_moves,
            "names": self.names,
            "mode": self.mode,
            "level": self.level,
            "human": self.human,
            "control": self.control,
            "clock": self.clock.snapshot(),
            "clock_before": self.clock_before,
            "reason": self.reason,
            "result": self.result,
            "draw_offer": self.draw_offer,
            "finished_at": self.finished_at,
        }

    @classmethod
    def from_record(cls, data):
        if data.get("version") != 1:
            raise ValueError("Unsupported saved-game version.")
        names = data["names"]
        game = cls(
            data["initial"],
            names["w"],
            names["b"],
            data["mode"],
            data["level"],
            data["human"],
            data["control"],
        )
        if not isinstance(data["id"], str) or len(data["id"]) != 32:
            raise ValueError("Invalid game identifier.")
        if not isinstance(data["date"], str):
            raise ValueError("Invalid game date.")
        datetime.fromisoformat(data["date"])
        game.id, game.date = data["id"], data["date"]
        if len(data["moves"]) != len(data["clock_before"]):
            raise ValueError(
                "The saved clock history and move history disagree."
            )
        for text, snapshot in zip(data["moves"], data["clock_before"]):
            game.clock.restore(snapshot)
            if game.clock.active != game.board.turn:
                raise ValueError(
                    "A saved clock turn disagrees with the board."
                )
            game.play(read_uci(text))
        game.clock.restore(data["clock"])
        if game.clock.active != game.board.turn:
            raise ValueError("Saved clock does not match the final turn.")
        result, reason = data["result"], data["reason"]
        if result not in ("*", WIN["w"], WIN["b"], DRAW) or not isinstance(
            reason, str
        ):
            raise ValueError("Invalid game result.")
        if game.over and result != game.result:
            raise ValueError("Saved result contradicts the final board.")
        game.result, game.reason = result, reason
        finished_at = data.get("finished_at")
        if finished_at is not None:
            if not isinstance(finished_at, str):
                raise ValueError("Invalid game end date.")
            datetime.fromisoformat(finished_at)
        if game.over:
            game.finished_at = finished_at or game.date
        else:
            game.finished_at = None
        offer = data.get("draw_offer")
        if offer not in (None, "w", "b"):
            raise ValueError("Invalid draw offer.")
        game.draw_offer = offer
        return game
