"""Mini cards: one line high, same screen as the big ones. Text is outlined, so each file stays a few KB."""

import math
from .crt import F, TTFont, instancer, write
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

_f = instancer.instantiateVariableFont(TTFont(F / "display.woff2"), dict(wght=800, wdth=125, opsz=12))
_g = _f.getGlyphSet()
_c = _f.getBestCmap()
_u = _f["head"].unitsPerEm
SK = math.tan(math.radians(13))


def width(s, z, ls=0.09):
    return sum(_g[_c[ord(c)]].width for c in s) / _u * z + (len(s) - 1) * z * ls


def text(s, x, y, z, ls=0.09):
    p = SVGPathPen(_g, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
    k = z / _u
    for c in s:
        g = _g[_c[ord(c)]]
        g.draw(TransformPen(p, (k, 0, k * SK, -k, x, y)))
        x += g.width * k + z * ls
    return p.getCommands()


s_ = lambda d, w=1.7: f'<path d="{d}" fill="none" stroke="currentColor" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
ICON = dict(  # 16 x 16
    web=s_(
        "M8 1.5a6.5 6.5 0 1 0 0 13a6.5 6.5 0 1 0 0-13zM1.8 8h12.4M8 1.5c2.4 2 3 4.200 3 6.500s-.6 4.500-3 6.500c-2.400-2-3-4.200-3-6.500s.6-4.500 3-6.500z",
        1.4,
    ),
    log=s_("M2.500 3h11M2.500 8h11M2.500 13h6"),
    x='<path d="M1.500 1.800h4l3.100 4.200l3.600-4.200h1.900l-4.700 5.400l5.100 7h-4l-3.400-4.700l-4 4.700h-1.900l5.100-5.900zM4.200 3.200l7.200 9.600h1.300l-7.200-9.600z" fill="currentColor" fill-rule="evenodd"/>',
    mail=s_("M1.700 3.500h12.600v9.200h-12.600zM2 4l6 5l6-5", 1.5),
    merge=s_("M4 5.800v4.400M4 5.800c.4 2.600 3 3.700 6 3.700", 1.6)
    + '<g fill="none" stroke="currentColor" stroke-width="1.6"><circle cx="4" cy="3.800" r="2"/><circle cx="4" cy="12.200" r="2"/><circle cx="12" cy="9.500" r="2"/></g>',
    bug=s_(
        "M5 6.500h6v3.800a3 3 0 0 1-6 0zM6 6.200a2 2 0 0 1 4 0M8 7v6M5 8.500h-3M5 11l-2.600 1.800M5 6.800l-2.400-2M11 8.500h3M11 11l2.600 1.800M11 6.800l2.400-2",
        1.3,
    ),
    cell='<path d="M5.360 3h5.280q2.360 0 2.360 2.360v5.280q0 2.360-2.360 2.360h-5.280q-2.360 0-2.360-2.360v-5.280q0-2.360 2.360-2.360z" fill="currentColor"/>',
    check=s_("M3 8.500l3.400 3.400l6.800-7.600", 2.200),
)


def glow(d, c):
    return (
        "".join(
            f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" opacity="{o}"/>'
            for w, o in ((5, 0.07), (2.4, 0.13))
        )
        + f'<path d="{d}" fill="{c}"/>'
    )  # drawn halo: a blur would be recomputed on every frame


def draw(name, W, rows, z=11, h=36, m=6):
    """rows of (width, icon, colour, label, value). Widths add up to W, gutters are the cards' own margins."""
    o = ""
    H = len(rows) * (h + 2 * m) if len(rows) == 1 else len(rows) * (h + 8) + 4
    n = 0
    y = m
    clip = ""
    for r in rows:
        x = 0 if len(rows) == 1 else 0
        for w, ic, c, label, val in r:
            a, b = x + m if len(rows) == 1 else x + (m if x == 0 else 4), (
                x + w - m if len(rows) == 1 else x + w - (m if abs(x + w - W) < 1 else 4)
            )
            tw = width(label, z) + (width(val, z) + 12 if val else 0)
            iw = 16 * z / 11
            gap = 8
            total = iw + gap + tw
            t = a + (b - a - total) / 2
            cy = y + h / 2
            bl = cy + z * 0.36
            clip += f'<rect x="{a:.1f}" y="{y}" width="{b-a:.1f}" height="{h}" rx="7"/>'
            o += (
                f'<rect x="{a+.5:.1f}" y="{y+.5}" width="{b-a-1:.1f}" height="{h-1}" rx="6.5" fill="url(#bg)" stroke="{c}" stroke-opacity=".34"/><g><g color="{c}" class="i" style="animation-delay:{-n*.7:.1f}s" transform="translate({t:.1f} {cy-iw/2:.1f}) scale({z/11:.3f})">{ICON[ic]}</g>{glow(text(label,t+iw+gap,bl,z),"#fff")}'
                + (glow(text(val, t + iw + gap + width(label, z) + 12, bl, z), c) if val else "")
                + "</g>"
            )
            x += w
            n += 1
        y += h + 8
    write(
        name,
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><style>@keyframes i{{0%,78%,100%{{opacity:1}}84%{{opacity:.35}}90%{{opacity:.85}}}}.i{{animation:i 5s linear infinite}}@keyframes w{{0%,62%{{transform:translateX(-90px)}}100%{{transform:translateX({W+90}px)}}}}.w{{animation:w 7s linear infinite}}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}.w{{display:none}}}}</style><defs><linearGradient id="bg" x2="0" y2="1"><stop stop-color="#14111f"/><stop offset="1" stop-color="#050408"/></linearGradient><linearGradient id="g"><stop stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".2"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient><pattern id="l" width="3" height="3" patternUnits="userSpaceOnUse"><rect width="3" height="1" opacity=".2"/></pattern><clipPath id="k">{clip}</clipPath></defs>{o}<g clip-path="url(#k)"><rect width="{W}" height="{H}" fill="url(#l)"/><rect class="w" width="90" height="{H}" fill="url(#g)"/></g></svg>',
    )


