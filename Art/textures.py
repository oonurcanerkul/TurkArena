"""Tekrarlanabilir PBR dokular (renk, normal, ORM). Hepsi sıfırdan hesaplanır, dış kaynak yoktur.
Kullanım: python textures.py <çıktı klasörü>"""
import sys, os
import numpy as np
from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else "Textures"


def noise(n, seed, power=2.0, low=1, high=None):
    """Kenarları birleşen 1/f gürültü, 0..1."""
    r = np.random.default_rng(seed)
    f = np.fft.rfft2(r.standard_normal((n, n)).astype(np.float32))
    y = np.fft.fftfreq(n)[:, None] * n
    x = np.fft.rfftfreq(n)[None, :] * n
    k = np.hypot(x, y)
    g = np.where(k >= low, 1 / np.maximum(k, 1) ** (power / 2 + .5), 0)
    if high: g = g * (k <= high)
    a = np.fft.irfft2(f * g, s=(n, n))
    return np.clip((a - a.mean()) / (a.std() * 5) + .5, 0, 1).astype(np.float32)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def normal(h, metres):
    """h metre cinsinden yükseklik."""
    px = metres / h.shape[0]
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * px)
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * px)
    v = np.stack([-dx, dy, np.ones_like(h)], -1)   # glTF: +Y yukarı
    return v / np.linalg.norm(v, axis=-1, keepdims=True) * .5 + .5


def save(name, col, nrm, ao, rough, metal=0.):
    os.makedirs(OUT, exist_ok=True)
    w = lambda a, s: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f"{OUT}/{name}_{s}.jpg", quality=92, subsampling=0)
    w(np.clip(col, 0, 1) ** (1 / 2.2), "color")     # renkler doğrusal hesaplanır
    w(nrm, "normal")
    w(np.stack([np.broadcast_to(np.float32(v), ao.shape) for v in (ao, rough, metal)], -1), "orm")
    print(name, col.shape[0], flush=True)


def bricks(n, metres, rows, per, gap, seed, jitter=.18, warp=.004):
    """Şaşırtmalı taş örgü. (kenara uzaklık metre, taş kimliği, taş içi x, y)"""
    r = np.random.default_rng(seed)
    v, u = np.meshgrid(np.arange(n) / n, np.arange(n) / n, indexing="ij")
    u = u + (noise(n, seed + 1, 2.2, 3, 60) - .5) * warp * 8 / metres
    v = v + (noise(n, seed + 2, 2.2, 3, 60) - .5) * warp * 8 / metres
    row = np.floor(v * rows).astype(int) % rows
    edges = np.array([[(i + .5 * (j % 2) + r.uniform(-jitter, jitter)) / per for i in range(per)] for j in range(rows)])
    d = np.full((n, n), 9., np.float32); ident = np.zeros((n, n), int); lx = np.zeros((n, n), np.float32)
    for i in range(per):
        a = edges[row, i]; b = np.where(i + 1 < per, edges[row, (i + 1) % per], edges[row, 0] + 1)
        x = (u - a) % 1.; w = b - a; inside = x < w
        d = np.where(inside, np.minimum(x, w - x) * metres, d)
        ident = np.where(inside, row * per + i, ident); lx = np.where(inside, x / w - .5, lx)
    fy = v * rows - np.floor(v * rows)
    dy = np.minimum(fy, 1 - fy) / rows * metres
    k = .012                                           # yuvarlak köşe
    dist = np.where((d < k * 2) & (dy < k * 2), k * 2 - np.hypot(np.maximum(k * 2 - d, 0), np.maximum(k * 2 - dy, 0)), np.minimum(d, dy))
    return dist - gap / 2, ident, lx, fy - .5, r


