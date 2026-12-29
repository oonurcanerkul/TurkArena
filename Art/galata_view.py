"""Güneş yönündeki manzara: aşağı inen basamaklı yokuş, kiremitli evler, selviler, Boğaz, karşı kıyıda kubbeler.
Kullanım: blender -b -P Art/galata_view.py -- <çıktı klasörü> street town far"""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from galata_houses import *

AX = np.array([math.cos(math.radians(SUN)), math.sin(math.radians(SUN)), 0.]); SIDE = np.array([-AX[1], AX[0], 0.]); SEA = -20.
V = lambda p: (lambda q: q[..., :1] * AX + q[..., 1:2] * SIDE + q[..., 2:] * UP)(np.asarray(p, float))   # (ileri, yana, yukarı) -> sahne


def drop(d):
    """Yokuşun yüksekliği: 19 m'de düz biter, denize kadar iner."""
    d = np.asarray(d, float); return np.where(d < 19.2, .1, np.where(d < 34, .1 - (d - 19.2) * .235, np.maximum(SEA - 3, -3.38 - (d - 34) * .165 - np.maximum(0, d - 90) * .04)))


def street(out):
    """Meydanın ağzı: iri granit basamaklar, demir korkuluk, yanlarda istinat duvarı ve taş küpeşte."""
    rng = np.random.default_rng(77); g = Big("GalataStreet"); wide = lambda d: 6.4 - np.clip(d - 19, 0, 20) * .05
    for k in range(3):                                                                      # meydan kenarında düz bordür
        n = 15; e = np.linspace(-6.6, 6.6, n + 1); y = (e[1:] + e[:-1]) / 2; c = np.stack([np.full(n, 17.9 + .42 * k), y, np.full(n, .0)], 1); stones(g, ["granite_slab"], V(c), np.tile(-SIDE, (n, 1)), np.tile(AX, (n, 1)), np.tile(UP, (n, 1)), (e[1] - e[0]) / 2 - .004, .206, rng.normal(.02, .002, n), rng, (8, 5), .06, .03, .0015, .004, .0008, .09, 1.6, None, rng.uniform(.1, .5, n))
    d, z = 19.2, .02
    for k in range(27):                                                                     # basamaklar: basış .55, rıht .13
        run = .55; n = int(wide(d) * 2 / 1.15); e = np.linspace(-wide(d), wide(d), n + 1) + rng.uniform(-.12, .12); y = (e[1:] + e[:-1]) / 2; z -= .13
        stones(g, ["granite_slab"], V(np.stack([np.full(n, d + run / 2), y, np.full(n, z)], 1)), np.tile(-SIDE, (n, 1)), np.tile(AX, (n, 1)), np.tile(UP, (n, 1)), (e[1:] - e[:-1]) / 2 - .003, run / 2 + .02, rng.normal(.0, .003, n), rng, (8, 5), .06, .02, .004, .012, .0012, .16, 1.6, None, rng.uniform(.15, .6, n)); d += run
    r = d
    while r < 74:                                                                           # yokuşun devamı: iri paket taş
        w = .17; n = int(wide(r) * 2 / .22); e = np.linspace(-wide(r), wide(r), n + 1); y = (e[1:] + e[:-1]) / 2; stones(g, ["sett_a", "sett_b", "sett_c"], V(np.stack([np.full(n, r + w / 2), y, drop(np.full(n, r)) + .03 * np.cos(y / wide(r) * 1.4)], 1)), np.tile(-SIDE, (n, 1)), np.tile(AX - UP * .165, (n, 1)), np.tile(UP + AX * .165, (n, 1)) / 1.0135, .104, w / 2 - .005, rng.normal(0, .003, n), rng, (3, 3), .25, .3, .006, .007, .001, .05, 1.1, None, rng.uniform(0, .5, n)); r += w
    for s in (-1, 1):                                                                       # istinat duvarı, küpeşte, korkuluk
        L = lambda p, s=s: V(np.stack([np.asarray(p, float)[..., 1], s * (6.9 - np.asarray(p, float)[..., 0]), np.asarray(p, float)[..., 2]], -1))
        for a in np.arange(18.2, 60, 3.2):                                                  # duvar sıraları ve küpeşte yokuşla birlikte iner
            base, tilt = float(drop(a)), (float(drop(a + 3.2)) - float(drop(a))) / 3.2; run = math.hypot(1, tilt); along = (AX + UP * tilt) / run * s
            for row in range(9):
                e = np.linspace(a, a + 3.2, 7) + np.concatenate([[0], rng.uniform(-.14, .14, 5), [0]]); n = 6; mid = (e[1:] + e[:-1]) / 2; stones(g, ["tower_a", "tower_b", "tower_c"], L(np.stack([np.zeros(n), mid, base + tilt * (mid - a) + 1.05 - (row + .5) * .31], 1)), np.tile(along, (n, 1)), np.tile(UP, (n, 1)), np.tile(-SIDE * s, (n, 1)), (e[1:] - e[:-1]) / 2 * run - .008, .147, rng.normal(.02, .012, n), rng, (5, 4), .14, .24, .01, .014, .004, .07, 1.5, None, rng.uniform(.2, .8, n))
            boxes(g, "trim_stone", [(-.02, y, .08) for y in (-.8 * run, .8 * run)], [(.52, 1.6 * run - .012, .17)] * 2, lambda p, a=a, base=base, tilt=tilt, run=run: L(np.stack([np.asarray(p, float)[..., 0], a + 1.6 + np.asarray(p, float)[..., 1] / run, base + tilt * 1.6 + 1.05 + np.asarray(p, float)[..., 2] + np.asarray(p, float)[..., 1] * tilt / run], -1)), 1.2, (.5, .5, 1), .02)
    g.export(out)


