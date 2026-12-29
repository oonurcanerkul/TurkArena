"""Savaştan çıkmış yüzler: kesik, morluk, kurumuş ve taze kan, sıyrık, is, ter ve gözyaşı izi. Oyundaki yüz dokusunun kopyası boyanır.
<Blender>/5.3/python/bin/python.exe yerine Blender ile: blender -b --factory-startup -P Art/Film/yara.py -- <Saved/Fragman> <keloglan|hoca|battal>
Birim santimetre; sol taraf +X, ön +Y, yukarı +Z. Yerler burun ucuna göredir: gözler (±3.3, 3.9), ağız (0, -3.8). Çıktı: yara_BC, yara_N, yara_SRMF ve önden bakış bak.png.
Boyalar 2048 ızgarada hesaplanır, 4096 dokuya yumuşatılarak işlenir."""
import math
import os
import sys
import time
import bpy
import numpy as np

ROOT, WHO = sys.argv[sys.argv.index("--") + 1:][:2]; FOLDER = "%s/yuz_%s" % (ROOT, WHO); BEGIN = time.time(); N = 2048
to_linear = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
to_screen = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - .055)
ease = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))


def load(name):
    image = bpy.data.images.load("%s/%s.png" % (FOLDER, name)); image.colorspace_settings.name = "Non-Color"; w, h = image.size; px = np.empty(w * h * 4, np.float32); image.pixels.foreach_get(px); bpy.data.images.remove(image); return px.reshape(h, w, 4)[::-1].copy()


def save(name, px):
    h, w, _ = px.shape; image = bpy.data.images.new(name, w, h, alpha=True, float_buffer=False); image.colorspace_settings.name = "Non-Color"; image.alpha_mode = "CHANNEL_PACKED"; image.pixels.foreach_set(np.clip(px[::-1], 0, 1).astype(np.float32).ravel()); image.filepath_raw = "%s/%s.png" % (FOLDER, name); image.file_format = "PNG"; bpy.context.scene.render.image_settings.compression = 15; image.save(); bpy.data.images.remove(image)


raw = open(FOLDER + "/yuz.bin", "rb").read(); COUNT = int.from_bytes(raw[:4], "little"); P = np.frombuffer(raw, np.float32, 9 * COUNT, 4).reshape(COUNT, 3, 3); T = np.frombuffer(raw, np.float32, 6 * COUNT, 4 + 36 * COUNT).reshape(COUNT, 3, 2)
V = P.reshape(-1, 3); mid = V[np.abs(V[:, 0]) < 1.2]; tip = mid[mid[:, 1].argmax()]


def spread(size):
    """Her dokunun baş üzerindeki yeri."""
    where = np.full((size, size, 3), np.nan, np.float32); uv = T * size - .5
    for k in range(COUNT):
        a, b, c = uv[k]; lo = np.maximum(np.floor(uv[k].min(0)).astype(int) - 2, 0); hi = np.minimum(np.ceil(uv[k].max(0)).astype(int) + 3, size)
        if (hi <= lo).any(): continue
        X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(area) < 1e-9: continue
        v = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / area; w = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / area; u = 1 - v - w; pad = 2 / max(1., math.sqrt(abs(area))); inside = (u > -pad) & (v > -pad) & (w > -pad); core = (u >= 0) & (v >= 0) & (w >= 0); spot = where[lo[1]:hi[1], lo[0]:hi[0]]; put = core | (inside & np.isnan(spot[..., 0])); spot[put] = (u[..., None] * P[k][0] + v[..., None] * P[k][1] + w[..., None] * P[k][2])[put]
    return where


BLOCK = np.random.default_rng(77).random((64, 64, 64), np.float32)


def grain(p, size, seed):
    """Üç boyutlu yumuşak gürültü, 0-1."""
    q = p / size + seed * 7.31; i = np.floor(q).astype(np.int32); f = (q - i).astype(np.float32); f = f * f * (3 - 2 * f); a, b = i & 63, (i + 1) & 63; mix = lambda s, t, k: s + (t - s) * k; at = lambda x, y, z: BLOCK[x[:, 0], y[:, 1], z[:, 2]]
    return mix(mix(mix(at(a, a, a), at(b, a, a), f[:, 0]), mix(at(a, b, a), at(b, b, a), f[:, 0]), f[:, 1]), mix(mix(at(a, a, b), at(b, a, b), f[:, 0]), mix(at(a, b, b), at(b, b, b), f[:, 0]), f[:, 1]), f[:, 2])


