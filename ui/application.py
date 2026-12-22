
import gc
import tkinter as tk
from pathlib import Path
from queue import Empty, Queue
from random import Random
from threading import Event, Thread
from time import monotonic

from autoplay import AutoplayPosition, search_budget
from bots import easy_bot, hard_bot, normal_bot
from guide import guide_sections
from match_setup import MatchSetup
from mate_challenge import find_exercise, load_pack
from opening_book import Openings
from practice import auto_goal, choose_random, hard_defence
from profiles import ProfileStore
from ui.art import Art
from ui.dialogs import choices, confirm
from ui.guide_view import GuidePage
from ui.home_view import home_view
from ui.match_options import BotChoices, MatchOptions, PositionSetup
from ui.menus import PlayMenu, Settings
from ui.study_pages import (
    PracticeMenu,
    GoalPage,
    PositionRoutes,
    RecordingsPage,
)
from ui.style import (
    BONE,
    GOLD,
    MUTED,
    SERIF,
    SMALL,
    button,
    configure,
    frame,
    label,
)
from ui.table import LiveTable, RecordingTable

ENGINES = {
    "Ashigaru": (easy_bot, 0.30, 1),
    "Samurai": (normal_bot, 0.80, 4),
    "Shōgun": (hard_bot, 1.45, 18),
}


def search_worker(results, scope, sequence, cancel, work):
    try:
        value = work(cancel)
    except Exception as error:
        if not cancel.is_set():
            results.put((scope, sequence, None, str(error)))
    else:
        if not cancel.is_set():
            results.put((scope, sequence, value, None))


