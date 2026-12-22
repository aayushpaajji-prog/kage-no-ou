
from PIL import Image, ImageTk
from tkinter import font as tkfont

from ui.style import BONE, SANS, Button
from ui.wood_surface import carved_button, wood_grain

class WoodButton(Button):
    def __init__(
        self,
        parent,
        art,
        text,
        action,
        material="nav",
        compact=False,
        min_width=88,
        fill_space=False,
        anchor="center",
    ):
        super().__init__(parent, text, action, compact=compact, kind="plain")
        self.art = art
        self.grain = wood_grain(art)
        self.material = material
        self.min_width = min_width
        self.fill_space = fill_space
        self.content_anchor = anchor
        self.compact = compact
        self.marked = False
        self.hovered = False
        self.pressed = False
        self.images = {}
        self.active_photo = None
        self.button_font = (SANS, 10 if compact else 13, "bold")
        self.configure(
            font=self.button_font,
            fg=BONE,
            padx=0,
            pady=0,
            borderwidth=0,
            highlightthickness=0,
            compound="none",
            bg=parent.cget("bg"),
        )
        self.bind("<Configure>", self.on_resize)
        self.bind("<FocusIn>", self.on_resize)
        self.bind("<FocusOut>", self.on_resize)
        self.paint()

    def size(self):
        text_width = tkfont.Font(root=self, font=self.button_font).measure(
            self.cget("text")
        )
        width = max(self.min_width, text_width + 30)
        if self.fill_space:
            candidate = self.winfo_width()
            if candidate >= 35:
                width = max(width, candidate)
        return width, 34 if self.compact else 49

    def state(self):
        if self.pressed:
            return "down"
        if self.marked or self.focus_get() is self:
            return "active"
        if self.hovered:
            return "hover"
        return "idle"

    def paint(self):
        width, height = self.size()
        state = self.state()
        key = width, height, state, self.cget("text")
        if key not in self.images:
            if len(self.images) >= 12:
                self.images.clear()
            surround = Image.new("RGB", (width, height), self.master.cget("bg"))
            texture = carved_button(
                surround, self.grain, self.cget("text"), state,
                stronger=self.material == "red",
            )
            self.images[key] = ImageTk.PhotoImage(
                texture, master=self.art.root
            )
        self.active_photo = self.images[key]
        if self.cget("image") != str(self.active_photo):
            self.configure(image=self.active_photo)

    def on_resize(self, event=None):
        self.paint()

    def select(self, active):
        if self.marked != bool(active):
            self.marked = bool(active)
            self.paint()

    def enter(self, event):
        self.hovered = True
        self.paint()

    def leave(self, event):
        self.hovered = False
        self.pressed = False
        self.paint()

    def focus_click(self, event):
        if self.enabled:
            self.focus_set()
            self.pressed = True
            self.paint()

    def click(self, event):
        self.pressed = False
        self.paint()
        super().click(event)


def plank(
    parent,
    art,
    text,
    action,
    material="nav",
    compact=False,
    minimum=88,
    **pack
):
    widget = WoodButton(
        parent,
        art,
        text,
        action,
        material,
        compact,
        minimum,
        fill_space=pack.get("fill") == "x",
    )
    widget.pack(**pack)
    return widget
