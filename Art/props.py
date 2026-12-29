"""Karakter eşyaları. Orijin kavrama noktasıdır, eşya +Z boyunca uzanır.
Kullanım: python props.py <çıktı klasörü | -> [önizleme.png]"""
import sys, os, random
from kit import *
import kit
from mathutils import Vector as V, noise as N

reset(); random.seed(7)
material("red_cord", (.22, .018, .015), .75); material("felt", (.035, .10, .11), .95); material("ivory", (.60, .50, .35), .35); material("felt_white", (.62, .58, .50), .95); material("felt_green", (.045, .085, .04), .95); material("gem", (.35, .008, .01), .08); material("gem_blue", (.01, .05, .22), .08); material("feather", (.70, .67, .60), .8); material("stone_grey", (.16, .15, .14), .8)
made = {}


def done(m, name, smooth=40): made[name] = m.object(name, smooth); return made[name]


def bent(p, amp, seed): return V(p) + V((N.noise(V((seed, 0, p[2] * 2.2))), N.noise(V((0, seed, p[2] * 2.2))), 0)) * amp


# --- Keloğlan'ın değneği: 1,45 m budaklı kızılcık, iki ucunda demir halka
m = Mesh(); L0, L1, n = -.62, .83, 90; ks = [(random.uniform(L0 + .1, L1 - .1), random.uniform(0, 2 * pi)) for _ in range(11)]
rings = []
for i in range(n + 1):
    z = L0 + (L1 - L0) * i / n; c = bent((0, 0, z), .022, 3.1); r0 = .0145 + .004 * (z - L0) / 1.45; ring = []
    for k in range(20):
        a = 2 * pi * k / 20; r = r0 * (1 + .12 * N.noise(V((cos(a) * 1.5, sin(a) * 1.5, z * 9))))
        for kz, ka in ks: r += .0095 * math.exp(-((z - kz) / .014) ** 2) * max(0, cos(a - ka)) ** 2
        ring.append((c.x + r * cos(a), c.y + r * sin(a), z))
    rings.append(ring)
for i in range(n):
    for k in range(20):
        j = (k + 1) % 20; u = lambda q: q / 20 * .2; v = lambda q: q * 1.45 / n / .5
        m.face("bark", [rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]], [(u(k), v(i)), (u(k + 1), v(i)), (u(k + 1), v(i + 1)), (u(k), v(i + 1))])
for z, h in ((L0, .055), (L1 - .055, .055), (L1 - .10, .014), (L0 + .085, .014)):
    c = bent((0, 0, z + h / 2), .022, 3.1); m.lathe("iron", (c.x, c.y, z), [(0, 0), (.021, 0), (.0225, .003), (.0225, h - .003), (.021, h), (0, h)], 24)
for i in range(16):                                           # deri sarım
    z = -.13 + i * .016; c = bent((0, 0, z), .022, 3.1); m.lathe("leather", (c.x, c.y, z), [(.0185, 0), (.0212, .004), (.0212, .012), (.0185, .0165)], 20)
c = bent((0, 0, .14), .022, 3.1); m.tube("leather", [(c.x + .02, c.y, .13), (c.x + .035, c.y + .005, .09), (c.x + .03, c.y + .012, .03), (c.x + .036, c.y + .01, -.03)], [.003, .003, .0025, .001], 6)
done(m, "KeloglanStaff")

# --- Sapan ve taş kesesi
m = Mesh()
for s in (-1, 1): m.tube("leather", [(s * .03, 0, -.02), (s * .05, .004, -.18), (s * .025, .01, -.36), (s * .008, .0, -.55)], .0028, 6)
for i in range(8):
    for j in range(5):
        P = lambda a, b: ((a / 8 - .5) * .075, (b / 5 - .5) * .05 * (1 - .5 * abs(a / 4 - 1) ** 2), -.02 - .022 * sin(pi * a / 8) - .008 * sin(pi * b / 5)); q = [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]
        m.face("leather", q); m.face("leather", [(x, y, z - .003) for x, y, z in reversed(q)])
