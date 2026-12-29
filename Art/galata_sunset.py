"""Galata Meydanı, altın gün batımı. Her kaldırım ve kule taşı ayrı modeldir.
Kullanım: blender -b -P Art/galata_sunset.py -- <çıktı klasörü> [ground tower ...]
Kule merkezi (23,5, 0), dış yarıçap 8,22 m. Güneş ve Boğaz manzarası SUN yönünde; o yanda bina yok."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stonekit import *

T = np.array([23.5, 0., 0.]); SUN = 152.; GAP = 19.                                          # manzaraya açılan yarım açı (derece)
ROCK = ["rock_08", "rock_3", "rock_2"]
polar = lambda r, a, z=0.: np.stack([r * np.cos(a), r * np.sin(a), np.broadcast_to(z, np.shape(a))], -1)
waves = lambda p, k, s: sum(np.sin(k * f * (p[..., 0] * math.cos(q) + p[..., 1] * math.sin(q)) + s * q) / f for f, q in ((1, .4), (1.7, 2.1), (2.9, 4.4), (4.1, 5.5))) / 2.2
off_axis = lambda p: np.abs((np.degrees(np.arctan2(p[..., 1], p[..., 0])) - SUN + 180) % 360 - 180)     # manzara ekseninden açı


def ground(out):
    """Kuleyi saran halkalar hâlinde granit küp taş, araya giren açık renk taş kuşaklar."""
    rng = np.random.default_rng(1348); g = Big("GalataGround"); slab = Big("GalataSlabs")
    r, C, A, B, H, band = 9.5, [], [], [], [], 0
    keep = lambda p: (np.hypot(p[:, 0], p[:, 1]) < 17.7)
    while r < 42.:
        wide = band % 38 == 37                                                              # her ~4 m'de bir düz taş halka
        d = .34 if wide else rng.uniform(.098, .121); mid = r + d / 2; n = max(1, int(2 * math.pi * mid / (.62 if wide else .124)))
        w = np.ones(n) if wide else rng.uniform(.72, 1.3, n); edge = np.concatenate([[0], np.cumsum(w)]); edge *= 2 * math.pi / edge[-1]; edge += rng.uniform(0, 6)
        a = (edge[1:] + edge[:-1]) / 2; half = np.diff(edge) * mid / 2; p = T + polar(mid, a); ok = keep(p)
        spoke = np.abs(((np.degrees(a) + 7.5) % 15) - 7.5) * math.pi / 180 * mid < .19        # kuleden çıkan ışınsal kuşaklar
        ok &= wide | ~spoke
        if ok.any():
            p, a, half = p[ok], a[ok], half[ok]; N = np.tile(UP, (len(p), 1)); T1 = polar(1., a + math.pi / 2); T2 = -polar(1., a)
            lift = .0045 * waves(p, .55, 3.) - .006
            stain = np.clip(.5 + .8 * waves(p, .35, 9.), 0, 1) * .5
            if wide: stones(slab, ["granite_slab"], p, T1, T2, N, half - .004, d / 2 - .004, lift + .001, rng, (6, 4), .06, .04, .0015, .003, .0007, .05, 1.6, None, stain * .6)
            else: stones(g, ROCK, p, T1, T2, N, half - .0055, d / 2 - .0055, lift + rng.normal(0, .0016, len(p)), rng, (4, 4), .2, .3, .005, .0065, .0011, .04, 1.1, None, stain, [.62, .23, .15])
        r += d; band += 1
    for k in range(24):                                                                      # ışınsal kuşak taşları
        a = math.radians(k * 15.); R = np.arange(9.6, 42, .52) + .26; p = T + polar(R, np.full(len(R), a)); ok = keep(p); p = p[ok]
        if not len(p): continue
        e = np.tile(polar(1., np.array(a)), (len(p), 1)); s = np.tile(polar(1., np.array(a + math.pi / 2)), (len(p), 1))
        stones(slab, ["granite_slab"], p, e, s, np.tile(UP, (len(p), 1)), .2555, .172, .0045 * waves(p, .55, 3.) - .005, rng, (6, 4), .06, .04, .0015, .003, .0007, .05, 1.6)
    # derz dolgusu: taşların altından görünen kumlu toprak
    n = 300; x = np.linspace(-18.6, 18.6, n); X, Y = np.meshgrid(x, x, indexing="ij"); P = np.stack([X, Y, -.0165 + .004 * waves(np.stack([X, Y], -1), 9., 5.) + rng.uniform(-.0015, .0015, X.shape)], -1)
    P[..., 2] -= 3. * (np.hypot(X, Y) > 18.55)                                              # basamakların üstünü örtmesin
    sheet(g, "joint_sand", P, 1.5, np.tile([.45, .55, .62], (n * n, 1)), np.stack([X, Y], -1) / 1.5)
    # bordür ve binalara kadar iri granit kaldırım
    walk = Big("GalataWalk"); n = int(2 * math.pi * 17.86 / .92); a = np.arange(n) * 2 * math.pi / n; p = polar(17.86, a)
    ok = (np.hypot(p[:, 0] - 23.5, p[:, 1]) > 9.6) & (off_axis(p) > GAP + 1)
    N = np.tile(UP, (n, 1)); stones(walk, ["granite_slab"], (p + UP * .055)[ok], polar(1., a + math.pi / 2)[ok], polar(1., a)[ok] * -1, N[ok], .452, .15, .055, rng, (8, 4), .05, .03, .002, .008, .0012, .2, 1.6)
    r = 18.02
    while r < 27.:
        d = rng.choice([.42, .5, .58]); mid = r + d / 2; n = int(2 * math.pi * mid / .78); w = rng.uniform(.75, 1.25, n); e = np.concatenate([[0], np.cumsum(w)]) * 2 * math.pi / w.sum() + rng.uniform(0, 6)
        a = (e[1:] + e[:-1]) / 2; half = np.diff(e) * mid / 2; p = polar(mid, a); ok = (np.hypot(p[:, 0] - 23.5, p[:, 1]) > 9.4) & (off_axis(p) > GAP)
        if ok.any(): stones(walk, ["granite_slab"], (p + UP * .1)[ok], polar(1., a + math.pi / 2)[ok], -polar(1., a)[ok], np.tile(UP, (ok.sum(), 1)), half[ok] - .004, d / 2 - .004, rng.normal(0, .0014, ok.sum()), rng, (6, 4), .06, .04, .0012, .003, .0008, .05, 1.6, None, rng.uniform(0, .35, ok.sum()))
        r += d
    n = 96; a = np.radians(np.linspace(SUN + GAP, SUN + 360 - GAP, n)); sheet(walk, "joint_sand", np.stack([polar(17.7, a, .088), polar(27., a, .088)], 1), 1.5, np.tile([.4, .6, .5], (2 * n, 1)))
    for m in (g, slab, walk): m.export(out)


def tower(out):
    """Moloz taş örgü: sıra sıra, her taşı farklı. Pencereler ve kapı gerçek boşluk; kemer taşları ayrı."""
    rng = np.random.default_rng(63); g = Big("GalataTower"); trim = Big("GalataTowerTrim")
    R = 8.22; holes = [(k * 2 * math.pi / 14, z, .36, 1.75) for z in (11.5, 20., 28.5) for k in range(0, 14, 2)]     # (açı, taban, yarı en, boy)
    door = (math.pi, 0., 1.72, 5.05)

    def wall(R, z0, z1, holes, low, high, wide, rough, proud):
        z = z0
        while z < z1 - .05:
            h = min(rng.uniform(low, high), z1 - z); h = z1 - z if z1 - z - h < low * .7 else h
            n = int(2 * math.pi * R / wide); w = rng.gamma(5., .2, n) + .35; e = np.concatenate([[0], np.cumsum(w)]); e = e / e[-1] * 2 * math.pi + rng.uniform(0, 6)
            a = (e[1:] + e[:-1]) / 2; half = np.diff(e) * R / 2; mid = np.full(n, z + h / 2); up = np.full(n, h / 2)
            split = (rng.random(n) < .22) & (h > .2)                                          # bazı taşlar iki küçük taşa bölünür
            a = np.concatenate([a, a[split]]); half = np.concatenate([half, half[split]]); s = rng.uniform(.35, .65, split.sum())
            mid2, up2 = z + h * (s + 1) / 2, h * (1 - s) / 2; mid[split], up[split] = z + h * s / 2, h * s / 2; mid, up = np.concatenate([mid, mid2]), np.concatenate([up, up2])
            ok = np.ones(len(a), bool)
            for ha, hz, hw, hh in holes:
                gap = np.abs((a - ha + math.pi) % (2 * math.pi) - math.pi) * R; side = np.where(mid > hz + hh - hw, np.sqrt(np.maximum(0, (hw + .2) ** 2 - np.maximum(0, mid - up * .6 - hz - hh + hw) ** 2)), hw + .2); ok &= ~((gap < side + half * .5) & (side > 0) & (mid + up > hz - .12) & (mid - up < hz + hh + .2))
            a, half, mid, up = a[ok], half[ok], mid[ok], up[ok]; k = len(a); N = polar(1., a); C = T + N * R + UP * mid[:, None]
            streak = np.clip(.35 + .5 * np.sin(a * 23) * np.sin(a * 7 + 2) + .25 * (mid < z0 + 3), 0, 1) * rng.uniform(.4, 1, k)
            stones(g, ROCK, C, polar(1., a + math.pi / 2), np.tile(UP, (k, 1)), N, half - .009, up - .008, rng.normal(.012, proud, k), rng, (6, 5), .13, .26, .012, .014, rough, .07, 1.5, None, streak, [.42, .33, .25])
            z += h
        a = np.linspace(0, 2 * math.pi, 241); zz = np.linspace(z0, z1, max(2, int((z1 - z0) / .25))); A, Z = np.meshgrid(a, zz, indexing="ij"); rr = R - .012 + .006 * np.sin(A * 61) * np.sin(Z * 9) + rng.uniform(-.004, .004, A.shape); rr[-1] = rr[0]
        P = T + np.stack([rr * np.cos(A), rr * np.sin(A), Z], -1); mask = np.zeros(A.shape, bool)
        I = np.arange(A.size).reshape(A.shape); F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); ca, cz = (A[1:, 1:] + A[:-1, :-1]).ravel() / 2, (Z[1:, 1:] + Z[:-1, :-1]).ravel() / 2; ok = np.ones(len(F), bool)
        for ha, hz, hw, hh in holes: side = np.where(cz > hz + hh - hw, np.sqrt(np.maximum(0, (hw + .1) ** 2 - np.maximum(0, cz - hz - hh + hw) ** 2)), hw + .05); ok &= ~((np.abs((ca - ha + math.pi) % (2 * math.pi) - math.pi) * R < side) & (cz > hz) & (cz < hz + hh))
        g.add("mortar", P.reshape(-1, 3), F[ok], np.stack([A.ravel() * R, Z.ravel()], -1) / 1.5, np.stack([.5 + 0 * A.ravel(), .35 + 0 * A.ravel(), .72 + 0 * A.ravel()], -1))

    def arch(R, a, z, hw, hh, deep=.55, stones_n=11, ring=.24, proud=.05, glass="glass", jamb=True):
        """Kemer taşları, söveler, derin yan yüzler ve cam."""
        N, S = polar(1., np.array(a)), polar(1., np.array(a + math.pi / 2)); at = lambda s, u, d: T + N * d + S * s + UP * u; spring = z + hh - hw
        t = (np.arange(stones_n) + .5) * math.pi / stones_n; rad = hw + ring / 2; C = np.stack([at(rad * math.cos(q), spring + rad * math.sin(q), R + proud * .5) for q in t])
        along = np.stack([S * -math.sin(q) + UP * math.cos(q) for q in t]); outw = np.stack([S * math.cos(q) + UP * math.sin(q) for q in t]); n = len(t)
        stones(trim, ["trim_stone"], C, outw, along, np.tile(N, (n, 1)), ring / 2 - .003, rad * math.pi / stones_n / 2 - .004, proud * .5 + .01, rng, (5, 5), .1, .06, .003, .006, .0015, .3, 1.)
        if jamb:
            m = max(2, int((spring - z) / .32)); q = z + (np.arange(m) + .5) * (spring - z) / m
            for s in (-1, 1): stones(trim, ["trim_stone"], np.stack([at(s * rad, k, R + proud * .5) for k in q]), np.tile(S, (m, 1)), np.tile(UP, (m, 1)), np.tile(N, (m, 1)), ring / 2 + rng.uniform(-.01, .02, m), (spring - z) / m / 2 - .003, proud * .5 + .01, rng, (5, 5), .1, .05, .003, .006, .0015, .3, 1.)
        line = [(-hw, z), (-hw, spring)] + [(-hw * math.cos(math.pi * k / 12), spring + hw * math.sin(math.pi * k / 12)) for k in range(1, 12)] + [(hw, spring), (hw, z)]
        trim.quads("trim_stone", [[at(*p, R + .02), at(*p, R - deep), at(*q, R - deep), at(*q, R + .02)] for p, q in zip(line, line[1:])], 1., (.5, .3, .6)); trim.quads("trim_stone", [[at(-hw, z, R + .06), at(hw, z, R + .06), at(hw, z, R - deep), at(-hw, z, R - deep)]], 1., (.5, .5, .8))
        if glass:
            c = at(0, spring, R - deep + .03); V = np.stack([c] + [at(*p, R - deep + .03) for p in line]); trim.add(glass, V, [(0, i + 1, i) for i in range(1, len(line))], np.concatenate([[(.5, .5)], [((p[0] / hw + 1) / 2, (p[1] - z) / hh) for p in line]]), smooth=False)
            bar = [(at(0, z, R - deep + .05), at(0, z + hh, R - deep + .05))] + [(at(-hw, q, R - deep + .05), at(hw, q, R - deep + .05)) for q in np.arange(z + .45, spring + .1, .5)]
            for p, q in bar: tube(trim, "iron", [p, q], .014, 6)

    wall(R, 1.52, 36.5, holes + [door], .15, .36, .43, .0055, .011); wall(8.15, 37.5, 42.75, [(k * 2 * math.pi / 14, 38.3, .68, 3.6) for k in range(14)], .16, .3, .42, .005, .008); wall(7.2, 43.8, 48.95, [(k * 2 * math.pi / 14, 44.6, .6, 3.3) for k in range(14)], .16, .28, .4, .005, .007)
    # kaide: kesme taş, iki sıra, eğimli başlık
    for z, h, r in ((-.05, .58, 8.95), (.53, .52, 8.82)):
        n = 58; a = (np.arange(n) + (.5 if z > 0 else 0)) * 2 * math.pi / n; ok = np.abs((a - math.pi + math.pi) % (2 * math.pi) - math.pi) * r > 2.1; a = a[ok]; N = polar(1., a)
        stones(trim, ["trim_stone"], T + N * r + UP * (z + h / 2), polar(1., a + math.pi / 2), np.tile(UP, (len(a), 1)), N, r * math.pi / n - .005, h / 2 - .005, rng.normal(0, .004, len(a)), rng, (8, 5), .07, .04, .004, .01, .003, .25, 1.4, None, rng.uniform(.2, .7, len(a)))
    dodge = math.degrees(2.05 / 8.8)
    lathe(trim, "trim_stone", T, [(8.92, 1.04), (8.95, 1.09), (8.9, 1.17), (8.62, 1.36), (8.36, 1.5), (8.2, 1.56)], 160, 1.4, 180 + dodge, 360 - 2 * dodge, (.5, .45, .9))
    # kat silmeleri
    lathe(trim, "trim_stone", T, [(8.16, 36.35), (8.34, 36.42), (8.36, 36.55), (8.5, 36.66), (8.62, 36.86), (8.68, 36.9), (8.68, 37.06), (8.5, 37.14), (8.34, 37.34), (8.15, 37.5)], 144, 1.4, C=(.5, .3, .9))
    lathe(trim, "trim_stone", T, [(8.1, 42.65), (8.28, 42.72), (8.3, 42.86), (8.62, 43.02), (8.66, 43.12), (9.2, 43.34), (9.42, 43.42), (9.46, 43.48), (9.46, 43.72), (9.3, 43.78), (7.15, 43.82)], 144, 1.4, C=(.5, .3, .9))
    n = 84; a = np.arange(n) * 2 * math.pi / n                                               # balkonu taşıyan konsollar
    for k in a: boxes(trim, "trim_stone", [(8.78, 0, 43.1), (8.62, 0, 42.94)], [(.7, .2, .2), (.42, .2, .16)], frame(math.degrees(k), T), 1., (.5, .3, .7), .02)
    lathe(trim, "trim_stone", T, [(7.12, 48.85), (7.3, 48.92), (7.34, 49.05), (7.62, 49.25), (7.8, 49.32), (7.84, 49.55), (7.7, 49.66)], 144, 1.4, C=(.5, .3, .9))
    # kurşun külah: dilim dilim levhalar, dikişler ve bindirmeler
    cone = [(7.84, 49.6), (7.55, 50.05), (6.95, 51.0), (5.6, 53.25), (4.2, 55.6), (2.8, 57.95), (1.5, 60.2), (.24, 61.75)]
    lathe(trim, "lead", T, cone, 96, 1.4, C=(.5, .2, 1))
    for k in range(32): a = 2 * math.pi * k / 32; tube(trim, "lead", [T + polar(r + .02, np.array(a), z + .02) for r, z in cone], .045, 6, C=(.7, .1, 1))
    for (r0, z0), (r1, z1) in zip(cone, cone[1:]):
        for s in np.linspace(0, 1, max(2, int(math.hypot(r1 - r0, z1 - z0) / 1.1)), endpoint=False): r, z = r0 + (r1 - r0) * s, z0 + (z1 - z0) * s; tube(trim, "lead", [T + polar(r + .012, np.array(q), z + .012) for q in np.linspace(0, 2 * math.pi, 64, endpoint=False)], .018, 5, 1., True, (.6, .3, 1))
    lathe(trim, "gold", T, [(.24, 61.7), (.34, 61.95), (.3, 62.1), (.1, 62.25), (.2, 62.5), (.24, 62.65), (.2, 62.8), (.07, 62.95), (.12, 63.1), (.05, 63.25), (.035, 64.2), (.001, 64.35)], 24)
    for k in range(120): a = 2 * math.pi * k / 120; tube(trim, "iron", [T + polar(9.32, np.array(a), 43.74), T + polar(9.32, np.array(a), 44.85)], .011 if k % 5 else .024, 6)
    for z, r in ((43.95, .016), (44.4, .012), (44.86, .03)): tube(trim, "iron", [T + polar(9.32, np.array(q), z) for q in np.linspace(0, 2 * math.pi, 120, endpoint=False)], r, 6, 1., True)
    for k, z, hw, hh in holes: arch(R, k, z, hw, hh, .6, 9, .2, .045, "glass")
    for k in range(14): a = 2 * math.pi * k / 14; arch(8.15, a, 38.3, .68, 3.6, .5, 13, .27, .06, "glass_lit" if k % 3 else "glass"); arch(7.2, a, 44.6, .6, 3.3, .45, 13, .24, .06, "glass_lit" if k % 2 else "glass")
    # kapı: iç içe iki kemer, ahşap kanatlar, üstte kitabe
    arch(8.95, math.pi, 0., 1.72, 5.05, .25, 17, .42, .12, None); arch(8.7, math.pi, 0., 1.16, 4.2, .5, 15, .5, .05, None)
    put = frame(180, T); X = 8.28
    for s in (-1, 1):
        w = 1.1 / 6; y = s * (.03 + w * (np.arange(6) + .5)); top = 3.04 + np.sqrt(np.maximum(0, 1.14 ** 2 - y ** 2))
        boxes(trim, "door_wood", np.stack([np.full(6, X), y, top / 2 + .02], -1), np.stack([np.full(6, .07), np.full(6, w - .008), top], -1), put, 1.6, (.5, .2, 1), .006)
        for z in (.35, 1.35, 2.35, 3.2): boxes(trim, "iron", [(X + .045, s * .58, z)], [(.018, 1.04, .1)], put, 1., None, .004); boxes(trim, "iron", [(X + .06, s * (.12 + .2 * i), z) for i in range(5)], [(.03, .03, .03)], put, 1., None, .008)
        tube(trim, "brass", put([(X + .075, s * .2 + .085 * math.cos(q), 1.52 + .085 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 20, endpoint=False)]), .012, 8, 1., True)
        boxes(trim, "iron", [(9.2, s * 2.55, 3.25), (9.4, s * 2.55, 3.3)], [(.06, .12, .3), (.45, .03, .03)], put, 1., None, .005)
    trim.quads("mortar", put([[(X - .06, -2.1, 0), (X - .06, 2.1, 0), (X - .06, 2.1, 5.5), (X - .06, -2.1, 5.5)]]), 1.5, (.4, .7, .45))
    boxes(trim, "marble", [(9.1, 0, 5.75)], [(.14, 2.1, .85)], put, 1.5, (.6, .3, 1), .02); boxes(trim, "trim_stone", [(9.13, 0, 5.28), (9.13, 0, 6.23)], [(.24, 2.35, .1), (.26, 2.4, .1)], put, 1., (.5, .3, .9), .015)
    for k in range(3): boxes(trim, "marble", [(9.05 + .34 * (2 - k), 0, .07 + .15 * k)], [(1.0, 4.6 - .5 * k, .155)], put, 1.5, (.55, .35, 1), .018)
    for m in (g, trim): m.export(out)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True)
    for part in args[1:] or ["ground", "tower"]: globals()[part](args[0])
