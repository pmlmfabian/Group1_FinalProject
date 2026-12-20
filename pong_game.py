import array
import math
import os
import random
import re
import sys
import threading

import pygame

# ----------------------------------------------------------------------------
# SETTINGS
# ----------------------------------------------------------------------------
BASE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(BASE, "assets")

W, H = 960, 600
FPS = 60
WIN_SCORE = 7              # first to 7 wins
FT, FB = 70, H - 16        # field top / bottom (ball bounces here)
PW, PH = 28, 120           # paddle (tsinelas) size
BALL_W, BALL_H = 20, 46    # the flying tsinelas (the "ball") size
PADDLE_SPEED = 520
AI_SPEED = 400             # how fast Nanay moves (she is the computer)
AI_ERROR = 55              # how much Nanay can "miss-aim" (pixels)
BALL_R = 13                # hit radius of the flying tsinelas
BALL_START = 400
BALL_MAX = 980
BALL_GAIN = 1.06           # gets 6% faster at every paddle hit

CREAM = (255, 240, 200)
YELLOW = (255, 214, 60)
ORANGE = (230, 120, 40)
BROWN = (60, 30, 14)
RED = (220, 50, 50)
PINK = (255, 130, 160)
BLUE = (80, 150, 255)
WHITE = (255, 255, 255)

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
_fonts = {}


def font(size):
    if size not in _fonts:
        _fonts[size] = pygame.font.Font(None, size)
    return _fonts[size]


def draw_text(surf, text, size, color, pos, anchor="center", outline=BROWN):
    """Draw chunky arcade text with an outline."""
    f = font(size)
    img = f.render(text, False, color)
    rect = img.get_rect(**{anchor: pos})
    if outline:
        o = f.render(text, False, outline)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (2, 2), (-2, 2), (2, -2), (-2, -2)):
            surf.blit(o, rect.move(dx, dy))
    surf.blit(img, rect)
    return rect


