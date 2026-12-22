from board import uci
from bots import strategic_autoplay
from bots.common import Decision
from mate_search import MateSearch
from time import monotonic


def search_budget(requested, time_left):
   
    if time_left is None:
        return requested
    delivery_margin = 0.09
    minimum_search = 0.01
    usable_time = time_left - delivery_margin
    search_time = min(requested, usable_time)
    return max(minimum_search, search_time)


def mate_move(board, turns, seconds, cancel):
    
    if turns < 1:
        return None
    proof = MateSearch(board.turn, seconds, 190000, cancel)
    for turns_needed in range(1, turns + 1):
        
        plies_to_search = 2 * turns_needed - 1
        proven, line = proof.solve(board, plies_to_search)
        if proven and line:
            first_move = line[0]
            solution_length = len(line)
            score = 100000 - solution_length
            explanation = f"Forced mate in {turns_needed}"
            return Decision(
                first_move,
                score,
                explanation,
                proof.count,
                solution_length,
                line,
            )
    return None


class AutoplayPosition:
    

    def __init__(self, game, goal):
        self.board = game.board.copy()
        self.counts = game.counts.copy()
        self.ply = len(game.moves)
        self.current = game.positions[-1]
        self.side = self.board.turn
        self.match_id = game.id
        self.goal = goal is not None
        self.turns = None
        if goal:
            self.turns = goal.remaining_moves()
        self.seconds = game.clock.time_left(self.side)
        if goal and goal.timed:
            self.seconds = goal.remaining_time()

    def matches(self, game):
        if self.match_id != game.id or game.over:
            return False
        if self.ply != len(game.moves):
            return False
        if self.current != game.positions[-1]:
            return False
        return self.side == game.board.turn

    def choose(self, cancel, now=monotonic):
        if cancel.is_set():
            return None
        start = now()
        maximum_seconds = 0.65
        if self.goal:
            maximum_seconds = 1.7
        allowance = search_budget(maximum_seconds, self.seconds)
        if self.goal:
            if self.turns is not None:
                maximum = self.turns
            else:
                maximum = 3
            proof_time = min(1.15, allowance * 0.8)
            try:
                proof = mate_move(self.board, maximum, proof_time, cancel)
            except TimeoutError:
                proof = None
            if proof:
                return proof
        if cancel.is_set():
            return None
        spent_in_proof = now() - start
        time_for_engine = allowance - spent_in_proof
        fallback_time = max(0.01, time_for_engine)
        decision = strategic_autoplay.choose(
            self.board,
            fallback_time,
            cancel,
            self.counts,
            seed=self.ply,
            depth=1,
        )
        if not self.goal or not decision.claim or cancel.is_set():
            return decision
       
        legal_moves = self.board.legal_moves()
        if decision.move in legal_moves:
            return decision._replace(claim=False)
        legal_moves.sort(key=uci)
        if legal_moves:
            fallback_move = legal_moves[0]
            return decision._replace(
                move=fallback_move,
                claim=False,
                line=(fallback_move,),
            )
        return None
