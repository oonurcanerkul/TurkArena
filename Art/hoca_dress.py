"""Hoca kostümünün son dikişi: dik yaka, düğme patı, kuşak, düdük, cübbe kordonu ve astarı, çorap, yemeni, kemik ağırlıkları.
hoca_tailor.py 'hepsi' işiyle çağırır; HocaKostum.glb, kostum_kemik.bin/json ve ten.bin yazar."""
import math

import numpy as np
from mathutils.kdtree import KDTree

from hoca_tailor import COAT_HEM, CY, HEM, Arm, WAIST, mirror
from tailor import *
from tailor_dress import neat

RNG = np.random.default_rng(1284)


def settle(V, F, depth=6, gap=.0009):
    """Kenar düzeltilirken dışarı taşan iç noktaları kenarın içine alır."""
    V = V.copy(); E = edges(F); ring = np.full(len(V), 99); loops = [l for l in rims(F) if len(l) > 20]
    for l in loops: ring[l] = 0
    for _ in range(depth): a = ring[E]; np.minimum.at(ring, E[:, 0], a[:, 1] + 1); np.minimum.at(ring, E[:, 1], a[:, 0] + 1)
    for _ in range(12):
        P, out = np.concatenate([V[l] for l in loops]), np.concatenate([border(V, F, l)[1] for l in loops]); tr = KDTree(len(P)); [tr.insert(p.tolist(), i) for i, p in enumerate(P)]; tr.balance(); some = np.flatnonzero((ring > 0) & (ring <= depth)); near = np.array([tr.find(p)[1] for p in V[some].tolist()]); over = ((V[some] - P[near]) * out[near]).sum(1) + gap * ring[some]; hit = over > 0; V[some[hit]] -= out[near[hit]] * over[hit][:, None]
    print("TASAN son turda %d" % hit.sum(), flush=True); return V


def lay(face, x, z, start=.60):
    """Önden ışınla kumaşın üstündeki noktaları bulur."""
    y = np.zeros(x.shape); last = .2
    for i in np.ndindex(x.shape):
        h = face.ray_cast((float(x[i]), start, float(z[i])), (0, -1, 0), start + .2); last = h[0][1] if h[0] is not None else last; y[i] = last
    return y


def knot(d, c, n, r=.0058, mat="hoca_cord"):
    """Örme düğme."""
    n = n / np.linalg.norm(n); u = np.cross([0, 0, 1.], n); u /= np.linalg.norm(u); v = np.cross(n, u); a, b = np.meshgrid(np.linspace(0, 2 * math.pi, 17), np.linspace(0, math.pi, 11), indexing="ij"); q = r * (1 + .08 * np.sin(a * 4 + b * 5)); G = c + (q * np.sin(b) * np.cos(a))[..., None] * u + (q * np.sin(b) * np.sin(a))[..., None] * v + (q * .85 * np.cos(b))[..., None] * n; W = G.reshape(-1, 3); d.add(mat, W, outward(W, grid(G), c), np.stack([a, b], -1).reshape(-1, 2) * r / UVS, .45)


def weave(U, body):
    """Dokuma yönü: gövdede dik, kolda kol boyunca."""
    arm = Arm(body); e1 = np.array([0, 1., 0]); e2 = np.cross(arm.a, e1)
    def of(F):
        P = U[F]; m = P.mean(1); q = mirror(m); t, far = arm.along(q); sleeve = (q[:, 0] > .205) & (far < .17) & (t > .02) & (m[:, 2] > .86); p = np.stack([np.abs(P[..., 0]), P[..., 1], P[..., 2]], -1); T, _ = arm.along(p.reshape(-1, 3)); T = T.reshape(p.shape[:2]); long = np.where(T < 1, T * arm.la, arm.la + (T - 1) * arm.lb); r = p - arm.p[0]
        near = lambda g: g[:, :1] + (g - g[:, :1] + math.pi) % (2 * math.pi) - math.pi; a = near(np.arctan2(P[..., 0], P[..., 1] - .04)); b = near(np.arctan2(r @ e1, r @ e2)); return np.where(sleeve[:, None, None], np.stack([b * .085, long], -1), np.stack([a * .205, P[..., 2]], -1)) / UVS
    return of


