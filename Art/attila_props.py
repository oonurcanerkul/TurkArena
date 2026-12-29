"""Attila'nın eşyaları: kılıç, kırbaç sapı, toplanmış kırbaç, düz kırbaç ipi, kılıç taşı, Hun oku.
Kullanım: blender -b --factory-startup -P attila_props.py -- <çıktı klasörü> [önizleme klasörü]
Kılıç: +Z uca bakar, başlangıç noktası kabzanın ortasıdır, ağızlar +X ve -X'tedir.
Kırbaç ve sapı hand_l kemiğine göredir: +X parmak ucuna, -Z başparmağa, -Y avuç içine bakar."""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stonekit import *

RNG = np.random.default_rng(453)
RING = lambda n: np.linspace(0, 2 * math.pi, n + 1)
BRAID_K = 2 * math.pi * 32


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def turned(big, mat, prof, at=(0, 0, 0), seg=64, size=.3, C=(.5, .2, 1.), frame=None, wave=None):
    """Tornadan çıkmış parça: prof [(yarıçap, yükseklik)] aşağıdan yukarı. frame: (sağ, yan, yukarı) eksenleri."""
    q = np.array(prof, float)
    a = RING(seg)
    A, R = np.meshgrid(a, q[:, 0], indexing="ij")
    H = np.broadcast_to(q[:, 1], A.shape)
    R = R + (0 if wave is None else wave(A, H))
    e = np.eye(3) if frame is None else np.array(frame, float)
    P = np.asarray(at, float) + (R * np.cos(A))[..., None] * e[0] + (R * np.sin(A))[..., None] * e[1] + H[..., None] * e[2]
    col = C(A, H) if callable(C) else np.broadcast_to(C, P.shape)
    sheet(big, mat, P, size, col)


def smooth(prof, n=60, times=3):
    q = np.array(prof, float)
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(q, axis=0).T))])
    g = np.linspace(0, L[-1], n)
    out = np.stack([np.interp(g, L, q[:, k]) for k in range(2)], 1)
    for _ in range(times):
        out[1:-1] = .5 * out[1:-1] + .25 * (out[:-2] + out[2:])
    return out


def catmull_rom(pts, per_cm=3.2):
    """Merkezcil Catmull-Rom eğrisi; cm başına en az per_cm kesit olacak biçimde eşit yay aralıklı örnekleme."""
    P = np.asarray(pts, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    segs = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = Q[i], Q[i + 1], Q[i + 2], Q[i + 3]
        t0 = 0.
        t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-6) ** .5
        t2 = t1 + max(np.linalg.norm(p2 - p1), 1e-6) ** .5
        t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-6) ** .5
        t = np.linspace(t1, t2, 24, endpoint=(i == len(P) - 2))[:, None]
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
        b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
        segs.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    D = np.vstack(segs)
    L = np.concatenate([[0.], np.cumsum(np.linalg.norm(np.diff(D, axis=0), axis=1))])
    n = max(int(math.ceil(L[-1] * 100 * per_cm)) + 1, 24)
    s = np.linspace(0., L[-1], n)
    return np.stack([np.interp(s, L, D[:, k]) for k in range(3)], 1), s


def sweep_frame(pts):
    """Dönmeyen çerçeve (parallel transport / Bishop çerçevesi): (T, N, B), T x N = B."""
    P = np.asarray(pts, float)
    T = np.gradient(P, axis=0)
    T /= np.maximum(1e-9, np.linalg.norm(T, axis=1))[:, None]
    ref = np.array([1., 0., 0.]) if abs(T[0, 0]) < .9 else np.array([0., 1., 0.])
    N = np.zeros_like(P)
    B = np.zeros_like(P)
    n0 = ref - T[0] * (ref @ T[0])
    N[0] = n0 / np.linalg.norm(n0)
    B[0] = np.cross(T[0], N[0])
    for i in range(1, len(P)):
        v = np.cross(T[i - 1], T[i])
        sn = np.linalg.norm(v)
        if sn > 1e-8:
            ax = v / sn
            cs = np.clip(T[i - 1] @ T[i], -1., 1.)
            np0 = N[i - 1]
            nc = np0 * cs + np.cross(ax, np0) * sn + ax * (ax @ np0) * (1. - cs)
        else:
            nc = N[i - 1]
        nc = nc - T[i] * (nc @ T[i])
        N[i] = nc / np.linalg.norm(nc)
        B[i] = np.cross(T[i], N[i])
    return T, N, B


def whip_braid(A, S):
    """Kırbaç ipinin iki yönlü sarmal örgü kabartısı (0..1)."""
    return .5 + .5 * np.maximum(np.cos(A * 4 + S * BRAID_K), np.cos(A * 4 - S * BRAID_K))


# ---------- 1. kılıç (AttilaKilic)
Z0, Z1 = .062, .760


