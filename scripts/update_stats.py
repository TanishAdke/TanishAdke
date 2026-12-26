#!/usr/bin/env python3
"""Generate dark & light adaptive GitHub stats SVGs using only Python stdlib."""

import json
import os
import urllib.request
from datetime import datetime, timezone

USERNAME = os.environ.get("GITHUB_USERNAME", "TanishAdke")
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN", "")
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")

LANG_COLORS = {
    "TypeScript": "#3178c6",
    "Rust": "#dea584",
    "Python": "#3572A5",
    "C#": "#178600",
    "JavaScript": "#f1e05a",
    "Java": "#b07219",
    "HTML": "#e34c26",
    "CSS": "#663399",
    "PowerShell": "#012456",
    "C++": "#f34b7d",
    "C": "#555555",
    "Dockerfile": "#384d54",
    "Batchfile": "#C1F12E",
}

EXCLUDE_GENERATED = {"WinStartup-Cleaner", "YouTubeDownloader"}


def graphql(query, variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode("utf-8"),
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "TanishAdke-profile-stats",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if "errors" in payload:
        raise RuntimeError(payload["errors"])
    return payload["data"]


def fetch_stats():
    q = """
    query($login: String!) {
      user(login: $login) {
        followers { totalCount }
        contributionsCollection {
          contributionCalendar { totalContributions }
        }
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC) {
          totalCount
          nodes {
            name
            stargazerCount
            languages(first: 8, orderBy: {field: SIZE, direction: DESC}) {
              edges { size node { name } }
            }
          }
        }
      }
    }
    """
    user = graphql(q, {"login": USERNAME})["user"]
    repos = user["repositories"]["nodes"]
    total_repos = user["repositories"]["totalCount"]
    total_stars = sum(r["stargazerCount"] for r in repos)
    followers = user["followers"]["totalCount"]
    contribs = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]

    lang_bytes = {}
    for r in repos:
        if r["name"] == USERNAME:
            continue
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            if r["name"] in EXCLUDE_GENERATED and name in ("HTML", "TeX"):
                continue
            lang_bytes[name] = lang_bytes.get(name, 0) + edge["size"]

    total_bytes = sum(lang_bytes.values()) or 1
    top_langs = sorted(lang_bytes.items(), key=lambda x: -x[1])[:6]
    langs = [
        (name, round(size * 100.0 / total_bytes, 1), LANG_COLORS.get(name, "#8b949e"))
        for name, size in top_langs
    ]
    return {
        "repos": total_repos,
        "stars": total_stars,
        "followers": followers,
        "contribs": contribs,
        "langs": langs,
        "updated": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }


def render_svg(stats, dark=True):
    bg = "#0d1117" if dark else "#ffffff"
    border = "#30363d" if dark else "#d0d7de"
    divider = "#21262d" if dark else "#e5e9ee"
    title = "#e6edf3" if dark else "#1f2328"
    muted = "#8b949e" if dark else "#59636e"
    accent = "#58a6ff" if dark else "#0969da"
    bar_bg = "#21262d" if dark else "#eaeef2"

    bar_x, bar_y, bar_w, bar_h = 432, 68, 372, 10
    total_pct = sum(p for _, p, _ in stats["langs"]) or 1.0
    segments = []
    cur_x = bar_x
    for i, (name, pct, color) in enumerate(stats["langs"]):
        w = (bar_w - (cur_x - bar_x)) if i == len(stats["langs"]) - 1 else round(bar_w * (pct / total_pct), 2)
        if w > 0:
            segments.append(f'<rect x="{cur_x:.2f}" y="{bar_y}" width="{w:.2f}" height="{bar_h}" fill="{color}"/>')
        cur_x += w

    legend_items = []
    for i, (name, pct, color) in enumerate(stats["langs"]):
        col = i % 3
        row = i // 3
        lx = 432 + col * 128
        ly = 104 + row * 28
        legend_items.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4.5" fill="{color}"/>'
            f'<text x="{lx + 15}" y="{ly}" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif" font-size="12" fill="{title}">{name}</text>'
            f'<text x="{lx + 15}" y="{ly + 14}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" fill="{muted}">{pct:.1f}%</text>'
        )

    metrics = [
        ("Public Repos", str(stats["repos"]), 36, 86),
        ("Total Stars", str(stats["stars"]), 216, 86),
        ("Followers", str(stats["followers"]), 36, 146),
        ("Contributions (1y)", str(stats["contribs"]), 216, 146),
    ]
    metric_svg = "\n  ".join(
        f'<text x="{x}" y="{y}" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="24" font-weight="700" fill="{title}">{val}</text>'
        f'<text x="{x}" y="{y + 18}" font-family="-apple-system, BlinkMacSystemFont, \'Segoe UI\', Helvetica, Arial, sans-serif" font-size="12" fill="{muted}">{label}</text>'
        for label, val, x, y in metrics
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="840" height="190" viewBox="0 0 840 190" role="img" aria-label="GitHub Overview for {USERNAME}">
  <defs>
    <clipPath id="bar-clip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5"/>
    </clipPath>
  </defs>
  <rect width="840" height="190" rx="12" fill="{bg}" stroke="{border}" stroke-width="1"/>

  <text x="36" y="38" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="14" font-weight="600" fill="{accent}">GitHub Activity</text>
  <text x="432" y="38" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="14" font-weight="600" fill="{accent}">Top Languages</text>
  <text x="804" y="38" text-anchor="end" font-family="ui-monospace, SFMono-Regular, Menlo, Consolas, monospace" font-size="10.5" fill="{muted}">updated {stats["updated"]}</text>

  <line x1="396" y1="26" x2="396" y2="164" stroke="{divider}" stroke-width="1"/>

  {metric_svg}

  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="5" fill="{bar_bg}"/>
  <g clip-path="url(#bar-clip)">
    {"".join(segments)}
  </g>

  {"".join(legend_items)}
</svg>
'''


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    if TOKEN:
        stats = fetch_stats()
    else:
        raise SystemExit("GITHUB_TOKEN or GH_TOKEN is required.")
    for name, dark in (("stats-dark.svg", True), ("stats-light.svg", False)):
        with open(os.path.join(OUT_DIR, name), "w", encoding="utf-8", newline="\n") as f:
            f.write(render_svg(stats, dark=dark))
    print(f"Generated stats SVGs: {stats}")


if __name__ == "__main__":
    main()
