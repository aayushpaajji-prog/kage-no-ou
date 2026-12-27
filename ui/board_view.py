import tkinter as tk
from time import monotonic

from board import FILES, color, square_name, read_square
from ui.style import INK, BONE, GOLD, MONO, PANEL, EDGE
from ui.home_view import print_background
from ui.wood_surface import PRINT
from PIL import ImageTk

MARK_COLORS = {"G": "#47775d", "R": "#a64436", "Y": "#cea45b", "B": "#64768c"}


def parse_arrow(token):
    return token[0], read_square(token[1:3]), read_square(token[3:5])


def parse_mark(token):
    return token[0], read_square(token[1:3])


PALETTES = {
    "Light wood": ("#c9a675", "#794f38", "#493126"),
    "Classic blue": ("#d5c5a2", "#4a5d62", "#252f36"),
    "Rosewood": ("#e6caa0", "#853f3b", "#482021"),
}
LAST = ("#d7b968", "#a5813e")
CHECK = ("#d17d65", "#af4c3e")


class BoardView(tk.Canvas):
    def __init__(
        self,
        parent,
        art,
        options,
        activate=None,
        drop=None,
        focus_message=None,
    ):
        super().__init__(
            parent,
            bg=INK,
            highlightthickness=0,
            takefocus=bool(activate),
            width=480,
            height=480,
        )
        self.art, self.options = art, options
        self.activate, self.drop, self.focus_message = (
            activate,
            drop,
            focus_message,
        )
        self.cells = []
        for neighbour_rank in range(8):
            self.cells.append(["."] * 8)
        self.flip = False
        self.selected, self.last, self.check_square = None, None, None
        self.legal = {}
        self.annotations = ((), ())
        self.focus_square = (7, 4)
        self.keyboard = False
        self.images = []
        self.tile = 44
        self.x, self.y = 29, 29
        self.press_square = None
        self.press_xy = None
        self.drag = None
        self.animation = None
        self.pending = None
        self.bind("<Configure>", self.schedule)
        self.bind("<FocusOut>", self.unfocus)
        if activate:
            self.bind("<ButtonPress-1>", self.press)
            self.bind("<B1-Motion>", self.motion)
            self.bind("<ButtonRelease-1>", self.release)
            self.bind("<Return>", self.key_choose)
            self.bind("<space>", self.key_choose)
            for key in ("Up", "Down", "Left", "Right"):
                self.bind("<" + key + ">", self.key_move)

    def set(
        self,
        cells,
        flipped=False,
        selected=None,
        legal=None,
        last=None,
        check=None,
    ):
        self.cells = cells
        self.flip = flipped
        self.selected = selected
        self.legal = legal or {}
        self.last = last
        self.check_square = check
        self.schedule()

    def set_annotations(self, arrows=(), marks=()):
        self.annotations = tuple(arrows), tuple(marks)
        self.schedule()

    def draw_marks(self):
        for item in self.annotations[1]:
            shade, square = parse_mark(item)
            x, y = self.point(square)
            half = self.tile / 2 - 4
            self.create_rectangle(
                x - half,
                y - half,
                x + half,
                y + half,
                outline=MARK_COLORS[shade],
                width=max(3, self.tile // 15),
            )

    def draw_arrows(self):
        for item in self.annotations[0]:
            shade, start, end = parse_arrow(item)
            x, y = self.point(start)
            target_x, target_y = self.point(end)
            travel = ((target_x - x) ** 2 + (target_y - y) ** 2) ** 0.5
            dx, dy = (target_x - x) / travel, (target_y - y) / travel
            short = self.tile * 0.10
            thickness = max(4, self.tile // 10)
            self.create_line(
                x + dx * short,
                y + dy * short,
                target_x - dx * short,
                target_y - dy * short,
                fill=MARK_COLORS[shade],
                width=thickness,
                arrow="last",
                arrowshape=(thickness * 2, thickness * 2.8, thickness * 1.2),
                capstyle="round",
            )

    def animate(self, piece, move, duration):
        self.animation = (
            piece,
            move.start,
            move.end,
            monotonic(),
            duration / 1000,
        )
        self.schedule()

    def schedule(self, event=None):
        if self.pending is None:
            self.pending = self.after_idle(self.draw)

    def point(self, square):
        row, column = square
        if self.flip:
            row, column = 7 - row, 7 - column
        return (
            self.x + (column + 0.5) * self.tile,
            self.y + (row + 0.5) * self.tile,
        )

    def square(self, x, y):
        row, column = (y - self.y) // self.tile, (x - self.x) // self.tile
        if not (0 <= row < 8 and 0 <= column < 8):
            return None
        if self.flip:
            row, column = 7 - row, 7 - column
        return int(row), int(column)

    def drawing_colors(self):
        if self.options["contrast"]:
            return "#f8e4ba", "#4d4038", "#312829"
        return PALETTES[self.options["board"]]

    def draw_frame(self, side, wood):
        x, y = self.x, self.y
        self.create_rectangle(
            x - 21, y - 19, x + side + 23, y + side + 24,
            fill="#0e100e", outline="", width=0,
        )
        self.create_rectangle(
            x - 21, y - 21, x + side + 21, y + side + 21,
            fill=wood, outline="#675a43", width=1,
        )
        self.create_rectangle(
            x - 2, y - 2, x + side + 2, y + side + 2,
            outline="#9a8664", width=1,
        )
        if self.options["coordinates"]:
            for index in range(8):
                if self.flip:
                    letter = FILES[7 - index]
                else:
                    letter = FILES[index]
                if self.flip:
                    rank = str(index + 1)
                else:
                    rank = str(8 - index)
                center = (index + 0.5) * self.tile
                self.create_text(
                    x + center,
                    y + side + 12,
                    text=letter,
                    font=MONO,
                    fill="#fff3da",
                )
                self.create_text(
                    x - 12, y + center, text=rank, font=MONO, fill="#fff3da"
                )

    def draw_square(self, square, palette, textured):
        row, column = square
        x, y = self.point(square)
        half = self.tile / 2
        shade = (row + column) % 2
        fill = palette[shade]
        changed = False
        if self.last and square in self.last[:2]:
            fill = LAST[shade]
            changed = True
        if square == self.check_square:
            fill = CHECK[shade]
            changed = True
        if textured:
            if changed:
                shade_image = self.art.shade(fill, self.tile, 160)
                self.images.append(shade_image)
                self.create_image(x, y, image=shade_image)
        else:
            self.create_rectangle(
                x - half, y - half, x + half + 1, y + half + 1,
                fill=fill, width=0,
            )
        if self.options["legal"] and square in self.legal:
            if shade:
                mark = "#fff5d5"
            else:
                mark = "#382b20"
            if self.legal[square]:
                self.create_oval(
                    x - half + 4,
                    y - half + 4,
                    x + half - 4,
                    y + half - 4,
                    outline=mark,
                    width=2,
                )
            else:
                radius = max(3, self.tile // 12)
                self.create_oval(
                    x - radius,
                    y - radius,
                    x + radius,
                    y + radius,
                    fill=mark,
                    width=0,
                )
        if square == self.selected:
            self.create_rectangle(
                x - half + 1,
                y - half + 1,
                x + half - 1,
                y + half - 1,
                outline="#fff0ae",
                width=3,
            )
        if self.keyboard and square == self.focus_square:
            self.create_rectangle(
                x - half + 4,
                y - half + 4,
                x + half - 4,
                y + half - 4,
                outline="#ffffff",
                width=2,
                dash=(4, 3),
            )

    def draw_piece(self, piece, x, y):
        height = max(15, int(self.tile * 0.96))
        photo = self.art.piece(piece, height, self.options["pieces"])
        self.images.append(photo)
        self.create_image(x, y, image=photo)

    def draw_print(self, width, height):
        size = (width, height)
        if getattr(self, "print_size", None) != size:
            source = self.art.source(PRINT)
            background = print_background(source, width, height)
            self.print_photo = ImageTk.PhotoImage(background, master=self)
            self.print_size = size
        self.create_image(
            0, 0, image=self.print_photo, anchor="nw", tags=("print-background",)
        )

    def draw(self):
        self.pending = None
        self.delete("all")
        self.images = []
        width, height = self.winfo_width(), self.winfo_height()
        if min(width, height) < 98:
            return
        self.draw_print(width, height)
        self.tile = max(4, (min(width, height) - 60) // 8)
        side = self.tile * 8
        self.x, self.y = (width - side) // 2, (height - side) // 2
        palette = self.drawing_colors()
        textured = not self.options["contrast"]
        self.draw_frame(side, palette[2])
        if textured:
            photo = self.art.board(self.options["board"], side)
            self.images.append(photo)
            self.create_image(
                self.x, self.y, image=photo, anchor="nw",
                tags=("board-render",),
            )
        for row in range(8):
            for column in range(8):
                self.draw_square((row, column), palette, textured)
        self.draw_marks()
        animated_end = None
        animation_position = None
        if self.animation:
            piece, start, end, began, duration = self.animation
            progress = min(1, (monotonic() - began) / duration)
            if progress < 1:
                eased = 1 - (1 - progress) ** 3
                x1, y1 = self.point(start)
                x2, y2 = self.point(end)
                animated_end = end
                animation_position = (
                    piece,
                    x1 + (x2 - x1) * eased,
                    y1 + (y2 - y1) * eased,
                )
                self.pending = self.after(15, self.draw)
            else:
                self.animation = None
        for row in range(8):
            for column in range(8):
                square = row, column
                piece = self.cells[row][column]
                if (
                    piece == "."
                    or square == animated_end
                    or (self.drag and square == self.press_square)
                ):
                    continue
                self.draw_piece(piece, *self.point(square))
        self.draw_arrows()
        if animation_position:
            self.draw_piece(*animation_position)
        if self.drag and self.press_square:
            row, column = self.press_square
            self.draw_piece(self.cells[row][column], *self.drag)
        self.configure(cursor="fleur" if self.drag else "arrow")

    def press(self, event):
        self.focus_set()
        self.keyboard = False
        self.press_square = self.square(event.x, event.y)
        self.press_xy = event.x, event.y
        self.drag = None

    def motion(self, event):
        if not self.drop or self.press_square is None or self.press_xy is None:
            return
        row, column = self.press_square
        if self.cells[row][column] == ".":
            return
        if (
            abs(event.x - self.press_xy[0]) + abs(event.y - self.press_xy[1])
            >= 8
        ):
            self.drag = event.x, event.y
            self.schedule()

    def release(self, event):
        target = self.square(event.x, event.y)
        start, dragging = self.press_square, bool(self.drag)
        self.press_square = self.press_xy = self.drag = None
        if target is not None:
            self.focus_square = target
            if dragging and self.drop and start != target:
                self.drop(start, target)
            elif self.activate:
                self.activate(target)
        self.schedule()

    def key_move(self, event):
        step = {
            "Up": (-1, 0),
            "Down": (1, 0),
            "Left": (0, -1),
            "Right": (0, 1),
        }
        row_step, column_step = step[event.keysym]
        if self.flip:
            row_step, column_step = -row_step, -column_step
        row, column = self.focus_square
        self.focus_square = max(0, min(7, row + row_step)), max(
            0, min(7, column + column_step)
        )
        self.keyboard = True
        self.report_focus()
        self.schedule()
        return "break"

    def report_focus(self):
        if self.focus_message:
            row, column = self.focus_square
            piece = self.cells[row][column]
            names = {
                "P": "pawn",
                "N": "knight",
                "B": "bishop",
                "R": "rook",
                "Q": "queen",
                "K": "king",
            }
            if piece == ".":
                detail = "empty"
            else:
                detail = (
                    "White " if color(piece) == "w" else "Black "
                ) + names[piece.upper()]
            self.focus_message(f"{square_name(self.focus_square)} · {detail}")

    def key_choose(self, event):
        self.keyboard = True
        self.activate(self.focus_square)
        self.schedule()
        return "break"

    def unfocus(self, event):
        self.keyboard = False
        self.schedule()
