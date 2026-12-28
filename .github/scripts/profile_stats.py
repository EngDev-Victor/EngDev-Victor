"""Generate light and dark assets/live-stats SVG cards using the GitHub API."""

import datetime
import html
import json
import os
import urllib.request

USER = os.environ.get("GH_USER", "EngDev-Victor")
TOKEN = os.environ.get("GH_TOKEN", "")
API = "https://api.github.com"
LANG_COLORS = {
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "Python": "#3572A5",
    "Rust": "#dea584",
    "HTML": "#e34c26",
    "CSS": "#663399",
    "Shell": "#89e051",
}
THEMES = {
    "dark": {
        "bg": "#0d1117", "border": "#30363d", "box": "#161b22",
        "label": "#8b949e", "value": "#e6edf3", "text": "#c9d1d9",
        "accent": "#58a6ff", "muted": "#8b949e",
    },
    "light": {
        "bg": "#ffffff", "border": "#d0d7de", "box": "#f6f8fa",
        "label": "#57606a", "value": "#1f2328", "text": "#24292f",
        "accent": "#0969da", "muted": "#656d76",
    },
}


def get(path):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "profile-stats-action",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(API + path, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.load(resp)


def render_svg(who, values, top, date_str, theme):
    p = THEMES[theme]
    stats = [("PUBLIC REPOS", values[0]), ("TOTAL STARS", values[1]), ("FOLLOWERS", values[2])]
    boxes = []
    for i, (label, value) in enumerate(stats):
        x = 24 + i * 204
        boxes.append(
            f'<rect x="{x}" y="56" width="188" height="72" rx="10" fill="{p["box"]}" stroke="{p["border"]}"/>'
            f'<text x="{x + 94}" y="84" text-anchor="middle" fill="{p["label"]}" font-size="11" '
            f'font-family="Verdana, sans-serif" letter-spacing="1.2">{html.escape(label)}</text>'
            f'<text x="{x + 94}" y="114" text-anchor="middle" fill="{p["value"]}" font-size="26" '
            f'font-weight="bold" font-family="Verdana, sans-serif">{html.escape(value)}</text>'
        )

    segments = []
    cursor = 24.0
    bar_width = 592.0
    for lang, count in top:
        w = bar_width * count / total_for(top)
        color = LANG_COLORS.get(lang, p["accent"])
        segments.append(
            f'<rect x="{cursor:.1f}" y="150" width="{w:.1f}" height="12" rx="2" fill="{color}"/>'
        )
        cursor += w

    legend = []
    for i, (lang, count) in enumerate(top):
        x = 24 + (i % 2) * 296
        y = 186 + (i // 2) * 22
        color = LANG_COLORS.get(lang, p["accent"])
        legend.append(
            f'<circle cx="{x + 5}" cy="{y - 4}" r="4" fill="{color}"/>'
            f'<text x="{x + 16}" y="{y}" fill="{p["text"]}" font-size="11" '
            f'font-family="Verdana, sans-serif">{html.escape(lang)} ({count})</text>'
        )

    esc_who = html.escape(who)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="640" height="244" viewBox="0 0 640 244" role="img" aria-label="GitHub stats for {esc_who}">
  <rect x="0.5" y="0.5" width="639" height="243" rx="14" fill="{p["bg"]}" stroke="{p["border"]}"/>
  <text x="24" y="34" fill="{p["accent"]}" font-size="14" font-weight="bold" font-family="Verdana, sans-serif">GITHUB STATS</text>
  <text x="616" y="34" text-anchor="end" fill="{p["muted"]}" font-size="11" font-family="Verdana, sans-serif">@{esc_who}</text>
  {''.join(boxes)}
  {''.join(segments)}
  {''.join(legend)}
  <text x="24" y="230" fill="{p["muted"]}" font-size="10" font-family="Verdana, sans-serif">Top languages by active repositories · updated {date_str}</text>
</svg>
"""


def total_for(top):
    return sum(count for _, count in top) or 1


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
    values = (str(user.get("public_repos", len(repos))), str(stars), str(user.get("followers", 0)))
    date_str = datetime.date.today().isoformat()

    os.makedirs("assets", exist_ok=True)
    for theme, filename in [("dark", "live-stats.svg"), ("light", "live-stats-light.svg")]:
        with open(os.path.join("assets", filename), "w", encoding="utf-8") as f:
            f.write(render_svg(USER, values, top, date_str, theme))
        print(f"Wrote assets/{filename}")


if __name__ == "__main__":
    main()
