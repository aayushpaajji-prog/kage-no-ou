from board import VALUE
from bots.common import (
    Decision,
    MATE,
    Search,
    SearchStopped,
    castle_move,
    draw_option,
    direct_mate,
)
from bots.hard_evaluation import evaluate
from bots.hard_tactics import exchange_value, tactical_features, root_features

MATE_LIMIT = MATE - 500


class DeepSearch(Search):
    def __init__(self, seconds, cancel, repetitions):
        super().__init__(seconds, cancel, repetitions)
        self.table = {}
        self.evaluations = {}
        self.killers = {}
        self.history = {}

    def cached_score(self, board, position):
        key = position, board.number < 11
        if key not in self.evaluations:
            if len(self.evaluations) >= 24000:
                self.evaluations.clear()
            self.evaluations[key] = evaluate(board)
        return self.evaluations[key]

    def table_key(self, board, position):
        return (
            position,
            board.halfmove,
            frozenset(self.repetitions.items()),
            board.number < 11,
        )

    def remember(self, key, depth, score, path, bound, ply):
        entry = self.table.get(key)
        if entry and entry[0] > depth:
            return
        if len(self.table) >= 14000:
            self.table.clear()
        if score >= MATE_LIMIT:
            score += ply
        elif score <= -MATE_LIMIT:
            score -= ply
        self.table[key] = depth, score, path, bound

    def lookup(self, key, depth, alpha, beta, ply):
        entry = self.table.get(key)
        if not entry:
            return None, None, ()
        stored_depth, score, path, bound = entry
        if path:
            preferred = path[0]
        else:
            preferred = None
        if stored_depth < depth:
            return preferred, None, ()
        if score >= MATE_LIMIT:
            score -= ply
        elif score <= -MATE_LIMIT:
            score += ply
        if (
            bound == "exact"
            or (bound == "lower" and score >= beta)
            or (bound == "upper" and score <= alpha)
        ):
            return preferred, score, path
        return preferred, None, ()

    def ordering(self, board, moves, ply, preferred=None):
        weights = []
        for move in moves:
            tactical = board.captured(move) != "." or bool(move.promotion)
            if move == preferred:
                weight = 400000
            elif tactical:
                gain = VALUE[board.captured(move).upper()]
                if move.promotion:
                    gain += VALUE[move.promotion] - 100
                weight = 15000 + 9 * gain - VALUE[board.at(move.start).upper()]
                if gain and board.attacked(
                    move.end, "b" if board.turn == "w" else "w"
                ):
                    weight += 4 * exchange_value(board, move, self, 5)
            elif move in self.killers.get(ply, ()):
                weight = 8000
            else:
                weight = self.history.get((board.turn, move), 0)
                if castle_move(board, move):
                    weight += 25
                weight += (
                    9 - abs(7 - 2 * move.end[0]) - abs(7 - 2 * move.end[1])
                )
            weights.append((weight, move))
        weights.sort(reverse=True)
        ordered_moves = []
        for item_weight, item_move in weights:
            ordered_moves.append(item_move)
        return ordered_moves

    def cutoff(self, board, move, depth, ply):
        if board.captured(move) != "." or move.promotion:
            return
        killers = self.killers.setdefault(ply, [])
        if move not in killers:
            killers.insert(0, move)
            del killers[2:]
        key = board.turn, move
        self.history[key] = min(
            6900, self.history.get(key, 0) + depth * depth * 10
        )


def quiescence(board, search, alpha, beta, ply, key, remaining, moves=None):
    search.visit()
    if moves is None:
        moves = board.legal_moves()
    count = search.repetitions[key]
    status = search.terminal(board, moves, ply, count)
    if status is not None:
        return status, ()
    check = board.in_check()
    static = search.cached_score(board, key)
    available = search.can_claim(board, count)
    if remaining <= -2:
        return (max(0, static) if available else static), ()
    if check:
        if available:
            best = 0
        else:
            best = -MATE
        candidates = moves
    else:
        if available:
            best = max(0, static)
        else:
            best = static
        if remaining <= 0:
            return best, ()
        candidates = []
        for item_move in moves:
            if board.captured(item_move) != "." or item_move.promotion:
                candidates.append(item_move)
    if best >= beta:
        return best, ()
    alpha = max(alpha, best)
    best_path = ()
    for move in search.ordering(board, candidates, ply):
        undo = board.push(move)
        child_key = search.enter(board)
        try:
            # Delta pruning only at the horizon, with a wide margin and no checks.
            material_gain = VALUE[undo[0][1][1].upper()]
            if len(undo[0]) == 3 and not move.promotion:
                material_gain = max(
                    material_gain, VALUE[undo[0][2][1].upper()]
                )
            low_gain = (
                not move.promotion and static + material_gain + 450 < alpha
            )
            if (
                remaining == 1
                and not check
                and low_gain
                and not board.in_check()
            ):
                continue
            value, tail = quiescence(
                board, search, -beta, -alpha, ply + 1, child_key, remaining - 1
            )
            value = -value
        finally:
            search.leave(child_key)
            board.pop(undo)
        if value > best:
            best, best_path = value, (move,) + tail
        alpha = max(alpha, best)
        if alpha >= beta:
            break
    return best, best_path


