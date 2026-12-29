"""Döşenebilir yardımcı dokular: deniz dalgası normali, duman gürültüsü. blender -b -P Art/patterns.py -- <çıktı klasörü>"""
import bpy, sys, os
import numpy as np
out = sys.argv[sys.argv.index("--") + 1]; os.makedirs(out, exist_ok=True); rng = np.random.default_rng(9)


def field(n, power, low, high, wind=None):
    """İstenen dalga boylarında, kenarları birleşen gürültü."""
    k = np.fft.fftfreq(n) * n; X, Y = np.meshgrid(k, k); r = np.hypot(X, Y); r[0, 0] = 1; amp = np.where((r >= low) & (r <= high), r ** -power, 0.)
    if wind is not None: amp *= .25 + np.abs(np.cos(np.arctan2(Y, X) - wind)) ** 2
    f = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * amp).real; return (f - f.mean()) / f.std()


def save(name, rgb):
    n = rgb.shape[0]; im = bpy.data.images.new(name, n, n, alpha=False); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.concatenate([rgb, np.ones((n, n, 1))], 2).astype(np.float32).ravel()); im.filepath_raw = os.path.join(os.path.abspath(out), name + ".png"); im.file_format = "PNG"; im.save(); print("CIKTI", name)


h = field(1024, 1.55, 3, 260, .5); gx, gy = (np.roll(h, 1, 1) - np.roll(h, -1, 1)), (np.roll(h, 1, 0) - np.roll(h, -1, 0)); k = .55 / np.hypot(gx, gy).std(); n = np.stack([gx * k, -gy * k, np.ones_like(h)], 2); n /= np.linalg.norm(n, axis=2)[..., None]; save("T_Waves_N", n * .5 + .5)
a, b, c = (np.clip(field(512, p, lo, 120) * .19 + .5, 0, 1) for p, lo in ((1.5, 2), (1.25, 4), (1.7, 1))); save("T_Noise", np.stack([a, b, c], 2))


