"""
SU-OHMIES  //  Sudoku

Audio: all music and sound effects are synthesized in code (no asset files).
  * Windows : works out of the box (built-in MCI, can layer music + SFX).
  * Other OS: run `pip install pygame` to enable audio.
Controls: mouse, or keyboard (menu: arrows + Enter | game: 1-9 pick digit, Esc = menu).
"""
import os
import random
import shutil
import struct
import sys
import tempfile
import threading
import time
import tkinter as tk
import wave

LEVELS = [
    {
        "name": "1-1",
        "difficulty": "EASY",
        "board": [
            "--74916-5",
            "2---6-3-9",
            "-----7-1-",
            "-586----4",
            "--3----9-",
            "--62--187",
            "9-4-7---2",
            "67-83----",
            "81--45---",
        ],
        "solution": [
            "387491625",
            "241568379",
            "569327418",
            "758619234",
            "123784596",
            "496253187",
            "934176852",
            "675832941",
            "812945763",
        ],
    },
    {
        "name": "1-2",
        "difficulty": "EASY",
        "board": [
            "53--7----",
            "6--195---",
            "-98----6-",
            "8---6---3",
            "4--8-3--1",
            "7---2---6",
            "-6----28-",
            "---419--5",
            "----8--79",
        ],
        "solution": [
            "534678912",
            "672195348",
            "198342567",
            "859761423",
            "426853791",
            "713924856",
            "961537284",
            "287419635",
            "345286179",
        ],
    },
    {
        "name": "2-1",
        "difficulty": "MEDIUM",
        "board": [
            "-9-63-184",
            "31----6--",
            "--21---7-",
            "---84-5--",
            "15---7---",
            "-835--947",
            "-65-2--18",
            "-3-7----5",
            "-----5-6-",
        ],
        "solution": [
            "597632184",
            "318974652",
            "642158379",
            "976843521",
            "154297836",
            "283561947",
            "765329418",
            "431786295",
            "829415763",
        ],
    },
    {
        "name": "2-2",
        "difficulty": "MEDIUM",
        "board": [
            "--8---7-3",
            "-59--34-8",
            "---6-8---",
            "5-----6--",
            "9-6-1--42",
            "47----9--",
            "----9-2--",
            "791-8----",
            "3-4-758-6",
        ],
        "solution": [
            "648951723",
            "159723468",
            "237648159",
            "512439687",
            "986517342",
            "473862915",
            "865394271",
            "791286534",
            "324175896",
        ],
    },
    {
        "name": "3-1",
        "difficulty": "HARD",
        "board": [
            "---93-78-",
            "----16--2",
            "---------",
            "-5-6-4--9",
            "73------6",
            "--4------",
            "------2-3",
            "476--1--8",
            "--5---461",
        ],
        "solution": [
            "561932784",
            "847516392",
            "293847615",
            "152674839",
            "739258146",
            "684193527",
            "918465273",
            "476321958",
            "325789461",
        ],
    },
    {
        "name": "3-2",
        "difficulty": "HARD",
        "board": [
            "8--------",
            "--36-----",
            "-7--9-2--",
            "-5---7---",
            "----457--",
            "---1---3-",
            "--1----68",
            "--85---1-",
            "-9----4--",
        ],
        "solution": [
            "812753649",
            "943682175",
            "675491283",
            "154237896",
            "369845721",
            "287169534",
            "521974368",
            "438526917",
            "796318452",
        ],
    },
]

# =====================================================================
#  AUDIO ENGINE  (synthesized chiptune: square / pulse / triangle / noise)
# =====================================================================
SR = 22050
NOTE_INDEX = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5,
              "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}


def note_freq(name):
    pitch, octave = name[:-1], int(name[-1])
    midi = NOTE_INDEX[pitch] + 12 * (octave + 1)
    return 440.0 * 2 ** ((midi - 69) / 12)


def osc(shape, phase):
    if shape == "square":
        return 1.0 if phase < 0.5 else -1.0
    if shape == "pulse":
        return 1.0 if phase < 0.25 else -1.0
    if shape == "tri":
        return 4.0 * abs(phase - 0.5) - 1.0
    if shape == "saw":
        return 2.0 * phase - 1.0
    return random.uniform(-1.0, 1.0)  # noise


def render_tone(f0, f1, n, shape="square", vol=0.3, decay=0.5):
    """Render n samples of a tone that glides from f0 to f1 Hz."""
    out = []
    phase = 0.0
    attack = max(1, int(SR * 0.003))
    release = max(1, int(SR * 0.004))
    for i in range(n):
        f = f0 + (f1 - f0) * i / n
        phase = (phase + f / SR) % 1.0
        env = min(1.0, i / attack) * (1.0 - decay * i / n) * min(1.0, (n - i) / release)
        out.append(osc(shape, phase) * vol * env)
    return out


def sfx_samples(parts):
    out = []
    for p in parts:
        f0, f1, dur = p[0], p[1], p[2]
        shape = p[3] if len(p) > 3 else "square"
        vol = p[4] if len(p) > 4 else 0.3
        n = int(SR * dur)
        if f0 == 0:
            out += [0.0] * n
        else:
            out += render_tone(f0, f1, n, shape, vol, 0.4)
    return out


