
import importlib
import math
import os
import runpy
import sys
import traceback
from array import array

import pygame

# --------------------------------------------------------------------------
#  YOUR GAMES  ->  (title, module, function)
# --------------------------------------------------------------------------
GAMES = [
    ("LETTERALLY",     "letterally",          "play_letterally"),
    ("ROCK PAPER SCI", "rock_paper_scissors", "play_rps"),
    ("SKY PULSE",      "sky_pulse",           "play_sky_pulse"),
    ("PONG GAME",      "pong_game",           "play_pong"),
    ("MEMOMARIO",      "memomario",           "play_memomario"),
    ("SUDOKU",         "su_ohmies",           "play_sudoku"),
]

GAME_NAME = "PIXELVERSE"

# --------------------------------------------------------------------------
#  Look & feel
# --------------------------------------------------------------------------
W, H = 320, 240          # low-res "NES-like" canvas
SCALE = 3                # window = 960 x 720
FPS = 60

SKY = (92, 148, 252)
WHITE = (252, 252, 252)
BLACK = (0, 0, 0)
GOLD = (252, 188, 60)
GOLD_DARK = (200, 76, 12)
BRICK = (200, 76, 12)
BRICK_LINE = (120, 40, 0)
GREEN = (0, 168, 0)
GREEN_DARK = (0, 88, 0)
RED = (228, 0, 88)
BLUE = (32, 120, 252)
CLOUD_SHADE = (188, 220, 252)
TITLE_COLORS = [RED, GOLD, BLUE, GREEN]      # like the WELCOME banner

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)                     # so games can load their assets
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

ITEM_Y0 = 64
ITEM_GAP = 22
ITEM_X = 70


# --------------------------------------------------------------------------
#  Sound effects (synthesized in code - no files)
# --------------------------------------------------------------------------
RATE = 22050


def make_sound(notes, wave, vol, rate, channels):
    """Build a pygame Sound from [(start_hz, end_hz, seconds), ...].
    A frequency of 0 is a rest. end_hz != start_hz makes a pitch slide."""
    buf = array("h")
    phase = 0.0
    for f0, f1, dur in notes:
        n = int(rate * dur)
        for i in range(n):
            f = f0 + (f1 - f0) * i / n
            phase += f / rate
            p = phase % 1.0
            if f0 == 0:
                v = 0.0
            elif wave == "square":
                v = 1.0 if p < 0.5 else -1.0
            elif wave == "tri":
                v = 4 * abs(p - 0.5) - 1
            else:                                   # saw
                v = 2 * p - 1
            env = min(1.0, i / 40.0, (n - i) / (0.3 * n))   # no clicks
            s = int(v * vol * env * 32767)
            buf.append(s)
            if channels == 2:
                buf.append(s)
    return pygame.mixer.Sound(buffer=buf.tobytes())


# name: (notes, wave, volume)
RECIPES = {
    # cursor moves: tiny blip
    "move":  ([(880, 880, 0.04)], "square", 0.15),
    # game starts: the classic coin  (B5 -> E6)
    "coin":  ([(988, 988, 0.07), (1319, 1319, 0.35)], "square", 0.20),
    # launcher opens: C-E-G-C arpeggio
    "intro": ([(523, 523, 0.08), (659, 659, 0.08), (784, 784, 0.08),
               (1047, 1047, 0.25)], "square", 0.20),
    # game failed to load: low buzz sliding down
    "error": ([(220, 90, 0.35)], "saw", 0.22),
    # thank-you jingle
    "bye":   ([(784, 784, 0.12), (659, 659, 0.12), (523, 523, 0.12),
               (659, 659, 0.12), (784, 784, 0.12), (1047, 1047, 0.40)],
              "tri", 0.40),
    # sound turned back on
    "on":    ([(660, 660, 0.05), (880, 880, 0.08)], "square", 0.15),
}


