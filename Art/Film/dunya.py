"""Üç yıkık evrenin ve finalin modelleri. blender -b --factory-startup -P Art/Film/dunya.py -- <çıktı klasörü> <ad> [ad...]
Ölçü metre, Unreal düzeni (X ileri, Y sağ, Z yukarı). Dövüşçü başlangıç noktasında +X'e bakar; solu -Y."""
import math
import os
import sys
import bpy
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from stonekit import *

step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
unit = lambda v: np.asarray(v, float) / max(1e-9, np.linalg.norm(v))
TABLE = np.random.default_rng(5).random((256, 256))


def noise2(x, y, size, seed=0):
    x, y = np.asarray(x, float) / size + seed * 17.3, np.asarray(y, float) / size + seed * 9.7; i, j = np.floor(x).astype(int), np.floor(y).astype(int); f, g = x - i, y - j; f, g = f * f * (3 - 2 * f), g * g * (3 - 2 * g); at = lambda a, b: TABLE[a & 255, b & 255]; return (at(i, j) * (1 - f) + at(i + 1, j) * f) * (1 - g) + (at(i, j + 1) * (1 - f) + at(i + 1, j + 1) * f) * g


def fbm(x, y, size, seed=0, octaves=5): return sum(.5 ** k * (noise2(x, y, size / 2 ** k, seed + k) - .5) for k in range(octaves))


# ---------- zemin
def ground(name, folder, shape, half=60., n=1000, slot="toprak"):
    """shape(x, y) -> yükseklik; ortası sık, dışı seyrek ızgara. Köşe rengi: R ton, G ıslaklık, B kuytu."""
    big = Big(name); u = np.linspace(-1, 1, n); a = half * (.10 * u + .90 * np.sign(u) * np.abs(u) ** 2.6); X, Y = np.meshgrid(a, a, indexing="ij"); Z = shape(X, Y); low = sum(np.roll(Z, (i, j), (0, 1)) for i, j in ((3, 0), (-3, 0), (0, 3), (0, -3))) / 4 - Z; wet = np.clip(.5 + 9 * low + 1.2 * fbm(X, Y, 3.1, 41), 0, 1); shade = np.clip(1 - 7 * np.maximum(low, 0), .35, 1); tone = np.clip(.5 + 1.1 * fbm(X, Y, 1.7, 44), 0, 1)
    sheet(big, slot, np.stack([X, Y, Z], -1), 1., np.stack([tone, wet, shade], -1), np.stack([X, Y], -1) / 2.4); big.export(folder)


def clods(x, y, seed): return .030 * np.abs(fbm(x, y, .35, seed)) * 2 + .055 * fbm(x, y, 1.1, seed + 3) + .012 * fbm(x, y, .09, seed + 5, 3)
def calm(x, y, r=1.1, far=3.4): return step(r, far, np.hypot(x, y))


def koy_yer(x, y):
    r = np.hypot(x, y); ruts = sum(-.07 * np.exp(-((y - c - 1.1 * np.sin(x * .13 + 1)) / .16) ** 2) + .035 * np.exp(-((np.abs(y - c - 1.1 * np.sin(x * .13 + 1)) - .26) / .12) ** 2) for c in (2.6, 4.1)); return clods(x, y, 3) * (.35 + .65 * calm(x, y)) + ruts * calm(x, y, 1.5, 3) + .5 * fbm(x, y, 9., 11) * calm(x, y, 3., 9.) + 2.6 * step(26, 60, r) * (.55 + fbm(x, y, 17., 14)) - .006


def gol_yer(x, y):
    shore = .62 + .30 * np.sin(y * .55 + .6) * step(.8, 3, np.abs(y)) + .8 * fbm(x * 0, y, 4., 21) * step(1., 4., np.abs(y)); d = x - shore; far = np.where(d > 0, -.34 * step(0, 1.6, d) - 1.6 * step(1.2, 14, d), 0); back = .35 * step(2, 12, -x) + 2.2 * step(14, 55, -x) * (.6 + fbm(x, y, 15., 24)); return clods(x, y, 23) * (.30 + .70 * calm(x, y)) * np.where(d > 0, .55, 1.) + far + back - .006


