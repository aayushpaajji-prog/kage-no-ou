from random import Random

from board import VALUE, other
from bots.common import (
    Decision,
    MATE,
    Search,
    SearchStopped,
    castle_move,
    material,
    draw_option,
    direct_mate,
)
from bots.easy_strategy import (
    phase,
    strategy,
    opening_order,
    avoidance_of_repetition,
)
from bots.easy_tactics import danger, fork_score, inspect_reply, pin_score


def choose(
    board, seconds=1.0, cancel=None, repetitions=None, seed=None, depth=1
):
    board = board.copy()
    search = Search(seconds, cancel, repetitions)
    moves = board.legal_moves()
    key = board.repetition_key()
    current_count = max(1, search.repetitions[key])
    terminal = search.terminal(board, moves, 0, current_count)
    if terminal is not None:
        return Decision(None, terminal, "The position has ended.", 0, 0, ())
    rng = Random(seed)
    side = board.turn
    stage = phase(board)
    score_before = material(board, side) - material(board, other(side))
    scored = []
    priorities = []
    for move in moves:
        priorities.append((opening_order(board, move, stage), move))
    priorities.sort(reverse=True)
    first = priorities[0][1]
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
        for _priority, move in priorities:
            search.visit()
            piece, captured = board.at(move.start), board.captured(move)
            former_danger = danger(board, move.start, side)
            castle = castle_move(board, move)
            undo = board.push(move)
            try:
                check = board.in_check()
                replies = board.legal_moves()
                count = search.repetitions[board.repetition_key()] + 1
                status = search.terminal(board, replies, 1, count)
                if status == -MATE + 1:
                    return Decision(
                        move,
                        MATE - 1,
                        "Delivers immediate checkmate.",
                        search.nodes,
                        1,
                        (move,),
                    )
                if status == 0:
                    scored.append(
                        (-score_before, move, "The move ends in a draw.")
                    )
                    continue
                preference = strategy(
                    board, move, side, stage, piece, captured, castle
                )
                capturable = danger(board, move.end, side)
                score = (
                    preference
                    + VALUE[captured.upper()] * 0.85
                    - capturable * 0.66
                )
                score += avoidance_of_repetition(count, score_before)
                score += (
                    former_danger * 0.28
                    + fork_score(board, move.end, side)
                    + pin_score(board, move.end, side)
                )
                if board.attacked(move.end, side):
                    score += 13
                if check:
                    score += 19
                if move.promotion:
                    score += (VALUE[move.promotion] - VALUE["P"]) * 0.80
                greatest_reply = 0
                reply_mates = False
                for reply in replies:
                    mate, value = inspect_reply(board, reply, True, search)
                    greatest_reply = max(greatest_reply, value)
                    reply_mates = reply_mates or mate
                    if reply_mates:
                        break
                if reply_mates:
                    score -= MATE // 2
                    reason = "Allows immediate checkmate."
                elif greatest_reply > 200:
                    score -= greatest_reply * 0.5
                    reason = "Weighs development against an opponent capture."
                elif castle:
                    reason = "Castles to shelter the king."
                elif captured != ".":
                    reason = (
                        "Prioritizes a capture and checks for a recapture."
                    )
                elif move.promotion:
                    reason = f"Compares the four promotions and prefers {move.promotion}."
                else:
                    reason = "Favors safer squares, development and protected pieces."
                scored.append((score, move, reason))
            finally:
                board.pop(undo)
    except SearchStopped:
        pass
    if not scored:
        return Decision(
            first,
            score_before,
            "Time limit reached before a reply scan finished.",
            search.nodes,
            0,
            (first,),
        )
    scored.sort(key=score_only, reverse=True)
    near_best = []
    for competing_move in scored[:4]:
        if competing_move[0] >= scored[0][0] - 28:
            near_best.append(competing_move)
    score, move, detail = rng.choice(near_best)
    claim, intended = draw_option(
        board, search, moves, score_before + score + 100
    )
    if claim:
        return Decision(
            intended,
            0,
            "Claims a draw from a worse position.",
            search.nodes,
            1,
            (),
            True,
        )
    return Decision(
        move, int(score_before + score), detail, search.nodes, 1, (move,)
    )


def score_only(entry):
    return entry[0]
