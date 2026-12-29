"""Battal Gazi'nin eşyaları (Docs/BATTAL.md): düz ağır kılıç, yıldızlı yuvarlak kalkan.
Kullanım: blender -b --factory-startup -P Art/battal_props.py -- <çıktı klasörü> [önizleme klasörü]
Kılıç: +Z uca bakar, başlangıç noktası kabzanın ortasıdır, ağızlar +X ve -X'tedir.
Kalkan hand_l kemiğine göredir: +X parmak ucuna, -Z başparmağa bakar. Yumruk göbeğin içinde kalır, kalkanın yüzü +X'tedir (yumruk nereye bakarsa kalkan oraya bakar)."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stonekit import *

RNG = np.random.default_rng(740)
RING = lambda n: np.linspace(0, 2 * math.pi, n + 1)


def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def turned(big, mat, prof, at=(0, 0, 0), seg=64, size=.3, C=(.5, .2, 1.), frame=None, wave=None):
    """Tornadan çıkmış parça: prof [(yarıçap, yükseklik)] aşağıdan yukarı. frame: (sağ, yan, yukarı) eksenleri."""
    q = np.array(prof, float); a = RING(seg); A, R = np.meshgrid(a, q[:, 0], indexing="ij"); H = np.broadcast_to(q[:, 1], A.shape); R = R + (0 if wave is None else wave(A, H)); e = np.eye(3) if frame is None else np.array(frame, float)
    P = np.asarray(at, float) + (R * np.cos(A))[..., None] * e[0] + (R * np.sin(A))[..., None] * e[1] + H[..., None] * e[2]; sheet(big, mat, P, size, np.broadcast_to(C, P.shape))


def smooth(prof, n=60, times=3):
    q = np.array(prof, float); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))]); g = np.linspace(0, L[-1], n); out = np.stack([np.interp(g, L, q[:, k]) for k in range(2)], 1)
    for _ in range(times): out[1:-1] = .5 * out[1:-1] + .25 * (out[:-2] + out[2:])
    return out


# ---------- kılıç
Z0, Z1 = .068, .886


def sword(folder):
    big = Big("BattalKilic"); z = np.concatenate([np.linspace(Z0, Z1 - .10, 330), np.linspace(Z1 - .10, Z1, 130)[1:]]); u = np.concatenate([-1 + .16 * np.linspace(0, 1, 9)[:-1] ** 1., np.linspace(-.84, .84, 45), 1 - .16 * np.linspace(1, 0, 9)[1:]])
    long = (z - Z0) / (Z1 - Z0); wide = .0265 * (1 - .30 * long) * np.sqrt(np.clip(1 - np.clip((z - (Z1 - .10)) / .10, 0, 1) ** 2.3, 0, 1)) + .0002
    for side in (1, -1):
        nick = np.zeros_like(z)
        for _ in range(17): nick += RNG.uniform(.0004, .0019) * np.exp(-((z - RNG.uniform(.25, .84)) / RNG.uniform(.0012, .0035)) ** 2)
        w = wide - nick * .5; thick = .0031 * (1 - .42 * long) * np.clip(wide / .012, .15, 1)
        U, L = np.meshgrid(u, np.arange(len(z)), indexing="ij"); a = np.abs(U); bevel = np.clip((1 - a) / .46, 0, 1) ** .92; fuller = np.clip(1 - (a / .30) ** 2, 0, 1) ** .8 * step(.80, .66, long)[None] * step(-.02, .03, long)[None]; hammer = .00006 * np.sin(z * 210 + U * 6) + .00005 * np.sin(z * 97 + U * 11)
        Y = thick[None] * (bevel - .62 * fuller) + hammer * bevel; X = U * w[None]; P = np.stack([X * side, Y * side, np.broadcast_to(z, U.shape)], -1); scar = np.zeros_like(U)
        for _ in range(26): q, t, k = RNG.uniform(.15, .85), RNG.uniform(-.8, .8), RNG.uniform(-9, 9); scar += .5 * np.exp(-((U - t - (z[None] - q) * k) / .035) ** 2) * (np.abs(z[None] - q) < RNG.uniform(.01, .05))
        C = np.stack([np.clip(.50 + .10 * np.sin(z * 40 + U * 3) + .22 * (a > .56) - .15 * scar, 0, 1), np.clip(.12 + .55 * fuller + .35 * step(.10, .0, long)[None] + .3 * scar, 0, 1), np.clip(1 - .45 * fuller - .2 * scar, 0, 1)], -1)
        sheet(big, "battal_steel", P[::-1], .5, C[::-1], (np.stack([X, np.broadcast_to(z, U.shape)], -1) / .5)[::-1])
    a = RING(40); s = np.linspace(-1, 1, 81); A, S = np.meshgrid(a, s, indexing="ij"); end = np.clip(1 - np.abs(S) ** 14, 0, 1) ** .5; tall, deep = (.0058 + .0030 * np.abs(S) ** 3 + .0012 * np.exp(-(S / .16) ** 2)) * end, (.0085 + .0012 * np.abs(S) ** 3 + .0030 * np.exp(-(S / .20) ** 2)) * end; sq = lambda t: np.sign(t) * np.abs(t) ** .55
    G = np.stack([S * .098, deep * sq(np.cos(A)), .0620 + .0022 * S ** 2 * 2 + tall * sq(np.sin(A))], -1); worn = .5 + .2 * np.abs(np.cos(A) * np.sin(A)) + .1 * np.sin(S * 23 + A); sheet(big, "battal_iron", G, .3, np.stack([worn, np.clip(.45 - .35 * np.abs(np.cos(2 * A)), 0, 1), np.full_like(A, .95)], -1))
    h = np.linspace(-.0545, .0560, 340); A, H = np.meshgrid(RING(56), h, indexing="ij"); belly = .0148 + .0016 * np.sin((h + .0545) / .1105 * math.pi) - .0010 * np.exp(-((h + .0545) / .012) ** 2); turnk = (H / .0062 + A / (2 * math.pi)) % 1; cord = np.sqrt(np.clip(1 - ((turnk - .5) / .5) ** 2, 0, 1)); r = belly[None] + .0011 * cord + .0002 * np.sin(A * 5 + H * 300)
    K = np.stack([r * np.cos(A) * 1.10, r * np.sin(A) * .82, H], -1); sheet(big, "battal_grip", K, .3, np.stack([.42 + .16 * cord + .08 * np.sin(A * 3 + H * 90), .55 - .40 * cord, .45 + .55 * cord], -1))
    for at in (-.0535, .0500): turned(big, "battal_brass", smooth([(.0128, -.0030), (.0172, -.0028), (.0182, 0), (.0172, .0028), (.0128, .0030)], 20, 1), (0, 0, at), 48)
    knob = [(0., -.0305), (.0060, -.0302), (.0125, -.0278), (.0182, -.0225), (.0212, -.0150), (.0208, -.0075), (.0165, -.0015), (.0120, .0015), (.0108, .0050)]; turned(big, "battal_iron", smooth(knob, 60, 2), (0, 0, -.0610), 72, wave=lambda A, H: .00025 * np.sin(A * 7 + H * 400) - .0006 * np.exp(-((H + .0150) / .0012) ** 2)); turned(big, "battal_brass", [(0, -.0360), (.0035, -.0355), (.0052, -.0335), (.0056, -.0300)], (0, 0, -.0610), 32)
    big.export(folder)


# ---------- kalkan
R0, RIM, HUB = .0765, .322, np.array([.088, -.026, .0])                                    # göbeğin yarıçapı, kalkanın yarıçapı, tutamağın hand_l'deki yeri
bow = lambda r: -.052 * (np.asarray(r) / RIM) ** 2                                          # hafif bombe: kenarlar geriye çekilir


def disc(A, R, lift=0.):
    """Kalkan yüzeyindeki nokta. Açı +Y'den (avucun tersi) +Z'ye doğru büyür; yüz +X'e bakar."""
    return np.stack([bow(R) + lift, R * np.cos(A), R * np.sin(A)], -1)


