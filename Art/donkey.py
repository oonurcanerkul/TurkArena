"""Nasreddin Hoca'nın eşeği: kendi çizimimiz. Kesitlerden örülen beden, tek tek tüy, semer, iskelet ve yürüyüş.
Ölçüler metre: +X hayvanın solu, +Y önü, +Z yukarı; sırtın ortası y = 0, ayaklar z = 0. Cidago yüksekliği 1,12 m.
Kullanım: blender -b --factory-startup -P Art/donkey.py -- <çalışma klasörü> <iş> [önizleme klasörü]     işler: beden, renk"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tailor import Field, blur, compact, edges, grid, normals, preview, smooth, step, tree

RNG = np.random.default_rng(41)
X = np.array([1., 0, 0])


def cubic(x, xs, ys):
    """Duraklardan taşmadan geçen yumuşak eğri (PCHIP). ys birden çok sütun olabilir."""
    xs = np.asarray(xs, float); ys = np.asarray(ys, float); ys = ys[:, None] if ys.ndim == 1 else ys; h = np.diff(xs)[:, None]; d = np.diff(ys, axis=0) / h; m = np.zeros_like(ys)
    w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]; same = d[:-1] * d[1:] > 0; m[1:-1] = np.where(same, (w1 + w2) / (w1 / np.where(same, d[:-1], 1) + w2 / np.where(same, d[1:], 1)), 0); m[0], m[-1] = d[0], d[-1]
    x = np.clip(np.asarray(x, float), xs[0], xs[-1]); i = np.clip(np.searchsorted(xs, x, side="right") - 1, 0, len(xs) - 2); t = ((x - xs[i]) / h[i, 0])[..., None]
    out = ys[i] * (1 + 2 * t) * (1 - t) ** 2 + h[i] * m[i] * t * (1 - t) ** 2 + ys[i + 1] * t * t * (3 - 2 * t) + h[i] * m[i + 1] * t * t * (t - 1); return out[..., 0] if out.shape[-1] == 1 else out


# ---------- kesitler
# Yarım kesit: üstten alta 22,5 derecede bir, en geniş yer 1
WITHERS, BARREL, CROUP = (0, .24, .50, .76, .93, 1., .90, .56, 0), (0, .40, .71, .90, .99, 1., .88, .55, 0), (0, .47, .80, .96, 1., .95, .83, .52, 0)
CREST = (0, .34, .60, .81, .95, 1., .93, .67, 0); SKULL = (0, .56, .87, .98, 1., .94, .80, .54, 0); ROUND = (0, .383, .707, .924, 1., .924, .707, .383, 0)


def ring(table, m=72):
    """Birim kesit: (m, 2) yan ve yukarı."""
    a = np.arange(m) / m * 2 * math.pi; q = np.abs((a + math.pi) % (2 * math.pi) - math.pi); w = cubic(q, np.linspace(0, math.pi, 9), table); return np.stack([w * np.where(a < math.pi, 1, -1), np.cos(q)], 1)


def closed(P):
    """(n, m, 3) kesitleri uçları kapalı ağa çevirir."""
    n, m = P.shape[:2]; I = np.arange(n * m).reshape(n, m); J = np.roll(I, -1, 1); F = np.stack([I[:-1], I[1:], J[1:], J[:-1]], -1).reshape(-1, 4); V = np.concatenate([P.reshape(-1, 3), P[0].mean(0)[None], P[-1].mean(0)[None]]); a, b = n * m, n * m + 1
    T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]], np.stack([I[0], J[0], np.full(m, a)], 1), np.stack([J[-1], I[-1], np.full(m, b)], 1)]); c = np.einsum("ij,ij->", V[T[:, 0]] - V.mean(0), np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])); return V, (T if c > 0 else T[:, ::-1])


def tube(stations, table=ROUND, n=60, sharp=1.):
    """Duraklar (x, y, z, ön/üst, arka/alt, yan). Ön yönü hayvanın orta düzleminde yola diktir."""
    S = np.array(stations, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(S[:, :3], axis=0), axis=1))]); Q = cubic(np.linspace(0, L[-1], n), L, S); C = Q[:, :3]; t = np.gradient(C, axis=0); t[:, 0] = 0; t /= np.linalg.norm(t, axis=1)[:, None]; u = np.cross(X, t); r = ring(table); up = r[None, :, 1]
    return closed(C[:, None] + X * (r[None, :, 0] * Q[:, 5:6])[..., None] + u[:, None] * (np.where(up > 0, up * Q[:, 3:4], up * Q[:, 4:5]))[..., None])


TORSO = (  # y, alt, üst, yarı en, biçim (0 cidago, 1 karın, 2 sağrı)
    (.512, .755, .880, .060, 0), (.490, .700, .930, .100, 0), (.450, .650, .985, .130, 0), (.400, .620, 1.040, .149, 0), (.350, .602, 1.078, .160, 0), (.300, .590, 1.104, .170, 0), (.240, .578, 1.106, .183, .15), (.160, .558, 1.084, .205, .6), (.060, .540, 1.066, .227, 1),
    (-.040, .534, 1.060, .239, 1), (-.140, .552, 1.066, .237, 1.3), (-.220, .600, 1.080, .224, 1.7), (-.300, .662, 1.092, .206, 2), (-.380, .716, 1.082, .186, 2), (-.450, .768, 1.050, .158, 2), (-.500, .818, 1.002, .116, 2), (-.530, .868, .952, .058, 2))
NECK = ((0, .300, .930, .162, .158, .104), (0, .400, 1.000, .138, .160, .090), (0, .500, 1.082, .118, .138, .075), (0, .600, 1.172, .106, .118, .067), (0, .680, 1.252, .100, .102, .064), (0, .738, 1.312, .080, .080, .056))
POLL, NOSE = np.array([0, .735, 1.325]), np.array([0, .643, -.766]); LONG = .455; FACE = np.cross(X, NOSE)                      # başın ekseni ve alın yönü
HEAD = ((0, .056, .062, .052), (.04, .066, .080, .065), (.10, .073, .100, .077), (.20, .076, .117, .088), (.32, .072, .120, .090), (.44, .064, .104, .079), (.56, .056, .083, .064), (.68, .051, .068, .054), (.80, .050, .063, .052), (.90, .052, .062, .055), (.96, .046, .054, .050), (1., .025, .032, .030))
FORE = ((.100, .430, .880, .070, .085, .055), (.116, .378, .770, .078, .086, .056), (.120, .318, .665, .062, .072, .048), (.117, .300, .580, .053, .058, .046), (.113, .300, .490, .042, .043, .038), (.110, .302, .410, .033, .033, .032), (.109, .304, .365, .034, .030, .034), (.109, .303, .330, .030, .030, .031),
        (.108, .300, .290, .021, .024, .021), (.107, .298, .210, .019, .024, .0185), (.107, .297, .165, .021, .027, .021), (.106, .298, .135, .026, .032, .026), (.106, .312, .105, .023, .025, .022), (.106, .326, .075, .027, .028, .028), (.106, .331, .050, .028, .028, .029))
HIND = ((.100, -.340, .940, .125, .125, .070), (.116, -.335, .820, .132, .135, .078), (.124, -.316, .720, .104, .125, .066), (.124, -.326, .645, .078, .098, .054), (.118, -.375, .555, .056, .064, .042), (.113, -.425, .485, .038, .044, .032), (.110, -.455, .430, .034, .044, .029), (.109, -.462, .385, .031, .034, .028),
        (.108, -.460, .330, .023, .027, .023), (.107, -.455, .240, .021, .025, .020), (.107, -.452, .180, .022, .028, .022), (.106, -.449, .145, .027, .033, .027), (.106, -.434, .112, .024, .026, .023), (.106, -.420, .080, .028, .028, .028), (.106, -.414, .052, .028, .028, .029))
TAIL = ((0, -.440, 1.030, .034, .034, .036), (0, -.516, .990, .027, .027, .030), (0, -.548, .920, .020, .021, .022), (0, -.560, .840, .017, .018, .018), (0, -.565, .740, .014, .015, .015), (0, -.566, .640, .012, .012, .012), (0, -.565, .560, .008, .008, .008))


def at(s, v, x=0.):
    """Baş üstünde yer: s boyunca (0 ense, 1 burun), v alna doğru, x sola."""
    return POLL + NOSE * LONG * s + FACE * v + X * x


def torso():
    S = np.array(TORSO); y = np.linspace(S[-1, 0], S[0, 0], 110); Q = cubic(y, S[::-1, 0], S[::-1, 1:]); T = [ring(t) for t in (WITHERS, BARREL, CROUP)]; k = Q[:, 3]; r = np.stack([np.where(q <= 1, T[0] + (T[1] - T[0]) * q, T[1] + (T[2] - T[1]) * (q - 1)) for q in k]); c, h = (Q[:, 0] + Q[:, 1]) / 2, (Q[:, 1] - Q[:, 0]) / 2
    return closed(np.stack([r[..., 0] * Q[:, 2:3], np.broadcast_to(y[:, None], r.shape[:2]), c[:, None] + r[..., 1] * h[:, None]], -1))


def head():
    S = np.array(HEAD); q = np.linspace(0, 1, 70); Q = cubic(q, S[:, 0], S[:, 1:]); r = ring(SKULL); up = r[None, :, 1]; return closed((POLL + NOSE * LONG * q[:, None])[:, None] + X * (r[None, :, 0] * Q[:, 2:3])[..., None] + FACE * np.where(up > 0, up * Q[:, 0:1], up * Q[:, 1:2])[..., None])


# ---------- uzaklık alanları
def join(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b + (a - b) * h - k * h * (1 - h)


def cut(a, b, k):
    return -join(-a, b, k)


class Room(Field):
    """x = 0 düzlemine göre simetrik ızgara."""
    def __init__(s, side, lo, hi, h):
        n = math.ceil(side / h); Field.__init__(s, (-n * h, *lo), ((n + 1) * h - 1e-6, *hi), h); s.P = None

    def both(s, a): return np.minimum(a, a[::-1])

    def ball(s, c, r, turn=None):
        """Yumru: c ortası, r yarıçapları; turn sütunları yarıçap yönleri."""
        d = [s.x - c[0], s.y - c[1], s.z - c[2]]; R = np.eye(3) if turn is None else np.asarray(turn, float); q = [sum(d[i] * R[i, k] for i in range(3)) / r[k] for k in range(3)]; k0 = np.sqrt(q[0] ** 2 + q[1] ** 2 + q[2] ** 2); return ((k0 - 1) * min(r) * (.6 + .4 * np.clip(k0, 0, 1.6))).astype(np.float32)

    def rod(s, a, b, ra, rb):
        a, b = np.asarray(a, float), np.asarray(b, float); t = b - a; d = [s.x - a[0], s.y - a[1], s.z - a[2]]; q = np.clip((d[0] * t[0] + d[1] * t[1] + d[2] * t[2]) / (t @ t), 0, 1); return (np.sqrt((d[0] - t[0] * q) ** 2 + (d[1] - t[1] * q) ** 2 + (d[2] - t[2] * q) ** 2) - ra - (rb - ra) * q).astype(np.float32)


def flesh(f):
    """Baş hariç bütün beden."""
    of = lambda part, band=.07: f.of(*part, band); d = of(torso()); n = of(tube(NECK, CREST)); d = join(d, n, .055)
    d = join(d, f.both(f.ball((.086, .350, .885), (.066, .110, .190), turn=turned(18))), .075)                                   # kürek ve omuz kası
    d = join(d, f.both(of(tube(FORE, n=120))), .040)
    d = join(d, f.both(f.ball((.066, .440, .770), (.060, .055, .090))), .075)                                                    # göğüs kasları
    d = join(d, f.both(of(tube(HIND, n=120))), .055)
    d = join(d, f.both(f.rod((.080, -.455, .940), (.114, -.415, .640), .068, .044)), .055)                                       # but arkası
    d = join(d, f.both(f.ball((.134, -.262, .660), (.036, .042, .055))), .045)                                                   # diz kapağı
    d = join(d, f.both(f.ball((.138, -.205, 1.018), (.034, .044, .032))), .060)                                                  # kalça kemiği
    d = cut(d, f.both(f.ball((.262, -.165, .905), (.050, .055, .095))), .060)                                                    # böğür çukuru
    d = join(d, f.both(f.rod((.113, -.446, .600), (.109, -.488, .465), .014, .014)), .034); d = join(d, f.both(f.ball((.109, -.497, .452), (.015, .017, .024))), .018)        # aşil kirişi, ökçe
    d = join(d, of(tube(TAIL)), .030); return d


def turned(deg, axis=0):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


FRAME = np.stack([X, NOSE, FACE], 1)                                                       # başın eksenleri
EYE, EYE_R = at(.350, .029, .0695), .0222
OUT = np.array([.90, .38, .20]); OUT /= np.linalg.norm(OUT)                                 # gözün baktığı yön
SLIT = NOSE - OUT * (NOSE @ OUT); SLIT /= np.linalg.norm(SLIT); SLIT = SLIT * math.cos(.20) + np.cross(OUT, SLIT) * math.sin(.20); LID = np.cross(SLIT, OUT) * -1


def skull(f):
    """Baş ve boynun üstü, ince ızgarada."""
    of = lambda part, band=.03: f.of(*part, band); d = join(of(head()), of(tube(NECK, CREST)), .040)
    d = join(d, f.ball((0, .705, 1.345), (.046, .060, .045)), .030); d = join(d, f.both(f.ball(at(.300, -.044, .061), (.028, .078, .070), FRAME)), .018)                                          # çiğneme kası
    d = join(d, f.both(f.rod(at(.415, .000, .073), at(.600, -.008, .051), .0050, .0035)), .036)                                  # yanak sırtı
    d = join(d, f.both(f.ball(at(.330, .050, .066), (.020, .036, .014), FRAME)), .020)                                           # kaş kemeri
    d = join(d, f.both(f.ball(at(.900, .008, .038), (.021, .036, .025), FRAME)), .018)                                           # burun kanadı
    d = join(d, f.ball(at(.900, -.052), (.031, .032, .019), FRAME), .016); d = join(d, f.ball(at(.955, -.004), (.038, .026, .030), FRAME), .016)                                       # çene ucu, üst dudak
    d = cut(d, f.both(f.rod(at(.46, .050, .078), at(.62, .040, .066), .007, .005)), .050)                                        # burun kemiğinin yanı
    d = cut(d, f.rod(at(.40, -.138, 0), at(.70, -.089, 0), .021, .013), .022)                                                    # çene kolları arası
    d = join(d, f.both(f.ball(EYE, (EYE_R + .0045,) * 3)), .012)                                                                 # göz küresi kapağın altında
    p = [f.x - EYE[0], f.y - EYE[1], f.z - EYE[2]]; dot = lambda a: p[0] * a[0] + p[1] * a[1] + p[2] * a[2]; u, v, w = dot(SLIT), dot(LID), dot(OUT); open_ = np.maximum(np.abs(v - .0006) - .0124 * (1 - (u / .0222) ** 2), -.02); lens = np.maximum(open_ * .8, .004 - w); d = cut(d, f.both(lens.astype(np.float32)), .0030)
    c = at(.915, .019, .0445); t1 = NOSE * .72 + FACE * .69; t1 /= np.linalg.norm(t1); n = X * .80 + NOSE * .55; n -= t1 * (n @ t1); n /= np.linalg.norm(n); hole = f.ball(c, (.0185, .0085, .022), np.stack([t1, np.cross(n, t1), n], 1)); d = cut(d, f.both(hole), .0045)                    # burun deliği
    q = [f.x, f.y - POLL[1], f.z - POLL[2]]; s, v = (q[1] * NOSE[1] + q[2] * NOSE[2]) / LONG, q[1] * FACE[1] + q[2] * FACE[2]; slab = np.maximum(np.abs(v - lip(s)) - .0006 - .0034 * step(.80, 1., s), (.795 - s) * LONG); d = cut(d, np.broadcast_to(slab, d.shape).astype(np.float32), .0035)          # dudak aralığı: durağan pozda ağız birkaç milimetre açıktır, animasyon kapatır
    return cut(d, f.ball(at(.905, -.027), (.025, .036, .0145), FRAME), .003)                                                     # ağız boşluğu, dişlerin yeri


def lip(s): return np.interp(s, (.20, .79, .84, .90, .955, .985, 1.02), (-.012, -.026, -.028, -.028, -.026, -.023, -.022))


def deep(P):
    """Baş kesitinin içindeki göreli yer: 1 yüzey, 0 eksen. Ağız içini dış deriden ayırır."""
    q = P - POLL; s = q @ NOSE / LONG; H = cubic(s, *(lambda a: (a[:, 0], a[:, 1:]))(np.array(HEAD))); v = q @ FACE; return np.hypot(P[:, 0] / H[:, 2], v / np.where(v > 0, H[:, 0], H[:, 1])), s, v


def teeth():
    """Kesici dişler: üstte ve altta altışar, yay üstünde; sararmış."""
    out = []
    for up in (1, -1):
        V, F = [], []
        for k in range(6):
            a = (k - 2.5) * .33; c = at(.875, 0) + X * .0215 * math.sin(a) + NOSE * (.0215 * math.cos(a) + (.004 if up > 0 else .001)); t = X * math.cos(a) - NOSE * math.sin(a); n = X * math.sin(a) + NOSE * math.cos(a); m = np.linspace(0, 2 * math.pi, 20, endpoint=False); rows = []
            for h, r in ((.0135, .85), (.008, 1.), (.0035, 1.), (.0012, .96), (.0004, .80), (.0003, .02)): rows.append(c + FACE * (lip(.90) + up * h) + t * (.0036 * r * np.sign(np.cos(m)) * np.abs(np.cos(m)) ** .6)[:, None] + n * (.0030 * r * np.sign(np.sin(m)) * np.abs(np.sin(m)) ** .7)[:, None])
            v, f = closed(np.stack(rows)); F.append(f + sum(map(len, V))); V.append(v)
        out.append((np.concatenate(V), np.concatenate(F)))
    return out


def body(folder, look=None):
    """Beden ve baş ağları; sonra ince oyma, kulak, toynak, göz ve renkler."""
    start = time.time(); f = Room(.30, (-.64, .025), (.80, 1.42), .0050); d = flesh(f); d = blur(d, 1); V, F = f.skin(d); print("GOVDE %d nokta %.0f sn" % (len(V), time.time() - start), flush=True)
    g = Room(.13, (.52, .88), (1.12, 1.48), .0022); e = blur(skull(g), 1); W, G = g.skin(e); print("BAS %d nokta %.0f sn" % (len(W), time.time() - start), flush=True)
    cutp, way = np.array([0, .600, 1.172]), np.array([0, .75, .66]); side = lambda P: (P - cutp) @ way; V, F, _ = compact(V, F[side(V[F].mean(1)) < .010]); W, G, _ = compact(W, G[side(W[G].mean(1)) > -.010]); V, W = smooth(V, edges(F), 2), smooth(W, edges(G), 1)
    V, W = etch(V, F), etch(W, G); V -= normals(V, F) * (.0009 * step(-.004, .010, side(V)))[:, None]; W -= normals(W, G) * (.0009 * step(.004, -.010, side(W)))[:, None]; parts = {"beden": (V, F), "bas": (W, G)}
    for name, made in (("kulak", ear()), ("goz", ball_mesh(EYE, EYE_R)), ("ontoynak", hoof(.326, .106)), ("arkatoynak", hoof(-.420, .106))):
        parts[name + "_l"] = made; parts[name + "_r"] = (made[0] * [-1, 1, 1], made[1][:, ::-1])
    parts["disust"], parts["disalt"] = teeth()
    skin = {k: paint(k, *p) for k, p in parts.items()}; np.savez_compressed(folder + "/e_beden.npz", **{k + "_" + q: a for k, p in parts.items() for q, a in zip("vfc", (*p, skin[k]))})
    if look: show([(*parts[k], skin[k]) for k in parts], look)
    print("BEDEN %d nokta, %d yuz %.0f sn" % (sum(len(p[0]) for p in parts.values()), sum(len(p[1]) for p in parts.values()), time.time() - start), flush=True)


def ball_mesh(c, r, n=40):
    a, b = np.meshgrid(np.linspace(0, math.pi, n), np.linspace(0, 2 * math.pi, 2 * n), indexing="ij"); P = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], -1) @ np.stack([SLIT, LID, OUT]); F = grid(P); V = P.reshape(-1, 3); nr = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); good = (nr * V[F].mean(1)).sum() > 0; return c + V * r, (F if good else F[:, ::-1])


def dent(V, N, line, wide, deep):
    """Bir çizgi boyunca yüzeyi içeri iter (deep eksi ise kabartır)."""
    line = np.asarray(line, float); far = np.full(len(V), 9.)
    for a, b in zip(line[:-1], line[1:]): t = b - a; q = np.clip((V - a) @ t / (t @ t), 0, 1); far = np.minimum(far, np.linalg.norm(V - a - q[:, None] * t, axis=1))
    return V - N * (deep * np.exp(-(far / wide) ** 2))[:, None]


def etch(V, F):
    """Kiriş, damar, kaburga, dudak çizgisi, göz kırışığı."""
    A = V.copy(); A[:, 0] = np.abs(A[:, 0]); s = np.where(V[:, 0] < 0, -1, 1); flip = np.array([1., 1, 1]) * np.stack([s, s * 0 + 1, s * 0 + 1], 1); N = normals(V, F) * flip
    r, q, v = deep(A); c = v - lip(q); out = step(.80, .90, r) * step(.70, .76, q) * step(.05, .03, np.abs(c)); A += N * (out * (.0013 * np.exp(-((np.abs(c) - .0068) / .0042) ** 2) - .0034 * np.exp(-(c / .0023) ** 2) * step(.735, .775, q) * step(.88, .83, q)))[:, None]          # dudak kenarı ve ağız köşesi
    for k, c in ((.0075, .0016), (.0135, .0012), (.020, .0008)): A = dent(A, N, [EYE + SLIT * u + LID * (.0145 + k * .7 - u * u * 16) + OUT * .012 for u in np.linspace(-.022, .022, 7)], .0016, c)                                  # üst kapak kıvrımları
    A = dent(A, N, [EYE + SLIT * u - LID * (.0165 - u * u * 14) + OUT * .012 for u in np.linspace(-.020, .024, 7)], .0018, .0014)
    A = dent(A, N, [(.128, .302, .30), (.127, .299, .22), (.127, .299, .165)], .0050, .0030); A = dent(A, N, [(.128, -.462, .35), (.127, -.457, .25), (.127, -.454, .18)], .0052, .0032)              # kemikle kiriş arası
    A = dent(A, N, [(.075, .43, .80), (.082, .47, .93), (.070, .55, 1.03), (.066, .63, 1.10)], .016, .0045)                         # boyun oluğu
    A = dent(A, N, [(.14, -.30, 1.02), (.165, -.35, .90), (.155, -.40, .78), (.13, -.41, .68)], .020, .0040); A = dent(A, N, [(.175, .235, 1.0), (.190, .245, .88), (.180, .262, .76)], .022, .0040)          # kaba et ve kürek arkası
    rib = step(.20, .10, A[:, 1]) * step(-.20, -.08, A[:, 1]) * step(.66, .74, A[:, 2]) * step(1.0, .92, A[:, 2]); A += N * (rib * .0003 * np.sin((A[:, 1] + .30 * (A[:, 2] - .85)) * 2 * math.pi / .052))[:, None]
    lump = sum(np.sin(A @ RNG.normal(0, 26, 3) + RNG.uniform(0, 6)) for _ in range(9)) / 9; A += N * (.0009 * lump * step(.10, .30, A[:, 2]))[:, None]; A[:, 0] *= s; return np.where(np.abs(V[:, :1]) < 1e-9, V, A)


def ear(n=70, m=44, long=.285):
    a = np.array([.33, -.13, .94]); a /= np.linalg.norm(a); o = np.array([.62, .78, 0.]); o -= a * (o @ a); o /= np.linalg.norm(o); w = np.cross(a, o); s = np.linspace(0, 1, n); u = np.linspace(-1, 1, m)
    half = cubic(s, (0, .06, .15, .30, .45, .60, .75, .88, .96, 1), (.024, .030, .037, .0425, .0435, .039, .030, .018, .0085, .0012)); al = np.radians(cubic(s, (0, .12, .30, .50, .75, 1), (165, 150, 108, 84, 66, 54))); R = half / np.sin(np.minimum(al, math.pi / 2)); base = np.array([.041, .708, 1.352])
    mid = base + a * (s * long)[:, None] + X * (-.022 * s ** 2 + .010 * np.sin(math.pi * s))[:, None] + np.array([0, 1., 0]) * (.012 * s ** 2)[:, None]; phi = al[:, None] * u; curl = R[:, None] * (1 - .10 * np.abs(u) ** 6 * step(.5, .1, s)[:, None])
    P = mid[:, None] + w * (curl * np.sin(phi))[..., None] + o * (R[:, None] * .40 - curl * np.cos(phi))[..., None]; t = np.gradient(P, axis=0); b = np.gradient(P, axis=1); N = np.cross(t, b); N /= np.maximum(1e-12, np.linalg.norm(N, axis=2))[..., None]; N *= np.sign((N[:, m // 2] @ -o).sum()); thick = (.0052 - .0026 * s)[:, None, None] * np.minimum(1, (1 - np.abs(u)) * 9 + .25)[None, :, None]
    Q = np.concatenate([P + N * thick * .5, (P - N * thick * .5)[:, ::-1]], 1); return closed(Q)


def hoof(y, x, n=40, m=64):
    """Tırnak: önü eğik, topuğu dar, üstünde büyüme halkaları; altı düz."""
    s = np.linspace(0, 1, n); z = .080 * (1 - s); a = np.arange(m) / m * 2 * math.pi; front, back = y + .0275 + .046 * s, y - .0285 + .017 * s; c, h = (front + back) / 2, (front - back) / 2; wide = .0290 + .0075 * s ** .8; co, si = np.cos(a), np.sin(a); ringy = .00022 * np.sin(z * 2 * math.pi / .0062) + .00030 * np.sin(z * 2 * math.pi / .0135 + 1)
    r = np.stack([x + (wide[:, None] + ringy[:, None]) * np.sign(si) * np.abs(si) ** .86 * (1 - .16 * step(.1, 1, -co)), c[:, None] + (h[:, None] + ringy[:, None]) * np.sign(co) * np.abs(co) ** np.where(co > 0, 1., .72), np.broadcast_to(z[:, None], (n, m))], -1); r[-1] = r[-1] * [1, 1, 1]; low = r[-1:].copy(); low[..., 0] = x + (low[..., 0] - x) * .97; low[..., 1] = c[-1] + (low[..., 1] - c[-1]) * .97; r[-1, :, 2] = .0025; return closed(np.concatenate([r, low]))


# ---------- renk
GREY, PALE, DARK, SKIN = np.array([.215, .190, .165]), np.array([.560, .500, .430]), np.array([.030, .024, .021]), np.array([.045, .038, .037])
RIM, HOLLOW = np.array([.150, .102, .090]), np.array([.026, .0155, .0150])                   # kulağın içi: kenar ve dip


def noise(P, size, seed, turns=14):
    r = np.random.default_rng(seed); return sum(np.sin(P @ (r.normal(0, 1, 3) / size) + r.uniform(0, 6.28)) for _ in range(turns)) / math.sqrt(turns / 2)


def marks(P, N):
    """Tüyün yeri: (ak, koyu, çıplak ten) payları."""
    x, y, z = np.abs(P[:, 0]), P[:, 1], P[:, 2]; w = noise(P, .030, 3) * .5 + noise(P, .011, 4) * .35; s = (P - POLL) @ NOSE / LONG; v = (P - POLL) @ FACE; face = step(-.02, .06, s) * step(-.17, -.14, v)
    pale = step(-.30, -.78, N[:, 2] + .06 * w) * step(.40, .52, z) * (1 - face); pale = np.maximum(pale, step(.690, .600, z + .012 * w) * step(.30, .44, z) * step(.115, .085, x) * .9)                                              # karın, bacakların içi
    pale = np.maximum(pale, face * step(.655, .725, s + .012 * w)); eye = np.linalg.norm(np.abs(P) * [1, 0, 0] + P * [0, 1, 1] - EYE, axis=1); pale = np.maximum(pale, face * step(.056, .034, eye + .003 * w) * .92); pale = np.maximum(pale, step(-.55, -.85, N[:, 2]) * step(.95, 1.0, z) * .55)                   # burun, göz çevresi, gerdan
    pale = np.maximum(pale, step(.32, .16, z) * .28)
    stripe = step(.0150, .0095, x + .0016 * w) * step(.42, .34, y) * step(.55, .9, N[:, 2]); tail = step(-.50, -.53, y) * step(.98, .93, z); cross = step(.0150, .0090, np.abs(y - .268 - .10 * (1.09 - z) + .004 * w)) * step(.795, .855, z + .01 * w) * step(.60, .66, z) * step(.36, .30, y); mane = step(.017, .010, x) * step(.34, .40, y) * step(.3, .7, N[:, 2] - N[:, 1] * .4) * (1 - face)
    bars = step(.35, .75, np.sin(z * 2 * math.pi / .046 + 1.2 * w)) * step(.25, .31, z) * step(.50, .43, z) * .45; dark = np.maximum.reduce([stripe, tail * .8, cross, mane, bars * step(.02, .06, x)]); dark = np.maximum(dark, step(.115, .085, z) * .75)
    nose = np.linalg.norm(np.abs(P) * [1, 0, 0] + P * [0, 1, 1] - at(.915, .019, .050), axis=1); edge = np.abs(v - lip(s)) + .06 * np.clip(.775 - s, 0, 1); bare = face * np.maximum.reduce([step(.030, .016, nose), step(.013, .005, edge) * .8, step(.955, 1.0, s) * .75, step(.0300, .0245, eye) * .95]); return pale, dark, bare


def conch(k, e, s, m):
    """Kulağın içi: kenarda tüylü ve soluk, içeri ve dibe doğru koyulaşan pembemsi gri deri; boyuna uzanan ince kıllar. e: kenara uzaklık (sütun), s: dipten uca."""
    n = len(s); d = np.zeros(n); d[:-2] = e / (m / 2 - 1); col = np.zeros(n); col[:-2] = k % m; deep = np.clip(step(.05, .62, d) * (1 - .40 * step(.35, .95, s)) + .55 * step(.30, .0, s), 0, 1)[:, None]; C = RIM + (HOLLOW - RIM) * deep
    P = np.stack([col, s * 7, 0 * s], 1); hair = step(.25, 1.5, noise(P, .55, 51)) * (.75 - .45 * deep[:, 0]) + .10 * noise(P, 1.6, 52) * (1 - deep[:, 0]); return np.clip(C + (PALE * .50 - C) * np.clip(hair, 0, 1)[:, None] * .55, .006, 1)


def paint(name, V, F):
    N = normals(V, F)
    if name.startswith("dis"): h = np.abs((V - POLL) @ FACE - lip(.90)); return np.array([.52, .42, .25]) * (1 - .55 * step(.004, .013, h))[:, None]
    if name.startswith("goz"):
        c = EYE * [1 if name.endswith("l") else -1, 1, 1]; Q = (V - c) * [1 if name.endswith("l") else -1, 1, 1] / EYE_R; u, v = Q @ SLIT, Q @ LID; r = np.hypot(u, v); pupil = step(1.15, .85, np.hypot(u / .50, v / .24)); iris = step(.80, .70, r); streak = .75 + .35 * np.sin(np.arctan2(v, u) * 41) * step(.3, .6, r); return (np.array([.060, .040, .032]) * (1 - iris)[:, None] + np.array([.085, .034, .010]) * (iris * streak)[:, None]) * (1 - pupil)[:, None] + .002
    if "toynak" in name: band = .5 + .5 * np.sin(V[:, 2] * 2 * math.pi / .0135 + noise(V, .02, 8)); return np.array([.085, .070, .060]) * (.65 + .55 * band)[:, None] * (.75 + .25 * step(0, .02, V[:, 2]))[:, None]
    if name.startswith("kulak"):
        s = np.clip((V[:, 2] - 1.352) / .25, 0, 1); q = V * [1 if name.endswith("l") else -1, 1, 1]; m = 44; inner = np.zeros(len(V)); k = np.arange(len(V) - 2) % (2 * m); inner[:-2] = k >= m; edge = np.zeros(len(V)); e = np.minimum(k % m, m - 1 - k % m); edge[:-2] = step(6, 1, e); dark = np.maximum(step(.80, .93, s + .03 * noise(V, .01, 5)), edge * step(.1, .4, s) * .9); C = np.where(inner[:, None] > 0, conch(k, e, s, m), GREY * .95); return C + (DARK - C) * dark[:, None]
    pale, dark, bare = marks(V, N); tone = 1 + .10 * noise(V, .045, 6) + .06 * noise(V, .012, 7); top = step(.62, 1.05, V[:, 2]); C = GREY * (1.12 - .20 * top)[:, None]; C = C + (PALE - C) * pale[:, None]; C = C * tone[:, None]; C = C + (DARK - C) * dark[:, None]; C = C + (SKIN - C) * bare[:, None]; r, s, v = deep(V); gum = step(.86, .78, r) * step(.78, .81, s) * step(1.02, .99, s) * step(.030, .022, np.abs(v - lip(s))); return C + (np.array([.105, .034, .030]) - C) * gum[:, None]


def show(parts, path, views=None):
    """Boyalı önizleme."""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = "BLENDER_WORKBENCH"; sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "VERTEX"; sh.show_cavity = True; sh.cavity_type = "BOTH"; sh.show_shadows = True
    from mathutils import Vector
    for i, (V, F, C) in enumerate(parts):
        me = bpy.data.meshes.new("p%d" % i); me.from_pydata((V * [1, -1, 1]).tolist(), [], F[:, ::-1].tolist()); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); c = me.color_attributes.new(name="Col", type="FLOAT_COLOR", domain="POINT"); c.data.foreach_set("color", np.concatenate([C, np.ones((len(C), 1))], 1).astype(np.float32).ravel()); me.color_attributes.active_color = c; o = bpy.data.objects.new("p%d" % i, me); sc.collection.objects.link(o)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"
    for name, look, tall, size, turns in views or (("/esek", (0, .20, .78), 2.0, (1000, 860), ((90, 4), (35, 12), (0, 5), (180, 10))), ("/esekbas", (0, .88, 1.28), .74, (800, 760), ((90, 0), (30, 10)))):
        cam.data.ortho_scale = tall; sc.render.resolution_x, sc.render.resolution_y = size
        for k, (turn, up) in enumerate(turns): a, b = math.radians(turn), math.radians(up); d = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))); cam.location = Vector((look[0], -look[1], look[2])) + d * 3; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = "%s%s_%d.png" % (path, name, k); bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]; folder, job = args[0], args[1]; look = args[2] if len(args) > 2 else None; os.makedirs(folder, exist_ok=True)
    if job == "beden": body(folder, look)
    if job == "renk":                                                                       # biçim aynı kalır, e_beden.npz içindeki renkler yenilenir
        d = dict(np.load(folder + "/e_beden.npz")); d.update({q[:-2] + "_c": paint(q[:-2], d[q], d[q[:-2] + "_f"]) for q in list(d) if q.endswith("_v")}); np.savez_compressed(folder + "/e_beden.npz", **d)