def sword(folder):
    big = Big("AttilaKilic")
    z = np.concatenate([np.linspace(Z0, Z1 - .080, 130), np.linspace(Z1 - .080, Z1, 46)[1:]])
    u = np.concatenate([-1 + .16 * np.linspace(0, 1, 6)[:-1], np.linspace(-.84, .84, 25), 1 - .16 * np.linspace(1, 0, 6)[1:]])
    long = (z - Z0) / (Z1 - Z0)
    tip = np.clip((z - (Z1 - .080)) / .080, 0, 1)
    wide = .0240 * (1 - .22 * long) * np.sqrt(np.clip(1 - tip ** 2.1, 0, 1)) + .0002
    nick_r = np.zeros_like(z)
    nick_l = np.zeros_like(z)
    for _ in range(13):
        nick_r += RNG.uniform(.0003, .0013) * np.exp(-((z - RNG.uniform(.18, .69)) / RNG.uniform(.0009, .0024)) ** 2)
        nick_l += RNG.uniform(.0003, .0013) * np.exp(-((z - RNG.uniform(.18, .69)) / RNG.uniform(.0009, .0024)) ** 2)
    xr = np.maximum(.0002, wide - nick_r)
    xl = np.maximum(.0002, wide - nick_l)
    thick = .0034 * (1 - .40 * long) * np.clip(wide / .010, .14, 1)
    U, _ = np.meshgrid(u, np.arange(len(z)), indexing="ij")
    a = np.abs(U)
    X = np.where(U >= 0, U * xr[None], U * xl[None])
    bevel = np.clip((1 - a) / .48, 0, 1) ** .90
    fuller = np.clip(1 - (a / .22) ** 2, 0, 1) ** .85 * step(.68, .54, long)[None] * step(.00, .035, long)[None]
    for side in (1, -1):
        pit = np.zeros_like(U)
        for _ in range(95):
            pz, pu = RNG.uniform(Z0 + .018, Z1 - .030), RNG.uniform(-.82, .82)
            rz, ru = RNG.uniform(.0016, .0042), RNG.uniform(.035, .105)
            pit += RNG.uniform(.00018, .00046) * np.exp(-(((z[None] - pz) / rz) ** 2 + ((U - pu) / ru) ** 2))
        scar = np.zeros_like(U)
        for _ in range(16):
            q, t, k = RNG.uniform(.14, .70), RNG.uniform(-.78, .78), RNG.uniform(-8, 8)
            scar += .45 * np.exp(-((U - t - (z[None] - q) * k) / .032) ** 2) * (np.abs(z[None] - q) < RNG.uniform(.008, .038))
        hammer = .00005 * np.sin(z[None] * 190 + U * 7 * side) + .00004 * np.sin(z[None] * 83 + U * 11)
        Y = np.maximum(0., thick[None] * (bevel - .58 * fuller) - pit * bevel + hammer * bevel)
        P = np.stack([X, Y * side, np.broadcast_to(z, U.shape)], -1)
        pit_n = np.clip(pit / .00042, 0, 1)
        C = np.stack([
            np.clip(.42 + .09 * np.sin(z[None] * 38 + U * 3) + .26 * (a > .64) - .24 * pit_n - .12 * scar, 0, 1),
            np.clip(.16 + .52 * fuller + .38 * step(.09, .0, long)[None] + .48 * pit_n + .24 * scar, 0, 1),
            np.clip(1. - .46 * fuller - .38 * pit_n - .18 * scar - .18 * step(.05, .0, long)[None], .12, 1),
        ], -1)
        uv = np.stack([X, np.broadcast_to(z, U.shape)], -1) / .5
        if side > 0:
            sheet(big, "attila_steel", P[::-1], .5, C[::-1], uv[::-1])
        else:
            sheet(big, "attila_steel", P, .5, C, uv)

    # altın balçak (toplam 13 cm, uçlar kalınlaşır ve hafif namluya kıvrılır)
    a = RING(32)
    s = np.linspace(-1, 1, 56)
    A, S = np.meshgrid(a, s, indexing="ij")
    cap = np.clip(1 - np.abs(S) ** 16, 0, 1) ** .45
    tall = (.0066 + .0042 * np.abs(S) ** 2.6 + .0046 * np.exp(-(S / .22) ** 2)) * cap
    deep = (.0086 + .0024 * np.abs(S) ** 2.6 + .0038 * np.exp(-(S / .22) ** 2)) * cap
    sq = lambda t: np.sign(t) * np.abs(t) ** .62
    groove = -.0005 * np.exp(-((np.abs(S) - .78) / .035) ** 2) * cap
    G = np.stack([S * .065, (deep + groove) * sq(np.cos(A)), .0595 + .0075 * np.abs(S) ** 2.4 + (tall + groove) * sq(np.sin(A))], -1)
    edge_hi = np.abs(np.cos(A) * np.sin(A))
    grv_m = np.exp(-((np.abs(S) - .78) / .035) ** 2)
    Cg = np.stack([
        np.clip(.52 + .26 * edge_hi + .08 * np.sin(S * 19 + A) - .22 * grv_m, 0, 1),
        np.clip(.34 - .24 * edge_hi + .42 * grv_m + .22 * np.exp(-(S / .14) ** 2) * (np.sin(A) < 0), 0, 1),
        np.clip(.94 - .34 * grv_m - .18 * np.exp(-(S / .16) ** 2) * (np.abs(np.sin(A)) > .7), .35, 1),
    ], -1)
    sheet(big, "attila_gold", G, .3, Cg)

    # balçak ortasında her iki yüzde (±Y) altın yuva ve kubbe kesimli kızıl taş
    bezel = smooth([(.0088, -.0012), (.0093, .0008), (.0088, .0030), (.0074, .0042), (.0062, .0040), (.0058, .0022)], 18, 1)
    rt = np.linspace(0, math.pi / 2, 12)
    ruby = np.stack([.0063 * np.cos(rt), .0016 + .0046 * np.sin(rt)], 1)
    for side in (1, -1):
        e = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float) if side > 0 else np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
        turned(
            big, "attila_gold", bezel, (0, side * .0110, .0595), 32, .15,
            C=lambda A, H: np.stack([
                np.clip(.54 + .28 * step(.001, .0042, H) + .06 * np.cos(A * 16), 0, 1),
                np.clip(.45 - .34 * step(.001, .0042, H), 0, 1),
                np.clip(.48 + .52 * step(.0, .0038, H), .35, 1),
            ], -1),
            frame=e,
            wave=lambda A, H: .00022 * np.cos(A * 16) * step(.0005, .0035, H),
        )
        turned(
            big, "attila_ruby", ruby, (0, side * .0110, .0595), 32, .15,
            C=lambda A, H: np.stack([
                np.clip(.34 + .52 * step(.0018, .0062, H), 0, 1),
                np.clip(.28 - .24 * step(.0018, .0058, H), 0, 1),
                np.clip(.55 + .45 * step(.0016, .0046, H), .45, 1),
            ], -1),
            frame=e,
        )

    # spiral deri sargılı kabza (z -.052..+.054)
    h = np.linspace(-.054, .056, 150)
    A, H = np.meshgrid(RING(40), h, indexing="ij")
    belly = .0138 + .0016 * np.sin((h + .054) / .110 * math.pi)
    ph = (H / .0072 + A / (2 * math.pi)) % 1
    cord = np.sqrt(np.clip(1 - ((ph - .5) / .5) ** 2, 0, 1))
    r = belly[None] + .0011 * cord + .0002 * np.sin(A * 5 + H * 260)
    K = np.stack([r * np.cos(A) * 1.12, r * np.sin(A) * .84, H], -1)
    palm_wear = np.sin((H + .054) / .110 * math.pi)
    Ck = np.stack([
        np.clip(.36 + .20 * cord + .10 * palm_wear + .06 * np.sin(A * 3 + H * 85), 0, 1),
        np.clip(.64 - .44 * cord + .18 * (1 - palm_wear), 0, 1),
        np.clip(.38 + .62 * cord - .14 * (1 - palm_wear), .2, 1),
    ], -1)
    sheet(big, "attila_grip", K, .3, Ck)

    # kabza uçlarında ince altın bilezikler
    ferrule = smooth([(.0122, -.0026), (.0156, -.0024), (.0164, 0), (.0156, .0024), (.0122, .0026)], 10, 1)
    for zf in (-.0525, .0520):
        turned(
            big, "attila_gold", ferrule, (0, 0, zf), 32, .2,
            C=lambda A, H: np.stack([
                np.clip(.52 + .24 * (1 - np.abs(H) / .0026), 0, 1),
                np.clip(.22 + .36 * np.abs(H) / .0026, 0, 1),
                np.clip(.96 - .36 * np.abs(H) / .0026, .45, 1),
            ], -1),
        )

    # sade yuvarlak altın topuz (-.088'de biter)
    pommel = smooth([
        (0., -.0880), (.0055, -.0875), (.0115, -.0852), (.0165, -.0805),
        (.0190, -.0735), (.0188, -.0660), (.0160, -.0590), (.0128, -.0540), (.0118, -.0500),
    ], 30, 2)
    turned(
        big, "attila_gold", pommel, (0, 0, 0), 44, .25,
        C=lambda A, H: np.stack([
            np.clip(.52 + .24 * np.exp(-((H + .071) / .011) ** 2) + .06 * np.sin(A * 5 + H * 180), 0, 1),
            np.clip(.18 + .42 * step(-.062, -.050, H) + .16 * step(-.082, -.088, H), 0, 1),
            np.clip(.96 - .42 * step(-.060, -.050, H), .42, 1),
        ], -1),
        wave=lambda A, H: .00018 * np.sin(A * 6 + H * 320),
    )
    big.export(folder)


