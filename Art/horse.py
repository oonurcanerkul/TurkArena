"""Aşkar: Battal Gazi'nin zırhlı al atı. Ölçüsü ve tüyünün rengi onaylı görsellerden (Docs/Askar) gelir; beden kesitlerden örülür, görsel üstüne giydirilir.
Eşeğin yardımcıları (Art/donkey.py) atın ölçüleriyle kullanılır. Metre: +X hayvanın solu, +Y önü, +Z yukarı; ayaklar z = 0. Cidago 1,59 m.
Kullanım: blender -b --factory-startup -P Art/horse.py -- <çalışma klasörü> <iş> [önizleme klasörü]     işler: doku, beden"""
import math
import os
import sys
import time

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import donkey as D
from donkey import CREST, ROUND, X, Room, closed, cubic, cut, dent, join, noise, tube, turned
from tailor import blur, compact, edges, grid, normals, smooth, step

LOOKS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Docs", "Askar")
RNG = np.random.default_rng(61)

# ---------- görselden okunan ölçüler (340 piksel = 1 m)
D.TORSO = (  # y, alt, üst, yarı en, biçim (0 cidago, 1 karın, 2 sağrı)
    (.912, 1.10, 1.24, .090, 0), (.885, 1.01, 1.32, .155, 0), (.840, .945, 1.40, .200, 0), (.760, .870, 1.47, .232, 0), (.660, .828, 1.525, .248, 0), (.550, .808, 1.565, .262, 0), (.420, .802, 1.588, .282, .1), (.300, .803, 1.590, .300, .25), (.220, .803, 1.560, .316, .5), (.100, .800, 1.532, .336, .9),
    (-.030, .806, 1.532, .346, 1), (-.150, .832, 1.555, .343, 1.2), (-.260, .878, 1.583, .333, 1.5), (-.350, .925, 1.602, .323, 1.8), (-.450, .980, 1.612, .316, 2), (-.550, 1.03, 1.609, .302, 2), (-.660, 1.09, 1.572, .274, 2), (-.750, 1.15, 1.526, .228, 2), (-.830, 1.21, 1.458, .160, 2), (-.884, 1.27, 1.395, .080, 2))
D.NECK = ((0, .500, 1.250, .330, .360, .195), (0, .620, 1.335, .335, .330, .185), (0, .720, 1.425, .300, .300, .165), (0, .820, 1.510, .270, .265, .146), (0, .930, 1.595, .236, .235, .129), (0, 1.040, 1.665, .212, .210, .116), (0, 1.135, 1.725, .186, .200, .106), (0, 1.200, 1.785, .115, .130, .085))
D.POLL, D.NOSE, D.LONG = np.array([0, 1.2206, 1.806]), np.array([0, .4216, -.9068]), .642; D.FACE = np.cross(X, D.NOSE); D.FRAME = np.stack([X, D.NOSE, D.FACE], 1)
D.HEAD = ((0, .105, .120, .092), (.1, .143, .165, .116), (.2, .150, .200, .137), (.3, .146, .222, .146), (.4, .143, .213, .141), (.5, .136, .184, .123), (.6, .127, .146, .101), (.7, .114, .124, .085), (.8, .102, .101, .078), (.9, .083, .094, .082), (.96, .056, .072, .070), (1., .028, .034, .040))
D.FORE = ((.150, .560, 1.130, .150, .150, .090), (.166, .545, .950, .140, .140, .092), (.170, .540, .809, .118, .124, .086), (.170, .549, .723, .092, .093, .078), (.169, .542, .666, .084, .085, .071), (.168, .534, .609, .075, .075, .066), (.168, .526, .540, .069, .069, .066), (.168, .521, .506, .071, .071, .067), (.169, .520, .472, .066, .065, .063),
          (.170, .517, .437, .058, .056, .054), (.172, .514, .403, .052, .049, .045), (.173, .506, .345, .046, .043, .041), (.174, .497, .290, .046, .043, .042), (.175, .494, .250, .050, .046, .047), (.176, .492, .205, .058, .056, .055), (.177, .498, .165, .060, .058, .053), (.178, .510, .129, .062, .058, .053), (.179, .536, .095, .066, .062, .060), (.179, .556, .062, .064, .062, .056), (.179, .572, .030, .050, .050, .048))