# (start_hz, end_hz, seconds, wave, volume)
SFX_PARTS = {
    "select": [(700, 1100, 0.05, "pulse", 0.28)],
    "pipe": [(700, 120, 0.26, "tri", 0.45)],
    "start": [
        (392, 392, 0.07), (523, 523, 0.07), (659, 659, 0.07),
        (784, 784, 0.07), (1047, 1047, 0.24, "pulse"),
    ],
    "coin": [(1175, 1175, 0.05, "pulse", 0.3), (1760, 1760, 0.24, "pulse", 0.3)],
    "bonk": [(260, 90, 0.12, "square", 0.35), (90, 60, 0.15, "tri", 0.5)],
    "clear": [
        (523, 523, 0.09), (659, 659, 0.09), (784, 784, 0.09), (1047, 1047, 0.09),
        (784, 784, 0.09), (1047, 1047, 0.09), (1319, 1319, 0.12),
        (0, 0, 0.04), (1047, 1568, 0.45, "pulse", 0.3),
    ],
    "gameover": [
        (392, 392, 0.16), (330, 330, 0.16), (262, 262, 0.16),
        (196, 98, 0.55, "tri", 0.5),
    ],
}


def parse_tokens(text):
    """'C5 E5 = - G4' -> [[C5,1],[E5,2],[None,1],[G4,1]]  ('=' holds, '-' rests)."""
    events = []
    for tok in text.split():
        if tok == "=" and events:
            events[-1][1] += 1
        else:
            events.append([None if tok == "-" else tok, 1])
    return events


def render_track(text, eighth_n, shape, vol, gate, decay):
    out = []
    for note, count in parse_tokens(text):
        total = eighth_n * count
        if note is None:
            out += [0.0] * total
        else:
            f = note_freq(note)
            n = int(total * gate)
            out += render_tone(f, f, n, shape, vol, decay)
            out += [0.0] * (total - n)
    return out


def build_music(bpm=140):
    """An original, upbeat overworld-style chiptune loop (8 bars, C major)."""
    random.seed(7)
    eighth_n = int(SR * 60.0 / bpm / 2)
    lead_bars = [
        "E5 G5 C6 = G5 = E5 =",
        "A5 = E5 C5 E5 = A4 =",
        "F5 A5 C6 A5 F5 A5 C6 -",
        "G5 = D5 G5 B5 = G5 -",
        "E5 G5 C6 E6 D6 C6 G5 E5",
        "G5 = E5 G5 B5 = G5 E5",
        "A5 C6 A5 F5 A5 C6 = -",
        "D6 = B5 G5 D5 G5 B5 =",
    ]
    chords = [("C3", "G3"), ("A2", "E3"), ("F2", "C3"), ("G2", "D3"),
              ("C3", "G3"), ("E2", "B2"), ("F2", "C3"), ("G2", "D3")]
    bass_bars = [f"{a} = {b} = {a} = {b} =" for a, b in chords]

    lead = render_track(" ".join(lead_bars), eighth_n, "square", 0.20, 0.88, 0.45)
    bass = render_track(" ".join(bass_bars), eighth_n, "tri", 0.34, 0.80, 0.50)

    hat_n = int(SR * 0.025)
    hats = []
    for i in range(len(lead_bars) * 8):
        if i % 2 == 1:
            hats += render_tone(0, 0, hat_n, "noise", 0.06, 1.0)
            hats += [0.0] * (eighth_n - hat_n)
        else:
            hats += [0.0] * eighth_n

    n = max(len(lead), len(bass), len(hats))
    mixed = [0.0] * n
    for track in (lead, bass, hats):
        for i, v in enumerate(track):
            mixed[i] += v
    return mixed


def write_wav(path, samples, gain=1.0):
    ints = [max(-32767, min(32767, int(v * 32767 * gain))) for v in samples]
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(struct.pack("<%dh" % len(ints), *ints))


class Audio:
    """Background music + layered SFX. pygame if installed, else Windows MCI."""

    def __init__(self):
        self.music_on = True
        self.sfx_on = True
        self.backend = None
        self.dir = tempfile.mkdtemp(prefix="suohmies_")
        self.sfx_ready = False
        self.music_ready = False
        self.running = True
        self.lock = threading.RLock()
        self.sounds = {}
        self.music_snd = None
        self._pick_backend()

    def _pick_backend(self):
        try:
            os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
            import pygame

            pygame.mixer.init(frequency=SR, size=-16, channels=1, buffer=512)
            pygame.mixer.set_num_channels(16)
            self.pg = pygame
            self.backend = "pygame"
            return
        except Exception:
            pass
        if sys.platform == "win32":
            try:
                import ctypes

                self.ctypes = ctypes
                self.mci_fn = ctypes.windll.winmm.mciSendStringW
                self.backend = "mci"
            except Exception:
                pass

    def _mci(self, cmd):
        buf = self.ctypes.create_unicode_buffer(256)
        with self.lock:
            self.mci_fn(cmd, buf, 255, 0)
        return buf.value

    # ---- loading -----------------------------------------------------
    def start(self):
        if self.backend:
            threading.Thread(target=self._prepare, daemon=True).start()
        else:
            print("Audio off: install pygame (pip install pygame) or use Windows.")

    def _prepare(self):
        try:
            for name, parts in SFX_PARTS.items():
                path = os.path.join(self.dir, f"{name}.wav")
                write_wav(path, sfx_samples(parts))
                if self.backend == "pygame":
                    self.sounds[name] = self.pg.mixer.Sound(path)
                else:
                    self._mci(f'open "{path}" type waveaudio alias sfx_{name}')
            self.sfx_ready = True

            path = os.path.join(self.dir, "theme.wav")
            write_wav(path, build_music(), 0.9)
            if self.backend == "pygame":
                self.music_snd = self.pg.mixer.Sound(path)
                self.music_snd.set_volume(0.45)
            else:
                self._mci(f'open "{path}" type waveaudio alias bgm')
                self._mci("setaudio bgm volume to 450")
            self.music_ready = True
            if self.music_on:
                self._play_music()
            if self.backend == "mci":
                self._mci_loop()
        except Exception as exc:  # audio must never crash the game
            print("Audio disabled:", exc)

    def _mci_loop(self):
        while self.running:
            if self.music_on and self.music_ready:
                if self._mci("status bgm mode") == "stopped":
                    self._mci("play bgm from 0")
            time.sleep(0.05)

    # ---- controls ----------------------------------------------------
    def play(self, name):
        if not (self.sfx_on and self.sfx_ready):
            return
        try:
            if self.backend == "pygame":
                self.sounds[name].play()
            else:
                self._mci(f"play sfx_{name} from 0")
        except Exception:
            pass

    def _play_music(self):
        try:
            if self.backend == "pygame":
                self.music_snd.play(loops=-1)
            else:
                self._mci("play bgm from 0")
        except Exception:
            pass

    def _stop_music(self):
        try:
            if self.backend == "pygame":
                self.music_snd.stop()
            else:
                self._mci("stop bgm")
        except Exception:
            pass

    def toggle_music(self):
        self.music_on = not self.music_on
        if self.music_ready:
            self._play_music() if self.music_on else self._stop_music()
        return self.music_on

    def toggle_sfx(self):
        self.sfx_on = not self.sfx_on
        return self.sfx_on

    def shutdown(self):
        self.running = False
        try:
            if self.backend == "pygame":
                self.pg.mixer.quit()
            elif self.backend == "mci":
                self._mci("close all")
        except Exception:
            pass
        shutil.rmtree(self.dir, ignore_errors=True)


