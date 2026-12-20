import math
import random
import tkinter as tk


def play_sky_pulse():
  WIDTH = 440
  HEIGHT = 640
  GROUND_HEIGHT = 76
  PLAY_HEIGHT = HEIGHT - GROUND_HEIGHT

  # Bird / Orb physics (restored to your preferred feel)
  BIRD_X = 115
  BIRD_RADIUS = 15
  GRAVITY = 0.42
  JUMP_VELOCITY = -7.6
  MAX_FALL_SPEED = 10.5

  # Pillar settings (vertical gap restored; horizontal spacing slightly wider in Lv. 1)
  PILLAR_WIDTH = 58
  BASE_GAP = 188
  MIN_GAP = 156
  BASE_SPEED = 3.1
  SPAWN_INTERVAL_MS = 1850

  # Pixel/Arcade font helper
  ARCADE_FONT = "Courier"

  state = {
      "bird_y": PLAY_HEIGHT * 0.45,
      "bird_vy": 0.0,
      "score": 0,
      "best_score": 0,
      "pillars": [],
      "clouds": [
          {"x": 75.0, "y": 105.0, "scale": 1.0, "speed": 0.42},
          {"x": 255.0, "y": 165.0, "scale": 0.85, "speed": 0.30},
          {"x": 385.0, "y": 85.0, "scale": 1.15, "speed": 0.50},
      ],
      "ground_offset": 0.0,
      "started": False,
      "game_over": False,
      "paused": False,
      "spawn_job": None,
      "loop_job": None,
  }

  root = tk.Tk()
  root.title("Sky Bird Rush")
  root.resizable(False, False)
  root.configure(bg="#0B3B3C")

  canvas = tk.Canvas(
      root, width=WIDTH, height=HEIGHT, bg="#0B3B3C", highlightthickness=0
  )
  canvas.pack()

  def cancel_jobs():
    if state["loop_job"] is not None:
      root.after_cancel(state["loop_job"])
      state["loop_job"] = None
    if state["spawn_job"] is not None:
      root.after_cancel(state["spawn_job"])
      state["spawn_job"] = None

  def reset_game(event=None):
    cancel_jobs()
    state["bird_y"] = PLAY_HEIGHT * 0.45
    state["bird_vy"] = 0.0
    state["score"] = 0
    state["pillars"].clear()
    state["ground_offset"] = 0.0
    state["started"] = False
    state["game_over"] = False
    state["paused"] = False
    state["spawn_job"] = root.after(SPAWN_INTERVAL_MS, spawn_pillar)
    state["loop_job"] = root.after(16, game_loop)

  def flap(event=None):
    if state["paused"]:
      return
    if state["game_over"]:
      reset_game()
      return
    if not state["started"]:
      state["started"] = True
    state["bird_vy"] = JUMP_VELOCITY

  def toggle_pause(event=None):
    if not state["started"] or state["game_over"]:
      return
    state["paused"] = not state["paused"]

  def get_stage_index():
    # Changes every 20 towers passed
    return state["score"] // 20

  def spawn_pillar():
    if state["started"] and not state["game_over"] and not state["paused"]:
      # Ensure enough horizontal distance from the last pillar so Lv. 1 isn't cramped
      min_horizontal_gap = 215 if get_stage_index() == 0 else 175
      can_spawn = True
      if state["pillars"]:
        last_x = state["pillars"][-1]["x"]
        if (WIDTH + 20) - last_x < min_horizontal_gap:
          can_spawn = False

      if can_spawn:
        current_gap = max(MIN_GAP, BASE_GAP - (state["score"] * 1))
        margin = 60
        min_center = margin + current_gap // 2
        max_center = PLAY_HEIGHT - margin - current_gap // 2
        gap_y = random.randint(min_center, max_center)

        state["pillars"].append({
            "x": float(WIDTH + 20),
            "gap_y": float(gap_y),
            "gap_size": current_gap,
            "passed": False,
            "drift_dir": random.choice([-0.35, 0.0, 0.35])
            if state["score"] >= 5
            else 0.0,
        })

    interval = max(1200, SPAWN_INTERVAL_MS - (state["score"] * 15))
    state["spawn_job"] = root.after(interval, spawn_pillar)

  def circle_rect_collide(cx, cy, r, rx1, ry1, rx2, ry2):
    closest_x = max(rx1, min(cx, rx2))
    closest_y = max(ry1, min(cy, ry2))
    dx = cx - closest_x
    dy = cy - closest_y
    return (dx * dx + dy * dy) < (r * r)

  def update_game():
    speed = BASE_SPEED + min(2.4, state["score"] * 0.08)

    for cloud in state["clouds"]:
      cloud["x"] -= cloud["speed"] * (1.0 if state["started"] else 0.5)
      if cloud["x"] < -75:
        cloud["x"] = WIDTH + 65
        cloud["y"] = random.randint(65, 195)

    state["ground_offset"] = (state["ground_offset"] + speed) % 32

    if not state["started"] or state["game_over"] or state["paused"]:
      return

    state["bird_vy"] = min(MAX_FALL_SPEED, state["bird_vy"] + GRAVITY)
    state["bird_y"] += state["bird_vy"]

    if state["bird_y"] - BIRD_RADIUS < 8:
      state["bird_y"] = 8 + BIRD_RADIUS
      state["bird_vy"] = 0.0

    if state["bird_y"] + BIRD_RADIUS >= PLAY_HEIGHT:
      state["bird_y"] = PLAY_HEIGHT - BIRD_RADIUS
      state["game_over"] = True
      state["best_score"] = max(state["best_score"], state["score"])
      return

    remaining_pillars = []
    for p in state["pillars"]:
      p["x"] -= speed

      if p["drift_dir"] != 0.0:
        p["gap_y"] += p["drift_dir"]
        half_gap = p["gap_size"] / 2
        if p["gap_y"] - half_gap < 50 or p["gap_y"] + half_gap > PLAY_HEIGHT - 50:
          p["drift_dir"] *= -1

      top_bottom_y = p["gap_y"] - p["gap_size"] / 2
      bottom_top_y = p["gap_y"] + p["gap_size"] / 2

      px1 = p["x"]
      px2 = p["x"] + PILLAR_WIDTH

      hit_top = circle_rect_collide(
          BIRD_X, state["bird_y"], BIRD_RADIUS, px1, 0, px2, top_bottom_y
      )
      hit_bottom = circle_rect_collide(
          BIRD_X,
          state["bird_y"],
          BIRD_RADIUS,
          px1,
          bottom_top_y,
          px2,
          PLAY_HEIGHT,
      )

      if hit_top or hit_bottom:
        state["game_over"] = True
        state["best_score"] = max(state["best_score"], state["score"])
        return

      if not p["passed"] and px2 < BIRD_X:
        p["passed"] = True
        state["score"] += 1

      if px2 > -30:
        remaining_pillars.append(p)

    state["pillars"] = remaining_pillars

  def draw_stage1_ruins_bg():
    canvas.create_rectangle(
        0, 0, WIDTH, PLAY_HEIGHT * 0.55, fill="#0B3E47", outline=""
    )
    canvas.create_rectangle(
        0, PLAY_HEIGHT * 0.55, WIDTH, PLAY_HEIGHT, fill="#116466", outline=""
    )

    canvas.create_oval(
        105, 85, 225, 205, fill="#17A2B8", outline="#48CAE4", width=2
    )
    canvas.create_oval(125, 105, 205, 185, fill="#48CAE4", outline="")

    canvas.create_polygon(
        55,
        PLAY_HEIGHT,
        130,
        245,
        205,
        PLAY_HEIGHT,
        fill="#0D4B54",
        outline="",
    )
    canvas.create_polygon(
        230,
        PLAY_HEIGHT,
        310,
        270,
        390,
        PLAY_HEIGHT,
        fill="#0A3942",
        outline="",
    )

    canvas.create_rectangle(0, 55, 42, PLAY_HEIGHT, fill="#197268", outline="")
    canvas.create_oval(10, 95, 22, 107, fill="#082826", outline="")
    canvas.create_oval(25, 95, 37, 107, fill="#082826", outline="")

    canvas.create_rectangle(
        WIDTH - 42, 70, WIDTH, PLAY_HEIGHT, fill="#197268", outline=""
    )
    canvas.create_oval(
        WIDTH - 34, 110, WIDTH - 22, 122, fill="#082826", outline=""
    )
    canvas.create_oval(
        WIDTH - 19, 110, WIDTH - 7, 122, fill="#082826", outline=""
    )

    for vx in (95, 275, 345):
      canvas.create_line(vx, 0, vx, 75, fill="#2A9D8F", width=2)
      canvas.create_oval(
          vx - 4, 72, vx + 4, 82, fill="#FF9F1C", outline="#FFE66D"
      )

  def draw_stage2_city_bg():
    canvas.create_rectangle(
        0, 0, WIDTH, PLAY_HEIGHT * 0.45, fill="#1E96FC", outline=""
    )
    canvas.create_rectangle(
        0, PLAY_HEIGHT * 0.45, WIDTH, PLAY_HEIGHT * 0.78, fill="#48CAE4", outline=""
    )
    canvas.create_rectangle(
        0, PLAY_HEIGHT * 0.78, WIDTH, PLAY_HEIGHT, fill="#90E0EF", outline=""
    )

    for c in state["clouds"]:
      cx, cy, s = c["x"], c["y"], c["scale"]
      canvas.create_oval(
          cx - 26 * s,
          cy - 8 * s,
          cx + 26 * s,
          cy + 14 * s,
          fill="#FFFFFF",
          outline="",
      )
      canvas.create_oval(
          cx - 14 * s,
          cy - 18 * s,
          cx + 12 * s,
          cy + 8 * s,
          fill="#FFFFFF",
          outline="",
      )

    buildings = [
        (25, 235, 78, PLAY_HEIGHT, "#FFB703", "#B5651D"),
        (82, 195, 135, PLAY_HEIGHT, "#1D7874", "#0E4D4A"),
        (125, 255, 185, PLAY_HEIGHT, "#E63946", "#8D1B24"),
        (265, 215, 325, PLAY_HEIGHT, "#FB8500", "#9C4A00"),
        (315, 180, 375, PLAY_HEIGHT, "#E85D04", "#8C2F00"),
        (360, 225, 425, PLAY_HEIGHT, "#0096C7", "#023E8A"),
    ]
    for x1, y1, x2, y2, body_col, win_col in buildings:
      canvas.create_rectangle(x1, y1, x2, y2, fill=body_col, outline="")
      wy = y1 + 16
      while wy < y2 - 85:
        wx = x1 + 10
        while wx < x2 - 12:
          canvas.create_rectangle(
              wx, wy, wx + 7, wy + 12, fill=win_col, outline=""
          )
          wx += 15
        wy += 24

    canvas.create_oval(
        -55,
        PLAY_HEIGHT - 105,
        220,
        PLAY_HEIGHT + 55,
        fill="#55A630",
        outline="",
    )
    canvas.create_oval(
        155,
        PLAY_HEIGHT - 95,
        WIDTH + 75,
        PLAY_HEIGHT + 65,
        fill="#70B82C",
        outline="",
    )

    for tx, ty, canopy_col in [
        (78, PLAY_HEIGHT - 42, "#D95D39"),
        (215, PLAY_HEIGHT - 55, "#2B9348"),
        (345, PLAY_HEIGHT - 44, "#E9C46A"),
    ]:
      canvas.create_rectangle(
          tx - 4, ty, tx + 4, PLAY_HEIGHT - 12, fill="#6F4518", outline=""
      )
      canvas.create_oval(
          tx - 18, ty - 22, tx + 18, ty + 8, fill=canopy_col, outline=""
      )

  def draw_background():
    bg_mode = get_stage_index() % 2
    if bg_mode == 0:
      draw_stage1_ruins_bg()
    else:
      draw_stage2_city_bg()

  def draw_pillars():
    pipe_styles = [
        {
            "body": "#F4A261",
            "cap": "#FFB703",
            "border": "#5C2C06",
            "highlight": "#FFE8A3",
        },
        {
            "body": "#2A9D8F",
            "cap": "#2EC4B6",
            "border": "#0D3B38",
            "highlight": "#9BF6FF",
        },
        {
            "body": "#E63946",
            "cap": "#FF595E",
            "border": "#3D0814",
            "highlight": "#FFB3C1",
        },
        {
            "body": "#00B4D8",
            "cap": "#48CAE4",
            "border": "#032B44",
            "highlight": "#CAF0F8",
        },
    ]
    style = pipe_styles[get_stage_index() % len(pipe_styles)]

    for p in state["pillars"]:
      x1 = p["x"]
      x2 = p["x"] + PILLAR_WIDTH
      top_end = p["gap_y"] - p["gap_size"] / 2
      bottom_start = p["gap_y"] + p["gap_size"] / 2

      if top_end > 0:
        canvas.create_rectangle(
            x1, 0, x2, top_end, fill=style["body"], outline=style["border"], width=2
        )
        canvas.create_rectangle(
            x1 + 7, 0, x1 + 14, top_end, fill=style["highlight"], outline=""
        )
        canvas.create_rectangle(
            x1 - 5,
            max(0, top_end - 22),
            x2 + 5,
            top_end,
            fill=style["cap"],
            outline=style["border"],
            width=2,
        )

      if bottom_start < PLAY_HEIGHT:
        canvas.create_rectangle(
            x1,
            bottom_start,
            x2,
            PLAY_HEIGHT,
            fill=style["body"],
            outline=style["border"],
            width=2,
        )
        canvas.create_rectangle(
            x1 + 7,
            bottom_start,
            x1 + 14,
            PLAY_HEIGHT,
            fill=style["highlight"],
            outline="",
        )
        canvas.create_rectangle(
            x1 - 5,
            bottom_start,
            x2 + 5,
            min(PLAY_HEIGHT, bottom_start + 22),
            fill=style["cap"],
            outline=style["border"],
            width=2,
        )

  def draw_ground():
    bg_mode = get_stage_index() % 2
    if bg_mode == 0:
      turf_col, soil_col, stripe_col = "#2A9D8F", "#1B263B", "#52B788"
    else:
      turf_col, soil_col, stripe_col = "#55A630", "#7F4F24", "#AACC00"

    canvas.create_rectangle(
        0, PLAY_HEIGHT, WIDTH, PLAY_HEIGHT + 24, fill=turf_col, outline=""
    )
    canvas.create_rectangle(
        0, PLAY_HEIGHT + 24, WIDTH, HEIGHT, fill=soil_col, outline=""
    )
    canvas.create_line(
        0, PLAY_HEIGHT, WIDTH, PLAY_HEIGHT, fill="#1B1B1E", width=3
    )

    offset = state["ground_offset"]
    x = -32 - offset
    while x < WIDTH + 32:
      canvas.create_polygon(
          x,
          PLAY_HEIGHT + 4,
          x + 16,
          PLAY_HEIGHT + 4,
          x + 6,
          PLAY_HEIGHT + 20,
          x - 10,
          PLAY_HEIGHT + 20,
          fill=stripe_col,
          outline="",
      )
      x += 32

    canvas.create_text(
        WIDTH // 2,
        HEIGHT - 20,
        text="SPACE / CLICK: FLAP   P: PAUSE   R: RESTART",
        fill="#FFFFFF",
        font=(ARCADE_FONT, 8, "bold"),
    )

  def draw_bird():
    by = state["bird_y"]
    r = BIRD_RADIUS

    canvas.create_oval(
        BIRD_X - r,
        by - r,
        BIRD_X + r,
        by + r,
        fill="#FFB703",
        outline="#1B1B1E",
        width=2,
    )
    wing_y = -2 if state["bird_vy"] < 0 else 2
    canvas.create_oval(
        BIRD_X - r * 0.55,
        by + wing_y - 4,
        BIRD_X + r * 0.1,
        by + wing_y + 5,
        fill="#FB8500",
        outline="#1B1B1E",
        width=1,
    )
    canvas.create_oval(
        BIRD_X + 3, by - 5, BIRD_X + 8, by, fill="#FFFFFF", outline="#1B1B1E"
    )
    canvas.create_oval(
        BIRD_X + 5, by - 4, BIRD_X + 8, by - 1, fill="#1B1B1E", outline=""
    )
    canvas.create_polygon(
        BIRD_X + r - 1,
        by - 2,
        BIRD_X + r + 8,
        by + 2,
        BIRD_X + r - 1,
        by + 6,
        fill="#FF595E",
        outline="#1B1B1E",
    )

  def draw_outlined_arcade_text(
      x, y, text, fill="#FFB703", outline="#1B1B1E", size=18
  ):
    font_spec = (ARCADE_FONT, size, "bold")
    for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2), (2, 2)]:
      canvas.create_text(
          x + dx, y + dy, text=text, fill=outline, font=font_spec
      )
    canvas.create_text(x, y, text=text, fill=fill, font=font_spec)

  def draw_hud_and_overlays():
    stage_num = get_stage_index() + 1

    canvas.create_rectangle(
        16, 12, WIDTH - 16, 54, fill="#1B1B1E", outline="#FFB703", width=2
    )
    canvas.create_text(
        28,
        33,
        text=f"SCORE:{state['score']}",
        anchor="w",
        fill="#FFFFFF",
        font=(ARCADE_FONT, 11, "bold"),
    )
    canvas.create_text(
        WIDTH // 2,
        33,
        text=f"LV.{stage_num}",
        anchor="center",
        fill="#72EFDD",
        font=(ARCADE_FONT, 10, "bold"),
    )
    canvas.create_text(
        WIDTH - 28,
        33,
        text=f"BEST:{state['best_score']}",
        anchor="e",
        fill="#FFB703",
        font=(ARCADE_FONT, 11, "bold"),
    )

    if not state["started"] and not state["game_over"]:
      draw_outlined_arcade_text(
          WIDTH // 2,
          145,
          str(state["score"]),
          fill="#FFFFFF",
          outline="#1B1B1E",
          size=24,
      )
      draw_outlined_arcade_text(
          WIDTH // 2,
          235,
          "GET READY",
          fill="#FFB703",
          outline="#1B1B1E",
          size=22,
      )
      canvas.create_rectangle(
          54,
          275,
          WIDTH - 54,
          355,
          fill="#1B1B1E",
          outline="#FFFFFF",
          width=2,
      )
      canvas.create_text(
          WIDTH // 2,
          302,
          text="SKY BIRD RUSH",
          fill="#FFB703",
          font=(ARCADE_FONT, 12, "bold"),
      )
      canvas.create_text(
          WIDTH // 2,
          330,
          text="TAP / SPACE TO FLAP",
          fill="#FFFFFF",
          font=(ARCADE_FONT, 9, "bold"),
      )

    if state["paused"]:
      canvas.create_rectangle(
          75,
          240,
          WIDTH - 75,
          335,
          fill="#1B1B1E",
          outline="#FFB703",
          width=2,
      )
      draw_outlined_arcade_text(
          WIDTH // 2,
          272,
          "PAUSED",
          fill="#FFB703",
          outline="#000000",
          size=16,
      )
      canvas.create_text(
          WIDTH // 2,
          308,
          text="PRESS P TO RESUME",
          fill="#FFFFFF",
          font=(ARCADE_FONT, 9, "bold"),
      )

    if state["game_over"]:
      canvas.create_rectangle(
          52,
          205,
          WIDTH - 52,
          380,
          fill="#1B1B1E",
          outline="#FF595E",
          width=2,
      )
      draw_outlined_arcade_text(
          WIDTH // 2,
          242,
          "GAME OVER",
          fill="#FF595E",
          outline="#000000",
          size=17,
      )
      canvas.create_text(
          WIDTH // 2,
          285,
          text=f"SCORE: {state['score']}   BEST: {state['best_score']}",
          fill="#FFFFFF",
          font=(ARCADE_FONT, 10, "bold"),
      )
      canvas.create_text(
          WIDTH // 2,
          315,
          text=f"REACHED LV.{stage_num}",
          fill="#72EFDD",
          font=(ARCADE_FONT, 9, "bold"),
      )
      canvas.create_text(
          WIDTH // 2,
          350,
          text="CLICK OR PRESS R TO RETRY",
          fill="#FFB703",
          font=(ARCADE_FONT, 9, "bold"),
      )

  def render():
    canvas.delete("all")
    draw_background()
    draw_pillars()
    draw_ground()
    draw_bird()
    draw_hud_and_overlays()

  def on_close():
    cancel_jobs()
    root.destroy()

  canvas.bind("<Button-1>", flap)
  root.bind("<space>", flap)
  root.bind("<Up>", flap)
  root.bind("<p>", toggle_pause)
  root.bind("<P>", toggle_pause)
  root.bind("<r>", reset_game)
  root.bind("<R>", reset_game)
  root.protocol("WM_DELETE_WINDOW", on_close)

  def game_loop():
    update_game()
    render()
    state["loop_job"] = root.after(16, game_loop)

  state["spawn_job"] = root.after(SPAWN_INTERVAL_MS, spawn_pillar)
  game_loop()
  root.mainloop()


if __name__ == "__main__":
  play_sky_pulse()