def cobble():                                          # 6 m, ıslak granit parke
    n, m = 4096, 6.
    d, i, lx, ly, r = bricks(n, m, 44, 32, .012, 5, .16, .006)
    k = i.max() + 1
    tone, warm, high, tx, ty = r.uniform(.55, 1.35, k), r.uniform(-1, 1, k), r.uniform(-.004, .004, k), r.uniform(-.006, .006, k), r.uniform(-.006, .006, k)
    top = smooth(0, .022, d)
    grain, mid, big = noise(n, 8, 1.2, 40), noise(n, 9, 2, 12, 300), noise(n, 10, 2.6, 1, 14)
    h = top * .016 + high[i] + lx * tx[i] + ly * ty[i] + (grain - .5) * .0035 + (mid - .5) * .006
    level = -.004 + smooth(.50, .66, big) * .0135       # çukurlarda su birikir
    wet = smooth(-.0012, .0016, level - h)
    h2 = np.where(h < level, level, h)
    base = (np.array([.105, .098, .092])[None, None] * tone[i][..., None] * (1 + warm[i][..., None] * np.array([.10, 0, -.10])) * (.6 + .8 * grain[..., None]))
    dirt = np.array([.030, .026, .021]) * (.6 + .8 * mid[..., None])
    col = base * top[..., None] + dirt * (1 - top[..., None])
    col = col * (1 - .62 * wet[..., None])
    rough = (.20 + .30 * grain + .10 * mid) * (1 - wet) + .035 * wet
    save("cobble", col, normal(h2, m) , .45 + .55 * smooth(-.004, .012, d) , rough)


def ashlar():                                          # 6 m, kule taşı
    n, m = 4096, 6.
    d, i, lx, ly, r = bricks(n, m, 15, 9, .014, 21, .28, .008)
    k = i.max() + 1
    tone, warm, high = r.uniform(.62, 1.25, k), r.uniform(-1, 1, k), r.uniform(-.012, .012, k)
    top = smooth(0, .028, d)
    grain, mid, big, pits = noise(n, 22, 1.3, 30), noise(n, 23, 2, 8, 200), noise(n, 24, 2.4, 1, 20), noise(n, 25, 1.4, 60, 700)
    pit = smooth(.66, .76, pits) * top
    h = top * .022 + high[i] * top + (mid - .5) * .030 * top + (grain - .5) * .005 - pit * .006
    col = np.array([.36, .30, .225])[None, None] * tone[i][..., None] * (1 + warm[i][..., None] * np.array([.10, 0, -.13])) * (.62 + .76 * mid[..., None]) * (.8 + .4 * grain[..., None])
    mortar = np.array([.24, .215, .18]) * (.7 + .6 * grain[..., None])
    col = col * top[..., None] + mortar * (1 - top[..., None])
    soot = smooth(.50, .80, big)[..., None]
    col = col * (1 - .50 * soot) * (1 - .45 * pit[..., None])
    save("ashlar", col, normal(h, m), .4 + .6 * smooth(-.004, .02, d), .72 + .2 * grain)


def plaster(name, tint, seed):                         # 4 m, dökülmüş sıva
    n, m = 2048, 4.
    big, mid, grain = noise(n, seed, 2.5, 1, 40), noise(n, seed + 1, 2, 6, 200), noise(n, seed + 2, 1.1, 40)
    f = big * .7 + mid * .3
    off = smooth(.635, .65, f)
    d, i, lx, ly, r = bricks(n, m, 56, 17, .012, seed + 3, .02, .002)
    t = r.uniform(.6, 1.3, i.max() + 1)
    brick = smooth(0, .008, d)
    crack = 1 - smooth(0, .006, np.abs(noise(n, seed + 5, 2.4, 2, 90) - .5))
    crack = crack * smooth(.52, .6, mid)
    bc = np.array([.27, .10, .06]) * t[i][..., None] * brick[..., None] + np.array([.30, .27, .23]) * (1 - brick[..., None])
    streak = np.broadcast_to(noise(n, seed + 7, 1.6, 3, 160)[:1], (n, n))
    pc = np.array(tint) * (.62 + .76 * mid[..., None]) * (.90 + .2 * grain[..., None]) * (1 - .45 * smooth(.52, .75, streak)[..., None])
    pc = pc * (1 - .55 * crack[..., None])
    col = pc * (1 - off[..., None]) + bc * (.6 + .6 * grain[..., None]) * off[..., None]
    h = (1 - off) * .012 + off * brick * .006 + (grain - .5) * .0016 + (mid - .5) * .006 - crack * .003 * (1 - off)
    save(name, col, normal(h, m), 1 - .4 * off * (1 - brick), .80 + .14 * grain)