def cypress(g, at, h, rng, n=26000):
    """Selvi: alttan dolgun, uca doğru incelen; yaprak tutamları gövdeye yatık durur."""
    fine = (2600 / n) ** .5; t = rng.beta(1.1, 1.4, n); lump = 1 + .16 * np.sin(t * 23 + rng.uniform(0, 6)) * np.sin(t * 9); a = rng.uniform(0, 2 * math.pi, n); r = h * .105 * np.sin(np.clip(t * 1.03 + .06, 0, 1) ** .60 * math.pi) ** .75 * rng.uniform(.70, 1.03, n) * lump * (1 + .10 * np.sin(a * 3 + t * 14)); c = np.asarray(at) + np.stack([r * np.cos(a), r * np.sin(a), t * h * .97 + .04 * h], 1); out = np.stack([np.cos(a), np.sin(a), 0 * a], 1); up = UP * 1.1 + out * .16 + rng.normal(0, .14, (n, 3)); s = np.cross(UP, out) + rng.normal(0, .25, (n, 3)); k = h * .030 * fine * rng.uniform(.7, 1.5, (n, 1))
    Q = np.stack([c - s * k * .42, c + s * k * .42, c + s * k * .08 + up * k * 1.5, c - s * k * .08 + up * k * 1.5], 1); shade = np.clip(r / (h * .105), .25, 1); g.quads("cypress", Q, 1., np.stack([rng.random(n), 0 * t, shade], 1))
    lathe(g, "cypress", at, [(h * .018, 0), (h * .055, h * .1), (h * .080, h * .3), (h * .066, h * .6), (h * .030, h * .85), (.01, h * .95)], 10, C=(.2, .2, .3))

