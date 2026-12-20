"""MemoMario. Run with Python 3.10+ and Tkinter."""
import math
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import textwrap
import time
import tkinter as tk
import tkinter.font as tkfont
import wave
from array import array
from dataclasses import dataclass
from pathlib import Path

WIDTH, HEIGHT = 1040, 720
INK = "#192b4a"
PAPER = "#fff6d9"
GOLD = "#ffcf66"
MINT = "#a4f49c"
SIZE = {"Easy": (4, 3, 60), "Medium": (5, 4, 90), "Hard": (6, 5, 120)}
JUMP_SOUNDS = ("pip", "bram")
DEFAULT_NAMES = ("Player 1", "Player 2")
MAX_NAME_LENGTH = 14
HIDE_TIME = 1.12
REPLY_DELAY = 0.6
DIALOGUE_TIME = 4.8
DICE_UNLOCK_PAIRS = {"Easy": 2, "Medium": 4, "Hard": 5}
DICE_POP_TIME = 0.36
DICE_ROLL_TIME = 1.25
DICE_RESULT_TIME = 2.2
DICE_ROLL_BUTTON = (67, 521, 156, 32)

# For two-line jokes, the observer speaks first and the jumper who missed replies.
# A one-line shared reaction uses BOTH as the speaker.
REACTIONS = (
    ("Ang shunga naman!", "Edi sorry??"),
    ("Mali ka na naman.", "Tao lang."),
    ("Aray mo! Ramdam hanggang kabilang platform.", "Masakit, pero kaya pa."),
    ("Uy, ibang tile 'yon.", "So what."),
    ("Naalala mo ba talaga 'yung card?", "Oo. Ibang card nga lang."),
    ("Bakit parang confident ka pa?", "Confidence lang ang meron."),
    ("Okay ka lang?", "Okay lang 'yan. Sa susunod ulit."),
    ("May plano ka ba?", "Meron. Hanap muna ako ng plano."),
    ("Bawi sa next?", "Wait lang, naglo-loading pa ako."),
    ("MALIIIIIIIIII!",),
    ("Aray mo, bes!", None),
    (None, "Wala kayong nakita."),
    ("Napindot mo na 'yon e!", "Practice round lang 'yon."),
    ("Iba 'yung pinindot mo, boss.", "May sarili kasing desisyon 'tong daliri ko."),
    ("Kanina mo pa hinahanap 'yan.", "Nag-iipon ako ng suspense."),
    ("Seryoso ba 'yan?", "Serious face, random guess."),
    ("Nasa harap mo na nga.", "Akala ko decoration."),
)
SOLO_REACTIONS = (
    "Mali agad!",
    "Ayos plz...",
    "Memory of a fart.",
    "Ganyan ba talaga pag engineering??",
    "Laro gusto, utak ayaw.",
    "Aray mo, brain lag.",
    "Screenshot sana, 'no?",
    "Nag-load ba 'yung memory?",
    "Hulaan pala 'to.",
    "May attendance ba sa maling sagot?",
    "Wait lang, nagre-reboot.",
    "Balik sa basics, boss.",
)
SEEN_PAIR_REACTION = "Nakita mo na, naging bato pa."

