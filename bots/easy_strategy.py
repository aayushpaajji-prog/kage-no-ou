from board import VALUE, distance, inside, other, symbol
from bots.common import passed_pawn

CENTER = ((3, 3), (3, 4), (4, 3), (4, 4))


def center_distance(square):
    return min(distance(square, target) for target in CENTER)


def phase(board):
    material = sum(
        VALUE[piece.upper()]
        for square, piece in board.pieces()
        if piece.upper() not in "PK"
    )
    if material < 2500:
        return "endgame"
    if board.number <= 10:
        return "opening"
    return "middlegame"


def pawn_preference(board, move, side):
    row, column = move.end
    if side == "w":
        advance = 6 - row
    else:
        advance = row - 1
    central = max(0, 3 - center_distance(move.end)) * 8
    protection = 0
    for attacker in board.attackers(move.end, side):
        if board.at(attacker).upper() == "P":
            protection += 9
    score = central + advance * 4 + protection
    if passed_pawn(board, move.end, side):
        score += 8 + advance * 5
    return score


def knight_preference(board, move):
    row, column = move.end
    score = (center_distance(move.start) - center_distance(move.end)) * 13
    if row in (0, 7) or column in (0, 7):
        score -= 12
    return score


def bishop_preference(board, move):
    targets = list(board.attack_map(move.end, board.at(move.end)))
    return len(targets) * 3 + (7 if center_distance(move.end) <= 1 else 0)


def rook_preference(board, move, side):
    file_pawns = []
    for candidate_square, candidate_piece in board.pieces():
        if (
            candidate_square[1] == move.end[1]
            and candidate_piece.upper() == "P"
        ):
            file_pawns.append(candidate_piece)
    if not file_pawns:
        return 20
    if symbol("P", side) not in file_pawns:
        return 10
    return 0


def queen_preference(board, move, stage, capture):
    if stage == "opening" and capture == ".":
        return -24
    return len(list(board.attack_map(move.end, board.at(move.end))))


def king_preference(board, move, side, stage, castle):
    if castle:
        return 55
    if stage != "endgame":
        return -23
    score = (center_distance(move.start) - center_distance(move.end)) * 11
    pawns = []
    for candidate_square, candidate_piece in board.pieces(side):
        if candidate_piece.upper() == "P":
            pawns.append(distance(candidate_square, move.end))
    if pawns:
        score += max(0, 4 - min(pawns)) * 5
    return score


def king_cover(board, side):
    row, column = board.kings[side]
    if side == "w":
        direction = -1
    else:
        direction = 1
    score = 0
    for file in (column - 1, column, column + 1):
        target = row + direction, file
        if inside(*target):
            if board.at(target) == symbol("P", side):
                score += 6
            if board.attacked(target, other(side)):
                score -= 6
    return score


def strategy(board, move, side, stage, piece, capture, castle):
    kind = piece.upper()
    if kind == "P":
        score = pawn_preference(board, move, side)
    elif kind == "N":
        score = knight_preference(board, move)
    elif kind == "B":
        score = bishop_preference(board, move)
    elif kind == "R":
        score = rook_preference(board, move, side)
    elif kind == "Q":
        score = queen_preference(board, move, stage, capture)
    else:
        score = king_preference(board, move, side, stage, castle)
    if stage != "endgame":
        score += king_cover(board, side)
    return score


def opening_order(board, move, stage):
    
    side = board.turn
    piece = board.at(move.start).upper()
    captured = board.captured(move).upper()
    score = VALUE[captured] * 6 - VALUE[piece] if captured != "." else 0
    if move.promotion:
        score += VALUE[move.promotion] * 5
    row, column = move.end
    centre = 14 - abs(7 - 2 * row) - abs(7 - 2 * column)
    if stage == "opening":
        if piece == "P":
            score += centre * 5
        if piece in "NB":
            home = 7 if side == "w" else 0
            if move.start[0] == home:
                score += 65 + centre
        if piece == "K" and abs(move.start[1] - column) == 2:
            score += 125
    return score


def avoidance_of_repetition(count, advantage):
    if count < 2:
        return 0
    if advantage > 150:
        return -23 * (count - 1)
    if advantage < -150:
        return 10 * (count - 1)
    return 0