def sur_yer(x, y):
    r = np.hypot(x, y); holes = sum(-dep * np.exp(-(np.hypot(x - a, y - b) / w) ** 2) + dep * .45 * np.exp(-((np.hypot(x - a, y - b) - w * 1.35) / (w * .4)) ** 2) for a, b, w, dep in ((-5.5, 4.2, 1.3, .5), (3.8, -5., 1.6, .6), (6.5, 3.4, 1.2, .45), (-3.4, -6.4, 1.1, .4))); return clods(x, y, 33) * (.35 + .65 * calm(x, y)) + holes + .4 * fbm(x, y, 7., 31) * calm(x, y, 3., 8.) + 1.3 * np.exp(-((x + 10.5) / 2.6) ** 2) * np.exp(-((y - .3) / 4.2) ** 2) - .006


# ---------- taş ve kereste
def rock(big, mat, at, size, rng, seg=14, C=None, turn=None):
    """Kırık taş bloğu: köşeleri yontulmuş, yüzeyi pürüzlü."""
    a, b = np.meshgrid(np.linspace(0, math.pi, seg), np.linspace(0, 2 * math.pi, seg * 2 + 1), indexing="ij"); d = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], -1); p = 5.; r = (np.abs(d) ** p).sum(-1) ** (-1 / p);
    for _ in range(7): n = unit(rng.normal(size=3)); cut = rng.uniform(.72, 1.0); k = d @ n; r = np.where(k > .05, np.minimum(r, cut / np.maximum(k, .05)), r)
    r = r * (1 + .10 * (noise2(b * 2.1 + 3, a * 3.3, .7, int(rng.integers(90))) - .5)); r[:, -1] = r[:, 0]; q = turn if turn is not None else np.linalg.qr(rng.normal(size=(3, 3)))[0] if rng.random() < .7 else np.eye(3); P = (d * r[..., None] * np.asarray(size) / 2) @ q + at; sheet(big, mat, P[:, ::-1], 1.1, np.broadcast_to([rng.random(), .4, .9], P.shape) if C is None else C)


def beam(big, mat, a, b, w, rng, seg=10, n=22, rough=.10, point=0.):
    """Yanmış kiriş: köşeli gövde, çatlak yüzey, ucu yenmiş."""
    a, b = np.asarray(a, float), np.asarray(b, float); t = np.linspace(0, 1, n); axis = unit(b - a); side = unit(np.cross(axis, UP) if abs(axis[2]) < .95 else np.array([1., 0, 0])); up = np.cross(side, axis); bend = rng.normal(0, .010, 2) * np.linalg.norm(b - a); C = a + (b - a) * t[:, None] + np.sin(t * math.pi)[:, None] * (side * bend[0] + up * bend[1]); th = np.linspace(0, 2 * math.pi, seg * 2 + 1); shape = (np.abs(np.cos(th)) ** 6 + np.abs(np.sin(th)) ** 6) ** (-1 / 6); R = w / 2 * shape * (1 + rough * (noise2(t[:, None] * 40, th[None] * 2, 1.3, int(rng.integers(90))) - .5) * 2); end = 1 - step(1 - .05 - point * .22, 1, t) * (.30 + .55 * point) * (.6 + .8 * noise2(t * 30, 0 * t, 1., int(rng.integers(90)))); R = R * end[:, None]; R[:, -1] = R[:, 0]; P = C[:, None] + R[..., None] * (np.cos(th)[None, :, None] * side + np.sin(th)[None, :, None] * up)
    sheet(big, mat, P[:, ::-1], .9, np.broadcast_to([rng.random(), .3, .9], P.shape))
    for k, way in ((0, 1), (n - 1, -1)): ring = P[k, :-1]; m = len(ring); big.add(mat, np.concatenate([[ring.mean(0)], ring]), [(0, 1 + (j + 1) % m, 1 + j)[::way] for j in range(m)], np.zeros((m + 1, 2)), [.2, .3, .6], False)


