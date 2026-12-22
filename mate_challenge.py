from hashlib import sha256
import json
from pathlib import Path

from board import Board, other, read_uci, uci
from mate_search import MateSearch

CATEGORIES = (
    "Mixed",
    "Endgame",
    "Back rank",
    "Piece coordination",
    "Promotion",
)


def stable_key(board):
    placement, turn, rights, ep = board.repetition_key()
    value = f"{placement} {turn} {rights} {ep}"
    encoded_position = value.encode("ascii")
    full_digest = sha256(encoded_position).hexdigest()
    return full_digest[:20]


class MateExercise:
    def __init__(self, fen, turns, category, label="", source="", witness=()):
        board = Board.from_fen(fen)
        if type(turns) is not int or not 1 <= turns <= 3:
            raise ValueError("A mate exercise uses one to three moves.")
        if category not in CATEGORIES[1:]:
            raise ValueError("Unknown exercise category.")
        if not board.has_legal_move():
            raise ValueError(
                "A mate exercise needs a move from its start position."
            )
        if board.halfmove >= 90:
            raise ValueError("Use a position away from the fifty-move limit.")
        if not isinstance(label, str) or len(label) > 96:
            raise ValueError("Use a title of up to 96 characters.")
        if not isinstance(source, str) or len(source) > 160:
            raise ValueError("Use a source label of up to 160 characters.")
        self.id = stable_key(board)
        self.fen = board.fen()
        self.side = board.turn
        self.turns = turns
        self.category = category
        self.label = label.strip() or category
        self.source = source
        self.witness = ()
        if witness:
            self.witness = self.check_witness(witness)

    def check_witness(self, witness):
        if (
            not isinstance(witness, (tuple, list))
            or len(witness) != 2 * self.turns - 1
        ):
            raise ValueError(
                "The example line does not match its mate length."
            )
        board = Board.from_fen(self.fen)
        line = []
        for value in witness:
            move = read_uci(value)
            if move not in board.legal_moves(move.start):
                raise ValueError("The example contains an illegal move.")
            board.push(move)
            line.append(value)
        if (
            board.turn == self.side
            or not board.in_check()
            or board.has_legal_move()
        ):
            raise ValueError("The example must end in checkmate.")
        return tuple(line)

    def record(self):
        return {
            "fen": self.fen,
            "turns": self.turns,
            "category": self.category,
            "label": self.label,
            "source": self.source,
            "witness": list(self.witness),
        }

    @classmethod
    def from_record(cls, item):
        return cls(
            item["fen"],
            item["turns"],
            item["category"],
            item.get("label", ""),
            item.get("source", ""),
            item.get("witness", ()),
        )


def search_for(board, seconds=2.5, cancel=None):
    return MateSearch(board.turn, seconds, 180000, cancel)


def certify(exercise, cancel=None, seconds=2.5):
    board = Board.from_fen(exercise.fen)
    solver = search_for(board, seconds, cancel)
    for turns in range(1, exercise.turns + 1):
        found, path = solver.solve(board, 2 * turns - 1)
        if found:
            if turns != exercise.turns:
                raise ValueError(
                    f"This position is mate in {turns}, rather than {exercise.turns}."
                )
            solution_moves = []
            for item_move in path:
                solution_moves.append(uci(item_move))
            return solution_moves
    raise ValueError(
        "Checkmate cannot be forced within the stated move limit."
    )


def classify(board, witness):
    final = board.copy()
    for move in witness:
        final.push(move)
    for move in witness:
        if move.promotion:
            return "Promotion"
    attacker = board.turn
    enemy = other(attacker)
    row, file = final.kings[enemy]
    if enemy == "b":
        home_row = 0
    else:
        home_row = 7
    if row == home_row:
        if enemy == "b":
            pawn_row = 1
            pawn_symbol = "p"
        else:
            pawn_row = 6
            pawn_symbol = "P"
        defenders = 0
        first_column = max(0, file - 1)
        end_column = min(8, file + 2)
        for column in range(first_column, end_column):
            square = (pawn_row, column)
            if final.at(square) == pawn_symbol:
                defenders += 1
        if defenders >= 2:
            return "Back rank"
    units = 0
    active_attackers = 0
    for square, piece in board.pieces():
        units += 1
    for square, piece in board.pieces(attacker):
        if piece.upper() in "QBRN":
            active_attackers += 1
    if units <= 5 and active_attackers < 2:
        return "Endgame"
    return "Piece coordination"


def find_exercise(
    fen, maximum=3, source="", cancel=None, seconds=1.4, label=""
):
    board = Board.from_fen(fen)
    if board.halfmove >= 90 or not board.has_legal_move():
        return None
    solver = search_for(board, seconds, cancel)
    for turns in range(1, maximum + 1):
        found, path = solver.solve(board, 2 * turns - 1)
        if found:
            position = board.fen()
            category = classify(board, path)
            written_solution = []
            for move in path:
                written_solution.append(uci(move))
            return MateExercise(
                position,
                turns,
                category,
                label,
                source,
                written_solution,
            )
    return None


def load_pack(path=None):
    path = path or Path(__file__).parent / "data" / "mate_pack.json"
    if not path.is_file():
        return []
    rows = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(rows, list):
        raise ValueError("Expected a list of exercises.")
    entries = {}
    for item in rows:
        exercise = MateExercise.from_record(item)
        if exercise.id not in entries:
            entries[exercise.id] = exercise
    return list(entries.values())
