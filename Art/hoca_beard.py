"""Nasreddin Hoca'nın göğse inen sakalı ve gür kaşı: tel tel üretilir, Alembic olarak yazılır, Unreal'de Groom olur.
Epic'in Beard_L_Full kılı yanağı ve çene hattını, buradaki uzun teller çeneden göğse inen gövdeyi verir.
Koordinat: Unreal beden uzayı, metre; X solu, Y önü, Z yukarı. Dosyaya santimetre yazılır.
Kullanım: blender -b --factory-startup -P Art/hoca_beard.py -- <çalışma klasörü>   (govde.npz okur, hoca_sakal.abc ve hoca_kas.abc yazar)"""
import math
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tailor import Body, normals, ramp, step, tree

RNG = np.random.default_rng(65)
WIDE = ((1.50, .082), (1.46, .080), (1.42, .078), (1.38, .073), (1.34, .064), (1.31, .053), (1.28, .036), (1.25, .013))          # sakalın yarı eni
DEEP = ((1.50, .040), (1.46, .046), (1.42, .043), (1.38, .037), (1.34, .031), (1.31, .025), (1.28, .017), (1.25, .008))          # yarı derinliği
AWAY = ((1.50, .085), (1.46, .090), (1.42, .102), (1.38, .120), (1.34, .136), (1.31, .147), (1.28, .154), (1.25, .158))          # ortasının öne uzaklığı: göğsün ve giysinin üstünde


def sample(V, F, weight, count):
    """Ağırlığa göre deri üstünde kök noktaları seçer."""
    A, B, C = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; cross = np.cross(B - A, C - A); area = np.linalg.norm(cross, axis=1); mid = (A + B + C) / 3; n = cross / np.maximum(1e-12, area)[:, None]; w = area * weight(mid, n); w = w / w.sum(); k = RNG.choice(len(F), count, p=w); u, v = RNG.random((2, count)); flip = u + v > 1; u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    return A[k] + (B[k] - A[k]) * u[:, None] + (C[k] - A[k]) * v[:, None], n[k]


def waves(count, points, length, size, step_):
    """Tel boyunca büyüyen yumuşak dalga (count, points, 3)."""
    s = np.linspace(0, 1, points)[None, :, None]; ph = RNG.uniform(0, 2 * math.pi, (count, 1, 3)); k = (length[:, None, None] / RNG.uniform(step_ * .7, step_ * 1.4, (count, 1, 3))) * 2 * math.pi
    return (np.sin(k * s + ph) - np.sin(ph)) * size * np.array([1., .7, .25]) * s ** .8


def beard(b, count=9000, points=24):
    top = lambda x: ramp(np.abs(x), (0, 1.486), (.022, 1.487), (.040, 1.500), (.060, 1.516), (.075, 1.530))
    def weight(m, n):
        z, x, y = m[:, 2], np.abs(m[:, 0]), m[:, 1]; up = step(top(m[:, 0]) + .002, top(m[:, 0]) - .012, z); low = step(1.418, 1.436, z); front = step(.012, .050, y); side = 1 - .80 * step(.050, .078, x); under = 1 - .45 * step(-.55, -.9, n[:, 2])
        return up * low * front * side * under
    P, N = sample(b.hv, b.hf, weight, count); out = np.sign((P - [0, .02, 1.49]) @ np.eye(3)[1])                    # yüzeyin dış yönü
    N = np.where(((P - [0, .01, 1.50]) * N).sum(1)[:, None] < 0, -N, N)
    a = P[:, 0] / .076; q = np.clip((P[:, 1] - .083) / .034, -1, 1) + RNG.normal(0, .10, count); r = np.maximum(1, np.hypot(a, q)); a, q = a / r, q / r
    end = 1.262 + .105 * np.abs(a) ** 1.7 + .022 * (1 - q) / 2 + RNG.exponential(.018, count).clip(0, .08); end = np.minimum(end, P[:, 2] - .035); s = np.linspace(0, 1, points)
    z = P[:, 2][:, None] + (end - P[:, 2])[:, None] * (s ** 1.12)[None]; T = np.stack([a[:, None] * ramp(z, *WIDE), ramp(z, *AWAY) + q[:, None] * ramp(z, *DEEP), z], -1); k = step(0, .42, s)[None, :, None]; C = P[:, None] * (1 - k) + T * k
    C += N[:, None] * (.0085 * np.sin(math.pi * np.clip(s / .55, 0, 1)) * (1 - s) ** 1.2)[None, :, None] * (.5 + .7 * np.clip(N[:, 1], 0, 1))[:, None, None]                 # deriden dikçe çıkar, sonra düşer
    long = np.linalg.norm(np.diff(C, axis=1), axis=2).sum(1); clumps = 230; mid = RNG.choice(count, clumps, replace=False); key = np.stack([P[:, 0], P[:, 1], P[:, 2] * .8], 1); d = ((key[:, None] - key[mid][None]) ** 2).sum(2); own = d.argmin(1); lead = C[mid] + waves(clumps, points, long[mid], .0105, .058) + waves(clumps, points, long[mid], .0042, .027)
    idx = lead[own]; frac = np.clip((C[:, 0, 2][:, None] - C[..., 2]) / np.maximum(.02, (idx[:, :1, 2] - idx[..., 2]).max(1))[:, None], 0, 1)                                    # tutamın aynı yükseklikteki noktası
    g = frac * (points - 1); i = np.clip(g.astype(int), 0, points - 2); f = (g - i)[..., None]; line = np.take_along_axis(idx, i[..., None], 1) * (1 - f) + np.take_along_axis(idx, i[..., None] + 1, 1) * f
    pull = (.10 + .72 * s ** .9)[None, :, None] * RNG.uniform(.55, 1., (count, 1, 1)) * (s > 0)[None, :, None]; M = C.copy(); M[..., :2] = C[..., :2] + (line[..., :2] - C[..., :2]) * pull[..., :1]
    M += waves(count, points, long, .0024, .028) + waves(count, points, long, .0009, .010); stray = RNG.random(count) < .06; M[stray] += waves(int(stray.sum()), points, long[stray], .0085, .07); M[:, 0] = P - N * .0006
    return M


