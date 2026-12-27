

import tkinter as tk

from board import color, square_name
from guide import GuideProgress
from opening_library import search_text
from ui.typefaces import HEADLINE, FIXED
from ui.board_view import BoardView
from ui.dialogs import promotion
from ui.menus import split_page
from ui.scoresheet import group_plies, scoresheet
from ui.style import (
    BONE,
    GOLD,
    MUTED,
    PANEL,
    SERIF,
    SMALL,
    button,
    entry,
    combo,
    frame,
    label,
    list_widget,
)

OPENING_GROUPS = ("Openings", "Opening library")
PLAYBACK_SPEEDS = {"Slow": 1600, "Normal": 1000, "Fast": 560}


class GuidePage:
    def __init__(self, app, state=None):
        self.app = app
        self.group = tk.StringVar(value="Openings")
        self.side = tk.StringVar(value="White")
        self.query = tk.StringVar()
        self.speed = tk.StringVar(value="Normal")
        self.playing = False
        self.playback_job = None
        self.visible_entries = []
        self.selected_entry = None
        self.lesson = app.guides["Openings"][0]
        self.index = 0
        self.progress = None
        self.selected = None
        page = app.screen("Guide", app.play_menu, compact=True)
        self.page = page
        page.bind("<Destroy>", self.clear_on_exit, add="+")
        left, rail = split_page(page, 405)
        self.rail = rail
        self.rail_width = 405
        page.bind("<Configure>", self.fit_guide, add="+")
        lesson_header = frame(left)
        lesson_header.pack(fill="x", padx=9, pady=(4, 3))
        self.title = label(
            lesson_header,
            "",
            font=(HEADLINE, 23),
            fg=BONE,
            anchor="w",
            justify="left",
            wraplength=500,
        )
        self.title.pack(side="left", fill="x", expand=True)
        self.code = label(
            lesson_header, "", font=(FIXED, 10), fg=GOLD, anchor="n"
        )
        self.code.pack(side="right", fill="y", before=self.title, padx=(8, 0))
        lesson_header.bind("<Configure>", self.fit_title)
        self.board = BoardView(
            left, app.art, app.config, self.tap, self.drag, app.status
        )
        self.board.pack(fill="both", expand=True)
        footer = frame(left)
        footer.pack(side="bottom", fill="x", pady=(4, 0), before=self.board)
        self.left_controls = frame(footer)
        self.left_controls.pack(fill="x")
        self.start_board = button(
            self.left_controls,
            "Start",
            self.first,
            compact=True,
            side="left",
            padx=(0, 5),
        )
        self.back_move = button(
            self.left_controls,
            "Previous",
            self.previous,
            compact=True,
            side="left",
            padx=(0, 5),
        )
        self.next_move = button(
            self.left_controls,
            "Next",
            self.next,
            compact=True,
            side="left",
            padx=(0, 5),
        )
        self.end_board = button(
            self.left_controls,
            "End",
            self.last,
            compact=True,
            side="left",
            padx=(0, 5),
        )
        self.tag = label(
            footer, "", font=SMALL, fg=MUTED, anchor="e"
        )
        self.tag.pack(fill="x", padx=(0, 7), pady=(3, 0))
        section_title = label(
            rail, "Study room", font=(HEADLINE, 23), fg=GOLD, anchor="w"
        )
        section_title.pack(fill="x", pady=(0, 5))
        group = combo(rail, self.group, tuple(app.guides), width=20)
        group.pack(fill="x", pady=(0, 5))
        group.bind("<<ComboboxSelected>>", self.change_group)
        query_row = frame(rail, PANEL)
        query_row.pack(fill="x", pady=(0, 5))
        search_caption = label(query_row, "Find", font=SMALL, fg=MUTED)
        search_caption.pack(side="left", padx=(0, 7))
        search_box = entry(query_row, self.query, width=15)
        search_box.pack(side="left", fill="x", expand=True)
        self.matches = label(query_row, "", font=(FIXED, 9), fg=MUTED)
        self.matches.pack(side="left", padx=(8, 0))
        holder, self.lessons = list_widget(rail, width=29, height=4)
        holder.pack(fill="x", pady=(0, 6))
        self.lessons.bind("<<ListboxSelect>>", self.select)
        self.detail = label(
            rail,
            "",
            font=SMALL,
            fg=MUTED,
            anchor="w",
            wraplength=324,
            justify="left",
        )
        self.detail.pack(fill="x", pady=(3, 8))
        playback = frame(rail, PANEL)
        playback.pack(side="bottom", fill="x", pady=(7, 0))
        self.watch_button = button(
            playback,
            "Autoplay line",
            self.toggle_playback,
            kind="plain",
            compact=True,
            side="left",
            padx=(0, 7),
        )
        speed_menu = combo(
            playback, self.speed, tuple(PLAYBACK_SPEEDS), width=8
        )
        speed_menu.pack(side="left")
        speed_menu.bind("<<ComboboxSelected>>", self.change_speed)
        self.moves_panel, self.moves = scoresheet(
            rail, self.go, app.art, app.config["pieces"]
        )
        controls = frame(rail, PANEL)
        controls.pack(side="bottom", fill="x", pady=(6, 0))
        self.side_menu = combo(
            controls, self.side, ("White", "Black"), width=7
        )
        self.side_menu.pack(side="left", padx=(0, 5))
        self.play_button = button(
            controls,
            "Play guide",
            self.play,
            kind="gold",
            compact=True,
            side="left",
            padx=(0, 5),
        )
        self.use_position = button(
            controls,
            "Use position",
            self.start_from,
            compact=True,
            side="left",
        )
        self.moves_panel.pack(fill="both", expand=True)
        if state:
            group_name, entry_to_show, index, colour, query = state
            self.group.set(group_name)
            self.side.set(colour)
            self.query.set(query)
            self.populate(preferred=entry_to_show)
            self.go(index)
        else:
            self.populate()
        self.query.trace_add("write", self.search_changed)

    def fit_guide(self, event):
        if event.width < 800:
            rail_width = 347
        else:
            rail_width = 405
        if rail_width != self.rail_width:
            self.rail_width = rail_width
            self.rail.configure(width=rail_width)
            self.page.columnconfigure(1, minsize=rail_width)
            self.detail.configure(wraplength=rail_width - 38)

    def fit_title(self, event):
        if event.width < 375:
            title_size = 15
        else:
            title_size = 22
        title_room = event.width - self.code.winfo_reqwidth() - 10
        self.title.configure(
            font=(HEADLINE, title_size), wraplength=max(140, title_room)
        )

    def change_group(self, event=None):
        if self.query.get():
            self.query.set("")
        else:
            self.populate()

    def search_changed(self, *args):
        self.populate()

    def populate(self, preferred=None):
        self.stop_playback()
        self.stop()
        words = search_text(self.query.get()).split()
        group = self.group.get()
        if words and group == "Openings":
            group = "Opening library"
        bank = self.app.guides[group]
        self.visible_entries = []
        self.lessons.delete(0, "end")
        for entry in bank:
            haystack = entry.search or search_text(entry.heading())
            matches = True
            for word in words:
                if word not in haystack:
                    matches = False
                    break
            if matches:
                self.visible_entries.append(entry)
                self.lessons.insert("end", "  " + entry.heading())
        self.matches.configure(text=f"{len(self.visible_entries):,}")
        self.side_menu.configure(
            state="readonly" if group in OPENING_GROUPS else "disabled"
        )
        if not self.visible_entries:
            self.refresh()
            self.detail.configure(
                text="No matching lessons. Try a name or ECO code."
            )
            return
        row = 0
        if preferred in self.visible_entries:
            row = self.visible_entries.index(preferred)
        self.lessons.selection_set(row)
        self.lessons.see(row)
        self.load(self.visible_entries[row])

    def select(self, event=None):
        selection = self.lessons.curselection()
        if selection and selection[0] < len(self.visible_entries):
            entry = self.visible_entries[selection[0]]
            if entry is not self.selected_entry:
                self.load(entry)

    def load(self, entry):
        self.stop_playback()
        self.stop()
        self.selected_entry = entry
        lesson = entry.open()
        self.lesson = lesson
        self.index = 0
        self.title.configure(text=lesson.heading())
        self.code.configure(text=lesson.note)
        self.rows = group_plies(lesson.start, lesson.moves, lesson.notations)
        self.refresh()

    def go(self, index):
        if self.progress is None:
            self.stop_playback()
            self.index = max(0, min(len(self.lesson.moves), index))
            self.refresh()

    def toggle_playback(self):
        if self.playing:
            self.stop_playback()
            self.refresh()
            return
        if not self.lesson.moves or not self.visible_entries:
            return
        self.stop()
        if self.index >= len(self.lesson.moves):
            self.index = 0
        self.playing = True
        self.refresh()
        self.schedule_playback()

    def schedule_playback(self):
        delay = PLAYBACK_SPEEDS[self.speed.get()]
        self.playback_job = self.page.after(delay, self.advance_playback)

    def advance_playback(self):
        self.playback_job = None
        if not self.playing:
            return
        board = self.lesson.board(self.index)
        move = self.lesson.moves[self.index]
        piece = board.at(move.start)
        self.index += 1
        if self.index >= len(self.lesson.moves):
            self.playing = False
        self.refresh()
        if self.app.config["speed"]:
            self.board.animate(piece, move, self.app.config["speed"])
        self.app.sound("move")
        if self.playing:
            self.schedule_playback()

    def stop_playback(self):
        self.playing = False
        if self.playback_job is not None:
            self.page.after_cancel(self.playback_job)
            self.playback_job = None

    def clear_on_exit(self, event):
        if event.widget is self.page:
            self.stop_playback()

    def change_speed(self, event=None):
        if self.playing:
            if self.playback_job is not None:
                self.page.after_cancel(self.playback_job)
            self.schedule_playback()

    def first(self):
        self.go(0)

    def previous(self):
        self.go(self.index - 1)

    def next(self):
        self.go(self.index + 1)

    def last(self):
        self.go(len(self.lesson.moves))

    def refresh(self):
        board = self.lesson.board(self.index)
        playable = self.progress is not None and not self.progress.finished()
        legal = {}
        if self.selected is not None and playable:
            legal = {}
            for item_move in board.legal_moves(self.selected):
                legal[item_move.end] = board.captured(item_move) != "."
        if self.index:
            last = self.lesson.moves[self.index - 1]
        else:
            last = None
        if self.progress:
            flipped = self.progress.side == "b"
        else:
            flipped = self.lesson.board(0).turn == "b"
        self.board.set(
            board.cells,
            flipped,
            self.selected,
            legal,
            last,
            board.kings[board.turn] if board.in_check() else None,
        )
        arrows = []
        if playable:
            move = self.progress.expected()
            arrows.append(
                "Y" + square_name(move.start) + square_name(move.end)
            )
        self.board.set_annotations(arrows)
        self.moves.display(
            self.rows, self.index, self.index + 1 if playable else None
        )
        if self.index:
            self.tag.configure(
                text=f"After {self.lesson.captions[self.index - 1]}"
            )
        else:
            self.tag.configure(text="Starting position")
        self.start_board.enable(not self.progress and self.index > 0)
        self.back_move.enable(not self.progress and self.index > 0)
        self.next_move.enable(
            not self.progress and self.index < len(self.lesson.moves)
        )
        self.end_board.enable(
            not self.progress and self.index < len(self.lesson.moves)
        )
        has_entry = bool(self.visible_entries)
        self.use_position.enable(has_entry and not playable)
        self.play_button.enable(has_entry)
        self.watch_button.enable(has_entry and bool(self.lesson.moves))
        self.watch_button.configure(
            text="Pause autoplay" if self.playing else "Autoplay line"
        )
        if playable:
            caption = self.lesson.captions[self.index]
            message = f"Play {caption} on the board."
        elif self.progress:
            message = "Line completed. Stop guide to browse this position."
        else:
            message = self.lesson.description
        self.detail.configure(text=message)

    def stop(self):
        self.progress = None
        self.play_button.configure(text="Play guide")
        self.selected = None

    def play(self):
        self.stop_playback()
        if self.progress:
            self.stop()
        else:
            if self.group.get() in OPENING_GROUPS:
                if self.side.get() == "White":
                    side = "w"
                else:
                    side = "b"
            elif self.lesson.title == "En passant":
                side = "w"
            else:
                side = self.lesson.board(0).turn
            self.progress = GuideProgress(self.lesson, side)
            self.index = self.progress.index
            self.play_button.configure(text="Stop guide")
            self.board.focus_set()
        self.refresh()

    def tap(self, square):
        if self.progress is None or self.progress.finished():
            return
        board = self.lesson.board(self.index)
        if color(board.at(square)) == board.turn:
            if square != self.selected:
                self.selected = square
            else:
                self.selected = None
            self.refresh()
        elif self.selected is not None:
            self.drag(self.selected, square)

    def drag(self, start, end):
        if self.progress is None or self.progress.finished():
            return
        board = self.lesson.board(self.index)
        targets = []
        for item_move in board.legal_moves(start):
            if item_move.end == end:
                targets.append(item_move)
        if not targets:
            self.app.status(
                "Choose a legal square for that piece.", error=True
            )
            return
        move = targets[0]
        if move.promotion:
            kind = promotion(self.app, board.turn)
            if not kind:
                return
            move = next(item for item in targets if item.promotion == kind)
        if self.progress.play(move):
            self.index = self.progress.index
            self.selected = None
            self.refresh()
            self.app.sound("move")
        else:
            self.app.status(
                "That move is legal. Follow the move shown in the guide."
            )

    def start_from(self):
        self.stop_playback()
        board = self.lesson.board(self.index)
        state = (
            self.group.get(),
            self.selected_entry,
            self.index,
            self.side.get(),
            self.query.get(),
        )
        self.app.guide_start(
            board.fen(),
            self.lesson.heading(),
            lambda: GuidePage(self.app, state),
        )
