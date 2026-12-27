from board import VALUE, color, inside, other, symbol, distance
from bots.hard_endgame import endgame_activity, center_score

PHASE_WEIGHTS = {"P": 0, "N": 1, "B": 1, "R": 2, "Q": 4, "K": 0}
MIDDLE_VALUE = {"P": 96, "N": 335, "B": 346, "R": 515, "Q": 975, "K": 0}
ENDING_VALUE = {"P": 122, "N": 310, "B": 340, "R": 559, "Q": 995, "K": 0}
MOBILITY_WEIGHT = {"P": 0, "N": 6, "B": 5, "R": 3, "Q": 2, "K": 0}
ATTACK_WEIGHT = {"P": 2, "N": 4, "B": 4, "R": 5, "Q": 8, "K": 1}
CENTRAL = ((3, 3), (3, 4), (4, 3), (4, 4))


class Survey:
    def __init__(self, board, side):
        self.side = side
        if side == "w":
            self.step = -1
        else:
            self.step = 1
        if side == "w":
            self.home = 7
        else:
            self.home = 0
        self.units = list(board.pieces(side))
        self.king = board.kings[side]
        self.files = []
        for file_index in range(8):
            self.files.append(set())
        self.pressure = {}
        self.reach = {}
        self.units_by_kind = {}
        for piece_type in VALUE:
            self.units_by_kind[piece_type] = []
        self.pawn_attack = set()
        for square, piece in self.units:
            kind = piece.upper()
            self.units_by_kind[kind].append(square)
            if kind == "P":
                self.files[square[1]].add(square[0])
            targets = list(board.attack_map(square, piece))
            self.reach[square] = targets
            for target in targets:
                self.pressure.setdefault(target, []).append(kind)
                if kind == "P":
                    self.pawn_attack.add(target)

    def advance(self, row):
        return (row - (self.home + self.step)) * self.step

    def passed(self, square, enemy):
        row, column = square
        for file in range(max(0, column - 1), min(8, column + 2)):
            for rank in enemy.files[file]:
                if (rank - row) * self.step > 0:
                    return False
        return True

    def chase(self, square):
        row, column = square
        for file in (column - 1, column + 1):
            if 0 <= file < 8:
                for rank in self.files[file]:
                    distance_in_pawn_direction = (row - rank) * self.step
                    if distance_in_pawn_direction > 0:
                        return True
        return False


def phase_weight(white, black):
    total = 0
    for square, piece in white.units + black.units:
        total += PHASE_WEIGHTS[piece.upper()]
    return min(24, total)


def pawn_score(board, team, enemy):
    middlegame, ending = 0, 0
    passed = []
    previous = False
    for column, rows in enumerate(team.files):
        if rows and not previous:
            middlegame -= 8
            ending -= 13
        previous = bool(rows)
        middlegame -= max(0, len(rows) - 1) * 13
        ending -= max(0, len(rows) - 1) * 20
        adjacent = []
        for adjacent_file in (column - 1, column + 1):
            if 0 <= adjacent_file < 8:
                adjacent.append(adjacent_file)
        for row in rows:
            square = row, column
            neighbours = []
            for adjacent_file in adjacent:
                for neighbour_rank in team.files[adjacent_file]:
                    neighbours.append(neighbour_rank)
            advance = team.advance(row)
            if not neighbours:
                middlegame -= 12
                ending -= 13
            else:
                for neighbour_rank in neighbours:
                    if abs(row - neighbour_rank) <= 1:
                        middlegame += 7 + advance * 2
                        ending += 12
                        break
            if square in team.pawn_attack:
                middlegame += 7
                ending += 8
            ahead = row + team.step, column
            if (
                ahead in enemy.pawn_attack
                and ahead not in team.pawn_attack
                and board.at(ahead) == "."
            ):
                middlegame -= 8
            if team.passed(square, enemy):
                passed.append(square)
                middlegame += 10 + advance * 8
                ending += 19 + 12 * advance
                if square in team.pawn_attack:
                    ending += 14
                if color(board.at(ahead)) == enemy.side:
                    ending -= 14 + advance * 3
            if advance >= 2 and abs(column - enemy.king[1]) <= 1:
                middlegame += advance * 5
    for square in passed:
        for partner in passed:
            file_distance = abs(square[1] - partner[1])
            rank_distance = abs(square[0] - partner[0])
            if file_distance == 1 and rank_distance <= 1:
                ending += 19
                break
    for files in (range(0, 3), range(5, 8)):
        majority = 0
        for file in files:
            friendly_pawns = len(team.files[file])
            opposing_pawns = len(enemy.files[file])
            majority += friendly_pawns - opposing_pawns
        ending += 8 * max(0, majority)
    return middlegame, ending, passed


