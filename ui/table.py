from board import Board, color, other
from chess_clock import Clock
from match_setup import clock_label
from notation import san
from rules import claim_reason
from ui.autoplay_control import AutoplayControl
from ui.board_view import BoardView
from ui.dialogs import confirm, pick_move, promotion
from ui.menus import rail_title, split_page
from ui.scoresheet import group_plies, scoresheet
from ui.style import (
    BONE,
    GOLD,
    MONO,
    MUTED,
    PANEL,
    SMALL,
    button,
    frame,
    label,
    line,
)


def match_title(game):
    if game.mode == "Local":
        return "Local 1v1"
    if game.mode == "Practice":
        return "Practice mode"
    return {
        "Ashigaru": "Easy bot",
        "Samurai": "Medium bot",
        "Shōgun": "Hard bot",
    }[game.level]


class Table:
    def __init__(self, app, game, title, back, tap=None, drag=None):
        self.app, self.game = app, game
        self.flipped = game.human == "b"
        self.page = app.screen(title, back, compact=True)
        left, self.rail = split_page(self.page)
        self.view = BoardView(left, app.art, app.config, tap, drag, app.status)
        self.view.pack(fill="both", expand=True)
        rail_title(self.rail, title)
        self.players = {}
        for side, colour in (("w", "White"), ("b", "Black")):
            strip = frame(self.rail, PANEL)
            strip.pack(fill="x", pady=(0, 5))
            time = label(strip, "", font=MONO, fg=GOLD)
            time.pack(side="right", padx=(4, 0))
            name = label(
                strip,
                colour + " · " + game.names[side],
                font=SMALL,
                anchor="w",
                justify="left",
                wraplength=254,
            )
            name.pack(side="left", fill="x", expand=True)
            self.players[side] = (name, time)
        self.turn = label(
            self.rail,
            "",
            fg=GOLD,
            font=SMALL,
            anchor="w",
            justify="left",
            wraplength=310,
        )
        self.turn.pack(fill="x", pady=(5, 3))
        self.goal_text = label(
            self.rail,
            "",
            fg=MUTED,
            font=SMALL,
            anchor="w",
            wraplength=306,
            justify="left",
        )
        separator = line(self.rail)
        separator.pack(fill="x", pady=(6, 8))
        self.rows = group_plies(game.initial, game.moves, game.notations)
        self.row_count = len(game.moves)
        strip, self.sheet = scoresheet(
            self.rail, self.seek, app.art, app.config["pieces"]
        )
        self.controls = frame(self.rail, PANEL)
        self.controls.pack(side="bottom", fill="x", pady=(8, 0))
        strip.pack(fill="both", expand=True)

    def show_board(self, board, last, selection=None, legal=None):
        king_in_check = None
        if board.in_check():
            king_in_check = board.kings[board.turn]
        self.view.set(
            board.cells,
            self.flipped,
            selection,
            legal,
            last,
            king_in_check,
        )

    def show_clocks(self, clock, side=None):
        for colour, (name, time) in self.players.items():
            if colour == side:
                shade = GOLD
            else:
                shade = MUTED
            if colour == side:
                name_colour = BONE
            else:
                name_colour = MUTED
            name.configure(fg=name_colour)
            formatted = clock_label(clock.time_left(colour))
            if time.cget("text") != formatted:
                time.configure(text=formatted)
            if time.cget("fg") != shade:
                time.configure(fg=shade)

    def flip(self):
        self.flipped = not self.flipped
        self.refresh()

    def seek(self, index):
        pass


