"""The tube every card is shown on: type, glow, scan lines and the motion kit."""

import base64
import io
import math
import re
from html import escape
from pathlib import Path
import numpy as np
from PIL import ImageFont
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

HERE = Path(__file__).resolve().parent
ART, F = HERE / "art", HERE.parent / "fonts"
OUT = HERE.parent.parent / "assets"
ALL = "".join(map(chr, range(32, 127))) + "èÈ"
U2 = ' gradientUnits="userSpaceOnUse"'


def write(name, text):
    OUT.mkdir(exist_ok=True)
    (OUT / f"{name}.svg").write_text(text.rstrip() + "\n")


def emb(font, text):
    o = subset.Options()
    o.flavor = "woff2"
    o.layout_features = ["kern"]
    s = subset.Subsetter(o)
    s.populate(text=text)
    s.subset(font)
    font.flavor = "woff2"
    b = io.BytesIO()
    font.save(b)
    return base64.b64encode(b.getvalue()).decode()


def cut(wg, wd, op):
    f = TTFont(F / "display.woff2")
    return instancer.instantiateVariableFont(f, dict(wght=wg, wdth=wd, opsz=op))


def pil(f):
    f.flavor = None
    b = io.BytesIO()
    f.save(b)
    b.seek(0)
    return ImageFont.truetype(b, 200)


PD, PT = pil(cut(900, 125, 36)), pil(cut(800, 125, 12))
FACE = "".join(
    f"@font-face{{font-family:{n};src:url(data:font/woff2;base64,{emb(f,ALL)}) format('woff2')}}"
    for n, f in (("D", cut(900, 125, 36)), ("T", cut(800, 125, 12)))
)
MONO = f"@font-face{{font-family:M;src:url(data:font/woff2;base64,{emb(TTFont(F/'mono-bold.woff2'),'agent-21Bryan')}) format('woff2')}}"
SK = -13
SX = 1.10


def wD(s, z, ls=-0.02):
    return (PD.getlength(s) / 200 * z + len(s) * z * ls) * SX


def wT(s, z, ls=0.16):
    return PT.getlength(s) / 200 * z + (len(s) - 1) * z * ls


def word(s, x, y, z, fill="#fff", anchor="m", extra=""):
    w = wD(s, z)
    x0 = x - w / 2 if anchor == "m" else x
    return f'<g transform="translate({x0:.1f} {y:.1f}) skewX({SK}) scale({SX} 1)"><text font-family="D" font-size="{z}" letter-spacing="{-.02*z:.2f}" fill="{fill}" {extra}>{escape(s)}</text></g>'


def tag(s, x, y, z, fill, anchor="m", ls=0.16):
    w = wT(s, z, ls)
    x0 = x - w / 2 if anchor == "m" else x
    return f'<g data-t="" transform="translate({x0:.1f} {y:.1f}) skewX({SK})"><text font-family="T" font-size="{z}" letter-spacing="{ls*z:.2f}" fill="{fill}">{escape(s)}</text></g>'


def wings(s, x, y, z, c, W, reach=46):  # tagline between two pairs of tapered rules
    w = wT(s, z) / 2 + 14
    o = tag(s, x, y, z, c)
    for sg in (-1, 1):
        for dy, l in ((-z * 0.62, reach * 0.8), (-z * 0.12, reach)):
            a = x + sg * w
            o += f'<path d="M{a:.1f} {y+dy:.1f}h{sg*l:.0f}l{2} -2.4h{-sg*l:.0f}z" fill="{c}"/>'
    return o


def bar(s, x, y, z, c, ink, pad=20):
    w = wT(s, z) + pad * 2
    h = z * 1.75
    k = h * math.tan(math.radians(-SK))
    x0 = x - w / 2
    return f'<path d="M{x0+k/2:.1f} {y-h*.72:.1f}h{w:.1f}l{-k:.1f} {h:.1f}h{-w:.1f}z" fill="{c}"/>' + tag(s, x, y, z, ink)


def grad(i, stops, x1=0, y1=0, x2=0, y2=1, units=""):
    return (
        f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"{units}>'
        + "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops)
        + "</linearGradient>"
    )


