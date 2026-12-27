import tkinter as tk

from ui.style import INK, PANEL, EDGE, GOLD, BONE, MUTED, TITLE, SMALL
from ui.style import Button, frame, label, line, button, list_widget


class PanelDialog(tk.Toplevel):
    def __init__(self, app, heading, note=""):
        super().__init__(app.root)
        self.app = app
        self.result = None
        self.withdraw()
        self.title(heading + " · Kage no Ō")
        self.configure(bg=INK)
        self.transient(app.root)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.bind("<Escape>", self.escape)
        shell = frame(
            self, PANEL, highlightthickness=1, highlightbackground=EDGE
        )
        shell.pack(fill="both", expand=True, padx=7, pady=7)
        self.body = frame(shell, PANEL)
        self.body.pack(fill="both", expand=True, padx=23, pady=20)
        caption = label(self.body, heading, font=TITLE, anchor="w")
        caption.pack(fill="x")
        if note:
            caption = label(
                self.body,
                note,
                font=SMALL,
                fg=MUTED,
                anchor="w",
                justify="left",
                wraplength=460,
            )
            caption.pack(fill="x", pady=(7, 13))
        separator = line(self.body)
        separator.pack(fill="x", pady=(3, 13))

    def escape(self, event=None):
        self.destroy()

    def done(self, result):
        self.result = result
        self.destroy()

    def ask(self):
        self.update_idletasks()
        width, height = self.winfo_reqwidth(), self.winfo_reqheight()
        parent = self.app.root
        x = max(0, parent.winfo_rootx() + (parent.winfo_width() - width) // 2)
        y = max(
            0, parent.winfo_rooty() + (parent.winfo_height() - height) // 2
        )
        self.geometry(f"+{x}+{y}")
        self.deiconify()
        self.grab_set()
        self.focus_force()
        self.wait_window()
        return self.result


def choices(app, heading, note, options):
    dialog = PanelDialog(app, heading, note)
    bar = frame(dialog.body, PANEL)
    bar.pack(fill="x")
    for index, (caption, value) in enumerate(options):
        button(
            bar,
            caption,
            bind_result(dialog, value),
            accent=index == 0,
            side="left",
            padx=(0, 7),
        )
    return dialog.ask()


def bind_result(dialog, value):
    def finish():
        dialog.done(value)

    return finish


def confirm(app, heading, note, accept="Confirm"):
    return choices(app, heading, note, ((accept, True), ("Cancel", False)))


def promotion(app, side):
    dialog = PanelDialog(
        app, "Pawn promotion", "Choose the piece that will replace your pawn."
    )
    group = frame(dialog.body, PANEL)
    group.pack(fill="x")
    dialog.icons = []
    for kind, name in (
        ("Q", "Queen"),
        ("R", "Rook"),
        ("B", "Bishop"),
        ("N", "Knight"),
    ):
        tile = Button(
            group,
            name,
            bind_result(dialog, kind),
            accent=kind == "Q",
            compact=True,
        )
        if side == "w":
            piece = kind
        else:
            piece = kind.lower()
        photo = app.art.piece(piece, 52, app.config["pieces"])
        dialog.icons.append(photo)
        tile.configure(image=photo, compound="top", width=78)
        tile.pack(side="left", padx=(0, 6))
        dialog.bind(kind.lower(), bind_key(dialog, kind))
    return dialog.ask()


def bind_key(dialog, value):
    def finish(event=None):
        dialog.done(value)

    return finish


def pick_move(
    app,
    options,
    heading="Claim by intended move",
    note="Select a move that would create a claimable position. The game ends before it is played.",
    accept="Claim selected move",
):
    dialog = PanelDialog(app, heading, note)
    wrap, rows = list_widget(dialog.body, height=min(8, len(options)))
    wrap.pack(fill="both", expand=True, pady=(0, 10))
    for caption, move in options:
        rows.insert("end", caption)
    rows.selection_set(0)

    def choose(event=None):
        chosen = rows.curselection()
        if chosen:
            dialog.done(options[chosen[0]][1])

    rows.bind("<Double-Button-1>", choose)
    rows.bind("<Return>", choose)
    button(dialog.body, accept, choose, True, side="left")
    button(dialog.body, "Cancel", dialog.destroy, side="left", padx=8)
    return dialog.ask()