def wood():                                            # 2 m, boyası aşınmış ahşap
    n, m = 1024, 2.
    x = np.arange(n) / n
    r = np.random.default_rng(41); planks = 12
    p = np.floor(x * planks).astype(int); t = r.uniform(.7, 1.25, planks)[p][None]
    e = np.minimum(x * planks % 1, 1 - x * planks % 1) / planks * m
    a = noise(n, 42, 1.5, 2)
    fibre = np.fft.irfft2(np.fft.rfft2(noise(n, 43, .6, 2)) * np.exp(-(np.fft.fftfreq(n)[:, None] * n / 9.) ** 2), s=(n, n)); fibre = np.clip((fibre - fibre.mean()) / fibre.std() * .2 + .5, 0, 1)
    gap = smooth(.001, .006, e)[None]
    chip = smooth(.54, .60, a * .55 + fibre * .45)
    paint = np.array([.050, .105, .105]) * (.75 + .5 * a[..., None]); bare = np.array([.17, .105, .060]) * (.4 + 1.1 * fibre[..., None])
    col = (paint * (1 - chip[..., None]) + bare * chip[..., None]) * t[..., None] * (.25 + .75 * gap[..., None])
    save("wood", col, normal(gap * .005 + (1 - chip) * .0006 + fibre * .0018, m), .5 + .5 * np.broadcast_to(gap, (n, n)), .50 + .3 * chip + .1 * a)


def metal(name, tint, rust, seed, rough, bump=1.):              # 1 m
    n, m = 1024, 1.
    a, g = noise(n, seed, 2.2, 2, 200), noise(n, seed + 1, 1.1, 20)
    s = smooth(.60 - rust, .72 - rust, a * .7 + g * .3)
    col = np.array(tint) * (.8 + .4 * g[..., None]) * (1 - s[..., None]) + np.array([.16, .062, .028]) * (.5 + g[..., None]) * s[..., None]
    save(name, col, normal(((g - .5) * .0008 + (a - .5) * .0025 + s * .0006) * bump, m), np.ones((n, n)), rough + .15 * a + s * .4, 1 - .85 * s)


def stucco():                                          # 2 m, kesme taş silme
    n, m = 1024, 2.
    a, g = noise(n, 61, 2.2, 2, 100), noise(n, 62, 1.1, 20)
    save("trim", np.array([.42, .375, .31]) * (.45 + 1.1 * a[..., None]) * (.85 + .3 * g[..., None]), normal((g - .5) * .003 + (a - .5) * .012, m), np.ones((n, n)), .72 + .2 * g)


def bark():                                            # 0,5 m, cilalı kızılcık / ceviz
    n, m = 1024, .5
    a = noise(n, 81, 2, 2, 200); r = np.fft.rfft2(noise(n, 82, .5, 3))
    fib = np.fft.irfft2(r * np.exp(-(np.fft.fftfreq(n)[:, None] * n / 7.) ** 2), s=(n, n)); fib = np.clip((fib - fib.mean()) / fib.std() * .2 + .5, 0, 1)
    worn = smooth(.52, .68, a)
    col = np.array([.155, .062, .026]) * (.35 + 1.25 * fib[..., None]) * (1 - worn[..., None]) + np.array([.31, .165, .078]) * (.45 + fib[..., None]) * worn[..., None]
    save("bark", col, normal(fib * .0012 + (a - .5) * .002, m), np.ones((n, n)), .42 + .2 * fib + .1 * worn)


def leather():                                         # 0,3 m
    n, m = 1024, .3
    r = np.random.default_rng(91); k = 60
    p = (np.stack(np.meshgrid(np.arange(k), np.arange(k), indexing="ij"), -1) + r.uniform(.1, .9, (k, k, 2))) / k
    y, x = np.meshgrid(np.arange(n) / n, np.arange(n) / n, indexing="ij"); iy, ix = (y * k).astype(int), (x * k).astype(int)
    f1 = np.full((n, n), 9.); f2 = f1.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            q = p[(iy + dy) % k, (ix + dx) % k]; e = np.hypot((y - q[..., 0] + .5) % 1 - .5, (x - q[..., 1] + .5) % 1 - .5); f2 = np.where(e < f1, f1, np.minimum(f2, e)); f1 = np.minimum(f1, e)
    c = smooth(0, .45, (f2 - f1) * k); a = noise(n, 92, 2.2, 2, 100)
    col = np.array([.115, .052, .024]) * (.45 + 1.1 * a[..., None]) * (.6 + .4 * c[..., None])
    save("leather", col, normal(c * .00035 + (a - .5) * .001, m), .6 + .4 * c, .50 + .25 * a)


