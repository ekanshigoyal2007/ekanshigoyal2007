#!/usr/bin/env python3
"""Rebuild the exact reference-style dashboard with live GitHub metric overlays."""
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
REFERENCE = Path("assets/dashboard-reference.webp")
TOKEN = os.getenv("GITHUB_TOKEN")

def api(path):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "interstellar-dashboard",
    }
    if TOKEN:
        headers["Authorization"] = "Bearer " + TOKEN
    req = urllib.request.Request(API + path, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))

def search_count(query, kind="issues"):
    try:
        data = api("/search/" + kind + "?" + urllib.parse.urlencode({"q": query, "per_page": 1}))
        return int(data.get("total_count", 0))
    except Exception as exc:
        print("Metric unavailable:", query, exc)
        return None

def repositories():
    result = []
    for page in range(1, 11):
        batch = api(f"/users/{USER}/repos?type=owner&sort=updated&per_page=100&page={page}")
        result.extend(batch)
        if len(batch) < 100:
            break
    return [repo for repo in result if not repo.get("private", False)]

def organizations():
    result = []
    for page in range(1, 6):
        batch = api(f"/users/{USER}/orgs?per_page=100&page={page}")
        result.extend(batch)
        if len(batch) < 100:
            break
    return len(result)

def safe(value):
    return html.escape(str(value), quote=True)

def metric(x, baseline, value, width, size=9):
    """Opaque patch over the reference's old number, then print the live value."""
    value = "—" if value is None else value
    return (
        f'<rect x="{x-2}" y="{baseline-10}" width="{width}" height="13" '
        'rx="2" fill="#0b071b" fill-opacity=".98"/>'
        f'<text x="{x}" y="{baseline}" fill="#fff" font-family="Georgia,serif" '
        f'font-size="{size}" font-weight="bold">{safe(value)}</text>'
    )

def main():
    profile = api("/users/" + USER)
    repos = repositories()
    stars = sum(int(repo.get("stargazers_count", 0)) for repo in repos)
    languages = set()
    for repo in repos:
        try:
            languages.update(api("/repos/" + repo["full_name"] + "/languages").keys())
        except Exception as exc:
            print("Language data unavailable for", repo.get("name"), exc)

    joined = dt.datetime.fromisoformat(profile["created_at"].replace("Z", "+00:00"))
    now = dt.datetime.now(dt.timezone.utc)
    age_days = max(0, (now - joined).days)
    age = f"{age_days} days" if age_days < 365 else f"{age_days // 365} years"
    commits = search_count(f"author:{USER}", "commits")
    prs = search_count(f"author:{USER} type:pr")
    issues = search_count(f"author:{USER} type:issue")
    orgs = organizations()

    if not REFERENCE.exists():
        raise FileNotFoundError(f"Missing exact dashboard reference artwork: {REFERENCE}")
    import base64
    artwork = base64.b64encode(REFERENCE.read_bytes()).decode("ascii")

    # Coordinates are in the original 632 x 342 reference image's viewBox.
    overlays = [
        metric(228, 84, f"{len(languages)} languages", 62, 8),
        metric(376, 84, age, 55, 8),
        metric(523, 84, f"Joined {joined:%Y}", 67, 8),
        metric(84, 140, f"{commits:,}" if commits is not None else None, 38, 10),
        metric(228, 140, f"{prs:,}" if prs is not None else None, 24, 10),
        metric(376, 140, f"{issues:,}" if issues is not None else None, 24, 10),
        metric(523, 140, f"{len(repos)}", 22, 10),
        metric(84, 196, f"{stars}", 20, 10),
        metric(228, 196, f"{profile.get('followers', 0)}", 30, 10),
        metric(523, 196, f"{orgs}", 20, 10),
        # Keep the small mission summary in sync with the larger cards.
        '<rect x="545" y="19" width="61" height="17" rx="2" fill="#09051b" fill-opacity=".98"/>',
        f'<text x="548" y="26" fill="#fff" font-family="Georgia,serif" font-size="5.7">{len(repos)} REPOS · {stars} STARS</text>',
        f'<text x="548" y="33" fill="#fff" font-family="Georgia,serif" font-size="5.7">{profile.get("followers", 0)} FOLLOWERS</text>',
        # Replace the timestamp only; the original framing and decorative artwork remain untouched.
        '<rect x="542" y="314" width="66" height="10" rx="2" fill="#09051b" fill-opacity=".96"/>',
        f'<text x="606" y="321" text-anchor="end" fill="#e9d8ff" font-family="Arial" font-size="5.4">SYNCED {now:%Y-%m-%d %H:%M UTC}</text>',
    ]

    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1200" height="650" viewBox="0 0 632 342" role="img" aria-labelledby="title desc">',
        '<title id="title">Interstellar Achievements Dashboard</title>',
        '<desc id="desc">The restored reference dashboard artwork with automatically refreshed live GitHub statistics.</desc>',
        f'<image x="0" y="0" width="632" height="342" xlink:href="data:image/webp;base64,{artwork}"/>',
        *overlays,
        '</svg>',
    ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(svg), encoding="utf-8")
    print(f"Rendered reference dashboard: {len(repos)} repos, {stars} stars, {profile.get('followers', 0)} followers, {len(languages)} languages.")

if __name__ == "__main__":
    main()
