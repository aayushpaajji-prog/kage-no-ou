
OPEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1"
ROOKS = "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1"
CYCLE = "g1f3 g8f6 f3g1 f6g8"

DRAW_LESSONS = (
    (
        "Dead position",
        "7k/8/8/8/8/8/2b5/KR6 b - - 0 1",
        "c2b1",
        "When neither player can reach checkmate by any legal sequence, the game is drawn immediately. After this capture only a bishop and two kings remain.",
    ),
    (
        "Threefold repetition claim",
        OPEN,
        CYCLE + " " + CYCLE,
        "A player can claim a draw when this position occurs for the third time. The same side must be to move and have the same legal options, including castling and en passant rights. The repeats need not be consecutive.",
    ),
    (
        "Fivefold repetition",
        OPEN,
        " ".join([CYCLE] * 4),
        "The initial position counts as the first occurrence. After the fourth complete circuit this position has appeared five times, so the draw is automatic.",
    ),
    (
        "Fifty-move claim",
        "6k1/8/8/8/8/8/6pr/K6R w - - 99 51",
        "a1a2",
        "A draw can be claimed once each side has made 50 moves without a pawn move or capture. Here White can claim by declaring the intended move that reaches that count.",
    ),
    (
        "Seventy-five-move draw",
        "6k1/8/8/8/8/8/6pr/K6R w - - 149 76",
        "a1a2",
        "After 75 moves per side without a pawn move or capture, the draw is automatic. A checkmate delivered on the final move takes precedence.",
    ),
    (
        "Capture or pawn move resets the count",
        OPEN,
        "g1f3 g8f6 e2e4",
        "The half-move count increases on each quiet piece move. A capture or any pawn move resets it. The full-move number advances after Black moves.",
    ),
    (
        "Draw by agreement",
        OPEN,
        "e2e4 e7e5",
        "During a local match, use Draw to offer. The opponent can accept on their turn. In over-the-board play the normal time to offer is after making a move and before pressing the clock. Event regulations can restrict offers.",
    ),
    (
        "Resignation",
        OPEN,
        "f2f3 e7e5 g2g4",
        "A player can resign without waiting for checkmate. If the opponent could never checkmate by any legal sequence from the current position, the outcome is drawn.",
    ),
    (
        "Time expires",
        OPEN,
        "e2e4",
        "If your clock expires before you complete the required moves, your opponent normally wins. If they could never checkmate from the current position by any legal sequence, the game is drawn.",
    ),
    (
        "Double check",
        "4k3/8/8/8/8/8/4B3/K3R3 w - - 0 1",
        "e2b5",
        "Moving the bishop reveals the rook's line. A double check requires a king move. A single check may also be blocked or the checking piece captured.",
    ),
)

SPECIAL_ADDITIONS = (
    (
        "Set up the board",
        OPEN,
        "d2d4",
        "Place a light square at each player's right-hand corner. Queens start on their own colour. White moves first, then the players alternate.",
    ),
    (
        "Absolute pin",
        "k3r3/8/8/8/8/8/4R3/4K3 w - - 0 1",
        "e2e8",
        "The white rook shields its king. Moving it sideways would expose check, so it must stay on the e-file or capture the pinning rook.",
    ),
    (
        "A king cannot capture a defended piece",
        "4k3/8/8/8/8/8/4r2r/4K3 w - - 0 1",
        "e1d1",
        "The king must avoid attacked squares. An opposing piece still attacks its squares when it is pinned to its king.",
    ),
    (
        "Lost castling rights",
        ROOKS,
        "h1h2 h8h7 h2h1 h7h8",
        "A rook that has moved cannot take part in a later castle, even if it returns home. Moving the king permanently loses both castling rights.",
    ),
    (
        "Castling with an attacked rook",
        "r3k3/8/8/8/8/8/7r/R3K2R w KQq - 0 1",
        "e1g1",
        "Only the king's starting, transit and landing squares must be safe. An attacked rook may still castle with the king.",
    ),
    (
        "En passant expires",
        "4k3/3p4/8/4P3/8/8/8/4K3 b - - 0 1",
        "d7d5 e1f2 e8f7",
        "White could capture en passant immediately after ...d5. After playing Kf2 instead, the special capture is gone.",
    ),
    (
        "Pinned en passant",
        "k3r3/8/8/3pP3/8/8/8/4K3 w - d6 0 11",
        "e5e6",
        "En passant is illegal when it would expose your own king. Moving this pawn straight ahead keeps the e-file blocked.",
    ),
    (
        "Promotion to a rook",
        "k7/4P3/8/8/8/8/8/4K3 w - - 0 1",
        "e7e8r",
        "Promotion is immediate. A rook, bishop or knight can be selected when a queen is unnecessary or would create stalemate.",
    ),
    (
        "Promotion to a bishop",
        "k7/4P3/8/8/8/8/8/4K3 w - - 0 1",
        "e7e8b",
        "Promotion is allowed even if the chosen piece is still on the board. A pawn cannot remain a pawn or promote to a king.",
    ),
    (
        "Capture and promote",
        "4k2r/6P1/8/8/8/8/8/4K3 w - - 0 1",
        "g7h8q",
        "A pawn can capture diagonally onto the final rank and promote in the same move. The new piece can give check immediately.",
    ),
)

