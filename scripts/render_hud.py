"""Generate animated Telemetry HUD SVG synced with real project numbers and GitHub activity."""

from __future__ import annotations

import json
import os
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GH_USERNAME", "subornoroychowdhury7-afk")


def fetch_github_counts(username: str) -> tuple[int, int]:
    """Fetch public repository count and total stars safely from GitHub API."""
    try:
        req = urllib.request.Request(
            f"https://api.github.com/users/{username}/repos?per_page=100",
            headers={"User-Agent": "Mozilla/5.0", "Accept": "application/vnd.github+json"},
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            repos = json.loads(resp.read().decode("utf-8"))
        if isinstance(repos, list):
            total_repos = len(repos)
            stars = sum(int(r.get("stargazers_count", 0)) for r in repos)
            return total_repos, stars
    except Exception:
        pass
    return 11, 1


def build_hud_svg(theme: str, repo_count: int, stars: int) -> str:
    dark = theme == "dark"
    bg = "#0D1117" if dark else "#FFFFFF"
    panel = "#161B22" if dark else "#F6F8FA"
    border = "#30363D" if dark else "#D0D7DE"
    accent = "#00E5FF" if dark else "#0284C7"
    accent2 = "#38BDF8" if dark else "#0369A1"
    fg = "#E6EDF3" if dark else "#1F2328"
    muted = "#8B949E" if dark else "#57606A"
    green = "#22C55E" if dark else "#16A34A"

    metrics = [
        ("SUPPORT TICKETS AI", "85,900+", "Spots unhappy shoppers", 85),
        ("RESTAURANT MAPS", "9,550+", "Dining hubs analyzed", 78),
        ("STOCK FORECAST AI", "185 Mos", "15+ yrs price data", 74),
        ("OFFLINE CHATBOT", "6 GB GPU", "Runs privately on laptop", 72),
    ]

    cards = []
    cx0, cy0 = 186, 46
    cw, ch, gap = 140, 82, 10
    for i, (label, val, sub, pct) in enumerate(metrics):
        x = cx0 + i * (cw + gap)
        bar_w = int((cw - 24) * pct / 100)
        cards.append(
            f'<g>'
            f'<rect x="{x}" y="{cy0}" width="{cw}" height="{ch}" rx="8" fill="{panel}" stroke="{border}"/>'
            f'<text x="{x + 12}" y="{cy0 + 20}" font-family="-apple-system,Segoe UI,sans-serif" font-size="9.5" font-weight="700" fill="{muted}">{label}</text>'
            f'<text x="{x + 12}" y="{cy0 + 44}" font-family="-apple-system,Segoe UI,sans-serif" font-size="16" font-weight="700" fill="{accent}">{val}</text>'
            f'<text x="{x + 12}" y="{cy0 + 60}" font-family="-apple-system,Segoe UI,sans-serif" font-size="9" fill="{muted}">{sub}</text>'
            f'<rect x="{x + 12}" y="{cy0 + 69}" width="{cw - 24}" height="4" rx="2" fill="{border}"/>'
            f'<rect x="{x + 12}" y="{cy0 + 69}" width="{bar_w}" height="4" rx="2" fill="{accent2}">'
            f'<animate attributeName="width" from="0" to="{bar_w}" dur="1.2s" fill="freeze"/>'
            f'</rect>'
            f'</g>'
        )

    rx, ry = 94, 84
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 146" width="800" height="146" role="img" aria-label="AI and ML Project Highlights Radar">'
        f'<rect x="0.5" y="0.5" width="799" height="145" rx="12" fill="{bg}" stroke="{border}"/>'
        f'<text x="20" y="25" font-family="-apple-system,Segoe UI,sans-serif" font-size="11.5" font-weight="700" fill="{accent}">'
        f'AI PROJECT HIGHLIGHTS // REAL-WORLD SCALE</text>'
        f'<circle cx="776" cy="21" r="4" fill="{green}">'
        f'<animate attributeName="opacity" values="1;0.25;1" dur="1.6s" repeatCount="indefinite"/></circle>'
        f'<text x="765" y="25" text-anchor="end" font-family="-apple-system,Segoe UI,sans-serif" font-size="10.5" font-weight="700" fill="{green}">'
        f'{repo_count} PROJECTS · {stars}★ · 6 LIVE WEB APPS</text>'
        f'<rect x="20" y="46" width="150" height="82" rx="8" fill="{panel}" stroke="{border}"/>'
        f'<circle cx="{rx}" cy="{ry}" r="26" fill="none" stroke="{border}" stroke-width="1"/>'
        f'<circle cx="{rx}" cy="{ry}" r="15" fill="none" stroke="{border}" stroke-width="1"/>'
        f'<circle cx="{rx}" cy="{ry}" r="4.5" fill="{accent}"/>'
        f'<line x1="{rx}" y1="{ry}" x2="{rx}" y2="{ry - 26}" stroke="{accent}" stroke-width="2" stroke-linecap="round">'
        f'<animateTransform attributeName="transform" type="rotate" from="0 {rx} {ry}" to="360 {rx} {ry}" dur="3.6s" repeatCount="indefinite"/></line>'
        f'<text x="{rx}" y="121" text-anchor="middle" font-family="-apple-system,Segoe UI,sans-serif" font-size="9" font-weight="600" fill="{muted}">LIVE AI RADAR</text>'
        f'{"".join(cards)}'
        f'</svg>'
    )


def main() -> None:
    root = Path(os.environ.get("REPO_ROOT", ".")).resolve()
    assets = root / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    repo_count, stars = fetch_github_counts(USERNAME)
    for theme in ("light", "dark"):
        svg = build_hud_svg(theme, repo_count, stars)
        (assets / f"hud-{theme}.svg").write_text(svg, encoding="utf-8")
        print(f"Wrote assets/hud-{theme}.svg (repos={repo_count}, stars={stars})")


if __name__ == "__main__":
    main()