m.lathe("stone_grey", (0, 0, -.052), [(0, 0), (.013, .004), (.018, .014), (.014, .024), (0, .029)], 12)
done(m, "KeloglanSling")
m = Mesh(); m.lathe("leather", (0, 0, -.13), [(0, 0), (.035, .004), (.052, .03), (.05, .06), (.03, .088), (.021, .098), (.03, .112), (.036, .125), (.027, .12), (0, .10)], 22)
m.lathe("red_cord", (0, 0, -.036), [(.0215, 0), (.0255, .004), (.0215, .008)], 20); m.tube("red_cord", [(.022, 0, -.03), (.034, .01, -.05), (.032, .014, -.08)], .002, 5)
done(m, "KeloglanPouch")

# --- Battal Gazi: düz ağır kılıç, darbe izli yuvarlak kalkan
m = Mesh(); B0, B1 = .055, .87
def section(z):
    t = (z - B0) / (B1 - B0); w = .029 * (1 - .28 * t) * (1 if t < .93 else math.sqrt(max(0, 1 - ((t - .93) / .07) ** 2)) * .98 + .02); e = .0032 * (1 - .4 * t)
    nick = .0016 * max(0, N.noise(V((z * 60, 2, 0)))) * (t < .9)
    return [(w - nick, 0, z), (w * .55, e, z), (w * .2, e * .82, z), (0, e * .45, z), (-w * .2, e * .82, z), (-w * .55, e, z), (-w + nick, 0, z), (-w * .55, -e, z), (-w * .2, -e * .82, z), (0, -e * .45, z), (w * .2, -e * .82, z), (w * .55, -e, z)]
S = [section(B0 + (B1 - B0) * i / 70) for i in range(71)]
for a, b in zip(S, S[1:]):
    for k in range(12): m.face("steel", [a[k], a[(k + 1) % 12], b[(k + 1) % 12], b[k]])
m.tube("brass", [(-.095, 0, .062), (-.06, 0, .046), (0, 0, .042), (.06, 0, .046), (.095, 0, .062)], [.009, .008, .013, .008, .009], 12)
for s in (-1, 1): m.lathe("brass", (s * .1, 0, .055), [(0, 0), (.011, .004), (.013, .011), (.009, .019), (0, .023)], 14)
for i in range(13): m.lathe("leather", (0, 0, -.078 + i * .0088), [(.0125, 0), (.0148, .0025), (.0148, .0065), (.0125, .009)], 18)
m.lathe("brass", (0, 0, -.118), [(0, 0), (.012, .001), (.021, .009), (.023, .018), (.018, .03), (.013, .04), (0, .04)], 20)
done(m, "BattalSword", 28)

m = Mesh(); R = .36                                           # kalkan: yüzü +X, tutamak orijinde
dome = lambda r: .085 * (1 - (r / R) ** 2) + .035
def dent(y, z, x): return x - .012 * max(0, N.noise(V((y * 7 + 5, z * 7, 1.3))) - .1) * 2
def shell(mat, r0, r1, off, seg=64, step=8):
    for j in range(step):
        a, b = r0 + (r1 - r0) * j / step, r0 + (r1 - r0) * (j + 1) / step
        for k in range(seg):
            t0, t1 = 2 * pi * k / seg, 2 * pi * (k + 1) / seg
            P = lambda r, t: (dent(r * cos(t), r * sin(t), dome(r) + off), r * cos(t), r * sin(t))
            q = [P(a, t0), P(b, t0), P(b, t1), P(a, t1)]
            m.face(mat, q if off >= 0 else q[::-1]) if a > 0 else m.face(mat, q[1:] if off >= 0 else q[1:][::-1])
shell("leather", .001, R, 0); shell("bark", .001, R, -.012)
shell("brass", .185, .205, .004, 64, 2)
for k in range(8):                                            # demir kollar
    t = 2 * pi * k / 8; pts = [(dent(r * cos(t), r * sin(t), dome(r) + .004), r * cos(t), r * sin(t)) for r in (.07, .14, .195, .25, .30, .35)]
    m.tube("iron", pts, .0065, 6)
    for r in (.12, .25, .33):
        x = dent(r * cos(t + .2), r * sin(t + .2), dome(r)); m.move(0, (x, r * cos(t + .2), r * sin(t + .2))); m.tube("brass", [(0, 0, 0), (.006, 0, 0), (.009, 0, 0)], [.0085, .0075, .002], 10); m.move()
