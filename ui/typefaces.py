import ctypes
from ctypes.util import find_library
from pathlib import Path
import sys

ASSET_FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
HEADLINE = "Yuji Syuku"
TITLE_TEXT = "Kage no Ō"
SERIF = HEADLINE
SANS = HEADLINE
FIXED = "DM Mono"


def load_fonts():
    paths = sorted(ASSET_FONTS.glob("*.ttf"))
    if sys.platform == "win32":
        try:
            register = ctypes.WinDLL("gdi32").AddFontResourceExW
            register.argtypes = [
                ctypes.c_wchar_p,
                ctypes.c_uint,
                ctypes.c_void_p,
            ]
            register.restype = ctypes.c_int
            process_only = 0x10
            registered_fonts = 0
            for path in paths:
                path_text = str(path)
                registered_fonts += register(path_text, process_only, None)
            return registered_fonts
        except (AttributeError, OSError):
            return 0
    library = find_library("fontconfig")
    if not library:
        return 0
    try:
        fontconfig = ctypes.CDLL(library)
        register = fontconfig.FcConfigAppFontAddFile
        register.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        register.restype = ctypes.c_int
        registered_fonts = 0
        for path in paths:
            font_path = bytes(path)
            registered_fonts += register(None, font_path)
        return registered_fonts
    except (AttributeError, OSError):
        return 0
