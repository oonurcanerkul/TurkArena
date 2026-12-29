"""Eşeğin koşumu: keçe, çul, saman minderli ahşap semer, kilim heybe, kolan, göğüslük, paldum, boncuklu yular, çan ve yular ipi.
Her parça ölçüsünü Art/donkey.py'nin bedeninden alır; bedene ışın atılarak giydirilir.
Kullanım: blender -b --factory-startup -P Art/donkey_tack.py -- <çalışma klasörü> kosum [önizleme klasörü]     çıktı: e_kosum.npz"""
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import donkey as D
from donkey import FACE, LONG, NOSE, POLL, X, at, closed, cubic
from tailor import UVS, Dress, compact, edges, grid, normals, outward, rope, smooth, step, stitches, tree

RNG = np.random.default_rng(12)
AXIS = .82                                                                                 # gövde ekseninin yüksekliği
SEAT = (-.14, 1.156)                                                                       # Hoca'nın oturduğu yer: y ve minderin üstü
UNIT = {"donkey_heybe": (.28, .32), "donkey_cul": (.48, .48), "donkey_kolan": (.046, .046)}   # bir dokunun kapladığı kumaş (m); öbürleri terzideki gibi yarım metre


class Back:
    """Gövdenin açılmış hali: (y, açı) -> yer ve yön. Açı 0 sırt, + sol yan, 180 karın."""
    def __init__(s, V, F):
        s.y = np.arange(-.60, .5601, .005); s.a = np.arange(-180., 181., 2.); b = tree(V, F); P = np.zeros((len(s.y), len(s.a), 3)); r = np.radians(s.a)
        for i, y in enumerate(s.y):
            for k, q in enumerate(r):
                d = np.array([math.sin(q), 0, math.cos(q)]); hit = b.ray_cast((np.array([0, y, AXIS]) + d * .6).tolist(), (-d).tolist(), .6)[0]; P[i, k] = hit if hit is not None else (0, y, AXIS)
        R = np.hypot(P[..., 0], P[..., 2] - AXIS)
        for _ in range(9): Q = np.pad(R, 1, "edge"); R = (4 * R + Q[:-2, 1:-1] + Q[2:, 1:-1] + Q[1:-1, :-2] + Q[1:-1, 2:]) / 8
        s.r = R; g = np.stack([R * np.sin(r), np.broadcast_to(s.y[:, None], R.shape), AXIS + R * np.cos(r)], -1); n = np.cross(np.gradient(g, axis=0), np.gradient(g, axis=1)); n /= np.maximum(1e-9, np.linalg.norm(n, axis=2))[..., None]; s.n = n * np.sign((n * (g - np.stack([g[..., 0] * 0, g[..., 1], g[..., 0] * 0 + AXIS], -1))).sum(2))[..., None]

    def look(s, y, a, table):
        i = np.clip((np.asarray(y) - s.y[0]) / .005, 0, len(s.y) - 1.001); k = np.clip((np.asarray(a) + 180) / 2, 0, len(s.a) - 1.001); i, k = np.broadcast_arrays(i, k); i0, k0 = i.astype(int), k.astype(int); u, v = i - i0, k - k0
        if table.ndim == 3: u, v = u[..., None], v[..., None]
        return (table[i0, k0] * (1 - u) + table[i0 + 1, k0] * u) * (1 - v) + (table[i0, k0 + 1] * (1 - u) + table[i0 + 1, k0 + 1] * u) * v

    def at(s, y, a, off=0.):
        """Yüzeyden dışarı off kadar uzakta."""
        y, a = np.broadcast_arrays(np.asarray(y, float), np.asarray(a, float)); r = np.radians(a); R = s.look(y, a, s.r); n = s.look(y, a, s.n); n = n / np.maximum(1e-9, np.linalg.norm(n, axis=-1))[..., None]; return np.stack([R * np.sin(r), y, AXIS + R * np.cos(r)], -1) + n * np.asarray(off)[..., None]


