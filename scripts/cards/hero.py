"""Opening card: the B, the name, and the year of contributions as a mountain."""

from datetime import date
from . import mark
from .crt import *
from .crt import _k
from .relief import relief


def hero(nm, W, H, x0, x1, base, top, weeks, ring, clear, name, sub, lab, st=8.4, u=1.45, refl=0.26):
    nx = W * 2
    HT, zs, v, step = relief(weeks, x0, x1, W, nx)
    h = HT.max(0)
    K = base - top
    # the year slides left week after week: bars under the text stay below it, the sun and the label follow the summit
    x_t, y_t = clear
    z = h[: int(x_t / W * nx)].max()
    K = min(K, (base - y_t) / z) if z > 0 else K
    pk = int(v.argmax())
    px = x0 + (pk + 0.5) * step
    gap, rr = ring
    la, lb, fz = lab
    q = date.fromisoformat(weeks[pk][0])
    top_h = h[int(px / W * nx)]
    l1, l2, l3 = f"{int(v[pk]):,}", "CONTRIBUTIONS", f"WEEK OF {q.day} {q:%b}".upper()
    lw = max(wT(l2, fz * 0.78, 0.08), wT(l3, fz * 0.78, 0.08))
    left = px - gap - rr * 0.45 > 0
    cx = px - gap if left else px + gap
    beside = left and px + la + lw < W - 6 * u
    if cx - rr < x_t - 80 and base - top_h * K < y_t:
        K = min(K, (base - y_t) / top_h)  # the sun would touch the text
    if not beside:
        K = min(K, (base - fz * 3.3 - (y_t + fz * 1.6 if px - lw / 2 < x_t - 60 else 45)) / top_h)  # room for the label above the summit
    py = base - top_h * K
    cy = py + rr
    r = rr
    V, C = "#8f5bff", "#3fd0ff"
    U = ' gradientUnits="userSpaceOnUse"'
    d = (
        grad("m", [(0, "#ffffff", 1), (0.22, "#d9c4ff", 1), (0.6, "#9a5cff", 1), (1, "#4a4dff", 1)], 0, top, 0, base, U)
        + grad("rf", [(0, "#6a55ff", 0.75), (1, "#6a55ff", 0)], 0, base, 0, base + K * refl, U)
        + grad("t", [(0, "#ffffff", 1), (1, "#dccbff", 1)])
        + grad("sp", [(0, V, 0), (1, "#c9a8ff", 1)], 0, 0, 1, 0)
    )
    o = ""
    up = ""
    dn = ""
    x = x0
    while x < x1:
        q = h[min(nx - 1, int((x + st * 0.28) / W * nx))] * K
        q = max(q, 3)
        up += f"M{x:.1f} {base}v{-q:.1f}l{st*.56:.1f} {-min(3,q*.1):.1f}V{base}z"
        dn += f"M{x:.1f} {base+5}v{q*refl:.1f}h{st*.56:.1f}V{base+5}z"
        x += st
    rx = np.arange(nx) * W / nx
    pts = " ".join(
        f"{a:.0f},{max(0,base-b*K-15):.0f}"
        for a, b in list(zip(rx, np.maximum.reduce([np.roll(h, s) for s in range(-26, 27, 4)])))[
            slice(0, int(px / W * nx), 12) if left else slice(int(px / W * nx), None, 12)
        ]
    )
    d += f'<clipPath id="sky"><polygon points="{"0,0" if left else f"{W},0"} {pts}{"" if left else f" {W},{base}"}"/></clipPath>'
    o += (
        '<g clip-path="url(#sky)" fill="none">'
        + "".join(
            f'<circle cx="{cx}" cy="{cy}" r="{r-i*r*.165:.1f}" stroke="{c}" stroke-width="{r*.098:.1f}"/>'
            for i, c in enumerate(("#7a3cff", "#9d63ff", "#c08bff", "#9fb4ff", "#6fe0ff"))
        )
        + "</g>"
    )
    o += f'<path d="{up}" fill="url(#m)"/><path d="{dn}" fill="url(#rf)"/><rect x="0" y="{base+.6}" width="{W}" height="2.4" fill="#c7b8ff"/>'
    x, y, k = name
    _k[0] = 500
    b, css, ov_ = mark.built(True)
    q = lambda g: f'<g transform="translate({x} {y}) scale({k})">{g}</g>'  # x,y: top left of the B
    o += q(b)
    over = q(ov_)
    d += mark.D
    o += sub
    pm = None
    lx = -99
    fs = 11.5 * u
    for i, (dd, _) in enumerate(weeks):
        q = date.fromisoformat(dd)
        if q.month != pm:
            x = x0 + i * step
            if (pm is not None or q.day < 8) and x - lx > fs * 4.2 and x + fs * 3.4 < W - 8 * u:
                o += tag(f"{q:%b}".upper(), x, base + K * refl * 0.5 + fs * 1.6, fs, "#b7a6ff", "l", 0.12)
                lx = x
            pm = q.month
    if beside:
        lx, ly = px + la, py + lb
        o += f'<path d="M{px+5*u:.0f} {py-3*u:.0f}l{8*u:.0f} {-9*u:.0f}h{14*u:.0f}" fill="none" stroke="#fff" stroke-width="{1.4*u:.1f}"/>'
    else:
        lx, ly = max(24, min(px - lw / 2, W - lw - 16)), py - fz * 3.3  # no room beside the summit: above it
    o += (
        tag(l1, lx, ly, fz * 1.5, "#fff", "l", 0.02)
        + tag(l2, lx - 2, ly + fz * 1.45, fz * 0.78, "#c9b3ff", "l", 0.08)
        + tag(l3, lx - 5, ly + fz * 2.75, fz * 0.78, "#a996f5", "l", 0.08)
    )
    ov = grad("fl", [(0, "#fff", 0), (0.5, "#fff", 1), (1, "#fff", 0)], 0, 0, 1, 0)
    d += f'<radialGradient id="or"><stop stop-color="#fff3c4"/><stop offset=".25" stop-color="#ffa53c"/><stop offset="1" stop-color="#ff5a1f" stop-opacity="0"/></radialGradient>'
    n, c = anim(f"0%{{transform:translateX(-260px)}}80%,100%{{transform:translateX({W+260}px)}}", 6.5)
    css += c  # daylight crossing the year
    over += f'<clipPath id="mt"><path d="{up}"/></clipPath><g clip-path="url(#mt)"><rect class="{n} sw" x="-100" y="0" width="240" height="{base}" fill="url(#sh)" opacity=".85"/></g>'
    for i in range(5):  # the sun broadcasts
        n, c = anim(
            "0%,100%{opacity:0}12%{opacity:.75}45%{opacity:0}", 3.2, "linear", -(i) * 0.42 if 0 else (4 - i) * 0.32 - 3.2, "opacity:0"
        )
        css += c
        over += f'<g clip-path="url(#sky)"><circle class="{n}" cx="{cx}" cy="{cy}" r="{r-i*r*.165:.1f}" fill="none" stroke="#fff" stroke-width="{r*.098:.1f}"/></g>'
    over += f'<g class="p"><ellipse cx="{x1}" cy="{base+1.8}" rx="{26*u}" ry="{9*u}" fill="url(#or)"/><ellipse cx="{x1}" cy="{base+1.8}" rx="{60*u}" ry="{1.6*u}" fill="url(#or)"/></g>'
    svg(nm, W, H, o, d + ov, over, "#0b0716", u, css=css)


