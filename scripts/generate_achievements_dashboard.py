#!/usr/bin/env python3
"""Generate a GitHub-renderer-safe Interstellar dashboard PNG from live public GitHub data."""
from __future__ import annotations
import datetime as dt
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

USER = "ekanshigoyal2007"
API = "https://api.github.com"
BACKGROUND = Path("assets/interstellar-background.webp")
OUT = Path("assets/interstellar-achievements.png")
TOKEN = os.getenv("GITHUB_TOKEN")
W, H = 1200, 675

def api(path: str):
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "interstellar-dashboard"}
    if TOKEN:
        headers["Authorization"] = "Bearer " + TOKEN
    req = urllib.request.Request(API + path, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))

def search_count(query: str, kind: str = "issues"):
    try:
        data = api("/search/" + kind + "?" + urllib.parse.urlencode({"q": query, "per_page": 1}))
        return int(data.get("total_count", 0))
    except Exception as exc:
        print(f"Metric unavailable ({query}): {exc}")
        return None

def fetch_stats():
    profile = api("/users/" + USER)
    repos = []
    for page in range(1, 11):
        batch = api(f"/users/{USER}/repos?type=owner&sort=updated&per_page=100&page={page}")
        repos.extend(batch)
        if len(batch) < 100:
            break
    repos = [r for r in repos if not r.get("private", False)]
    languages = set()
    for repo in repos:
        try:
            languages.update(api("/repos/" + repo["full_name"] + "/languages").keys())
        except Exception as exc:
            print("Language data unavailable:", repo.get("name"), exc)
    orgs = []
    for page in range(1, 6):
        batch = api(f"/users/{USER}/orgs?per_page=100&page={page}")
        orgs.extend(batch)
        if len(batch) < 100:
            break
    created = dt.datetime.fromisoformat(profile["created_at"].replace("Z", "+00:00"))
    now = dt.datetime.now(dt.timezone.utc)
    days = max(0, (now - created).days)
    age = f"{days} days" if days < 365 else f"{days // 365} years"
    return {
        "repos": len(repos),
        "stars": sum(int(r.get("stargazers_count", 0)) for r in repos),
        "followers": int(profile.get("followers", 0)),
        "languages": len(languages),
        "age": age,
        "joined": created.year,
        "commits": search_count(f"author:{USER}", "commits"),
        "prs": search_count(f"author:{USER} type:pr"),
        "issues": search_count(f"author:{USER} type:issue"),
        "orgs": len(orgs),
    }

