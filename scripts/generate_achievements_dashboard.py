#!/usr/bin/env python3
"""Render the live Interstellar trophy-wall dashboard from public GitHub data."""
from __future__ import annotations
import base64
import datetime as dt
import html
import json
import os
import random
import urllib.parse
import urllib.request
from pathlib import Path

USER = "ekanshigoyal2007"
API = "https://api.github.com"
OUT = Path("assets/interstellar-achievements.svg")
TOKEN = os.getenv("GITHUB_TOKEN")

def api(path):
    headers = {"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"interstellar-achievements-dashboard"}
    if TOKEN:
        headers["Authorization"] = "Bearer " + TOKEN
    req = urllib.request.Request(API + path, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.loads(res.read().decode("utf-8"))

def search_count(query, kind="issues"):
    try:
        data = api("/search/" + kind + "?" + urllib.parse.urlencode({"q":query,"per_page":1}))
        return int(data.get("total_count",0))
    except Exception as exc:
        print("Search metric unavailable:", query, exc)
        return None

def public_repositories():
    repos=[]
    for page in range(1,11):
        batch=api(f"/users/{USER}/repos?type=owner&sort=updated&per_page=100&page={page}")
        repos.extend(batch)
        if len(batch)<100: break
    return [r for r in repos if not r.get("private",False)]

def public_org_count():
    orgs=[]
    for page in range(1,6):
        batch=api(f"/users/{USER}/orgs?per_page=100&page={page}")
        orgs.extend(batch)
        if len(batch)<100: break
    return len(orgs)

def esc(value):
    return html.escape(str(value), quote=True)

def trophy(cx, cy, color, number):
    # Ornate vector trophy: bowl, curled handles, stem, pedestal and glowing stars.
    gid=f"cup{number}"
    return f"""
    <g transform="translate({cx} {cy})" filter="url(#{gid}glow)">
      <path d="M-20 -28 C-24 -28 -29 -26 -30 -20 C-33 -5 -24 3 -13 4 M20 -28 C24 -28 29 -26 30 -20 C33 -5 24 3 13 4" fill="none" stroke="{color}" stroke-width="5" stroke-linecap="round"/>
      <path d="M-21 -31 L21 -31 L17 -8 Q14 5 0 10 Q-14 5 -17 -8 Z" fill="url(#{gid}metal)" stroke="{color}" stroke-width="2"/>
      <path d="M-14 -26 L-10 -9 Q-7 -1 0 1" fill="none" stroke="#fff" stroke-opacity=".75" stroke-width="2"/>
      <path d="M-5 10 L-5 21 L5 21 L5 10" fill="{color}" stroke="#fff" stroke-opacity=".45"/>
      <path d="M-14 21 L14 21 L18 29 L-18 29 Z" fill="url(#{gid}metal)" stroke="{color}" stroke-width="2"/>
      <path d="M-11 29 L11 29 L14 34 L-14 34 Z" fill="{color}" stroke="#fff" stroke-opacity=".55"/>
      <path d="M0 -24 L2 -17 L9 -17 L4 -12 L6 -5 L0 -9 L-6 -5 L-4 -12 L-9 -17 L-2 -17 Z" fill="#fff8d7" opacity=".92"/>
      <path d="M-34 -34 l2 -6 l2 6 l6 2 l-6 2 l-2 6 l-2 -6 l-6 -2z M31 -10 l2 -5 l2 5 l5 2 l-5 2 l-2 5 l-2 -5 l-5 -2z" fill="{color}"/>
    </g>"""

def card(x,y,title,value,note,color,index):
    return f"""
    <g>
      <rect x="{x}" y="{y}" width="270" height="108" rx="13" fill="#0a071d" fill-opacity=".82" stroke="{color}" stroke-opacity=".82" stroke-width="1.25"/>
      <rect x="{x+3}" y="{y+3}" width="264" height="102" rx="10" fill="none" stroke="#ffffff" stroke-opacity=".12"/>
      <path d="M{x+12} {y+91}H{x+258}" stroke="{color}" stroke-opacity=".35"/>
      <ellipse cx="{x+51}" cy="{y+54}" rx="42" ry="45" fill="{color}" opacity=".09" filter="url(#haze)"/>
      {trophy(x+51,y+51,color,index)}
      <text x="{x+102}" y="{y+24}" font-family="Georgia,serif" font-size="12" font-weight="bold" fill="#fff7ff">{esc(title)}</text>
      <text x="{x+102}" y="{y+51}" font-family="Georgia,serif" font-size="17" font-weight="bold" fill="#ffffff">{esc(value)}</text>
      <text x="{x+102}" y="{y+72}" font-family="Georgia,serif" font-size="9.5" fill="#e0d2f4">{esc(note)}</text>
    </g>"""

def main():
    profile=api("/users/"+USER)
    repos=public_repositories()
    languages=set()
    stars=sum(int(r.get("stargazers_count",0)) for r in repos)
    for repo in repos:
        try: languages.update(api("/repos/"+repo["full_name"]+"/languages").keys())
        except Exception: pass

    joined=dt.datetime.fromisoformat(profile["created_at"].replace("Z","+00:00"))
    now=dt.datetime.now(dt.timezone.utc)
    bg_data=base64.b64encode(Path("assets/interstellar-background.webp").read_bytes()).decode("ascii")
    age_days=max(0,(now-joined).days)
    age_years=age_days//365
    age_label=f"{age_days} days" if age_days<365 else f"{age_years} years"
    commits=search_count(f"author:{USER}","commits")
    prs=search_count(f"author:{USER} type:pr")
    issues=search_count(f"author:{USER} type:issue")
    orgs=public_org_count()
    score=min(len(repos),20)*2+min(stars,50)+min(prs or 0,25)*2+min(issues or 0,25)+min(len(languages),10)*3
    rank="Stellar Explorer" if score<50 else ("Nebula Explorer" if score<100 else "Galactic Pioneer")

    # Every number is live data; labels describe the metric rather than claiming official badges.
    items=[
      ("Stellar Builder",rank,f"Custom activity index · {score} pts","#ffbf70"),
      ("MultiLanguage",f"{len(languages)} languages","Detected in public repository code","#c7a4ff"),
      ("LongTimeUser",age_label,f"Member since {joined:%b %Y}","#86cfff"),
      ("NewUser",f"Joined {joined:%Y}","Your GitHub journey began","#d6a0ff"),
      ("Commits",f"{commits:,}" if commits is not None else "Unavailable","Public commits indexed by GitHub","#ffad70"),
      ("PullRequest",f"{prs:,}" if prs is not None else "Unavailable","Public pull requests opened","#8ddfff"),
      ("Issues",f"{issues:,}" if issues is not None else "Unavailable","Public issues opened","#8dcaff"),
      ("Repositories",str(len(repos)),"Public repositories you own","#c6a1ff"),
      ("Stars",str(stars),"Stars across owned public repositories","#ffd37c"),
      ("Followers",str(profile.get("followers",0)),"People following your profile","#d2b1ff"),
      ("Account Era","Modern era" if joined.year>=2010 else "Legacy era",f"Created {joined:%Y-%m-%d} · not a GitHub badge","#d5b4ff"),
      ("Organizations",str(orgs),"Public GitHub organizations","#c6a9ff"),
    ]
    palette=["#ffb65f","#d4a7ff","#83d8ff","#db9cff","#ff9c55","#79d9ff","#6cbcff","#c29aff","#ffcb70","#d1a4ff","#c99aff","#c7a8ff"]
    defs=['<defs>',
      '<linearGradient id="space" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#080516"/><stop offset=".5" stop-color="#1a0736"/><stop offset="1" stop-color="#05091d"/></linearGradient>',
      '<radialGradient id="nebula"><stop stop-color="#e04bff" stop-opacity=".7"/><stop offset=".35" stop-color="#7525d8" stop-opacity=".38"/><stop offset="1" stop-color="#33105c" stop-opacity="0"/></radialGradient>',
      '<linearGradient id="gold" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fff4b7"/><stop offset=".35" stop-color="#ffc45e"/><stop offset=".7" stop-color="#c66a23"/><stop offset="1" stop-color="#fff0ad"/></linearGradient>',
      '<linearGradient id="silver" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ffffff"/><stop offset=".45" stop-color="#a7c8ff"/><stop offset="1" stop-color="#536bca"/></linearGradient>',
      '<linearGradient id="violet" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fff0ff"/><stop offset=".4" stop-color="#c47aff"/><stop offset="1" stop-color="#5425a9"/></linearGradient>',
      '<linearGradient id="blue" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#efffff"/><stop offset=".45" stop-color="#6edaff"/><stop offset="1" stop-color="#3548ad"/></linearGradient>',
      '<filter id="haze"><feGaussianBlur stdDeviation="8"/></filter>']
    for i,color in enumerate(palette):
        metal="gold" if i in (0,4,8) else ("blue" if i in (5,6) else ("silver" if i==2 else "violet"))
        defs.append(f'<linearGradient id="cup{i}metal" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fff"/><stop offset=".24" stop-color="{color}"/><stop offset=".65" stop-color="{metal}"/><stop offset="1" stop-color="{color}"/></linearGradient><filter id="cup{i}glow"><feGaussianBlur in="SourceGraphic" stdDeviation="2.4" result="blur"/><feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
    defs.append('</defs>')

    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="660" viewBox="0 0 1200 660" role="img" aria-labelledby="title desc">',
      '<title id="title">Interstellar Achievements Dashboard</title>',
      '<desc id="desc">A trophy-wall style live GitHub profile dashboard with a cosmic galaxy, planets, mountains and astronaut.</desc>',
      *defs,
      f'<image href="data:image/webp;base64,{bg_data}" x="0" y="0" width="1200" height="660" preserveAspectRatio="xMidYMid slice"/>',
      '<rect width="1200" height="660" rx="22" fill="#07051a" fill-opacity=".30"/>',
      '<ellipse cx="230" cy="150" rx="390" ry="260" fill="url(#nebula)"/>',
      '<ellipse cx="1040" cy="175" rx="300" ry="240" fill="url(#nebula)"/>',
      '<ellipse cx="640" cy="610" rx="520" ry="160" fill="url(#nebula)" opacity=".55"/>',
      # galaxy spiral and luminous bands
      '<g fill="none" stroke-linecap="round"><path d="M760 120 C860 10 1000 25 1090 95 C1170 160 1080 240 990 215 C930 198 940 125 1000 111" stroke="#d35bff" stroke-width="22" stroke-opacity=".16"/><path d="M735 125 C850 15 1000 5 1115 100 C1205 180 1085 270 975 230" stroke="#9c54ff" stroke-width="4" stroke-opacity=".45"/><path d="M770 155 C870 55 980 45 1065 115" stroke="#ffc4ff" stroke-width="2" stroke-opacity=".55"/></g>',
      '<circle cx="70" cy="195" r="92" fill="#16295b" stroke="#9a9bff" stroke-width="2"/><path d="M-20 169Q65 115 158 159M-18 214Q66 168 160 211" stroke="#c7b6ff" stroke-width="5" stroke-opacity=".4" fill="none"/>',
      '<circle cx="175" cy="276" r="24" fill="#55447c" stroke="#c5aaff" stroke-opacity=".6"/>',
      # starfield deterministic
      ]
    random.seed(31)
    for _ in range(115):
        x=random.randint(15,1185); y=random.randint(10,640); r=random.choice([.6,.8,1,1.3,1.6])
        parts.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff" opacity="{random.uniform(.3,.9):.2f}"/>')
    # mountain horizon and nebula glow
    parts.extend([
      '<path d="M0 585L75 520L130 554L210 485L285 555L365 505L445 580L520 536L600 588L690 540L760 590L850 535L940 588L1030 520L1110 565L1200 490V660H0Z" fill="#080b20" stroke="#7865c7" stroke-opacity=".7" stroke-width="2"/>',
      '<path d="M0 614L90 574L170 610L280 556L390 623L500 580L620 631L740 578L850 625L970 572L1080 620L1200 566" fill="none" stroke="#a78cff" stroke-opacity=".45" stroke-width="3"/>',
      # The photographic background supplies the astronaut.
      '<rect x="22" y="16" width="1156" height="628" rx="22" fill="none" stroke="#b778ff" stroke-opacity=".65" stroke-width="1.5"/>',
      '<text x="600" y="39" text-anchor="middle" fill="#ead8ff" font-family="Arial" font-size="11" letter-spacing="6">G I T H U B</text>',
      '<text x="600" y="73" text-anchor="middle" fill="#ffffff" font-family="Arial" font-size="30" font-weight="800" letter-spacing="4">ACHIEVEMENTS DASHBOARD</text>',
      '<text x="600" y="96" text-anchor="middle" fill="#e2caff" font-family="Arial" font-size="13" letter-spacing="4">✧  e k a n s h i g o y a l 2 0 0 7  ✧</text>',
      '<path d="M100 108H1100" stroke="#d39bff" stroke-opacity=".65"/>',
      '<rect x="35" y="25" width="145" height="66" rx="8" fill="#08051b" fill-opacity=".78" stroke="#b986ff" stroke-opacity=".7"/>',
      '<text x="48" y="43" fill="#e8d8ff" font-family="Arial" font-size="8" letter-spacing="1">MISSION / GITHUB</text>',
      '<text x="48" y="58" fill="#ffffff" font-family="Arial" font-size="8">PROFILE  @ekanshigoyal2007</text>',
      '<text x="48" y="73" fill="#d6c7ec" font-family="Arial" font-size="8">THEME  /  INTERSTELLAR</text>',
      '<rect x="1018" y="25" width="147" height="66" rx="8" fill="#08051b" fill-opacity=".78" stroke="#b986ff" stroke-opacity=".7"/>',
      '<text x="1030" y="43" fill="#e8d8ff" font-family="Arial" font-size="8" letter-spacing="1">PUBLIC REPOSITORIES</text>',
      f'<text x="1030" y="59" fill="#ffffff" font-family="Arial" font-size="9">{len(repos)} REPOS · {stars} STARS</text>',
      f'<text x="1030" y="74" fill="#d6c7ec" font-family="Arial" font-size="8">{profile.get("followers",0)} FOLLOWERS</text>'
    ])
    for i,item in enumerate(items):
        row,col=divmod(i,4)
        x=42+col*279
        y=128+row*112
        parts.append(card(x,y,item[0],item[1],item[2],item[3],i))
    parts.extend([
      '<rect x="95" y="472" width="1010" height="48" rx="11" fill="#08051b" fill-opacity=".84" stroke="#c28aff" stroke-opacity=".78"/>',
      '<text x="118" y="491" fill="#e7caff" font-family="Arial" font-size="10" font-weight="bold" letter-spacing="2">ENGINEERING SIGNALS</text>',
      '<text x="118" y="507" fill="#fff0ff" font-family="Arial" font-size="10">01  PYTHON + FASTAPI     02  AI · GEMINI TOOL CALLING     03  REACT · TYPESCRIPT     04  STREAMLIT · SQLITE</text>',
      '<rect x="36" y="535" width="330" height="72" rx="12" fill="#08051b" fill-opacity=".91" stroke="#bd8cff" stroke-opacity=".8"/>',
      '<text x="54" y="556" fill="#e7caff" font-family="Arial" font-size="10" font-weight="bold" letter-spacing="1.5">FEATURED BUILD / EDULOOP</text>',
      '<text x="54" y="576" fill="#fff0ff" font-family="Georgia,serif" font-size="11">AI-powered student book exchange</text>',
      '<text x="54" y="592" fill="#d6c7ec" font-family="Arial" font-size="9">PYTHON · STREAMLIT · GEMINI · SQLITE</text>',
      '<text x="390" y="558" fill="#fff0ff" font-family="Georgia,serif" font-size="11">Live GitHub milestones · refreshed automatically every 24 hours.</text>',
      '<text x="390" y="579" fill="#d6c7ec" font-family="Georgia,serif" font-size="10">Custom profile signals, not official GitHub awards or a measure of coding skill.</text>',
      '<text x="36" y="630" fill="#d8c4f1" font-family="Arial" font-size="9" letter-spacing="1.3">COSMIC PROFILE · LIVE GITHUB DATA · CUSTOM TROPHY WALL</text>',
      f'<text x="1164" y="630" text-anchor="end" fill="#d8c4f1" font-family="Arial" font-size="9">SYNCED {now:%Y-%m-%d %H:%M UTC}</text>',
      '</svg>'
    ])
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text("\n".join(parts),encoding="utf-8")
    print(f"Wrote {OUT}; repos={len(repos)}, stars={stars}, followers={profile.get('followers',0)}, languages={len(languages)}")

if __name__=="__main__":
    main()