def collar(d, V, F, body):
    """Entarinin dik yakası, düğme patı ve düğmeleri."""
    loop = max((l for l in rims(F) if V[l][:, 2].mean() > 1.3), key=len); P = V[loop]; c = np.array([0, P[:, 1].mean()]); ang = np.arctan2(P[:, 1] - c[1], P[:, 0]); o = np.argsort(ang); a = np.linspace(-math.pi, math.pi, 181); r = np.interp(a, ang[o], np.hypot(P[:, 0], P[:, 1] - c[1])[o], period=2 * math.pi); z = np.interp(a, ang[o], P[o, 2], period=2 * math.pi)
    for q in (r, z):
        for _ in range(40): q[:-1] = .5 * q[:-1] + .25 * (np.roll(q[:-1], 1) + np.roll(q[:-1], -1)); q[-1] = q[0]
    prof = [(.0030, -.010), (.0036, .000), (.0022, .012), (.0002, .0235), (-.0012, .0252), (-.0028, .0236), (-.0014, .010), (-.0010, -.006)]; side = np.cos(a) ** 2; low = 1 - .55 * side; skin = tree(body.v, body.f); neck = np.array([skin.ray_cast((0, c[1], h), (math.cos(b), math.sin(b), 0), .3)[3] or .1 for h, b in zip(z + .025 * low, a)]); lean = np.clip(r - neck - .0075, .002, .034)      # üst kenar boyna bir parmaktan yakın durur
    for _ in range(60): lean[:-1] = .5 * lean[:-1] + .25 * (np.roll(lean[:-1], 1) + np.roll(lean[:-1], -1)); lean[-1] = lean[0]
    G = np.stack([np.stack([(r + dr - lean * max(0, h) / .025 + .0006 * np.sin(a * 9 + h * 300)) * np.cos(a), c[1] + (r + dr - lean * max(0, h) / .025) * np.sin(a), z + h * low + .0010 * np.sin(a * 5)], -1) for dr, h in prof]); W = G.reshape(-1, 3); K = grid(G); mid = np.stack([(r - .0005) * np.cos(a), c[1] + (r - .0005) * np.sin(a), z + .008], -1); K = outward(W, K, np.tile(mid, (len(prof), 1))); run = np.concatenate([[0], np.cumsum([math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(prof[:-1], prof[1:])])]); d.add("hoca_entari", W, K, np.stack(np.broadcast_arrays(run[:, None], a[None] * .085), -1).reshape(-1, 2) / UVS, .52, .30)
    out = np.stack([np.cos(a), np.sin(a), 0 * a], -1); line = np.stack([(r + .0030) * np.cos(a), c[1] + (r + .0030) * np.sin(a), z + .003], -1); p = along(line[:-1], .0060); n = p - [0, c[1], 0]; n[:, 2] = 0; n /= np.linalg.norm(n, axis=1)[:, None]; stitches(d, "hoca_cord", p, p + (np.roll(p, -1, 0) - p) * .6, n, .0006, .5)
    face = tree(V, F); u, w = np.linspace(0, 1, 110), np.linspace(-1, 1, 11); T, X = np.meshgrid(u, w, indexing="ij"); zt = float(np.interp(math.pi / 2, a, z)) + .004; zz = zt - (zt - 1.083) * T; x = .007 + .0125 * X; y = lay(face, x, zz)
    for _ in range(8): y[1:-1] = np.maximum(y[1:-1], .5 * y[1:-1] + .25 * (y[:-2] + y[2:]))
    G = np.stack([x, y + .0006 + .0022 * np.clip((1 - np.abs(X)) / .22, 0, 1) ** .5, zz], -1); W = G.reshape(-1, 3); d.add("hoca_entari", W, outward(W, grid(G), W - [0, .1, 0]), np.stack([x + .3, zz], -1).reshape(-1, 2) / UVS, .57, .12)
    for side in (-1, 1):
        p = G[2:-2:2, 5 + side * 4] + [0, .0006, 0]; stitches(d, "hoca_cord", p[:-1], p[:-1] + (p[1:] - p[:-1]) * .62, np.repeat([[0, 1., .1]], len(p) - 1, 0) / 1.005, .00055, .5)
    for zb in np.arange(zt - .018, 1.105, -.0425):
        i = int(round((zt - zb) / (zt - 1.083) * 109)); q = G[i, 5]; knot(d, q + [0, .0048, 0], np.array([0, 1., .15])); g = np.linspace(0, 1, 22); L = q + np.stack([-.004 - .012 * np.sin(math.pi * g), 0 * g + .0016, .0042 * np.cos(math.pi * g)], -1); rope(d, "hoca_cord", L, np.repeat([[0, 1., 0]], 22, 0), .0011, 2, .006, close=False)


