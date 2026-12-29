import os
import json
import math
import urllib.request
from datetime import datetime, timedelta, timezone

USERNAME = "vishaljaganathan"
TOKEN = os.environ["METRICS_TOKEN"]
IST = timezone(timedelta(hours=5, minutes=30))

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    name
    followers { totalCount }
    repositories(ownerAffiliations: [OWNER, COLLABORATOR], first: 100, isFork: false) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""

def fetch_github_data():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": USERNAME}}).encode(),
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "Custom-GitHub-Dashboard",
        },
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())["data"]["user"]

def calc_streaks(days):
    today_str = datetime.now(IST).strftime("%Y-%m-%d")
    longest = current = run = 0
    for d in days:
        if d["contributionCount"] > 0:
            run += 1
            longest = max(longest, run)
        else:
            run = 0
    # Calculate current streak ending today or yesterday
    for d in reversed(days):
        if d["date"] > today_str:
            continue
        if d["contributionCount"] > 0:
            current += 1
        elif d["date"] == today_str:
            continue
        else:
            break
    return current, longest

def make_donut_svg(lang_stats, cx, cy, r=42, stroke=14):
    total = sum(v["size"] for v in lang_stats) or 1
    circ = 2 * math.pi * r
    offset = 0
    slices = []
    for lang in lang_stats:
        frac = lang["size"] / total
        dash = frac * circ
        slices.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{lang["color"]}" '
            f'stroke-width="{stroke}" stroke-dasharray="{dash:.2f} {circ:.2f}" '
            f'stroke-dashoffset="-{offset:.2f}" transform="rotate(-90 {cx} {cy})" />'
        )
        offset += dash
    return "\n".join(slices)

def make_activity_path(last_30_days, x0, y0, width, height):
    max_c = max((d["contributionCount"] for d in last_30_days), default=1) or 1
    step_x = width / max(len(last_30_days) - 1, 1)
    pts = []
    for i, d in enumerate(last_30_days):
        px = x0 + i * step_x
        py = y0 + height - (d["contributionCount"] / max_c) * height
        pts.append((px, py))
    line_d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area_d = f"{line_d} L {pts[-1][0]:.1f},{y0+height:.1f} L {pts[0][0]:.1f},{y0+height:.1f} Z"
    dots = "\n".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#FFFF00" />'
        for x, y in pts if True
    )
    return line_d, area_d, dots

