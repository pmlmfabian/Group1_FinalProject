"""
HABOL TSINELAS! - Nanay vs. Anak  (Pong, tkinter only - no pygame)
UP/DOWN or W/S = move, P = pause, M = sound, ESC = menu.
Optional: assets/characters/boy_front.png + boy_left.png, pyttsx3 for voice. Beeps use winsound (Windows).
Speed trick: static things (background, scoreboard, buttons) are drawn once into the "bg"/"ui"
layers; only moving things are redrawn every frame in the "dyn" layer.
"""
import math, os, random, re, sys, threading, time
import tkinter as tk
import tkinter.font as tkfont

try:
    import winsound
except ImportError:
    winsound = None

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
W, H, FPS, WIN_SCORE = 960, 600, 60, 7
FT, FB = 70, H - 16                      # field top / bottom
PW, PH = 28, 120                         # paddle size
BALL_W, BALL_H, BALL_R = 20, 46, 13
PADDLE_SPEED, AI_SPEED, AI_ERROR = 520, 400, 55
BALL_START, BALL_MAX, BALL_GAIN = 400, 980, 1.06

CREAM, YELLOW, BROWN = (255, 240, 200), (255, 214, 60), (60, 30, 14)
RED, PINK, BLUE = (220, 50, 50), (255, 130, 160), (80, 150, 255)

NANAY_LINES = ["KAKASELPON MO 'YAN!", "SAGOT KA NG SAGOT!", "MATA ANG GINAGAMIT SA PAGHAHANAP, HINDI BIBIG!",
               "WALA KA NA NAMANG GINAWA KUNDI MAGLARO!", "PAGOD NA PAGOD AKO DITO!"]
ANAK_LINES = ["MA, LAST GAME NA!", "WAIT LANG, MA!", "LAG NA NAMAN!", "UNFAIR NAMAN!", "MA, HINAY-HINAY LANG!"]
NANAY_WIN_EXTRA = ["MAGHUGAS KA NG PINGGAN!", "KAKASELPON MO 'YAN!", "WALANG LARO-LARO, MAGLINIS KA!"]
ANAK_WIN_LINE = "WAG MO SAGUTIN NANAY MO!"


# ----------------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------------
def rgb(c):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v))) for v in c)


_fonts = {}


def get_font(size):
    if size not in _fonts:
        _fonts[size] = tkfont.Font(family="Helvetica", size=-max(8, int(size * 0.8)), weight="bold")
    return _fonts[size]


def wrap_text(text, size, max_w):
    lines, cur = [], ""
    for w in text.split():
        test = (cur + " " + w).strip()
        if get_font(size).measure(test) <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = w
    return lines + [cur]


def pixmap(rows, pal, scale=1):
    """Text rows -> pixel-art PhotoImage ('.' = transparent)."""
    width = max(map(len, rows))
    img = tk.PhotoImage(width=width, height=len(rows))
    for y, row in enumerate(rows):
        for x, ch in enumerate(row.center(width, ".")):
            if ch in pal:
                img.put(rgb(pal[ch]), (x, y))
    return img.zoom(scale) if scale > 1 else img


ANCHORS = {"center": "center", "topleft": "nw", "bottomright": "se", "midleft": "w"}


class Painter:
    """Draws shapes under one canvas tag. `shade` (0-255) darkens every colour."""

    def __init__(self, cv, tag, shade=0):
        self.cv, self.tag, self.k = cv, tag, 1 - shade / 255

    def col(self, c):
        return rgb([v * self.k for v in c])

    def rect(self, x, y, w, h, c, ring=0):
        kw = {"outline": self.col(c), "width": ring} if ring else {"fill": self.col(c), "outline": ""}
        self.cv.create_rectangle(x, y, x + w, y + h, tags=self.tag, **kw)

    def circle(self, cx, cy, r, c, ring=0):
        kw = {"outline": self.col(c), "width": ring} if ring else {"fill": self.col(c), "outline": ""}
        self.cv.create_oval(cx - r, cy - r, cx + r, cy + r, tags=self.tag, **kw)

    def line(self, x1, y1, x2, y2, c, w=1):
        self.cv.create_line(x1, y1, x2, y2, fill=self.col(c), width=w, tags=self.tag)

    def poly(self, pts, c, outline=None, width=1):
        self.cv.create_polygon([v for pt in pts for v in pt], fill=self.col(c), width=width,
                               outline=self.col(outline) if outline else "", tags=self.tag)

    def text(self, x, y, s, size, c, anchor="center", outline=BROWN):
        f, a = get_font(size), ANCHORS[anchor]
        if outline and size >= 30:
            for dx, dy in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
                self.cv.create_text(x + dx, y + dy, text=s, font=f, fill=self.col(outline), anchor=a, tags=self.tag)
        self.cv.create_text(x, y, text=s, font=f, fill=self.col(c), anchor=a, tags=self.tag)

    def tsinelas(self, cx, cy, w, h, angle, sole, strap):
        """Rubber flip-flop centred at (cx, cy), rotated counter-clockwise by `angle` degrees."""
        a = math.radians(angle)
        ca, sa = math.cos(a), math.sin(a)

        def T(gx, gy):  # 14x60 art grid -> screen
            dx, dy = (gx - 7) / 14 * w, (gy - 30) / 60 * h
            return (cx + dx * ca + dy * sa, cy - dx * sa + dy * ca)

        dark = [max(0, v - 90) for v in sole]
        light = [min(255, v + 50) for v in sole]
        left, right = [], []
        for y in (0, 3, 6, 12, 30, 48, 53, 56, 59):
            base = 6.6 - 1.6 * (y / 59)
            hw = base * math.sqrt(max(0.05, 1 - ((7 - y) / 7) ** 2)) if y < 7 else \
                 base * math.sqrt(max(0.05, 1 - ((y - 52) / 7) ** 2)) if y > 52 else base
            left.append(T(7 - hw, y))
            right.append(T(7 + hw, y))
        self.poly(left + right[::-1], sole, outline=dark, width=2)
        self.line(*T(4, 14), *T(4, 46), light, max(1, w / 7))
        self.line(*T(7, 12), *T(2, 25), strap, max(2, w / 7))
        self.line(*T(7, 12), *T(11, 25), strap, max(2, w / 7))
        self.poly([T(6, 9), T(9, 9), T(9, 13), T(6, 13)], dark)


