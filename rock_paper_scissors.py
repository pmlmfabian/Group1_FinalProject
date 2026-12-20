
import random
import tkinter as tk


def play_rps():

    # ---------- GAME SETTINGS ----------
    CHOICES = ["Rock", "Paper", "Scissors"]
    WINS = {"Rock": "Scissors", "Paper": "Rock", "Scissors": "Paper"}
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

    # ---------- WINDOW ----------
    window = tk.Tk()
    window.title("Rock, Paper, Scissor Sheeshhh")
    window.resizable(False, False)

    canvas = tk.Canvas(
        window,
        width=720,
        height=560,
        bg="#5C94FC",
        highlightthickness=0
    )
    canvas.pack()

    # ---------- DRAWING HELPERS ----------
    def draw_pixels(art, x, y, size, tag):
        """Draw pixel art on the canvas. size = how big each pixel is."""
        for row_num, row in enumerate(art):
            for col_num, letter in enumerate(row):
                if letter != ".":
                    canvas.create_rectangle(
                        x + col_num * size, y + row_num * size,
                        x + (col_num + 1) * size, y + (row_num + 1) * size,
                        fill=COLORS[letter], outline="", tags=tag
                    )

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

    def reset():
        score["mario"] = score["goomba"] = score["tie"] = 0
        show_score()
        show_start_screen()

    # ---------- BACKGROUND ----------
    # clouds
    draw_pixels(CLOUD, 40, 62, 4, "bg")
    draw_pixels(CLOUD, 610, 70, 4, "bg")

    # hills
    canvas.create_oval(-90, 360, 230, 600, fill="#00A800", outline="black", width=3)
    canvas.create_oval(500, 380, 820, 620, fill="#00A800", outline="black", width=3)
    canvas.create_oval(190, 410, 420, 600, fill="#58D854", outline="black", width=3)

    # warp pipes
    for px in (18, 638):
        canvas.create_rectangle(px + 6, 424, px + 58, 464, fill="#00A800", outline="black", width=3)
        canvas.create_rectangle(px, 400, px + 64, 424, fill="#58D854", outline="black", width=3)

    # brick ground (2 rows)
    for row in range(2):
        for col in range(15):
            draw_pixels(BRICK, col * 48, 464 + row * 48, 4, "ground")

    # title and characters
    write(360, 36, "ROCK, PAPER, SCISSOR", 28, "#FFD700")
    write(360, 72, "SHEESHHH", 20, "white")
    draw_pixels(MARIO, 60, 100, 8, "mario")
    draw_pixels(GOOMBA, 564, 100, 8, "goomba")
    write(108, 218, "MARIO", 14)
    write(612, 218, "GOOMBA", 14)

    # choice buttons (Rock, Paper, Scissors)
    for i, name in enumerate(CHOICES):
        x = 105 + i * 180
        y = 290
        canvas.create_rectangle(
            x, y, x + 150, y + 140,
            fill="#FCE4B0", outline="black", width=4, tags=name
        )
        art = PICTURES[name]
        draw_pixels(art, x + 39, y + 14 + (12 - len(art)) * 3, 6, name)
        canvas.create_text(
            x + 75, y + 118,
            text=name.upper(),
            font=("Courier", 14, "bold"),
            fill="black",
            tags=name
        )
        canvas.tag_bind(name, "<Button-1>", lambda event, n=name: play(n))

    # reset button
    for label, x, command in [("RESET", 10, reset)]:
        canvas.create_rectangle(
            x, 10, x + 100, 42,
            fill="#FCE4B0",
            outline="black",
            width=3,
            tags=label
        )
        canvas.create_text(
            x + 50, 26,
            text=label,
            font=("Courier", 12, "bold"),
            fill="black",
            tags=label
        )
        canvas.tag_bind(
            label,
            "<Button-1>",
            lambda event, c=command: c()
        )

    show_score()
    show_start_screen()
    window.mainloop()


if __name__ == "__main__":
    play_rps()
=======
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
