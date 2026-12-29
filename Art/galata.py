"""Galata Meydanı. Ölçüler koddaki taslakla aynıdır: kule merkezi (23,5, 0), dış yarıçap 8,22 m, tepe yaklaşık 63 m.
Kullanım: python galata.py <çıktı.glb> [önizleme klasörü]"""
import sys, random, os
from kit import *

SIZE = (1600, 900) if os.environ.get("FINAL") else (960, 540)
reset(); random.seed(63)
material("glass_warm", (1., .46, .13), .3, 0, 1.1); material("glass_dark", (.012, .016, .022), .06); material("lamp", (1., .62, .26), .3, 0, 12.)
material("curtain", (.30, .17, .085), .9, 0, .55); material("void", (.006, .005, .005), .9); material("gold", (.72, .42, .10), .3, 1.)
m = Mesh(); loose = Mesh()                                   # loose: darbede sarsılan kepenkler


def arch(mat, y, z, w, h, x0, x1, band, seg=10, pane=None):
    """x yönüne bakan kemerli çerçeve: x0 duvar yüzü, x1 öne çıkan yüz."""
    r = w / 2
    path = [(-r, z), (-r, z + h - r)] + [(-r * cos(pi * k / seg), z + h - r + r * sin(pi * k / seg)) for k in range(1, seg)] + [(r, z + h - r), (r, z)]
    out = [(-r - band, z), (-r - band, z + h - r)] + [(-(r + band) * cos(pi * k / seg), z + h - r + (r + band) * sin(pi * k / seg)) for k in range(1, seg)] + [(r + band, z + h - r), (r + band, z)]
    for (a, b), (c, d) in zip(zip(path, path[1:]), zip(out, out[1:])):
        P = lambda q, x: (x, y + q[0], q[1])
        m.face(mat, [P(c, x1), P(a, x1), P(b, x1), P(d, x1)]); m.face(mat, [P(a, x1), P(a, x0), P(b, x0), P(b, x1)]); m.face(mat, [P(c, x0), P(c, x1), P(d, x1), P(d, x0)])
    if pane: m.face(pane, [(x0 + .02, y + p[0], p[1]) for p in reversed(path)])


# --- kule
T = (23.5, 0, 0)
m.lathe("trim", T, [(9.0, -.3), (9.0, .55), (8.85, .7), (8.85, 1.25), (8.6, 1.45), (8.25, 1.55)], 72)
m.lathe("ashlar", T, [(8.3, 1.5), (8.22, 14), (8.22, 36.6)], 72)
m.lathe("trim", T, [(8.22, 36.4), (8.55, 36.8), (8.6, 37.2), (8.3, 37.4), (8.18, 37.5)], 72)
m.lathe("ashlar", T, [(8.15, 37.4), (8.15, 43.1)], 72)
m.lathe("trim", T, [(8.15, 42.7), (8.5, 43.0), (9.3, 43.3), (9.45, 43.6), (9.45, 43.75), (7.2, 43.75)], 72)
m.lathe("ashlar", T, [(7.2, 43.7), (7.2, 49.2)], 72)
m.lathe("trim", T, [(7.2, 48.9), (7.6, 49.3), (7.75, 49.6), (7.5, 49.75)], 72)
m.lathe("lead", T, [(7.75, 49.65), (6.9, 51.0), (4.2, 55.6), (1.5, 60.2), (.25, 61.7)], 48)
for k in range(24):                                           # külahın kurşun dikişleri
    a = 2 * pi * k / 24; m.tube("lead", [(T[0] + r * cos(a), r * sin(a), z) for r, z in ((7.75, 49.7), (6.9, 51.03), (4.2, 55.63), (1.5, 60.23), (.3, 61.6))], .05, 5)
m.lathe("gold", T, [(.25, 61.6), (.3, 61.9), (.1, 62.2), (.22, 62.6), (.08, 62.9), (.04, 63.9), (0, 64)], 12)
for k in range(48):                                           # seyir balkonu korkuluğu
    a = 2 * pi * k / 48; m.tube("iron", [(T[0] + 9.3 * cos(a), 9.3 * sin(a), 43.7), (T[0] + 9.3 * cos(a), 9.3 * sin(a), 44.8)], .025, 5)
