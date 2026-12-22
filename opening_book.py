import json
from random import Random
from pathlib import Path

from board import Board, read_uci
from notation import san


class Openings:
    def __init__(self, path=None):
        path = path or Path(__file__).parent / "data" / "openings.json"
        lines = json.loads(path.read_text(encoding="utf-8"))
        self.lines = []
        self.position_names = {}
        self.continuations = {}
        for title, variation, style, text in lines:
            board = Board.initial()
            moves, notations = [], []
            for token in text.split():
                move = read_uci(token)
                if move not in board.legal_moves(move.start):
                    raise ValueError(
                        f"Illegal opening-book move {token} in {title}."
                    )
                key = board.repetition_key()
                self.continuations.setdefault(key, []).append((move, style))
                moves.append(move)
                notations.append(san(board, move))
                board.push(move)
                key = board.repetition_key()
                if len(moves) >= 2:
                    entries = self.position_names.setdefault(key, [])
                    entries.append(
                        (
                            title,
                            (
                                variation
                                if len(moves) == len(text.split())
                                else ""
                            ),
                            tuple(moves),
                        )
                    )
            self.lines.append(
                (title, variation, style, tuple(moves), tuple(notations))
            )

    def recognize(self, board, moves):
        candidates = self.position_names.get(board.repetition_key(), [])
        options = sorted(candidates, key=specificity, reverse=True)
        for title, variation, path in options:
            if tuple(moves) == path:
                return title, variation
        if options:
            first = options[0]
            return first[0], first[1]
        if len(moves) >= 2:
            for title, variation, style, line, notations in self.lines:
                if (
                    len(moves) >= len(line)
                    and tuple(moves[: len(line)]) == line
                ):
                    return title, variation
        return "", ""

    def suggestion(self, board, level, moves, seed=None):
        if len(moves) >= 11 or board.number > 7 or board.halfmove >= 12:
            return None
        rows = self.continuations.get(board.repetition_key(), [])
        unique = []
        for move, style in rows:
            if (
                style == level
                and move not in unique
                and move in board.legal_moves(move.start)
            ):
                unique.append(move)
        if not unique:
            return None
        return Random(seed).choice(unique)


def specificity(entry):
    title, variation, path = entry
    return bool(variation), len(path)