def drape(d, mat, body, ys, as_, lo, hi, uv, tone=.5, ny=120, na=160, k=7):
    """Kenarları yuvarlak dönen kalın kumaş. ys, as_: kenarlar (sayı ya da öbür eksenin fonksiyonu); lo, hi: alt ve üst yüzün bedenden uzaklığı."""
    t = np.linspace(0, 1, k + 1)[1:] * math.pi; pad = lambda n: (np.concatenate([np.zeros(k), np.linspace(0, 1, n), np.ones(k)]), np.concatenate([t[::-1], np.zeros(n), t]), np.concatenate([-np.ones(k), np.zeros(n), np.ones(k)])); u, fu, su = pad(ny); v, fv, sv = pad(na); U, V = np.meshgrid(u, v, indexing="ij")
    f = lambda q, w: q(w) if callable(q) else np.full_like(w, q); y = f(ys[0], V) + (f(ys[1], V) - f(ys[0], V)) * U; a = f(as_[0], U) + (f(as_[1], U) - f(as_[0], U)) * V; H, L = f2(hi, U, V), f2(lo, U, V); r = (H - L) / 2
    y = y + su[:, None] * np.sin(fu)[:, None] * r; a = a + np.degrees(sv[None] * np.sin(fv)[None] * r / .24); off = np.maximum(L, H - r * (1 - np.cos(fu))[:, None] - r * (1 - np.cos(fv))[None]); P = body.at(y, a, off); F = grid(P); W = P.reshape(-1, 3); F = outward(W, F, W.mean(0) * [0, 1, 0] + [0, 0, AXIS]); d.add(mat, W, F, uv(U, V, y, a).reshape(-1, 2), tone); return y, a


def f2(q, u, v): return q(u, v) if callable(q) else np.full_like(u, q)


def curve(points, n=None, gap=.004):
    """Verilen yerlerden geçen yumuşak yol."""
    Q = np.array(points, float); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); return cubic(np.linspace(0, L[-1], n or max(8, int(L[-1] / gap))), L, Q)


def onto(tree_, P, V, F, soft=12):
    """Yolu en yakın deriye oturtur; (yer, yön)."""
    N0 = normals(V, F); hits = [tree_.find_nearest(p) for p in P.tolist()]; Q = np.array([h[0] for h in hits], float); N = np.array([N0[F[h[2]]].mean(0) for h in hits]); E = np.stack([np.arange(len(P) - 1), np.arange(1, len(P))], 1); Q, N = smooth(Q, E, soft), smooth(N, E, soft * 2); return Q, N / np.linalg.norm(N, axis=1)[:, None]


def band(d, mat, P, N, wide, thick=.0035, lift=.0045, tone=.5, close=False, start=0.):
    """Yol boyunca dokuma kolon ya da deri kayış."""
    T = np.gradient(P, axis=0) if not close else np.roll(P, -1, 0) - np.roll(P, 1, 0); T /= np.maximum(1e-9, np.linalg.norm(T, axis=1))[:, None]; B = np.cross(T, N); B /= np.maximum(1e-9, np.linalg.norm(B, axis=1))[:, None]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]) + start
    c = np.array([(-.5, .5), (-.46, .92), (-.25, 1.), (0, 1.), (.25, 1.), (.46, .92), (.5, .5), (.46, .06), (0, 0), (-.46, .06), (-.5, .5)]); R = P[:, None] + B[:, None] * (c[:, 0] * wide)[None, :, None] + N[:, None] * (lift + c[:, 1] * thick)[None, :, None]
    if close: R = np.concatenate([R, R[:1]]); L = np.append(L, L[-1] + np.linalg.norm(P[0] - P[-1]))
    V = R.reshape(-1, 3); F = grid(R); nr = normals(V, F); mid = np.repeat(np.concatenate([P, P[:1]]) if close else P, len(c), 0); F = F if ((V - mid - np.repeat(np.concatenate([N, N[:1]]) if close else N, len(c), 0) * (lift + thick / 2)) * nr).sum() > 0 else F[:, ::-1]
    unit = UNIT.get(mat, (UVS, UVS)); uv = np.stack(np.broadcast_arrays(L[:, None] / unit[0], (c[None, :, 0] + .5) * wide / (wide if mat == "donkey_kolan" else unit[1])), -1); d.add(mat, V, F, uv.reshape(-1, 2), tone); return B