def house(seed, folder):
    """Yanmış köy evi: yıkık taş duvar, ayakta kalan direkler, çökmüş çatı. Kapısı +X'e bakar."""
    rng = np.random.default_rng(seed); big = Big("KoyEv%d" % (seed % 10)); w, d = rng.uniform(5.4, 7.2), rng.uniform(5., 6.2); corners = [(d / 2, -w / 2), (d / 2, w / 2), (-d / 2, w / 2), (-d / 2, -w / 2)]
    for k in range(4):
        a, b = np.array(corners[k]), np.array(corners[(k + 1) % 4]); L = np.linalg.norm(b - a); run = (b - a) / L; out = np.array([run[1], -run[0]]); z = 0.
        while z < 3.0:
            tall = rng.uniform(.13, .25); s = -.12
            while s < L + .1:
                long = rng.uniform(.16, .50); m = s + long / 2; top = 1.15 + 1.9 * noise2(m + k * 9.1, 0, 1.7, seed) + .5 * (abs(m - L / 2) > L / 2 - .7); door = k == 0 and abs(m - L * .42) < .62 and z < 2.; hole = k in (1, 3) and abs(m - L * .5) < .42 and .9 < z < 1.9
                if z + tall / 2 < top and not door and not hole: p = a + run * m + out * rng.normal(0, .018); turn = math.atan2(run[1], run[0]) + rng.normal(0, .03); M = np.array([[math.cos(turn), math.sin(turn), 0], [-math.sin(turn), math.cos(turn), 0], [0, 0, 1]]); rock(big, ["film_tas_a", "film_tas_b"][rng.integers(2)], (p[0], p[1], z + tall / 2 + rng.normal(0, .008)), (long * 1.10, .50 + rng.normal(0, .06), tall * 1.12), rng, 7, None, M @ np.linalg.qr(np.eye(3) + rng.normal(0, .035, (3, 3)))[0] * np.sign(1.))
                s += long
            z += tall
    for x, y in corners + [(d / 2, 0.), (-d / 2, 0.), (0., w / 2), (0., -w / 2)]:
        if rng.random() < .8: h = rng.uniform(2.6, 4.3); beam(big, "film_komur", (x * .96, y * .96, 0), (x * .96 + rng.normal(0, .12), y * .96 + rng.normal(0, .12), h), rng.uniform(.17, .23), rng, point=.25)
    for y in np.linspace(-w / 2, w / 2, 7):                                                # çatı makasları: kimi ayakta, kimi içeri düşmüş
        up = rng.random(); ridge = 4.5 + rng.normal(0, .2)
        if up < .45: beam(big, "film_komur", (-d / 2 - .4, y, 2.75), (rng.uniform(-.4, .5), y + rng.normal(0, .25), ridge), .14, rng, point=.35)
        if .3 < up: beam(big, "film_komur", (d / 2 + rng.uniform(-.6, .5), y + rng.normal(0, .4), rng.uniform(1.6, 2.8)), (rng.uniform(-1.6, .4), y + rng.normal(0, .9), rng.uniform(.15, .8)), .13, rng, point=.35)
    for _ in range(3): y = rng.uniform(-w / 2, w / 2); beam(big, "film_komur", (-d / 2, y, rng.uniform(2.4, 3)), (d / 2 * rng.uniform(.3, 1), y + rng.normal(0, .6), rng.uniform(1.4, 3)), .19, rng, point=.3)
    for _ in range(46): x, y = rng.uniform(-d / 2 - 1.2, d / 2 + 1.4), rng.uniform(-w / 2 - 1.2, w / 2 + 1.2); s = rng.uniform(.10, .42); rock(big, "film_tas_a", (x, y, s * .22), (s * 1.4, s, s * .8), rng, 9)
    for _ in range(16): x, y, t = rng.uniform(-d / 2, d / 2 + 1.6), rng.uniform(-w / 2 - .8, w / 2 + .8), rng.uniform(0, 6.28); L = rng.uniform(.6, 2.2); beam(big, "film_komur", (x, y, .06), (x + L * math.cos(t), y + L * math.sin(t), rng.uniform(.05, .5)), rng.uniform(.06, .13), rng, 7, 12, point=.4)
    big.export(folder)


