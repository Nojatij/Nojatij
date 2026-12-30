#!/usr/bin/env python3
"""Gantry-4 (Connect Four vs Bot) — full-width Swiss editorial game for GitHub profile README.

Replaces fragile HTML <table> layouts with:
  1. Single full-width board SVG (`assets/c4-board{,-ru}-{dark,light}.svg`, 1200x390)
     — zero shrink-wrapping on live github.com!
  2. Clean centered row of 7 clickable column drop buttons (`assets/c4-col-{0..6}-{dark,light}.svg`)
     + clickable reset button (`assets/c4-reset{,-ru}-{dark,light}.svg`) inside pure `<p align="center">`.
Triggered by GitHub Issues titled `c4:col:0`..`c4:col:6` or `c4:reset`.
"""

from __future__ import annotations

import html
import json
import os
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DATA = ROOT / "data"
STATE_FILE = DATA / "c4_state.json"

OWNER = os.environ.get("GITHUB_REPOSITORY_OWNER", "Nojatij")
REPO = os.environ.get("GITHUB_REPOSITORY", f"{OWNER}/{OWNER}")

ROWS = 6
COLS = 7

THEMES = {
    "dark": {
        "bg": "#0d1117", "panel": "#141a22", "slot": "#0a0e14",
        "rule": "#272e37", "rule_strong": "#3d4652",
        "ink": "#edf0f3", "ink2": "#a3acb6", "ink3": "#848d97",
        "accent": "#ea5a36", "disc_p": "#edf0f3", "disc_b": "#ea5a36",
    },
    "light": {
        "bg": "#ffffff", "panel": "#f3f5f8", "slot": "#e6eaf0",
        "rule": "#dfe4ea", "rule_strong": "#adb6c0",
        "ink": "#14171a", "ink2": "#4a535d", "ink3": "#636c76",
        "accent": "#d44420", "disc_p": "#14171a", "disc_b": "#d44420",
    },
}

FONT_SANS = "'Helvetica Neue', 'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, Arial, sans-serif"
FONT_MONO = "'IBM Plex Mono', 'SFMono-Regular', ui-monospace, 'Cascadia Mono', Menlo, Consolas, monospace"


def default_state() -> dict:
    return {
        "grid": [["" for _ in range(COLS)] for _ in range(ROWS)],
        "status": "playing",  # playing | p_won | b_won | draw
        "win_cells": [],
        "player_wins": 0,
        "bot_wins": 0,
        "draws": 0,
        "last_player": "—",
        "last_col": None,
        "history": [],
        "game_number": 1,
    }


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8-sig"))
    return default_state()


def save_state(state: dict) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def drop_row(grid: list[list[str]], col: int) -> int | None:
    if not (0 <= col < COLS):
        return None
    for r in range(ROWS - 1, -1, -1):
        if grid[r][col] == "":
            return r
    return None


def find_win(grid: list[list[str]]) -> tuple[str | None, list[list[int]]]:
    dirs = [(0, 1), (1, 0), (1, 1), (1, -1)]
    for r in range(ROWS):
        for c in range(COLS):
            piece = grid[r][c]
            if not piece:
                continue
            for dr, dc in dirs:
                cells = [[r + k * dr, c + k * dc] for k in range(4)]
                if all(0 <= rr < ROWS and 0 <= cc < COLS and grid[rr][cc] == piece for rr, cc in cells):
                    return piece, cells
    if all(grid[0][c] != "" for c in range(COLS)):
        return "draw", []
    return None, []


def score_window(win: list[str], piece: str) -> int:
    opp = "P" if piece == "B" else "B"
    p_cnt = win.count(piece)
    o_cnt = win.count(opp)
    e_cnt = win.count("")
    if p_cnt == 4:
        return 1000
    if p_cnt == 3 and e_cnt == 1:
        return 12
    if p_cnt == 2 and e_cnt == 2:
        return 4
    if o_cnt == 3 and e_cnt == 1:
        return -15
    return 0


