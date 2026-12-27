
import tkinter as tk

from board import Board, START, square_name
from match_setup import (
    COLORS,
    DraftBoard,
    LEVELS,
    MatchSetup,
    PIECE_NAMES,
    time_control,
)
from ui.board_view import BoardView
from ui.menus import split_page, rail_title
from ui.style import (
    BONE,
    EDGE,
    GOLD,
    INK,
    MUTED,
    PANEL,
    SERIF,
    SMALL,
    Button,
    button,
    combo,
    entry,
    frame,
    label,
    line,
)
from ui.woodwork import plank

BOT_CAPTIONS = (
    ("Easy", "An opponent for learning the board.", "p"),
    ("Medium", "Balances tactics with positional play.", "n"),
    ("Hard", "The game's deepest search.", "k"),
)


class BotChoices:
    def __init__(self, app, position=None, back=None):
        self.app, self.position, self.back = app, position, back
        page = app.screen("Play against bot", back)
        left, rail = split_page(page)
        self.preview = BoardView(left, app.art, app.config)
        self.preview.pack(fill="both", expand=True)
        board = Board.from_fen(position or START)
        self.preview.set(
            board.cells,
            check=board.kings[board.turn] if board.in_check() else None,
        )
        rail_title(rail, "Choose a bot")
        for title, note, piece in BOT_CAPTIONS:
            card = frame(rail, PANEL)
            card.pack(fill="x", pady=(0, 10))
            photo = app.art.piece(piece, 43, app.config["pieces"])
            icon = label(card, "", image=photo)
            icon.image = photo
            icon.pack(side="left", padx=(0, 8))
            right = frame(card, PANEL)
            right.pack(side="left", fill="x", expand=True)
            plank(
                right,
                app.art,
                title,
                self.choose(title),
                "wood",
                True,
                fill="x",
            )
            caption = label(
                right,
                note,
                font=SMALL,
                fg=MUTED,
                anchor="w",
                wraplength=223,
                justify="left",
            )
            caption.pack(fill="x", pady=(2, 0))

    def choose(self, level):
        def action():
            plan = MatchSetup("Computer", level, self.position)
            self.app.match_options(plan, self.return_to_bots)

        return action

    def return_to_bots(self):
        self.app.choose_bot(self.position, self.back)


class MatchFields:
    def __init__(self, parent, plan):
        self.plan = plan
        self.clock = tk.StringVar(value=plan.minutes)
        self.side = tk.StringVar(value=plan.side)
        self.first = tk.StringVar(value=plan.first_name)
        self.second = tk.StringVar(value=plan.second_name)
        self.build(parent)

    def build(self, panel):
        if self.plan.mode == "Computer":
            side_title = "Play as"
        else:
            side_title = "Player 1 plays as"
        for title, variable in (
            (
                "Your name" if self.plan.mode == "Computer" else "Player 1",
                self.first,
            ),
            ("Player 2", self.second),
        ):
            if variable is self.second and self.plan.mode == "Computer":
                continue
            row = frame(panel, PANEL)
            row.pack(fill="x", pady=(0, 4))
            caption = label(
                row, title, font=SMALL, fg=MUTED, width=14, anchor="w"
            )
            caption.pack(side="left")
            input_field = entry(row, variable, width=14)
            input_field.pack(side="left", fill="x", expand=True)
        row = frame(panel, PANEL)
        row.pack(fill="x", pady=(0, 4))
        caption = label(
            row, side_title, font=SMALL, fg=MUTED, width=14, anchor="w"
        )
        caption.pack(side="left")
        choice_menu = combo(row, self.side, tuple(COLORS), width=12)
        choice_menu.pack(side="left", fill="x", expand=True)
        row = frame(panel, PANEL)
        row.pack(fill="x", pady=(0, 4))
        minutes_per_side_label = label(
            row, "Minutes per side", font=SMALL, fg=MUTED, width=14, anchor="w"
        )
        minutes_per_side_label.pack(side="left")
        input_field = entry(row, self.clock, width=11)
        input_field.pack(side="left", fill="x", expand=True)
        caption = label(
            panel,
            "Leave empty for unlimited time.",
            font=SMALL,
            fg=MUTED,
            anchor="w",
        )
        caption.pack(fill="x")

    def remember(self):
        self.plan.first_name = self.first.get()
        self.plan.second_name = self.second.get()
        self.plan.minutes = self.clock.get()
        self.plan.side = self.side.get()

    def read(self):
        self.remember()
        time_control(self.plan.minutes)