def tree(seed, folder):
    """Yanmış, yapraksız ağaç."""
    rng = np.random.default_rng(seed); big = Big("KuruAgac%d" % (seed % 10))
    def grow(p, d, L, r, depth):
        n = 9 if depth > 1 else 16; pts, q, way = [p], np.array(p, float), unit(d)
        for i in range(n): way = unit(way + rng.normal(0, .13 + .05 * depth, 3) + UP * (.05 if depth else .10) * (1 if depth < 3 else -1)); q = q + way * L / n; pts.append(q.copy())
        pts = np.array(pts); t = np.linspace(0, 1, n + 1); rad = r * (1 - .62 * t); rad = rad * (1 + .55 * np.exp(-t * 9) * (depth == 0)); tube(big, "film_komur", pts, rad, 12 if depth < 2 else 6, .7, C=[rng.random(), .3, .9])
        if depth < 4:
            for k in range([6, 5, 4, 3][depth]): at = rng.uniform(.30 if depth else .38, 1.); i = int(at * n); axis = unit(pts[min(n, i + 1)] - pts[max(0, i - 1)]); side = unit(np.cross(axis, rng.normal(size=3))); grow(pts[i], axis * rng.uniform(.45, .9) + side * rng.uniform(.7, 1.1), L * rng.uniform(.38, .62), max(.004, r * (1 - .62 * at) * rng.uniform(.45, .68)), depth + 1)
    grow((0, 0, -.2), (rng.normal(0, .1), rng.normal(0, .1), 1), rng.uniform(5., 6.5), rng.uniform(.17, .24), 0); big.export(folder)


def fence(folder):
    rng = np.random.default_rng(8); big = Big("KirikCit"); ys = np.arange(-5, 5.1, 1.55)
    for y in ys: lean = rng.normal(0, .16, 2); h = rng.uniform(.6, 1.35); beam(big, "film_komur", (0, y, -.25), (lean[0], y + lean[1], h), .11, rng, 8, 14, point=.3)
    for a, b in zip(ys, ys[1:]):
        for z in (.45, .92):
            if rng.random() < .72: down = rng.random() < .4; beam(big, "film_komur", (.05, a - .15, z), (.05 + rng.normal(0, .2), b + .15 if not down else b - .3, .06 if down else z + rng.normal(0, .06)), .07, rng, 7, 14, point=.3)
    big.export(folder)


def reeds(folder):
    """Yanık saz öbeği."""
    rng = np.random.default_rng(18); big = Big("YanikSaz")
    for _ in range(90): a, r = rng.uniform(0, 6.28), .55 * rng.random() ** .6; p = np.array([r * math.cos(a), r * math.sin(a), -.15]); h = rng.uniform(.5, 1.6); lean = rng.normal(0, .28, 2); snap = rng.random() < .35; t = np.linspace(0, 1, 9); P = p + np.stack([lean[0] * t ** 2 * h, lean[1] * t ** 2 * h, h * t], -1); (snap) and P.__setitem__((slice(5, None), 2), P[5, 2] - (t[5:] - t[5]) * h * .7); tube(big, "film_saz", P, .0052 * (1 - .75 * t), 5, .5, C=[rng.random(), .3, .9]); (rng.random() < .3 and not snap) and tube(big, "film_saz", P[-1] + np.linspace(-.06, .06, 5)[:, None] * UP, [.004, .013, .015, .013, .003], 7, .5, C=[.1, .5, .8])
    big.export(folder)


