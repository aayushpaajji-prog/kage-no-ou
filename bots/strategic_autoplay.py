
from board import other, uci
from mate_search import MateSearch
from bots.common import (
    Decision,
    MATE,
    Search,
    SearchStopped,
    castle_move,
    direct_mate,
    draw_option,
)
from bots.hard_evaluation import evaluate
from bots.hard_tactics import exchange_value

CENTRE = ((3, 3), (3, 4), (4, 3), (4, 4))


def plan(board, move):
    side = board.turn
    piece = board.at(move.start).upper()
    home = 7 if side == "w" else 0
    opening = board.number <= 10
    if castle_move(board, move):
        return 32, "Castle to secure the king and bring the rook into play."
    if move.promotion:
        return 22, "Promote the pawn to increase fighting material."
    if opening and piece in "NB" and move.start[0] == home:
        return 23, "Develop a minor piece from the back rank."
    if opening and piece == "P" and move.end in CENTRE:
        return 22, "Occupy the centre with a pawn."
    if opening and piece == "Q":
        return -18, "Check the queen's safety before bringing it out early."
    if board.captured(move) != ".":
        return (
            10,
            "Keep a favourable exchange when the opponent can recapture.",
        )
    if piece == "R":
        for square, unit in board.pieces():
            if unit.upper() == "P" and square[1] == move.end[1]:
                break
        else:
            return 18, "Bring the rook onto an open file."
    if board.number > 18 and piece == "K":
        return 6, "Bring the king closer when the position allows."
    return (
        0,
        "Improve the position while checking the opponent's strongest reply.",
    )


def basic_mate_plan(board, side):
    
    pieces = []
    for square, piece in board.pieces(side):
        if piece.upper() != "K":
            pieces.append((square, piece.upper()))
    if len(pieces) != 1 or pieces[0][1] not in ("R", "Q"):
        return 0, ""
    enemy = other(side)
    for square, piece in board.pieces(enemy):
        if piece.upper() != "K":
            return 0, ""
    attacking_square, piece = pieces[0]
    major_row, major_column = attacking_square
    enemy_row, enemy_column = board.kings[enemy]
    king_row, king_column = board.kings[side]
    if major_row < enemy_row:
        ranks = 7 - major_row
    elif major_row > enemy_row:
        ranks = major_row
    else:
        ranks = 7
    if major_column < enemy_column:
        files = 7 - major_column
    elif major_column > enemy_column:
        files = major_column
    else:
        files = 7
    room_to_escape = ranks * files
    row_gap = abs(enemy_row - king_row)
    column_gap = abs(enemy_column - king_column)
    king_gap = max(row_gap, column_gap)
    # Keep the major piece safe, shrink the box, and bring up the king.
    points = (
        200 - 9 * room_to_escape - 36 * king_gap - 6 * (row_gap + column_gap)
    )
    rook_vulnerable = queen_or_rook_can_be_taken(board, side, attacking_square)
    if rook_vulnerable:
        points -= 480
    return (
        points,
        "Use the rook or queen to restrict the king, then bring your king closer.",
    )


def queen_or_rook_can_be_taken(board, side, square):
    enemy_king = board.kings[other(side)]
    row_gap = abs(square[0] - enemy_king[0])
    column_gap = abs(square[1] - enemy_king[1])
    next_to_king = max(row_gap, column_gap) == 1
    return next_to_king and not board.attacked(square, side)


def lexicographic(choice):
    return -choice[0], uci(choice[1])


def rank_moves(board, moves, search):
    ranked = []
    for move in moves:
        search.visit()
        bonus, explanation = plan(board, move)
        saved = board.push(move)
        try:
            positional_score = -evaluate(board)
            endgame_bonus, endgame_note = basic_mate_plan(
                board, other(board.turn)
            )
            score = positional_score + bonus + endgame_bonus
            if endgame_note:
                explanation = endgame_note
            repetitions = search.repetitions[board.repetition_key()]
            if repetitions >= 2 and positional_score > 120:
                score -= 340
            elif repetitions > 0 and positional_score > 120:
                score -= 95
            if not board.has_legal_move():
                if board.in_check():
                    score = MATE - 1
                else:
                    score = 0
        finally:
            board.pop(saved)
        ranked.append((score, move, explanation))
    return sorted(ranked, key=lexicographic)


def value_after_reply(board, move, standing_score, explanation, search):
    state = board.push(move)
    try:
        danger = 0
        for reply in board.legal_moves():
            search.visit()
            capture = board.captured(reply)
            if capture != "." or reply.promotion:
                # Limit recaptures to this single square. This is not a game-tree search.
                danger = max(danger, exchange_value(board, reply, search, 3))
            reply_state = board.push(reply)
            try:
                if board.in_check() and not board.has_legal_move():
                    return (
                        -MATE + 2,
                        "Avoid an immediate checkmate if an alternative exists.",
                    )
            finally:
                board.pop(reply_state)
        if danger >= 90:
            explanation += " Discounts material the opponent can take."
        return standing_score - danger, explanation
    finally:
        board.pop(state)


def finish_boxed_king(board, search, seconds):
    
    enemy = other(board.turn)
    enemy_king = board.kings[enemy]
    if 0 not in enemy_king and 7 not in enemy_king:
        return None
    points, ending = basic_mate_plan(board, board.turn)
    if not ending:
        return None
    proof_seconds = min(0.18, seconds * 0.5)
    proof = MateSearch(board.turn, proof_seconds, 9500, search.cancel)
    for player_moves in (2, 3):
        try:
            forced, line = proof.solve(board, 2 * player_moves - 1)
        except TimeoutError:
            return None
        if forced and line:
            return Decision(
                line[0],
                MATE - len(line),
                "Finish the boxed-in king with a short mating pattern.",
                search.nodes + proof.count,
                1,
                line,
            )
    return None


def choose(
    board, seconds=0.8, cancel=None, repetitions=None, seed=None, depth=1
):
    board = board.copy()
    search = Search(seconds, cancel, repetitions)
    moves = board.legal_moves()
    key = board.repetition_key()
    terminal = search.terminal(board, moves, 0, search.repetitions[key])
    if terminal is not None:
        return Decision(None, terminal, "The position has ended.", 0, 0, ())
    fallback = moves[0]
    best_move = fallback
    best_score = evaluate(board)
    best_note = "A legal fallback while the clock is low."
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
        finishing_move = finish_boxed_king(board, search, seconds)
        if finishing_move is not None:
            return finishing_move
        ranked = rank_moves(board, moves, search)
        best_score, best_move, best_note = ranked[0]
        checked = False
        
        for index, (score, move, explanation) in enumerate(ranked):
            if index >= 8 and best_score > -MATE // 2:
                break
            examined_score, note = value_after_reply(
                board, move, score, explanation, search
            )
            if not checked or examined_score > best_score:
                best_score = examined_score
                best_move = move
                best_note = note
                checked = True
    except SearchStopped:
        pass
    if not cancel or not cancel.is_set():
        can_draw, intended_move = draw_option(board, search, moves, best_score)
        if can_draw:
            return Decision(
                intended_move,
                0,
                "Claims an available draw.",
                search.nodes,
                1,
                (),
                True,
            )
    return Decision(
        best_move, best_score, best_note, search.nodes, 1, (best_move,)
    )
