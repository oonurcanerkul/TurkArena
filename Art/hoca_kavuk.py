"""Nasreddin Hoca'nın kavuğu: yeşil keçe külah, üstüne çaprazlama kat kat dolanmış beyaz tülbent.
Model baş kemiğinin kendi uzayında yazılır; oyunda "head" soketine sıfır kaydırmayla takılır.
Kullanım: blender -b --factory-startup -P Art/hoca_kavuk.py -- <çalışma klasörü> <çıktı klasörü> [önizleme klasörü]"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tailor import UVS, Body, Dress, blur, edges, grid, normals, outward, preview, ramp, ring_table, rope, smooth, step, stitches, tree

RNG = np.random.default_rng(1208)
A, B = .0285, .0530                                                                          # sargı halkasının yarı kalınlığı ve yarı yüksekliği


def ground(b):
    """Başın, sargının oturduğu yükseklikteki çevresi."""
    cy = .0145; read, _ = ring_table([tree(b.hv, b.hf)], np.linspace(1.60, 1.668, 8), lambda z: np.array([0, cy, z]), 96, .16); return cy, lambda ang: read(np.full_like(np.asarray(ang, float), 1.632), ang)


def level(ang):
    """Sargının orta yüksekliği: önde yukarı, ensede aşağı."""
    return 1.672 + .015 * np.sin(ang) + .003 * np.sin(2 * ang + .8)


def wrap(b, nu=1500, nv=340):
    cy, head = ground(b); phi = np.linspace(0, 2 * math.pi, nu + 1); th = np.linspace(-2.45, 2.75, nv); P, T = np.meshgrid(phi, th, indexing="ij"); top = np.full(P.shape, -1.); U = np.zeros(P.shape); W = np.zeros(P.shape); tone = np.full(P.shape, .5); count = 14
    for i in range(count):
        k = i / (count - 1); mid = -1.45 + 3.15 * k ** .92 + RNG.normal(0, .05); lean = (.30 + .30 * RNG.random()) * (1 if i % 2 else -1) * (1 - .35 * abs(2 * k - 1)); turn = RNG.normal(0, .35); half = RNG.uniform(.50, .74)
        c = mid + lean * np.sin(P - math.pi / 2 + turn) + .05 * np.sin(2 * P + RNG.uniform(0, 6)) + .02 * np.sin(5 * P + RNG.uniform(0, 6)); h = half * (1 + .16 * np.sin(P * 2 + RNG.uniform(0, 6))); t = (T - c) / h
        body = .0046 * np.clip(1 - np.abs(t) ** 3.2, 0, 1) ** .55; fold = np.zeros(P.shape)
        for n, amp, slow in ((1.25, .0058, 1.), (2.2, .0040, 2.), (3.7, .0018, 3.), (6.6, .0005, 4.)):
            a, q = RNG.uniform(0, 6, 2); drift = .42 * np.sin(P * slow + a) + .16 * np.sin(P * (slow + 2) + q); fold += amp * np.abs(np.sin(math.pi * (t * n / 2 + drift))) ** .62
        pull = .00035 * np.sin(P * RNG.uniform(60, 90) + 3 * t + 2 * np.sin(P * 7)) * np.exp(-((np.abs(t) - .8) / .25) ** 2); high = np.where(np.abs(t) < 1, .0008 * RNG.random() + .0011 * (i % 3) + body + fold * np.clip((1 - np.abs(t)) / .16, 0, 1) ** .5 + pull, -1.)
        win = high > top; top = np.where(win, high, top); U = np.where(win, P * .15 + i * .37, U); W = np.where(win, T * .046, W); tone = np.where(win, .47 + .06 * RNG.random(), tone)
    top = np.maximum(top, 0); seam = np.concatenate([top[:-1], top[:1]]); blend = step(.985, 1., P / (2 * math.pi)); top = top * (1 - blend) + top[:1] * blend            # halkanın iki ucu kapanır
    C, S = np.cos(T), np.sin(T); ro = A * np.sign(C) * np.abs(C) ** .86; zo = B * np.sign(S) * np.abs(S) ** .90; nr, nz = C / A, S / B; ln = np.hypot(nr, nz); nr, nz = nr / ln, nz / ln; lump = 1 + .020 * np.sin(3 * P + 1.) + .014 * np.sin(5 * P + 2.2); R = head(P % (2 * math.pi)) + .004 + A * .93
    r = R + ro * lump + top * nr; z = level(P) + zo * lump + top * nz; V = np.stack([r * np.cos(P), cy + r * np.sin(P), z], -1)
    soft = top.copy()
    for _ in range(14): soft[1:-1] = .5 * soft[1:-1] + .25 * (soft[:-2] + soft[2:]); soft[:, 1:-1] = .5 * soft[:, 1:-1] + .25 * (soft[:, :-2] + soft[:, 2:])
    wide = soft.copy()
    for _ in range(60): wide[1:-1] = .5 * wide[1:-1] + .25 * (wide[:-2] + wide[2:]); wide[:, 1:-1] = .5 * wide[:, 1:-1] + .25 * (wide[:, :-2] + wide[:, 2:])
    ao = np.clip(1 - 190 * np.clip(soft - top, 0, .01) - 95 * np.clip(wide - soft, 0, .01), .22, 1) * (1 - .72 * step(1.75, 2.6, T)) * (1 - .5 * step(-1.7, -2.3, T)); dirt = .05 + .32 * step(-1.0, -1.9, T) * (.6 + .4 * np.sin(P)) + .25 * np.clip(1 - ao, 0, 1); ref = np.stack([R * np.cos(P), cy + R * np.sin(P), level(P)], -1).reshape(-1, 3); Q = V.reshape(-1, 3)
    return Q, outward(Q, grid(V), ref), np.stack([U, W], -1).reshape(-1, 2) / UVS, tone.ravel(), dirt.ravel(), ao.ravel()


def cap(b):
    """Keçe külah: sekiz dilim, dikiş yerleri çökük, tepesinde kumaş düğme."""
    cy, head = ground(b); phi = np.linspace(0, 2 * math.pi, 481); s = np.linspace(0, 1, 120); P, S = np.meshgrid(phi, s, indexing="ij"); base = head(P % (2 * math.pi)) + .002; a = np.clip((S - .30) / .70, 0, 1) * math.pi / 2; r = base * np.where(S < .30, 1 - .05 * S / .30, .95 * np.cos(a) ** .82 + .0) ; r = np.maximum(r, .0004); z = 1.640 + np.where(S < .30, .055 * S / .30, .055 + .112 * np.sin(a) ** .92)
    g = np.abs(np.sin(P * 4 + .2)); puff = .0042 * g ** .45 * np.clip(r / .05, 0, 1) - .0010; felt = .0005 * np.sin(P * 5 + S * 9) * np.sin(S * 14 + P * 3) + .00012 * np.sin(P * 31 - S * 23); r2 = r + puff + felt * np.clip(r / .03, 0, 1); V = np.stack([r2 * np.cos(P), cy + r2 * np.sin(P), z + .5 * puff * np.sin(a)], -1); Q = V.reshape(-1, 3); ref = np.stack([0 * z, 0 * z + cy, z * 0 + 1.62], -1).reshape(-1, 3)
    ao = np.clip(.45 + .55 * g ** .35, 0, 1) * step(.10, .52, S); return Q, outward(Q, grid(V), ref), np.stack([P * .09, S * .16], -1).reshape(-1, 2) / UVS, np.full(len(Q), .5), (.08 + .2 * (1 - g ** .3)).ravel(), ao.ravel(), (cy, V)


def main(folder, out, prev=None):
    b = Body(folder); d = Dress(); add = lambda mat, V, F, UV, tone, dirt, ao, ratio: d.parts.append([mat, V, F, np.asarray(UV)[F], tone, dirt, ratio, ao])
    V, F, UV, tone, dirt, ao = wrap(b); add("hoca_muslin", V, F, UV, tone, dirt, ao, .34)
    Q, G, T, t2, d2, a2, (cy, net) = cap(b); add("hoca_felt", Q, G, T, t2, d2, a2, .5); start = len(d.parts)
    for k in range(8):                                                                     # dilimlerin dikişi
        i = int(round((((k * math.pi - .2) / 4) % (2 * math.pi)) / (2 * math.pi) * 480)); path = net[i, 40:116]; L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); at = np.arange(.002, L[-1], .0062); p = np.stack([np.interp(at, L, path[:, j]) for j in range(3)], 1); q = np.stack([np.interp(at + .0040, L, path[:, j]) for j in range(3)], 1); n = p - np.array([0, cy, 1.66]); n /= np.linalg.norm(n, axis=1)[:, None]; stitches(d, "hoca_thread", p + n * .0004, q + n * .0004, n, .0009)
    a, c = np.meshgrid(np.linspace(0, 2 * math.pi, 33), np.linspace(0, math.pi, 17), indexing="ij"); tip = np.array([0, cy, net[0, -1, 2] + .003]); P = tip + .0078 * np.stack([np.sin(c) * np.cos(a), np.sin(c) * np.sin(a), .72 * np.cos(c)], -1) * (1 + .05 * np.sin(6 * a)[..., None]); W = P.reshape(-1, 3); d.add("hoca_felt", W, outward(W, grid(P), tip), np.stack([a, c], -1).reshape(-1, 2) * .008 / UVS, .55)
    for p in d.parts[start:]: p.append(np.full(len(p[1]), .92))
    if prev: preview([(b.hv, b.hf, (.75, .52, .40))] + [(p[1], p[2], (.9, .88, .82) if "muslin" in p[0] else (.10, .24, .12)) for p in d.parts], prev + "/on_kavuk", ((0, 0), (90, 0), (35, 18)), (0, .02, 1.60), .50, (800, 800))
    bone = next(r[3] for r in json.load(open(folder + "/iskelet.json")) if r[0] == "head"); at = np.array(bone[:3]) / 100; x, y, z, w = bone[3:]
    M = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])          # kemiğin eksenleri sütunlarda
    for p in d.parts: p[1] = (p[1] - at) @ M
    d.export("HocaKavuk", out)


a = sys.argv[sys.argv.index("--") + 1:]
main(a[0], a[1], a[2] if len(a) > 2 else None)