def home(g, d, y, w, deep, h, turn, rng, near):
    """Yamaç evi: sıvalı gövde, pencereler, kiremit çatı, baca."""
    base = float(drop(d)) - 1.5; at = V([d, y, base]); face = SUN + 180 + turn; L = frame(face, at); skin = rng.choice(["wall_cream", "wall_ochre", "wall_rose", "wall_bare", "wall_grey", "wall_stone"]); H = h + 1.5; q = lambda *p: L(np.array(p))
    for t, sx, sy in ((0, deep / 2, w), (90, w / 2, deep), (180, deep / 2, w), (270, w / 2, deep)):
        M = frame(face + t, L([[sx * math.cos(math.radians(t)), sx * math.sin(math.radians(t)), 0]])[0]); hs = []; n = max(1, int(sy / 1.9))
        for f in range(int(h / 2.9)):
            for k in range(n):
                if rng.random() < .85: yc = (k - (n - 1) / 2) * sy / n; hs.append((yc - .42, yc + .42, 1.5 + f * 2.9 + .95, 1.5 + f * 2.9 + 2.35))
        wall(g, skin, M, -sy / 2, sy / 2, 0, H, hs, 0., 2.4, d + t, False, 1.6)
        for a, b, p, r in hs:
            g.quads("window", [M([(-.1, a, p), (-.1, b, p), (-.1, b, r), (-.1, a, r)])], 1., (rng.random(), rng.choice([0, 0, .7]), .22), [[(1, 1), (0, 1), (0, 0), (1, 0)]])
            if near: opening(g, "trim_stone", M, (a + b) / 2, p, .84, r - p, .1); boxes(g, "wood_white", [(-.07, (a + b) / 2, (p + r) / 2), (-.07, (a + b) / 2, p + .95), (.03, (a + b) / 2, p - .04)], [(.03, .05, r - p), (.03, .84, .05), (.12, 1., .07)], M)
    rise = .46; half = deep / 2 + .35; ridge = H + half * rise                               # beşik çatı, sırt cepheye paralel
    for s in (1, -1):
        M = frame(face + (0 if s > 0 else 180), at)
        if near: tiles(g, M, -w / 2 - .3, w / 2 + .3, half, H - .02, half / math.cos(math.atan(rise)) + .1, math.atan(rise), rng)
        g.quads("roof_tile", [M([(half, -w / 2 - .3, H - .06), (half, w / 2 + .3, H - .06), (0, w / 2 + .3, ridge - .06), (0, -w / 2 - .3, ridge - .06)])], 1., (rng.random(), .5, .75 if near else 1))
        g.quads(skin, [L([(0, s * w / 2, ridge - .1), (half * s, s * w / 2, H - .1), (-half * s, s * w / 2, H - .1), (0, s * w / 2, ridge - .1)])], 2.)
    t = np.linspace(-w / 2 - .3, w / 2 + .3, int(w / .3)); tube(g, "roof_tile", L(np.stack([0 * t, t, 0 * t + ridge + .0], 1)), .12, 7)
    if near or rng.random() < .6:
        cx, cy = rng.uniform(-.5, .5) * deep * .5, rng.uniform(-.3, .3) * w; chimney(g, L, cx, cy, H + deep * .12, rng); return L([[cx, cy, H + deep * .12 + 1.2]])[0]


def dome(g, at, r, seg=40, mat="lead", drum=.35, tip=True):
    a = np.linspace(0, math.pi / 2, 14); lathe(g, "trim_stone", at, [(r * 1.05, 0), (r * 1.05, r * drum), (r * 1.1, r * drum + .03 * r), (r * 1.0, r * drum + .06 * r)], seg, 2., C=(.5, .4, .9)); lathe(g, mat, at, [(r * math.cos(t), r * drum + .06 * r + r * .86 * math.sin(t)) for t in a[:-1]] + [(.01, r * (drum + .92))], seg, 2., C=(.6, .2, 1))
    if tip: lathe(g, "gold", at, [(r * .03, r * (drum + .9)), (r * .055, r * (drum + 1.0)), (r * .02, r * (drum + 1.08)), (r * .04, r * (drum + 1.14)), (.01, r * (drum + 1.35))], 10)


def minaret(g, at, h, r):
    lathe(g, "trim_stone", at, [(r * 1.5, 0), (r * 1.5, h * .12), (r, h * .17), (r, h * .5), (r * 1.55, h * .53), (r * 1.6, h * .555), (r * .92, h * .556), (r * .92, h * .68), (r * 1.45, h * .705), (r * 1.5, h * .725), (r * .85, h * .726), (r * .85, h * .82)], 14, 2., C=(.5, .3, .9)); lathe(g, "lead", at, [(r * .98, h * .82), (r * .5, h * .91), (r * .03, h * .99), (.02, h * 1.02)], 14, 2.)