def shield(folder):
    big = Big("BattalKalkan"); lay = lambda mat, P, size, C, uv=None, back=False: sheet(big, mat, (P if not back else P[::-1]) + HUB, size, C if not back else C[::-1], None if uv is None else uv if not back else uv[::-1]); a = RING(480)
    cuts = [(RNG.uniform(0, 6.28), RNG.uniform(.13, .28), RNG.uniform(0, 3.14), RNG.uniform(.025, .085), RNG.uniform(.0008, .0022)) for _ in range(15)]

    def scars(A, R):
        """Kılıç izleri: derinlik ve çevresindeki yıpranma."""
        y, z = R * np.cos(A), R * np.sin(A); deep, rub = np.zeros_like(y), np.zeros_like(y)
        for t, q, w, l, d in cuts:
            dy, dz = y - q * math.cos(t), z - q * math.sin(t); along, off = dy * math.cos(w) + dz * math.sin(w), -dy * math.sin(w) + dz * math.cos(w); on = np.clip(1 - (along / l) ** 2, 0, 1); deep += d * on * np.exp(-(off / .0022) ** 2); rub += .7 * on * np.exp(-(off / .005) ** 2)
        return deep, np.clip(rub, 0, 1)
    r = np.linspace(R0 - .006, RIM - .004, 230); A, R = np.meshgrid(a, r, indexing="ij"); deep, rub = scars(A, R); grain = .00035 * np.sin(A * 9 + R * 40) * np.sin(R * 70 + A * 3) + .0005 * np.sin(A * 4 + 1) * np.sin(R * 25); face = disc(A, R, .0065 + grain - deep)
    edge = step(.24, .315, R); lay("battal_navy", face, .6, np.stack([np.clip(.48 + .16 * np.sin(A * 5 + R * 30) * np.sin(R * 50 - A * 2) + .30 * rub + .12 * edge, 0, 1), np.clip(.22 + .45 * edge + .35 * step(.115, .08, R) + .3 * rub, 0, 1), np.clip(1 - 260 * deep - .35 * step(.100, .080, R), .2, 1)], -1), np.stack([R * np.cos(A), R * np.sin(A)], -1) / .6)
    sq = lambda t, d: d / np.maximum(np.abs(np.cos(t)), np.abs(np.sin(t))); a8 = np.unique(np.concatenate([RING(480), np.arange(16) * math.pi / 8]))                  # iki kare üst üste: sekiz köşeli yıldız
    star = lambda t, d: np.maximum(sq(t, d), sq(t + math.pi / 4, d)); k = np.linspace(0, 1, 90)
    for near, far, mat, up, tone in ((.0, .172, "battal_ochre", .0082, .52), (.0, .150, "battal_navy", .0095, .42), (.0, .128, "battal_ochre", .0108, .50)):
        T, K = np.meshgrid(a8, k, indexing="ij"); lim = star(T, far); Q = R0 - .004 + (lim - R0 + .004) * K; dp, rb = scars(T, Q); lip = np.clip((lim - Q) / .0016, 0, 1) ** .5; lift = .0066 + (up - .0066) * lip - dp + .0002 * np.sin(T * 13 + Q * 90); stitch = np.exp(-((lim - Q - .0055) / .0011) ** 2) * (np.sin(np.cumsum(np.gradient(lim[:, -1]))[:, None] * 0 + T * 150) > -.2)
        lay(mat, disc(T, Q, lift - .0006 * stitch), .5, np.stack([np.clip(tone + .14 * np.sin(T * 6 + Q * 45) + .35 * rb + .3 * stitch, 0, 1), np.clip(.25 + .4 * step(.012, 0, lim - Q) + .35 * step(.110, .080, Q) + .3 * rb, 0, 1), np.clip(.45 + .55 * lip - 240 * dp - .4 * stitch, .15, 1)], -1), np.stack([Q * np.cos(T), Q * np.sin(T)], -1) / .5)
    dome = smooth([(.1010, -.0008), (.1010, .0014), (.0985, .0030), (.0800, .0034), (.0755, .0055), (.0745, .0200), (.0715, .0390), (.0630, .0560), (.0480, .0670), (.0280, .0725), (.0100, .0742), (.0, .0744)], 90, 2); q = RING(128); T, I = np.meshgrid(q, np.arange(len(dome)), indexing="ij"); rr, hh = dome[I, 0], dome[I, 1]; dent = sum(d * np.exp(-(((T - t + math.pi) % (2 * math.pi) - math.pi) ** 2 * 6 + ((hh - h) / .012) ** 2)) for t, h, d in ((1.1, .045, .0022), (3.9, .030, .0030), (5.2, .060, .0016)))
    P = np.stack([hh + bow(R0) + .0095, (rr - dent) * np.cos(T), (rr - dent) * np.sin(T)], -1); beat = .5 + .5 * np.sin(T * 17 + hh * 300) * np.sin(hh * 420 + T * 5); lay("battal_iron", P + np.stack([0 * T, .00025 * beat * np.cos(T), .00025 * beat * np.sin(T)], -1), .4, np.stack([np.clip(.40 + .25 * beat + .25 * step(.04, .07, hh), 0, 1), np.clip(.45 * step(.012, .002, hh) + .15 * (1 - beat), 0, 1), np.clip(.55 + .45 * step(.0, .012, hh) + .2 * (hh < .004), 0, 1)], -1)); inner = np.stack([hh * .96 + bow(R0) + .0070, (rr * .965 - dent) * np.cos(T), (rr * .965 - dent) * np.sin(T)], -1)[:, 12:]; lay("battal_iron", inner, .4, np.broadcast_to([.35, .5, .45], inner.shape), back=True)

    def rivets(n, radius, size, mat, lift, turn=0.):
        for t in np.arange(n) * 2 * math.pi / n + turn:
            p, b = np.meshgrid(np.linspace(math.pi / 2, 0, 8), RING(18), indexing="ij"); c = disc(np.array(t), np.array(radius), lift); D = c + size * np.stack([.62 * np.cos(p), np.sin(p) * np.cos(b), np.sin(p) * np.sin(b)], -1); lay(mat, D, .2, np.broadcast_to([.68, .15, 1.], D.shape), back=True)
    rivets(8, .0905, .0056, "battal_brass", .0125, math.pi / 8); rivets(40, RIM - .0085, .0040, "battal_iron", .0105)
    lip = smooth([(RIM - .019, .0072), (RIM - .017, .0100), (RIM - .004, .0098), (RIM + .0025, .0070), (RIM + .0040, .0005), (RIM + .0025, -.0070), (RIM - .004, -.0098), (RIM - .015, -.0100), (RIM - .0165, -.0070)], 40, 1); T, I = np.meshgrid(a, np.arange(len(lip)), indexing="ij"); rr, hh = lip[I, 0], lip[I, 1]; bite = sum(d * np.exp(-(((T - t + math.pi) % (2 * math.pi) - math.pi) / .012) ** 2) for t, d in zip(RNG.uniform(0, 6.28, 14), RNG.uniform(.0012, .0045, 14))) * step(RIM - .012, RIM, rr); wob = .0005 * np.sin(T * 31) + .0004 * np.sin(T * 53 + 2)
    P = np.stack([bow(np.minimum(rr, RIM)) + hh + wob * .5, (rr - bite + wob) * np.cos(T), (rr - bite + wob) * np.sin(T)], -1); lay("battal_iron", P[:, ::-1], .4, np.stack([np.clip(.45 + 60 * bite + .15 * np.sin(T * 23), 0, 1), np.clip(.45 - 80 * bite, .05, 1), np.clip(1 - 40 * bite, .4, 1)], -1)[:, ::-1])
    r = np.linspace(.070, RIM - .010, 120); A, R = np.meshgrid(a, r, indexing="ij"); y = R * np.cos(A); board = (y + .5) / .066; crack = np.exp(-((board % 1 - .5) * 2 / 1. - 0) ** 2 * 0) * np.clip(1 - np.abs(((board + .5) % 1) - .5) / .035, 0, 1); cell = np.floor(board + .5).astype(int); tone = RNG.uniform(.30, .70, 40)[cell % 40]; fibre = .0003 * np.sin(y * 900 + 4 * np.sin(R * np.sin(A) * 9 + cell))                                       # arkada dikey tahtalar
    lay("battal_board", disc(A, R, -.0065 + .0016 * crack + fibre), .8, np.stack([np.clip(tone + .1 * np.sin(y * 400), 0, 1), np.clip(.35 + .4 * crack, 0, 1), np.clip(.95 - .75 * crack - .25 * step(.28, .315, R), .1, 1)], -1), np.stack([R * np.cos(A), R * np.sin(A)], -1) / .8, back=True)
    well = np.stack([disc(a, np.full_like(a, .0705), h) for h in np.linspace(-.0065, .0100, 5)], 1); lay("battal_board", well, .5, np.broadcast_to([.4, .5, .5], well.shape), back=True)
    s = np.linspace(-1, 1, 90); bar = np.stack([bow(np.maximum(.07, np.abs(s) * .205)) - .0125 * step(.33, .42, np.abs(s)), 0 * s, s * .205], -1); wide, thin = .0165 - .0045 * step(.42, .25, np.abs(s)) - .003 * step(.8, 1, np.abs(s)), .0052 + .0052 * step(.42, .25, np.abs(s)); q = RING(28); Q, I = np.meshgrid(q, np.arange(90), indexing="ij"); G = bar[I] + np.stack([thin[I] * np.sin(Q), wide[I] * np.cos(Q), 0 * Q], -1); lay("battal_board", G, .5, np.broadcast_to([.45, .3, .9], G.shape), back=True)          # tutamak
    s = np.linspace(-.047, .047, 200); Q, H = np.meshgrid(q, s, indexing="ij"); cord = np.sqrt(np.clip(1 - (((H / .0060 + Q / 6.283) % 1 - .5) / .5) ** 2, 0, 1)); G = np.stack([bow(.07) + (.0118 + .0010 * cord) * np.sin(Q), (.0135 + .0010 * cord) * np.cos(Q), H], -1); lay("battal_grip", G, .3, np.stack([.42 + .16 * cord, .55 - .4 * cord, .45 + .55 * cord], -1), back=True)
    for h in (-.15, .15):                                                                   # tutamağı tahtaya bağlayan demir köprü
        t = np.linspace(-1, 1, 41); P = np.stack([np.stack([np.full_like(t, bow(.15) - .0070) - .0085 * np.clip(1 - np.abs(t) ** 6, 0, 1) * (np.abs(t) < .62), t * .046, np.full_like(t, h + w)], -1) for w in (-.011, -.010, .010, .011)], 1); P[:, 0, 0] += .004; P[:, 3, 0] += .004; lay("battal_iron", P, .3, np.broadcast_to([.45, .35, .9], P.shape))
    big.export(folder)