class MatchOptions:
    def __init__(self, app, plan, back):
        self.app, self.plan, self.back = app, plan, back
        if plan.mode == "Computer":
            name = plan.level + " bot"
        else:
            name = "Local 1v1"
        page = app.screen(name, back)
        area, rail = split_page(page)
        self.preview = BoardView(area, app.art, app.config)
        self.preview.pack(fill="both", expand=True)
        board = Board.from_fen(plan.position or START)
        self.preview.set(
            board.cells,
            plan.side == "Black",
            check=board.kings[board.turn] if board.in_check() else None,
        )
        rail_title(rail, name)
        self.fields = MatchFields(rail, plan)
        self.fields.side.trace_add("write", self.flip)
        separator = line(rail)
        separator.pack(fill="x", pady=(10, 10))
        plank(
            rail,
            app.art,
            "Play normal",
            self.normal,
            "red",
            True,
            fill="x",
            pady=(0, 7),
        )
        if plan.position is not None:
            plank(
                rail,
                app.art,
                "Start from guide position",
                self.guide_position,
                "wood",
                True,
                fill="x",
                pady=(0, 7),
            )
        plank(
            rail,
            app.art,
            "Play specific position",
            self.custom,
            "wood",
            True,
            fill="x",
        )

    def flip(self, *args):
        board = Board.from_fen(self.plan.position or START)
        self.preview.set(
            board.cells,
            self.fields.side.get() == "Black",
            check=board.kings[board.turn] if board.in_check() else None,
        )

    def start(self, fen):
        try:
            self.fields.read()
            self.app.start(self.plan.create(fen), back=self.app.play_menu)
        except ValueError as error:
            self.app.status(str(error), error=True)

    def normal(self):
        self.start(START)

    def guide_position(self):
        self.start(self.plan.position)

    def custom(self):
        self.fields.remember()

        def back():
            self.app.match_options(self.plan, self.back)

        self.app.position_setup(self.plan, back)


