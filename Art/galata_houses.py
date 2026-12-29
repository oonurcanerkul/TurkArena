"""Meydanı çeviren on bir apartman: söve, silme, konsol, panjur, demir balkon, cumba, dükkân, tente.
Kullanım: blender -b -P Art/galata_houses.py -- <çıktı klasörü> 0 1 2 ...   Yerel eksen: X meydana, Y cephe boyunca, Z yukarı."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stonekit import *

SUN, GAP, OUT = 152., 19., 20.6
SHOPS = ["KEHRİBAR KAHVE", "YEDİ TEPE SAHAF", "LODOS MÜZİK", "GÜLLÜ ŞEKERCİ", "KANDİL ANTİKA", "MİRALAY TERZİ", "SARI VAPUR LOKANTASI", "NAR ÇİÇEKÇİ", "PUSULA SAAT", "DEMLİK ÇAY EVİ", "KÂĞIT GEMİ KIRTASİYE", "ZEYTİN DALI LOKUM", "AY IŞIĞI KUMAŞ", "KIRLANGIÇ KİTABEVİ", "TURKUAZ ÇİNİ"]
AWN = [("awning_red", "awning_cream"), None, ("awning_green", "awning_cream"), ("awning_ochre", "awning_cream"), None, ("awning_blue", "awning_cream"), ("awning_red", "awning_cream"), ("awning_green", "awning_cream"), None, ("awning_ochre", "awning_cream"), None, ("awning_blue", "awning_cream"), ("awning_red", "awning_cream"), None, ("awning_green", "awning_cream")]
#        en, kat, duvar, biçim (0 Levanten, 1 cumbalı, 2 taş han), panjur, doğrama
KIND = [(8.6, 4, "wall_ochre", 0, "shutter_green", "wood_white"), (7.2, 3, "wall_rose", 1, "shutter_brown", "wood_brown"), (6.4, 4, "wall_stone", 2, None, "wood_green"), (7.4, 3, "wall_cream", 0, "shutter_blue", "wood_white"),
        (7.6, 3, "wall_blue", 1, "shutter_green", "wood_white"), (6.2, 4, "wall_ochre", 0, "shutter_brown", "wood_brown"), (8.4, 4, "wall_stone", 2, None, "wood_brown"), (7.0, 3, "wall_rose", 0, "shutter_green", "wood_white"),
        (6.6, 4, "wall_grey", 1, "shutter_blue", "wood_brown"), (7.8, 4, "wall_cream", 0, "shutter_green", "wood_green"), (6.6, 3, "wall_stone", 2, None, "wood_white"),
        (8.4, 4, "wall_rose", 0, "shutter_green", "wood_white"), (8.2, 4, "wall_blue", 0, "shutter_brown", "wood_white"), (8.0, 3, "wall_ochre", 1, "shutter_green", "wood_brown"), (8.4, 4, "wall_grey", 0, "shutter_blue", "wood_green")]   # son dördü arka sokak


def turns():
    span = lambda w: 2 * math.degrees(math.atan(w / 2 / OUT)); made = []
    for group, start in ((KIND[:4], 50.), (KIND[4:11], SUN + GAP)):
        for k in group: made.append(start + span(k[0]) / 2); start += span(k[0])
    return made + [0.] * 4


def cuts(a, b, marks, step):
    marks = sorted({round(m, 4) for m in [a, b, *marks] if a <= m <= b}); line = [marks[0]]
    for p, q in zip(marks, marks[1:]): n = max(1, math.ceil((q - p) / step)); line += [p + (q - p) * (k + 1) / n for k in range(n)]
    return np.array(line)


def wall(g, mat, L, y0, y1, z0, z1, holes=(), x=0., size=2., seed=0., splash=True, step=.38):
    ys, zs = cuts(y0, y1, [v for h in holes for v in h[:2]], step), cuts(z0, z1, [v for h in holes for v in h[2:]], step); Y, Z = np.meshgrid(ys, zs, indexing="ij")
    X = x + .005 * np.sin(Y * 2.1 + seed) + .004 * np.sin(Z * 1.7 + seed * 2) + .002 * np.sin(Y * 5.3 + Z * 4.1 + seed)
    dirt = .16 + .22 * np.sin(Y * 1.3 + seed) * np.sin(Z * .9 + seed * 3) + .3 * np.exp(-(z1 - Z) / .5) + (.7 * np.exp(-(Z - z0) / .45) if splash else 0)
    for h in holes: dirt += np.where(Z < h[2] + .01, .55 * np.exp(-(h[2] - Z) / .8), 0) * np.exp(-(np.minimum(np.abs(Y - h[0]), np.abs(Y - h[1])) / .12) ** 2)
    C = np.stack([.5 + .25 * np.sin(Y * .7 + Z * .5 + seed), np.clip(dirt, 0, 1), 1 - .5 * np.exp(-(z1 - Z) / .22)], -1)
    I = np.arange(Y.size).reshape(Y.shape); F = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1).reshape(-1, 4); cy, cz = ((Y[1:, 1:] + Y[:-1, :-1]) / 2).ravel(), ((Z[1:, 1:] + Z[:-1, :-1]) / 2).ravel(); ok = np.ones(len(F), bool)
    for h in holes: ok &= ~((cy > h[0]) & (cy < h[1]) & (cz > h[2]) & (cz < h[3]))
    g.add(mat, L(np.stack([X, Y, Z], -1).reshape(-1, 3)), F[ok], np.stack([Y, Z], -1).reshape(-1, 2) / size + seed, C.reshape(-1, 3))


def casing(g, mat, L, pts, prof, C=(.5, .25, .95)):
    """Cephe düzleminde yürüyen söve: prof [(dışa taşma, öne çıkma)...]."""
    P = np.asarray(pts, float); d = np.diff(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; s = np.stack([-d[:, 1], d[:, 0]], 1); a, b = np.concatenate([s[:1], s]), np.concatenate([s, s[-1:]]); m = (a + b) / (1 + (a * b).sum(1))[:, None]
    pt = lambda i, e: (prof[e][1], P[i][0] + m[i][0] * prof[e][0], P[i][1] + m[i][1] * prof[e][0])
    g.quads(mat, [L([pt(i, e), pt(i + 1, e), pt(i + 1, e + 1), pt(i, e + 1)]) for i in range(len(P) - 1) for e in range(len(prof) - 1)], 1., C)


def slab(g, mat, L, poly, y0, y1, C=(.5, .25, .9)):
    """x-z düzlemindeki çokgeni y boyunca uzatır (konsol, kaş)."""
    p = np.asarray(poly, float); n = len(p); a, b = np.insert(p, 1, y0, 1), np.insert(p, 1, y1, 1)
    area = (p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum()
    if area < 0: a, b = a[::-1], b[::-1]
    g.quads(mat, L(np.stack([a, np.roll(a, -1, 0), np.roll(b, -1, 0), b], 1)[:, ::-1]), 1., C)
    c = a.mean(0); F = np.array([(0, i + 1, (i + 1) % n + 1) for i in range(n)])
    g.add(mat, L(np.vstack([c, a])), F, np.vstack([c, a])[:, [0, 2]], C, False); c = b.mean(0); g.add(mat, L(np.vstack([c, b])), F[:, ::-1], np.vstack([c, b])[:, [0, 2]], C, False)


def bracket(g, mat, L, y, z, wide, out, high):
    s = np.linspace(0, 1, 10); g_ = [(0, 0), (out, 0), (out, -high * .12)] + [(out * (1 - t) ** 1.3 * (1 + .16 * math.sin(t * 9)) + .035, -high * (.14 + .8 * t)) for t in s] + [(0, -high)]
    slab(g, mat, L, [(x, z + q) for x, q in g_], y - wide / 2, y + wide / 2)


def pane(g, L, y0, y1, z0, z1, x, box, rng, seed, lit):
    """Hafif eğik cam. UV pencerenin tamamına göre: arkadaki oda malzemede çizilir."""
    t = rng.normal(0, .006, 2); q = [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]; cy, cz = (y0 + y1) / 2, (z0 + z1) / 2
    g.quads("window", [L([(x + t[0] * (y - cy) + t[1] * (z - cz), y, z) for y, z in q])], 1., (seed, lit, min(1., (box[1] - box[0]) / 4)), [[((box[1] - y) / (box[1] - box[0]), (box[3] - z) / (box[3] - box[2])) for y, z in q]])


def sash(g, mat, L, y, z, w, h, d, rng, lit=.0, cols=2, top=.72, rows=2, solid=0.):
    """Pencere: çerçeve, kanatlar, kayıtlar, camlar. solid: altta dolu tabla yüksekliği."""
    y0, y1, z0, z1 = y - w / 2, y + w / 2, z, z + h; x = -d + .05; seed = rng.random(); c, s = [], []
    def bar(a, b, p, q, t=.05): c.append((x + t / 2 - .02, (a + b) / 2, (p + q) / 2)); s.append((t, b - a, q - p))
    bar(y0, y0 + .06, z0, z1, .08); bar(y1 - .06, y1, z0, z1, .08); bar(y0, y1, z1 - .06, z1, .08); bar(y0, y1, z0, z0 + .07, .08); split = z0 + h * top; bar(y0, y1, split - .035, split + .035, .085)
    edges = np.linspace(y0 + .05, y1 - .05, cols + 1)
    for k in edges[1:-1]: bar(k - .035, k + .035, z0, z1, .07)
    for a, b in zip(edges, edges[1:]):
        for p, q, n in ((z0 + .06 + solid, split - .03, rows), (split + .03, z1 - .05, 1)):
            bar(a + .0, a + .04, p, q); bar(b - .04, b, p, q); lines = np.linspace(p, q, n + 1)
            for k in lines[1:-1]: bar(a, b, k - .014, k + .014, .035)
            for r, t in zip(lines, lines[1:]): pane(g, L, a + .035, b - .035, r, t, x, (y0, y1, z0, z1), rng, seed, lit)
        if solid: bar(a, b, z0 + .06, z0 + .06 + solid, .045); bar(a + .1, b - .1, z0 + .14, z0 + solid - .02, .065)
    boxes(g, mat, c, s, L, 1., (.5, .2, 1), .008)


def opening(g, mat, L, y, z, w, h, d, sill=True):
    y0, y1, z1 = y - w / 2, y + w / 2, z + h
    g.quads(mat, L([[(.012, y0, z), (-d, y0, z), (-d, y0, z1), (.012, y0, z1)], [(-d, y1, z), (.012, y1, z), (.012, y1, z1), (-d, y1, z1)], [(.012, y0, z1), (-d, y0, z1), (-d, y1, z1), (.012, y1, z1)], [(-d, y0, z), (.012, y0, z), (.012, y1, z), (-d, y1, z)]]), 1., (.5, .3, .7))


def shutter(s, mat, L, y, z, w, h, side, rng, ajar):
    """Panjur kanadı: menteşesi pencere kenarında, duvara açılmış."""
    a = math.radians(ajar) * side; hinge = np.array([.05, y, z]); ca, sa = math.cos(a), math.sin(a)
    put = lambda p: L(hinge + np.stack([np.abs(np.asarray(p)[..., 1]) * abs(sa) + np.asarray(p)[..., 0] * ca, np.asarray(p)[..., 1] * ca * 1. - np.asarray(p)[..., 0] * sa, np.asarray(p)[..., 2]], -1))
    c, q = [(.02, side * .03, h / 2), (.02, side * (w - .03), h / 2)], [(.035, .06, h), (.035, .06, h)]
    for k in (.05, h * .5, h - .05): c.append((.02, side * w / 2, k)); q.append((.032, w - .1, .09))
    boxes(s, mat, c, q, put, 1.2, (rng.random(), .3, 1), .005); n = int((h - .2) / .052); zz = .1 + (np.arange(n) + .5) * (h - .2) / n; zz = zz[np.abs(zz - h / 2) > .06]
    y0, y1 = sorted((side * .055, side * (w - .055))); lean = .018
    f = np.array([[(.036, y0, k - lean), (.036, y1, k - lean), (.006, y1, k + lean), (.006, y0, k + lean)] for k in zz]); s.quads(mat, put(f), 1.2, (rng.random(), .25, .95)); s.quads(mat, put(f[:, ::-1] - [.004, 0, .004]), 1.2, (.5, .4, .5))


def rail(g, L, y0, y1, x, z, h=.98, back=True):
    """Dövme demir korkuluk: üç kenar, halkalı."""
    sides = [((x, y0), (x, y1))] + ([((.03, y0), (x, y0)), ((x, y1), (.03, y1))] if back else [])
    for (xa, ya), (xb, yb) in sides:
        n = max(2, round(math.hypot(xb - xa, yb - ya) / .115)); t = np.linspace(0, 1, n + 1); px, py = xa + (xb - xa) * t, ya + (yb - ya) * t
        boxes(g, "iron", np.stack([px, py, np.full(n + 1, z + h / 2)], -1), [(.014, .014, h)], L, 1., None, .002)
        for q, r in ((.06, .011), (h * .72, .009), (h, .02)): tube(g, "iron", L([(xa, ya, z + q), (xb, yb, z + q)]), r, 6)
        for k in range(n):
            cx, cy = (px[k] + px[k + 1]) / 2, (py[k] + py[k + 1]) / 2; r = .044; q = np.linspace(0, 2 * math.pi, 14, endpoint=False); ux, uy = (xb - xa) / max(1e-6, math.hypot(xb - xa, yb - ya)), (yb - ya) / max(1e-6, math.hypot(xb - xa, yb - ya))
            tube(g, "iron", L(np.stack([cx + ux * r * np.cos(q), cy + uy * r * np.cos(q), z + h * .86 + r * np.sin(q)], -1)), .006, 5, 1., True)
            if k % 2: tube(g, "iron", L(np.stack([cx + ux * .04 * np.sin(q * 2) * (q / 6.3), cy + uy * .04 * np.sin(q * 2) * (q / 6.3), z + .12 + q / 6.3 * h * .5], -1)), .006, 5)


def balcony(g, L, y, z, w, out, rng):
    p = L([(0, y - w / 2, z - .16), (out, y - w / 2, z - .16), (out, y + w / 2, z - .16), (0, y + w / 2, z - .16)]); prof = [(-.12, 0), (-.03, .01), (0, .05), (.03, .06), (.03, .1), (.07, .12), (.07, .16), (-out - .1, .162)]
    profile(g, "trim_stone", p, prof, 1., C=(.5, .35, .9)); boxes(g, "trim_stone", [(out / 2 - .05, y, z - .1)], [(out - .1, w - .1, .12)], L, 1., (.5, .5, .6))
    for k in np.linspace(-w / 2 + .18, w / 2 - .18, max(2, round(w / .9))): bracket(g, "trim_stone", L, y + k, z - .16, .15, out * .82, .42)
    rail(g, L, y - w / 2 + .02, y + w / 2 - .02, out + .02, z)
    for k in range(rng.integers(0, 4)): pot(g, L, out - .16, y + rng.uniform(-w / 2 + .2, w / 2 - .2), z, rng.uniform(.1, .15), rng)


def leaves(g, L, at, spread, n, rng, size=.05, mat="leaf"):
    """Küçük yaprak dörtgenleri; at (3,) ya da (n,3)."""
    c = np.asarray(at) + rng.normal(0, 1, (n, 3)) * spread; d = rng.normal(0, 1, (n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; e = np.cross(d, rng.normal(0, 1, (n, 3))); e /= np.linalg.norm(e, axis=1)[:, None]; k = size * rng.uniform(.6, 1.4, (n, 1)); f = np.cross(d, e)
    Q = np.stack([c - d * k, c + e * k * .5 + f * k * .12, c + d * k, c - e * k * .5 + f * k * .12], 1); g.quads(mat, L(Q), 1., np.stack([rng.random(n), np.zeros(n), np.clip(.55 + rng.normal(0, .25, n), .2, 1)], 1), np.tile([[(0, .5), (.5, 0), (1, .5), (.5, 1)]], (n, 1, 1)) * .3 + rng.random((n, 1, 2)))


def pot(g, L, x, y, z, r, rng):
    q = L([[x, y, z]])[0]; lathe(g, "terracotta", q, [(r * .68, 0), (r * .95, r * 1.5), (r * 1.08, r * 1.5), (r * 1.08, r * 1.8), (r * .92, r * 1.8), (r * .9, r * 1.6), (.001, r * 1.6)], 18, 1., C=(rng.random(), .3, 1), smooth=False)
    leaves(g, L, (x, y, z + r * 3.1), np.array([r * .75, r * .75, r * .75]), 130, rng, .055); flower = rng.choice(["flower_red", "flower_pink", "leaf"]); leaves(g, L, (x, y, z + r * 3.7), np.array([r * .8, r * .8, r * .6]), 40, rng, .028, flower)


_FONT = {}
def letters(g, mat, L, text, y, z, high, x, wide=9., font="georgiab.ttf", deep=.018):
    path = "C:/Windows/Fonts/" + font; _FONT[font] = _FONT.get(font) or bpy.data.fonts.load(path)
    cu = bpy.data.curves.new("yazi", "FONT"); cu.body, cu.font, cu.size, cu.extrude, cu.resolution_u, cu.align_x, cu.space_character = text, _FONT[font], 1., .05, 4, "CENTER", 1.08; ob = bpy.data.objects.new("yazi", cu); bpy.context.collection.objects.link(ob); bpy.context.view_layer.update()
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles(); V = np.array([v.co for v in me.vertices]); F = np.array([t.vertices for t in me.loop_triangles]); bpy.data.objects.remove(ob)
    s = min(high / .72, wide / np.ptp(V[:, 0])); W = np.stack([x + (V[:, 2] / .05) * deep, y - V[:, 0] * s, z + V[:, 1] * s], -1); g.add(mat, L(W), F[:, ::-1], W[:, 1:], (.5, .1, 1), False)


def awning(g, L, y0, y1, z, out, drop, pair, rng):
    n = max(3, round((y1 - y0) / .2)); e = np.linspace(y0, y1, n + 1); s = np.linspace(0, 1, 9); f = np.linspace(0, 1, 4)
    for k in range(n):
        Y, S = np.meshgrid(e[k] + (e[k + 1] - e[k]) * f, s, indexing="ij"); sag = .05 * np.sin(math.pi * S) + .012 * np.sin((Y - y0) / (y1 - y0) * math.pi * 7) * S
        sheet(g, pair[k % 2], L(np.stack([.06 + out * S, Y, z - drop * S - sag], -1)).transpose(1, 0, 2), 1., np.stack([.5 + 0 * S.T, .1 + .3 * S.T, .9 + 0 * S.T], -1))
        q = np.linspace(0, 1, 7); hang = .13 + .07 * np.sin(math.pi * q); top = z - drop - .02; yy = e[k] + (e[k + 1] - e[k]) * q; row = lambda t: np.stack([.06 + out + .02 * np.sin(t * 3 + yy * 9), yy, top - hang * t], -1); sheet(g, pair[k % 2], L(np.stack([row(t) for t in (0, .5, 1)], 0)), 1., np.tile([.5, .25, .9], (21, 1)))
    for y in (y0 + .05, y1 - .05): tube(g, "iron", L([(.03, y, z - drop - .55), (out + .03, y, z - drop - .03)]), .014, 6)
    tube(g, "iron", L([(out + .05, y0, z - drop - .02), (out + .05, y1, z - drop - .02)]), .018, 6)


def lamp_neck(g, L, y, z):
    t = np.linspace(0, math.pi * .95, 12); tube(g, "iron", L(np.stack([.05 + .3 * (1 - np.cos(t)) / 1.0, np.full(12, y), z + .16 * np.sin(t)], -1)), .011, 6)
    q = L([[.64, y, z - .13]])[0]; lathe(g, "wood_green", q, [(.1, -.02), (.085, .05), (.035, .1), (.02, .14)], 16); lathe(g, "bulb", q, [(.001, -.045), (.035, -.03), (.045, 0), (.03, .04)], 12)


def shop(g, L, y0, y1, z1, name, tent, wood, rng):
    """Vitrin: ahşap doğrama, camlı kapı, tabela, kuğu boyunlu lambalar, tente."""
    w = y1 - y0; d = .32; opening(g, "trim_stone", L, (y0 + y1) / 2, .1, w, z1 - .1, d); side = rng.choice([-1, 1]); door = 1.0
    ya, yb = (y0, y1 - door) if side > 0 else (y0 + door, y1); yd = (yb + y1) / 2 if side > 0 else (y0 + ya) / 2
    sash(g, wood, L, (ya + yb) / 2, .1, yb - ya, z1 - .1, d, rng, .9, max(2, round((yb - ya) / .95)), .76, 1, .5); sash(g, wood, L, yd, .1, door, z1 - .1, d + .12, rng, .85, 1, .76, 1, .7)
    boxes(g, "brass", [(-d + .03, yd - side * .36, 1.12)], [(.04, .025, .26)], L, 1., None, .006); boxes(g, "trim_stone", [(.0, (y0 + y1) / 2, .1)], [(.55, w, .1)], L, 1., (.4, .6, 1), .015)
    boxes(g, wood, [(.05, (y0 + y1) / 2, z1 + .31)], [(.1, w + .3, .56)], L, 1.2, (.3, .2, 1), .012); m = (y0 + y1) / 2
    casing(g, "brass", L, [(m - w / 2 - .1, z1 + .08), (m - w / 2 - .1, z1 + .54), (m + w / 2 + .1, z1 + .54), (m + w / 2 + .1, z1 + .08), (m - w / 2 - .1, z1 + .08)], [(-.012, .101), (-.012, .112), (.008, .112), (.008, .101)])
    letters(g, "sign_gold", L, name, m, z1 + .19, .235, .102, w - .1)
    for k in np.linspace(-.36, .36, 3): lamp_neck(g, L, m + k * w, z1 + .66)
    if tent: awning(g, L, y0 - .12, y1 + .12, z1 + .0, 1.35, .5, tent, rng)


def tiles(g, L, y0, y1, x0, z0, run, slope, rng, mat="roof_tile"):
    """Alaturka kiremit: tek tek oluklu parçalar. x0,z0 saçak; geriye doğru run kadar çıkar."""
    wide, long = .2, .33; rows, cols = max(1, int(run / long)), max(1, int((y1 - y0) / wide)); a = np.linspace(0, math.pi, 7); R, K = np.meshgrid(np.arange(rows), np.arange(cols), indexing="ij"); R, K = R.ravel(), K.ravel(); n = len(R); c, s = math.cos(slope), math.sin(slope)
    for way, lift, rad in ((-1, .0, .095), (1, .035, .1)):
        along = np.array([0., long * 1.22]); jit = rng.normal(0, .008, (n, 3)); u = (R * long)[:, None] + along + jit[:, :1]; taper = rad * np.array([1.08, .9])
        yy = (y0 + (K + (.5 if way > 0 else 0)) * wide)[:, None, None] + jit[:, 1:2, None] - np.cos(a) * taper[:, None]; up = lift + way * np.sin(a) * taper[:, None] * .75 + (np.array([.024, 0.])[:, None]) + jit[:, 2:3, None]
        X = x0 - u[:, :, None] * c - up * s * 0; Z = z0 + u[:, :, None] * s + up; V = np.stack([np.broadcast_to(X, up.shape), np.broadcast_to(yy, up.shape), Z], -1)
        I = np.arange(14).reshape(2, 7); F = np.stack([I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]], -1).reshape(-1, 4); uv = np.stack(np.broadcast_arrays(u[:, :, None], a * rad), -1) + rng.random((n, 1, 1, 2)); C = np.stack(np.broadcast_arrays(rng.random((n, 1, 1)), rng.uniform(.1, .6, (n, 1, 1)), 1 - .35 * (way < 0) + 0 * up), -1)
        g.add(mat, L(V.reshape(-1, 3)), (F[None] + np.arange(n)[:, None, None] * 14).reshape(-1, 4), uv.reshape(-1, 2), C.reshape(-1, 3))


def chimney(g, L, x, y, z, rng):
    h = rng.uniform(.9, 1.6); boxes(g, "brick", [(x, y, z + h / 2 - .4)], [(.5, .72, h + .8)], L, 1., (.5, .5, 1), .012); boxes(g, "trim_stone", [(x, y, z + h + .04)], [(.62, .84, .09)], L, 1., (.4, .7, 1), .012)
    for k in (-.17, .17): lathe(g, "terracotta", L([[x, y + k, z + h + .08]])[0], [(.1, 0), (.085, .32), (.11, .34), (.11, .4), (.07, .4)], 14, C=(rng.random(), .5, 1))


def house(out, index):
    w, floors, skin, style, leaf, wood = KIND[index]; a = turns()[index]; rng = np.random.default_rng(900 + index); g, s = Big("GalataHouse%02d" % index), Big("GalataShutters%02d" % index); L = frame(a + 180, polar_(OUT + rng.uniform(0, .25), a)); R = frame(a + 180); H1 = 4.2; heights = [3.4 - .13 * k for k in range(floors - 1)]; tops = np.concatenate([[H1], H1 + np.cumsum(heights)]); top = tops[-1]; n = 3 if w > 6.9 else 2; ys = (np.arange(n) - (n - 1) / 2) * (w - .5) / n; TS = "trim_stone"
    # zemin kat: kesme taş kaplama, dükkân, apartman kapısı
    dw = 1.25; ds = 1 if index % 2 else -1; yd = ds * (w / 2 - .55 - dw / 2); shop_y = sorted((-ds * (w / 2 - .5), yd - ds * (dw / 2 + .55))); holes = [(shop_y[0], shop_y[1], .1, 3.05), (yd - dw / 2, yd + dw / 2, .1, 3.0)]
    wall(g, "mortar", L, -w / 2, w / 2, 0, H1, holes, -.012, 1.5, index); lines = cuts(0, H1 - .32, [3.05, .1], .42); lines = lines[(lines != .1)]; C, A, B = [], [], []
    for z0, z1 in zip(lines, lines[1:]):
        free = [(-w / 2, w / 2)]
        for h in holes:
            if z1 > h[2] + .02 and z0 < h[3] - .02: free = [q for p in free for q in ((p[0], min(p[1], h[0])), (max(p[0], h[1]), p[1])) if q[1] - q[0] > .05]
        for p, q in free: k = max(1, round((q - p) / .78)); e = np.linspace(p, q, k + 1); C += [(0, (u + v) / 2, (z0 + z1) / 2) for u, v in zip(e, e[1:])]; A += [(v - u) / 2 for u, v in zip(e, e[1:])]; B += [(z1 - z0) / 2] * k
    C = np.array(C); k = len(C); T1, N = np.tile(R([0, 1, 0]), (k, 1)), np.tile(R([1, 0, 0]), (k, 1))
    stones(g, [TS], L(C), T1, np.tile(UP, (k, 1)), N, np.array(A) - .009, np.array(B) - .009, .035, rng, (6, 5), .1, .02, .001, .014, .0012, .05, 1.4, None, np.clip(.75 - C[:, 2] / 2.2, .12, .75))
    shop(g, L, shop_y[0], shop_y[1], 3.05, SHOPS[index], AWN[index], wood, rng); opening(g, TS, L, yd, .1, dw, 2.9, .4); sash(g, "door_wood", L, yd, .1, dw, 2.9, .4, rng, .35, 2, .78, 1, 1.15); casing(g, TS, L, [(yd - dw / 2, .1), (yd - dw / 2, 3.0), (yd + dw / 2, 3.0), (yd + dw / 2, .1)], [(-.01, .0), (-.01, .06), (.05, .075), (.06, .055), (.14, .055), (.15, .08), (.19, .08), (.2, 0)])
    for k in range(2): boxes(g, "marble", [(.12 + .14 * (1 - k), yd, .13 + .09 * k)], [(.7, dw + .3, .1)], L, 1.4, (.5, .5, 1), .012)
    ring = lambda z, prof, x=0.: profile(g, TS, L([(-1.5, -w / 2 - x, z), (x, -w / 2 - x, z), (x, w / 2 + x, z), (-1.5, w / 2 + x, z)]), prof, 1., C=(.5, .3, .9))
    ring(H1 - .32, [(0, 0), (.05, .02), (.05, .1), (.09, .13), (.16, .19), (.17, .25), (.13, .28), (.02, .32)])
    # katlar
    bay = style == 1; bw = min(3.3, w * .46); bx = .95
    for f in range(floors - 1):
        z0, z1 = tops[f], tops[f + 1]; hw = [1.0, 1.0, .95][f % 3]; tall = f == 0 or style == 2; hh = (2.35 if tall else 1.95) - .1 * f; zb = z0 + (.12 if tall else .75); use = [y for y in ys if not (bay and abs(y) < bw / 2 + .55)] if not (bay and n == 2) else [-(w + bw) / 4 * .98, (w + bw) / 4 * .98]
        ww = min(hw, (w - bw) / 2 - .5) if bay else hw; holes = [(y - ww / 2, y + ww / 2, zb, zb + hh) for y in use]; wall(g, skin, L, -w / 2, w / 2, z0, z1, holes, 0., 2.2, index * 3.7 + f, False)
        balc = [y for y in use if (style == 0 and f < 2 and (n == 2 or abs(y) < .1 or f == 1 and index % 3 == 0)) or (style == 2 and f in (0, 1) and abs(y) < .1 + (f == 0) * 9)]
        if style == 2 and f == 0: balcony(g, L, 0, z0 + .1, w - .5, .85, rng)
        for y in use:
            opening(g, TS, L, y, zb, ww, hh, .24); sash(g, wood, L, y, zb, ww, hh, .24, rng, rng.choice([0, 0, 0, .55, .8]), 2, .74, 2, .5 if tall else 0.); y0, y1, zt = y - ww / 2, y + ww / 2, zb + hh; arch = style == 2
            line = [(y0, zb), (y0, zt)] + [(y1, zt), (y1, zb)]; casing(g, TS, L, line, [(-.005, .0), (-.005, .035), (.04, .05), (.05, .035), (.12, .035), (.13, .06), (.16, .06), (.165, 0)])
            if arch: q = np.linspace(0, math.pi, 13); P = np.array([(.0, y - ww / 2 * math.cos(t), zt - ww / 2 + ww / 2 * math.sin(t)) for t in q]) + [.02, 0, 0]; [g.add(TS, L(np.vstack([[(.02, c, zt)], P[i]])), [(0, k + 1, k) for k in range(1, len(i))], np.zeros((len(i) + 1, 2)), (.5, .3, .9), False) for c, i in ((y0, list(range(0, 7))), (y1, list(range(6, 13))))]
            if style == 0 or f == 0:
                zc = zt + .24
                for k in (-1, 1): bracket(g, TS, L, y + k * (ww / 2 + .1), zc, .1, .15, .26)
                if f == 0 and style == 0: slab(g, TS, L, [(0, zc + .1), (.2, zc + .1), (.2, zc + .13), (0, zc + .13)], y0 - .24, y1 + .24); c = [(.0, y0 - .26, zc + .12), (.0, y, zc + .46), (.0, y1 + .26, zc + .12)]; casing(g, TS, L, [q[1:] for q in c], [(-.09, .0), (-.09, .1), (-.04, .13), (-.02, .2), (.02, .22), (.03, 0)]); g.quads(TS, [L([(.07, y0 - .1, zc + .12), (.07, y1 + .1, zc + .12), (.07, y + .02, zc + .4), (.07, y - .02, zc + .4)])], 1., (.5, .4, .8))
                profile(g, TS, L([(0, y0 - .22, zc), (.0, y1 + .22, zc)]), [(0, -.02), (.06, 0), (.08, .05), (.17, .07), (.19, .12), (.0, .15)], 1., C=(.5, .35, .95))
            if y in balc and style != 2: balcony(g, L, y, z0 + .1, ww + .95, .8, rng)
            elif not tall or style == 1 or (style == 0 and y not in balc):
                boxes(g, TS, [(.07, y, zb - .05)], [(.26, ww + .4, .1)], L, 1., (.5, .45, 1), .014); [bracket(g, TS, L, y + k * (ww / 2 + .02), zb - .1, .1, .1, .2) for k in (-1, 1)]
                if tall: rail(g, L, y0, y1, .09, zb, .85, False)
                elif rng.random() < .45: boxes(g, wood, [(.24, y, zb + .02)], [(.2, ww * .8, .17)], L, 1., (.5, .3, 1), .01); leaves(g, L, np.stack([np.full(170, .24), rng.uniform(y - ww * .36, y + ww * .36, 170), np.full(170, zb + .2)], 1), np.array([.07, .03, .07]), 170, rng, .05); leaves(g, L, np.stack([np.full(60, .27), rng.uniform(y - ww * .36, y + ww * .36, 60), np.full(60, zb + .27)], 1), np.array([.07, .03, .05]), 60, rng, .028, rng.choice(["flower_red", "flower_pink"]))
            if leaf and not (tall and y in balc and n == 3 and w < 7.3): [shutter(s, leaf, L, y + k * (ww / 2 + .02), zb + .02, ww / 2 - .01, hh - .04, k, rng, rng.uniform(3, 9) if rng.random() < .8 else rng.uniform(25, 60)) for k in (-1, 1)]
        if f and not bay: ring(z0 - .1, [(0, 0), (.04, .02), (.05, .08), (.1, .11), (.11, .16), (.02, .2)])
        if bay:                                                                             # cumba: üç yüzü pencereli çıkma
            for turn, at, span, cols in ((0, (bx, 0, 0), bw, 3), (90, (bx / 2, bw / 2, 0), bx, 1), (-90, (bx / 2, -bw / 2, 0), bx, 1)):
                M = frame(a + 180 + turn, L([at])[0]); u = (np.arange(cols) - (cols - 1) / 2) * (span - .16) / cols; k = (span - .16) / cols - .2; hz, hb = 1.75, z0 + .82; hs = [(q - k / 2, q + k / 2, hb, hb + hz) for q in u]; wall(g, "wood_panel", M, -span / 2, span / 2, z0, z1, hs, 0., 1.4, index + f, False)
                for q in u: opening(g, wood, M, q, hb, k, hz, .1); sash(g, wood, M, q, hb, k, hz, .1, rng, rng.choice([0, .6]), 1 if k < .8 else 2, .72, 1); casing(g, wood, M, [(q - k / 2, hb), (q - k / 2, hb + hz), (q + k / 2, hb + hz), (q + k / 2, hb)], [(0, 0), (0, .025), (.06, .03), (.07, 0)]); boxes(g, wood, [(.03, q, hb - .03), (.012, q, z0 + .42)], [(.12, k + .16, .06), (.03, k, .5)], M, 1., (.5, .3, 1), .008)
                for q in (-span / 2 + .05, span / 2 - .05): boxes(g, wood, [(.02, q, (z0 + z1) / 2)], [(.06, .12, z1 - z0)], M, 1., (.5, .2, 1), .01)
            P = [(0, -bw / 2, 0), (bx, -bw / 2, 0), (bx, bw / 2, 0), (0, bw / 2, 0)]; profile(g, wood, L(np.array(P) + [0, 0, z1 - .16]), [(0, 0), (.05, .03), (.06, .09), (.1, .12), (.1, .16), (0, .17)], 1., C=(.5, .3, .9))
            if f == 0: boxes(g, wood, [(bx / 2, 0, z0 - .02)], [(bx, bw, .1)], L, 1., (.4, .5, .6), .01); [bracket(g, wood, L, q, z0 - .06, .14, bx * .86, .75) for q in np.linspace(-bw / 2 + .15, bw / 2 - .15, 4)]
    # saçak: konsollu korniş, oluk, çatı
    ring(top - .12, [(0, 0), (.06, .03), (.07, .16), (.12, .2), (.34, .3), (.42, .32), (.44, .42), (.5, .5), (.52, .6), (.46, .64), (-.2, .66)]); q = np.arange(-w / 2 + .12, w / 2, .3); boxes(g, TS, np.stack([np.full(len(q), .2), q, np.full(len(q), top + .12)], -1), [(.26, .12, .12)], L, 1., (.5, .3, .7), .01); q = np.arange(-w / 2 + .05, w / 2, .11); boxes(g, TS, np.stack([np.full(len(q), .1), q, np.full(len(q), top + .02)], -1), [(.06, .06, .08)], L, 1., (.5, .3, .8), .004)
    if style == 1 or index % 3 == 2: tiles(g, L, -w / 2 - .1, w / 2 + .1, .5, top + .56, 5.2, .5, rng); g.quads("roof_tile", [L([(.45, -w / 2, top + .5), (.45, w / 2, top + .5), (-4.4, w / 2, top + 3.05), (-4.4, -w / 2, top + 3.05)])], 1., (.3, .7, .6))
    else:                                                                                   # korkuluk duvarı ve babalar
        base = top + .54; boxes(g, TS, [(.12, 0, base + .07), (.12, 0, base + .78)], [(.3, w, .14), (.34, w + .06, .12)], L, 1., (.5, .4, .9), .015); q = np.arange(-w / 2 + .3, w / 2 - .2, .2)
        for y in q:
            if min(abs(y - k) for k in np.linspace(-w / 2, w / 2, n + 1)) > .22: lathe(g, TS, L([[.12, y, base + .14]])[0], [(.045, 0), (.045, .04), (.03, .07), (.062, .2), (.058, .28), (.03, .46), (.045, .52), (.045, .58)], 10, C=(.5, .4, .85))
        for y in np.linspace(-w / 2 + .14, w / 2 - .14, n + 1): boxes(g, TS, [(.12, y, base + .44)], [(.32, .28, .8)], L, 1., (.5, .4, 1), .015); lathe(g, TS, L([[.12, y, base + .84]])[0], [(.12, 0), (.12, .05), (.06, .09), (.13, .22), (.15, .3), (.08, .36), (.05, .42), (.001, .46)], 16, C=(.5, .4, 1))
        g.quads("lead", [L([(.1, -w / 2, top + .5), (.1, w / 2, top + .5), (-9, w / 2, top + .9), (-9, -w / 2, top + .9)])], 1.5)
    for k in range(2): chimney(g, L, -2.6 - k, (-1) ** k * w * .28, top + 1.7 * (style == 1 or index % 3 == 2) + .5, rng)
    # yan duvarlar ve tesisat
    for turn, y, lo, hi in ((90, w / 2, 0, 9), (-90, -w / 2, -9, 0)): M = frame(a + 180 + turn, L([[0, y, 0]])[0]); wall(g, "wall_bare", M, lo, hi, 0, top + .5, (), 0., 2.4, index * 2.2 + turn)
    y = -ds * (w / 2 - .16); line = [(.09, y, .2), (.09, y, H1 - .5), (.26, y, H1 - .2), (.26, y, H1 + .05), (.09, y, H1 + .3), (.09, y, top - .1)]; tube(g, "lead", L(line), .05, 10); [boxes(g, "iron", [(.07, y, z)], [(.14, .15, .035)], L, 1., None, .004) for z in np.arange(1., top - .3, 1.7)]
    for k in range(3): z = H1 + .5 + k * .11; t = np.linspace(-w / 2, w / 2, 16); tube(g, "cable", L(np.stack([np.full(16, .03 + .01 * k), t, z - .03 * np.sin((t / w + .5) * math.pi * 3)], -1)), .008, 5)
    g.export(out)
    if s.n: s.export(out)


def polar_(r, a): return (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), 0.)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]; bpy.ops.wm.read_factory_settings(use_empty=True)
    for k in args[1:]: house(args[0], int(k))