def lathe(d, mat, at_, axis, prof, m=40, lobes=0, deep=0., tone=.5, uv=.1):
    """Eksen boyunca (uzaklık, yarıçap) kesitinden döner cisim; lobes püskül iplikleri."""
    z = np.asarray(axis, float); z = z / np.linalg.norm(z); x = np.cross(z, [.3, .9, .1]); x /= np.linalg.norm(x); y = np.cross(z, x); S = np.array(prof, float); a = np.linspace(0, 2 * math.pi, m + 1); q = 1 - deep * (.5 + .5 * np.cos(a * lobes)) * step(0, 1, np.linspace(0, 1, len(S)) * 4)[:, None] if lobes else np.ones((len(S), m + 1))
    P = np.asarray(at_, float) + z * S[:, None, :1] + (S[:, 1:2] * q * np.cos(a))[..., None] * x + (S[:, 1:2] * q * np.sin(a))[..., None] * y; V = P.reshape(-1, 3); F = grid(P); c = np.asarray(at_) + z * np.repeat(S[:, :1], m + 1, 0); nr = normals(V, F); F = F if ((V - c) * nr).sum() > 0 else F[:, ::-1]; L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(S, axis=0).T))]); d.add(mat, V, F, np.stack(np.broadcast_arrays(a[None] / (2 * math.pi) * uv / UVS, L[:, None] / UVS), -1).reshape(-1, 2), tone)


def tassel(d, mat, at_, down=(0, 0, -1), long=.05, r=.008, knot="hoca_gold"):
    lathe(d, mat, at_, down, [(0, .0005), (.002, r * .55), (r * .7, r * .95), (r * 1.4, r * .80), (r * 1.7, r * .62)], 24); lathe(d, knot, np.asarray(at_) + np.asarray(down) * r * 1.65, down, [(0, r * .60), (.0008, r * .74), (.0035, r * .74), (.0043, r * .60)], 20)
    s = np.linspace(0, 1, 9); lathe(d, mat, np.asarray(at_) + np.asarray(down) * (r * 1.65 + .003), down, [(long * q, r * (.62 + .62 * q ** .6 - .10 * q ** 4)) for q in s] + [(long * 1.0, r * .3)], 48, 12, .34)


def bead(d, c, r, color=(.010, .10, .42)):
    """Cam boncuk: rengi köşe renginden gelir."""
    a, b = np.meshgrid(np.linspace(0, math.pi, 10), np.linspace(0, 2 * math.pi, 17), indexing="ij"); P = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a) * .86], -1); V = P.reshape(-1, 3); F = grid(P); n = (np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * V[F].mean(1)).sum(); d.add("donkey_bead", np.asarray(c) + V * r, F if n > 0 else F[:, ::-1], np.zeros((len(V), 2)), .5); d.parts[-1].append(np.broadcast_to(np.array(color), (len(V), 3)).copy())


def charm(d, c, n, r=.021):
    """Nazar boncuğu: lacivert, ak, mavi, kara halkalı yassı cam."""
    n = np.asarray(n, float) / np.linalg.norm(n); x = np.cross(n, [.2, .1, 1.]); x /= np.linalg.norm(x); y = np.cross(n, x); q = np.array([(0, .32), (.20, .32), (.21, .32), (.40, .31), (.41, .31), (.66, .26), (.67, .26), (.90, .15), (1., 0), (.9, -.14), (.5, -.18), (0, -.18)]); a = np.linspace(0, 2 * math.pi, 37); P = np.asarray(c) + ((q[:, :1] * np.cos(a))[..., None] * x + (q[:, :1] * np.sin(a))[..., None] * y + q[:, 1][:, None, None] * n) * r; V = P.reshape(-1, 3); F = grid(P); nr = normals(V, F); F = F if ((V - np.asarray(c)) * nr).sum() > 0 else F[:, ::-1]
    ringy = np.array([(.004, .004, .006)] * 2 + [(.05, .32, .62)] * 2 + [(.80, .80, .76)] * 2 + [(.006, .035, .24)] * 6); d.add("donkey_bead", V, F, np.zeros((len(V), 2)), .5); d.parts[-1].append(np.repeat(ringy, 37, 0))


