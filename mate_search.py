from time import monotonic
from rules import dead


class MateSearch:
    def __init__(self, attacker, seconds, limit, cancel=None):
        self.attacker = attacker
        self.start = monotonic()
        self.deadline = self.start + seconds
        self.limit = limit
        self.cancel = cancel
        self.count = 0
        self.cache = {}

    def visit(self):
        self.count += 1
        if self.count > self.limit:
            raise TimeoutError
        if monotonic() > self.deadline:
            raise TimeoutError
        if self.cancel and self.cancel.is_set():
            raise TimeoutError

    def moves_first(self, board, moves):
        checks = []
        tactical = []
        quiet = []
        for move in moves:
            capture = board.captured(move) != "." or move.promotion
            state = board.push(move)
            gives_check = board.in_check()
            board.pop(state)
            if gives_check:
                checks.append(move)
            elif capture:
                tactical.append(move)
            else:
                quiet.append(move)
        return checks + tactical + quiet

    def solve(self, board, plies):
        self.visit()
        position_key = board.repetition_key()
        cache_key = (position_key, board.halfmove, plies)
        if cache_key in self.cache:
            return self.cache[cache_key]
        moves = board.legal_moves()
        if not moves:
            if board.turn != self.attacker and board.in_check():
                return True, ()
            return False, ()
        if not plies or board.halfmove >= 150 or dead(board):
            return False, ()
        if board.turn == self.attacker:
            ordered_moves = self.moves_first(board, moves)
            answer = self.attack(board, ordered_moves, plies)
        else:
            if board.halfmove >= 100:
                return False, ()
            if board.halfmove == 99:
                for move in moves:
                    moving_piece = board.at(move.start)
                    captured_piece = board.captured(move)
                    moves_pawn = moving_piece.upper() == "P"
                    captures_piece = captured_piece != "."
                    if not moves_pawn and not captures_piece:
                        return False, ()
            answer = self.defend(board, moves, plies)
        if len(self.cache) < 30000:
            self.cache[cache_key] = answer
        return answer

    def attack(self, board, moves, plies):
        for move in moves:
            state = board.push(move)
            try:
                if plies == 1:
                    found_mate = (
                        board.in_check() and not board.has_legal_move()
                    )
                    reply_line = ()
                else:
                    found_mate, reply_line = self.solve(board, plies - 1)
            finally:
                board.pop(state)
            if found_mate:
                complete_line = (move,) + reply_line
                return True, complete_line
        return False, ()

    def defend(self, board, moves, plies):
        longest = ()
        for move in moves:
            state = board.push(move)
            try:
                still_forced, reply_line = self.solve(board, plies - 1)
            finally:
                board.pop(state)
            if not still_forced:
                return False, ()
            length_with_reply = 1 + len(reply_line)
            if length_with_reply > len(longest):
                longest = (move,) + reply_line
        return True, longest
