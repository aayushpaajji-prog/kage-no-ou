from board import color, other, distance, AROUND, inside

WIN = {"w": "1-0", "b": "0-1"}
DRAW = "1/2-1/2"


def bishop_colors(pieces):
    occupied_colours = set()
    for candidate_square, candidate_piece in pieces:
        if candidate_piece.upper() == "B":
            occupied_colours.add(
                (candidate_square[0] + candidate_square[1]) % 2
            )
    return occupied_colours


def can_mate(board, side):
    own = []
    for candidate_square, candidate_piece in board.pieces(side):
        if candidate_piece.upper() != "K":
            own.append((candidate_square, candidate_piece))
    enemy = []
    for candidate_square, candidate_piece in board.pieces(other(side)):
        if candidate_piece.upper() != "K":
            enemy.append((candidate_square, candidate_piece))
    kinds = []
    for candidate_square, candidate_piece in own:
        kinds.append(candidate_piece.upper())
    if not kinds:
        return False
    for kind in kinds:
        if kind in "PQR":
            return True

  
    if "N" in kinds:
        if len(kinds) > 1:
            return True
        for square, piece in enemy:
            if piece.upper() != "Q":
                return True
        return False

    all_bishops = own + enemy
    available_colours = bishop_colors(all_bishops)
    if len(available_colours) > 1:
        return True
    for square, piece in enemy:
        if piece.upper() in "PN":
            return True
    return False


def immobile_pawn_wall(board):

    for square, piece in board.pieces():
        if piece.upper() not in "KP":
            return False
    for square, piece in board.pieces():
        if piece.upper() != "P":
            continue
        row, column = square
        if color(piece) == "w":
            direction = -1
        else:
            direction = 1
        if board.at((row + direction, column)).upper() != "P":
            return False
        for target in board.attack_map(square, piece):
            if color(board.at(target)) == other(color(piece)):
                return False
    if board.ep:
        for move in board.legal_moves():
            captured_square = board.capture_square(move)
            if captured_square != move.end:
                return False
    for side in ("w", "b"):
        start = board.kings[side]
        frontier = [start]
        seen = {start}
        while frontier:
            row, column = frontier.pop()
            for row_step, column_step in AROUND:
                target = row + row_step, column + column_step
                if not inside(*target) or target in seen:
                    continue
                occupant = board.at(target)
                if occupant.upper() == "P":
                    if color(occupant) != side and not protected_by_pawn(
                        board, target, other(side)
                    ):
                        return False
                    continue
                if protected_by_pawn(board, target, other(side)):
                    continue
                seen.add(target)
                frontier.append(target)
    if board.in_check("w") or board.in_check("b"):
        return False
    white_zone = safe_king_zone(board, "w")
    black_zone = safe_king_zone(board, "b")
    for white_square in white_zone:
        for black_square in black_zone:
            kings_distance = distance(white_square, black_square)
            if kings_distance <= 2:
                return False
    return True


def protected_by_pawn(board, square, side):
    for attacker in board.attackers(square, side):
        if board.at(attacker).upper() == "P":
            return True
    return False


def safe_king_zone(board, side):
    start = board.kings[side]
    frontier = [start]
    zone = {start}
    while frontier:
        row, column = frontier.pop()
        for row_step, column_step in AROUND:
            target = row + row_step, column + column_step
            if (
                inside(*target)
                and target not in zone
                and board.at(target).upper() != "P"
            ):
                if not protected_by_pawn(board, target, other(side)):
                    zone.add(target)
                    frontier.append(target)
    return zone


def dead(board):
    if not can_mate(board, "w") and not can_mate(board, "b"):
        return True
    return immobile_pawn_wall(board)


def automatic_result(board, occurrences, moves=None):
    if moves is None:
        moves = board.legal_moves()
    if not moves:
        if board.in_check():
            return WIN[other(board.turn)], "Checkmate"
        return DRAW, "Stalemate"
    if dead(board):
        return DRAW, "Dead position"
    if occurrences >= 5:
        return DRAW, "Fivefold repetition"
    if board.halfmove >= 150:
        return DRAW, "Seventy-five-move rule"
    return "*", ""


def claim_reason(board, occurrences):
    if occurrences >= 3:
        return "Threefold repetition claim"
    if board.halfmove >= 100:
        return "Fifty-move rule claim"
    return ""