def mosque(g, at, s, rng, towers=4):
    """Özgün, genel bir silüet: büyük kubbe, yarım kubbeler, kademeli küçük kubbeler, minareler."""
    at = np.asarray(at, float); boxes(g, "trim_stone", [at + UP * s * .32], [(s * 1.9, s * 1.9, s * .64)], None, 2., (.5, .4, .8)); boxes(g, "trim_stone", [at + UP * s * .78], [(s * 1.25, s * 1.25, s * .34)], None, 2., (.5, .4, .9)); dome(g, at + UP * s * .95, s * .6, 48, drum=.3)
    for k in range(4): a = k * math.pi / 2; dome(g, at + np.array([math.cos(a), math.sin(a), 0]) * s * .62 + UP * s * .62, s * .36, 28, drum=.2, tip=False)
    for x in (-1, 1):
        for y in (-1, 1): dome(g, at + np.array([x * .74, y * .74, 0]) * s + UP * s * .62, s * .17, 18); (towers > (x > 0) * 2 + (y > 0)) and minaret(g, at + np.array([x * 1.12, y * 1.12, 0]) * s, s * 2.35, s * .062)


def town(out):
    """Yokuşun iki yanı ve aşağısı: alçak evlerin çatıları, bacalar, selviler; suya kadar iner. Tüten bacaların yerini Art/galata_smoke.json'a yazar."""
    rng = np.random.default_rng(31); g = Big("GalataTown"); far = Big("GalataTownFar"); smoke = []
    for d, step in ((27, 7.5), (35, 7.5), (44, 8.), (54, 8.), (65, 9.), (77, 9.5), (90, 10.), (104, 11.), (117, 12.)):
        reach = 13 + d * .62; y = -reach
        while y < reach:
            w, deep, dd, yy = rng.uniform(5.5, 9), rng.uniform(5.5, 8), d + rng.uniform(-1.4, 1.4), y + rng.uniform(-1, 1); y += step * rng.uniform(.85, 1.15)
            lane = 9.2 if d < 62 else 5.
            if abs(yy) < lane + w / 2 * (d < 62) or (d < 40 and abs(yy) > 24): continue
            tall = rng.uniform(5.6, 8.2) if d > 60 else rng.uniform(2.95, 3.7) if abs(yy) < 17 else rng.uniform(7, 10); top = home(g if d < 70 else far, dd, yy, w, deep, tall, rng.choice([0, 90, 180, 8, -9, 97]) + rng.normal(0, 4), rng, d < 70)
            if top is not None and abs(yy) < 26 and rng.random() < .62: smoke.append([round(float(q), 2) for q in top] + [round(.8 + d * .012, 2)])
    for d, y, h in [(33, 11.5, 11), (34.5, 13.4, 9), (46, -12.5, 12), (58, 10., 13), (59.5, 12, 10), (72, -9, 13), (73, -11, 15), (74.5, -8, 11), (98, 9, 14), (100, 11.4, 16), (112, 20, 15), (113, 23, 17), (116, 60, 16), (118, 63, 14)]: cypress(g if d < 70 else far, V([d, y, float(drop(d)) - .5]), h, rng, 26000 if d < 80 else 7000)
    n = 60; dd = np.linspace(33, 175, n); yy = np.linspace(-1, 1, 41); D, Y = np.meshgrid(dd, yy, indexing="ij"); W = Y * (22 + D * 1.1); sheet(far, "joint_sand", V(np.stack([D, W, drop(D) - .35 + .3 * np.sin(D * .3 + W * .2)], -1)), 3., np.tile([.4, .4, .7], (n * 41, 1))); g.export(out); far.export(out)
    json.dump(smoke, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "galata_smoke.json"), "w")); print("duman", len(smoke), flush=True)