def eval_grid(grid: list[list[str]], piece: str) -> int:
    score = 0
    center = [grid[r][COLS // 2] for r in range(ROWS)]
    score += center.count(piece) * 6
    for r in range(ROWS):
        for c in range(COLS - 3):
            score += score_window([grid[r][c + i] for i in range(4)], piece)
    for c in range(COLS):
        for r in range(ROWS - 3):
            score += score_window([grid[r + i][c] for i in range(4)], piece)
    for r in range(ROWS - 3):
        for c in range(COLS - 3):
            score += score_window([grid[r + i][c + i] for i in range(4)], piece)
            score += score_window([grid[r + 3 - i][c + i] for i in range(4)], piece)
    return score


def valid_cols(grid: list[list[str]]) -> list[int]:
    return [c for c in range(COLS) if grid[0][c] == ""]


def alphabeta(grid: list[list[str]], depth: int, alpha: int, beta: int, maximizing: bool) -> tuple[int | None, int]:
    winner, _ = find_win(grid)
    if winner == "B":
        return None, 100000 + depth
    if winner == "P":
        return None, -100000 - depth
    vcols = valid_cols(grid)
    if winner == "draw" or not vcols or depth == 0:
        return None, eval_grid(grid, "B")

    if maximizing:
        best_val = -10**9
        best_col = random.choice(vcols)
        for c in vcols:
            r = drop_row(grid, c)
            grid[r][c] = "B"
            _, val = alphabeta(grid, depth - 1, alpha, beta, False)
            grid[r][c] = ""
            if val > best_val:
                best_val = val
                best_col = c
            alpha = max(alpha, val)
            if alpha >= beta:
                break
        return best_col, best_val
    else:
        best_val = 10**9
        best_col = random.choice(vcols)
        for c in vcols:
            r = drop_row(grid, c)
            grid[r][c] = "P"
            _, val = alphabeta(grid, depth - 1, alpha, beta, True)
            grid[r][c] = ""
            if val < best_val:
                best_val = val
                best_col = c
            beta = min(beta, val)
            if alpha >= beta:
                break
        return best_col, best_val


def pick_bot_col(grid: list[list[str]]) -> int | None:
    vcols = valid_cols(grid)
    if not vcols:
        return None
    # Check immediate win or immediate block first so bot feels smart yet beatable
    for c in vcols:
        r = drop_row(grid, c)
        grid[r][c] = "B"
        if find_win(grid)[0] == "B":
            grid[r][c] = ""
            return c
        grid[r][c] = ""
    for c in vcols:
        r = drop_row(grid, c)
        grid[r][c] = "P"
        if find_win(grid)[0] == "P":
            grid[r][c] = ""
            return c
        grid[r][c] = ""
    # 20% chance of relaxed move so humans can actually win sometimes
    if random.random() < 0.20:
        return random.choice(vcols)
    col, _ = alphabeta(grid, 3, -10**9, 10**9, True)
    return col if col is not None else random.choice(vcols)


def apply_command(state: dict, title: str, actor: str) -> str:
    safe_actor = re.sub(r"[^a-zA-Z0-9_-]", "", actor or "visitor")[:20] or "visitor"
    t = (title or "").strip().lower()

    if t == "c4:reset":
        state["grid"] = [["" for _ in range(COLS)] for _ in range(ROWS)]
        state["status"] = "playing"
        state["win_cells"] = []
        state["last_player"] = f"@{safe_actor}"
        state["last_col"] = None
        state["game_number"] = int(state.get("game_number", 1)) + 1
        return f"Board reset by @{safe_actor}. Game #{state['game_number']} started."

    m = re.fullmatch(r"c4:col:([0-6])", t)
    if not m:
        return "Ignored: unrecognized command."
    col = int(m.group(1))
    if state["status"] != "playing":
        return "Round finished — click Reset to start a new game."
    row = drop_row(state["grid"], col)
    if row is None:
        return f"Column {col + 1} is full! Pick another column."

    state["grid"][row][col] = "P"
    state["last_player"] = f"@{safe_actor}"
    state["last_col"] = col
    state["history"] = ([{"who": f"@{safe_actor}", "col": col + 1, "side": "P"}] + state.get("history", []))[:6]

    winner, cells = find_win(state["grid"])
    if winner == "P":
        state["status"] = "p_won"
        state["win_cells"] = cells
        state["player_wins"] = int(state.get("player_wins", 0)) + 1
        return f"@{safe_actor} dropped in column {col + 1} and **connected four**! Players win."
    if winner == "draw":
        state["status"] = "draw"
        state["draws"] = int(state.get("draws", 0)) + 1
        return f"@{safe_actor} dropped in column {col + 1}. Board full — draw!"

    bcol = pick_bot_col(state["grid"])
    if bcol is not None:
        brow = drop_row(state["grid"], bcol)
        state["grid"][brow][bcol] = "B"
        state["last_col"] = bcol
        state["history"] = ([{"who": "bot", "col": bcol + 1, "side": "B"}] + state.get("history", []))[:6]
        winner, cells = find_win(state["grid"])
        if winner == "B":
            state["status"] = "b_won"
            state["win_cells"] = cells
            state["bot_wins"] = int(state.get("bot_wins", 0)) + 1
            return f"@{safe_actor} → col {col + 1}. Bot → col {bcol + 1} and connected four."
        if winner == "draw":
            state["status"] = "draw"
            state["draws"] = int(state.get("draws", 0)) + 1
            return f"@{safe_actor} → col {col + 1}. Bot → col {bcol + 1}. Draw!"
        return f"@{safe_actor} → col {col + 1}. Bot replied → col {bcol + 1}. Your turn!"

    return f"@{safe_actor} → col {col + 1}."


def render_board_svg(state: dict, theme_name: str, lang: str) -> str:
    """Single full-width 1200x390 Connect Four board + gantry head + scoreboard."""
    t = THEMES[theme_name]
    grid = state["grid"]
    win_set = {(r, c) for r, c in state.get("win_cells", [])}

    # Left: 7x6 board anchored flush to x=0..560 (with overhead gantry rail!)
    cell = 66.0
    gap = 10.0
    board_w = COLS * cell + (COLS - 1) * gap + 36  # 558px
    board_h = ROWS * cell + (ROWS - 1) * gap + 32  # 478? Too tall -> tune compact!
    cell = 44.0
    gap = 8.0
    pad_x, pad_y = 20.0, 18.0
    board_w = COLS * cell + (COLS - 1) * gap + pad_x * 2  # 396px
    # Use larger crisp proportions fitting height 370px nicely:
    cell = 46.0
    gap = 9.0
    pad_x, pad_y = 24.0, 18.0
    board_w = COLS * cell + (COLS - 1) * gap + pad_x * 2  # 424px
    board_h = ROWS * cell + (ROWS - 1) * gap + pad_y * 2  # 357px? Wait -> keep compact 346px!
    cell = 42.0
    gap = 9.0
    pad_x, pad_y = 24.0, 16.0
    board_w = COLS * cell + (COLS - 1) * gap + pad_x * 2  # 396px
    board_h = ROWS * cell + (ROWS - 1) * gap + pad_y * 2  # 329px
    ox, oy = 0.0, 52.0

    # Overhead gantry rail
    rail_y = 24.0
    gantry_svg = [
        f'<line x1="{ox}" y1="{rail_y}" x2="{ox + board_w}" y2="{rail_y}" stroke="{t["rule_strong"]}" stroke-width="2"/>',
        f'<line x1="{ox + 6}" y1="{rail_y}" x2="{ox + 6}" y2="{oy}" stroke="{t["rule"]}" stroke-width="1"/>',
        f'<line x1="{ox + board_w - 6}" y1="{rail_y}" x2="{ox + board_w - 6}" y2="{oy}" stroke="{t["rule"]}" stroke-width="1"/>',
    ]

    # Column numbers + gantry carriage perched over last played column (or center col 3 when empty)
    last_col = state.get("last_col")
    head_col = last_col if last_col is not None else 3
    hx = ox + pad_x + head_col * (cell + gap) + cell / 2
    gantry_svg.append(
        f'<rect x="{hx - 14:.1f}" y="{rail_y - 6}" width="28" height="12" fill="{t["panel"]}" stroke="{t["ink"]}" stroke-width="1.4"/>'
        f'<circle cx="{hx:.1f}" cy="{rail_y}" r="2.8" fill="{t["accent"]}"/>'
        f'<line x1="{hx:.1f}" y1="{rail_y + 6}" x2="{hx:.1f}" y2="{oy - 20}" stroke="{t["accent"]}" stroke-width="1.2" stroke-dasharray="2 2"/>'
    )

    col_labels = []
    for c in range(COLS):
        cx = ox + pad_x + c * (cell + gap) + cell / 2
        col_labels.append(
            f'<text x="{cx:.1f}" y="{oy - 7}" text-anchor="middle" font-family="{FONT_MONO}" font-size="11" '
            f'font-weight="{"700" if c == last_col else "500"}" fill="{t["accent"] if c == last_col else t["ink3"]}">{c + 1}</text>'
        )

    # Board frame & slots
    slots = [
        f'<rect x="{ox}" y="{oy}" width="{board_w}" height="{board_h}" fill="{t["panel"]}" stroke="{t["rule_strong"]}" stroke-width="1.2"/>'
    ]
    for r in range(ROWS):
        for c in range(COLS):
            cx = ox + pad_x + c * (cell + gap) + cell / 2
            cy = oy + pad_y + r * (cell + gap) + cell / 2
            piece = grid[r][c]
            is_win = (r, c) in win_set
            rad = cell / 2 - 2.5
            if piece == "P":
                slots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.1f}" fill="{t["disc_p"]}"/>')
            elif piece == "B":
                slots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.1f}" fill="{t["disc_b"]}"/>')
            else:
                slot_stroke = "#2e3744" if theme_name == "dark" else t["rule_strong"]
                slots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad:.1f}" fill="{t["slot"]}" stroke="{slot_stroke}" stroke-width="1.2"/>')
            if is_win:
                slots.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{rad + 2.8:.1f}" fill="none" stroke="{t["ink"] if piece == "B" else t["accent"]}" stroke-width="2.4"/>')

    # Right column anchored to master x=600? Board is 396px wide, so right panel starts cleanly at x=444..1200 (756px wide!)
    rx = 444.0
    rw = 1200.0 - rx  # 756px

    gnum = int(state.get("game_number", 1))
    pw = int(state.get("player_wins", 0))
    bw = int(state.get("bot_wins", 0))
    dr = int(state.get("draws", 0))
    last_p = html.escape(str(state.get("last_player", "—")))

    status_map = {
        "en": {
            "playing": ("YOUR TURN — DROP A DISC", t["ink"]),
            "p_won": ("PLAYERS CONNECTED FOUR", t["accent"]),
            "b_won": ("BOT CONNECTED FOUR", t["ink"]),
            "draw": ("DRAW GAME", t["ink2"]),
        },
        "ru": {
            "playing": ("ТВОЙ ХОД — БРОСЬ ФИШКУ", t["ink"]),
            "p_won": ("ПОБЕДА ИГРОКОВ (4 В РЯД)", t["accent"]),
            "b_won": ("ПОБЕДА БОТА (4 В РЯД)", t["ink"]),
            "draw": ("НИЧЬЯ", t["ink2"]),
        },
    }
    st_lbl, st_col = status_map[lang].get(state["status"], ("—", t["ink"]))

    if lang == "en":
        eyebrow = f"GANTRY-4  ·  GAME #{gnum:02d}  ·  COMMUNITY VS ALPHA-BETA BOT"
        title = "Connect Four"
        l_you = "YOU (WHITE)" if theme_name == "dark" else "YOU (BLACK)"
        l_dr = "DRAW"
        l_bot = "BOT (ORANGE)"
        l_last = "LAST"
        steps_hdr = "HOW TO PLAY"
        s1 = "1. Click column 1–7 below"
        s2 = "2. Submit the pre-filled Issue"
        s3 = "3. Bot replies in ~15 seconds"
        goal = "Goal: align 4 discs in a row (horizontal, vertical, or diagonal)."
    else:
        eyebrow = f"GANTRY-4  ·  ПАРТИЯ #{gnum:02d}  ·  СООБЩЕСТВО ПРОТИВ БОТА"
        title = "Четыре в ряд"
        l_you = "ИГРОКИ (БЕЛЫЕ)" if theme_name == "dark" else "ИГРОКИ (ЧЁРНЫЕ)"
        l_dr = "НИЧЬЯ"
        l_bot = "БОТ (ОРАНЖ.)"
        l_last = "ПОСЛ. ХОД"
        steps_hdr = "КАК ИГРАТЬ"
        s1 = "1. Нажми колонку 1–7 ниже"
        s2 = "2. Отправь готовый Issue"
        s3 = "3. Бот ответит за ~15 сек"
        goal = "Цель: собрать 4 фишки в ряд по горизонтали, вертикали или диагонали."

    hist = state.get("history", [])[:4]
    if hist:
        h_pref = "RECENT MOVES:  " if lang == "en" else "ПОСЛЕДНИЕ ХОДЫ:  "
        parts = []
        for h in hist:
            dot_col = t["disc_p"] if h["side"] == "P" else t["disc_b"]
            parts.append(
                f'<tspan fill="{dot_col}">●</tspan> '
                f'<tspan fill="{t["ink2"]}">{html.escape(str(h["who"]))} → col {h["col"]}</tspan>'
            )
        sep = f'   <tspan fill="{t["rule_strong"]}">·</tspan>   '
        h_svg = f'<tspan fill="{t["ink3"]}">{h_pref}</tspan>' + sep.join(parts)
    else:
        h_plain = (
            "No discs dropped yet — click any column button below to start."
            if lang == "en"
            else "Ходов пока нет — нажми на любую колонку ниже, чтобы начать."
        )
        h_svg = f'<tspan fill="{t["ink3"]}">{html.escape(h_plain)}</tspan>'

    total_h = int(oy + board_h + 10)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 {total_h}" width="100%" role="img" aria-label="Gantry-4 Connect Four board">
  <rect x="0" y="0" width="1200" height="{total_h}" fill="{t['bg']}"/>
  <line x1="0" y1="1" x2="1200" y2="1" stroke="{t['rule_strong']}" stroke-width="1.2"/>

  <!-- Left: Gantry-4 Board -->
  {''.join(gantry_svg)}
  {''.join(col_labels)}
  {''.join(slots)}

  <!-- Right: Full-width Editorial Scoreboard & Visual Guide -->
  <g transform="translate({rx}, 52)">
    <text x="0" y="14" font-family="{FONT_MONO}" font-size="10.8" font-weight="600" fill="{t['ink3']}" letter-spacing="1.2">{html.escape(eyebrow)}</text>
    <text x="0" y="60" font-family="{FONT_SANS}" font-size="42" font-weight="700" letter-spacing="-1.2" fill="{t['ink']}">{html.escape(title)}</text>
    <text x="{rw}" y="54" text-anchor="end" font-family="{FONT_MONO}" font-size="11.2" font-weight="600" fill="{st_col}" letter-spacing="0.8">{html.escape(st_lbl)}</text>

    <line x1="0" y1="84" x2="{rw}" y2="84" stroke="{t['rule']}" stroke-width="1"/>

    <!-- Score Row -->
    <g transform="translate(0, 102)">
      <circle cx="6" cy="9" r="5.5" fill="{t['disc_p']}"/>
      <text x="19" y="13" font-family="{FONT_MONO}" font-size="10" fill="{t['ink3']}" letter-spacing="0.9">{l_you}</text>
      <text x="0" y="58" font-family="{FONT_SANS}" font-size="42" font-weight="700" fill="{t['ink']}">{pw}</text>

      <line x1="186" y1="0" x2="186" y2="66" stroke="{t['rule']}" stroke-width="1"/>
      <text x="212" y="13" font-family="{FONT_MONO}" font-size="10" fill="{t['ink3']}" letter-spacing="0.9">{l_dr}</text>
      <text x="212" y="58" font-family="{FONT_SANS}" font-size="42" font-weight="700" fill="{t['ink2']}">{dr}</text>

      <line x1="360" y1="0" x2="360" y2="66" stroke="{t['rule']}" stroke-width="1"/>
      <circle cx="392" cy="9" r="5.5" fill="{t['disc_b']}"/>
      <text x="405" y="13" font-family="{FONT_MONO}" font-size="10" fill="{t['ink3']}" letter-spacing="0.9">{l_bot}</text>
      <text x="386" y="58" font-family="{FONT_SANS}" font-size="42" font-weight="700" fill="{t['ink']}">{bw}</text>

      <line x1="560" y1="0" x2="560" y2="66" stroke="{t['rule']}" stroke-width="1"/>
      <text x="586" y="13" font-family="{FONT_MONO}" font-size="10" fill="{t['ink3']}" letter-spacing="0.9">{l_last}</text>
      <text x="586" y="52" font-family="{FONT_MONO}" font-size="20" font-weight="600" fill="{t['ink']}">{last_p}</text>
    </g>

    <line x1="0" y1="190" x2="{rw}" y2="190" stroke="{t['rule']}" stroke-width="1"/>

    <!-- Clear 3-Step Visual Guide -->
    <g transform="translate(0, 212)">
      <text x="0" y="12" font-family="{FONT_MONO}" font-size="10" font-weight="600" fill="{t['ink3']}" letter-spacing="1.2">{steps_hdr}</text>
      <rect x="0" y="24" width="236" height="36" fill="{t['panel']}" stroke="{t['rule']}" stroke-width="1"/>
      <text x="118" y="46.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.2" fill="{t['ink']}">{html.escape(s1)}</text>

      <rect x="256" y="24" width="244" height="36" fill="{t['panel']}" stroke="{t['rule']}" stroke-width="1"/>
      <text x="378" y="46.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.2" fill="{t['ink']}">{html.escape(s2)}</text>

      <rect x="520" y="24" width="236" height="36" fill="{t['panel']}" stroke="{t['rule']}" stroke-width="1"/>
      <text x="638" y="46.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="11.2" fill="{t['ink']}">{html.escape(s3)}</text>

      <text x="0" y="84" font-family="{FONT_SANS}" font-size="13" fill="{t['ink2']}">{html.escape(goal)}</text>
    </g>

    <line x1="0" y1="308" x2="{rw}" y2="308" stroke="{t['rule']}" stroke-width="1"/>
    <text x="0" y="326" font-family="{FONT_MONO}" font-size="10.4">{h_svg}</text>
  </g>