rim = [(dome(R) - .004, R * cos(2 * pi * k / 72), R * sin(2 * pi * k / 72)) for k in range(72)]; m.tube("iron", rim, .011, 10, True)
prof = [(.085, 0), (.082, .012), (.06, .022), (.055, .05), (.035, .072), (.012, .083), (0, .098)]
for (a, x0), (b, x1) in zip(prof, prof[1:]):
    for k in range(32):
        t0, t1 = 2 * pi * k / 32, 2 * pi * (k + 1) / 32; P = lambda r, x, t: (dome(0) - .004 + x, r * cos(t), r * sin(t)); q = [P(a, x0, t0), P(b, x1, t0), P(b, x1, t1), P(a, x0, t1)]; m.face("steel", q if b > 0 else [q[0], q[1], q[3]])
for s in (-.09, .09): m.tube("leather", [(dome(.1) - .015, -.05, s), (.02, -.04, s), (.0, 0, s), (.02, .04, s), (dome(.1) - .015, .05, s)], .009, 8)
m.tube("leather", [(0, 0, -.1), (-.004, 0, 0), (0, 0, .1)], .012, 10)
done(m, "BattalShield")

# --- Attila: kılıç (efsanevi, sade ve eski), örgü kırbaç
m = Mesh(); B0, B1 = .05, .82; S = [section(B0 + (B1 - B0) * i / 60) for i in range(61)]
S = [[(x * 1.12 + .035 * ((p[0][2] - B0) / .77) ** 2, y, z) for x, y, z in p] for p in S]
for a, b in zip(S, S[1:]):
    for k in range(12): m.face("steel", [a[k], a[(k + 1) % 12], b[(k + 1) % 12], b[k]])
m.tube("brass", [(-.055, 0, .05), (-.03, 0, .046), (.03, 0, .046), (.055, 0, .05)], [.007, .012, .012, .007], 10)
m.lathe("leather", (0, 0, -.085), [(.0155, 0), (.0135, .03), (.0155, .065), (.014, .125)], 18)
for z in (-.06, -.03, 0, .025): m.lathe("brass", (0, 0, z), [(.0145, 0), (.0172, .002), (.0145, .005)], 18)
m.lathe("brass", (0, 0, -.115), [(0, 0), (.014, .002), (.022, .012), (.02, .024), (.0155, .031), (0, .031)], 18)
done(m, "AttilaSword", 28)

m = Mesh()
m.lathe("leather", (0, 0, -.11), [(0, 0), (.017, .002), (.021, .012), (.017, .024), (.0135, .035), (.0145, .12), (.0125, .22)], 18)
for z in (-.075, .09): m.lathe("brass", (0, 0, z), [(.0145, 0), (.0178, .003), (.0178, .010), (.0145, .013)], 18)
pts = []                                                      # yere sarılmış örgü kayış
for i in range(18):                                           # sapın ucundan çıkıp aşağı döner
    a = pi * i / 17; pts.append(V((.045 - .045 * cos(a), 0, .11 + .05 * sin(a))))
for i in range(132):                                          # elde toplanmış halkalar
    t = i / 131; a = 4.2 * 2 * pi * t; pts.append(V((.09 + .012 * sin(a * .5) - (.085 - .015 * t) * (1 - cos(a)) * .9, .006 * sin(a * 1.3) + .035 * t, .11 - .015 * t - (.155 - .02 * t) * (1 - cos(a - .5)) * .9 + .019 - .16 * sin(a) * .35)))
for s in (0, 1, 2): m.tube("leather", [p + V((cos(i * .9 + s * 2.1), sin(i * .9 + s * 2.1), sin(i * .9 + s * 2.1))) * .0042 * (1 - .75 * i / 149) for i, p in enumerate(pts)], [.0052 * (1 - .78 * i / 149) for i in range(150)], 6)
m.tube("red_cord", [pts[-1], pts[-1] + V((.03, .02, -.01)), pts[-1] + V((.05, .05, -.015))], [.0014, .0012, .0006], 5)
done(m, "AttilaWhip")
m = Mesh(); m.tube("bark", [(0, 0, -.38), (0, 0, .36)], .0042, 8)             # ok
m.lathe("steel", (0, 0, .35), [(.0055, 0), (.0055, .02), (.011, .03), (.0065, .055), (0, .085)], 4)
for k in range(3):
    a = 2 * pi * k / 3; q = [(.004 * cos(a), .004 * sin(a), -.35), (.022 * cos(a), .022 * sin(a), -.37), (.022 * cos(a), .022 * sin(a), -.27), (.004 * cos(a), .004 * sin(a), -.20)]; m.face("linen", q); m.face("linen", q[::-1])
