"""My own arcade, ray marched: stone wall with round arches on columns, light coming from behind. One arch per number.

Run by hand (python3 scripts/cards/arcade.py) only to change the stone; the result is kept in art/."""

from pathlib import Path
import numpy as np
from multiprocessing import Pool
from PIL import Image

f4 = np.float32
SC = {
    "arcade-wide": dict(W=824, H=326, cx=[127, 317, 507, 697], r=75, ys=152, yf=258, cam=(412, 138, -900)),
    "arcade-narrow": dict(W=412, H=450, cx=[110, 302], r=76, ys=172, yf=366, cam=(206, 174, -900)),
}
T = 44
rng = np.random.default_rng(7)
NO = rng.random((64, 64, 64)).astype(f4)


def noise(p, s):
    q = p * s
    i = np.floor(q).astype(int)
    f = q - i
    f = f * f * (3 - 2 * f)
    o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                o = o + NO[(i[0] + a) & 63, (i[1] + b) & 63, (i[2] + c) & 63] * (f[0] if a else 1 - f[0]) * (f[1] if b else 1 - f[1]) * (
                    f[2] if c else 1 - f[2]
                )
    return o.astype(f4)


def make(S):
    cx = np.array(S["cx"], f4)
    r, ys, yf = S["r"], S["ys"], S["yf"]
    step = cx[1] - cx[0]
    px0 = cx[0] - step / 2
    n = len(cx)
    zc = T / 2

    def box(x, y, z, a, b, c):
        qx, qy, qz = abs(x) - a, abs(y) - b, abs(z) - c
        return np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2 + np.maximum(qz, 0) ** 2) + np.minimum(
            np.maximum(qx, np.maximum(qy, qz)), 0
        )

    def ext(d2, z, h):
        w = abs(z) - h
        return np.minimum(np.maximum(d2, w), 0) + np.sqrt(np.maximum(d2, 0) ** 2 + np.maximum(w, 0) ** 2)

    def sdf(x, y, z):
        k = np.clip(np.round((x - cx[0]) / step), 0, n - 1)
        dx = x - (cx[0] + k * step)
        rad = np.sqrt(dx * dx + (y - ys) ** 2)
        z0 = z - zc
        up = y - ys
        d = ext(np.maximum(up, r - rad), z0, T / 2)
        d = np.minimum(d, ext(np.maximum(np.maximum(up, r - rad), rad - r - 6), z0, T / 2 + 6))
        d = np.minimum(d, ext(np.maximum(np.maximum(up, r - rad), rad - r - 14), z0, T / 2 + 3))
        j = np.clip(np.round((x - px0) / step), 0, n)
        u = x - (px0 + j * step)
        q = np.sqrt(u * u + z0 * z0)
        d = np.minimum(d, box(u, y - ys - 2, z0, 19.5, 4, T / 2 + 5) - 1)
        h = (y - ys - 6) / 17
        cr = np.clip(19 - 7.5 * np.clip(h, 0, 1) ** 0.55, 11, 19)
        d = np.minimum(d, np.maximum(q - cr, abs(y - ys - 14.5) - 8.5) * 0.8)
        d = np.minimum(d, np.maximum(q - 13, abs(y - ys - 25) - 1.6) - 0.8)
        mid = (ys + yf) / 2
        d = np.minimum(d, np.maximum(q - (11.4 - 0.6 * (y - mid) ** 2 / ((yf - ys) / 2) ** 2), np.maximum(ys + 20 - y, y - yf)))
        d = np.minimum(d, np.sqrt((q - 13) ** 2 + (y - yf + 9) ** 2) - 3.2)
        d = np.minimum(d, box(u, y - yf + 3, z0, 18, 3, 18) - 0.6)
        side = np.maximum(px0 - 7 - x, x - (px0 + n * step + 7))
        d = np.minimum(d, np.maximum(-side, abs(z0) - T / 2))
        return np.minimum(d, np.where(z < T + 26, yf - y, np.maximum(yf - y, T + 26 - z)))

    return sdf, cx, step, px0


