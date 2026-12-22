

import tkinter as tk

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageTk

from ui.style import Button
from ui.typefaces import TITLE_TEXT
from ui.wood_surface import BRUSH_FONT, PRINT, carved_button, wood_grain

def print_background(source, width, height):
    print_image = ImageOps.fit(
        source.convert("RGB"), (width, height),
        method=Image.Resampling.LANCZOS, centering=(0.47, 0.47),
    )
    
    wash = Image.new("L", (width, height), 0)
    brush = ImageDraw.Draw(wash)
    brush.ellipse(
        (width * .13, height * .16, width * .87, height * .67), fill=135
    )
    wash = wash.filter(ImageFilter.GaussianBlur(max(16, height // 11)))
    paper = Image.new("RGB", (width, height), "#f3e8cd")
    return Image.composite(paper, print_image, wash)


def paint_title(image):
    width, height = image.size
    size = min(122, max(78, width // 10))
    font = ImageFont.truetype(str(BRUSH_FONT), size)
    letters = TITLE_TEXT.replace("Ō", "O")
    left, top, right, bottom = font.getbbox(letters, anchor="ls")
    x = round(width / 2 - (left + right) / 2)
    baseline = round(height * 0.43 - (top + bottom) / 2)
    ink = "#12100c"
    painter = ImageDraw.Draw(image)
    painter.text((x, baseline), letters, font=font, fill=ink, anchor="ls")

    # This edition of the font lacks Ō. Set the macron above its matching O.
    o_left, o_top, o_right, _ = font.getbbox("O", anchor="ls")
    o_start = x + painter.textlength(letters[:-1], font=font)
    o_centre = o_start + (o_left + o_right) / 2
    macron_half = (o_right - o_left) * 0.22
    macron_y = round(baseline + o_top - size * 0.09)
    painter.line(
        (round(o_centre - macron_half), macron_y,
         round(o_centre + macron_half), macron_y),
        fill=ink, width=max(2, round(size * 0.035)),
    )


class HomeWoodButton(Button):
    def __init__(self, parent, caption, action, texture):
        super().__init__(parent, caption, action, kind="quiet")
        self.texture = texture
        self.photo = None
        self.surround = None
        self.hovered = False
        self.button_pressed = False
        self.configure(
            padx=0, pady=0, borderwidth=0, highlightthickness=0,
            compound="none",
        )
        self.bind("<FocusIn>", self.focus_changed)
        self.bind("<FocusOut>", self.focus_changed)

    def set_surround(self, image):
        self.surround = image
        self.draw_wood()

    def focus_changed(self, event):
        self.draw_wood()

    def enter(self, event):
        self.hovered = True
        self.draw_wood()

    def leave(self, event):
        self.hovered = False
        self.button_pressed = False
        self.draw_wood()

    def focus_click(self, event):
        self.focus_set()
        self.button_pressed = True
        self.draw_wood()

    def click(self, event):
        self.button_pressed = False
        self.draw_wood()
        return super().click(event)

    def draw_wood(self):
        if self.surround is None:
            return
        state = "idle"
        if self.button_pressed:
            state = "down"
        elif self.focus_get() is self:
            state = "active"
        elif self.hovered:
            state = "hover"
        result = carved_button(
            self.surround, self.texture, self.cget("text"), state
        )
        self.photo = ImageTk.PhotoImage(result, master=self)
        self.configure(image=self.photo)


class HomeCanvas(tk.Canvas):
    def __init__(self, parent, app):
        super().__init__(parent, bg="#e6d8b9", highlightthickness=0)
        self.art = app.art
        texture = wood_grain(self.art)
        self.photo = None
        self.background_item = self.create_image(0, 0, anchor="nw")
        self.buttons = []
        for title, action in (
            ("Play", app.play_menu), ("Settings", app.settings), ("Exit", app.close)
        ):
            button = HomeWoodButton(self, title, action, texture)
            window = self.create_window(0, 0, window=button, anchor="nw")
            self.buttons.append((button, window))
        self.bind("<Configure>", self.layout)

    def layout(self, event):
        width = event.width
        height = event.height
        if width < 250 or height < 200:
            return
        image = print_background(self.art.source(PRINT), width, height)
        paint_title(image)
        self.photo = ImageTk.PhotoImage(image, master=self)
        self.itemconfigure(self.background_item, image=self.photo)

        button_width = min(182, width // 5)
        button_height = 63
        gap = 13
        span = 3 * button_width + 2 * gap
        top = round(height * 0.57)
        left = (width - span) // 2
        for button, window in self.buttons:
            self.coords(window, left, top)
            self.itemconfigure(window, width=button_width, height=button_height)
            button.set_surround(image.crop((left, top, left + button_width, top + button_height)))
            left += button_width + gap


def home_view(app):
    page = app.screen("")
    menu = HomeCanvas(page, app)
    menu.pack(fill="both", expand=True)
