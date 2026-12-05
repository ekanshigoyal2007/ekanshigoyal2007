#!/usr/bin/env python3
"""Generate the Interstellar Mission Telemetry SVG from GitHub's public APIs.

The workflow only reports public repository metadata and public contributions.
It never reads private repository content or stores the token in the generated SVG.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

USERNAME = "ekanshigoyal2007"
API = "https://api.github.com"
OUTPUT = Path("assets/mission-telemetry.svg")
COLORS = {
    "Python": "#75D9F2",
    "HTML": "#E6A06A",
    "JavaScript": "#F0D66B",
    "CSS": "#8EA8FF",
    "TypeScript": "#5598D8",
    "Java": "#E58B72",
    "C": "#A5B4FC",
    "C++": "#D78CF0",
    "Dart": "#54C5F8",
    "Shell": "#9BCB9B",
    "Jupyter Notebook": "#E6A06A",
}


def api_request(url: str, token: str | None = None, payload: dict | None = None):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "ekanshigoyal-mission-telemetry",
    }
    if token:
        headers["Authorization"] = "Bearer " + token
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, headers=headers, data=data)
    with urllib.request.urlopen(request, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_repositories(token: str | None):
    repositories = []
    page = 1
    while page <= 5:
        url = (
            API + "/users/" + USERNAME
            + "/repos?type=owner&sort=updated&per_page=100&page="
            + str(page)
        )
        batch = api_request(url, token)
        repositories.extend(batch)
        if len(batch) < 100:
            break
        page += 1
    return [r for r in repositories if not r.get("private", False)]


def fetch_language_totals(repositories: list[dict], token: str | None):
    totals = Counter()
    # Languages are calculated from source bytes in public repositories.
    # Repositories with no source-language data are simply skipped.
    for repository in repositories:
        languages_url = repository.get("languages_url")
        if not languages_url:
            continue
        try:
            language_bytes = api_request(languages_url, token)
            for language, byte_count in language_bytes.items():
                totals[language] += int(byte_count)
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ValueError):
            continue
    return totals


def fetch_contribution_calendar(token: str | None):
    if not token:
        return None
    query = """
    query($login: String!) {
      user(login: $login) {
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
    try:
        result = api_request(
            "https://api.github.com/graphql",
            token,
            {"query": query, "variables": {"login": USERNAME}},
        )
        if result.get("errors"):
            return None
        user = result.get("data", {}).get("user")
        if not user:
            return None
        return user["contributionsCollection"]["contributionCalendar"]
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, KeyError, ValueError):
        return None


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def text(x, y, value, size=14, color="#F2F4FF", weight=400, spacing=0, anchor="start"):
    return (
        '<text x="{0}" y="{1}" fill="{2}" font-family="Inter,Segoe UI,Arial,sans-serif" '
        'font-size="{3}" font-weight="{4}" letter-spacing="{5}" text-anchor="{6}">{7}</text>'
    ).format(x, y, color, size, weight, spacing, anchor, esc(value))


def render_svg(profile: dict, repositories: list[dict], languages: Counter, calendar: dict | None):
    public_repos = int(profile.get("public_repos", len(repositories)))
    total_stars = sum(int(r.get("stargazers_count", 0)) for r in repositories)
    followers = int(profile.get("followers", 0))
    original_repos = sum(1 for r in repositories if not r.get("fork", False))
    contributions = int(calendar.get("totalContributions", 0)) if calendar else None
    updated = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    stat_items = [
        ("PUBLIC REPOSITORIES", str(public_repos), "VISIBLE ON GITHUB"),
        ("STARS EARNED", str(total_stars), "ACROSS PUBLIC REPOSITORIES"),
        ("FOLLOWERS", str(followers), "GITHUB PROFILE"),
        ("PUBLIC CONTRIBUTIONS", str(contributions) if contributions is not None else "—",
         "LAST 12 MONTHS" if contributions is not None else "CALENDAR NOT AVAILABLE"),
    ]

    chunks = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="560" viewBox="0 0 1200 560" role="img" aria-labelledby="title desc">',
        '<title id="title">Ekanshi Goyal — Mission Telemetry</title>',
        '<desc id="desc">Automatically generated public GitHub repository, star, follower, language, and contribution statistics.</desc>',
        '<defs>',
        '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#050711"/><stop offset=".6" stop-color="#0B1230"/><stop offset="1" stop-color="#050711"/></linearGradient>',
        '<linearGradient id="line" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#3768B8" stop-opacity=".15"/><stop offset=".5" stop-color="#75D9F2"/><stop offset="1" stop-color="#3768B8" stop-opacity=".15"/></linearGradient>',
        '<radialGradient id="orb" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#3768B8" stop-opacity=".20"/><stop offset="1" stop-color="#3768B8" stop-opacity="0"/></radialGradient>',
        '<filter id="glow"><feGaussianBlur stdDeviation="8"/></filter>',
        '</defs>',
        '<rect width="1200" height="560" rx="22" fill="url(#bg)"/>',
        '<circle cx="1120" cy="50" r="245" fill="url(#orb)"/>',
        '<circle cx="65" cy="530" r="210" fill="url(#orb)"/>',
        '<g stroke="#75D9F2" fill="none" opacity=".28"><path d="M28 28h70M28 28v48M1172 28h-70M1172 28v48M28 532h70M28 532v-48M1172 532h-70M1172 532v-48"/><ellipse cx="1070" cy="92" rx="92" ry="34" transform="rotate(-24 1070 92)"/><path d="M1042 130l35-22 24 8" stroke-dasharray="3 7"/></g>',
        text(54, 58, "EKG  /  ENGINEERING TELEMETRY", 13, "#75D9F2", 700, 3),
        text(1146, 58, "PUBLIC DATA  ·  AUTO SYNC", 11, "#9FB3D9", 600, 2, "end"),
        text(54, 112, "MISSION TELEMETRY",  thirty := 30, "#F2F4FF", 750, 1),
        text(56, 139, "A live snapshot of the work, code and activity orbiting this profile.", 13, "#AAB9D8", 400),
        '<path d="M54 158H1146" stroke="url(#line)" stroke-width="1.5"/>',
    ]

    card_xs = [54, 334, 614, 894]
    for x, (label, value, note) in zip(card_xs, stat_items):
        chunks.extend([
            '<rect x="{0}" y="180" width="252" height="112" rx="13" fill="#081127" stroke="#263858" stroke-width="1"/>'.format(x),
            '<path d="M{0} 181h82" stroke="#75D9F2" stroke-width="2" opacity=".85"/>'.format(x + 14),
            text(x + 16, 211, label, 10, "#9FB3D9", 700, 1.4),
            text(x + 16, 252, value,  thirty := 30, "#F2F4FF", 750),
            text(x + 16, 274, note, 9, "#75D9F2", 600, .8),
        ])

    # Public contribution calendar when GitHub's GraphQL endpoint allows it.
    chunks.extend([
        '<rect x="54" y="316" width="720" height="190" rx="13" fill="#081127" stroke="#263858"/>',
        text(76, 345, "CONTRIBUTION ORBIT", 12, "#75D9F2", 700, 2),
    ])

    if calendar and calendar.get("weeks"):
        weeks = calendar["weeks"][-53:]
        all_days = [day for week in weeks for day in week.get("contributionDays", [])]
        max_count = max([int(d.get("contributionCount", 0)) for d in all_days] + [1])
        month_seen = set()
        for wi, week in enumerate(weeks):
            days = week.get("contributionDays", [])
            first_date = days[0].get("date", "") if days else ""
            month = first_date[5:7]
            if month and month not in month_seen:
                try:
                    month_name = dt.datetime.strptime(month, "%m").strftime("%b").upper()
                    chunks.append(text(78 + wi * 12, 372, month_name, 8, "#8293B6", 600, .5))
                except ValueError:
                    pass
                month_seen.add(month)
            for day in days:
                try:
                    date = dt.date.fromisoformat(day["date"])
                    weekday = date.weekday()
                except (KeyError, ValueError):
                    continue
                count = int(day.get("contributionCount", 0))
                if count == 0:
                    fill = "#111D36"
                elif count <= max(1, max_count * .20):
                    fill = "#1B3B5C"
                elif count <= max(2, max_count * .45):
                    fill = "#28618A"
                elif count <= max(3, max_count * .72):
                    fill = "#3D8CB5"
                else:
                    fill = "#75D9F2"
                x = 78 + wi * 12
                y = 382 + weekday * 15
                chunks.append('<rect x="{0}" y="{1}" width="8" height="9" rx="2" fill="{2}"><title>{3}: {4} public contributions</title></rect>'.format(x, y, fill, esc(day.get("date", "")), count))
        chunks.append(text(78, 492, "{0} public contributions in the last 12 months".format(contributions), 10, "#AAB9D8", 400))
    else:
        chunks.extend([
            text(78, 397, "Contribution calendar is not exposed to this workflow token.", 12, "#AAB9D8"),
            text(78, 422, "Repository and language metrics continue to refresh normally.", 11, "#8293B6"),
            text(78, 470, "PUBLIC CONTRIBUTION DATA UNAVAILABLE", 9, "#75D9F2", 700, 1.2),
        ])

    # Language footprint panel
    chunks.extend([
        '<rect x="798" y="316" width="348" height="190" rx="13" fill="#081127" stroke="#263858"/>',
        text(820, 345, "CODE FOOTPRINT", 12, "#75D9F2", 700, 2),
    ])
    language_items = languages.most_common(5)
    total_bytes = sum(languages.values())
    if language_items and total_bytes:
        for index, (language, byte_count) in enumerate(language_items):
            y = 380 + index * 25
            pct = byte_count * 100 / total_bytes
            color = COLORS.get(language, "#75D9F2")
            chunks.append(text(820, y, language, 10, "#F2F4FF", 600))
            chunks.append(text(1122, y, "{0:.1f}%".format(pct), 10, "#AAB9D8", 600, 0, "end"))
            chunks.append('<rect x="820" y="{0}" width="300" height="5" rx="2.5" fill="#142440"/>'.format(y + 7))
            chunks.append('<rect x="820" y="{0}" width="{1:.1f}" height="5" rx="2.5" fill="{2}"/>'.format(y + 7, max(2, 300 * pct / 100), color))
    else:
        chunks.append(text(820, 390, "Language data is not available yet.", 11, "#AAB9D8"))

    chunks.extend([
        '<path d="M54 524H1146" stroke="#263858"/>',
        text(54, 546, "LANGUAGE SHARE = SOURCE BYTES IN PUBLIC REPOSITORIES  ·  NOT A PROFICIENCY SCORE", 8, "#8293B6", 500, .8),
        text(1146, 546, "SYNCED " + updated, 8, "#8293B6", 500, .8, "end"),
        '</svg>',
    ])
    return "\n".join(chunks)


def main():
    token = os.environ.get("GITHUB_TOKEN")
    profile = api_request(API + "/users/" + USERNAME, token)
    repositories = fetch_repositories(token)
    languages = fetch_language_totals(repositories, token)
    calendar = fetch_contribution_calendar(token)
    svg = render_svg(profile, repositories, languages, calendar)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(svg, encoding="utf-8")
    print(
        "Updated {0}: {1} public repositories, {2} stars, {3} followers, contribution calendar {4}.".format(
            OUTPUT,
            profile.get("public_repos", len(repositories)),
            sum(int(r.get("stargazers_count", 0)) for r in repositories),
            profile.get("followers", 0),
            "available" if calendar else "not available",
        )
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("Telemetry generation failed: " + str(error), file=sys.stderr)
        raise
