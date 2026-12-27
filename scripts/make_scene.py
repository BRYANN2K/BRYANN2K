#!/usr/bin/env python3
"""Render the opening scene, a mountain above water, as animated ASCII in SVG.

Run by hand when the scene or its text changes:
    pip install numpy pillow fonttools brotli && python3 scripts/make_scene.py
Writes assets/scene.svg and assets/scene-narrow.svg.
"""
import base64
import io
import sys
from html import escape
from pathlib import Path

import numpy as np
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "scripts/fonts"
RAMP = " .'`,:;~-=+*coxXO0#%&@"
INK = ["#1d1436", "#3a2878", "#6243d2", "#9676f5", "#cdbcff", "#ffffff"]
NAME = ("Bryan", "Nicodème")
LINES = (("Founder of amontOS. Product engineer.", "#d8cffa"), ("Brussels / Cebu City", "#9489bd"))
S = 3  # samples per character, in each direction


def noise(x, y, seed):
    r = np.random.default_rng(seed).random((256, 256))
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - xi, y - yi
    fx, fy = (f ** 3 * (f * (f * 6 - 15) + 10) for f in (fx, fy))
    at = lambda a, b: r[b % 256, a % 256]
    return (at(xi, yi) * (1 - fx) + at(xi + 1, yi) * fx) * (1 - fy) + (at(xi, yi + 1) * (1 - fx) + at(xi + 1, yi + 1) * fx) * fy


def fbm(x, y, octaves, seed, ridged=False):
    total, amp = 0, .5
    for i in range(octaves):
        n = noise(x, y, seed + i)
        total = total + amp * ((1 - abs(2 * n - 1)) ** 2 if ridged else n)
        amp *= .5
        x, y = x * 2.03 + 17.1, y * 2.03 + 9.2
    return total


def terrain(x, z, peaks):
    wx = x + (fbm(x * .7, z * .7, 4, 200) - .5) * .9
    wz = z + (fbm(x * .7, z * .7, 4, 230) - .5) * .9
    env = np.zeros_like(x)
    for px, pz, sx, sz, h in peaks:
        env = np.maximum(env, h * np.clip(1 - np.sqrt(((wx - px) / sx) ** 2 + ((wz - pz) / sz) ** 2), 0, 1) ** 1.05)
    return env * (.70 + .52 * fbm(x * .8 + 3.3, z * .8 + 1.4, 5, 11, True)) - .05


