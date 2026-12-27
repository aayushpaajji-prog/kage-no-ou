

import tkinter as tk

from board import Board
from profiles import BOARDS, DEFAULTS, PIECES
from ui.board_view import BoardView
from ui.style import (
    GOLD,
    EDGE,
    PANEL,
    MUTED,
    SMALL,
    button,
    check,
    combo,
    frame,
    label,
    line,
)
from ui.typefaces import HEADLINE
from ui.woodwork import plank


def split_page(page, rail_width=365):
    page.rowconfigure(0, weight=1)
    page.columnconfigure(0, weight=1)
    page.columnconfigure(1, minsize=rail_width)
    board_area = frame(page)
    board_area.grid(row=0, column=0, sticky="nsew", padx=(0, 11))
    rail = frame(
        page,
        PANEL,
        width=rail_width,
        padx=17,
        pady=14,
        highlightthickness=2,
        highlightbackground=EDGE,
    )
    rail.grid(row=0, column=1, sticky="nsew", pady=(4, 7))
    rail.pack_propagate(False)
    rail.configure(relief="flat")
    return board_area, rail


def rail_title(rail, title, note=None):
    caption = label(
        rail,
        title,
        font=(HEADLINE, 23),
        fg=GOLD,
        anchor="w",
        wraplength=290,
        justify="left",
    )
    caption.pack(fill="x")
    if note:
        caption = label(
            rail,
            note,
            font=SMALL,
            fg=MUTED,
            anchor="w",
            wraplength=283,
            justify="left",
        )
        caption.pack(fill="x", pady=(3, 0))
    separator = line(rail)
    separator.pack(fill="x", pady=(9, 12))


class PlayMenu:
    def __init__(self, app):
        self.app = app
        page = app.screen("Play", app.home)
        left, rail = split_page(page)
        self.preview = BoardView(left, app.art, app.config)
        self.preview.pack(fill="both", expand=True)
        self.preview.set(Board.initial().cells)
        rail_title(rail, "Choose how to play")
        routes = (
            (
                "Local 1v1",
                app.local_match,
                "Two players share this board.",
                self.standard,
            ),
            (
                "Play against bot",
                app.choose_bot,
                "Choose Easy, Medium or Hard.",
                self.standard,
            ),
            (
                "View guide",
                app.guide,
                "See the position after each opening or lesson move.",
                self.opening,
            ),
            (
                "Practice mode",
                app.practice_menu,
                "Solve an assigned goal against the Hard bot.",
                self.puzzle,
            ),
            (
                "Match recordings",
                app.recordings,
                "Replay the matches you saved at game over.",
                self.recorded,
            ),
        )
        self.caption = label(
            rail,
            routes[0][2],
            font=SMALL,
            fg=MUTED,
            anchor="w",
            justify="left",
            wraplength=302,
        )
        for index, (name, callback, note, sample) in enumerate(routes):
            control = plank(
                rail,
                app.art,
                name,
                callback,
                "red" if index == 0 else "wood",
                True,
                fill="x",
                pady=(0, 7),
            )
            enter = self.show_sample(sample, note)
            control.bind("<Enter>", enter, add="+")
            control.bind("<FocusIn>", enter, add="+")
        self.caption.pack(fill="x", pady=(9, 0))

    def show_sample(self, source, message):
        def show(event=None):
            board, last = source()
            self.preview.set(
                board.cells,
                board.turn == "b" and last is None,
                last=last,
                check=board.kings[board.turn] if board.in_check() else None,
            )
            self.caption.configure(text=message)

        return show

    def standard(self):
        return Board.initial(), None

    def opening(self):
        board = Board.initial()
        moves = self.app.openings.lines[0][3][:4]
        for move in moves:
            board.push(move)
        return board, moves[-1]

    def puzzle(self):
        return Board.from_fen(self.app.puzzles[0].fen), None

    def recorded(self):
        items = self.app.store.saved_recordings()
        if items:
            try:
                game = self.app.store.load_recording(items[0].id)
                return game.board, game.moves[-1] if game.moves else None
            except (OSError, ValueError):
                pass
        return self.standard()


class Settings:
    def __init__(self, app, back):
        self.app, self.back = app, back
        self.values = app.config.copy()
        self.vars = {}
        page = app.screen("Settings", back)
        left, rail = split_page(page)
        self.preview = BoardView(left, app.art, self.values)
        self.preview.pack(fill="both", expand=True)
        rail_title(rail, "Board and sound")
        entries = (
            ("board", "Board finish", BOARDS),
            ("pieces", "Pieces", PIECES),
            ("speed", "Move animation", ("Off", "Quick", "Smooth")),
        )
        speed = {0: "Off", 140: "Quick", 240: "Smooth"}
        for key, caption, offered in entries:
            caption = label(rail, caption, font=SMALL, fg=MUTED, anchor="w")
            caption.pack(fill="x")
            if key == "speed":
                value = speed[self.values[key]]
            else:
                value = self.values[key]
            self.vars[key] = tk.StringVar(value=value)
            control = combo(rail, self.vars[key], offered, width=21)
            control.pack(fill="x", pady=(1, 6))
            control.bind("<<ComboboxSelected>>", self.update)
        for key, caption in (
            ("coordinates", "File and rank labels"),
            ("legal", "Highlight legal moves"),
            ("contrast", "Higher board contrast"),
            ("sound", "Move sounds"),
        ):
            self.vars[key] = tk.BooleanVar(value=self.values[key])
            checkbox = check(rail, caption, self.vars[key], self.update)
            checkbox.pack(fill="x", anchor="w")
        separator = line(rail)
        separator.pack(fill="x", pady=(8, 8))
        buttons = frame(rail, PANEL)
        buttons.pack(fill="x")
        button(
            buttons,
            "Save settings",
            self.save,
            kind="gold",
            compact=True,
            side="left",
            padx=(0, 6),
        )
        button(
            buttons, "Reset defaults", self.reset, compact=True, side="left"
        )
        self.update()

    def update(self, event=None):
        for key, field in self.vars.items():
            value = field.get()
            if key == "speed":
                value = {"Off": 0, "Quick": 140, "Smooth": 240}[value]
            self.values[key] = value
        start = Board.initial()
        selection = (6, 4)
        moves = {}
        for item_move in start.legal_moves(selection):
            moves[item_move.end] = False
        self.preview.set(start.cells, selected=selection, legal=moves)

    def reset(self):
        speed = {0: "Off", 140: "Quick", 240: "Smooth"}
        for key, field in self.vars.items():
            field.set(
                speed[DEFAULTS[key]] if key == "speed" else DEFAULTS[key]
            )
        self.update()

    def save(self):
        self.update()
        try:
            self.app.store.save_settings(self.values)
        except OSError as error:
            self.app.status(str(error), error=True)
            return
        self.app.config.update(self.values)
        self.back()
        self.app.status("Settings saved.")
