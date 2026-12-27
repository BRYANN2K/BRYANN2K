#!/usr/bin/env python3
"""Build the profile's ASCII panels in light and dark, wide and narrow.

Standard library only. The art comes from scripts/art/art.json (see
make_art.py); the numbers are fetched on each run and kept in data/stats.json,
so a source that is down leaves its last known value on the page.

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
OUT = ROOT / "assets/ascii"
STATS = ROOT / "data/stats.json"
README = ROOT / "README.md"
USER = os.environ.get("GITHUB_USER", "BRYANN2K")
PROMETHEE = os.environ.get("PROMETHEE_USER", "bryann2k")
FULL = os.environ.get("PROFILE_TOKEN", "")
TOKEN = FULL or os.environ.get("GITHUB_TOKEN", "")
ART = json.loads((ROOT / "scripts/art/art.json").read_text(encoding="utf-8"))

WIDE, NARROW = 840, 420
ADV = .6  # JetBrains Mono advance, in em
SHAPE, PHOTO = 1.4, 1.8  # cell height / width, as in make_art.py

THEMES = {
    "dark": {
        "fg": "#f0ecff", "muted": "#a49fb8", "faint": "#4d4863", "accent": "#a98bf8", "glow": "#ffffff",
        "1": "#65569a", "2": "#8370c6", "3": "#a98bf8", "4": "#cdbcff", "5": "#f6f2ff",
        "p": "#a98bf8", "w": "#ece7dc", "s": "#7d8296", "k": "#4a4d5a", "r": "#ff5a69", "g": "#e8b44a",
        "m": "#5d6172", "b": "#4c7dff", "o": "#f27a52", "hole": "#f6f2ff", "h0": "#2f2b3f", "h1": "#54448c", "h2": "#7d63cf", "h3": "#a98bf8", "h4": "#e2d8ff",
    },
    "light": {
        "fg": "#1b1530", "muted": "#5d5771", "faint": "#bdb7cc", "accent": "#5726ca", "glow": "#b79cff",
        "1": "#b9a8ea", "2": "#9379dc", "3": "#6d45d3", "4": "#4a1fb0", "5": "#25104f",
        "p": "#6d45d3", "w": "#3a3350", "s": "#5a5e6e", "k": "#2b2d36", "r": "#e2384a", "g": "#b57d0c",
        "m": "#444755", "b": "#1f5fff", "o": "#c8471f", "hole": "#ffffff", "h0": "#d9d5e3", "h1": "#b9a8ea", "h2": "#9379dc", "h3": "#5726ca", "h4": "#25104f",
    },
}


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


def release(_):
    return json.loads(fetch(f"https://api.github.com/repos/{USER}/cartouche/releases/latest"))["tag_name"]


def collect():
    stats = json.loads(STATS.read_text()) if STATS.exists() else {}
    for key, source in (("github", github_totals), ("calendar", calendar),
                        ("promethee", promethee), ("cartouche", release)):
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

def font(name):
    data = base64.b64encode((ROOT / f"scripts/fonts/mono-{name}.woff2").read_bytes()).decode()
    weight = 700 if name == "bold" else 400
    return f"@font-face{{font-family:M;font-weight:{weight};src:url(data:font/woff2;base64,{data}) format('woff2')}}"


FONTS = font("regular") + font("bold")


class Panel:
    def __init__(self, theme, width):
        self.t, self.w, self.h = THEMES[theme], width, 0
        self.theme, self.wide = theme, width == WIDE
        self.body, self.css, self.defs = [], [], []

    def text(self, x, y, s, tone="fg", size=14, bold=False, extra=""):
        self.body.append(f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" fill="{self.t[tone]}"'
                         f'{" font-weight=\"700\"" if bold else ""}{extra}>{escape(s)}</text>')

    def pair(self, x, y, key, value, cols, size=14):
        dots = "." * (13 - len(key) - 1)
        assert 14 + len(value) <= cols, f"{key}: {value} is too long"
        self.body.append(f'<text x="{x:g}" y="{y:g}" font-size="{size:g}"><tspan fill="{self.t["accent"]}" font-weight="700">{key}</tspan>'
                         f'<tspan fill="{self.t["faint"]}"> {dots} </tspan><tspan fill="{self.t["fg"]}">{escape(value)}</tspan></text>')

    def rule(self, y, left, right="", margin=0):
        cols = int(self.w / (14 * ADV)) - margin
        fill = cols - len(left) - len(right) - 1 - (1 if right else 0)
        self.body.append(f'<text x="0" y="{y:g}" font-size="14"><tspan fill="{self.t["accent"]}" font-weight="700">{escape(left)}</tspan>'
                         f'<tspan fill="{self.t["faint"]}"> {"-" * fill} </tspan><tspan fill="{self.t["muted"]}">{escape(right)}</tspan></text>')

    def art(self, piece, x, y, cw, tones=None, bold=True):
        """Draw a piece with its top left corner at x, y; return its height."""
        rows = ART[piece] if isinstance(piece, str) else piece
        size, rh = cw / ADV, cw * (PHOTO if str(piece).startswith("portrait") else SHAPE)
        self.body.append(f'<g font-size="{size:.3f}"{" font-weight=\"700\"" if bold else ""}>')
        for i, (chars, marks) in enumerate(rows):
            if not chars.strip():
                continue
            start = len(chars) - len(chars.lstrip())
            chars, marks = chars.rstrip()[start:], marks[start:]
            runs, tone = [], None
            for c, m in zip(chars, marks):
                if c != " " and m != tone:
                    tone = m
                    runs.append([m, ""])
                runs[-1][1] += c
            spans = "".join(f'<tspan fill="{self.t[(tones or {}).get(m, m)]}">{escape(s)}</tspan>' for m, s in runs)
            self.body.append(f'<text x="{x + start * cw:.2f}" y="{y + i * rh + size * .82:.2f}">{spans}</text>')
        self.body.append("</g>")
        return len(rows) * rh

    def blink(self, piece, x, y, cw, tone, css):
        self.body.append(f'<g class="{css}">')
        self.art(piece, x, y, cw, {k: tone for k in "abgpw"})
        self.body.append("</g>")

    def svg(self, title):
        css = "".join(self.css)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h:g}" width="{self.w}" height="{self.h:g}" role="img">'
                f'<title>{escape(title)}</title><style>{FONTS}text{{font-family:M,ui-monospace,Menlo,Consolas,monospace;white-space:pre}}'
                f'{css}@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>'
                f'<defs>{"".join(self.defs)}</defs>{"".join(self.body)}</svg>\n')


def cols(piece):
    return max(len(r[0].rstrip()) for r in (ART[piece] if isinstance(piece, str) else piece))


def number(n, unit=""):
    """Compose digits, with a gap between thousands."""
    rows = [["", ""] for _ in ART["d0"]]
    for i, ch in enumerate(f"{n:,}" + unit):
        glyph = None if ch == "," else ART["d" + ch]
        for r, row in enumerate(rows):
            chars, marks = glyph[r] if glyph else ("    ", "    ")
            row[0] += chars + "  "
            row[1] += marks + "  "
    return rows


def split(piece, inside):
    """Separate the cells where inside(x, y) holds from the others."""
    keep, taken = [], []
    for y, (chars, marks) in enumerate(ART[piece]):
        hit = [inside(x, y) for x in range(len(chars))]
        keep.append(["".join(" " if h else c for h, c in zip(hit, s)) for s in (chars, marks)])
        taken.append(["".join(c if h else " " for h, c in zip(hit, s)) for s in (chars, marks)])
    return keep, taken


# ---------------------------------------------------------------- panels

FACTS = [
    ("Founder", "amontOS"),
    ("Craft", "Product engineer"),
    ("Base", "Brussels / Cebu City"),
    ("Main", "Stip, Cartouche"),
    ("Side", "sbx-burner, Diazo"),
    None,
    ("Languages", "TypeScript, Go, Python, Bash"),
    ("Product", "React, Astro, PostgreSQL, Redis"),
    ("Infra", "Kubernetes, Terraform, Docker"),
    ("Certified", "CKA, LFCS, Terraform Assoc."),
    ("Before", "5 years in systems & networks"),
]


def hero(p, _):
    def name(piece, y):
        cw = p.w / cols(piece)
        h = p.art(piece, 0, y, cw, {"a": "accent"})
        # A light passes over the lettering every few seconds.
        mark = f"m{len(p.defs)}"
        p.defs.append(f'<linearGradient id="g{mark}"><stop offset="0" stop-color="#000"/><stop offset=".5" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
                      f'<mask id="{mark}" maskUnits="userSpaceOnUse" x="0" y="0" width="{p.w}" height="900"><rect class="sweep" x="-260" y="0" width="240" height="900" fill="url(#g{mark})"/></mask>')
        p.body.append(f'<g mask="url(#{mark})">')
        p.art(piece, 0, y, cw, {"a": "glow"})
        p.body.append("</g>")
        return y + h

    p.css.append(f"@keyframes sweep{{0%,55%{{transform:none}}100%{{transform:translateX({p.w + 520}px)}}}}.sweep{{animation:sweep 7s ease-in-out infinite}}"
                 "@keyframes cur{50%{opacity:0}}.cur{animation:cur 1.1s steps(1) infinite}")
    face = f"portrait-{p.theme}"
    if p.wide:
        y = name("name", 4) + 26
        ph = p.art(face, 0, y, 4.3, bold=False)
        x, top, step, n = 440, y + 40, 27, 47
    else:
        y = name("last", name("first", 4) + 10) + 20
        y += p.art(face, 8, y, 4.4, bold=False)
        x, top, step, n, ph = 0, y + 26, 25, 50, 0
    p.text(x, top, "bryan@amontos:~$ whoami", "muted")
    row = top + step * 1.4
    for fact in FACTS:
        if fact:
            p.pair(x, row, *fact, n)
        row += step if fact else step * .6
    p.text(x, row + step * .4, "bryan@amontos:~$", "muted")
    p.text(x + 17 * 14 * ADV, row + step * .4, "@", "accent", bold=True, extra=' class="cur"')
    p.h = round(max(y + ph if p.wide else 0, row + step * .4 + 14))


def stats(p, s):
    g, f = s["github"], s["promethee"]
    blocks = [
        (number(g["commits"]["all"]), "commits on GitHub", "all repositories, public and private"),
        (number(g["prs"]["all"]), "pull requests", f'{g["merged"]["all"]:,} merged'),
        (number(f["hours"], "h"), "of deep focus on Promethee", f'{f["sessions"]:,} sessions, level {f["level"]}'),
        (number(f["streak"], "d"), "focus streak", f'{f["league"]} league'),
    ]
    p.rule(14, "numbers", "updated daily")
    cw, y = 2.35, 44
    for i, (art, label, note) in enumerate(blocks):
        x = (i % 2) * 440 if p.wide else 0
        h = p.art(art, x, y, cw, {"a": "accent" if i < 2 else "o"})
        p.text(x, y + h + 24, label, bold=True)
        p.text(x, y + h + 44, note, "muted")
        if not p.wide or i % 2:
            y += h + 78
    cal = s["calendar"]
    weeks = cal["weeks"] if p.wide else cal["weeks"][-26:]
    counts = sorted(c for w in cal["weeks"] for c in w if c)
    cuts = [counts[int(len(counts) * q)] for q in (.25, .5, .8)] if counts else [1, 2, 3]
    step = p.w / len(weeks)
    for d in range(7):
        for level in range(5):
            line = []
            for i, week in enumerate(weeks):
                c = week[d]
                if c is not None and (0 if not c else 1 + sum(c > k for k in cuts)) == level:
                    line.append(i)
            if line:
                xs = " ".join(f"{i * step + (step - 14.4) / 2 + k * 7.2:.1f}" for i in line for k in (0, 1))
                p.body.append(f'<text x="{xs}" y="{y + 8 + d * 15}" font-size="12" font-weight="700" fill="{p.t[f"h{level}"]}">{["..", "::", "++", "##", "@@"][level] * len(line)}</text>')
    y += 7 * 15 + 20
    p.text(0, y, f'{cal["total"]:,} contributions in the last year' if p.wide else f'{cal["total"]:,} contributions in a year, last 26 weeks shown', "muted", 14 if p.wide else 13)
    p.h = round(y + 12)


def copy(p, x, y, title, cw, tone, lines, cmd=None):
    y += p.art(title, x, y, cw, {"a": tone}) + 32
    for i, line in enumerate(lines):
        p.text(x, y, line, "fg" if i < 2 else "muted", bold=i == 0)
        y += 22
    if cmd:
        y += 12
        p.text(x, y, "$", tone, bold=True)
        p.text(x + 2 * 14 * ADV, y, cmd, "muted")
        y += 14
    return y


def amontos(p, _):
    p.rule(14, "the company", "amontos.be")
    lines = ["Business software built around your trade.", "Paper moves to the screen, your tools",
             "come together, repetitive work runs itself.", "Opening soon."]
    h = p.art("amontos", 0, 42, 400 / cols("amontos"), {"a": "fg"})
    x, y = (468, 54) if p.wide else (0, 42 + h + 32)
    for i, line in enumerate(lines):
        p.text(x, y + i * 22, line, ("fg", "muted", "muted", "accent")[i], bold=i in (0, 3))
    p.h = round(max(42 + h, y + 3 * 22) + 14)


def stip(p, _):
    p.rule(14, "main project", "github.com/BRYANN2K/stip" if p.wide else "BRYANN2K/stip")
    text = ["Spec-driven framework for coding agents.", "You approve the contract, agents build it,", "the engine proves it before you see the PR."]
    cw = 4.1 if p.wide else 3.9
    x, y = (p.w - 104 * cw, 34) if p.wide else (6, 34)
    h = p.art("octopus", x, y, cw)
    # The eyes are holes in the head: fill them for an instant and it blinks.
    eyes = []
    for r, (chars, _m) in enumerate(ART["octopus"]):
        line = [" "] * len(chars)
        if .4 <= r / len(ART["octopus"]) <= .56:
            for m in re.finditer(r"(?<=\S)( {3,5})(?=\S)", chars):
                if m.start() > 54:
                    line[m.start():m.end()] = "@" * len(m.group(1))
        s = "".join(line)
        eyes.append([s, s.replace("@", "p")])
    p.css.append("@keyframes bl{0%,94%,100%{opacity:0}95%,98%{opacity:1}}.bl{animation:bl 4.6s steps(1) infinite;opacity:0}")
    p.blink(eyes, x, y, cw, "p", "bl")
    if p.wide:
        copy(p, 0, 74, "stip", 3.4, "fg", text, "npx github:BRYANN2K/stip")
        p.h = round(y + h + 8)
    else:
        p.h = round(copy(p, 0, y + h + 24, "stip", 3, "fg", text, "npx github:BRYANN2K/stip"))


def cartouche(p, s):
    p.rule(14, "main project", "github.com/BRYANN2K/cartouche" if p.wide else "BRYANN2K/cartouche")
    text = ["A free game launcher for Apple silicon Macs.", "Steam, Epic, GOG, Amazon, Windows installers", "and console games, in one library.", f'Latest release: {s["cartouche"]}']
    cmd = "brew install --cask bryann2k/cartouche/cartouche"
    if p.wide:
        h = p.art("cartridge", 40, 38, 4.4, {"w": "hole"})
        copy(p, 330, 74, "cartouche", 500 / cols("cartouche"), "fg", text, cmd)
        p.h = round(38 + h + 8)
    else:
        h = p.art("cartridge", 110, 38, 4.4, {"w": "hole"})
        p.h = round(copy(p, 0, 38 + h + 26, "cartouche", 400 / cols("cartouche"), "fg", text, "brew install --cask \\"))
        p.text(4 * 14 * ADV, p.h + 6, "bryann2k/cartouche/cartouche", "muted")
        p.h += 20


def side(p, piece, title, address, text, extra=None):
    p.rule(14, "side project", address, margin=2)
    cw = 3.7
    x = (p.w - 56 * cw) / 2
    y = 36 + (252 - len(ART[piece]) * cw * SHAPE) / 2
    if extra:
        still, moving = split(piece, extra)
        p.art(still, x, y, cw)
        p.css.append("@keyframes em{50%{opacity:.25}}.em{animation:em 2.4s ease-in-out infinite}")
        p.body.append('<g class="em">')
        p.art(moving, x, y, cw)
        p.body.append("</g>")
    else:
        p.art(piece, x + (56 - cols(piece)) * cw / 2, y, cw)
    p.h = round(copy(p, 0, 310, title, 380 / cols("burner"), "fg", text)) - 4


def burner(p, _):
    side(p, "robot", "burner", "BRYANN2K/sbx-burner",
         ["Coding agents in disposable sandboxes.", "Pick a security or QA recipe, set the scope,", "get a report with proof."],
         lambda x, y: x > 33 and y < len(ART["robot"]) * .3)


def diazo(p, _):
    side(p, "diazomark", "diazo", "BRYANN2K/diazo",
         ["A self-hosted design canvas. Alpha.", "Humans and AI agents design together, live,", "and the design flows into your repo."])


PANELS = [("hero", hero, True), ("stats", stats, True), ("amontos", amontos, True), ("stip", stip, True),
          ("cartouche", cartouche, True), ("sbx-burner", burner, False), ("diazo", diazo, False)]


def alt(s):
    g, f = s["github"], s["promethee"]
    return (f'{g["commits"]["all"]:,} commits and {g["prs"]["all"]:,} pull requests on GitHub, {g["merged"]["all"]:,} merged. '
            f'On Promethee: {f["hours"]:,} hours of focus, {f["sessions"]:,} sessions, a {f["streak"]}-day streak, '
            f'level {f["level"]}, {f["league"]} league.')


def main():
    s = collect()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, draw, both in PANELS:
        for theme in THEMES:
            for width in (WIDE, NARROW) if both else (NARROW,):
                panel = Panel(theme, width)
                draw(panel, s)
                suffix = "-narrow" if both and width == NARROW else ""
                (OUT / f"{name}{suffix}-{theme}.svg").write_text(panel.svg(name), encoding="utf-8")
    if README.exists():
        text = README.read_text(encoding="utf-8")
        new = re.sub(r'(stats-light\.svg" width="100%" alt=")[^"]*', lambda m: m.group(1) + escape(alt(s)), text)
        if new != text:
            README.write_text(new, encoding="utf-8")
    print(alt(s))


if __name__ == "__main__":
    main()
