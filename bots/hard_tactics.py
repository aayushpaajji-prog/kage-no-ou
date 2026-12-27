from board import VALUE
from bots.common import MATE


def exchange_value(board, move, search=None, maximum=8):
    gain = VALUE[board.captured(move).upper()]
    if move.promotion:
        gain += VALUE[move.promotion] - VALUE["P"]
    if not gain:
        return 0
    undo = board.push(move)
    try:
        return gain - potential_recapture(board, move.end, search, maximum)
    finally:
        board.pop(undo)


def potential_recapture(board, target, search, remaining):
    if not remaining:
        return 0
    if search is not None:
        search.check()
    candidates = []
    for square in board.attackers(target, board.turn):
        for move in board.legal_moves(square):
            if move.end == target:
                value = VALUE[board.at(square).upper()]
                if not value:
                    value = MATE
                candidates.append((value, move))
    if not candidates:
        return 0
    candidates.sort()
    minimum = candidates[0][0]
    captured = VALUE[board.at(target).upper()]
    best = 0
    for cost, move in candidates:
        if cost != minimum:
            break
        gain = captured
        if move.promotion:
            gain += VALUE[move.promotion] - VALUE["P"]
        undo = board.push(move)
        try:
            gain -= potential_recapture(board, target, search, remaining - 1)
        finally:
            board.pop(undo)
        best = max(best, gain)
    return best


def tactical_features(board, move):
    from board import color, other

    side = board.turn
    previous = set(board.attackers(board.kings[other(side)], side))
    moving = board.at(move.start)
    undo = board.push(move)
    try:
        checkers = set(board.attackers(board.kings[board.turn], side))
        attacked_officers = []
        for target in board.attack_map(move.end, board.at(move.end)):
            piece = board.at(target)
            if color(piece) == board.turn and piece.upper() not in "KP":
                attacked_officers.append(piece.upper())
        features = []
        if len(checkers) > 1:
            features.append("double check")
        elif checkers - previous - {move.end}:
            features.append("discovered check")
        elif checkers:
            features.append("check")
        if len(attacked_officers) + bool(checkers) >= 2:
            features.append("fork")
        if moving.upper() == "P" and move.promotion:
            features.append("promotion")
        return features
    finally:
        board.pop(undo)


def root_features(board, move, search):
    from board import other, distance
    from bots.hard_evaluation import evaluate

    side = board.turn
    captured = board.captured(move)
    actor = board.at(move.start).upper()
    castle = actor == "K" and abs(move.start[1] - move.end[1]) == 2
    if captured != "." or move.promotion:
        tactical_gain = exchange_value(board, move, search, 5)
    else:
        tactical_gain = 0
    state = board.push(move)
    try:
        search.visit()
        checked = board.in_check()
        if not board.has_legal_move():
            return (MATE - 1 if checked else 0), True
        best_reply = 0
        for square, piece in board.pieces(side):
            if piece.upper() == "K":
                continue
            for attacker in board.attackers(square, board.turn):
                attacking_piece = board.at(attacker).upper()
                if attacking_piece == "K" and board.attacked(square, side):
                    continue
                value = VALUE[piece.upper()]
                if board.attacked(square, side):
                    value -= (
                        VALUE[attacking_piece]
                        if attacking_piece != "K"
                        else 10000
                    )
                if value <= best_reply:
                    continue
                if not any(
                    candidate.end == square
                    for candidate in board.legal_moves(attacker)
                ):
                    continue
                best_reply = value
        score = -evaluate(board)
        score += tactical_gain // 8 - best_reply * 3 // 4
        if checked:
            score += 13
        if castle:
            score += 24
        return score, False
    finally:
        board.pop(state)
