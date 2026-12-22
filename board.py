from collections import namedtuple

FILES = "abcdefgh"
START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
STRAIGHT = ((1, 0), (-1, 0), (0, 1), (0, -1))
DIAGONAL = ((1, 1), (-1, -1), (1, -1), (-1, 1))
AROUND = STRAIGHT + DIAGONAL
JUMPS = (
    (2, 1),
    (2, -1),
    (-2, 1),
    (-2, -1),
    (1, 2),
    (1, -2),
    (-1, 2),
    (-1, -2),
)
RAYS = {"B": DIAGONAL, "R": STRAIGHT, "Q": AROUND}
Move = namedtuple("Move", "start end promotion", defaults=("",))
ROOK_RIGHTS = {(7, 0): "Q", (7, 7): "K", (0, 0): "q", (0, 7): "k"}
VALUE = {"P": 100, "N": 320, "B": 330, "R": 500, "Q": 900, "K": 0, ".": 0}


def other(side):
    if side == "w":
        return "b"
    return "w"


def color(piece):
    if piece == ".":
        return None
    if piece.isupper():
        return "w"
    return "b"


def symbol(kind, side):
    if side == "w":
        return kind
    return kind.lower()


def inside(row, column):
    return 0 <= row < 8 and 0 <= column < 8


def square_name(square):
    row, column = square
    return FILES[column] + str(8 - row)


def read_square(name):
    if len(name) != 2 or name[0] not in FILES or name[1] not in "12345678":
        raise ValueError("Square must be in the range a1–h8.")
    return 8 - int(name[1]), FILES.index(name[0])


def uci(move):
    return (
        square_name(move.start)
        + square_name(move.end)
        + move.promotion.lower()
    )


def read_uci(text):
    if len(text) not in (4, 5) or (
        len(text) == 5 and text[4].upper() not in "QRBN"
    ):
        raise ValueError("Use coordinate notation such as e2e4 or e7e8q.")
    origin = read_square(text[:2])
    destination = read_square(text[2:4])
    promotion = text[4:].upper()
    return Move(origin, destination, promotion)


def distance(first, second):
    return max(abs(first[0] - second[0]), abs(first[1] - second[1]))