D.HIND = ((.150, -.590, 1.300, .200, .245, .125), (.165, -.595, 1.130, .220, .258, .142), (.174, -.620, .990, .205, .212, .126), (.180, -.660, .858, .135, .134, .102), (.182, -.693, .757, .100, .100, .086), (.180, -.734, .672, .083, .083, .073), (.174, -.765, .620, .078, .080, .065), (.171, -.783, .586, .079, .083, .062), (.170, -.790, .552, .076, .080, .060), (.171, -.792, .517, .071, .073, .057),
          (.173, -.800, .483, .060, .062, .052), (.175, -.805, .449, .054, .054, .048), (.177, -.808, .400, .050, .050, .045), (.178, -.808, .340, .049, .049, .043), (.179, -.805, .285, .050, .049, .045), (.180, -.803, .243, .053, .052, .050), (.181, -.803, .200, .060, .060, .056), (.181, -.797, .160, .061, .062, .053), (.182, -.784, .125, .062, .060, .053), (.182, -.757, .092, .064, .061, .060), (.182, -.738, .060, .062, .060, .056), (.182, -.722, .030, .050, .050, .048))
TAIL = ((0, -.700, 1.420, .018, .018, .022), (0, -.800, 1.436, .028, .028, .032), (0, -.875, 1.398, .032, .032, .038), (0, -.922, 1.315, .034, .034, .044), (0, -.945, 1.190, .044, .044, .055), (0, -.948, 1.020, .056, .056, .062), (0, -.945, .860, .058, .058, .062), (0, -.945, .690, .050, .050, .052), (0, -.950, .540, .036, .036, .036), (0, -.955, .400, .012, .012, .012))
D.EYE, D.EYE_R = D.at(.2486, .015, .1165), .0300; D.OUT = np.array([.90, .40, .12]); D.OUT /= np.linalg.norm(D.OUT)
D.SLIT = D.NOSE - D.OUT * (D.NOSE @ D.OUT); D.SLIT /= np.linalg.norm(D.SLIT); D.SLIT = D.SLIT * math.cos(.52) + np.cross(D.OUT, D.SLIT) * math.sin(.52); D.LID = -np.cross(D.SLIT, D.OUT)
D.lip = lambda s: np.interp(s, (.20, .796, .85, .90, .978, 1.02), (-.062, -.0595, -.058, -.054, -.0455, -.040))
at, lip, EYE, EYE_R, OUT, SLIT, LID, POLL, NOSE, FACE, LONG, FRAME = D.at, D.lip, D.EYE, D.EYE_R, D.OUT, D.SLIT, D.LID, D.POLL, D.NOSE, D.FACE, D.LONG, D.FRAME
TOES = {"on": (.568, .179), "arka": (-.728, .182)}                                          # tırnak ortası


# ---------- beden
def flesh(f):
    """Baş hariç bütün beden, kas yumrularıyla."""
    of = lambda part, band=.09: f.of(*part, band); d = of(D.torso()); d = join(d, of(tube(D.NECK, CREST)), .075)
    d = join(d, f.both(f.ball((.165, .500, 1.260), (.115, .175, .280), turned(20))), .09)                                        # kürek
    d = join(d, f.both(f.ball((.185, .430, 1.010), (.080, .125, .140))), .08)                                                    # kolun üç başlı kası
    d = join(d, f.both(of(tube(D.FORE, n=150))), .050)
    d = join(d, f.both(f.ball((.098, .800, 1.035), (.105, .100, .130))), .060); d = cut(d, f.rod((0, .945, 1.12), (0, .900, .90), .012, .016), .05)        # göğsün iki kası, arası
    d = join(d, f.both(of(tube(D.HIND, n=160))), .075)
    d = join(d, f.both(f.rod((.120, -.745, 1.290), (.170, -.725, .930), .105, .068)), .07)                                       # but arkası
    d = join(d, f.both(f.ball((.200, -.425, .985), (.052, .062, .085))), .065)                                                   # diz kapağı
    d = join(d, f.both(f.ball((.200, -.310, 1.485), (.050, .065, .045))), .085)                                                  # kalça kemiği
    d = cut(d, f.both(f.ball((.392, -.300, 1.235), (.065, .085, .150))), .085)                                                   # böğür çukuru
    d = cut(d, f.both(f.rod((.262, .245, 1.42), (.330, .285, .98), .010, .016)), .075)                                           # küreğin arkası
    d = join(d, f.both(f.rod((.176, -.790, .790), (.170, -.853, .585), .020, .022)), .045); d = join(d, f.both(f.ball((.170, -.862, .572), (.024, .026, .036))), .024)      # aşil kirişi, ökçe
    return d