# ==== UI ====
DIFF_COLORS = {
    "EASY": ("#43b047", "#ffffff"),
    "MEDIUM": ("#fbd000", "#2b1600"),
    "HARD": ("#e52521", "#ffffff"),
}

# Super Mario 8-bit palette
SKY_BANDS = ["#3b78f5", "#4d8bf9", "#609dfc", "#75afff", "#8bc0ff"]
CLOUD_WHITE = "#ffffff"
CLOUD_SHADOW = "#c7dcff"
HILL_LIGHT = "#6bd15b"
HILL_DARK = "#2d8a3e"
BUSH_LIGHT = "#57c84d"
BUSH_DARK = "#1f6e2d"
BRICK_DARK = "#4a1904"
BRICK_RED = "#c84c0c"
BRICK_HI = "#e67838"
COIN_GOLD = "#fbd000"
COIN_SHINE = "#fff3a1"
COIN_DARK = "#3b2400"
PIPE_GREEN = "#43b047"
PIPE_HI = "#7ce06b"
PIPE_DARK = "#144d19"
MARIO_RED = "#e52521"
TILE_EMPTY = "#fff6d6"
TILE_LOCKED = "#9c5221"
TILE_MATCH_BG = "#ffe066"
TILE_MATCH_FG = "#2b1600"
TILE_SOLVED_BG = "#c7f9cc"
TILE_SOLVED_FG = "#0f5132"
TILE_GUIDE_EMPTY = "#e8f1ff"
TILE_GUIDE_LOCKED = "#82451c"
ERROR_RED = "#e52521"
HEART_FULL = "#ff3b5c"
HEART_EMPTY = "#6b2708"
INK_DARK = "#1f1209"
INK_LOCKED = "#f8e8c8"

FONT_LOGO = ("Courier", 34, "bold")
FONT_TITLE = ("Courier", 19, "bold")
FONT_HUD = ("Courier", 11, "bold")
FONT_NUM = ("Courier", 14, "bold")
FONT_TILE = ("Courier", 16, "bold")
FONT_SMALL = ("Courier", 9, "bold")

MAX_LIVES = 3

audio = None  # created in run_game()


def play_sfx(kind):
    if audio:
        audio.play(kind)


# ---------------------------------------------------------------------
#  Pixel art helpers
# ---------------------------------------------------------------------
def make_sprite(pattern, palette, scale=2):
    img = tk.PhotoImage(width=len(pattern[0]), height=len(pattern))
    for y, row in enumerate(pattern):
        for x, ch in enumerate(row):
            if ch in palette:
                img.put(palette[ch], (x, y))
    return img.zoom(scale, scale)


COIN_PATTERN = [
    "..DDDD..",
    ".DXXSXD.",
    "DXXSXXXD",
    "DXXSXXXD",
    "DXXSXXXD",
    "DXXSXXXD",
    ".DXXXXD.",
    "..DDDD..",
]
COIN_PALETTE = {"D": COIN_DARK, "X": COIN_GOLD, "S": COIN_SHINE}

HEART_PATTERN = [
    ".XX..XX.",
    "XXXXXXXX",
    "XXXXXXXX",
    "XXXXXXXX",
    ".XXXXXX.",
    "..XXXX..",
    "...XX...",
]

MUSHROOM_PATTERN = [
    "..RRRR..",
    ".RWWRRR.",
    "RWWWWRRR",
    "RRRRRRRR",
    ".SSKKSS.",
    ".SSKKSS.",
    ".SSSSSS.",
    "..SSSS..",
]
MUSHROOM_PALETTE = {"R": MARIO_RED, "W": "#ffffff", "S": "#fbe3b0", "K": INK_DARK}


