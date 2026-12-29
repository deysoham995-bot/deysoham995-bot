"""Builds the 3D artwork for a GitHub profile README. Standard library only.
Run by .github/workflows/profile.yml. Use --demo to preview with sample data."""
import datetime as dt, json, os, random, re, sys, urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

QUERY = """query($login:String!){user(login:$login){name bio location
 contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}
 pinnedItems(first:6,types:REPOSITORY){nodes{...on Repository{...R}}}
 repositories(first:30,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,orderBy:{field:PUSHED_AT,direction:DESC}){nodes{...R}}}}
fragment R on Repository{name url description stargazerCount isPrivate primaryLanguage{name}}"""

BG, PANEL, INK, MUTED, ACCENT = "#0d1117", "#161b22", "#f0f6fc", "#9198a1", "#7ee787"
SHADES = ["#21262d", "#0e4429", "#006d32", "#26a641", "#39d353"]
FONT = "font-family='Segoe UI,Helvetica,Arial,sans-serif'"

def fetch(login):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"]})
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.load(res)
    if data.get("errors"):
        sys.exit(str(data["errors"]))
    return data["data"]["user"]

def demo():
    rnd, start = random.Random(7), dt.date(2025, 12, 28)
    days = [{"date": str(start + dt.timedelta(i)),
             "contributionCount": max(0, int(rnd.gauss(2, 4)))} for i in range(367)]
    repo = lambda n, d, l: {"name": n, "url": "#", "description": d, "stargazerCount": 3,
                            "isPrivate": False, "primaryLanguage": {"name": l}}
    return {"name": "Soham Dey", "bio": "Sample bio: your GitHub bio appears here.", "location": None,
            "contributionsCollection": {"contributionCalendar": {
                "totalContributions": sum(d["contributionCount"] for d in days),
                "weeks": [{"contributionDays": days[i:i + 7]} for i in range(0, len(days), 7)]}},
            "pinnedItems": {"nodes": [repo("sample-project-one", "Sample card: your repo description appears here.", "Python"),
                                      repo("sample-project-two", "Sample card: pinned repos are shown first.", "JavaScript")]},
            "repositories": {"nodes": []}}

def clean(s):
    return escape(re.sub(r"[\x00-\x1f]", " ", str(s or "")))

def wrap(s, width, lines):
    out = [""]
    for word in str(s or "").split():
        word = word[:width]
        if out[-1] and len(out[-1]) + 1 + len(word) > width:
            out.append(word)
        else:
            out[-1] = (out[-1] + " " + word).strip()
    if len(out) > lines:
        out = out[:lines]
        out[-1] = out[-1][:width - 1] + "…"
    return out

def text(x, y, s, size, fill=INK, extra=""):
    return f"<text x='{x}' y='{y}' font-size='{size}' fill='{fill}' {FONT} {extra}>{clean(s)}</text>"

def shade(color, k):
    return "#" + "".join(f"{int(int(color[i:i+2], 16) * k):02x}" for i in (1, 3, 5))

def block(x, y, w, h, z, color):
    """Isometric box: (x, y) is the top corner of its footprint, z its height."""
    top = y - z
    face = lambda pts, c: f"<polygon points='{' '.join(f'{a:.1f},{b:.1f}' for a, b in pts)}' fill='{c}'/>"
    return (face([(x-w, top+h), (x, top+2*h), (x, y+2*h), (x-w, y+h)], shade(color, .72))
            + face([(x+w, top+h), (x, top+2*h), (x, y+2*h), (x+w, y+h)], shade(color, .52))
            + face([(x, top), (x+w, top+h), (x, top+2*h), (x-w, top+h)], color))

def svg(w, h, body):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' width='{w}' height='{h}' viewBox='0 0 {w} {h}'>"
            "<style>.r{animation:r .7s ease-out both}@keyframes r{from{opacity:0;transform:translateY(-18px)}}"
            "@media(prefers-reduced-motion:reduce){.r{animation:none}}</style>"
            f"<rect width='{w}' height='{h}' rx='16' fill='{BG}'/>{body}</svg>")

def hero(user, login):
    b = text(40, 90, user["name"] or login, 44, INK, "font-weight='700'")
    for i, line in enumerate(wrap(user["bio"] or "Building things on GitHub.", 44, 3)):
        b += text(40, 130 + i * 26, line, 17, MUTED)
    b += text(40, 230, "@" + login + ("  ·  " + user["location"] if user["location"] else ""), 15, ACCENT)
    heights = [[5, 4, 3, 2], [4, 3, 2, 1], [3, 2, 2, 1], [1, 1, 1, 0]]
    for s in range(7):
        for r in range(4):
            c = s - r
            if 0 <= c < 4:
                n = heights[r][c]
                b += f"<g class='r' style='animation-delay:{s*.12:.2f}s'>" + block(
                    680 + (c-r)*34, 90 + (c+r)*19, 32, 18, 8 + n*13, SHADES[min(n, 4)]) + "</g>"
    return svg(860, 260, b)

