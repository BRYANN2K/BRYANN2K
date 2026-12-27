"""Promethee card: their arcade over the night Earth, on the tube. The stone comes from arcade.py."""

from PIL import Image
from shapely.geometry import LineString, Polygon, box
from shapely.ops import linemerge, unary_union
from .crt import *


def field(per, R0, R1, seed):  # coast lines: contour of a noise that repeats every `per` degrees, in polar coordinates
    g = np.random.default_rng(seed)
    nt, nr = 210, 60
    t = np.linspace(0, 1, nt + 1)
    r = np.linspace(0, 1, nr + 1)
    v = np.zeros((nr + 1, nt + 1))
    wd = math.radians(per) * R0 / 300  # width of a period against the depth, so that the land keeps its proportions
    for k in range(0, int(13 * wd) + 1):
        for m in range(0, 12):
            q = math.hypot(k / wd, m)
            if 1.2 < q < 12:
                v += g.normal() / q**1.15 * np.sin(2 * np.pi * (k * t[None] + m * 0.5 * r[:, None] + g.random()))
    v -= np.median(v)
    seg = []
    P = lambda i, j, i2, j2: (lambda f: (t[j] + (t[j2] - t[j]) * f, r[i] + (r[i2] - r[i]) * f))(v[i, j] / (v[i, j] - v[i2, j2]))
    for i in range(nr):
        for j in range(nt):
            q = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]
            c = [P(*q[a], *q[(a + 1) % 4]) for a in range(4) if (v[q[a]] > 0) != (v[q[(a + 1) % 4]] > 0)]
            for a in range(0, len(c) - 1, 2):
                seg.append(LineString([tuple(np.round(c[a], 6)), tuple(np.round(c[a + 1], 6))]))
    m = linemerge([s for s in seg if s.length > 1e-6])
    L = [np.array(l.coords) for l in getattr(m, "geoms", [m])]
    land = lambda a, b: v[int(b * nr), int(a * nt)] > 0
    return L, land


def openings(im, k, W, yf):  # what the arcade leaves open, read from its own alpha
    a = np.asarray(im)[..., 3] > 127
    out = []
    row = int((yf - 40) * k)
    e = np.flatnonzero(np.diff(np.r_[0, (~a[row]).astype(int), 0]))
    spans = [(e[i], e[i + 1]) for i in range(0, len(e), 2)]
    for x0, x1 in spans:
        c = (x0 + x1) // 2
        L = []
        Rr = []
        for y in range(0, a.shape[0], 2):
            if not a[y, c]:
                l = c - np.argmax(a[y, c::-1])
                q = c + np.argmax(a[y, c:])
                L.append((l / k, y / k))
                Rr.append((q / k, y / k))
        out.append(L + Rr[::-1])
    return out