# ---------- parçalar
def saddle(d, b):
    flat = lambda u, v, y, a: np.stack([y / UVS, np.radians(a) * .24 / UVS], -1); wave = lambda u, v: .0012 * np.sin(u * 23 + v * 9) + .0010 * np.sin(v * 31 - u * 7)
    drape(d, "donkey_felt", b, (lambda v: -.415 + .012 * np.cos((v - .5) * math.pi * 2), lambda v: .305 - .018 * np.cos((v - .5) * math.pi * 2)), (-99, 99), .003, lambda u, v: .0145 + wave(u, v), flat, ny=150, na=190)                                                                                                         # keçe
    for y in (-.398, .286): Q = np.linspace(-95, 95, 150); drape(d, "donkey_piping", b, (y - .006, y + .006), (-96, 96), .013, .0175, flat, ny=6, na=150, k=4)                                             # kenar biyesi
    for s in (-1, 1): drape(d, "donkey_piping", b, (-.398, .286), (s * 95 - 1.4, s * 95 + 1.4), .013, .0175, flat, ny=160, na=6, k=4)
    drape(d, "donkey_cul", b, (-.375, .262), (-88, 88), lambda u, v: .0145 + wave(u, v), lambda u, v: .0200 + wave(u, v) + .0012 * np.sin(u * 40), lambda u, v, y, a: np.stack([y / .48, np.radians(a) * .24 / .48 + .13], -1), ny=150, na=180)                                                                                           # çul
    for s in (-1, 1):                                                                       # saman dolu iki yastık
        puff = lambda u, v: .021 + .040 * (np.sin(math.pi * np.clip(v, 0, 1)) ** .55) * (np.sin(math.pi * np.clip(u, 0, 1)) ** .28) + .0016 * np.sin(u * 37 + s) + .0014 * np.sin(v * 21 + u * 11); drape(d, "donkey_sack", b, (-.345, .062), (s * 7, s * 78) if s > 0 else (-78, -7), .0195, puff, flat, ny=120, na=90)
        for q in (.18, .50, .82):                                                           # yastığın dikiş sıraları
            y = np.linspace(-.325, .042, 46); a = s * (7 + 71 * q); P = b.at(y, np.full_like(y, a), puff(np.linspace(.05, .95, 46), np.full(46, q)) + .0006); stitches(d, "hoca_cord", P[:-1] + (P[1:] - P[:-1]) * .15, P[:-1] + (P[1:] - P[:-1]) * .72, normals_of(P[:-1], a), .0011)
        for q in (24, 43, 62):                                                              # yan tahtalar
            n = 90; t = np.linspace(0, 1, n); y = -.375 + .465 * t; end = np.sin(math.pi * np.clip(t, .004, .996)) ** .10; c = np.linspace(0, 2 * math.pi, 25); w, h = 3.6 * end, .0085 * end; A = s * q + w[:, None] * np.sign(np.cos(c)) * np.abs(np.cos(c)) ** .5; O = .066 + h[:, None] * np.sign(np.sin(c)) * np.abs(np.sin(c)) ** .5 + (.0006 * np.sin(t * 61 + q))[:, None]; P = b.at(y[:, None], A, O); solid(d, "donkey_wood", P, lambda V: np.stack([V[:, 1], (V[:, 0] + V[:, 2]) * .7], 1) / UVS, .5 + .12 * math.sin(q))
    for y, top in ((.052, .105), (-.338, .088)):                                             # ön ve arka kaş
        a = np.linspace(-68, 68, 140); q = a / 68; low = .062 - .012 * np.abs(q) ** 3; tall = .040 + (top - .040) * np.exp(-(q / .33) ** 2) * (1 - .10 * np.cos(q * 9)) + .006 * np.cos(q * math.pi * 3); c = np.linspace(0, 2 * math.pi, 29); co, si = np.sign(np.cos(c)) * np.abs(np.cos(c)) ** .42, np.sign(np.sin(c)) * np.abs(np.sin(c)) ** .42; end = np.sin(math.pi * np.clip((q + 1) / 2, .004, .996)) ** .12
        P = b.at(y + .0135 * end[:, None] * co, np.broadcast_to(a[:, None], (140, 29)), low[:, None] + tall[:, None] * end[:, None] * (.5 + .5 * si)); solid(d, "donkey_wood", P, lambda V: np.stack([np.arctan2(V[:, 0], V[:, 2] - AXIS) * .3, V[:, 1] * 1.3 + V[:, 2] * .9], 1) / UVS, .42)
        for q in (-62, -43, -24, 24, 43, 62):                                               # tahtaları kaşa bağlayan sırım
            for k in (-1, 1): c = np.linspace(0, 2 * math.pi, 30, endpoint=False); L = b.at(y + k * .004 + .0168 * np.cos(c), q + k * 1.0 + .9 * np.sin(c), .0775 + .0235 * np.sin(c)); rope(d, "hoca_cord", L, L - L.mean(0), .0024, 1, close=True, lift=0)
    for k in range(3):                                                                      # üst üste katlanmış oturma minderi
        z = .080 + k * .0145; j = RNG.normal(0, .004, 4); drape(d, "donkey_cul", b, (-.300 + j[0], .018 + j[1]), (-46 + 200 * j[2], 46 + 200 * j[3]), z, z + .0140, lambda u, v, y, a: np.stack([np.radians(a) * .30 / .48 + .2 * k, y / .48 + .31 * k], -1), ny=70, na=90)


