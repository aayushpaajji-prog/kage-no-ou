from board import square_name

RESULTS = ("1-0", "0-1", "1/2-1/2", "*")


def san(board, move, legal=None):
    piece = board.at(move.start)
    piece_type = piece.upper()
    captured_piece = board.captured(move)
    is_capture = captured_piece != "."
    origin_file = move.start[1]
    destination_file = move.end[1]
    origin_name = square_name(move.start)
    destination_name = square_name(move.end)
    file_distance = abs(origin_file - destination_file)
    is_castle = piece_type == "K" and file_distance == 2
    if is_castle:
        if move.end[1] == 6:
            text = "O-O"
        else:
            text = "O-O-O"
    else:
        text = ""
        if piece_type == "P":
            if is_capture:
                text = origin_name[0]
        else:
            text = piece_type
            if legal is None:
                moves = board.legal_moves()
            else:
                moves = legal
            
            needs_origin_name = False
            same_file = False
            same_rank = False
            for competing_move in moves:
                if competing_move.end != move.end:
                    continue
                competing_origin = competing_move.start
                if competing_origin == move.start:
                    continue
                competing_piece = board.at(competing_origin)
                if competing_piece.upper() != piece_type:
                    continue
                needs_origin_name = True
                if competing_origin[1] == origin_file:
                    same_file = True
                if competing_origin[0] == move.start[0]:
                    same_rank = True
            if needs_origin_name:
                if not same_file:
                    text += origin_name[0]
                elif not same_rank:
                    text += origin_name[1]
                else:
                    text += origin_name
        if is_capture:
            text += "x"
        text += destination_name
        if move.promotion:
            text += "=" + move.promotion
    state = board.push(move)
    try:
        if board.in_check():
            if board.has_legal_move():
                text += "+"
            else:
                text += "#"
    finally:
        board.pop(state)
    return text
