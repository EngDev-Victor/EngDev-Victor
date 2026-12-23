"""Generate assets/live-stats.svg from the GitHub API using the built-in token."""

import datetime
import html
import json
import os
import urllib.request

USER = os.environ.get("GH_USER", "EngDev-Victor")
TOKEN = os.environ.get("GH_TOKEN", "")
API = "https://api.github.com"
COLORS = {
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Python": "#3572A5",
    "Rust": "#dea584",
    "HTML": "#e34c26",
    "CSS": "#663399",
    "Shell": "#89e051",
}


def get(path):
    req = urllib.request.Request(
        API + path,
        headers={
            "Authorization": f"Bearer {TOKEN}" if TOKEN else "",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "profile-stats-action",
        },
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.load(resp)


def main():
    user = get(f"/users/{USER}")
    repos = []
    for page in range(1, 6):
        batch = get(f"/users/{USER}/repos?per_page=100&page={page}&type=owner&sort=updated")
        repos.extend(batch)
        if len(batch) < 100:
            break

    active = [r for r in repos if not r.get("archived") and not r.get("fork")]
    stars = sum(r.get("stargazers_count", 0) for r in repos)
    languages = {}
    for r in active:
        lang = r.get("language")
        if lang:
            languages[lang] = languages.get(lang, 0) + 1
    top = sorted(languages.items(), key=lambda kv: (-kv[1], kv[0]))[:4]
    total = sum(count for _, count in top) or 1

    stats = [
        ("PUBLIC REPOS", str(user.get("public_repos", len(repos)))),
        ("TOTAL STARS", str(stars)),
        ("FOLLOWERS", str(user.get("followers", 0))),
    ]
    boxes = []
    for i, (label, value) in enumerate(stats):
        x = 24 + i * 204
        boxes.append(
            f'<rect x="{x}" y="56" width="188" height="72" rx="10" fill="#161b22" stroke="#30363d"/>'
            f'<text x="{x + 94}" y="84" text-anchor="middle" fill="#8b949e" font-size="11" '
            f'font-family="Verdana, sans-serif" letter-spacing="1.2">{html.escape(label)}</text>'
            f'<text x="{x + 94}" y="114" text-anchor="middle" fill="#e6edf3" font-size="26" '
            f'font-weight="bold" font-family="Verdana, sans-serif">{html.escape(value)}</text>'
        )

    segments = []
    cursor = 24.0
    bar_width = 592.0
    for lang, count in top:
        w = bar_width * count / total
        segments.append(
            f'<rect x="{cursor:.1f}" y="152" width="{w:.1f}" height="12" rx="2" '
            f'fill="{COLORS.get(lang, "#58a6ff")}"/>'
        )
        cursor += w

    legend = []
    for i, (lang, count) in enumerate(top):
        x = 24 + (i % 2) * 296
        y = 186 + (i // 2) * 22
        legend.append(
            f'<circle cx="{x + 5}" cy="{y - 4}" r="4" fill="{COLORS.get(lang, "#58a6ff")}"/>'
            f'<text x="{x + 16}" y="{y}" fill="#c9d1d9" font-size="11" '
            f'font-family="Verdana, sans-serif">{html.escape(lang)} ({count})</text>'
        )

    date = datetime.date.today().isoformat()
    boxes_svg = "".join(boxes)
    segments_svg = "".join(segments)
    legend_svg = "".join(legend)
    who = html.escape(USER)
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="640" height="244" viewBox="0 0 640 244" role="img" aria-label="Live GitHub stats for {who}">
  <rect width="640" height="244" rx="14" fill="#0d1117" stroke="#30363d"/>
  <text x="24" y="34" fill="#58a6ff" font-size="14" font-weight="bold" font-family="Verdana, sans-serif">LIVE GITHUB STATS</text>
  <text x="616" y="34" text-anchor="end" fill="#8b949e" font-size="11" font-family="Verdana, sans-serif">@{who}</text>
  {boxes_svg}
  {segments_svg}
  {legend_svg}
  <text x="24" y="232" fill="#6e7681" font-size="10" font-family="Verdana, sans-serif">Top languages by active repositories · updated {date} by GitHub Actions</text>
</svg>
"""
    os.makedirs("assets", exist_ok=True)
    with open("assets/live-stats.svg", "w", encoding="utf-8") as f:
        f.write(svg)
    print("Wrote assets/live-stats.svg")


if __name__ == "__main__":
    main()