class LiveTable(Table):
    def __init__(self, app, game, goal, back):
        self.goal, self.back = goal, back
        self.thinking = self.thinking_for_you = self.paused = self.choosing = (
            False
        )
        self.selected = None
        self.review = None
        super().__init__(
            app, game, match_title(game), self.leave, self.tap, self.drag
        )
        self.autoplay = AutoplayControl(self)
        self.auto_button = None
        if goal:
            self.goal_text.pack(fill="x", after=self.turn, pady=(0, 3))
        first = frame(self.controls, PANEL)
        first.pack(fill="x")
        self.pause_button = button(
            first, "Pause", self.pause, compact=True, side="left", padx=(0, 4)
        )
        button(
            first,
            "Flip board",
            self.flip,
            compact=True,
            side="left",
            padx=(0, 4),
        )
        self.resign_button = button(
            first, "Resign", self.resign, compact=True, side="left"
        )
        second = frame(self.controls, PANEL)
        second.pack(fill="x", pady=(4, 0))
        self.draw_button = button(
            second, "Draw", self.draw, compact=True, side="left", padx=(0, 4)
        )
        self.live_button = button(
            second, "Return to live", self.live, compact=True, side="left"
        )
        if self.autoplay.allowed:
            self.auto_button = button(
                second,
                "Autoplay",
                self.autoplay.toggle,
                kind="gold",
                compact=True,
                side="left",
                padx=(0, 4),
            )
        self.live_button.enable(False)

    def refresh_clocks(self):
        moving_side = None
        if not self.game.over:
            moving_side = self.game.board.turn
        self.show_clocks(self.game.clock, moving_side)
        if self.goal:
            remaining = self.goal.remaining_time()
            if remaining is None:
                detail = f"{self.goal.remaining_moves()} moves left"
            else:
                detail = clock_label(remaining) + " left"
            caption = self.goal.description() + " · " + detail
            if self.goal_text.cget("text") != caption:
                self.goal_text.configure(text=caption)

    def refresh(self):
        game = self.game
        if self.review is None:
            index = len(game.moves)
            board = game.board
        else:
            index = self.review
            reviewed_position = game.positions[index]
            board = Board.from_fen(reviewed_position)
        legal = {}
        if self.selected is not None:
            for move in board.legal_moves(self.selected):
                legal[move.end] = board.captured(move) != "."
        highlighted_move = None
        if index > 0:
            highlighted_move = game.moves[index - 1]
        self.show_board(board, highlighted_move, self.selected, legal)
        if self.row_count != len(game.moves):
            self.rows = group_plies(game.initial, game.moves, game.notations)
            self.row_count = len(game.moves)
        self.sheet.display(self.rows, index)
        if game.over:
            caption = f"{game.result} · {game.reason}"
        elif self.paused:
            caption = "Match paused"
        elif self.review is not None:
            caption = f"Reviewing move {index} of {len(game.moves)}"
        elif self.thinking:
            if self.thinking_for_you:
                caption = "Autoplay is choosing your move…"
            else:
                caption = "Opponent is thinking…"
        else:
            moving_player = game.names[board.turn]
            caption = f"{moving_player} to move"
            if board.in_check():
                caption += " · Check"
        if (
            self.autoplay.enabled
            and not game.over
            and not self.thinking_for_you
        ):
            caption += "  ·  Autoplay on"
        self.turn.configure(text=caption)
        if self.auto_button:
            if self.autoplay.enabled:
                autoplay_caption = "Stop autoplay"
            else:
                autoplay_caption = "Autoplay"
            self.auto_button.configure(text=autoplay_caption)
            self.auto_button.enable(not game.over)
        self.live_button.enable(self.review is not None)
        if self.paused:
            pause_caption = "Resume"
        else:
            pause_caption = "Pause"
        self.pause_button.configure(text=pause_caption)
        self.pause_button.enable(not game.over)
        self.resign_button.enable(not self.paused and not game.over)
        claim_available = claim_reason(game.board, game.counts[game.keys[-1]])
        self.draw_button.enable(
            self.can_play()
            and (
                game.mode == "Local"
                or bool(claim_available or game.claim_moves())
            )
        )
        if game.draw_offer == other(game.board.turn):
            self.draw_button.configure(text="Accept draw")
        else:
            self.draw_button.configure(text="Draw")
        self.refresh_clocks()

    def can_play(self):
        return not (
            self.paused
            or self.game.over
            or self.game.bot_turn()
            or self.autoplay.enabled
            or self.review is not None
            or self.choosing
        )

    def expired(self):
        if self.choosing:
            return False
        if self.game.check_clock() or (
            self.goal and self.goal.expired(self.game)
        ):
            self.app.finish(self)
            return True
        return self.game.over

    def tap(self, square):
        if not self.can_play() or self.expired():
            return
        side = self.game.board.turn
        if color(self.game.board.at(square)) == side:
            if self.selected != square:
                self.selected = square
            else:
                self.selected = None
            self.refresh()
        elif self.selected is not None:
            self.drag(self.selected, square)

    def drag(self, start, end):
        if not self.can_play() or self.expired():
            return
        board = self.game.board
        candidates = []
        for item_move in board.legal_moves(start):
            if item_move.end == end:
                candidates.append(item_move)
        if not candidates:
            self.app.status("Choose a legal destination.", True)
            return
        move = candidates[0]
        if move.promotion:
            self.choosing = True
            try:
                piece = promotion(self.app, board.turn)
            finally:
                self.choosing = False
            if self.expired() or not piece:
                return
            move = next(item for item in candidates if item.promotion == piece)
        self.make_move(move)

    def make_move(self, move):
        game = self.game
        if self.expired():
            return
        self.selected = None
        piece = game.board.at(move.start)
        try:
            game.play(move)
        except ValueError as error:
            if game.over:
                self.app.finish(self)
            else:
                self.app.status(str(error), True)
            return
        if self.goal:
            self.goal.after_move(game)
        self.autoplay.after_move()
        self.refresh()
        if self.review is None and self.app.config["speed"]:
            self.view.animate(piece, move, self.app.config["speed"])
        if game.over:
            self.app.root.after_idle(lambda: self.app.finish(self))
            return
        if game.board.in_check():
            sound = "check"
        elif game.captures[-1] != ".":
            sound = "capture"
        else:
            sound = "move"
        self.app.sound(sound)
        self.app.status("")
        self.app.queue_bot()

    def seek(self, index):
        self.selected = None
        if index == len(self.game.moves):
            self.review = None
        else:
            self.review = index
        if self.autoplay.enabled and self.review is not None:
            self.cancel_search()
        self.refresh()
        if self.review is None:
            self.app.queue_bot()

    def live(self):
        self.seek(len(self.game.moves))

    def pause(self):
        if self.game.over or (not self.paused and self.expired()):
            return
        self.set_paused(not self.paused)
        if not self.paused:
            self.app.queue_bot()

    def set_paused(self, value):
        self.paused = value
        if value:
            self.game.clock.pause()
            if self.goal:
                self.goal.end_turn()
            self.cancel_search()
        else:
            self.game.clock.resume()
            if self.goal and self.game.board.turn == self.game.human:
                self.goal.begin()
        self.refresh()

    def cancel_search(self):
        self.autoplay.cancel_delay()
        self.app.cancel("bot")
        self.thinking = self.thinking_for_you = False

    def confirm_leave(self):
        previous = self.paused
        self.set_paused(True)
        if confirm(
            self.app,
            "Leave this match?",
            "An unfinished match is discarded when you leave.",
            "Leave",
        ):
            return True
        if not previous:
            self.set_paused(False)
            self.app.queue_bot()
        return False

    def leave(self):
        if self.game.over and self.game.id not in self.app.prompted:
            self.app.finish(self)
            return
        if self.game.over or self.confirm_leave():
            self.back()

    def finish_action(self):
        self.refresh()
        if self.game.over:
            self.app.finish(self)

    def resign(self):
        if self.paused or self.expired():
            return
        game = self.game
        if game.mode == "Local":
            side = game.board.turn
        else:
            side = game.human
        self.choosing = True
        try:
            yes = confirm(
                self.app,
                "Resign match?",
                game.names[side] + " will concede the game.",
                "Resign",
            )
        finally:
            self.choosing = False
        if not self.expired():
            if yes:
                game.resign(side)
                self.finish_action()
            else:
                self.app.queue_bot()

    def draw(self):
        if not self.can_play() or self.expired():
            return
        game = self.game
        side = game.board.turn
        if game.accept(side) or game.claim():
            self.finish_action()
            return
        intended = game.claim_moves()
        if intended:
            draw_choices = []
            for move in intended:
                move_caption = san(game.board, move)
                draw_choices.append((move_caption, move))
            self.choosing = True
            try:
                selected = pick_move(self.app, draw_choices)
            finally:
                self.choosing = False
            if not self.expired() and selected is not None:
                game.claim(selected)
                self.finish_action()
            return
        if game.offer(side):
            self.app.status(
                "Draw offered. The other player can accept on their next turn."
            )
            self.refresh()

    def finished(self, saved):
        for child in self.controls.winfo_children():
            child.pack_forget()
        button(
            self.controls,
            "Play again",
            self.rematch,
            kind="gold",
            compact=True,
            side="left",
            padx=(0, 4),
        )
        if saved:
            button(
                self.controls,
                "View recording",
                lambda: self.app.replay(self.game),
                compact=True,
                side="left",
                padx=(0, 4),
            )
        button(
            self.controls,
            "Play menu",
            self.app.play_menu,
            compact=True,
            side="left",
        )
        if saved:
            self.app.status("Recording saved.")
        else:
            self.app.status("Match complete.")

    def rematch(self):
        if self.goal:
            goal = self.goal.new_attempt()
            self.app.start(goal.create_game(), goal, self.back)
        else:
            self.app.start(self.game.rematch(), back=self.back)