def kilim(n=2048):
    """Kuşağın dokuması. Renkler ipliğe oturur, kenarlar dokumadaki gibi basamaklı. Yatay 16 cm, dikey kuşağın eni (7 cm)."""
    warp, weft = 128, 96; X, Y = np.meshgrid((np.arange(n) + .5) / n * warp, (np.arange(n) + .5) / n * weft); i, j = np.floor(X).astype(int), np.floor(Y).astype(int); a, b = X - i, Y - j; m = np.abs((j + .5) / weft - .5) * 2
    claret, mustard, turq, cream, dark = (np.array(c) for c in ((.30, .035, .045), (.62, .36, .045), (.02, .27, .27), (.66, .57, .40), (.09, .015, .02))); C = np.broadcast_to(claret, (n, n, 3)).copy()
    def paint(where, color): C[where] = color
    u, v = (i % 32) - 15.5, j - weft / 2 + .5; dia = np.abs(u) / 1.0 + np.abs(v) / .95
    paint(m < .40, dark); paint((m < .40) & (dia < 17.5), mustard); paint((m < .40) & (dia < 14.5), turq); paint((m < .40) & (dia < 8.5), cream); paint((m < .40) & (dia < 5.5), claret); w = ((i + 16) % 32) - 15.5; paint((m < .40) & (np.abs(w) + np.abs(np.abs(v) - 14) < 5), cream)
    paint((m >= .40) & (m < .45), mustard); paint((m >= .45) & (m < .48), dark); t = (i % 8); saw = (m - .48) / .22 * 8; paint((m >= .48) & (m < .70), turq); paint((m >= .48) & (m < .70) & (np.abs(t - 3.5) * 2 < 8 - saw), claret); paint((m >= .70) & (m < .74), cream); paint((m >= .74) & (m < .78), dark); paint((m >= .86) & (m < .91), mustard); paint((m >= .94), turq)
    over = (i + j) % 2; yarn = rng.normal(1, .10, (weft, 1))[j, 0] * rng.normal(1, .05, (weft, warp))[j, i]; round_y, round_x = np.sqrt(np.clip(1 - (2 * b - 1) ** 2, 0, 1)), np.sin(math.pi * np.clip(a, 0, 1)); h = round_y * (.55 + .45 * np.where(over, round_x, 1 - .8 * round_x)); fibre = np.repeat(rng.normal(0, 1, (n, n // 8)), 8, 1); h = h + .05 * fibre
    color = C * yarn[..., None] * (.50 + .55 * h)[..., None] * (1 + .05 * fibre)[..., None]; srgb = np.where(color <= .0031308, color * 12.92, 1.055 * np.clip(color, 1e-6, 1) ** (1 / 2.4) - .055); gx, gy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0); N = np.stack([-gx * 2.2, gy * 2.2, np.ones_like(h)], 2); N /= np.linalg.norm(N, axis=2)[..., None]
    return np.clip(srgb, 0, 1), N * .5 + .5, np.stack([np.clip(.35 + .7 * h, 0, 1), np.clip(.92 - .12 * h, 0, 1), np.zeros_like(h)], 2)


if "kusak" in sys.argv:
    import math
    for kind, rgb in zip("DNA", kilim()): save("T_kusak_" + kind, rgb)


def cloth(C, warp, weft, rib=.0, power=2.0):
    """Renk tablosundan (iplik başına) düz dokuma: ışık alan yuvarlak iplikler, iplik iplik ton farkı."""
    n = 2048; X, Y = np.meshgrid((np.arange(n) + .5) / n * warp, (np.arange(n) + .5) / n * weft); i, j = np.floor(X).astype(int), np.floor(Y).astype(int); a, b = X - i, Y - j; over = (i + j) % 2; ra, rb = np.sin(np.pi * a), np.sin(np.pi * b); h = np.where(over, ra ** .5 * (.62 + .38 * rb), rb ** .5 * (.62 + .38 * ra) * (1 - rib))
    tint = rng.normal(1, .055, warp)[i] * rng.normal(1, .045, weft)[j] * rng.normal(1, .04, (weft, warp))[j, i]; fibre = np.repeat(rng.normal(0, 1, (n // 8, n)), 8, 0) * over + np.repeat(rng.normal(0, 1, (n, n // 8)), 8, 1) * (1 - over); h = h + .045 * fibre
    color = C(i, j, over) * tint[..., None] * (.58 + .50 * h)[..., None]; srgb = np.where(color <= .0031308, color * 12.92, 1.055 * np.clip(color, 1e-6, 1) ** (1 / 2.4) - .055); gx, gy = np.roll(h, -1, 1) - np.roll(h, 1, 1), np.roll(h, -1, 0) - np.roll(h, 1, 0); N = np.stack([-gx * power, gy * power, np.ones_like(h)], 2); N /= np.linalg.norm(N, axis=2)[..., None]
    return np.clip(srgb, 0, 1), N * .5 + .5, np.stack([np.clip(.40 + .65 * h, 0, 1), np.clip(.94 - .10 * h, 0, 1), np.zeros_like(h)], 2)


def stripes():
    """Hoca'nın entarisi: krem pamuk üstüne boyuna ince kahve ve bordo çizgi. Bir döşeme 16 cm, 256 çözgü ipliği."""
    cream, brown, claret, sand = (np.array(c) for c in ((.66, .57, .41), (.115, .055, .025), (.235, .028, .036), (.45, .34, .20))); row = np.tile(cream, (256, 1))
    for at, wide, c in ((14, 3, brown), (20, 3, brown), (60, 2, sand), (64, 9, claret), (75, 2, sand), (112, 3, brown), (118, 3, brown), (156, 2, sand), (160, 4, claret), (166, 4, claret), (172, 2, sand), (208, 1, brown), (212, 1, brown), (216, 1, brown)): row[at:at + wide] = c
    return cloth(lambda i, j, over: np.where(over[..., None] > 0, row[i % 256], .55 * row[i % 256] + .45 * cream), 256, 256)


def brick():
    """Hoca'nın kuşağı: kiremit rengi, fitilli dokuma; iki kenarında krem ve koyu çizgi. Dikey yön kuşağın eni (18 cm)."""
    red, cream, dark = (np.array(c) for c in ((.36, .072, .026), (.60, .47, .28), (.10, .020, .012))); row = np.tile(red, (200, 1))
    for at, wide, c in ((6, 3, cream), (11, 5, dark), (18, 2, cream), (26, 1, dark), (173, 1, dark), (180, 2, cream), (184, 5, dark), (191, 3, cream)): row[at:at + wide] = c
    return cloth(lambda i, j, over: np.where(over[..., None] > 0, .8 * row[j % 200], row[j % 200]), 150, 200, -.25, 2.6)


if "hoca" in sys.argv:
    for name, made in (("cizgi", stripes()), ("kiremit", brick())):
        for kind, rgb in zip("DNA", made): save("T_%s_%s" % (name, kind), rgb)


# ---------- eşeğin heybesi, çulu ve kolanları: kök boya renkleri, basamaklı kilim desenleri
MADDER, INDIGO, CREAM, OCHRE, DARKW, GREEN = (np.array(c) for c in ((.33, .040, .028), (.028, .052, .125), (.62, .52, .36), (.52, .29, .055), (.052, .026, .018), (.055, .13, .075)))


def stack(i, base, *layers):
    """Hücre hücre boyar: katmanlar (maske, renk)."""
    C = np.broadcast_to(base, i.shape + (3,)).copy()
    for where, color in layers: C[where] = color
    return C


def saddlebag():
    """Heybenin bir gözü: ortada çengelli göbek, köşelerde yıldız, çevrede sandıklı bordür. Bütün doku bir göz (28 x 32 cm)."""
    n = 140
    def C(i, j, over):
        a, b = i - n / 2 + .5, j - n / 2 + .5; edge = np.minimum(np.minimum(i, n - 1 - i), np.minimum(j, n - 1 - j)); run = np.where(np.minimum(i, n - 1 - i) < np.minimum(j, n - 1 - j), j, i); d = np.floor(np.abs(a) / 2) + np.floor(np.abs(b) / 2); hook = (np.floor(np.abs(a) - np.abs(b)) % 8 < 4)
        tooth = np.abs(run % 10 - 4.5) < (edge - 5) * .55; c = np.minimum.reduce([np.abs(a - x) + np.abs(b - y) for x in (-35, 35) for y in (-35, 35)]); star = np.minimum(np.minimum.reduce([np.maximum(np.abs(a - x), np.abs(b - y)) for x in (-35, 35) for y in (-35, 35)]), c * .72)
        field = edge >= 19; return stack(i, MADDER, (edge < 4, DARKW), ((edge >= 4) & (edge < 14), INDIGO), ((edge >= 5) & (edge < 14) & tooth, CREAM), ((edge >= 14) & (edge < 16), OCHRE), ((edge >= 16) & (edge < 19), DARKW), (field & (d < 25) & hook, INDIGO), (field & (d < 21), DARKW), (field & (d < 20), CREAM), (field & (d < 17), MADDER), (field & (d < 16), INDIGO), (field & (d < 11), OCHRE), (field & (d < 9), DARKW), (field & (d < 8), GREEN), (field & (d < 5), CREAM), (field & (d < 2), MADDER),
                     (field & (star < 9), DARKW), (field & (star < 8), OCHRE), (field & (star < 5), INDIGO), (field & (star < 2), CREAM))
    return cloth(C, n, n, -.15, 2.4)


def rug():
    """Semerin altındaki çul: enine kuşaklar, zikzak ve küçük baklavalar. 48 x 48 cm, döşenir."""
    n = 192
    def C(i, j, over):
        r = j % 96; z = np.abs(i % 16 - 7.5); dia = np.abs(i % 24 - 11.5) + np.abs(r - 71.5); return stack(i, MADDER, ((r >= 22) & (r < 24), DARKW), ((r >= 24) & (r < 42), INDIGO), ((r >= 24) & (r < 42) & (np.abs(r - 28.5 - z * .9) < 1.8), CREAM), ((r >= 24) & (r < 42) & (np.abs(r - 33.5 - z * .9) < 1.5), OCHRE), ((r >= 42) & (r < 44), DARKW), ((r >= 44) & (r < 50), OCHRE), ((r >= 50) & (r < 52), DARKW), ((r >= 58) & (r < 60), CREAM),
                     ((r >= 60) & (r < 84), DARKW), ((r >= 60) & (r < 84) & (dia < 11), CREAM), ((r >= 60) & (r < 84) & (dia < 9), MADDER), ((r >= 60) & (r < 84) & (dia < 5), GREEN), ((r >= 60) & (r < 84) & (dia < 2), OCHRE), ((r >= 84) & (r < 86), CREAM))
    return cloth(C, n, n, -.2, 2.4)


def strap():
    """Dar kolon dokuması: ortada yan yana baklavalar, iki yanda çizgi. Eni dokunun boyu."""
    n = 48
    def C(i, j, over):
        m = np.abs(j - n / 2 + .5); dia = np.abs(i % 24 - 11.5) + m; return stack(i, MADDER, (m > 21, DARKW), ((m > 17) & (m <= 20), CREAM), ((m > 15) & (m <= 17), INDIGO), ((m <= 15) & (dia < 13), DARKW), ((m <= 15) & (dia < 12), CREAM), ((m <= 15) & (dia < 9), INDIGO), ((m <= 15) & (dia < 5), OCHRE), ((m <= 15) & (np.abs(i % 24 - 11.5) + np.abs(m - 13) > 21), OCHRE))
    return cloth(C, n, n, -.2, 2.6)


if "esek" in sys.argv:
    for name, made in (("heybe", saddlebag()), ("cul", rug()), ("kolan", strap())):
        for kind, rgb in zip("DNA", made): save("T_%s_%s" % (name, kind), rgb)


def warcloth():
    """Aşkar'ın eyer örtüsünün bir yanı: lacivert yün, üç kenarında altın çizgiler arasında sekiz köşeli yıldızlar. Yatay önden arkaya 80 cm, dikey sırttan eteğe 60 cm."""
    navy, gold, deep, worn = (np.array(c) for c in ((.018, .036, .098), (.50, .335, .115), (.009, .018, .050), (.030, .052, .120))); w, h, u = 400, 300, .2                      # bir iplik 2 mm
    def C(i, j, over):
        x, y = (i + .5) * u, (j + .5) * u; e = np.minimum(np.minimum(x, w * u - x), h * u - y); a, b = np.full(x.shape, 99.), np.full(x.shape, 99.); near = np.full(x.shape, 99.)
        for cx, cy in [(5.6 + k * (80 - 11.2) / 8, 60 - 5.6) for k in range(9)] + [(s, 60 - 5.6 - k * 8.3) for s in (5.6, 80 - 5.6) for k in range(1, 7)]:
            d = np.hypot(x - cx, y - cy); m = d < near; near = np.where(m, d, near); a = np.where(m, np.abs(x - cx), a); b = np.where(m, np.abs(y - cy), b)
        star = np.minimum(np.maximum(a, b), (a + b) / 2 ** .5) / 2.15; point = near < 3.4; heather = (np.sin(i * 1.7 + j * 2.9) + np.sin(i * .37 - j * .53)) > .9
        return stack(i, navy, (heather, worn), (e < .7, deep), ((e >= 1.2) & (e < 1.9), gold), ((e >= 9.2) & (e < 9.8), gold), (point & (star < 1), gold), (point & (star < .62), deep), (point & (star < .34), gold))
    return cloth(C, w, h, -.1, 2.2)


if "at" in sys.argv:
    for kind, rgb in zip("DNA", warcloth()): save("T_ortu_" + kind, rgb)