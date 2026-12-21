"""Interactive GitHub Profile engine for Tic-Tac-Toe AI game and Visitor Guestbook."""

from __future__ import annotations

import datetime as dt
import hashlib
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
    """Render theme-aware plain-English HUD SVG for the 3x3 Tic-Tac-Toe game and scoreboard."""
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
    empty_num = "#94A3B8" if dark else "#64748B"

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
                f'<text x="{mx}" y="{my + 6}" text-anchor="middle" font-family="-apple-system,Segoe UI,sans-serif" '
                f'font-size="16" font-weight="700" fill="{empty_num}">{idx + 1}</text>'
            )

    last_player = html.escape(str(state.get("last_player", "nobody yet")))
    last_action = html.escape(sanitize_message(str(state.get("last_action", "")), max_len=66))
    status_lbl = "YOUR TURN (X)" if state.get("status") == "active" else (
        "AI WON" if state.get("winner") == "O" else ("VISITOR WON" if state.get("winner") == "X" else "TIE GAME")
    )
    status_col = accent if state.get("status") == "active" else win_col

    rx = 236
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 250" width="760" height="250" role="img" aria-label="Tic-Tac-Toe AI Game Board">'
        f'<rect x="0.5" y="0.5" width="759" height="249" rx="12" fill="{bg}" stroke="{border}"/>'
        f'<text x="24" y="27" font-family="-apple-system,Segoe UI,sans-serif" font-size="12.5" font-weight="700" fill="{accent}">'
        f'TIC-TAC-TOE GAME // YOU (X) vs MY AI (O)</text>'
        f'<circle cx="722" cy="22" r="4.5" fill="{status_col}">'
        f'<animate attributeName="opacity" values="1;0.3;1" dur="1.8s" repeatCount="indefinite"/></circle>'
        f'<text x="710" y="26" text-anchor="end" font-family="-apple-system,Segoe UI,sans-serif" font-size="11" font-weight="700" fill="{status_col}">{status_lbl}</text>'
        f'{"".join(cells_svg)}'
        f'<rect x="{rx}" y="44" width="500" height="184" rx="10" fill="{panel}" stroke="{border}"/>'
        f'<text x="{rx + 20}" y="70" font-family="-apple-system,Segoe UI,sans-serif" font-size="11" font-weight="700" fill="{muted}">LIVE SCOREBOARD</text>'
        f'<rect x="{rx + 20}" y="82" width="144" height="58" rx="8" fill="{bg}" stroke="{border}"/>'
        f'<text x="{rx + 92}" y="104" text-anchor="middle" font-family="-apple-system,Segoe UI,sans-serif" font-size="10.5" font-weight="700" fill="{o_col}">AI WINS (O)</text>'
        f'<text x="{rx + 92}" y="130" text-anchor="middle" font-family="-apple-system,Segoe UI,sans-serif" font-size="22" font-weight="700" fill="{fg}">{state["ai_wins"]}</text>'
        f'<rect x="{rx + 178}" y="82" width="144" height="58" rx="8" fill="{bg}" stroke="{border}"/>'
        f'<text x="{rx + 250}" y="104" text-anchor="middle" font-family="-apple-system,Segoe UI,sans-serif" font-size="10.5" font-weight="700" fill="{muted}">TIES</text>'
        f'<text x="{rx + 250}" y="130" text-anchor="middle" font-family="-apple-system,Segoe UI,sans-serif" font-size="22" font-weight="700" fill="{fg}">{state["draws"]}</text>'
        f'<rect x="{rx + 336}" y="82" width="144" height="58" rx="8" fill="{bg}" stroke="{border}"/>'
        f'<text x="{rx + 408}" y="104" text-anchor="middle" font-family="-apple-system,Segoe UI,sans-serif" font-size="10.5" font-weight="700" fill="{x_col}">VISITOR WINS (X)</text>'
        f'<text x="{rx + 408}" y="130" text-anchor="middle" font-family="-apple-system,Segoe UI,sans-serif" font-size="22" font-weight="700" fill="{fg}">{state["human_wins"]}</text>'
        f'<text x="{rx + 20}" y="168" font-family="-apple-system,Segoe UI,sans-serif" font-size="11.5" fill="{muted}">Last player: <tspan fill="{fg}" font-weight="700">{last_player}</tspan> · Games finished: <tspan fill="{accent}" font-weight="700">{state["games"]}</tspan></text>'
        f'<text x="{rx + 20}" y="191" font-family="-apple-system,Segoe UI,sans-serif" font-size="12" font-weight="600" fill="{fg}">{last_action}</text>'
        f'<text x="{rx + 20}" y="213" font-family="-apple-system,Segoe UI,sans-serif" font-size="10.5" fill="{muted}">Click any numbered square below, then click Submit on the next screen.</text>'
        f'</svg>'
    )


