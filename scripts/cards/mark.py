"""The stair B, with the motion of the original logo: rows build up, then one cell leaves."""

import re
from .crt import *

# one outline, then the cell that leaves
B = "M2.86 0H30Q40 0 40 10Q40 20 30 20H20V40H40V30Q40 20 50 20Q60 20 60 30V50Q60 60 50 60H20V80H60V70Q60 60 70 60Q80 60 80 70V90Q80 100 70 100H2.86Q0 100 0 97.14V2.86Q0 0 2.86 0Z"
C = "M61.36 -18H70.64Q76 -18 76 -12.64V-3.36Q76 2 70.64 2H61.36Q56 2 56 -3.36V-12.64Q56 -18 61.36 -18Z"
# cells of the original drawing: column, row, width, height
G = [
    (0, 0, 1, 1),
    (1, 0, 1, 1),
    (0, 1, 1, 1),
    (2, 1, 1, 1),
    (0, 2, 1, 1),
    (1, 2, 1, 1),
    (2, 2, 1, 1),
    (0, 3, 1, 1),
    (3, 3, 1, 1),
    (0, 4, 1, 1),
    (1, 4, 1, 1),
    (2, 4, 1, 1),
    (3, 4, 1, 1),
]
CY = "#5ff0ff"
T, END, OFFT = 6.4, 5.9, 6.16
p = lambda t: f"{t/T*100:.2f}%"
k = 20 / 5.6
D = grad("g", [(0, "#fff", 1), (0.45, "#dccbff", 1), (1, "#8a52ff", 1)], 0, 0, 0, 100, ' gradientUnits="userSpaceOnUse"')
src = re.findall(r'<path d="([^"]+)"/>', open(ART / "b.svg").read())[:13]


def built(mv):
    css = ""
    o = ""
    over = ""
    A_ = lambda kf, e="": anim(kf, T, "linear", 0, e)
    if not mv:
        return f'<path d="{B}" fill="url(#g)"/><path d="{C}" fill="{CY}"/>', css, over
    cols = ["#ffffff", "#f0e6ff", "#d5c0ff", "#b189ff", "#9563ff"]
    cls = {}
    for r in range(1, 6):
        a = r * 0.1
        n, c = A_(
            f"0%,{p(a)}{{transform:scale(.2);opacity:0;animation-timing-function:cubic-bezier(.2,.9,.25,1.2)}}{p(a+.36)},{p(1.0)}{{transform:none;opacity:1}}{p(1.02)},100%{{opacity:0}}",
            "transform-box:fill-box;transform-origin:0 100%",
        )
        css += c
        cls[r] = n
    for (i, j, _, _), d in zip(G, src):
        o += f'<path class="{cls[5-j]}" d="{d}" fill="{cols[j]}" stroke="{cols[j]}" stroke-width=".3"/>'
    o = f'<g transform="scale({k:.5f}) translate(-1.4 -1.6)">{o}</g>'
    n, c = A_(
        f"0%,{p(.98)}{{opacity:0}}{p(1.0)},{p(END)}{{opacity:1}}{p(END+.06)}{{opacity:.3}}{p(END+.1)}{{opacity:.9}}{p(OFFT)},100%{{opacity:0}}"
    )
    css += c
    o += f'<path class="{n}" d="{B}" fill="url(#g)"/>'
    for q in range(4):
        s = 1.26 + q * 0.05
        f = 1 - (q + 0.4) / 4.4
        n, c = A_(f"0%,{p(s)}{{opacity:0}}{p(s+.03)}{{opacity:{.3+.12*q:.2f}}}{p(s+.5)},100%{{opacity:0}}", "opacity:0")
        css += c
        o += f'<path class="{n}" transform="translate({-4.6*k*f:.1f} {5*k*f:.1f})" d="{C}" fill="none" stroke="{CY}" stroke-width="1.2"/>'
    K = [
        (-4.6, 5, 1, 1, 0.22, "ease-out"),
        (-4.6, 5.5, 1.14, 0.8, 0.34, "cubic-bezier(.55,0,.2,1)"),
        (0.55, -0.75, 0.9, 1.12, 0.68, "cubic-bezier(.2,.8,.3,1)"),
        (-0.15, 0.2, 1.05, 0.95, 0.84, "ease-in-out"),
    ]
    b = f"translate({-7.4*k:.2f}px,{7.8*k:.2f}px) scale(0)"
    n, c = A_(
        f"0%{{transform:{b};opacity:1}}{p(.7)}{{transform:{b};animation-timing-function:cubic-bezier(.2,.9,.3,1.3)}}"
        + "".join(
            f"{p(.7+1.25*w)}{{transform:translate({x*k:.2f}px,{y*k:.2f}px) scale({a},{z});opacity:1;animation-timing-function:{e}}}"
            for x, y, a, z, w, e in K
        )
        + f"{p(1.95)},{p(END)}{{transform:none;opacity:1}}{p(OFFT)},100%{{transform:none;opacity:0}}",
        "transform-box:fill-box;transform-origin:50% 50%",
    )
    css += c
    o += f'<path class="{n}" d="{C}" fill="{CY}"/>'
    for i, (c0, y0, h, d) in enumerate((("#ff2d6f", 14, 16, 1), ("#35e8ff", 62, 14, -1))):
        n, c = anim(
            f"0%,{p(3.9)}{{opacity:0}}{p(3.92)}{{opacity:.85;transform:translateX({-4*d}px)}}{p(4.0)}{{opacity:.85;transform:translateX({5*d}px)}}{p(4.07)},100%{{opacity:0}}",
            T,
            "step-end",
            0,
            "opacity:0",
        )
        css += c
        over += f'<clipPath id="q{i}"><rect x="-20" y="{y0}" width="140" height="{h}"/></clipPath><g clip-path="url(#q{i})"><path class="{n}" d="{B}" fill="{c0}"/></g>'
    return o, css, over