def skull(f):
    """Baş ve boynun üstü, ince ızgarada. Gözler, burun ve ağız görseldeki yerinde."""
    of = lambda part, band=.045: f.of(*part, band); q = EYE_R / .0222; d = join(of(D.head()), of(tube(D.NECK, CREST)), .055)
    d = join(d, f.ball((0, 1.190, 1.845), (.072, .095, .070)), .045); d = join(d, f.both(f.ball(at(.300, -.100, .098), (.048, .135, .112), FRAME)), .030)                    # ense, çiğneme kası
    d = join(d, f.both(f.rod(at(.330, -.012, .128), at(.560, -.036, .080), .0085, .0055)), .050); d = join(d, f.both(f.ball(at(.225, .062, .104), (.034, .058, .024), FRAME)), .032)                 # yanak sırtı, kaş kemeri
    d = join(d, f.both(f.ball(at(.885, .030, .054), (.032, .054, .038), FRAME)), .026); d = join(d, f.ball(at(.915, -.080), (.046, .044, .026), FRAME), .022); d = join(d, f.ball(at(.955, -.006), (.056, .036, .044), FRAME), .022)
    d = cut(d, f.both(f.rod(at(.44, .086, .122), at(.62, .072, .098), .011, .008)), .070); d = cut(d, f.rod(at(.45, -.215, 0), at(.72, -.140, 0), .032, .020), .032)            # burun kemiğinin yanı, çene kolları arası
    d = join(d, f.both(f.ball(EYE, (EYE_R + .0055,) * 3)), .016); p = [f.x - EYE[0], f.y - EYE[1], f.z - EYE[2]]; dot = lambda a: p[0] * a[0] + p[1] * a[1] + p[2] * a[2]; u, v, w = dot(SLIT) / q, dot(LID) / q, dot(OUT) / q
    open_ = np.maximum(np.abs(v - .0006) - .0112 * (1 - (u / .0215) ** 2), -.02); d = cut(d, f.both((np.maximum(open_ * .8, .004 - w) * q).astype(np.float32)), .0035)
    c = at(.888, .034, .0740); t1 = NOSE * .60 + FACE * .80; t1 /= np.linalg.norm(t1); n = X * .84 + NOSE * .50; n -= t1 * (n @ t1); n /= np.linalg.norm(n); d = cut(d, f.both(f.ball(c, (.0270, .0125, .032), np.stack([t1, np.cross(n, t1), n], 1))), .006)
    r = [f.x, f.y - POLL[1], f.z - POLL[2]]; s, v = (r[1] * NOSE[1] + r[2] * NOSE[2]) / LONG, r[1] * FACE[1] + r[2] * FACE[2]; slab = np.maximum(np.abs(v - lip(s)) - .0004 - .0030 * step(.82, 1., s), (.80 - s) * LONG); return cut(d, np.broadcast_to(slab, d.shape).astype(np.float32), .0040)


