"""
HABOL TSINELAS! - Nanay vs. Anak  (Pong, tkinter version)

Only the standard library is used (tkinter). No pygame.
Controls: UP/DOWN or W/S = move, P = pause, M = sound on/off, ESC = menu.
Optional: put boy_front.png / boy_left.png in assets/characters/ for the boy sprite
(PNG needs Tk 8.6+, which any modern Python has). Without them a pixel-art boy is drawn.
Optional: pip install pyttsx3 for spoken lines. On Windows, beeps use winsound.
"""
import math
import os
import random
import re
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont

try:
    import winsound  # Windows only (built in)
except ImportError:
    winsound = None

# ----------------------------------------------------------------------------
# SETTINGS
# ----------------------------------------------------------------------------
BASE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(BASE, "assets")

W, H = 960, 600
FPS = 60
WIN_SCORE = 7
FT, FB = 70, H - 16        # field top / bottom
PW, PH = 28, 120           # paddle (tsinelas) size
BALL_W, BALL_H = 20, 46
PADDLE_SPEED = 520
AI_SPEED = 400
AI_ERROR = 55
BALL_R = 13
BALL_START = 400
BALL_MAX = 980
BALL_GAIN = 1.06

CREAM = (255, 240, 200)
YELLOW = (255, 214, 60)
BROWN = (60, 30, 14)
RED = (220, 50, 50)
PINK = (255, 130, 160)
BLUE = (80, 150, 255)

NANAY_LINES = [
    "KAKASELPON MO 'YAN!",
    "SAGOT KA NG SAGOT!",
    "MATA ANG GINAGAMIT SA PAGHAHANAP, HINDI BIBIG!",
    "WALA KA NA NAMANG GINAWA KUNDI MAGLARO!",
    "PAGOD NA PAGOD AKO DITO!",
]
ANAK_LINES = [
    "MA, LAST GAME NA!",
    "WAIT LANG, MA!",
    "LAG NA NAMAN!",
    "UNFAIR NAMAN!",
    "MA, HINAY-HINAY LANG!",
]
NANAY_WIN_EXTRA = [
    "MAGHUGAS KA NG PINGGAN!",
    "KAKASELPON MO 'YAN!",
    "WALANG LARO-LARO, MAGLINIS KA!",
]
ANAK_WIN_LINE = "WAG MO SAGUTIN NANAY MO!"


# ----------------------------------------------------------------------------
# SMALL HELPERS
# ----------------------------------------------------------------------------
def rgb(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v))) for v in c)


def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def pick_line(lines, last):
    choices = [l for l in lines if l != last] or lines
    return random.choice(choices)


_fonts = {}


def get_font(size):
    if size not in _fonts:
        _fonts[size] = tkfont.Font(family="Helvetica", size=-max(8, int(size * 0.8)), weight="bold")
    return _fonts[size]


def wrap_text(text, size, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if get_font(size).measure(test) <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


ANCHORS = {"center": "center", "topleft": "nw", "topright": "ne", "bottomright": "se",
           "midleft": "w", "midbottom": "s"}
OUTLINE_OFFS = ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 2), (-2, 2), (2, -2), (-2, -2))


def pixmap(rows, pal, scale=1):
    """Turn text rows into a pixel-art PhotoImage ('.' = transparent)."""
    width = max(len(r) for r in rows)
    img = tk.PhotoImage(width=width, height=len(rows))
    for y, row in enumerate(rows):
        row = row.center(width, ".")
        for x, ch in enumerate(row):
            if ch in pal:
                img.put(rgb(pal[ch]), (x, y))
    return img.zoom(scale) if scale > 1 else img


class Painter:
    """Draws shapes on the canvas under one tag. `shade` darkens every colour (0-255)."""

    def __init__(self, cv, tag, shade=0):
        self.cv, self.tag, self.k = cv, tag, 1 - shade / 255

    def col(self, c):
        return rgb(tuple(v * self.k for v in c))

    def rect(self, x, y, w, h, c, ring=0):
        if ring:
            self.cv.create_rectangle(x, y, x + w, y + h, outline=self.col(c), width=ring, tags=self.tag)
        else:
            self.cv.create_rectangle(x, y, x + w, y + h, fill=self.col(c), outline="", tags=self.tag)

    def circle(self, cx, cy, r, c, ring=0):
        if ring:
            self.cv.create_oval(cx - r, cy - r, cx + r, cy + r, outline=self.col(c), width=ring, tags=self.tag)
        else:
            self.cv.create_oval(cx - r, cy - r, cx + r, cy + r, fill=self.col(c), outline="", tags=self.tag)

    def oval(self, x, y, w, h, c):
        self.cv.create_oval(x, y, x + w, y + h, fill=self.col(c), outline="", tags=self.tag)

    def line(self, x1, y1, x2, y2, c, w=1):
        self.cv.create_line(x1, y1, x2, y2, fill=self.col(c), width=w, tags=self.tag)

    def arc(self, x, y, w, h, c, start, extent, width=1):
        self.cv.create_arc(x, y, x + w, y + h, start=start, extent=extent, style="arc",
                           outline=self.col(c), width=width, tags=self.tag)

    def poly(self, pts, c, outline=None, width=1):
        flat = [v for p in pts for v in p]
        self.cv.create_polygon(flat, fill=self.col(c), outline=self.col(outline) if outline else "",
                               width=width, tags=self.tag)

    def text(self, x, y, s, size, c, anchor="center", outline=BROWN):
        f, a = get_font(size), ANCHORS[anchor]
        if outline:
            for dx, dy in OUTLINE_OFFS:
                self.cv.create_text(x + dx, y + dy, text=s, font=f, fill=self.col(outline), anchor=a, tags=self.tag)
        self.cv.create_text(x, y, text=s, font=f, fill=self.col(c), anchor=a, tags=self.tag)

    def tsinelas(self, cx, cy, w, h, angle, sole, strap):
        """A rubber flip-flop centred at (cx, cy), rotated counter-clockwise by `angle` degrees."""
        a = math.radians(angle)
        ca, sa = math.cos(a), math.sin(a)

        def T(gx, gy):  # 14x60 art grid -> screen
            dx, dy = (gx - 7) / 14 * w, (gy - 30) / 60 * h
            return (cx + dx * ca + dy * sa, cy - dx * sa + dy * ca)

        dark = tuple(max(0, v - 90) for v in sole)
        light = tuple(min(255, v + 50) for v in sole)
        left, right = [], []
        for y in list(range(0, 60, 2)) + [59]:
            base = 6.6 - 1.6 * (y / 59)
            if y < 7:
                hw = base * math.sqrt(max(0.05, 1 - ((7 - y) / 7) ** 2))
            elif y > 52:
                hw = base * math.sqrt(max(0.05, 1 - ((y - 52) / 7) ** 2))
            else:
                hw = base
            left.append(T(7 - hw, y))
            right.append(T(7 + hw, y))
        self.poly(left + right[::-1], sole, outline=dark, width=2)
        self.line(*T(4, 14), *T(4, 46), light, max(1, w / 7))
        sw = max(2, 2 * w / 14)
        self.line(*T(7, 12), *T(2, 25), strap, sw)
        self.line(*T(7, 12), *T(11, 25), strap, sw)
        self.poly([T(6, 9), T(9, 9), T(9, 13), T(6, 13)], dark)


