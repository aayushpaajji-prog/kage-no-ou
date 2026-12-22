from board import VALUE, distance, inside, other

CORNERS = ((0, 0), (0, 7), (7, 0), (7, 7))


def edge_distance(square):
    row, column = square
    return min(row, 7 - row, column, 7 - column)


def center_score(square):
    row, column = square
    return 7 - (abs(7 - 2 * row) + abs(7 - 2 * column)) // 2


def square_rule(pawn, defender, side, turn):
    row, column = pawn
    if side == "w":
        steps = row
    else:
        steps = 7 - row
    if row == (6 if side == "w" else 1):
        steps -= 1
    if turn != side:
        steps += 1
    target = (0 if side == "w" else 7), column
    return distance(defender, target) <= steps


def opposition(board, side):
    own = board.kings[side]
    enemy = board.kings[other(side)]
    if (own[0] == enemy[0] or own[1] == enemy[1]) and distance(
        own, enemy
    ) == 2:
        if board.turn != side:
            return 18
        return -18
    return 0


def bare_king(board, side, units, enemy):
    force = []
    for candidate_square, candidate_piece in units:
        if candidate_piece.upper() != "K":
            force.append(candidate_piece.upper())
    if not force or len(enemy) != 1:
        return 0
    own_king = board.kings[side]
    target_king = board.kings[other(side)]
    edge = edge_distance(target_king)
    closeness = 7 - distance(own_king, target_king)
    if "Q" in force or "R" in force:
        points = (3 - edge) * 36 + closeness * 19
        for square, piece in units:
            if piece.upper() in "QR":
                separation = distance(square, target_king)
                if separation == 1 and distance(square, own_king) > 1:
                    points -= 150
                if piece.upper() == "Q" and separation in (2, 3):
                    points += 13
        return points
    if force.count("B") >= 2:
        return (3 - edge) * 34 + closeness * 15
    if "B" in force and "N" in force:
        bishop = next(
            square for square, piece in units if piece.upper() == "B"
        )
        matching = []
        for corner_square in CORNERS:
            if sum(corner_square) % 2 == sum(bishop) % 2:
                matching.append(corner_square)
        corner_distance = min(
            distance(corner, target_king) for corner in matching
        )
        return (7 - corner_distance) * 28 + closeness * 17
    if force == ["P"]:
        pawn = next(square for square, piece in units if piece.upper() == "P")
        if side == "w":
            step = -1
        else:
            step = 1
        key_square = pawn[0] + step * (2 if 2 <= pawn[0] <= 5 else 1), pawn[1]
        points = opposition(board, side)
        if inside(*key_square):
            points += (7 - distance(own_king, key_square)) * 10
        if not square_rule(pawn, target_king, side, board.turn):
            points += 65
        if pawn[1] in (0, 7) and target_king == (
            0 if side == "w" else 7,
            pawn[1],
        ):
            points -= 45
        return points
    return 0


def endgame_activity(board, side, mine, enemy, passed):
    points = 7 * center_score(board.kings[side])
    enemy_king = board.kings[other(side)]
    own_king = board.kings[side]
    kinds = []
    for candidate_square, candidate_piece in mine:
        kinds.append(candidate_piece.upper())
    opposing = []
    for candidate_square, candidate_piece in enemy:
        opposing.append(candidate_piece.upper())
    points += bare_king(board, side, mine, enemy)
    if not any(kind in "QRBN" for kind in kinds + opposing):
        points += opposition(board, side)
    for pawn in passed:
        row, column = pawn
        if side == "w":
            progress = 6 - row
        else:
            progress = row - 1
        points += progress * progress * 3
        points += (distance(enemy_king, pawn) - distance(own_king, pawn)) * 7
        if not square_rule(pawn, enemy_king, side, board.turn):
            points += 16 + 3 * progress
        for square, piece in mine:
            if piece.upper() != "R":
                continue
            if square[1] == column and (
                square[0] > row if side == "w" else square[0] < row
            ):
                points += 19
    for square, piece in mine:
        kind = piece.upper()
        if kind == "Q":
            points += min(4, len(list(board.attack_map(square, piece)))) * 3
            if "Q" in opposing:
                points += (7 - distance(square, enemy_king)) * 3
        elif kind in "NB":
            points += 3 * center_score(square)
        elif kind == "R" and opposing.count("R"):
            points += (7 - distance(square, enemy_king)) * 2
    our_material = sum(VALUE[piece.upper()] for square, piece in mine)
    enemy_material = sum(VALUE[piece.upper()] for square, piece in enemy)
    if our_material > enemy_material + 160:
        points += (
            max(0, 3200 - enemy_material)
            * min(1300, our_material - enemy_material)
            // 25000
        )
    return points
