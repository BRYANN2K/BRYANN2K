#!/usr/bin/env python3
"""Build the profile's terminal panel, wide and narrow, with live numbers.

Standard library only. The opening scene is static: see make_scene.py. Numbers
are fetched on each run and kept in data/stats.json, so a source that is down
leaves its last known value on the page.

GitHub totals: the workflow's own token only sees public repositories. Without
PROFILE_TOKEN the script adds the new public activity to the last full count.
With PROFILE_TOKEN (read access to private repositories) it recounts them all.

Promethee: read from the public profile page, no account or key needed.
"""
import base64
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATS = ROOT / "data/stats.json"
README = ROOT / "README.md"
USER = os.environ.get("GITHUB_USER", "BRYANN2K")
PROMETHEE = os.environ.get("PROMETHEE_USER", "bryann2k")
FULL = os.environ.get("PROFILE_TOKEN", "")
TOKEN = FULL or os.environ.get("GITHUB_TOKEN", "")

BG, FG, TEXT, MUTED, LINE, ACCENT = "#0a0714", "#f6f2ff", "#cfc6ea", "#9489bd", "#40365f", "#a98bf8"
SIZE = 17
ADV, ROW = SIZE * .6, SIZE * 1.32  # one character cell
LEAD = 1.3  # rows between two lines of a list

PROJECTS = [  # name, wide text, narrow text, role, colour
    ("amontOS", "Business software built around your trade. Opening soon.", "Software built around your trade", "company", "#f6f2ff"),
    ("Stip", "Spec-driven framework for coding agents, proof before merge", "Spec-driven agent framework", "main", "#a98bf8"),
    ("Diazo", "Design canvas for humans and AI agents, together and live", "Canvas for humans and agents", "main", "#5c8aff"),
    ("Cartouche", "Free game launcher for Apple silicon Macs", "Game launcher for Mac", "side", "#ff6b78"),
    ("sbx-burner", "Coding agents in disposable sandboxes", "Agents in throwaway VMs", "side", "#e8b44a"),
]
OFFER = "-20% with code bryann2k"  # Promethee affiliate code, linked in the README
STACK = [
    ("Languages", ["TypeScript, Go, Python, Bash"]),
    ("Product", ["React, Astro, PostgreSQL, Redis"]),
    ("Infra", ["Kubernetes, Terraform, Docker, AWS"]),
    ("Certified", ["CKA, LFCS, Terraform Associate"]),
]


# ---------------------------------------------------------------- data

def fetch(url, body=None, auth=True):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None)
    req.add_header("User-Agent", "profile-builder")
    if auth and TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8")


def count(kind, query):
    q = urllib.parse.urlencode({"q": query, "per_page": 1})
    data = json.loads(fetch(f"https://api.github.com/search/{kind}?{q}"))
    if data.get("incomplete_results"):
        raise ValueError(f"incomplete count for {query}")
    return data["total_count"]


def github_totals(old):
    new = {}
    for key, kind, query in (("commits", "commits", f"author:{USER}"),
                             ("prs", "issues", f"is:pr author:{USER}"),
                             ("merged", "issues", f"is:pr is:merged author:{USER}")):
        public = count(kind, query + " is:public")
        last = old.get(key, {"all": public, "public": public})
        total = count(kind, query) if FULL else last["all"] + max(0, public - last["public"])
        new[key] = {"all": total, "public": public}
    return new


def calendar(_):
    query = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{" \
            "totalContributions weeks{contributionDays{contributionCount weekday}}}}}}"
    data = json.loads(fetch("https://api.github.com/graphql", {"query": query, "variables": {"u": USER}}))
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = []
    for week in cal["weeks"]:
        days = [None] * 7
        for day in week["contributionDays"]:
            days[day["weekday"]] = day["contributionCount"]
        weeks.append(days)
    return {"total": cal["totalContributions"], "weeks": weeks}


def promethee(_):
    html = fetch(f"https://www.promethee.io/{PROMETHEE}", auth=False)
    items = [re.sub(r"<[^>]+>", "", li).strip() for li in re.findall(r"<li(?:\s[^>]*)?>(.*?)</li>", html, re.S)]

    def field(pattern):
        return next((m.group(1) for m in (re.match(pattern, i, re.I) for i in items) if m), None)

    found = {
        "hours": field(r"([\d,]+)h(?:\s*\d+m)? of focus$"),
        "sessions": field(r"([\d,]+) sessions?$"),
        "streak": field(r"([\d,]+)-day streak$"),
        "level": field(r"Level ([\d,]+)$"),
        "league": field(r"(\w+) league\b"),
    }
    if not found["hours"]:
        raise ValueError("no public Promethee statistics on the page")
    return {k: int(v.replace(",", "")) if v and k != "league" else v for k, v in found.items()}