def brows(b, count=420, points=8):
    """Epic kaşının üstüne taşan uzun, dağınık teller."""
    P0, N0 = b.hv, normals(b.hv, b.hf); rows = []
    for side in (1, -1):
        x = RNG.beta(1.3, 1.5, count) * .043 + .013; arch = 1.600 + .0055 * np.sin((x - .013) / .043 * math.pi * .72) - .006 * step(.040, .056, x); z = arch + RNG.normal(0, .0026, count); near = tree(P0, b.hf); root = []; nor = []
        for u, v in zip(x, z):
            h = near.ray_cast((side * u, .30, v), (0, -1, 0)); root.append(h[0] if h[0] is not None else (side * u, .1, v)); nor.append(h[1] if h[1] is not None else (0, 1, 0))
        P, N = np.array(root, float), np.array(nor, float); N = np.where(N[:, 1:2] < 0, -N, N); t = step(.013, .056, x)[:, None]; flow = np.array([side * .35, .10, .95]) * (1 - t) + np.array([side * .95, .10, -.12]) * t + RNG.normal(0, .22, (count, 3)); flow /= np.linalg.norm(flow, axis=1)[:, None]; long = RNG.uniform(.008, .019, count) * (1 - .25 * t[:, 0]); s = np.linspace(0, 1, points)
        C = P[:, None] + (flow[:, None] * s[None, :, None] + N[:, None] * (.55 * s - .20 * s ** 2)[None, :, None] + np.array([0, 0, -1.]) * (.38 * s ** 2.2)[None, :, None]) * long[:, None, None]; C += waves(count, points, long, .0009, .014); C[:, 0] = P - N * .0004; rows.append(C)
    return np.concatenate(rows)


def write(name, S, folder, thick=.0001):
    """Eğrileri Alembic'e yazar. Blender dosyaya (x, z, -y) yazdığı için eksenler baştan karşılanır: dosyadaki sayılar Unreal santimetresidir."""
    bpy.ops.wm.read_factory_settings(use_empty=True); n, m = S.shape[:2]; made = bpy.data.hair_curves.new(name); made.add_curves([m] * n); Q = S.reshape(-1, 3) * 100; made.attributes["position"].data.foreach_set("vector", np.stack([Q[:, 0], -Q[:, 2], Q[:, 1]], 1).astype(np.float32).ravel())
    s = np.tile(np.linspace(0, 1, m), n); rad = made.attributes.get("radius") or made.attributes.new("radius", "FLOAT", "POINT"); rad.data.foreach_set("value", (thick * 50 * (1 - .55 * s)).astype(np.float32)); ob = bpy.data.objects.new(name, made); bpy.context.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    path = os.path.join(folder, name + ".abc"); bpy.ops.wm.alembic_export(filepath=path, selected=True, start=1, end=1, export_hair=True, export_custom_properties=False, check_existing=False); print("KIL %s: %d tel, %d nokta, %.1f MB, alt %s ust %s" % (name, n, n * m, os.path.getsize(path) / 1e6, (S.reshape(-1, 3).min(0) * 100).round(1), (S.reshape(-1, 3).max(0) * 100).round(1)), flush=True)


if __name__ == "__main__":
    folder = sys.argv[sys.argv.index("--") + 1]; b = Body(folder); S = beard(b); write("hoca_sakal", S, folder); K = brows(b); write("hoca_kas", K, folder, .00009); np.savez_compressed(folder + "/k_kil.npz", sakal=S.astype(np.float32), kas=K.astype(np.float32))