# ---------- sur
def wall(folder):
    """Yarılmış kale duvarı: x=-11'de, yüzü +X'e bakar; ortası çökmüş, iki yanda burç."""
    rng = np.random.default_rng(44); big = Big("SurDuvar"); mats = ["film_sur_a", "film_sur_b", "film_sur_c"]; X0 = -11.
    top = lambda y: np.minimum(11.4 + 0 * y, 2.0 + 1.35 * np.maximum(0, np.abs(y - .3) - 1.2) ** 1.22 + 2.4 * (noise2(y, y * 0, 1.5, 3) - .3))
    def course(place, L, limit, half=.21):
        """place(s, z) -> (nokta, yan, dış yön); sıra sıra taş."""
        C, T1, T2, N, A, H = [], [], [], [], [], []; z = 0.
        while z < 16.:
            s = -rng.uniform(0, .5)
            while s < L: long = rng.uniform(.52, 1.12); m = s + long / 2; p, side, out = place(m, z + half); (z + half < limit(m)) and [C.append(p), T1.append(side), T2.append(UP), N.append(out), A.append(long / 2 - .008), H.append(rng.normal(0, .02) + (rng.random() < .06) * -.07)]; s += long
            z += 2 * half
        C, T1, T2, N = (np.array(k, float) for k in (C, T1, T2, N)); k = len(C); soot = np.clip(.35 + .5 * noise2(C[:, 1], C[:, 2], 2.6, 7) + .3 * (C[:, 2] < .8), 0, 1); stones(big, mats, C, T1, T2, N, A, half - .008, np.array(H), rng, (5, 4), crown=.018, bevel=.016, rough=.010, deep=.30, size=1.7, dirt=soot)
    course(lambda s, z: (np.array([X0 + .02 * z * -1, -30 + s, z - .4]), np.array([0, 1., 0]), np.array([1., 0, 0])), 60., lambda s: float(top(-30 + s)) + .4)
    for y in np.arange(-30, 30, .5):                                                       # duvarın içi: kırık kenardan görünen dolgu
        h = float(top(y)); boxes(big, "film_dolgu", [[X0 - 1.25, y, h / 2 - .4]], [[2.2, .56, max(.3, h - .12)]], None, 1.5, [.4, .6, .55])
        for _ in range(5): s = rng.uniform(.2, .55); rock(big, mats[rng.integers(3)], (X0 - rng.uniform(.1, 2.3), y + rng.uniform(-.3, .3), h - .42 + rng.uniform(-.1, .15)), (s * 1.5, s * 1.3, s), rng, 8)
    for y in np.concatenate([np.arange(-29, -8.8, 1.75), np.arange(9.2, 29, 1.75)]):       # mazgal dişleri, kimi kopuk
        h = float(top(y))
        if h > 10.6 and rng.random() < .8: boxes(big, mats[rng.integers(3)], [[X0 - .35, y, h + .2]], [[.7, 1.05, rng.uniform(.7, 1.35)]], None, 1.5, [rng.random(), .5, .9], .04)
    for y0, high in ((-14.5, 14.2), (15.5, 12.6)):                                         # burçlar
        R = 3.7; cut = lambda s, y0=y0, high=high: high + 1.6 * (noise2(s, y0, 2.2, 9) - .6) * 2 - 3.6 * step(R * 2.4, R * .9, abs(s - R * (1.1 if y0 < 0 else 2.2))) * .8
        course(lambda s, z, y0=y0: (lambda a: (np.array([X0 - .2 + R * math.cos(a), y0 + R * math.sin(a), z - .4]), np.array([-math.sin(a), math.cos(a), 0]), np.array([math.cos(a), math.sin(a), 0])))(-math.pi / 2 - .25 + s / R), R * (math.pi + .5), cut); lathe(big, "film_dolgu", (X0 - .2, y0, -.4), [(R - .18, 0), (R - .18, high - 2.6), (0, high - 2.4)], 40, 1.5, C=[.4, .6, .5])
    for _ in range(420):                                                                   # gedikten dökülen yığın
        a = rng.normal(0, 1, 2); x, y = X0 + 1.6 + abs(a[0]) * 1.9, .3 + a[1] * 3.4; s = rng.uniform(.18, .85) * (1 if rng.random() < .8 else 1.5); z = 1.5 * math.exp(-((x - X0) / 2.8) ** 2 - ((y - .3) / 4.) ** 2) * rng.uniform(.5, 1.05); rock(big, mats[rng.integers(3)], (x, y, z + s * .12), (s * rng.uniform(1.1, 1.9), s * 1.1, s * .85), rng, 9)
    big.export(folder)


def rocks(folder):
    for k in range(3): rng = np.random.default_rng(60 + k); big = Big("KirikTas%d" % (k + 1)); rock(big, "film_sur_a", (0, 0, 0), (1.35, 1., .8), rng, 26); big.export(folder)


# ---------- kumaş
def drape(n, m, size, pins, collide, steps=520, seed=1, slack=1.0):
    """Konum tabanlı kumaş benzetimi. pins(i, j, w) -> tutulan noktalar; collide(P) yerinde düzeltir."""
    rng = np.random.default_rng(seed); X = pins["start"].copy(); V0 = X.copy(); fixed, goal = pins["mask"], pins["goal"]; rest = size / (n - 1) * slack; diag = rest * math.sqrt(2); X += rng.normal(0, .0015, X.shape)
    def fix(a, b, L, k): d = X[b] - X[a]; far = np.linalg.norm(d, axis=-1, keepdims=True); c = d * (1 - L / np.maximum(far, 1e-9)) * k; wa, wb = (~fixed[a])[..., None], (~fixed[b])[..., None]; w = np.maximum(wa + wb * 1., 1); X[a] += c * wa / w; X[b] -= c * wb / w
    S = np.s_
    for it in range(steps):
        N = X + (X - V0) * .985; N[..., 2] -= 9.8 * (1 / 120) ** 2; V0 = X.copy(); X[:] = N; X[fixed] = (goal + (pins["start"] - goal) * max(0., 1 - it / (steps * .45)))[fixed]
        for _ in range(9):
            for o in (0, 1): fix(S[o:n - 1:2, :], S[o + 1:n:2, :], rest, 1.); fix(S[:, o:m - 1:2], S[:, o + 1:m:2], rest, 1.)
            for o in (0, 1): fix(S[o:n - 1:2, :-1], S[o + 1:n:2, 1:], diag, .35); fix(S[o:n - 1:2, 1:], S[o + 1:n:2, :-1], diag, .35)
            for o in (0, 1, 2, 3): fix(S[o:n - 2:4, :], S[o + 2:n:4, :], rest * 2, .10); fix(S[:, o:m - 2:4], S[:, o + 2:m:4], rest * 2, .10)
            collide(X)
    return X