def city(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = [w["contributionDays"] for w in cal["weeks"]]
    days = [d for w in weeks for d in w]
    counts = [d["contributionCount"] for d in days]
    peak = max(counts + [1])
    streak, tail = 0, counts[:-1] if counts and not counts[-1] else counts
    for n in reversed(tail):
        if not n:
            break
        streak += 1
    cells = []
    for i, week in enumerate(weeks):
        for d in week:
            j = (dt.date.fromisoformat(d["date"]).weekday() + 1) % 7
            cells.append((i + j, i, j, d["contributionCount"]))
    b = text(32, 46, "Contribution city", 24, INK, "font-weight='700'")
    b += text(32, 70, "The last 12 months, one block per day", 14, MUTED)
    for _, i, j, n in sorted(cells):  # back to front
        level = 0 if not n else min(4, 1 + int(3.999 * (n / peak) ** .5))
        height = 2 + (64 * (n / peak) ** .5 if n else 0)
        b += f"<g class='r' style='animation-delay:{i*.02:.2f}s'>" + block(
            110 + (i-j)*12, 110 + (i+j)*6.4, 11, 6, height, SHADES[level]) + "</g>"
    stats = [(cal["totalContributions"], "contributions"), (sum(map(bool, counts)), "active days"),
             (streak, "day streak"), (max(counts + [0]), "best day")]
    for k, (value, label) in enumerate(stats):  # lower-left corner, clear of the diagonal grid
        x, y = 32 + (k % 2) * 140, 370 + (k // 2) * 68
        b += text(x, y, f"{value:,}", 30, ACCENT, "font-weight='700'") + text(x, y + 20, label, 13, MUTED)
    return svg(860, 540, b)

def card(repo, index):
    b = f"<rect x='18' y='20' width='394' height='172' rx='12' fill='{SHADES[1]}'/>"
    b += f"<rect x='10' y='10' width='394' height='172' rx='12' fill='{PANEL}' stroke='#30363d'/>"
    b += block(52, 26, 24, 14, 0 + 14, SHADES[3 + index % 2])
    b += text(92, 50, wrap(repo["name"], 30, 1)[0], 20, INK, "font-weight='700'")
    for i, line in enumerate(wrap(repo["description"] or "No description yet.", 46, 3)):
        b += text(28, 90 + i * 22, line, 14, MUTED)
    lang = (repo["primaryLanguage"] or {}).get("name", "")
    b += text(28, 165, lang, 13, ACCENT) + text(386, 165, f"★ {repo['stargazerCount']}", 13, MUTED, "text-anchor='end'")
    return svg(420, 200, b)

def main():
    is_demo = "--demo" in sys.argv
    login = os.environ.get("GITHUB_REPOSITORY_OWNER") or "deysoham995-bot"
    user = demo() if is_demo else fetch(login)
    out = Path("assets")
    out.mkdir(exist_ok=True)
    (out / "hero.svg").write_text(hero(user, login), encoding="utf-8")
    (out / "city.svg").write_text(city(user), encoding="utf-8")
    picked, seen = [], {login.lower()}
    for r in user["pinnedItems"]["nodes"] + user["repositories"]["nodes"]:
        if r and not r["isPrivate"] and r["name"].lower() not in seen:
            seen.add(r["name"].lower())
            picked.append(r)
    for old in out.glob("card-*.svg"):
        old.unlink()
    cards = []
    for i, r in enumerate(picked[:4]):
        (out / f"card-{i}.svg").write_text(card(r, i), encoding="utf-8")
        cards.append(f'<a href="{escape(r["url"], {chr(34): "&quot;"})}"><img src="assets/card-{i}.svg" width="49%" alt="{escape(r["name"])}"></a>')
    body = ['<div align="center">', f'<img src="assets/hero.svg" width="100%" alt="{escape(user["name"] or login, {chr(34): "&quot;"})}">']
    if cards:
        body += ["", "<h3>Projects</h3>", "\n".join(cards)]
    body += ["", '<img src="assets/city.svg" width="100%" alt="3D chart of contributions over the last 12 months">', "</div>"]
    block_md = "<!--3d:start-->\n" + "\n".join(body) + "\n<!--3d:end-->"
    readme = Path("README.md")
    old = readme.read_text(encoding="utf-8") if readme.exists() else ""
    pattern = re.compile(r"<!--3d:start-->.*?<!--3d:end-->", re.S)
    new = pattern.sub(lambda _: block_md, old) if pattern.search(old) else block_md + "\n\n" + old
    readme.write_text(new, encoding="utf-8")

if __name__ == "__main__":
    main()
