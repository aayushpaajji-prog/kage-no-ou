

import json
from pathlib import Path
from unicodedata import normalize, combining

from board import START, read_uci


def search_text(text):
    cleaned = []
    for character in normalize("NFKD", text.casefold()):
        if not combining(character):
            cleaned.append(character if character.isalnum() else " ")
    return " ".join("".join(cleaned).split())


class OpeningEntry:
    def __init__(self, code, title, tokens):
        self.code = code
        self.title = title
        self.tokens = tokens
        self.search = search_text(code + " " + title)
        self.guide = None

    def heading(self):
        return f"{self.code} · {self.title}"

    def open(self):
        if self.guide is None:
            from guide import GuideLine

            moves = []
            for token in self.tokens.split():
                moves.append(read_uci(token))
            self.guide = GuideLine(
                self.title,
                "",
                START,
                moves,
                "Follow the named line, or return to an earlier move to explore your own continuation.",
                note=self.code,
            )
        return self.guide


def opening_entries(path=None):
    if path is None:
        path = Path(__file__).resolve().parent / "data" / "eco_openings.json"
    with path.open(encoding="utf-8") as stream:
        data = json.load(stream)
    entries = []
    for code, name, tokens in data:
        entries.append(OpeningEntry(code, name, tokens))
    return entries
