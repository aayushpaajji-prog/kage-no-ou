from board import Board, START, read_uci
from notation import san
from opening_library import opening_entries
from rule_lessons import (
    DRAW_LESSONS,
    SPECIAL_ADDITIONS,
    STRATEGY_LESSONS,
    TOURNAMENT_LESSONS,
)

PIECE_LESSONS = (
    (
        "Pawn",
        "4k3/8/8/8/8/8/4P3/4K3 w - - 0 1",
        "e2e4",
        "A pawn goes forward one square. On its first move it may go two squares if both squares are clear.",
    ),
    (
        "Pawn capture",
        "4k3/8/8/8/3p4/2B5/8/4K3 b - - 0 1",
        "d4c3",
        "A pawn captures one square diagonally forward. The black pawn captures the bishop on c3.",
    ),
    (
        "Knight",
        START,
        "g1f3",
        "A knight moves two squares in one direction and one perpendicular. It can jump over pieces.",
    ),
    (
        "Bishop",
        "4k3/8/8/8/8/8/8/2B1K3 w - - 0 1",
        "c1g5",
        "A bishop follows an open diagonal. Each bishop stays on one colour of square.",
    ),
    (
        "Rook",
        "4k3/8/8/8/8/8/8/R3K3 w - - 0 1",
        "a1a7",
        "A rook can cross any number of clear squares along a rank or file.",
    ),
    (
        "Queen",
        "4k3/8/8/8/8/8/8/3QK3 w - - 0 1",
        "d1h5",
        "A queen can move along a rank, file or diagonal. A piece on its path stops it.",
    ),
    (
        "King",
        "4k3/8/8/8/8/8/8/4K3 w - - 0 1",
        "e1f2",
        "A king can move one square in any direction, provided the destination is safe.",
    ),
)

RULE_LESSONS = (
    (
        "Kingside castling",
        "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1",
        "e1g1",
        "Move the king two squares toward the rook. The king cannot castle out of check, through check, or into check.",
    ),
    (
        "Queenside castling",
        "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1",
        "e1c1",
        "Queenside castling also moves the rook across the king. All squares between the king and rook must be empty.",
    ),
    (
        "En passant",
        "4k3/3p4/8/4P3/8/8/8/4K3 b - - 0 1",
        "d7d5 e5d6",
        "A pawn can take an adjacent pawn that just moved two squares. Make the capture immediately or the chance is gone.",
    ),
    (
        "Promotion",
        "k7/4P3/8/8/8/8/8/4K3 w - - 0 1",
        "e7e8q",
        "A pawn reaching the last rank immediately becomes a chosen queen, rook, bishop or knight.",
    ),
    (
        "Promotion to a knight",
        "k7/4P3/8/8/8/8/8/4K3 w - - 0 1",
        "e7e8n",
        "Choose the knight to practise underpromotion. A pawn can promote to any of four piece types.",
    ),
    (
        "Check",
        "4k3/8/8/8/8/8/8/R3K3 w - - 0 1",
        "a1a8 e8d7",
        "A checked king must escape the attack. Moving the king, blocking the line, or capturing the attacker can work.",
    ),
    (
        "Checkmate",
        "7k/8/5KQ1/8/8/8/8/8 w - - 0 1",
        "g6g7",
        "The queen gives check and the king protects it. The defender has no legal move, so the match ends.",
    ),
    (
        "Stalemate",
        "7k/5K2/8/6Q1/8/8/8/8 w - - 0 1",
        "g5g6",
        "The defender has no legal move and is out of check. This position is a draw.",
    ),
)


class GuideLine:
    def __init__(self, title, variation, start, moves, description, note=""):
        self.note = note
        self.search = ""
        self.title = title
        self.variation = variation
        self.description = description
        self.start = Board.from_fen(start).fen()
        self.moves = tuple(moves)
        self.positions = [self.start]
        self.captions = []
        self.notations = []
        board = self.board(0)
        for move in self.moves:
            if move not in board.legal_moves(move.start):
                raise ValueError(f"Illegal guide move in {title}.")
            if board.turn == "w":
                prefix = f"{board.number}."
            else:
                prefix = f"{board.number}…"
            notation = san(board, move)
            self.notations.append(notation)
            self.captions.append(f"{prefix} {notation}")
            board.push(move)
            self.positions.append(board.fen())

    def open(self):
        return self

    def board(self, index):
        return Board.from_fen(self.positions[index])

    def heading(self):
        return self.title + (" · " + self.variation if self.variation else "")


def lesson_lines(rows):
    lines = []
    for title, fen, tokens, note in rows:
        moves = []
        for item_token in tokens.split():
            moves.append(read_uci(item_token))
        lines.append(GuideLine(title, "", fen, moves, note))
    return lines


def guide_sections(book):
    openings = []
    for title, variation, _style, moves, _san in book.lines:
        openings.append(
            GuideLine(
                title,
                variation,
                START,
                moves,
                "Follow the opening one move at a time.",
            )
        )
    return {
        "Openings": openings,
        "Opening library": opening_entries(),
        "Piece moves": lesson_lines(PIECE_LESSONS),
        "Special moves and endings": lesson_lines(
            RULE_LESSONS + SPECIAL_ADDITIONS
        ),
        "Draws and clocks": lesson_lines(DRAW_LESSONS),
        "Tournament rules": lesson_lines(TOURNAMENT_LESSONS),
        "Strategy and mates": lesson_lines(STRATEGY_LESSONS),
    }


class GuideProgress:
    def __init__(self, lesson, side):
        self.lesson = lesson
        self.side = side
        self.index = 0
        self.skip_other_turn()

    def finished(self):
        return self.index >= len(self.lesson.moves)

    def expected(self):
        if self.finished():
            return None
        return self.lesson.moves[self.index]

    def play(self, move):
        if self.finished() or self.expected() != move:
            return False
        self.index += 1
        self.skip_other_turn()
        return True

    def skip_other_turn(self):
        while (
            not self.finished()
            and self.lesson.board(self.index).turn != self.side
        ):
            self.index += 1