def collect():
    stats = json.loads(STATS.read_text()) if STATS.exists() else {}
    for key, source in (("github", github_totals), ("calendar", calendar), ("promethee", promethee)):
        try:
            stats[key] = source(stats.get(key, {}))
        except Exception as error:  # keep yesterday's value
            if key not in stats:
                raise
            print(f"::warning::{key} not refreshed: {error}", file=sys.stderr)
    STATS.parent.mkdir(exist_ok=True)
    STATS.write_text(json.dumps(stats, separators=(",", ":")) + "\n")
    return stats


# ---------------------------------------------------------------- drawing

def face(family, name, weight=400):
    data = base64.b64encode((ROOT / f"scripts/fonts/{name}.woff2").read_bytes()).decode()
    return f"@font-face{{font-family:{family};font-weight:{weight};src:url(data:font/woff2;base64,{data}) format('woff2')}}"


def logo(name, x, y, size):
    """An official logo from scripts/logos, drawn in its own colours or in white."""
    file = next((ROOT / "scripts/logos").glob(f"{name}.[ps][nv]g"))
    if file.suffix == ".svg":
        path = re.search(r'<path d="([^"]+)"', file.read_text()).group(1)
        return f'<path transform="translate({x:.1f} {y:.1f}) scale({size / 24:.4f})" fill="{FG}" d="{path}"/>'
    data = base64.b64encode(file.read_bytes()).decode()
    # Cropped to the white symbol: "screen" lets its black disc melt into the panel.
    return (f'<svg x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" viewBox="26 28 80 80" style="mix-blend-mode:screen">'
            f'<image width="132" height="132" href="data:image/png;base64,{data}"/></svg>')


class Terminal:
    """A grid of character cells, with boxes drawn in line characters."""

    def __init__(self, cols, pad):
        self.cols, self.pad, self.out = cols, pad, []
        self.width = round(cols * ADV + 2 * pad)

    def at(self, col, row):
        return self.pad + col * ADV, self.pad + (row + .78) * ROW

    def text(self, col, row, s, ink=TEXT, bold=False):
        x, y = self.at(col, row)
        weight = ' font-weight="700"' if bold else ""
        self.out.append(f'<text x="{x:.1f}" y="{y:.1f}" fill="{ink}"{weight}>{escape(s)}</text>')

    def big(self, col, row, s, size, ink=FG):
        x, y = self.at(col, row)
        self.out.append(f'<text class="d" x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{ink}">{escape(s)}</text>')

    def box(self, col, row, cols, rows, title, right="", mark="", ink=MUTED):
        lead = 3 if mark else 0  # cells kept free for the logo
        fill = cols - 5 - lead - len(title) - (len(right) + 3 if right else 0)
        self.text(col, row, "╭─", LINE)
        if mark:
            x, y = self.at(col + 2.7, row)
            self.out.append(logo(mark, x, y - SIZE * .36 - 13, 26))
        self.text(col + 3 + lead, row, title, ACCENT, True)
        self.text(col + 4 + lead + len(title), row, "─" * fill, LINE)
        if right:
            self.text(col + 5 + lead + len(title) + fill, row, right, ink)
        self.text(col + cols - (2 if right else 1), row, "─╮" if right else "╮", LINE)
        # One stroke for each side: stacked characters would leave gaps.
        x, top = self.pad + (col + .5) * ADV, self.pad + (row + .86) * ROW
        for side in (x, x + (cols - 1) * ADV):
            self.out.append(f'<path d="M{side:.1f} {top:.1f}V{self.pad + (row + rows - .9) * ROW + 4:.1f}" stroke="{LINE}" stroke-width="1.4"/>')
        self.text(col, row + rows - 1, "╰" + "─" * (cols - 2) + "╯", LINE)

    def svg(self, rows, title):
        height = round(rows * ROW + 2 * self.pad)
        css = (face("M", "mono-regular") + face("M", "mono-bold", 700) + face("D", "digits")
               + "text{font-family:M,ui-monospace,Menlo,monospace;white-space:pre}.d{font-family:D,Arial Black,sans-serif;letter-spacing:-1px}"
               + "@keyframes c{50%{opacity:0}}.c{animation:c 1.1s steps(1) infinite}@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.width} {height}" width="{self.width}" height="{height}" font-size="{SIZE}" role="img">'
                f'<title>{escape(title)}</title><style>{css}</style><rect width="{self.width}" height="{height}" rx="{16 if self.cols > 60 else 10}" fill="{BG}"/>{"".join(self.out)}</svg>\n')


def mix(stops, t):
    t = min(.9999, max(0, t)) * (len(stops) - 1)
    a, b = ([int(s[j:j + 2], 16) for j in (1, 3, 5)] for s in stops[int(t):int(t) + 2])
    return "#" + "".join(f"{round(p + (q - p) * (t % 1)):02x}" for p, q in zip(a, b))


def projects(t, row, cols, wide):
    t.box(0, row, cols, 5 * LEAD + 2, "projects")
    for i, (name, long, short, role, ink) in enumerate(PROJECTS):
        y = row + 1.15 + i * LEAD
        text = long if wide else short
        assert 16 + len(text) <= cols - (11 if wide else 2), f"{name}: text too long"
        t.text(2, y, "■", ink)
        t.text(4, y, name, FG, True)
        t.text(16, y, text, TEXT)
        if wide:
            t.text(cols - 2 - len(role), y, role, MUTED)
    return row + 5 * LEAD + 2


