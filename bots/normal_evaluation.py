from board import VALUE, color, distance, inside, other, symbol
from bots.common import shortest_attacker


TABLES = {
    "P": (
        (0, 0, 0, 0, 0, 0, 0, 0),
        (46, 48, 48, 50, 50, 48, 48, 46),
        (8, 12, 16, 24, 24, 16, 12, 8),
        (3, 6, 12, 25, 25, 12, 6, 3),
        (0, 3, 6, 22, 22, 6, 3, 0),
        (3, -4, -6, 7, 7, -6, -4, 3),
        (5, 10, 7, -18, -18, 7, 10, 5),
        (0, 0, 0, 0, 0, 0, 0, 0),
    ),
    "N": (
        (-44, -34, -28, -28, -28, -28, -34, -44),
        (-30, -16, -6, -4, -4, -6, -16, -30),
        (-20, -4, 12, 16, 16, 12, -4, -20),
        (-18, 0, 16, 23, 23, 16, 0, -18),
        (-18, 1, 14, 23, 23, 14, 1, -18),
        (-22, -3, 10, 12, 12, 10, -3, -22),
        (-29, -15, -4, 0, 0, -4, -15, -29),
        (-45, -34, -26, -23, -23, -26, -34, -45),
    ),
    "B": (
        (-16, -7, -7, -7, -7, -7, -7, -16),
        (-8, 1, 0, 3, 3, 0, 1, -8),
        (-8, 5, 8, 10, 10, 8, 5, -8),
        (-7, 3, 12, 15, 15, 12, 3, -7),
        (-8, 7, 9, 14, 14, 9, 7, -8),
        (-8, 8, 12, 9, 9, 12, 8, -8),
        (-7, 9, 3, 3, 3, 3, 9, -7),
        (-15, -8, -12, -8, -8, -12, -8, -15),
    ),
    "R": (
        (3, 5, 5, 9, 9, 5, 5, 3),
        (16, 21, 21, 23, 23, 21, 21, 16),
        (-4, 0, 2, 4, 4, 2, 0, -4),
        (-4, 0, 2, 4, 4, 2, 0, -4),
        (-5, 0, 2, 3, 3, 2, 0, -5),
        (-5, 0, 1, 3, 3, 1, 0, -5),
        (-5, 0, 3, 4, 4, 3, 0, -5),
        (0, 1, 4, 7, 7, 4, 1, 0),
    ),
    "Q": (
        (-18, -8, -7, -4, -4, -7, -8, -18),
        (-9, 0, 4, 6, 6, 4, 0, -9),
        (-8, 3, 5, 8, 8, 5, 3, -8),
        (-5, 3, 8, 9, 9, 8, 3, -5),
        (-6, 2, 7, 8, 8, 7, 2, -6),
        (-7, 4, 6, 5, 5, 6, 4, -7),
        (-8, 0, 2, 1, 1, 2, 0, -8),
        (-18, -8, -7, 0, 0, -7, -8, -18),
    ),
    "K": (
        (-28, -35, -42, -55, -55, -42, -35, -28),
        (-24, -31, -38, -50, -50, -38, -31, -24),
        (-22, -30, -35, -45, -45, -35, -30, -22),
        (-19, -25, -30, -43, -43, -30, -25, -19),
        (-14, -21, -26, -35, -35, -26, -21, -14),
        (-6, -12, -17, -26, -26, -17, -12, -6),
        (13, 16, 1, -9, -9, 1, 16, 13),
        (24, 32, 15, -8, 0, -7, 32, 24),
    ),
}
CENTER = {(3, 3), (3, 4), (4, 3), (4, 4)}
MOBILITY = {"P": 0, "N": 4, "B": 4, "R": 2, "Q": 1, "K": 0}


class SideMap:
    def __init__(self, board, side):
        self.side = side
        self.units = list(board.pieces(side))
        self.pawns = []
        for adjacent_file in range(8):
            self.pawns.append([])
        self.influence = {}
        self.reach = {}
        for square, piece in self.units:
            if piece.upper() == "P":
                self.pawns[square[1]].append(square[0])
            targets = list(board.attack_map(square, piece))
            self.reach[square] = targets
            for target in targets:
                self.influence.setdefault(target, []).append(square)

    def pawn_could_attack(self, square):
        row, column = square
        if self.side == "w":
            forward = -1
        else:
            forward = 1
        for file in (column - 1, column + 1):
            if 0 <= file < 8:
                for pawn_row in self.pawns[file]:
                    if (row - pawn_row) * forward > 0:
                        return True
        return False

    def has_support(self, square, board):
        return any(
            board.at(origin).upper() == "P"
            for origin in self.influence.get(square, [])
        )


def pawn_structure(board, mine, enemy, endgame):
    points = 0
    if mine.side == "w":
        forward = -1
        starting_pawn_row = 6
    else:
        forward = 1
        starting_pawn_row = 1
    if endgame:
        passing_pawn_bonus = 8
    else:
        passing_pawn_bonus = 5
    for column, rows in enumerate(mine.pawns):
        points -= max(0, len(rows) - 1) * 13
        adjacent = []
        for adjacent_file in (column - 1, column + 1):
            if 0 <= adjacent_file < 8:
                adjacent.append(adjacent_file)
        for row in rows:
            pawn_travel = row - starting_pawn_row
            advanced = pawn_travel * forward
            square = row, column
            destination = row + forward, column
            neighbours = []
            for adjacent_file in adjacent:
                for neighbour_row in mine.pawns[adjacent_file]:
                    neighbours.append(neighbour_row)
            if not neighbours:
                points -= 14
            for neighbour_row in neighbours:
                rank_gap = abs(row - neighbour_row)
                if rank_gap <= 1:
                    points += 7
                    break
            if mine.has_support(square, board):
                points += 6
            neighbours_are_ahead = bool(neighbours)
            for neighbour_row in neighbours:
                relative_distance = (neighbour_row - row) * forward
                if relative_distance <= 0:
                    neighbours_are_ahead = False
                    break
            if neighbours_are_ahead:
                if (
                    enemy.has_support(destination, board)
                    and board.at(destination) == "."
                ):
                    points -= 10
            blockers = []
            for adjacent_file in adjacent + [column]:
                for item_enemy_row in enemy.pawns[adjacent_file]:
                    if (item_enemy_row - row) * forward > 0:
                        blockers.append(item_enemy_row)
            if not blockers:
                progress_bonus = advanced * passing_pawn_bonus
                points += 14 + progress_bonus
    return points