def village(g, D, Y, Z, W, L, H, turn, rng, lit=.10):
    """Uzak evler tek seferde: gövde, beşik çatı, kalkan duvarı, pencereler. W derinlik, L cephe, H saçak yüksekliği."""
    c, s = np.cos(turn), np.sin(turn); names = ["wall_cream", "wall_ochre", "wall_rose", "wall_bare", "wall_grey", "wall_stone"]; skin = rng.integers(0, 6, len(D)); seed = rng.random(len(D)); a, b = W / 2, L / 2; ridge = H + (a + .5) * .48
    P = lambda x, y, z: V(np.stack([D + x * c - y * s, Y + x * s + y * c, Z + z], -1)); tone = lambda m, dirt, ao: np.stack([seed[m], np.full(m.sum(), dirt), np.full(m.sum(), ao)], 1); every = np.ones(len(D), bool)
    for k, (nx, ny) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
        deep, half = (a, b) if k % 2 == 0 else (b, a); q = lambda t, z, more=0.: P(nx * (deep + more) - ny * t * half, ny * (deep + more) + nx * t * half, z); wall_ = np.stack([q(-1, 0 * H - 8), q(1, 0 * H - 8), q(1, H), q(-1, H)], 1); peak = P(0 * a, ny * b, ridge)
        for i, name in enumerate(names):
            m = skin == i; g.quads(name, wall_[m], 2.4, tone(m, .35, .9))
            if k % 2: g.quads(name, np.stack([q(-1, H), q(1, H), peak, peak], 1)[m], 2.4, tone(m, .35, .9))
        seen = nx * c - ny * s < -.2                                                        # bize bakan yüz
        for floor in (.28, .68):
            for t in (-.62, 0., .62):
                m = seen & (rng.random(len(D)) < .86); hot = m & (rng.random(len(D)) < lit); w, z0 = .55 / half, H * floor; Q = np.stack([q(t - w, z0, .06), q(t + w, z0, .06), q(t + w, z0 + 1.5, .06), q(t - w, z0 + 1.5, .06)], 1); g.quads("void", Q[m & ~hot], 1.); g.quads("glass_lit", Q[hot], 1.)
    for k in (1, -1):
        e, l = k * (a + .5), k * (b + .4); g.quads("roof_tile", np.stack([P(e, -l, H - .24), P(e, l, H - .24), P(0 * a, l, ridge), P(0 * a, -l, ridge)], 1), 2.4, tone(every, .4, 1.))
    m = rng.random(len(D)) < .7; g.quads("brick", np.concatenate([np.stack([P(x0, y0, H), P(x1, y1, H), P(x1, y1, ridge + 1.3), P(x0, y0, ridge + 1.3)], 1)[m] for (x0, y0), (x1, y1) in (((a * .3, b * .3), (a * .3, b * .3 - .9)), ((a * .3 - .9, b * .3 - .9), (a * .3 - .9, b * .3)), ((a * .3, b * .3 - .9), (a * .3 - .9, b * .3 - .9)), ((a * .3 - .9, b * .3), (a * .3, b * .3)))]), 1.)


def puffs(g, D, Y, Z, R, rng, n=110):
    """Uzak ağaç kümeleri: yaprak kartlarından toplar."""
    m = len(D); d = rng.normal(0, 1, (m, n, 3)); d /= np.linalg.norm(d, axis=-1, keepdims=True); d[..., 2] = np.abs(d[..., 2]) * 1.05 - .15; c = V(np.stack([D, Y, Z], -1))[:, None] + (d * (R[:, None] * rng.uniform(.72, 1.06, (m, n)))[..., None] + UP * (R * .7)[:, None, None]) * [1, 1, .85]
    c[..., 2] += Z[:, None] * .15; s = np.cross(d + rng.normal(0, .35, (m, n, 3)), UP); s /= np.linalg.norm(s, axis=-1, keepdims=True) + 1e-6; t = np.cross(s, d); k = (R[:, None] * rng.uniform(.14, .30, (m, n)))[..., None]; Q = np.stack([c - s * k - t * k, c + s * k - t * k, c + s * k * .6 + t * k, c - s * k * .6 + t * k], 2).reshape(-1, 4, 3); g.quads("cypress", Q, 1., np.stack([np.repeat(rng.random(m), n), np.zeros(m * n), np.clip(.45 + .55 * d[..., 2].ravel(), .2, 1)], 1))


def bank(d, y):
    """Karşı yamacın sudan yüksekliği: doruk güneşin solunda, sağa doğru alçalır."""
    crest = 34 + 84 * np.exp(-((y + 82) / 190) ** 2) + 40 * np.exp(-((y + 420) / 230) ** 2) + 36 * np.exp(-((y - 430) / 260) ** 2) + 3 * np.sin(y * .031) + 2 * np.sin(y * .083 + 1)
    t = np.clip((np.asarray(d, float) - 560) / 440, 0, 1.6); return crest * np.where(t < 1, np.sin(np.minimum(t, 1) * math.pi / 2) ** .9, 1 - (t - 1) * .5)