def wrap_text(text, size, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if font(size).size(test)[0] <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def pick_line(lines, last):
    """Random line, never the same one twice in a row."""
    choices = [l for l in lines if l != last] or lines
    return random.choice(choices)


def slug(text):
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def pixmap(rows, palette, scale):
    """Turn a list of text rows into a pixel-art surface ('.' = transparent)."""
    width = max(len(r) for r in rows)
    surf = pygame.Surface((width, len(rows)), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        row = row.center(width, ".")
        for x, ch in enumerate(row):
            if ch in palette:
                surf.set_at((x, y), palette[ch])
    return pygame.transform.scale(surf, (width * scale, len(rows) * scale))


# ----------------------------------------------------------------------------
# PIXEL ART: TSINELAS, NANAY, ANAK
# ----------------------------------------------------------------------------
def make_tsinelas(sole, strap, size=(PW, PH)):
    """A rubber flip-flop (Islander style), drawn on a 14x60 grid then enlarged."""
    s = pygame.Surface((14, 60), pygame.SRCALPHA)
    dark = tuple(max(0, c - 90) for c in sole)
    light = tuple(min(255, c + 50) for c in sole)
    for y in range(60):
        base = 6.6 - 1.6 * (y / 59)
        if y < 7:
            hw = base * math.sqrt(max(0.05, 1 - ((7 - y) / 7) ** 2))
        elif y > 52:
            hw = base * math.sqrt(max(0.05, 1 - ((y - 52) / 7) ** 2))
        else:
            hw = base
        x0, x1 = int(round(7 - hw)), int(round(7 + hw))
        pygame.draw.line(s, sole, (x0, y), (x1 - 1, y))
        s.set_at((x0, y), dark)
        s.set_at((x1 - 1, y), dark)
        if y in (0, 59) or y in (1, 58):
            pygame.draw.line(s, dark, (x0, y), (x1 - 1, y))
    pygame.draw.line(s, light, (4, 14), (4, 46))            # shiny rubber edge
    pygame.draw.line(s, strap, (7, 12), (2, 25), 2)         # left strap
    pygame.draw.line(s, strap, (7, 12), (11, 25), 2)        # right strap
    pygame.draw.rect(s, dark, (6, 9, 3, 4))                 # toe post
    return pygame.transform.scale(s, size)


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
NANAY_BASE = None  # built after pygame.init


def draw_nanay(surf, cx, bottom, s, tsinelas, angle=-35, holding=True):
    """Draw Nanay (daster + bun) with s pixels per art-pixel. Returns her rect."""
    w, h = NANAY_BASE.get_size()
    img = pygame.transform.scale(NANAY_BASE, (w * s, h * s))
    rect = img.get_rect(midbottom=(cx, bottom))
    surf.blit(img, rect)
    if holding:
        hand = (rect.x + 17 * s, rect.y + 11 * s)
        tip = (rect.x + 17 * s + angle_dx(angle, s), rect.y + 4 * s)
        pygame.draw.line(surf, NANAY_PAL["S"], (rect.x + 15 * s, rect.y + 12 * s), hand, int(2.2 * s))
        t = pygame.transform.rotozoom(tsinelas, angle, 0.5 * s / 4)
        surf.blit(t, t.get_rect(center=tip))
        pygame.draw.circle(surf, NANAY_PAL["S"], hand, int(1.5 * s))
    return rect


def angle_dx(angle, s):
    return int(-math.sin(math.radians(angle)) * 6 * s)


def make_girl():
    """Girl with long black hair and a typical girl's dress (always drawn by code)."""
    rows = [
        "..HHHH..",
        ".HHHHHH.",
        "HHHHHHHH",
        "HHSSSSHH",
        "HSKSSKSH",
        "HSSSSSSH",
        "HHSSSSHH",
        "HHDDDDHH",
        "HHDDDDHH",
        "HDDDDDDH",
        "HDDDDDDH",
        ".DDDDDD.",
        "DDDDDDDD",
        "DDDDDDDD",
        ".SS..SS.",
        ".SS..SS.",
        ".RR..RR.",
    ]
    pal = {
        "H": (20, 16, 22),        # black hair
        "S": (240, 190, 140),     # skin
        "K": (30, 20, 20),        # eyes
        "D": (240, 120, 165),     # pink dress
        "R": (200, 50, 90),       # shoes
    }
    return pixmap(rows, pal, 16)


def fallback_boy():
    """Simple stand-in if the boy sprite PNGs are missing."""
    rows = ["HHHH", "HHHHHH", "SSSSSS", "SKSSKS", "SSSSSS", "SSSS", "TTTTTT", "TTTTTT", "TTTTTT", "PPPPPP", "PP.PP"]
    pal = {"H": (70, 40, 30), "S": (240, 190, 140), "K": (30, 20, 20), "T": (170, 30, 40), "P": (40, 40, 120)}
    return pixmap(rows, pal, 20)


def load_anak():
    sprites = {}
    girl = make_girl()
    for v in ("front", "left", "right", "back"):
        sprites[("girl", v)] = girl
    for v in ("front", "left", "right", "back"):
        path = os.path.join(ASSETS, "characters", f"boy_{v}.png")
        try:
            sprites[("boy", v)] = pygame.image.load(path).convert_alpha()
        except (pygame.error, FileNotFoundError):
            sprites[("boy", v)] = fallback_boy()
    return sprites


def fit_height(img, h):
    w = int(img.get_width() * h / img.get_height())
    return pygame.transform.smoothscale(img, (w, h))


# ----------------------------------------------------------------------------
# BACKGROUNDS (all drawn with shapes)
# ----------------------------------------------------------------------------
def darken(s, amount=55):
    shade = pygame.Surface((W, H), pygame.SRCALPHA)
    shade.fill((0, 0, 0, amount))
    s.blit(shade, (0, 0))
    return s


def bg_sala():
    s = pygame.Surface((W, H))
    s.fill((228, 198, 142))
    for x in range(0, W, 48):
        pygame.draw.rect(s, (219, 187, 129), (x, 0, 24, 340))
    pygame.draw.rect(s, (122, 80, 50), (0, 340, W, 42))
    pygame.draw.rect(s, (88, 55, 34), (0, 376, W, 6))
    pygame.draw.rect(s, (168, 114, 68), (0, 382, W, H - 382))
    for i, y in enumerate(range(382, H, 36)):
        pygame.draw.line(s, (126, 84, 50), (0, y), (W, y), 2)
        for x in range((i % 2) * 60 - 60, W, 120):
            pygame.draw.line(s, (126, 84, 50), (x, y), (x, y + 36), 2)
    # wall clock
    pygame.draw.circle(s, (90, 55, 30), (480, 62), 34)
    pygame.draw.circle(s, (250, 245, 230), (480, 62), 29)
    pygame.draw.line(s, (30, 30, 30), (480, 62), (480, 41), 3)
    pygame.draw.line(s, (30, 30, 30), (480, 62), (494, 68), 3)
    # family pictures
    for (x, y, w, h, c) in [(250, 36, 70, 56, (110, 160, 200)), (332, 50, 52, 70, (200, 150, 120)),
                            (560, 44, 60, 60, (140, 190, 130)), (632, 34, 74, 54, (210, 170, 200))]:
        pygame.draw.rect(s, (96, 58, 30), (x, y, w, h))
        pygame.draw.rect(s, c, (x + 5, y + 5, w - 10, h - 10))
        pygame.draw.circle(s, (240, 200, 160), (x + w // 2 - 8, y + h // 2 - 4), 7)
        pygame.draw.circle(s, (240, 200, 160), (x + w // 2 + 9, y + h // 2 - 2), 6)
    # TV on cabinet (left)
    pygame.draw.rect(s, (112, 70, 40), (26, 300, 196, 82))
    pygame.draw.rect(s, (78, 48, 28), (26, 300, 196, 8))
    pygame.draw.rect(s, (236, 226, 200), (60, 292, 128, 8))          # doily
    pygame.draw.rect(s, (25, 25, 30), (44, 196, 160, 100))
    pygame.draw.rect(s, (74, 112, 150), (52, 204, 144, 80))
    pygame.draw.circle(s, (240, 200, 160), (110, 240), 12)
    pygame.draw.rect(s, (200, 60, 90), (96, 252, 30, 30))
    pygame.draw.line(s, (40, 40, 40), (124, 196), (100, 166), 3)
    pygame.draw.line(s, (40, 40, 40), (124, 196), (150, 166), 3)
    # wooden sala set (right)
    pygame.draw.rect(s, (132, 82, 44), (736, 236, 196, 70))
    pygame.draw.rect(s, (186, 60, 54), (748, 246, 172, 52))
    pygame.draw.rect(s, (132, 82, 44), (730, 296, 208, 22))
    pygame.draw.rect(s, (186, 60, 54), (748, 300, 172, 44))
    pygame.draw.rect(s, (110, 66, 36), (722, 268, 22, 100))
    pygame.draw.rect(s, (110, 66, 36), (926, 268, 22, 100))
    for x in (734, 930):
        pygame.draw.rect(s, (80, 48, 26), (x, 368, 10, 14))
    # electric fan
    pygame.draw.rect(s, (70, 70, 80), (655, 392, 66, 10))
    pygame.draw.rect(s, (110, 110, 120), (684, 320, 8, 74))
    pygame.draw.circle(s, (200, 230, 240), (688, 290), 34)
    for a in (0, 120, 240):
        ex = 688 + int(math.cos(math.radians(a + 20)) * 24)
        ey = 290 + int(math.sin(math.radians(a + 20)) * 24)
        pygame.draw.line(s, (90, 150, 190), (688, 290), (ex, ey), 9)
    pygame.draw.circle(s, (70, 70, 80), (688, 290), 36, 3)
    pygame.draw.circle(s, (70, 70, 80), (688, 290), 22, 2)
    pygame.draw.circle(s, (70, 70, 80), (688, 290), 6)
    return darken(s)


def bg_kusina():
    s = pygame.Surface((W, H))
    s.fill((242, 238, 222))
    for x in range(0, W, 40):
        pygame.draw.line(s, (205, 205, 190), (x, 0), (x, 382))
    for y in range(0, 382, 40):
        pygame.draw.line(s, (205, 205, 190), (0, y), (W, y))
    pygame.draw.rect(s, (80, 140, 190), (0, 240, W, 40))
    for x in range(0, W, 40):
        pygame.draw.rect(s, (110, 170, 215), (x + 12, 252, 16, 16))
    for r in range(0, (H - 382) // 40 + 1):
        for c in range(0, W // 40 + 1):
            col = (214, 190, 150) if (r + c) % 2 == 0 else (180, 150, 110)
            pygame.draw.rect(s, col, (c * 40, 382 + r * 40, 40, 40))
    pygame.draw.rect(s, (90, 90, 90), (0, 378, W, 6))
    # hanging pans & ladle
    for x, r in ((300, 30), (380, 24), (560, 28)):
        pygame.draw.circle(s, (50, 50, 55), (x, 70), r)
        pygame.draw.circle(s, (90, 90, 95), (x, 70), r - 6)
        pygame.draw.line(s, (50, 50, 55), (x, 70 - r), (x, 36 - r // 2), 5)
    pygame.draw.line(s, (120, 80, 40), (640, 30), (640, 110), 5)
    pygame.draw.circle(s, (120, 80, 40), (640, 114), 10)
    # shelf with plates
    pygame.draw.rect(s, (130, 84, 48), (24, 130, 190, 10))
    for x in range(40, 200, 22):
        pygame.draw.rect(s, (245, 245, 245), (x, 100, 12, 30))
        pygame.draw.rect(s, (80, 140, 190), (x, 100, 12, 6))
    # stove, kaldero, steam
    pygame.draw.rect(s, (150, 150, 158), (26, 290, 196, 92))
    pygame.draw.rect(s, (60, 60, 66), (26, 284, 196, 10))
    pygame.draw.circle(s, (30, 30, 34), (76, 280), 14)
    pygame.draw.circle(s, (30, 30, 34), (170, 280), 14)
    pygame.draw.rect(s, (40, 40, 44), (50, 226, 52, 54))
    pygame.draw.rect(s, (40, 40, 44), (42, 226, 68, 8))
    pygame.draw.rect(s, (220, 220, 225), (60, 300, 20, 20))
    for sx in (66, 80, 94):
        pygame.draw.arc(s, (230, 230, 235), (sx - 6, 190, 14, 30), 0.3, 3.0, 3)
    # refrigerator
    pygame.draw.rect(s, (236, 236, 244), (796, 130, 128, 252))
    pygame.draw.rect(s, (170, 170, 184), (796, 130, 128, 252), 4)
    pygame.draw.line(s, (170, 170, 184), (796, 232), (924, 232), 4)
    pygame.draw.rect(s, (120, 120, 134), (906, 160, 6, 50))
    pygame.draw.rect(s, (120, 120, 134), (906, 250, 6, 70))
    for (x, y, c) in ((812, 150, (230, 80, 80)), (840, 178, (240, 200, 60)), (816, 270, (90, 170, 220))):
        pygame.draw.rect(s, c, (x, y, 18, 18))
    return darken(s, 45)


def bg_tindahan():
    s = pygame.Surface((W, H))
    s.fill((232, 150, 70))
    for y in range(0, 340, 60):
        pygame.draw.line(s, (214, 130, 56), (0, y), (W, y), 3)
    pygame.draw.rect(s, (156, 150, 142), (0, 340, W, H - 340))
    pygame.draw.rect(s, (120, 116, 110), (0, 336, W, 8))
    for x in range(0, W, 120):
        pygame.draw.line(s, (130, 126, 120), (x, 344), (x - 30, H), 2)
    # sign
    pygame.draw.rect(s, (40, 100, 170), (320, 28, 320, 64))
    pygame.draw.rect(s, (255, 230, 90), (320, 28, 320, 64), 4)
    draw_text(s, "SARI-SARI STORE", 44, (255, 240, 120), (480, 60), outline=(20, 40, 90))
    # store window with shelves (left)
    pygame.draw.rect(s, (70, 40, 24), (24, 130, 204, 190))
    pygame.draw.rect(s, (230, 220, 190), (34, 140, 184, 170))
    for sy in (196, 250):
        pygame.draw.rect(s, (130, 84, 48), (34, sy, 184, 6))
    cols = [(220, 60, 60), (240, 200, 60), (70, 140, 210), (90, 180, 90), (240, 130, 50)]
    for row, sy in enumerate((166, 220, 274)):
        for i in range(8):
            pygame.draw.rect(s, cols[(i + row) % 5], (42 + i * 22, sy, 16, 30))
    for x in range(34, 220, 18):
        pygame.draw.line(s, (40, 40, 40), (x, 140), (x, 310), 2)
    pygame.draw.rect(s, (130, 84, 48), (14, 316, 224, 34))
    # drinks fridge (right)
    pygame.draw.rect(s, (200, 40, 40), (780, 150, 148, 190))
    pygame.draw.rect(s, (200, 230, 240), (794, 164, 120, 150))
    for i in range(4):
        pygame.draw.rect(s, (230, 70, 70) if i % 2 == 0 else (240, 240, 240), (804 + i * 28, 190, 18, 50))
        pygame.draw.rect(s, (80, 170, 90), (804 + i * 28, 256, 18, 44))
    pygame.draw.rect(s, (255, 255, 255), (794, 150, 120, 12))
    # potted plants
    for x in (700, 250):
        pygame.draw.rect(s, (180, 90, 50), (x, 300, 34, 34))
        pygame.draw.circle(s, (60, 150, 70), (x + 17, 290), 22)
        pygame.draw.circle(s, (250, 250, 250), (x + 8, 284), 5)
    return darken(s, 40)


# ----------------------------------------------------------------------------
# AUDIO (all sounds are generated by code, no files needed)
# ----------------------------------------------------------------------------
RATE = 22050


def make_sound(notes, gain=1.0):
    """notes = list of (freq, seconds, volume, wave). freq 0 = rest."""
    buf = array.array("h")
    prev = 0.0
    for freq, dur, vol, wave in notes:
        n = int(RATE * dur)
        for i in range(n):
            t = i / RATE
            if freq == 0:
                s = 0.0
                env = 0
            elif wave == "square":
                s = 1.0 if (t * freq) % 1 < 0.5 else -1.0
                env = 1.0 - 0.6 * (i / n)
            elif wave == "tri":
                s = 4 * abs((t * freq) % 1 - 0.5) - 1
                env = 1.0 - 0.5 * (i / n)
            else:  # swoosh: smoothed noise
                prev = 0.7 * prev + 0.3 * random.uniform(-1, 1)
                s = prev * 3
                env = math.sin(math.pi * i / n)
            buf.append(int(max(-1, min(1, s * vol * env * gain)) * 32767))
    return pygame.mixer.Sound(buffer=buf.tobytes())


class Audio:
    def __init__(self):
        self.ok = False
        self.muted = False
        self.sfx = {}
        self.music = None
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(RATE, -16, 1, 512)
            self.ok = True
        except pygame.error:
            return
        n = lambda f, d, v=0.35, w="square": (f, d, v, w)
        self.sfx = {
            "paddle": make_sound([n(560, 0.07)]),
            "wall": make_sound([n(330, 0.05, 0.3)]),
            "swoosh": make_sound([(0, 0.12, 0.35, "swoosh")]),
            "nanay": make_sound([n(300, 0.1), n(220, 0.1), n(160, 0.2)]),
            "anak": make_sound([n(520, 0.08), n(660, 0.08), n(880, 0.14)]),
            "start": make_sound([n(523, 0.09), n(659, 0.09), n(784, 0.09), n(1046, 0.22)]),
            "beep": make_sound([n(440, 0.08, 0.3)]),
            "defeat": make_sound([n(392, 0.3), n(370, 0.3), n(349, 0.3), n(330, 0.7, 0.35, "tri")]),
        }
        notes = [659, 784, 659, 523, 587, 698, 587, 440, 659, 784, 1046, 784, 659, 587, 523, 0]
        self.music = make_sound([(f, 0.2, 0.18, "tri") for f in notes], 0.9)
        self.music.set_volume(0.5)
        self.music.play(loops=-1)

    def play(self, name):
        if self.ok and not self.muted:
            self.sfx[name].play()

    def toggle(self):
        self.muted = not self.muted
        if self.ok:
            self.music.set_volume(0 if self.muted else 0.5)


class Voice:
    """Speaks the dialogue. Uses assets/voice/<line>.wav if present, else pyttsx3 if installed."""

    def __init__(self, audio):
        self.audio = audio
        self.busy = False
        self.clips = {}
        try:
            import pyttsx3  # noqa: F401
            self.tts = True
        except Exception:
            self.tts = False

    def speak(self, text, who):
        if self.audio.muted:
            return
        path = os.path.join(ASSETS, "voice", slug(text) + ".wav")
        if self.audio.ok and os.path.exists(path):
            try:
                if path not in self.clips:
                    self.clips[path] = pygame.mixer.Sound(path)
                self.clips[path].play()
                return
            except pygame.error:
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
    def __init__(self, x, sprite):
        self.x, self.y = x, (FT + FB) / 2
        self.sprite = sprite
        self.swing = 0.0
        self.facing = 1

    @property
    def rect(self):
        return pygame.Rect(self.x, int(self.y - PH / 2), PW, PH)

    def move(self, direction, dt, speed=PADDLE_SPEED):
        self.y += direction * speed * dt
        self.y = max(FT + 6 + PH / 2, min(FB - 6 - PH / 2, self.y))

    def draw(self, surf):
        img = self.sprite
        if self.swing > 0:
            img = pygame.transform.rotate(img, self.facing * 25 * (self.swing / 0.15))
        surf.blit(img, img.get_rect(center=self.rect.center))


class Ball:
    """The 'ball' is a flying tsinelas that spins through the air."""

    def __init__(self, sprite):
        self.sprite = sprite
        self.angle = 0.0
        self.reset(1)

    def reset(self, direction):
        self.x, self.y = W / 2, (FT + FB) / 2
        self.speed = BALL_START
        ang = math.radians(random.uniform(-25, 25))
        self.vx = direction * self.speed * math.cos(ang)
        self.vy = self.speed * math.sin(ang)

    def update(self, dt, left, right):
        """Move the tsinelas. Returns a list of events."""
        events = []
        self.angle = (self.angle + 600 * dt * (1 if self.vx > 0 else -1)) % 360
        for _ in range(2):  # 2 sub-steps keeps fast balls from tunnelling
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
        r = p.rect
        cx = max(r.left, min(self.x, r.right))
        cy = max(r.top, min(self.y, r.bottom))
        inside = (self.x - cx) ** 2 + (self.y - cy) ** 2 <= BALL_R ** 2
        return inside and r.left - 4 < self.x < r.right + 4

    def _bounce(self, p, direction):
        off = max(-1, min(1, (self.y - p.y) / (PH / 2)))
        ang = off * math.radians(58)
        self.speed = min(self.speed * BALL_GAIN, BALL_MAX)
        self.vx = direction * self.speed * math.cos(ang)
        self.vy = self.speed * math.sin(ang)
        self.x = p.rect.right + BALL_R if direction == 1 else p.rect.left - BALL_R
        p.swing = 0.15

    def draw(self, surf):
        img = pygame.transform.rotate(self.sprite, self.angle)
        surf.blit(img, img.get_rect(center=(int(self.x), int(self.y))))


class Button:
    def __init__(self, text, center, size, action):
        self.text, self.action = text, action
        self.rect = pygame.Rect(0, 0, *size)
        self.rect.center = center

    def draw(self, surf, selected):
        r = self.rect
        pygame.draw.rect(surf, (25, 12, 6), r.move(5, 5))
        pygame.draw.rect(surf, YELLOW if selected else (110, 56, 28), r)
        pygame.draw.rect(surf, (255, 240, 200) if selected else (40, 20, 10), r, 4)
        color = BROWN if selected else CREAM
        draw_text(surf, self.text, 36, color, r.center, outline=None)
        if selected:
            draw_text(surf, ">", 36, RED, (r.left + 18, r.centery), outline=None)
            draw_text(surf, "<", 36, RED, (r.right - 18, r.centery), outline=None)


# ----------------------------------------------------------------------------
# THE GAME
# ----------------------------------------------------------------------------
class Game:
    def __init__(self):
        global NANAY_BASE
        pygame.mixer.pre_init(RATE, -16, 1, 512)
        pygame.init()
        self.screen = pygame.display.set_mode((W, H))
        pygame.display.set_caption("HABOL TSINELAS! - Nanay vs. Anak")
        self.clock = pygame.time.Clock()
        NANAY_BASE = pixmap(NANAY_ROWS, NANAY_PAL, 1)
        self.audio = Audio()
        self.voice = Voice(self.audio)
        self.anak = load_anak()
        self.tsi_red = make_tsinelas((214, 48, 48), (255, 255, 255))
        self.tsi_blue = make_tsinelas((50, 110, 220), (255, 255, 255))
        self.tsi_ball = make_tsinelas((255, 214, 60), (120, 60, 20), (BALL_W, BALL_H))
        self.backgrounds = [("SALA", bg_sala()), ("KUSINA", bg_kusina()), ("TINDAHAN", bg_tindahan())]
        self.thumbs = [pygame.transform.smoothscale(b, (190, 118)) for _, b in self.backgrounds]
        self.gender = "girl"
        self.bg_index = 0
        self.state = "menu"
        self.t = 0.0
        self.sel = 0
        self.last_nanay = self.last_anak = None
        self.go_menu()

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
        self.card_rects = {"boy": pygame.Rect(50, 110, 200, 260), "girl": pygame.Rect(270, 110, 200, 260)}
        self.thumb_rects = [pygame.Rect(560, 110 + i * 136, 190, 118) for i in range(3)]

    def start_match(self):
        self.score = {"nanay": 0, "anak": 0}
        self.nanay_p = Paddle(130, self.tsi_red)
        self.anak_p = Paddle(W - 130 - PW, self.tsi_blue)
        self.anak_p.facing = -1
        self.ball = Ball(self.tsi_ball)
        self.ball.reset(random.choice((-1, 1)))
        self.ai_error = 0
        self.countdown, self.go_flash = 3.0, 0.0
        self.last_count = 4
        self.bubble = None          # (who, text, time_left)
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
        pygame.quit()
        sys.exit()

    # ---- events ------------------------------------------------------------
    def handle_event(self, e):
        if e.type == pygame.QUIT:
            self.quit()
        if e.type == pygame.KEYDOWN and e.key == pygame.K_m:
            self.audio.toggle()
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and pygame.Rect(W - 150, H - 30, 150, 30).collidepoint(e.pos):
            self.audio.toggle()
            return
        if self.state == "play":
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    self.go_menu()
                elif e.key == pygame.K_p:
                    self.paused = not self.paused
            return
        if self.state == "select":
            self.select_event(e)
            return
        self.button_event(e)
        if self.state == "defeat" and e.type == pygame.KEYDOWN:
            if e.key == pygame.K_r:
                self.start_match()
            elif e.key == pygame.K_ESCAPE:
                self.go_menu()

    def button_event(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_UP, pygame.K_LEFT):
                self.sel = (self.sel - 1) % len(self.buttons)
                self.audio.play("beep")
            elif e.key in (pygame.K_DOWN, pygame.K_RIGHT):
                self.sel = (self.sel + 1) % len(self.buttons)
                self.audio.play("beep")
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                self.buttons[self.sel].action()
        elif e.type == pygame.MOUSEMOTION:
            for i, b in enumerate(self.buttons):
                if b.rect.collidepoint(e.pos):
                    self.sel = i
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for b in self.buttons:
                if b.rect.collidepoint(e.pos):
                    b.action()
                    return

    def select_event(self, e):
        if e.type == pygame.KEYDOWN:
            if e.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.gender = "girl" if self.gender == "boy" else "boy"
                self.audio.play("beep")
            elif e.key == pygame.K_UP:
                self.bg_index = (self.bg_index - 1) % 3
                self.audio.play("beep")
            elif e.key == pygame.K_DOWN:
                self.bg_index = (self.bg_index + 1) % 3
                self.audio.play("beep")
            elif e.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                self.start_match()
            elif e.key == pygame.K_ESCAPE:
                self.go_menu()
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            for g, r in self.card_rects.items():
                if r.collidepoint(e.pos):
                    self.gender = g
                    self.audio.play("beep")
            for i, r in enumerate(self.thumb_rects):
                if r.collidepoint(e.pos):
                    self.bg_index = i
                    self.audio.play("beep")
            for b in self.buttons:
                if b.rect.collidepoint(e.pos):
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
        keys = pygame.key.get_pressed()
        a_up = keys[pygame.K_UP] or keys[pygame.K_w]
        a_down = keys[pygame.K_DOWN] or keys[pygame.K_s]
        self.anak_p.move(int(a_down) - int(a_up), dt)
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
                self.audio.play("swoosh")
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
        s = self.screen
        getattr(self, "draw_" + self.state)(s)
        label = "[M] SOUND: " + ("OFF" if self.audio.muted else "ON")
        draw_text(s, label, 22, CREAM, (W - 8, H - 8), anchor="bottomright")

    def draw_anak_sprite(self, s, view, height, midbottom):
        img = fit_height(self.anak[(self.gender, view)], height)
        s.blit(img, img.get_rect(midbottom=midbottom))

    def draw_sweat(self, s, x, y):
        for i in range(3):
            k = (self.t * 1.2 + i / 3) % 1
            px, py = x + (i - 1) * 34, y + k * 40
            pygame.draw.polygon(s, (120, 200, 255), [(px, py - 9), (px - 6, py + 2), (px + 6, py + 2)])
            pygame.draw.circle(s, (120, 200, 255), (px, py + 3), 6)

    def draw_menu(self, s):
        s.blit(self.backgrounds[0][1], (0, 0))
        darken(s, 90)
        bob = int(math.sin(self.t * 3) * 6)
        draw_text(s, "HABOL TSINELAS!", 118, (0, 0, 0), (484, 104 + bob), outline=None)
        draw_text(s, "HABOL TSINELAS!", 118, YELLOW, (480, 100 + bob), outline=(150, 30, 20))
        draw_text(s, "NANAY  VS.  ANAK", 56, PINK, (480, 175))
        draw_nanay(s, 150, 500, 8, self.tsi_red, angle=-35 + math.sin(self.t * 4) * 12)
        jitter = int(math.sin(self.t * 25) * 2)
        self.draw_anak_sprite(s, "front", 300, (810 + jitter, 520))
        self.draw_sweat(s, 810, 215)
        for i, b in enumerate(self.buttons):
            b.draw(s, i == self.sel)
        draw_text(s, "UP/DOWN + ENTER, or use the mouse", 24, CREAM, (480, 540))

    def draw_select(self, s):
        s.blit(self.backgrounds[self.bg_index][1], (0, 0))
        darken(s, 100)
        draw_text(s, "PILIIN ANG ANAK!", 60, YELLOW, (480, 52))
        for g, r in self.card_rects.items():
            on = g == self.gender
            pygame.draw.rect(s, (40, 20, 12), r)
            pygame.draw.rect(s, YELLOW if on else (120, 80, 50), r, 6 if on else 3)
            h = 190 + (int(math.sin(self.t * 6) * 5) if on else 0)
            img = fit_height(self.anak[(g, "front")], h)
            s.blit(img, img.get_rect(midbottom=(r.centerx, r.bottom - 42)))
            draw_text(s, "LALAKI (BOY)" if g == "boy" else "BABAE (GIRL)", 30,
                      YELLOW if on else CREAM, (r.centerx, r.bottom - 20), outline=None)
        draw_text(s, "BACKGROUND", 30, YELLOW, (655, 96))
        for i, r in enumerate(self.thumb_rects):
            s.blit(self.thumbs[i], r)
            on = i == self.bg_index
            pygame.draw.rect(s, YELLOW if on else (60, 40, 30), r, 5 if on else 2)
            draw_text(s, self.backgrounds[i][0], 28, YELLOW if on else CREAM, (r.right + 14, r.centery), anchor="midleft")
        mouse = pygame.mouse.get_pos()
        for b in self.buttons:
            b.draw(s, b.rect.collidepoint(mouse))

    def draw_court(self, s):
        s.blit(self.backgrounds[self.bg_index][1], (0, 0))
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        pygame.draw.rect(veil, (0, 0, 0, 70), (W // 2 - 220, FT, 440, FB - FT))     # keeps the middle readable
        for y in range(FT + 6, FB, 28):
            pygame.draw.rect(veil, (255, 255, 255, 150), (W // 2 - 3, y, 6, 14))
        s.blit(veil, (0, 0))
        pygame.draw.rect(s, (255, 240, 200), (0, FT - 4, W, 4))
        pygame.draw.rect(s, (255, 240, 200), (0, FB, W, 4))

    def draw_play(self, s):
        self.draw_court(s)
        n, a = self.nanay_p, self.anak_p
        ny = max(FT + 70, min(FB - 4, n.y + 55))
        draw_nanay(s, 62, ny, 4, self.tsi_red, angle=-35 + (n.swing > 0) * 60, holding=True)
        ay = max(FT + 120, min(FB - 4, a.y + 62))
        self.draw_anak_sprite(s, "left", 124, (W - 62, ay))
        n.draw(s)
        a.draw(s)
        if not self.winner:
            self.ball.draw(s)
        # scoreboard
        bar = pygame.Surface((W, FT - 4), pygame.SRCALPHA)
        bar.fill((30, 14, 8, 230))
        s.blit(bar, (0, 0))
        draw_text(s, "NANAY", 34, PINK, (150, 22))
        draw_text(s, "PLAYER 1", 34, BLUE, (810, 22))
        draw_text(s, str(self.score["nanay"]), 60, YELLOW, (350, 38))
        draw_text(s, "-", 48, CREAM, (480, 30))
        draw_text(s, str(self.score["anak"]), 60, YELLOW, (610, 38))
        draw_text(s, f"FIRST TO {WIN_SCORE}", 22, CREAM, (480, 60), outline=None)
        if self.bubble:
            self.draw_bubble(s, *self.bubble)
        if self.countdown > 0 and not self.winner:
            c = str(math.ceil(self.countdown))
            pulse = int(10 * math.sin((self.countdown % 1) * math.pi))
            draw_text(s, c, 200 + pulse, YELLOW, (W // 2, H // 2 - 30), outline=(150, 30, 20))
        elif self.go_flash > 0:
            draw_text(s, "HABOL!", 140, RED, (W // 2, H // 2 - 30), outline=CREAM)
        if self.paused:
            veil = pygame.Surface((W, H), pygame.SRCALPHA)
            veil.fill((0, 0, 0, 150))
            s.blit(veil, (0, 0))
            draw_text(s, "PAUSED", 120, YELLOW, (W // 2, H // 2 - 20))
            draw_text(s, "P = continue     ESC = menu", 32, CREAM, (W // 2, H // 2 + 50))

    def draw_bubble(self, s, who, text, left):
        lines = wrap_text(text, 30, 280)
        w = max(font(30).size(l)[0] for l in lines) + 28
        h = len(lines) * 26 + 38
        r = pygame.Rect(0, 0, w, h)
        if who == "nanay":
            r.topleft = (14, FT + 8)
            fill, ink, name, tx = (255, 225, 235), (170, 20, 50), "NANAY:", 60
        else:
            r.topright = (W - 14, FT + 8)
            fill, ink, name, tx = (220, 235, 255), (20, 60, 160), "ANAK:", W - 60
        pygame.draw.rect(s, (30, 20, 20), r.move(4, 4))
        pygame.draw.rect(s, fill, r)
        pygame.draw.rect(s, (30, 20, 20), r, 3)
        pygame.draw.polygon(s, fill, [(tx - 12, r.bottom - 1), (tx + 12, r.bottom - 1), (tx, r.bottom + 16)])
        pygame.draw.lines(s, (30, 20, 20), False, [(tx - 12, r.bottom - 2), (tx, r.bottom + 16), (tx + 12, r.bottom - 2)], 3)
        draw_text(s, name, 22, ink, (r.x + 12, r.y + 6), anchor="topleft", outline=None)
        for i, l in enumerate(lines):
            draw_text(s, l, 30, ink, (r.x + 14, r.y + 26 + i * 26), anchor="topleft", outline=None)

    def draw_defeat(self, s):
        t = self.def_t
        s.blit(self.backgrounds[self.bg_index][1], (0, 0))
        veil = pygame.Surface((W, H), pygame.SRCALPHA)
        veil.fill((90, 0, 0, 170))
        s.blit(veil, (0, 0))
        for i in range(-2, 12):                                   # dramatic rays
            x = i * 110 + (t * 40) % 110
            pygame.draw.polygon(s, (130, 20, 20), [(x, 0), (x + 40, 0), (x + 40 - 220, H), (x - 220, H)])
        shake = int(math.sin(t * 40) * 4) if t < 1.2 else 0
        size = min(190, int(40 + t * 400))
        draw_text(s, "DEFEAT!", size, (0, 0, 0), (484 + shake, 108), outline=None)
        draw_text(s, "DEFEAT!", size, RED, (480 + shake, 104), outline=CREAM)
        if t > 0.5:
            if self.winner == "anak":
                draw_text(s, "PLAYER 1 WINS!", 68, BLUE, (480, 196), outline=CREAM)
                draw_text(s, ANAK_WIN_LINE, 46, YELLOW, (480, 252))
            else:
                draw_text(s, "NANAY WINS!", 68, PINK, (480, 196), outline=CREAM)
                draw_text(s, "KAKASELPON MO 'YAN!", 46, YELLOW, (480, 252))
                if self.extra != "KAKASELPON MO 'YAN!":
                    draw_text(s, self.extra, 34, CREAM, (480, 292))
        if t > 0.5:
            self.draw_pose(s, t)
        for i, b in enumerate(self.buttons):
            b.draw(s, i == self.sel)

    def draw_pose(self, s, t):
        hop = abs(math.sin(t * 5)) * 26
        if self.winner == "anak":
            self.draw_anak_sprite(s, "front", 210, (480, 520 - hop))
            for i in range(14):                                   # confetti
                x = (i * 137 + t * 60) % 900 + 30
                y = (i * 71 + t * 140) % 420 + 80
                pygame.draw.rect(s, [YELLOW, PINK, BLUE, (120, 230, 140)][i % 4], (x, y, 9, 9))
            draw_nanay(s, 800, 530, 6, self.tsi_red, angle=-40 + math.sin(t * 6) * 10)
            draw_text(s, "...", 44, CREAM, (800, 330 + math.sin(t * 4) * 5))
        else:
            draw_nanay(s, 480, 536 - hop * 0.5, 8, self.tsi_red, angle=-30 + math.sin(t * 8) * 18)
            self.draw_anak_sprite(s, "front", 130, (190, 520))
            draw_text(s, "OPO, NANAY...", 30, CREAM, (190, 372))
            for i in range(4):                                    # dirty dishes to wash
                pygame.draw.ellipse(s, (240, 240, 240), (730 + (i % 2) * 40, 470 - (i // 2) * 12 + 20 * (i % 2), 70, 22))
                pygame.draw.ellipse(s, (180, 180, 190), (740 + (i % 2) * 40, 474 - (i // 2) * 12 + 20 * (i % 2), 50, 12))

    def run(self):
        while True:
            dt = min(self.clock.tick(FPS) / 1000, 0.05)
            for e in pygame.event.get():
                self.handle_event(e)
            self.update(dt)
            self.draw()
            pygame.display.flip()


if __name__ == "__main__":
    Game().run()