</svg>'''


def render_col_button(col: int, disabled: bool, theme_name: str) -> str:
    t = THEMES[theme_name]
    stroke = t["rule"] if disabled else t["rule_strong"]
    arrow_fg = t["ink3"] if disabled else t["accent"]
    num_fg = t["ink3"] if disabled else t["ink"]
    if disabled:
        txt = f'<text x="39" y="21.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="12" font-weight="600" fill="{t["ink3"]}">× {col + 1}</text>'
    else:
        txt = (
            f'<text x="39" y="21.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="12.5" font-weight="600">'
            f'<tspan fill="{arrow_fg}">↓</tspan> <tspan fill="{num_fg}">{col + 1}</tspan></text>'
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 78 34" width="78" height="34">'
        f'<rect x="0.5" y="0.5" width="77" height="33" fill="{t["panel"] if not disabled else t["bg"]}" stroke="{stroke}" stroke-width="1"/>'
        f'{txt}</svg>'
    )


def render_reset_button(theme_name: str, lang: str) -> str:
    t = THEMES[theme_name]
    lbl = "↺ RESET" if lang == "en" else "↺ СБРОС"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 98 34" width="98" height="34">'
        f'<rect x="0.5" y="0.5" width="97" height="33" fill="{t["bg"]}" stroke="{t["rule"]}" stroke-width="1"/>'
        f'<text x="49" y="21.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="11" font-weight="500" fill="{t["ink2"]}">{html.escape(lbl)}</text>'
        f'</svg>'
    )


def build_controls_md(state: dict, lang: str) -> str:
    sfx = "" if lang == "en" else "-ru"
    base = f"https://github.com/{REPO}/issues/new"
    grid = state["grid"]
    playing = state["status"] == "playing"

    btns = []
    for c in range(COLS):
        full = grid[0][c] != ""
        pic = (
            f'<picture>'
            f'<source media="(prefers-color-scheme: dark)" srcset="./assets/c4-col-{c}-dark.svg" />'
            f'<source media="(prefers-color-scheme: light)" srcset="./assets/c4-col-{c}-light.svg" />'
            f'<img alt="Drop column {c+1}" src="./assets/c4-col-{c}-light.svg" width="78" height="34" />'
            f'</picture>'
        )
        if playing and not full:
            url = f"{base}?title=c4%3Acol%3A{c}&body=Drop+disc+in+column+{c+1}"
            btns.append(f'<a href="{url}">{pic}</a>')
        else:
            btns.append(pic)

    reset_url = f"{base}?title=c4%3Areset&body=Reset+Gantry-4+board"
    reset_pic = (
        f'<a href="{reset_url}"><picture>'
        f'<source media="(prefers-color-scheme: dark)" srcset="./assets/c4-reset{sfx}-dark.svg" />'
        f'<source media="(prefers-color-scheme: light)" srcset="./assets/c4-reset{sfx}-light.svg" />'
        f'<img alt="Reset" src="./assets/c4-reset{sfx}-light.svg" width="98" height="34" />'
        f'</picture></a>'
    )

    return "\n".join([
        f'<picture><source media="(prefers-color-scheme: dark)" srcset="./assets/sec-play{sfx}-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/sec-play{sfx}-light.svg" /><img alt="Connect Four" src="./assets/sec-play{sfx}-light.svg" width="100%" /></picture>',
        "",
        f'<picture><source media="(prefers-color-scheme: dark)" srcset="./assets/c4-board{sfx}-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/c4-board{sfx}-light.svg" /><img alt="Gantry-4 Connect Four Board" src="./assets/c4-board{sfx}-light.svg" width="100%" /></picture>',
        "",
        '<p align="center">',
        "  " + "&nbsp;".join(btns) + "&nbsp;&nbsp;" + reset_pic,
        "</p>",
    ])


def update_readme(path: Path, lang: str, state: dict) -> None:
    if not path.exists():
        return
    txt = path.read_text(encoding="utf-8")
    pattern = re.compile(r"<!-- GAME:START -->.*?<!-- GAME:END -->", re.DOTALL)
    replacement = f"<!-- GAME:START -->\n{build_controls_md(state, lang)}\n<!-- GAME:END -->"
    if pattern.search(txt):
        path.write_text(pattern.sub(replacement, txt), encoding="utf-8")


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    # Remove legacy Tic-Tac-Toe SVGs
    for old in ASSETS.glob("ttt-*.svg"):
        old.unlink()

    state = load_state()
    issue_title = os.environ.get("C4_ISSUE_TITLE", "").strip()
    issue_actor = os.environ.get("C4_ISSUE_ACTOR", "").strip()
    if issue_title:
        msg = apply_command(state, issue_title, issue_actor)
        save_state(state)
        (ROOT / "c4_reply.txt").write_text(msg, encoding="utf-8")
        print(msg)
    else:
        save_state(state)

    playing = state["status"] == "playing"
    for theme_name in ("dark", "light"):
        for c in range(COLS):
            disabled = (not playing) or (state["grid"][0][c] != "")
            (ASSETS / f"c4-col-{c}-{theme_name}.svg").write_text(render_col_button(c, disabled, theme_name), encoding="utf-8")
        for lang in ("en", "ru"):
            sfx = "" if lang == "en" else "-ru"
            (ASSETS / f"c4-board{sfx}-{theme_name}.svg").write_text(render_board_svg(state, theme_name, lang), encoding="utf-8")
            (ASSETS / f"c4-reset{sfx}-{theme_name}.svg").write_text(render_reset_button(theme_name, lang), encoding="utf-8")

    update_readme(ROOT / "README.md", "en", state)
    update_readme(ROOT / "README.ru.md", "ru", state)
    print("Rendered Gantry-4 Connect Four SVGs & updated README blocks.")


if __name__ == "__main__":
    main()