def render_guestbook_svg(gb: dict, theme: str) -> str:
    """Render theme-aware plain-English Visitor Guestbook SVG."""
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
    y0 = 68
    for i, item in enumerate(entries):
        y = y0 + i * 28
        user = html.escape(sanitize_username(str(item.get("user", "visitor")).lstrip("@")))
        date_str = html.escape(str(item.get("date", ""))[:10])
        msg = html.escape(sanitize_message(str(item.get("message", "")), max_len=58))
        rows_svg.append(
            f'<text x="24" y="{y}" font-family="-apple-system,Segoe UI,sans-serif" font-size="12">'
            f'<tspan fill="{muted}">{date_str} · </tspan>'
            f'<tspan fill="{accent}" font-weight="700">{user}</tspan>'
            f'<tspan fill="{muted}">: </tspan>'
            f'<tspan fill="{fg}">{msg}</tspan>'
            f'</text>'
        )

    cursor_y = y0 + len(entries) * 28 + 4
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 226" width="760" height="226" role="img" aria-label="Visitor Guestbook Messages">'
        f'<rect x="0.5" y="0.5" width="759" height="225" rx="12" fill="{bg}" stroke="{border}"/>'
        f'<rect x="1" y="1" width="758" height="36" rx="11" fill="{panel}"/>'
        f'<circle cx="22" cy="19" r="5" fill="#FF5F56"/>'
        f'<circle cx="38" cy="19" r="5" fill="#FFBD2E"/>'
        f'<circle cx="54" cy="19" r="5" fill="#27C93F"/>'
        f'<text x="74" y="23" font-family="-apple-system,Segoe UI,sans-serif" font-size="12" font-weight="700" fill="{fg}">'
        f'Visitor Guestbook — Recent Messages ({gb.get("total_visitors", len(entries))})</text>'
        f'<text x="738" y="23" text-anchor="end" font-family="-apple-system,Segoe UI,sans-serif" font-size="11" font-weight="700" fill="{green}">● ONLINE</text>'
        f'{"".join(rows_svg)}'
        f'<text x="24" y="{min(cursor_y, 206)}" font-family="-apple-system,Segoe UI,sans-serif" font-size="11.5" font-weight="600" fill="{accent}">'
        f'Want to say hi? Click "Write in Guestbook" above! _'
        f'<animate attributeName="opacity" values="1;0.35;1" dur="1.6s" repeatCount="indefinite"/></text>'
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
                cells.append(f'<td align="center" width="110"><strong>{val}</strong></td>')
            elif state.get("status") != "active":
                cells.append('<td align="center" width="110">·</td>')
            else:
                title = quote(f"arena: move {idx + 1}")
                body = quote(
                    "Step 2 of 2: Just click the green Submit / Create button on this page! "
                    "My automated bot will play your move, let the AI respond, and update my profile in ~15 seconds."
                )
                cells.append(f'<td align="center" width="110"><a href="{base}?title={title}&amp;body={body}"><strong>Play {idx + 1}</strong></a></td>')
        rows.append(f'  <tr>{"".join(cells)}</tr>')

    reset_title = quote("arena: reset")
    reset_body = quote("Click the green Submit / Create button to clear the Tic-Tac-Toe board for a fresh match!")
    reset_link = f"{base}?title={reset_title}&body={reset_body}"

    gb_title = quote("guestbook: Hi Suborno! Great AI projects.")
    gb_body = quote(
        "Replace the text after 'guestbook:' in the Title box above with your own note, "
        "then click the green Submit / Create button to post it to my profile!"
    )
    gb_link = f"{base}?title={gb_title}&body={gb_body}"

    lines = [
        ARENA_START,
        '<div align="center">',
        "",
    ]
    if state.get("status") != "active":
        winner = state.get("winner")
        end_msg = (
            "Match finished — AI won!"
            if winner == "O"
            else ("Match finished — You beat the AI!" if winner == "X" else "Match finished — Tie game!")
        )
        lines.extend([
            f"<p><strong>{end_msg}</strong> Click <strong>Start Over</strong> below for a new round.</p>",
            "",
        ])
    lines.extend([
        "<table>",
        *rows,
        "</table>",
        "",
        f'<a href="{reset_link}"><img src="https://img.shields.io/badge/NEW_GAME-Start_Over-0284C7?style=for-the-badge&labelColor=0F172A" alt="Start a new Tic-Tac-Toe game" height="28" /></a> '
        f'<a href="{gb_link}"><img src="https://img.shields.io/badge/GUESTBOOK-Write_a_Message-0369A1?style=for-the-badge&logo=github&logoColor=white&labelColor=0F172A" alt="Write a message in the Visitor Guestbook" height="28" /></a>',
        "",
        "</div>",
        ARENA_END,
    ])
    return "\n".join(lines)


