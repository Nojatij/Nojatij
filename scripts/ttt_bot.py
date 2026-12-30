#!/usr/bin/env python3
"""Interactive Tic-Tac-Toe bot & adaptive SVG renderer for Nojatij's GitHub profile.

Triggered by GitHub Issues with titles matching:
  - ttt:move:0 .. ttt:move:8
  - ttt:reset
Updates data/ttt_state.json, assets/ttt-dark.svg, assets/ttt-light.svg,
and the <!-- TTT:START --> ... <!-- TTT:END --> blocks in README.md & README.ru.md.
"""

from __future__ import annotations

import html
import json
import os
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DATA = ROOT / "data"
STATE_FILE = DATA / "ttt_state.json"

OWNER = os.environ.get("GITHUB_REPOSITORY_OWNER", "Nojatij")
REPO = os.environ.get("GITHUB_REPOSITORY", f"{OWNER}/{OWNER}")

WIN_LINES = [
    (0, 1, 2), (3, 4, 5), (6, 7, 8),
    (0, 3, 6), (1, 4, 7), (2, 5, 8),
    (0, 4, 8), (2, 4, 6),
]

THEMES = {
    "dark": {
        "bg": "#0d1117", "surface": "#161b22", "cell": "#1c2330",
        "border": "#30363d", "text": "#e6edf3", "muted": "#8b949e",
        "x": "#38bdf8", "o": "#a78bfa", "win": "#34d399", "amber": "#fbbf24",
    },
    "light": {
        "bg": "#ffffff", "surface": "#f6f8fa", "cell": "#ffffff",
        "border": "#d0d7de", "text": "#1f2328", "muted": "#59636e",
        "x": "#0284c7", "o": "#6d28d9", "win": "#059669", "amber": "#b45309",
    },
}

FONT_MONO = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
FONT_SANS = "'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"


def default_state() -> dict:
    return {
        "board": [""] * 9,
        "status": "playing",  # playing | x_won | o_won | draw
        "win_line": None,
        "player_wins": 0,
        "bot_wins": 0,
        "draws": 0,
        "last_player": "ready",
        "last_move": None,
        "history": [],
        "game_number": 1,
    }


def load_state() -> dict:
    if STATE_FILE.exists():
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    return default_state()


def save_state(state: dict) -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


def check_winner(board: list[str]) -> tuple[str | None, list[int] | None]:
    for a, b, c in WIN_LINES:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a], [a, b, c]
    if all(cell != "" for cell in board):
        return "draw", None
    return None, None


def minimax(board: list[str], is_max: bool) -> int:
    winner, _ = check_winner(board)
    if winner == "O":
        return 1
    if winner == "X":
        return -1
    if winner == "draw":
        return 0
    if is_max:
        best = -2
        for i in range(9):
            if not board[i]:
                board[i] = "O"
                best = max(best, minimax(board, False))
                board[i] = ""
        return best
    best = 2
    for i in range(9):
        if not board[i]:
            board[i] = "X"
            best = min(best, minimax(board, True))
            board[i] = ""
    return best


def pick_bot_move(board: list[str]) -> int | None:
    empty = [i for i, v in enumerate(board) if not v]
    if not empty:
        return None
    # 25% chance of non-optimal tactical move so visitors can genuinely beat the bot!
    if random.random() < 0.25:
        return random.choice(empty)
    best_score = -2
    best_moves: list[int] = []
    for i in empty:
        board[i] = "O"
        score = minimax(board, False)
        board[i] = ""
        if score > best_score:
            best_score = score
            best_moves = [i]
        elif score == best_score:
            best_moves.append(i)
    return random.choice(best_moves)


