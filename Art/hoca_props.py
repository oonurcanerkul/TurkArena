"""Hoca'nın eşyaları (Docs/HOCA.md): ceviz baston, dövme bakır kazan, kiraz düdük, tahta kaşık.
Kullanım: blender -b --factory-startup -P Art/hoca_props.py -- <çıktı klasörü> [önizleme klasörü]
Baston: +Z uca bakar, başlangıç noktası dövüş tutuşudur (ucu +0,89 m, kıvrık sapın tepesi -0,16 m; tepe eksenin üstündedir).
Kazan: HocaKazan başlangıcı ağız düzleminin ortası, ağzı +Z; HocaKazanTers yerde baş aşağı, oturanın kökünün 16 cm gerisinde durur (X karakterin önü, kulplar yanlarda); HocaYavru küçük eşidir; HocaKazanEl sol elin kulpundan tuttuğu kalkan halidir.
El kazanı, düdük ve kepçe hand_l kemiğine göredir, +X parmak ucuna, -Z başparmağa bakar."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stonekit import *

RNG = np.random.default_rng(1208)
TIP, TOP = .89, -.16
SIZE = .5


def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


# ---------- baston
def cane_path(n=2200):
    """Uçtan sapın ucuna merkez çizgisi: düz gövde, kuğu boynu, elin altına gelen yarım halka."""
    r, cz = .041, TOP + .041; z = np.linspace(TIP, -.012, 900); x = .0030 * np.sin(z * 5.2 + .6) * step(TIP, TIP - .1, z) * step(-.012, .10, z); y = .0026 * np.sin(z * 4.1 + 2.) * step(-.012, .12, z); shaft = np.stack([x, y, z], -1)
    t = np.linspace(0, 1, 200)[1:]; neck = np.stack([r * step(0, 1, t), 0 * t, -.012 + (cz + .012) * t], -1); a = np.linspace(0, math.pi * 1.10, 300)[1:]; hook = np.stack([r * np.cos(a), 0 * a, cz - r * np.sin(a)], -1); end = hook[-1] - hook[-2]; end /= np.linalg.norm(end); q = np.linspace(0, .030, 60)[1:]; tail = hook[-1] + end * q[:, None] + np.array([-1., 0, 0]) * (q[:, None] ** 2 * 7)
    P = np.concatenate([shaft, neck, hook, tail]); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); s = np.linspace(0, L[-1], n); return np.stack([np.interp(s, L, P[:, k]) for k in range(3)], 1), s


def frames(P):
    t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; u = np.array([1., 0, 0]); U = []
    for d in t: u = u - d * (u @ d); u /= np.linalg.norm(u); U.append(u)
    U = np.array(U); return t, U, np.cross(t, U)


KNOTS = [(s, RNG.uniform(0, 2 * math.pi), RNG.uniform(.0022, .0042), RNG.uniform(.009, .015), RNG.uniform(.45, .65)) for s in (.105, .185, .262, .352, .418, .515, .588, .662, .742, .815, .868)]


def bark(a, s, total):
    r = .0098 + .0048 * step(0, .80, s) - .0012 * step(total - .16, total, s) + .0004 * np.sin(s * 23.) + .0004 * np.sin(2 * a + s * 9.); r = r + .0016 * step(total - .035, total - .008, s) - .0060 * step(total - .008, total, s) ** 2; shade, dirt = np.ones_like(r), np.zeros_like(r)
    for at, turn, power, tall, wide in KNOTS:
        d = np.abs((a - turn + math.pi) % (2 * math.pi) - math.pi); q = np.hypot((s - at) / tall, d / wide); r = r + power * np.exp(-(q ** 2) * 1.1) - power * .34 * np.exp(-((q - .42) / .13) ** 2) + power * .22 * np.exp(-((s - at) / tall) ** 2); shade = shade - .5 * np.exp(-((q - .42) / .15) ** 2) - .18 * np.exp(-((q - 1.35) / .3) ** 2); dirt = dirt + .5 * np.exp(-((q - .42) / .2) ** 2); r = r + .00022 * np.exp(-(q / 1.5) ** 2) * np.sin(q * 26.)
    worn = step(total - .27, total - .16, s); fibre = (1 - .75 * worn) * (.00015 * np.sin(a * 17 + 5. * np.sin(s * 9.) + 2.2 * np.sin(s * 31. + a * 2)) + .00009 * np.sin(a * 41 + 9. * np.sin(s * 6. + 1.))); return r + fibre, np.clip(shade, .25, 1), np.clip(dirt + .35 * step(.09, .05, s), 0, 1), worn


def band(big, mat, P, t, U, W, s, at, tall, thick, total, marks=0, seg=96):
    """Bastonu saran madeni bilezik ya da yüksük."""
    a = np.linspace(0, 2 * math.pi, seg + 1); prof = [(0, -.5), (.6, -.5), (.92, -.46), (1., -.38), (1.0, -.1), (1.0, .1), (1., .38), (.92, .46), (.6, .5), (0, .5)]; k = np.linspace(0, len(prof) - 1, 37); outs, ups = np.interp(k, range(len(prof)), [p[0] for p in prof]), np.interp(k, range(len(prof)), [p[1] for p in prof]); rows, col = [], []; hits = [(RNG.uniform(0, 6.28), RNG.uniform(-.4, .4), RNG.uniform(.15, .3), RNG.uniform(.0001, .00035)) for _ in range(26)]
    for o, up in zip(outs, ups):
        q = at + up * tall; c, u, w = (np.array([np.interp(q, s, M[:, j]) for j in range(3)]) for M in (P, U, W)); base = bark(a, np.full_like(a, at), total)[0].max(); dent = sum(deep * np.exp(-((np.abs((a - h + math.pi) % (2 * math.pi) - math.pi) / wide) ** 2 + ((up - v) / .22) ** 2)) for h, v, wide, deep in hits)
        if marks: dent = dent + .00045 * (np.abs(up) < .30) * (np.cos(a * marks + up * 16) > .55) + .0005 * np.exp(-((np.abs(up) - .36) / .03) ** 2)
        r = base + o * thick - dent * min(1, o); rows.append(c + r[:, None] * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * w)); col.append(np.stack([.5 + 700 * (.0002 - dent), .3 + .5 * (np.abs(up) > .44) + 700 * dent * .5, np.clip(1 - 650 * dent, .35, 1)], -1))
    sheet(big, mat, np.asarray(rows)[:, ::-1], .3, np.asarray(col)[:, ::-1])


def cane(folder):
    big = Big("HocaCane"); P, s = cane_path(); t, U, W = frames(P); total = s[-1]; a = np.linspace(0, 2 * math.pi, 65); A, S = np.meshgrid(a, s, indexing="ij"); r, shade, dirt, worn = bark(A, S, total); G = P[None] + r[..., None] * (np.cos(A)[..., None] * U[None] + np.sin(A)[..., None] * W[None]); tone = np.clip(.46 + .15 * np.sin(A * 3 + S * 5) * np.sin(S * 13.) + .20 * worn, 0, 1)
    sheet(big, "hoca_walnut", G, SIZE, np.stack([tone, dirt, shade], -1), np.stack([A * .0135 / SIZE, S / SIZE], -1)); q = np.linspace(0, 1, 9)
    end = P[-1] + t[-1] * .0030; E = np.stack([P[-1] + t[-1] * .0030 * (1 - k * k) + k * (G[:, -1] - P[-1]) for k in q]); sheet(big, "hoca_walnut", E.transpose(1, 0, 2)[:, ::-1], SIZE, np.broadcast_to([.4, .3, .9], E.transpose(1, 0, 2).shape))
    band(big, "hoca_iron", P, t, U, W, s, .034, .060, .0019, total); band(big, "hoca_iron", P, t, U, W, s, .070, .008, .0027, total); tip = [(0, -.0055), (.0050, -.0050), (.0088, -.0030), (.0108, .0005), (.0112, .006)]; b = np.linspace(0, 2 * math.pi, 49); c = P[0]                     # yüksük ve ucu
    T = np.stack([c + np.stack([k * np.cos(b), k * np.sin(b), np.full_like(b, -h)], -1) for k, h in tip]); sheet(big, "hoca_iron", T, .3, np.broadcast_to([.6, .5, 1.], T.shape)); band(big, "hoca_brass", P, t, U, W, s, TIP + .008, .017, .0016, total, 22); band(big, "hoca_brass", P, t, U, W, s, TIP - .006, .0035, .0022, total); band(big, "hoca_brass", P, t, U, W, s, TIP + .022, .0035, .0022, total); big.export(folder)


# ---------- kazan
# Kalkan tutuşu: karakter uzayında (sol +X, ön +Y) kazanın ağız ortası, dibinin baktığı yön ve sol bileğin yeri; Art/moves_hoca.py aynı sayıları kullanır.
SHIELD = dict(at=(0., .33, 1.14), out=(0., .985, .17), wrist=(.353, .310, 1.150))


def in_hand():
    """Kazan uzayından hand_l uzayına: parmaklar öne, avuç içe, başparmak yukarı bakarken."""
    b = np.array(SHIELD["out"]) / np.linalg.norm(SHIELD["out"]); X, Z = np.array([1., 0, 0]), -b; M = np.stack([X, np.cross(Z, X), Z], 1); R = np.array([[0, 1., 0], [1., 0, 0], [0, 0, -1.]]).T; return R.T @ M, R.T @ (np.array(SHIELD["at"]) - SHIELD["wrist"])


def kettle(name, folder, size=1., flip=False, lift=0., place=None):
    """Dövme bakır kazan: çekiç gözleri, kıvrık ağız, perçinli iki kulp, kalaylı iç, isli dip."""
    big = Big(name); k = size; n = 256; a = np.linspace(0, 2 * math.pi, n + 1); prof = [(0, -.380), (.06, -.3795), (.12, -.376), (.17, -.368), (.215, -.350), (.250, -.322), (.276, -.285), (.291, -.240), (.297, -.195), (.293, -.150), (.281, -.105), (.264, -.068), (.252, -.042), (.249, -.024), (.254, -.012)]; q = np.array(prof); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); g = np.linspace(0, L[-1], 190); R, Z = np.interp(g, L, q[:, 0]), np.interp(g, L, q[:, 1])
    for _ in range(8): R[1:-1], Z[1:-1] = .5 * R[1:-1] + .25 * (R[:-2] + R[2:]), .5 * Z[1:-1] + .25 * (Z[:-2] + Z[2:])
    A, G = np.meshgrid(a, g, indexing="ij"); dent, glow = np.zeros_like(A), np.zeros_like(A); rows = np.arange(.05, L[-1] - .035, .0215)                      # sıra sıra çekiç gözleri
    for i, y in enumerate(rows):
        m = max(6, int(2 * math.pi * np.interp(y, g, R) / .0245)); ph = (i % 2) * .5 + RNG.uniform(-.08, .08); u = (A / (2 * math.pi) * m + ph) % m; cell = np.floor(u).astype(int) % m; jx, jy, deep = RNG.uniform(-.10, .10, m), RNG.uniform(-.0025, .0025, m), RNG.uniform(.75, 1.25, m); d2 = ((u - np.floor(u) - .5 - jx[cell]) * 1.0) ** 2 + ((G - y - jy[cell]) / .0215) ** 2; w = np.exp(-d2 * 6.5) * deep[cell]; dent = np.maximum(dent, w); glow += (RNG.uniform(-.5, .5, m)[cell]) * np.exp(-d2 * 9)
    N = np.stack([np.gradient(Z, g), -np.gradient(R, g)], -1); N /= np.linalg.norm(N, axis=1)[:, None]; out = np.stack([N[:, 0], N[:, 1]], -1); big_dent = .0016 * np.sin(A * 3 + 1.2) * np.sin(G * 13) + .0011 * np.sin(A * 7 + G * 22); h = -.00130 * dent + big_dent; r, z = R[None] + out[None, :, 0] * h, Z[None] + out[None, :, 1] * h; soot = np.clip(step(-.235, -.34, Z)[None] * (.75 + .25 * np.sin(A * 5 + G * 30)) + .25 * np.clip(np.sin(A * 4 + G * 17) * np.sin(A * 9 - G * 25), 0, 1), 0, 1); cav = np.clip(.60 + .40 * (1 - np.exp(-(1 - dent) * 3.5)) + .35 * dent, .3, 1)
    sheet(big, "hoca_copper", np.stack([r * np.cos(A), r * np.sin(A), z], -1) * k, .5, np.stack([np.clip(.5 + .22 * glow + .12 * np.sin(A * 6 + G * 11), 0, 1), soot, cav], -1), np.stack([A * .28 / .5, G / .5], -1))
    lip = [(.254, -.012), (.262, -.004), (.274, .0005), (.284, .0002), (.2895, -.0035), (.2895, -.0085), (.284, -.0125), (.276, -.0110), (.2745, -.0065), (.268, -.0030)]; lip = lip[:1] + lip[1:8]; top = [(.284, -.0125), (.2895, -.0085), (.2895, -.0035), (.284, .0002), (.274, .0005), (.262, -.003), (.252, -.011), (.246, -.022)]; wob = .0008 * np.sin(a * 11) + .0005 * np.sin(a * 23 + 1)
    M = np.stack([np.stack([(x + wob) * np.cos(a), (x + wob) * np.sin(a), y + .0007 * np.sin(a * 5) * np.ones_like(a)], -1) for x, y in top]) * k; sheet(big, "hoca_copper", M.transpose(1, 0, 2), .5, np.broadcast_to([.68, .06, 1.], M.transpose(1, 0, 2).shape)); under = np.stack([np.stack([x * np.cos(a), x * np.sin(a), np.full_like(a, y)], -1) for x, y in ((.2535, -.0125), (.262, -.0165), (.274, -.0175), (.284, -.0125))]) * k; sheet(big, "hoca_copper", under.transpose(1, 0, 2), .5, np.broadcast_to([.5, .35, .55], under.transpose(1, 0, 2).shape))
    ri, zi = R - out[:, 0] * .0035, Z - out[:, 1] * .0035; ri[-14:] = np.linspace(ri[-14], .246, 14); zi[-14:] = np.linspace(zi[-14], -.022, 14); I = np.stack([(ri[None] + out[None, :, 0] * h * .8) * np.cos(A), (ri[None] + out[None, :, 0] * h * .8) * np.sin(A), zi[None] + out[None, :, 1] * h * .8], -1) * k; deep = np.clip(.30 + .70 * step(-.36, -.02, zi), 0, 1); sheet(big, "hoca_tin", I[:, ::-1], .5, np.stack([np.clip(.5 + .2 * glow, 0, 1), np.clip(.25 + .3 * soot, 0, 1), np.broadcast_to(deep, A.shape) * cav], -1)[:, ::-1], np.stack([A * .28 / .5, G / .5], -1)[:, ::-1])
    for side in (0, math.pi):                                                              # kulplar
        n0, s0 = np.array([math.cos(side), math.sin(side), 0]), np.array([-math.sin(side), math.cos(side), 0]); t = np.linspace(0, math.pi, 60); base = n0 * .262 + UP * -.052; arc = base + s0 * (.060 * np.cos(t))[:, None] + n0 * (.012 + .050 * np.sin(t) ** .8)[:, None] + UP * (.030 * np.sin(t))[:, None]; tube(big, "hoca_copper", arc * k, .0078 * k * (1 + .10 * np.cos(t * 2)), 18, .4, C=[.40, .35, .9])
        for e in (-1, 1):
            c = base + s0 * .060 * e + n0 * .0015; u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(0, 2 * math.pi, 33), indexing="ij"); x, y = .030 * u * np.cos(v), .024 * u * np.sin(v); ang = np.arctan2((c + s0 * 0)[1], c[0]) + x / .264; zz = c[2] + y - .004; rr = np.interp(zz, Z[60:], R[60:]) + .0045 * np.clip((1 - u) / .15, 0, 1) ** .5 + .0002; D = np.stack([rr * np.cos(ang), rr * np.sin(ang), zz], -1) * k; F = D if e else D; sheet(big, "hoca_copper", D[:, ::-1], .4, np.broadcast_to([.45, .3, .85], D.shape))
            for dx, dy in ((-.016, 0), (.016, 0), (0, -.013)):                              # perçin başları
                an, zc = ang.mean() + dx / .264, c[2] + dy - .004; rc = np.interp(zc, Z[60:], R[60:]) + .0045; m = np.array([math.cos(an), math.sin(an), 0]); w = np.array([-math.sin(an), math.cos(an), 0]); p, b = np.meshgrid(np.linspace(0, math.pi / 2, 7), np.linspace(0, 2 * math.pi, 17), indexing="ij"); dome = (m * rc + UP * zc) + .0052 * np.sin(p)[..., None] * (np.cos(b)[..., None] * w + np.sin(b)[..., None] * UP) + (.0034 * np.cos(p))[..., None] * m; sheet(big, "hoca_copper", dome * k, .4, np.broadcast_to([.7, .15, 1.], dome.shape))
    if flip:
        for i, V in enumerate(big.v): W = V.copy(); W[:, 2] *= -1; W[:, 1] *= -1; big.v[i] = W                                        # yarım tur: ağız yere
    if lift:
        for V in big.v: V[:, 2] += lift
    if place:
        for i, V in enumerate(big.v): big.v[i] = ((np.asarray(V) * [1, -1, 1]) @ place[0].T + place[1]) * [1, -1, 1]                    # Big noktaları Y ekseni ters saklar
    big.export(folder)


# ---------- küçük eşyalar
def whistle(folder):
    """Kiraz düdük; hand_l'ye göre: avuçta başparmak yönünde durur, ağızlık yukarıda (+Z el ekseninin tersi)."""
    big = Big("HocaDuduk"); s = np.linspace(0, .145, 170); a = np.linspace(0, 2 * math.pi, 49); S, B = np.meshgrid(s, a, indexing="ij"); rad = .0082 + .0010 * step(.10, .145, S) - .0016 * np.exp(-((S - .118) / .003) ** 2) + sum(.0011 * np.exp(-((S - q) / .0016) ** 2) for q in (.086, .092, .112)); hole = sum(np.exp(-(((S - q) / .0030) ** 2 + ((np.abs((B - 1.57 + math.pi) % (2 * math.pi) - math.pi)) / .33) ** 2) ** 2) for q in (.022, .040, .058, .076)); rad = rad - .0042 * hole
    at = np.array([.082, -.026, .055]); axis = np.array([0, 0, -1.]); e1, e2 = np.array([1., 0, 0]), np.array([0, 1., 0]); P = at + S[..., None] * axis + (rad * np.cos(B))[..., None] * e1 + (rad * np.sin(B))[..., None] * e2; C = np.stack([.5 - .3 * hole + .1 * np.sin(S * 90), .15 + .7 * hole, 1 - .75 * hole], -1); sheet(big, "hoca_cherry", P[:, ::-1], .3, C[:, ::-1])
    for i, way in ((0, 1), (-1, -1)): ring = P[i, :-1]; c = ring.mean(0) - axis * .002 * way; n = len(ring); big.add("hoca_cherry", np.concatenate([c[None], ring]), [(0, 1 + (j + 1) % n, 1 + j)[::way] for j in range(n)], np.zeros((n + 1, 2)), [.3, .5, .5], False)
    big.export(folder)