def cloud(p, size, seed, octaves=4):
    """Kat kat gürültü; ortalaması .5, kontrastı açılmış."""
    total, weight, w = 0., 0., 1.
    for k in range(octaves): total = total + w * grain(p, size / 2 ** k, seed + k); weight += w; w *= .55
    return np.clip((total / weight - .5) * 1.75 + .5, 0, 1)


LAYERS = ("blood", "wet", "cut", "lip", "bruise", "yellow", "soot", "raw", "clean", "tear")


class Skin:
    """Noktalar burun ucuna göre (sola, öne, yukarı); yalnız dolu dokular tutulur. Boyalar katman katman birikir."""
    def __init__(self, p):
        self.on = ~np.isnan(p[..., 0]); self.q = (p[self.on] - tip).astype(np.float32); self.x, self.y, self.z = self.q.T; self.front = (self.y > -9.5).astype(np.float32); self.fine, self.mid, self.big = cloud(self.q, .22, 5, 3), cloud(self.q, .8, 6), cloud(self.q, 2.6, 7)
        for name in LAYERS: setattr(self, name, np.zeros(len(self.x), np.float32))

    def near(self, pts, pad):
        a = np.array(pts, float); return np.flatnonzero((self.x > a[:, 0].min() - pad) & (self.x < a[:, 0].max() + pad) & (self.z > a[:, 1].min() - pad) & (self.z < a[:, 1].max() + pad) & (self.front > 0))

    def lay(self, name, at, value): layer = getattr(self, name); layer[at] = np.maximum(layer[at], value)

    def line(self, pts, at, wobble=.10):
        """Önden bakışta kırık çizgiye uzaklık (cm) ve çizgi boyunca yer (0-1)."""
        best = np.full(len(at), 99., np.float32); along = np.zeros_like(best); pts = np.array(pts, float); total = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum(); gone = 0.; wx = self.x[at] + wobble * (self.mid[at] - .5) * 1.6 + wobble * .5 * (self.fine[at] - .5); wz = self.z[at] + wobble * (self.big[at] - .5)
        for a, b in zip(pts, pts[1:]): d = b - a; L = max(1e-6, np.linalg.norm(d)); k = np.clip(((wx - a[0]) * d[0] + (wz - a[1]) * d[1]) / L ** 2, 0, 1); far = np.hypot(wx - a[0] - d[0] * k, wz - a[1] - d[1] * k); closer = far < best; best[closer] = far[closer]; along[closer] = ((gone + k * L) / total)[closer]; gone += L
        return best, along

    def gash(self, pts, wide=.11, power=1.):
        """Kesik: açık et, kalkmış kenar, çevresinde pıhtı ve kızarıklık."""
        at = self.near(pts, 1.6); d, k = self.line(pts, at, .14); taper = np.clip(4 * k * (1 - k) + .10, 0, 1) ** .6 * (.65 + .7 * self.mid[at]); r = d / wide; self.lay("cut", at, np.exp(-(r / taper) ** 2) * power); self.lay("lip", at, np.exp(-((r / taper - 1.8) / .7) ** 2) * power); self.lay("raw", at, np.exp(-(r / 6.) ** 2) * .85 * power); self.lay("blood", at, ease((1.45 - r / (1.4 + 3.4 * self.fine[at] * self.mid[at] * 2)) / .9) * power)

    def run(self, pts, wide=.09, seed=0, fresh=1.):
        """Yerçekimiyle inen kan: verilen yolu kıvrılarak izler, yer yer incelir, kopar, ucunda damla toplanır."""
        rng = np.random.default_rng(seed); a = np.array(pts, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]); n = max(6, int(s[-1] / .28)); t = np.linspace(0, s[-1], n); bend = np.convolve(rng.normal(0, .085, n + 4), np.ones(5) / 2.2, "valid"); path = np.stack([np.interp(t, s, a[:, 0]) + bend, np.interp(t, s, a[:, 1])], 1); at = self.near(path, .7); d, k = self.line(path, at, .07); thin = np.interp(k, np.linspace(0, 1, 14), rng.uniform(.55, 1.15, 14)); size = wide * thin * (1.25 - .55 * k) + wide * 1.05 * np.exp(-((k - .985) / .035) ** 2); m = ease((1.12 - d / size) / .45); gap = ease((self.mid[at] + .9 * (1 - k) - .42) / .22); m = m * np.maximum(gap, (k > .9)); edge = np.exp(-((d / size - .95) / .22) ** 2) * gap
        self.lay("blood", at, m * (.78 + .22 * self.fine[at]) + 0 * edge); self.lay("wet", at, m * fresh * ease((1. - d / size) / .5)); self.lay("raw", at, np.exp(-(d / (size * 2.6)) ** 2) * .30)

    def spatter(self, x, z, r, n, seed):
        """Sıçramış kan damlaları."""
        rng = np.random.default_rng(seed)
        for _ in range(n):
            a, far = rng.uniform(0, 6.28), r * rng.random() ** .7; cx, cz, size = x + far * math.cos(a), z + far * math.sin(a), .025 + .085 * rng.random() ** 3; at = self.near([(cx, cz)], size * 3); d = np.hypot(self.x[at] - cx, (self.z[at] - cz) * rng.uniform(.6, 1.)) / size; m = ease((1.25 - d) / .4); self.lay("blood", at, m); self.lay("wet", at, m * .5)

    def turned(self, x, z, rx, rz, turn):
        at = self.near([(x, z)], max(rx, rz) * 2.3); a = math.radians(turn); dx, dz = self.x[at] - x, self.z[at] - z; u, v = dx * math.cos(a) + dz * math.sin(a), -dx * math.sin(a) + dz * math.cos(a); return at, u, v, np.exp(-(u / rx) ** 2 - (v / rz) ** 2)

    def smear(self, x, z, rx, rz, power, seed, turn=0.):
        """Elle silinmiş kan: parmak yönünde uzayan izler."""
        at, u, v, m = self.turned(x, z, rx, rz, turn); streak = cloud(np.stack([u * .16, v * 1.5, 0 * u], -1), .5, seed); self.lay("blood", at, m * ease((streak - .40) / .35) * power * (.6 + .5 * self.fine[at]))

    def swell(self, x, z, rx, rz, power, old=.4):
        """Morluk: ortası mor, kenarı sararmış."""
        at = self.near([(x, z)], max(rx, rz) * 1.8); d = np.hypot((self.x[at] - x) / rx, (self.z[at] - z) / rz) + .5 * (self.big[at] - .5) + .25 * (self.mid[at] - .5); self.lay("bruise", at, ease((1.2 - d) / .95) * power * (.6 + .6 * self.mid[at])); self.lay("yellow", at, np.exp(-((d - 1.2) / .28) ** 2) * old * power)

    def graze(self, x, z, rx, rz, turn, power, seed):
        """Yere sürtülmüş deri: ince paralel çizikler."""
        at, u, v, m = self.turned(x, z, rx, rz, turn); lines = cloud(np.stack([u * .10, v * 2.4, 0 * u], -1), .40, seed, 3); self.lay("raw", at, m * .8 * power); self.lay("blood", at, m * ease((lines - .60) / .18) * .75 * power); self.lay("lip", at, m * ease((lines - .5) / .1) * .25 * power)

    def grime(self, power, seed=9):
        """İs ve toz: alında, şakakta, yanak çukurunda, boyunda birikir; gözeneklere oturur."""
        q = self.q + 1.3 * np.stack([self.big, self.mid, cloud(self.q, 3., seed + 9)], -1) * 2; n = cloud(q * np.array([1., 1., .8], np.float32), 4.6, seed, 5); hollow = .30 * ease((np.abs(self.x) - 3.6) / 3.) + .28 * ease((self.z - 6.5) / 4.) + .34 * ease((-self.z - 6.) / 3.) + .22 * np.exp(-((np.abs(self.x) - 1.7) / .7) ** 2 - ((self.z + .6) / 1.5) ** 2); self.lay("soot", slice(None), np.clip(ease((n + hollow - .46) / .50), 0, 1) * (.55 + .45 * self.fine) * power)

    def cry(self, side, down, wide=.30, seed=3):
        """Gözyaşı isin içinden yol açar: temiz, ıslak iz."""
        rng = np.random.default_rng(seed); path = [(side * 2.6, 3.0), (side * 2.5, 1.6), (side * (2.9 + rng.uniform(-.2, .3)), 0.), (side * 3.1, -1.8), (side * 2.9, -1.8 - down)]; at = self.near(path, .9); d, k = self.line(path, at, .16); w = wide * (1.1 - .5 * k); self.lay("clean", at, ease((1.4 - d / w) / .9)); self.lay("tear", at, ease((.62 - d / w) / .30) * (1 - .6 * k))