class Sfx:
    def __init__(self):
        self.muted = False
        self.ok = False
        self.sounds = {}
        self.ensure()

    def ensure(self):
        """(Re)start the mixer if a game shut it down, and rebuild sounds."""
        try:
            fresh = not pygame.mixer.get_init()
            if fresh:
                pygame.mixer.pre_init(RATE, -16, 1, 512)
                pygame.mixer.init()
                self.sounds = {}
            if not self.sounds:
                rate, _fmt, channels = pygame.mixer.get_init()
                for name, (notes, wave, vol) in RECIPES.items():
                    self.sounds[name] = make_sound(notes, wave, vol, rate, channels)
            self.ok = True
        except pygame.error:                 # no audio device: stay silent
            self.ok = False
            self.sounds = {}

    def play(self, name):
        if self.ok and not self.muted and name in self.sounds:
            self.sounds[name].play()

    def toggle(self):
        self.muted = not self.muted
        if not self.muted:
            self.play("on")


# --------------------------------------------------------------------------
#  Drawing helpers
# --------------------------------------------------------------------------
def load_fonts():
    return pygame.font.Font(None, 16), pygame.font.Font(None, 30)


def text(surf, font, s, x, y, color=WHITE, shadow=True, center=False):
    img = font.render(s, False, color)       # no antialiasing = crunchy pixels
    if center:
        x = x - img.get_width() // 2
    if shadow:
        surf.blit(font.render(s, False, BLACK), (x + 1, y + 1))
    surf.blit(img, (x, y))


def draw_title(surf, big, t, y=8):
    """PIXELVERSE in chunky multicolour letters that wave up and down."""
    letters = [big.render(ch, False, TITLE_COLORS[i % 4])
               for i, ch in enumerate(GAME_NAME)]
    dark = [big.render(ch, False, BLACK) for ch in GAME_NAME]
    total = sum(img.get_width() for img in letters) + len(letters)
    x = W // 2 - total // 2
    for i, img in enumerate(letters):
        yy = y + int(math.sin(t * 4 + i * 0.6) * 2)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (2, 2)):
            surf.blit(dark[i], (x + dx, yy + dy))
        surf.blit(img, (x, yy))
        x += img.get_width() + 1


def draw_cloud(surf, x, y):
    x, y = int(x), int(y)
    pygame.draw.rect(surf, WHITE, (x + 8, y, 16, 8))
    pygame.draw.rect(surf, WHITE, (x, y + 8, 40, 8))
    pygame.draw.rect(surf, WHITE, (x + 16, y + 4, 16, 8))
    pygame.draw.rect(surf, CLOUD_SHADE, (x, y + 16, 40, 2))