# Original side-view couriers. The cap and face are shared across poses.
HEADS = (
    (
        ".....KKKKKK.....",
        "....KLLHHHHK....",
        "...KHHHHHAAHK...",
        "..KHHHRRRRRRRKK.",
        "..KKKKQQSSSKKK..",
        "..KBQSSKSSSSK...",
        "..KBQSSKSSSTKK..",
        "...KBSSSSSTTTTK.",
        "...KKQSSSQQQKK..",
        ".....KSSQQSK....",
        "......KKKKK.....",
    ),
    (
        "......KKKK......",
        ".....KLLHHK.....",
        "....KLHHHHHK....",
        "....KHHHAAHK....",
        "...KHHHRRRRRRKK.",
        "...KKKKQSSSKKK..",
        "...KBQSSKSSSK...",
        "...KBQSSKSSTKK..",
        "....KBSSSTTTTK..",
        "....KKQSSQQKK...",
        "......KSSQSK....",
        ".......KKKK.....",
    ),
)
SPRITES = (
    HEADS[0] + (
        "....KKDHHHDK....",
        "...KHDHDDHDHK...",
        "..KHHDAADDHDHK..",
        "..KWKDDDDDDKWK..",
        "...KVDVDDVDVK...",
        "....KDDKKDDK....",
        "...KBBK..KBBK...",
        "..KBBBK..KBBBBK.",
        "..KKKKK..KKKKKK.",
    ),
    HEADS[1] + (
        ".....KKDHHK.....",
        "....KHDHDDHK....",
        "...KHHDAADHHK...",
        "...KWKDDDDKWK...",
        "....KVDVDDVK....",
        ".....KDDDDK.....",
        ".....KDKKDK.....",
        ".....KDKKDK.....",
        "....KBB..KBBK...",
        "...KBBBK.KBBBBK.",
        "...KKKKK.KKKKKK.",
    ),
)
JUMP_SPRITES = (
    HEADS[0] + (
        "....KKDHHHDK.KK.",
        "...KHDHDDHDKKWK.",
        "...KWDDAADDHWVK.",
        "...KKVDDDDDKKK..",
        "....KKDDDDDK....",
        "......KDDKBK....",
        "....KKDDKBK.....",
        "....KBBKKK......",
        "....KKKK........",
    ),
    HEADS[1] + (
        ".....KKDHHK..KK.",
        "....KHDHDDK.KWK.",
        "...KHHDAADKKWVK.",
        "...KWKDDDDHKKK..",
        "....KVDVDDKK....",
        ".....KDDDK......",
        ".....KDDBBK.....",
        "....KDDBBKK.....",
        "...KBBDKK.......",
        "...KKKKK........",
    ),
)
PALETTES = (
    dict(K="#22203d", H="#e73b3d", L="#ff7668", R="#a82942", A="#ffc168",
         S="#f0a573", T="#ffd38f", Q="#c67458", B="#8b4d37",
         W="#fff3db", V="#8297cf", D="#3554ad"),
    dict(K="#22243c", H="#2daa52", L="#7cdb71", R="#25753d", A="#ffcb6e",
         S="#eea675", T="#ffd697", Q="#bf6c52", B="#815036",
         W="#fff3db", V="#9c86c7", D="#5049a5"),
)
ICONS = (
    ("Star", "#ffbe46", ("....x....", "....x....", "...xxx...", "xxxxxxxxx", ".xxxxxxx.", "..xxxxx..", "..xx.xx..", ".xx...xx.", ".........")),
    ("Cherry", "#ed6175", (".....xxx.", "....xx...", "...x..x..", "..xx..x..", ".xxx.xxx.", "xxxxx.xxx", "xxox.xxxo", ".xx...xx.", ".........")),
    ("Gem", "#55d5ef", ("..xxxxx..", ".xoxoxox.", "xxxxxxxxx", "xxxxxxxxx", ".xxxxxxx.", "..xxxxx..", "...xxx...", "....x....", ".........")),
    ("Bolt", "#f9a63f", ("....xxxx.", "...xxxx..", "..xxxx...", ".xxxxxxx.", "...xxxx..", "..xxxx...", "..xx.....", ".xx......", ".........")),
    ("Bloom", "#ff82ae", ("...xxx...", ".xx...xx.", ".xx...xx.", "...xxx...", ".xxoxoxx.", ".xxoxoxx.", "...xxx...", "....x....", "...xxx...")),
    ("Shell", "#69be89", ("...xxx...", "..xxxxx..", ".xxoxxxx.", "xxxxxxxxx", "xoxoxoxox", "xxxxxxxxx", ".xxxxxxx.", "..xxxxx..", ".........")),
    ("Moon", "#afa3ff", ("...xxxx..", "..xxx....", ".xxx.....", ".xx......", ".xx......", ".xxx...x.", "..xxxxxx.", "...xxxx..", ".........")),
    ("Comet", "#ed8655", ("xx.......", ".xx......", "...x.xxx.", ".x..xxxxx", "...xxoxxx", "..xxxxxxx", "....xxxxx", ".....xxx.", ".........")),
    ("Key", "#d59345", ("..xxxx...", ".xx..xx..", ".xx..xx..", "..xxxx...", "...xx....", "...xxxxx.", "...xx....", "...xxxx..", ".........")),
    ("Kite", "#f87986", ("....x....", "...xxx...", "..xxxxx..", ".xxxoxxx.", "..xxxxx..", "...xxx...", "....x....", "...x.....", "....xx...")),
    ("Leaf", "#36ba91", (".....xxxx", "....xxxxx", "..xxxxoxx", ".xxxxoxxx", ".xxxoxxx.", ".xxoxxx..", ".xxxxx...", "xx.......", "x........")),
    ("Snow", "#68a5f2", ("....x....", ".x..x..x.", "..x.x.x..", "...xxx...", "xxxxxxxxx", "...xxx...", "..x.x.x..", ".x..x..x.", "....x....")),
    ("Flame", "#f06d51", ("....x....", "....xx...", "...xxxx..", "...xxxx..", ".xxxxxxx.", ".xxxoxxx.", "xxxoooxxx", ".xxoooxx.", "..xxxxx..")),
    ("Drop", "#428ddf", ("....x....", "...xxx...", "...xxx...", "..xxxxx..", ".xxxxxxx.", ".xxoxxxx.", ".xxooxxx.", "..xxxxx..", "...xxx...")),
    ("Bell", "#d99c59", ("....x....", "...xxx...", "..xxxxx..", "..xoxxx..", "..xxxxx..", ".xxxxxxx.", "xxxxxxxxx", ".........", "...xxx...")),
)
GLYPHS = {
    "A": "0E11111F111111", "B": "1E11111E11111E", "D": "1E11111111111E",
    "E": "1F10101E10101F", "F": "1F10101E101010", "G": "0F10101711110F",
    "I": "0E04040404040E", "K": "11121418141211", "L": "1010101010101F",
    "N": "11191513111111", "O": "0E11111111110E", "S": "0F10100E01011E",
    "T": "1F040404040404", "U": "1111111111110E", "Y": "11110A04040404",
    "M": "111B1515111111", "a": "00000E011F111F", "e": "00000E111F100F",
    "i": "04000C0404040E", "m": "00001A15151515", "o": "00000E1111110E",
    "r": "00001619101010",
}
# A sleeping ridgeback, with its head at the right and its tail curled behind it.
DINO = (
    "..........................KKK........",
    ".........................KAAK........",
    "...........K.....KK.....KAAAK........",
    "..........KAK...KAAK..KKKKKKKKK......",
    "........K.KAAK.KAAAK.KGLLLGGGGGK.....",
    ".......KAKKKKKKKKKKKKLLLGGGGGGGGK....",
    "......KAAKLLGGGGGGGGKLLGGGKGGGGGGKK..",
    ".KK...KKKGLLGGGGGGGGGGGGGKWGGGGGLGKK.",
    "KGLK..KGLLGGGGGGGSGGGGGGGGGGGGGLGGGK.",
    "KGLKKKGLLGGGGGSSGGGGGSGGGGGGGGKKLGGK.",
    ".KGGGGGGGGGGGGGGGGGGGGGGGGGBGBBBBGGK.",
    "..KKGGGGGGGGGGGKKGGGGGGGGBBBBBBBGK...",
    "....KKKBBBBBBBBGKGGBBBKKKKGGGGKKK....",
    ".......KKKKKKKGGGKGKKKGGGGKKKK.......",
    "..............KKKKKKKKKKKK...........",
)
DINO_COLORS = {
    "K": "#12273e", "A": "#ffbe72", "L": "#90ded1", "G": "#44ab9f",
    "S": "#278879", "B": "#c6efbd", "W": "#f8f4dd",
}

PIPS = {
    1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)],
    4: [(-1, -1), (1, -1), (-1, 1), (1, 1)],
    5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)],
    6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)],
}


# Original eight-bar melody, with two notes per beat. None is a rest.
MUSIC_MELODY = (
    (76, None, 79, 81, 79, 74, 76, None),
    (74, 76, 79, None, 77, 74, 72, None),
    (76, 79, 84, 83, 79, None, 76, 74),
    (72, None, 74, 77, 76, 74, 72, None),
    (69, 72, 76, None, 79, 76, 74, 72),
    (74, None, 77, 81, 79, 77, 74, None),
    (76, 79, 83, None, 81, 79, 74, 76),
    (77, 76, 74, 71, 72, None, None, None),
)
MUSIC_BASS = ((48, 55), (50, 57), (52, 55), (53, 55),
              (45, 52), (50, 53), (47, 55), (55, 48))