class Board:
    def __init__(self, cells, turn, rights, ep, halfmove, number):
        self.cells = cells
        self.turn = turn
        self.rights = rights
        self.ep = ep
        self.halfmove = halfmove
        self.number = number
        self.kings = {}
        for square, piece in self.pieces():
            if piece.upper() == "K":
                self.kings[color(piece)] = square

    def copy(self):
        copied_cells = []
        for source_row in self.cells:
            copied_cells.append(source_row[:])
        return Board(
            copied_cells,
            self.turn,
            self.rights,
            self.ep,
            self.halfmove,
            self.number,
        )

    @classmethod
    def initial(cls):
        return cls.from_fen(START)

    @classmethod
    def from_fen(cls, text):
        fields = text.split()
        if len(fields) != 6:
            raise ValueError("FEN requires six fields.")
        placement, turn, rights, target, half, number = fields
        if turn not in ("w", "b"):
            raise ValueError("Active color must be w or b.")
        if rights == "-":
            rights = ""
        used_castling_letters = set()
        for letter in rights:
            if letter not in "KQkq" or letter in used_castling_letters:
                raise ValueError("Invalid castling rights.")
            used_castling_letters.add(letter)
        sorted_rights = ""
        for letter in "KQkq":
            if letter in used_castling_letters:
                sorted_rights += letter
        rights = sorted_rights
        if (
            not half.isascii()
            or not half.isdecimal()
            or not number.isascii()
            or not number.isdecimal()
        ):
            raise ValueError("FEN move counters must be integers.")
        half, number = int(half), int(number)
        if number < 1:
            raise ValueError("Full move number must be at least one.")
        cells = []
        for rank in placement.split("/"):
            row = []
            previous_digit = False
            for item in rank:
                if item in "12345678" and not previous_digit:
                    row.extend(["."] * int(item))
                elif item in "PNBRQKpnbrqk":
                    row.append(item)
                else:
                    raise ValueError("Invalid piece placement.")
                previous_digit = item in "12345678"
            if len(row) != 8:
                raise ValueError("Every rank must have eight squares.")
            cells.append(row)
        if len(cells) != 8:
            raise ValueError("FEN must describe eight ranks.")
        en_passant_square = None
        if target != "-":
            en_passant_square = read_square(target)
        board = cls(
            cells,
            turn,
            rights,
            en_passant_square,
            half,
            number,
        )
        board.validate()
        return board

    def validate(self):
        for side in ("w", "b"):
            pieces = list(self.pieces(side))
            kinds = []
            for candidate_square, candidate_piece in pieces:
                kinds.append(candidate_piece.upper())
            if (
                kinds.count("K") != 1
                or kinds.count("P") > 8
                or len(pieces) > 16
            ):
                raise ValueError(
                    "Each side needs one king and plausible piece counts."
                )
            extra = 0
            for kind, original in (("Q", 1), ("R", 2), ("B", 2), ("N", 2)):
                extra += max(0, kinds.count(kind) - original)
            if extra + kinds.count("P") > 8:
                raise ValueError("Extra promoted pieces exceed missing pawns.")
            for square, piece in pieces:
                rank = square[0]
                if piece.upper() == "P" and rank in (0, 7):
                    raise ValueError(
                        "Pawns cannot remain on the first or eighth rank."
                    )
        if self.in_check(other(self.turn)):
            raise ValueError("The side that just moved cannot be in check.")
        for square, right in ROOK_RIGHTS.items():
            if right in self.rights:
                side = color(right)
                if self.at(square) != symbol("R", side) or self.at(
                    (square[0], 4)
                ) != symbol("K", side):
                    raise ValueError(
                        "Castling rights require the original king and rook squares."
                    )
        if self.ep is not None:
            row, column = self.ep
            if self.turn == "w":
                direction = -1
                expected_target_row = 2
            else:
                direction = 1
                expected_target_row = 5
            if row != expected_target_row or self.halfmove != 0:
                raise ValueError(
                    "En passant target disagrees with the move counters or active color."
                )
            if (
                self.at(self.ep) != "."
                or self.at((row + direction, column)) != "."
            ):
                raise ValueError(
                    "En passant target and pawn origin must be empty."
                )
            if self.at((row - direction, column)) != symbol(
                "P", other(self.turn)
            ):
                raise ValueError(
                    "En passant target requires a pawn that just advanced two squares."
                )

    def placement(self):
        ranks = []
        for row in self.cells:
            rank = ""
            empty = 0
            for piece in row:
                if piece == ".":
                    empty += 1
                else:
                    if empty:
                        rank += str(empty)
                    empty = 0
                    rank += piece
            if empty:
                rank += str(empty)
            ranks.append(rank)
        return "/".join(ranks)

    def fen(self):
        if self.ep is None:
            ep = "-"
        else:
            ep = square_name(self.ep)
        return f"{self.placement()} {self.turn} {self.rights or '-'} {ep} {self.halfmove} {self.number}"

    def at(self, square):
        row, column = square
        return self.cells[row][column]

    def put(self, square, piece):
        row, column = square
        self.cells[row][column] = piece

    def pieces(self, side=None):
        for row in range(8):
            for column in range(8):
                piece = self.cells[row][column]
                if piece != "." and (side is None or color(piece) == side):
                    yield (row, column), piece

    def attack_map(self, start, piece):
        row, column = start
        kind = piece.upper()
        if kind == "P":
            if color(piece) == "w":
                direction = -1
            else:
                direction = 1
            for shift in (-1, 1):
                if inside(row + direction, column + shift):
                    yield row + direction, column + shift
            return
        if kind in ("N", "K"):
            if kind == "N":
                steps = JUMPS
            else:
                steps = AROUND
            for row_step, column_step in steps:
                if inside(row + row_step, column + column_step):
                    yield row + row_step, column + column_step
            return
        for row_step, column_step in RAYS[kind]:
            next_row, next_column = row + row_step, column + column_step
            while inside(next_row, next_column):
                yield next_row, next_column
                if self.cells[next_row][next_column] != ".":
                    break
                next_row += row_step
                next_column += column_step

    def attackers(self, square, side):
        row, column = square
        cells = self.cells
        if side == "w":
            pawn_row = row + 1
        else:
            pawn_row = row - 1
        pawn = symbol("P", side)
        for pawn_column in (column - 1, column + 1):
            if (
                inside(pawn_row, pawn_column)
                and cells[pawn_row][pawn_column] == pawn
            ):
                yield pawn_row, pawn_column
        knight = symbol("N", side)
        for row_step, column_step in JUMPS:
            if (
                inside(row + row_step, column + column_step)
                and cells[row + row_step][column + column_step] == knight
            ):
                yield row + row_step, column + column_step
        king = symbol("K", side)
        queen = symbol("Q", side)
        for row_step, column_step in AROUND:
            next_row, next_column = row + row_step, column + column_step
            if row_step and column_step:
                slider_type = "B"
            else:
                slider_type = "R"
            slider = symbol(slider_type, side)
            if (
                inside(next_row, next_column)
                and cells[next_row][next_column] == king
            ):
                yield next_row, next_column
            while inside(next_row, next_column):
                found = cells[next_row][next_column]
                if found != ".":
                    if found == queen or found == slider:
                        yield next_row, next_column
                    break
                next_row += row_step
                next_column += column_step

    def attacked(self, square, side):
        return next(self.attackers(square, side), None) is not None

    def in_check(self, side=None):
        side = side or self.turn
        return self.attacked(self.kings[side], other(side))

    def pawn_moves(self, start):
        row, column = start
        if self.turn == "w":
            forward = -1
        else:
            forward = 1
        next_row = row + forward
        if self.cells[next_row][column] == ".":
            yield from promotions(start, (next_row, column))
            if self.turn == "w":
                home = 6
            else:
                home = 1
            if row == home and self.cells[row + 2 * forward][column] == ".":
                yield Move(start, (row + 2 * forward, column))
        for next_column in (column - 1, column + 1):
            if 0 <= next_column < 8:
                end = next_row, next_column
                target = self.at(end)
                if (
                    color(target) == other(self.turn) and target.upper() != "K"
                ) or end == self.ep:
                    yield from promotions(start, end)

    def castles(self, start):
        if self.turn == "w":
            row = 7
        else:
            row = 0
        if start != (row, 4) or self.in_check():
            return
        for rook_column, empty, step in ((7, (5, 6), 1), (0, (1, 2, 3), -1)):
            if ROOK_RIGHTS[(row, rook_column)] not in self.rights:
                continue
            if self.cells[row][rook_column] != symbol("R", self.turn):
                continue
            path_is_clear = True
            for column in empty:
                if self.cells[row][column] != ".":
                    path_is_clear = False
                    break
            if not path_is_clear:
                continue
            transit = row, 4 + step
            undo = self.push(Move(start, transit))
            safe = not self.in_check(other(self.turn))
            self.pop(undo)
            if safe:
                yield Move(start, (row, 4 + 2 * step))

    def pseudo_moves(self, only=None):
        candidates = self.pieces(self.turn)
        if only is not None:
            piece = self.at(only)
            if color(piece) != self.turn:
                return
            candidates = [(only, piece)]
        for start, piece in candidates:
            if piece.upper() == "P":
                yield from self.pawn_moves(start)
                continue
            for end in self.attack_map(start, piece):
                target = self.at(end)
                if color(target) != self.turn and target.upper() != "K":
                    yield Move(start, end)
            if piece.upper() == "K" and self.rights:
                yield from self.castles(start)

    def has_legal_move(self):
        side = self.turn
        for move in self.pseudo_moves():
            state = self.push(move)
            safe = not self.in_check(side)
            self.pop(state)
            if safe:
                return True
        return False

    def legal_moves(self, only=None):
        moves = []
        side = self.turn
        for move in self.pseudo_moves(only):
            undo = self.push(move)
            safe = not self.in_check(side)
            self.pop(undo)
            if safe:
                moves.append(move)
        return moves

    def capture_square(self, move):
        if (
            self.at(move.start).upper() == "P"
            and move.end == self.ep
            and self.at(move.end) == "."
        ):
            return move.start[0], move.end[1]
        return move.end

    def captured(self, move):
        return self.at(self.capture_square(move))

    def push(self, move):
        # Search calls push only with a generated move. User input goes through Game.play.
        piece = self.at(move.start)
        kind = piece.upper()
        captured_square = self.capture_square(move)
        captured = self.at(captured_square)
        changes = [(move.start, piece), (move.end, self.at(move.end))]
        state = (
            changes,
            self.turn,
            self.rights,
            self.ep,
            self.halfmove,
            self.number,
        )
        self.put(move.start, ".")
        if captured_square != move.end:
            changes.append((captured_square, captured))
            self.put(captured_square, ".")
        arriving_piece = piece
        if move.promotion:
            arriving_piece = symbol(move.promotion, self.turn)
        self.put(move.end, arriving_piece)
        lost_rights = ""
        if kind == "K":
            self.kings[self.turn] = move.end
            lost_rights = symbol("KQ", self.turn)
            row, column = move.end
            if abs(column - move.start[1]) == 2:
                if column == 6:
                    rook_start = (row, 7)
                    rook_end = (row, 5)
                else:
                    rook_start = (row, 0)
                    rook_end = (row, 3)
                changes.extend(
                    [
                        (rook_start, self.at(rook_start)),
                        (rook_end, self.at(rook_end)),
                    ]
                )
                self.put(rook_end, self.at(rook_start))
                self.put(rook_start, ".")
        if kind == "R":
            lost_rights += ROOK_RIGHTS.get(move.start, "")
        if captured.upper() == "R":
            lost_rights += ROOK_RIGHTS.get(captured_square, "")
        for right in lost_rights:
            self.rights = self.rights.replace(right, "")
        self.ep = None
        if kind == "P" and abs(move.start[0] - move.end[0]) == 2:
            self.ep = (move.start[0] + move.end[0]) // 2, move.start[1]
        if kind == "P" or captured != ".":
            self.halfmove = 0
        else:
            self.halfmove = self.halfmove + 1
        if self.turn == "b":
            self.number += 1
        self.turn = other(self.turn)
        return state

    def pop(self, state):
        (
            changes,
            self.turn,
            self.rights,
            self.ep,
            self.halfmove,
            self.number,
        ) = state
        for square, piece in changes:
            self.put(square, piece)
            if piece.upper() == "K":
                self.kings[color(piece)] = square

    def repetition_key(self):
        ep = None
        if self.ep is not None:
            row, column = self.ep
            if self.turn == "w":
                origin = row + 1
            else:
                origin = row - 1
            for pawn_column in (column - 1, column + 1):
                if 0 <= pawn_column < 8 and self.cells[origin][
                    pawn_column
                ] == symbol("P", self.turn):
                    for move in self.legal_moves((origin, pawn_column)):
                        if move.end == self.ep:
                            ep = self.ep
                            break
        return self.placement(), self.turn, self.rights, ep

    def perft(self, depth):
        if depth == 0:
            return 1
        moves = self.legal_moves()
        if depth == 1:
            return len(moves)
        nodes = 0
        for move in moves:
            undo = self.push(move)
            nodes += self.perft(depth - 1)
            self.pop(undo)
        return nodes


def promotions(start, end):
    if end[0] in (0, 7):
        for kind in "QRBN":
            yield Move(start, end, kind)
    else:
        yield Move(start, end)