# ----------------------------------------------------------------------------
# PIXEL ART: NANAY, ANAK
# ----------------------------------------------------------------------------
NANAY_ROWS = [
    "BBBB", "BBBB", "HHHHHHHH", "HHHHHHHHHH", "HSSSSSSSSH",
    "SEESSSSEES", "SKWSSSSWKS", "SSSSSSSSSS", "SSSMMMMSSS", "SSSSSSSS", "SS",
    "DDDDDDDDDDDD", "DDDDFDDDDFDDDD", "SDDDDDDDDDDDDS", "SDDFDDDDDDFDDS",
    "SDDDDDDDDDDDDS", "SDDDFDDDDFDDDS", "DDFDDDDDDFDD",
    "DDDDDDDDDDDDDD", "DFDDDDFDDDDFDD", "DDDDDDDDDDDDDDDD", "DDFDDDDFDDDDFDDD",
    "DDDDDDDDDDDDDDDD",
    "SS....SS", "SS....SS", "GGGG..GGGG",
]
NANAY_PAL = {
    "B": (40, 28, 28), "H": (40, 28, 28), "S": (230, 175, 125), "E": (30, 20, 20),
    "K": (30, 20, 20), "W": (255, 255, 255), "M": (200, 40, 40),
    "D": (240, 90, 130), "F": (255, 226, 80), "G": (70, 170, 130),
}
GIRL_ROWS = [
    "..HHHH..", ".HHHHHH.", "HHHHHHHH", "HHSSSSHH", "HSKSSKSH", "HSSSSSSH", "HHSSSSHH",
    "HHDDDDHH", "HHDDDDHH", "HDDDDDDH", "HDDDDDDH", ".DDDDDD.", "DDDDDDDD", "DDDDDDDD",
    ".SS..SS.", ".SS..SS.", ".RR..RR.",
]
GIRL_PAL = {"H": (20, 16, 22), "S": (240, 190, 140), "K": (30, 20, 20),
            "D": (240, 120, 165), "R": (200, 50, 90)}
BOY_ROWS = ["HHHH", "HHHHHH", "SSSSSS", "SKSSKS", "SSSSSS", "SSSS", "TTTTTT", "TTTTTT",
            "TTTTTT", "PPPPPP", "PP.PP"]
BOY_PAL = {"H": (70, 40, 30), "S": (240, 190, 140), "K": (30, 20, 20),
           "T": (170, 30, 40), "P": (40, 40, 120)}


def angle_dx(angle, s):
    return int(-math.sin(math.radians(angle)) * 6 * s)