def etch(V, F):
    """Dudak, göz kırışığı, kiriş, damar, kas çizgisi, kaburga."""
    A = V.copy(); A[:, 0] = np.abs(A[:, 0]); s = np.where(V[:, 0] < 0, -1, 1); N = normals(V, F) * np.stack([s, s * 0 + 1, s * 0 + 1], 1); lid = EYE_R / .0222
    for k, c in ((.0075, .0018), (.0140, .0014), (.0210, .0010)): A = dent(A, N, [EYE + (SLIT * u + LID * (.0140 + k * .7 - u * u * 16) + OUT * .012) * lid for u in np.linspace(-.022, .022, 7)], .0022, c)
    A = dent(A, N, [EYE + (SLIT * u - LID * (.0160 - u * u * 14) + OUT * .012) * lid for u in np.linspace(-.020, .024, 7)], .0024, .0016)
    A = dent(A, N, [at(.30, -.055, .15), at(.42, -.085, .13), at(.52, -.115, .10)], .010, .0030); A = dent(A, N, [at(.40, .010, .14), at(.55, -.004, .10), at(.70, .006, .09)], .0045, -.0024)     # yanak damarı
    A = dent(A, N, [(.215, .520, .40), (.214, .506, .30), (.220, .492, .24)], .0075, .0050); A = dent(A, N, [(.215, -.805, .42), (.218, -.806, .32), (.224, -.800, .25)], .0078, .0050)              # kemikle kiriş arası
    A = dent(A, N, [(.120, .905, 1.10), (.135, .960, 1.28), (.112, 1.04, 1.42), (.098, 1.10, 1.52)], .024, .0085)                    # boyun oluğu
    A = dent(A, N, [(.27, .62, 1.42), (.29, .66, 1.24), (.26, .70, 1.10)], .026, .0080); A = dent(A, N, [(.29, .36, 1.16), (.29, .33, 1.05), (.28, .32, .94)], .026, .0060); A = dent(A, N, [(.25, .60, 1.05), (.27, .50, 1.13), (.28, .40, 1.16)], .026, .0035)     # omuz başı, dirsek
    A = dent(A, N, [(.24, -.52, 1.46), (.27, -.62, 1.28), (.27, -.68, 1.08), (.23, -.70, .92)], .030, .0070); A = dent(A, N, [(.30, -.40, 1.40), (.30, -.44, 1.24), (.27, -.45, 1.10)], .030, .0055)       # but çizgileri
    for z0 in (1.16, 1.02): A = dent(A, N, [(.27, .20, z0 - .06), (.33, .05, z0 - .11), (.33, -.12, z0 - .13), (.30, -.27, z0 - .10)], .0040, -.0018)                                         # karın damarları
    rib = step(.28, .16, A[:, 1]) * step(-.26, -.12, A[:, 1]) * step(.95, 1.05, A[:, 2]) * step(1.45, 1.32, A[:, 2]); A += N * (rib * .0003 * np.sin((A[:, 1] + .30 * (A[:, 2] - 1.2)) * 2 * math.pi / .072))[:, None]
    lump = sum(np.sin(A @ RNG.normal(0, 18, 3) + RNG.uniform(0, 6)) for _ in range(9)) / 9; A += N * (.0012 * lump * step(.15, .45, A[:, 2]))[:, None]; A[:, 0] *= s; return np.where(np.abs(V[:, :1]) < 1e-9, V, A)


