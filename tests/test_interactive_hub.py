"""Unit tests for Neural Arena Minimax engine, Guestbook sanitizer, and SVG rendering."""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import interactive_hub as hub  # noqa: E402


def test_minimax_blocks_immediate_win_and_takes_winning_move():
    # O can win immediately at index 2
    board = ["O", "O", " ", "X", "X", " ", " ", " ", " "]
    assert hub.best_ai_move(board) == 2

    # X threatens win at 2, O must block
    board_block = ["X", "X", " ", " ", "O", " ", " ", " ", " "]
    assert hub.best_ai_move(board_block) == 2


def test_arena_gameplay_and_reset(tmp_path: Path):
    state = {
        "board": [" "] * 9,
        "ai_wins": 0,
        "human_wins": 0,
        "draws": 0,
        "games": 0,
        "last_player": "none",
        "last_action": "",
        "status": "active",
        "winner": None,
        "win_line": None,
    }
    reply = hub.handle_arena_command(state, "arena: move 1", "octo-cat")
    assert "@octo-cat" in reply
    assert state["board"][0] == "X"
    assert state["board"][4] == "O"  # optimal center counter

    # Occupied square rejects cleanly
    dup = hub.handle_arena_command(state, "arena: move 1", "other")
    assert "already taken" in dup

    # Reset clears board
    rst = hub.handle_arena_command(state, "arena: reset", "octo-cat")
    assert "new game" in rst.lower()
    assert state["board"] == [" "] * 9
    assert state["status"] == "active"


def test_guestbook_sanitization_and_valid_xml():
    gb = {"total_visitors": 1, "entries": []}
    reply = hub.handle_guestbook_command(
        gb,
        'guestbook: <script>alert("xss")</script> & cool profile! \n\tmore',
        "",
        "bad<user>_name!123",
    )
    assert "Thanks for saying hi" in reply
    entry = gb["entries"][0]
    assert entry["user"] == "@badusername123"
    assert "<" not in entry["message"] and ">" not in entry["message"]

    for theme in ("light", "dark"):
        svg_gb = hub.render_guestbook_svg(gb, theme)
        ET.fromstring(svg_gb)

        arena = {
            "board": ["X", "O", " ", " ", "X", " ", " ", " ", "O"],
            "ai_wins": 1,
            "human_wins": 0,
            "draws": 2,
            "games": 3,
            "last_player": "@badusername123",
            "last_action": "A <test> & move",
            "status": "active",
            "winner": None,
            "win_line": None,
        }
        svg_ar = hub.render_arena_svg(arena, theme)
        ET.fromstring(svg_ar)


def test_readme_marker_replacement(tmp_path: Path):
    readme = tmp_path / "README.md"
    readme.write_text(
        f"Top\n\n{hub.ARENA_START}\nold\n{hub.ARENA_END}\n\nBottom\n",
        encoding="utf-8",
    )
    state = {
        "board": ["X"] + [" "] * 8,
        "status": "active",
    }
    hub.update_readme_arena(readme, state)
    out = readme.read_text(encoding="utf-8")
    assert "Top" in out and "Bottom" in out
    assert "<strong>X</strong>" in out
    assert "arena%3A%20move%202" in out