def weave():                                           # 0,2 m, keten sargı
    n, m = 1024, .2; k = 90
    y, x = np.meshgrid(np.arange(n) / n * k, np.arange(n) / n * k, indexing="ij")
    over = (np.floor(x) + np.floor(y)) % 2; a = noise(n, 95, 2, 2, 120)
    h = np.where(over > 0, np.sin(np.pi * (x % 1)), np.sin(np.pi * (y % 1)))
    save("linen", np.array([.42, .345, .235]) * (.5 + .5 * h[..., None]) * (.55 + .9 * a[..., None]), normal(h * .0004 + a * .0006, m), .5 + .5 * h, .88 + .1 * a)


KILIM = {                                              # el çizimi ilmek desenleri; geleneksel Anadolu motifleri
    "goz": ["....#....", "...###...", "..##+##..", ".##+o+##.", "##+o+o+##", ".##+o+##.", "..##+##..", "...###...", "....#...."],
    "elibelinde": ["......#......", ".....###.....", "......#......", ".##.#####.##.", "#..#.###.#..#", "#....###....#", ".##..###..##.", "....#####....", "...#######...", "..#########.."],
    "koc": ["###.......###", "#.##.....##.#", "#..##...##..#", "##..##.##..##", ".#...###...#.", ".....###.....", ".#...###...#.", "##..##.##..##", "#..##...##..#", "#.##.....##.#", "###.......###"],
    "su": ["#.......", "##......", ".##...#.", "..##.##.", "...###..", "....#..."],
}


def hewn():                                            # 1 m, derzsiz, murçla yontulmuş sur taşı
    n = 1024; a, b, g = noise(n, 231, 2, 2, 60), noise(n, 232, 1.4, 6, 200), noise(n, 233, 1, 40); r = np.random.default_rng(1071)
    v, u = np.meshgrid(np.arange(n), np.arange(n), indexing="ij"); chip = np.zeros((n, n), np.float32)
    for _ in range(1500):                              # murç izleri
        x, y, L, w, t = r.integers(n), r.integers(n), r.uniform(10, 34), r.uniform(1.6, 3.6), .7 + r.normal(0, .3)
        dx, dy = (u[:80, :80] - 40), (v[:80, :80] - 40); q = np.exp(-(((dx * np.cos(t) + dy * np.sin(t)) / L) ** 4 + ((dy * np.cos(t) - dx * np.sin(t)) / w) ** 2)) * r.uniform(.4, 1)
        ix, iy = np.ix_((np.arange(80) + y) % n, (np.arange(80) + x) % n); chip[ix, iy] = np.maximum(chip[ix, iy], q)
    pit = smooth(.62, .74, b); h = a * .020 + b * .006 - chip * .0035 - pit * .004
    col = np.array([.34, .285, .21]) * (.55 + .9 * a[..., None]) * (.8 + .4 * g[..., None]); col = col * (1 - .25 * pit[..., None]) + np.array([.10, .09, .075]) * chip[..., None] * .5
    col = col * (1 - .35 * (smooth(.55, .8, noise(n, 234, 2, 2, 40)))[..., None] * np.array([.7, .8, 1.]))
    save("hewn", col, normal(h, 1.), .75 + .25 * (1 - np.maximum(chip, pit)), .82 + .14 * g)