def far(out):
    """Karşı yaka: evlerle kaplı yamaç, dorukta büyük kubbe ve dört minare, eteğinde küçük kubbeler, arkada puslu ikinci sırt; su ve vapurlar."""
    rng = np.random.default_rng(5); g = Big("GalataFar"); d, y = np.linspace(556, 1240, 50), np.linspace(-1500, 1500, 170); D, Y = np.meshgrid(d, y, indexing="ij"); sheet(g, "hill", V(np.stack([D, Y, SEA - .5 + bank(D, Y)], -1)), 40., np.tile([.4, .2, .8], (D.size, 1)))
    d, y = np.arange(572, 1010, 12.), np.arange(-860, 860, 13.6); D, Y = (q.ravel() for q in np.meshgrid(d, y, indexing="ij")); D = D + rng.uniform(-3.4, 3.4, D.size); Y = Y + rng.uniform(-3.8, 3.8, Y.size)
    big = [(1000, -80, 46, 4), (742, 44, 17, 2), (968, 262, 23, 2), (965, -345, 26, 4), (640, -190, 10, 1), (700, 330, 12, 1)]; free = np.ones(D.size, bool)
    for a, b, s, _ in big: free &= (np.abs(D - a) > s * 1.35) | (np.abs(Y - b) > s * 1.35)
    free &= (np.abs(D - 690) > 17) | (np.abs(Y + 34) > 34); roll = rng.random(D.size); live = free & (roll < .80); n = live.sum(); village(g, D[live], Y[live], SEA + bank(D[live], Y[live]), rng.uniform(7.5, 11, n), rng.uniform(8.5, 14.5, n), rng.uniform(5.8, 11.5, n), rng.choice([0, 0, 0, math.pi / 2], n) + rng.normal(0, .16, n), rng)
    green = free & (roll >= .80) & (roll < .955); n = green.sum(); puffs(g, D[green], Y[green], SEA + bank(D[green], Y[green]), rng.uniform(4., 7.5, n), rng)
    for a, b in zip(D[free & (roll >= .955)], Y[free & (roll >= .955)]):
        for k in range(3): p, q = a + rng.normal(0, 3), b + rng.normal(0, 3.5); cypress(g, V([p, q, SEA + float(bank(p, q)) - 1]), rng.uniform(13, 23), rng, 420)
    for a, b, s, m in big: mosque(g, V([a, b, SEA + float(bank(a, b)) - 5]), s, rng, m)
    z = SEA + float(bank(690, -34)); boxes(g, "tower_a", [V([690, -34, z + 1])], [(1, 1, 1)], lambda p: V([690, -34, z + 1]) + (p - V([690, -34, z + 1])) @ np.stack([AX * 26, SIDE * 50, UP * 13]), 3., (.5, .4, .85))   # çok kubbeli hamam
    for i in range(3):
        for j in range(6): dome(g, V([682 + 8 * i, -54.5 + 8.2 * j, z + 7]), 3.5, 20, drum=.22, tip=False)
    d, y = np.linspace(1500, 2300, 10), np.linspace(-2600, 2600, 120); D, Y = np.meshgrid(d, y, indexing="ij"); high = 74 + 46 * np.exp(-((Y - 330) / 420) ** 2) + 34 * np.exp(-((Y + 900) / 520) ** 2) + 5 * np.sin(Y * .02) + 3 * np.sin(Y * .051); sheet(g, "hill", V(np.stack([D, Y, SEA + high * np.sin(np.clip((D - 1500) / 500, 0, 1) * math.pi / 2)], -1)), 40., np.tile([.4, .2, .8], (D.size, 1)))
    for a, b, s, m in ((1980, 420, 44, 4), (1960, -640, 40, 2)): mosque(g, V([a, b, SEA + 74 + 40 * math.exp(-((b - 330) / 420) ** 2)]), s, rng, m)
    g.export(out); w = Big("GalataSea"); D, Y = np.meshgrid(np.array([110., 250., 400., 600.]), np.linspace(-1500, 1500, 9), indexing="ij"); sheet(w, "sea", V(np.stack([D, Y, 0 * D + SEA], -1)), 24.)
    for k, (d, y, l) in enumerate(((408, 22, 34), (486, -96, 46), (352, -46, 11), (520, 150, 40), (440, 74, 12), (376, 60, 9))):       # vapurlar ve kayıklar
        L = frame(SUN + 70 + 40 * (k % 3), V([d, y, SEA])); h = l * .055; boxes(w, "wood_white", [(0, 0, h * .7), (0, 0, h * 2.2), (-l * .05, 0, h * 3.6)], [(l * .92, l * .17, h * 1.5), (l * .66, l * .15, h * 1.5), (l * .34, l * .12, h * 1.2)], L, 2.); boxes(w, "lead", [(0, 0, h * .2)], [(l, l * .175, h * .7)], L, 2.); l > 20 and lathe(w, "awning_ochre", L([[-l * .12, 0, h * 4.1]])[0], [(l * .03, 0), (l * .028, h * 2.2)], 14)
    w.export(out)