V, GR, PK, BL, GO = "#a779ff", "#3ddc84", "#edeae4", "#4aa8ff", "#ffc24a"


def fill(W, row, z):  # share the row between its cards
    n = [width(l, z) + (width(v, z) + 12 if v else 0) + 16 * z / 11 + 8 for _, _, l, v in row]
    e = (W - sum(n)) / len(n)
    return [(round(a + e, 2), *c) for a, c in zip(n, row)]


def x_card(follow):
    links(follow, ("x",))


def links(follow=0, only=("web", "log", "mail")):
    links = [
        ("web", "web", V, "WEBSITE", ""),
        ("log", "log", V, "BUILD LOG", ""),
        ("x", "x", V, f"{follow:,} FOLLOWERS", ""),
        ("mail", "mail", V, "HELLO@BRYANN2K.DEV", ""),
    ]
    for (i, *c), w in zip(links, (160, 172, 212, 280)):
        if i in only:
            draw(f"m-{i}", w, [[(w, *c)]])
            d = list(c)
            d[2] = "FREELANCE" if i == "mail" else d[2]
            draw(f"m-{i}-n", 164, [[(164, *d)]], z=9.2, h=34)


def build():
    links()
    up = [
        ("oc", "merge", GR, "OPENCLEAN", "2 MERGED"),
        ("pc", "merge", PK, "PROMETHEE COMPANION", "1 MERGED"),
        ("dk", "bug", BL, "DOCKER SANDBOXES", "BUG FOUND"),
    ]
    for (i, *c), w in zip(up, (232, 306, 286)):
        draw(f"m-{i}", w, [[(w, *c)]], z=9.4, h=32)
        draw(f"m-{i}-n", 328, [[(328, *c)]], z=10, h=32)
    t = lambda *n: [("cell", V, x, "") for x in n]
    k = lambda *n: [("check", GO, x, "") for x in n]
    draw(
        "m-stack",
        824,
        [
            fill(824, t("TYPESCRIPT", "GO", "PYTHON", "REACT", "ASTRO", "POSTGRESQL"), 10),
            fill(824, t("KUBERNETES", "TERRAFORM", "AWS") + k("CKA", "LFCS", "TERRAFORM ASSOCIATE"), 10),
        ],
        z=10,
        h=32,
    )
    draw(
        "m-stack-n",
        328,
        [
            fill(328, r, 8.6)
            for r in (
                t("TYPESCRIPT", "GO", "PYTHON"),
                t("REACT", "ASTRO", "POSTGRESQL"),
                t("KUBERNETES", "TERRAFORM", "AWS"),
                k("CKA", "LFCS", "TERRAFORM ASSOC."),
            )
        ],
        z=8.6,
        h=30,
    )