def kilim():                                           # 1,6 x 1,6 m, atkı yüzlü dokuma
    W = 128; r = np.random.default_rng(1071)
    red, blue, cream, gold, dark, green = (.30, .022, .018), (.018, .045, .13), (.55, .45, .29), (.46, .24, .035), (.022, .014, .012), (.035, .10, .055)
    g = np.zeros((W, W, 3)); y = 0
    def band(h, c): nonlocal y; g[y:y + h] = c; y += h
    def row(m, back, a, b, c, gap, pad=2):
        nonlocal y
        p = KILIM[m]; h, w = len(p), len(p[0]); step = w + gap; n = max(1, W // step); step = W / n; g[y:y + h + pad * 2] = back
        for k in range(n):
            col = a if k % 2 == 0 else b; x0 = int(k * step + (step - w) / 2)
            for j, line in enumerate(p):
                for i, ch in enumerate(line):
                    if ch != ".": g[y + pad + j, (x0 + i) % W] = col if ch == "#" else c if ch == "+" else back
        y += h + pad * 2
    while y < W - 60 or y == 0:
        band(2, dark); row("su", cream, red, blue, gold, 0, 1); band(2, dark); row("elibelinde", red, cream, gold, blue, 3); band(1, dark); band(2, gold); band(1, dark)
        row("goz", blue, gold, cream, red, 4); band(1, dark); band(2, cream); band(1, dark); row("koc", green if y > 60 else dark, red, gold, cream, 3); band(1, dark)
    while y < W: band(1, red if y % 4 < 2 else gold)
    n = 2048; k = n // W; c = np.kron(g, np.ones((k, k, 1)))
    v, u = np.meshgrid(np.arange(n), np.arange(n), indexing="ij"); a, f = noise(n, 201, 2, 2, 60), noise(n, 202, 1, 60)
    weft = np.abs(np.sin(np.pi * v / (k / 4))); warp = np.abs(np.sin(np.pi * (u + (v // (k // 4) % 2) * k / 4) / (k / 2)))
    h = weft * .55 + warp * .45; abrash = 1 + (np.kron(r.uniform(-.16, .16, W), np.ones(k)))[:, None]
    save("kilim", c * (.45 + .6 * h[..., None]) * (.7 + .6 * a[..., None]) * abrash[..., None] * (.85 + .3 * f[..., None]), normal(h * .0011 + a * .002, 1.6), .45 + .55 * h, .86 + .1 * f)


def iznik():                                           # 1 m, 4x4 karo; lale, karanfil ve şemse
    from PIL import ImageDraw
    n, q = 2048, 1024; im = Image.new("RGB", (q, q), (236, 238, 232)); d = ImageDraw.Draw(im)   # q: 2x2 karoluk tekrar birimi
    cob, tur, red, gre, blk = (18, 44, 128), (10, 132, 150), (178, 38, 20), (16, 100, 62), (14, 18, 40)
    def shape(fn, col, m=160, line=7):
        for ox in (-q, 0, q):
            for oy in (-q, 0, q):
                p = [(x + ox, y + oy) for x, y in (fn(k / m) for k in range(m))]
                if max(x for x, _ in p) > -20 and min(x for x, _ in p) < q + 20 and max(y for _, y in p) > -20 and min(y for _, y in p) < q + 20: d.polygon(p, fill=col); d.line(p + p[:2], fill=blk, width=line)
    def polar(cx, cy, rad): return lambda t: (cx + rad(2 * np.pi * t) * np.cos(2 * np.pi * t), cy + rad(2 * np.pi * t) * np.sin(2 * np.pi * t))
    def petal(cx, cy, ang, length, width, bend=0.):     # sivri yaprak
        def f(t):
            s = t * 2 if t < .5 else 2 - t * 2; w = width * np.sin(np.pi * s ** .8) * (1 if t < .5 else -1); b = bend * np.sin(np.pi * s); x, y = s * length, w + b
            return cx + x * np.cos(ang) - y * np.sin(ang), cy + x * np.sin(ang) + y * np.cos(ang)
        return f
    for cx, cy in ((0, 0), (512, 512)):                 # şemse
        shape(polar(cx, cy, lambda a: 215 + 20 * np.cos(16 * a)), cob, 400); shape(polar(cx, cy, lambda a: 172 + 26 * np.abs(np.cos(4 * a))), (236, 238, 232), 320)
        for k in range(8): shape(petal(cx, cy, k * np.pi / 4, 168, 34), tur if k % 2 else red)
        for k in range(8): shape(petal(cx, cy, k * np.pi / 4 + np.pi / 8, 118, 20), cob, line=5)
        shape(polar(cx, cy, lambda a: 40 + 6 * np.cos(8 * a)), red); shape(polar(cx, cy, lambda a: 15 + 0 * a), (236, 238, 232), 40, 5)
    for cx, cy, s in ((512, 0, 1), (0, 512, -1)):       # lale ve hançer yaprakları
        for k in range(4):
            a = k * np.pi / 2 + np.pi / 4; bx, by = cx + 62 * np.cos(a), cy + 62 * np.sin(a)
            shape(petal(cx, cy, a - .62 * s, 205, 17, 26 * s), gre, line=5); shape(petal(cx, cy, a + .62 * s, 205, 17, -26 * s), gre, line=5)
            for o, c in ((-.34, red), (.34, red), (0, red)): shape(petal(bx, by, a + o, 128 if o else 146, 25, 14 * np.sign(o)), c, line=6)
        shape(polar(cx, cy, lambda a: 60 + 14 * np.abs(np.cos(4 * a))), tur); shape(polar(cx, cy, lambda a: 26 + 5 * np.cos(6 * a)), cob, line=5)
    c = np.tile((np.asarray(im, np.float32) / 255) ** 2.2, (2, 2, 1)); v, u = np.meshgrid(np.arange(n), np.arange(n), indexing="ij"); t = n // 4
    e = np.minimum(np.minimum(u % t, t - u % t), np.minimum(v % t, t - v % t)) / n; glaze = smooth(.0012, .005, e); tone = np.kron(np.random.default_rng(5).uniform(.86, 1.06, (4, 4)), np.ones((t, t)))
    a, g = noise(n, 211, 2, 2, 60), noise(n, 212, 1.2, 40); crack = (1 - smooth(0, .003, np.abs(noise(n, 213, 2, 12, 200) - .5))) * smooth(.5, .62, a)
    col = c * tone[..., None] * (.86 + .28 * a[..., None]) * (1 - .35 * crack[..., None]); col = col * glaze[..., None] + np.array([.20, .18, .15]) * (1 - glaze[..., None]) * (.6 + .8 * g[..., None])
    save("iznik", col, normal(glaze * .003 + a * .003 - crack * .0002, 1.), .5 + .5 * glaze, .10 + .12 * g + .6 * (1 - glaze) + .3 * crack)


def seljuk():                                          # 1 m, sekiz köşeli Selçuklu yıldızı ve haç karo
    n = 2048; m = 4; v, u = np.meshgrid(np.arange(n) / n * m, np.arange(n) / n * m, indexing="ij"); x, y = np.abs(u % 1 - .5), np.abs(v % 1 - .5)
    s = np.minimum(np.maximum(x, y), (x + y) / np.sqrt(2)); star = .5 / (1 + 1 / np.sqrt(2)) * 1.207 - s        # iki karenin birleşimi
    inside = star > 0; e = np.abs(star) / m; glaze = smooth(.002, .006, e); a, g = noise(n, 221, 2, 2, 80), noise(n, 222, 1.2, 40)
    ang = np.arctan2(v % 1 - .5, u % 1 - .5); rad = np.hypot(x, y); rose = np.abs(rad - (.16 + .07 * np.cos(8 * ang))) < .014; core = rad < .055 + .012 * np.cos(8 * ang); ring = np.abs(rad - .30) < .010
    cx, cy = (u + .5) % 1 - .5, (v + .5) % 1 - .5; knot = (np.abs(np.abs(cx) - np.abs(cy)) < .016) & (np.hypot(cx, cy) < .17)
    gold, cob, tur = np.array([.52, .30, .06]), np.array([.010, .030, .16]), np.array([.012, .20, .22])
    col = np.where(inside[..., None], cob, tur); col = np.where((inside & (rose | core | ring))[..., None], gold, col); col = np.where((~inside & knot)[..., None], np.array([.008, .02, .05]), col)
    col = col * (.6 + .8 * a[..., None]); col = col * glaze[..., None] + np.array([.30, .27, .22]) * (1 - glaze[..., None]) * (.6 + .8 * g[..., None])
    save("seljuk", col, normal(glaze * .004 + a * .003, 1.), .5 + .5 * glaze, .12 + .12 * g + .6 * (1 - glaze))


JOBS = [(hewn,), (kilim,), (iznik,), (seljuk,), (bark,), (leather,), (weave,), (metal, "steel", (.50, .50, .51), -.17, 85, .20, .12), (metal, "copper", (.62, .27, .145), -.20, 88, .24), (metal, "brass", (.62, .41, .14), -.18, 89, .26, .3),
        (cobble,), (ashlar,), (wood,), (stucco,), (plaster, "plaster_ochre", (.42, .245, .115), 101), (plaster, "plaster_rose", (.36, .155, .115), 131),
        (plaster, "plaster_grey", (.27, .265, .24), 171), (metal, "iron", (.045, .045, .048), -.04, 51, .38), (metal, "lead", (.17, .19, .205), -.10, 71, .42)]


def run(job): job[0](*job[1:])


if __name__ == "__main__":
    from multiprocessing import Pool
    with Pool(3) as pool: pool.map(run, [j for j in JOBS if len(sys.argv) < 3 or j[0].__name__ in sys.argv[2:]], 1)