def wounds(s):
    """Her yüzün hikâyesi farklıdır; sakal ve bıyık altına yara konmaz, kan göz çukurunu dolanır."""
    if WHO == "keloglan":                                                                  # genç yüz, kel kafa: alnı yarılmış, sol gözü morarmış, dudağı patlak, ağlamış
        s.gash([(-1.3, 9.7), (-2.0, 8.7), (-2.3, 7.7), (-3.2, 6.9)], .13); s.run([(-2.3, 7.7), (-1.9, 6.2), (-1.35, 4.8), (-1.3, 3.2), (-1.75, 1.3), (-2.35, -.6), (-2.6, -1.9)], .115, 3); s.run([(-3.2, 6.9), (-4.6, 6.1), (-5.5, 4.6), (-5.6, 2.4), (-5.2, .2), (-4.9, -2.2), (-4.3, -4.4), (-4.0, -5.9)], .135, 4); s.run([(-2.8, 7.2), (-3.0, 6.3), (-3.3, 5.7)], .08, 5)
        s.gash([(4.1, 1.5), (5.0, .7), (5.6, -.4)], .085, .9); s.run([(5.0, .7), (4.9, -.7), (4.7, -2.0)], .075, 6); s.swell(3.4, 3.7, 2.1, 1.5, .95); s.swell(4.5, 1.2, 1.9, 1.5, .6); s.gash([(1.0, -2.9), (1.2, -3.4), (1.15, -4.0)], .09); s.run([(1.15, -4.0), (1.2, -5.2), (1.05, -6.6), (1.1, -7.6)], .085, 7); s.run([(-.5, -1.1), (-.75, -1.9), (-.8, -2.7)], .075, 8)
        s.graze(-4.7, .6, 1.8, 1.4, 28, .8, 21); s.smear(-4.0, 8.3, 2.0, 1.1, .75, 22, -35); s.graze(3.0, 9.6, 2.4, 1.1, -20, .7, 23); s.spatter(-2.5, 3., 4.5, 46, 31); s.grime(.85); s.cry(1, 1.8, .30, 3); s.cry(-1, .9, .26, 4)
    elif WHO == "hoca":                                                                    # yaşlı yüz: kaşı açılmış, burun kemeri çizik, elmacığı mor
        s.gash([(1.9, 6.5), (2.9, 6.8), (4.1, 6.5)], .12); s.run([(4.0, 6.5), (5.1, 5.6), (5.6, 4.1), (5.4, 2.0), (5.1, .3), (5.0, -1.0)], .125, 4); s.run([(2.0, 6.5), (1.5, 5.4), (1.35, 4.0), (1.6, 2.2), (2.1, .8)], .095, 3); s.gash([(-.6, 3.1), (.1, 2.7), (.8, 2.8)], .075, .9); s.run([(.3, 2.7), (.5, 1.9), (1.0, .9)], .065, 5); s.swell(-3.7, 1.7, 2.2, 1.7, .9, .6); s.swell(3.3, 3.7, 1.8, 1.3, .6); s.graze(-4.2, 1.4, 1.7, 1.2, 15, .85, 21); s.gash([(-3.5, 8.4), (-2.5, 7.8), (-2.0, 7.0)], .095, .9); s.run([(-3.3, 8.3), (-4.7, 7.0), (-5.6, 5.2), (-5.7, 3.4)], .09, 6); s.smear(3.6, 8.3, 2.2, 1.0, .6, 22, 25); s.spatter(1.5, 3., 5., 38, 31); s.grime(.95); s.cry(-1, .2, .24, 5)
    elif WHO == "attila":                                                                  # bozkır savaşçısı: alnından kaşına yatık kesik, elmacığı yarık, burnu kanlı
        s.gash([(3.9, 8.9), (3.0, 7.9), (2.4, 6.9), (2.2, 6.1)], .13); s.run([(2.3, 6.4), (3.4, 5.6), (4.9, 4.8), (5.5, 3.1), (5.4, 1.0), (5.1, -.9)], .13, 3); s.run([(3.0, 7.9), (1.7, 6.6), (1.3, 5.0), (1.2, 3.4), (1.6, 1.6)], .09, 4)
        s.gash([(-3.1, 2.3), (-4.0, 1.7), (-4.8, .7)], .12); s.run([(-4.0, 1.7), (-4.2, .3), (-4.4, -1.2)], .105, 5); s.run([(-4.7, .8), (-5.2, -.7), (-5.1, -2.2)], .08, 6); s.swell(-3.5, 1.9, 2.0, 1.5, .85); s.swell(3.2, 4.4, 1.9, 1.3, .7)
        s.run([(.55, -1.0), (.8, -1.7), (.85, -2.4)], .085, 7); s.graze(-3.0, 8.6, 2.3, 1.1, 18, .8, 21); s.smear(4.2, 1.2, 2.2, 1.1, .65, 22, -28); s.spatter(-1.5, 4., 5., 52, 31); s.grime(1.); s.cry(-1, .15, .22, 5)
    else:                                                                                  # savaşçı: kaştan elmacığa derin kesik, burnu kırık, alnı kanlı
        s.gash([(-2.0, 7.4), (-2.6, 6.4), (-2.95, 5.6)], .12); s.gash([(-3.5, 2.2), (-3.9, 1.1), (-4.1, .1)], .13); s.run([(-3.9, 1.0), (-4.2, -.3), (-4.3, -1.6)], .11, 3); s.run([(-2.2, 7.1), (-1.6, 5.9), (-1.3, 4.4), (-1.4, 2.8), (-1.9, 1.2), (-2.3, .1)], .10, 4); s.gash([(1.4, 9.4), (2.6, 8.9), (3.9, 9.0)], .12); s.run([(3.8, 9.0), (5.0, 7.4), (5.6, 5.4), (5.7, 3.0), (5.4, .8), (5.2, -.8)], .135, 6); s.run([(2.2, 9.0), (2.0, 7.6), (2.1, 6.7)], .085, 5)
        s.swell(0, 2.6, 1.5, 1.7, .8); s.swell(-3.3, 3.7, 2.0, 1.4, .8); s.run([(-.6, -1.0), (-.8, -1.7), (-.85, -2.3)], .085, 7); s.run([(.55, -1.0), (.7, -1.6)], .07, 8); s.graze(4.4, 1.2, 1.7, 1.6, -30, .85, 21); s.smear(3.8, 7.3, 2.5, 1.1, .7, 22, 20); s.spatter(1., 4., 5.5, 60, 31); s.grime(1.); s.cry(1, .2, .22, 5)
    s.soot *= 1 - .88 * s.clean