def draw_pixel_block(canvas, x, y, size, kind="question", tags="bg"):
    if kind == "question":
        canvas.create_rectangle(x, y, x + size, y + size, fill=COIN_GOLD, outline=INK_DARK, width=2, tags=tags)
        p = size // 8
        for rx, ry in [(1, 1), (6, 1), (1, 6), (6, 6)]:
            canvas.create_rectangle(x + rx * p, y + ry * p, x + (rx + 1) * p, y + (ry + 1) * p, fill=COIN_DARK, outline="", tags=tags)
        for qx, qy in [(3, 1), (4, 1), (2, 2), (5, 2), (4, 3), (3, 4), (3, 6)]:
            canvas.create_rectangle(x + qx * p, y + qy * p, x + (qx + 1) * p, y + (qy + 1) * p, fill=INK_DARK, outline="", tags=tags)
    else:
        canvas.create_rectangle(x, y, x + size, y + size, fill=BRICK_RED, outline=BRICK_DARK, width=2, tags=tags)
        half = size // 2
        canvas.create_line(x, y + half, x + size, y + half, fill=BRICK_DARK, width=2, tags=tags)
        canvas.create_line(x + half, y, x + half, y + half, fill=BRICK_DARK, width=2, tags=tags)
        canvas.create_line(x + size // 4, y + half, x + size // 4, y + size, fill=BRICK_DARK, width=2, tags=tags)
        canvas.create_line(x + 3 * size // 4, y + half, x + 3 * size // 4, y + size, fill=BRICK_DARK, width=2, tags=tags)


def draw_pixel_pipe(canvas, x, bottom_y, width, height, tags="bg"):
    top_y = bottom_y - height
    lip_h = 16
    canvas.create_rectangle(x + 5, top_y + lip_h, x + width - 5, bottom_y, fill=PIPE_GREEN, outline=PIPE_DARK, width=2, tags=tags)
    canvas.create_rectangle(x + 11, top_y + lip_h, x + 19, bottom_y, fill=PIPE_HI, outline="", tags=tags)
    canvas.create_rectangle(x, top_y, x + width, top_y + lip_h, fill=PIPE_GREEN, outline=PIPE_DARK, width=2, tags=tags)
    canvas.create_rectangle(x + 7, top_y + 2, x + 16, top_y + lip_h - 2, fill=PIPE_HI, outline="", tags=tags)


def draw_flag_pole(canvas, x, ground_y, tags="bg"):
    canvas.create_rectangle(x, ground_y - 150, x + 5, ground_y, fill="#dfe8df", outline=PIPE_DARK, tags=tags)
    canvas.create_oval(x - 3, ground_y - 158, x + 8, ground_y - 147, fill=PIPE_GREEN, outline=PIPE_DARK, tags=tags)
    canvas.create_polygon(x + 5, ground_y - 146, x + 40, ground_y - 132, x + 5, ground_y - 118,
                          fill=MARIO_RED, outline=BRICK_DARK, tags=tags)
    canvas.create_rectangle(x - 10, ground_y - 12, x + 15, ground_y, fill=BRICK_RED, outline=BRICK_DARK, tags=tags)


def build_pixel_background(canvas, width, height):
    canvas.delete("bg")
    bands = len(SKY_BANDS)
    band_h = max(1, height // bands)
    for i, col in enumerate(SKY_BANDS):
        canvas.create_rectangle(0, i * band_h, width, (i + 1) * band_h + 4, fill=col, outline="", tags="bg")

    def draw_cloud(cx, cy, s=7):
        parts = [(1, 0, 3, 1, CLOUD_WHITE), (0, 1, 5, 1, CLOUD_WHITE), (0, 2, 5, 1, CLOUD_SHADOW)]
        for bx, by, bw, bh, col in parts:
            canvas.create_rectangle(cx + bx * s, cy + by * s, cx + (bx + bw) * s, cy + (by + bh) * s, fill=col, outline="", tags="bg")

    draw_cloud(18, 28, 7)
    draw_cloud(width - 170, 44, 7)
    draw_cloud(width // 2 - 65, 8, 6)

    ground_y = height - 46
    hills = [
        (0, ground_y - 26, 165, 26, HILL_LIGHT),
        (26, ground_y - 58, 112, 32, HILL_LIGHT),
        (56, ground_y - 84, 50, 26, HILL_DARK),
        (width - 210, ground_y - 30, 210, 30, HILL_LIGHT),
        (width - 155, ground_y - 68, 155, 38, HILL_DARK),
    ]
    for x0, y0, w0, h0, col in hills:
        canvas.create_rectangle(x0, y0, x0 + w0, y0 + h0, fill=col, outline="", tags="bg")

    for bx in (12, width - 115):
        canvas.create_rectangle(bx + 8, ground_y - 24, bx + 64, ground_y, fill=BUSH_LIGHT, outline=BUSH_DARK, width=2, tags="bg")
        canvas.create_rectangle(bx + 18, ground_y - 34, bx + 54, ground_y - 18, fill=BUSH_LIGHT, outline=BUSH_DARK, width=2, tags="bg")

    draw_pixel_pipe(canvas, 8, ground_y, 52, 72)
    draw_pixel_pipe(canvas, width - 60, ground_y, 52, 56)
    draw_pixel_block(canvas, 18, 130, 28, "question")
    draw_pixel_block(canvas, width - 46, 130, 28, "brick")
    draw_flag_pole(canvas, width - 95, ground_y)

    step = 24
    for x in range(0, width + step, step):
        canvas.create_rectangle(x, ground_y, x + step, ground_y + 15, fill=BRICK_RED, outline=BRICK_DARK, tags="bg")
        canvas.create_rectangle(x, ground_y + 15, x + step, height, fill=BRICK_DARK, outline="#260c02", tags="bg")


# ---------------------------------------------------------------------
#  Window + shared state
# ---------------------------------------------------------------------
window = bg_canvas = None
coin_icon = heart_full_img = heart_empty_img = mushroom_img = None
menu_screen = game_screen = None
status_label = diff_badge = coins_label = menu_info = press_label = None

current_level_idx = 0
board = LEVELS[0]["board"]
solution = LEVELS[0]["solution"]
lives = MAX_LIVES
game_over = False
solved_count = 0
given_count = 0
empty_count = 0
TOTAL_CELLS = 81
selected = None
current_screen = None
blink_on = True

tiles = {}
numbers = {}
level_buttons = {}
menu_level_buttons = {}
heart_labels = []
music_buttons = []
sfx_buttons = []

def show_screen(screen):
    """Resize the window to fit `screen`, repaint the scenery, embed the screen."""
    global current_screen
    current_screen = screen
    bg_canvas.delete("screen")
    screen.update_idletasks()
    width = max(780, screen.winfo_reqwidth() + 220)
    height = max(740, screen.winfo_reqheight() + 120)
    height = min(height, window.winfo_screenheight() - 80)
    x = max(0, (window.winfo_screenwidth() - width) // 2)
    y = max(0, (window.winfo_screenheight() - height) // 2 - 20)
    window.geometry(f"{width}x{height}+{x}+{y}")
    bg_canvas.config(width=width, height=height)
    window.update_idletasks()
    build_pixel_background(bg_canvas, width, height)
    bg_canvas.create_window(width // 2, (height - 46) // 2, window=screen, anchor="center", tags="screen")


def update_audio_buttons():
    for b in music_buttons:
        b.config(text="MUSIC: ON" if audio.music_on else "MUSIC: OFF",
                 bg=PIPE_GREEN if audio.music_on else BRICK_RED)
    for b in sfx_buttons:
        b.config(text="SFX: ON" if audio.sfx_on else "SFX: OFF",
                 bg=PIPE_GREEN if audio.sfx_on else BRICK_RED)


def toggle_music():
    audio.toggle_music()
    update_audio_buttons()
    play_sfx("select")


def toggle_sfx():
    audio.toggle_sfx()
    update_audio_buttons()
    play_sfx("select")


def quit_game():
    audio.shutdown()
    window.destroy()


def show_menu(sound=True):
    if sound:
        play_sfx("pipe")
    show_screen(menu_screen)


def start_game(idx=None):
    global current_level_idx
    if idx is not None:
        current_level_idx = idx
    play_sfx("start")
    load_level(current_level_idx)
    show_screen(game_screen)


# ---------------------------------------------------------------------
#  Game logic
# ---------------------------------------------------------------------
def update_hearts():
    for i, lbl in enumerate(heart_labels):
        lbl.config(image=heart_full_img if i < lives else heart_empty_img)


def update_coins():
    filled = solved_count - given_count
    coins_label.config(text=f"COINS x{filled:02d}/{empty_count:02d}")


def refresh_highlights(active_pos=None):
    sel_r, sel_c = active_pos if active_pos else (None, None)
    for (r, c), tile in tiles.items():
        val = tile["text"]
        is_default = board[r][c] != "-"
        is_solved = tile["state"] == "disabled" and not is_default
        in_guide = sel_r is not None and (r == sel_r or c == sel_c)

        if selected is not None and val == str(selected):
            tile.config(bg=TILE_MATCH_BG, fg=TILE_MATCH_FG, disabledforeground=TILE_MATCH_FG)
        elif is_default:
            bg = TILE_GUIDE_LOCKED if in_guide else TILE_LOCKED
            tile.config(bg=bg, fg=INK_LOCKED, disabledforeground=INK_LOCKED)
        elif is_solved:
            tile.config(bg=TILE_SOLVED_BG, fg=TILE_SOLVED_FG, disabledforeground=TILE_SOLVED_FG)
        else:
            bg = TILE_GUIDE_EMPTY if in_guide else TILE_EMPTY
            tile.config(bg=bg, fg=INK_DARK, disabledforeground=TILE_SOLVED_FG)


def select_number(n):
    global selected
    if game_over:
        return
    play_sfx("select")
    selected = None if selected == n else n
    status_label.config(
        text="PICK DIGIT" if selected is None else f"COIN: {n}",
        fg="#ffffff" if selected is None else COIN_GOLD,
    )
    for number, button in numbers.items():
        active = number == selected
        button.config(
            bg=COIN_GOLD if active else TILE_EMPTY,
            fg=COIN_DARK if active else INK_DARK,
            relief="sunken" if active else "flat",
        )
    refresh_highlights()


def show_end_dialog(won):
    popup = tk.Toplevel(window)
    popup.title("COURSE CLEAR!" if won else "GAME OVER")
    popup.configure(bg=BRICK_DARK, highlightbackground=COIN_GOLD, highlightthickness=4)
    popup.resizable(False, False)
    popup.transient(window)
    popup.grab_set()

    msg = "COURSE CLEAR!" if won else "GAME OVER"
    sub = "Thank you Su-Ohmies! Level cleared!" if won else "Out of lives (0/3 hearts)."
    fg = COIN_GOLD if won else ERROR_RED

    tk.Label(popup, image=mushroom_img if won else coin_icon, bg=BRICK_DARK).pack(pady=(16, 0))
    tk.Label(popup, text=msg, font=FONT_TITLE, bg=BRICK_DARK, fg=fg).pack(padx=34, pady=(6, 4))
    tk.Label(popup, text=sub, font=FONT_HUD, bg=BRICK_DARK, fg="#ffffff").pack(padx=34, pady=(0, 14))

    btns = tk.Frame(popup, bg=BRICK_DARK)
    btns.pack(pady=(0, 16))

    def go_menu():
        popup.destroy()
        show_menu()

    def retry():
        popup.destroy()
        play_sfx("select")
        load_level(current_level_idx)

    def next_level():
        popup.destroy()
        play_sfx("start")
        load_level(current_level_idx + 1)

    if won and current_level_idx < len(LEVELS) - 1:
        tk.Button(btns, text="NEXT LEVEL \u25b6", font=FONT_HUD, bg=PIPE_GREEN, fg="#ffffff",
                  relief="flat", padx=14, pady=6, cursor="hand2", command=next_level).pack(side="left", padx=6)
    tk.Button(btns, text="RETRY" if not won else "REPLAY", font=FONT_HUD,
              bg=PIPE_GREEN if not won else BRICK_RED, fg="#ffffff" if not won else COIN_GOLD,
              relief="flat", padx=14, pady=6, cursor="hand2", command=retry).pack(side="left", padx=6)
    tk.Button(btns, text="MAIN MENU", font=FONT_HUD, bg=BRICK_RED, fg=COIN_GOLD,
              relief="flat", padx=14, pady=6, cursor="hand2", command=go_menu).pack(side="left", padx=6)

    popup.protocol("WM_DELETE_WINDOW", go_menu)  # closing the popup never leaves the game stuck
    popup.update_idletasks()
    px = window.winfo_x() + (window.winfo_width() - popup.winfo_width()) // 2
    py = window.winfo_y() + (window.winfo_height() - popup.winfo_height()) // 2
    popup.geometry(f"+{px}+{py}")


def flash_error(r, c):
    tile = tiles[(r, c)]
    tile.config(bg=ERROR_RED, fg="#ffffff")
    window.after(190, lambda: refresh_highlights((r, c)))


def select_tile(r, c):
    global lives, game_over, solved_count
    if game_over:
        return
    tile = tiles[(r, c)]
    refresh_highlights((r, c))

    if selected is None or tile["text"] != "" or tile["state"] == "disabled":
        return

    if str(selected) == solution[r][c]:
        tile.config(text=str(selected), state="disabled")
        solved_count += 1
        update_coins()
        refresh_highlights((r, c))
        if solved_count == TOTAL_CELLS:
            game_over = True
            status_label.config(text="COURSE CLEAR!", fg=COIN_GOLD)
            play_sfx("clear")
            window.after(500, lambda: show_end_dialog(won=True))
        else:
            status_label.config(text=f"NICE! {solved_count}/{TOTAL_CELLS}", fg="#ffffff")
            play_sfx("coin")
    else:
        lives -= 1
        update_hearts()
        flash_error(r, c)
        if lives <= 0:
            game_over = True
            status_label.config(text="GAME OVER", fg=ERROR_RED)
            play_sfx("gameover")
            window.after(600, lambda: show_end_dialog(won=False))
        else:
            status_label.config(text=f"BONK! {lives} LEFT", fg=COIN_GOLD)
            play_sfx("bonk")


def load_level(idx):
    global current_level_idx, board, solution, lives, game_over, selected
    global solved_count, given_count, empty_count
    current_level_idx = idx
    lvl = LEVELS[idx]
    board = lvl["board"]
    solution = lvl["solution"]
    lives = MAX_LIVES
    game_over = False
    selected = None
    solved_count = 0

    update_hearts()

    diff_bg, diff_fg = DIFF_COLORS[lvl["difficulty"]]
    diff_badge.config(text=f"{lvl['difficulty']} // W-{lvl['name']}", bg=diff_bg, fg=diff_fg)

    for i, btn in level_buttons.items():
        active = i == idx
        btn.config(
            bg=COIN_GOLD if active else TILE_EMPTY,
            fg=COIN_DARK if active else INK_DARK,
            relief="sunken" if active else "flat",
        )
    highlight_menu_levels()

    for button in numbers.values():
        button.config(bg=TILE_EMPTY, fg=INK_DARK, relief="flat")

    status_label.config(text="1-UP READY", fg="#ffffff")

    for r in range(9):
        for c in range(9):
            value = board[r][c]
            tile = tiles[(r, c)]
            if value != "-":
                solved_count += 1
                tile.config(text=value, state="disabled", cursor="arrow")
            else:
                tile.config(text="", state="normal", cursor="hand2")

    given_count = solved_count
    empty_count = TOTAL_CELLS - given_count
    update_coins()
    refresh_highlights()


# ---------------------------------------------------------------------
#  Startup menu logic
# ---------------------------------------------------------------------
def highlight_menu_levels():
    for i, btn in menu_level_buttons.items():
        active = i == current_level_idx
        btn.config(
            bg=COIN_GOLD if active else TILE_EMPTY,
            fg=COIN_DARK if active else INK_DARK,
            relief="sunken" if active else "flat",
            text=(("\u25b6" + LEVELS[i]["name"]) if active else LEVELS[i]["name"]),
        )
    lvl = LEVELS[current_level_idx]
    menu_info.config(text=f"WORLD {lvl['name']}  \u2022  {lvl['difficulty']}  \u2022  {MAX_LIVES} LIVES")


def select_menu_level(idx, sound=True):
    global current_level_idx
    current_level_idx = idx
    if sound:
        play_sfx("select")
    highlight_menu_levels()


def blink():
    global blink_on
    blink_on = not blink_on
    press_label.config(fg=COIN_GOLD if blink_on else BRICK_DARK)
    window.after(550, blink)


def on_key(event):
    if current_screen is menu_screen:
        k = event.keysym
        if k in ("Return", "space"):
            start_game(current_level_idx)
        elif k == "Left" and current_level_idx > 0:
            select_menu_level(current_level_idx - 1)
        elif k == "Right" and current_level_idx < len(LEVELS) - 1:
            select_menu_level(current_level_idx + 1)
        elif k == "Up" and current_level_idx >= 2:
            select_menu_level(current_level_idx - 2)
        elif k == "Down" and current_level_idx + 2 < len(LEVELS):
            select_menu_level(current_level_idx + 2)
        elif k.lower() == "m":
            toggle_music()
    elif current_screen is game_screen:
        if event.char and event.char in "123456789":
            select_number(int(event.char))
        elif event.keysym == "Escape":
            show_menu()


def run_game():
    """Build the window and start the game. Call this from main.py."""
    global audio, window, bg_canvas, coin_icon, heart_full_img, heart_empty_img, mushroom_img
    global menu_screen, game_screen, status_label, diff_badge, coins_label, menu_info, press_label

    audio = Audio()
    window = tk.Tk()
    window.title("SU-OHMIES // SUPER PIXEL SUDOKU")
    window.resizable(False, False)

    bg_canvas = tk.Canvas(window, width=780, height=760, highlightthickness=0, bd=0)
    bg_canvas.place(x=0, y=0, relwidth=1, relheight=1)

    coin_icon = make_sprite(COIN_PATTERN, COIN_PALETTE, 2)
    heart_full_img = make_sprite(HEART_PATTERN, {"X": HEART_FULL}, 2)
    heart_empty_img = make_sprite(HEART_PATTERN, {"X": HEART_EMPTY}, 2)
    mushroom_img = make_sprite(MUSHROOM_PATTERN, MUSHROOM_PALETTE, 5)

    # Both screens are embedded INTO the sky canvas, so the Mario scenery shows around them.
    menu_screen = tk.Frame(window, bg=BRICK_DARK, padx=26, pady=18,
                           highlightbackground=COIN_GOLD, highlightthickness=4)
    game_screen = tk.Frame(window, bg=BRICK_DARK, padx=10, pady=8,
                           highlightbackground=COIN_GOLD, highlightthickness=4)



    # ---------------------------------------------------------------------
    #  STARTUP MENU UI
    # ---------------------------------------------------------------------
    logo = tk.Frame(menu_screen, bg=BRICK_RED, padx=16, pady=10,
                    highlightbackground=COIN_GOLD, highlightthickness=3)
    logo.pack(fill="x")
    tk.Label(logo, image=mushroom_img, bg=BRICK_RED).pack(side="left", padx=(4, 12))
    logo_text = tk.Frame(logo, bg=BRICK_RED)
    logo_text.pack(side="left", expand=True)
    tk.Label(logo_text, text="\u2605  SUPER  \u2605", font=("Courier", 14, "bold"), bg=BRICK_RED, fg="#ffffff").pack()
    tk.Label(logo_text, text="SU-OHMIES", font=FONT_LOGO, bg=BRICK_RED, fg=COIN_GOLD).pack()
    tk.Label(logo_text, text="PIXEL SUDOKU ADVENTURE", font=FONT_SMALL, bg=BRICK_RED, fg=COIN_SHINE).pack()
    tk.Label(logo, image=mushroom_img, bg=BRICK_RED).pack(side="left", padx=(12, 4))

    world_card = tk.Frame(menu_screen, bg=BRICK_RED, padx=16, pady=10,
                          highlightbackground=COIN_GOLD, highlightthickness=2)
    world_card.pack(fill="x", pady=(14, 8))
    tk.Label(world_card, text="\u2014  WORLD SELECT  \u2014", font=FONT_HUD, bg=BRICK_RED, fg="#ffffff").pack(pady=(0, 6))

    for w in range(3):
        row = tk.Frame(world_card, bg=BRICK_RED)
        row.pack(fill="x", pady=3)
        diff = LEVELS[w * 2]["difficulty"]
        dbg, dfg = DIFF_COLORS[diff]
        tk.Label(row, text=f"WORLD {w + 1}", font=FONT_HUD, bg=BRICK_RED, fg="#ffffff", width=8, anchor="w").pack(side="left")
        tk.Label(row, text=diff, font=FONT_SMALL, bg=dbg, fg=dfg, width=8, pady=3).pack(side="left", padx=(0, 12))
        for s in range(2):
            idx = w * 2 + s
            b = tk.Button(row, text=LEVELS[idx]["name"], font=FONT_NUM, width=7, relief="flat", bd=0,
                          cursor="hand2", command=lambda i=idx: select_menu_level(i))
            b.pack(side="left", padx=4, ipady=2)
            menu_level_buttons[idx] = b

    menu_info = tk.Label(menu_screen, text="", font=FONT_HUD, bg=BRICK_DARK, fg=COIN_SHINE)
    menu_info.pack(pady=(2, 8))

    menu_actions = tk.Frame(menu_screen, bg=BRICK_DARK)
    menu_actions.pack()

    tk.Button(menu_actions, text="\u25b6 START GAME", font=("Courier", 14, "bold"), bg=PIPE_GREEN, fg="#ffffff",
              activebackground=PIPE_DARK, activeforeground=COIN_GOLD, relief="flat", padx=22, pady=9,
              cursor="hand2", command=lambda: start_game(current_level_idx)).pack(side="left", padx=5)

    menu_music_btn = tk.Button(menu_actions, text="MUSIC: ON", font=FONT_HUD, bg=PIPE_GREEN, fg="#ffffff",
                               activebackground=PIPE_DARK, relief="flat", padx=10, pady=10,
                               cursor="hand2", command=toggle_music)
    menu_music_btn.pack(side="left", padx=5)
    menu_sfx_btn = tk.Button(menu_actions, text="SFX: ON", font=FONT_HUD, bg=PIPE_GREEN, fg="#ffffff",
                             activebackground=PIPE_DARK, relief="flat", padx=10, pady=10,
                             cursor="hand2", command=toggle_sfx)
    menu_sfx_btn.pack(side="left", padx=5)

    press_label = tk.Label(menu_screen, text="PRESS ENTER TO START", font=FONT_HUD, bg=BRICK_DARK, fg=COIN_GOLD)
    press_label.pack(pady=(12, 0))
    tk.Label(menu_screen, text="ARROWS: SELECT WORLD   M: MUSIC   1-9: DIGITS IN GAME",
             font=FONT_SMALL, bg=BRICK_DARK, fg="#c9a27a").pack(pady=(4, 0))

    music_buttons.append(menu_music_btn)
    sfx_buttons.append(menu_sfx_btn)

    # ---------------------------------------------------------------------
    #  GAME SCREEN UI
    # ---------------------------------------------------------------------
    header = tk.Frame(game_screen, bg=BRICK_RED, padx=12, pady=8, highlightbackground=COIN_GOLD, highlightthickness=3)
    header.pack(fill="x", pady=(0, 6))

    title_wrap = tk.Frame(header, bg=BRICK_RED)
    title_wrap.pack(side="left")
    tk.Label(title_wrap, image=coin_icon, bg=BRICK_RED).pack(side="left", padx=(0, 8))
    tk.Label(title_wrap, text="SU-OHMIES", font=FONT_TITLE, bg=BRICK_RED, fg=COIN_GOLD).pack(side="left")

    status_label = tk.Label(header, text="1-UP READY", font=FONT_HUD, bg=BRICK_RED, fg="#ffffff")
    status_label.pack(side="right", padx=(10, 0))

    hearts_wrap = tk.Frame(header, bg=BRICK_RED)
    hearts_wrap.pack(side="right", padx=(0, 10))
    for _ in range(MAX_LIVES):
        hl = tk.Label(hearts_wrap, image=heart_full_img, bg=BRICK_RED)
        hl.pack(side="left", padx=2)
        heart_labels.append(hl)

    level_bar = tk.Frame(game_screen, bg=BRICK_DARK, padx=8, pady=6, highlightbackground=COIN_GOLD, highlightthickness=2)
    level_bar.pack(fill="x", pady=(0, 6))

    diff_badge = tk.Label(level_bar, text="EASY", font=FONT_SMALL, padx=8, pady=3)
    diff_badge.pack(side="left", padx=(0, 8))

    level_btns_wrap = tk.Frame(level_bar, bg=BRICK_DARK)
    level_btns_wrap.pack(side="left")

    coins_label = tk.Label(level_bar, text="COINS x00/00", font=FONT_HUD, bg=BRICK_DARK, fg=COIN_GOLD)
    coins_label.pack(side="right")

    digits_outer = tk.Frame(game_screen, bg=BRICK_DARK, padx=6, pady=6, highlightbackground=COIN_GOLD, highlightthickness=3)
    digits_outer.pack(pady=4)

    for i in range(1, 10):
        button = tk.Button(digits_outer, text=str(i), width=3, font=FONT_NUM, bg=TILE_EMPTY, fg=INK_DARK,
                           activebackground=COIN_GOLD, activeforeground=COIN_DARK, relief="flat", bd=0,
                           cursor="hand2", command=lambda n=i: select_number(n))
        button.grid(row=0, column=i - 1, padx=3, pady=2, ipady=3)
        numbers[i] = button

    grid_outer = tk.Frame(game_screen, bg=BRICK_DARK, padx=8, pady=8, highlightbackground=COIN_GOLD, highlightthickness=4)
    grid_outer.pack(pady=6)

    for idx, lvl in enumerate(LEVELS):
        btn = tk.Button(level_btns_wrap, text=lvl["name"], font=FONT_SMALL, padx=7, pady=3, relief="flat", bd=0,
                        cursor="hand2", command=lambda i=idx: (play_sfx("select"), load_level(i)))
        btn.pack(side="left", padx=2)
        level_buttons[idx] = btn

    for r in range(9):
        for c in range(9):
            box_is_pipe = (r // 3 + c // 3) % 2 == 1
            cell_frame = tk.Frame(grid_outer, bg=PIPE_GREEN if box_is_pipe else BRICK_HI, padx=2, pady=2)
            cell_frame.grid(
                row=r,
                column=c,
                padx=(4 if c % 3 == 0 else 1, 4 if c % 3 == 2 else 1),
                pady=(4 if r % 3 == 0 else 1, 4 if r % 3 == 2 else 1),
            )
            tile = tk.Button(cell_frame, text="", width=2, height=1, font=FONT_TILE, bg=TILE_EMPTY, fg=INK_DARK,
                             disabledforeground=TILE_SOLVED_FG, activebackground=COIN_GOLD, activeforeground=COIN_DARK,
                             relief="flat", bd=0, cursor="hand2", command=lambda r=r, c=c: select_tile(r, c))
            tile.pack(ipadx=4, ipady=2)
            tiles[(r, c)] = tile

    footer = tk.Frame(game_screen, bg=BRICK_DARK, padx=8, pady=6, highlightbackground=COIN_GOLD, highlightthickness=2)
    footer.pack(fill="x", pady=(4, 0))

    tk.Button(footer, text="\u25c0 MENU", font=FONT_HUD, bg=BRICK_RED, fg=COIN_GOLD, activebackground=BRICK_HI,
              relief="flat", padx=12, pady=6, cursor="hand2", command=show_menu).pack(side="left", padx=(0, 6))

    game_music_btn = tk.Button(footer, text="MUSIC: ON", font=FONT_HUD, bg=PIPE_GREEN, fg="#ffffff",
                               activebackground=PIPE_DARK, relief="flat", padx=10, pady=6, cursor="hand2",
                               command=toggle_music)
    game_music_btn.pack(side="left", padx=(0, 6))
    game_sfx_btn = tk.Button(footer, text="SFX: ON", font=FONT_HUD, bg=PIPE_GREEN, fg="#ffffff",
                             activebackground=PIPE_DARK, relief="flat", padx=10, pady=6, cursor="hand2",
                             command=toggle_sfx)
    game_sfx_btn.pack(side="left")

    tk.Button(footer, text="WARP RESET", font=FONT_HUD, bg=PIPE_GREEN, fg="#ffffff", activebackground=PIPE_DARK,
              activeforeground=COIN_GOLD, relief="flat", padx=14, pady=6, cursor="hand2",
              command=lambda: (play_sfx("pipe"), load_level(current_level_idx))).pack(side="right")

    music_buttons.append(game_music_btn)
    sfx_buttons.append(game_sfx_btn)

    # ---------------------------------------------------------------------
    #  Boot
    # ---------------------------------------------------------------------
    window.bind("<Key>", on_key)
    window.protocol("WM_DELETE_WINDOW", quit_game)
    select_menu_level(0, sound=False)
    update_audio_buttons()
    audio.start()
    show_menu(sound=False)
    blink()

    window.mainloop()


if __name__ == "__main__":
    run_game()