done(m, "AttilaArrow")

# --- Nasreddin Hoca: ceviz baston, kalaylı bakır kazan, düdük
m = Mesh(); P = [bent((0, 0, z), .05, 9.3) for z in [-.78 + .05 * i for i in range(17)]]; o = P[-1]
P += [o + V((0, 0, .06)), o + V((.012, 0, .10)), o + V((.045, 0, .128)), o + V((.085, 0, .125)), o + V((.112, 0, .098)), o + V((.118, 0, .062))]
m.tube("bark", P, [.0125 + .003 * i / 17 + .0022 * (i % 4 == 1) for i in range(17)] + [.0165, .017, .0175, .018, .018, .015], 16)
m.lathe("copper", (P[0].x, P[0].y, -.795), [(0, 0), (.0145, .001), (.0155, .04), (.013, .042)], 18)
done(m, "HocaCane")
m = Mesh(); out = [(0, 0), (.10, .002), (.17, .02), (.215, .07), (.23, .13), (.222, .19), (.20, .235), (.196, .25), (.225, .262), (.228, .268)]
m.lathe("copper", (0, 0, -.13), out, 64); m.lathe("steel", (0, 0, -.13), [(.228, .268), (.222, .270), (.190, .252), (.193, .235), (.214, .19), (.222, .13), (.208, .073), (.165, .026), (.10, .008), (0, .006)], 64)
for k in range(30):                                           # perçin sırası ve kulp
    a = 2 * pi * k / 30; m.lathe("brass", (.2 * cos(a), .2 * sin(a), .108), [(.0045, -.003), (.0045, .002), (0, .004)], 6)
for s in (-1, 1):
    m.tube("iron", [(.20, s * .035, .085), (.235, s * .035, .10), (.24, s * .02, .10)], .007, 8); m.tube("iron", [(-.20, s * .035, .085), (-.235, s * .035, .10), (-.24, s * .02, .10)], .007, 8)
m.tube("iron", [(.238 * cos(pi * k / 24), .02 * sin(pi * k / 24), .10 + .20 * sin(pi * k / 24)) for k in range(25)], .0065, 10)
done(m, "HocaCauldron")
m = Mesh(); m.lathe("bark", (0, 0, -.07), [(0, 0), (.009, .001), (.0095, .03), (.0085, .06), (.0095, .10), (.007, .125), (.0045, .14), (0, .14)], 16)
for z in (-.055, .03): m.lathe("brass", (0, 0, z), [(.0088, 0), (.011, .002), (.011, .006), (.0088, .008)], 16)
for i in range(4): m.box("iron", (.0086, 0, -.03 + i * .016), (.002, .004, .004))
done(m, "HocaWhistle")

# --- Yeniçeri: yatağan, çakmaklı tüfek, ak börk
m = Mesh(); S = []
for i in range(61):                                           # öne kıvrık, tek ağızlı
    t = i / 60; z = .05 + .60 * t; x = .055 * sin(pi * 1.25 * t) - .035 * t; w = .021 + .009 * sin(pi * t) if t < .9 else (.021 + .009 * sin(pi * .9)) * (1 - ((t - .9) / .1) ** 2 * .96); e = .0035 * (1 - .45 * t)
    S.append([(x + w, 0, z), (x + w * .1, e * .7, z), (x - w * .8, e, z), (x - w, 0, z), (x - w * .8, -e, z), (x + w * .1, -e * .7, z)])
for a, b in zip(S, S[1:]):
    for k in range(6): m.face("steel", [a[k], a[(k + 1) % 6], b[(k + 1) % 6], b[k]])