def belt(d, E, EF, CV, CF, body):
    """Geniş kuşak: göbeğin üstüne üç kattan fazla sarılı, ucu önde sarkar; içine kiraz ağacından düdük sokulu."""
    mid = E[EF].mean(1); t, far = Arm(body).along(mirror(mid)); body = EF[(np.abs(mid[:, 0]) < .232) | ((np.abs(mid[:, 0]) < .285) & (mid[:, 2] < .90))]; zs = np.linspace(.92, 1.13, 14); R, T = ring_table([tree(E, body)], zs, lambda z: np.array([0, CY, z]), 120, .33)
    for _ in range(6): T[:] = np.maximum(T, .5 * T + .25 * (np.roll(T, 1, 1) + np.roll(T, -1, 1)))
    for _ in range(4): T[:] = .5 * T + .25 * (np.roll(T, 1, 1) + np.roll(T, -1, 1))
    turns = 3.55; s = np.linspace(0, turns * 2 * math.pi, int(turns * 230)); w = np.linspace(-1, 1, 41); A, W = np.meshgrid(s, w, indexing="ij"); k = A / (2 * math.pi); ang = math.radians(240) + A
    mid = np.interp(k, [0, .7, 1.4, 2.1, 2.8, 3.3, 3.6], [1.056, .990, 1.046, .996, 1.036, 1.008, 1.018]) + .008 * np.sin(ang + 2.1 * k); half = np.interp(k, [0, 1, 2, 3, 3.6], [.040, .043, .041, .044, .036]) + .003 * np.sin(A * 1.7); z = mid + half * W; fold = np.zeros_like(A)
    for n, amp, slow, ph in ((1.7, .0044, .55, .3), (2.9, .0030, .83, 1.9), (4.8, .0015, 1.31, 4.2)): fold += amp * np.abs(np.sin(math.pi * (W * n / 2 + .42 * np.sin(A * slow + ph) + .16 * np.sin(A * slow * 2.7 + 2 * ph)))) ** .65
    r = R(np.clip(z, .921, 1.129), ang) + .0045 + .0042 * k + fold + .0006 * np.sin(A * 31 + W * 7) - .0060 * np.abs(W) ** 7; r = np.where(k > turns - .12, r - .006 * step(turns - .12, turns, k), r); coat = tree(CV, CF); room = np.array([coat.ray_cast((0, CY, q), (math.cos(b), math.sin(b), 0), .5)[3] or 9. for q, b in zip(z.ravel(), ang.ravel())]).reshape(z.shape); r = np.minimum(r, room - .0085)      # cübbenin altında ince kalır
    for _ in range(2): r[1:-1] = .5 * r[1:-1] + .25 * (r[:-2] + r[2:])
    P = np.stack([r * np.cos(ang), CY + r * np.sin(ang), z], -1); Q = P.reshape(-1, 3); d.add("hoca_sash", Q, outward(Q, grid(P), np.stack([0 * z, 0 * z + CY, z], -1).reshape(-1, 3)), np.stack([A * .215 / .18, W * .5 + .5], -1).reshape(-1, 2), .5, .10, .8)
    face = tree(E, body); top = R(np.array([1.0]), np.array([math.radians(74)]))[0] + .024
    for j, (x0, lean, long, wide) in enumerate(((.052, .012, .235, .078), (.036, -.012, .180, .070))):
        u, v = np.linspace(0, 1, 80), np.linspace(-1, 1, 27); U, X = np.meshgrid(u, v, indexing="ij"); x = x0 + lean * U + X * (.55 + .45 * step(0, .5, U)) * wide / 2 + .004 * np.sin(U * 5 + j); zz = 1.002 - long * U; y = lay(face, x, zz)
        for _ in range(14): y[1:-1] = np.maximum(y[1:-1], .5 * y[1:-1] + .25 * (y[:-2] + y[2:])); y[:, 1:-1] = .5 * y[:, 1:-1] + .25 * (y[:, :-2] + y[:, 2:])
        lift = y + .005 + .005 * (1 - j); y = np.maximum(lift, (CY + top) * (1 - step(0, .30, U)) + lift * step(0, .30, U)) + (.0056 * np.cos(X * 6.5 + 1.2 * np.sin(U * 4 + j)) + .0022 * np.sin(X * 13 + U * 6)) * (1 - .45 * U); P = np.stack([x, y, zz], -1); Q = P.reshape(-1, 3); K = outward(Q, grid(P), Q - [0, .1, 0]); uv = np.stack([U * long / .18 + .3 * j, X * .5 + .5], -1).reshape(-1, 2); d.add("hoca_sash", Q, K, uv, .5, .1 + .25 * U.ravel() ** 3, .8); d.add("hoca_sash", Q - normals(Q, K) * .0018, K[:, ::-1], uv, .45, .3, .5)
        for i, m in enumerate(np.linspace(0, 26, 17).astype(int)):                         # saçak
            q = np.linspace(0, 1, 9); L = .034 + RNG.uniform(-.004, .004); line = P[-1, m] + np.stack([RNG.normal(0, .0022) * q ** 2, .002 * np.sin(q * 3 + i) + .001, -L * q], -1); rope(d, "hoca_gold" if (i // 2) % 3 == 0 else "hoca_thread_red", line, np.repeat([[0, 1., 0]], 9, 0), .0020, 2, .012, 5, close=False)
    start = len(d.parts); base = np.array([-.050, 0, 1.030]); base[1] = CY + R(np.array([1.03]), np.array([math.atan2(math.sqrt(.18 ** 2 - .05 ** 2), -.05)]))[0] * .965 + .016; axis = np.array([-.20, .10, 1.]); axis /= np.linalg.norm(axis); e1 = np.cross(axis, [0, 1., 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(e1, axis); s = np.linspace(0, .145, 150); a = np.linspace(0, 2 * math.pi, 41); S, B = np.meshgrid(s, a, indexing="ij")      # düdük
    rad = .0082 + .0010 * step(.10, .145, S) - .0016 * np.exp(-((S - .118) / .003) ** 2) + sum(.0011 * np.exp(-((S - q) / .0016) ** 2) for q in (.086, .092, .112)); hole = sum(np.exp(-(((S - q) / .0030) ** 2 + ((np.abs((B - 1.57 + math.pi) % (2 * math.pi) - math.pi)) / .33) ** 2) ** 2) for q in (.022, .040, .058, .076)); rad = rad - .0042 * hole; G = base + S[..., None] * axis + (rad * np.cos(B))[..., None] * e1 + (rad * np.sin(B))[..., None] * e2; W = G.reshape(-1, 3); d.add("hoca_cherry", W, outward(W, grid(G), (base + S[..., None] * axis).reshape(-1, 3)), np.stack([B * .008, S], -1).reshape(-1, 2) / UVS, (.5 - .4 * hole).ravel(), (.2 + .8 * hole).ravel())
    for at, way in ((0, 0), (-1, 1)): c = G[at].mean(0); W = np.concatenate([c[None] - axis * .003 * way, G[at, :-1]]); n = len(W) - 1; K = np.array([[0, 1 + i, 1 + (i + 1) % n] for i in range(n)]); d.add("hoca_cherry", W, outward(W, K, W - axis * (1 if way else -1)), np.zeros((n + 1, 2)), .2, .8)
    return R, range(start, len(d.parts))


def gown(d, V, F, U, body):
    """Cübbe: kalın kenar, koyu kordon, altın sırma dikiş, koyu astar. Kolda astar yoktur: bükülen dirsekte dışarı taşar, kumaşın içi de aynı renktir."""
    uv = weave(U, body)(F); dust = .55 * step(.50, .24, V[:, 2]); d.add("hoca_coat", V, F, uv, .5, .06 + dust, .36); N = normals(V, F); L = rims(F); edge = np.concatenate([V[l] for l in L]); near = KDTree(len(edge)); [near.insert(p.tolist(), i) for i, p in enumerate(edge)]; near.balance(); far = np.array([near.find(p)[2] for p in V.tolist()]); arm = (np.abs(V[:, 0]) > .24) & (V[:, 2] > .84); keep = (far / np.where(arm, .001, .15))[F].min(1) < 1; W, K, used = compact(V - N * .0050, F[keep]); d.add("hoca_lining", W, K[:, ::-1], uv[keep][:, ::-1], .5, .1 + dust[used], .22)
    for l in L:
        M, out = border(V, F, l); hem(d, "hoca_coat", V, F, l, .0052, .016, .5, .25); P = V[l] - M * .0016 + out * .0012; p = along(P, .0050); i = KDTree(len(l)); [i.insert(q.tolist(), k) for k, q in enumerate(V[l])]; i.balance(); g = np.array([i.find(q.tolist())[1] for q in p]); rope(d, "hoca_cord", p, M[g], .0027, 2, .0125)
        if V[l][:, 2].mean() < .5 or len(l) > 700:                                         # ön ve etek boyunca sırma
            tr = tree(V, F)
            for deep, gap, mat in ((.0125, .0072, "hoca_gold"), (.0185, .0072, "hoca_gold")):
                q = along(V[l], gap); g = np.array([i.find(a.tolist())[1] for a in q]); q, n = inside(V, F, q - out[g] * deep, .0005, tr); stitches(d, mat, q, q + (np.roll(q, -1, 0) - q) * .84, n, .0008)


def slim(V, body):
    """Şalvarın etek altında kalan üst yanı bacağa toplanır: ince entari ona yaslanınca delinmesin."""
    V = V.copy(); a, b = body.bones["thigh_l"], body.bones["calf_l"]; t = np.clip((V[:, 2] - a[2]) / (b[2] - a[2]), -.2, 1); c = a + (b - a) * t[:, None]; c[:, 0] *= np.where(V[:, 0] > 0, 1, -1); r = V[:, :2] - c[:, :2]; far = np.linalg.norm(r, axis=1); most = np.interp(V[:, 2], [.46, .56, .66, .80], [.170, .118, .100, .088]); near = far + (most * np.tanh(far / most) - far) * step(.45, .57, V[:, 2]); V[:, :2] = c[:, :2] + r * (near / np.maximum(far, 1e-6))[:, None]; return V


def feet(d, body, SV, SF):
    """Şalvar paçası, yün çorap, arkası basık yemeni."""
    keep = SV[SF].mean(1)[:, 2] < .80; V, F, used = compact(SV, SF[keep]); V = slim(V, body); side = np.where(V[:, 0] > 0, 1, -1); a = np.arctan2(V[:, 0] - side * .115, V[:, 1]); d.add("hoca_salvar", V, F, np.stack([a * .11, V[:, 2]], 1) / UVS, .5, .1 + .4 * step(.28, .16, V[:, 2]), .34)
    left = body.v[:, 0] > 0; low = (body.v[:, 2] < .25) & left; fv, ff, _ = compact(body.v, body.f[low[body.f].all(1)]); f = Field((.015, -.135, -.04), (.285, .30, .235), .0035); base = f.of(fv, ff, .035); Vs, Fs = carve(*f.skin(blur(base - .0050, 3)), lambda c: c[:, 2] < .185, 200); rib = np.arctan2(Vs[:, 0] - .126, Vs[:, 1] - .005); Vs = Vs + normals(Vs, Fs) * (.0009 * np.sin(rib * 26) * step(.085, .11, Vs[:, 2]) + .0008 * np.sin(Vs[:, 2] * 210 + rib * 2) * step(.05, .08, Vs[:, 2]))[:, None]
    ball, heel, toe = body.bones["ball_l"], fv[:, 1].min(), fv[fv[:, 2] < .05][:, 1].max(); Vc, Fc = f.skin(blur(base - .0085, 5)); lip = lambda y: ramp(y, (heel - .03, .026), (heel + .05, .028), (heel + .10, .038), (.055, .045), (.080, .066), (.098, .5)); Vc, Fc = carve(Vc, Fc, lambda c: c[:, 2] < lip(c[:, 1]), 200); Vc = smooth(even(Vc, Fc, rims(Fc), 14), edges(Fc), 4)
    def bend(V, amount=1.):
        V = V.copy(); q = np.clip((V[:, 1] - ball[1]) / (toe - ball[1]), 0, 1.3); cx = ball[0] + .010; V[:, 0] = cx + (V[:, 0] - cx) * (1 - .46 * amount * q ** 2); V[:, 1] += .024 * amount * q ** 3; V[:, 2] = np.maximum(V[:, 2], -.0050) + .024 * amount * q ** 2.8; return V
    Vc = Vc + normals(Vc, Fc) * (.0007 * np.sin(Vc[:, 1] * 150 + 3 * np.sin(Vc[:, 0] * 90)) * step(.02, .05, Vc[:, 2]) + .0012 * np.exp(-((Vc[:, 1] - ball[1]) / .02) ** 2) * np.sin(Vc[:, 1] * 420) * step(.02, .045, Vc[:, 2]))[:, None]; Vc = bend(Vc); Vs = bend(Vs, .95); start = len(d.parts)
    for m in (np.array([1., 1, 1]), np.array([-1., 1, 1])):
        flip = (lambda F: F) if m[0] > 0 else (lambda F: F[:, ::-1]); d.add("hoca_sock", Vs * m, flip(Fs), np.stack([Vs[:, 0] + Vs[:, 1] * .5, Vs[:, 2] + Vs[:, 1] * .5], 1) / UVS, .5, np.clip(.15 + 3 * (.06 - Vs[:, 2]), 0, .7), .30); W, G = Vc * m, flip(Fc); d.add("hoca_leather", W, G, np.stack([Vc[:, 0] + .8 * Vc[:, 2], Vc[:, 1]], 1) / UVS, .5, np.clip(.2 + 9 * (.03 - Vc[:, 2]), 0, 1), .6)
        for l in rims(G)[:1]:
            hem(d, "hoca_leather", W, G, l, .0034, .010, .42, .4); M, out = border(W, G, l); p = along(W[l], .0040); g = [np.linalg.norm(W[l] - u, axis=1).argmin() for u in p]; q = p - out[g] * .0055 + M[g] * .0006; stitches(d, "hoca_gold", q, q + (np.roll(q, -1, 0) - q) * .6, M[g], .0007)
        c = np.array([ball[0] - .008, .055]); R, _ = ring_table([tree(Vc, Fc)], np.array([.0035, .0050, .0065]), lambda z: np.array([c[0], c[1], z]), 120, .20); a = np.linspace(0, 2 * math.pi, 240, endpoint=False); r = R(np.full(240, .005), a)                                        # köselenin dikişli kenarı
        for _ in range(5): r = .5 * r + .25 * (np.roll(r, 1) + np.roll(r, -1))
        q = np.clip((c[1] + r * np.sin(a) - ball[1]) / (toe - ball[1]), 0, 1.4); P = np.stack([c[0] + (r + .0018) * np.cos(a), c[1] + (r + .0018) * np.sin(a), .0012 + .022 * q ** 2.8], -1) * m; rope(d, "hoca_sole", P, np.stack([np.cos(a), np.sin(a), 0 * a], -1) * m, .0042, 1, seg=8, lift=0, tone=.45)
    return range(start, len(d.parts))


def pairs(lv, ls, lt):
    """Çokgenlerin kenarları: komşu nokta çiftleri."""
    E = np.concatenate([np.stack([lv[ls[lt > k] + k], lv[ls[lt > k] + (k + 1) % lt[lt > k]]], 1) for k in range(lt.max())]); return np.unique(np.sort(E, 1), axis=0)


def large(E, n, least=9000):
    """Büyük kumaş yüzeyleri: en az `least` noktalı bağlı parçalar. Kol ağzı, kenar kıvrımı, kordon ve düğme küçük parçalardır."""
    top = np.arange(n)
    while True:
        a, b = top[E[:, 0]], top[E[:, 1]]
        if (a == b).all(): return np.bincount(top, minlength=n)[top] >= least
        low = np.minimum(a, b); np.minimum.at(top, a, low); np.minimum.at(top, b, low); top = top[top[top]]


def sleeves(P, N, E, arm, coat, robe):
    """Büyük yüzeylerde kol mu gövde mi: kolun kumaşı kol ekseninden dışarı, gövdenin yanı koldan yana bakar (bol kol belin yanına yakın durur, uzaklık yetmez).
    Döner: kol, tutuş (dikişte 0, kola tam bağlandığı yerde 1; yarasa kolun altında geçiş uzundur)."""
    x = np.abs(P[:, 0]); cloth = coat | robe; back = coat & (x < .10) & (P[:, 1] < -.08) & (P[:, 2] > 1.05) & (P[:, 2] < 1.30); N = N * -np.sign(N[back, 1].mean()); s, far = arm.along(mirror(P)); side = np.where(cloth, arm.along(mirror(P + N * .01))[1] - far, 0.) * 100; E = E[cloth[E].all(1)]; deg = np.maximum(1, np.bincount(E.ravel(), minlength=len(P)))
    mean = lambda v: (np.bincount(E[:, 0], v[E[:, 1]], len(P)) + np.bincount(E[:, 1], v[E[:, 0]], len(P))) / deg
    for _ in range(40): side = .5 * side + .5 * mean(side)
    sleeve = (x > .20) & (far < .17) & (P[:, 2] > .86) & (s > .02) & cloth & (side > 0); long = np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1); away = np.where(sleeve, 9., 0.)
    for _ in range(80): np.minimum.at(away, E[:, 0], away[E[:, 1]] + long); np.minimum.at(away, E[:, 1], away[E[:, 0]] + long)
    print("KOL %d nokta" % sleeve.sum(), flush=True); return sleeve, np.where(sleeve, step(0, 1, away / (.06 + .17 * step(1.30, 1.12, P[:, 2]))), 0.)


def spread(P, E, wi, ww, much, count, times):
    """Kemik ağırlıklarını kumaş boyunca yayar: etek iki bacak arasında, omuz başı kolla gövde arasında yumuşak geçer. Kıyıdaki komşular yerinde durur, yalnız yön verir."""
    on = much > .01; rim = on.copy(); rim[E[on[E[:, 0]], 1]] = True; rim[E[on[E[:, 1]], 0]] = True; sel = np.flatnonzero(rim); back = np.full(len(P), -1); back[sel] = np.arange(len(sel)); E = back[E]; E = E[(E >= 0).all(1)]; E = np.concatenate([E, E[:, ::-1]]); E = E[np.argsort(E[:, 0], kind="stable")]; at = np.searchsorted(E[:, 0], np.arange(len(sel))); order = np.arange(len(E)) - at[E[:, 0]]; good = order < 8; E, order = E[good], order[good]
    near = np.tile(np.arange(len(sel))[:, None], (1, 8)); on = np.zeros((len(sel), 8), np.float32); near[E[:, 0], order] = E[:, 1]; on[E[:, 0], order] = 1; on /= np.maximum(1, on.sum(1))[:, None]; full = np.zeros((len(sel), count), np.float32); np.put_along_axis(full, wi[sel].astype(int), ww[sel], 1); used = np.flatnonzero(full.max(0) > .002); w = full[:, used]; k = (much[sel] * (on.sum(1) > 0))[:, None].astype(np.float32)
    for _ in range(times): w += (np.einsum("ij,ijk->ik", on, w[near]) - w) * k
    top = np.argpartition(-w, min(8, w.shape[1] - 1), 1)[:, :8]; v = np.take_along_axis(w, top, 1); full = np.zeros((len(sel), 8), np.float32); full[:, :v.shape[1]] = v; ids = np.zeros((len(sel), 8), np.uint16); ids[:, :v.shape[1]] = used[top]; ww[sel] = full / full.sum(1)[:, None]; wi[sel] = ids; print("YAYMA %d nokta, %d kemik" % (len(sel), len(used)), flush=True)


def blend(count, *sets):
    """Ağırlık takımlarını paylarıyla toplar: (kemikler, ağırlıklar, pay). En büyük sekizi kalır."""
    out = []
    for a in range(0, len(sets[0][0]), 16000):
        full = np.zeros((len(sets[0][0][a:a + 16000]), count), np.float32)
        for ids, w, share in sets: ids, w = ids[a:a + 16000].astype(int), w[a:a + 16000] * share[a:a + 16000, None]; np.add.at(full, (np.arange(len(ids))[:, None].repeat(ids.shape[1], 1), ids), w)
        top = np.argpartition(-full, 8, 1)[:, :8]; v = np.take_along_axis(full, top, 1); out.append((top, v / v.sum(1)[:, None]))
    return np.concatenate([o[0] for o in out]), np.concatenate([o[1] for o in out])

# ---------- etek kemikleri: oyunda kumaş gibi salınır (Source/TurkArena/ArenaRobeInstance)
LEVEL = (.95, .81, .67, .53, .39, .245)                                                     # zincirdeki kemiklerin yüksekliği; sonuncusu yalnız uç işareti
RINGS = {"etek": [90 + k * 360 / 14 for k in range(14)], "cubbe": [118 + k * 304 / 14 for k in range(15)]}      # entari kapalı halka, cübbe önü açık
SPAN = 304                                                                                 # cübbe halkasının açıklığı, derece


def chains(E, EF, C, CF):
    """Zincir kemikleri: (ad, üst kemik, yer). Yarıçap kumaştan ölçülür."""
    out = []
    for name, (tr, low, spare) in {"etek": (tree(E, EF), HEM + .02, None), "cubbe": (tree(C, CF), COAT_HEM + .012, tree(E, EF))}.items():
        for i, deg in enumerate(RINGS[name]):
            d = np.array([math.cos(math.radians(deg)), math.sin(math.radians(deg)), 0]); r = []
            for z in LEVEL:
                got = tr.ray_cast((0, CY, max(z, low)), d.tolist(), .6)[3]
                if got is None and spare: got = spare.ray_cast((0, CY, max(z, HEM + .02)), d.tolist(), .6)[3]; got = got + .035 if got else None
                r.append(got or (r[-1] if r else .22))
            r = np.array(r); r[1:-1] = .5 * r[1:-1] + .25 * (r[:-2] + r[2:])
            for j, z in enumerate(LEVEL): out.append(("%s_%02d_%d" % (name, i, j), "pelvis" if j == 0 else "%s_%02d_%d" % (name, i, j - 1), np.array([0, CY, z]) + d * r[j]))
    return out


def ride(P, ring, first, pelvis):
    """Etek noktasının zincir ağırlıkları: yanındaki iki zincir, her birinde iki kemik. Zincirin üstünde kalan bel kalçayla gider."""
    n = len(RINGS[ring]); wide = 360 / n if ring == "etek" else SPAN / (n - 1); a = (np.degrees(np.arctan2(P[:, 1] - CY, P[:, 0])) - RINGS[ring][0]) % 360
    if ring == "cubbe": a = np.where(a > (360 + SPAN) / 2, 0, np.minimum(a, SPAN - 1e-6))
    u = a / wide; i = u.astype(int); f = u - i; k = (i + 1) % n if ring == "etek" else np.minimum(i + 1, n - 1); L = np.array(LEVEL); j = np.clip(np.searchsorted(-L, -P[:, 2], "right") - 1, 0, 4); s = np.clip((L[j] - P[:, 2]) / (L[j] - L[j + 1]), 0, 1); other = np.where(s < .5, j - 1, np.minimum(j + 1, 4)); g = np.where(s < .5, .5 - s, np.where(j < 4, s - .5, 0.)); g = np.where(P[:, 2] > L[0], np.minimum(1, .5 + (P[:, 2] - L[0]) * 10), g)
    at = lambda c, q: np.where(q < 0, pelvis, first + c * 6 + np.maximum(q, 0)); return np.stack([at(i, j), at(k, j), at(i, other), at(k, other)], 1), np.stack([(1 - f) * (1 - g), f * (1 - g), (1 - f) * g, f * g], 1)


def weigh(body, ob, folder, rigid, links):
    """Kemik ağırlıkları. Gövdenin kumaşı gövdeye, kolunki kola uyar; bol kolun altı dikişten bileğe doğru yavaş geçer, kol kalkınca cübbenin yanı yerinde durur. Şalvarın ağı iki bacağın arasında gerilir. Belden aşağısı zincir kemiklerinindir; kuşak, entari ve cübbe belde aynı ağırlığı taşır."""
    start = time.time(); me = ob.data; n = len(me.vertices); P = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3).astype(float) * [1, -1, 1]; N = np.empty(n * 3, np.float32); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3).astype(float) * [1, -1, 1]
    m = len(me.polygons); mi, ls, lt = (np.empty(m, np.int32) for _ in range(3)); me.polygons.foreach_get("material_index", mi); me.polygons.foreach_get("loop_start", ls); me.polygons.foreach_get("loop_total", lt); lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv); mat = np.zeros(n, int); mat[lv] = np.repeat(mi, lt); names = [q.name for q in me.materials]; of = lambda *k: np.isin(mat, [names.index(q) for q in k if q in names])
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.fbx_import(filepath=folder + "/body.fbx"); src = next(o for o in bpy.data.objects if o.type == "MESH"); bones = [g.name for g in src.vertex_groups]; W = np.zeros((len(body.v), len(bones)), np.float32)
    for v in src.data.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    W /= np.maximum(1e-6, W.sum(1))[:, None]; arm = Arm(body); q = body.v; t, _ = arm.along(mirror(q)); hand = (np.abs(q[:, 0]) > .30) & (t > 1.7); limb = (t > .05) & (np.abs(q[:, 0]) > .165); pick = np.random.default_rng(3).random(len(q)) < .30

    def tree_of(rows, at):
        tr = KDTree(len(rows)); [tr.insert(at[i].tolist(), int(i)) for i in rows]; tr.balance(); return tr
    trees = {k: tree_of(np.flatnonzero(pick & on), q) for k, on in {"govde": ~limb & (q[:, 2] > .78), "kol": limb & ~hand & (q[:, 2] > .85), "etek": (np.abs(q[:, 0]) < .30) & (q[:, 2] < 1.12) & ~hand, "ayak": q[:, 2] < .32}.items()}

    def near(k, rows, K=48):
        ids, dist = np.empty((len(rows), K), np.int64), np.empty((len(rows), K)); find = trees[k].find_n; out = []
        for r, p in enumerate(P[rows].tolist()): got = find(p, K); ids[r] = [g[1] for g in got]; dist[r] = [g[2] for g in got]
        d0 = dist[:, :1]; g = np.exp(-((dist - d0) / np.maximum(.012, .60 * d0)) ** 2); g /= g.sum(1)[:, None]
        for a in range(0, len(rows), 8000): w = np.einsum("ij,ijk->ik", g[a:a + 8000], W[ids[a:a + 8000]]); top = np.argpartition(-w, 8, 1)[:, :8]; v = np.take_along_axis(w, top, 1); out.append((top, v / v.sum(1)[:, None]))
        return np.concatenate([o[0] for o in out]), np.concatenate([o[1] for o in out])

    E = pairs(lv, ls, lt); x, z = np.abs(P[:, 0]), P[:, 2]; big = large(E, n); coat, robe = big & of("hoca_coat"), big & of("hoca_entari"); sleeve, grip = sleeves(P, N, E, arm, coat, robe); shoe = of("hoca_sock", "hoca_leather", "hoca_sole") | (of("hoca_gold") & (z < .10)); on_coat, on_robe = tree_of(np.flatnonzero(coat), P), tree_of(np.flatnonzero(robe), P); like = np.full(n, -1)             # like: ağırlığını aynen alacağı nokta
    for i in np.flatnonzero((of("hoca_coat") & ~big) | of("hoca_lining")): like[i] = on_coat.find(P[i].tolist())[1]
    for i in np.flatnonzero(of("hoca_cord", "hoca_gold") & ~shoe):
        _, j, d = on_coat.find(P[i].tolist())
        if d < .016: like[i] = j
        elif z[i] > 1.02: like[i] = on_robe.find(P[i].tolist())[1]
    for i in np.flatnonzero(of("hoca_entari") & ~big & (z < 1.05)): like[i] = on_robe.find(P[i].tolist())[1]
    own = like < 0; use = np.where(sleeve, "kol", np.where(z > 1.0, "govde", "etek")); use = np.where(shoe, "ayak", use); use = np.where(of("hoca_sash", "hoca_thread_red", "hoca_cherry"), "etek", use); wi, ww = np.zeros((n, 8), np.uint16), np.zeros((n, 8), np.float32); count = len(bones)
    for k in trees:
        rows = np.flatnonzero((use == k) & own)
        if len(rows): wi[rows], ww[rows] = near(k, rows)
    rows = np.flatnonzero(sleeve & (grip < 1)); ti, tw = near("govde", rows); wi[rows], ww[rows] = blend(count, (wi[rows], ww[rows], grip[rows]), (ti, tw, 1 - grip[rows])); print("AGIRLIK %.0f sn" % (time.time() - start), flush=True)
    pit = np.array([.185, -.01, 1.27]); arm_far = np.linalg.norm(np.stack([x, P[:, 1], z], 1) - pit, axis=1); much = np.where(coat | robe, np.maximum(.80 * step(1.02, .94, z) * step(.80, .88, z) * (~sleeve), .85 * step(.20, .10, arm_far) * np.where(sleeve, 1, step(1.20, 1.28, z))), 0.); much = np.where(sleeve, np.maximum(much, .6 * step(1.05, .75, grip)), much); spread(P, E, wi, ww, much, count, 60); spread(P, E, wi, ww, np.where(of("hoca_salvar"), .95 * step(.150, .085, x) * step(.20, .32, z), 0.), count, 260); arms = [i for i, b in enumerate(bones) if b.startswith(("clavicle", "upperarm", "lowerarm"))]; rows = np.flatnonzero(own & (z > 1.32) & (x < .17)); share = np.isin(wi[rows], arms) * ww[rows]; take = share * (step(.17, .11, x[rows]) * step(1.32, 1.39, z[rows]))[:, None]; wi[rows], ww[rows] = blend(count, (wi[rows], ww[rows] - take, np.ones(len(rows))), (np.full((len(rows), 1), bones.index("spine_04")), take.sum(1)[:, None], np.ones(len(rows))))          # yaka kolla açılmaz, göğüsle gider
    names_ = bones + [q[0] for q in links]; pelvis = bones.index("pelvis"); keep = 1 - (1 - step(.90, 1.10, z)) * (1 - grip); keep = np.where(shoe | (z < .14) | of("hoca_salvar"), 1., keep); front = of("hoca_sash") & (P[:, 1] > .12) & (x < .12); skirt = own & (of("hoca_entari", "hoca_thread_red", "hoca_cord", "hoca_gold") | front) & ~shoe; tight = own & ((of("hoca_sash") & ~front) | of("hoca_cherry"))
    for ring, sel in (("etek", skirt & (keep < 1)), ("cubbe", coat & (keep < 1)), ("kusak", tight & (keep < 1))):
        rows = np.flatnonzero(sel); ci, cw = ride(P[rows], ring, names_.index(ring + "_00_0"), pelvis) if ring != "kusak" else (np.full((len(rows), 1), pelvis), np.ones((len(rows), 1))); wi[rows], ww[rows] = blend(len(names_), (wi[rows], ww[rows], keep[rows]), (ci, cw, 1 - keep[rows])); print("ZINCIR %s %d nokta" % (ring, len(rows)), flush=True)
    for lo, hi in rigid:                                                                       # eğilmeyen parça tek dönüşümle gider
        sel = ((P >= lo - .0005) & (P <= hi + .0005)).all(1) & of("hoca_cherry"); dense = np.zeros(len(names_)); np.add.at(dense, wi[sel].ravel(), ww[sel].ravel()); top = np.argsort(-dense)[:8]; wi[sel] = top; ww[sel] = dense[top] / dense[top].sum()
    rows = np.flatnonzero(~own); wi[rows], ww[rows] = wi[like[rows]], ww[like[rows]]; bones = names_
    with open(folder + "/kostum_kemik.bin", "wb") as f: f.write(np.uint32(n).tobytes()); f.write((P * 100).astype(np.float32).tobytes()); f.write(wi.tobytes()); f.write(ww.tobytes())
    json.dump({"bones": bones, "chains": [[a, b, (c * 100).round(4).tolist()] for a, b, c in links]}, open(folder + "/kostum_kemik.json", "w")); C = body.v[body.f].mean(1); t, _ = arm.along(mirror(C)); gone = ~((t > 1.72) & (np.abs(C[:, 0]) > .30))                  # yalnız eller ve bilek görünür
    with open(folder + "/ten.bin", "wb") as f: f.write(np.uint32(gone.sum()).tobytes()); f.write((C[gone] * 100).astype(np.float32).tobytes())
    print("KEMIK %d nokta, %d kemik; gizlenen ten %d / %d ucgen, %.0f sn" % (n, len(bones), gone.sum(), len(gone), time.time() - start), flush=True)