def card(name, S, f, wire):
    """The same arcade on the tube of the other cards. Everything that moves sits above the filter, so the filter is computed once."""
    W, H, cx = S["W"], S["H"], S["cx"]
    w = "#ffffff"
    g1 = "#c9c7c2"
    g2 = "#8f8d89"
    R = S["R"]
    top = S["top"]
    cy = top + R
    X = W / 2
    im = Image.open(ART / f'{S["im"]}.webp').convert("RGBA")
    a = np.array(im)
    k = im.width // W
    P = [Polygon(o).buffer(0).simplify(0.25) for o in openings(im, k, W, S["yf"])]
    S["at"] = [
        ((lambda b: (b[0] + b[2]) / 2)(P[i].intersection(box(0, y - 4, W, y + 4)).bounds), y) for i, y in S["at"]
    ]  # centred between the columns as seen
    pth = lambda q: "".join(
        "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in o.coords) + "z" for g in getattr(q, "geoms", [q]) for o in [g.exterior, *g.interiors]
    )
    num = unary_union([box(x - 52, y - 30, x + 52, y + 27).buffer(6) for x, y in S["at"]])
    op = unary_union(P)
    sky = op.difference(num)
    arc = lambda r: f"M{X-r*math.sin(.32):.1f} {cy-r*math.cos(.32):.1f}A{r} {r} 0 0 1 {X+r*math.sin(.32):.1f} {cy-r*math.cos(.32):.1f}"
    band = "".join(
        f'<path d="{arc(R-o)}" fill="none" stroke="{w}" stroke-width="{h}" opacity="{q}"/>'
        for o, h, q in (
            (0, 5, 1),
            (8, 3.6, 0.8),
            (15.5, 2.8, 0.6),
            (22.5, 2.1, 0.44),
            (29.5, 1.5, 0.32),
            (37, 1.1, 0.24),
            (46, 0.9, 0.2),
            (58, 0.8, 0.17),
            (74, 0.8, 0.15),
            (95, 0.8, 0.13),
            (122, 0.8, 0.11),
            (156, 0.8, 0.1),
        )
    )
    rim = lambda c, r: f'M{c-r:.1f} {S["ys"]-3}A{r} {r} 0 0 1 {c+r:.1f} {S["ys"]-3}'
    b = f'<g clip-path="url(#op)">{band}</g><image width="{W}" height="{H}" href="data:image/webp;base64,{base64.b64encode((ART/f"{S['im']}.webp").read_bytes()).decode()}"/>'
    b += "".join(
        f'<path d="{rim(c,S["r"]+14.6)}" fill="none" stroke="{w}" stroke-width="1.7"/><path d="{rim(c,S["r"]+6)}" fill="none" stroke="{w}" stroke-width=".7" opacity=".55"/>'
        for c in cx
    )
    b += "".join(f'<ellipse cx="{x}" cy="{y-7}" rx="70" ry="34" fill="url(#dk)"/>' for x, y in S["at"])
    st = [
        (f"{f['hours']:,}H", "DEEP FOCUS"),
        (f"{f['streak']}", "DAY STREAK"),
        (f"{f['sessions']:,}", "SESSIONS"),
        (f"{f['congrats']:,}", "CONGRATS"),
    ]
    b += "".join(
        f'<g class="fl" style="animation-delay:{i*.45-8:.2f}s">'
        + word(v, x, y, S["z"])
        + "</g>"
        + tag(l, x - 1, y + 21, 10.6, g1, "m", 0.1)
        for i, ((x, y), (v, l)) in enumerate(zip(S["at"], st))
    )
    q = io.BytesIO()
    z = np.asarray(Image.open(HERE.parent / "logos/promethee.png").convert("RGBA")).astype(float)
    y = np.full(z.shape, 255, "uint8")
    y[..., 3] = z[..., :3].mean(-1) * z[..., 3] / 255
    Image.fromarray(y).crop((26, 28, 106, 108)).save(q, "PNG")
    bt, css = anim(
        "0%,100%{transform:scale(1)}8%{transform:scale(1.14)}16%{transform:scale(1)}",
        2.4,
        "ease-out",
        0,
        "transform-box:fill-box;transform-origin:center",
    )
    b += (
        f'<g class="{bt}"><image x="27" y="27" width="30" height="30" href="data:image/png;base64,{base64.b64encode(q.getvalue()).decode()}"/></g>'
        + tag("PROMETHEE", 68, 47, 15, w, "l", 0.12)
    )
    fy = S["foot"][0][1]
    b += f'<rect y="{fy-34}" width="{W}" height="{H-fy+34}" fill="url(#ft)"/>'
    x0, x1 = S["wire"]
    b += f'<rect x="{x0}" y="36" width="{x1-x0}" height="4" fill="{w}"/><rect x="{x0-3}" y="44" width="{x1-x0}" height="2" fill="{w}" opacity=".6"/>'
    of = "-20% WITH CODE BRYANN2K"
    bx, by, pad = S["bar"]
    b += bar(of, bx, by, 12.4, w, "#050505", pad)
    for t, x, y, an in (
        (f"{f['league'].upper()} LEAGUE #{f['rank']}/{f['of']}", *S["foot"][0]),
        (f"{f['followers']:,} FOLLOWERS", *S["foot"][1]),
    ):
        b += tag(t, x - (wT(t, 12, 0.12) if an == "r" else 0), y, 12, w, "l", 0.12)
    # ---- above the filter
    ov, c = wire(x0, x1, 36)
    css += c
    gi, c = glint(of, bx, by, 12.4, pad, 5, 1)
    ov += gi
    css += c
    L, land = field(S["per"], R, 1, 11)
    g = np.random.default_rng(12)
    pt = lambda a, b: (lambda th, q: (X + q * math.sin(th), cy - q * math.cos(th)))(
        math.radians((a - 0.5) * S["per"]), R - 9 - b**1.25 * 150
    )
    dots = [[], [], []]
    hubs = [(a, b) for a, b in g.random((60, 2)) if land(a, b)][:7]
    while sum(map(len, dots)) < S["n"]:
        if g.random() < 0.6:
            h = hubs[g.integers(len(hubs))]
            a, b_ = (h[0] + g.normal() * 0.022) % 1, h[1] + g.normal() * 0.06
        else:
            a, b_ = g.random(2)
        if 0 < b_ < 1 and land(a, b_):
            x, y = pt(a, b_)
            dots[g.integers(3)].append(f"M{x-.9:.1f} {y:.1f}h1.8")
    mer = "".join(
        "M{:.1f} {:.1f}L{:.1f} {:.1f}".format(*(v for q in (R - 3, R - 165) for v in (X + q * math.sin(t), cy - q * math.cos(t))))
        for t in (math.radians((i + 0.5) / S["mer"] * S["per"] - S["per"] / 2) for i in range(S["mer"]))
    )
    e = (
        f'<g id="e"><path d="{mer}" stroke="{w}" stroke-width=".8" opacity=".2"/>'
        + "".join(
            f'<path class="d{i}" d="{"".join(q)}" stroke="{w}" stroke-width="{h}"/>' for i, (q, h) in enumerate(zip(dots, (1.4, 1.8, 2.4)))
        )
        + "</g>"
    )
    n = math.ceil(math.degrees(math.asin((W / 2 + 60) / R)) / S["per"] + 0.5)
    ov += (
        f'<g clip-path="url(#sk)"><g class="spin">'
        + "".join(f'<use href="#e" transform="rotate({i*S["per"]} {X} {cy})"/>' for i in range(-n, n + 1))
        + "</g></g>"
    )
    ov += f'<g clip-path="url(#op)"><g class="run"><ellipse cx="{X}" cy="{top}" rx="90" ry="17" fill="url(#gl)"/><rect x="{X-52}" y="{top-3}" width="104" height="6" rx="3" fill="{w}"/></g></g>'
    for i, c_ in enumerate(cx):  # current running over each arch in turn
        a, c = anim(
            f"0%{{stroke-dashoffset:16;opacity:1}}22%{{stroke-dashoffset:-102;opacity:1}}22.1%,100%{{stroke-dashoffset:-102;opacity:0}}",
            6,
            "linear",
            i * 0.9 - 6,
            "opacity:0",
        )
        css += c
        ov += f'<path class="{a}" d="{rim(c_,S["r"]+14.6)}" pathLength="100" stroke-dasharray="15 200" fill="none" stroke="{w}" stroke-width="3.4"/>'
    y0 = S["ys"] - S["r"] * 0.55
    al = "".join(rim(c_, S["r"] + 14.6) for c_ in cx)
    ov += f'<clipPath id="gs"><rect y="{y0:.0f}" width="{W}" height="15"/></clipPath><g clip-path="url(#gs)"><path class="gl" d="{al}" fill="none" stroke="{w}" stroke-width="7"/></g>'
    css += f'@keyframes s{{to{{transform:rotate({S["per"]}deg)}}}}@keyframes rn{{0%{{transform:rotate(-{S["arc"]}deg)}}60%,100%{{transform:rotate({S["arc"]}deg)}}}}@keyframes k{{50%{{opacity:.25}}}}.spin,.run{{transform-origin:{X}px {cy}px}}.spin{{animation:s {S["per"]*2.2:.0f}s linear infinite}}.run{{animation:rn 6s cubic-bezier(.45,0,.55,1) infinite}}.d0{{animation:k 1.7s step-end infinite}}.d1{{animation:k 2.9s -1s step-end infinite}}.d2{{animation:k 4.3s -2s step-end infinite}}@media(prefers-reduced-motion:reduce){{.run{{display:none}}}}'
    df = f'<radialGradient id="gl"><stop stop-color="#fff" stop-opacity=".6"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient><linearGradient id="ft" x2="0" y2="1"><stop stop-color="#030303" stop-opacity="0"/><stop offset=".4" stop-color="#030303" stop-opacity=".78"/><stop offset="1" stop-color="#030303" stop-opacity=".9"/></linearGradient><radialGradient id="dk"><stop stop-color="#030303" stop-opacity=".95"/><stop offset=".6" stop-color="#030303" stop-opacity=".8"/><stop offset="1" stop-color="#030303" stop-opacity="0"/></radialGradient><clipPath id="op"><path d="{pth(op)}"/></clipPath><clipPath id="sk"><path clip-rule="evenodd" d="{pth(sky)}"/></clipPath>'
    svg(name, W, H, b, df + e, ov, tint="#0c0c0d", css=css)


def build(f, wire):
    card(
        "prom",
        dict(
            im="arcade-wide",
            W=824,
            H=326,
            cx=[127, 317, 507, 697],
            r=75,
            ys=152,
            yf=258,
            R=2300,
            top=130,
            per=15,
            mer=24,
            n=200,
            arc=13,
            z=32,
            at=[(0, 212), (1, 212), (2, 212), (3, 212)],
            wire=(222, 480),
            bar=(640, 47, 18),
            foot=[(30, 303, "l"), (794, 303, "r")],
        ),
        f,
        wire,
    )
    card(
        "prom-n",
        dict(
            im="arcade-narrow",
            W=412,
            H=450,
            cx=[110, 302],
            r=76,
            ys=172,
            yf=366,
            R=1100,
            top=160,
            per=18,
            mer=12,
            n=130,
            arc=14,
            z=32,
            at=[(0, 238), (1, 238), (0, 308), (1, 308)],
            wire=(222, 428),
            bar=(206, 424, 60),
            foot=[(30, 394, "l"), (382, 394, "r")],
        ),
        f,
        wire,
    )