def negamax(
    board, search, depth, alpha, beta, ply, key, extension_left, hint=None
):
    search.visit()
    moves = board.legal_moves()
    status = search.terminal(board, moves, ply, search.repetitions[key])
    if status is not None:
        return status, ()
    if depth <= 0:
        return quiescence(board, search, alpha, beta, ply, key, 4, moves)
    if extension_left and board.in_check() and len(moves) <= 3:
        depth += 1
        extension_left -= 1
    lookup = search.table_key(board, key), extension_left
    preferred, value, path = search.lookup(lookup, depth, alpha, beta, ply)
    if value is not None:
        return value, path
    original_alpha = alpha
    if search.can_claim(board, search.repetitions[key]):
        best = 0
    else:
        best = -MATE
    best_path = ()
    for move in search.ordering(board, moves, ply, hint or preferred):
        undo = board.push(move)
        child_key = search.enter(board)
        try:
            child_value, tail = negamax(
                board,
                search,
                depth - 1,
                -beta,
                -alpha,
                ply + 1,
                child_key,
                extension_left,
            )
            score = -child_value
        finally:
            search.leave(child_key)
            board.pop(undo)
        if score > best:
            best, best_path = score, (move,) + tail
        alpha = max(alpha, best)
        if alpha >= beta:
            search.cutoff(board, move, depth, ply)
            break
    bound = "exact"
    if best >= beta:
        bound = "lower"
    elif best <= original_alpha:
        bound = "upper"
    search.remember(lookup, depth, best, best_path, bound, ply)
    return best, best_path


def choose(
    board, seconds=2.0, cancel=None, repetitions=None, seed=None, depth=18
):
    board = board.copy()
    search = DeepSearch(seconds, cancel, repetitions)
    key = board.repetition_key()
    search.repetitions[key] = max(1, search.repetitions[key])
    moves = board.legal_moves()
    ended = search.terminal(board, moves, 0, search.repetitions[key])
    if ended is not None:
        return Decision(None, ended, "The position has ended.", 0, 0, ())
    fallback = moves[0]
    best = Decision(
        fallback,
        evaluate(board),
        "A legal fallback from the root position.",
        0,
        0,
        (fallback,),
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
        ordered = search.ordering(board, moves, 0)
        fallback = ordered[0]
        best = best._replace(move=fallback, line=(fallback,))
        leading_score = -MATE
        for candidate in ordered:
            score, terminal = root_features(board, candidate, search)
            if score > leading_score:
                leading_score = score
                best = Decision(
                    candidate,
                    score,
                    "Compared immediate exchanges and positional safety.",
                    search.nodes,
                    0,
                    (candidate,),
                )
        for iteration in range(1, depth + 1):
            if iteration >= 3:
                radius = 55
            else:
                radius = MATE
            low, high = max(-MATE, best.score - radius), min(
                MATE, best.score + radius
            )
            score, line = negamax(
                board, search, iteration, low, high, 0, key, 1, best.move
            )
            if score <= low or score >= high:
                score, line = negamax(
                    board, search, iteration, -MATE, MATE, 0, key, 1, best.move
                )
            claim, intended = draw_option(board, search, moves, score)
            if claim:
                best = Decision(
                    intended,
                    0,
                    "Claims an available draw from a worse position.",
                    search.nodes,
                    iteration,
                    (),
                    True,
                )
            elif line:
                labels = tactical_features(board, line[0])
                explanation = f"Completed depth {iteration} with a tactical continuation search."
                if labels:
                    explanation += (
                        " First move creates " + ", ".join(labels) + "."
                    )
                best = Decision(
                    line[0], score, explanation, search.nodes, iteration, line
                )
            else:
                best = Decision(
                    None,
                    0,
                    "Claims an available draw from a worse position.",
                    search.nodes,
                    iteration,
                    (),
                    True,
                )
            if abs(score) >= MATE_LIMIT:
                break
    except SearchStopped:
        pass
    return best._replace(nodes=search.nodes)
