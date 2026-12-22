import tkinter as tk
from sys import platform
from tkinter import ttk
from ui.typefaces import SERIF, SANS, FIXED

INK = "#e7d9bc"
CHROME = "#eee4cb"
PANEL = "#f4ead3"
PANEL_UP = "#e3d1ad"
EDGE = "#a8895d"
GOLD = "#6d3f22"
BONE = "#241b12"
MUTED = "#5d4936"
RED = "#79462c"
RED_HOVER = "#955e3e"
INDIGO = "#253747"
PAPER = "#e9ddc3"
PAPER_HOVER = "#e1cfab"
PAPER_LINE = "#cdbc97"
PAPER_INK = "#332820"
PAPER_SECONDARY = "#655242"
FADED = "#817760"
DANGER = "#671e26"
TITLE = (SERIF, 27, "bold")
BODY = (SANS, 11)
SMALL = (SANS, 10)
MONO = (FIXED, 11)
DISPLAY = (SERIF, 47, "normal")


def configure(root):
    root.configure(background=INK)
    root.option_add("*Font", BODY)
    root.option_add("*Entry*Foreground", BONE)
    root.option_add("*Entry*Background", CHROME)
    root.option_add("*Entry*insertBackground", BONE)
    root.option_add("*Listbox*Background", CHROME)
    root.option_add("*Listbox*Foreground", BONE)
    root.option_add("*Listbox*selectBackground", RED)
    root.option_add("*Listbox*selectForeground", "#ffffff")
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(
        "Kage.TCombobox",
        fieldbackground=CHROME,
        background=PANEL_UP,
        foreground=BONE,
        arrowcolor=GOLD,
        bordercolor=EDGE,
        insertcolor=BONE,
        padding=6,
    )
    style.map(
        "Kage.TCombobox",
        fieldbackground=[("readonly", PANEL_UP)],
        foreground=[("readonly", BONE)],
        selectbackground=[("readonly", PANEL_UP)],
        selectforeground=[("readonly", BONE)],
    )
    style.configure(
        "Kage.Vertical.TScrollbar",
        background=PANEL_UP,
        troughcolor=CHROME,
        bordercolor=EDGE,
        arrowcolor=GOLD,
        darkcolor=PANEL_UP,
        lightcolor=PANEL_UP,
    )


def frame(parent, bg=INK, **kwargs):
    return tk.Frame(parent, bg=bg, **kwargs)


def label(parent, text, font=BODY, fg=BONE, bg=None, **kwargs):
    return tk.Label(
        parent,
        text=text,
        font=font,
        fg=fg,
        bg=bg or parent.cget("bg"),
        **kwargs
    )


def line(parent, color=EDGE):
    return frame(parent, color, height=1)


def entry(parent, variable=None, width=28):
    return tk.Entry(
        parent,
        textvariable=variable,
        width=width,
        relief="flat",
        bd=6,
        highlightthickness=1,
        highlightbackground=EDGE,
        highlightcolor=GOLD,
    )


class Button(tk.Label):
    def __init__(
        self,
        parent,
        text,
        action,
        accent=False,
        compact=False,
        width=0,
        kind=None,
    ):
        styles = {
            "primary": (RED, RED_HOVER, "#fff4dd", "#a55340"),
            "plain": (PANEL_UP, "#d6be94", BONE, EDGE),
            "quiet": (parent.cget("bg"), "#dcc49d", MUTED, parent.cget("bg")),
            "paper": (PAPER, PAPER_HOVER, PAPER_INK, PAPER_LINE),
            "gold": ("#d4ba88", "#e7c999", "#2b2018", "#9b774f"),
            "danger": (DANGER, "#84303a", "#f3d8cb", "#9c5560"),
        }
        self.kind = kind or ("primary" if accent else "plain")
        self.idle, self.over, self.ink, self.border = styles[self.kind]
        self.action = action
        self.enabled = True
        super().__init__(
            parent,
            text=text,
            bg=self.idle,
            fg=self.ink,
            font=SMALL if compact else BODY,
            padx=11 if compact else 18,
            pady=5 if compact else 9,
            width=width,
            cursor="hand2",
            relief="flat" if self.kind == "quiet" else "raised",
            borderwidth=0 if self.kind == "quiet" else 1,
            highlightthickness=1,
            highlightbackground=self.border,
            highlightcolor=GOLD,
            takefocus=True,
        )
        self.bind("<Enter>", self.enter)
        self.bind("<Leave>", self.leave)
        self.bind("<Button-1>", self.focus_click)
        self.bind("<ButtonRelease-1>", self.click)
        self.bind("<Return>", self.invoke)
        self.bind("<space>", self.invoke)

    def enable(self, allowed):
        allowed = bool(allowed)
        if self.enabled != allowed:
            self.enabled = allowed
            self.configure(
                fg=self.ink if allowed else FADED,
                bg=self.idle,
                cursor="hand2" if allowed else "arrow",
                takefocus=allowed,
            )

    def enter(self, event):
        if self.enabled:
            self.configure(bg=self.over)

    def leave(self, event):
        self.configure(
            bg=self.idle, relief="flat" if self.kind == "quiet" else "raised"
        )

    def focus_click(self, event):
        if self.enabled:
            self.focus_set()
            if self.kind != "quiet":
                self.configure(relief="sunken")

    def click(self, event):
        if self.kind != "quiet":
            self.configure(relief="raised")
        if (
            0 <= event.x < self.winfo_width()
            and 0 <= event.y < self.winfo_height()
        ):
            self.invoke()

    def invoke(self, event=None):
        if self.enabled:
            self.action()
        return "break"