def scene(width, height, cw, ch, horizon, moon, span, shift, rise, peaks, quiet):
    cols, rows = int(width / cw), int(height / ch) + 1
    w, h = cols * S, rows * S
    unit = h / 280  # the scene was tuned on a canvas 280 samples high
    yy, xx = np.mgrid[0:h, 0:w]
    hor = int(h * horizon)
    sun = np.array([-.80, .46, -.38])
    sun /= np.linalg.norm(sun)

    img, land = np.zeros((h, w)), np.zeros((h, w), bool)
    for z in np.linspace(1.6, 12, 520)[::-1]:
        x = (np.linspace(0, 1, w) - .5) * z * span + shift * z / 8
        zz, e = np.full_like(x, z), .03
        y = terrain(x, zz, peaks)
        n = np.stack([-(terrain(x + e, zz, peaks) - terrain(x - e, zz, peaks)) / (2 * e), np.ones_like(x),
                      (terrain(x, zz + e, peaks) - terrain(x, zz - e, peaks)) / (2 * e)])
        n /= np.linalg.norm(n, axis=0)
        n[2] *= -1
        lit = np.clip((n * sun[:, None]).sum(0), 0, 1)
        tone = (.10 + 1.12 * lit ** 1.25) * (.50 + .52 * np.clip(y / 1.6, 0, 1)) * np.exp(-max(0, z - 7) * .13)
        hit = (yy >= (hor - y * h * rise / z)[None, :]) & (yy <= hor) & (y[None, :] > 0)
        img, land = np.where(hit, tone[None, :], img), land | hit

    mx, my, mr = w * moon[0], h * moon[1], h * moon[2]
    d = np.hypot((xx - mx) * cw / ch, yy - my)
    disc = d < mr
    sky = .36 * np.exp(-(d - mr).clip(0) / (h * .20))
    sky = np.where(disc, np.clip(.80 + .6 * (fbm(xx / 38 / unit, yy / 38 / unit, 4, 50) - .42), 0, 1), sky)
    cloud = fbm(xx / 260 / unit + 4 + fbm(xx / 160 / unit, yy / 40 / unit, 3, 61), yy / 34 / unit, 5, 70)
    sky = sky + np.clip(cloud - .5, 0, 1) * .8 * ~disc * np.clip(yy / hor * 1.3, 0, 1)
    img = np.where(land, img, np.where(yy < hor, sky, 0))
    mist = np.exp(-((yy - hor) / (h * .05)) ** 2) * (.10 + .30 * fbm(xx / 120 / unit, yy / 14 / unit, 4, 77))
    img = np.where(yy <= hor, img * (1 - mist) + mist * .8, img)

    # Water: the mirrored scene, pulled apart by ripples that widen toward the viewer.
    dy = yy - hor
    near = np.clip(dy / (h - hor), 0, 1)
    sy = np.clip(hor - dy * horizon / (1 - horizon) * .92, 0, hor - 1).astype(int)
    sx = np.clip(xx + (fbm(xx / 30 / unit, yy / 2.6, 3, 120) - .5) * (20 + 80 * near) * unit, 0, w - 1).astype(int)
    img = np.where(yy > hor, img[sy, sx] * (.9 - .35 * near) * np.where(fbm(xx / 46 / unit, yy / 2.2, 3, 140) > .43, 1, .35) + .03, img)

    lum = np.clip(img.reshape(rows, S, cols, S).mean((1, 3)), 0, 1) ** .82
    y, x = np.mgrid[0:rows, 0:cols]
    lum *= quiet(x / cols, y / rows)
    rng = np.random.default_rng(4)
    stars = (rng.random((rows, cols)) > .993) & (y < rows * horizon * .7) & (lum < .10) & (quiet(x / cols, y / rows) > .5)
    lum = np.clip(lum + rng.normal(0, .016, lum.shape) * (lum > .02), 0, 1)

    out = []
    for r in range(rows):
        runs, last = [["", ""]], ""
        for v in lum[r]:
            glyph = RAMP[min(len(RAMP) - 1, int(v * len(RAMP)))]
            if glyph != " ":
                ink = mix(INK, int(v * 14) / 14 * 1.1)
                if ink != last:
                    runs.append([ink, ""])
                    last = ink
            runs[-1][1] += glyph
        while runs and not runs[-1][1].strip():
            runs.pop()
        if runs:
            line = "".join(f'<tspan fill="{k}">{escape(s)}</tspan>' if k else s for k, s in runs)
            wave = f' class="w{r % 4}"' if r > rows * horizon + 1 else ""
            out.append(f'<text y="{r * ch + ch * .8:.1f}"{wave}>{line}</text>')
    body = f'<g font-size="{cw / .6:.2f}">{"".join(out)}</g>'
    for i, (r, c) in enumerate(np.argwhere(stars)):
        body += f'<text class="s{i % 3}" x="{c * cw:g}" y="{r * ch + ch * .8:.1f}" font-size="{cw * 2:g}" fill="#cdbcff">{"+" if i % 4 == 0 else "."}</text>'
    return body


def mix(stops, t):
    t = min(.9999, max(0, t)) * (len(stops) - 1)
    a, b = ([int(s[j:j + 2], 16) for j in (1, 3, 5)] for s in stops[int(t):int(t) + 2])
    return "#" + "".join(f"{round(p + (q - p) * (t % 1)):02x}" for p, q in zip(a, b))