def svg(n, W, H, body, defs="", over="", tint="#0a0a10", u=1, m=6, css=""):
    """u: drawing units per screen pixel, so the tube looks the same at every size."""
    rg = np.random.default_rng(len(n) * 7 + W)
    dust = "".join(
        f'<circle cx="{rg.random()*W:.0f}" cy="{rg.random()*H:.0f}" r="{(.4+rg.random()*.5)*u:.2f}" fill="#fff" opacity="{.15+rg.random()*.35:.2f}"/>'
        for _ in range(int(W * H / u / u / 9000))
    )
    p = 3 * u
    small = "".join(re.findall(r'<g data-t="".*?</g>', body))
    body = re.sub(r'<g data-t="".*?</g>', "", body)  # small text stays crisp, above the scan lines
    halo = "".join(
        f'<g stroke-width="{w*u:.1f}" stroke-linejoin="round" opacity="{o}">'
        + re.sub(r'<text ([^>]*?)fill="([^"]+)"', r'<text \1fill="none" stroke="\2"', small)
        + "</g>"
        for w, o in ((9, 0.045), (5.5, 0.07), (2.6, 0.12))
    )  # drawn, not blurred: a filter is recomputed on every frame
    write(
        n,
        f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><style>{FACE}{KIT}{css}text{{white-space:pre}}@keyframes r{{from{{transform:translateY(-30%)}}to{{transform:translateY(110%)}}}}.r{{animation:r 7s linear infinite}}@keyframes p{{50%{{opacity:.35}}}}.p{{animation:p 1.8s ease-in-out infinite}}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}.sw,.r{{display:none}}}}</style><defs>{SG}{defs}