def update_readme_svg_urls(readme_path: Path, versions: dict[str, str]) -> None:
    """Point arena/guestbook SVG URLs at raw.githubusercontent.com with ?v=<hash> to bust GitHub Camo cache."""
    content = readme_path.read_text(encoding="utf-8")
    updated = content
    for name, ver in versions.items():
        # Matches either local ./assets/<name>-(light|dark).svg or raw URL with optional ?v=...
        pattern = re.compile(
            rf'(?:\./assets/|https://raw\.githubusercontent\.com/{re.escape(REPO)}/main/assets/)'
            rf'({re.escape(name)}-(?:light|dark)\.svg)(?:\?v=[A-Za-z0-9_-]+)?'
        )
        updated = pattern.sub(
            rf'https://raw.githubusercontent.com/{REPO}/main/assets/\1?v={ver}',
            updated,
        )
    if updated != content:
        readme_path.write_text(updated, encoding="utf-8")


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
    """Process an arena issue command and mutate state; return friendly reply text."""
    player = sanitize_username(author)
    cmd = issue_title.strip().lower()

    if cmd.startswith("arena: reset") or cmd.startswith("arena: new"):
        state["board"] = [" "] * 9
        state["status"] = "active"
        state["winner"] = None
        state["win_line"] = None
        state["last_player"] = player
        state["last_action"] = "Fresh board ready! Pick square 1-9 below to play."
        return f"Fresh board ready! {player} started a new game — go back to my profile and pick any square (1–9)."

    m = re.match(r"arena:\s*(?:move\s*)?([1-9])\b", cmd)
    if not m:
        return (
            f"Hi {player}! To play, click a Play button on my profile (or use title `arena: move 1`..`9`). "
            "No changes were made."
        )

    pos = int(m.group(1)) - 1
    if state.get("status") != "active":
        return f"This game already finished ({state.get('winner')}). Click **Start Over** on my profile to play again!"

    board: list[str] = state["board"]
    if board[pos] != " ":
        return f"Square `{pos + 1}` is already taken by `{board[pos]}`. Go back and pick an open square!"

    board[pos] = "X"
    winner, line = check_winner(board)
    if winner == "X":
        state["human_wins"] += 1
        state["games"] += 1
        state["status"] = "finished"
        state["winner"] = "X"
        state["win_line"] = line
        state["last_player"] = player
        state["last_action"] = f"Square {pos + 1} (X) — You beat the AI!"
        return f"Amazing, {player}! You played square `{pos + 1}` and **won**! The scoreboard is updated on my profile."

    if winner == "draw":
        state["draws"] += 1
        state["games"] += 1
        state["status"] = "finished"
        state["winner"] = "draw"
        state["win_line"] = None
        state["last_player"] = player
        state["last_action"] = f"Square {pos + 1} (X) — Tie game!"
        return f"Nice match, {player}! You played square `{pos + 1}` and forced a **Tie** against the AI."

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
        state["last_action"] = f"You chose {pos + 1}, AI chose {ai_pos + 1} — AI wins!"
        return f"Move saved! You played `{pos + 1}`, **AI played `{ai_pos + 1}` and won!** Click **Start Over** on my profile for a rematch."

    if winner == "draw":
        state["draws"] += 1
        state["games"] += 1
        state["status"] = "finished"
        state["winner"] = "draw"
        state["win_line"] = None
        state["last_action"] = f"You chose {pos + 1}, AI chose {ai_pos + 1} — Tie game!"
        return f"Move saved! You played `{pos + 1}`, AI played `{ai_pos + 1}` — **Tie game!**"

    state["last_action"] = f"You chose {pos + 1}, AI chose {ai_pos + 1} — Your turn!"
    return f"Move saved, {player}! You played `{pos + 1}` and **my AI played `{ai_pos + 1}`**. Return to my profile and refresh to make your next move!"


