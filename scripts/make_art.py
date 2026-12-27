#!/usr/bin/env python3
"""Turn the portrait, the project mascots and the display lettering into ASCII.

Run by hand when a source changes: pip install pillow numpy fonttools brotli
Writes scripts/art/art.json, which build_profile.py reads with no dependency.
Every piece is a list of rows of [chars, tones]; a tone is one letter that
build_profile.py maps to a colour in each theme, and a space is empty.
"""
import io
import json
from pathlib import Path

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
SRC = HERE / "art/src"
RAMP = " .,:;-~=+*xoXO#%8&@"
SOLID = "@#%&8@$#"
NOISE = np.random.default_rng(7).random((200, 400))
# Cell height / width, shared with build_profile.py: tight rows make solid
# shapes, looser rows keep the greys of the portrait readable.
SHAPE, PHOTO = 1.4, 1.8


def cell(x, y):
    return SOLID[(x * 7 + y * 13 + (x * y) % 5) % len(SOLID)]


def lettering(text, rows, wght=850, wdth=125):
    """Set text in the display font and sample it on the character grid."""
    font = TTFont(HERE / "fonts/display.woff2")
    font.flavor = None
    buf = io.BytesIO()
    font.save(buf)
    buf.seek(0)
    face = ImageFont.truetype(buf, 400)
    names = [a["name"].decode() if isinstance(a["name"], bytes) else a["name"] for a in face.get_variation_axes()]
    want = {"Weight": wght, "Width": wdth, "Optical Size": 36}
    face.set_variation_by_axes([want.get(n, a["default"]) for n, a in zip(names, face.get_variation_axes())])
    l, t, r, b = face.getbbox(text)
    img = Image.new("L", (r - l, b - t))
    ImageDraw.Draw(img).text((-l, -t), text, font=face, fill=255)
    cols = max(1, round(rows * SHAPE * img.width / img.height))
    a = np.asarray(img.resize((cols, rows), Image.BOX), float) / 255
    out = []
    for y in range(rows):
        chars = "".join(" " if v < .12 else cell(x, y) if v > .8 else RAMP[int(v * 13) + 1] for x, v in enumerate(a[y]))
        out.append([chars, "".join(" " if c == " " else "a" for c in chars)])
    return out


def portrait(cols, dark):
    photo = Image.open(SRC / "portrait.jpg").convert("L")
    mask = Image.open(SRC / "portrait-mask.png").convert("L")
    box = (62, 4, 460, 420)
    photo, mask = photo.crop(box), mask.crop(box)
    rows = round(cols * photo.height / photo.width / PHOTO)
    m = np.asarray(mask.resize((cols, rows), Image.BOX), float) / 255
    px = np.asarray(photo, float)
    inside = np.asarray(mask) > 200
    lo, hi = np.percentile(px[inside], [2, 99])
    v = Image.fromarray((np.clip((px - lo) / (hi - lo), 0, 1) ** .62 * 255).astype("uint8"))
    v = v.filter(ImageFilter.UnsharpMask(6, 120, 0))
    v = np.asarray(v.resize((cols, rows), Image.LANCZOS), float) / 255
    out = []
    for y in range(rows):
        fade = min(1, (rows - 1 - y) / (rows * .2))
        line, tones = "", ""
        for x in range(cols):
            if m[y, x] < .5:
                line, tones = line + " ", tones + " "
                continue
            ink = (.07 + .93 * v[y, x]) if dark else (1 - .93 * v[y, x])
            noise = float(NOISE[y, x])
            ch = " " if noise > fade + .02 else RAMP[max(1, min(len(RAMP) - 1, round(ink * (len(RAMP) - 1))))]
            line += ch
            tones += " " if ch == " " else "12345"[min(4, int(ink * 5))]
        out.append([line, tones])
    return out


def mascot(img, cols, palette, box=None, threshold=70):
    """Sample a flat-colour logo; every cell takes the nearest palette tone."""
    img = img.convert("RGBA")
    if box:
        img = img.crop(box)
    rows = round(cols * img.height / img.width / SHAPE)
    a = np.asarray(img, float)
    out = []
    for y in range(rows):
        line, tones = "", ""
        for x in range(cols):
            y0, y1 = int(y * a.shape[0] / rows), int((y + 1) * a.shape[0] / rows)
            x0, x1 = int(x * a.shape[1] / cols), int((x + 1) * a.shape[1] / cols)
            patch = a[y0:y1, x0:x1].reshape(-1, 4)
            keys, counts = [], {}
            for p in patch[:: max(1, len(patch) // 60)]:
                k = " "
                if p[3] > 127:
                    d = {t: sum((p[i] - c[i]) ** 2 for i in range(3)) for t, c in palette.items()}
                    k = min(d, key=d.get)
                counts[k] = counts.get(k, 0) + 1
            k = max(counts, key=counts.get)
            if k in " 0":
                line, tones = line + " ", tones + " "
            else:
                line, tones = line + cell(x, y), tones + k
        out.append([line, tones])
    return out


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def main():
    art = {
        "name": lettering("BRYAN NICODÈME", 15),
        "first": lettering("BRYAN", 11),
        "last": lettering("NICODÈME", 13),
        "stip": lettering("stip.", 17),
        "cartouche": lettering("Cartouche", 13),
        "amontos": lettering("amontOS", 14),
        "burner": lettering("sbx-burner", 11),
        "diazo": lettering("Diazo", 11),
        "portrait-dark": portrait(92, True),
        "portrait-light": portrait(92, False),
    }
    # Digits share one box so that they sit on a common baseline.
    for ch in "0123456789":
        art["d" + ch] = lettering(ch, 13)
    art["dh"] = lettering("h", 13)
    art["dd"] = lettering("d", 13)
    octo = Image.open(SRC / "stip.png")
    art["octopus"] = mascot(octo, 104, {"0": rgb("0b0d12"), "p": rgb("a98bf8"), "w": rgb("e9e4da")},
                            box=(1612, 60, 2470, 690))
    art["cartridge"] = mascot(Image.open(SRC / "cart.png"), 46,
                              {"0": rgb("00ff00"), "s": rgb("5a5e6e"), "k": rgb("34363f"), "r": rgb("ff5a69"), "w": rgb("ffffff"), "g": rgb("e8b44a"), "m": rgb("444755")},
                              box=(266, 166, 758, 920))
    art["robot"] = mascot(Image.open(SRC / "burner.png").filter(ImageFilter.MaxFilter(9)), 56,
                          {"0": rgb("161616"), "g": rgb("e5b567")}, box=(464, 60, 930, 580))
    art["diazomark"] = mascot(Image.open(SRC / "diazo.png"), 46, {"0": rgb("00ff00"), "w": rgb("15171c"), "b": rgb("1f5fff")},
                              box=(58, 58, 966, 966))
    (HERE / "art/art.json").write_text(json.dumps(art, ensure_ascii=False, separators=(",", ":")) + "\n")
    for k, v in art.items():
        print(f"{k}: {len(v[0][0])}x{len(v)}")


if __name__ == "__main__":
    main()
