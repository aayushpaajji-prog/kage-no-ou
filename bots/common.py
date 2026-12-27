from collections import Counter, namedtuple
from time import monotonic

from board import VALUE, other, square_name
from rules import dead

MATE = 100000
Decision = namedtuple(
    "Decision", "move score detail nodes depth line claim", defaults=(False,)
)


class SearchStopped(Exception):
    pass


class Search:
    def __init__(self, seconds, cancel=None, repetitions=None):
        self.deadline = monotonic() + seconds
        self.cancel = cancel
        self.nodes = 0
        self.repetitions = Counter(repetitions or {})

    def check(self):
        if monotonic() >= self.deadline or (
            self.cancel and self.cancel.is_set()
        ):
            raise SearchStopped

    def visit(self):
        self.nodes += 1
        self.check()

    def enter(self, board):
        key = board.repetition_key()
        self.repetitions[key] += 1
        return key

    def leave(self, key):
        self.repetitions[key] -= 1
        if not self.repetitions[key]:
            del self.repetitions[key]

    def terminal(self, board, moves, ply, count):
        if not moves:
            if board.in_check():
                return -MATE + ply
            return 0
        if count >= 5 or board.halfmove >= 150 or dead(board):
            return 0
        return None

    def can_claim(self, board, count):
        return count >= 3 or board.halfmove >= 100


def material(board, side):
    return sum(VALUE[piece.upper()] for square, piece in board.pieces(side))


def shortest_attacker(board, square, side):
    least = None
    for origin in board.attackers(square, side):
        piece = board.at(origin).upper()
        if piece == "K":
            value = 15000
        else:
            value = VALUE[piece]
        if least is None or value < least:
            least = value
    return least


def castle_move(board, move):
    return (
        board.at(move.start).upper() == "K"
        and abs(move.start[1] - move.end[1]) == 2
    )


def passed_pawn(board, square, side):
    row, column = square
    for origin, piece in board.pieces(other(side)):
        if piece.upper() != "P" or abs(column - origin[1]) > 1:
            continue
        if (side == "w" and origin[0] < row) or (
            side == "b" and origin[0] > row
        ):
            return False
    return True


def describe_move(board, move):
    if move is None:
        return "No move"
    piece = board.at(move.start).upper()
    names = {
        "P": "pawn",
        "N": "knight",
        "B": "bishop",
        "R": "rook",
        "Q": "queen",
        "K": "king",
    }
    return f"{names[piece].capitalize()} from {square_name(move.start)} to {square_name(move.end)}"


def draw_option(board, search, moves, score):
    """Return whether to claim and which intended move would qualify."""
    if score > 0:
        return False, None
    if search.can_claim(board, search.repetitions[board.repetition_key()]):
        return True, None
    if board.halfmove < 99 and max(search.repetitions.values(), default=0) < 2:
        return False, None
    for move in moves:
        state = board.push(move)
        try:
            if search.can_claim(
                board, search.repetitions[board.repetition_key()] + 1
            ):
                return True, move
        finally:
            board.pop(state)
    return False, None


def direct_mate(board, moves, search):
    for move in moves:
        search.check()
        state = board.push(move)
        try:
            if board.in_check() and not board.has_legal_move():
                return move
        finally:
            board.pop(state)
    return None