def build_svg(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    total_contribs = cal["totalContributions"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    curr_streak, long_streak = calc_streaks(days)

    repos = user["repositories"]["nodes"]
    total_repos = user["repositories"]["totalCount"]
    total_stars = sum(r["stargazerCount"] for r in repos)
    followers = user["followers"]["totalCount"]

    # Aggregate top 5 languages
    langs = {}
    for r in repos:
        for edge in r["languages"]["edges"]:
            name = edge["node"]["name"]
            color = edge["node"]["color"] or "#58A6FF"
            if name not in langs:
                langs[name] = {"name": name, "color": color, "size": 0}
            langs[name]["size"] += edge["size"]
    top_langs = sorted(langs.values(), key=lambda x: x["size"], reverse=True)[:5]
    lang_total = sum(x["size"] for x in top_langs) or 1

    donut_svg = make_donut_svg(top_langs, cx=110, cy=255)
    legend_svg = []
    for i, l in enumerate(top_langs):
        pct = (l["size"] / lang_total) * 100
        ly = 218 + i * 22
        legend_svg.append(
            f'<rect x="180" y="{ly-10}" width="10" height="10" rx="2" fill="{l["color"]}" />'
            f'<text x="198" y="{ly}" fill="#E6EDF3" font-size="13" font-family="Segoe UI, Arial, sans-serif">{l["name"]}</text>'
            f'<text x="340" y="{ly}" text-anchor="end" fill="#A9B1D6" font-size="12" font-family="Segoe UI, Arial, sans-serif">{pct:.1f}%</text>'
        )

    last_30 = days[-30:]
    line_d, area_d, dots = make_activity_path(last_30, x0=40, y0=400, width=760, height=110)
    updated_at = datetime.now(IST).strftime("%d %b %Y, %I:%M %p IST")

    return f'''<svg width="840" height="560" viewBox="0 0 840 560" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FE428E" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#FE428E" stop-opacity="0.0"/>
    </linearGradient>
  </defs>

  <!-- Main Background -->
  <rect width="840" height="560" rx="16" fill="#0D1117" stroke="#21262D" stroke-width="2"/>

  <!-- Top Card: Streak Stats -->
  <rect x="20" y="20" width="800" height="130" rx="12" fill="#141321" stroke="#30363D" stroke-width="1"/>
  <text x="160" y="68" text-anchor="middle" fill="#FE428E" font-size="36" font-weight="700" font-family="Segoe UI, Arial, sans-serif">{total_contribs}</text>
  <text x="160" y="96" text-anchor="middle" fill="#F8D847" font-size="14" font-weight="600" font-family="Segoe UI, Arial, sans-serif">Total Contributions</text>
  <text x="160" y="116" text-anchor="middle" fill="#8B949E" font-size="11" font-family="Segoe UI, Arial, sans-serif">Last 12 Months (Public + Private)</text>

  <line x1="295" y1="42" x2="295" y2="128" stroke="#30363D" stroke-width="1"/>

  <circle cx="420" cy="75" r="34" fill="none" stroke="#FFFF00" stroke-width="4"/>
  <text x="420" y="85" text-anchor="middle" fill="#FFFF00" font-size="30" font-weight="700" font-family="Segoe UI, Arial, sans-serif">{curr_streak}</text>
  <text x="420" y="130" text-anchor="middle" fill="#FFFF00" font-size="13" font-weight="600" font-family="Segoe UI, Arial, sans-serif">Current Streak</text>

  <line x1="545" y1="42" x2="545" y2="128" stroke="#30363D" stroke-width="1"/>

  <text x="680" y="68" text-anchor="middle" fill="#FE428E" font-size="36" font-weight="700" font-family="Segoe UI, Arial, sans-serif">{long_streak}</text>
  <text x="680" y="96" text-anchor="middle" fill="#A9FEF7" font-size="14" font-weight="600" font-family="Segoe UI, Arial, sans-serif">Longest Streak</text>
  <text x="680" y="116" text-anchor="middle" fill="#8B949E" font-size="11" font-family="Segoe UI, Arial, sans-serif">Consecutive Days</text>

  <!-- Middle Left Card: Top Languages Donut -->
  <rect x="20" y="170" width="390" height="175" rx="12" fill="#141321" stroke="#30363D" stroke-width="1"/>
  <text x="42" y="198" fill="#FE428E" font-size="16" font-weight="700" font-family="Segoe UI, Arial, sans-serif">Top Languages</text>
  {donut_svg}
  {"".join(legend_svg)}

  <!-- Middle Right Card: Overall Stats -->
  <rect x="430" y="170" width="390" height="175" rx="12" fill="#141321" stroke="#30363D" stroke-width="1"/>
  <text x="452" y="198" fill="#FE428E" font-size="16" font-weight="700" font-family="Segoe UI, Arial, sans-serif">Overall Stats</text>

  <text x="455" y="236" fill="#A9FEF7" font-size="14" font-family="Segoe UI, Arial, sans-serif">Total Stars</text>
  <text x="790" y="236" text-anchor="end" fill="#FFFF00" font-size="15" font-weight="700" font-family="Segoe UI, Arial, sans-serif">{total_stars}</text>

  <text x="455" y="268" fill="#A9FEF7" font-size="14" font-family="Segoe UI, Arial, sans-serif">Total Repositories</text>
  <text x="790" y="268" text-anchor="end" fill="#00FF00" font-size="15" font-weight="700" font-family="Segoe UI, Arial, sans-serif">{total_repos}</text>

  <text x="455" y="300" fill="#A9FEF7" font-size="14" font-family="Segoe UI, Arial, sans-serif">Followers</text>
  <text x="790" y="300" text-anchor="end" fill="#FE428E" font-size="15" font-weight="700" font-family="Segoe UI, Arial, sans-serif">{followers}</text>

  <text x="455" y="328" fill="#8B949E" font-size="11" font-family="Segoe UI, Arial, sans-serif">Includes public &amp; private repos via GitHub GraphQL API</text>

  <!-- Bottom Card: 30-Day Activity Graph -->
  <rect x="20" y="365" width="800" height="175" rx="12" fill="#141321" stroke="#30363D" stroke-width="1"/>
  <text x="42" y="390" fill="#FE428E" font-size="16" font-weight="700" font-family="Segoe UI, Arial, sans-serif">Last 30 Days Activity Graph</text>
  <path d="{area_d}" fill="url(#areaGrad)" />
  <path d="{line_d}" fill="none" stroke="#FE428E" stroke-width="2.5" stroke-linejoin="round" />
  {dots}
  <text x="800" y="530" text-anchor="end" fill="#8B949E" font-size="10" font-family="Segoe UI, Arial, sans-serif">Updated {updated_at}</text>
</svg>'''

if __name__ == "__main__":
    data = fetch_github_data()
    svg = build_svg(data)
    with open("dashboard.svg", "w", encoding="utf-8") as f:
        f.write(svg)
    print("Generated dashboard.svg successfully!")
