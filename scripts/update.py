#!/usr/bin/env python3
"""Refresh the profile: fetch the public numbers, then redraw the cards that show them.

    python3 scripts/update.py              fetch, redraw the daily cards
    python3 scripts/update.py --all        redraw every card, projects and links included
    python3 scripts/update.py --offline    use data/stats.json as it is

Numbers are kept in data/stats.json, so a source that is down leaves its last
known value on the page.

GitHub: the workflow's own token only sees public repositories. Without
PROFILE_TOKEN the new public activity is added to the last full count. With
PROFILE_TOKEN (read access to private repositories) everything is recounted.

Promethee and X: read from public pages, no account or key needed.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

os.environ.setdefault("SOURCE_DATE_EPOCH", "0")  # same input, same file: no commit without a change

ROOT = Path(__file__).resolve().parent.parent
STATS = ROOT / "data/stats.json"
README = ROOT / "README.md"
USER = os.environ.get("GITHUB_USER", "BRYANN2K")
PROMETHEE = os.environ.get("PROMETHEE_USER", "bryann2k")
X_USER = os.environ.get("X_USER", "bryann2k")
FULL = os.environ.get("PROFILE_TOKEN", "")
TOKEN = FULL or os.environ.get("GITHUB_TOKEN", "")


def fetch(url, body=None, auth=False):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None)
    req.add_header("User-Agent", "profile-builder")
    if auth and TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8")


def graphql(query):
    data = json.loads(fetch("https://api.github.com/graphql", {"query": query, "variables": {"u": USER}}, auth=True))
    if data.get("errors"):
        raise ValueError(data["errors"][0]["message"])
    return data["data"]["user"]


def count(kind, query):
    q = urllib.parse.urlencode({"q": query, "per_page": 1})
    data = json.loads(fetch(f"https://api.github.com/search/{kind}?{q}", auth=True))
    if data.get("incomplete_results"):
        raise ValueError(f"incomplete count for {query}")
    return data["total_count"]


def github(old):
    new = {}
    for key, kind, query in (
        ("commits", "commits", f"author:{USER}"),
        ("prs", "issues", f"is:pr author:{USER}"),
        ("merged", "issues", f"is:pr is:merged author:{USER}"),
    ):
        public = count(kind, query + " is:public")
        last = old.get(key, {"all": public, "public": public})
        total = count(kind, query) if FULL else last["all"] + max(0, public - last["public"])
        new[key] = {"all": total, "public": public}
    return new


def stars(_):
    repos = graphql(
        "query($u:String!){user(login:$u){repositories(first:100,ownerAffiliations:OWNER,"
        "privacy:PUBLIC,isFork:false){nodes{stargazerCount}}}}"
    )["repositories"]["nodes"]
    return sum(repo["stargazerCount"] for repo in repos)


def weeks(_):
    calendar = graphql(
        "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{"
        "weeks{firstDay contributionDays{contributionCount}}}}}}"
    )
    found = [
        [week["firstDay"], sum(day["contributionCount"] for day in week["contributionDays"])]
        for week in calendar["contributionsCollection"]["contributionCalendar"]["weeks"]
    ]
    if len(found) < 40 or not any(total for _, total in found):
        raise ValueError("contribution calendar is empty")
    return found


def number(text):
    return int(text.replace(",", ""))


def promethee(old):
    html = fetch(f"https://www.promethee.io/{PROMETHEE}")
    items = [re.sub(r"<[^>]+>", "", li).strip() for li in re.findall(r"<li(?:\s[^>]*)?>(.*?)</li>", html, re.S)]
    new = dict(old)
    for pattern in (
        r"(?P<hours>[\d,]+)h(?:\s*\d+m)? of focus$",
        r"(?P<sessions>[\d,]+) sessions?$",
        r"(?P<streak>[\d,]+)-day streak$",
        r"(?P<followers>[\d,]+) followers?$",
        r"(?P<league>\w+) league, #(?P<rank>[\d,]+) of (?P<of>[\d,]+)$",
    ):
        for item in items:
            if match := re.match(pattern, item, re.I):
                new.update({k: v if k == "league" else number(v) for k, v in match.groupdict().items()})
    if not any(re.search(r"of focus$", item) for item in items):
        raise ValueError("no public statistics on the page")
    return new


def congrats(_):
    """Only written once the page has run its script, so a browser has to open it."""
    names = ("google-chrome", "chromium", "chromium-browser")
    browser = os.environ.get("CHROME") or next(filter(None, map(shutil.which, names)), None)
    if not browser:
        raise ValueError("no browser to open the page")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        page = subprocess.run(
            [
                browser,
                "--headless",
                "--disable-gpu",
                f"--user-data-dir={profile}",
                "--virtual-time-budget=10000",
                "--dump-dom",
                f"https://www.promethee.io/{PROMETHEE}",
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
        ).stdout
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b.*?</\1>", "", page, flags=re.S)))
    match = re.search(r"([\d,]+) congrats\b", text)
    if not match:
        raise ValueError("no congrats on the page")
    return number(match.group(1))


def x_followers(_):
    user = json.loads(fetch(f"https://api.fxtwitter.com/{X_USER}"))["user"]
    if user["screen_name"].lower() != X_USER.lower():
        raise ValueError("wrong account")
    return int(user["followers"])


SOURCES = {"github": github, "stars": stars, "weeks": weeks, "promethee": promethee, "congrats": congrats, "x_followers": x_followers}


def collect(stats):
    for key, source in SOURCES.items():
        try:
            stats[key] = source(stats.get(key, {}))
        except Exception as error:  # keep the last known value
            if key not in stats:
                raise
            print(f"::warning::{key} not refreshed: {error}", file=sys.stderr)
    return stats


def describe(stats):
    """Alternative texts that carry numbers, by card."""
    g, p = stats["github"], stats["promethee"]
    peak = max(stats["weeks"], key=lambda week: week[1])
    return {
        "hero": "Bryan Nicodème, founder of amontOS and freelance product engineer, Brussels and Cebu City. "
        f"Behind, a year of contributions drawn as a mountain, {peak[1]:,} in its best week.",
        "m-x": f"{stats['x_followers']:,} followers on X",
        "gh": f"GitHub: {g['commits']['all']:,} commits, {g['prs']['all']:,} pull requests, "
        f"{g['merged']['all']:,} merged, {stats['stars']:,} stars",
        "prom": f"Promethee: {p['hours']:,} hours of deep focus, {p['streak']:,} day streak, {p['sessions']:,} sessions, "
        f"{stats['congrats']:,} congrats, {p['league']} league #{p['rank']} of {p['of']}, "
        f"{p['followers']:,} followers. 20% off with code bryann2k",
    }


def refresh_readme(stats):
    text = README.read_text()
    for card, alt in describe(stats).items():
        text, found = re.subn(rf'(<img src="assets/{card}\.svg"[^>]* alt=")[^"]*(")', lambda m: m[1] + alt + m[2], text)
        if found != 1:
            raise SystemExit(f"README.md: card {card} found {found} times")
    README.write_text(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()

    stats = json.loads(STATS.read_text()) if STATS.exists() else {}
    if not args.offline:
        stats = collect(stats)
        STATS.write_text(json.dumps(stats, separators=(",", ":")) + "\n")

    from cards import hero, mini, numbers, projects

    hero.build(stats["weeks"])
    numbers.build(dict(stats["github"], stars=stats["stars"]), dict(stats["promethee"], congrats=stats["congrats"]))
    mini.x_card(stats["x_followers"])
    if args.all:
        projects.build()
        mini.build()
    refresh_readme(stats)


if __name__ == "__main__":
    main()
