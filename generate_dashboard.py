import io
import os
import json
import urllib.request
from PIL import Image

USERNAME = "vishaljaganathan"
TOKEN = os.environ["METRICS_TOKEN"]

# Darker-to-brighter ASCII character ramp (matches the Neofetch look)
ASCII_CHARS = " .,:;i1tfLCG08@"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    avatarUrl(size: 200)
    followers { totalCount }
    repositories(ownerAffiliations: [OWNER, COLLABORATOR], first: 100, isFork: false) {
      totalCount
      nodes { stargazerCount }
    }
    contributionsCollection {
      contributionCalendar { totalContributions }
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
            "User-Agent": "Neofetch-GitHub-Profile",
        },
    )
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read().decode())["data"]["user"]

def avatar_to_ascii(avatar_url, width=38):
    req = urllib.request.Request(avatar_url, headers={"User-Agent": "Neofetch-GitHub-Profile"})
    with urllib.request.urlopen(req) as resp:
        img = Image.open(io.BytesIO(resp.read())).convert("L")  # grayscale

    # Adjust height for monospace font aspect ratio (~0.5)
    orig_w, orig_h = img.size
    height = int((orig_h / orig_w) * width * 0.5)
    img = img.resize((width, height))

    pixels = list(img.getdata())
    lines = []
    for i in range(0, len(pixels), width):
        row = pixels[i : i + width]
        line = "".join(ASCII_CHARS[int(p / 256 * len(ASCII_CHARS))] for p in row)
        lines.append(line)
    return lines

def dot_line(label, value, width=54):
    dots = "." * max(2, width - len(label) - len(value) - 2)
    return label, dots, value

def build_svg(user, ascii_lines):
    repos = user["repositories"]["totalCount"]
    stars = sum(r["stargazerCount"] for r in user["repositories"]["nodes"])
    followers = user["followers"]["totalCount"]
    contribs = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]

    rows = [
        ("header", "vishal@github", ""),
        ("kv", *dot_line(". OS:", "Windows 11, Android")),
        ("kv", *dot_line(". Host:", "Pondicherry University (MCA)")),
        ("kv", *dot_line(". Kernel:", "Full-Stack & AI Developer")),
        ("kv", *dot_line(". IDE:", "VS Code, Google Antigravity")),
        ("blank", "", ""),
        ("kv", *dot_line(". Languages.Prog:", "Python, TypeScript, JavaScript")),
        ("kv", *dot_line(". Frameworks:", "React, Next.js, Node.js, FastAPI")),
        ("kv", *dot_line(". Databases:", "MongoDB, PostgreSQL, ChromaDB")),
        ("kv", *dot_line(". Languages.Real:", "Tamil, English")),
        ("blank", "", ""),
        ("kv", *dot_line(". Hobbies.HW:", "ESP32, Arduino, Robotics")),
        ("kv", *dot_line(". Hobbies.SW:", "LLMs, RAG, MCP, Gaming")),
        ("blank", "", ""),
        ("section", "- Contact ", ""),
        ("kv", *dot_line(". GitHub:", "github.com/vishaljaganathan")),
        ("kv", *dot_line(". Location:", "Puducherry, India")),
        ("blank", "", ""),
        ("section", "- GitHub Stats ", ""),
        ("kv", *dot_line(". Repos:", f"{repos}  |  Stars: {stars}")),
        ("kv", *dot_line(". Contributions:", f"{contribs:,} (last 12 mo)  |  Followers: {followers}")),
    ]

    def esc(s):
        return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    ascii_svg = []
    for i, line in enumerate(ascii_lines):
        y = 48 + i * 16
        ascii_svg.append(
            f'<text x="30" y="{y}" fill="#C9D1D9" font-size="12.5" font-family="Consolas, \'Courier New\', monospace" xml:space="preserve">{esc(line)}</text>'
        )

    info_svg = []
    y = 48
    for item in rows:
        kind = item[0]
        if kind == "blank":
            y += 12
            continue
        if kind == "header":
            dashes = "-" * 40
            info_svg.append(
                f'<text x="365" y="{y}" font-size="13" font-family="Consolas, \'Courier New\', monospace" xml:space="preserve">'
                f'<tspan fill="#FFA657" font-weight="bold">{esc(item[1])}</tspan>'
                f'<tspan fill="#484F58"> {dashes}</tspan></text>'
            )
        elif kind == "section":
            dashes = "-" * (54 - len(item[1]))
            info_svg.append(
                f'<text x="365" y="{y}" font-size="13" font-family="Consolas, \'Courier New\', monospace" xml:space="preserve">'
                f'<tspan fill="#C9D1D9">{esc(item[1])}</tspan>'
                f'<tspan fill="#484F58">{dashes}</tspan></text>'
            )
        else:
            label, dots, val = item[1], item[2], item[3]
            info_svg.append(
                f'<text x="365" y="{y}" font-size="13" font-family="Consolas, \'Courier New\', monospace" xml:space="preserve">'
                f'<tspan fill="#FFA657">{esc(label)}</tspan>'
                f'<tspan fill="#484F58"> {dots} </tspan>'
                f'<tspan fill="#79C0FF">{esc(val)}</tspan></text>'
            )
        y += 20

    height = max(48 + len(ascii_lines) * 16 + 30, y + 30)
    return f'''<svg width="880" height="{height}" viewBox="0 0 880 {height}" xmlns="http://www.w3.org/2000/svg">
  <rect width="880" height="{height}" rx="12" fill="#161B22" stroke="#30363D" stroke-width="1.5"/>
  {"".join(ascii_svg)}
  {"".join(info_svg)}
</svg>'''

if __name__ == "__main__":
    data = fetch_github_data()
    ascii_lines = avatar_to_ascii(data["avatarUrl"])
    svg = build_svg(data, ascii_lines)
    with open("dashboard.svg", "w", encoding="utf-8") as f:
        f.write(svg)
    print("Generated neofetch dashboard.svg with profile photo!")