COLOR = {"battal_steel": (.62, .63, .65), "battal_iron": (.36, .36, .38), "battal_brass": (.72, .52, .22), "battal_grip": (.20, .12, .08), "battal_navy": (.10, .14, .26), "battal_ochre": (.66, .48, .22), "battal_board": (.38, .26, .16)}


def look(folder, out, names=(("BattalKilic", (0, 0, .40), 1.06, ((0, 6), (62, 8))), ("BattalKalkan", (.09, -.026, 0), .76, ((90, 6), (235, 8))))):
    import tailor
    for name, look_at, tall, turns in names:
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=folder + "/" + name + ".glb"); parts = []
        for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
            me = ob.data; me.calc_loop_triangles(); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", V); V = (np.c_[V.reshape(-1, 3), np.ones(len(me.vertices))] @ np.array(ob.matrix_world).T)[:, :3] * [1, -1, 1]; F = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", F); F = F.reshape(-1, 3); K = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get("material_index", K)
            for i, m in enumerate(me.materials): parts.append((V.copy(), F[K == i][:, ::-1].copy(), COLOR.get(m.name, (.9, .9, .9))))
        tailor.preview(parts, out + "/on_" + name, turns, look_at, tall, (560, 700))


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True); sword(a[0]); shield(a[0])
    if len(a) > 1: look(a[0], a[1])
