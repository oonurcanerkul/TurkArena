"""Keloğlan'ın değneği: budaklı kızılcık, 1,45 m, iki ucunda dövme demir halka, ortasında yıpranmış deri sarım. Eksen Z, tutuş noktası ortada.
Kullanım: blender -b --factory-startup -P Art/keloglan_staff.py -- <çıktı klasörü>"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stonekit import Big, sheet, tube

RNG = np.random.default_rng(1453); HALF = .725; SIZE = .5
KNOTS = [(z, RNG.uniform(0, 2 * math.pi), RNG.uniform(.0026, .0050), RNG.uniform(.010, .017), RNG.uniform(.42, .62)) for z in (-.60, -.47, -.355, -.235, -.165, .175, .262, .372, .468, .585, .662)]


def spine(z):
    """Dalın doğal eğriliği; budaklarda küçük kırılmalar."""
    x = .0042 * np.sin(z * 4.3 + .4) + .0020 * np.sin(z * 11. + 1.1); y = .0036 * np.sin(z * 3.6 + 2.2) + .0016 * np.sin(z * 13. + .3)
    for k, (at, turn, *_ ) in enumerate(KNOTS):
        s = np.tanh((z - at) / .02) * .0011; x = x + s * math.cos(turn); y = y + s * math.sin(turn)
    return np.stack([x, y, z], -1)


def radius(a, z):
    r = .0146 - .0008 * z + .0005 * np.sin(z * 19. + 1.) + .00035 * np.sin(2 * a + z * 7.); shade = np.ones_like(r); dirt = np.zeros_like(r)
    for at, turn, power, tall, wide in KNOTS:
        d = np.abs((a - turn + math.pi) % (2 * math.pi) - math.pi); q = np.hypot((z - at) / tall, d / wide)
        r = r + power * np.exp(-(q ** 2) * 1.1) - power * .34 * np.exp(-((q - .42) / .13) ** 2) + power * .20 * np.exp(-((z - at) / tall) ** 2)      # şişkinlik, halka çukuru, bilezik
        shade = shade - .5 * np.exp(-((q - .42) / .15) ** 2) - .18 * np.exp(-((q - 1.35) / .3) ** 2); dirt = dirt + .55 * np.exp(-((q - .42) / .2) ** 2)
        grain = np.exp(-(q / 1.5) ** 2); r = r + .00025 * grain * np.sin(q * 26.)
    flow = a * 17 + 5. * np.sin(z * 9.) + 2.2 * np.sin(z * 31. + a * 2)
    r = r + .00016 * np.sin(flow) + .00009 * np.sin(a * 41 + 9. * np.sin(z * 6. + 1.))                                                              # boyuna lif
    return r, np.clip(shade, .25, 1), np.clip(dirt, 0, 1)


def around(z, r, a):
    return spine(z) + np.stack([r * np.cos(a), r * np.sin(a), np.zeros_like(r)], -1)


def wood(big):
    a = np.linspace(0, 2 * math.pi, 73); z = np.linspace(-HALF, HALF, 1300); A, Z = np.meshgrid(a, z, indexing="ij"); r, shade, dirt = radius(A, Z)
    worn = np.exp(-(Z / .30) ** 2)                                                                                                                 # tutulan yer cilalı ve açık
    tone = np.clip(.5 + .16 * np.sin(A * 3 + Z * 5) * np.sin(Z * 13.) + .24 * worn - .10, 0, 1)
    sheet(big, "staff_wood", around(Z, r, A), SIZE, np.stack([tone, np.clip(dirt + .25 * np.exp(-((np.abs(Z) - .66) / .05) ** 2), 0, 1), shade], -1), np.stack([A * .0146 / SIZE, Z / SIZE], -1))
    for end in (-1, 1):
        q = np.linspace(0, 1, 9); Q, B = np.meshgrid(q, a, indexing="ij"); base, *_ = radius(B, np.full_like(B, end * HALF)); P = around(np.full_like(B, end * HALF) + end * .0016 * (1 - Q ** 2), base * Q, B)
        sheet(big, "staff_wood", P if end > 0 else P[:, ::-1], SIZE, np.broadcast_to([.35, .5, .7], P.shape))


def ring(big, at, tall, thick=.0021, seg=96):
    """Dövme demir bilezik: çekiç izli, kenarı pahlı."""
    prof = [(0, -.5), (.55, -.5), (.86, -.46), (1, -.38), (1.02, -.2), (1, 0), (1.03, .2), (1, .38), (.86, .46), (.55, .5), (0, .5)]
    a = np.linspace(0, 2 * math.pi, seg + 1); rows = []; shade = []
    hit = [(RNG.uniform(0, 2 * math.pi), RNG.uniform(-.4, .4), RNG.uniform(.14, .3), RNG.uniform(.00015, .00042)) for _ in range(34)]
    fine = np.interp(np.linspace(0, len(prof) - 1, 45), np.arange(len(prof)), [p[0] for p in prof]), np.interp(np.linspace(0, len(prof) - 1, 45), np.arange(len(prof)), [p[1] for p in prof])
    for out, up in zip(*fine):
        z = np.full_like(a, at + up * tall); base = np.max(radius(a, np.full_like(a, at))[0]) - .0004; dent = np.zeros_like(a)
        for t, u, wide, deep in hit:
            d = np.abs((a - t + math.pi) % (2 * math.pi) - math.pi); dent = dent + deep * np.exp(-((d / wide) ** 2 + ((up - u) / .22) ** 2))
        rows.append(around(z, base + out * thick - dent * min(1, out), a)); shade.append(np.stack([.5 + 900 * (.0002 - dent), np.full_like(a, .35 + .5 * (abs(up) > .44)), np.clip(1 - 700 * dent, .4, 1)], -1))
    sheet(big, "staff_iron", np.asarray(rows).transpose(1, 0, 2), .3, np.asarray(shade).transpose(1, 0, 2))
    for k in range(3):                                                                                                                             # perçinler
        t = 2 * math.pi * k / 3 + at * 9; face = around(np.array([at]), np.array([np.max(radius(np.array([t]), np.array([at]))[0]) + thick + .0006]), np.array([t]))[0]; n = np.array([math.cos(t), math.sin(t), 0]); s = np.array([-math.sin(t), math.cos(t), 0]); u = np.array([0, 0, 1.])
        q = np.linspace(0, math.pi / 2, 7); b = np.linspace(0, 2 * math.pi, 17); Q, B = np.meshgrid(q, b, indexing="ij")
        dome = face + .0030 * np.sin(Q)[..., None] * (np.cos(B)[..., None] * s + np.sin(B)[..., None] * u) + (.0016 * np.cos(Q) - .0009)[..., None] * n
        sheet(big, "staff_iron", dome, .3, np.broadcast_to([.62, .2, 1.], dome.shape))


def wrap(big, low=-.135, high=.135, wide=.030, pitch=.0235):
    """Üst üste binen deri şerit, iki ucunda sicim bağ."""
    turns = (high - low) / pitch; s = np.linspace(0, turns, int(turns * 72)); w = np.linspace(-.5, .5, 17); S, W = np.meshgrid(s, w, indexing="ij"); a = S * 2 * math.pi; z = low + S * pitch + W * wide
    slip = .0011 * np.sin(S * 5.1) + .0008 * np.sin(S * 13.7 + 1); z = z + slip * (1 - 2 * np.abs(W)); lift = .0012 + .0017 * np.clip((.5 - W) * 1.25, 0, 1) ** 1.5; edge = np.clip((.5 - np.abs(W)) / .07, 0, 1) ** .5
    crease = .00035 * np.sin(a * 5 + W * 9 + 3 * np.sin(S * 2.3)) * np.sin(W * 14 + S * 3) + .00022 * np.sin(a * 13 + 4 * np.sin(S * 3.1))
    P = around(z, radius(a % (2 * math.pi), z)[0] * .55 + .0066 + lift * edge + crease * edge, a)
    col = np.stack([np.clip(.5 + .3 * np.sin(S * 1.7) * np.sin(a * .5) + 300 * crease, 0, 1), np.clip(.7 * (np.abs(W) > .38) + .2, 0, 1), np.clip(.45 + .6 * edge, 0, 1)], -1)
    sheet(big, "staff_leather", P.transpose(1, 0, 2)[::-1] if False else P, .25, col, np.stack([a * .016 / .25, W * wide / .25], -1))
    for at in (low - .006, high + .004):
        t = np.linspace(0, 5.3, 380); b = t * 2 * math.pi; zz = at + t * .0021 - .005; tube(big, "staff_cord", around(zz, radius(b % (2 * math.pi), zz)[0] * .55 + .0092 + .0002 * np.sin(b * 9), b), .00125, 9, .05, C=[.5, .3, .9])
    start = around(np.array([low - .006]), np.array([.0185]), np.array([1.2]))[0]; t = np.linspace(0, 1, 40)                                          # sarkan iki deri uç
    for k, long in enumerate((.105, .078)):
        P = start + np.stack([.010 * t + .004 * np.sin(t * 5 + k), .006 * (k * 2 - 1) * t + .004 * np.sin(t * 4 + 2 * k), -long * t], -1); side = np.stack([np.cos(t * 2.4 + k), np.sin(t * 2.4 + k), 0 * t], -1); v = np.linspace(-1, 1, 5)
        strip = P[:, None] + side[:, None] * (v[None, :, None] * .0032); n = np.cross(side, [0, 0, 1.])[:, None] * .0009
        for way in (1, -1):
            face = strip + n * way; sheet(big, "staff_leather", face if way > 0 else face[:, ::-1], .25, np.broadcast_to([.4, .5, .9], face.shape))


def main(folder):
    big = Big("KeloglanStaff"); wood(big); wrap(big)
    for end in (-1, 1): ring(big, end * .700, .036); ring(big, end * .640, .011, .0016)
    big.export(folder)


main(sys.argv[sys.argv.index("--") + 1])