def king_safety(board, mine, enemy, endgame):
    row, column = board.kings[mine.side]
    if endgame:
        distances_to_centre = []
        for central_square in CENTER:
            square_distance = distance((row, column), central_square)
            distances_to_centre.append(square_distance)
        nearest_distance = min(distances_to_centre)
        return 30 - 8 * nearest_distance
    if mine.side == "w":
        step = -1
    else:
        step = 1
    points = 0
    for file in (column - 1, column, column + 1):
        if not 0 <= file < 8:
            continue
        if row + step in mine.pawns[file]:
            points += 11
        elif row + 2 * step in mine.pawns[file]:
            points += 3
        else:
            points -= 10
        if not mine.pawns[file] and not enemy.pawns[file]:
            points -= 8
        for rank in (row, row + step):
            points -= 6 * len(enemy.influence.get((rank, file), ()))
    return points


def piece_activity(board, mine, enemy, opening):
    points = 0
    if mine.side == "w":
        home_row = 7
    else:
        home_row = 0
    for square, piece in mine.units:
        kind = piece.upper()
        row, column = square
        useful = []
        for target in mine.reach[square]:
            if color(board.at(target)) != mine.side:
                if not enemy.has_support(target, board):
                    useful.append(target)
            elif kind in "NBRQ":
                points += 2
            if target in CENTER:
                points += 5
        points += len(useful) * MOBILITY[kind]
        if kind in "NB" and len(useful) <= 1:
            points -= 14
        if kind in "NB" and opening and row == home_row:
            points -= 11
        if kind == "Q" and opening and row != home_row:
            points -= 14
        if kind == "R":
            if not mine.pawns[column]:
                if enemy.pawns[column]:
                    points += 12
                else:
                    points += 23
            for target in mine.reach[square]:
                if board.at(target) == piece:
                    points += 10
                    break
        if (
            kind in "NB"
            and mine.has_support(square, board)
            and not enemy.pawn_could_attack(square)
        ):
            if mine.side == "w":
                occupies_outpost = row <= 4
            else:
                occupies_outpost = row >= 3
            if occupies_outpost:
                if kind == "N":
                    points += 17
                else:
                    points += 9
        if kind in "NBRQ":
            for target in useful:
                target_row = target[0]
                if mine.side == "w":
                    reaches_enemy_half = target_row < 4
                else:
                    reaches_enemy_half = target_row > 3
                if reaches_enemy_half:
                    points += 2
    return points


def threatened(board, mine, enemy):
    points = 0
    exclusive = {}
    for square, piece in mine.units:
        if piece.upper() == "K" or square not in enemy.influence:
            continue
        support = mine.influence.get(square, [])
        value = VALUE[piece.upper()]
        attacker = shortest_attacker(board, square, enemy.side)
        if not support:
            points -= value // 10
        elif attacker < value:
            points -= (value - attacker) // 15
        if len(support) == 1 and value >= 300:
            exclusive[support[0]] = exclusive.get(support[0], 0) + 1
    for defender, relies in exclusive.items():
        if relies > 1 and defender in enemy.influence:
            points -= relies * 8
    return points


def pawn_levers(board, mine, enemy, ending):
   
    points = 0
    forward = -1 if mine.side == "w" else 1
    for square, piece in mine.units:
        if piece.upper() != "P":
            continue
        row, column = square
        advance = (6 - row) if mine.side == "w" else (row - 1)
        if advance < 2:
            continue
        next_square = (row + forward, column)
        if board.at(next_square) == "." and mine.has_support(square, board):
            points += 6
            if ending and not enemy.has_support(next_square, board):
                points += 5 + advance * 2
        for target in board.attack_map(square, piece):
            target_piece = board.at(target)
            if (
                target_piece.upper() == "P"
                and color(target_piece) == enemy.side
            ):
                points += 7
                break
    return points


def side_score(board, mine, enemy, stage):
    points = 0
    bishops = 0
    for square, piece in mine.units:
        row, column = square
        kind = piece.upper()
        points += VALUE[kind]
        if kind != "K" or stage != "endgame":
            points += TABLES[kind][row if mine.side == "w" else 7 - row][
                column
            ]
        if kind == "B":
            bishops += 1
    if bishops >= 2:
        points += 27
    points += pawn_structure(board, mine, enemy, stage == "endgame")
    points += king_safety(board, mine, enemy, stage == "endgame")
    points += piece_activity(board, mine, enemy, stage == "opening")
    points += threatened(board, mine, enemy)
    points += pawn_levers(board, mine, enemy, stage == "endgame")
    return points


def evaluate(board):
    white = SideMap(board, "w")
    black = SideMap(board, "b")
    officers = sum(
        VALUE[piece.upper()]
        for square, piece in white.units + black.units
        if piece.upper() not in "PK"
    )
    stage = "middlegame"
    if officers < 2900:
        stage = "endgame"
    elif board.number < 11 and officers > 5500:
        stage = "opening"
    return side_score(board, white, black, stage) - side_score(
        board, black, white, stage
    )
