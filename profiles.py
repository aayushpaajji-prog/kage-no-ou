
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from game import Game
from notation import RESULTS

BOARDS = ("Light wood", "Classic blue", "Rosewood")
PIECES = ("Wood Staunton", "Classic Staunton")
OLD_BOARDS = {
    "Hinoki & walnut": "Light wood",
    "Washi & indigo": "Classic blue",
    "Pale ash & lacquer": "Rosewood",
}
OLD_PIECES = {
    "Court & castle": "Wood Staunton",
    "Classic": "Classic Staunton",
}

DEFAULTS = {
    "board": BOARDS[0],
    "pieces": PIECES[0],
    "coordinates": True,
    "legal": True,
    "contrast": False,
    "sound": True,
    "speed": 140,
}


def default_folder():
    data = os.environ.get("LOCALAPPDATA")
    return (
        Path(data) if data else Path.home() / ".local" / "share"
    ) / "KageNoOu"


def atomic_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with NamedTemporaryFile(
            "w", dir=path.parent, encoding="utf-8", delete=False
        ) as file:
            temporary = Path(file.name)
            json.dump(
                data, file, ensure_ascii=False, allow_nan=False, indent=2
            )
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def read_json(path):
    if path.stat().st_size > 8_000_000:
        raise ValueError("The recording exceeds the supported size.")
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def clean_settings(existing):
    values = DEFAULTS.copy()
    if not isinstance(existing, dict):
        return values
    for name in values:
        value = existing.get(name)
        if type(value) is type(DEFAULTS[name]):
            values[name] = value
    values["board"] = OLD_BOARDS.get(values["board"], values["board"])
    values["pieces"] = OLD_PIECES.get(values["pieces"], values["pieces"])
    if values["board"] not in BOARDS:
        values["board"] = DEFAULTS["board"]
    if values["pieces"] not in PIECES:
        values["pieces"] = DEFAULTS["pieces"]
    if values["speed"] not in (0, 140, 240):
        values["speed"] = DEFAULTS["speed"]
    return values


def identifier(value):
    if not isinstance(value, str) or len(value) != 32:
        raise ValueError("Invalid recording identifier.")
    if any(letter not in "0123456789abcdef" for letter in value):
        raise ValueError("Invalid recording identifier.")
    return value


class RecordingSummary:
    def __init__(self, data):
        self.id = identifier(data["id"])
        self.white = str(data["names"]["w"])
        self.black = str(data["names"]["b"])
        self.date = str(data.get("finished_at") or data["date"])
        self.result = data["result"]
        if self.result not in RESULTS or self.result == "*":
            raise ValueError("The match has no final result.")
        self.plies = len(data["moves"])
        self.mode = data["mode"]


class ProfileStore:
    def __init__(self, folder=None):
        if folder is not None:
            self.folder = Path(folder)
        else:
            self.folder = default_folder()
        self.recordings = self.folder / "recordings"

    def settings(self):
        for path in (
            self.folder / "simple-preferences.json",
            self.folder / "settings.json",
        ):
            try:
                return clean_settings(read_json(path))
            except (OSError, ValueError):
                continue
        return DEFAULTS.copy()

    def save_settings(self, values):
        atomic_json(
            self.folder / "simple-preferences.json", clean_settings(values)
        )

    def path_to(self, game_id):
        return self.recordings / (identifier(game_id) + ".json")

    def save_recording(self, game):
        if not game.over:
            raise ValueError("A recording can be saved after the match ends.")
        record = game.record()
        atomic_json(self.path_to(game.id), record)

    def load_recording(self, game_id):
        try:
            record = read_json(self.path_to(game_id))
            if record["id"] != game_id:
                raise ValueError("The recording does not match its entry.")
            game = Game.from_record(record)
            if not game.over:
                raise ValueError("The recording has no final result.")
            return game
        except (
            KeyError,
            TypeError,
            AttributeError,
            IndexError,
            RecursionError,
        ) as error:
            raise ValueError("The recording is incomplete.") from error

    def saved_recordings(self):
        items = []
        for path in self.recordings.glob("*.json"):
            try:
                listing = RecordingSummary(read_json(path))
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                continue
            if listing.id == path.stem:
                items.append(listing)
        items.sort(key=recording_date, reverse=True)
        return items


def recording_date(entry):
    return entry.date, entry.id