def pair(t, col, row, cols, title, right, ink, left, other, note):
    """Two large numbers side by side in one box."""
    t.box(col, row, cols, 7.2, title, right, title, ink)
    for (value, label), x in ((left, col + 2), (other, col + cols // 2 + 2)):
        t.big(x, row + 2.75, value, 46)
        t.text(x, row + 4, label, TEXT)
    t.text(col + 2, row + 5.2, note, MUTED)
    return row + 7.2


def activity(t, row, cols, calendar, weeks):
    data = [sum(day or 0 for day in week) for week in calendar["weeks"]][-weeks:]
    t.box(0, row, cols, 7, "activity", f'{calendar["total"]:,} contributions in a year')
    span = (cols - 4) * ADV / len(data)
    base = t.pad + (row + 5.85) * ROW
    for i, value in enumerate(data):
        # A square root keeps the quiet weeks visible beside the busiest one.
        steps = 1 + round((value / max(max(data), 1)) ** .5 * 15) if value else 1
        for k in range(steps):
            x = t.pad + 2 * ADV + i * span
            ink = LINE if not value else mix(["#4b3a92", "#8a6bf0", "#efe8ff"], k / 15)
            t.out.append(f'<rect x="{x:.1f}" y="{base - k * 6.4 - 4.4:.1f}" width="{span * .68:.1f}" height="4.4" fill="{ink}"/>')
    return row + 7


def stack(t, row, cols, wide):
    height = (2 if wide else 4) * LEAD + 2
    t.box(0, row, cols, height, "stack")
    for i, (key, (value,)) in enumerate(STACK):
        x, y = ((i % 2) * (cols // 2), i // 2) if wide else (0, i)
        t.text(x + 2, row + 1.15 + y * LEAD, key, FG, True)
        t.text(x + 13, row + 1.15 + y * LEAD, value, TEXT)
    return row + height


def terminal(s, wide):
    g, f = s["github"], s["promethee"]
    cols = 98 if wide else 50
    t = Terminal(cols, 26 if wide else 14)
    prompt = "bryan@amontos:~$ "
    t.text(0, 0, prompt, MUTED)
    t.text(len(prompt), 0, "whoami --all" if wide else "whoami", FG)
    row = projects(t, 1.6, cols, wide) + .3
    github = ("github", f"@{USER}", MUTED, (f'{g["commits"]["all"]:,}', "commits"), (f'{g["prs"]["all"]:,}', "pull requests"),
              f'{g["merged"]["all"]:,} merged, public and private')
    focus = ("promethee", OFFER, FG, (f'{f["hours"]:,}h', "deep focus"), (f'{f["streak"]}d', "streak"),
             f'{f["sessions"]:,} sessions, level {f["level"]}, {f["league"]} league')
    if wide:
        pair(t, 0, row, 48, *github)
        row = pair(t, 50, row, 48, *focus) + .3
    else:
        row = pair(t, 0, row, cols, *github) + .3
        row = pair(t, 0, row, cols, *focus) + .3
    row = activity(t, row, cols, s["calendar"], 53 if wide else 30) + .3
    row = stack(t, row, cols, wide) + .5
    t.text(0, row, prompt, MUTED)
    x, y = t.at(len(prompt), row)
    t.out.append(f'<rect class="c" x="{x:.1f}" y="{y - SIZE * .82:.1f}" width="{ADV:.1f}" height="{SIZE * 1.08:.1f}" fill="{ACCENT}"/>')
    return t.svg(row + 1, "Projects and numbers")


def alt(s):
    g, f = s["github"], s["promethee"]
    return ("Projects: " + "; ".join(f"{name} ({role}): {text}" for name, text, _, role, _ in PROJECTS)
            + f'. GitHub: {g["commits"]["all"]:,} commits, {g["prs"]["all"]:,} pull requests, {g["merged"]["all"]:,} merged. '
              f'Promethee: {f["hours"]:,} hours of deep focus, {f["streak"]}-day streak, {f["sessions"]:,} sessions, level {f["level"]}, {f["league"]} league, {OFFER}. '
            + "Stack: " + "; ".join(f"{k}: {v}" for k, (v,) in STACK) + ".")


def main():
    s = collect()
    (ROOT / "assets/terminal.svg").write_text(terminal(s, True), encoding="utf-8")
    (ROOT / "assets/terminal-narrow.svg").write_text(terminal(s, False), encoding="utf-8")
    text = README.read_text(encoding="utf-8")
    new = re.sub(r'(assets/terminal\.svg" width="100%" alt=")[^"]*', lambda m: m.group(1) + escape(alt(s)), text)
    if new != text:
        README.write_text(new, encoding="utf-8")
    print(alt(s))


if __name__ == "__main__":
    main()
