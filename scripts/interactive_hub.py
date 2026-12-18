"""Interactive GitHub Profile engine for Neural Arena (Minimax) and Terminal Guestbook."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
from pathlib import Path
from urllib.parse import quote

REPO = "subornoroychowdhury7-afk/subornoroychowdhury7-afk"
ARENA_START = "<!-- ARENA:START -->"
ARENA_END = "<!-- ARENA:END -->"

WIN_LINES = (
    (0, 1, 2),
    (3, 4, 5),
    (6, 7, 8),
    (0, 3, 6),
    (1, 4, 7),
    (2, 5, 8),
    (0, 4, 8),
    (2, 4, 6),
)


def sanitize_username(raw: str) -> str:
    """Return a clean @handle restricted to GitHub username characters."""
    cleaned = re.sub(r"[^A-Za-z0-9-]", "", raw or "")[:39]
    return f"@{cleaned}" if cleaned else "@visitor"


def sanitize_message(raw: str, max_len: int = 58) -> str:
    """Strip unsafe markup/control characters and normalize whitespace for SVG output."""
    text = re.sub(r"[\r\n\t]+", " ", raw or "")
    text = re.sub(r"[<>`]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_len:
        text = text[: max_len - 1].rstrip() + "…"
    return text or "Hello from GitHub!"


def check_winner(board: list[str]) -> tuple[str | None, list[int] | None]:
    """Check if X, O, or draw has occurred on the 3x3 board."""
    for a, b, c in WIN_LINES:
        if board[a] != " " and board[a] == board[b] == board[c]:
            return board[a], [a, b, c]
    if " " not in board:
        return "draw", None
    return None, None


def _minimax(board: list[str], maximizing: bool, depth: int) -> int:
    winner, _ = check_winner(board)
    if winner == "O":
        return 10 - depth
    if winner == "X":
        return depth - 10
    if winner == "draw":
        return 0

    best = -100 if maximizing else 100
    mark = "O" if maximizing else "X"
    for idx in range(9):
        if board[idx] == " ":
            board[idx] = mark
            score = _minimax(board, not maximizing, depth + 1)
            board[idx] = " "
            best = max(best, score) if maximizing else min(best, score)
    return best


def best_ai_move(board: list[str]) -> int:
    """Select the optimal Minimax move for O, preferring center then corners on ties."""
    preferred_order = (4, 0, 2, 6, 8, 1, 3, 5, 7)
    best_score = -100
    chosen = -1
    for idx in preferred_order:
        if board[idx] == " ":
            board[idx] = "O"
            score = _minimax(board, False, 0)
            board[idx] = " "
            if score > best_score:
                best_score = score
                chosen = idx
    return chosen


def render_arena_svg(state: dict, theme: str) -> str:
    """Render theme-aware cyber-HUD SVG for the 3x3 Neural Arena board and scoreboard."""
    dark = theme == "dark"
    bg = "#0D1117" if dark else "#FFFFFF"
    panel = "#161B22" if dark else "#F6F8FA"
    border = "#30363D" if dark else "#D0D7DE"
    accent = "#00E5FF" if dark else "#0284C7"
    x_col = "#00E5FF" if dark else "#0284C7"
    o_col = "#F472B6" if dark else "#DB2777"
    win_col = "#22C55E" if dark else "#16A34A"
    fg = "#E6EDF3" if dark else "#1F2328"
    muted = "#8B949E" if dark else "#57606A"
    empty_num = "#30363D" if dark else "#CBD5E1"

    board: list[str] = state["board"]
    win_line = set(state.get("win_line") or [])

    cells_svg = []
    cell_size = 56
    gap = 8
    ox, oy = 24, 44
    for idx in range(9):
        r, c = divmod(idx, 3)
        cx = ox + c * (cell_size + gap)
        cy = oy + r * (cell_size + gap)
        mark = board[idx]
        is_win = idx in win_line
        cell_stroke = win_col if is_win else (accent if mark == "X" else (o_col if mark == "O" else border))
        sw = "2" if is_win else "1.2"
        cells_svg.append(
            f'<rect x="{cx}" y="{cy}" width="{cell_size}" height="{cell_size}" rx="8" '
            f'fill="{panel}" stroke="{cell_stroke}" stroke-width="{sw}"/>'
        )
        mx, my = cx + cell_size / 2, cy + cell_size / 2
        if mark == "X":
            cells_svg.append(
                f'<path d="M{mx - 13},{my - 13} L{mx + 13},{my + 13} M{mx + 13},{my - 13} L{mx - 13},{my + 13}" '
                f'stroke="{x_col}" stroke-width="4" stroke-linecap="round"/>'
            )
        elif mark == "O":
            cells_svg.append(
                f'<circle cx="{mx}" cy="{my}" r="14" fill="none" stroke="{o_col}" stroke-width="4"/>'
            )
        else:
            cells_svg.append(
                f'<text x="{mx}" y="{my + 5}" text-anchor="middle" font-family="ui-monospace,Consolas,monospace" '
                f'font-size="14" font-weight="700" fill="{empty_num}">{idx + 1}</text>'
            )

    last_player = html.escape(str(state.get("last_player", "awaiting challenger")))
    last_action = html.escape(sanitize_message(str(state.get("last_action", "")), max_len=56))
    status_lbl = "ACTIVE" if state.get("status") == "active" else (
        "AI VICTORY" if state.get("winner") == "O" else ("CHALLENGER WIN" if state.get("winner") == "X" else "DRAW")
    )
    status_col = accent if state.get("status") == "active" else win_col

    rx = 236
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 250" width="760" height="250" role="img" aria-label="Neural Arena Tic-Tac-Toe HUD">'
        f'<rect x="0.5" y="0.5" width="759" height="249" rx="12" fill="{bg}" stroke="{border}"/>'
        f'<text x="24" y="27" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12" font-weight="700" fill="{accent}">'
        f'NEURAL ARENA // MINIMAX-O vs CHALLENGER-X</text>'
        f'<circle cx="716" cy="22" r="4.5" fill="{status_col}">'
        f'<animate attributeName="opacity" values="1;0.3;1" dur="1.8s" repeatCount="indefinite"/></circle>'
        f'<text x="704" y="26" text-anchor="end" font-family="ui-monospace,Consolas,monospace" font-size="11" font-weight="700" fill="{status_col}">{status_lbl}</text>'
        f'{"".join(cells_svg)}'
        f'<rect x="{rx}" y="44" width="500" height="184" rx="10" fill="{panel}" stroke="{border}"/>'
        f'<text x="{rx + 20}" y="72" font-family="ui-monospace,Consolas,monospace" font-size="11" fill="{muted}">SCOREBOARD TELEMETRY</text>'
        f'<rect x="{rx + 20}" y="84" width="144" height="58" rx="8" fill="{bg}" stroke="{border}"/>'
        f'<text x="{rx + 92}" y="106" text-anchor="middle" font-family="ui-monospace,Consolas,monospace" font-size="10" fill="{o_col}">MINIMAX AI (O)</text>'
        f'<text x="{rx + 92}" y="131" text-anchor="middle" font-family="ui-monospace,Consolas,monospace" font-size="22" font-weight="700" fill="{fg}">{state["ai_wins"]}</text>'
        f'<rect x="{rx + 178}" y="84" width="144" height="58" rx="8" fill="{bg}" stroke="{border}"/>'
        f'<text x="{rx + 250}" y="106" text-anchor="middle" font-family="ui-monospace,Consolas,monospace" font-size="10" fill="{muted}">DRAWS</text>'
        f'<text x="{rx + 250}" y="131" text-anchor="middle" font-family="ui-monospace,Consolas,monospace" font-size="22" font-weight="700" fill="{fg}">{state["draws"]}</text>'
        f'<rect x="{rx + 336}" y="84" width="144" height="58" rx="8" fill="{bg}" stroke="{border}"/>'
        f'<text x="{rx + 408}" y="106" text-anchor="middle" font-family="ui-monospace,Consolas,monospace" font-size="10" fill="{x_col}">CHALLENGERS (X)</text>'
        f'<text x="{rx + 408}" y="131" text-anchor="middle" font-family="ui-monospace,Consolas,monospace" font-size="22" font-weight="700" fill="{fg}">{state["human_wins"]}</text>'
        f'<text x="{rx + 20}" y="170" font-family="ui-monospace,Consolas,monospace" font-size="11" fill="{muted}">LAST CHALLENGER: <tspan fill="{fg}" font-weight="700">{last_player}</tspan> · GAMES: <tspan fill="{accent}" font-weight="700">{state["games"]}</tspan></text>'
        f'<text x="{rx + 20}" y="194" font-family="ui-monospace,Consolas,monospace" font-size="11.5" fill="{fg}">&gt; {last_action}</text>'
        f'<text x="{rx + 20}" y="214" font-family="ui-monospace,Consolas,monospace" font-size="10" fill="{muted}">Click any numbered square below to trigger a real GitHub Action turn.</text>'
        f'</svg>'
    )


def render_guestbook_svg(gb: dict, theme: str) -> str:
    """Render theme-aware holographic terminal guestbook SVG."""
    dark = theme == "dark"
    bg = "#0D1117" if dark else "#FFFFFF"
    panel = "#161B22" if dark else "#F6F8FA"
    border = "#30363D" if dark else "#D0D7DE"
    accent = "#00E5FF" if dark else "#0284C7"
    fg = "#E6EDF3" if dark else "#1F2328"
    muted = "#8B949E" if dark else "#57606A"
    green = "#22C55E" if dark else "#16A34A"

    entries = gb.get("entries", [])[:5]
    rows_svg = []
    y0 = 70
    for i, item in enumerate(entries):
        y = y0 + i * 28
        user = html.escape(sanitize_username(str(item.get("user", "visitor")).lstrip("@")))
        date_str = html.escape(str(item.get("date", ""))[:10])
        msg = html.escape(sanitize_message(str(item.get("message", "")), max_len=58))
        rows_svg.append(
            f'<text x="24" y="{y}" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="11.5">'
            f'<tspan fill="{muted}">[{date_str}] </tspan>'
            f'<tspan fill="{accent}" font-weight="700">{user}</tspan>'
            f'<tspan fill="{muted}">:~$ </tspan>'
            f'<tspan fill="{fg}">{msg}</tspan>'
            f'</text>'
        )

    cursor_y = y0 + len(entries) * 28
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 226" width="760" height="226" role="img" aria-label="Holographic Terminal Guestbook">'
        f'<rect x="0.5" y="0.5" width="759" height="225" rx="12" fill="{bg}" stroke="{border}"/>'
        f'<rect x="1" y="1" width="758" height="36" rx="11" fill="{panel}"/>'
        f'<circle cx="22" cy="19" r="5" fill="#FF5F56"/>'
        f'<circle cx="38" cy="19" r="5" fill="#FFBD2E"/>'
        f'<circle cx="54" cy="19" r="5" fill="#27C93F"/>'
        f'<text x="74" y="23" font-family="ui-monospace,Consolas,monospace" font-size="11.5" font-weight="700" fill="{fg}">'
        f'suborno@neural-hub:~/guestbook — LIVE SIGNALS ({gb.get("total_visitors", len(entries))})</text>'
        f'<text x="738" y="23" text-anchor="end" font-family="ui-monospace,Consolas,monospace" font-size="10.5" font-weight="700" fill="{green}">● RECEIVING</text>'
        f'{"".join(rows_svg)}'
        f'<text x="24" y="{min(cursor_y, 206)}" font-family="ui-monospace,Consolas,monospace" font-size="11.5" fill="{accent}">'
        f'visitor@github:~$ _'
        f'<animate attributeName="opacity" values="1;0;1" dur="1.1s" repeatCount="indefinite"/></text>'
        f'</svg>'
    )


def render_arena_markdown(state: dict) -> str:
    """Build clickable 3x3 control matrix for README.md inside ARENA markers."""
    board: list[str] = state["board"]
    base = f"https://github.com/{REPO}/issues/new"
    rows = []
    for r in range(3):
        cells = []
        for c in range(3):
            idx = r * 3 + c
            val = board[idx]
            if val != " ":
                cells.append(f"**` {val} `**")
            elif state.get("status") != "active":
                cells.append("` · `")
            else:
                title = quote(f"arena: move {idx + 1}")
                body = quote("Just click **Submit new issue** below — GitHub Actions will play your move and the Minimax AI response automatically!")
                cells.append(f"[**` {idx + 1} `**]({base}?title={title}&body={body})")
        rows.append(f"| {' | '.join(cells)} |")

    reset_title = quote("arena: reset")
    reset_body = quote("Click **Submit new issue** to reset the Neural Arena board for a fresh match!")
    reset_link = f"{base}?title={reset_title}&body={reset_body}"

    gb_title = quote("guestbook: Hello Suborno! Great AI/ML profile.")
    gb_body = quote("Edit the text after `guestbook:` in the title above, then click **Submit new issue** to appear on the live terminal feed!")
    gb_link = f"{base}?title={gb_title}&body={gb_body}"

    lines = [
        ARENA_START,
        '<div align="center">',
        "",
        "| Play X | Click Square | Submit Issue |",
        "| :---: | :---: | :---: |",
        *rows,
        "",
        f'<a href="{reset_link}"><img src="https://img.shields.io/badge/NEW_GAME-Reset_Board-0284C7?style=for-the-badge&labelColor=0F172A" alt="Reset Neural Arena board" height="28" /></a> '
        f'<a href="{gb_link}"><img src="https://img.shields.io/badge/PING_TERMINAL-Sign_Guestbook-0369A1?style=for-the-badge&logo=github&logoColor=white&labelColor=0F172A" alt="Sign Holographic Guestbook" height="28" /></a>',
        "",
        "</div>",
        ARENA_END,
    ]
    return "\n".join(lines)


def update_readme_arena(readme_path: Path, state: dict) -> None:
    """Replace the block between ARENA markers in README.md."""
    content = readme_path.read_text(encoding="utf-8")
    block = render_arena_markdown(state)
    pattern = re.compile(rf"{re.escape(ARENA_START)}.*?{re.escape(ARENA_END)}", re.S)
    if not pattern.search(content):
        raise ValueError("ARENA markers not found in README.md")
    updated = pattern.sub(lambda _: block, content, count=1)
    readme_path.write_text(updated, encoding="utf-8")


def handle_arena_command(state: dict, issue_title: str, author: str) -> str:
    """Process an arena issue command and mutate state; return markdown reply text."""
    player = sanitize_username(author)
    cmd = issue_title.strip().lower()

    if cmd.startswith("arena: reset") or cmd.startswith("arena: new"):
        state["board"] = [" "] * 9
        state["status"] = "active"
        state["winner"] = None
        state["win_line"] = None
        state["last_player"] = player
        state["last_action"] = f"{player} reset the board — your turn (X)!"
        return f"Board reset by {player}! Square 1–9 is open — return to the profile README to play."

    m = re.match(r"arena:\s*(?:move\s*)?([1-9])\b", cmd)
    if not m:
        return (
            f"Hi {player}! To make a move, use title `arena: move <1-9>` (or `arena: reset`). "
            "No changes were made."
        )

    pos = int(m.group(1)) - 1
    if state.get("status") != "active":
        return f"This match has already ended (`{state.get('winner')}`). Click **New Game** on the README to start a fresh match!"

    board: list[str] = state["board"]
    if board[pos] != " ":
        return f"Square `{pos + 1}` is already occupied by `{board[pos]}`. Pick an open numbered square on the README!"

    board[pos] = "X"
    winner, line = check_winner(board)
    if winner == "X":
        state["human_wins"] += 1
        state["games"] += 1
        state["status"] = "finished"
        state["winner"] = "X"
        state["win_line"] = line
        state["last_player"] = player
        state["last_action"] = f"{player} played {pos + 1} and beat the AI!"
        return f"GG {player}! You played square `{pos + 1}` and **won**! Scoreboard updated on the profile README."

    if winner == "draw":
        state["draws"] += 1
        state["games"] += 1
        state["status"] = "finished"
        state["winner"] = "draw"
        state["win_line"] = None
        state["last_player"] = player
        state["last_action"] = f"{player} played {pos + 1} — match ended in a Draw!"
        return f"Well played {player}! You played square `{pos + 1}` and forced a **Draw** against Minimax AI."

    ai_pos = best_ai_move(board)
    board[ai_pos] = "O"
    winner, line = check_winner(board)
    state["last_player"] = player
    if winner == "O":
        state["ai_wins"] += 1
        state["games"] += 1
        state["status"] = "finished"
        state["winner"] = "O"
        state["win_line"] = line
        state["last_action"] = f"{player}→{pos + 1} | Minimax AI→{ai_pos + 1} (AI wins!)"
        return f"Move recorded: {player} played `{pos + 1}`, **Minimax AI played `{ai_pos + 1}` and won!** Click New Game on the profile for a rematch."

    if winner == "draw":
        state["draws"] += 1
        state["games"] += 1
        state["status"] = "finished"
        state["winner"] = "draw"
        state["win_line"] = None
        state["last_action"] = f"{player}→{pos + 1} | AI→{ai_pos + 1} (Draw!)"
        return f"Move recorded: {player} played `{pos + 1}`, AI played `{ai_pos + 1}` — **Draw!**"

    state["last_action"] = f"{player}→{pos + 1} | Minimax AI→{ai_pos + 1} (Your turn!)"
    return f"Move recorded! {player} played `{pos + 1}`, **Minimax AI countered at `{ai_pos + 1}`**. Check the updated board on my profile!"


def handle_guestbook_command(gb: dict, issue_title: str, issue_body: str, author: str) -> str:
    """Process a guestbook issue command and update recent entries."""
    player = sanitize_username(author)
    raw_msg = re.sub(r"^(?:guestbook|ping)\s*:\s*", "", issue_title.strip(), flags=re.I)
    if not raw_msg or raw_msg.lower() == "hello suborno! great ai/ml profile." and issue_body.strip():
        candidate = issue_body.strip().splitlines()[0]
        if not candidate.lower().startswith("edit the text"):
            raw_msg = candidate or raw_msg
    msg = sanitize_message(raw_msg, max_len=58)
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")

    entries: list[dict] = gb.get("entries", [])
    entries.insert(0, {"user": player, "date": today, "message": msg})
    gb["entries"] = entries[:30]
    gb["total_visitors"] = int(gb.get("total_visitors", 0)) + 1
    return f"Signal received, {player}! Logged `{msg}` to my holographic terminal guestbook."


def sync_all_assets(root: Path) -> None:
    """Render arena and guestbook SVGs and update README ARENA markers from JSON state."""
    arena_path = root / "data" / "arena.json"
    gb_path = root / "data" / "guestbook.json"
    assets = root / "assets"
    assets.mkdir(parents=True, exist_ok=True)

    arena = json.loads(arena_path.read_text(encoding="utf-8"))
    gb = json.loads(gb_path.read_text(encoding="utf-8"))

    for theme in ("light", "dark"):
        (assets / f"arena-{theme}.svg").write_text(render_arena_svg(arena, theme), encoding="utf-8")
        (assets / f"guestbook-{theme}.svg").write_text(render_guestbook_svg(gb, theme), encoding="utf-8")

    readme = root / "README.md"
    if readme.exists() and ARENA_START in readme.read_text(encoding="utf-8"):
        update_readme_arena(readme, arena)


def main() -> None:
    root = Path(os.environ.get("REPO_ROOT", ".")).resolve()
    title = os.environ.get("ISSUE_TITLE", "").strip()
    body = os.environ.get("ISSUE_BODY", "")
    author = os.environ.get("ISSUE_AUTHOR", "visitor")

    arena_path = root / "data" / "arena.json"
    gb_path = root / "data" / "guestbook.json"
    arena = json.loads(arena_path.read_text(encoding="utf-8"))
    gb = json.loads(gb_path.read_text(encoding="utf-8"))

    reply = "Refreshed interactive profile SVGs."
    low = title.lower()
    if low.startswith("arena:"):
        reply = handle_arena_command(arena, title, author)
        arena_path.write_text(json.dumps(arena, indent=2) + "\n", encoding="utf-8")
    elif low.startswith(("guestbook:", "ping:")):
        reply = handle_guestbook_command(gb, title, body, author)
        gb_path.write_text(json.dumps(gb, indent=2) + "\n", encoding="utf-8")

    sync_all_assets(root)

    reply_file = os.environ.get("REPLY_OUTPUT_FILE")
    if reply_file:
        Path(reply_file).write_text(reply, encoding="utf-8")
    print(reply)


if __name__ == "__main__":
    main()