p = spread(N); s = Skin(p); wounds(s); sweat = ease((cloud(s.q, .34, 31, 2) - .70) / .12) * ease((s.z - 2.) / 4.) * s.front * (1 - np.clip(s.soot, 0, 1))


def full(value, size):
    """2048 katman -> istenen doku boyu, yumuşak geçişle."""
    g = np.zeros((N, N), np.float32); g[s.on] = value
    while g.shape[0] < size: n = g.shape[0]; e = np.pad(g, 1, mode="edge"); a, up, le, dg = e[1:-1, 1:-1], None, None, None; out = np.empty((2 * n, 2 * n), np.float32); out[0::2, 0::2] = (9 * a + 3 * e[:-2, 1:-1] + 3 * e[1:-1, :-2] + e[:-2, :-2]) / 16; out[0::2, 1::2] = (9 * a + 3 * e[:-2, 1:-1] + 3 * e[1:-1, 2:] + e[:-2, 2:]) / 16; out[1::2, 0::2] = (9 * a + 3 * e[2:, 1:-1] + 3 * e[1:-1, :-2] + e[2:, :-2]) / 16; out[1::2, 1::2] = (9 * a + 3 * e[2:, 1:-1] + 3 * e[1:-1, 2:] + e[2:, 2:]) / 16; g = out
    return g if g.shape[0] == size else g[::g.shape[0] // size, ::g.shape[0] // size]


print("KATMAN", WHO, round(time.time() - BEGIN, 1), flush=True)
# ---------- renk
color = load("BC"); size = color.shape[0]; lin = to_linear(color[..., :3]).astype(np.float32); K = {n: np.clip(full(getattr(s, n), size), 0, 1) for n in LAYERS}; fine = full(s.fine, size); mixin = lambda a, b, k: a + (np.array(b, np.float32) - a) * np.clip(k, 0, 1)[..., None]; tone = lambda c, k: 1 + (np.array(c, np.float32) - 1) * k[..., None]
lin *= tone((1.02, .62, .58), K["raw"]) * tone((.46, .30, .48), K["bruise"]) * tone((.92, .84, .50), K["yellow"]) * tone((.62, .60, .58), K["soot"]); lin = mixin(lin, (.030, .025, .021), K["soot"] * .50); dry = np.clip(K["blood"] - .3 * K["wet"], 0, 1)
lin = mixin(lin, (.050, .0085, .0060), ease(dry / .8) * (.62 + .36 * fine)); lin = mixin(lin, (.072, .0045, .0040), ease(K["wet"] / .8) * .93); lin = mixin(lin, (.034, .0030, .0030), K["cut"] * .97); color[..., :3] = to_screen(np.maximum(lin, 0)); save("yara_BC", color)
# ---------- önden bakış
step = .03; W, H = int(20 / step), int(26 / step); small = color[size // N // 2::size // N, size // N // 2::size // N, :3][s.on]; f = np.flatnonzero(s.y > -10.5); u, v = ((s.x[f] + 10) / step).astype(int), ((14 - s.z[f]) / step).astype(int); ok = (u >= 0) & (u < W) & (v >= 0) & (v < H); order = np.argsort(s.y[f][ok]); view = np.zeros((H, W, 4), np.float32); view[..., 3] = 1; view[v[ok][order], u[ok][order], :3] = small[f][ok][order]; save("bak", view)
# ---------- kabartı ve parlaklık
bump = load("N"); size = bump.shape[0]; near = np.linalg.norm(np.diff(p, axis=1), axis=-1); cm = float(np.nanmedian(near[(near < .2) & (near > 0)])) * N / size; high = full(-.060 * s.cut + .034 * s.lip + .012 * ease(s.wet / .7) + .009 * ease(s.blood / .8) * s.fine + .006 * s.tear, size); gy, gx = np.gradient(high); n = bump[..., :3] * 2 - 1
if bump[..., 2].max() < .1: n[..., 2] = np.sqrt(np.maximum(0, 1 - n[..., 0] ** 2 - n[..., 1] ** 2))
n[..., 0] -= gx / cm; n[..., 1] -= gy / cm; n /= np.maximum(1e-4, np.linalg.norm(n, axis=-1, keepdims=True)); touched = np.abs(high) > 1e-5; bump[..., :3][touched] = (n * .5 + .5)[touched]; save("yara_N", bump)
shine = load("SRMF"); size = shine.shape[0]; go = lambda a, b, k: a + (b - a) * k; soot, blood, wet, cut, tear = (np.clip(full(k, size), 0, 1) for k in (s.soot, np.clip(s.blood - .35 * s.wet, 0, 1), s.wet, s.cut, s.tear)); rough = shine[..., 1]; rough = go(rough, .80, soot * .75); rough = go(rough, .55, ease(blood / .75)); rough = go(rough, .22, np.maximum(ease(wet / .7), cut)); rough = go(rough, .16, tear); shine[..., 1] = go(rough, .24, full(sweat, size) * .7); save("yara_SRMF", shine)
print("YARA", WHO, "doku", color.shape[0], bump.shape[0], shine.shape[0], "kan %.3f is %.3f morluk %.3f, %.0f sn" % (*(float(k[s.front > 0].mean()) for k in (s.blood, s.soot, s.bruise)), time.time() - BEGIN), flush=True)