class RecordingTable(Table):
    def __init__(self, app, game, back):
        self.index = 0
        self.autoplay = False
        self.callback = None
        self.clock = Clock(*game.control)
        super().__init__(app, game, "Match recording", back)
        strip = frame(self.controls, PANEL)
        strip.pack(fill="x", pady=(0, 5))
        for caption, action in (
            ("First", self.first),
            ("Previous", self.previous),
            ("Next", self.next),
            ("Last", self.last),
        ):
            button(
                strip, caption, action, compact=True, side="left", padx=(0, 3)
            )
        self.play_button = button(
            self.controls,
            "Play recording",
            self.play,
            kind="gold",
            compact=True,
            side="left",
            padx=(0, 4),
        )
        button(
            self.controls, "Flip board", self.flip, compact=True, side="left"
        )
        self.page.bind("<Destroy>", self.cleanup, add="+")
        self.refresh()

    def cleanup(self, event):
        if event.widget is self.page and self.callback is not None:
            self.app.root.after_cancel(self.callback)

    def seek(self, index):
        self.index = max(0, min(len(self.game.moves), index))
        self.refresh()

    def first(self):
        self.seek(0)

    def previous(self):
        self.seek(self.index - 1)

    def next(self):
        self.seek(self.index + 1)

    def last(self):
        self.seek(len(self.game.moves))

    def refresh(self):
        index, game = self.index, self.game
        board = Board.from_fen(game.positions[index])
        if index:
            last = game.moves[index - 1]
        else:
            last = None
        self.show_board(board, last)
        self.sheet.display(self.rows, index)
        if index:
            self.clock.restore(game.clock_before[index - 1])
            self.clock.complete_turn()
        else:
            self.clock.restore(
                {
                    "remaining": {"w": self.clock.base, "b": self.clock.base},
                    "active": board.turn,
                    "spent": 0,
                }
            )
        if index == len(game.moves):
            self.clock.restore(game.clock.snapshot())
        self.show_clocks(self.clock, board.turn)
        self.turn.configure(
            text=f"{index} / {len(game.moves)} half-moves · {game.result}\n{game.reason}"
        )

    def play(self):
        self.autoplay = not self.autoplay
        if self.autoplay:
            caption = "Pause recording"
        else:
            caption = "Play recording"
        self.play_button.configure(text=caption)
        if self.autoplay:
            if self.index == len(self.game.moves):
                self.first()
            self.step()
        elif self.callback is not None:
            self.app.root.after_cancel(self.callback)
            self.callback = None

    def step(self):
        self.callback = None
        if not self.autoplay:
            return
        if self.index == len(self.game.moves):
            self.autoplay = False
            self.play_button.configure(text="Play recording")
            return
        self.next()
        self.callback = self.app.root.after(650, self.step)