for z in (44.2, 44.8): m.tube("iron", [(T[0] + 9.3 * cos(2 * pi * k / 48), 9.3 * sin(2 * pi * k / 48), z) for k in range(48)], .035, 5, True)
for k in range(14):
    a = 360 / 14 * k
    m.move(a, T); arch("trim", 0, 38.3, 1.35, 3.6, 8.15, 8.45, .3, 10, "glass_warm"); arch("trim", 0, 44.6, 1.2, 3.3, 7.2, 7.46, .25, 10, "glass_warm")
    m.box("iron", (8.2, 0, 40), (.05, .05, 3.3)); m.box("iron", (8.2, 0, 40), (.05, 1.3, .05))
    if k % 2 == 0:
        for z in (11.5, 20, 28.5): arch("trim", 0, z, .62, 1.75, 8.22, 8.40, .2, 8, "void")
m.move(180, T)                                                # kapı meydana bakar
arch("trim", 0, 0, 2.3, 4.2, 8.7, 9.35, .55, 14); arch("ashlar", 0, 0, 3.4, 4.75, 8.7, 9.15, .4, 14)
m.face("void", [(8.98, y, z) for y, z in [(-1.15, 0), (1.15, 0), (1.15, 3.05)] + [(1.15 * cos(pi * k / 10), 3.05 + 1.15 * sin(pi * k / 10)) for k in range(1, 10)] + [(-1.15, 3.05)]])
for s in (-1, 1):
    m.box("wood", (9.03, s * .57, 1.55), (.1, 1.1, 3.1))
    for z in (.5, 1.5, 2.6): m.box("iron", (9.1, s * .57, z), (.05, 1.06, .11))
    m.tube("iron", [(9.13, s * .16 + .09 * cos(2 * pi * k / 14), 1.45 + .09 * sin(2 * pi * k / 14)) for k in range(14)], .016, 6, True)
    m.box("iron", (9.45, s * 2.1, 3.15), (.3, .05, .05)); m.lathe("lamp", (9.65, s * 2.1, 2.7), [(0, 0), (.1, .03), (.14, .3), (0, .36)], 8)
for k in range(3): m.box("trim", (9.5 + .4 * (2 - k), 0, .08 + .16 * k - .06), (.9, 5.2 - .7 * k, .17))
m.move()