def ear(n=60, m=40, long=.180):
    """Dik, ucu içe dönük at kulağı."""
    a = np.array([.150, .230, .960]); a /= np.linalg.norm(a); o = np.array([.42, .90, 0.]); o -= a * (o @ a); o /= np.linalg.norm(o); w = np.cross(a, o); s = np.linspace(0, 1, n); u = np.linspace(-1, 1, m)
    half = cubic(s, (0, .08, .20, .38, .55, .72, .87, .96, 1), (.026, .032, .0365, .0390, .0360, .0275, .0150, .0060, .0010)); al = np.radians(cubic(s, (0, .15, .35, .55, .8, 1), (160, 140, 104, 84, 68, 56))); R = half / np.sin(np.minimum(al, math.pi / 2)); base = np.array([.074, 1.215, 1.848])
    mid = base + a * (s * long)[:, None] + X * (-.016 * s ** 2 + .010 * np.sin(math.pi * s))[:, None] + np.array([0, 1., 0]) * (.010 * s ** 2)[:, None]; phi = al[:, None] * u; curl = R[:, None] * (1 - .10 * np.abs(u) ** 6 * step(.5, .1, s)[:, None])
    P = mid[:, None] + w * (curl * np.sin(phi))[..., None] + o * (R[:, None] * .40 - curl * np.cos(phi))[..., None]; t = np.gradient(P, axis=0); b = np.gradient(P, axis=1); N = np.cross(t, b); N /= np.maximum(1e-12, np.linalg.norm(N, axis=2))[..., None]; N *= np.sign((N[:, m // 2] @ -o).sum()); thick = (.0065 - .0035 * s)[:, None, None] * np.minimum(1, (1 - np.abs(u)) * 9 + .25)[None, :, None]
    return closed(np.concatenate([P + N * thick * .5, (P - N * thick * .5)[:, ::-1]], 1))


def hoof(y, x, n=36, m=60):
    """Geniş, eğik tırnak: halkalı, altı düz."""
    s = np.linspace(0, 1, n); z = .098 * (1 - s); a = np.arange(m) / m * 2 * math.pi; front, back = y + .038 + .058 * s, y - .062 - .012 * s; c, h = (front + back) / 2, (front - back) / 2; wide = .058 + .0165 * s ** .85; co, si = np.cos(a), np.sin(a); rib = .00035 * np.sin(z * 2 * math.pi / .0085) + .00050 * np.sin(z * 2 * math.pi / .019 + 1)
    r = np.stack([x + (wide + rib)[:, None] * np.sign(si) * np.abs(si) ** .88 * (1 - .14 * step(.1, 1, -co)), c[:, None] + (h + rib)[:, None] * np.sign(co) * np.abs(co) ** np.where(co > 0, 1., .75), np.broadcast_to(z[:, None], (n, m))], -1); r[-1, :, 2] = .003; low = r[-1:].copy(); low[..., 0] = x + (low[..., 0] - x) * .97; low[..., 1] = c[-1] + (low[..., 1] - c[-1]) * .97; low[..., 2] = 0; return closed(np.concatenate([r, low]))


def body(folder, look=None, fine=1.):
    """Bütün ağlar: beden, baş, kuyruk özü, kulak, göz, tırnak."""
    start = time.time(); h = .0062 * fine; f = Room(.42, (-1.02, .03), (1.20, 1.98), h); V, F = f.skin(blur(flesh(f), 1)); print("GOVDE %d nokta %.0f sn" % (len(V), time.time() - start), flush=True)
    g = Room(.20, (.78, 1.12), (1.60, 1.99), .0030 * fine); W, G = g.skin(blur(skull(g), 1)); print("BAS %d nokta %.0f sn" % (len(W), time.time() - start), flush=True); cutp, way = np.array([0, .980, 1.620]), np.array([0, .86, .51]); side = lambda P: (P - cutp) @ way
    V, F, _ = compact(V, F[side(V[F].mean(1)) < .014]); W, G, _ = compact(W, G[side(W[G].mean(1)) > -.014]); V, W = smooth(V, edges(F), 3), smooth(W, edges(G), 1); V, W = etch(V, F), etch(W, G)
    V -= normals(V, F) * (.0012 * step(-.006, .014, side(V)))[:, None]; W -= normals(W, G) * (.0012 * step(.006, -.014, side(W)))[:, None]; parts = {"beden": (V, F), "bas": (W, G), "kuyruk": tube(TAIL, n=90)}
    for name, made in (("kulak", ear()), ("goz", D.ball_mesh(EYE, EYE_R)), ("ontoynak", hoof(*TOES["on"])), ("arkatoynak", hoof(*TOES["arka"]))): parts[name + "_l"] = made; parts[name + "_r"] = (made[0] * [-1, 1, 1], made[1][:, ::-1])
    out = {}
    for k, (v, q) in parts.items():
        n = normals(v, q); a, b, w = photo(v, n, k); out.update({k + "_v": v, k + "_f": q, k + "_a": a, k + "_b": b, k + "_w": w})
    np.savez_compressed(folder + "/a_beden.npz", **out); print("BEDEN %d nokta, %d yuz %.0f sn" % (sum(len(p[0]) for p in parts.values()), sum(len(p[1]) for p in parts.values()), time.time() - start), flush=True)
    if look: picture(folder, [(*parts[k], shade(folder, k, out)) for k in parts], look)


# ---------- görselden giydirme
SIZE = (1344, 756); SHEET = 2048                                                           # görsellerin ve tek dokunun ölçüsü
CROP = {"yan": (228, 30, 896, 716), "on": (532, 28, 280, 716), "arka": (532, 28, 280, 716)}   # x, y, en, boy
SEAT = {"yan": (0, 0, 2048, 1328), "on": (0, 1340, 276, 706), "arka": (290, 1340, 276, 706)}   # dokudaki yer
COAT = np.array([.30, .105, .045])                                                         # tüyün ortalama rengi (doğrusal), eşleşmeyen yerler için


def side(P, name):
    """Yandan görünüşteki piksel. Yakın bacaklar kendi zemin çizgisiyle eşlenir."""
    y, z = P[:, 1], P[:, 2]; px, py = 765 - 340 * y, 725 - 9 * np.clip((.632 - y) / 1.241, 0, 1) - 340 * z; fore = step(.98, .74, z) * (y > 0); hind = step(1.08, .82, z) * (y <= 0)
    if name == "kuyruk": fore = hind = 0 * z
    return px + 10.2 * fore + 6.8 * hind, py * (1 - fore - hind) + (733 - z / .002859) * fore + (725 - z / .002859) * hind


def unroll(P, N, name):
    """Yan görünüşte kenara gelen yüzey (sırt, karın, bacağın önü) çizgi çizgi uzamasın diye biraz içeriden okunur."""
    A = P.copy(); turn = np.abs(N[:, 0]); edge = step(.62, .0, turn); push = np.where(P[:, 2] > .85, .060, .020) if name == "beden" else np.full(len(P), {"bas": .016, "kuyruk": .012}.get(name, .006)); n = N * [0, 1, 1]; n /= np.maximum(1e-6, np.linalg.norm(n, axis=1))[:, None]; return A - n * (edge * push)[:, None]


def photo(P, N, name):
    """(yan görünüşte yer, ön ya da arkada yer, yanın payı). Yerler dokunun 0-1 ölçüsünde."""
    px, py = side(unroll(P, N, name), name); a = place(px, py, "yan"); y, z, x = P[:, 1], P[:, 2], P[:, 0]; front = (y > .30) if name != "kuyruk" else np.zeros(len(P), bool); _, sy = side(P, name); fy = np.where(sy < 330, .965 * sy + 1, np.interp(sy, (330, 420), (319.5, 420)) * (sy < 420) + sy * (sy >= 420)); fx = 672 + 340 * x; ry = 733 - 348 * z; rx = 672 - 340 * x
    b = np.where(front[:, None], place(fx, fy, "on"), place(rx, ry, "arka")); face = N[:, 1] * .92 + N[:, 2] * .30 if name == "bas" else N[:, 1]; w = 1 - np.where(front, step(.60, .90, face) * ((name != "beden") | ((y > .60) & (z < 1.16)) | (z < .80)) * (step(1.18, 1.02, z) if name == "beden" else 1), step(-.62, -.92, N[:, 1]) * ((y < -.70) | (z < .60)))
    if name.startswith("kulak"): w = np.where(N[:, 1] > .2, 0., 1.)
    if name in ("kuyruk",) or "toynak" in name: w = np.ones(len(P)) if name == "kuyruk" else w
    return a, b, w


def place(px, py, view):
    x, y, w, h = CROP[view]; sx, sy, sw, sh = SEAT[view]; u, v = np.clip((px - x) / w, .002, .998), np.clip((py - y) / h, .002, .998); return np.stack([(sx + u * sw) / SHEET, (sy + v * sh) / SHEET], 1)


def load(name):
    i = bpy.data.images.load(os.path.join(LOOKS, name)); w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); return a.reshape(h, w, 4)[::-1, :, :3].astype(np.float64)


def horse_mask(a):
    m = a.max(2); s = (m - a.min(2)) / np.maximum(m, 1e-3); return (s > .20) | (m < .45)


def grow(a, keep, rounds=None):
    """Atın dışını en yakın tüy rengiyle doldurur: önce küçültür, sonra büyüterek yayar."""
    levels = [(a * keep[..., None], keep.astype(float))]
    while min(levels[-1][1].shape) > 2:
        c, k = levels[-1]; h, w = k.shape; c, k = (np.pad(q, ((0, h % 2), (0, w % 2)) + ((0, 0),) * (q.ndim - 2), "edge") for q in (c, k)); f = lambda q: q[::2, ::2] + q[1::2, ::2] + q[::2, 1::2] + q[1::2, 1::2]; levels.append((f(c), f(k)))
    out = levels[-1][0] / np.maximum(levels[-1][1], 1e-6)[..., None]
    for c, k in levels[-2::-1]:
        h, w = k.shape; big = out.repeat(2, 0).repeat(2, 1)[:h, :w]
        for ax in (0, 1): big = .5 * big + .25 * (np.roll(big, 1, ax) + np.roll(big, -1, ax))
        t = np.clip(k, 0, 1)[..., None] if c is not levels[0][0] else keep[..., None].astype(float); out = c / np.maximum(k, 1e-6)[..., None] * t + big * (1 - t)
    return out


def resize(a, w, h):
    """Yumuşak büyütme (kübik)."""
    def one(a, n):
        m = a.shape[0]; x = (np.arange(n) + .5) * m / n - .5; i = np.floor(x).astype(int); t = x - i; k = lambda q: np.where(np.abs(q) < 1, 1.5 * np.abs(q) ** 3 - 2.5 * q * q + 1, np.where(np.abs(q) < 2, -.5 * np.abs(q) ** 3 + 2.5 * q * q - 4 * np.abs(q) + 2, 0)); return sum(a[np.clip(i + j, 0, m - 1)] * k(t - j).reshape((-1,) + (1,) * (a.ndim - 1)) for j in (-1, 0, 1, 2))
    return one(one(a, h).swapaxes(0, 1), w).swapaxes(0, 1)


def erode(m, n):
    for _ in range(n): m = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
    return m


def texture(folder):
    """Üç görünüşten tek doku: T_Askar_D.png. Zemin silinir, yerine tüy yayılır; kenarın koyu gölgesi hafifletilir."""
    sheet = np.zeros((SHEET, SHEET, 3)); fill = np.zeros((SHEET, SHEET), bool)
    for view in ("yan", "on", "arka"):
        a = load("ciplak_%s.jpg" % view); m = horse_mask(a); yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
        if view == "yan": m |= (xx > 236) & (xx < 300) & (yy > 112) & (yy < 300) & (a.min(2) > .86) & (xx > np.interp(yy, (112, 200, 270, 300), (285, 252, 233, 246))); m &= ~((xx > 872) & (xx < 934) & (yy > 366) & (yy < 428)); m &= ~((yy > 705) & (a.max(2) - a.min(2) < .05))      # alındaki ak kalır, kın ve yer gölgesi silinir
        if view == "on": m |= (np.abs(xx - 673) < 24) & (yy > 104) & (yy < 300)
        a = grow(a, erode(m, 3 if view == "yan" else 2)); x, y, w, h = CROP[view]; sx, sy, sw, sh = SEAT[view]; sheet[sy:sy + sh, sx:sx + sw] = resize(a[y:y + h, x:x + w], sw, sh); fill[sy:sy + sh, sx:sx + sw] = True
    sheet = np.clip(grow(sheet, fill), 0, 1); np.save(folder + "/a_doku.npy", (sheet * 255).astype(np.uint8)); save(folder + "/T_Askar_D.png", sheet); print("DOKU tamam", flush=True)


def save(path, a):
    h, w = a.shape[:2]; o = bpy.data.images.new("o", w, h); o.pixels.foreach_set(np.concatenate([a, np.ones((h, w, 1))], 2)[::-1].astype(np.float32).ravel()); o.filepath_raw = path; o.file_format = "PNG"; o.save(); bpy.data.images.remove(o)


def linear(c): return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def shade(folder, k, z):
    """Önizleme için köşe rengi: dokudan okunur."""
    t = np.load(folder + "/a_doku.npy") / 255.; read = lambda uv: t[np.clip((uv[:, 1] * SHEET).astype(int), 0, SHEET - 1), np.clip((uv[:, 0] * SHEET).astype(int), 0, SHEET - 1)]
    if k.startswith("goz"): return D.paint(k, z[k + "_v"], z[k + "_f"])
    w = z[k + "_w"][:, None]; return linear(read(z[k + "_a"]) * w + read(z[k + "_b"]) * (1 - w))


def picture(folder, parts, look, name="at", views=None):
    """Görselin aynı kadrajıyla yandan; ayrıca çapraz, ön, arka, baş. Yandan olan görselle üst üste konur."""
    D.show(parts, look, views or (("/%s_yan" % name, (0, .2735, 1.012), 1344 / 340, SIZE, ((90, 0),)), ("/%s" % name, (0, .10, 1.0), 2.7, (900, 760), ((40, 8), (0, 2), (180, 4), (90, 60))), ("/%s_bas" % name, (0, 1.24, 1.62), .95, (760, 760), ((90, 0), (35, 6), (0, 0)))))
    if views: return
    i = bpy.data.images.load(look + "/%s_yan_0.png" % name); w, h = i.size; a = np.empty(w * h * 4, np.float32); i.pixels.foreach_get(a); a = a.reshape(h, w, 4)[::-1]; b = load("ciplak_yan.jpg"); m, q = a[..., 3] > .5, horse_mask(b) | (b.min(2) > .9); both = b * .55 + .45 * np.where(m[..., None], [.1, .5, 1.], b); both[m ^ np.roll(m, 1, 0) | m ^ np.roll(m, 1, 1)] = (0, 1, 1); save(look + "/%s_ust.png" % name, np.clip(both, 0, 1)); print("ORTUSME %.3f" % ((m & q).sum() / (m | q).sum()), flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]; folder, job = args[0], args[1]; look = args[2] if len(args) > 2 else None; os.makedirs(folder, exist_ok=True)
    if look: os.makedirs(look, exist_ok=True)
    if job == "doku": texture(folder)
    if job == "beden": body(folder, look, float(args[3]) if len(args) > 3 else 1.)