def air(out):
    """Martı sürüsü ve duman kartı."""
    rng = np.random.default_rng(12); g = Big("GalataGulls")
    for k in range(17):
        a, r = rng.uniform(0, 2 * math.pi), rng.uniform(16, 36); L = frame(math.degrees(a) + 90 + rng.normal(0, 8), (r * math.cos(a), r * math.sin(a), rng.uniform(-9, 11))); s = rng.uniform(.85, 1.15); p = rng.random(); t = np.linspace(-1, 1, 9); body = .075 * np.sqrt(np.clip(1 - (t * .98) ** 2, 0, 1)) * (1 - .25 * t); q = np.linspace(0, 2 * math.pi, 9); P = np.stack([np.stack([np.full(9, x * .27 * s), b * s * np.cos(q), b * s * .85 * np.sin(q)], -1) for x, b in zip(t, body)]); sheet(g, "bird", L(P.reshape(-1, 3)).reshape(P.shape), 1., np.tile([p, 0, 1], (81, 1)))
        for w in (-1, 1):
            y = np.array([0., .18, .38, .56, .70]); mid = np.array([.03, .09, .06, -.04, -.17]); half = np.array([.085, .085, .07, .045, .008]); z = np.array([.03, .09, .10, .06, .0]); W = np.stack([np.stack([mid + half, w * y, z], -1), np.stack([mid, w * y, z + .008], -1), np.stack([mid - half, w * y, z - .004], -1)]) * s; sheet(g, "bird", L(W.reshape(-1, 3)).reshape(W.shape), 1., np.tile(np.stack([np.full(5, p), y / .7, np.ones(5)], -1), (3, 1)))
        g.quads("bird", [L(np.array([(-.24, -.02, .01), (-.24, .02, .01), (-.38, .07, .012), (-.38, -.07, .012)]) * s)], 1., (p, 0, 1))
    g.export(out); c = Big("GalataSmoke"); c.quads("smoke", [[(0, -1.9, 0), (0, 1.9, 0), (0, 1.9, 9), (0, -1.9, 9)]], 1., None, [[(0, 1), (1, 1), (1, 0), (0, 0)]]); c.export(out)