class PositionSetup:
    def __init__(self, app, plan, back, training=False):
        self.app, self.plan, self.back, self.training = (
            app,
            plan,
            back,
            training,
        )
        self.draft = DraftBoard(plan.position if plan else None)
        self.selected = "K"
        self.working = False
        page = app.screen(
            "Set up the board", self.leave, compact=True
        )
        self.page = page
        left, rail = split_page(page, 388)
        self.view = BoardView(
            left, app.art, app.config, self.tap, self.drag, app.status
        )
        self.view.pack(fill="both", expand=True)
        rail_title(rail, "Piece placement")
        self.tool_text = label(
            rail, "", fg=GOLD, font=SMALL, anchor="w", wraplength=320
        )
        self.tool_text.pack(fill="x", pady=(0, 4))
        self.pick = {}
        for side in ("w", "b"):
            strip = frame(rail, PANEL)
            strip.pack(fill="x", pady=(0, 3))
            for kind in PIECE_NAMES:
                if side == "w":
                    piece = kind
                else:
                    piece = kind.lower()
                photo = app.art.piece(piece, 33, app.config["pieces"])
                control = Button(
                    strip, "", self.select(piece), kind="plain", compact=True
                )
                control.configure(image=photo, padx=5, pady=3)
                control.image = photo
                control.pack(side="left", padx=(0, 3))
                self.pick[piece] = control
        actions = frame(rail, PANEL)
        actions.pack(fill="x", pady=(3, 6))
        button(
            actions,
            "Erase",
            self.select("."),
            compact=True,
            side="left",
            padx=(0, 4),
        )
        button(
            actions,
            "Clear board",
            self.clear,
            compact=True,
            side="left",
            padx=(0, 4),
        )
        button(actions, "Reset", self.reset, compact=True, side="left")
        side_row = frame(rail, PANEL)
        side_row.pack(fill="x", pady=(0, 6))
        side_to_move_label = label(
            side_row,
            "Side to move",
            fg=MUTED,
            font=SMALL,
            width=14,
            anchor="w",
        )
        side_to_move_label.pack(side="left")
        self.turn_choice = tk.StringVar(value="White")
        turn = combo(side_row, self.turn_choice, ("White", "Black"), width=12)
        turn.pack(side="left", fill="x", expand=True)
        turn.bind("<<ComboboxSelected>>", self.turn_changed)
        if plan and (not training):
            self.fields = MatchFields(rail, plan)
        else:
            self.fields = None
        if self.fields:
            self.fields.side.trace_add("write", self.update)
        if training:
            caption = label(
                rail,
                "The side to move is yours. The game verifies a forced mate and assigns the limit.",
                fg=MUTED,
                font=SMALL,
                justify="left",
                wraplength=322,
                anchor="w",
            )
            caption.pack(fill="x", pady=(2, 4))
        self.start_button = button(
            rail,
            "Verify and practise" if training else "Start match",
            self.start,
            kind="gold",
            compact=True,
            fill="x",
            pady=(6, 0),
        )
        self.update_turn()
        self.update()

    def leave(self):
        if self.fields:
            self.fields.remember()
        self.back()

    def update_turn(self):
        self.turn_choice.set("White" if self.draft.turn == "w" else "Black")

    def turn_changed(self, event=None):
        if self.working:
            self.update_turn()
            return
        self.draft.change_turn(
            "w" if self.turn_choice.get() == "White" else "b"
        )
        self.update()

    def select(self, piece):
        def do():
            if not self.working:
                self.selected = piece
                self.update()

        return do

    def clear(self):
        if not self.working:
            self.draft.empty()
            self.update()

    def reset(self):
        if not self.working:
            self.draft.reset(self.plan.position if self.plan else None)
            self.update_turn()
            self.update()

    def tap(self, square):
        if not self.working:
            self.draft.place(square, self.selected)
            self.update()
            self.app.status(f"Edited {square_name(square)}.")

    def drag(self, start, end):
        if not self.working:
            self.draft.move(start, end)
            self.update()

    def update(self, *args):
        if self.fields:
            flip = self.fields.side.get() == "Black"
        else:
            flip = self.draft.turn == "b"
        self.view.set(self.draft.cells, flip)
        if self.selected == ".":
            name = "Erase squares"
        else:
            if self.selected.isupper():
                side = "White"
            else:
                side = "Black"
            name = side + " " + PIECE_NAMES[self.selected.upper()]
        self.tool_text.configure(text=f"Selected: {name}")
        for piece, control in self.pick.items():
            control.configure(
                highlightbackground=GOLD if piece == self.selected else EDGE
            )

    def start(self):
        if self.working:
            return
        try:
            self.turn_changed()
            board = self.draft.position()
            if self.training:
                self.working = True
                self.start_button.enable(False)
                self.app.verify_practice(board.fen(), self.verification_done)
            else:
                self.fields.read()
                self.app.start(self.plan.create(board.fen()))
        except ValueError as error:
            self.app.status(str(error), error=True)

    def verification_done(self, exercise, message):
        if self.app.current_page is not self.page:
            return
        self.working = False
        self.start_button.enable(True)
        if exercise is None:
            self.app.status(message, error=True)
        else:
            self.app.start_practice(exercise)
