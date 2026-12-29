"""Aşkar'ın koşumu: çelik alınlık, pullu göğüslük, ahşap kaşlı savaş eyeri, yıldızlı örtü, üzengi, kolan, başlık ve dizgin.
Biçimi onaylı görselden (Docs/Askar/askar_yan.jpg) okunur; her parça Art/horse.py'nin bedenine ışın atılarak giydirilir.
Kullanım: blender -b --factory-startup -P Art/horse_tack.py -- <çalışma klasörü> kosum [önizleme klasörü]     çıktı: a_kosum.npz"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import horse as H
import donkey as D
import donkey_tack as T
from donkey_tack import band, curve, drape, lathe, merge, merged, onto, solid
from horse import FACE, LONG, NOSE, POLL, X, at, closed
from tailor import UVS, Dress, edges, grid, normals, rope, smooth, step, tree

RNG = np.random.default_rng(17)


def spot(px, py, x=0.): return np.array([x, (765 - px) / 340, (724 - py) / 340])           # görseldeki piksel -> yer


class Shell:
    """Işınla okunan yüzey: (u, a) -> yer ve dışa bakan yön. Koşum parçaları bunun üstüne serilir."""
    def __init__(s, us, angles, place, skin, far, mend=None, soft=6):
        s.u, s.a = np.asarray(us, float), np.asarray(angles, float); O, W = place(s.u[:, None], s.a[None]); R = np.zeros(O.shape[:2])
        for i in range(R.shape[0]):
            for k in range(R.shape[1]): hit = skin.ray_cast((O[i, k] + W[i, k] * far).tolist(), (-W[i, k]).tolist(), far); R[i, k] = far - hit[3] if hit[0] is not None else np.nan
        for row in R: ok = ~np.isnan(row); row[~ok] = np.interp(s.a[~ok], s.a[ok], row[ok]) if ok.any() else .1
        R = mend(R) if mend else R
        for _ in range(soft): Q = np.pad(R, 1, "edge"); R = (4 * R + Q[:-2, 1:-1] + Q[2:, 1:-1] + Q[1:-1, :-2] + Q[1:-1, 2:]) / 8
        s.g = O + W * R[..., None]; n = np.cross(np.gradient(s.g, axis=0), np.gradient(s.g, axis=1)); n /= np.maximum(1e-9, np.linalg.norm(n, axis=2))[..., None]; s.n = n * np.where((n * W).sum(2) < 0, -1, 1)[..., None]

    def look(s, u, a, table):
        i = np.interp(u, s.u, np.arange(len(s.u))); k = np.interp(a, s.a, np.arange(len(s.a))); i0, k0 = np.minimum(i.astype(int), len(s.u) - 2), np.minimum(k.astype(int), len(s.a) - 2); p, q = (i - i0)[..., None], (k - k0)[..., None]
        return (table[i0, k0] * (1 - p) + table[i0 + 1, k0] * p) * (1 - q) + (table[i0, k0 + 1] * (1 - p) + table[i0 + 1, k0 + 1] * p) * q

    def way(s, u, a): n = s.look(u, a, s.n); return n / np.maximum(1e-9, np.linalg.norm(n, axis=-1))[..., None]

    def at(s, u, a, off=0.):
        u, a = np.broadcast_arrays(np.asarray(u, float), np.asarray(a, float)); return s.look(u, a, s.g) + s.way(u, a) * np.broadcast_to(np.asarray(off, float), u.shape)[..., None]


def fan(o, d): return np.broadcast_arrays(o, d)


def shells(V, F, W, G):
    """Gövde (y, açı), göğüs (z, açı) ve yüz (s, açı) yüzeyleri."""
    def trunk(y, a): r = np.radians(a); y, r = np.broadcast_arrays(y, r); return np.stack([0 * r, y, 0 * r + 1.20], -1), np.stack([np.sin(r), 0 * r, np.cos(r)], -1)
    def breast(z, a): r = np.radians(a); z, r = np.broadcast_arrays(z, r); return np.stack([0 * r, 0 * r + .48, z], -1), np.stack([np.sin(r), np.cos(r), 0 * r], -1)
    def face(q, a): r = np.radians(a); q, r = np.broadcast_arrays(q, r); return POLL + NOSE * (LONG * q)[..., None], FACE * np.cos(r)[..., None] + X * np.sin(r)[..., None]
    def hang(R):                                                                            # zırh göğsün en ileri yerinden aşağı düz sarkar, kasların arasına girmez
        R = np.maximum(R, R[:, ::-1]); zs, angles = np.arange(.78, 1.501, .015), np.arange(-111, 112, 3.)
        for k, a in enumerate(angles): top = min(np.searchsorted(zs, high(min(abs(a), END)) + .01), len(zs) - 1); R[top:, k] = R[top, k]      # boyun öne uzar; zırh onu izlemez
        for i in range(len(R) - 2, -1, -1): R[i] = np.maximum(R[i], R[i + 1] - .0022)
        for _ in range(3): R[:, 1:-1] = np.maximum(R[:, 1:-1], (R[:, :-2] + R[:, 2:]) / 2)
        return R
    body, head = tree(V, F), tree(W, G); return Shell(np.arange(-.70, .621, .01), np.arange(-180, 181, 3.), trunk, body, .75, soft=9), Shell(np.arange(.78, 1.501, .015), np.arange(-111, 112, 3.), breast, body, .85, hang, 5), Shell(np.arange(-.04, .921, .012), np.arange(-120, 121, 3.), face, head, .4, lambda R: np.maximum(R, R[:, ::-1]), 5)


# ---------- parçalar
def rivets(d, mat, P, N, r=.0052, high=.0032, m=8):
    """Kabara dizisi: tek parça."""
    q = np.array([(0, 1.), (.45, .92), (.85, .62), (1., .05)]); a = np.linspace(0, 2 * math.pi, m + 1); A = np.where(np.abs(N[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); x = np.cross(A, N); x /= np.linalg.norm(x, axis=1)[:, None]; y = np.cross(N, x)
    R = P[:, None, None] + N[:, None, None] * (q[:, 0] * high)[None, :, None, None] + r * q[None, :, 1, None, None] * (x[:, None, None] * np.cos(a)[None, None, :, None] + y[:, None, None] * np.sin(a)[None, None, :, None]); k = R.shape[1] * R.shape[2]; f = grid(R[0]); nr = normals(R[0].reshape(-1, 3), f); f = f if (nr @ N[0]).sum() > 0 else f[:, ::-1]
    d.add(mat, R.reshape(-1, 3), np.concatenate([f + i * k for i in range(len(P))]), np.tile(np.stack(np.meshgrid(q[:, 0], a, indexing="ij"), -1).reshape(-1, 2) * .02, (len(P), 1)), .55); return k


def edge(shell, us, as_, off): P = shell.at(us, as_, off); return P, shell.way(np.asarray(us, float), np.asarray(as_, float))


def cloth(d, b):
    """Lacivert örtü; kenarları kalın, altın iple çevrili."""
    wave = lambda u, v: .0016 * np.sin(u * 19 + v * 7) + .0014 * np.sin(v * 27 - u * 6) + .0030 * step(.72, 1., np.abs(2 * v - 1)) * np.sin(u * 23 + 1.)
    drape(d, "horse_ortu", b, (-.335, .468), (-99, 99), .0035, lambda u, v: .0120 + wave(u, v), lambda u, v, y, a: np.stack([np.clip((.468 - y) / .803, .002, .998), np.clip(np.abs(a) / 99, 0, .998)], -1), ny=130, na=200)
    a = np.linspace(-98, 98, 260)
    for y in (-.340, .473): P, N = edge(b, np.full(260, y), a, .0075); rope(d, "battal_thread", P, N, .0036, 2, .015, 5, close=False)
    for s in (-1, 1): y = np.linspace(-.340, .473, 160); P, N = edge(b, y, np.full(160, s * 99.6), .0075); rope(d, "battal_thread", P, N, .0036, 2, .015, 5, close=False)


def arch(d, b, y0, half, high, lean, thick):
    """Ahşap kaş: sırta oturan, üstü yuvarlak dik tahta."""
    n = 90; a = np.linspace(-half, half, n); q = np.abs(a / half); low = np.full(n, .030); tall = .028 + (high - .028) * np.sqrt(np.clip(1 - q ** 2.3, 0, 1)); c = np.linspace(0, 2 * math.pi, 33); co, si = np.sign(np.cos(c)) * np.abs(np.cos(c)) ** .5, .5 + .5 * np.sign(np.sin(c)) * np.abs(np.sin(c)) ** .5; end = np.sin(math.pi * np.clip((a / half + 1) / 2, .004, .996)) ** .12
    h = low[:, None] + tall[:, None] * end[:, None] * si; y = y0 + thick / 2 * end[:, None] * co + lean * (h - .03); P = b.at(y, np.broadcast_to(a[:, None], h.shape), 0.); up = b.at(np.full(n, y0), a, 0.); N = b.way(np.full(n, y0), a) * [1, 0, 1]; N = N / np.linalg.norm(N, axis=1)[:, None]; N = N * .45 + np.array([0, 0, 1.]) * .55; N /= np.linalg.norm(N, axis=1)[:, None]
    P = up[:, None] + N[:, None] * h[..., None]; P[..., 1] = y; solid(d, "battal_board", P, lambda V: np.stack([V[:, 0], V[:, 2] + V[:, 1] * .3], 1) / UVS, .5); L = up + N * (low + tall * end + .001)[:, None]; L[:, 1] = y0 + lean * (tall * end); rope(d, "battal_edge", L[3:-3], N[3:-3], .0050, 1, close=False, lift=0)


def saddle(d, b):
    """Savaş eyeri: iki tahta, iki kaş, deri minder, yan deri, üzengi."""
    flat = lambda u, v, y, a: np.stack([y / UVS, np.radians(a) * .33 / UVS], -1)
    for s in (-1, 1): drape(d, "battal_board", b, (-.115, .365), (s * 11, s * 37) if s > 0 else (-37, -11), .0135, lambda u, v: .0300 + .004 * np.sin(math.pi * u), flat, ny=60, na=30, k=6)
    arch(d, b, .318, 29, .165, .16, .029); arch(d, b, -.050, 40, .125, -.70, .025)
    drape(d, "battal_hide", b, (-.030, .292), (-34, 34), .0300, lambda u, v: .040 + .012 * np.sin(math.pi * np.clip(v, 0, 1)) + .034 * np.abs(2 * u - .95) ** 2.2 + .0010 * np.sin(u * 31) * np.sin(v * 23), flat, ny=70, na=80)
    for s in (-1, 1):
        lo, hi = 24, 80; far = lambda v: v if s > 0 else 1 - v; span = (s * lo, s * hi) if s > 0 else (-hi, -lo)
        drape(d, "battal_leather", b, (lambda v: .172 - .140 * np.sqrt(np.clip(1 - np.clip((far(v) - .52) / .485, 0, 1) ** 2.6, 0, 1)), lambda v: .200 + .128 * np.sqrt(np.clip(1 - np.clip((far(v) - .52) / .485, 0, 1) ** 2.6, 0, 1))), span, .0145, lambda u, v: .0205 + .0012 * np.sin(u * 17 + v * 9), flat, ny=60, na=70)
        k = 40; q = np.linspace(26, 92, k); P = b.at(np.full(k, .205), s * q, .0235); wide = np.maximum.accumulate(np.abs(P[:, 0])); drop = np.linspace(P[-1, 2] - .015, 1.022, 18); P = np.concatenate([P, np.stack([np.full(18, s * (wide[-1] + .004)), np.full(18, .205), drop], 1)]); N = np.concatenate([b.way(np.full(k, .205), s * q), np.tile([s, 0, 0.], (18, 1))]); E = np.stack([np.arange(len(P) - 1), np.arange(1, len(P))], 1); P, N = smooth(P, E, 6), smooth(N, E, 10); band(d, "battal_belt", P, N / np.linalg.norm(N, axis=1)[:, None], .030, .0040, .0015); stirrup(d, P[-1], s)
        for y in (.100, .280): R, N = edge(b, [y], [s * 33.], .0330); rivets(d, "battal_steel", R, N, .0085, .0045, 14)


def stirrup(d, top, s):
    """Üzengi demiri: kemer ve düz basamak."""
    c = top + np.array([0, 0, -.012]); q = np.linspace(0, 1, 60); a = -math.pi * .5 + 2 * math.pi * q; w = np.where(np.sin(a) > -.2, .058, .066); L = np.stack([np.zeros(60), .064 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .75, -.082 + .076 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** (.9)], 1); L[:, 1] *= np.interp(L[:, 2], (-.16, -.13, -.03, 0), (1., 1., .62, .22)); rope(d, "horse_iron", (c + L)[:-1], np.tile([1., 0, 0], (59, 1)), .0062, 1, close=True, lift=0, seg=8)
    n = 16; y = np.linspace(-.060, .060, n); e = np.linspace(0, 2 * math.pi, 17); P = np.stack([np.broadcast_to(.026 * np.sign(np.cos(e)) * np.abs(np.cos(e)) ** .4, (n, 17)), np.broadcast_to(y[:, None], (n, 17)), np.broadcast_to(-.157 + .0045 * np.sign(np.sin(e)) * np.abs(np.sin(e)) ** .4, (n, 17))], -1) + c; solid(d, "horse_iron", P, lambda V: V[:, :2] / UVS, .45)


def girth(d, b):
    """Karnın altından geçen kolan ve tokası."""
    k = 170; a = np.linspace(72, 288, k); y = .262 + .022 * np.sin(np.linspace(0, math.pi, k)); w = np.where(a > 180, a - 360, a); P, N = edge(b, y, w, .0130 * step(.0, .12, np.minimum(np.linspace(0, 1, k), np.linspace(1, 0, k))) * 0 + .0125); E = np.stack([np.arange(k - 1), np.arange(1, k)], 1); P, N = smooth(P, E, 8), smooth(N, E, 16); N /= np.linalg.norm(N, axis=1)[:, None]; band(d, "battal_belt", P, N, .062, .0050, .0010)
    for i in (18, k - 19):
        t = P[i + 1] - P[i - 1]; t /= np.linalg.norm(t); v = np.cross(t, N[i]); c = np.linspace(0, 2 * math.pi, 40, endpoint=False); L = P[i] + N[i] * .0095 + t * (.024 * np.sign(np.sin(c)) * np.abs(np.sin(c)) ** .35)[:, None] + v * (.037 * np.sign(np.cos(c)) * np.abs(np.cos(c)) ** .35)[:, None]; rope(d, "horse_iron", L, np.tile(N[i], (40, 1)), .0036, 1, close=True, lift=0, seg=6); rope(d, "horse_iron", P[i] + N[i] * .0110 + t * np.linspace(-.024, .026, 8)[:, None], np.tile(N[i], (8, 1)), .0030, 1, close=False, lift=0, seg=6)


END = 92                                                                                   # göğüslüğün arka kenarı (derece)
def high(a): return 1.175 + .285 * (np.abs(a) / END) ** 1.15
def low(a): return .835 + .030 * np.abs(a) / END - .016 * np.exp(-(np.abs(a) / 30) ** 2)


def scales(d, c):
    """Göğüslük: deri astar, üst üste binen çelik pullar, kabaralı kenar, önde kalkan plaka."""
    drape(d, "battal_leather", c, (lambda v: low((2 * v - 1) * END), lambda v: high((2 * v - 1) * END)), (-END, END), .0080, .0125, lambda u, v, z, a: np.stack([np.radians(a) * .38 / UVS, z / UVS], -1), ny=60, na=170)
    rows = []; pitch, wide, tall = .0400, .0265, .0660
    for r, z in enumerate(np.arange(.880, 1.50, pitch)):                                      # pulun orta yüksekliği
        q = np.linspace(-91, 91, 400); line = c.at(np.full(400, z), q); run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]); m = int(run[-1] / .0445); gap = run[-1] / m      # pullar eşit aralıkla, yay boyunca
        for a in np.interp((np.arange(m) + .5 * (r % 2) + .25) * gap, run, q):
            slit = z < 1.00 and abs(a) < 4.2
            if slit or z + .012 > high(a) - .008 or z - .040 < low(a) - .012 or abs(a) > END - 4: continue
            rows.append((z, a))
    u, v = np.linspace(-1, 1, 7), np.linspace(0, 1, 8); U = np.concatenate([[-1.0], u, [1.0]]); back = np.array([1.] + [0] * 7 + [1.]); half = np.where(v < .52, 1., np.sqrt(np.clip(1 - ((v - .52) / .50) ** 2, .03, 1))); P = []; Tn = []
    for z, a in rows:
        o = c.at(np.array(z), np.array(a), 0.); n = c.way(np.array(z), np.array(a)); up = c.at(np.array(z + .02), np.array(a), 0.) - c.at(np.array(z - .02), np.array(a), 0.); up -= n * (up @ n); up /= np.linalg.norm(up); x = np.cross(up, n); j = RNG.normal(0, 1, 4); sk = up * math.cos(.03 * j[0]) + x * math.sin(.03 * j[0]); xk = np.cross(sk, n); off = .0150 + .0095 * v[:, None] + .0052 * (1 - U[None] ** 2) - .0030 * back[None] - .0024 * (v[:, None] > .97) + .0008 * j[1]
        P.append(o + xk * (U[None] * half[:, None] * wide)[..., None] + sk * ((tall / 2 - tall * v)[:, None] + 0 * U[None])[..., None] + n * off[..., None]); Tn.append(.5 + .10 * j[2])
    P = np.stack(P); k = P.shape[1] * P.shape[2]; f = grid(P[0]); nr = normals(P[0].reshape(-1, 3), f); f = f if (nr @ c.way(np.array(rows[0][0]), np.array(rows[0][1]))).sum() > 0 else f[:, ::-1]; uv = np.stack(np.broadcast_arrays(U[None] * .5, v[:, None]), -1).reshape(-1, 2) * .13; uv = (uv[None] + RNG.uniform(0, 1, (len(P), 1, 2))).reshape(-1, 2)
    d.add("battal_scale", P.reshape(-1, 3), np.concatenate([f + i * k for i in range(len(P))]), uv, np.repeat(np.clip(Tn, .2, .8), k)); H_ = [("pul:%d" % k, len(d.parts) - 1)]; z, a = np.array(rows).T; Q, N = edge(c, z + .017, a, .0225); H_.append(("pul:%d" % rivets(d, "battal_steel", Q, N, .0042, .0026, 7), len(d.parts) - 1)); print("PUL %d" % len(rows), flush=True)
    a = np.linspace(-END, END, 240); lines = [(high(a) - .006, a), (np.linspace(low(END) + .004, high(END) - .004, 60), np.full(60, END - .6)), (np.linspace(low(END) + .004, high(END) - .004, 60), np.full(60, -END + .6)), (low(a[:112]) + .006, a[:112]), (low(a[128:]) + .006, a[128:]), (np.linspace(low(0) + .01, .965, 24), np.full(24, 3.2)), (np.linspace(low(0) + .01, .965, 24), np.full(24, -3.2))]
    for z, q in lines:
        Q, N = edge(c, z, q, .0125); band(d, "battal_edge", Q, N, .026, .0045, .0010); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]); i = np.searchsorted(L, np.arange(.012, L[-1] - .006, .036)); H_.append(("pul:%d" % rivets(d, "battal_steel", Q[i] + N[i] * .0050, N[i], .0052, .0034, 8), len(d.parts) - 1))
    o, n = c.at(np.array(1.035), np.array(0.), .0290), c.way(np.array(1.035), np.array(0.)); n = n * [0, 1, 1]; n /= np.linalg.norm(n); up = np.cross(n, X); up = up if up[2] > 0 else -up; q = np.linspace(0, 2 * math.pi, 49); w, h = .078 * np.sin(q), np.where(np.cos(q) > 0, .062 * np.sign(np.cos(q)) * np.abs(np.cos(q)) ** .55, -.098 * np.abs(np.cos(q)) ** 1.15); lift = np.array([(1., -.010), (1., 0), (.965, .0042), (.90, .0042), (.87, .0020), (.60, .0105), (.30, .0155), (.02, .0170)])
    P = o + (lift[:, :1] * w)[..., None] * X + (lift[:, :1] * h)[..., None] * up + lift[:, 1][:, None, None] * n; f = grid(P); nr = normals(P.reshape(-1, 3), f); d.add("battal_steel", P.reshape(-1, 3), f if (nr @ n).sum() > 0 else f[:, ::-1], np.stack([(lift[:, :1] * w).ravel(), (lift[:, :1] * h).ravel()], 1) / UVS, .5); H_.append(("plaka", len(d.parts) - 1)); i = np.arange(2, 48, 5); rivets(d, "battal_steel", o + (w[i] * .932)[:, None] * X + (h[i] * .932)[:, None] * up + n * .0044, np.tile(n, (len(i), 1)), .0045, .003, 8); H_.append(("plaka", len(d.parts) - 1)); return H_


SPAN = ((.015, 40), (.07, 62), (.13, 82), (.175, 88), (.205, 74), (.235, 57), (.265, 54), (.30, 59), (.345, 71), (.40, 76), (.48, 70), (.58, 60), (.68, 53), (.78, 46), (.82, 40))
def reach(s): q = np.array(SPAN); return D.cubic(np.asarray(s, float), q[:, 0], q[:, 1])


def mask(d, f):
    """Alınlık: göz çevresi oyuk, ortası sırtlı, burnu sivri, dövülmüş çelik."""
    s0, s1 = lambda v: .030 + .035 * np.abs(2 * v - 1) ** 2, lambda v: .700 + .085 * (1 - np.abs(2 * v - 1) ** 1.6); q = lambda u: .03 + .74 * u
    dents = [(RNG.uniform(.08, .7), RNG.uniform(-45, 45), RNG.uniform(5, 14), RNG.uniform(.0006, .0018)) for _ in range(26)]
    def top(u, v): s, a = q(u), (2 * v - 1) * reach(q(u)); return .0115 + .0065 * np.exp(-(a / 6.) ** 2) * step(.05, .2, s) * step(.80, .6, s) + .0035 * step(.80, 1., np.abs(2 * v - 1)) - sum(k * np.exp(-((s - x) / .016) ** 2 - ((a - y) / w) ** 2) for x, y, w, k in dents)
    drape(d, "horse_steel", f, (s0, s1), (lambda u: -reach(q(u)), lambda u: reach(q(u))), .0070, top, lambda u, v, s, a: np.stack([s * LONG / UVS, np.radians(a) * .13 / UVS], -1), ny=170, na=150, k=5)
    u = np.linspace(.015, .985, 150)
    for m in (-1, 1): y = s0(np.array((1 + m) / 2)) + (s1(np.array((1 + m) / 2)) - s0(np.array((1 + m) / 2))) * u; e = m * reach(q(u)); P, N = edge(f, y, e, .0125); rope(d, "horse_steel", P, N, .0038, 1, close=False, lift=0, seg=7); P, N = edge(f, y, e - m * 7, .0148); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); i = np.searchsorted(L, np.arange(.01, L[-1], .030)); rivets(d, "horse_steel", P[i], N[i], .0046, .0030, 8)
    v = np.linspace(.02, .98, 60)
    for g, w in ((s0, 0.), (s1, 1.)): P, N = edge(f, g(v), (2 * v - 1) * reach(q(np.full(60, w))), .0125); rope(d, "horse_steel", P, N, .0038, 1, close=False, lift=0, seg=7)
    o, n = f.at(np.array(.120), np.array(0.), .0165), f.way(np.array(.120), np.array(0.)); lathe(d, "horse_steel", o, n, [(-.004, .036), (.0025, .036), (.0040, .033), (.0032, .028), (.0040, .024), (.0110, .016), (.0150, .008), (.0165, .0005)], 40)


def bridle(d, W, G, c):
    """Başlık: enselik ve yanak kayışı, burunsalık, boğazlık, gem halkası. Dizgin boynun iki yanından eyerin önüne gelir."""
    t = tree(W, G); N0 = normals(W, G); hold = {}
    for s in (-1, 1):
        for pts, w in (([(374, 84, 0), (371, 104, .075), (362, 132, .130), (346, 165, .150), (332, 205, .135), (322, 238, .105), (314, 258, .085)], .022), ([(371, 104, .075), (381, 140, .120), (391, 180, .115), (393, 212, .060), (390, 224, 0)], .017)): P, N = onto(t, curve([spot(x, y, z * s) for x, y, z in pts]), W, G, 10); band(d, "battal_belt", P, N, w, .0038, .0045)
        ring = spot(311, 262, .088 * s); near = t.find_nearest(ring.tolist()); n = N0[G[near[2]]].mean(0); n /= np.linalg.norm(n); o = np.array(near[0]) + n * .012; a = np.linspace(0, 2 * math.pi, 40, endpoint=False); x = np.cross(n, [0, 0, 1.]); x /= np.linalg.norm(x); y = np.cross(n, x); rope(d, "horse_iron", o + .027 * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y), np.tile(n, (40, 1)), .0040, 1, close=True, lift=0, seg=8); hold[s] = o + np.array([0, -.022, -.012]); P, N = onto(t, curve([spot(x_, y_, z * s) for x_, y_, z in ((268, 208, 0), (277, 214, .070), (295, 226, .105), (318, 238, .100), (334, 247, .060), (340, 251, 0))]), W, G, 10); band(d, "battal_belt", P, N, .021, .0038, .0045)
        for q in (.42, .80): i = int(q * (len(P) - 1)) ; rivets(d, "battal_steel", P[i:i + 1] + N[i:i + 1] * .0080, N[i:i + 1], .0075, .0038, 12)
    way = [hold[1], spot(345, 292, .125), spot(390, 304, .150), spot(440, 290, .175), spot(500, 246, .215), spot(552, 196, .205), spot(582, 158, .115), spot(592, 146, 0)]; way += [p * [-1, 1, 1] for p in way[-2::-1]]; P = curve(way, gap=.006); N = np.stack([np.sign(P[:, 0]) * np.minimum(1, np.abs(P[:, 0]) / .08), 0 * P[:, 0], .25 + 1. * np.exp(-(P[:, 0] / .08) ** 2)], 1); N /= np.linalg.norm(N, axis=1)[:, None]; return P, N


def straps(d, V, F, c):
    """Göğüslüğü boyna ve eyere bağlayan kayışlar."""
    t = tree(V, F)
    for s in (-1, 1):
        o = c.at(np.array(high(END) - .03), np.array(s * (END - 5.)), .016)
        for pts, w in (([o, spot(590, 205, .235 * s), spot(584, 172, .150 * s), spot(584, 148, 0)], .030), ([o, spot(612, 210, .260 * s), spot(634, 186, .215 * s), spot(650, 176, .150 * s)], .026)): P, N = onto(t, curve(pts), V, F, 10); lift = np.interp(np.arange(len(P)), (0, len(P) * .3), (.014, .004))[:, None] if w > .028 else .016; band(d, "battal_belt", P + N * lift, N, w, .0042, .0020)


# ---------- toplam
def tack(folder, look):
    start = time.time(); z = np.load(folder + "/a_beden.npz"); V, F, W, G = z["beden_v"], z["beden_f"], z["bas_v"], z["bas_f"]; b, c, f = shells(V, F, W, G); print("YUZEY %.0f sn" % (time.time() - start), flush=True); d = Dress(); RIG = {}
    def made(name, work, *a): n = len(d.parts); out = work(d, *a); RIG.update({i: name for i in range(n, len(d.parts))}); return out
    made("govde", cloth, b); made("semer", saddle, b); made("deri", girth, b)
    for name, i in made("zirh", scales, c): RIG[i] = name
    made("bas", mask, f); P, N = made("bas", bridle, W, G, c); made("ip", lambda q: band(q, "battal_belt", P, N, .020, .0040, .0)); made("deri", straps, V, F, c); print("KOSUM %d parca, %d yuz %.0f sn" % (len(d.parts), sum(len(p[2]) for p in d.parts), time.time() - start), flush=True)
    d.shade([(V, F), (W, G)], 10, .10); out = {}
    for i, p in enumerate(d.parts): out.update({"v%d" % i: p[1].astype(np.float32), "f%d" % i: p[2].astype(np.int32), "u%d" % i: p[3].astype(np.float32), "t%d" % i: p[4].astype(np.float32), "a%d" % i: p[7].astype(np.float32)})
    np.savez_compressed(folder + "/a_kosum.npz", mat=np.array([p[0] for p in d.parts]), rig=np.array([RIG[i] for i in range(len(d.parts))]), **out); print("GOLGELI %.0f sn" % (time.time() - start), flush=True)
    if look: view(folder, look)


PAINT = {"horse_steel": (.40, .395, .385), "horse_iron": (.16, .155, .15), "horse_ortu": (.03, .06, .16), "battal_thread": (.45, .30, .11), "battal_board": (.20, .11, .055), "battal_hide": (.10, .05, .026), "battal_leather": (.17, .085, .04), "battal_belt": (.13, .06, .028), "battal_edge": (.12, .058, .026), "battal_scale": (.42, .41, .40), "battal_steel": (.52, .52, .51)}


def view(folder, look, views=None, name="kosum"):
    z, k = np.load(folder + "/a_beden.npz"), np.load(folder + "/a_kosum.npz"); names = [q[:-2] for q in z.files if q.endswith("_v")]; t = np.load(folder + "/T_ortu.npy") if os.path.exists(folder + "/T_ortu.npy") else None; extra = [(k["v%d" % i].astype(float), k["f%d" % i], np.outer(.35 + .65 * k["a%d" % i], PAINT[str(m)])) for i, m in enumerate(k["mat"])]
    H.picture(folder, [(z[q + "_v"], z[q + "_f"], H.shade(folder, q, z)) for q in names] + [merged(extra)], look, name, views)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]; look = args[2] if len(args) > 2 else None
    if args[1] == "kosum": tack(args[0], look)
    if args[1] == "bak": view(args[0], look)
