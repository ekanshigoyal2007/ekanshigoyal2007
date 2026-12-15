#!/usr/bin/env python3
"""Render a live, honest Interstellar achievements dashboard from public GitHub data."""
from __future__ import annotations
import datetime as dt
import html
import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

USER = "ekanshigoyal2007"
API = "https://api.github.com"
OUT = Path("assets/interstellar-achievements.svg")
TOKEN = os.getenv("GITHUB_TOKEN")

def api(path):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "interstellar-achievements-dashboard",
    }
    if TOKEN:
        headers["Authorization"] = "Bearer " + TOKEN
    req = urllib.request.Request(API + path, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.loads(res.read().decode("utf-8"))

def search_count(query, kind="issues"):
    try:
        data = api("/search/" + kind + "?" + urllib.parse.urlencode({"q": query, "per_page": 1}))
        return int(data.get("total_count", 0))
    except Exception as exc:
        print("Search metric unavailable for", query, ":", exc)
        return None

def public_repositories():
    repos, page = [], 1
    while page <= 10:
        batch = api(f"/users/{USER}/repos?type=owner&sort=updated&per_page=100&page={page}")
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return [r for r in repos if not r.get("private", False)]

def public_org_count():
    orgs, page = [], 1
    while page <= 5:
        batch = api(f"/users/{USER}/orgs?per_page=100&page={page}")
        orgs.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return len(orgs)

def esc(value):
    return html.escape(str(value), quote=True)

def card(x, y, title, value, note, tint, symbol):
    return f"""
    <g>
      <rect x="{x}" y="{y}" width="264" height="112" rx="15" fill="#100d28" fill-opacity=".91" stroke="{tint}" stroke-opacity=".72" stroke-width="1.4"/>
      <rect x="{x+1}" y="{y+1}" width="262" height="110" rx="14" fill="none" stroke="#ffffff" stroke-opacity=".09"/>
      <circle cx="{x+33}" cy="{y+35}" r="22" fill="{tint}" fill-opacity=".12" stroke="{tint}" stroke-opacity=".7"/>
      <text x="{x+33}" y="{y+42}" text-anchor="middle" font-size="22" fill="{tint}" font-family="Segoe UI Symbol,Arial">{symbol}</text>
      <text x="{x+66}" y="{y+27}" font-size="12" font-weight="700" letter-spacing="1" fill="#f7eaff">{esc(title.upper())}</text>
      <text x="{x+66}" y="{y+54}" font-size="19" font-weight="800" fill="#ffffff">{esc(value)}</text>
      <text x="{x+66}" y="{y+78}" font-size="10" fill="#c8b8e9">{esc(note)}</text>
      <path d="M{x+16} {y+96}H{x+248}" stroke="{tint}" stroke-opacity=".35"/>
    </g>"""

def main():
    profile = api("/users/" + USER)
    repos = public_repositories()
    languages = set()
    stars = sum(int(r.get("stargazers_count", 0)) for r in repos)
    for repo in repos:
        try:
            languages.update(api("/repos/" + repo["full_name"] + "/languages").keys())
        except Exception:
            pass

    joined = dt.datetime.fromisoformat(profile["created_at"].replace("Z", "+00:00"))
    now = dt.datetime.now(dt.timezone.utc)
    age_days = max(0, (now - joined).days)
    age_years = age_days // 365
    age_label = f"{age_days} days" if age_days < 365 else f"{age_years} years"
    commits = search_count(f"author:{USER}", "commits")
    prs = search_count(f"author:{USER} type:pr", "issues")
    issues = search_count(f"author:{USER} type:issue", "issues")
    orgs = public_org_count()

    # These are descriptive profile milestones, not official GitHub achievement badges.
    activity_parts = [
        min(len(repos), 20) * 2,
        min(stars, 50),
        min(prs or 0, 25) * 2,
        min(issues or 0, 25),
        min(len(languages), 10) * 3,
    ]
    activity_index = sum(activity_parts)
    if activity_index >= 100:
        activity_label = "Established explorer"
    elif activity_index >= 50:
        activity_label = "Active explorer"
    else:
        activity_label = "Growing explorer"

    cards = [
        ("Stellar Builder", activity_label, f"Profile activity index · {activity_index} pts", "#e6a2ff", "✦"),
        ("MultiLanguage", f"{len(languages)} languages", "Detected in public repository code", "#d9a5ff", "⌘"),
        ("LongTimeUser", age_label, f"GitHub member since {joined:%b %Y}", "#c9a4ff", "◷"),
        ("NewUser", f"Joined {joined:%Y}", "Your GitHub journey began here", "#e9a4ff", "✧"),
        ("Commits", f"{commits:,}" if commits is not None else "Unavailable", "Public commits indexed by GitHub search", "#ffbd8a", "⌁"),
        ("Pull Requests", f"{prs:,}" if prs is not None else "Unavailable", "Public pull requests opened by you", "#8edcff", "⇄"),
        ("Issues", f"{issues:,}" if issues is not None else "Unavailable", "Public issues opened by you", "#8edcff", "◎"),
        ("Repositories", str(len(repos)), "Public repositories you own", "#c5a5ff", "▣"),
        ("Stars", str(stars), "Stars earned across owned public repos", "#ffd18b", "★"),
        ("Followers", str(profile.get("followers", 0)), "People following your GitHub profile", "#d3b0ff", "♧"),
        ("Account Era", "Modern era" if joined.year >= 2010 else "Legacy era", f"Account created {joined:%Y-%m-%d} · pre-2010 badge: {'eligible' if joined.year < 2010 else 'not applicable'}", "#c6a6ff", "⌛"),
        ("Organizations", str(orgs), "Public GitHub organizations you belong to", "#d2aaff", "♙"),
    ]
    colors = [c[3] for c in cards]
    chunks = [
      '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="680" viewBox="0 0 1200 680" role="img" aria-labelledby="title desc">',
      '<title id="title">Interstellar Achievements Dashboard — ekanshigoyal2007</title>',
      '<desc id="desc">A live, automatically refreshed dashboard of public GitHub profile statistics and activity milestones. Custom profile signals, not official GitHub badges.</desc>',
      '<defs>',
      '<linearGradient id="space" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#08071b"/><stop offset=".55" stop-color="#17103b"/><stop offset="1" stop-color="#08091d"/></linearGradient>',
      '<radialGradient id="nebula"><stop stop-color="#9b36df" stop-opacity=".48"/><stop offset="1" stop-color="#4b22a8" stop-opacity="0"/></radialGradient>',
      '<linearGradient id="panel" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#251448" stop-opacity=".9"/><stop offset="1" stop-color="#0c1029" stop-opacity=".94"/></linearGradient>',
      '<filter id="soft"><feGaussianBlur stdDeviation="16"/></filter>',
      '</defs>',
      '<rect width="1200" height="680" rx="22" fill="url(#space)"/>',
      '<ellipse cx="240" cy="130" rx="310" ry="180" fill="url(#nebula)"/>',
      '<ellipse cx="1020" cy="210" rx="280" ry="210" fill="url(#nebula)"/>',
      '<g fill="#fff"><circle cx="54" cy="64" r="1.6"/><circle cx="130" cy="32" r="1"/><circle cx="211" cy="93" r="1.3"/><circle cx="309" cy="38" r="1"/><circle cx="415" cy="77" r="1.4"/><circle cx="516" cy="26" r="1"/><circle cx="630" cy="88" r="1.4"/><circle cx="744" cy="40" r="1"/><circle cx="850" cy="72" r="1.3"/><circle cx="962" cy="31" r="1"/><circle cx="1102" cy="89" r="1.5"/><circle cx="1150" cy="42" r="1"/><circle cx="75" cy="270" r="1"/><circle cx="1120" cy="300" r="1.2"/></g>',
      '<g fill="none" stroke="#d9a5ff" stroke-opacity=".45"><path d="M-30 160C80 40 160 20 280 65S430 180 510 125"/><path d="M760 18C850 95 1000 110 1240 20" stroke-width="2"/><path d="M18 594C210 530 330 610 510 670"/></g>',
      # distant planet and spiral galaxy
      '<circle cx="72" cy="168" r="76" fill="#172d63" stroke="#a6a7ff" stroke-opacity=".8" stroke-width="2"/>',
      '<path d="M8 139Q70 95 139 127M5 178Q70 145 142 171" fill="none" stroke="#b9b4ff" stroke-opacity=".5" stroke-width="5"/>',
      '<g transform="translate(1090 102)"><ellipse rx="76" ry="28" transform="rotate(-28)" fill="none" stroke="#a75bff" stroke-width="9" stroke-opacity=".55"/><ellipse rx="54" ry="20" transform="rotate(38)" fill="none" stroke="#e2b7ff" stroke-width="4" stroke-opacity=".5"/><circle r="13" fill="#fff0ff"/><circle r="5" fill="#fff"/></g>',
      # astronaut silhouette in the lower right, intentionally behind the cards
      '<g transform="translate(1090 520)" opacity=".56" stroke="#d7c7ff" stroke-width="3" fill="#171b3e"><path d="M-18 18Q-55 28-57 76L-49 104H-5L8 73L25 102H62L53 62Q47 30 18 17Z"/><circle cx="-2" cy="-28" r="34" fill="#27315c"/><path d="M-27 -34Q-6 -58 22 -35L23 -10Q-1 4-25 -12Z" fill="#9a7fe3" stroke="#e6d6ff"/><path d="M-43 53L-74 82L-65 94L-30 72M38 51L72 76L64 91L28 70" fill="none"/><rect x="-48" y="30" width="92" height="38" rx="9" fill="#342a68"/><path d="M-29 39H26M-28 51H19" stroke="#9bdbff" stroke-width="2"/></g>',
      '<rect x="28" y="18" width="1144" height="644" rx="20" fill="none" stroke="#a96bff" stroke-opacity=".52"/>',
      '<text x="600" y="47" text-anchor="middle" fill="#d8b7ff" font-size="12" letter-spacing="5" font-family="Arial">G I T H U B</text>',
      '<text x="600" y="83" text-anchor="middle" fill="#ffffff" font-size="31" font-weight="800" letter-spacing="4" font-family="Arial">ACHIEVEMENTS DASHBOARD</text>',
      '<text x="600" y="108" text-anchor="middle" fill="#d8b7ff" font-size="13" letter-spacing="4" font-family="Arial">ekanshigoyal2007</text>',
      '<path d="M80 123H1120" stroke="#b77bff" stroke-opacity=".55"/>',
    ]
    for i, item in enumerate(cards):
        row, col = divmod(i, 4)
        x, y = 42 + col * 280, 143 + row * 124
        chunks.append(card(x, y, *item))
    chunks.extend([
      '<rect x="42" y="524" width="1116" height="94" rx="15" fill="url(#panel)" stroke="#9f71e6" stroke-opacity=".55"/>',
      '<text x="66" y="552" fill="#d7b7ff" font-size="11" font-weight="700" letter-spacing="2" font-family="Arial">MISSION NOTES / HOW TO READ THIS DASHBOARD</text>',
      '<text x="66" y="575" fill="#f3eaff" font-size="11" font-family="Arial">Profile activity index is a transparent custom score, not a programming-skill rating or official GitHub achievement.</text>',
      '<text x="66" y="594" fill="#cbbce8" font-size="10" font-family="Arial">Language count reflects detected code in public repos. Commit / PR / issue totals use GitHub public search and may be search-index limited.</text>',
      '<text x="42" y="645" fill="#c5b4e6" font-size="9" letter-spacing="1.2" font-family="Arial">PUBLIC GITHUB DATA · CUSTOM PROFILE MILESTONES · NOT OFFICIAL GITHUB BADGES</text>',
      f'<text x="1158" y="645" text-anchor="end" fill="#c5b4e6" font-size="9" font-family="Arial">SYNCED {now:%Y-%m-%d %H:%M UTC}</text>',
      '</svg>'
    ])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(chunks), encoding="utf-8")
    print(f"Wrote {OUT}; repos={len(repos)}, stars={stars}, followers={profile.get('followers', 0)}, languages={len(languages)}")

if __name__ == "__main__":
    main()