def shown(V, F, over, OF, reach=.12):
    """Üstteki kumaşın altında hiçbir yerden görünmeyen ve görünen yere reach metreden uzak kalan üçgenler dikilmez, yoksa hareket ederken delik gibi dışarı çıkarlar."""
    k = np.arange(44) + .5; z = 1 - 2 * k / 44; a = math.pi * (1 + 5 ** .5) * k; D = np.stack([np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z], 1); D = D[D[:, 2] > -.35]; tr = tree(np.concatenate([V, over]), np.concatenate([F, OF + len(V)])); C = V[F].mean(1); N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.maximum(1e-12, np.linalg.norm(N, axis=1))[:, None]; some = np.arange(0, len(F), 3); seen = []
    for i in some:
        n, p = N[i], C[i]
        if any(tr.ray_cast(p + n * .0008, d, 3.)[0] is None for d in D[D @ n > .05]): seen.append(i)
    near = KDTree(len(seen)); [near.insert(C[i].tolist(), j) for j, i in enumerate(seen)]; near.balance(); keep = np.array([near.find(p)[2] for p in C.tolist()]) < reach
    return keep, len(seen) / len(some)


def whole(V, F, keep, least=30.):
    """least cm2den küçük kopuk parçaları atar: kendi başına bir kemiğe bağlanıp havada uçarlar."""
    G = F[keep]; root = np.arange(len(V))
    while True:
        new = root.copy(); np.minimum.at(new, G.ravel(), np.repeat(root[G].min(1), G.shape[1])); new = new[new]
        if (new == root).all(): break
        root = new
    area = sum(np.linalg.norm(np.cross(V[G[:, j]] - V[G[:, 0]], V[G[:, j + 1]] - V[G[:, 0]]), axis=1) for j in range(1, G.shape[1] - 1)) * 5e3; size = np.bincount(root[G[:, 0]], area, len(V)); out = keep.copy(); out[np.flatnonzero(keep)[size[root[G[:, 0]]] < least]] = False; return out