def write_music(path):
    rate = 22050
    step_frames = round(rate * 60 / 138 / 2)
    track = array("h")
    for bar, melody in enumerate(MUSIC_MELODY):
        for beat, note in enumerate(melody):
            bass_note = MUSIC_BASS[bar][beat // 4]
            bass_frequency = 440 * 2 ** ((bass_note - 69) / 12)
            lead_frequency = 440 * 2 ** ((note - 69) / 12) if note is not None else 0
            for sample in range(step_frames):
                elapsed = sample / rate
                gate = min(1.0, sample / 140, (step_frames - sample) / 440)
                bass = 2 * abs(2 * (elapsed * bass_frequency % 1) - 1) - 1
                value = 750 * bass * (1 - sample / step_frames)
                if lead_frequency:
                    lead = 1 if elapsed * lead_frequency % 1 < 0.38 else -1
                    value += 1120 * lead
                track.append(round(value * gate))
    if sys.byteorder == "big":
        track.byteswap()
    with wave.open(str(path), "wb") as output:
        output.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        output.writeframes(track.tobytes())


@dataclass(frozen=True, order=True)
class BestScore:
    turns: int
    elapsed_tenths: int

    def label(self):
        minutes, tenths = divmod(self.elapsed_tenths, 600)
        seconds, fraction = divmod(tenths, 10)
        return f"{self.turns} turns  |  {minutes}:{seconds:02}.{fraction}"


@dataclass
class Card:
    symbol: int
    shown: bool = False
    matched: bool = False


class Round:
    def __init__(self, difficulty, player_count=2):
        self.difficulty = difficulty
        self.player_count = player_count
        self.seen = set()
        self.missed_seen_pair = False
        self.cols, self.rows, self.seconds = SIZE[difficulty]
        self.total_pairs = self.cols * self.rows // 2
        deck = random.sample(range(len(ICONS)), self.total_pairs) * 2
        random.shuffle(deck)
        self.cards = [Card(symbol) for symbol in deck]
        self.matched = self.moves = 0
        self.first = self.mismatch = self.deadline = self.die = None
        self.started_at = None
        self.score = None
        self.turn = 0
        self.state = "ready"

    def remaining(self, now):
        return self.seconds if self.deadline is None else max(0, self.deadline - now)

    @property
    def pairs_left(self):
        return self.total_pairs - self.matched

    def can_roll(self, now):
        return (self.state == "playing" and self.die is None
                and 0 < self.remaining(now) <= 30
                and 0 < self.pairs_left <= DICE_UNLOCK_PAIRS[self.difficulty])

    def start(self, now):
        if self.state == "ready":
            self.state, self.deadline = "playing", now + self.seconds
            self.started_at = now

    def expire(self, now):
        if self.state == "playing" and self.remaining(now) <= 0:
            self.state = "lost"
            return True
        return False

    def land(self, index, now):
        if self.expire(now) or self.state != "playing" or self.mismatch:
            return None
        card = self.cards[index]
        if card.shown:
            return None
        card.shown = True
        self.seen.add(index)
        if self.first is None:
            self.first = index
            if self.player_count == 2:
                self.turn = 1 - self.turn
            return "flip"

        previous = self.cards[self.first]
        self.moves += 1
        self.missed_seen_pair = False
        if previous.symbol == card.symbol:
            previous.matched = card.matched = True
            self.matched += 1
            outcome = "match"
            if self.matched == self.total_pairs:
                self.score = BestScore(self.moves, round((now - self.started_at) * 10))
                self.seconds = self.remaining(now)
                self.deadline = None
                self.state = "won"
                outcome = "win"
        else:
            self.missed_seen_pair = any(
                seen_index != self.first and self.cards[seen_index].symbol == previous.symbol
                for seen_index in self.seen
            )
            self.mismatch = (self.first, index)
            outcome = "miss"
        self.first = None
        return outcome

    def cover(self):
        if self.mismatch:
            for index in self.mismatch:
                self.cards[index].shown = False
            self.mismatch = None

    def roll(self, now):
        if self.can_roll(now):
            self.die = random.randint(1, 6)
            self.deadline += 60 * self.die
        return self.die


class Sound:
    """Generate all effects locally, including original voiced jump syllables."""

    def __init__(self):
        self.enabled = True
        self.folder = tempfile.TemporaryDirectory(prefix="memomario-")
        self.processes = []
        if sys.platform == "win32":
            self.command = None
        elif sys.platform == "darwin":
            self.command = ["afplay"] if shutil.which("afplay") else None
        elif shutil.which("aplay"):
            self.command = ["aplay", "-q"]
        elif shutil.which("paplay"):
            self.command = ["paplay"]
        elif shutil.which("ffplay"):
            self.command = ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"]
        else:
            self.command = None
        for name in ("pip", "bram", "flip", "match", "miss", "roll", "win", "lost"):
            self.write(name)
        self.music_available = bool(self.command) or sys.platform == "win32"
        self.music_enabled = self.music_available
        self.music_process = None
        self.music_started = 0.0
        self.music_path = Path(self.folder.name) / "sky_theme.wav"
        if self.music_available:
            write_music(self.music_path)

    def write(self, name):
        rate = 22050
        notes = {
            "flip": [460, 640], "match": [560, 700, 850], "miss": [295, 220],
            "roll": [410, 510, 630, 900], "win": [520, 660, 785, 1030],
            "lost": [330, 280, 220, 165],
        }
        voice = name in ("pip", "bram")
        duration = (0.29 if name == "pip" else 0.35) if voice else len(notes[name]) * 0.071
        samples = bytearray()
        phase = 0.0
        for index in range(int(duration * rate)):
            t = index / rate
            progress = t / duration
            if voice:
                # Pitch glide plus moving vowel resonances produces a voiced "ya!" or "hoo!".
                if name == "pip":
                    pitch = 290 + 220 * math.sin(math.pi * progress) - 45 * progress
                    formants = (260 + 570 * min(1, 3 * progress), 2240 - 900 * progress, 2910)
                else:
                    pitch = 145 + 130 * math.sin(math.pi * progress) - 20 * progress
                    formants = (620 - 300 * progress, 1250 - 430 * progress, 2400)
                phase += math.tau * pitch / rate
                value = 0.30 * math.sin(phase)
                for harmonic in range(2, 13):
                    frequency = pitch * harmonic
                    gain = sum(math.exp(-((frequency - center) / width) ** 2)
                               for center, width in zip(formants, (170, 260, 430)))
                    value += gain * math.sin(harmonic * phase) / (harmonic ** 0.66)
                envelope = min(1, t / 0.035, (duration-t) / 0.10)
            else:
                step = min(int(t / 0.071), len(notes[name]) - 1)
                local = t - step * 0.071
                phase += math.tau * notes[name][step] / rate
                value = math.sin(phase) + 0.22 * math.sin(phase * 3)
                envelope = min(1, local / 0.008, (0.071 - local) / 0.020)
            samples.extend(struct.pack("<h", int(9800 * max(-2, min(2, value * envelope)))))
        with wave.open(str(Path(self.folder.name) / (name + ".wav")), "wb") as output:
            output.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            output.writeframes(samples)

    def play(self, name):
        if not self.enabled:
            return
        path = str(Path(self.folder.name) / (name + ".wav"))
        try:
            if sys.platform == "win32":
                import winsound
                winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
            elif self.command:
                self.processes = [process for process in self.processes if process.poll() is None]
                self.processes.append(subprocess.Popen([*self.command, path],
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        except (OSError, RuntimeError):
            pass

    def update_music(self, now):
        if not self.music_enabled or not self.music_available:
            return
        if self.music_process is not None:
            result = self.music_process.poll()
            if result is None:
                return
            self.music_process = None
            if result != 0 or now - self.music_started < 2:
                self.music_available = self.music_enabled = False
                return
        if sys.platform == "win32":
            # Play in a separate process so the effect channel can play at the same time.
            command = [
                sys.executable, "-c",
                "import sys, winsound; winsound.PlaySound(sys.argv[1], winsound.SND_FILENAME)",
            ]
            flags = subprocess.CREATE_NO_WINDOW
        else:
            command = self.command
            flags = 0
        try:
            self.music_process = subprocess.Popen(
                [*command, str(self.music_path)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
            )
            self.music_started = now
        except OSError:
            self.music_available = self.music_enabled = False

    def stop_music(self):
        if self.music_process is not None:
            if self.music_process.poll() is None:
                self.music_process.terminate()
                self.music_process.wait()
            self.music_process = None

    def toggle_music(self):
        if self.music_available:
            self.music_enabled = not self.music_enabled
            if not self.music_enabled:
                self.stop_music()

    def close(self):
        self.stop_music()
        for process in self.processes:
            if process.poll() is None:
                process.terminate()
                process.wait()
        if sys.platform == "win32":
            import winsound
            winsound.PlaySound(None, 0)
        self.folder.cleanup()


class StartScreen:
    def __init__(self, root, best_scores=None):
        self.root = root
        self.best_scores = {} if best_scores is None else best_scores
        root.title("MemoMario")
        root.configure(background=INK)
        root.minsize(740, 515)
        root.geometry("790x560")
        root.protocol("WM_DELETE_WINDOW", root.destroy)

        self.panel = tk.Frame(root, background=INK)
        self.panel.pack(fill="both", expand=True, padx=26, pady=12)
        self.mode = tk.IntVar(value=1)
        self.name_fields = (tk.StringVar(), tk.StringVar())
        self.show_players()

    def label(self, parent, text, size=13, color=PAPER, bold=False):
        return tk.Label(
            parent, text=text, bg=INK, fg=color, font=("TkFixedFont", size, "bold" if bold else "normal"),
            justify="center", padx=3, pady=2,
        )

    def button(self, parent, text, command, primary=False):
        return tk.Button(
            parent, text=text, command=command, padx=13, pady=6, relief="flat",
            background=GOLD if primary else "#2c4467",
            foreground=INK if primary else PAPER,
            activebackground="#ffe497" if primary else "#537399",
            activeforeground=INK if primary else PAPER,
            disabledforeground="#aebbd0",
            font=("TkFixedFont", 11, "bold"),
        )

    def clear(self):
        for child in self.panel.winfo_children():
            child.destroy()

    def show_players(self):
        self.clear()
        self.label(self.panel, "MemoMario", 34, GOLD, True).pack(pady=(16, 4))
        self.label(self.panel, "PLAYER SETUP", 13, MINT, True).pack(pady=(0, 14))

        modes = tk.Frame(self.panel, bg=INK)
        modes.pack(pady=(0, 13))
        for count, title in ((1, "1 PLAYER"), (2, "2 PLAYERS")):
            radio = tk.Radiobutton(
                modes, text=title, variable=self.mode, value=count, indicatoron=False,
                command=self.update_name_fields, width=12, padx=8, pady=8,
                bg="#304b70", fg=PAPER, selectcolor="#426a96",
                activebackground="#537399", activeforeground=PAPER,
                font=("TkFixedFont", 11, "bold"),
            )
            radio.pack(side="left", padx=5)

        self.name_area = tk.Frame(self.panel, bg=INK)
        self.name_area.pack()
        self.feedback = self.label(self.panel, "", 11, "#ffb29c")
        self.feedback.pack(pady=10)
        self.button(self.panel, "PLAY", self.start_game, True).pack(pady=(0, 10))

        self.label(self.panel, "SESSION BESTS", 13, GOLD, True).pack(pady=(7, 4))
        scores = tk.Frame(self.panel, bg=INK)
        scores.pack()
        for row, difficulty in enumerate(SIZE):
            score = self.best_scores.get(difficulty)
            self.label(scores, difficulty, 11, MINT, True).grid(row=row, column=0, sticky="w", padx=10)
            self.label(scores, score.label() if score else "—", 11).grid(row=row, column=1, sticky="w", padx=10)

        self.update_name_fields()

    def update_name_fields(self):
        for child in self.name_area.winfo_children():
            child.destroy()
        validator = (self.root.register(lambda value: len(value) <= MAX_NAME_LENGTH), "%P")
        first_entry = None
        for slot in range(self.mode.get()):
            self.label(self.name_area, f"Player {slot + 1} username", 12).grid(
                row=slot, column=0, sticky="e", padx=8, pady=6,
            )
            entry = tk.Entry(
                self.name_area, textvariable=self.name_fields[slot], width=19,
                font=("TkFixedFont", 14), bg="#fff6d9", fg=INK,
                relief="flat", validate="key", validatecommand=validator,
            )
            entry.grid(row=slot, column=1, pady=6, ipady=5)
            entry.bind("<Return>", lambda _: self.start_game())
            if first_entry is None:
                first_entry = entry
        first_entry.focus_set()
        self.feedback.configure(text="")

    def start_game(self):
        names = tuple(field.get().strip() for field in self.name_fields[:self.mode.get()])
        if not all(names):
            self.feedback.configure(text="Enter a username for each player.")
            return

        self.panel.destroy()
        MemoMario(self.root, usernames=names, best_scores=self.best_scores)


class MemoMario:
    def __init__(self, root, difficulty="Easy", usernames=DEFAULT_NAMES, best_scores=None):
        self.root = root
        self.usernames = usernames
        self.best_scores = {} if best_scores is None else best_scores
        root.title("MemoMario")
        root.minsize(740, 515)
        zoom = min(1.2, (root.winfo_screenwidth() - 48) / WIDTH,
                   (root.winfo_screenheight() - 104) / HEIGHT)
        root.geometry(f"{max(740, round(WIDTH * zoom))}x{max(515, round(HEIGHT * zoom))}")
        self.canvas = tk.Canvas(root, background=INK, borderwidth=0, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.sound = Sound()
        self.scale = 1
        self.offset_x = self.offset_y = 0
        self.fonts = {}
        families = set(tkfont.families(root))
        self.family = next((font for font in ("Cascadia Mono", "DejaVu Sans Mono", "Menlo")
                            if font in families), "Courier")
        self.tag = "front"
        self.special_joke_used = False
        self.reaction_index = 0
        self.reset(difficulty)
        self.canvas.bind("<Configure>", self.resize)
        self.canvas.bind("<Button-1>", self.click)
        self.key_binding = root.bind("<KeyPress>", self.key)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.after_id = root.after(16, self.tick)

    def reset(self, difficulty):
        self.game = Round(difficulty, len(self.usernames))
        self.homes = [(145, 327)] if self.game.player_count == 1 else [(95, 318), (186, 294)]
        self.positions = self.homes.copy()
        self.jump = None
        self.hide_at = 0
        self.focus = 0
        self.keyboard_focus = False
        self.flash = None
        self.reaction = None
        self.roll_at = 0
        self.dice_offer_at = None
        self.new_best = False
        self.menu_opened_at = None
        self.last_frame = None

    def leave_board(self):
        self.root.after_cancel(self.after_id)
        self.root.unbind("<KeyPress>", self.key_binding)
        self.sound.close()
        self.canvas.destroy()

    def close(self):
        self.leave_board()
        self.root.destroy()

    def home(self):
        self.leave_board()
        StartScreen(self.root, best_scores=self.best_scores)

    def toggle_menu(self, now):
        if self.menu_opened_at is None:
            self.menu_opened_at = now
        else:
            paused = max(0, now - self.menu_opened_at)
            self.menu_opened_at = None
            if self.game.deadline is not None:
                self.game.deadline += paused
                self.game.started_at += paused
            if self.jump:
                who, index, start, target, launch, duration = self.jump
                self.jump = (who, index, start, target, launch + paused, duration)
            if self.game.mismatch:
                self.hide_at += paused
            if self.reaction:
                started, lines, anchors = self.reaction
                self.reaction = (started + paused, lines, anchors)
            if self.flash:
                started, message = self.flash
                self.flash = (started + paused, message)
            if self.game.die is not None:
                self.roll_at += paused
            if self.dice_offer_at is not None:
                self.dice_offer_at += paused
        self.last_frame = None

    def xy(self, x, y):
        return round(self.offset_x + x * self.scale), round(self.offset_y + y * self.scale)

    def rect(self, x, y, w, h, fill):
        self.canvas.create_rectangle(*self.xy(x, y), *self.xy(x+w, y+h), fill=fill,
                                     outline="", tags=self.tag)

    def poly(self, points, fill):
        coords = [value for point in points for value in self.xy(*point)]
        self.canvas.create_polygon(*coords, fill=fill, outline="", tags=self.tag)

    def text(self, x, y, content, size=14, fill=PAPER, anchor="nw", bold=False):
        key = (max(7, round(size * self.scale)), bold)
        if key not in self.fonts:
            self.fonts[key] = tkfont.Font(root=self.root, family=self.family, size=-key[0],
                                         weight="bold" if bold else "normal")
        self.canvas.create_text(*self.xy(x, y), text=content, font=self.fonts[key], fill=fill,
                                anchor=anchor, tags=self.tag)

    def pixel_title(self, x, y, content, unit, fill):
        for char in content:
            encoded = GLYPHS.get(char)
            if encoded:
                rows = [int(encoded[index:index+2], 16) for index in range(0, 14, 2)]
                sprite = [format(row, "05b") for row in rows]
                self.pixels(x, y, sprite, {"1": fill}, unit)
            x += unit * 6

    def tile(self, x, y, w, h, fill, rim=INK):
        self.rect(x+3, y+4, w, h, rim)
        self.rect(x+3, y, w-6, h, rim)
        self.rect(x, y+3, w, h-6, rim)
        self.rect(x+3, y+3, w-6, h-6, fill)

    def pixels(self, x, y, sprite, palette, unit=3, mirror=False):
        for row, line in enumerate(sprite):
            line = line[::-1] if mirror else line
            start = 0
            while start < len(line):
                end = start + 1
                while end < len(line) and line[end] == line[start]:
                    end += 1
                color = palette.get(line[start])
                if color:
                    self.rect(x + start*unit, y + row*unit, (end-start)*unit, unit, color)
                start = end

    def resize(self, event):
        self.scale = min(event.width / WIDTH, event.height / HEIGHT)
        self.offset_x = (event.width - WIDTH*self.scale) / 2
        self.offset_y = (event.height - HEIGHT*self.scale) / 2
        self.fonts.clear()
        self.canvas.delete("all")
        self.draw_sky()
        self.last_frame = None
        now = self.menu_opened_at
        self.draw(time.monotonic() if now is None else now)

    def cloud(self, x, y, u):
        shape = [(0,5),(1,5),(1,3),(3,3),(3,2),(5,2),(5,0),(9,0),(9,1),
                 (11,1),(11,3),(13,3),(13,4),(15,4),(15,6),(14,6),(14,7),(1,7),(1,6),(0,6)]
        self.poly([(x+a*u, y+(b+0.7)*u) for a,b in shape], "#78aee6")
        self.poly([(x+a*u, y+b*u) for a,b in shape], "#effaff")
        self.rect(x+2*u, y+6*u, 11*u, u, "#c6eaff")

    def platform(self, x, y, w, depth=15):
        self.rect(x+4, y+depth, w-8, 5, "#346991")
        self.rect(x+2, y+4, w-4, depth, INK)
        self.rect(x+5, y+7, w-10, depth-2, "#9b5655")
        self.rect(x+5, y+7, w-10, 4, "#dc9361")
        for offset in range(9, w-9, 17):
            self.rect(x+offset, y+13, 8, 3, "#663e55")
        self.rect(x, y, w, 7, "#234c66")
        self.rect(x+2, y, w-4, 4, "#a8ef80")
        self.rect(x+2, y+4, w-4, 3, "#4eb578")

    def draw_sky(self):
        self.tag = "back"
        for stripe in range(26):
            f = stripe / 25
            color = "#%02x%02x%02x" % (round(67+69*f), round(125+67*f), round(205+33*f))
            self.rect(0, 108+stripe*22, WIDTH, 23, color)
        self.rect(0, 675, WIDTH, 45, INK)
        for x, y, u in [(20,132,7),(163,181,6),(362,135,7),(782,140,10),
                        (645,258,5),(939,313,6),(286,467,6),(805,548,8),(40,410,8),
                        (485,565,5),(957,590,6)]:
            self.cloud(x,y,u)
        for x, y in [(166,148),(308,208),(675,143),(978,180),(27,343),(287,356),
                     (649,479),(353,574),(768,631),(526,204),(933,536),(231,397)]:
            self.rect(x-5, y, 11, 2, "#cdeeff")
            self.rect(x, y-5, 2, 11, "#cdeeff")
        for x,y,w,h in [(-45,621,220,87),(130,652,128,65),(250,626,161,67),
                        (423,645,189,60),(595,627,147,75),(755,654,159,67),(902,619,184,96)]:
            points = [(x,675),(x,y+22),(x+18,y+22),(x+18,y+11),(x+37,y+11),
                      (x+37,y),(x+w-40,y),(x+w-40,y+11),(x+w-20,y+11),
                      (x+w-20,y+23),(x+w,y+23),(x+w,675)]
            self.poly(points, "#5699c5")
            self.rect(x+46, y+8, max(8,w-94), 4, "#79b7dc")
        self.rect(0, 0, WIDTH, 108, INK)
        self.rect(0, 106, WIDTH, 3, "#5379a6")
        self.pixel_title(35, 19, "MemoMario", 6, "#101c35")
        self.pixel_title(31, 15, "MemoMario", 6, GOLD)
        self.text(32, 68, "M E M O R Y   M A T C H", 14, "#bdeaff", bold=True)
        self.platform(388, 82, 171, 11)
        self.pixels(398, 23, DINO, DINO_COLORS, 4)
        self.pixels(528, 13, ("xxxx","...x","..x.","xxxx"), {"x": "#c5edec"}, 2)
        self.pixels(545, 7, ("xxxx","...x","..x.","xxxx"), {"x": "#94c5d9"}, 2)
        self.rect(0, 675, WIDTH, 45, INK)
        self.rect(0, 675, WIDTH, 3, "#527ba9")
        self.text(30, 697, "CLICK A TILE   /   ARROWS + ENTER", 13, "#d0e5fa", "w", True)
        self.text(1010, 697, "R  RESTART    M  EFFECTS    B  MUSIC", 13, "#d0e5fa", "e", True)
        self.tag = "front"

    def card_box(self, index):
        cols, rows = self.game.cols, self.game.rows
        w, h = {3:(124,91), 4:(106,77), 5:(91,61)}[rows]
        x_gap, y_gap = {3:(25,43),4:(19,34),5:(18,31)}[rows]
        grid_width = cols*w + (cols-1)*x_gap
        row, col = divmod(index, cols)
        return (round(652-grid_width/2)+col*(w+x_gap), 228+row*(h+y_gap), w, h)

    def button(self, box, label, chosen=False, active=True):
        x,y,w,h = box
        fill = GOLD if chosen else "#2c4467"
        if not active:
            fill = "#324b6c"
        self.tile(x,y,w,h,fill)
        self.rect(x+4, y+3, w-8, 2, "#ffe497" if chosen else "#537399")
        self.text(x+w/2, y+h/2, label, 13, INK if chosen else "#dfedff", "center", True)

    def draw_die(self, x, y, size, result, pitch, yaw, spin):
        """Project a solid cube and draw the pips on its visible faces."""
        cx, sx = math.cos(pitch), math.sin(pitch)
        cy, sy = math.cos(yaw), math.sin(yaw)
        cz, sz = math.cos(spin), math.sin(spin)

        def rotate(point):
            px, py, pz = point
            py, pz = py * cx - pz * sx, py * sx + pz * cx
            px, pz = px * cy + pz * sy, -px * sy + pz * cy
            return px * cz - py * sz, px * sz + py * cz, pz

        def project(point):
            px, py, _ = rotate(point)
            return x + px * size, y + py * size

        neighboring_faces = [value for value in range(1, 7) if value not in (result, 7 - result)]
        side, top = neighboring_faces[0], neighboring_faces[1]
        faces = (
            ((0, 0, 1), (1, 0, 0), (0, 1, 0), result, "#fff9e8"),
            ((0, 0, -1), (1, 0, 0), (0, 1, 0), 7 - result, "#d5dde9"),
            ((1, 0, 0), (0, 0, 1), (0, 1, 0), side, "#b2c6dc"),
            ((-1, 0, 0), (0, 0, 1), (0, 1, 0), 7 - side, "#d5dde9"),
            ((0, -1, 0), (1, 0, 0), (0, 0, 1), top, "#fff1cb"),
            ((0, 1, 0), (1, 0, 0), (0, 0, 1), 7 - top, "#9badc7"),
        )
        for normal, right, down, value, fill in faces:
            if rotate(normal)[2] <= 0:
                continue

            def surface(u, v):
                return project(tuple(n + u * r + v * d for n, r, d in zip(normal, right, down)))

            corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
            self.poly([surface(u, v) for u, v in corners], INK)
            self.poly([surface(u * 0.94, v * 0.94) for u, v in corners], fill)
            for pip_x, pip_y in PIPS[value]:
                self.poly([
                    surface(pip_x * 0.61 + math.cos(i * math.tau / 10) * 0.145,
                            pip_y * 0.61 + math.sin(i * math.tau / 10) * 0.145)
                    for i in range(10)
                ], INK)

    def dice_frame(self, now):
        if self.game.can_roll(now):
            age = now - self.dice_offer_at if self.dice_offer_at is not None else 0
            return "offer", min(1.0, max(0.0, age) / DICE_POP_TIME)
        if self.game.die is not None and self.game.state == "playing":
            age = max(0.0, now - self.roll_at)
            if age < DICE_ROLL_TIME:
                return "rolling", age / DICE_ROLL_TIME
            if age < DICE_ROLL_TIME + DICE_RESULT_TIME:
                return "result", 1.0
        return None

    def dice_roll_position(self, progress):
        # A long first bounce, then two shorter hops as the die settles.
        height = abs(math.sin(progress * math.pi * 3)) * (1.0 - progress) * 115
        return 426 + 284 * (1 - (1 - progress) ** 2), 405 - height

    def draw_bonus(self, frame):
        phase, progress = frame
        if phase == "rolling":
            x, y = self.dice_roll_position(progress)
            self.tile(345, 208, 497, 284, "#243e60", "#101d35")
            self.text(594, 242, "BONUS ROLL", 21, GOLD, "center", True)
            self.rect(374, 451, 438, 4, "#4a6d99")
            self.poly([(x - 40, 451), (x - 22, 443), (x + 22, 443), (x + 40, 451),
                       (x + 20, 459), (x - 20, 459)], "#182946")
            for step in (3, 2, 1):
                older = max(0.0, progress - step * 0.045)
                if older == 0 or progress > 0.88:
                    continue
                tx, ty = self.dice_roll_position(older)
                self.rect(tx - 39, ty + 10, (4 - step) * 11, 3, "#eac979")
            remaining_spin = (1.0 - progress) ** 2
            self.draw_die(x, y, 35, self.game.die,
                          -0.24 + remaining_spin * math.tau * 2.5,
                          -0.28 + remaining_spin * math.tau * 2,
                          -0.06 + remaining_spin * math.tau * 1.5)
            return

        slide = 0 if phase == "result" else round(34 * (1.0 - progress) ** 2)
        y = 404 + slide
        self.tile(31, y, 229, 158, INK, "#315c8b")
        self.rect(38, y + 5, 215, 3, GOLD)
        if phase == "offer":
            self.text(145, y + 22, "BONUS DIE UNLOCKED", 13, GOLD, "center", True)
            self.draw_die(145, y + 65, 19, 5, -0.29, -0.32, -0.13)
            pairs_left = self.game.pairs_left
            label = "1 pair left" if pairs_left == 1 else f"{pairs_left} pairs left"
            self.text(145, y + 98, label, 11, PAPER, "center")
            bx, by, bw, bh = DICE_ROLL_BUTTON
            self.button((bx, by + slide, bw, bh), "ROLL [D]", True, active=self.jump is None)
        else:
            value = self.game.die
            self.text(145, y + 22, f"YOU ROLLED {value}", 14, GOLD, "center", True)
            self.draw_die(145, y + 69, 23, value, -0.24, -0.28, -0.06)
            unit = "MINUTE" if value == 1 else "MINUTES"
            self.text(145, y + 125, f"+{value} {unit}", 14, MINT, "center", True)

    def draw_card(self, i, card):
        x,y,w,h = self.card_box(i)
        keyboard = i == self.focus and self.keyboard_focus
        if keyboard:
            self.rect(x-4,y-4,w+8,h+11,PAPER)
        if card.matched:
            face, border, highlight, side = "#d7f3c3", "#245d58", "#f2ffe4", "#85c58d"
        elif card.shown:
            face, border, highlight, side = "#fff1d1", INK, "#fffaf1", "#edbc8a"
        else:
            face, border, highlight, side = "#ffc958", INK, "#ffe7a0", "#dc8645"
        self.tile(x,y,w,h,face,border)
        self.rect(x+5,y+4,w-10,3,highlight)
        self.rect(x+4,y+h-8,w-8,5,side)
        for px, py in [(x+8,y+11), (x+w-12,y+11), (x+8,y+h-16), (x+w-12,y+h-16)]:
            self.rect(px,py,4,4,side)
        if card.shown:
            name, color, sprite = ICONS[card.symbol]
            unit = 3 if h <= 61 else 4
            sx, sy = x+(w-9*unit)//2, y+(h-9*unit)//2-6
            self.pixels(sx+1,sy+2,sprite,{"x":"#8c7771","o":"#8c7771"},unit)
            self.pixels(sx,sy,sprite,{"x":color,"o":"#fff9df"},unit)
            self.text(x+w/2,y+h-14,name.upper(),9 if h <= 61 else 10,INK,"center",True)
        else:
            center_x, center_y = x+w//2, y+h//2-2
            self.poly([(center_x,center_y-24),(center_x+22,center_y),
                       (center_x,center_y+24),(center_x-22,center_y)],"#edab4d")
            self.pixels(center_x-10,center_y-15,(".xxx.","xx.xx","...xx","..xx.","..x..",".....","..x.."),
                        {"x":"#fff1bd"},4)
        self.platform(x+4,y+h+2,w-8,12)

    def draw_hero(self, who, now):
        x,y = self.positions[who]
        flying = self.jump and self.jump[0] == who
        mirror = False
        if flying:
            _, _, start, target, launch, duration = self.jump
            ratio = min(1, (now-launch) / duration)
            lift = (85 if who == 0 else 112) * 4 * ratio * (1-ratio)
            x = start[0] + (target[0] - start[0]) * ratio
            y = max(165, start[1] + (target[1] - start[1]) * ratio - lift)
            mirror = target[0] < start[0]
            for step in (1,2,3):
                stamp = max(0, ratio - step*0.06)
                tx = start[0] + (target[0] - start[0])*stamp
                ty = start[1] + (target[1] - start[1])*stamp
                ty -= (85 if who == 0 else 112)*4*stamp*(1-stamp)
                self.rect(tx-2,max(165, ty)-19,6-step,6-step,"#fff5b5")
        else:
            self.rect(x-14,y-2,28,3,"#36526f")
        sprite = JUMP_SPRITES[who] if flying else SPRITES[who]
        unit = 2.6
        self.pixels(x - len(sprite[0]) * unit / 2, y - len(sprite) * unit,
                    sprite, PALETTES[who], unit, mirror)

    def wrong_match(self, jumper, now):
        if self.game.player_count == 1:
            if self.game.missed_seen_pair:
                line = SEEN_PAIR_REACTION
            else:
                line = SOLO_REACTIONS[self.reaction_index % len(SOLO_REACTIONS)]
                self.reaction_index += 1
            lines = ((0, line),)
        else:
            observer = 1 - jumper
            if jumper == 1 and not self.special_joke_used:
                self.special_joke_used = True
                lines = (
                    (observer, f"Oh bakit {self.usernames[jumper]}? Hindi mo ako kaya katapat?"),
                    (jumper, f"What's that for, {self.usernames[observer]}? Para saan? Para manakot ka????"),
                )
            else:
                joke = REACTIONS[self.reaction_index % len(REACTIONS)]
                self.reaction_index += 1
                if len(joke) == 1:
                    lines = ((None, joke[0]),)
                else:
                    lines = tuple(
                        (speaker, line)
                        for speaker, line in zip((observer, jumper), joke)
                        if line is not None
                    )
        self.reaction = (now, lines, tuple(self.positions))
        self.hide_at = now + max(HIDE_TIME, REPLY_DELAY)

    def visible_reaction(self, now):
        if self.reaction is None:
            return ()
        started, lines, _ = self.reaction
        elapsed = now - started
        if elapsed >= DIALOGUE_TIME:
            return ()
        return lines[:2 if elapsed >= REPLY_DELAY else 1]

    def draw_reaction(self, lines):
        _, _, anchors = self.reaction
        placed = []
        accents = ("#f8b99f", "#b5e6a0")
        for speaker, line in lines:
            if speaker is None:
                anchor_x = (anchors[0][0] + anchors[1][0]) / 2
                anchor_y = min(anchors[0][1], anchors[1][1])
                name, accent = "Both", GOLD
            else:
                anchor_x, anchor_y = anchors[speaker]
                name, accent = self.usernames[speaker], accents[speaker]

            rows = textwrap.wrap(line, width=31)
            width = max(137, 29 + len(name) * 8, 26 + max(len(row) for row in rows) * 10)
            height = 34 + len(rows) * 19
            left = min(WIDTH - width - 22, max(27, round(anchor_x - width / 2)))
            top = min(657 - height, max(118, round(anchor_y - height - 71)))
            for other_left, other_top, other_width, other_height in placed:
                if (
                    left < other_left + other_width + 10
                    and left + width + 10 > other_left
                    and top < other_top + other_height + 10
                    and top + height + 10 > other_top
                ):
                    above = other_top - height - 12
                    below = other_top + other_height + 12
                    top = above if above >= 118 else below
            placed.append((left, top, width, height))
            self.speech_bubble(left, top, width, height, anchor_x, anchor_y, name, rows, accent)

    def speech_bubble(self, x, y, w, h, anchor_x, anchor_y, speaker, rows, accent):
        # Keep the tail short even when nearby bubbles need to stack.
        below_speaker = y + h / 2 > anchor_y - 55
        edge = y + 3 if below_speaker else y + h - 3
        direction = -1 if below_speaker else 1
        base_x = max(x + 19, min(x + w - 19, anchor_x))
        tip_x = base_x + max(-13, min(13, anchor_x - base_x))
        tip_y = edge + direction * 17
        self.poly([(base_x - 13, edge), (base_x + 13, edge), (tip_x, tip_y + 3 * direction)], INK)
        self.tile(x, y, w, h, "#fffbef")
        self.poly([(base_x - 8, edge), (base_x + 8, edge), (tip_x, tip_y)], "#fffbef")
        self.rect(x + 10, y + 9, w - 20, 18, accent)
        self.text(x + 17, y + 10, speaker.upper(), 12, INK, bold=True)
        for index, row in enumerate(rows):
            self.text(x + 13, y + 31 + 19 * index, row, 16, INK, bold=True)

    def draw(self, now):
        self.canvas.delete("front")
        game = self.game
        remaining = math.ceil(game.remaining(now))
        for x,w,label,value,color in (
            (583,125,"TIME",f"{remaining//60:02}:{remaining%60:02}", "#ff9980" if remaining <= 30 else GOLD),
            (727,129,"PAIRS",f"{game.matched:02}/{game.total_pairs:02}", MINT),
            (875,135,"TURNS",f"{game.moves:02}", "#c3e6ff"),
        ):
            self.tile(x,20,w,65,"#243e60","#11223f")
            self.text(x+12,28,label,11,"#adc6df",bold=True)
            self.text(x+12,42,value,25,color,bold=True)

        self.tile(31,135,229,101,INK,"#315c8b")
        self.text(46,149,"DIFFICULTY",12,"#aad1ed",bold=True)
        for index, mode in enumerate(SIZE):
            self.button((45+index*68,169,62,29),mode,mode == game.difficulty)
        self.text(47,209,f"{len(game.cards)} tiles  /  {game.cols} x {game.rows}",12,"#b0cfeb")
        title = "SOLO PLAYER" if game.player_count == 1 else "NEXT JUMPER"
        self.text(35, 253, title, 11, INK, bold=True)
        self.tile(31, 271, 229, 108, "#6eabdf", "#4777a7")
        for who, (x, y) in enumerate(self.homes):
            self.platform(x - 26, y, 52, 17)
            color = GOLD if game.turn == who else "#f0faff"
            self.text(x, 355, self.usernames[who], 10, color, "center", True)
            if game.turn == who and game.player_count == 2:
                self.poly([(x - 5, 365), (x + 5, 365), (x, 371)], GOLD)

        self.button((32, 589, 108, 31), "RESTART [R]")
        self.button((148, 589, 109, 31), "MENU [ESC]")
        self.button((32, 629, 108, 28), "FX ON [M]" if self.sound.enabled else "FX OFF [M]")
        music_label = "MUSIC ON [B]" if self.sound.music_enabled else "MUSIC OFF [B]"
        self.button((148, 629, 109, 28), music_label if self.sound.music_available else "MUSIC N/A",
                    active=self.sound.music_available)

        self.pixel_title(316, 159, "FLOATING TILES", 3, INK)
        if game.state == "ready":
            message = "Jump onto a tile to start the countdown."
        elif game.mismatch:
            message = "No match. Remember those tiles!"
        elif self.flash and 0 <= now - self.flash[0] < 1.05:
            message = self.flash[1]
        elif game.first is not None:
            message = f"{self.usernames[game.turn]}'s turn. Find the matching tile."
        else:
            message = "Pick any hidden tile."
        reaction = self.visible_reaction(now)
        if not reaction:
            self.text(317, 190, message, 13, INK)
        for i,card in enumerate(game.cards):
            self.draw_card(i,card)
        for who in sorted(range(game.player_count), key=lambda index: self.positions[index][1]):
            if not self.jump or self.jump[0] != who:
                self.draw_hero(who,now)
        if self.jump:
            self.draw_hero(self.jump[0],now)
        if reaction:
            self.draw_reaction(reaction)
        dice = self.dice_frame(now)
        if dice is None or dice[0] == "rolling":
            self.draw_best_scores()
        if dice is not None:
            self.draw_bonus(dice)
        if game.state in ("won","lost"):
            self.draw_result(remaining)
        if self.menu_opened_at is not None:
            self.draw_menu()

    def draw_best_scores(self):
        self.tile(31, 404, 229, 158, INK, "#315c8b")
        self.text(46, 417, "SESSION BESTS", 14, GOLD, bold=True)
        for index, difficulty in enumerate(SIZE):
            y = 452 + index * 30
            score = self.best_scores.get(difficulty)
            color = MINT if difficulty == self.game.difficulty else PAPER
            self.text(46, y, difficulty, 11, color, "w", True)
            self.text(245, y, score.label() if score else "—", 11, PAPER, "e")

    def draw_menu(self):
        self.tile(380, 253, 395, 265, INK, "#385780")
        self.rect(386, 258, 383, 3, GOLD)
        self.text(578, 283, "GAME MENU", 26, GOLD, "center", True)
        self.button((451, 316, 252, 40), "RESUME  [ESC]", True)
        self.button((451, 369, 252, 40), "RESTART ROUND")
        self.button((451, 422, 252, 40), "HOME / PLAYER SETUP")

    def draw_result(self, remaining):
        game = self.game
        self.tile(421,320,480,178,INK,"#385780")
        self.rect(427,325,468,3,GOLD if game.state == "won" else "#ff9980")
        title = "SKY CLEARED!" if game.state == "won" else "TIME'S UP!"
        line = (f"{game.moves} turns  /  {remaining//60}:{remaining%60:02} left"
                if game.state == "won" else f"You found {game.matched} of {game.total_pairs} pairs.")
        self.text(661,353,title,29,GOLD if game.state == "won" else "#ff9980","center",True)
        self.text(661,397,line,15,PAPER,"center")
        if self.new_best:
            self.text(661, 418, "NEW SESSION BEST!", 12, MINT, "center", True)
        self.button((546,432,230,40),"PLAY AGAIN  [R]",True)

    def pick(self, index, now):
        game = self.game
        if game.die is not None and now - self.roll_at < DICE_ROLL_TIME:
            return

        # A new card selection dismisses both bubbles and any pending reply.
        if not game.mismatch or index != game.mismatch[1]:
            self.reaction = None

        if (
            game.state not in ("ready", "playing")
            or game.remaining(now) <= 0
            or self.jump
            or game.mismatch
            or game.cards[index].shown
        ):
            return

        game.start(now)
        x, y, w, _ = self.card_box(index)
        who = game.turn
        offset = 0 if game.player_count == 1 else (-13 if who == 0 else 13)
        landing_x = x + w / 2 + offset
        duration = 0.39 if who == 0 else 0.48
        self.jump = (who, index, self.positions[who], (landing_x, y + 1), now, duration)
        self.sound.play(JUMP_SOUNDS[who])

    def roll(self, now):
        if self.jump is None and self.game.can_roll(now):
            self.game.roll(now)
            self.roll_at = now
            self.flash = (now + DICE_ROLL_TIME, "Bonus time added!")
            self.sound.play("roll")

    def tick(self):
        now = time.monotonic()
        self.sound.update_music(now)
        if self.menu_opened_at is not None:
            if self.last_frame is None:
                self.draw(self.menu_opened_at)
                self.last_frame = ("menu",)
            self.after_id = self.root.after(16, self.tick)
            return

        game = self.game
        if game.expire(now):
            self.jump = None
            game.cover()
            self.sound.play("lost")
        if self.jump:
            who,index,_,target,launch,duration = self.jump
            if now >= launch+duration:
                self.jump = None
                self.positions[who] = target
                outcome = game.land(index, now)
                if outcome:
                    self.sound.play(outcome)
                if outcome == "miss":
                    self.wrong_match(who, now)
                if outcome == "match":
                    self.flash = (now, "Pair found!")
                elif outcome == "win":
                    previous = self.best_scores.get(game.difficulty)
                    if previous is None or game.score < previous:
                        self.best_scores[game.difficulty] = game.score
                        self.new_best = True
        if game.mismatch and now >= self.hide_at:
            game.cover()
        flash_visible = bool(self.flash and 0 <= now - self.flash[0] < 1.05)
        if game.can_roll(now) and self.dice_offer_at is None:
            self.dice_offer_at = now
        dice = self.dice_frame(now)
        frame = (id(game), math.ceil(game.remaining(now)), game.matched, game.moves,
                 game.state, game.first, game.mismatch, game.turn, self.focus,
                 dice, self.sound.enabled,
                 self.sound.music_enabled, self.sound.music_available,
                 self.keyboard_focus, flash_visible, self.visible_reaction(now))
        if self.jump or frame != self.last_frame:
            self.draw(now)
            self.last_frame = frame
        self.after_id = self.root.after(16, self.tick)

    def click(self, event):
        x = (event.x - self.offset_x)/self.scale
        y = (event.y - self.offset_y)/self.scale
        now = time.monotonic()
        self.keyboard_focus = False
        if self.menu_opened_at is not None:
            if 451 <= x <= 703:
                if 316 <= y <= 356:
                    self.toggle_menu(now)
                elif 369 <= y <= 409:
                    self.reset(self.game.difficulty)
                elif 422 <= y <= 462:
                    self.home()
            return
        if 148 <= x <= 257 and 589 <= y <= 620:
            self.toggle_menu(now)
            return
        if 169 <= y <= 198:
            for i,mode in enumerate(SIZE):
                if 45+68*i <= x <= 107+68*i and mode != self.game.difficulty:
                    self.reset(mode)
                    return
        if (32 <= x <= 140 and 589 <= y <= 620) or (
                self.game.state in ("won","lost") and 546 <= x <= 776 and 432 <= y <= 472):
            self.reset(self.game.difficulty)
        elif 32 <= x <= 140 and 629 <= y <= 657:
            self.sound.enabled = not self.sound.enabled
        elif 148 <= x <= 257 and 629 <= y <= 657:
            self.sound.toggle_music()
        elif self.game.can_roll(now) and self.click_dice(x, y, now):
            self.roll(now)
        else:
            for i in range(len(self.game.cards)):
                a,b,w,h = self.card_box(i)
                if a <= x <= a+w and b <= y <= b+h+11:
                    self.focus = i
                    self.pick(i,now)
                    return

    def click_dice(self, x, y, now):
        _, progress = self.dice_frame(now)
        bx, by, width, height = DICE_ROLL_BUTTON
        by += round(34 * (1.0 - progress) ** 2)
        return bx <= x <= bx + width and by <= y <= by + height

    def key(self, event):
        key = event.keysym.lower()
        now = time.monotonic()
        if key == "escape":
            self.toggle_menu(now)
            return
        if self.menu_opened_at is not None:
            return
        if key == "r":
            self.reset(self.game.difficulty)
        elif key == "m":
            self.sound.enabled = not self.sound.enabled
        elif key == "b":
            self.sound.toggle_music()
        elif key == "d":
            self.roll(now)
        elif key in ("1","2","3"):
            mode = list(SIZE)[int(key)-1]
            if mode != self.game.difficulty:
                self.reset(mode)
        elif key in ("left","right","up","down"):
            game = self.game
            row,col = divmod(self.focus, game.cols)
            if key in ("up","down"):
                row = (row + (-1 if key == "up" else 1)) % game.rows
            else:
                col = (col + (-1 if key == "left" else 1)) % game.cols
            self.focus = row * game.cols + col
            self.keyboard_focus = True
        elif key in ("return","space"):
            if self.game.state in ("won","lost"):
                self.reset(self.game.difficulty)
            else:
                self.keyboard_focus = True
                self.pick(self.focus,now)


def main():
    root = tk.Tk()
    StartScreen(root)
    root.mainloop()


if __name__ == "__main__":
    main()