def handle_guestbook_command(gb: dict, issue_title: str, issue_body: str, author: str) -> str:
    """Process a guestbook issue command and update recent entries."""
    player = sanitize_username(author)
    raw_msg = re.sub(r"^(?:guestbook|ping)\s*:\s*", "", issue_title.strip(), flags=re.I)
    if (not raw_msg or raw_msg.lower() == "hi suborno! great ai projects.") and issue_body.strip():
        candidate = issue_body.strip().splitlines()[0]
        if not candidate.lower().startswith("replace the text"):
            raw_msg = candidate or raw_msg
    msg = sanitize_message(raw_msg, max_len=58)
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")

    entries: list[dict] = gb.get("entries", [])
    entries.insert(0, {"user": player, "date": today, "message": msg})
    gb["entries"] = entries[:30]
    gb["total_visitors"] = int(gb.get("total_visitors", 0)) + 1
    return f"Thanks for saying hi, {player}! Your note `{msg}` is now live on my profile Guestbook."


def sync_all_assets(root: Path) -> None:
    """Render arena and guestbook SVGs and update README ARENA markers from JSON state."""
    arena_path = root / "data" / "arena.json"
    gb_path = root / "data" / "guestbook.json"
    assets = root / "assets"
    assets.mkdir(parents=True, exist_ok=True)

    arena = json.loads(arena_path.read_text(encoding="utf-8"))
    gb = json.loads(gb_path.read_text(encoding="utf-8"))

    versions: dict[str, str] = {}
    for theme in ("light", "dark"):
        arena_svg = render_arena_svg(arena, theme)
        gb_svg = render_guestbook_svg(gb, theme)
        (assets / f"arena-{theme}.svg").write_text(arena_svg, encoding="utf-8")
        (assets / f"guestbook-{theme}.svg").write_text(gb_svg, encoding="utf-8")
        if theme == "dark":
            versions["arena"] = hashlib.sha256(arena_svg.encode("utf-8")).hexdigest()[:8]
            versions["guestbook"] = hashlib.sha256(gb_svg.encode("utf-8")).hexdigest()[:8]

    readme = root / "README.md"
    if readme.exists() and ARENA_START in readme.read_text(encoding="utf-8"):
        update_readme_arena(readme, arena)
        update_readme_svg_urls(readme, versions)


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