def button(
    parent, text, action, accent=False, compact=False, kind=None, **pack
):
    widget = Button(parent, text, action, accent, compact, kind=kind)
    widget.pack(**pack)
    return widget


def combo(parent, value, options, width=23):
    return ttk.Combobox(
        parent,
        textvariable=value,
        values=options,
        width=width,
        state="readonly",
        style="Kage.TCombobox",
    )


def check(parent, text, value, action=None):
    bg = parent.cget("bg")
    return tk.Checkbutton(
        parent,
        text=text,
        variable=value,
        command=action,
        anchor="w",
        font=SMALL,
        bg=bg,
        fg=BONE,
        activebackground=bg,
        activeforeground=GOLD,
        selectcolor=PANEL_UP,
        highlightbackground=EDGE,
        highlightcolor=GOLD,
        padx=3,
        pady=2,
    )


class ScrollRail(tk.Canvas):
    def __init__(self, parent):
        super().__init__(
            parent,
            width=12,
            height=1,
            bg=PANEL_UP,
            bd=0,
            highlightthickness=0,
            takefocus=False,
        )
        self.first, self.last = 0.0, 1.0
        self.target = None
        self.offset = None
        self.bind("<Configure>", self.paint)
        self.bind("<ButtonPress-1>", self.press)
        self.bind("<B1-Motion>", self.drag)
        self.bind("<ButtonRelease-1>", self.release)

    def set(self, first, last):
        self.first, self.last = float(first), float(last)
        self.paint()

    def boundaries(self):
        height = max(1, self.winfo_height() - 4)
        thumb = min(height, max(13, (self.last - self.first) * height))
        denominator = 1 - self.last + self.first
        top = 2
        if denominator > 0:
            top += (height - thumb) * self.first / denominator
        return top, thumb, height

    def paint(self, event=None):
        self.delete("rail")
        top, thumb, height = self.boundaries()
        if self.last - self.first < 0.999:
            self.create_rectangle(
                3,
                top,
                9,
                top + thumb,
                fill=GOLD if self.offset is not None else "#86704d",
                width=0,
                tags="rail",
            )

    def press(self, event):
        if self.target is None or self.last - self.first >= 0.999:
            return
        top, thumb, height = self.boundaries()
        if top <= event.y <= top + thumb:
            self.offset = event.y - top
            self.paint()
        elif event.y < top:
            self.target.yview_scroll(-1, "pages")
        else:
            self.target.yview_scroll(1, "pages")

    def drag(self, event):
        if self.offset is None or self.target is None:
            return
        top, thumb, height = self.boundaries()
        visible = self.last - self.first
        fraction = (event.y - self.offset - 2) / max(1, height - thumb)
        self.target.yview_moveto(max(0, min(1, fraction)) * (1 - visible))

    def release(self, event):
        self.offset = None
        self.paint()


def list_widget(parent, height=15, width=28):
    wrap = frame(
        parent, CHROME, highlightthickness=1, highlightbackground=EDGE
    )
    scroll = ScrollRail(wrap)
    rows = tk.Listbox(
        wrap,
        height=height,
        width=width,
        bd=0,
        highlightthickness=0,
        font=SMALL,
        activestyle="none",
        exportselection=False,
        yscrollcommand=scroll.set,
    )
    scroll.target = rows
    scroll.pack(side="right", fill="y")
    rows.pack(side="left", fill="both", expand=True)
    return wrap, rows


def text_widget(parent, height=12):
    wrap = frame(
        parent, CHROME, highlightthickness=1, highlightbackground=EDGE
    )
    scroll = ScrollRail(wrap)
    text = tk.Text(
        wrap,
        undo=True,
        height=height,
        bg=CHROME,
        fg=BONE,
        font=MONO,
        insertbackground=BONE,
        selectbackground=RED,
        wrap="word",
        padx=14,
        pady=12,
        bd=0,
        highlightthickness=0,
        yscrollcommand=scroll.set,
    )
    scroll.target = text
    scroll.pack(side="right", fill="y")
    text.pack(side="left", fill="both", expand=True)
    return wrap, text


def row_label(parent, name, control):
    caption = label(parent, name, font=SMALL, fg=MUTED, anchor="w", width=19)
    caption.pack(side="left", padx=(0, 10))
    control.pack(side="left", fill="x", expand=True)


def seigaiha(canvas, width, height, ink, size=42):
    for row in range(0, height // (size // 3) + 2):
        y = row * (size // 3)
        if row % 2:
            offset = size // 2
        else:
            offset = 0
        for x in range(-size + offset, width + size, size):
            for radius in (size // 2, size // 2 - 5, size // 2 - 10):
                canvas.create_arc(
                    x - radius,
                    y - radius,
                    x + radius,
                    y + radius,
                    start=0,
                    extent=180,
                    style="arc",
                    outline=ink,
                )