def normals_of(P, a): r = math.radians(a); return np.broadcast_to(np.array([math.sin(r), 0, math.cos(r)]), P.shape).copy()


def solid(d, mat, P, uv, tone=.5):
    """Kesit halkalarından kapalı parça (son sütun ilkinin aynısı)."""
    V, F = closed(P[:, :-1]); d.add(mat, V, F, uv(V), tone)


def bags(d, b):
    """Heybe: sırttan aşan dokuma, iki yanda dolu göz, ağzında ilmek, altında püskül."""
    y0, y1 = .072, .300; drape(d, "donkey_cul", b, (y0 + .012, y1 - .012), (-66, 66), .0235, .0290, lambda u, v, y, a: np.stack([y / .48 + .1, np.radians(a) * .24 / .48 + .40], -1), ny=60, na=130)
    for s in (-1, 1):
        lo, hi = 50, 124; fill = lambda u, v: (np.sin(math.pi * np.clip(u, 0, 1)) ** .5) * (np.clip(v, 0, 1) ** .7) * (1 - np.clip(v, 0, 1) ** 6 * .85); sag = lambda u, v: .034 + .056 * fill(u, v if s > 0 else 1 - v) + .003 * np.sin(u * 13 + 2 * v)
        def uv(u, v, y, a): q = v if s > 0 else 1 - v; return np.stack([u if s < 0 else 1 - u, 1 - q], -1)
        drape(d, "donkey_heybe", b, (y0, y1), (lo, hi) if s > 0 else (-hi, -lo), .0275, sag, uv, ny=110, na=130, k=8)
        n = 13; y = np.linspace(y0 + .012, y1 - .012, n); low = b.at(y, np.full(n, s * (hi + .4)), np.full(n, .037))
        for i, p in enumerate(low): tassel(d, ("donkey_yarn_red", "donkey_yarn_blue", "donkey_yarn_gold")[i % 3], p + [0, 0, .004], (s * .10, 0, -1), .040 + .004 * math.sin(i * 2.1), .0062, "hoca_cord")
        t = np.linspace(y0 + .010, y1 - .010, 12)
        for i, q in enumerate(t[:-1]): c = np.linspace(0, 2 * math.pi, 24, endpoint=False); L = b.at(q + .010 + .0105 * np.cos(c), s * (lo + 3.0 + 1.7 * np.sin(c)), .0365 + .0022 * np.cos(2 * c + i)); rope(d, "hoca_cord", L, normals_of(L, s * 52), .0017, 2, .008, close=True)          # ağzı kapatan ilmekler


def belly(d, b):
    """Kolan, göğüslük ve paldum."""
    a = np.linspace(80, 280, 170); a = np.where(a > 180, a - 360, a); y = .118 + .020 * np.sin(np.linspace(0, math.pi, 170)); P = b.at(y, a, 0.); N = b.look(y, a, b.n); N /= np.linalg.norm(N, axis=1)[:, None]; E = np.stack([np.arange(169), np.arange(1, 170)], 1); P, N = smooth(P, E, 8), smooth(N, E, 16); band(d, "donkey_kolan", P, N, .058, .0045, .008)