def build(wk):
    sub = (
        bar("BRYAN NICODÈME", 404, 150, 22, "#7a3cff", "#fff", 26)
        + tag("FOUNDER OF AMONTOS", 262, 208, 17.4, "#fff", "l")
        + tag("FREELANCE PRODUCT ENGINEER", 254, 244, 17.4, "#e6d9ff", "l")
        + tag("BRUSSELS / CEBU CITY", 246, 280, 16.4, "#a996f5", "l")
    )
    hero("hero", 1200, 650, 44, 1156, 528, 92, wk, (69, 134), (770, 322), (56, 98, 1.94), sub, (38, 1, 19), refl=0.2)
    sub = (
        bar("BRYAN NICODÈME", 178, 264, 22, "#7a3cff", "#fff", 24)
        + tag("FOUNDER OF AMONTOS", 42, 312, 18.4, "#fff", "l", 0.10)
        + tag("FREELANCE PRODUCT ENGINEER", 36, 342, 18.4, "#e6d9ff", "l", 0.10)
        + tag("BRUSSELS / CEBU CITY", 29, 372, 17, "#a996f5", "l")
    )
    hero("hero-n", 600, 860, 24, 576, 728, 440, wk[-30:], (69, 96), (480, 385), (42, 64, 1.5), sub, (36, 1, 18))
