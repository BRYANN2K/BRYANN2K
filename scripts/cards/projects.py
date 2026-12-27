"""One card per project."""

from collections import deque
from PIL import Image, ImageFilter
from .crt import *


def octo(x, y, c, left=0):
    v = np.asarray(Image.open(ART / "stip.png").convert("RGB")).astype(int)
    m = (v[..., 2] > 190) & (v[..., 0] < 200) & (v[..., 2] - v[..., 1] > 60)
    X, Y, S = 1621, 95, 32.9
    R, C = 18, 25
    g = np.zeros((R, C), bool)
    for a in range(R):
        for b in range(C):
            q = m[int(Y + (a + 0.3) * S) : int(Y + (a + 0.7) * S), int(X + (b + 0.3) * S) : int(X + (b + 0.7) * S)]
            g[a, b] = q.size and q.mean() > 0.5
    p = "".join(f"M{x+b*c:.1f} {y+a*c:.1f}h{c+.3:.1f}v{c+.3:.1f}h{-c-.3:.1f}z" for a in range(R) for b in range(C) if g[a, b])
    l = ""
    for a in range(R):
        b = np.argmax(g[a]) if g[a].any() else 99
        if b < 9:
            l += f"M{left} {y+(a+.38)*c:.1f}H{x+b*c-3:.1f}v{c*.30:.1f}H{left}z"
    eye = "".join(
        f"M{x+b*c:.1f} {y+a*c:.1f}h{c:.1f}v{c:.1f}h{-c:.1f}z"
        for a in range(1, R - 1)
        for b in range(11, C - 1)
        if not g[a, b] and g[a, :b].any() and g[a, b + 1 :].any() and g[:a, b].any() and g[a + 1 :, b].any() and a < 11
    )
    t = np.where(g.any(1))[0][0]
    dx, dy, k = x + 17.8 * c, y + 0.3 * c, c * 1.35
    bo, c1 = anim(
        "0%,100%{transform:translateY(0)}25%{transform:translateY(-3.7px)}50%{transform:translateY(-7.4px)}75%{transform:translateY(-3.7px)}",
        1.6,
        "step-end",
    )
    bl, c2 = anim(
        "0%,44%,48%,90%,94%,100%{transform:scaleY(1)}45%,91%{transform:scaleY(.12)}",
        4.6,
        "step-end",
        0,
        "transform-box:fill-box;transform-origin:center",
    )
    sp, c3 = anim(
        "0%,100%{transform:scaleX(1)}25%{transform:scaleX(.55)}50%{transform:scaleX(.12)}75%{transform:scaleX(.55)}",
        1.2,
        "step-end",
        0,
        "transform-box:fill-box;transform-origin:center",
    )
    over = ""
    css = c1 + c2 + c3
    for a in range(R):
        b = np.argmax(g[a]) if g[a].any() else 99
        if b < 9:
            q, c4 = stream(left - 40, x + b * c + 20, y + (a + 0.38) * c, c * 0.30, 1.5 + (a * 7 % 5) * 0.16, a * 0.37)
            over += q
            css += c4
    return (
        f'<path d="{l}" fill="url(#ln)"/><g class="{bo}"><path d="{p}" fill="url(#mk)"/><path class="{bl}" d="{eye}" fill="#0a0316"/></g><path class="{sp}" d="M{dx:.1f} {dy-k:.1f}l{k:.1f} {k:.1f}l{-k:.1f} {k:.1f}l{-k:.1f} {-k:.1f}z" fill="#ffb13d"/>',
        over,
        css,
    )