# ----------------------------------------------------------------------------
# PIXEL ART
# ----------------------------------------------------------------------------
NANAY_ROWS = [
    "BBBB", "BBBB", "HHHHHHHH", "HHHHHHHHHH", "HSSSSSSSSH", "SEESSSSEES", "SKWSSSSWKS", "SSSSSSSSSS",
    "SSSMMMMSSS", "SSSSSSSS", "SS", "DDDDDDDDDDDD", "DDDDFDDDDFDDDD", "SDDDDDDDDDDDDS", "SDDFDDDDDDFDDS",
    "SDDDDDDDDDDDDS", "SDDDFDDDDFDDDS", "DDFDDDDDDFDD", "DDDDDDDDDDDDDD", "DFDDDDFDDDDFDD",
    "DDDDDDDDDDDDDDDD", "DDFDDDDFDDDDFDDD", "DDDDDDDDDDDDDDDD", "SS....SS", "SS....SS", "GGGG..GGGG"]
NANAY_PAL = {"B": (40, 28, 28), "H": (40, 28, 28), "S": (230, 175, 125), "E": (30, 20, 20), "K": (30, 20, 20),
             "W": (255, 255, 255), "M": (200, 40, 40), "D": (240, 90, 130), "F": (255, 226, 80), "G": (70, 170, 130)}
GIRL_ROWS = ["..HHHH..", ".HHHHHH.", "HHHHHHHH", "HHSSSSHH", "HSKSSKSH", "HSSSSSSH", "HHSSSSHH", "HHDDDDHH",
             "HHDDDDHH", "HDDDDDDH", "HDDDDDDH", ".DDDDDD.", "DDDDDDDD", "DDDDDDDD", ".SS..SS.", ".SS..SS.", ".RR..RR."]
GIRL_PAL = {"H": (20, 16, 22), "S": (240, 190, 140), "K": (30, 20, 20), "D": (240, 120, 165), "R": (200, 50, 90)}
BOY_ROWS = ["HHHH", "HHHHHH", "SSSSSS", "SKSSKS", "SSSSSS", "SSSS", "TTTTTT", "TTTTTT", "TTTTTT", "PPPPPP", "PP.PP"]
BOY_PAL = {"H": (70, 40, 30), "S": (240, 190, 140), "K": (30, 20, 20), "T": (170, 30, 40), "P": (40, 40, 120)}


