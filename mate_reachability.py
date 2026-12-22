from collections import deque
from time import monotonic

from board import Board, other
from rules import can_mate, dead


class MateReport:
    def __init__(self, verdict, visited, line=(), winner=None):
        self.verdict = verdict
        self.visited = visited
        self.line = line
        self.winner = winner


def reconstruct(parents, key):
    line = []
    previous, move = parents[key]
    while previous is not None:
        line.append(move)
        previous, move = parents[previous]
    line.reverse()
    return tuple(line)


def material_impossible(board, winner):
    if winner is None:
        return dead(board)
    return dead(board) or not can_mate(board, winner)


def prove_mate_reachability(
    position, winner=None, node_limit=200, seconds=0.08, cancelled=None
):
    """Explore cooperative play. Only exhaustion proves impossibility."""
    if winner not in (None, "w", "b"):
        raise ValueError("Winner must be White, Black or either side.")
    if node_limit < 1 or seconds <= 0:
        raise ValueError("Reachability requires a positive search budget.")
    board = position.copy()
    if material_impossible(board, winner):
        return MateReport("impossible", 0)
    deadline = monotonic() + seconds
    start = board.repetition_key()
    frontier = deque([(board.fen(), start)])
    parents = {start: (None, None)}
    visited = 0
    while frontier:
        if (
            visited >= node_limit
            or monotonic() >= deadline
            or (cancelled and cancelled.is_set())
        ):
            return MateReport("unknown", visited)
        fen, key = frontier.popleft()
        board = Board.from_fen(fen)
        visited += 1
        moves = board.legal_moves()
        if not moves:
            checkmating_side = other(board.turn)
            if board.in_check() and winner in (None, checkmating_side):
                return MateReport(
                    "possible",
                    visited,
                    reconstruct(parents, key),
                    checkmating_side,
                )
            continue
        if material_impossible(board, winner):
            continue
        for move in moves:
            snapshot = board.push(move)
            next_key = board.repetition_key()
            if next_key not in parents:
                parents[next_key] = key, move
                frontier.append((board.fen(), next_key))
            board.pop(snapshot)
    return MateReport("impossible", visited)


def forced_terminal_draw(board, moves):
    if len(moves) != 1:
        return False
    state = board.push(moves[0])
    try:
        replies = board.legal_moves()
        if not replies:
            return not board.in_check()
        return dead(board)
    finally:
        board.pop(state)


def position_outcome(board, repetitions):
    from rules import automatic_result, DRAW

    moves = board.legal_moves()
    outcome = automatic_result(board, repetitions, moves)
    if outcome[0] != "*":
        return outcome
    if forced_terminal_draw(board, moves):
        return DRAW, "Dead position · only legal continuation is drawn"
    return outcome


def adjudicate_flag(board, would_win):
    if material_impossible(board, would_win):
        return True
    moves = board.legal_moves()
    if len(moves) > 3:
        return False
    return (
        prove_mate_reachability(board, would_win, 100, 0.03).verdict
        == "impossible"
    )