def font(size: int, bold: bool = False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def draw_trophy(draw: ImageDraw.ImageDraw, x: int, y: int, color: tuple[int, int, int]):
    light = tuple(min(255, int(c * 1.22 + 22)) for c in color)
    dark = tuple(int(c * .62) for c in color)
    draw.rounded_rectangle((x + 13, y + 5, x + 43, y + 31), radius=6, fill=light, outline=(255, 231, 255), width=2)
    draw.arc((x + 3, y + 8, x + 23, y + 31), 270, 95, fill=light, width=4)
    draw.arc((x + 33, y + 8, x + 53, y + 31), 85, 270, fill=light, width=4)
    draw.polygon([(x + 17, y + 29), (x + 39, y + 29), (x + 34, y + 39), (x + 22, y + 39)], fill=dark)
    draw.rounded_rectangle((x + 20, y + 39, x + 36, y + 43), radius=2, fill=light)
    draw.rounded_rectangle((x + 15, y + 44, x + 41, y + 49), radius=2, fill=light, outline=(255, 231, 255), width=1)
    draw.ellipse((x + 24, y + 10, x + 32, y + 18), fill=(255, 245, 194))

def render(stats: dict, output: Path = OUT):
    if not BACKGROUND.exists():
        raise FileNotFoundError(f"Missing Interstellar background: {BACKGROUND}")
    bg = Image.open(BACKGROUND).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    canvas = bg.convert("RGBA")
    veil = Image.new("RGBA", (W, H), (5, 5, 22, 86))
    canvas = Image.alpha_composite(canvas, veil)
    d = ImageDraw.Draw(canvas, "RGBA")

    d.rounded_rectangle((14, 12, W - 14, H - 12), radius=22, outline=(180, 135, 255, 180), width=2)
    d.rounded_rectangle((24, 22, 215, 77), radius=10, fill=(7, 8, 27, 205), outline=(172, 125, 255, 170), width=1)
    d.text((38, 32), "MISSION / GITHUB", font=font(12, True), fill=(220, 202, 255, 255))
    d.text((38, 52), f"PROFILE / {USER}", font=font(10), fill=(255, 255, 255, 240))

    d.rounded_rectangle((984, 22, 1176, 77), radius=10, fill=(7, 8, 27, 210), outline=(172, 125, 255, 170), width=1)
    d.text((1000, 31), "PUBLIC REPOSITORIES", font=font(10, True), fill=(220, 202, 255, 255))
    d.text((1000, 48), f"{stats['repos']} REPOS  ·  {stats['stars']} STARS", font=font(10, True), fill=(255, 255, 255, 255))
    d.text((1000, 61), f"{stats['followers']} FOLLOWERS", font=font(10, True), fill=(255, 255, 255, 255))

    title = "ACHIEVEMENTS DASHBOARD"
    box = d.textbbox((0, 0), title, font=font(31, True))
    d.text(((W - (box[2] - box[0])) / 2, 24), title, font=font(31, True), fill=(255, 255, 255, 255), stroke_width=1, stroke_fill=(100, 45, 175, 255))
    subtitle = "✦  E K A N S H I   G O Y A L  2 0 0 7  ✦"
    box = d.textbbox((0, 0), subtitle, font=font(11, True))
    d.text(((W - (box[2] - box[0])) / 2, 67), subtitle, font=font(11, True), fill=(221, 195, 255, 255))
    d.line((230, 91, 970, 91), fill=(192, 135, 255, 160), width=1)

    metrics = [
        ("STELLAR BUILDER", "Growing explorer", "Public activity index · profile signal", "#b889ff"),
        ("MULTILANGUAGE", f"{stats['languages']} languages", "Detected in public repository code", "#d58bff"),
        ("LONGTIMEUSER", stats["age"], "GitHub membership since account creation", "#77dfff"),
        ("NEWUSER", f"Joined {stats['joined']}", "Your GitHub journey began", "#ed9bff"),
        ("COMMITS", f"{stats['commits']:,}" if stats["commits"] is not None else "Unavailable", "Public commits indexed by GitHub", "#ffbf69"),
        ("PULL REQUESTS", f"{stats['prs']:,}" if stats["prs"] is not None else "Unavailable", "Public pull requests opened by you", "#6bcaff"),
        ("ISSUES", f"{stats['issues']:,}" if stats["issues"] is not None else "Unavailable", "Public issues opened by you", "#6bcaff"),
        ("REPOSITORIES", str(stats["repos"]), "Public repositories you own", "#c58cff"),
        ("STARS", str(stats["stars"]), "Stars earned across owned public repos", "#ffc75d"),
        ("FOLLOWERS", str(stats["followers"]), "People following your GitHub profile", "#d28bff"),
        ("ACCOUNT ERA", "Modern era", f"Created {stats['joined']} · not a GitHub badge", "#bd8cff"),
        ("ORGANIZATIONS", str(stats["orgs"]), "Public GitHub organizations you belong to", "#c58cff"),
    ]

    left, top, gap_x, gap_y, card_w, card_h = 36, 112, 13, 12, 271, 91
    for i, (label, value, desc, hex_color) in enumerate(metrics):
        row, col = divmod(i, 4)
        x = left + col * (card_w + gap_x)
        y = top + row * (card_h + gap_y)
        color = tuple(int(hex_color[j:j+2], 16) for j in (1, 3, 5))
        d.rounded_rectangle((x, y, x + card_w, y + card_h), radius=13, fill=(8, 9, 30, 222), outline=(*color, 220), width=2)
        d.rounded_rectangle((x + 5, y + 5, x + card_w - 5, y + card_h - 5), radius=10, outline=(255, 255, 255, 28), width=1)
        draw_trophy(d, x + 13, y + 19, color)
        d.text((x + 79, y + 15), label, font=font(12, True), fill=(235, 220, 255, 255))
        d.text((x + 79, y + 36), value, font=font(20, True), fill=(255, 255, 255, 255), stroke_width=1, stroke_fill=(35, 15, 70, 255))
        d.text((x + 79, y + 67), desc, font=font(8), fill=(215, 201, 235, 255))
        d.line((x + 79, y + 83, x + card_w - 13, y + 83), fill=(*color, 95), width=1)

    d.rounded_rectangle((105, 432, 1095, 493), radius=12, fill=(8, 8, 28, 220), outline=(184, 135, 255, 210), width=2)
    d.text((126, 444), "ENGINEERING SIGNALS", font=font(11, True), fill=(229, 202, 255, 255))
    d.text((126, 465), "01 PYTHON + FASTAPI   02 AI · GEMINI TOOL CALLING   03 REACT · TYPESCRIPT   04 STREAMLIT · SQLITE", font=font(10, True), fill=(245, 235, 255, 255))

    d.rounded_rectangle((36, 512, 390, 635), radius=13, fill=(8, 8, 28, 222), outline=(184, 135, 255, 200), width=2)
    d.text((56, 529), "FEATURED BUILD / EDULOOP", font=font(12, True), fill=(230, 204, 255, 255))
    d.text((56, 554), "AI-POWERED STUDENT BOOK EXCHANGE", font=font(10, True), fill=(255, 255, 255, 255))
    d.text((56, 577), "PYTHON  ·  STREAMLIT  ·  GEMINI  ·  SQLITE", font=font(9), fill=(220, 207, 240, 255))

    d.text((420, 534), "Live GitHub milestones · refreshed automatically every 24 hours", font=font(12, True), fill=(255, 255, 255, 255))
    d.text((420, 559), "Custom profile signals, not official GitHub awards or a measure of coding skill.", font=font(10), fill=(229, 214, 248, 255))
    d.text((36, 651), "COSMIC PROFILE  ·  LIVE GITHUB DATA  ·  CUSTOM TROPHY WALL", font=font(9, True), fill=(228, 211, 255, 255))
    synced = dt.datetime.now(dt.timezone.utc).strftime("SYNCED %Y-%m-%d %H:%M UTC")
    tw = d.textbbox((0, 0), synced, font=font(9, True))[2]
    d.text((W - 36 - tw, 651), synced, font=font(9, True), fill=(228, 211, 255, 255))

    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(output, "PNG", optimize=True)
    print(f"Rendered {output} ({W}x{H}) with live public GitHub stats.")

if __name__ == "__main__":
    render(fetch_stats())