def rows(a):
    S, k, y0, y1 = a
    sdf, cx, step, px0 = make(S)
    W, ys, yf, r = S["W"], S["ys"], S["yf"], S["r"]
    C = np.array(S["cam"], f4)
    X, Y = np.meshgrid((np.arange(W * k) + 0.5) / k, (np.arange(y0, y1) + 0.5) / k)
    X = X.astype(f4).ravel()
    Y = Y.astype(f4).ravel()
    D = np.stack([X - C[0], Y - C[1], np.full_like(X, -C[2])])
    D /= np.sqrt((D * D).sum(0))
    t = np.full_like(X, 540)
    act = np.arange(len(X))
    hit = np.zeros(len(X), bool)
    for _ in range(110):
        p = C[:, None] + D[:, act] * t[act]
        d = sdf(*p)
        h = d < 0.06
        hit[act[h]] = 1
        t[act] += np.where(h, 0, d * 0.92)
        act = act[~h & (p[2] < T + 30)]
        if not len(act):
            break
    I = np.zeros(len(X), f4)
    w = np.where(hit)[0]
    p = C[:, None] + D[:, w] * t[w]
    e = 0.25
    N = np.stack(
        [
            sdf(p[0] + e, p[1], p[2]) - sdf(p[0] - e, p[1], p[2]),
            sdf(p[0], p[1] + e, p[2]) - sdf(p[0], p[1] - e, p[2]),
            sdf(p[0], p[1], p[2] + e) - sdf(p[0], p[1], p[2] - e),
        ]
    )
    N /= np.sqrt((N * N).sum(0)) + 1e-6

    def shade(L, k_, m):
        L = np.array(L, f4)
        L /= np.linalg.norm(L)
        nl = np.clip((N * L[:, None]).sum(0), 0, 1)
        s = np.ones(len(w), f4)
        tt = np.full(len(w), 1.5, f4)
        q = p + N * 0.6
        for _ in range(m):
            d = sdf(q[0] + L[0] * tt, q[1] + L[1] * tt, q[2] + L[2] * tt)
            s = np.minimum(s, k_ * np.maximum(d, 0) / tt)
            tt += np.clip(d, 1.2, 40)
        return nl * s * s * (3 - 2 * s)

    ao = 1.0
    for i, h in enumerate((2, 5, 11, 20)):
        ao = ao - np.clip(h - sdf(p[0] + N[0] * h, p[1] + N[1] * h, p[2] + N[2] * h), 0, None) * (0.055 / (1 + i * 0.8))
    ao = np.clip(ao, 0.12, 1)
    tx = 0.62 + 0.38 * (noise(p, 0.035) * 0.5 + noise(p, 0.11) * 0.3 + noise(p, 0.5) * 0.2) * 1.15
    tx *= 1 - 0.22 * np.clip(noise(p, 0.9) - 0.62, 0, 1) * 2
    k_ = np.clip(np.round((p[0] - cx[0]) / step), 0, len(cx) - 1)
    dx = p[0] - (cx[0] + k_ * step)
    rad = np.sqrt(dx * dx + (p[1] - ys) ** 2)
    an = np.arctan2(ys - p[1], dx) / np.pi * 13
    j = (abs(an - np.round(an)) / 13 * np.pi * rad < 0.55) & (rad < r + 14.5) & (p[1] < ys - 2)
    tx = np.where(j, tx * 0.45, tx)
    fl = p[1] > yf - 0.4
    g = (abs((p[0] - cx[0]) % (step / 2) - step / 4) < 0.5) | (abs((p[2] + 20) % 70 - 35) < 0.8)
    tx = np.where(fl & g, tx * 0.8, tx)
    back = (shade((0, -0.6, 0.8), 14, 46) + shade((-0.32, -0.6, 0.75), 9, 40) * 0.22 + shade((0.32, -0.6, 0.75), 9, 40) * 0.22) * 1.12
    sun = 0.5 * np.clip(N[2] * 0.5 + 0.5, 0, 1) * np.clip(p[2] / T, 0, 1)
    fill = 0.17 * np.clip(N[1] * 0.55 - N[2] * 0.35 - N[0] * np.sign(p[0] - W / 2) * 0.5 + 0.32, 0, 1) + 0.24 * np.clip(
        N[1], 0, 1
    ) * np.exp(-np.clip(yf - p[1], 0, None) / 110)
    v = tx * (back * 0.62 + sun * 0.5 + fill) * ao
    wall = (N[2] < -0.9) & (p[1] < ys - 1) & (p[2] < 1) & (p[2] > -2)
    v = np.where(wall, v * 0.42, v)
    v = np.where((p[2] < -2) & (p[1] < ys) & (N[2] < -0.5), v * 1.12, v)
    e = np.clip(np.minimum(p[0], W - p[0]) / (W * 0.13), 0, 1)
    v *= 0.18 + 0.82 * e * e * (3 - 2 * e)
    v *= np.clip((p[1] + 20) / 80, 0.2, 1)
    v *= np.where(fl, np.clip(1 - (-p[2] - 60) / 250, 0, 1) ** 1.3, 1)
    if True:  # night version: wet black floor with a lit grid, stone pushed back, edges kept
        gx = abs((p[0] - W / 2 + step / 8) % (step / 4) - step / 8)
        gz = abs((p[2] + 18) % 36 - 18)
        lw = np.clip(1 - p[2] * 0.0016, 0.7, 2)
        gr = (
            np.maximum(np.clip(1.5 * lw * 0.55 - gx + 0.4, 0, 1), np.clip(1.5 * lw - gz + 0.6, 0, 1)) * np.clip(1 + p[2] / 330, 0, 1) ** 1.4
        )
        v = np.where(fl, v * 0.42 + gr * 0.62 * (0.25 + 0.75 * np.clip(np.minimum(p[0], W - p[0]) / (W * 0.16), 0, 1)), v * 0.8)
    I[w] = v
    return I.reshape(-1, W * k), hit.reshape(-1, W * k)


def render(name, k, ss):
    S = SC[name]
    K = k * ss
    H = S["H"] * K
    c = [(S, K, a, min(H, a + 40)) for a in range(0, H, 40)]
    with Pool(5) as P:
        R = P.map(rows, c, 1)
    I = np.concatenate([x[0] for x in R])
    A = np.concatenate([x[1] for x in R]).astype(f4)
    m = lambda a: a.reshape(S["H"] * k, ss, S["W"] * k, ss).mean((1, 3))
    I, A = m(I), m(A)
    v = np.clip(I / np.maximum(A, 0.01), 0, None)
    v = 1 - np.exp(-v * 1.75)
    v = v ** (1 / 1.55)
    rgb = np.array([237, 234, 228]) * v[..., None] + np.array([6, 7, 7]) * (1 - v[..., None])
    return Image.fromarray(np.dstack([rgb, A * 255]).round().clip(0, 255).astype("uint8"), "RGBA")


if __name__ == "__main__":
    for n in SC:
        render(n, 2, 2).save(Path(__file__).parent / f"art/{n}.webp", quality=72, method=6)