def square(out):
    """Meydan süsü: kuleden evlere ampul dizileri, kafe şemsiyesi, dökülmüş yapraklar, arka sokakların zemini."""
    rng = np.random.default_rng(41); g = Big("GalataLights"); T = np.array([23.5, 0., 0.])
    for a, high, low in ((57, 6.6, 6.0), (83, 7.2, 6.3), (108, 7.0, 6.6), (196, 7.6, 7.0), (223, 7.2, 6.4), (258, 7.0, 6.2), (297, 6.7, 6.0)):
        q = np.array([20.3 * math.cos(math.radians(a)), 20.3 * math.sin(math.radians(a)), low]); d = q - T; d[2] = 0; p = T + d / np.linalg.norm(d) * 8.3 + UP * high; run = np.linalg.norm(q - p); t = np.linspace(0, 1, 48); line = p + (q - p) * t[:, None] - UP * (.045 * run * 4 * t * (1 - t))[:, None]; tube(g, "cable", line, .0075, 5)
        for s in np.arange(.5, run - .3, .62): k = s / run; c = p + (q - p) * k - UP * (.045 * run * 4 * k * (1 - k)); lathe(g, "cable", c, [(.016, -.05), (.017, -.005)], 8); lathe(g, "bulb", c, [(.001, -.118), (.022, -.112), (.031, -.09), (.028, -.066), (.014, -.048)], 10)
    g.export(out); g = Big("GalataParasol"); tube(g, "wood_brown", [(0, 0, 0), (0, 0, 2.75)], .025, 10); boxes(g, "granite_slab", [(0, 0, .04)], [(.5, .5, .08)], None, 1., (.5, .4, 1), .015); r = np.linspace(.03, 1.45, 9)
    for k in range(8):
        a0, a1 = k * math.pi / 4, (k + 1) * math.pi / 4; f = np.linspace(0, 1, 7); A, B = np.array([math.cos(a0), math.sin(a0)]), np.array([math.cos(a1), math.sin(a1)]); P = np.array([[np.append((A + (B - A) * u) * s, 2.72 - .34 * s - .05 * (s / 1.45) ** 2 - .045 * math.sin(u * math.pi) * s) for u in f] for s in r]); sheet(g, "awning_cream", P, 1., np.tile([.5, .15, .95], (63, 1)))
        e = P[-1]; drop_ = np.stack([e, e - UP * (.10 + .03 * np.sin(f * math.pi * 3) ** 2)[:, None]]); sheet(g, "awning_cream", drop_, 1., np.tile([.4, .2, .9], (14, 1))); tube(g, "wood_brown", [(0, 0, 2.66), tuple(np.append(A * 1.42, 2.19))], .011, 6); tube(g, "wood_brown", [(0, 0, 2.0), tuple(np.append(A * .75, 2.42))], .009, 6)
    g.export(out); g = Big("GalataLitter"); n = 2300; r = np.where(rng.random(n) < .62, rng.normal(16.6, 1.1, n), 17 * np.sqrt(rng.random(n))); a = np.where(rng.random(n) < .5, rng.choice([1.92, 3.55, 5.2, 1.2], n) + rng.normal(0, .17, n), rng.uniform(0, 2 * math.pi, n)); c = np.stack([r * np.cos(a), r * np.sin(a), np.where(r > 17.72, .118, .012) + rng.uniform(0, .008, n)], 1); ok = (r < 19.5) & (np.hypot(c[:, 0] - 23.5, c[:, 1]) > 9.3); c = c[ok]; n = len(c)
    b = rng.uniform(0, 2 * math.pi, n); u, v = np.stack([np.cos(b), np.sin(b), rng.normal(0, .18, n)], 1), np.stack([-np.sin(b), np.cos(b), rng.normal(0, .18, n)], 1); k = rng.uniform(.018, .036, (n, 1)); lift = UP * k * .3; Q = np.concatenate([np.stack([c - u * k * 1.3, c - v * k * .75 + lift, c + u * k * 1.3, c + 0 * u], 1), np.stack([c - u * k * 1.3, c + 0 * u, c + u * k * 1.3, c + v * k * .75 + lift], 1)]); g.quads("dry_leaf", Q, 1., np.tile(np.stack([rng.random(n), np.zeros(n), np.ones(n)], 1), (2, 1)), np.tile(rng.random((n, 1, 2)) + np.array([[0, 0], [.02, 0], [.02, .02], [0, .02]]), (2, 1, 1))); g.export(out)
    g = Big("GalataBack"); a = np.radians(np.linspace(-64, 64, 60)); R = np.array([26.6, 32., 40., 52., 66.]); P = np.stack([np.stack([r * np.cos(a), r * np.sin(a), np.full(60, .086)], -1) for r in R]); sheet(g, "sett_a", P, 1.1, np.tile([.5, .3, .9], (300, 1)), P[..., :2] / 1.3); a = turns(); top = lambda i: 4.2 + sum(3.4 - .13 * k for k in range(KIND[i][1] - 1))
    for i in (0, 1, 2, 4, 5, 6, 7, 8, 9): edge = a[i] + math.degrees(math.atan(KIND[i][0] / 2 / OUT)); h = min(top(i), top(i + 1)) - .25; boxes(g, "wall_bare", [(0, 0, h / 2)], [(1.3, .9, h)], frame(edge, polar_(21.65, edge)), 2., (.5, .5, .5))      # bitişik evlerin arasını kapatan duvar
    for i in range(11): boxes(g, "lead", [(-2.6, 0, top(i) - .35)], [(4.6, KIND[i][0] - .4, 1.2)], frame(a[i] + 180, polar_(OUT + .1, a[i])), 2., (.5, .6, .7))      # çatı arası: arkadan ışık sızmasın
    g.export(out)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True)
    for part in args[1:]: globals()[part](args[0])