# ---------- 2 & 3. kırbaç sapı (AttilaKirbacSap) ve kırbaç (AttilaKirbac)
SX, SY = .070, -.029


def whip_handle(big):
    """El kemiği (hand_l) eksenlerinde kırbaç sapı: +X parmak ucu, -Z başparmak, -Y avuç içi."""
    z = np.linspace(-.168, .090, 140)
    a = RING(36)
    A, Z = np.meshgrid(a, z, indexing="ij")
    r_base = .0135 - .0045 * step(.02, -.17, Z)
    braid = .5 + .5 * np.maximum(np.cos(A * 6 + Z * 280), np.cos(A * 6 - Z * 280))
    R = r_base + .00075 * braid
    P = np.stack([SX + R * np.cos(A), SY + R * np.sin(A), Z], -1)
    ring_ao = (
        np.exp(-((Z + .160) / .009) ** 2)
        + np.exp(-((Z + .052) / .009) ** 2)
        + np.exp(-((Z - .085) / .009) ** 2)
    )
    palm_hi = np.exp(-((Z - .005) / .045) ** 2)
    C = np.stack([
        np.clip(.34 + .24 * braid + .10 * palm_hi - .12 * ring_ao, 0, 1),
        np.clip(.58 - .40 * braid + .25 * ring_ao, 0, 1),
        np.clip(.40 + .58 * braid - .32 * ring_ao, .18, 1),
    ], -1)
    sheet(big, "attila_whip", P, .25, C)

    # üç kemik halka: iki uçta ve başparmağın hemen önünde (z = -.052)
    for zc, rad, hw in ((-.160, .0115, .0055), (-.052, .0146, .0060), (.085, .0160, .0065)):
        prof = smooth([(rad - .0026, -hw), (rad - .0004, -hw * .82), (rad, 0.), (rad - .0004, hw * .82), (rad - .0026, hw)], 14, 1)
        turned(
            big, "attila_bone", prof, (SX, SY, zc), 32, .2,
            C=lambda A, H, h=hw: np.stack([
                np.clip(.62 + .18 * (1 - np.abs(H) / h) + .08 * np.sin(A * 3 + H * 200), 0, 1),
                np.clip(.16 + .44 * (np.abs(H) / h) ** 1.4, 0, 1),
                np.clip(.95 - .42 * (np.abs(H) / h) ** 1.6, .38, 1),
            ], -1),
            wave=lambda A, H, h=hw: -.00028 * np.exp(-((np.abs(H) - h * .45) / (h * .12)) ** 2),
        )

    # z=+.095 ucunda yuvarlak kemik topuz
    knob = smooth([
        (.0120, .088), (.0150, .091), (.0168, .096), (.0165, .102),
        (.0140, .107), (.0095, .1105), (.0040, .1122), (0., .1126),
    ], 20, 2)
    turned(
        big, "attila_bone", knob, (SX, SY, 0), 32, .2,
        C=lambda A, H: np.stack([
            np.clip(.60 + .22 * step(.090, .112, H) + .06 * np.sin(A * 4 + H * 90), 0, 1),
            np.clip(.42 - .28 * step(.090, .108, H), 0, 1),
            np.clip(.55 + .45 * step(.088, .102, H), .45, 1),
        ], -1),
    )

    # z=+.095 ucunda ince deri bilek ilmeği (+X yönünde sarkar)
    loop_ctrl = [
        (SX + .001, SY - .002, .107),
        (SX + .018, SY - .009, .122),
        (SX + .062, SY - .014, .124),
        (SX + .112, SY - .008, .116),
        (SX + .126, SY + .002, .106),
        (SX + .108, SY + .012, .098),
        (SX + .056, SY + .011, .099),
        (SX + .016, SY + .006, .102),
        (SX + .001, SY + .002, .107),
    ]
    lp, ls = catmull_rom(loop_ctrl, per_cm=2.2)
    _, Nl, Bl = sweep_frame(lp)
    al = RING(12)
    AL, SL = np.meshgrid(al, ls, indexing="ij")
    rx, ry = .0032, .0019
    Pl = lp[None] + (rx * np.cos(AL))[..., None] * Nl[None] + (ry * np.sin(AL))[..., None] * Bl[None]
    end_ao = np.exp(-(SL / .018) ** 2) + np.exp(-((ls[-1] - SL) / .018) ** 2)
    Cl = np.stack([
        np.clip(.38 + .16 * np.abs(np.cos(AL)) + .08 * np.sin(SL * 60) - .14 * end_ao, 0, 1),
        np.clip(.32 + .26 * (1 - np.abs(np.cos(AL))) + .25 * end_ao, 0, 1),
        np.clip(.92 - .42 * end_ao - .12 * np.abs(np.sin(AL)), .35, 1),
    ], -1)
    sheet(big, "attila_grip", Pl, .2, Cl)

    # z=-.17 ucunda ipin çıktığı küçük deri düğüm
    knot = smooth([
        (0., -.181), (.0078, -.180), (.0118, -.177), (.0136, -.171),
        (.0134, -.165), (.0112, -.160), (.0088, -.158),
    ], 22, 2)
    turned(
        big, "attila_whip", knot, (SX, SY, 0), 28, .2,
        C=lambda A, H: np.stack([
            np.clip(.34 + .26 * (.5 + .5 * np.maximum(np.cos(A * 5 + H * 360), np.cos(A * 5 - H * 360))), 0, 1),
            np.clip(.58 - .38 * (.5 + .5 * np.maximum(np.cos(A * 5 + H * 360), np.cos(A * 5 - H * 360))), 0, 1),
            np.clip(.40 + .55 * (.5 + .5 * np.maximum(np.cos(A * 5 + H * 360), np.cos(A * 5 - H * 360))), .22, 1),
        ], -1),
        wave=lambda A, H: .0011 * np.maximum(np.cos(A * 5 + H * 360), np.cos(A * 5 - H * 360)) * step(-.181, -.175, H) * step(-.158, -.163, H),
    )


