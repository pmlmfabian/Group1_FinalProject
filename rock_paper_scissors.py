pdimport random
import tkinter as tk

# ---------- GAME SETTINGS ----------
CHOICES = ["Rock", "Paper", "Scissors"]
WINS = {"Rock": "Scissors", "Paper": "Rock", "Scissors": "Paper"}  # key beats value
score = {"mario": 0, "goomba": 0, "tie": 0}

# ---------- PIXEL ART ----------
# every letter is one pixel, "." is empty
COLORS = {
    "r": "#E52521", "b": "#2038EC", "n": "#8B4513", "s": "#FFCC99",
    "y": "#FFD700", "g": "#00A800", "w": "#FFFFFF", "k": "#000000",
    "o": "#C84C0C", "t": "#F8D8A8",
    "a": "#9A9A9A", "d": "#4A4A4A", "l": "#D8D8D8",
}

row_a = "ooooo" + "k" + "ooooo" + "k"
row_b = "oo" + "k" + "ooooo" + "k" + "ooo"
line = "k" * 12
BRICK = [line, row_a, row_a, row_a, line, row_b, row_b, row_b, line, row_a, row_a, line]

CLOUD = [
    "....wwww....",
    "..wwwwwwww..",
    ".wwwwwwwwww.",
    "wwwkwwwwkwww",
    "wwwwwwwwwwww",
    ".wwwwwwwwww.",
]

ROCK = [
    "............",
    "....dddd....",
    "..ddaaaadd..",
    ".daalllaaad.",
    ".dalllaaaaad",
    "daaaaaaaaaad",
    "daaaaaadaaad",
    "daaaaaaaaaad",
    ".daaaaaaaad.",
    ".ddaaaaaadd.",
    "..dddddddd..",
    "............",
]

PAPER = [
    ".dddddddddd.",
    ".dwwwwwwwwd.",
    ".dwbbbbbbwd.",
    ".dwwwwwwwwd.",
    ".dwbbbbbbwd.",
    ".dwwwwwwwwd.",
    ".dwbbbbbbwd.",
    ".dwwwwwwwwd.",
    ".dwbbbbwwwd.",
    ".dwwwwwwwwd.",
    ".dwwwwwwwwd.",
    ".dddddddddd.",
]

SCISSORS = [
    "..aa....aa..",
    "..aa....aa..",
    "...aa..aa...",
    "...aa..aa...",
    "....aaaa....",
    ".....dd.....",
    "....aaaa....",
    "...aa..aa...",
    ".rrrr..rrrr.",
    ".r..r..r..r.",
    ".r..r..r..r.",
    ".rrrr..rrrr.",
]

MARIO = [
    "...rrrrr....",
    "..rrrrrrrrr.",
    "..nnsssns...",
    ".nsnsssnsss.",
    ".nsnnsssnsss",
    ".nnssssnnnn.",
    "...ssssssss.",
    "..rrbrrr....",
    ".rrrbrrbrrr.",
    "rrrrbbbbrrrr",
    "ssrbybbybrss",
    "sssbbbbbbsss",
]

GOOMBA = [
    "....nnnn....",
    "...nnnnnn...",
    "..nnnnnnnn..",
    ".nnwwnnwwnn.",
    ".nnwknnkwnn.",
    "nnnnnnnnnnnn",
    "nnnnnnnnnnnn",
    ".nnnnnnnnnn.",
    "..tttttttt..",
    "..tttttttt..",
    ".kkk.tt.kkk.",
    "kkkkk..kkkkk",
]

PICTURES = {"Rock": ROCK, "Paper": PAPER, "Scissors": SCISSORS}


# ---------- DRAWING HELPERS ----------
def draw_pixels(art, x, y, size, tag):
    """Draw pixel art on the canvas. size = how big each pixel is."""
    for row_num, row in enumerate(art):
        for col_num, letter in enumerate(row):
            if letter != ".":
                canvas.create_rectangle(
                    x + col_num * size, y + row_num * size,
                    x + (col_num + 1) * size, y + (row_num + 1) * size,
                    fill=COLORS[letter], outline="", tags=tag)


def write(x, y, words, size=16, color="white", tag=""):
    """Write text with a black shadow so it looks retro."""
    font = ("Courier", size, "bold")
    canvas.create_text(x + 2, y + 2, text=words, font=font, fill="black", tags=tag)
    canvas.create_text(x, y, text=words, font=font, fill=color, tags=tag)


def bounce(tag, step=0):
    """Make a character hop up and down."""
    moves = [-10] * 4 + [10] * 4
    if step < len(moves):
        canvas.move(tag, 0, moves[step])
        window.after(25, bounce, tag, step + 1)


def show_score():
    canvas.delete("score")
    text = f"MARIO {score['mario']}   TIE {score['tie']}   GOOMBA {score['goomba']}"
    write(360, 268, text, 15, "#FFD700", "score")


def show_start_screen():
    canvas.delete("round")
    write(246, 130, "?", 48, tag="round")
    write(360, 130, "VS", 24, "#FFD700", "round")
    write(474, 130, "?", 48, tag="round")
    write(360, 235, "Pick one, idol!", 13, tag="round")


# ---------- GAME LOGIC ----------
def play(user):
    computer = random.choice(CHOICES)

    # show what each side picked
    canvas.delete("round")
    draw_pixels(PICTURES[user], 210, 100, 6, "round")
    draw_pixels(PICTURES[computer], 438, 100, 6, "round")
    write(246, 190, user.upper(), 12, tag="round")
    write(474, 190, computer.upper(), 12, tag="round")
    write(360, 140, "VS", 24, "#FFD700", "round")

    # who won?
    if user == computer:
        score["tie"] += 1
        message, color = "Tie kayo idol!", "white"
    elif WINS[user] == computer:
        score["mario"] += 1
        message, color = "Panalo, napaka-angas!", "#FFD700"
        bounce("mario")
    else:
        score["goomba"] += 1
        message, color = "Talo, aray ko poh!", "#FF5050"
        bounce("goomba")

    write(360, 235, message, 22, color, "round")
    show_score()