# ----------------------------------------------------------------------------
# BACKGROUNDS (all drawn with shapes)
# ----------------------------------------------------------------------------
def bg_sala(p):
    p.rect(0, 0, W, H, (228, 198, 142))
    for x in range(0, W, 48):
        p.rect(x, 0, 24, 340, (219, 187, 129))
    p.rect(0, 340, W, 42, (122, 80, 50))
    p.rect(0, 376, W, 6, (88, 55, 34))
    p.rect(0, 382, W, H - 382, (168, 114, 68))
    for i, y in enumerate(range(382, H, 36)):
        p.line(0, y, W, y, (126, 84, 50), 2)
        for x in range((i % 2) * 60 - 60, W, 120):
            p.line(x, y, x, y + 36, (126, 84, 50), 2)
    # wall clock
    p.circle(480, 62, 34, (90, 55, 30))
    p.circle(480, 62, 29, (250, 245, 230))
    p.line(480, 62, 480, 41, (30, 30, 30), 3)
    p.line(480, 62, 494, 68, (30, 30, 30), 3)
    # family pictures
    for (x, y, w, h, c) in [(250, 36, 70, 56, (110, 160, 200)), (332, 50, 52, 70, (200, 150, 120)),
                            (560, 44, 60, 60, (140, 190, 130)), (632, 34, 74, 54, (210, 170, 200))]:
        p.rect(x, y, w, h, (96, 58, 30))
        p.rect(x + 5, y + 5, w - 10, h - 10, c)
        p.circle(x + w // 2 - 8, y + h // 2 - 4, 7, (240, 200, 160))
        p.circle(x + w // 2 + 9, y + h // 2 - 2, 6, (240, 200, 160))
    # TV on cabinet (left)
    p.rect(26, 300, 196, 82, (112, 70, 40))
    p.rect(26, 300, 196, 8, (78, 48, 28))
    p.rect(60, 292, 128, 8, (236, 226, 200))
    p.rect(44, 196, 160, 100, (25, 25, 30))
    p.rect(52, 204, 144, 80, (74, 112, 150))
    p.circle(110, 240, 12, (240, 200, 160))
    p.rect(96, 252, 30, 30, (200, 60, 90))
    p.line(124, 196, 100, 166, (40, 40, 40), 3)
    p.line(124, 196, 150, 166, (40, 40, 40), 3)
    # wooden sala set (right)
    p.rect(736, 236, 196, 70, (132, 82, 44))
    p.rect(748, 246, 172, 52, (186, 60, 54))
    p.rect(730, 296, 208, 22, (132, 82, 44))
    p.rect(748, 300, 172, 44, (186, 60, 54))
    p.rect(722, 268, 22, 100, (110, 66, 36))
    p.rect(926, 268, 22, 100, (110, 66, 36))
    for x in (734, 930):
        p.rect(x, 368, 10, 14, (80, 48, 26))
    # electric fan
    p.rect(655, 392, 66, 10, (70, 70, 80))
    p.rect(684, 320, 8, 74, (110, 110, 120))
    p.circle(688, 290, 34, (200, 230, 240))
    for a in (0, 120, 240):
        ex = 688 + int(math.cos(math.radians(a + 20)) * 24)
        ey = 290 + int(math.sin(math.radians(a + 20)) * 24)
        p.line(688, 290, ex, ey, (90, 150, 190), 9)
    p.circle(688, 290, 36, (70, 70, 80), ring=3)
    p.circle(688, 290, 22, (70, 70, 80), ring=2)
    p.circle(688, 290, 6, (70, 70, 80))


def bg_kusina(p):
    p.rect(0, 0, W, H, (242, 238, 222))
    for x in range(0, W, 40):
        p.line(x, 0, x, 382, (205, 205, 190))
    for y in range(0, 382, 40):
        p.line(0, y, W, y, (205, 205, 190))
    p.rect(0, 240, W, 40, (80, 140, 190))
    for x in range(0, W, 40):
        p.rect(x + 12, 252, 16, 16, (110, 170, 215))
    for r in range(0, (H - 382) // 40 + 1):
        for c in range(0, W // 40 + 1):
            col = (214, 190, 150) if (r + c) % 2 == 0 else (180, 150, 110)
            p.rect(c * 40, 382 + r * 40, 40, 40, col)
    p.rect(0, 378, W, 6, (90, 90, 90))
    # hanging pans & ladle
    for x, r in ((300, 30), (380, 24), (560, 28)):
        p.circle(x, 70, r, (50, 50, 55))
        p.circle(x, 70, r - 6, (90, 90, 95))
        p.line(x, 70 - r, x, 36 - r // 2, (50, 50, 55), 5)
    p.line(640, 30, 640, 110, (120, 80, 40), 5)
    p.circle(640, 114, 10, (120, 80, 40))
    # shelf with plates
    p.rect(24, 130, 190, 10, (130, 84, 48))
    for x in range(40, 200, 22):
        p.rect(x, 100, 12, 30, (245, 245, 245))
        p.rect(x, 100, 12, 6, (80, 140, 190))
    # stove, kaldero, steam
    p.rect(26, 290, 196, 92, (150, 150, 158))
    p.rect(26, 284, 196, 10, (60, 60, 66))
    p.circle(76, 280, 14, (30, 30, 34))
    p.circle(170, 280, 14, (30, 30, 34))
    p.rect(50, 226, 52, 54, (40, 40, 44))
    p.rect(42, 226, 68, 8, (40, 40, 44))
    p.rect(60, 300, 20, 20, (220, 220, 225))
    for sx in (66, 80, 94):
        p.arc(sx - 6, 190, 14, 30, (230, 230, 235), 17, 160, 3)
    # refrigerator
    p.rect(796, 130, 128, 252, (236, 236, 244))
    p.rect(796, 130, 128, 252, (170, 170, 184), ring=4)
    p.line(796, 232, 924, 232, (170, 170, 184), 4)
    p.rect(906, 160, 6, 50, (120, 120, 134))
    p.rect(906, 250, 6, 70, (120, 120, 134))
    for (x, y, c) in ((812, 150, (230, 80, 80)), (840, 178, (240, 200, 60)), (816, 270, (90, 170, 220))):
        p.rect(x, y, 18, 18, c)


def bg_tindahan(p):
    p.rect(0, 0, W, H, (232, 150, 70))
    for y in range(0, 340, 60):
        p.line(0, y, W, y, (214, 130, 56), 3)
    p.rect(0, 340, W, H - 340, (156, 150, 142))
    p.rect(0, 336, W, 8, (120, 116, 110))
    for x in range(0, W, 120):
        p.line(x, 344, x - 30, H, (130, 126, 120), 2)
    # sign
    p.rect(320, 28, 320, 64, (40, 100, 170))
    p.rect(320, 28, 320, 64, (255, 230, 90), ring=4)
    p.text(480, 60, "SARI-SARI STORE", 44, (255, 240, 120), outline=(20, 40, 90))
    # store window with shelves (left)
    p.rect(24, 130, 204, 190, (70, 40, 24))
    p.rect(34, 140, 184, 170, (230, 220, 190))
    for sy in (196, 250):
        p.rect(34, sy, 184, 6, (130, 84, 48))
    cols = [(220, 60, 60), (240, 200, 60), (70, 140, 210), (90, 180, 90), (240, 130, 50)]
    for row, sy in enumerate((166, 220, 274)):
        for i in range(8):
            p.rect(42 + i * 22, sy, 16, 30, cols[(i + row) % 5])
    for x in range(34, 220, 18):
        p.line(x, 140, x, 310, (40, 40, 40), 2)
    p.rect(14, 316, 224, 34, (130, 84, 48))
    # drinks fridge (right)
    p.rect(780, 150, 148, 190, (200, 40, 40))
    p.rect(794, 164, 120, 150, (200, 230, 240))
    for i in range(4):
        p.rect(804 + i * 28, 190, 18, 50, (230, 70, 70) if i % 2 == 0 else (240, 240, 240))
        p.rect(804 + i * 28, 256, 18, 44, (80, 170, 90))
    p.rect(794, 150, 120, 12, (255, 255, 255))
    # potted plants
    for x in (700, 250):
        p.rect(x, 300, 34, 34, (180, 90, 50))
        p.circle(x + 17, 290, 22, (60, 150, 70))
        p.circle(x + 8, 284, 5, (250, 250, 250))


BGS = [("SALA", bg_sala, 55), ("KUSINA", bg_kusina, 45), ("TINDAHAN", bg_tindahan, 40)]
THUMB_COLORS = [((228, 198, 142), (168, 114, 68)), ((242, 238, 222), (214, 190, 150)),
                ((232, 150, 70), (156, 150, 142))]


def combine_shade(a, b):
    return 255 * (1 - (1 - a / 255) * (1 - b / 255))


# ----------------------------------------------------------------------------
# AUDIO / VOICE  (beeps via winsound on Windows, otherwise the Tk bell)
# ----------------------------------------------------------------------------
class Audio:
    SFX = {
        "paddle": [(560, 60)], "wall": [(330, 40)], "swoosh": [],
        "nanay": [(300, 100), (220, 100), (160, 200)],
        "anak": [(520, 80), (660, 80), (880, 140)],
        "start": [(523, 90), (659, 90), (784, 90), (1046, 200)],
        "beep": [(440, 60)],
        "defeat": [(392, 300), (370, 300), (349, 300), (330, 600)],
    }

    def __init__(self, root):
        self.root = root
        self.muted = False
        self.busy = False

    def play(self, name):
        if self.muted:
            return
        seq = self.SFX.get(name, [])
        if not seq:
            return
        if winsound is None:
            if name in ("nanay", "anak", "defeat", "start"):
                self.root.bell()
            return
        if self.busy:
            return
        self.busy = True
        threading.Thread(target=self._run, args=(seq,), daemon=True).start()

    def _run(self, seq):
        try:
            for f, ms in seq:
                winsound.Beep(f, ms)
        except Exception:
            pass
        finally:
            self.busy = False

    def toggle(self):
        self.muted = not self.muted


class Voice:
    """Speaks dialogue: assets/voice/<line>.wav (Windows) or pyttsx3 if installed."""

    def __init__(self, audio):
        self.audio = audio
        self.busy = False
        try:
            import pyttsx3  # noqa: F401
            self.tts = True
        except Exception:
            self.tts = False

    def speak(self, text, who):
        if self.audio.muted:
            return
        path = os.path.join(ASSETS, "voice", slug(text) + ".wav")
        if winsound and os.path.exists(path):
            try:
                winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
                return
            except Exception:
                pass
        if self.tts and not self.busy:
            self.busy = True
            threading.Thread(target=self._say, args=(text, who), daemon=True).start()

    def _say(self, text, who):
        try:
            import pyttsx3
            eng = pyttsx3.init()
            for v in eng.getProperty("voices"):
                name = (v.name + " " + str(v.id)).lower()
                if "fil" in name or "tagalog" in name or "rosa" in name:
                    eng.setProperty("voice", v.id)
                    break
            eng.setProperty("rate", 150 if who == "nanay" else 190)
            eng.say(text.title())
            eng.runAndWait()
        except Exception:
            pass
        finally:
            self.busy = False


# ----------------------------------------------------------------------------
# GAME OBJECTS
# ----------------------------------------------------------------------------
class Paddle:
    def __init__(self, x, sole, strap=(255, 255, 255)):
        self.x, self.y = x, (FT + FB) / 2
        self.sole, self.strap = sole, strap
        self.swing = 0.0
        self.facing = 1

    @property
    def left(self): return self.x
    @property
    def right(self): return self.x + PW
    @property
    def top(self): return self.y - PH / 2
    @property
    def bottom(self): return self.y + PH / 2

    def move(self, direction, dt, speed=PADDLE_SPEED):
        self.y += direction * speed * dt
        self.y = max(FT + 6 + PH / 2, min(FB - 6 - PH / 2, self.y))

    def draw(self, p):
        ang = self.facing * 25 * (self.swing / 0.15) if self.swing > 0 else 0
        p.tsinelas(self.x + PW / 2, self.y, PW, PH, ang, self.sole, self.strap)


class Ball:
    """The 'ball' is a flying tsinelas that spins through the air."""

    def __init__(self):
        self.angle = 0.0
        self.reset(1)

    def reset(self, direction):
        self.x, self.y = W / 2, (FT + FB) / 2
        self.speed = BALL_START
        ang = math.radians(random.uniform(-25, 25))
        self.vx = direction * self.speed * math.cos(ang)
        self.vy = self.speed * math.sin(ang)

    def update(self, dt, left, right):
        events = []
        self.angle = (self.angle + 600 * dt * (1 if self.vx > 0 else -1)) % 360
        for _ in range(2):
            self.x += self.vx * dt / 2
            self.y += self.vy * dt / 2
            if self.y < FT + BALL_R:
                self.y, self.vy = FT + BALL_R, abs(self.vy)
                events.append("wall")
            elif self.y > FB - BALL_R:
                self.y, self.vy = FB - BALL_R, -abs(self.vy)
                events.append("wall")
            if self.vx < 0 and self._hit(left):
                self._bounce(left, 1)
                events.append("hit_nanay")
            elif self.vx > 0 and self._hit(right):
                self._bounce(right, -1)
                events.append("hit_anak")
        if self.x < -BALL_R:
            events.append("point_anak")
        elif self.x > W + BALL_R:
            events.append("point_nanay")
        return events

    def _hit(self, p):
        cx = max(p.left, min(self.x, p.right))
        cy = max(p.top, min(self.y, p.bottom))
        inside = (self.x - cx) ** 2 + (self.y - cy) ** 2 <= BALL_R ** 2
        return inside and p.left - 4 < self.x < p.right + 4

    def _bounce(self, p, direction):
        off = max(-1, min(1, (self.y - p.y) / (PH / 2)))
        ang = off * math.radians(58)
        self.speed = min(self.speed * BALL_GAIN, BALL_MAX)
        self.vx = direction * self.speed * math.cos(ang)
        self.vy = self.speed * math.sin(ang)
        self.x = p.right + BALL_R if direction == 1 else p.left - BALL_R
        p.swing = 0.15

    def draw(self, p):
        p.tsinelas(self.x, self.y, BALL_W, BALL_H, self.angle, (255, 214, 60), (120, 60, 20))


class Button:
    def __init__(self, text, center, size, action):
        self.text, self.action = text, action
        w, h = size
        self.x, self.y, self.w, self.h = center[0] - w // 2, center[1] - h // 2, w, h

    def contains(self, pos):
        return self.x <= pos[0] <= self.x + self.w and self.y <= pos[1] <= self.y + self.h

    def draw(self, p, selected):
        p.rect(self.x + 5, self.y + 5, self.w, self.h, (25, 12, 6))
        p.rect(self.x, self.y, self.w, self.h, YELLOW if selected else (110, 56, 28))
        p.rect(self.x, self.y, self.w, self.h, (255, 240, 200) if selected else (40, 20, 10), ring=4)
        cx, cy = self.x + self.w // 2, self.y + self.h // 2
        p.text(cx, cy, self.text, 36, BROWN if selected else CREAM, outline=None)
        if selected:
            p.text(self.x + 18, cy, ">", 36, RED, outline=None)
            p.text(self.x + self.w - 18, cy, "<", 36, RED, outline=None)


# ----------------------------------------------------------------------------
# THE GAME
# ----------------------------------------------------------------------------
class Game:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("HABOL TSINELAS! - Nanay vs. Anak")
        self.root.resizable(False, False)
        self.cv = tk.Canvas(self.root, width=W, height=H, highlightthickness=0, bg="black")
        self.cv.pack()
        self.p = Painter(self.cv, "dyn")

        self.audio = Audio(self.root)
        self.voice = Voice(self.audio)

        self.img_cache = {}
        self.nanay_base = pixmap(NANAY_ROWS, NANAY_PAL)
        self.boy_src = {}
        for v in ("front", "left"):
            path = os.path.join(ASSETS, "characters", f"boy_{v}.png")
            try:
                self.boy_src[v] = tk.PhotoImage(file=path)
            except Exception:
                pass

        self.gender = "girl"
        self.bg_index = 0
        self.bg_key = None
        self.state = "menu"
        self.t = 0.0
        self.sel = 0
        self.mouse = (0, 0)
        self.last_nanay = self.last_anak = None
        self.keys, self.pending = set(), {}

        self.root.bind("<KeyPress>", self.on_key_down)
        self.root.bind("<KeyRelease>", self.on_key_up)
        self.cv.bind("<Motion>", self.on_motion)
        self.cv.bind("<Button-1>", self.on_click)
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self.go_menu()

    # ---- images ------------------------------------------------------------
    def anak_img(self, view, height):
        """Boy/girl sprite scaled (whole-number steps) to roughly `height` pixels."""
        if self.gender == "boy" and view in self.boy_src:
            src = self.boy_src[view]
            f = max(1, round(src.height() / height))
            key = ("boy", view, f)
            if key not in self.img_cache:
                self.img_cache[key] = src.subsample(f) if f > 1 else src
            return self.img_cache[key]
        rows, pal = (GIRL_ROWS, GIRL_PAL) if self.gender == "girl" else (BOY_ROWS, BOY_PAL)
        scale = max(1, round(height / len(rows)))
        key = (self.gender, "pix", scale)
        if key not in self.img_cache:
            self.img_cache[key] = pixmap(rows, pal, scale)
        return self.img_cache[key]

    def draw_anak_sprite(self, view, height, midbottom):
        img = self.anak_img(view, height)
        self.cv.create_image(midbottom[0], midbottom[1], image=img, anchor="s", tags="dyn")

    def draw_nanay(self, cx, bottom, s, angle=-35, holding=True):
        key = ("nanay", s)
        if key not in self.img_cache:
            self.img_cache[key] = self.nanay_base.zoom(s)
        img = self.img_cache[key]
        w, h = img.width(), img.height()
        x0, y0 = cx - w // 2, bottom - h
        self.cv.create_image(x0, y0, image=img, anchor="nw", tags="dyn")
        if holding:
            p = self.p
            hand = (x0 + 17 * s, y0 + 11 * s)
            tip = (x0 + 17 * s + angle_dx(angle, s), y0 + 4 * s)
            p.line(x0 + 15 * s, y0 + 12 * s, hand[0], hand[1], NANAY_PAL["S"], int(2.2 * s))
            p.tsinelas(tip[0], tip[1], 3.5 * s, 15 * s, angle, (214, 48, 48), (255, 255, 255))
            p.circle(hand[0], hand[1], int(1.5 * s), NANAY_PAL["S"])

    # ---- background --------------------------------------------------------
    def set_bg(self, index, extra=0):
        key = (index, extra)
        if key == self.bg_key:
            return
        self.bg_key = key
        self.cv.delete("bg")
        _, fn, base = BGS[index]
        fn(Painter(self.cv, "bg", combine_shade(base, extra)))
        self.cv.tag_lower("bg")

    def veil(self, color, stipple="gray50"):
        self.cv.create_rectangle(0, 0, W, H, fill=color, outline="", stipple=stipple, tags="dyn")

    # ---- state changes -----------------------------------------------------
    def go_menu(self):
        self.state, self.sel = "menu", 0
        self.buttons = [
            Button("PLAY GAME", (480, 350), (300, 52), self.go_select),
            Button("EXIT", (480, 430), (300, 52), self.quit),
        ]

    def go_select(self):
        self.state = "select"
        self.buttons = [
            Button("START!", (700, 548), (240, 52), self.start_match),
            Button("BACK", (260, 548), (240, 52), self.go_menu),
        ]
        self.card_rects = {"boy": (50, 110, 200, 260), "girl": (270, 110, 200, 260)}
        self.thumb_rects = [(560, 110 + i * 136, 190, 118) for i in range(3)]

    def start_match(self):
        self.score = {"nanay": 0, "anak": 0}
        self.nanay_p = Paddle(130, (214, 48, 48))
        self.anak_p = Paddle(W - 130 - PW, (50, 110, 220))
        self.anak_p.facing = -1
        self.ball = Ball()
        self.ball.reset(random.choice((-1, 1)))
        self.ai_error = 0
        self.countdown, self.go_flash = 3.0, 0.0
        self.last_count = 4
        self.bubble = None
        self.winner, self.end_timer = None, 0
        self.paused = False
        self.state = "play"
        self.audio.play("start")

    def go_defeat(self, winner):
        self.state, self.winner = "defeat", winner
        self.def_t = 0.0
        self.extra = random.choice(NANAY_WIN_EXTRA)
        self.audio.play("defeat")
        self.voice.speak(ANAK_WIN_LINE if winner == "anak" else "KAKASELPON MO 'YAN!",
                         "anak" if winner == "anak" else "nanay")
        self.sel = 0
        self.buttons = [
            Button("PLAY AGAIN", (300, 556), (260, 46), self.start_match),
            Button("MAIN MENU", (660, 556), (260, 46), self.go_menu),
        ]

    def quit(self):
        self.root.destroy()
        sys.exit()

    # ---- input -------------------------------------------------------------
    def on_key_down(self, e):
        k = e.keysym.lower()
        if k in self.pending:                    # cancels the fake release from key auto-repeat
            self.root.after_cancel(self.pending.pop(k))
        if k in self.keys:
            return
        self.keys.add(k)
        self.key_pressed(k)

    def on_key_up(self, e):
        k = e.keysym.lower()
        self.pending[k] = self.root.after(30, lambda k=k: self._release(k))

    def _release(self, k):
        self.pending.pop(k, None)
        self.keys.discard(k)

    def key_pressed(self, k):
        if k == "m":
            self.audio.toggle()
        if self.state == "play":
            if k == "escape":
                self.go_menu()
            elif k == "p":
                self.paused = not self.paused
        elif self.state == "select":
            if k in ("left", "right"):
                self.gender = "girl" if self.gender == "boy" else "boy"
                self.audio.play("beep")
            elif k == "up":
                self.bg_index = (self.bg_index - 1) % 3
                self.audio.play("beep")
            elif k == "down":
                self.bg_index = (self.bg_index + 1) % 3
                self.audio.play("beep")
            elif k in ("return", "space", "kp_enter"):
                self.start_match()
            elif k == "escape":
                self.go_menu()
        else:
            if k in ("up", "left"):
                self.sel = (self.sel - 1) % len(self.buttons)
                self.audio.play("beep")
            elif k in ("down", "right"):
                self.sel = (self.sel + 1) % len(self.buttons)
                self.audio.play("beep")
            elif k in ("return", "space", "kp_enter"):
                self.buttons[self.sel].action()
            elif self.state == "defeat":
                if k == "r":
                    self.start_match()
                elif k == "escape":
                    self.go_menu()

    def on_motion(self, e):
        self.mouse = (e.x, e.y)
        if self.state in ("menu", "defeat"):
            for i, b in enumerate(self.buttons):
                if b.contains(self.mouse):
                    self.sel = i

    def on_click(self, e):
        pos = (e.x, e.y)
        if pos[0] >= W - 150 and pos[1] >= H - 30:
            self.audio.toggle()
            return
        if self.state == "play":
            return
        if self.state == "select":
            for g, (x, y, w, h) in self.card_rects.items():
                if x <= pos[0] <= x + w and y <= pos[1] <= y + h:
                    self.gender = g
                    self.audio.play("beep")
            for i, (x, y, w, h) in enumerate(self.thumb_rects):
                if x <= pos[0] <= x + w and y <= pos[1] <= y + h:
                    self.bg_index = i
                    self.audio.play("beep")
        for b in self.buttons:
            if b.contains(pos):
                b.action()
                return

    # ---- update ------------------------------------------------------------
    def update(self, dt):
        self.t += dt
        if self.state == "play":
            self.update_play(dt)
        elif self.state == "defeat":
            self.def_t += dt

    def ai_direction(self):
        b, p = self.ball, self.nanay_p
        if b.vx < 0 and b.x < 650:
            target = b.y + self.ai_error
        else:
            target = (FT + FB) / 2
        diff = target - p.y
        if abs(diff) < 14:
            return 0
        return 1 if diff > 0 else -1

    def update_play(self, dt):
        if self.paused:
            return
        up = "up" in self.keys or "w" in self.keys
        down = "down" in self.keys or "s" in self.keys
        self.anak_p.move(int(down) - int(up), dt)
        self.nanay_p.move(self.ai_direction(), dt, AI_SPEED)
        for p in (self.nanay_p, self.anak_p):
            p.swing = max(0, p.swing - dt)
        if self.bubble:
            who, text, left = self.bubble
            self.bubble = (who, text, left - dt) if left - dt > 0 else None
        self.go_flash = max(0, self.go_flash - dt)

        if self.winner:
            self.end_timer -= dt
            if self.end_timer <= 0:
                self.go_defeat(self.winner)
            return
        if self.countdown > 0:
            self.countdown -= dt
            c = math.ceil(self.countdown)
            if c != self.last_count and c > 0:
                self.audio.play("beep")
            self.last_count = c
            if self.countdown <= 0:
                self.go_flash = 0.6
                self.audio.play("swoosh")
            return
        for ev in self.ball.update(dt, self.nanay_p, self.anak_p):
            if ev == "wall":
                self.audio.play("wall")
            elif ev in ("hit_nanay", "hit_anak"):
                self.audio.play("paddle")
                if ev == "hit_anak":
                    self.ai_error = random.uniform(-AI_ERROR, AI_ERROR)
            elif ev.startswith("point"):
                self.point(ev.split("_")[1])
                break

    def point(self, who):
        self.score[who] += 1
        self.audio.play(who)
        if who == "nanay":
            line = pick_line(NANAY_LINES, self.last_nanay)
            self.last_nanay = line
            self.bubble = ("nanay", line, 2.6)
            self.voice.speak(line, "nanay")
        elif random.random() < 0.75:
            line = pick_line(ANAK_LINES, self.last_anak)
            self.last_anak = line
            self.bubble = ("anak", line, 2.6)
            self.voice.speak(line, "anak")
        if self.score[who] >= WIN_SCORE:
            self.winner, self.end_timer = who, 1.8
        else:
            self.ball.reset(random.choice((-1, 1)))
            self.countdown, self.last_count = 3.0, 4

    # ---- drawing -----------------------------------------------------------
    def draw(self):
        self.cv.delete("dyn")
        getattr(self, "draw_" + self.state)()
        label = "[M] SOUND: " + ("OFF" if self.audio.muted else "ON")
        self.p.text(W - 8, H - 8, label, 22, CREAM, anchor="bottomright")

    def draw_sweat(self, x, y):
        for i in range(3):
            k = (self.t * 1.2 + i / 3) % 1
            px, py = x + (i - 1) * 34, y + k * 40
            self.p.poly([(px, py - 9), (px - 6, py + 2), (px + 6, py + 2)], (120, 200, 255))
            self.p.circle(px, py + 3, 6, (120, 200, 255))

    def draw_menu(self):
        p = self.p
        self.set_bg(0, 90)
        bob = int(math.sin(self.t * 3) * 6)
        p.text(484, 104 + bob, "HABOL TSINELAS!", 118, (0, 0, 0), outline=None)
        p.text(480, 100 + bob, "HABOL TSINELAS!", 118, YELLOW, outline=(150, 30, 20))
        p.text(480, 175, "NANAY  VS.  ANAK", 56, PINK)
        self.draw_nanay(150, 500, 8, angle=-35 + math.sin(self.t * 4) * 12)
        jitter = int(math.sin(self.t * 25) * 2)
        self.draw_anak_sprite("front", 300, (810 + jitter, 520))
        self.draw_sweat(810, 215)
        for i, b in enumerate(self.buttons):
            b.draw(p, i == self.sel)
        p.text(480, 540, "UP/DOWN + ENTER, or use the mouse", 24, CREAM)

    def draw_select(self):
        p = self.p
        self.set_bg(self.bg_index, 100)
        p.text(480, 52, "PILIIN ANG ANAK!", 60, YELLOW)
        for g, (x, y, w, h) in self.card_rects.items():
            on = g == self.gender
            p.rect(x, y, w, h, (40, 20, 12))
            p.rect(x, y, w, h, YELLOW if on else (120, 80, 50), ring=6 if on else 3)
            bob = int(math.sin(self.t * 6) * 5) if on else 0
            saved, self.gender = self.gender, g
            self.draw_anak_sprite("front", 190, (x + w // 2, y + h - 42 - bob))
            self.gender = saved
            p.text(x + w // 2, y + h - 20, "LALAKI (BOY)" if g == "boy" else "BABAE (GIRL)", 30,
                   YELLOW if on else CREAM, outline=None)
        p.text(655, 96, "BACKGROUND", 30, YELLOW)
        for i, (x, y, w, h) in enumerate(self.thumb_rects):
            wall, floor = THUMB_COLORS[i]
            p.rect(x, y, w, h, wall)
            p.rect(x, y + int(h * 0.65), w, h - int(h * 0.65), floor)
            on = i == self.bg_index
            p.rect(x, y, w, h, YELLOW if on else (60, 40, 30), ring=5 if on else 2)
            p.text(x + w + 14, y + h // 2, BGS[i][0], 28, YELLOW if on else CREAM, anchor="midleft")
        for b in self.buttons:
            b.draw(p, b.contains(self.mouse))

    def draw_court(self):
        p = self.p
        self.set_bg(self.bg_index, 0)
        for y in range(FT + 6, FB, 28):
            p.rect(W // 2 - 3, y, 6, 14, (255, 255, 255))
        p.rect(0, FT - 4, W, 4, (255, 240, 200))
        p.rect(0, FB, W, 4, (255, 240, 200))

    def draw_play(self):
        p = self.p
        self.draw_court()
        n, a = self.nanay_p, self.anak_p
        ny = max(FT + 70, min(FB - 4, n.y + 55))
        self.draw_nanay(62, ny, 4, angle=-35 + (60 if n.swing > 0 else 0))
        ay = max(FT + 120, min(FB - 4, a.y + 62))
        self.draw_anak_sprite("left", 124, (W - 62, ay))
        n.draw(p)
        a.draw(p)
        if not self.winner:
            self.ball.draw(p)
        # scoreboard
        p.rect(0, 0, W, FT - 4, (30, 14, 8))
        p.text(150, 22, "NANAY", 34, PINK)
        p.text(810, 22, "PLAYER 1", 34, BLUE)
        p.text(350, 38, str(self.score["nanay"]), 60, YELLOW)
        p.text(480, 30, "-", 48, CREAM)
        p.text(610, 38, str(self.score["anak"]), 60, YELLOW)
        p.text(480, 60, f"FIRST TO {WIN_SCORE}", 22, CREAM, outline=None)
        if self.bubble:
            self.draw_bubble(*self.bubble)
        if self.countdown > 0 and not self.winner:
            pulse = int(10 * math.sin((self.countdown % 1) * math.pi))
            p.text(W // 2, H // 2 - 30, str(math.ceil(self.countdown)), 200 + pulse, YELLOW,
                   outline=(150, 30, 20))
        elif self.go_flash > 0:
            p.text(W // 2, H // 2 - 30, "HABOL!", 140, RED, outline=CREAM)
        if self.paused:
            self.veil("black")
            p.text(W // 2, H // 2 - 20, "PAUSED", 120, YELLOW)
            p.text(W // 2, H // 2 + 50, "P = continue     ESC = menu", 32, CREAM)

    def draw_bubble(self, who, text, left):
        p = self.p
        lines = wrap_text(text, 30, 280)
        w = max(get_font(30).measure(l) for l in lines) + 28
        h = len(lines) * 26 + 38
        if who == "nanay":
            x, y = 14, FT + 8
            fill, ink, name, tx = (255, 225, 235), (170, 20, 50), "NANAY:", 60
        else:
            x, y = W - 14 - w, FT + 8
            fill, ink, name, tx = (220, 235, 255), (20, 60, 160), "ANAK:", W - 60
        bottom = y + h
        p.rect(x + 4, y + 4, w, h, (30, 20, 20))
        p.rect(x, y, w, h, fill)
        p.rect(x, y, w, h, (30, 20, 20), ring=3)
        p.poly([(tx - 12, bottom - 1), (tx + 12, bottom - 1), (tx, bottom + 16)], fill)
        p.line(tx - 12, bottom - 2, tx, bottom + 16, (30, 20, 20), 3)
        p.line(tx, bottom + 16, tx + 12, bottom - 2, (30, 20, 20), 3)
        p.text(x + 12, y + 6, name, 22, ink, anchor="topleft", outline=None)
        for i, l in enumerate(lines):
            p.text(x + 14, y + 26 + i * 26, l, 30, ink, anchor="topleft", outline=None)

    def draw_defeat(self):
        p = self.p
        t = self.def_t
        self.set_bg(self.bg_index, 0)
        self.veil("#5a0000")
        for i in range(-2, 12):                                   # dramatic rays
            x = i * 110 + (t * 40) % 110
            p.poly([(x, 0), (x + 40, 0), (x + 40 - 220, H), (x - 220, H)], (130, 20, 20))
        shake = int(math.sin(t * 40) * 4) if t < 1.2 else 0
        size = min(190, int(40 + t * 400))
        p.text(484 + shake, 108, "DEFEAT!", size, (0, 0, 0), outline=None)
        p.text(480 + shake, 104, "DEFEAT!", size, RED, outline=CREAM)
        if t > 0.5:
            if self.winner == "anak":
                p.text(480, 196, "PLAYER 1 WINS!", 68, BLUE, outline=CREAM)
                p.text(480, 252, ANAK_WIN_LINE, 46, YELLOW)
            else:
                p.text(480, 196, "NANAY WINS!", 68, PINK, outline=CREAM)
                p.text(480, 252, "KAKASELPON MO 'YAN!", 46, YELLOW)
                if self.extra != "KAKASELPON MO 'YAN!":
                    p.text(480, 292, self.extra, 34, CREAM)
            self.draw_pose(t)
        for i, b in enumerate(self.buttons):
            b.draw(p, i == self.sel)

    def draw_pose(self, t):
        p = self.p
        hop = abs(math.sin(t * 5)) * 26
        if self.winner == "anak":
            self.draw_anak_sprite("front", 210, (480, 520 - hop))
            for i in range(14):                                   # confetti
                x = (i * 137 + t * 60) % 900 + 30
                y = (i * 71 + t * 140) % 420 + 80
                p.rect(x, y, 9, 9, [YELLOW, PINK, BLUE, (120, 230, 140)][i % 4])
            self.draw_nanay(800, 530, 6, angle=-40 + math.sin(t * 6) * 10)
            p.text(800, 330 + math.sin(t * 4) * 5, "...", 44, CREAM)
        else:
            self.draw_nanay(480, 536 - hop * 0.5, 8, angle=-30 + math.sin(t * 8) * 18)
            self.draw_anak_sprite("front", 130, (190, 520))
            p.text(190, 372, "OPO, NANAY...", 30, CREAM)
            for i in range(4):                                    # dirty dishes to wash
                ox, oy = 730 + (i % 2) * 40, 470 - (i // 2) * 12 + 20 * (i % 2)
                p.oval(ox, oy, 70, 22, (240, 240, 240))
                p.oval(ox + 10, oy + 4, 50, 12, (180, 180, 190))

    # ---- main loop ---------------------------------------------------------
    def tick(self):
        now = time.perf_counter()
        dt = min(now - self.last, 0.05)
        self.last = now
        self.update(dt)
        self.draw()
        self.root.after(max(1, int(1000 / FPS)), self.tick)

    def run(self):
        self.last = time.perf_counter()
        self.tick()
        self.root.mainloop()


if __name__ == "__main__":
    Game().run()