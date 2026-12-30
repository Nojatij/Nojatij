#!/usr/bin/env python3
"""Directly-clickable architectural Tic-Tac-Toe board & bot for Nojatij's profile.

Designed explicitly for GitHub's real `.markdown-body table td` padding (6px 13px + 1px border):
  - 9 standalone 68x68 SVG tiles (2px inset -> zero 2px double-stroke seams!)
  - Left <td> width="252" (3*68 = 204px fits comfortably inside 224px usable width)
  - Right scoreboard + move log + RESET button aligned flush top-to-bottom!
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
        "bg": "#0d1117", "panel": "#131820", "rule": "#272e37",
        "rule_strong": "#3d4652", "ink": "#edf0f3", "ink2": "#a3acb6",
        "ink3": "#848d97", "accent": "#ea5a36",
    },
    "light": {
        "bg": "#ffffff", "panel": "#f6f8fa", "rule": "#dfe4ea",
        "rule_strong": "#adb6c0", "ink": "#14171a", "ink2": "#4a535d",
        "ink3": "#636c76", "accent": "#d44420",
    },
}

FONT_SANS = "'Helvetica Neue', 'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, Arial, sans-serif"
FONT_MONO = "'IBM Plex Mono', 'SFMono-Regular', ui-monospace, 'Cascadia Mono', Menlo, Consolas, monospace"


def default_state() -> dict:
    return {
        "board": [""] * 9,
        "status": "playing",
        "win_line": None,
        "player_wins": 0,
        "bot_wins": 0,
        "draws": 0,
        "last_player": "—",
        "last_move": None,
        "history": [],
        "game_number": 1,
    }


def load_state() -> dict:
    if STATE_FILE.exists():
        st = json.loads(STATE_FILE.read_text(encoding="utf-8-sig"))
        if st.get("last_player") in ("ready", "", None):
            st["last_player"] = "—"
        return st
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
        state["last_player"] = f"@{safe_actor}"
        state["last_move"] = None
        state["game_number"] = int(state.get("game_number", 1)) + 1
        return f"Board reset by @{safe_actor}. Game #{state['game_number']} started."

    m = re.fullmatch(r"ttt:move:([0-8])", t)
    if not m:
        return "Ignored: unrecognized command."

    idx = int(m.group(1))
    if state["status"] != "playing":
        return "Game already finished. Click Reset to start a new game."
    if state["board"][idx]:
        return f"Cell {idx + 1} is already occupied."

    state["board"][idx] = "X"
    state["last_player"] = f"@{safe_actor}"
    state["last_move"] = idx
    state["history"] = ([{"player": f"@{safe_actor}", "cell": idx + 1, "mark": "X"}] + state.get("history", []))[:6]

    winner, line = check_winner(state["board"])
    if winner == "X":
        state["status"] = "x_won"
        state["win_line"] = line
        state["player_wins"] = int(state.get("player_wins", 0)) + 1
        return f"@{safe_actor} played {idx + 1} and won for players."
    if winner == "draw":
        state["status"] = "draw"
        state["win_line"] = None
        state["draws"] = int(state.get("draws", 0)) + 1
        return f"@{safe_actor} played {idx + 1}. Draw."

    bot_idx = pick_bot_move(state["board"])
    if bot_idx is not None:
        state["board"][bot_idx] = "O"
        state["history"] = ([{"player": "bot", "cell": bot_idx + 1, "mark": "O"}] + state.get("history", []))[:6]
        winner, line = check_winner(state["board"])
        if winner == "O":
            state["status"] = "o_won"
            state["win_line"] = line
            state["bot_wins"] = int(state.get("bot_wins", 0)) + 1
            return f"@{safe_actor} played {idx + 1}. Bot countered on {bot_idx + 1} and won."
        if winner == "draw":
            state["status"] = "draw"
            state["win_line"] = None
            state["draws"] = int(state.get("draws", 0)) + 1
            return f"@{safe_actor} played {idx + 1}. Bot countered on {bot_idx + 1}. Draw."
        return f"@{safe_actor} played {idx + 1}. Bot replied on {bot_idx + 1}."

    return f"@{safe_actor} played {idx + 1}."


def render_tile_svg(idx: int, val: str, is_win: bool, theme_name: str) -> str:
    """Standalone 68x68 tile with 2px inset square (eliminates double-stroke interior seams!)."""
    t = THEMES[theme_name]
    stroke = t["accent"] if is_win else t["rule_strong"]
    sw = "2" if is_win else "1"
    fill = t["panel"] if is_win else t["bg"]
    inner = ""
    if val == "X":
        inner = (
            f'<line x1="20" y1="20" x2="48" y2="48" stroke="{t["ink"]}" stroke-width="2.6"/>'
            f'<line x1="48" y1="20" x2="20" y2="48" stroke="{t["ink"]}" stroke-width="2.6"/>'
        )
    elif val == "O":
        inner = f'<circle cx="34" cy="34" r="15.5" fill="none" stroke="{t["accent"]}" stroke-width="2.6"/>'
    else:
        inner = f'<text x="34" y="38.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="12.5" fill="{t["ink3"]}">{idx + 1}</text>'

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 68 68" width="68" height="68">'
        f'<rect x="0" y="0" width="68" height="68" fill="{t["bg"]}"/>'
        f'<rect x="2" y="2" width="64" height="64" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
        f'{inner}</svg>'
    )


def render_panel_svg(state: dict, theme_name: str, lang: str) -> str:
    """Editorial scoreboard top-aligned with square 1; integrates move log cleanly inside."""
    t = THEMES[theme_name]
    status_map = {
        "en": {
            "playing": ("TURN: X", t["ink"]),
            "x_won": ("PLAYERS WIN", t["accent"]),
            "o_won": ("BOT WINS", t["ink"]),
            "draw": ("DRAW", t["ink2"]),
        },
        "ru": {
            "playing": ("ХОД: X", t["ink"]),
            "x_won": ("ПОБЕДА ИГРОКОВ", t["accent"]),
            "o_won": ("ПОБЕДА БОТА", t["ink"]),
            "draw": ("НИЧЬЯ", t["ink2"]),
        },
    }
    status_label, status_col = status_map[lang].get(state["status"], ("—", t["ink"]))
    gnum = int(state.get("game_number", 1))
    pw = int(state.get("player_wins", 0))
    bw = int(state.get("bot_wins", 0))
    dr = int(state.get("draws", 0))
    last_raw = str(state.get("last_player", "—"))
    last_p = html.escape("—" if last_raw in ("ready", "", "None") else last_raw)

    lbl_p = "PLAYERS (X)" if lang == "en" else "ИГРОКИ (X)"
    lbl_d = "DRAW" if lang == "en" else "НИЧЬЯ"
    lbl_b = "BOT (O)" if lang == "en" else "БОТ (O)"
    lbl_last = "LAST MOVE" if lang == "en" else "ПОСЛ. ХОД"
    title = "Tic-Tac-Toe" if lang == "en" else "Крестики-нолики"
    sub = f"GAME #{gnum:02d}  ·  COMMUNITY VS MINIMAX BOT" if lang == "en" else f"ПАРТИЯ #{gnum:02d}  ·  СООБЩЕСТВО ПРОТИВ БОТА"
    how = (
        "Click any square on the left to open a pre-filled issue · bot replies in ~15 s."
        if lang == "en"
        else "Клик по пустой клетке слева откроет Issue · бот ответит за ~15 с."
    )
    hist = state.get("history", [])[:2]
    if hist:
        prefix = "LOG: " if lang == "en" else "ХОДЫ: "
        log_line = prefix + "  ·  ".join(f"{h['mark']} {h['player']} → {h['cell']}" for h in hist)
    else:
        log_line = "LOG: no moves yet in this round" if lang == "en" else "ХОДЫ: в этой партии пока нет ходов"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 180" width="100%" role="img" aria-label="Tic-Tac-Toe scoreboard">
  <rect x="0" y="0" width="880" height="180" fill="{t['bg']}"/>
  <text x="0" y="12" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" fill="{t['ink3']}" letter-spacing="1.2">{html.escape(sub)}</text>
  <text x="0" y="50" font-family="{FONT_SANS}" font-size="36" font-weight="700" letter-spacing="-1.0" fill="{t['ink']}">{html.escape(title)}</text>
  <text x="880" y="46" text-anchor="end" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" fill="{status_col}" letter-spacing="0.9">{html.escape(status_label)}</text>
  <line x1="0" y1="68" x2="880" y2="68" stroke="{t['rule']}" stroke-width="1"/>

  <g transform="translate(0, 82)">
    <text x="0" y="12" font-family="{FONT_MONO}" font-size="10" fill="{t['ink3']}" letter-spacing="1.1">{lbl_p}</text>
    <text x="0" y="50" font-family="{FONT_SANS}" font-size="38" font-weight="700" fill="{t['ink']}">{pw}</text>

    <line x1="216" y1="0" x2="216" y2="56" stroke="{t['rule']}" stroke-width="1"/>
    <text x="242" y="12" font-family="{FONT_MONO}" font-size="10" fill="{t['ink3']}" letter-spacing="1.1">{lbl_d}</text>
    <text x="242" y="50" font-family="{FONT_SANS}" font-size="38" font-weight="700" fill="{t['ink2']}">{dr}</text>

    <line x1="432" y1="0" x2="432" y2="56" stroke="{t['rule']}" stroke-width="1"/>
    <text x="458" y="12" font-family="{FONT_MONO}" font-size="10" fill="{t['ink3']}" letter-spacing="1.1">{lbl_b}</text>
    <text x="458" y="50" font-family="{FONT_SANS}" font-size="38" font-weight="700" fill="{t['ink']}">{bw}</text>

    <line x1="648" y1="0" x2="648" y2="56" stroke="{t['rule']}" stroke-width="1"/>
    <text x="674" y="12" font-family="{FONT_MONO}" font-size="10" fill="{t['ink3']}" letter-spacing="1.1">{lbl_last}</text>
    <text x="674" y="44" font-family="{FONT_MONO}" font-size="20" font-weight="600" fill="{t['ink']}">{last_p}</text>
  </g>

  <line x1="0" y1="148" x2="880" y2="148" stroke="{t['rule']}" stroke-width="1"/>
  <text x="0" y="170" font-family="{FONT_MONO}" font-size="10.5" fill="{t['ink2']}">{html.escape(how)}</text>
  <text x="880" y="170" text-anchor="end" font-family="{FONT_MONO}" font-size="10.2" fill="{t['ink3']}">{html.escape(log_line)}</text>
</svg>'''


def render_reset_svg(theme_name: str, lang: str) -> str:
    t = THEMES[theme_name]
    lbl = "RESET BOARD  ↺" if lang == "en" else "НОВАЯ ПАРТИЯ  ↺"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 28" width="180" height="28">'
        f'<rect x="0.5" y="0.5" width="179" height="27" fill="{t["bg"]}" stroke="{t["rule_strong"]}" stroke-width="1"/>'
        f'<text x="90" y="18" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" fill="{t["ink2"]}" letter-spacing="0.9">{html.escape(lbl)}</text>'
        f'</svg>'
    )


def build_controls_md(state: dict, lang: str) -> str:
    board = state["board"]
    status = state["status"]
    base = f"https://github.com/{REPO}/issues/new"
    sfx = "" if lang == "en" else "-ru"

    def tile_html(i: int) -> str:
        pic = (
            f'<picture>'
            f'<source media="(prefers-color-scheme: dark)" srcset="./assets/ttt-c{i}-dark.svg" />'
            f'<source media="(prefers-color-scheme: light)" srcset="./assets/ttt-c{i}-light.svg" />'
            f'<img alt="Cell {i+1}" src="./assets/ttt-c{i}-light.svg" width="68" height="68" />'
            f'</picture>'
        )
        if not board[i] and status == "playing":
            url = f"{base}?title=ttt%3Amove%3A{i}&body=Move+on+cell+{i+1}"
            return f'<a href="{url}">{pic}</a>'
        return pic

    reset_url = f"{base}?title=ttt%3Areset&body=Reset+board"
    reset_btn = (
        f'<a href="{reset_url}">'
        f'<picture>'
        f'<source media="(prefers-color-scheme: dark)" srcset="./assets/ttt-reset{sfx}-dark.svg" />'
        f'<source media="(prefers-color-scheme: light)" srcset="./assets/ttt-reset{sfx}-light.svg" />'
        f'<img alt="Reset" src="./assets/ttt-reset{sfx}-light.svg" width="180" height="28" />'
        f'</picture></a>'
    )

    return "\n".join([
        f'<picture><source media="(prefers-color-scheme: dark)" srcset="./assets/sec-play{sfx}-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/sec-play{sfx}-light.svg" /><img alt="Play" src="./assets/sec-play{sfx}-light.svg" width="100%" /></picture>',
        "",
        "<table>",
        "  <tr>",
        '    <td valign="top" width="252">',
        f'      {tile_html(0)}{tile_html(1)}{tile_html(2)}<br/>',
        f'      {tile_html(3)}{tile_html(4)}{tile_html(5)}<br/>',
        f'      {tile_html(6)}{tile_html(7)}{tile_html(8)}',
        "    </td>",
        '    <td valign="top">',
        f'      <picture><source media="(prefers-color-scheme: dark)" srcset="./assets/ttt-panel{sfx}-dark.svg" /><source media="(prefers-color-scheme: light)" srcset="./assets/ttt-panel{sfx}-light.svg" /><img alt="Scoreboard" src="./assets/ttt-panel{sfx}-light.svg" width="100%" /></picture>',
        "      <br/><br/>",
        f'      {reset_btn}',
        "    </td>",
        "  </tr>",
        "</table>",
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
        (ROOT / "ttt_reply.txt").write_text(msg, encoding="utf-8")
        print(msg)
    else:
        save_state(state)

    win_line = state.get("win_line") or []
    for theme_name in ("dark", "light"):
        for i in range(9):
            (ASSETS / f"ttt-c{i}-{theme_name}.svg").write_text(
                render_tile_svg(i, state["board"][i], i in win_line, theme_name),
                encoding="utf-8",
            )
        for lang in ("en", "ru"):
            sfx = "" if lang == "en" else "-ru"
            (ASSETS / f"ttt-panel{sfx}-{theme_name}.svg").write_text(render_panel_svg(state, theme_name, lang), encoding="utf-8")
            (ASSETS / f"ttt-reset{sfx}-{theme_name}.svg").write_text(render_reset_svg(theme_name, lang), encoding="utf-8")

    update_readme(ROOT / "README.md", "en", state)
    update_readme(ROOT / "README.ru.md", "ru", state)
    print("Rendered Iter-3 clickable architectural ttt tiles & panels.")


if __name__ == "__main__":
    main()
