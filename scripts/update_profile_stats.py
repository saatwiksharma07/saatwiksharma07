#!/usr/bin/env python3
"""Refresh the profile's lightweight GitHub statistics SVG cards.

Uses only Python's standard library and GitHub's public REST API.
"""
from collections import Counter
from datetime import datetime, timezone
from html import escape
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen

USERNAME = "saatwiksharma07"
ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
API = "https://api.github.com"


def get_json(path):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "profile-stats-updater",
    }
    token = os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(f"{API}{path}", headers=headers)
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch_public_repositories():
    repositories = []
    page = 1
    while True:
        batch = get_json(
            f"/users/{USERNAME}/repos?type=owner&per_page=100&page={page}&sort=updated"
        )
        if not batch:
            break
        repositories.extend(
            repo for repo in batch
            if not repo.get("private") and not repo.get("fork")
        )
        if len(batch) < 100:
            break
        page += 1
    return repositories


def svg_shell(title, body, footer):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="495" height="195" viewBox="0 0 495 195" role="img" aria-label="{escape(title)}">
<rect width="495" height="195" rx="14" fill="#0d1117" stroke="#30363d"/>
<text x="26" y="35" fill="#f0f6fc" font-family="Arial,sans-serif" font-size="19" font-weight="700">{escape(title)}</text>
{body}
<text x="26" y="180" fill="#8b949e" font-family="Arial,sans-serif" font-size="10">{escape(footer)}</text>
</svg>
'''


def write_stats(user, repositories):
    stars = sum(repo.get("stargazers_count", 0) for repo in repositories)
    forks = sum(repo.get("forks_count", 0) for repo in repositories)
    values = [
        ("Public repositories", len(repositories)),
        ("Followers", user.get("followers", 0)),
        ("Stars earned", stars),
        ("Forks", forks),
    ]
    positions = [26, 145, 264, 383]
    body = []
    for (label, value), x in zip(values, positions):
        body.append(
            f'<text x="{x}" y="83" fill="#8b949e" font-family="Arial,sans-serif" font-size="11">{escape(label)}</text>'
            f'<text x="{x}" y="116" fill="#58a6ff" font-family="Arial,sans-serif" font-size="25" font-weight="700">{value}</text>'
        )
    body.append('<line x1="26" y1="137" x2="469" y2="137" stroke="#30363d"/>')
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    ASSETS.joinpath("github-stats.svg").write_text(
        svg_shell("GitHub Stats", "\n".join(body), f"Public, non-fork repositories • Updated {updated}"),
        encoding="utf-8",
    )


def write_languages(repositories):
    totals = Counter()
    for repo in repositories:
        languages = get_json(f"/repos/{USERNAME}/{repo['name']}/languages")
        totals.update(languages)
    totals = Counter({name: size for name, size in totals.items() if size > 0})
    top = totals.most_common(6)
    total_bytes = sum(totals.values())
    body = []
    if not top or not total_bytes:
        body.append('<text x="26" y="85" fill="#8b949e" font-family="Arial,sans-serif" font-size="13">No public language data yet.</text>')
    else:
        colors = ["#58a6ff", "#3fb950", "#d2a8ff", "#f0883e", "#f778ba", "#79c0ff"]
        x = 26
        bar_y = 55
        bar_width = 443
        for (name, size), color in zip(top, colors):
            fraction = size / total_bytes
            width = max(2, bar_width * fraction)
            body.append(f'<rect x="{x:.1f}" y="{bar_y}" width="{width:.1f}" height="9" fill="{color}"/>')
            x += width
        for index, (name, size) in enumerate(top):
            y = 84 + index * 15
            percent = size / total_bytes * 100
            color = colors[index]
            body.append(
                f'<circle cx="31" cy="{y-4}" r="4" fill="{color}"/>'
                f'<text x="44" y="{y}" fill="#f0f6fc" font-family="Arial,sans-serif" font-size="11">{escape(name)}</text>'
                f'<text x="465" y="{y}" text-anchor="end" fill="#8b949e" font-family="Arial,sans-serif" font-size="11">{percent:.1f}%</text>'
            )
    ASSETS.joinpath("top-languages.svg").write_text(
        svg_shell("Top Languages", "\n".join(body), "Aggregated byte counts across public, non-fork repositories"),
        encoding="utf-8",
    )


def main():
    ASSETS.mkdir(exist_ok=True)
    user = get_json(f"/users/{USERNAME}")
    repositories = fetch_public_repositories()
    write_stats(user, repositories)
    write_languages(repositories)
    print(f"Updated profile cards using {len(repositories)} public repositories.")


if __name__ == "__main__":
    main()