def smooth2(P, k=2):
    """Izgarayı k kat sıklaştırır."""
    for _ in range(k - 1 if k > 1 else 0):
        for ax in (0, 1): Q = np.moveaxis(P, ax, 0); mid = np.concatenate([(Q[:1] + Q[1:2]) / 2, (-Q[:-3] + 9 * Q[1:-2] + 9 * Q[2:-1] - Q[3:]) / 16, (Q[-2:-1] + Q[-1:]) / 2]); out = np.empty((2 * len(Q) - 1,) + Q.shape[1:]); out[0::2], out[1::2] = Q, mid; P = np.moveaxis(out, 0, ax)
    return P


def scarf(folder):
    """Aykız'ın yazması: iki avucun arasında tutulur, göğüsten kucağa dökülür. Başlangıç noktası iki bileğin ortası; +X öne."""
    n = 72; size = .92; u = np.linspace(-.5, .5, n); A, B = np.meshgrid(u, u, indexing="ij"); start = np.stack([.10 + .02 * A, (A - B) * size * .7071, -.02 + (A + B) * size * .7071], -1); mask = np.zeros((n, n), bool); goal = start.copy()
    for side in (-1, 1):                                                                   # her elin avucuna toplanan kısım
        ca, cb = .10 * side + .04, -.10 * side + .04; d = np.hypot(A - ca, B - cb); hold = d < .075; mask |= hold; goal[hold] = np.stack([.095 + .20 * (A - ca)[hold], side * .055 + .16 * (A - ca)[hold] - .13 * (B - cb)[hold], .015 + .22 * (A - ca + B - cb)[hold]], -1)
    def collide(P):
        chest = P[..., 0] < .035; P[chest, 0] = .035
        for y in (-.13, .13): q = P[..., [1, 2]] - [y, -.42]; d = np.linalg.norm(q, axis=-1); hit = (d < .095) & (P[..., 0] < .30); P[hit] = np.concatenate([P[hit][:, :1], [y, -.42] + q[hit] / d[hit][:, None] * .095], 1)
        P[..., 2] = np.maximum(P[..., 2], -.56)
    P = smooth2(drape(n, n, size, dict(start=start, mask=mask, goal=goal), collide, 420, 3), 3); k = P.shape[0]; w = np.linspace(0, 1, k); big = Big("Yazma"); W = np.stack(np.meshgrid(w, w, indexing="ij"), -1); free = step(0, .22, np.minimum(np.hypot(W[..., 0] - .64, W[..., 1] - .44), np.hypot(W[..., 0] - .44, W[..., 1] - .64)) - .06); sheet(big, "film_yazma", P, 1., np.stack([free, 0 * free, 0 * free + 1], -1), W); big.export(folder)


def banner(folder):
    """Yırtık sancak ve eğik direği; kumaş +Y'ye dalgalanır. Köşe rengi R: rüzgâr payı."""
    rng = np.random.default_rng(70); big = Big("Sancak"); beam(big, "film_komur", (0, 0, -.5), (.1, .06, 4.3), .065, rng, 7, 26, .05); a, b = np.linspace(0, 1, 90), np.linspace(0, 1, 60); U, W = np.meshgrid(a, b, indexing="ij"); wave = .16 * np.sin(U * 7 + W * 2) * U + .05 * np.sin(U * 19 + W * 5) * U; P = np.stack([.09 + wave, .05 + 1.95 * U, 4.12 - 1.35 * W - .38 * U ** 2 + .04 * np.sin(U * 11) * W], -1); sheet(big, "film_sancak", P, 1., np.stack([U, 0 * U, 1 - .3 * np.abs(np.sin(U * 7))], -1), np.stack([U, W], -1)); big.export(folder)