# --- apartmanlar
def facade(turn, out, width, floors, wall, style):
    """Ön yüzü meydana bakar: yerel -X. Pencereler gerçek boşluktur."""
    m.move(turn); loose.move(turn)
    X = out; g = 3.7; fh = 3.5; top = g + floors * fh; half = width / 2
    n = 3; bay = width / n; w, h, sill = 1.12, 2.05, .75
    F = lambda x, y0, z0, y1, z1, mat: m.face(mat, [(x, y1, z0), (x, y0, z0), (x, y0, z1), (x, y1, z1)])   # -X'e bakan yüz
    # zemin kat: taş kaplama, kepenkli dükkân ve kapı
    door = random.choice((-1, 1)); dw, dh = 1.3, 2.9; dy = door * (half - 1.15); sy, sw, sh = -door * .75, width - 3.6, 2.9
    cuts = sorted([(dy - dw / 2, dy + dw / 2, dh), (sy - sw / 2, sy + sw / 2, sh)]); y = -half
    for a, b, z in cuts: F(X, y, 0, a, g, "trim"); F(X, a, z, b, g, "trim"); y = b
    F(X, y, 0, half, g, "trim")
    for a, b, z in cuts:
        m.face("trim", [(X, a, 0), (X + .35, a, 0), (X + .35, a, z), (X, a, z)]); m.face("trim", [(X + .35, b, 0), (X, b, 0), (X, b, z), (X + .35, b, z)]); m.face("trim", [(X, b, z), (X, a, z), (X + .35, a, z), (X + .35, b, z)])
    F(X + .3, dy - dw / 2, 0, dy + dw / 2, 2.25, "wood"); F(X + .3, dy - dw / 2, 2.25, dy + dw / 2, dh, random.choice(("glass_warm", "glass_dark")))
    m.box("wood", (X + .27, dy, 2.25), (.12, dw, .1)); m.box("iron", (X + .26, dy + .45, 1.1), (.06, .04, .3))
    k = int(sh / .1)                                          # sarmal kepenk
    for i in range(k):
        z = i * sh / k; d = sh / k
        loose.face("lead", [(X + .20, sy + sw / 2, z), (X + .20, sy - sw / 2, z), (X + .16, sy - sw / 2, z + d * .5), (X + .16, sy + sw / 2, z + d * .5)])
        loose.face("lead", [(X + .16, sy + sw / 2, z + d * .5), (X + .16, sy - sw / 2, z + d * .5), (X + .20, sy - sw / 2, z + d), (X + .20, sy + sw / 2, z + d)])
    m.box("iron", (X + .05, sy, sh + .16), (.34, sw + .3, .3)); m.box("wood", (X - .06, sy, sh + .5), (.12, sw + .2, .34))
    for i in range(3): m.box("trim", (X - .05 - .05 * i, 0, g - .22 + .12 * i), (.12 + .1 * i, width, .12))
    balcony = random.randrange(floors); bay_floor = style == 2
    for f in range(floors):
        z0 = g + f * fh
        for b in range(n):
            a = -half + b * bay; c = a + bay / 2; l, r, s, t = c - w / 2, c + w / 2, z0 + sill, z0 + sill + h
            F(X, a, z0, l, z0 + fh, wall); F(X, r, z0, a + bay, z0 + fh, wall); F(X, l, z0, r, s, wall); F(X, l, t, r, z0 + fh, wall)
            D = X + .24
            m.face(wall, [(X, l, s), (D, l, s), (D, l, t), (X, l, t)]); m.face(wall, [(D, r, s), (X, r, s), (X, r, t), (D, r, t)]); m.face(wall, [(X, r, t), (X, l, t), (D, l, t), (D, r, t)])
            lit = random.random() < .36; F(D, l, s, r, t, "glass_warm" if lit else "glass_dark")
            if lit and random.random() < .75:
                for q in (-1, 1): e = c + q * w / 2; k = c + q * random.uniform(.12, .38); F(D - .012, min(e, k), s, max(e, k), t, "curtain")
            for q in (l + .04, c, r - .04): m.box("wood", (D - .03, q, (s + t) / 2), (.07, .08, h))
            for q in (s + .04, s + h * .68, t - .04): m.box("wood", (D - .03, c, q), (.07, w, .07))
            m.box("trim", (X - .09, c, s - .06), (.32, w + .5, .12))
            for q in (l - .1, r + .1): m.box("trim", (X - .03, q, (s + t) / 2), (.1, .18, h))
            m.box("trim", (X - .05, c, t + .1), (.16, w + .44, .2)); m.box("trim", (X - .1, c, t + .27), (.28, w + .62, .1))
            if style == 1: m.face("trim", [(X - .12, c + .8, t + .32), (X - .12, c - .8, t + .32), (X - .12, c, t + .68)]); m.box("trim", (X - .06, c, t + .36), (.12, .3, .1))
            if style == 0:                                    # açık ahşap kepenkler
                for q in (l - .33, r + .33):
                    loose.box("wood", (X - .07, q, (s + t) / 2), (.05, .52, h))
                    for i in range(12): loose.box("wood", (X - .105, q, s + .12 + i * h / 12.6), (.03, .42, .07))
            if f == balcony and b == 1:
                m.box("trim", (X - .5, c, z0 + .06), (1.0, 2.2, .14))
                for q in (-.8, .8): m.box("trim", (X - .25, c + q, z0 - .16), (.5, .16, .3))
                for i in range(15): m.tube("iron", [(X - .95, c - 1.02 + i * .1457, z0 + .13), (X - .95, c - 1.02 + i * .1457, z0 + 1.0)], .012, 4)
                for q in (-1.02, 1.02):
                    for i in range(6): m.tube("iron", [(X - .95 + i * .17, c + q, z0 + .13), (X - .95 + i * .17, c + q, z0 + 1.0)], .012, 4)
                m.tube("iron", [(X, c - 1.02, z0 + 1.0), (X - .95, c - 1.02, z0 + 1.0), (X - .95, c + 1.02, z0 + 1.0), (X, c + 1.02, z0 + 1.0)], .025, 5)
        m.box("trim", (X - .04, 0, z0 + fh - .02), (.14, width, .14))
    for i, (d, z) in enumerate(((.18, 0), (.32, .16), (.5, .32), (.62, .46))): m.box("trim", (X + .3 - d / 2, 0, top + z + .08), (d + .6, width + .1, .16))
    for i in range(int(width / .55)): m.box("trim", (X - .22, -half + .3 + i * .55, top + .02), (.34, .16, .2))
    m.box(wall, (X + .35, 0, top + .95), (.4, width, .75)); m.box("trim", (X + .33, 0, top + 1.36), (.55, width + .06, .1))
    # gövde, çatı, baca
    m.face(wall, [(X, -half, 0), (X + 9, -half, 0), (X + 9, -half, top), (X, -half, top)]); m.face(wall, [(X + 9, half, 0), (X, half, 0), (X, half, top), (X + 9, half, top)])
    m.face("lead", [(X, -half, top + .5), (X + 9, -half, top + .5), (X + 9, half, top + .5), (X, half, top + .5)])
    m.box(wall, (X + 3, half - 1.5, top + 1.6), (.7, 1.1, 2.4)); m.lathe("lead", (X + 3, half - 1.5, top + 2.8), [(.2, 0), (.2, .5), (.28, .5), (0, .75)], 10)
    p = half - .16; m.tube("lead", [(X - .1, p, top), (X - .1, p, .3), (X - .3, p, .12)], .06, 7)
    for z in range(2, int(top), 3): m.box("iron", (X - .06, p, z), (.12, .2, .05))
    m.move()