def apply_command(state: dict, title: str, actor: str) -> str:
    safe_actor = re.sub(r"[^a-zA-Z0-9_-]", "", actor or "visitor")[:24] or "visitor"
    t = (title or "").strip().lower()

    if t == "ttt:reset":
        state["board"] = [""] * 9
        state["status"] = "playing"
        state["win_line"] = None
        state["last_player"] = f"@{safe_actor} (reset)"
        state["last_move"] = None
        state["game_number"] = int(state.get("game_number", 1)) + 1
        return f"Board reset by @{safe_actor}! Game #{state['game_number']} is live — X goes first."

    m = re.fullmatch(r"ttt:move:([0-8])", t)
    if not m:
        return "Ignored: unrecognized command."

    idx = int(m.group(1))
    if state["status"] != "playing":
        return "This game is already finished — click **New Game** to reset!"
    if state["board"][idx]:
        return f"Cell {idx + 1} is already taken! Pick an empty square."

    # Human move (X)
    state["board"][idx] = "X"
    state["last_player"] = f"@{safe_actor}"
    state["last_move"] = idx
    state["history"] = ([{"player": f"@{safe_actor}", "cell": idx + 1, "mark": "X"}] + state.get("history", []))[:6]

    winner, line = check_winner(state["board"])
    if winner == "X":
        state["status"] = "x_won"
        state["win_line"] = line
        state["player_wins"] = int(state.get("player_wins", 0)) + 1
        return f"@{safe_actor} played cell {idx + 1} and **WON** for the community! 🎉"
    if winner == "draw":
        state["status"] = "draw"
        state["win_line"] = None
        state["draws"] = int(state.get("draws", 0)) + 1
        return f"@{safe_actor} played cell {idx + 1} — **it's a draw!**"

    # Bot counter-move (O)
    bot_idx = pick_bot_move(state["board"])
    if bot_idx is not None:
        state["board"][bot_idx] = "O"
        state["history"] = ([{"player": "Nojatij Bot", "cell": bot_idx + 1, "mark": "O"}] + state.get("history", []))[:6]
        winner, line = check_winner(state["board"])
        if winner == "O":
            state["status"] = "o_won"
            state["win_line"] = line
            state["bot_wins"] = int(state.get("bot_wins", 0)) + 1
            return f"@{safe_actor} played cell {idx + 1}. Nojatij Bot countered on cell {bot_idx + 1} and **won**!"
        if winner == "draw":
            state["status"] = "draw"
            state["win_line"] = None
            state["draws"] = int(state.get("draws", 0)) + 1
            return f"@{safe_actor} played cell {idx + 1}. Nojatij Bot countered on cell {bot_idx + 1} — **it's a draw!**"
        return f"@{safe_actor} played cell {idx + 1}. Nojatij Bot countered on cell {bot_idx + 1}. Your turn!"

    return f"@{safe_actor} played cell {idx + 1}."


