from board import RAYS, VALUE, color, inside, other
from bots.common import shortest_attacker


def danger(board, square, side):
    piece = board.at(square).upper()
    if piece == "K":
        return 0
    attacker = shortest_attacker(board, square, other(side))
    if attacker is None:
        return 0
    if not board.attacked(square, side):
        return VALUE[piece]
    return max(0, VALUE[piece] - attacker)


def fork_score(board, origin, side):
    victims = []
    for square in board.attack_map(origin, board.at(origin)):
        target = board.at(square)
        if color(target) == other(side) and target.upper() != "P":
            victims.append(
                1100 if target.upper() == "K" else VALUE[target.upper()]
            )
    if len(victims) >= 2:
        victims.sort(reverse=True)
        return victims[1] // 10
    return 0


def pin_score(board, origin, side):
    piece = board.at(origin).upper()
    points = 0
    for row_step, column_step in RAYS.get(piece, ()):
        row, column = origin[0] + row_step, origin[1] + column_step
        screen = None
        while inside(row, column):
            target = board.at((row, column))
            if target != ".":
                if color(target) == side:
                    break
                if screen is not None:
                    if target.upper() == "K":
                        points += max(6, VALUE[screen] // 15)
                    elif VALUE[target.upper()] > VALUE[screen] + 200:
                        points += 8
                    break
                screen = target.upper()
            row += row_step
            column += column_step
    return points


def inspect_reply(board, reply, could_mate, search):
    search.visit()
    captured = board.captured(reply)
    value = VALUE[captured.upper()]
    if reply.promotion:
        value += VALUE[reply.promotion] - VALUE["P"]
    state = board.push(reply)
    try:
        if could_mate:
            check = board.in_check()
        else:
            check = False
        mate = check and not board.legal_moves()
        if value:
            moving_side = other(board.turn)
            value -= danger(board, reply.end, moving_side) // 2
        return mate, value
    finally:
        board.pop(state)