# ----------------------------------------------------------------------------
# BACKGROUNDS (drawn once with shapes)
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
    p.circle(480, 62, 34, (90, 55, 30))                                   # wall clock
    p.circle(480, 62, 29, (250, 245, 230))
    p.line(480, 62, 480, 41, (30, 30, 30), 3)
    p.line(480, 62, 494, 68, (30, 30, 30), 3)
    for (x, y, w, h, c) in [(250, 36, 70, 56, (110, 160, 200)), (332, 50, 52, 70, (200, 150, 120)),
                            (560, 44, 60, 60, (140, 190, 130)), (632, 34, 74, 54, (210, 170, 200))]:
        p.rect(x, y, w, h, (96, 58, 30))                                  # family pictures
        p.rect(x + 5, y + 5, w - 10, h - 10, c)
        p.circle(x + w // 2 - 8, y + h // 2 - 4, 7, (240, 200, 160))
        p.circle(x + w // 2 + 9, y + h // 2 - 2, 6, (240, 200, 160))
    p.rect(26, 300, 196, 82, (112, 70, 40))                               # TV + cabinet
    p.rect(26, 300, 196, 8, (78, 48, 28))
    p.rect(60, 292, 128, 8, (236, 226, 200))
    p.rect(44, 196, 160, 100, (25, 25, 30))
    p.rect(52, 204, 144, 80, (74, 112, 150))
    p.circle(110, 240, 12, (240, 200, 160))
    p.rect(96, 252, 30, 30, (200, 60, 90))
    p.line(124, 196, 100, 166, (40, 40, 40), 3)
    p.line(124, 196, 150, 166, (40, 40, 40), 3)
    for r in ((736, 236, 196, 70, (132, 82, 44)), (748, 246, 172, 52, (186, 60, 54)),    # sala set
              (730, 296, 208, 22, (132, 82, 44)), (748, 300, 172, 44, (186, 60, 54)),
              (722, 268, 22, 100, (110, 66, 36)), (926, 268, 22, 100, (110, 66, 36)),
              (734, 368, 10, 14, (80, 48, 26)), (930, 368, 10, 14, (80, 48, 26))):
        p.rect(*r)
    p.rect(655, 392, 66, 10, (70, 70, 80))                                # electric fan
    p.rect(684, 320, 8, 74, (110, 110, 120))
    p.circle(688, 290, 34, (200, 230, 240))
    for a in (0, 120, 240):
        p.line(688, 290, 688 + math.cos(math.radians(a + 20)) * 24, 290 + math.sin(math.radians(a + 20)) * 24,
               (90, 150, 190), 9)
    p.circle(688, 290, 36, (70, 70, 80), ring=3)
    p.circle(688, 290, 6, (70, 70, 80))


def bg_kusina(p):
    p.rect(0, 0, W, 382, (242, 238, 222))
    for x in range(0, W, 40):
        p.line(x, 0, x, 382, (205, 205, 190))
    for y in range(0, 382, 40):
        p.line(0, y, W, y, (205, 205, 190))
    p.rect(0, 240, W, 40, (80, 140, 190))
    for x in range(0, W, 40):
        p.rect(x + 12, 252, 16, 16, (110, 170, 215))
    p.rect(0, 382, W, H - 382, (214, 190, 150))
    for r in range((H - 382) // 40 + 1):                                  # checker floor (dark squares only)
        for c in range(W // 40 + 1):
            if (r + c) % 2:
                p.rect(c * 40, 382 + r * 40, 40, 40, (180, 150, 110))
    p.rect(0, 378, W, 6, (90, 90, 90))
    for x, r in ((300, 30), (380, 24), (560, 28)):                        # hanging pans
        p.circle(x, 70, r, (50, 50, 55))
        p.circle(x, 70, r - 6, (90, 90, 95))
        p.line(x, 70 - r, x, 36 - r // 2, (50, 50, 55), 5)
    p.line(640, 30, 640, 110, (120, 80, 40), 5)
    p.circle(640, 114, 10, (120, 80, 40))
    p.rect(24, 130, 190, 10, (130, 84, 48))                               # shelf with plates
    for x in range(40, 200, 22):
        p.rect(x, 100, 12, 30, (245, 245, 245))
        p.rect(x, 100, 12, 6, (80, 140, 190))
    for r in ((26, 290, 196, 92, (150, 150, 158)), (26, 284, 196, 10, (60, 60, 66)),    # stove + kaldero
              (50, 226, 52, 54, (40, 40, 44)), (42, 226, 68, 8, (40, 40, 44)), (60, 300, 20, 20, (220, 220, 225))):
        p.rect(*r)
    p.circle(76, 280, 14, (30, 30, 34))
    p.circle(170, 280, 14, (30, 30, 34))
    p.rect(796, 130, 128, 252, (236, 236, 244))                           # refrigerator
    p.rect(796, 130, 128, 252, (170, 170, 184), ring=4)
    p.line(796, 232, 924, 232, (170, 170, 184), 4)
    p.rect(906, 160, 6, 50, (120, 120, 134))
    p.rect(906, 250, 6, 70, (120, 120, 134))
    for (x, y, c) in ((812, 150, (230, 80, 80)), (840, 178, (240, 200, 60)), (816, 270, (90, 170, 220))):
        p.rect(x, y, 18, 18, c)


def bg_tindahan(p):
    p.rect(0, 0, W, 340, (232, 150, 70))
    for y in range(0, 340, 60):
        p.line(0, y, W, y, (214, 130, 56), 3)
    p.rect(0, 340, W, H - 340, (156, 150, 142))
    p.rect(0, 336, W, 8, (120, 116, 110))
    for x in range(0, W, 120):
        p.line(x, 344, x - 30, H, (130, 126, 120), 2)
    p.rect(320, 28, 320, 64, (40, 100, 170))                              # sign
    p.rect(320, 28, 320, 64, (255, 230, 90), ring=4)
    p.text(480, 60, "SARI-SARI STORE", 44, (255, 240, 120), outline=(20, 40, 90))
    p.rect(24, 130, 204, 190, (70, 40, 24))                               # store window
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
    p.rect(780, 150, 148, 190, (200, 40, 40))                             # drinks fridge
    p.rect(794, 164, 120, 150, (200, 230, 240))
    for i in range(4):
        p.rect(804 + i * 28, 190, 18, 50, (230, 70, 70) if i % 2 == 0 else (240, 240, 240))
        p.rect(804 + i * 28, 256, 18, 44, (80, 170, 90))
    p.rect(794, 150, 120, 12, (255, 255, 255))
    for x in (700, 250):                                                  # potted plants
        p.rect(x, 300, 34, 34, (180, 90, 50))
        p.circle(x + 17, 290, 22, (60, 150, 70))
        p.circle(x + 8, 284, 5, (250, 250, 250))


BGS = [("SALA", bg_sala, 55), ("KUSINA", bg_kusina, 45), ("TINDAHAN", bg_tindahan, 40)]
THUMBS = [((228, 198, 142), (168, 114, 68)), ((242, 238, 222), (214, 190, 150)), ((232, 150, 70), (156, 150, 142))]


# ----------------------------------------------------------------------------
# AUDIO (beeps via winsound on Windows, Tk bell elsewhere) + optional voice
# ----------------------------------------------------------------------------
SFX = {"paddle": [(560, 60)], "wall": [(330, 40)], "beep": [(440, 60)],
       "nanay": [(300, 100), (220, 100), (160, 200)], "anak": [(520, 80), (660, 80), (880, 140)],
       "start": [(523, 90), (659, 90), (784, 90), (1046, 200)],
       "defeat": [(392, 300), (370, 300), (349, 300), (330, 600)]}


class Audio:
    def __init__(self, root):
        self.root, self.muted, self.busy, self.talking = root, False, False, False

    def play(self, name):
        seq = SFX.get(name)
        if self.muted or not seq:
            return
        if winsound is None:
            if name in ("nanay", "anak", "defeat", "start"):
                self.root.bell()
        elif not self.busy:
            self.busy = True
            threading.Thread(target=self._beeps, args=(seq,), daemon=True).start()

    def _beeps(self, seq):
        try:
            for f, ms in seq:
                winsound.Beep(f, ms)
        finally:
            self.busy = False

    def speak(self, text, who):
        """assets/voice/<line>.wav (Windows) or pyttsx3 if installed."""
        if self.muted:
            return
        wav = os.path.join(ASSETS, "voice", re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") + ".wav")
        if winsound and os.path.exists(wav):
            winsound.PlaySound(wav, winsound.SND_FILENAME | winsound.SND_ASYNC)
        elif not self.talking:
            self.talking = True
            threading.Thread(target=self._say, args=(text, who), daemon=True).start()

    def _say(self, text, who):
        try:
            import pyttsx3
            eng = pyttsx3.init()
            eng.setProperty("rate", 150 if who == "nanay" else 190)
            eng.say(text.title())
            eng.runAndWait()
        except Exception:
            pass
        finally:
            self.talking = False


# ----------------------------------------------------------------------------
# GAME OBJECTS
# ----------------------------------------------------------------------------
class Paddle:
    def __init__(self, x, sole, facing):
        self.x, self.y, self.sole, self.facing, self.swing = x, (FT + FB) / 2, sole, facing, 0.0

    def move(self, direction, dt, speed=PADDLE_SPEED):
        self.y = max(FT + 6 + PH / 2, min(FB - 6 - PH / 2, self.y + direction * speed * dt))

    def draw(self, p):
        ang = self.facing * 25 * self.swing / 0.15
        p.tsinelas(self.x + PW / 2, self.y, PW, PH, ang, self.sole, (255, 255, 255))


class Ball:
    """The ball is a flying tsinelas."""

    def __init__(self):
        self.angle = 0.0
        self.reset(1)

    def reset(self, direction):
        self.x, self.y, self.speed = W / 2, (FT + FB) / 2, BALL_START
        ang = math.radians(random.uniform(-25, 25))
        self.vx, self.vy = direction * self.speed * math.cos(ang), self.speed * math.sin(ang)

    def update(self, dt, nanay, anak):
        events = []
        self.angle = (self.angle + 600 * dt * (1 if self.vx > 0 else -1)) % 360
        for _ in range(2):                                    # 2 sub-steps: no tunnelling
            self.x += self.vx * dt / 2
            self.y += self.vy * dt / 2
            if self.y < FT + BALL_R:
                self.y, self.vy = FT + BALL_R, abs(self.vy)
                events.append("wall")
            elif self.y > FB - BALL_R:
                self.y, self.vy = FB - BALL_R, -abs(self.vy)
                events.append("wall")
            if self.vx < 0 and self._hit(nanay):
                self._bounce(nanay, 1)
                events.append("hit_nanay")
            elif self.vx > 0 and self._hit(anak):
                self._bounce(anak, -1)
                events.append("hit_anak")
        if self.x < -BALL_R:
            events.append("point_anak")
        elif self.x > W + BALL_R:
            events.append("point_nanay")
        return events

    def _hit(self, p):
        cx = max(p.x, min(self.x, p.x + PW))
        cy = max(p.y - PH / 2, min(self.y, p.y + PH / 2))
        return (self.x - cx) ** 2 + (self.y - cy) ** 2 <= BALL_R ** 2 and p.x - 4 < self.x < p.x + PW + 4

    def _bounce(self, p, direction):
        ang = max(-1, min(1, (self.y - p.y) / (PH / 2))) * math.radians(58)
        self.speed = min(self.speed * BALL_GAIN, BALL_MAX)
        self.vx, self.vy = direction * self.speed * math.cos(ang), self.speed * math.sin(ang)
        self.x = p.x + PW + BALL_R if direction == 1 else p.x - BALL_R
        p.swing = 0.15

    def draw(self, p):
        p.tsinelas(self.x, self.y, BALL_W, BALL_H, self.angle, (255, 214, 60), (120, 60, 20))


class Button:
    def __init__(self, text, center, size, action):
        self.text, self.action = text, action
        self.x, self.y, self.w, self.h = center[0] - size[0] // 2, center[1] - size[1] // 2, *size

    def contains(self, pos):
        return self.x <= pos[0] <= self.x + self.w and self.y <= pos[1] <= self.y + self.h

    def draw(self, p, on):
        p.rect(self.x + 5, self.y + 5, self.w, self.h, (25, 12, 6))
        p.rect(self.x, self.y, self.w, self.h, YELLOW if on else (110, 56, 28))
        p.rect(self.x, self.y, self.w, self.h, CREAM if on else (40, 20, 10), ring=4)
        cy = self.y + self.h // 2
        p.text(self.x + self.w // 2, cy, self.text, 36, BROWN if on else CREAM, outline=None)
        if on:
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
        self.p, self.ui = Painter(self.cv, "dyn"), Painter(self.cv, "ui")   # moving layer / static layer
        self.audio = Audio(self.root)
        self.cache, self.boy_src = {}, {}
        self.nanay_base = pixmap(NANAY_ROWS, NANAY_PAL)
        for v in ("front", "left"):
            try:
                self.boy_src[v] = tk.PhotoImage(file=os.path.join(ASSETS, "characters", f"boy_{v}.png"))
            except Exception:
                pass
        self.gender, self.bg_index, self.bg_key, self.last_ui = "girl", 0, None, None
        self.t, self.sel, self.mouse = 0.0, 0, (0, 0)
        self.last_nanay = self.last_anak = None
        self.keys, self.pending = set(), {}
        self.fps, self.frames, self.fps_t = 0, 0, time.perf_counter()
        self.paused = False
        self.score = {"nanay": 0, "anak": 0}
        self.root.bind("<KeyPress>", self.on_key_down)
        self.root.bind("<KeyRelease>", self.on_key_up)
        self.cv.bind("<Motion>", self.on_motion)
        self.cv.bind("<Button-1>", self.on_click)
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self.go_menu()

    # ---- sprites -----------------------------------------------------------
    def anak_img(self, view, height, g=None):
        g = g or self.gender
        if g == "boy" and view in self.boy_src:
            src = self.boy_src[view]
            f = max(1, round(src.height() / height))
            return self.cache.setdefault(("boy", view, f), src.subsample(f) if f > 1 else src)
        rows, pal = (GIRL_ROWS, GIRL_PAL) if g == "girl" else (BOY_ROWS, BOY_PAL)
        scale = max(1, round(height / len(rows)))
        key = (g, scale)
        if key not in self.cache:
            self.cache[key] = pixmap(rows, pal, scale)
        return self.cache[key]

    def draw_anak(self, view, height, pos, tag="dyn", g=None):
        self.cv.create_image(pos[0], pos[1], image=self.anak_img(view, height, g), anchor="s", tags=tag)

    def draw_nanay(self, cx, bottom, s, angle=-35):
        if ("nanay", s) not in self.cache:
            self.cache[("nanay", s)] = self.nanay_base.zoom(s)
        img = self.cache[("nanay", s)]
        x0, y0 = cx - img.width() // 2, bottom - img.height()
        self.cv.create_image(x0, y0, image=img, anchor="nw", tags="dyn")
        hand = (x0 + 17 * s, y0 + 11 * s)
        tip = (hand[0] + int(-math.sin(math.radians(angle)) * 6 * s), y0 + 4 * s)
        skin = NANAY_PAL["S"]
        self.p.line(x0 + 15 * s, y0 + 12 * s, *hand, skin, int(2.2 * s))
        self.p.tsinelas(*tip, 3.5 * s, 15 * s, angle, (214, 48, 48), (255, 255, 255))
        self.p.circle(*hand, int(1.5 * s), skin)

    def set_bg(self, index, extra=0):
        if (index, extra) == self.bg_key:
            return
        self.bg_key = (index, extra)
        self.cv.delete("bg")
        base = BGS[index][2]
        BGS[index][1](Painter(self.cv, "bg", 255 * (1 - (1 - base / 255) * (1 - extra / 255))))

    def veil(self, p, color):
        self.cv.create_rectangle(0, 0, W, H, fill=color, outline="", stipple="gray50", tags=p.tag)

    # ---- state changes -----------------------------------------------------
    def go(self, state, buttons=()):
        self.state, self.buttons, self.sel, self.last_ui = state, list(buttons), 0, None

    def go_menu(self):
        self.go("menu", [Button("PLAY GAME", (480, 350), (300, 52), self.go_select),
                         Button("EXIT", (480, 430), (300, 52), self.quit)])

    def go_select(self):
        self.go("select", [Button("START!", (700, 548), (240, 52), self.start_match),
                           Button("BACK", (260, 548), (240, 52), self.go_menu)])
        self.cards = {"boy": (50, 110, 200, 260), "girl": (270, 110, 200, 260)}
        self.thumbs = [(560, 110 + i * 136, 190, 118) for i in range(3)]

    def start_match(self):
        self.go("play")
        self.score = {"nanay": 0, "anak": 0}
        self.nanay_p, self.anak_p = Paddle(130, (214, 48, 48), 1), Paddle(W - 130 - PW, (50, 110, 220), -1)
        self.ball = Ball()
        self.ai_error, self.countdown, self.last_count, self.go_flash = 0, 3.0, 4, 0.0
        self.bubble, self.winner, self.end_timer, self.paused = None, None, 0, False
        self.audio.play("start")

    def go_defeat(self, winner):
        self.go("defeat", [Button("PLAY AGAIN", (300, 556), (260, 46), self.start_match),
                           Button("MAIN MENU", (660, 556), (260, 46), self.go_menu)])
        self.winner, self.def_t = winner, 0.0
        self.extra = random.choice(NANAY_WIN_EXTRA)
        self.audio.play("defeat")
        self.audio.speak(ANAK_WIN_LINE if winner == "anak" else "KAKASELPON MO 'YAN!", winner)


    # ---- input -------------------------------------------------------------
    def on_key_down(self, e):
        k = e.keysym.lower()
        if k in self.pending:                      # ignore the fake release caused by key auto-repeat
            self.root.after_cancel(self.pending.pop(k))
        if k not in self.keys:
            self.keys.add(k)
            self.key_pressed(k)

    def on_key_up(self, e):
        k = e.keysym.lower()
        self.pending[k] = self.root.after(30, lambda: (self.pending.pop(k, None), self.keys.discard(k)))

    def key_pressed(self, k):
        enter = k in ("return", "space", "kp_enter")
        if k == "m":
            self.audio.muted = not self.audio.muted
        elif self.state == "play":
            if k == "escape":
                self.go_menu()
            elif k == "p":
                self.paused = not self.paused
        elif self.state == "select":
            if k in ("left", "right"):
                self.gender = "girl" if self.gender == "boy" else "boy"
            elif k in ("up", "down"):
                self.bg_index = (self.bg_index + (1 if k == "down" else -1)) % 3
            elif enter:
                self.start_match()
            elif k == "escape":
                self.go_menu()
        else:
            if k in ("up", "left", "down", "right"):
                self.sel = (self.sel + (-1 if k in ("up", "left") else 1)) % len(self.buttons)
            elif enter:
                self.buttons[self.sel].action()
            elif self.state == "defeat" and k == "r":
                self.start_match()
            elif self.state == "defeat" and k == "escape":
                self.go_menu()

    def on_motion(self, e):
        self.mouse = (e.x, e.y)
        for i, b in enumerate(self.buttons):
            if b.contains(self.mouse) and self.state != "select":
                self.sel = i

    def on_click(self, e):
        pos = (e.x, e.y)
        if pos[0] >= W - 170 and pos[1] >= H - 30:
            self.audio.muted = not self.audio.muted
        elif self.state == "select":
            for g, (x, y, w, h) in self.cards.items():
                if x <= pos[0] <= x + w and y <= pos[1] <= y + h:
                    self.gender = g
            for i, (x, y, w, h) in enumerate(self.thumbs):
                if x <= pos[0] <= x + w and y <= pos[1] <= y + h:
                    self.bg_index = i
        if self.state != "play":
            for b in self.buttons:
                if b.contains(pos):
                    return b.action()

    # ---- update ------------------------------------------------------------
    def update(self, dt):
        self.t += dt
        if self.state == "defeat":
            self.def_t += dt
        elif self.state == "play" and not self.paused:
            self.update_play(dt)

    def update_play(self, dt):
        up, down = "up" in self.keys or "w" in self.keys, "down" in self.keys or "s" in self.keys
        self.anak_p.move(int(down) - int(up), dt)
        b, n = self.ball, self.nanay_p
        target = b.y + self.ai_error if b.vx < 0 and b.x < 650 else (FT + FB) / 2     # Nanay AI
        diff = target - n.y
        n.move(0 if abs(diff) < 14 else (1 if diff > 0 else -1), dt, AI_SPEED)
        for pad in (n, self.anak_p):
            pad.swing = max(0, pad.swing - dt)
        if self.bubble:
            who, text, left = self.bubble
            self.bubble = (who, text, left - dt) if left > dt else None
        self.go_flash = max(0, self.go_flash - dt)
        if self.winner:
            self.end_timer -= dt
            if self.end_timer <= 0:
                self.go_defeat(self.winner)
        elif self.countdown > 0:
            self.countdown -= dt
            c = math.ceil(self.countdown)
            if c != self.last_count and c > 0:
                self.audio.play("beep")
            self.last_count = c
            if self.countdown <= 0:
                self.go_flash = 0.6
        else:
            for ev in b.update(dt, n, self.anak_p):
                if ev == "wall":
                    self.audio.play("wall")
                elif ev.startswith("hit"):
                    self.audio.play("paddle")
                    if ev == "hit_anak":
                        self.ai_error = random.uniform(-AI_ERROR, AI_ERROR)
                elif ev.startswith("point"):
                    return self.point(ev.split("_")[1])

    def point(self, who):
        self.score[who] += 1
        self.audio.play(who)
        pool, last = (NANAY_LINES, self.last_nanay) if who == "nanay" else (ANAK_LINES, self.last_anak)
        if who == "nanay" or random.random() < 0.75:
            line = random.choice([l for l in pool if l != last] or pool)
            if who == "nanay":
                self.last_nanay = line
            else:
                self.last_anak = line
            self.bubble = (who, line, 2.6)
            self.audio.speak(line, who)
        if self.score[who] >= WIN_SCORE:
            self.winner, self.end_timer = who, 1.8
        else:
            self.ball.reset(random.choice((-1, 1)))
            self.countdown, self.last_count = 3.0, 4

    # ---- drawing: static layer (only rebuilt when its key changes) ----------
    def ui_key(self):
        s = self.state
        if s == "menu":
            return (s, self.sel)
        if s == "select":
            return (s, self.bg_index, self.gender, tuple(b.contains(self.mouse) for b in self.buttons))
        if s == "play":
            return (s, self.bg_index, self.score["nanay"], self.score["anak"])
        return (s, self.sel, self.bg_index)

    def ui_menu(self, p):
        self.set_bg(0, 90)
        p.text(480, 175, "NANAY  VS.  ANAK", 56, PINK)
        for i, b in enumerate(self.buttons):
            b.draw(p, i == self.sel)
        p.text(480, 540, "UP/DOWN + ENTER, or use the mouse", 24, CREAM)

    def ui_select(self, p):
        self.set_bg(self.bg_index, 100)
        p.text(480, 52, "PILIIN ANG ANAK!", 60, YELLOW)
        for g, (x, y, w, h) in self.cards.items():
            on = g == self.gender
            p.rect(x, y, w, h, (40, 20, 12))
            p.rect(x, y, w, h, YELLOW if on else (120, 80, 50), ring=6 if on else 3)
            self.draw_anak("front", 190, (x + w // 2, y + h - 42), "ui", g)
            p.text(x + w // 2, y + h - 20, "LALAKI (BOY)" if g == "boy" else "BABAE (GIRL)", 30,
                   YELLOW if on else CREAM, outline=None)
        p.text(655, 96, "BACKGROUND", 30, YELLOW)
        for i, (x, y, w, h) in enumerate(self.thumbs):
            on = i == self.bg_index
            p.rect(x, y, w, h, THUMBS[i][0])
            p.rect(x, y + int(h * 0.65), w, h - int(h * 0.65), THUMBS[i][1])
            p.rect(x, y, w, h, YELLOW if on else (60, 40, 30), ring=5 if on else 2)
            p.text(x + w + 14, y + h // 2, BGS[i][0], 28, YELLOW if on else CREAM, anchor="midleft")
        for b in self.buttons:
            b.draw(p, b.contains(self.mouse))

    def ui_play(self, p):
        self.set_bg(self.bg_index)
        self.cv.create_line(W // 2, FT, W // 2, FB, fill="white", width=6, dash=(14, 14), tags="ui")
        p.rect(0, FT - 4, W, 4, CREAM)
        p.rect(0, FB, W, 4, CREAM)
        p.rect(0, 0, W, FT - 4, (30, 14, 8))                                   # scoreboard
        p.text(150, 22, "NANAY", 34, PINK)
        p.text(810, 22, "PLAYER 1", 34, BLUE)
        p.text(350, 38, str(self.score["nanay"]), 60, YELLOW)
        p.text(480, 30, "-", 48, CREAM)
        p.text(610, 38, str(self.score["anak"]), 60, YELLOW)
        p.text(480, 60, f"FIRST TO {WIN_SCORE}", 22, CREAM, outline=None)

    def ui_defeat(self, p):
        self.set_bg(self.bg_index)
        self.veil(p, "#5a0000")
        for i, b in enumerate(self.buttons):
            b.draw(p, i == self.sel)

    # ---- drawing: moving layer (every frame) --------------------------------
    def draw(self):
        key = self.ui_key()
        if key != self.last_ui:
            self.last_ui = key
            self.cv.delete("ui")
            getattr(self, "ui_" + self.state)(self.ui)
            self.cv.tag_lower("ui")
            self.cv.tag_lower("bg")
        if self.state == "play" and self.paused and getattr(self, "pause_drawn", False):
            return                                                              # frozen: nothing to redraw
        self.pause_drawn = self.state == "play" and self.paused
        self.cv.delete("dyn")
        getattr(self, "dyn_" + self.state)(self.p)
        self.p.text(W - 8, H - 8, f"[M] SOUND: {'OFF' if self.audio.muted else 'ON'}   {self.fps} FPS",
                    22, CREAM, anchor="bottomright")

    def dyn_menu(self, p):
        bob = int(math.sin(self.t * 3) * 6)
        p.text(484, 104 + bob, "HABOL TSINELAS!", 118, (0, 0, 0), outline=None)
        p.text(480, 100 + bob, "HABOL TSINELAS!", 118, YELLOW, outline=(150, 30, 20))
        self.draw_nanay(150, 500, 8, angle=-35 + math.sin(self.t * 4) * 12)
        self.draw_anak("front", 300, (810 + int(math.sin(self.t * 25) * 2), 520))
        for i in range(3):                                                      # sweat drops
            k = (self.t * 1.2 + i / 3) % 1
            px, py = 810 + (i - 1) * 34, 215 + k * 40
            p.poly([(px, py - 9), (px - 6, py + 2), (px + 6, py + 2)], (120, 200, 255))
            p.circle(px, py + 3, 6, (120, 200, 255))

    def dyn_select(self, p):
        pass

    def dyn_play(self, p):
        n, a = self.nanay_p, self.anak_p
        self.draw_nanay(62, max(FT + 70, min(FB - 4, n.y + 55)), 4, angle=-35 + (60 if n.swing > 0 else 0))
        self.draw_anak("left", 124, (W - 62, max(FT + 120, min(FB - 4, a.y + 62))))
        n.draw(p)
        a.draw(p)
        if not self.winner:
            self.ball.draw(p)
        if self.bubble:
            self.draw_bubble(p, *self.bubble[:2])
        if self.countdown > 0 and not self.winner:
            pulse = int(10 * math.sin((self.countdown % 1) * math.pi))
            p.text(W // 2, H // 2 - 30, str(math.ceil(self.countdown)), 200 + pulse, YELLOW, outline=(150, 30, 20))
        elif self.go_flash > 0:
            p.text(W // 2, H // 2 - 30, "HABOL!", 140, RED, outline=CREAM)
        if self.paused:
            self.veil(p, "black")
            p.text(W // 2, H // 2 - 20, "PAUSED", 120, YELLOW)
            p.text(W // 2, H // 2 + 50, "P = continue     ESC = menu", 32, CREAM)

    def draw_bubble(self, p, who, text):
        lines = wrap_text(text, 30, 280)
        w = max(get_font(30).measure(l) for l in lines) + 28
        h = len(lines) * 26 + 38
        if who == "nanay":
            x, fill, ink, name, tx = 14, (255, 225, 235), (170, 20, 50), "NANAY:", 60
        else:
            x, fill, ink, name, tx = W - 14 - w, (220, 235, 255), (20, 60, 160), "ANAK:", W - 60
        y, ink_line = FT + 8, (30, 20, 20)
        p.rect(x + 4, y + 4, w, h, ink_line)
        p.rect(x, y, w, h, fill)
        p.rect(x, y, w, h, ink_line, ring=3)
        p.poly([(tx - 12, y + h - 1), (tx + 12, y + h - 1), (tx, y + h + 16)], fill, outline=ink_line, width=3)
        p.text(x + 12, y + 6, name, 22, ink, anchor="topleft", outline=None)
        for i, l in enumerate(lines):
            p.text(x + 14, y + 26 + i * 26, l, 30, ink, anchor="topleft", outline=None)

    def dyn_defeat(self, p):
        t = self.def_t
        size = min(190, int(40 + t * 400))
        shake = int(math.sin(t * 40) * 4) if t < 1.2 else 0
        p.text(484 + shake, 108, "DEFEAT!", size, (0, 0, 0), outline=None)
        p.text(480 + shake, 104, "DEFEAT!", size, RED, outline=CREAM)
        if t < 0.5:
            return
        hop = abs(math.sin(t * 5)) * 26
        if self.winner == "anak":
            p.text(480, 196, "PLAYER 1 WINS!", 68, BLUE, outline=CREAM)
            p.text(480, 252, ANAK_WIN_LINE, 46, YELLOW)
            self.draw_anak("front", 210, (480, 520 - hop))
            for i in range(14):                                                 # confetti
                p.rect((i * 137 + t * 60) % 900 + 30, (i * 71 + t * 140) % 420 + 80, 9, 9,
                       [YELLOW, PINK, BLUE, (120, 230, 140)][i % 4])
            self.draw_nanay(800, 530, 6, angle=-40 + math.sin(t * 6) * 10)
            p.text(800, 330 + math.sin(t * 4) * 5, "...", 44, CREAM)
        else:
            p.text(480, 196, "NANAY WINS!", 68, PINK, outline=CREAM)
            p.text(480, 252, "KAKASELPON MO 'YAN!", 46, YELLOW)
            if self.extra != "KAKASELPON MO 'YAN!":
                p.text(480, 292, self.extra, 34, CREAM)
            self.draw_nanay(480, 536 - hop * 0.5, 8, angle=-30 + math.sin(t * 8) * 18)
            self.draw_anak("front", 130, (190, 520))
            p.text(190, 372, "OPO, NANAY...", 30, CREAM)
            for i in range(4):                                                  # dishes to wash
                ox, oy = 730 + (i % 2) * 40, 470 - (i // 2) * 12 + 20 * (i % 2)
                self.cv.create_oval(ox, oy, ox + 70, oy + 22, fill="#f0f0f0", outline="", tags="dyn")
                self.cv.create_oval(ox + 10, oy + 4, ox + 60, oy + 16, fill="#b4b4be", outline="", tags="dyn")

    # ---- main loop ---------------------------------------------------------
    def tick(self):
        now = time.perf_counter()
        dt, self.last = min(now - self.last, 0.05), now
        self.update(dt)
        self.draw()
        self.frames += 1
        if now - self.fps_t >= 0.5:
            self.fps, self.frames, self.fps_t = round(self.frames / (now - self.fps_t)), 0, now
        self.root.after(1, self.tick)

    def run(self):
        self.last = time.perf_counter()
        self.tick()
        self.root.mainloop()


if __name__ == "__main__":
    Game().run()