walls = ("plaster_ochre", "plaster_grey", "plaster_rose")
for i in range(11): facade(62 + i * 23.6, 20.5, 8.75, random.choice((3, 4, 4)), walls[i % 3], i % 3)
for i, a in enumerate((-49, -37, 37, 49)): facade(a, 36, 11, 4, walls[(i + 1) % 3], i % 3)

# --- sokak lambaları (koddaki ışıklarla aynı yerde), babalar
for i in range(6):
    a = radians(30 + 60 * i); c = (11.8 * cos(a), 11.8 * sin(a), 0)
    m.lathe("iron", c, [(.24, 0), (.24, .1), (.17, .16), (.15, .5), (.1, .58), (.12, .68), (.06, .8), (.045, 2.9), (.08, 3.0), (.04, 3.08), (.04, 3.55), (.12, 3.62), (.14, 3.7)], 14)
    m.lathe("lamp", c, [(.12, 3.72), (.2, 4.28)], 6); m.lathe("iron", c, [(.27, 4.27), (.25, 4.34), (.1, 4.52), (.05, 4.6), (.06, 4.66), (0, 4.78)], 6)
    for k in range(6):
        t = 2 * pi * k / 6; m.tube("iron", [(c[0] + .125 * cos(t), c[1] + .125 * sin(t), 3.7), (c[0] + .21 * cos(t), c[1] + .21 * sin(t), 4.3)], .013, 4)
    for s in (-1, 1): m.tube("iron", [(c[0] + s * .3 * -sin(a), c[1] + s * .3 * cos(a), 3.3), (c[0], c[1], 3.3)], .018, 5)
for i in range(30):
    a = radians(6 + i * 12); m.lathe("iron", (17.3 * cos(a), 17.3 * sin(a), 0), [(.13, 0), (.13, .08), (.09, .14), (.075, .62), (.11, .68), (.1, .8), (0, .88)], 10) if abs(17.3 * sin(a)) > 6 or cos(a) < 0 else None

# --- zemin
N = 12; L = 48.
for i in range(N):
    for j in range(N):
        x, y = -L + 2 * L * i / N, -L + 2 * L * j / N; d = 2 * L / N; m.face("cobble", [(x, y, -.02), (x + d, y, -.02), (x + d, y + d, -.02), (x, y + d, -.02)])
m.lathe("trim", (0, 0, 0), [(18.6, -.02), (18.6, .10), (18.35, .10), (18.33, -.02)][::-1], 96, 25, 310)

ob = m.object("Galata"); moving = loose.object("GalataShutters")
if __name__ == "__main__":
    if sys.argv[1] != "-": export(ob, sys.argv[1]); export(moving, sys.argv[1].replace(".glb", "Shutters.glb"))
    if len(sys.argv) > 2:
        for i in range(6):
            a = radians(30 + 60 * i); lamp((11.55 * cos(a), 11.55 * sin(a), 4.05), (1, .6, .24), 170)
        for s in (-1, 1): lamp((23.5 - 10.2, -s * 2.1, 2.8), (1, .55, .2), 45)
        for a in (-50, 50, 180): lamp((23.5 + 11.5 * cos(radians(180 + a)), 11.5 * sin(radians(180 + a)), 1), (1, .55, .22), 260, .3)
        d = bpy.data.lights.new("M", "SUN"); d.energy = .55; d.color = (.45, .58, 1); d.angle = .02; o = bpy.data.objects.new("M", d); o.rotation_euler = (radians(50), 0, radians(-60)); bpy.context.collection.objects.link(o)
        only = sys.argv[3] if len(sys.argv) > 3 else "abc"
        if "a" in only: shoot(sys.argv[2] + "/a.png", (-9, -5, 1.7), (20, 2, 9.5), 17, samples=24, size=SIZE, exposure=.75, world=(.035, .05, .10))
        if "b" in only: shoot(sys.argv[2] + "/b.png", (-4.6, 2.2, 1.75), (6, -7, 1.6), 24, samples=24, size=SIZE, exposure=.75, world=(.035, .05, .10))
        if "c" in only: shoot(sys.argv[2] + "/c.png", (5, 3, 1.9), (-14, -9, 3.6), 22, samples=24, size=SIZE, exposure=.75, world=(.035, .05, .10))
