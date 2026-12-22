
from pathlib import Path

from PIL import Image, ImageColor, ImageTk, ImageOps

from profiles import BOARDS

ASSETS = Path(__file__).resolve().parents[1] / "assets"
BOARD_IMAGES = {
    BOARDS[0]: "boards/Light-Wood.png",
    BOARDS[1]: "boards/Classic-Blue.png",
    BOARDS[2]: "boards/Rosewood.png",
}
PIECE_NAMES = {
    "K": "King", "Q": "Queen", "R": "Rook",
    "B": "Bishop", "N": "Knight", "P": "Pawn",
}


class Art:
    def __init__(self, root):
        self.root = root
        self.sources = {}
        self.cached = {}

    def source(self, path):
        if path not in self.sources:
            with Image.open(ASSETS / path) as image:
                self.sources[path] = image.copy()
        return self.sources[path]

    def remember(self, key, image):
        if len(self.cached) >= 420:
            oldest = next(iter(self.cached))
            self.cached.pop(oldest)
        photo = ImageTk.PhotoImage(image, master=self.root)
        self.cached[key] = photo
        return photo

    def picture(self, path, width, height, cover=False):
        width = max(1, int(width))
        height = max(1, int(height))
        key = path, width, height, cover
        if key in self.cached:
            return self.cached[key]
        source = self.source(path)
        if cover:
            picture = ImageOps.fit(
                source, (width, height), method=Image.Resampling.LANCZOS
            )
        else:
            picture = source.resize((width, height), Image.Resampling.LANCZOS)
        return self.remember(key, picture)

    def board(self, theme, side):
        key = "board", theme, side
        if key in self.cached:
            return self.cached[key]
        source = self.source(BOARD_IMAGES[theme])
       
        bounds = source.getbbox()
        trimmed = source.crop(bounds)
        picture = trimmed.resize((side, side), Image.Resampling.LANCZOS)
        return self.remember(key, picture)

    def shade(self, fill, side, opacity):
        key = "shade", fill, side, opacity
        if key in self.cached:
            return self.cached[key]
        red, green, blue = ImageColor.getrgb(fill)
        picture = Image.new("RGBA", (side, side), (red, green, blue, opacity))
        return self.remember(key, picture)

    def piece(self, piece, height, theme):
        if piece.isupper():
            side = "White"
        else:
            side = "Black"
        if theme == "Wood Staunton":
            style = "wood"
        else:
            style = "basic"
        name = PIECE_NAMES[piece.upper()]
        path = f"pieces/{style}/{side}-{name}.png"
        original = self.source(path)
        width = max(1, round(height * original.width / original.height))
        return self.picture(path, width, height)
