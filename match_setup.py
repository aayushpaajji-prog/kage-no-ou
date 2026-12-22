from math import isfinite

from board import Board, START
from game import Game

LEVELS = (("Easy", "Ashigaru"), ("Medium", "Samurai"), ("Hard", "Shōgun"))
COLORS = {"White": "w", "Black": "b"}
CASTLING_HOME = {
    "K": ((7, 4), (7, 7)),
    "Q": ((7, 4), (7, 0)),
    "k": ((0, 4), (0, 7)),
    "q": ((0, 4), (0, 0)),
}
PIECE_NAMES = {
    "K": "King",
    "Q": "Queen",
    "R": "Rook",
    "B": "Bishop",
    "N": "Knight",
    "P": "Pawn",
}


def time_control(text):
    text = text.strip()
    if not text:
        return None, 0, 0
    try:
        minutes = float(text)
    except ValueError as error:
        raise ValueError(
            "Enter minutes per side, or leave the field empty."
        ) from error
    if not isfinite(minutes) or not 1 / 60 <= minutes <= 480:
        raise ValueError("Enter between one second and 480 minutes per side.")
    return round(minutes * 60, 3), 0, 0


def clock_label(seconds):
    if seconds is None:
        return "∞"
    if seconds < 10:
        return f"{seconds:.1f}s"
    total = int(seconds + 0.999)
    return f"{total // 60}:{total % 60:02d}"


class MatchSetup:
    def __init__(self, mode, level="Hard", position=None):
        if mode not in ("Local", "Computer"):
            raise ValueError("Choose a match mode.")
        self.mode = mode
        self.level = level
        self.position = position
        if mode == "Computer":
            self.first_name = "Player"
        else:
            self.first_name = "Player 1"
        self.second_name = "Player 2"
        self.side = "White"
        self.minutes = ""

    def create(self, fen=None):
        if fen is not None:
            start = fen
        else:
            start = self.position or START
        if self.side not in COLORS:
            raise ValueError("Choose White or Black.")
        selected = COLORS[self.side]
        first, second = self.first_name.strip(), self.second_name.strip()
        label, engine = self.level, "Shōgun"
        if self.mode == "Computer":
            options = dict(LEVELS)
            if label not in options:
                raise ValueError("Choose a bot level.")
            engine = options[label]
            second = label + " bot"
        if selected == "w":
            (white, black) = (first, second)
        else:
            (white, black) = (second, first)
        game = Game(
            start,
            white,
            black,
            self.mode,
            engine,
            selected,
            time_control(self.minutes),
        )
        if game.over:
            raise ValueError(
                "This position is already over. Change the board before playing."
            )
        return game


class DraftBoard:
    def __init__(self, fen=None):
        self.reset(fen)

    def reset(self, fen=None):
        initial = Board.from_fen(fen or START)
        self.cells = []
        for source_row in initial.cells:
            self.cells.append(source_row[:])
        self.turn = initial.turn
        self.rights = initial.rights
        self.ep = initial.ep
        self.halfmove = initial.halfmove
        self.number = initial.number

    def at(self, square):
        row, column = square
        return self.cells[row][column]

    def board_changed(self, squares):
        for right, protected in CASTLING_HOME.items():
            if any(square in protected for square in squares):
                self.rights = self.rights.replace(right, "")
        self.ep = None
        self.halfmove = 0

    def place(self, square, piece):
        if len(piece) != 1 or piece not in ".KQRBNPkqrbnp":
            raise ValueError("Unknown piece.")
        if self.at(square) == piece:
            return
        removed = []
        if piece.upper() == "K":
            for row, tiles in enumerate(self.cells):
                for column, value in enumerate(tiles):
                    if value == piece:
                        tiles[column] = "."
                        removed.append((row, column))
        row, column = square
        self.cells[row][column] = piece
        self.board_changed([square, *removed])

    def move(self, start, end):
        captured = self.at(start)
        if captured != "." and start != end:
            self.place(end, captured)
            self.place(start, ".")

    def empty(self):
        self.cells = []
        for source_row in range(8):
            self.cells.append(["."] * 8)
        self.rights = ""
        self.ep = None
        self.halfmove = 0
        self.number = 1

    def change_turn(self, side):
        if side not in ("w", "b"):
            raise ValueError("Choose a side to move.")
        if side != self.turn:
            self.ep = None
        self.turn = side

    def position(self):
        candidate = Board(
            [row[:] for row in self.cells],
            self.turn,
            self.rights,
            self.ep,
            self.halfmove,
            self.number,
        )
        return Board.from_fen(candidate.fen())