def whip_handle_model(folder):
    big = Big("AttilaKirbacSap")
    whip_handle(big)
    big.export(folder)


def whip(folder):
    big = Big("AttilaKirbac")
    whip_handle(big)

    # Sapın ucundan (.070, -.029, -.17) çıkıp avucun önüne (x .10-.13) dönen ve
    # +X yönünde sarkan 3 tam oval halka (üstleri avuç içinde: x .075-.095, y -.030..-.045, z -.03..+.03)
    ctrl = [
        (SX, SY, -.170),
        (.080, -.027, -.188),
        (.116, -.023, -.175),
        (.130, -.021, -.130),
        # Halka 1 (y ~ -.020, X boyu ~32.5 cm, Z eni ~20.8 cm)
        (.242, -.020, -.112),
        (.362, -.019, -.084),
        (.410, -.020, -.008),
        (.362, -.021, +.066),
        (.250, -.022, +.096),
        (.148, -.026, +.068),
        (.085, -.031, -.016),
        # Halka 2 (y ~ -.037, X boyu ~33.8 cm, Z eni ~21.8 cm)
        (.152, -.035, -.084),
        (.258, -.036, -.104),
        (.378, -.037, -.074),
        (.428, -.037, +.006),
        (.378, -.038, +.084),
        (.262, -.038, +.114),
        (.154, -.038, +.084),
        (.090, -.039, +.004),
        # Halka 3 (y ~ -.054, X boyu ~30.8 cm, Z eni ~19.0 cm)
        (.152, -.049, -.072),
        (.242, -.053, -.104),
        (.344, -.055, -.078),
        (.394, -.055, -.012),
        (.346, -.055, +.056),
        (.246, -.055, +.086),
        (.146, -.051, +.068),
        (.086, -.045, +.022),
        # Avuçtan çıkıp aşağı (+X) sarkan uç
        (.148, -.058, -.034),
        (.250, -.063, -.068),
        (.368, -.065, -.078),
        (.432, -.065, -.075),
    ]
    pts, s = catmull_rom(ctrl, per_cm=3.1)
    T, N, B = sweep_frame(pts)
    a = RING(28)
    A, S = np.meshgrid(a, s, indexing="ij")
    u = S / s[-1]
    r_base = .0105 - .0060 * (u ** .88)
    b = whip_braid(A, S)
    R = r_base - .0006 + .0012 * b
    P = pts[None] + (R * np.cos(A))[..., None] * N[None] + (R * np.sin(A))[..., None] * B[None]
    palm_ao = np.exp(-(((pts[:, 0] - .088) / .035) ** 2 + ((pts[:, 2]) / .055) ** 2))[None]
    C = np.stack([
        np.clip(.34 + .28 * b + .07 * np.sin(S * 14 + A) - .08 * palm_ao, 0, 1),
        np.clip(.62 - .44 * b + .18 * palm_ao, 0, 1),
        np.clip(.38 + .62 * b - .22 * palm_ao, .16, 1),
    ], -1)
    uv = np.stack([A / (2 * math.pi), S * 4.0], -1)
    sheet(big, "attila_whip", P, .25, C, uv)

    # uç düğümü
    p_end, t_end, n_end, b_end = pts[-1], T[-1], N[-1], B[-1]
    kf = np.stack([n_end, b_end, t_end], 0)
    end_knot = smooth([(.0040, -.004), (.0074, .001), (.0082, .007), (.0074, .013), (.0042, .017), (0., .0185)], 16, 2)
    turned(
        big, "attila_whip", end_knot, p_end, 20, .15,
        C=lambda A, H: np.stack([
            np.clip(.34 + .24 * (.5 + .5 * np.cos(A * 4 + H * 420)), 0, 1),
            np.clip(.60 - .36 * (.5 + .5 * np.cos(A * 4 + H * 420)), 0, 1),
            np.clip(.42 + .52 * (.5 + .5 * np.cos(A * 4 + H * 420)), .25, 1),
        ], -1),
        frame=kf,
        wave=lambda A, H: .0007 * np.cos(A * 4 + H * 420) * step(-.002, .004, H) * step(.018, .013, H),
    )

    # düğümden sarkan 12 cm püskül (6 ince deri şerit, +X yönünde sarkar)
    tassel_base = p_end + t_end * .014
    for k in range(6):
        ang = k * 2 * math.pi / 6 + RNG.uniform(-.25, .25)
        splay = RNG.uniform(.008, .018)
        length = RNG.uniform(.112, .128)
        sy, sz = math.cos(ang), math.sin(ang)
        t_vals = np.linspace(0, 1, 22)
        wave_y = .0035 * np.sin(t_vals * 5.2 + k * 1.7) * t_vals
        wave_z = .0035 * np.cos(t_vals * 4.6 + k * 2.3) * t_vals
        tp = tassel_base[None] + np.stack([
            length * t_vals,
            splay * sy * (t_vals ** .75) + wave_y,
            splay * sz * (t_vals ** .75) + wave_z,
        ], -1)
        _, Nt, Bt = sweep_frame(tp)
        at = RING(8)
        AT, UT = np.meshgrid(at, t_vals, indexing="ij")
        rt = (.0018 - .0012 * UT) * np.clip((1.0 - UT) / .08, .15, 1.0)
        Pt = tp[None] + (rt * np.cos(AT))[..., None] * Nt[None] + (rt * np.sin(AT))[..., None] * Bt[None]
        Ct = np.stack([
            np.clip(.34 + .26 * UT + .08 * np.sin(AT * 2 + UT * 15), 0, 1),
            np.clip(.56 - .24 * UT, 0, 1),
            np.clip(.45 + .52 * step(0., .25, UT), .3, 1),
        ], -1)
        sheet(big, "attila_whip", Pt, .15, Ct)
    big.export(folder)


