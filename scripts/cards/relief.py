"""A mountain range from weekly contribution counts."""

import numpy as np


def noise(x, y, seed):
    r = np.random.default_rng(seed).random((256, 256))
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - xi, y - yi
    fx, fy = (f * f * (3 - 2 * f) for f in (fx, fy))
    a = lambda p, q: r[q % 256, p % 256]
    return (a(xi, yi) * (1 - fx) + a(xi + 1, yi) * fx) * (1 - fy) + (a(xi, yi + 1) * (1 - fx) + a(xi + 1, yi + 1) * fx) * fy


def ridged(x, y, o, seed):
    t = 0
    am = 0.5
    for i in range(o):
        t = t + am * (1 - abs(2 * noise(x, y, seed + i) - 1))
        x, y, am = x * 2.03, y * 2.03, am * 0.5
    return t


def relief(weeks, x0, x1, W, nx, seed=7):
    v = np.array([w[1] for w in weeks], float)
    h = (v / v.max()) ** 0.5
    n = len(v)
    step = (x1 - x0) / n
    rng = np.random.default_rng(seed)
    zs = np.linspace(0, 1, 460)
    dep = np.array([0.08 + 0.60 * q + 0.10 * (rng.random() - 0.5) for q in h])
    X, Z = np.meshgrid((np.arange(nx) + 0.5) / nx * W / step, zs)
    HT = np.zeros_like(X)
    for i, q in enumerate(h):
        dx = (X - (x0 / step + i + 0.5)) / (1.1 + 7.8 * q)
        dz = (Z - dep[i]) / (0.04 + 0.40 * q)
        d = np.hypot(dx, dz)
        if q > 0.12:  # spurs run down from the summit, as on a real mountain
            th = np.arctan2(dz, dx) + np.pi
            s = ridged(th * 1.25 + i * 9.3 + 0.35 * noise(X * 0.6, Z * 9, 5 + i), d * 1.1 + i, 2, 40 + i) - 0.45
            d = d * (1 - 0.95 * s * np.clip(d * 2.6, 0, 1))
        HT = np.maximum(HT, q * np.clip(1 - d, 0, None) ** 1.22)
    HT -= 0.022 * (ridged(X * 0.9, Z * 22, 3, 31) - 0.5) * np.clip(HT * 4, 0, 1) * np.clip((1 - HT) * 8, 0, 1)
    return np.clip(HT, 0, None), zs, v, step