def draw_hill(surf, cx, base, rows):
    for r in range(rows):
        width = (rows - r) * 16
        pygame.draw.rect(surf, GREEN, (cx - width // 2, base - (r + 1) * 8, width, 8))
    pygame.draw.rect(surf, GREEN_DARK, (cx - 8, base - 24, 4, 4))
    pygame.draw.rect(surf, GREEN_DARK, (cx + 4, base - 16, 4, 4))


def draw_ground(surf, scroll):
    top = H - 32
    pygame.draw.rect(surf, BRICK, (0, top, W, 32))
    off = int(scroll) % 16
    for row in range(2):
        y = top + row * 16
        pygame.draw.line(surf, BRICK_LINE, (0, y), (W, y))
        shift = 8 if row else 0
        for x in range(-16, W + 16, 16):
            bx = x + shift - off
            pygame.draw.line(surf, BRICK_LINE, (bx, y), (bx, y + 15))
    pygame.draw.rect(surf, GREEN, (0, top - 2, W, 3))


def draw_pipe(surf, x, h):
    top = H - 32 - h
    pygame.draw.rect(surf, GREEN, (x, top, 32, 12))
    pygame.draw.rect(surf, GREEN, (x + 3, top + 12, 26, h - 12))
    pygame.draw.rect(surf, GREEN_DARK, (x, top, 32, 12), 1)
    pygame.draw.rect(surf, GREEN_DARK, (x + 3, top + 12, 26, h - 12), 1)
    pygame.draw.rect(surf, (140, 252, 140), (x + 5, top + 2, 3, 8))


def draw_q_block(surf, font, x, y, hot):
    pygame.draw.rect(surf, GOLD_DARK, (x - 1, y - 1, 18, 18))
    pygame.draw.rect(surf, GOLD, (x, y, 16, 16))
    for dx, dy in ((1, 1), (14, 1), (1, 14), (14, 14)):
        pygame.draw.rect(surf, GOLD_DARK, (x + dx, y + dy, 1, 1))
    text(surf, font, "?", x + 5, y + 3, WHITE if hot else GOLD_DARK, shadow=hot)


def draw_arrow(surf, x, y):
    pts = [(x, y), (x + 8, y + 5), (x, y + 10)]
    pygame.draw.polygon(surf, RED, pts)
    pygame.draw.polygon(surf, BLACK, pts, 1)


def draw_coin(surf, x, y, t):
    w = max(2, int(abs(math.cos(t * 5)) * 8))
    pygame.draw.ellipse(surf, GOLD, (x - w // 2, y, w, 12))
    pygame.draw.ellipse(surf, GOLD_DARK, (x - w // 2, y, w, 12), 1)


def draw_scene(canvas, t):
    """Sky, clouds, hills, pipe and scrolling bricks."""
    canvas.fill(SKY)
    for base_x, y in ((10, 20), (150, 46), (250, 14), (60, 150)):
        draw_cloud(canvas, (base_x + t * 8) % (W + 80) - 40, y)
    draw_hill(canvas, 40, H - 32, 4)
    draw_hill(canvas, 285, H - 32, 3)
    draw_pipe(canvas, 262, 40)
    draw_ground(canvas, t * 12)


def present(canvas, screen):
    pygame.transform.scale(canvas, screen.get_size(), screen)
    pygame.display.flip()


def item_rect(i):
    return pygame.Rect(ITEM_X - 6, ITEM_Y0 + i * ITEM_GAP - 3, 190, 20)


# --------------------------------------------------------------------------
#  Launching games
# --------------------------------------------------------------------------
def open_window():
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_caption(GAME_NAME)
    return pygame.display.set_mode((W * SCALE, H * SCALE))


def run_game(entry):
    """Run one game. Returns an error string, or None if all went well."""
    title, module, func = entry
    try:
        fn = None
        if func:
            mod = importlib.import_module(module)
            fn = getattr(mod, func, None)
        if callable(fn):
            fn()
        else:
            runpy.run_module(module, run_name="__main__")
    except SystemExit:
        pass                                   # game called sys.exit() - fine
    except ModuleNotFoundError as e:
        traceback.print_exc()
        return f"{title}: MISSING {e.name}"
    except Exception as e:                     # noqa: BLE001
        traceback.print_exc()
        return f"{title}: {type(e).__name__}"
    return None


def launch(entry, sfx):
    sfx.play("coin")
    pygame.time.wait(450)                      # let the coin sound finish
    pygame.display.quit()                      # clean slate for the game
    error = run_game(entry)
    screen = open_window()                     # back to the menu
    sfx.ensure()                               # a game may have shut audio down
    fonts = load_fonts()                       # ...and invalidated our fonts
    pygame.event.clear()
    return screen, fonts, error


def thank_you(screen, canvas, fonts, sfx):
    """'Thank you for playing!' screen shown when the launcher closes."""
    font, big = fonts
    sfx.play("bye")
    clock = pygame.time.Clock()
    start = pygame.time.get_ticks()
    while pygame.time.get_ticks() - start < 2600:
        t = (pygame.time.get_ticks() - start) / 1000.0
        for ev in pygame.event.get():
            if ev.type in (pygame.QUIT, pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                return
        draw_scene(canvas, t)
        draw_title(canvas, big, t, 14)
        bob = int(math.sin(t * 5) * 3)
        text(canvas, big, "THANK YOU", W // 2, 82 + bob, GOLD, center=True)
        text(canvas, big, "FOR PLAYING!", W // 2, 108 + bob, GOLD, center=True)
        for k, cx in enumerate((W // 2 - 70, W // 2, W // 2 + 70)):
            draw_coin(canvas, cx, 150, t + k * 0.25)
        text(canvas, font, "SEE YOU NEXT TIME!", W // 2, H - 22, WHITE, center=True)
        present(canvas, screen)
        clock.tick(FPS)


# --------------------------------------------------------------------------
#  Main menu
# --------------------------------------------------------------------------
def main():
    pygame.mixer.pre_init(RATE, -16, 1, 512)   # must come before pygame.init()
    pygame.init()
    screen = open_window()
    canvas = pygame.Surface((W, H))
    fonts = load_fonts()
    clock = pygame.time.Clock()
    sfx = Sfx()
    sfx.play("intro")

    selected = 0
    message, message_until = "", 0

    while True:
        t = pygame.time.get_ticks() / 1000.0
        start = None
        quit_now = False
        font, big = fonts

        # ---------------- input ----------------
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                quit_now = True
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    quit_now = True
                elif ev.key == pygame.K_m:
                    sfx.toggle()
                elif ev.key in (pygame.K_UP, pygame.K_w):
                    selected = (selected - 1) % len(GAMES)
                    sfx.play("move")
                elif ev.key in (pygame.K_DOWN, pygame.K_s):
                    selected = (selected + 1) % len(GAMES)
                    sfx.play("move")
                elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                    start = selected
                elif pygame.K_1 <= ev.key <= pygame.K_9:
                    n = ev.key - pygame.K_1
                    if n < len(GAMES):
                        selected = start = n
            elif ev.type == pygame.MOUSEMOTION:
                mx, my = ev.pos[0] // SCALE, ev.pos[1] // SCALE
                for i in range(len(GAMES)):
                    if item_rect(i).collidepoint(mx, my) and i != selected:
                        selected = i
                        sfx.play("move")
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                mx, my = ev.pos[0] // SCALE, ev.pos[1] // SCALE
                for i in range(len(GAMES)):
                    if item_rect(i).collidepoint(mx, my):
                        selected = start = i

        if quit_now:
            thank_you(screen, canvas, fonts, sfx)
            pygame.quit()
            return

        if start is not None:
            screen, fonts, err = launch(GAMES[start], sfx)
            if err:
                sfx.play("error")
                message, message_until = err, pygame.time.get_ticks() + 4000
            continue

        # ---------------- draw ----------------
        draw_scene(canvas, t)

        draw_title(canvas, big, t)
        text(canvas, font, "SELECT A GAME", W // 2, 38, WHITE, center=True)
        bob = int(math.sin(t * 3) * 2)
        draw_coin(canvas, W // 2 - 96, 12 + bob, t)
        draw_coin(canvas, W // 2 + 96, 12 + bob, t + 0.3)

        for i, (title, _, _) in enumerate(GAMES):
            y = ITEM_Y0 + i * ITEM_GAP
            hot = i == selected
            if hot:
                pygame.draw.rect(canvas, BLACK, item_rect(i), 1)
                draw_arrow(canvas, ITEM_X - 18, y + 3)
            jump = -abs(int(math.sin(t * 8) * 3)) if hot else 0
            draw_q_block(canvas, font, ITEM_X, y + jump, hot)
            text(canvas, font, f"{i + 1}", ITEM_X + 26, y + 3, GOLD if hot else WHITE)
            text(canvas, font, title, ITEM_X + 40, y + 3, GOLD if hot else WHITE)

        if message and pygame.time.get_ticks() < message_until:
            text(canvas, font, message, W // 2, H - 22, RED, center=True)
        elif int(t * 2) % 2 == 0:
            text(canvas, font, "PRESS ENTER", W // 2, H - 22, WHITE, center=True)
        label = "[M] SOUND OFF" if sfx.muted else "[M] SOUND ON"
        text(canvas, font, label, 6, H - 22, WHITE)

        present(canvas, screen)
        clock.tick(FPS)


if __name__ == "__main__":
    main()
