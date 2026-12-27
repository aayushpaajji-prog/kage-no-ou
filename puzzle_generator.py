

from board import Board, Move, other, read_uci, uci
from mate_challenge import MateExercise


def transformed_square(square, reverse_files, exchange_colours):
    row, column = square
    if reverse_files:
        column = 7 - column
    if exchange_colours:
        row = 7 - row
    return row, column


def transform_exercise(exercise, reverse_files, exchange_colours):
    if not reverse_files and not exchange_colours:
        return exercise
    board = Board.from_fen(exercise.fen)
    if reverse_files and board.rights:
        # Reflecting files would displace the king from the castling file.
        reverse_files = False
    cells = []
    for _ in range(8):
        cells.append(["."] * 8)
    for row, rank in enumerate(board.cells):
        for column, piece in enumerate(rank):
            target_row, target_column = transformed_square(
                (row, column), reverse_files, exchange_colours
            )
            if exchange_colours:
                cells[target_row][target_column] = piece.swapcase()
            else:
                cells[target_row][target_column] = piece
    ep = board.ep
    if ep is not None:
        ep = transformed_square(ep, reverse_files, exchange_colours)
    if exchange_colours:
        turn = other(board.turn)
    else:
        turn = board.turn
    if exchange_colours:
        rights = board.rights.swapcase()
    else:
        rights = board.rights
    ordered_rights = ""
    for right in "KQkq":
        if right in rights:
            ordered_rights += right
    position = Board(
        cells,
        turn,
        ordered_rights,
        ep,
        board.halfmove,
        board.number,
    )
    witness = []
    for token in exercise.witness:
        original_move = read_uci(token)
        new_origin = transformed_square(
            original_move.start, reverse_files, exchange_colours
        )
        new_destination = transformed_square(
            original_move.end, reverse_files, exchange_colours
        )
        transformed_move = Move(
            new_origin, new_destination, original_move.promotion
        )
        witness.append(uci(transformed_move))
    return MateExercise(
        position.fen(),
        exercise.turns,
        exercise.category,
        exercise.label,
        exercise.source,
        witness,
    )


def generate(puzzles, previous, rng):
    if not puzzles:
        raise ValueError("No verified practice positions were loaded.")
    for attempt in range(12):
        sample = rng.choice(puzzles)
        reverse_files = rng.choice((False, True))
        exchange_colours = rng.choice((False, True))
        exercise = transform_exercise(sample, reverse_files, exchange_colours)
        if exercise.id != previous:
            return exercise
    for sample in puzzles:
        if sample.id != previous:
            return sample
    return puzzles[0]