# ---------- 4. düz kırbaç ipi (AttilaKirbacIp)
def whip_rope(folder):
    big = Big("AttilaKirbacIp")
    x = np.linspace(0., 1., 161)
    a = RING(16)
    A, X = np.meshgrid(a, x, indexing="ij")
    b = whip_braid(A, X)
    R = .010 - .0006 + .0012 * b
    P = np.stack([X, R * np.cos(A), R * np.sin(A)], -1)
    C = np.stack([
        np.clip(.34 + .28 * b + .06 * np.sin(2 * math.pi * X * 2 + A), 0, 1),
        np.clip(.62 - .44 * b, 0, 1),
        np.clip(.38 + .62 * b, .2, 1),
    ], -1)
    uv = np.stack([A / (2 * math.pi), X * 4.0], -1)
    sheet(big, "attila_whip", P, .25, C, uv)
    big.export(folder)


# ---------- 5. kılıç taşı (AttilaTas)
def stone(folder):
    big = Big("AttilaTas")
    c0 = np.array([0., 0., .080])
    # 20 kesme düzlemi: taban (z=0), hafif eğik tepe, 8 dik yan kırık, 10 omuz kırığı
    raw_planes = [
        ((0., 0., -1.), .080),
        ((.04, -.05, 1.), .160),
        # 8 yan kırık düzlemi (~62 x 50 cm taban)
        ((.94, .10, .32), .275),
        ((-.93, -.14, .34), .258),
        ((-.12, .94, .32), .214),
        ((.14, -.93, .34), .206),
        ((.62, .72, .32), .242),
        ((-.64, .70, .34), .232),
        ((-.60, -.73, .33), .236),
        ((.66, -.68, .32), .230),
        # 10 omuz ve üst kırık düzlemi
        ((.70, .15, .70), .195),
        ((-.68, -.22, .70), .190),
        ((-.15, .74, .66), .172),
        ((.18, -.72, .67), .170),
        ((.55, .58, .60), .188),
        ((-.58, .54, .61), .185),
        ((-.54, -.58, .61), .182),
        ((.58, -.52, .63), .186),
        ((.35, .12, .93), .172),
        ((-.30, .22, .93), .170),
    ]
    PN = np.array([n for n, _ in raw_planes], float)
    PN /= np.linalg.norm(PN, axis=1, keepdims=True)
    PH = np.array([h for _, h in raw_planes], float)
    plane_tone = RNG.uniform(-.07, .07, len(PH))
    cracks = [
        (.05, .026, .145, .0024, .0055, .4),
        (.68, .016, .115, .0020, .0045, 1.7),
        (1.88, .008, .095, .0020, .0042, 2.9),
        (3.09, .026, .140, .0024, .0052, 4.1),
        (3.88, .016, .110, .0021, .0045, 5.2),
        (5.12, .010, .090, .0019, .0040, .9),
    ]
    waves = [
        (np.array([29., 17., 23.]), .8, .0022),
        (np.array([-21., 34., 19.]), 2.1, .0018),
        (np.array([53., -41., 47.]), 3.4, .0011),
        (np.array([-67., -59., 71.]), 1.2, .0008),
        (np.array([113., 89., -97.]), 4.5, .0005),
    ]

    def eval_rock(Q):
        d = Q / np.linalg.norm(Q, axis=-1, keepdims=True)
        denom = np.einsum("...j,kj->...k", d, PN)
        tk = np.where(denom > 1e-6, PH / np.maximum(denom, 1e-6), 1e9)
        order = np.argsort(tk, axis=-1)
        t1 = np.take_along_axis(tk, order[..., :1], axis=-1)[..., 0]
        t2 = np.take_along_axis(tk, order[..., 1:2], axis=-1)[..., 0]
        fid = order[..., 0]
        P = c0 + d * t1[..., None]
        ridge = np.exp(-((t2 - t1) / .012) ** 2)

        # ince granit pürüzü (tabanda z=0'da sıfırlanır)
        base_fade = step(.0, .028, P[..., 2])
        rough = np.zeros(P.shape[:-1])
        for wv, ph, amp in waves:
            rough += amp * np.sin(P[..., 0] * wv[0] + P[..., 1] * wv[1] + P[..., 2] * wv[2] + ph)
        P = P + d * (rough * base_fade)[..., None]

        # tepede (0,0)'da X yönünde 6 cm x 1.2 cm kılıç yarığı ve çevresinde ince çatlaklar
        x, y, z = P[..., 0], P[..., 1], P[..., 2]
        top_ok = step(.12, .16, z)
        ax = np.abs(x) / .030
        wy = .0060 * (np.clip(1. - np.clip(ax, 0., 1.) ** 2.6, 0., 1.) ** .55)
        slot = step(1.06, .88, ax) * step(wy + .0022, wy * .52, np.abs(y)) * top_ok
        rim = step(1.25, .94, ax) * step(wy + .0095, wy + .0012, np.abs(y)) * (1. - slot) * top_ok
        cr_depth = np.zeros_like(z)
        cr_mask = np.zeros_like(z)
        for ang, r0, r1, w_cr, d_cr, ph in cracks:
            ca, sa = math.cos(ang), math.sin(ang)
            along = x * ca + y * sa
            perp = -x * sa + y * ca + .0050 * np.sin(along * 46 + ph) + .0022 * np.sin(along * 112 + ph * 2)
            ln = step(r0 - .005, r0 + .007, along) * step(r1, r0 + (r1 - r0) * .32, along)
            cm = np.exp(-(perp / w_cr) ** 2) * ln * top_ok
            cr_depth += d_cr * cm
            cr_mask = np.maximum(cr_mask, cm)

        P[..., 2] = np.maximum(0., z - .052 * slot + .0022 * rim - cr_depth)
        grain = .5 + .5 * np.sin(x * 78 + y * 63 + z * 91) * np.cos(x * 43 - y * 87)
        ground_dirt = step(.065, .0, P[..., 2])
        C = np.stack([
            np.clip(.46 + plane_tone[fid] + .18 * ridge + .18 * rim + .08 * grain - .28 * slot - .20 * cr_mask - .10 * ground_dirt, 0, 1),
            np.clip(.24 - .14 * ridge - .16 * rim + .45 * ground_dirt + .45 * slot + .38 * cr_mask + .10 * (1 - grain), 0, 1),
            np.clip(.94 - .86 * slot - .55 * cr_mask - .28 * ground_dirt + .06 * ridge, .06, 1),
        ], -1)
        return P, C

    t = np.linspace(-1., 1., 53)
    g = t * (.20 + .80 * t * t)
    U, V = np.meshgrid(g, g, indexing="ij")
    ones = np.ones_like(U)
    faces = [
        np.stack([U, V, ones], -1),
        np.stack([V, U, -ones], -1),
        np.stack([ones, U, V], -1),
        np.stack([-ones, V, U], -1),
        np.stack([V, ones, U], -1),
        np.stack([U, -ones, V], -1),
    ]
    for Q in faces:
        P, C = eval_rock(Q)
        sheet(big, "attila_stone", P * [.72, .72, 1.] + [.40, .03, 0.], .4, C)          # karakterin önünde durur: +X ileri; yeri moves_attila.STONE ile aynı
    big.export(folder)