def around(tree_, centre, zs, turns, V, F):
    """Yatay ışınlarla gövdenin önünü ya da arkasını dolanan yol."""
    N0 = normals(V, F); P, N, have = [], [], []
    for i, (z, q) in enumerate(zip(zs, np.radians(turns))):
        d = np.array([math.sin(q), math.cos(q), 0]); h = tree_.ray_cast((np.array([0, centre, z]) + d * .7).tolist(), (-d).tolist(), .66)
        if h[0] is not None: P.append(tuple(h[0])); N.append(N0[F[h[2]]].mean(0)); have.append(i)
    fill = lambda A: np.stack([np.interp(np.arange(len(zs)), have, np.array(A)[:, k]) for k in range(3)], 1); P, N = fill(P), fill(N)          # kuyruğun altında deri yok: iki yandan tamamlanır
    E = np.stack([np.arange(len(P) - 1), np.arange(1, len(P))], 1); P, N = smooth(np.array(P, float), E, 20), smooth(np.array(N), E, 40); return P, N / np.linalg.norm(N, axis=1)[:, None]


def straps(d, V, F, bare):
    t = tree(V, F); q = np.linspace(-92, 92, 220); P, N = around(t, .275, .905 - .095 * np.cos(np.radians(q)) ** 2, q, V, F); band(d, "donkey_kolan", P, N, .046, .0045, .008)                                                                                                  # göğüslük
    for i in np.linspace(34, 185, 9).astype(int): tassel(d, ("donkey_yarn_red", "donkey_yarn_blue", "donkey_yarn_gold")[i % 3], P[i] + N[i] * .012 - [0, 0, .021], (N[i][0] * .1, N[i][1] * .1, -1), .058, .0088)
    for i in np.linspace(26, 193, 24).astype(int): bead(d, P[i] + N[i] * .0165 + [0, 0, .0010], .0062)
    u = tree(*bare); q = np.linspace(88, 272, 220); P, N = around(u, -.350, 1.000 - .115 * np.cos(np.radians(q - 180)) ** 2, q, *bare); band(d, "donkey_kolan", P, N, .042, .0045, .008)                                                                                                      # paldum
    for i in (30, 58, 162, 190): tassel(d, ("donkey_yarn_red", "donkey_yarn_blue")[i % 2], P[i] + N[i] * .012 - [0, 0, .019], (N[i][0] * .1, N[i][1] * .1, -1), .052, .0080)
    for s in (-1, 1): Q, M = onto(u, curve([(s * .10, -.385, 1.090), (s * .165, -.43, 1.03), (s * .165, -.475, .955)]), *bare); band(d, "hoca_leather", Q, M, .020, .0030, .007)


def halter(d, V, F):
    """Yular: burunsalık, yanak kayışları, enselik, alınlık, boğazlık; boncuk, püskül ve nazarlık."""
    t = tree(V, F); N0 = normals(V, F); mat = "donkey_kolan"
    def round_(s, v0, lean=0., n=120):
        P, N = [], []
        for q in np.linspace(0, 2 * math.pi, n, endpoint=False):
            r = FACE * math.cos(q) + X * math.sin(q); c = at(s + lean * math.cos(q), v0); h = t.ray_cast((c + r * .3).tolist(), (-r).tolist(), .3); P.append(h[0]); N.append(N0[F[h[2]]].mean(0))
        E = np.stack([np.arange(n), np.roll(np.arange(n), -1)], 1); P, N = smooth(np.array(P, float), E, 6), smooth(np.array(N), E, 12); return P, N / np.linalg.norm(N, axis=1)[:, None]
    P, N = round_(.585, -.010, -.02); band(d, mat, P, N, .026, .0040, .0055, close=True); nose = (P, N)
    for i in range(-24, 25, 4): bead(d, P[i] + N[i] * .0125, .0054, (.012, .11, .43) if i % 8 else (.62, .60, .52))
    crown, NC = onto(t, curve([at(.060, -.030, -.098), at(-.02, .012, -.085), at(-.105, .050, -.045), at(-.125, .062, 0), at(-.105, .050, .045), at(-.02, .012, .085), at(.060, -.030, .098)]), V, F, 8); band(d, mat, crown, NC, .026, .0040, .0055)
    brow, NB = onto(t, curve([at(.060, -.030, -.098), at(.105, .030, -.072), at(.135, .072, -.030), at(.140, .080, 0), at(.135, .072, .030), at(.105, .030, .072), at(.060, -.030, .098)]), V, F, 8); band(d, mat, brow, NB, .024, .0040, .0055)
    for i in np.linspace(8, len(brow) - 9, 15).astype(int): bead(d, brow[i] + NB[i] * .0125, .0056)
    m = len(brow) // 2; charm(d, brow[m] + NB[m] * .012 + NOSE * .030, NB[m]); tassel(d, "donkey_yarn_red", brow[m] + NB[m] * .013 + NOSE * .052, NOSE * .97 + NB[m] * .1, .046, .0080)
    throat, NT = onto(t, curve([at(.060, -.030, -.098), at(.075, -.080, -.075), at(.085, -.118, -.030), at(.088, -.124, 0), at(.085, -.118, .030), at(.075, -.080, .075), at(.060, -.030, .098)]), V, F, 8); band(d, "hoca_leather", throat, NT, .018, .0028, .006)
    for s in (-1, 1):
        cheek, NK = onto(t, curve([at(.052, -.028, s * .100), at(.25, -.040, s * .100), at(.42, -.030, s * .085), at(.585, -.012, s * .066)]), V, F, 8); band(d, mat, cheek, NK, .024, .0040, .0060)
        for f, c in ((.03, "donkey_yarn_blue"), (.97, "donkey_yarn_red")): i = int(f * (len(cheek) - 1)); lathe(d, "hoca_brass", cheek[i] + NK[i] * .0085, NK[i], [(0, .0125), (.0018, .0130), (.0040, .0110), (.0052, .006), (.0056, .0002)], 32); tassel(d, c, cheek[i] + NK[i] * .014 - [0, 0, .010], (NK[i][0] * .15, .0, -1), .050, .0078)
    return nose