class Application:
    def __init__(self, root, store=None):
        self.root = root
        root.title("Kage no Ō")
        root.geometry(
            f"{min(1120, root.winfo_screenwidth() - 38)}x{min(790, root.winfo_screenheight() - 70)}"
        )
        root.minsize(840, 650)
        configure(root)
        self.art = Art(root)
        self.store = store or ProfileStore()
        self.config = self.store.settings()
        self.openings = Openings()
        self.guides = guide_sections(self.openings)
        self.puzzles = load_pack()
        self.random = Random()
        self.previous_puzzle = None
        self.results = Queue()
        self.work = {}
        self.sequence = 0
        self.closed = False
        self.table = None
        self.prompted = set()
        self.current_page = None
        self.was_collecting = gc.isenabled()
        gc.disable()
        self.last_collection = monotonic()
        self.build_window()
        self.home()
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(55, self.poll)

    def build_window(self):
        self.content = frame(self.root)
        self.content.pack(fill="both", expand=True)
        self.holder = frame(self.content)
        self.holder.pack(fill="both", expand=True)
        self.notice = label(self.content, "", font=SMALL, fg=MUTED, anchor="w")
        icon = (
            Path(__file__).resolve().parents[1]
            / "assets"
            / "backgrounds"
            / "kage.ico"
        )
        if icon.is_file() and tk.TkVersion >= 8.6:
            try:
                self.root.iconbitmap(str(icon))
            except tk.TclError:
                pass

    def screen(self, title, back=None, compact=False):
        self.cancel("study")
        if self.table:
            self.table.autoplay.stop()
            self.table.cancel_search()
        self.table = None
        if title:
            self.holder.pack_configure(padx=13, pady=(9, 0))
            self.notice.pack(fill="x", padx=15, pady=(0, 6))
        else:
            self.notice.pack_forget()
            self.holder.pack_configure(padx=0, pady=0)
        self.root.unbind("<Escape>")
        for child in self.holder.winfo_children():
            child.destroy()
        self.status("")
        if back:
            strip = frame(self.holder)
            strip.pack(fill="x", pady=(1, 2))
            button(
                strip, "‹  Back", back, kind="quiet", compact=True, side="left"
            )
            if not compact:
                caption = label(strip, title, font=(SERIF, 15), fg=BONE)
                caption.pack(side="left", padx=12)

            def go_back(event):
                back()

            self.root.bind("<Escape>", go_back)
        self.current_page = frame(self.holder)
        self.current_page.pack(fill="both", expand=True)
        return self.current_page

    def status(self, text, error=False):
        if error:
            text_colour = "#932b20"
        else:
            text_colour = MUTED
        self.notice.configure(text=text, fg=text_colour)

    def sound(self, name):
        if not self.config["sound"]:
            return
        try:
            import winsound

            path = (
                Path(__file__).resolve().parents[1]
                / "assets"
                / "sounds"
                / (name + ".wav")
            )
            if path.is_file():
                winsound.PlaySound(
                    str(path), winsound.SND_FILENAME | winsound.SND_ASYNC
                )
        except (ImportError, RuntimeError):
            pass

    def home(self):
        home_view(self)

    def play_menu(self):
        PlayMenu(self)

    def settings(self):
        Settings(self, self.home)

    def local_match(self):
        self.match_options(MatchSetup("Local"), self.play_menu)

    def choose_bot(self, position=None, back=None):
        BotChoices(self, position, back or self.play_menu)

    def match_options(self, plan, back):
        MatchOptions(self, plan, back)

    def position_setup(self, plan, back):
        PositionSetup(self, plan, back)

    def guide(self):
        return GuidePage(self)

    def guide_start(self, fen, heading, back=None):
        PositionRoutes(self, fen, heading, back or self.guide)

    def practice_menu(self):
        PracticeMenu(self)

    def random_practice(self):
        goal = choose_random(self.puzzles, self.previous_puzzle, self.random)
        self.previous_puzzle = goal.exercise.id
        GoalPage(self, goal)

    def custom_practice(self, fen=None, back=None):
        if fen:
            source = MatchSetup("Local", position=fen)
        else:
            source = None
        editor = PositionSetup(
            self, source, back or self.practice_menu, training=True
        )
        return editor

    def verify_practice(self, fen, callback):
        self.status(
            "Checking the legal replies for a forced mate in up to three moves…"
        )

        def work(cancel):
            try:
                return find_exercise(
                    fen, maximum=3, cancel=cancel, seconds=4.0
                )
            except TimeoutError as error:
                raise ValueError(
                    "The search ran out of time. Try a simpler board or a random puzzle."
                ) from error

        def found(result, error):
            if error:
                callback(None, error)
            else:
                callback(
                    result,
                    "No forced mate in up to three moves was found. Edit the position or try a random puzzle.",
                )

        self.launch("study", work, found)

    def start_practice(self, exercise):
        GoalPage(self, auto_goal(exercise, self.random))

    def start(self, game, goal=None, back=None):
        match = LiveTable(self, game, goal, back or self.play_menu)
        self.table = match
        game.clock.resume()
        if goal and game.board.turn == game.human:
            goal.begin()
        match.refresh()
        self.queue_bot()

    def recordings(self):
        RecordingsPage(self)

    def replay(self, game, back=None):
        RecordingTable(self, game, back or self.recordings)

    def finish(self, table):
        game = table.game
        if (
            self.table is not table
            or not game.over
            or game.id in self.prompted
        ):
            return
        self.prompted.add(game.id)
        table.autoplay.stop()
        table.cancel_search()
        table.refresh()
        self.sound("end")
        saved = False
        error = None
        recording_choices = (("Save recording", True), ("Don't save", False))
        while True:
            explanation = game.reason + " · " + game.result
            if error:
                explanation += "\n" + error
            wants_recording = choices(
                self,
                "Save match recording?",
                explanation,
                recording_choices,
            )
            if not wants_recording:
                break
            try:
                self.store.save_recording(game)
            except (OSError, ValueError) as problem:
                error = "Could not save the recording. " + str(problem)
            else:
                saved = True
                break
        if not self.closed and self.table is table:
            table.finished(saved)

    def cancel(self, scope):
        pending = self.work.pop(scope, None)
        if pending:
            pending[1].set()

    def launch(self, scope, work, callback):
        self.cancel(scope)
        self.sequence += 1
        sequence, cancel = self.sequence, Event()
        self.work[scope] = (sequence, cancel, callback)
        Thread(
            target=search_worker,
            args=(self.results, scope, sequence, cancel, work),
            daemon=True,
        ).start()

    def queue_bot(self):
        table = self.table
        if not table or table.thinking or table.paused or table.choosing:
            return
        if table.autoplay.enabled and table.review is not None:
            return
        playing_for_you = table.autoplay.active_for_player()
        if not table.game.bot_turn() and not playing_for_you:
            return
        game = table.game
        if table.expired() or table.autoplay.wait_for_board():
            return
        requested_goal = None
        if playing_for_you:
            requested_goal = table.goal
        position = AutoplayPosition(game, requested_goal)
        table.thinking = True
        table.thinking_for_you = playing_for_you
        table.refresh()
        board = position.board
        counts = position.counts
        engine, seconds, depth = ENGINES[game.level]
        seconds = search_budget(seconds, game.clock.time_left(board.turn))
        seed = self.random.randrange(1_000_000_000)
        goal = table.goal
        defender = goal is not None
        human = game.human
        if goal:
            turns = goal.remaining_moves()
        else:
            turns = None

        def work(cancel):
            if playing_for_you:
                return position.choose(cancel)
            if defender:
                return hard_defence(
                    board, human, turns, seconds, cancel, counts
                )
            return engine.choose(board, seconds, cancel, counts, seed, depth)

        def ready(decision, error):
            if self.table is not table or table.paused:
                return
            table.thinking = table.thinking_for_you = False
            if not position.matches(game) or table.expired():
                return
            if playing_for_you and not table.autoplay.active_for_player():
                table.refresh()
                return
            if error:
                table.pause()
                self.status(
                    "The bot could not complete its search. Resume to retry. "
                    + error,
                    True,
                )
                return
            if decision and decision.claim and game.claim(decision.move):
                self.finish(table)
                return
            legal = game.board.legal_moves()
            if legal:
                if decision and decision.move in legal:
                    selected_move = decision.move
                else:
                    selected_move = legal[0]
                table.make_move(selected_move)
                if playing_for_you and decision and not game.over:
                    self.status(decision.detail)

        self.launch("bot", work, ready)

    def poll(self):
        if self.closed:
            return
        table = self.table
        if table and not table.paused and not table.game.over:
            if not table.expired():
                table.refresh_clocks()
        while not self.closed:
            try:
                scope, sequence, value, error = self.results.get_nowait()
            except Empty:
                break
            pending = self.work.get(scope)
            if pending and pending[0] == sequence:
                if scope == "bot" and self.table and self.table.choosing:
                    self.results.put((scope, sequence, value, error))
                    break
                del self.work[scope]
                pending[2](value, error)
        if not self.closed:
            if monotonic() - self.last_collection > 8:
                gc.collect()
                self.last_collection = monotonic()
            self.root.after(55, self.poll)

    def close(self):
        if self.closed:
            return
        if self.table and not self.table.game.over:
            if not self.table.confirm_leave():
                return
        if self.table:
            self.table.autoplay.stop()
        self.closed = True
        self.cancel("bot")
        self.cancel("study")
        self.root.destroy()
        gc.collect()
        if self.was_collecting:
            gc.enable()