def render_svg(state: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    board = state["board"]
    win_line = state.get("win_line") or []

    status_map = {
        "playing": ("YOUR TURN (X)", t["x"]),
        "x_won": ("COMMUNITY WINS! 🎉", t["win"]),
        "o_won": ("BOT WINS", t["o"]),
        "draw": ("DRAW GAME", t["amber"]),
    }
    status_label, status_col = status_map.get(state["status"], ("READY", t["x"]))

    cells = []
    cell_sz = 64
    gap = 8
    ox, oy = 32, 30
    centers = {}
    for i in range(9):
        r, c = divmod(i, 3)
        x = ox + c * (cell_sz + gap)
        y = oy + r * (cell_sz + gap)
        cx, cy = x + cell_sz / 2, y + cell_sz / 2
        centers[i] = (cx, cy)
        is_win = i in win_line
        stroke = t["win"] if is_win else t["border"]
        sw = "2.2" if is_win else "1.1"
        cells.append(f'<rect x="{x}" y="{y}" width="{cell_sz}" height="{cell_sz}" rx="10" fill="{t["cell"]}" stroke="{stroke}" stroke-width="{sw}"/>')
        if board[i] == "X":
            cells.append(
                f'<line x1="{cx-16}" y1="{cy-16}" x2="{cx+16}" y2="{cy+16}" stroke="{t["x"]}" stroke-width="5.5" stroke-linecap="round"/>'
                f'<line x1="{cx+16}" y1="{cy-16}" x2="{cx-16}" y2="{cy+16}" stroke="{t["x"]}" stroke-width="5.5" stroke-linecap="round"/>'
            )
        elif board[i] == "O":
            cells.append(
                f'<circle cx="{cx}" cy="{cy}" r="18" fill="none" stroke="{t["o"]}" stroke-width="5.5"/>'
            )
        else:
            cells.append(
                f'<text x="{cx}" y="{cy+4}" text-anchor="middle" font-family="{FONT_MONO}" font-size="14" font-weight="600" fill="{t["muted"]}" opacity="0.45">{i+1}</text>'
            )

    strike = ""
    if len(win_line) == 3:
        x1, y1 = centers[win_line[0]]
        x2, y2 = centers[win_line[2]]
        strike = f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{t["win"]}" stroke-width="4" stroke-linecap="round" opacity="0.85"/>'

    last_player = html.escape(str(state.get("last_player", "ready")))
    gnum = int(state.get("game_number", 1))
    pw = int(state.get("player_wins", 0))
    bw = int(state.get("bot_wins", 0))
    dr = int(state.get("draws", 0))

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 660 268" width="100%" role="img" aria-label="Interactive Tic-Tac-Toe Board">
  <rect x="1" y="1" width="658" height="266" rx="16" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1.2"/>

  <!-- Board -->
  {''.join(cells)}
  {strike}

  <!-- Side Dashboard -->
  <g transform="translate(274, 42)">
    <text x="0" y="0" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{t['muted']}" letter-spacing="1.4">COMMUNITY ARENA // GAME #{gnum}</text>
    <text x="0" y="34" font-family="{FONT_SANS}" font-size="24" font-weight="800" fill="{t['text']}">Tic-Tac-Toe vs Bot</text>

    <!-- Status pill -->
    <rect x="0" y="50" width="210" height="28" rx="14" fill="{t['bg']}" stroke="{status_col}" stroke-width="1.2"/>
    <circle cx="16" cy="64" r="4.2" fill="{status_col}"/>
    <text x="29" y="68.5" font-family="{FONT_MONO}" font-size="11.5" font-weight="700" fill="{status_col}">{html.escape(status_label)}</text>

    <!-- Scoreboard cards -->
    <g transform="translate(0, 96)">
      <rect x="0" y="0" width="108" height="58" rx="10" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
      <text x="54" y="22" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.5" fill="{t['x']}" font-weight="700">PLAYERS (X)</text>
      <text x="54" y="47" text-anchor="middle" font-family="{FONT_MONO}" font-size="24" font-weight="800" fill="{t['text']}">{pw}</text>

      <rect x="120" y="0" width="108" height="58" rx="10" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
      <text x="174" y="22" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.5" fill="{t['amber']}" font-weight="700">DRAWS</text>
      <text x="174" y="47" text-anchor="middle" font-family="{FONT_MONO}" font-size="24" font-weight="800" fill="{t['text']}">{dr}</text>

      <rect x="240" y="0" width="108" height="58" rx="10" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
      <text x="294" y="22" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.5" fill="{t['o']}" font-weight="700">BOT (O)</text>
      <text x="294" y="47" text-anchor="middle" font-family="{FONT_MONO}" font-size="24" font-weight="800" fill="{t['text']}">{bw}</text>
    </g>

    <text x="0" y="182" font-family="{FONT_MONO}" font-size="11.5" fill="{t['muted']}">last move: <tspan fill="{t['text']}" font-weight="700">{last_player}</tspan></text>
    <text x="0" y="201" font-family="{FONT_MONO}" font-size="10.5" fill="{t['muted']}">click any empty cell below → submit issue → bot replies in ~15s</text>
  </g>
</svg>'''


def build_controls_md(state: dict, lang: str) -> str:
    board = state["board"]
    status = state["status"]
    base = f"https://github.com/{REPO}/issues/new"

    def cell_md(i: int) -> str:
        val = board[i]
        if val == "X":
            return " **❌** "
        if val == "O":
            return " **⭕** "
        if status != "playing":
            return f" ·{i+1}· "
        url = f"{base}?title=ttt%3Amove%3A{i}&body=I+play+cell+{i+1}+against+Nojatij+Bot!"
        return f" [**`{i+1}`**]({url}) "

    rows = [
        f"| {cell_md(0)} | {cell_md(1)} | {cell_md(2)} |",
        "| :---: | :---: | :---: |",
        f"| {cell_md(3)} | {cell_md(4)} | {cell_md(5)} |",
        f"| {cell_md(6)} | {cell_md(7)} | {cell_md(8)} |",
    ]
    reset_url = f"{base}?title=ttt%3Areset&body=Start+a+new+Tic-Tac-Toe+game+against+Nojatij+Bot!"
    if lang == "en":
        hint = (
            f"🎮 **Play directly from GitHub:** click an empty cell number to submit your move (`X`), or [start a new game]({reset_url})."
            if status == "playing"
            else f"🏁 **Round finished!** Click [**🔄 New Game**]({reset_url}) to reset the board and play again."
        )
    else:
        hint = (
            f"🎮 **Сыграй прямо с GitHub:** нажми на номер пустой клетки (`X`) или [начни новую партию]({reset_url})."
            if status == "playing"
            else f"🏁 **Партия окончена!** Нажми [**🔄 Новая игра**]({reset_url}), чтобы сбросить поле."
        )

    hist = state.get("history", [])[:4]
    if hist:
        h_label = "**Recent moves:** " if lang == "en" else "**Последние ходы:** "
        h_str = h_label + " · ".join(f"`{h['mark']}` {h['player']} → #{h['cell']}" for h in hist)
    else:
        h_str = ("*Be the first challenger to make a move!*" if lang == "en" else "*Стань первым игроком, сделавшим ход!*")

    return "\n".join([
        '<p align="center">',
        '  <picture>',
        '    <source media="(prefers-color-scheme: dark)" srcset="./assets/ttt-dark.svg" />',
        '    <source media="(prefers-color-scheme: light)" srcset="./assets/ttt-light.svg" />',
        '    <img alt="Interactive Tic-Tac-Toe" src="./assets/ttt-light.svg" width="660" />',
        '  </picture>',
        '</p>',
        "",
        hint,
        "",
        '<div align="center">',
        "",
        *rows,
        "",
        h_str,
        "",
        "</div>",
    ])


def update_readme(path: Path, lang: str, state: dict) -> None:
    if not path.exists():
        return
    txt = path.read_text(encoding="utf-8")
    pattern = re.compile(r"<!-- TTT:START -->.*?<!-- TTT:END -->", re.DOTALL)
    replacement = f"<!-- TTT:START -->\n{build_controls_md(state, lang)}\n<!-- TTT:END -->"
    if pattern.search(txt):
        path.write_text(pattern.sub(replacement, txt), encoding="utf-8")


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    state = load_state()

    issue_title = os.environ.get("TTT_ISSUE_TITLE", "").strip()
    issue_actor = os.environ.get("TTT_ISSUE_ACTOR", "").strip()
    if issue_title:
        msg = apply_command(state, issue_title, issue_actor)
        save_state(state)
        reply_file = ROOT / "ttt_reply.txt"
        reply_file.write_text(msg, encoding="utf-8")
        print(msg)
    else:
        save_state(state)

    for theme_name in ("dark", "light"):
        (ASSETS / f"ttt-{theme_name}.svg").write_text(render_svg(state, theme_name), encoding="utf-8")

    update_readme(ROOT / "README.md", "en", state)
    update_readme(ROOT / "README.ru.md", "ru", state)
    print("Rendered ttt SVGs and updated README blocks.")


if __name__ == "__main__":
    main()