def dots(cx, cy, w):
    from collections import deque

    im = Image.open(ART / "sbx-burner.png").convert("RGB").crop((455, 48, 925, 592))
    v = np.asarray(im).astype(int)
    o = (v[..., 0] - v[..., 2]) > 60
    H, W = o.shape
    seen = np.zeros_like(o)
    P = []
    for a in range(H):
        for b in range(W):
            if o[a, b] and not seen[a, b]:
                q = deque([(a, b)])
                seen[a, b] = 1
                s = []
                while q:
                    i, j = q.popleft()
                    s.append((i, j))
                    for k, l in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                        if 0 <= k < H and 0 <= l < W and o[k, l] and not seen[k, l]:
                            seen[k, l] = 1
                            q.append((k, l))
                if len(s) > 12:
                    P.append((np.mean([z[1] for z in s]), np.mean([z[0] for z in s])))
    P = np.array(P)
    k = w / np.ptp(P[:, 0])
    bx, by = P[:, 0].min(), (P[:, 1].min() + P[:, 1].max()) / 2
    r = 0.0142 * W * k
    hot = lambda p: p[1] < H * 0.42 and p[0] > W * 0.60
    Q = [(cx - w / 2 + (p[0] - bx) * k, cy + (p[1] - by) * k, hot(p)) for p in P]
    css = over = ""
    mxr = w * 0.36
    G = {}
    for a, b, h in Q:
        if not h and math.hypot(a - cx, b - cy) > mxr:
            G.setdefault(int((math.degrees(math.atan2(a - cx, cy - b)) - 50) % 360 // 18), []).append((a, b))
    T = 4.5
    for i, ds in sorted(G.items()):
        n, c = (
            anim("0%,100%{opacity:0}4%{opacity:1}22%{opacity:0}", T, "linear", (20 - i) * 0.15 - T, "opacity:0")
            if 0
            else anim("0%,100%{opacity:0}4%{opacity:1}22%{opacity:0}", T, "linear", i * 0.17 - T, "opacity:0")
        )
        css += c
        over += f'<g class="{n}" fill="#fff6d2">' + "".join(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="{r*1.15:.2f}"/>' for a, b in ds) + "</g>"
    hs = sorted(h for h in Q if h[2])
    cl = []
    for a, b, _ in hs:
        for q in cl:
            if any(math.hypot(a - e, b - f) < r * 3.2 for e, f in q):
                q.append((a, b))
                break
        else:
            cl.append([(a, b)])
    sparks = ""
    for i, q in enumerate(cl):
        n, c = anim(
            f"0%,30%,100%{{transform:translate(0,0);opacity:1}}60%{{transform:translate({6+i%3*4}px,{-7-i%2*5}px);opacity:1}}72%{{transform:translate({10+i%3*5}px,{-13-i%2*6}px);opacity:0}}73%{{transform:translate(0,0);opacity:0}}",
            2.2 + i % 3 * 0.35,
            "steps(3)",
            -i * 0.45,
        )
        css += c
        sparks += f'<g class="{n}" fill="#fff0b8">' + "".join(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="{r:.2f}"/>' for a, b in q) + "</g>"
    return "".join(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="{r:.2f}" fill="url(#mk)"/>' for a, b, h in Q if not h) + sparks, over, css
    return "".join(
        f'<circle cx="{cx-w/2+(p[0]-bx)*k:.1f}" cy="{cy+(p[1]-by)*k:.1f}" r="{r:.2f}" fill="{"#fff0b8" if hot(p) else "url(#mk)"}"/>'
        for p in P
    )


def kap(x, y, s, fill, eyes=True, op=1, stroke=""):  # the amontOS mascot, from its own mark
    e = (
        f'<rect x="{x+s*.24:.1f}" y="{y+s*.306:.1f}" width="{s*.15:.1f}" height="{s*.15:.1f}" rx="{s*.036:.1f}" fill="#fff"/><rect x="{x+s*.59:.1f}" y="{y+s*.306:.1f}" width="{s*.15:.1f}" height="{s*.15:.1f}" rx="{s*.036:.1f}" fill="#fff"/>'
        if eyes
        else ""
    )
    return (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{s:.1f}" height="{s*.941:.1f}" rx="{s*.304:.1f}" fill="{fill}" opacity="{op}" {stroke}/>' + e
    )


def amont(n, W, H, lines, cx, wy, h, ty, z):
    s = open(ART / "amontos.svg").read()
    ls = re.findall(r'<path transform="[^"]*" d="[^"]*"/>', s)
    k = h / 714
    w = 4364 * k
    x0 = cx - w / 2 + h * 0.10
    I = "#4d3dff"
    d = grad("ln", [(0, I, 0), (1, "#7f73ff", 1)], 0, 0, 1, 0) + grad("mk", [(0, "#7d70ff", 1), (1, "#3a28ff", 1)])
    o = over = css = ""
    ec, c = anim(
        "0%,38%,100%{transform:translateX(0)}40%,58%{transform:translateX(70px)}60%,78%{transform:translateX(-60px)}80%{transform:translateX(0)}",
        7,
        "ease-in-out",
    )
    css += c
    eb, c = anim(
        "0%,8%,12%,60%,64%,100%{transform:scaleY(1)}10%,62%{transform:scaleY(.08)}",
        5,
        "linear",
        0,
        "transform-box:fill-box;transform-origin:center",
    )
    css += c
    for i in range(6):
        a, c = stream(-60, x0 + 30 - i * h * 0.036, wy - h * 0.90 + i * h * 0.155, h * 0.066, 1.6, i * 0.61)
        over += a
        css += c
    for i in range(6):
        o += f'<path d="M-10 {wy-h*.90+i*h*.155:.1f}H{x0-6+(5-i)*h*.036-h*.02*0:.1f}v{h*.066:.1f}H-10z" fill="url(#ln)" opacity="{1-.07*i}"/>'
    o += f'<g transform="translate({x0:.1f} {wy}) skewX({SK}) scale({k:.5f})"><g fill="#fff">{"".join(ls)}</g><rect x="1477" y="-514" width="559" height="526" rx="170" fill="url(#mk)"/><g class="{ec}"><rect class="{eb}" x="1611" y="-354" width="84" height="84" rx="20" fill="#fff"/><rect class="{eb}" x="1807" y="-354" width="84" height="84" rx="20" fill="#fff"/></g></g>'
    for i, l in enumerate(lines):
        o += f'<rect x="-10" y="{ty+i*z*2.1-z*1.27:.1f}" width="{W+20}" height="{z*1.82:.1f}" fill="{I}"/>' + tag(
            l, W / 2, ty + i * z * 2.1, z, "#fff"
        )
    b = ty + (len(lines) - 1) * z * 2.1 + z * 1.1
    for i in range(3):
        o += f'<rect x="-10" y="{b+i*z*.62:.1f}" width="{W+20}" height="{z*(.30-.07*i):.1f}" fill="{I}" opacity="{.9-.25*i}"/>'
    a, c = sheen(-10, ty - z * 1.27, W + 20, (len(lines) - 1) * z * 2.1 + z * 1.82, 5, 0, 200)
    over += a
    css += c
    svg(n, W, H, o, d, over, tint="#07061a", css=css)


def diazo(W, H, cx, wy, ty):
    """Marlay Traore's identity and film: the lizard blows a bubble, the bubble floods the frame, the mark is born."""
    R, Y, C = "#f5094f", "#ffff2e", "#5cc8f5"
    mk = open(ART / "diazo-mark.txt").read()
    pb = [p + "z" for p in mk.split("z") if p]
    w, h = 240, 140
    x0, y0 = cx - w / 2, 20
    ms = 1.0
    MX, MY = cx, y0 + h / 2
    mx, my = MX - 43.8 * ms, MY - 50 * ms
    T = 10.0
    CW, CH, N, F = 400, 233, 8, 57
    dt = 0.08
    L = F * dt
    pc = lambda t: f"{t/T*100:.2f}%"  # lizard for L seconds, then the mark
    kf = "".join(f"{pc(i*dt)}{{transform:translate({-(i%N)*CW}px,{-(i//N)*CH}px)}}" for i in range(F))
    css = MONO
    lz, c = anim(kf, T, "step-end")
    css += c
    lv, c = anim(f"0%{{opacity:1}}{pc(L)}{{opacity:0}}{pc(T-.35)}{{opacity:0}}100%{{opacity:0}}", T, "step-end", 0, "opacity:0")
    css += c
    # the screen: dark while the lizard is on, pink with the mark, then switched off like a tube
    pk, c = anim(
        f"0%{{transform:scaleY(0)}}{pc(L-.12)}{{transform:scaleY(0)}}{pc(L-.11)}{{transform:scaleY(1)}}{pc(T-.42)}{{transform:scaleY(1)}}{pc(T-.2)}{{transform:scaleY(.02)}}{pc(T-.08)},100%{{transform:scaleY(0)}}",
        T,
        "linear",
        0,
        "transform-box:fill-box;transform-origin:center",
    )
    css += c
    t0, t1, t2, t3 = L + 0.05, L + 1.15, T - 1.15, T - 0.5
    rt, c = anim(
        f"0%,{pc(t0)}{{transform:rotate(-230deg)}}{pc(t1)}{{transform:rotate(0);animation-timing-function:linear}}{pc(t2)}{{transform:rotate(0);animation-timing-function:ease-in}}{pc(t3)},100%{{transform:rotate(200deg)}}",
        T,
        "cubic-bezier(.2,.9,.3,1)",
        0,
        f"transform-origin:{MX}px {MY}px",
    )
    css += c
    P = lambda px, py: (mx + px * ms, my + py * ms)
    ring = ""
    for i, p in enumerate(pb):
        q = np.array(re.findall(r"-?[\d.]+", p), float).reshape(-1, 2)
        a, b = P(*((q.min(0) + q.max(0)) / 2))
        d = 0.05 * i
        n, c = anim(
            f"0%,{pc(t0+d*.4)}{{transform:translate({MX-a:.1f}px,{MY-b:.1f}px) scale(0)}}{pc(t0+.3+d*.4)}{{transform:translate({(MX-a)*.88:.1f}px,{(MY-b)*.88:.1f}px) scale(.62)}}{pc(t1-.1+d)}{{transform:translate(0,0) scale(1)}}{pc(t2+d*.5)}{{transform:translate(0,0) scale(1)}}{pc(t3)},100%{{transform:translate({MX-a:.1f}px,{MY-b:.1f}px) scale(0)}}",
            T,
            "cubic-bezier(.3,1.3,.5,1)",
            0,
            f"transform-origin:{a:.1f}px {b:.1f}px",
        )
        css += c
        ring += f'<g class="{n}"><path transform="translate({mx:.1f} {my:.1f}) scale({ms})" d="{p}" fill="#fff"/></g>'
    o = "".join(
        f'<rect x="{x0-i*15}" y="{y0+i*8}" width="{w}" height="{h-i*16}" fill="none" stroke="{R}" stroke-width="{2-.3*i:.1f}" opacity="{.8-.17*i:.2f}"/>'
        for i in range(4, 0, -1)
    )
    im = base64.b64encode(open(ART / "diazo-lizard.webp", "rb").read()).decode()
    o += f'<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="#090104" stroke="{R}" stroke-width="2"/><svg class="{lv}" x="{x0+1}" y="{y0+1}" width="{w-2}" height="{h-2}" viewBox="0 0 {CW} {CH}" preserveAspectRatio="none"><g class="{lz}"><image width="{CW*N}" height="{CH*8}" href="data:image/webp;base64,{im}"/></g></svg>'
    o += f'<rect class="{pk}" x="{x0}" y="{y0}" width="{w}" height="{h}" fill="url(#mk)"/><g class="{rt}">{ring}</g>'

    def track(x, y, c, rx, ry):  # brackets around a pebble, never over it
        k = 7
        return "".join(
            f'<path d="M{x+a*rx:.1f} {y+b*(ry-k):.1f}V{y+b*ry:.1f}H{x+a*(rx-k):.1f}" fill="none" stroke="{c}" stroke-width="2.2"/>'
            for a in (-1, 1)
            for b in (-1, 1)
        )

    def label(s, x, y, c, ink):
        return f'<rect x="{x:.1f}" y="{y-14:.1f}" width="{len(s)*7.5+14:.1f}" height="20" fill="{c}"/><text x="{x+7:.1f}" y="{y:.1f}" font-family="M" font-size="12.5" fill="{ink}">{s}</text>'

    a, b = P(71.6, 58.5), P(11.1, 74.8)
    show = lambda t: anim(
        f"0%,{pc(t)}{{opacity:0}}{pc(t+.08)}{{opacity:1}}{pc(t+.16)}{{opacity:.2}}{pc(t+.24)}{{opacity:1}}{pc(t2-.1)},100%{{opacity:0}}",
        T,
        "step-end",
    )
    n1, c1 = show(t1 + 0.15)
    n2, c2 = show(t1 + 0.55)
    css += c1 + c2
    ov = (
        f'<g class="{n1}"><path d="M{a[0]+20:.1f} {a[1]-19:.1f}L{x0+w+12} {y0+26}" stroke="{C}" stroke-width="1.4"/>{track(*a,C,20,19)}{label("agent-21",x0+w-16,y0+26,C,"#04141c")}</g><g class="{n2}"><path d="M{b[0]-17:.1f} {b[1]+15:.1f}L{x0+6} {y0+h-24}" stroke="{Y}" stroke-width="1.4"/>{track(*b,Y,17,15)}{label("Bryan",x0-32,y0+h-14,Y,"#1a1a00")}</g>'
        + glitch(lambda c: word("Diazo", cx - 3, wy, 56, c), cx, wy, 56, 3.2)
    )
    z = 11.8
    parts = [("HUMANS", R, "#fff"), ("&", None, "#fff"), ("AGENTS", Y, "#141400"), ("DESIGN CANVAS", None, "#ffc2d4")]
    ws = [wT(t, z) + (20 if c else 0) for t, c, _ in parts]
    g = 9
    x = cx - (sum(ws) + g * 3) / 2
    t = ""
    for (s, c, ink), q in zip(parts, ws):
        t += bar(s, x + q / 2, ty + 2, z, c, ink, 10) if c else tag(s, x + q / 2 - (2 if s == "&" else 0), ty + 2, z, ink)
        x += q + g
    svg(
        "diazo",
        W,
        H,
        o + word("Diazo", cx - 3, wy, 56, "#fff") + t,
        grad("mk", [(0, R, 1), (0.62, R, 1), (1, "#ff5589", 1)]),
        ov,
        tint="#19020a",
        css=css,
    )


def build():
    W, H = 412, 272
    cx = 206
    wy, ty = 212, 240
    amont("amont", 824, 286, ["BUSINESS SOFTWARE BUILT AROUND YOUR TRADE"], 412, 164, 108, 212, 15)
    amont("amont-n", 412, 286, ["BUSINESS SOFTWARE", "BUILT AROUND YOUR TRADE"], 206, 140, 52, 184, 13)
    V = "#a47bff"
    oc, ov, cs = octo(118, 38, 7.4, -10)
    GL = lambda t, x, y, z, dl: glitch(lambda c: word(t, x, y, z, c), x, y, z, dl)
    svg(
        "stip",
        W,
        H,
        oc + word("Stip", cx - 3, wy, 56, "#fff") + wings("SPEC DRIVEN AGENT FRAMEWORK", cx, ty, 11.8, "#c9a8ff", W, 28),
        grad("mk", [(0, "#d6b8ff", 1), (1, "#7d3cff", 1)], 0, 34, 0, 165, U2) + grad("ln", [(0, V, 0), (1, V, 1)], 0, 0, 130, 0, U2),
        ov + GL("Stip", cx - 3, wy, 56, 2.1),
        tint="#0d0618",
        css=cs,
    )
    diazo(W, H, cx, wy, ty)
    s = 0.158
    x, y = cx - 512 * s + 34, 14
    o = ""
    over = css = ""
    LK = (
        "0%,58%,100%{transform:translateY(0)}64%,76%{transform:translateY(-13px)}78%{transform:translateY(3px)}80%{transform:translateY(0)}"
    )
    lf, c1 = anim(LK, 5.5, "ease-in-out")
    ply, c2 = anim(
        "0%,60%,100%{opacity:1}61%,82%{opacity:0}83%{opacity:.9}84.5%{opacity:.15}86%{opacity:1}87.5%{opacity:.3}89%{opacity:1}",
        5.5,
        "step-end",
    )
    fx, c3 = anim("0%,77%,100%{opacity:0}78%{opacity:1}84%{opacity:0}", 5.5, "linear", 0, "opacity:0")
    css += c1 + c2 + c3
    for i in range(6):
        a, c = stream(-60, x + 290 * s + 22 - i * 3.4, 46 + i * 18, 12 - i * 1.1, 1.25 + i % 3 * 0.2, i * 0.47, 60, 0.5)
        over += a
        css += c
    for i, c in enumerate(("#ffd23d", "#ffab2e", "#ff7f33", "#ff5648", "#ff2f5b", "#e0206a")):
        o += f'<path d="M-10 {46+i*18}H{x+290*s+20-i*3.4:.0f}v{12-i*1.1:.1f}H-10z" fill="url(#c{i})"/>'
    o += (
        f'<g class="{lf}"><g transform="translate({x+22} {y}) skewX(-10) scale({s})"><path d="M270 170H682L754 242V800Q754 830 724 830H300Q270 830 270 800Z" fill="url(#mk)"/><g fill="#1a0308"><rect x="306" y="196" width="22" height="50" rx="8"/><rect x="350" y="196" width="22" height="50" rx="8"/><rect x="394" y="196" width="22" height="50" rx="8"/><rect x="318" y="290" width="388" height="376" rx="30"/></g><g class="{ply}" fill="#fff"><rect x="438" y="378" width="50" height="200"/><rect x="488" y="403" width="50" height="150"/><rect x="538" y="428" width="50" height="100"/><rect x="588" y="453" width="50" height="50"/></g><rect x="352" y="846" width="320" height="86" fill="#ffd23d"/><g fill="#1a0308">'
        + "".join(f'<rect x="{394+i*36}" y="860" width="13" height="72"/>' for i in range(8))
        + "</g></g></g>"
    )
    over += (
        f'<g class="{fx}"><rect x="{cx-75}" y="161" width="118" height="3" fill="#fff"/><rect x="{cx-110}" y="164" width="190" height="1.5" fill="#ffd23d"/></g>'
        + GL("CARTOUCHE", cx - 4, wy, 42, 4.0)
    )
    a, c = glint("FREE GAME LAUNCHER FOR MAC", cx, ty + 2, 11.8, 18, 6, 1.5)
    over += a
    css += c
    svg(
        "cart",
        W,
        H,
        o + word("CARTOUCHE", cx - 4, wy, 42, "#fff") + bar("FREE GAME LAUNCHER FOR MAC", cx, ty + 2, 11.8, "#ff3352", "#fff", 18),
        grad("mk", [(0, "#ff7a6b", 1), (1, "#ff1f4b", 1)])
        + "".join(
            grad(f"c{i}", [(0, c, 0), (1, c, 1)], 0, 0, 190, 0, U2)
            for i, c in enumerate(("#ffd23d", "#ffab2e", "#ff7f33", "#ff5648", "#ff2f5b", "#e0206a"))
        ),
        over,
        tint="#16040a",
        css=css,
    )
    A = "#ffae2e"
    hx = lambda r: " ".join(f"{cx+r*math.sin(math.radians(60*i)):.1f},{94-r*math.cos(math.radians(60*i)):.1f}" for i in range(6))
    o = f'<polygon points="{hx(78)}" fill="none" stroke="{A}" stroke-width="5" stroke-linejoin="round"/><polygon points="{hx(69)}" fill="none" stroke="{A}" stroke-width="1.3" opacity=".7"/>'
    dd, ov, cs = dots(cx + 1, 93, 98)
    o += dd
    svg(
        "sbx",
        W,
        H,
        o + word("sbx-burner", cx - 4, wy + 2, 42, "#fff") + wings("DISPOSABLE AGENT SANDBOXES", cx, ty + 2, 11.8, A, W, 28),
        grad("mk", [(0, "#ffd977", 1), (1, "#ff8a1e", 1)], 0, 40, 0, 150, U2),
        ov + GL("sbx-burner", cx - 4, wy + 2, 42, 5.6),
        tint="#140a02",
        css=cs,
    )
