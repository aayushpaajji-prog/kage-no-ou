

from collections import Counter
from random import Random
from time import monotonic

from board import other, uci
from bots import hard_bot
from bots.common import Decision
from game import Game
from mate_search import MateSearch
from puzzle_generator import generate
from rules import WIN


class PracticeGoal:
    def __init__(self, exercise, timed, now=monotonic):
        self.exercise = exercise
        self.timed = timed
        if timed:
            self.seconds = {1: 45, 2: 75, 3: 120}[exercise.turns]
        else:
            self.seconds = None
        if timed:
            self.limit = None
        else:
            self.limit = exercise.turns
        self.now = now
        self.started = None
        self.total = 0.0
        self.turns = 0

    def new_attempt(self):
        return PracticeGoal(self.exercise, self.timed, self.now)

    def create_game(self):
        side = self.exercise.side
        if side == "w":
            names = ("You", "Hard bot")
        else:
            names = ("Hard bot", "You")
        return Game(
            self.exercise.fen, names[0], names[1], "Practice", "Shōgun", side
        )

    def begin(self):
        if self.started is None:
            self.started = self.now()

    def end_turn(self):
        self.total = self.elapsed()
        self.started = None

    def elapsed(self):
        if self.started is None:
            return self.total
        return self.total + max(0, self.now() - self.started)

    def remaining_time(self):
        if self.seconds is not None:
            return max(0, self.seconds - self.elapsed())
        return None

    def remaining_moves(self):
        if self.limit is not None:
            return max(0, self.limit - self.turns)
        return None

    def expired(self, game):
        if (
            not game.over
            and self.timed
            and game.board.turn == game.human
            and self.remaining_time() == 0
        ):
            self.end_turn()
            game.set_result(WIN[other(game.human)], "Time expired")
            return True
        return False

    def after_move(self, game):
        if game.board.turn != game.human:
            self.turns += 1
            self.end_turn()
            if (
                not game.over
                and self.limit is not None
                and self.remaining_moves() == 0
            ):
                game.set_result(WIN[other(game.human)], "Move limit reached")
        elif not game.over:
            self.begin()
        if game.over:
            self.end_turn()
            if game.reason == "Checkmate":
                if game.result == WIN[game.human]:
                    game.reason = "Practice solved by checkmate"
                else:
                    game.reason = "Hard bot delivered checkmate"

    def description(self):
        if self.timed:
            return f"Checkmate within {self.seconds} seconds"
        return f"Checkmate in at most {self.limit} of your moves"


def choose_random(puzzles, previous=None, rng=None):
    rng = rng or Random()
    return auto_goal(generate(puzzles, previous, rng), rng)


def auto_goal(exercise, rng=None):
    rng = rng or Random()
    return PracticeGoal(exercise, rng.choice((True, False)))


def hard_defence(board, human, turns_left, seconds, cancel, counts):
    decision = hard_bot.choose(
        board, seconds, cancel, Counter(counts), seed=0, depth=18
    )
    if decision.claim or not decision.move or turns_left is None:
        return decision
    work = board.copy()
    solver = MateSearch(human, max(0.15, min(1.7, seconds)), 110000, cancel)
    toughest = []
    largest = 0
    try:
        for response in work.legal_moves():
            state = work.push(response)
            distance = turns_left + 1
            try:
                for turns in range(1, turns_left + 1):
                    found, _ = solver.solve(work, turns * 2 - 1)
                    if found:
                        distance = turns
                        break
            finally:
                work.pop(state)
            if distance > largest:
                toughest = [response]
                largest = distance
            elif distance == largest:
                toughest.append(response)
    except TimeoutError:
        return decision
    if toughest and decision.move not in toughest:
        best = sorted(toughest, key=uci)[0]
        return Decision(
            best,
            decision.score,
            "Hard bot held the longest defence.",
            decision.nodes,
            decision.depth,
            (best,),
        )
    return decision