def reweigh(body, folder):
    """Dikilmiş kostümün (kostum.blend) yalnız kemik ağırlıklarını yeniler."""
    bpy.ops.wm.open_mainfile(filepath=folder + "/kostum.blend"); d = json.load(open(folder + "/kostum_dikis.json")); weigh(body, next(o for o in bpy.data.objects if o.type == "MESH"), folder, [(np.array(a), np.array(b)) for a, b in d["rigid"]], [(a, b, np.array(c)) for a, b, c in d["links"]])


def dress(body, folder, prev=None):
    start = time.time(); d = Dress(); e, c, s = (np.load(folder + "/k_%s.npz" % n) for n in ("entari", "cubbe", "salvar")); EV, EF, EU, CV, CF, CU = e["v"], e["f"], e["u"], c["v"], c["f"], c["u"]; CV, EV = settle(neat(CV, CF), CF), settle(neat(EV, EF), EF); EV, under = tuck(EV, CV, CF); EV = np.where((under > .012)[:, None], smooth(EV, edges(EF), 2), EV); print("ALTA %.0f sn" % (time.time() - start), flush=True)
    mid = EV[EF].mean(1); t, _ = Arm(body).along(mirror(mid)); cuff = (t > 1.55) & (np.abs(mid[:, 0]) > .30); seen, share = shown(EV, EF, CV, CF); old = (under[EF].min(1) < .11) | cuff; keep = whole(EV, EF, old & (seen | cuff)); print("ENTARI %d ucgenden %d dikildi (once %d), gorunen %.2f, %.0f sn" % (len(EF), keep.sum(), old.sum(), share, time.time() - start), flush=True); V, F, used = compact(EV, EF[keep]); d.add("hoca_entari", V, F, weave(EU, body)(EF)[keep], .5, .06 + .35 * step(.55, .34, V[:, 2]) + .25 * step(1.36, 1.43, V[:, 2]), .36)
    for l in rims(EF):
        if EV[l][:, 2].mean() < 1.3: hem(d, "hoca_entari", EV, EF, l, .0020, .014, .5, .3)
    collar(d, EV, EF, body); _, stick = belt(d, EV, EF, CV, CF, body); rigid = [(np.concatenate([d.parts[i][1] for i in stick]).min(0), np.concatenate([d.parts[i][1] for i in stick]).max(0))]; gown(d, CV, CF, CU, body); feet(d, body, s["v"], s["f"]); print("DIKIS %.0f sn" % (time.time() - start), flush=True)
    d.shade([(body.av, body.af)], rays=10); ob = d.export("HocaKostum", folder); links = chains(EV, EF, CV, CF); ob.name = "HocaKostum"; json.dump(dict(rigid=[[a.tolist(), b.tolist()] for a, b in rigid], links=[[a, b, c.tolist()] for a, b, c in links]), open(folder + "/kostum_dikis.json", "w")); bpy.ops.wm.save_as_mainfile(filepath=folder + "/kostum.blend", compress=False); weigh(body, ob, folder, rigid, links)
    if prev:
        color = {"hoca_entari": (.82, .74, .58), "hoca_coat": (.24, .28, .11), "hoca_lining": (.20, .12, .07), "hoca_sash": (.55, .16, .07), "hoca_cord": (.15, .11, .06), "hoca_gold": (.72, .50, .16), "hoca_salvar": (.24, .15, .09), "hoca_sock": (.62, .55, .42), "hoca_leather": (.30, .14, .07), "hoca_sole": (.14, .09, .06), "hoca_cherry": (.42, .16, .07), "hoca_thread_red": (.5, .12, .06)}
        parts = [(body.av, body.af, (.75, .52, .40))] + [(p[1], p[2], color.get(p[0], (.5, .5, .5))) for p in d.parts]; preview(parts, prev + "/on_tam", ((0, 0), (180, 0), (90, 0), (-35, 8)), (0, .02, .86), 1.80, (640, 1180)); preview(parts, prev + "/on_yakin", ((18, 4), (-25, 4)), (0, .05, 1.16), .66, (900, 900)); preview(parts, prev + "/on_ayak", ((35, 14), (-40, 10)), (0, .03, .20), .62, (900, 900))