def strap(big, mat, pts, wide, thick=.0032, face=None, C=(.45, .4, .95)):
    """Kayış: verilen yolda yassı deri."""
    P = np.asarray(pts, float); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.zeros_like(P); up = np.array([1., 0, 0]) if face is None else np.asarray(face, float)
    for i in range(len(P)): up = unit(up - t[i] * (up @ t[i])); n[i] = up
    s = np.cross(t, n); ring = [(-.5, -.5), (-.46, .5), (.46, .5), (.5, -.5), (-.5, -.5)]; Q = np.stack([P + s * a * wide + n * b * thick for a, b in ring], 1); sheet(big, mat, Q, .25, np.broadcast_to(C, Q.shape))


def curve(points, n=60):
    P = np.asarray(points, float); k = len(P); t = np.linspace(0, k - 1, n); i = np.clip(t.astype(int), 0, k - 2); f = (t - i)[:, None]; at = lambda j: P[np.clip(j, 0, k - 1)]; return .5 * (2 * at(i) + (at(i + 1) - at(i - 1)) * f + (2 * at(i - 1) - 5 * at(i) + 4 * at(i + 1) - at(i + 2)) * f ** 2 + (3 * at(i) - at(i - 1) - 3 * at(i + 1) + at(i + 2)) * f ** 3)


def bridle(folder):
    """Aşkar'ın boş başlığı: avuçtan sarkar. Başlangıç noktası yumruğun içi, -Z aşağı."""
    big = Big("Dizgin"); lea, met = "battal_belt", "battal_brass"
    strap(big, lea, curve([(0, -.05, .015), (.012, -.03, .032), (.012, .03, .032), (0, .055, .010), (-.01, .075, -.09), (.0, .085, -.24), (.02, .07, -.36)]), .024); strap(big, lea, curve([(0, -.05, .015), (-.012, -.075, -.08), (.0, -.085, -.22), (.02, -.075, -.35)]), .024)
    strap(big, lea, curve([(.02, -.075, -.35), (.055, -.03, -.375), (.055, .03, -.37), (.02, .07, -.36)]), .026, face=(0, 0, 1)); strap(big, lea, curve([(.0, .080, -.13), (.05, .02, -.155), (.045, -.04, -.15), (.0, -.080, -.13)]), .020, face=(0, 0, 1)); strap(big, lea, curve([(0, .083, -.20), (-.03, .03, -.30), (-.03, -.03, -.31), (0, -.084, -.20)]), .016, face=(0, 1, 0))
    for y in (-.075, .070): a = np.linspace(0, 2 * math.pi, 41)[:-1]; tube(big, met, np.stack([.022 + .0 * a, y + .026 * np.cos(a), -.375 + .026 * np.sin(a)], -1), .0036, 10, .2, True, C=[.5, .3, .9])
    tube(big, met, curve([(.022, -.075, -.375), (.03, -.03, -.385), (.03, .03, -.385), (.022, .070, -.375)], 30), .006, 12, .2, C=[.5, .3, .9])
    strap(big, lea, curve([(.022, -.090, -.395), (.04, -.13, -.52), (.02, -.11, -.66), (-.04, -.05, -.73), (-.06, .03, -.70), (-.02, .10, -.58), (.022, .090, -.395)], 110), .017)
    for z, r in ((-.165, .0125),): a, b = np.meshgrid(np.linspace(0, math.pi, 15), np.linspace(0, 2 * math.pi, 25), indexing="ij"); d = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], -1); sheet(big, "donkey_bead", (np.array([.055, .0, z]) + d * r)[:, ::-1], .1, np.broadcast_to([.5, 0, 1.], d.shape))
    big.export(folder)