def spoon(folder):
    """Şimşir kepçe, içinde yoğurt mayası; sağ elde değil sol elde, sapı avuçta."""
    big = Big("HocaKasik"); hand = np.array([.080, -.026, .075]); t = np.linspace(0, 1, 90); L = .40; P = hand - np.stack([.030 * np.sin(t * 2.2) + .05 * t ** 3 - .06 * t, .010 * t, L * t], -1); r = .0085 - .0022 * np.sin(math.pi * np.clip(t * 1.1, 0, 1)) + .0012 * np.sin(t * 40) * (t < .12); tube(big, "hoca_boxwood", P, r, 20, .4, C=[.5, .2, .95]); tip = P[-1]; d = (P[-1] - P[-6]) / np.linalg.norm(P[-1] - P[-6]); c = tip + d * .034; up = np.array([-1., 0, 0]); up = up - d * (up @ d); up /= np.linalg.norm(up); w = np.cross(d, up)
    for scale, mat, way, col in ((1., "hoca_boxwood", 1, [.5, .2, .9]), (.92, "hoca_boxwood", -1, [.55, .35, .7])):
        p, b = np.meshgrid(np.linspace(math.pi / 2, math.pi, 22), np.linspace(0, 2 * math.pi, 49), indexing="ij"); D = c + scale * (.043 * np.sin(p) * np.cos(b))[..., None] * d + scale * (.036 * np.sin(p) * np.sin(b))[..., None] * w + scale * (.024 * np.cos(p))[..., None] * up; D = D if way > 0 else D[:, ::-1]; sheet(big, mat, D, .3, np.broadcast_to(col, D.shape))
    b = np.linspace(0, 2 * math.pi, 49); rim = np.stack([c + k * (.043 * np.cos(b)[:, None] * d + .036 * np.sin(b)[:, None] * w) for k in (.92, 1.)]); sheet(big, "hoca_boxwood", rim, .3, np.broadcast_to([.6, .15, 1.], rim.shape)); q = np.linspace(0, .90, 14); Y = np.stack([c - up * .0045 + k * (.043 * np.cos(b)[:, None] * d + .036 * np.sin(b)[:, None] * w) + up * (.0035 * (1 - k ** 3) + .0011 * np.sin(b * 3 + k * 9) * k * (1 - k) * 4)[:, None] for k in q]); sheet(big, "hoca_yogurt", Y, .1, np.broadcast_to([.5, 0, 1.], Y.shape)); big.export(folder)