m.lathe("brass", (0, 0, .025), [(.016, 0), (.0195, .006), (.024, .024), (.018, .036)], 18)
m.lathe("ivory", (0, 0, -.085), [(.0135, 0), (.0125, .04), (.0145, .08), (.0155, .112)], 18)
for s in (-1, 1): m.tube("ivory", [(0, s * .004, -.075), (.004, s * .02, -.10), (.010, s * .036, -.122), (.016, s * .040, -.138)], [.0125, .0135, .012, .004], 12)   # kulaklı kabza
for z in (-.05, -.015): m.lathe("brass", (0, 0, z), [(.0132, 0), (.0158, .002), (.0132, .005)], 16)
done(m, "YeniceriSword", 30)
m = Mesh(); m.tube("iron", [(0, 0, .12), (0, 0, .5), (0, 0, 1.12)], [.0145, .0125, .0115], 14); m.lathe("brass", (0, 0, 1.105), [(.0115, 0), (.0155, .004), (.0155, .02), (.009, .021)], 16)
m.tube("bark", [(.018, 0, 1.0), (.018, 0, .5), (.020, 0, .15), (.026, 0, 0), (.045, 0, -.12), (.070, 0, -.30), (.078, 0, -.34)], [.010, .014, .019, .022, .026, .040, .038], 14)
for z in (.25, .45, .65, .85): m.lathe("brass", (.006, 0, z), [(.024, 0), (.0255, .002), (.0255, .018), (.024, .02)], 18)
m.box("steel", (.012, .021, .06), (.03, .008, .13)); m.tube("steel", [(-.004, .028, .03), (-.026, .028, .045), (-.03, .028, .075)], [.006, .005, .003], 8); m.tube("iron", [(.03, 0, .06), (.058, 0, .045), (.06, 0, .0), (.038, 0, -.02)], .0028, 6); m.tube("iron", [(.034, 0, .035), (.046, 0, .02), (.044, 0, .008)], .002, 5)
done(m, "YeniceriMusket", 45)
m = Mesh()                                                    # ak keçe börk: dik yükselir, arkaya devrilir. Orijin alın hizası
P = [(0, 0, -.01), (0, 0, .05), (-.005, 0, .13), (-.018, 0, .21), (-.055, 0, .275), (-.115, 0, .285), (-.165, 0, .235), (-.185, 0, .13), (-.190, 0, -.02), (-.192, 0, -.15)]
m.tube("felt_white", P, [.103, .105, .103, .098, .088, .080, .076, .080, .086, .088], 28)
m.lathe("brass", (0, 0, -.012), [(.104, 0), (.109, .003), (.109, .036), (.104, .040)], 40)
for k in range(24): a = 2 * pi * k / 24; m.lathe("gem" if k % 2 else "gem_blue", (.109 * cos(a), .109 * sin(a), .004), [(0, 0), (.005, .003), (.005, .007), (0, .010)], 6)
m.tube("brass", [(.106, 0, .0), (.112, 0, .06), (.110, 0, .115)], [.011, .013, .004], 10); m.tube("feather", [(.112, 0, .10), (.118, 0, .19), (.10, 0, .28), (.06, 0, .33)], [.004, .016, .018, .002], 7)
done(m, "YeniceriHat", 50)

# --- Hoca'nın kavuğu, Battal Gazi'nin miğferi (orijin alın hizası)
m = Mesh(); m.lathe("felt_green", (0, 0, 0), [(.10, .02), (.108, .09), (.098, .16), (.06, .205), (0, .215)], 28)
for i in range(9):                                            # sarığın dolamaları
    a0 = i * .7; m.tube("felt_white", [((.118 + .012 * sin(k / 36 * 4 * pi + a0)) * cos(2 * pi * k / 36), (.118 + .012 * sin(k / 36 * 4 * pi + a0)) * sin(2 * pi * k / 36), .012 + i * .0125 + .016 * sin(2 * pi * k / 36 + a0)) for k in range(36)], .021, 9, True)
done(m, "HocaHat", 60)
m = Mesh(); m.lathe("steel", (0, 0, 0), [(.112, -.01), (.114, .02), (.110, .07), (.092, .125), (.055, .175), (.018, .215), (.008, .25), (0, .285)], 40)
m.lathe("brass", (0, 0, -.012), [(.113, 0), (.119, .003), (.119, .034), (.113, .038)], 40); m.box("steel", (.121, 0, -.03), (.006, .022, .10))
for k in range(8): a = 2 * pi * k / 8; m.tube("brass", [(r * cos(a), r * sin(a), z) for r, z in ((.115, .025), (.112, .07), (.094, .125), (.057, .175), (.02, .215))], .0035, 5)
for i in range(7):                                            # zincir ense örtüsü
    for k in range(34):
        a = radians(62 + 236 * k / 33); r = .113 + .004 * i; m.lathe("iron", (r * cos(a), r * sin(a), -.03 - i * .019), [(.0085, 0), (.0100, .004), (.0085, .016)], 6)
done(m, "BattalHat", 45)

