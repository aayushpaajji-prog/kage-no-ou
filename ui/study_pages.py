from datetime import datetime

from board import Board, START
from match_setup import MatchSetup
from ui.board_view import BoardView
from ui.menus import rail_title, split_page
from ui.style import GOLD, MUTED, SMALL, button, label, list_widget
from ui.woodwork import plank


def preview_page(app, title, back, fen=START):
    page = app.screen(title, back)
    left, rail = split_page(page)
    board = BoardView(left, app.art, app.config)
    board.pack(fill="both", expand=True)
    show_position(board, fen)
    return board, rail


def show_position(view, fen, last=None, flipped=None):
    board = Board.from_fen(fen)
    if flipped is None:
        facing = board.turn == "b"
    else:
        facing = flipped
    view.set(
        board.cells,
        facing,
        last=last,
        check=board.kings[board.turn] if board.in_check() else None,
    )


class PracticeMenu:
    def __init__(self, app):
        self.app = app
        if app.puzzles:
            sample = app.puzzles[0].fen
        else:
            sample = START
        self.preview, rail = preview_page(
            app, "Practice mode", app.play_menu, sample
        )
        rail_title(
            rail,
            "Practice mode",
            "The game assigns a move or time limit. The Hard bot defends every position.",
        )
        random = plank(
            rail,
            app.art,
            "Random puzzle",
            app.random_practice,
            "red",
            fill="x",
            pady=(0, 8),
        )
        custom = plank(
            rail,
            app.art,
            "Specific position",
            app.custom_practice,
            "wood",
            fill="x",
        )
        for key in ("<Enter>", "<FocusIn>"):
            random.bind(
                key, lambda event: show_position(self.preview, sample), add="+"
            )
            custom.bind(
                key, lambda event: show_position(self.preview, START), add="+"
            )


class GoalPage:
    def __init__(self, app, goal):
        self.app, self.goal = app, goal
        _, rail = preview_page(
            app, "Practice goal", app.practice_menu, goal.exercise.fen
        )
        if goal.exercise.side == "w":
            side = "White"
        else:
            side = "Black"
        rail_title(
            rail,
            goal.exercise.label or "Find checkmate",
            side + " to move · Hard bot",
        )
        caption = label(
            rail,
            goal.description(),
            font=SMALL,
            fg=GOLD,
            anchor="w",
            justify="left",
            wraplength=280,
        )
        caption.pack(fill="x", pady=(0, 12))
        plank(rail, app.art, "Start practice", self.start, "red", fill="x")

    def start(self):
        self.app.start(
            self.goal.create_game(), self.goal, self.app.practice_menu
        )


class PositionRoutes:
    def __init__(self, app, fen, title, back):
        self.app, self.fen, self.title, self.back = app, fen, title, back
        _, rail = preview_page(app, "Guide position", back, fen)
        board = Board.from_fen(fen)
        rail_title(
            rail,
            title,
            "White to move" if board.turn == "w" else "Black to move",
        )
        plank(
            rail,
            app.art,
            "Local 1v1",
            self.local,
            "red",
            fill="x",
            pady=(0, 7),
        )
        plank(
            rail,
            app.art,
            "Play against bot",
            self.bot,
            "wood",
            fill="x",
            pady=(0, 7),
        )
        plank(
            rail, app.art, "Use in practice", self.practice, "wood", fill="x"
        )

    def again(self):
        self.app.guide_start(self.fen, self.title, self.back)

    def local(self):
        self.app.match_options(
            MatchSetup("Local", position=self.fen), self.again
        )

    def bot(self):
        self.app.choose_bot(self.fen, self.again)

    def practice(self):
        self.app.custom_practice(self.fen, self.again)


class RecordingsPage:
    def __init__(self, app):
        self.app = app
        self.items = app.store.saved_recordings()
        self.game = None
        self.board, rail = preview_page(app, "Match recordings", app.play_menu)
        rail_title(rail, "Match recordings")
        self.detail = label(
            rail,
            "",
            font=SMALL,
            fg=MUTED,
            anchor="w",
            justify="left",
            wraplength=306,
        )
        if not self.items:
            self.detail.configure(
                text="After a match, choose Save recording to see it here."
            )
            self.detail.pack(fill="x")
            return
        shell, self.list = list_widget(rail, width=28, height=10)
        shell.pack(fill="both", expand=True, pady=(0, 9))
        for item in self.items:
            self.list.insert(
                "end", f"  {item.white} vs {item.black}   ·   {item.result}"
            )
        self.detail.pack(fill="x", pady=(0, 8))
        self.open_button = button(
            rail, "Open recording", self.open, kind="gold", fill="x"
        )
        self.list.bind("<<ListboxSelect>>", self.select)
        self.list.bind("<Double-Button-1>", self.open)
        self.list.bind("<Return>", self.open)
        self.list.selection_set(0)
        self.select()

    def select(self, event=None):
        selected = self.list.curselection()
        if not selected:
            return
        item = self.items[selected[0]]
        self.game = None
        try:
            game = self.app.store.load_recording(item.id)
            date = (
                datetime.fromisoformat(item.date)
                .astimezone()
                .strftime("%d %b %Y, %H:%M")
            )
        except (OSError, ValueError) as error:
            self.detail.configure(
                text="Could not read this recording. " + str(error)
            )
            self.open_button.enable(False)
            return
        self.game = game
        show_position(
            self.board,
            game.board.fen(),
            game.moves[-1] if game.moves else None,
            game.human == "b",
        )
        self.detail.configure(
            text=f"{date}\n{game.reason} · {item.plies} half-moves"
        )
        self.open_button.enable(True)

    def open(self, event=None):
        if self.game is not None:
            self.app.replay(self.game)
