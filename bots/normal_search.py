from board import VALUE
from bots.common import (
    Decision,
    MATE,
    Search,
    SearchStopped,
    castle_move,
    shortest_attacker,
    draw_option,
    direct_mate,
)
from bots.normal_evaluation import evaluate


def move_priority(board, move):
    captured = VALUE[board.captured(move).upper()]
    actor = VALUE[board.at(move.start).upper()]
    score = 0
    if captured:
        score += 16 * captured - actor
        guard = shortest_attacker(
            board, move.end, "b" if board.turn == "w" else "w"
        )
        if guard is not None:
            score -= max(0, actor - captured)
    if move.promotion:
        score += VALUE[move.promotion] * 7
    if castle_move(board, move):
        score += 25
    if not captured and not move.promotion and board.number <= 12:
        piece = board.at(move.start).upper()
        row, column = move.end
        home = 7 if board.turn == "w" else 0
        if piece in "NB" and move.start[0] == home:
            score += 12
        if piece in "PNB":
            score += (14 - abs(7 - 2 * row) - abs(7 - 2 * column)) // 2
    return score


def ranked(board, moves, first=None):
    ordering = []
    for move in moves:
        score = move_priority(board, move)
        if move == first:
            score += 30000
        ordering.append((score, move))
    ordering.sort(reverse=True)
    ranked_moves = []
    for item_score, item_move in ordering:
        ranked_moves.append(item_move)
    return ranked_moves


def evaluate_leaf(board, search, moves, ply, alpha, beta):
    stand = evaluate(board)
    checked = board.in_check()
    if not checked:
        if board.turn == "w" and stand >= beta:
            return stand, ()
        if board.turn == "b" and stand <= alpha:
            return stand, ()
    best = stand
    if checked:
        if board.turn == "w":
            best = -MATE
        else:
            best = MATE
    path = ()
    for move in ranked(board, moves):
        if not checked and board.captured(move) == "." and not move.promotion:
            continue
        search.visit()
        change = board.push(move)
        try:
            replies = board.legal_moves()
            count = search.repetitions[board.repetition_key()] + 1
            terminal = search.terminal(board, replies, ply + 1, count)
            if terminal is None:
                score = evaluate(board)
            else:
                if board.turn == "w":
                    score = terminal
                else:
                    score = -terminal
        finally:
            board.pop(change)
        if (board.turn == "w" and score > best) or (
            board.turn == "b" and score < best
        ):
            best, path = score, (move,)
        if board.turn == "w":
            alpha = max(alpha, best)
        else:
            beta = min(beta, best)
        if alpha >= beta:
            break
    return best, path


def minimax(board, search, remaining, ply, alpha, beta, key, preferred=None):
    search.visit()
    moves = board.legal_moves()
    current_count = search.repetitions[key]
    status = search.terminal(board, moves, ply, current_count)
    white = board.turn == "w"
    if status is not None:
        return (status if white else -status), ()
    draw_available = search.can_claim(board, current_count)
    if remaining == 0:
        score, path = evaluate_leaf(board, search, moves, ply, alpha, beta)
        if draw_available and (
            (white and score < 0) or (not white and score > 0)
        ):
            return 0, ()
        return score, path
    if draw_available:
        best = 0
    elif white:
        best = -MATE
    else:
        best = MATE
    best_path = ()
    for move in ranked(board, moves, preferred):
        change = board.push(move)
        next_key = search.enter(board)
        try:
            value, tail = minimax(
                board, search, remaining - 1, ply + 1, alpha, beta, next_key
            )
            if search.can_claim(board, search.repetitions[next_key]):
                if white:
                    value = max(0, value)
                else:
                    value = min(0, value)
        finally:
            search.leave(next_key)
            board.pop(change)
        if (white and value > best) or (not white and value < best):
            best, best_path = value, (move,) + tail
        if white:
            alpha = max(alpha, best)
        else:
            beta = min(beta, best)
        if beta <= alpha:
            break
    return best, best_path


def choose(
    board, seconds=1.5, cancel=None, repetitions=None, seed=None, depth=3
):
    board = board.copy()
    search = Search(seconds, cancel, repetitions)
    key = board.repetition_key()
    search.repetitions[key] = max(1, search.repetitions[key])
    moves = board.legal_moves()
    status = search.terminal(board, moves, 0, search.repetitions[key])
    if status is not None:
        return Decision(None, status, "The position has ended.", 0, 0, ())
    favorite = ranked(board, moves)[0]
    if board.turn == "w":
        sign = 1
    else:
        sign = -1
    best = Decision(
        favorite,
        evaluate(board) * sign,
        "Initial capture and development ordering.",
        0,
        0,
        (favorite,),
    )
    try:
        mate = direct_mate(board, moves, search)
        if mate is not None:
            return Decision(
                mate,
                MATE - 1,
                "Delivers immediate checkmate.",
                search.nodes,
                1,
                (mate,),
            )
    except SearchStopped:
        return best
    for limit in range(1, depth + 1):
        try:
            value, line = minimax(
                board, search, limit, 0, -MATE, MATE, key, best.move
            )
        except SearchStopped:
            break
        claim, intended = draw_option(board, search, moves, value * sign)
        if claim:
            best = Decision(
                intended,
                0,
                "Claims a draw from a worse position.",
                search.nodes,
                limit,
                (),
                True,
            )
        elif line:
            detail = f"Minimax compared replies to depth {limit}, including captures and checks at the frontier."
            best = Decision(
                line[0], value * sign, detail, search.nodes, limit, line
            )
        else:
            best = Decision(
                None,
                0,
                "Claims a draw rather than allowing a worse line.",
                search.nodes,
                limit,
                (),
                True,
            )
        if abs(value) >= MATE - 100:
            break
    return best._replace(nodes=search.nodes)