# ---------- 6. Hun oku (AttilaOk)
def arrow(folder):
    big = Big("AttilaOk")

    # üç kanatlı demir temren: ucu z=0'da, kovan z=.064'e çıkar
    core = smooth([
        (0., 0.), (.0014, .006), (.0026, .016), (.0036, .030),
        (.0042, .044), (.0048, .054), (.0049, .063), (.0043, .066),
    ], 14, 1)
    turned(
        big, "attila_iron", core, (0, 0, 0), 18, .15,
        C=lambda A, H: np.stack([
            np.clip(.34 + .22 * step(.045, 0., H) + .06 * np.sin(A * 3 + H * 180), 0, 1),
            np.clip(.22 + .42 * step(.015, .060, H), 0, 1),
            np.clip(.92 - .36 * step(.045, .064, H), .42, 1),
        ], -1),
    )
    zw = np.linspace(.001, .052, 14)
    w_reach = .0004 + .0112 * (step(.001, .041, zw) ** .78) * step(.052, .042, zw) + .0030 * step(.035, .052, zw)
    w_root = .0003 + .0022 * step(.001, .045, zw)
    w_thk = .0011 * (step(.001, .022, zw) * .7 + .3) * step(.053, .044, zw)
    prof_w = np.array([(0., -1.), (.30, -.78), (1., 0.), (.30, .78), (0., 1.), (0., -1.)])
    for k in range(3):
        phi = k * 2 * math.pi / 3
        er = np.array([math.cos(phi), math.sin(phi), 0.])
        et = np.array([-math.sin(phi), math.cos(phi), 0.])
        xr = prof_w[:, 0][:, None]
        yt = prof_w[:, 1][:, None]
        rr = w_root[None] + xr * (w_reach - w_root)[None]
        tt = yt * w_thk[None]
        XR = np.broadcast_to(xr, rr.shape)
        Pw = rr[..., None] * er + tt[..., None] * et + np.broadcast_to(zw, rr.shape)[..., None] * UP
        Cw = np.stack([
            np.clip(.30 + .42 * XR + .08 * step(.04, 0., zw[None]), 0, 1),
            np.clip(.52 - .38 * XR, 0, 1),
            np.clip(.46 + .52 * XR, .35, 1),
        ], -1)
        sheet(big, "attila_iron", Pw, .15, Cw)

    # ahşap gövde (z=.060..0.758, ahşap damarı)
    zs = np.linspace(.060, .758, 48)
    a = RING(16)
    A, Z = np.meshgrid(a, zs, indexing="ij")
    r_sh = .0042 + .00045 * np.sin((Z - .060) / .698 * math.pi)
    grain = np.sin(A * 7 + 2.2 * np.sin(Z * 17)) * .6 + np.sin(A * 13 + Z * 11) * .4
    R = r_sh + .00012 * grain
    Ps = np.stack([R * np.cos(A), R * np.sin(A), Z], -1)
    bind_ao = (
        np.exp(-((Z - .072) / .016) ** 2)
        + np.exp(-((Z - .624) / .012) ** 2)
        + np.exp(-((Z - .748) / .012) ** 2)
    )
    Cs = np.stack([
        np.clip(.48 + .14 * grain - .10 * bind_ao, 0, 1),
        np.clip(.24 + .12 * (1 - grain) + .36 * bind_ao, 0, 1),
        np.clip(.96 - .38 * bind_ao, .42, 1),
    ], -1)
    sheet(big, "attila_wood", Ps, .3, Cs)

    # temren dibinde ve tüylerin iki ucunda sargı
    for z0, z1, npt in ((.061, .082, 16), (.618, .630, 10), (.742, .754, 10)):
        zb = np.linspace(z0, z1, npt)
        rb = .0050 * np.ones_like(zb)
        rb[0] = .0043
        rb[-1] = .0043
        prof = np.stack([rb, zb], 1)
        turned(
            big, "attila_grip", prof, (0, 0, 0), 16, .15,
            C=lambda A, H: np.stack([
                np.clip(.36 + .20 * (.5 + .5 * np.sin(H * 2800 + A)), 0, 1),
                np.clip(.56 - .32 * (.5 + .5 * np.sin(H * 2800 + A)), 0, 1),
                np.clip(.46 + .50 * (.5 + .5 * np.sin(H * 2800 + A)), .32, 1),
            ], -1),
            wave=lambda A, H, a0=z0, a1=z1: .00032 * np.sin(H * 2800 + A) * step(a0, a0 + .002, H) * step(a1, a1 - .002, H),
        )

    # kuyrukta üç kır tüy (iki yüzlü, uçları yırtık)
    tf = np.linspace(0., 1., 28)
    uf = np.linspace(0., 1., 5)
    U, T = np.meshgrid(uf, tf, indexing="ij")
    zf = .624 + .122 * T
    env = (step(0., .22, tf) ** .75) * (.64 + .36 * tf) * step(1., .91, tf)
    for k in range(3):
        phi = k * 2 * math.pi / 3 + math.pi / 3
        er = np.array([math.cos(phi), math.sin(phi), 0.])
        et = np.array([-math.sin(phi), math.cos(phi), 0.])
        notch = np.zeros_like(tf)
        for _ in range(6):
            nt = RNG.uniform(.26, .93)
            notch += RNG.uniform(.20, .44) * np.exp(-((tf - nt) / RNG.uniform(.014, .026)) ** 2)
        notch = np.clip(notch, 0., .65)
        reach = .0158 * env * (1. - notch)
        rr = .0040 + U * reach[None]
        bend = .0020 * (U ** 1.8) * (.5 + .5 * T)
        th = .00032 * (1. - .65 * U)
        barbs = .5 + .5 * np.sin(T * 85 - U * 16 + k * 1.4)
        speck = .5 + .5 * np.sin(T * 27 + k * 2.1) * np.cos(U * 11 + T * 13)
        Cf = np.stack([
            np.clip(.44 + .22 * barbs + .14 * speck - .18 * notch[None] * U - .12 * (1 - U), 0, 1),
            np.clip(.24 + .24 * (1 - barbs) + .26 * notch[None] * U + .18 * (1 - U), 0, 1),
            np.clip(.52 + .46 * U - .20 * notch[None] * U, .3, 1),
        ], -1)
        P_neg = rr[..., None] * er + (bend - th)[..., None] * et + zf[..., None] * UP
        P_pos = rr[..., None] * er + (bend + th)[..., None] * et + zf[..., None] * UP
        sheet(big, "attila_feather", P_neg, .2, Cf)
        sheet(big, "attila_feather", P_pos[::-1], .2, Cf[::-1])

    # en üstte kemik gez (alt gövde + iki kiriş kulağı)
    nock_base = smooth([(.0041, .752), (.0048, .756), (.0054, .763), (.0052, .768), (.0030, .7685), (0., .7685)], 8, 1)
    turned(
        big, "attila_bone", nock_base, (0, 0, 0), 18, .15,
        C=lambda A, H: np.stack([
            np.clip(.62 + .18 * step(.752, .768, H), 0, 1),
            np.clip(.36 - .22 * step(.752, .766, H), 0, 1),
            np.clip(.62 + .36 * step(.752, .762, H), .45, 1),
        ], -1),
    )
    prong = smooth([(.0021, .766), (.0023, .771), (.0021, .776), (.0014, .779), (0., .780)], 7, 1)
    for sx in (1, -1):
        turned(
            big, "attila_bone", prong, (sx * .0031, 0, 0), 14, .12,
            C=lambda A, H: np.stack([
                np.clip(.66 + .18 * step(.766, .780, H), 0, 1),
                np.clip(.24 - .14 * step(.766, .779, H), 0, 1),
                np.clip(.76 + .24 * step(.766, .774, H), .55, 1),
            ], -1),
        )
    big.export(folder)


