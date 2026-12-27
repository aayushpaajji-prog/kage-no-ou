from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

from ui.typefaces import ASSET_FONTS

PRINT = "backgrounds/kanbara.jpg"
WOOD = "boards/Light-Wood.png"
BRUSH_FONT = ASSET_FONTS / "YujiSyuku-Regular.ttf"


def wood_grain(art):
    board = art.source(WOOD)
    tile_width = board.width // 8
    tile_height = board.height // 8
    return board.crop(
        (tile_width + 8, 12, 2 * tile_width - 8, tile_height - 8)
    ).convert("RGB")


def carved_button(surround, texture, title, state, stronger=False):
    width, height = surround.size
    short = height < 43
    base = 5 if short else 8
    radius = max(7, min(17, height // 3))
    rectangle = (3, 3, width - 4, height - base)
    face = (5, 5, width - 6, height - base - 3)
    result = surround.copy()
    painter = ImageDraw.Draw(result)
    painter.rounded_rectangle(
        (4, 6, width - 3, height - 3), radius=radius, fill="#59412b"
    )
    painter.rounded_rectangle(rectangle, radius=radius, fill="#4b2b16")
    grain = ImageOps.fit(texture, (width, height), method=Image.Resampling.LANCZOS)
    tint = "#c69054" if stronger else "#bc8247"
    stain = Image.new("RGB", grain.size, tint)
    surface = Image.blend(grain, stain, 0.42)
    if state == "hover":
        surface = ImageEnhance.Brightness(surface).enhance(1.13)
    elif state == "down":
        surface = ImageEnhance.Brightness(surface).enhance(0.89)

    mask = Image.new("L", grain.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(face, radius=radius - 2, fill=255)
    result.paste(surface, (0, 0), mask)
    painter.rounded_rectangle(
        face, radius=radius - 2, outline="#d7b07b", width=1
    )
    if state == "active":
        painter.rounded_rectangle(
            rectangle, radius=radius, outline="#ffdf97", width=2
        )

    size = max(13, height // 2)
    font = ImageFont.truetype(str(BRUSH_FONT), size)
    while size > 9 and painter.textlength(title, font=font) > width - 22:
        size -= 1
        font = ImageFont.truetype(str(BRUSH_FONT), size)
    centre = (width // 2, (face[1] + face[3]) // 2 + 2)
    painter.text(
        (centre[0], centre[1] + 1), title, font=font, fill="#e2b47a", anchor="mm"
    )
    painter.text(centre, title, font=font, fill="#341c0c", anchor="mm")
    return result