def embed(font, text):
    options = subset.Options()
    options.flavor = "woff2"
    options.layout_features = ["kern"]
    sub = subset.Subsetter(options)
    sub.populate(text=text)
    sub.subset(font)
    font.flavor = "woff2"
    buf = io.BytesIO()
    font.save(buf)
    return buf.getvalue()


def display():
    font = TTFont(FONTS / "display.woff2")
    want = {"wght": 800, "wdth": 125, "opsz": 36, "slnt": 0}
    return instancer.instantiateVariableFont(font, {
        a.axisTag: max(a.minValue, min(a.maxValue, want.get(a.axisTag, a.defaultValue))) for a in font["fvar"].axes})


def svg(width, height, body, text):
    face = lambda n, data: f"@font-face{{font-family:{n};src:url(data:font/woff2;base64,{base64.b64encode(data).decode()}) format('woff2')}}"
    words = "".join(s for s, _ in LINES)
    css = (face("D", embed(display(), "".join(NAME))) + face("M", embed(TTFont(FONTS / "mono-regular.woff2"), RAMP + words))
           + "text{font-family:M,ui-monospace,Menlo,monospace;white-space:pre}.d{font-family:D,Arial Black,sans-serif;fill:#fff}"
           + "@keyframes w{50%{transform:translateX(6px)}}@keyframes s{50%{opacity:.15}}"
           + "".join(f".w{i}{{animation:w {3.2 + i * .7:.1f}s ease-in-out -{i * .9:.1f}s infinite}}" for i in range(4))
           + "".join(f".s{i}{{animation:s {2.6 + i * 1.1:.1f}s ease-in-out -{i}s infinite}}" for i in range(3))
           + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">'
            f'<title>Bryan Nicodème</title><style>{css}</style><clipPath id="r"><rect width="{width}" height="{height}" rx="{width / 70:.0f}"/></clipPath>'
            f'<g clip-path="url(#r)"><rect width="{width}" height="{height}" fill="#0a0714"/>{body}{text}</g></svg>\n')


def words(x, y, size, small, lines):
    out = "".join(f'<text class="d" x="{x}" y="{y + i * size * .92:g}" font-size="{size}" letter-spacing="-2">{s}</text>' for i, s in enumerate(NAME))
    y += size * .92 + small * 2.5
    for i, (s, ink) in enumerate(lines):
        out += f'<text x="{x + 4}" y="{y + i * small * 1.5:g}" font-size="{small}" fill="{ink}">{s}</text>'
    return out


PEAKS = [(1.75, 7.6, 2.5, 1.7, 2.5), (4.3, 8.8, 2.1, 1.6, 1.7), (-.9, 9.2, 2.1, 1.6, 1.3), (-4.2, 10.4, 2.6, 1.7, 1.0), (6.7, 9.5, 2.3, 1.6, 1.25)]


def wide():
    quiet = lambda x, y: 1 - .95 * np.exp(-((np.clip(x - .27, 0, None) / .17) ** 2 + ((y - .30) / .33) ** 4))
    body = scene(1200, 600, 4, 6.4, .76, (.80, .32, .175), 1.62, 0, 1.62, PEAKS, quiet)
    (ROOT / "assets/scene.svg").write_text(svg(1200, 600, body, words(64, 146, 96, 21, LINES)), encoding="utf-8")


def narrow():
    quiet = lambda x, y: 1 - .95 * np.exp(-(np.clip(y - .22, 0, None) / .07) ** 2)
    lines = (("Founder of amontOS.", LINES[0][1]), ("Product engineer.", LINES[0][1]), LINES[1])
    body = scene(600, 780, 4, 6.4, .80, (.745, .535, .115), .92, 1.62, 1.0, PEAKS, quiet)
    (ROOT / "assets/scene-narrow.svg").write_text(svg(600, 780, body, words(32, 100, 86, 25, lines)), encoding="utf-8")


if __name__ == "__main__":
    {"wide": wide, "narrow": narrow}[sys.argv[1]]() if len(sys.argv) > 1 else (wide(), narrow())
