"""Battal'ın miğferi: sekiz demir dilim, dilimlerin arasında perçinli çemberler, pirinç alın kuşağı, tepede sivri uç. Yüzü açıktır.
Model baş kemiğinin kendi uzayında yazılır; oyunda "head" soketine sıfır kaydırmayla takılır.
Kullanım: blender -b --factory-startup -P Art/battal_helmet.py -- <çalışma klasörü> <çıktı klasörü> [önizleme klasörü]"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tailor import UVS, Body, Dress, grid, outward, preview, ring_table, step, tree

RNG = np.random.default_rng(1090)
CY = .018                                                                                  # başın ortası
PROFILE = np.array([(-.075, 1.0), (0, 1.0), (.030, .985), (.060, .925), (.090, .81), (.118, .64), (.142, .455), (.162, .30), (.178, .19), (.192, .115), (.204, .078)])      # (1,80 m'den yükseklik, taban yarıçapına oran)


def rim(a):
    """Alt kenarın yüksekliği: kaşın üstünden kulağın üstüne, oradan enseye iner."""
    f = np.sin(a); return 1.7985 - .010 * np.cos(a) ** 2 - .050 * step(.05, .95, -f) + .004 * np.exp(-((np.angle(np.exp(1j * (a - math.pi / 2)))) / .22) ** 2)


class Shell:
    """Başın çevresinden bir parmak dışarıda duran kabuk: açı ve yükseklikten nokta."""
    def __init__(s, b):
        read, _ = ring_table([tree(b.hv, b.hf)], np.linspace(1.785, 1.83, 10), lambda z: np.array([0, CY, z]), 144, .17); a = np.linspace(0, 2 * math.pi, 288, endpoint=False); r = np.max([read(np.full(288, z), a) for z in np.linspace(1.785, 1.83, 10)], 0)
        for _ in range(40): r = np.maximum(r, .5 * r + .25 * (np.roll(r, 1) + np.roll(r, -1))) if _ < 12 else .5 * r + .25 * (np.roll(r, 1) + np.roll(r, -1))
        s.a, s.r = a, r + .0115; p = PROFILE.copy(); z = np.linspace(p[0, 0], p[-1, 0], 240); q = np.interp(z, p[:, 0], p[:, 1])
        for _ in range(120): q[1:-1] = .5 * q[1:-1] + .25 * (q[:-2] + q[2:])
        s.z, s.q = z + 1.80, q

    def at(s, a, z, lift=0.):
        """Yüzey noktası; lift kabuğun dışına doğru metre."""
        r = np.interp(np.asarray(a) % (2 * math.pi), s.a, s.r, period=2 * math.pi); k = np.interp(z, s.z, s.q); dz = 1e-3; slope = (np.interp(z + dz, s.z, s.q) - np.interp(z - dz, s.z, s.q)) / (2 * dz) * r; ln = np.sqrt(1 + slope ** 2); round_ = 1 - .35 * step(1.86, 1.95, z); mean = s.r.mean(); r = (r * round_ + mean * (1 - round_)) * k + lift / ln; return np.stack([r * np.cos(a), CY + r * np.sin(a), z - lift * slope / ln], -1)


def main(folder, out, prev=None):
    b = Body(folder); s = Shell(b); d = Dress(); mid = np.array([0, CY, 1.83])
    def put(mat, P, size, tone, dirt, ao, flip=False):
        W = P.reshape(-1, 3); K = outward(W, grid(P), np.tile(mid, (len(W), 1))); K = K[:, ::-1] if flip else K; i, j = np.meshgrid(np.arange(P.shape[0]), np.arange(P.shape[1]), indexing="ij"); run = lambda axis: np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P.mean(1 - axis), axis=0), axis=1))]) if axis == 0 else np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[P.shape[0] // 2], axis=0), axis=1))])
        uv = np.stack([np.broadcast_to(size[0][:, None], i.shape), np.broadcast_to(run(1)[None], i.shape)], -1).reshape(-1, 2) / UVS; full = lambda q: np.broadcast_to(np.asarray(q, float), i.shape).ravel().copy(); d.parts.append([mat, W, K, uv[K], full(tone), full(dirt), 1., full(ao)])

    a = np.linspace(0, 2 * math.pi, 577); t = np.linspace(0, 1, 170); A, T = np.meshgrid(a, t, indexing="ij"); Z = rim(A) + (2.002 - rim(A)) * T; turn = (A - math.pi / 8) * 4 / math.pi; near = np.abs(turn - np.round(turn)) * math.pi / 4      # dilim sınırına açı
    r = np.linalg.norm(s.at(A, Z)[..., :2] - [0, CY], axis=-1); gap = near * r; puff = .0030 * np.clip(gap / .030, 0, 1) ** .7 * step(1.99, 1.93, Z); beat = np.zeros_like(A)
    for _ in range(170): q, h, w = RNG.uniform(0, 6.28), RNG.uniform(1.80, 1.98), RNG.uniform(.006, .013); beat += RNG.uniform(-1, .35) * np.exp(-((np.angle(np.exp(1j * (A - q))) * r) ** 2 + (Z - h) ** 2) / w ** 2)
    cut = np.zeros_like(A)
    for q, h, lean, long in ((1.05, 1.875, .5, .030), (2.35, 1.850, -.9, .022), (.30, 1.900, .2, .026)): x = np.angle(np.exp(1j * (A - q))) * r; y = Z - h; u = x * math.cos(lean) + y * math.sin(lean); v = -x * math.sin(lean) + y * math.cos(lean); cut += np.clip(1 - (u / long) ** 2, 0, 1) * np.exp(-(v / .0011) ** 2)
    P = s.at(A, Z, puff + .00050 * beat - .0011 * cut); arc = a * s.r.mean(); put("battal_steel", P, (arc,), np.clip(.42 + .10 * beat + .22 * cut + .10 * np.sin(A * 9 + Z * 50) * np.sin(Z * 90), 0, 1), np.clip(.20 + .55 * step(.012, .004, gap) + .25 * step(1.84, 1.80, Z), 0, 1), np.clip(.35 + .65 * step(.004, .016, gap), 0, 1)); put("battal_belt", s.at(A, Z, -.0022), (arc,), .35, .6, .35, True)
    for k in range(8):                                                                     # dilimleri birleştiren perçinli çemberler
        q = math.pi / 8 + k * math.pi / 4 - math.pi / 8 * 0 ; z = np.linspace(rim(q) + .010, 1.999, 90); u = np.linspace(-1, 1, 13); Zs, U = np.meshgrid(z, u, indexing="ij"); wide = .0068 - .0040 * step(1.90, 1.995, Zs); rad = np.linalg.norm(s.at(np.full_like(Zs, q), Zs)[..., :2] - [0, CY], axis=-1); G = s.at(q + U * wide / np.maximum(rad, .006), Zs, .0030 * np.clip((1 - np.abs(U)) / .16, 0, 1) ** .5 + .0004 + .0006 * np.exp(-(U / .25) ** 2)); put("battal_iron", G, (z,), .46 + .2 * (np.abs(U) > .75), .35 - .2 * (np.abs(U) > .6), .95)
        for h in np.linspace(rim(q) + .046, 1.958, 7): stud(d, s.at(np.array(q), np.array(h), .0034), mid * [0, 1, 0] + [0, 0, h - .02], .0030 - .0008 * step(1.92, 1.96, h), "battal_brass")
    u = np.linspace(0, 1, 40); A, U = np.meshgrid(a, u, indexing="ij"); H = rim(A) - .0015 + .0335 * U; lip = np.clip(np.minimum(U, 1 - U) / .06, 0, 1) ** .5; edge = np.exp(-((U - .13) / .045) ** 2) + np.exp(-((U - .87) / .045) ** 2); saw = np.abs(((A * 30 / math.pi) % 1) - .5) * 2; line = .30 + .40 * saw; knot = np.exp(-((U - line) / .055) ** 2) + np.exp(-((U - (1 - line)) / .055) ** 2); inside_ = step(.20, .24, U) * step(.80, .76, U)          # pirinç kuşakta iki örgü çizgi
    put("battal_brass", s.at(A, H, .0008 + .0034 * lip + .0009 * edge + .0010 * knot * inside_), (arc,), np.clip(.42 + .22 * edge + .22 * knot * inside_, 0, 1), np.clip(.55 - .45 * edge - .40 * knot * inside_, 0, 1), np.clip(.55 + .45 * edge + .45 * knot * inside_, 0, 1))
    c = np.linspace(-.5 * math.pi, 1.5 * math.pi, 25); A, Q = np.meshgrid(a, c, indexing="ij"); put_ = s.at(A, rim(A) - .0010 + .0028 * np.sin(Q), .0014 + .0034 * np.cos(Q)); W = put_.reshape(-1, 3); core = s.at(A, rim(A) - .0010, .0014).reshape(-1, 3); d.add("battal_iron", W, outward(W, grid(put_), core), np.stack([A * .1, Q * .003], -1).reshape(-1, 2) / UVS, .55, .2)
    for q in np.linspace(0, 2 * math.pi, 16, endpoint=False) + math.pi / 16: stud(d, s.at(np.array(q), rim(np.array(q)) + .0155, .0040), np.array([0, CY, float(rim(np.array(q))) + .0155]), .0042, "battal_iron")
    tip = np.array([(.0135, 1.992), (.0165, 1.994), (.0172, 1.998), (.0150, 2.0015), (.0105, 2.004), (.0088, 2.009), (.0100, 2.014), (.0098, 2.019), (.0070, 2.024), (.0055, 2.032), (.0036, 2.046), (.0018, 2.060), (.0002, 2.069)]); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(tip, axis=0).T))]); g = np.linspace(0, L[-1], 70); prof = np.stack([np.interp(g, L, tip[:, k]) for k in range(2)], 1)
    for _ in range(3): prof[1:-1] = .5 * prof[1:-1] + .25 * (prof[:-2] + prof[2:])
    for lo, hi, mat in ((0, 40, "battal_brass"), (39, 70, "battal_iron")): v = np.linspace(0, 2 * math.pi, 41); Vv, I = np.meshgrid(v, np.arange(lo, hi), indexing="ij"); G = np.stack([prof[I, 0] * np.cos(Vv), CY + prof[I, 0] * np.sin(Vv), prof[I, 1]], -1); W = G.reshape(-1, 3); d.add(mat, W, outward(W, grid(G), np.stack([0 * Vv, 0 * Vv + CY, prof[I, 1]], -1).reshape(-1, 3)), np.stack([Vv * .012, prof[I, 1]], -1).reshape(-1, 2) / UVS, .58, .2)
    for p in d.parts:
        if len(p) < 8: p.append(np.full(len(p[1]), .95))
    if prev: color = {"battal_steel": (.50, .51, .54), "battal_iron": (.34, .34, .36), "battal_brass": (.72, .52, .22), "battal_belt": (.24, .14, .08)}; preview([(b.hv, b.hf, (.75, .52, .40)), (b.v, b.f, (.75, .52, .40))] + [(p[1], p[2], color[p[0]]) for p in d.parts], prev + "/on_migfer", ((0, 0), (90, 0), (35, 18)), (0, .02, 1.84), .50, (800, 800))
    bone = next(r[3] for r in json.load(open(folder + "/iskelet.json")) if r[0] == "head"); at = np.array(bone[:3]) / 100; x, y, z, w = bone[3:]
    M = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])          # kemiğin eksenleri sütunlarda
    for p in d.parts: p[1] = (p[1] - at) @ M
    d.export("BattalMigfer", out)


def stud(d, p, c, r, mat):
    n = p - c; n /= np.linalg.norm(n); u = np.cross([0, 0, 1.], n); u /= np.linalg.norm(u); v = np.cross(n, u); q, b = np.meshgrid(np.linspace(math.pi / 2, 0, 7), np.linspace(0, 2 * math.pi, 17), indexing="ij"); G = p + r * (.62 * np.cos(q)[..., None] * n + (np.sin(q) * np.cos(b))[..., None] * u + (np.sin(q) * np.sin(b))[..., None] * v); W = G.reshape(-1, 3); d.add(mat, W, outward(W, grid(G), p - n * r), np.stack([b, q], -1).reshape(-1, 2) * r / UVS, .66, .15)


a = sys.argv[sys.argv.index("--") + 1:]
main(a[0], a[1], a[2] if len(a) > 2 else None)
