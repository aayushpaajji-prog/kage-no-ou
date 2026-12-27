

import tkinter as tk

from board import Board
from ui.style import (
    BONE,
    CHROME,
    EDGE,
    GOLD,
    MUTED,
    PANEL,
    SANS,
    SMALL,
    ScrollRail,
    frame,
    label,
)


def group_plies(initial, moves, notations):
    board = Board.from_fen(initial)
    rows = []
    for index, (move, text) in enumerate(zip(moves, notations), 1):
        if not rows or rows[-1][0] != board.number:
            rows.append([board.number, None, None])
        if board.turn == "w":
            column = 1
        else:
            column = 2
        
        piece = board.at(move.start)
        rows[-1][column] = (index, text, piece)
        board.push(move)
    return rows


class ScoreSheet(tk.Canvas):
    ROW_HEIGHT = 30
    GUTTER = 41
    ICON_WIDTH = 20
    ICON_TILE = 24

    def __init__(self, parent, on_move, art, theme):
        super().__init__(
            parent,
            width=185,
            height=92,
            bg=CHROME,
            bd=0,
            highlightthickness=0,
            takefocus=True,
        )
        self.on_move = on_move
        self.art = art
        self.theme = theme
        self.piece_icons = {}
        self.rows = []
        self.count = 0
        self.current = None
        self.expected = None
        self.position = {}
        self.hover = None
        self.bind("<Configure>", self.paint)
        self.bind("<Button-1>", self.clicked)
        self.bind("<Motion>", self.moved)
        self.bind("<Leave>", self.left)
        self.bind("<MouseWheel>", self.wheel)
        self.bind("<Button-4>", self.scroll_up)
        self.bind("<Button-5>", self.scroll_down)
        self.bind("<Up>", self.key_back)
        self.bind("<Left>", self.key_back)
        self.bind("<Down>", self.key_forward)
        self.bind("<Right>", self.key_forward)
        self.bind("<Home>", self.first)
        self.bind("<End>", self.last)

    def display(self, rows, current, expected=None):
        if (
            self.rows is rows
            and self.current == current
            and self.expected == expected
        ):
            return
        self.rows = rows
        self.current = current
        self.expected = expected
        self.position = {}
        for index, (number, white, black) in enumerate(rows):
            for column, move in enumerate((white, black), 1):
                if move:
                    self.position[move[0]] = index, column
        self.count = len(self.position)
        self.paint()
        self.reveal(expected if expected is not None else current)

    def paint(self, event=None):
        self.delete("score")
        width = max(85, self.winfo_width())
        height = max(self.winfo_height(), len(self.rows) * self.ROW_HEIGHT)
        main = (width - self.GUTTER) / 2
        self.configure(
            scrollregion=(0, 0, width, height),
            yscrollincrement=self.ROW_HEIGHT,
        )
        for index, (number, white, black) in enumerate(self.rows):
            y = index * self.ROW_HEIGHT
            if index % 2 == 0:
                tint = "#e9dbbb"
            else:
                tint = CHROME
            self.create_rectangle(
                0,
                y,
                width,
                y + self.ROW_HEIGHT,
                fill=tint,
                width=0,
                tags="score",
            )
            self.create_text(
                self.GUTTER - 7,
                y + self.ROW_HEIGHT / 2,
                text=f"{number}.",
                fill=MUTED,
                font=SMALL,
                anchor="e",
                tags="score",
            )
            for column, item in enumerate((white, black), 1):
                left = self.GUTTER + (column - 1) * main
                if not item:
                    self.create_text(
                        left + 9,
                        y + self.ROW_HEIGHT / 2,
                        text="—",
                        fill=EDGE,
                        font=SMALL,
                        anchor="w",
                        tags="score",
                    )
                    continue
                ply, text, piece = item
                active = ply == self.current
                if active or ply == self.hover:
                    if active:
                        ink = "#caa774"
                    else:
                        ink = "#dac095"
                    self.create_rectangle(
                        left + 1,
                        y + 2,
                        left + main - 2,
                        y + self.ROW_HEIGHT - 2,
                        fill=ink,
                        width=0,
                        tags="score",
                    )
                if self.expected == ply:
                    self.create_rectangle(
                        left + 1,
                        y + 2,
                        left + main - 2,
                        y + self.ROW_HEIGHT - 2,
                        outline=GOLD,
                        width=1,
                        tags="score",
                    )
                center_y = y + self.ROW_HEIGHT / 2
                self.draw_piece(piece, left + 7, center_y)
                self.create_text(
                    left + 7 + self.ICON_TILE + 7,
                    center_y,
                    text=text,
                    fill=GOLD if active else BONE,
                    anchor="w",
                    font=(SANS, 11, "bold" if active else "normal"),
                    tags="score",
                )
        if not self.rows:
            self.create_text(
                11,
                18,
                text="No moves yet",
                fill=MUTED,
                font=SMALL,
                anchor="w",
                tags="score",
            )

    def draw_piece(self, piece, left, center_y):
        if piece not in self.piece_icons:
            icon = self.art.piece(piece, self.ICON_WIDTH, self.theme)
            self.piece_icons[piece] = icon
        half_tile = self.ICON_TILE / 2
        self.create_rectangle(
            left, center_y - half_tile, left + self.ICON_TILE, center_y + half_tile,
            fill="#dcc49b", outline="#bea073", tags="score",
        )
        self.create_image(
            left + half_tile, center_y,
            image=self.piece_icons[piece], tags=("score", "move-piece"),
        )

    def reveal(self, ply):
        if ply == 0:
            self.yview_moveto(0)
        if ply not in self.position:
            return
        row, column = self.position[ply]
        top = self.canvasy(0)
        bottom = top + self.winfo_height()
        value = row * self.ROW_HEIGHT
        height = max(1, len(self.rows) * self.ROW_HEIGHT)
        if value < top:
            self.yview_moveto(value / height)
        elif value + self.ROW_HEIGHT > bottom:
            self.yview_moveto(
                max(0, value + self.ROW_HEIGHT - self.winfo_height()) / height
            )

    def hit(self, event):
        index = int(self.canvasy(event.y) // self.ROW_HEIGHT)
        if event.x < self.GUTTER or not 0 <= index < len(self.rows):
            return None
        cut = self.GUTTER + (self.winfo_width() - self.GUTTER) * 0.5
        record = self.rows[index][1 if event.x < cut else 2]
        if record:
            return record[0]
        return None

    def clicked(self, event):
        self.focus_set()
        value = self.hit(event)
        if value is not None:
            self.on_move(value)

    def moved(self, event):
        value = self.hit(event)
        if self.hover != value:
            self.hover = value
            self.configure(cursor="hand2" if value is not None else "arrow")
            self.paint()

    def left(self, event):
        if self.hover is not None:
            self.hover = None
            self.paint()

    def wheel(self, event):
        self.yview_scroll(-1 if event.delta > 0 else 1, "units")
        return "break"

    def scroll_up(self, event):
        self.yview_scroll(-1, "units")
        return "break"

    def scroll_down(self, event):
        self.yview_scroll(1, "units")
        return "break"

    def key_back(self, event):
        self.on_move(max(0, (self.current or 0) - 1))
        return "break"

    def key_forward(self, event):
        self.on_move(min(self.count, (self.current or 0) + 1))
        return "break"

    def first(self, event):
        self.on_move(0)
        return "break"

    def last(self, event):
        self.on_move(self.count)
        return "break"


def scoresheet(parent, callback, art, theme):
    shell = frame(
        parent, CHROME, highlightthickness=1, highlightbackground=EDGE
    )
    shell.columnconfigure(0, weight=1)
    shell.rowconfigure(1, weight=1)
    head = frame(shell, PANEL, height=29)
    head.grid(row=0, column=0, columnspan=2, sticky="ew")
    head.columnconfigure(0, minsize=ScoreSheet.GUTTER)
    head.columnconfigure(1, weight=1, uniform="side")
    head.columnconfigure(2, weight=1, uniform="side")
    caption = label(head, "#", font=SMALL, fg=MUTED, width=4)
    caption.grid(row=0, column=0)
    for column, side in ((1, "White"), (2, "Black")):
        caption = label(head, side, font=SMALL, fg=MUTED, anchor="w")
        caption.grid(row=0, column=column, sticky="ew")
    move_sheet = ScoreSheet(shell, callback, art, theme)
    scroll = ScrollRail(shell)
    scroll.target = move_sheet
    move_sheet.configure(yscrollcommand=scroll.set)
    move_sheet.grid(row=1, column=0, sticky="nsew")
    scroll.grid(row=1, column=1, sticky="ns")
    return shell, move_sheet