COLOR = {
    "attila_steel": (.38, .39, .42),
    "attila_gold": (.78, .60, .20),
    "attila_ruby": (.62, .06, .08),
    "attila_grip": (.20, .12, .08),
    "attila_whip": (.24, .14, .09),
    "attila_bone": (.82, .76, .62),
    "attila_stone": (.46, .45, .43),
    "attila_wood": (.46, .30, .17),
    "attila_feather": (.72, .70, .66),
    "attila_iron": (.32, .32, .35),
}


def look(
    folder,
    out,
    names=(
        ("AttilaKilic", (0, 0, .34), .96, ((0, 6), (62, 10))),
        ("AttilaKirbacSap", (.095, -.029, -.035), .42, ((15, 14), (105, 18))),
        ("AttilaKirbac", (.27, -.038, -.02), .68, ((0, 8), (65, 14))),
        ("AttilaKirbacIp", (.50, 0, 0), 1.10, ((0, 12), (45, 22))),
        ("AttilaTas", (0, 0, .11), .68, ((25, 34), (145, 42))),
        ("AttilaOk", (0, 0, .39), .88, ((20, 8), (110, 12))),
    ),
):
    import tailor
    for name, look_at, tall, turns in names:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=folder + "/" + name + ".glb")
        parts = []
        for ob in [o for o in bpy.data.objects if o.type == "MESH"]:
            me = ob.data
            me.calc_loop_triangles()
            V = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", V)
            V = (np.c_[V.reshape(-1, 3), np.ones(len(me.vertices))] @ np.array(ob.matrix_world).T)[:, :3] * [1, -1, 1]
            F = np.empty(len(me.loop_triangles) * 3, np.int32)
            me.loop_triangles.foreach_get("vertices", F)
            F = F.reshape(-1, 3)
            K = np.empty(len(me.loop_triangles), np.int32)
            me.loop_triangles.foreach_get("material_index", K)
            for i, m in enumerate(me.materials):
                parts.append((V.copy(), F[K == i][:, ::-1].copy(), COLOR.get(m.name, (.9, .9, .9))))
        tailor.preview(parts, out + "/on_" + name, turns, look_at, tall, (560, 700))


if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sword(a[0])
    whip_handle_model(a[0])
    whip(a[0])
    whip_rope(a[0])
    stone(a[0])
    arrow(a[0])
    if len(a) > 1:
        look(a[0], a[1])