def ring(square):
    row, column = square
    for row_step in (-1, 0, 1):
        for column_step in (-1, 0, 1):
            target = row + row_step, column + column_step
            if inside(*target):
                yield target


def king_pressure(board, team, enemy):
    pressure = 0
    safe_exits = 0
    row, column = team.king
    for target in ring(team.king):
        attackers = enemy.pressure.get(target, [])
        for kind in attackers:
            pressure += ATTACK_WEIGHT[kind]
        if (
            target != team.king
            and not attackers
            and color(board.at(target)) != team.side
        ):
            safe_exits += 1
    shelter = 0
    for file in range(max(0, column - 1), min(8, column + 2)):
        if row + team.step in team.files[file]:
            shelter += 16
        elif row + 2 * team.step in team.files[file]:
            shelter += 6
        else:
            shelter -= 7
        if not team.files[file]:
            if enemy.files[file]:
                shelter -= 9
            else:
                shelter -= 16
    adjacent_heavies = len(enemy.units_by_kind["Q"]) + len(
        enemy.units_by_kind["R"]
    )
    if safe_exits == 0 and adjacent_heavies:
        shelter -= 18
    return shelter - pressure - min(80, pressure * pressure // 44)


def activity(board, team, enemy, opening):
    opening_points, ending_points = 0, 0
    for square, piece in team.units:
        row, column = square
        kind = piece.upper()
        reach = team.reach[square]
        safe = []
        for target_square in reach:
            if (
                color(board.at(target_square)) != team.side
                and target_square not in enemy.pawn_attack
            ):
                safe.append(target_square)
        support = []
        for target_square in reach:
            if color(board.at(target_square)) == team.side:
                support.append(target_square)
        mobility = len(safe)
        opening_points += mobility * MOBILITY_WEIGHT[kind]
        ending_points += mobility * max(0, MOBILITY_WEIGHT[kind] - 1)
        if kind in "NB":
            opening_points += center_score(square) * 5
            if row == team.home and opening:
                opening_points -= 16
            if (
                square in team.pawn_attack
                and team.advance(row) >= 2
                and not enemy.chase(square)
            ):
                if kind == "N":
                    opening_points += 26
                else:
                    opening_points += 12
            if mobility == 0:
                opening_points -= 20
                ending_points -= 11
        if kind == "B":
            same_color_pawns = 0
            bishop_square_colour = (row + column) % 2
            for pawn in team.units_by_kind["P"]:
                pawn_square_colour = (pawn[0] + pawn[1]) % 2
                if pawn_square_colour == bishop_square_colour:
                    same_color_pawns += 1
            opening_points -= same_color_pawns * 3
            if len(reach) >= 8:
                opening_points += 13
        if kind == "R":
            if not team.files[column]:
                if enemy.files[column]:
                    opening_points += 17
                else:
                    opening_points += 28
            if team.side == "w":
                opposing_second_rank = 1
            else:
                opposing_second_rank = 6
            if row == opposing_second_rank:
                opening_points += 16
                ending_points += 24
            for target in support:
                if board.at(target) == piece:
                    opening_points += 14
                    break
        if kind == "Q" and opening and row != team.home:
            opening_points -= 17
        if kind in "NBRQ":
            opening_points += 3 * len(support)
            for target in safe:
                if team.advance(target[0]) >= 3:
                    opening_points += 2
        if square in enemy.pressure and kind != "K":
            threats = enemy.pressure[square]
            guards = team.pressure.get(square, [])
            attacker_values = []
            for attacker in threats:
                if attacker == "K":
                    value = 15000
                else:
                    value = VALUE[attacker]
                attacker_values.append(value)
            cheapest = min(attacker_values)
            if guards:
                danger = max(0, VALUE[kind] - cheapest)
            else:
                danger = VALUE[kind]
            opening_points -= danger // 13
            ending_points -= danger // 12
    for target in CENTRAL:
        opening_points += 8 * min(2, len(team.pressure.get(target, [])))
    for pawn in team.units_by_kind["P"]:
        if pawn in CENTRAL:
            opening_points += 18
    return opening_points, ending_points


def color_weakness(team, enemy):
    penalty = 0
    bishop_colors = set()
    for candidate_square in enemy.units_by_kind["B"]:
        bishop_colors.add(sum(candidate_square) % 2)
    own_bishops = set()
    for candidate_square in team.units_by_kind["B"]:
        own_bishops.add(sum(candidate_square) % 2)
    for target in ring(team.king):
        shade = sum(target) % 2
        if (
            shade in bishop_colors
            and shade not in own_bishops
            and target not in team.pawn_attack
        ):
            if target in enemy.pressure:
                penalty += 7
    return penalty


def coordination(board, team, enemy, passed):
    
    middle_points = 0
    end_points = 0
    for pawn in passed:
        row, column = pawn
        distance_from_promotion = row if team.side == "w" else 7 - row
        if distance_from_promotion > 3:
            continue
        next_square = (row + team.step, column)
        supporters = team.pressure.get(next_square, [])
        defenders = enemy.pressure.get(next_square, [])
        if supporters and not defenders and board.at(next_square) == ".":
            end_points += 9 + 3 * (3 - distance_from_promotion)
        if enemy.king in team.reach.get(pawn, []):
            end_points += 7
    second_rank = 1 if team.side == "w" else 6
    rooks_on_rank = []
    for rook_square in team.units_by_kind["R"]:
        if rook_square[0] == second_rank:
            rooks_on_rank.append(rook_square)
        if rook_square in enemy.pressure and rook_square in team.pressure:
            middle_points += 3
    if (
        len(rooks_on_rank) > 1
        and rooks_on_rank[1] in team.reach[rooks_on_rank[0]]
    ):
        middle_points += 15
        end_points += 22
    return middle_points, end_points


def side_scores(board, team, enemy, opening):
    mid = 0
    end = 0
    for square, piece in team.units:
        kind = piece.upper()
        mid += MIDDLE_VALUE[kind]
        end += ENDING_VALUE[kind]
    if len(team.units_by_kind["B"]) >= 2:
        mid += 30
        end += 53
    if len(team.units_by_kind["N"]) > len(enemy.units_by_kind["N"]):
        locked = 0
        for pawn_row, pawn_column in team.units_by_kind["P"]:
            square_ahead = (pawn_row + team.step, pawn_column)
            front_piece = board.at(square_ahead)
            if front_piece.upper() == "P":
                locked += 1
        mid += 6 * locked
    mid_pawns, end_pawns, passed = pawn_score(board, team, enemy)
    mid_activity, end_activity = activity(board, team, enemy, opening)
    coordinated_mid, coordinated_end = coordination(board, team, enemy, passed)
    mid += coordinated_mid
    end += coordinated_end
    mid += (
        mid_pawns
        + mid_activity
        + king_pressure(board, team, enemy)
        - color_weakness(team, enemy)
    )
    end += (
        end_pawns
        + end_activity
        + endgame_activity(board, team.side, team.units, enemy.units, passed)
    )
    if (
        len(team.units_by_kind["R"])
        and len(enemy.units_by_kind["B"]) + len(enemy.units_by_kind["N"]) >= 2
    ):
        if len(team.units_by_kind["P"]) > len(enemy.units_by_kind["P"]):
            end += 16
    return mid, end


def evaluate(board):
    white = Survey(board, "w")
    black = Survey(board, "b")
    phase = phase_weight(white, black)
    opening = phase >= 20 and board.number < 11
    white_mid, white_end = side_scores(board, white, black, opening)
    black_mid, black_end = side_scores(board, black, white, opening)
    middlegame_difference = white_mid - black_mid
    endgame_difference = white_end - black_end
    middlegame_weight = phase
    endgame_weight = 24 - phase
    weighted_middlegame = middlegame_difference * middlegame_weight
    weighted_endgame = endgame_difference * endgame_weight
    advantage = (weighted_middlegame + weighted_endgame) // 24
    if board.turn == "w":
        score = advantage
    else:
        score = -advantage
    if board.in_check():
        return score - 12
    return score + 13