def collar(d, V, F):
    """Boyundaki kayış, çan ve boncuk dizisi."""
    t = tree(V, F); N0 = normals(V, F); c, way = np.array([0, .515, 1.085]), np.array([0, .70, .714]); up = np.cross(X, way) * -1; up = up if up[2] > 0 else -up; P, N = [], []; n = 150
    for q in np.linspace(0, 2 * math.pi, n, endpoint=False):
        r = up * math.cos(q) + X * math.sin(q); o = c - way * .075 * (1 - math.cos(q)) / 2; h = t.ray_cast((o + r * .3).tolist(), (-r).tolist(), .3); P.append(h[0]); N.append(N0[F[h[2]]].mean(0))
    E = np.stack([np.arange(n), np.roll(np.arange(n), -1)], 1); P, N = smooth(np.array(P, float), E, 8), smooth(np.array(N), E, 16); N /= np.linalg.norm(N, axis=1)[:, None]; band(d, "hoca_leather", P, N, .030, .0040, .0055, close=True)
    for i in range(0, n, 5):
        if abs(i - n // 2) > 6: bead(d, P[i] + N[i] * .0130, .0066, ((.010, .10, .42), (.70, .68, .60), (.010, .10, .42), (.03, .30, .36))[i // 5 % 4])
    k = n // 2; hang = P[k] + N[k] * .016 - [0, 0, .012]; lathe(d, "hoca_brass", hang, (0, .10, -1), [(0, .0015), (.0015, .010), (.006, .0165), (.016, .0205), (.034, .0235), (.050, .0285), (.058, .0345), (.0605, .0350), (.0605, .0325), (.050, .0262), (.020, .0185), (.008, .010), (.007, .0005)], 56); lathe(d, "hoca_iron", hang + [0, .003, -.046], (0, .10, -1), [(0, .002), (.004, .0065), (.011, .0085), (.018, .0065), (.021, .001)], 24)
    c = np.linspace(0, 2 * math.pi, 28, endpoint=False); L = hang + np.stack([.0075 * np.sin(c), np.zeros(28), .0085 * np.cos(c) + .003], 1); rope(d, "hoca_iron", L, L - L.mean(0), .0018, 1, close=True, lift=0)


def lead(d, nose, b):
    """Burunsalığın altından semerin ön kaşına uzanan gevşek yular ipi (solda). Paylaşım: başı yulara, sonu semere bağlı."""
    k = len(nose[0]) // 2; a = nose[0][k] + nose[1][k] * .014; end = b.at(.052, 30, .150); P = curve([a, a + [.02, -.020, -.055], (.100, .800, .905), (.190, .600, .845), (.225, .440, .925), (.190, .260, 1.055), end + [.018, .035, .004], end], gap=.0035); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.cross(T, [1., .2, .1]); N /= np.linalg.norm(N, axis=1)[:, None]; rope(d, "donkey_rope", P, N, .0058, 3, .026, 8, close=False, lift=0); c = np.linspace(0, 2 * math.pi * 2.6, 90); L = b.at(.052 + .0045 * np.linspace(-1, 1, 90) + .0245 * np.cos(c), 30 + 2.2 * np.linspace(-1, 1, 90), .098 + .056 * np.sin(c)); rope(d, "donkey_rope", L, L - L.mean(0), .0052, 1, close=False, lift=0)


# ---------- toplam
RIG = {}                                                                                   # parça sırası -> neye bağlı


def tack(folder, look):
    start = time.time(); z = np.load(folder + "/e_beden.npz"); V, F = z["beden_v"], z["beden_f"]; W, G = z["bas_v"], z["bas_f"]; tail = (V[:, 1] < -.500) & (np.abs(V[:, 0]) < .045) & (V[:, 2] < 1.03); bare = compact(V, F[~tail[F].any(1)])[:2]
    b = Back(V, F); print("SIRT %.0f sn" % (time.time() - start), flush=True); d = Dress(); mark = lambda name, n: RIG.update({i: name for i in range(n, len(d.parts))})
    n = 0; saddle(d, b); mark("semer", n); n = len(d.parts); bags(d, b); mark("govde", n); n = len(d.parts); belly(d, b); straps(d, V, F, bare); mark("deri", n); n = len(d.parts); nose = halter(d, W, G); mark("bas", n); n = len(d.parts)
    collar(d, *merge([(V, F), (W, G)])); mark("deri", n); n = len(d.parts); lead(d, nose, b); mark("ip", n); print("KOSUM %d parca, %d yuz %.0f sn" % (len(d.parts), sum(len(p[2]) for p in d.parts), time.time() - start), flush=True)
    colors = {i: p.pop() for i, p in enumerate(d.parts) if len(p) > 7}; d.shade([(V, F), (W, G)], 12, .07); out = {}
    for i, p in enumerate(d.parts): out.update({"v%d" % i: p[1].astype(np.float32), "f%d" % i: p[2].astype(np.int32), "u%d" % i: p[3].astype(np.float32), "t%d" % i: p[4].astype(np.float32), "a%d" % i: p[7].astype(np.float32), "c%d" % i: colors.get(i, np.zeros((0, 3))).astype(np.float32)})
    np.savez_compressed(folder + "/e_kosum.npz", mat=np.array([p[0] for p in d.parts]), rig=np.array([RIG[i] for i in range(len(d.parts))]), **out); print("GOLGELI %.0f sn" % (time.time() - start), flush=True)
    if look:
        paint = {"donkey_felt": (.32, .27, .20), "donkey_piping": (.25, .03, .025), "donkey_cul": (.33, .05, .035), "donkey_sack": (.38, .30, .18), "donkey_wood": (.16, .08, .035), "donkey_heybe": (.30, .035, .03), "donkey_kolan": (.05, .09, .22), "donkey_yarn_red": (.4, .04, .03), "donkey_yarn_blue": (.03, .07, .22), "donkey_yarn_gold": (.5, .28, .05), "hoca_brass": (.6, .4, .12), "hoca_leather": (.13, .05, .02), "donkey_rope": (.42, .34, .2)}
        extra = [(p[1], p[2], colors[i] if i in colors else np.outer(.35 + .65 * p[7], paint.get(p[0], (.2, .14, .08)))) for i, p in enumerate(d.parts)]; skin = [(z[k + "_v"], z[k + "_f"], z[k + "_c"]) for k in ("beden", "bas", "kulak_l", "kulak_r", "goz_l", "goz_r", "ontoynak_l", "ontoynak_r", "arkatoynak_l", "arkatoynak_r")]
        D.show(skin + [merged(extra)], look)


def merge(parts):
    n = 0; V, F = [], []
    for v, f in parts: V.append(v); F.append((f if f.shape[1] == 4 else f[:, [0, 1, 2, 2]]) + n); n += len(v)
    return np.concatenate(V), np.concatenate(F)


def merged(parts):
    T, n = [], 0
    for v, f, c in parts: T.append((np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]) if f.shape[1] == 4 else f) + n); n += len(v)
    return np.concatenate([p[0] for p in parts]), np.concatenate(T), np.concatenate([p[2] for p in parts])


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]; tack(args[0], args[2] if len(args) > 2 else None)