# --- duvar kilimi ve İznik çini pano (Kapalıçarşı): yüzleri +X
m = Mesh(); W, H, NX, NZ = .8, 1.6, 10, 16
def hang(i, j): y, z = (i / NX - .5) * W, H * j / NZ; return (.02 + .018 * sin(y * 13) * (1 - z / H) + .006 * sin(z * 5), y, z)
for i in range(NX):
    for j in range(NZ):
        q = [hang(i, j), hang(i + 1, j), hang(i + 1, j + 1), hang(i, j + 1)]; uv = [((i + a) / NX * W / 1.6, (j + b) / NZ * H / 1.6) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))]
        m.face("kilim", q, uv); m.face("kilim", [(x - .006, y, z) for x, y, z in q[::-1]], uv[::-1])
for k in range(40): y = (k / 39 - .5) * W * .98; m.tube("linen", [(.02, y, .005), (.022 + random.uniform(-.004, .004), y + random.uniform(-.006, .006), -.05), (.02, y + random.uniform(-.01, .01), -.10)], [.003, .0028, .001], 4)
m.tube("bark", [(.018, -W / 2 - .06, H + .01), (.018, W / 2 + .06, H + .01)], .014, 10); done(m, "Kilim", 60)
for name, mat in (("IznikPanel", "iznik"), ("SeljukPanel", "seljuk")):
    m = Mesh(); m.face(mat, [(.03, -1, 0), (.03, 1, 0), (.03, 1, 2), (.03, -1, 2)], [(0, 0), (2, 0), (2, 2), (0, 2)])
    for y, z, a, b in ((0, -.05, 2.2, .1), (0, 2.05, 2.2, .1), (-1.05, 1, .1, 2), (1.05, 1, .1, 2)): m.box("trim", (.03, y, z), (.08, a, b))
    done(m, name)

only = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else None
if sys.argv[1] != "-":
    for name, ob in made.items():
        if not only or name in only: export(ob, f"{sys.argv[1]}/{name}.glb")
if len(sys.argv) > 2 and only:                                # kültür eşyaları önizlemesi
    lay = dict(Kilim=(2.05, .1, .12, -90), IznikPanel=(-.95, -.9, -.15, -90), SeljukPanel=(1.75, -1.0, -.15, -90), YeniceriSword=(.52, .5, .62, 0), YeniceriMusket=(1.05, .5, .50, 0), YeniceriHat=(-.75, .9, 1.05, -60), HocaHat=(-.12, .9, 1.05, -60), BattalHat=(-.42, .9, .45, -60))
elif len(sys.argv) > 2:
    lay = dict(KeloglanStaff=(-.95, 0, .66, 0), KeloglanSling=(-.72, 0, 1.25, 0), KeloglanPouch=(-.72, 0, .55, 0), BattalSword=(-.42, 0, .32, 0), BattalShield=(-.02, 0, .95, -90), AttilaSword=(.42, 0, .32, 0), AttilaWhip=(.72, 0, 1.0, 0), AttilaArrow=(.62, 0, .42, 0), HocaCane=(.98, 0, .82, 0), HocaCauldron=(1.33, 0, .95, 0), HocaWhistle=(1.2, 0, .45, 0))
if len(sys.argv) > 2:
    for name, ob in made.items(): ob.hide_render = name not in lay
    for name, (x, y, z, t) in lay.items(): made[name].location = (x, y, z); made[name].rotation_euler = (0, 0, radians(-t))
    g = Mesh(); material("back", (.055, .05, .047), .7); g.face("back", [(-6, 1.2, -1), (6, 1.2, -1), (6, 1.2, 5), (-6, 1.2, 5)][::-1]); g.object("Back")
    def area(p, e, c, s):
        d = bpy.data.lights.new("A", "AREA"); d.energy = e; d.color = c; d.size = s; o = bpy.data.objects.new("A", d); o.location = p; o.rotation_euler = (V((.15, 0, .8)) - V(p)).to_track_quat("-Z", "Y").to_euler(); bpy.context.collection.objects.link(o)
    area((-2, 3, 3), 90, (1, .86, .7), 1.4); area((3, 2, 1.2), 45, (.6, .75, 1), 1.2); area((0, 1.0, 3.2), 40, (1, .7, .45), 1)
    shoot(sys.argv[2], (.2, -4.2, .95), (.2, 0, .82), 33 if only else 44, (1500, 1000), 32, world=(.05, .05, .06))