TOURNAMENT_LESSONS = (
    (
        "Touch-move and adjusting pieces",
        OPEN,
        "g1f3",
        "On your turn, deliberately touching your own piece generally commits you to moving it if legal. Touching an opponent's piece commits you to capturing it if legal. Announce an adjustment first. This is an over-the-board procedure.",
    ),
    (
        "One hand and the clock",
        OPEN,
        "d2d4 d7d5",
        "Over the board, use one hand for each move, including castling and promotion, then press your clock with the same hand. Once you release a piece on its legal destination, the move normally cannot be changed.",
    ),
    (
        "Scoresheets and algebraic notation",
        OPEN,
        "e2e4 e7e5 g1f3 b8c6",
        "Record moves in algebraic notation. A file and rank identify a square. N means knight, x is a capture, + is check, and # is mate. Some time formats relax the obligation to record moves.",
    ),
    (
        "Illegal moves and corrections",
        OPEN,
        "e2e3 d7d5",
        "An illegal move must be corrected. In standard tournament play, the first completed illegal move normally gives the opponent two extra minutes. A second normally loses, subject to the opponent's ability to mate. Rapid and blitz procedures differ.",
    ),
    (
        "Wrong setup and displaced pieces",
        OPEN,
        "g1f3",
        "An incorrect initial setup, a wrongly rotated board and displaced pieces have different correction procedures. Stop and call the arbiter rather than moving the pieces or resetting the clock yourself.",
    ),
    (
        "Rapid, blitz and time controls",
        OPEN,
        "d2d4 g8f6",
        "The organiser announces the time control, including any increment or delay. Rapid and blitz have separate appendices governing recording and when irregularities can be corrected.",
    ),
    (
        "Conduct, assistance and appeals",
        OPEN,
        "c2c4",
        "Tournament rules restrict outside advice, electronic devices and distracting behaviour. Call the arbiter if a dispute arises. The event rules explain penalties, appeals, late arrival and any exceptions.",
    ),
    (
        "Scoring and sealing a move",
        OPEN,
        "c2c4 e7e5",
        "The usual game scores are 1 for a win, half for a draw and 0 for a loss. If an event allows adjournments, its procedures govern the sealed move and how the game resumes.",
    ),
    (
        "Accessibility and variants",
        OPEN,
        "b1c3",
        "The FIDE appendices cover assisted play for blind or visually impaired players and other procedures. Chess960 changes the starting arrangement and castling method. This app teaches and plays standard chess.",
    ),
)

STRATEGY_LESSONS = (
    (
        "Develop before attacking",
        OPEN,
        "e2e4 e7e5 g1f3 b8c6 f1c4 g8f6",
        "Put pawns in the centre, bring the knights and bishops into play, and look for a safe time to castle. A developed piece can join an attack or help defend.",
    ),
    (
        "Fianchetto",
        OPEN,
        "g1f3 d7d5 g2g3 g8f6 f1g2",
        "Place a bishop on the long diagonal by moving the nearby knight pawn. Watch the centre and avoid giving away the bishop without a good reason.",
    ),
    (
        "Scholar's Mate and its defence",
        OPEN,
        "e2e4 e7e5 f1c4 b8c6 d1h5 g7g6 h5f3 g8f6",
        "White threatens f7 with queen and bishop. Black blocks the queen's approach and then develops a knight that blocks the queen's route up the f-file.",
    ),
    (
        "Fool's Mate",
        OPEN,
        "f2f3 e7e5 g2g4 d8h4",
        "The diagonal next to White's king has opened. Play through the fastest possible standard game ending to see the cost of exposing the king.",
    ),
    (
        "Rook and king mate",
        "7k/R7/6K1/8/8/8/8/8 w - - 0 1",
        "a7a8",
        "The rook checks along the edge. The white king controls the escape squares. Use both pieces together.",
    ),
    (
        "Two-rook ladder mate",
        "7k/R7/8/8/8/8/8/1R2K3 w - - 0 1",
        "b1b8",
        "The rook on the seventh rank cuts off the escape squares while the other rook delivers check on the eighth.",
    ),
)

TOURNAMENT_LESSONS += (
    (
        "Starting late or missing the time limit",
        OPEN,
        "e2e4",
        "The event sets the default time for arriving late. The arbiter handles forfeits, missing players and clock starts. Check the published event rules before the round.",
    ),
    (
        "Draw claims over the board",
        OPEN,
        CYCLE + " " + CYCLE,
        "To claim with an intended move, write or record that move and tell the arbiter before playing it. An immediate claim can refer to the current position. Only the player to move can claim.",
    ),
    (
        "Pausing play to call the arbiter",
        OPEN,
        "d2d4 d7d5",
        "Pause the clock if you need the arbiter's assistance. The arbiter decides when play resumes and can adjust times when a correction is required.",
    ),
    (
        "Blitz supervision",
        OPEN,
        "g1f3 g8f6",
        "The blitz appendix distinguishes sufficiently supervised games from games under reduced supervision. That distinction changes how illegal moves and irregular positions are handled.",
    ),
    (
        "FIDE guidelines for Chess960",
        OPEN,
        "g1f3",
        "In Chess960 the bishops start on different colours and the king starts between the rooks. After castling, the king and rook finish on the usual destination files. This example uses the app's standard starting arrangement.",
    ),
    (
        "Increment, delay and move completion",
        OPEN,
        "e2e4 c7c5",
        "An increment credits time according to the clock setting. A delay gives a short interval before the clock balance is charged. A move that ends the game is completed without needing another clock press.",
    ),
    (
        "Algebraic disambiguation",
        "4k3/8/8/8/8/2N1N3/8/K7 w - - 0 1",
        "c3d5",
        "Both white knights can land on d5. The move uses the starting file to distinguish them, so the c-file knight plays Ncd5.",
    ),
)