def staff(folder):
    """Keloğlan'ın kırık değneği: iki parça, kıymıklı uç. X boyunca uzanır."""
    for name, L, seed in (("KirikDegnekA", .78, 5), ("KirikDegnekB", .96, 6)):
        rng = np.random.default_rng(seed); big = Big(name); t = np.linspace(0, 1, 40); P = np.stack([L * (t - .5), .006 * np.sin(t * 5), .006 * np.sin(t * 7 + 1)], -1); a = np.linspace(0, 2 * math.pi, 25); r = .0165 * (1 + .06 * np.sin(t * 23)[:, None] + .03 * np.sin(a * 5 + t[:, None] * 9)); ragged = L * .07 * (noise2(a * 9, a * 0, 1., seed) - .3); ragged[-1] = ragged[0]; Q = P[:, None] + r[..., None] * (np.cos(a)[None, :, None] * np.array([0, 1., 0]) + np.sin(a)[None, :, None] * UP); Q[..., 0] += (step(.75, 1, t)[:, None] * ragged[None]); sheet(big, "film_degnek", Q[:, ::-1], .5, np.broadcast_to([.5, .4, .95], Q.shape))
        for k in range(26): b = rng.uniform(0, 6.28); q = np.array([L / 2 - .02, .012 * math.cos(b), .012 * math.sin(b)]); tube(big, "film_degnek", np.array([q, q + [rng.uniform(.03, .10), rng.normal(0, .006), rng.normal(0, .006)]]), [.0032, .0003], 4, .3, C=[.95, .1, 1.])
        big.export(folder)


def particles(folder):
    """Kor, kül, kıvılcım: her tanecik küçük bir kare; yerini malzeme hesaplar. UV köşe, renk rastgele tohum."""
    rng = np.random.default_rng(90); n = 6000; big = Big("Tanecik"); c = rng.uniform(-.5, .5, (n, 3)); q = np.array([(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)]) * .004; Q = c[:, None] + q[None]; big.quads("film_kor", Q, 1., rng.random((n, 3)), np.broadcast_to(np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float), (n, 4, 2))); big.export(folder)


def title(folder):
    """TÜRK ARENA: dövme altın harfler, arkasında sekiz köşeli yıldız. YZ düzleminde, +X'e bakar."""
    font = bpy.data.fonts.load(next(p for p in (os.path.join(os.environ["WINDIR"], "Fonts", f) for f in ("palab.ttf", "constanb.ttf", "georgiab.ttf", "timesbd.ttf")) if os.path.exists(p)))
    def word(name, text, size, slot, depth, space=1.06):
        c = bpy.data.curves.new(name, "FONT"); c.body, c.font, c.size, c.extrude, c.bevel_depth, c.bevel_resolution, c.resolution_u, c.align_x, c.align_y, c.space_character = text, font, size, depth, size * .018, 3, 24, "CENTER", "CENTER", space; ob = bpy.data.objects.new(name, c); bpy.context.collection.objects.link(ob); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); V = V.reshape(-1, 3); me.calc_loop_triangles(); F = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", F); big = Big(name); W = np.stack([V[:, 2], V[:, 0], V[:, 1]], -1); big.add(slot, W, F.reshape(-1, 3), W[:, 1:] / .6, [.6, .2, 1.], False); big.export(folder)
    word("BaslikTurk", "TÜRK ARENA", 1., "film_altin", .075); big = Big("BaslikYildiz")
    for turn in (0, 45): a = np.radians(turn + 45 + 90 * np.arange(5)); ring = np.stack([0 * a, np.cos(a), np.sin(a)], -1); [sheet(big, "film_yildiz", np.stack([np.stack([ring * r + [x, 0, 0] for r, x in ((1.62, 0), (1.62, .05), (1.70, .05), (1.70, 0), (1.62, 0))])[k:k + 2] for k in [j]])[0].transpose(1, 0, 2), .8, None) for j in range(4)]
    big.export(folder)


MAKE = dict(ToprakKoy=lambda f: ground("ToprakKoy", f, koy_yer), ToprakGol=lambda f: ground("ToprakGol", f, gol_yer), ToprakSur=lambda f: ground("ToprakSur", f, sur_yer), Ev1=lambda f: house(101, f), Ev2=lambda f: house(202, f), Ev3=lambda f: house(303, f), Agac1=lambda f: tree(11, f), Agac2=lambda f: tree(22, f), Agac3=lambda f: tree(33, f), Cit=fence, Saz=reeds, Sur=wall, Tas=rocks, Yazma=scarf, Sancak=banner, Dizgin=bridle, Degnek=staff, Tanecik=particles, Baslik=title)

if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); os.makedirs(a[0], exist_ok=True)
    for name in a[1:] or MAKE:
        try: MAKE[name](a[0])
        except Exception:
            import traceback
            print("HATA", name, traceback.format_exc(), flush=True)