def look(folder, out):
    """Hızlı biçim denetimi."""
    import tailor
    for name, look_at, tall in (("HocaCane", (0, 0, .36), 1.16), ("HocaKazan", (0, 0, -.18), .80), ("HocaDuduk", (.082, -.026, -.02), .2), ("HocaKasik", (.10, -.03, -.14), .52)):
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=folder + "/" + name + ".glb"); parts = []
        for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
            me = ob.data; me.calc_loop_triangles(); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); V = (np.c_[V.reshape(-1, 3), np.ones(len(me.vertices))] @ np.array(ob.matrix_world).T)[:, :3] * [1, -1, 1]; F = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", F); F = F.reshape(-1, 3); K = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get("material_index", K)
            for i, m in enumerate(me.materials): parts.append((V.copy(), F[K == i][:, ::-1].copy(), {"hoca_walnut": (.30, .17, .09), "hoca_iron": (.4, .4, .4), "hoca_brass": (.7, .5, .2), "hoca_copper": (.70, .33, .18), "hoca_tin": (.6, .6, .6), "hoca_cherry": (.45, .18, .08), "hoca_boxwood": (.65, .48, .25)}.get(m.name, (.9, .9, .9))))
        tailor.preview(parts, out + "/on_" + name, ((0, 12), (90, 12)) if name != "HocaKazan" else ((0, 28), (90, -14)), look_at, tall, (520, 700))


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); cane(a[0]); kettle("HocaKazan", a[0]); kettle("HocaKazanTers", a[0], 1., True, place=(np.array([[0, -1., 0], [1., 0, 0], [0, 0, 1.]]), np.array([-.16, 0, 0]))); kettle("HocaYavru", a[0], .34); kettle("HocaKazanEl", a[0], place=in_hand()); whistle(a[0]); spoon(a[0])
    if len(a) > 1: look(a[0], a[1])