<filter id="crt" filterUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}" color-interpolation-filters="sRGB"><feColorMatrix in="SourceGraphic" values="1 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 1 0" result="a"/><feOffset in="a" dx="{-.9*u}" result="r"/><feColorMatrix in="SourceGraphic" values="0 0 0 0 0 0 1 0 0 0 0 0 0 0 0 0 0 0 1 0" result="g"/><feColorMatrix in="SourceGraphic" values="0 0 0 0 0 0 0 0 0 0 0 0 1 0 0 0 0 0 1 0" result="b0"/><feOffset in="b0" dx="{.9*u}" result="b"/><feBlend in="r" in2="g" mode="screen" result="rg"/><feBlend in="rg" in2="b" mode="screen" result="s"/><feGaussianBlur in="s" stdDeviation="{.35*u}" result="c"/><feGaussianBlur in="SourceGraphic" stdDeviation="{2.6*u}" result="n1"/><feGaussianBlur in="SourceGraphic" stdDeviation="{11*u}" result="n2"/><feComponentTransfer in="n2" result="n3"><feFuncA type="linear" slope=".62"/></feComponentTransfer><feMerge><feMergeNode in="n3"/><feMergeNode in="n1"/><feMergeNode in="c"/></feMerge></filter>
<pattern id="sl" width="{p}" height="{p}" patternUnits="userSpaceOnUse"><rect width="{p}" height="{p*.36:.2f}" fill="#000" opacity=".30"/></pattern><radialGradient id="vg" cx=".5" cy=".48" r=".75"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".55"/></radialGradient><radialGradient id="tn" cx=".5" cy=".5" r=".7"><stop stop-color="{tint}"/><stop offset="1" stop-color="#030304"/></radialGradient>{grad('rl',[(0,'#fff',0),(.5,'#fff',.045),(1,'#fff',0)])}<clipPath id="k"><rect x="{m*u}" y="{m*u}" width="{W-2*m*u}" height="{H-2*m*u}" rx="{8*u}"/></clipPath></defs><g clip-path="url(#k)"><rect width="{W}" height="{H}" fill="url(#tn)"/>{dust}<g filter="url(#crt)">{body}</g>{over}<rect width="{W}" height="{H}" fill="url(#sl)"/>{halo}{small}<rect class="r" width="{W}" height="{H*.3:.0f}" fill="url(#rl)"/><rect width="{W}" height="{H}" fill="url(#vg)"/></g></svg>""",
    )
    _k[0] = 0  # ids are only unique inside one file


# ---- motion: every resting state is the finished card, so nothing is lost with reduced motion
KIT = """@keyframes gl{0%,90%,100%{opacity:0}91%{opacity:.9;transform:translateX(-5px)}92.5%{opacity:.9;transform:translateX(6px)}94%{opacity:.7;transform:translateX(-2px)}95%{opacity:0}}.gl{opacity:0;animation:gl 7s step-end infinite}@keyframes fl{0%,86%,100%{opacity:1}87%{opacity:.25}88%{opacity:.8}89%{opacity:.35}90%{opacity:1}}.fl{animation:fl 8s step-end infinite}"""
SG = grad("sg", [(0, "#fff", 0), (0.7, "#fff", 0.9), (1, "#fff", 1)], 0, 0, 1, 0) + grad(
    "sh", [(0, "#fff", 0), (0.5, "#fff", 0.75), (1, "#fff", 0)], 0, 0, 1, 0
)
_k = [0]


def anim(kf, dur, ease="linear", delay=0, extra=""):
    """keyframes -> (class, css)"""
    _k[0] += 1
    n = f"a{_k[0]}"
    return n, f"@keyframes {n}{{{kf}}}.{n}{{animation:{n} {dur}s {ease} {delay}s infinite;{extra}}}"


def stream(x0, x1, y, h, dur, delay, L=46, op=0.8):  # a pulse of light running down a speed line
    n, c = anim(
        f"0%{{transform:translateX(0);opacity:0}}15%{{opacity:1}}90%{{opacity:1}}100%{{transform:translateX({x1-x0-L:.0f}px);opacity:0}}",
        dur,
        "linear",
        -delay,
        "opacity:0",
    )
    return f'<rect class="{n}" x="{x0:.1f}" y="{y:.1f}" width="{L}" height="{h:.1f}" fill="url(#sg)" fill-opacity="{op}"/>', c


def glitch(copy, x, y, z, delay):  # copy(fill) redraws the wordmark; two slices slip sideways for a few frames
    o = ""
    for i, (c, a, b) in enumerate((("#ff2d6f", -0.72, -0.44), ("#35e8ff", -0.32, -0.06))):
        o += f'<clipPath id="gc{i}"><rect x="-20" y="{y+a*z:.1f}" width="1300" height="{(b-a)*z:.1f}"/></clipPath><g clip-path="url(#gc{i})"><g class="gl" style="animation-delay:{-delay-i*.06:.2f}s">{copy(c)}</g></g>'
    return o


def sheen(x, y, w, h, dur, delay, L=120):  # a glint sliding over a bar
    n, c = anim(f"0%,55%{{transform:translateX({-L}px)}}100%{{transform:translateX({w}px)}}", dur, "linear", -delay)
    _k[0] += 1
    i = f"cs{_k[0]}"
    return (
        f'<clipPath id="{i}"><rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}"/></clipPath><g clip-path="url(#{i})"><rect class="{n} sw" x="{x:.1f}" y="{y:.1f}" width="{L}" height="{h:.1f}" fill="url(#sh)" opacity=".55"/></g>',
        c,
    )


def glint(s, x, y, z, pad, dur, delay, L=70):  # sheen cut to the slanted bar that bar() draws
    w = wT(s, z) + pad * 2
    h = z * 1.75
    k = h * math.tan(math.radians(-SK))
    x0 = x - w / 2
    n, c = anim(f"0%,55%{{transform:translateX({-L-20}px)}}100%{{transform:translateX({w+20:.0f}px)}}", dur, "linear", -delay)
    _k[0] += 1
    i = f"cs{_k[0]}"
    return (
        f'<clipPath id="{i}"><path d="M{x0+k/2:.1f} {y-h*.72:.1f}h{w:.1f}l{-k:.1f} {h:.1f}h{-w:.1f}z"/></clipPath><g clip-path="url(#{i})"><rect class="{n} sw" x="{x0:.1f}" y="{y-h:.1f}" width="{L}" height="{2*h:.1f}" fill="url(#sh)" opacity=".5"/></g>',
        c,
    )
