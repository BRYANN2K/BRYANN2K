"""GitHub and Promethee cards."""

import re
from . import promethee as arcade_card
from .crt import *

gp = re.search(r' d="([^"]+)"', open(HERE.parent / "logos/github.svg").read()).group(1)


def build(g, f):
    def num(x, y, v, l, c, z=40, i=0):
        return (
            f'<g class="fl" style="animation-delay:{i*.45-8:.2f}s">'
            + word(v, x, y, z, "#fff", "l")
            + "</g>"
            + tag(l, x - 3, y + 24, 11.4, c, "l", 0.12)
        )

    G = "#3dffa2"
    N = [
        (f"{g['commits']['all']:,}", "COMMITS"),
        (f"{g['prs']['all']:,}", "PULL REQUESTS"),
        (f"{g['merged']['all']:,}", "MERGED"),
        (f"{g['stars']:,}", "STARS"),
    ]
    hd = lambda c, ic, t: ic + tag(t, 68, 47, 15, "#fff", "l", 0.12)
    gi = f'<path transform="translate(29 28) scale(1.12)" fill="{G}" d="{gp}"/>'
    ln = (
        lambda x, W, c: f'<rect x="{x}" y="36" width="{W-x+10}" height="4" fill="{c}"/><rect x="{x-3}" y="44" width="{W-x+10}" height="2" fill="{c}" opacity=".7"/>'
    )

    def wire(x, x1, y):  # packets on the header line
        o = c = ""
        for i in range(3):
            a, b = stream(x, x1, y, 4, 2.4, i * 0.8, 70)
            o += a
            c += b
        a, b = stream(x - 3, x1, y + 8, 2, 3.3, 0.5, 50)
        return o + a, c + b

    bt, bc = anim(
        "0%,100%{transform:scale(1)}8%{transform:scale(1.14)}16%{transform:scale(1)}",
        2.4,
        "ease-out",
        0,
        "transform-box:fill-box;transform-origin:center",
    )
    gi = f'<g class="{bt}">{gi}</g>'
    wg, wc = wire(176, 834, 36)
    wn, wnc = wire(176, 422, 36)
    svg(
        "gh",
        824,
        170,
        hd(G, gi, "GITHUB") + ln(176, 824, G) + "".join(num(32 + i * 204, 112, a, b, G, i=i) for i, (a, b) in enumerate(N)),
        "",
        wg,
        tint="#02140b",
        css=bc + wc,
    )
    svg(
        "gh-n",
        412,
        250,
        hd(G, gi, "GITHUB")
        + ln(176, 412, G)
        + "".join(num(32 + i % 2 * 194, 110 + i // 2 * 82, a, b, G, i=i) for i, (a, b) in enumerate(N)),
        "",
        wn,
        tint="#02140b",
        css=bc + wnc,
    )
    arcade_card.build(f, wire)
