"""Attila kostümünün son dikişi: demir ve kemik pullar, altın tokalı kemer, kemik plakalı kolluk, çapraz kayışlı binici çizmesi, kurt postu, kemik ağırlıkları.
attila_tailor.py 'hepsi' işiyle çağırır; AttilaKostum.glb, kostum_kemik.bin/json, ten.bin ve kürkün ekileceği yüzeyi (k_kurk.npz) yazar.
Hesaplar Battal'ın boyunda yapılır, dosyalara yazılırken K'ya bölünür."""
import math

import numpy as np
from mathutils.kdtree import KDTree

import battal_dress as bd
import hoca_dress as hd
import hoca_tailor
from attila_tailor import ARM_HEM, CY, HEM, K, WAIST, Arm, mirror
from battal_dress import contour, parts_of, solve, strap, stud
from hoca_dress import blend, chains, large, pairs, ride, settle, shown, sleeves, spread, weave, whole
from tailor import *
from tailor_dress import neat

hd.CY, hd.HEM, hd.COAT_HEM = CY, HEM, ARM_HEM; hoca_tailor.CY = CY
hd.LEVEL = (1.025, .925, .825, .725, .635, .545)                                           # etek zincirinin yükseklikleri; sonuncusu uç işareti
hd.RINGS = {"etek": [90 + k * 360 / 14 for k in range(14)], "cubbe": [94 + k * 352 / 14 for k in range(15)]}; hd.SPAN = 352
RNG = np.random.default_rng(453)
WIDE, ROW, LONG = .0385, .0420, .0590                                                      # pulun eni, sıra aralığı, boyu
BONE = (1.205, .835)                                                                       # kemik pul sıralarının yüksekliği: biri göğüste, biri etekte
NAMES = {"robe": "wool", "brass": "gold"}


# ---------- pullar
def scale_shape(bone):
    """Tek pul: üstü düz, altı yuvarlak. Demir ince ve düz, kemik kalın ve bombeli. (nokta, yüz, ton, kir)"""
    m, u, v = 9, np.linspace(-1, 1, 9), np.array([0, .25, .45, .62, .76, .88, .96, 1.]); U, W = np.meshgrid(u, v, indexing="ij"); q = .62 if bone else .50; y = W * (1 - q * (1 - np.sqrt(np.clip(1 - .93 * U ** 2, 0, 1))) * .60); half = 1 - (.05 if bone else .02) * step(.5, 1, W)
    lift = (.0052 * (1 - np.abs(U) ** 2.6) - .0008 * np.exp(-(U / .12) ** 2) if bone else .0026 * (1 - U ** 2) + .0010 * step(.62, .92, np.maximum(np.abs(U), W)) * step(1.02, .97, np.maximum(np.abs(U), W))) - .0010 * step(.93, 1., W); P = np.stack([U * half * WIDE * .515, y * LONG, lift], -1)
    I = np.arange(m * 8).reshape(m, 8); F = grid(P); edge = np.concatenate([I[0, :-1], I[:-1, -1], I[-1, :0:-1]]); edge = np.append(edge, I[-1, 0]); low = P.reshape(-1, 3)[edge] - [0, 0, .0034 if bone else .0022]; low[:, :2] *= .985; k = m * 8 + np.arange(len(edge)); G = np.stack([edge[:-1], edge[1:], k[1:], k[:-1]], 1); V = np.concatenate([P.reshape(-1, 3), low]); n0 = len(F); nr = normals(V, F)
    F = F if nr[:m * 8, 2].mean() > 0 else F[:, ::-1]; c = np.cross(V[G[:, 1]] - V[G[:, 0]], V[G[:, 3]] - V[G[:, 0]]); mid = V[G].mean(1) - [0, LONG * .5, 0]; G = G if (c[:, :2] * mid[:, :2]).sum() > 0 else G[:, ::-1]; w = np.concatenate([W.ravel(), W.ravel()[edge]]); a = np.concatenate([np.abs(U).ravel(), np.ones(len(edge))])
    return V, np.concatenate([F, G]), .42 + .20 * step(.60, .97, w) + .14 * (a > .95), .50 - .34 * step(.35, .8, w) + .16 * (a > .95)


def scales(d, V, F, over):
    """Pul sıraları: her sıra zırhın yüzeyinde yatay döner, kenarda yarım pulla biter. BONE yüksekliğine en yakın sıra kemiktir. over: postun yüzeyi; altında kalan pul dikilmez."""
    N = normals(V, F); D = np.broadcast_to([0, 0, -1.], V.shape) - N * -N[:, 2:]; D = smooth(D, edges(F), 20); D -= N * (D * N).sum(1)[:, None]; D /= np.maximum(1e-9, np.linalg.norm(D, axis=1))[:, None]; h = solve(V, F, D); tr = tree(V, F); rim = np.concatenate([V[l] for l in rims(F)]); neck = rim[(rim[:, 2] > 1.45) & (np.abs(rim[:, 0]) < .125)]; rows = []; post = tree(*over); brim = np.concatenate([over[0][l] for l in rims(over[1])])
    def hidden(q): got = post.find_nearest(q.tolist(), .06); return got[0] is not None and np.linalg.norm(brim - np.array(got[0]), axis=1).min() > .030
    low = np.median(h[V[:, 2] < ARM_HEM + .012]); levels = np.arange(low - .010 - LONG, h.min() + .012, -ROW)[::-1]
    for k, level in enumerate(levels):
        row = []
        for line, closed in contour(V, F, h, level):
            L = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
            if L < WIDE * 1.3: continue
            if closed: line = np.roll(line, -int(np.argmin(line[:, 1] + 3 * np.abs(line[:, 0]))), 0); line = np.concatenate([line, line[:1]]); L = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
            g = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
            if closed: m = round(L / WIDE); w = L / m; at = (np.arange(m) + .5 * (k % 2)) * w; size = np.ones(m)
            else:
                m = max(1, round((L - .021) / WIDE)); w = (L - .021) / m; at = .0105 + (np.arange(m) + .5) * w; size = np.ones(m)
                if k % 2: at, size = .0105 + np.concatenate([[.25], np.arange(1, m), [m - .25]]) * w, np.concatenate([[.5], np.ones(m - 1), [.5]])
            p = np.stack([np.interp(at, g, line[:, j]) for j in range(3)], 1); row += [(q, z * w / WIDE) for q, z in zip(p, size)]
        row = [q for q in row if np.linalg.norm(neck - q[0], axis=1).min() > .014 and not abs(q[0][2] - LONG * .5 - WAIST) < .008 and not hidden(q[0] - [0, 0, LONG * .6])]
        if row: rows.append((np.mean([q[0][2] for q in row]) - LONG * .55, row))
    pale = {int(np.argmin([abs(r[0] - b) for r in rows])) for b in BONE}; total = 0
    for bone in (False, True):
        place = [q for i, r in enumerate(rows) if (i in pale) == bone for q in r[1]]; S, SF, tone, dirt = scale_shape(bone); P = np.array([q[0] for q in place]); C, n = inside(V, F, P, 0., tr); T = F[[tr.find_nearest(p)[2] for p in P.tolist()]]; down = D[T].mean(1); down -= n * (down * n).sum(1)[:, None]; down /= np.maximum(1e-9, np.linalg.norm(down, axis=1))[:, None]; right = np.cross(down, n); m = len(P); total += m
        tilt = np.radians(5.2 + RNG.normal(0, .8, m)); turn = np.radians(RNG.normal(0, 1.5 if not bone else 2.2, m)); a = down * np.cos(turn)[:, None] + right * np.sin(turn)[:, None]; b = right * np.cos(turn)[:, None] - down * np.sin(turn)[:, None]; y = a * np.cos(tilt)[:, None] + n * np.sin(tilt)[:, None]; z = n * np.cos(tilt)[:, None] - a * np.sin(tilt)[:, None]
        size = np.array([q[1] for q in place]); tall = 1 + RNG.normal(0, .012, m); base = C - a * .004 + n * (.0018 + RNG.uniform(0, .0006, m))[:, None]; W = base[:, None] + (S[:, 0][None] * size[:, None])[..., None] * b[:, None] + (S[:, 1][None] * tall[:, None])[..., None] * y[:, None] + S[:, 2][None, :, None] * z[:, None]; own = np.clip(RNG.normal(0, .10, m), -.22, .22); wear = np.clip(RNG.normal(0, .12, m), -.2, .28) + .20 * step(.90, .68, P[:, 2])
        u = S[None, :, :2] / UVS + RNG.uniform(0, 1, (m, 1, 2)); Q = (SF[None] + np.arange(m)[:, None, None] * len(S)).reshape(-1, 4); flip = (np.cross(b, y) * z).sum(1).mean() < 0; d.add("attila_bone" if bone else "attila_scale", W.reshape(-1, 3), Q[:, ::-1] if flip else Q, u.reshape(-1, 2), np.clip(tone[None] + own[:, None], 0, 1).ravel(), np.clip(dirt[None] + wear[:, None], 0, 1).ravel())
        ring = np.linspace(0, 2 * math.pi, 9)[:-1]; dome = np.array([[math.cos(q) * r, math.sin(q) * r, e] for r, e in ((1., 0), (.78, .55)) for q in ring] + [[0, 0, .85]]); DF = np.array([[i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i] for i in range(8)] + [[8 + i, 8 + (i + 1) % 8, 16, 16] for i in range(8)])
        for sx, sy, r, up in (((0., .60, .0026, .0046),) if bone else ((-.30, .42, .0022, .0014), (.30, .42, .0022, .0014))):
            full = size > .7; hub = (base + b * (sx * WIDE * size)[:, None] + y * (LONG * sy) + z * up)[full]; R = hub[:, None] + r * (dome[None, :, :1] * b[full][:, None] + dome[None, :, 1:2] * y[full][:, None] + dome[None, :, 2:] * z[full][:, None]); DK = (DF[None] + np.arange(len(hub))[:, None, None] * 17).reshape(-1, 4); d.add("attila_rivet", R.reshape(-1, 3), DK[:, ::-1] if flip else DK, np.tile(dome[:, :2] * r / UVS, (len(hub), 1)), .6, .2)
    print("PUL %d, sira %d, kemik sira %s" % (total, len(rows), sorted(round(rows[i][0], 3) for i in pale)), flush=True)


def edging(d, V, F):
    """Zırhın kenarını dönen kabarık deri şerit ve dikişi."""
    for l in rims(F):
        M, out = border(V, F, l); hem(d, "attila_hide", V, F, l, .0050, .014, .45, .3); i = KDTree(len(l)); [i.insert(q.tolist(), k) for k, q in enumerate(V[l])]; i.balance(); high = .0050; rows = [V[l] - out * deep + M * up for deep, up in ((-.0012, -.002), (-.0012, high * .8), (.002, high), (.0110, high), (.0132, high * .75), (.0138, .0))]
        G = np.stack(rows); G = np.concatenate([G, G[:, :1]], 1); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[2], axis=0), axis=1))]); Z = G.reshape(-1, 3); Q = grid(G); ref = np.concatenate([V[l], V[l][:1]]); Q = outward(Z, Q, np.tile(ref - np.concatenate([M, M[:1]]) * .01, (6, 1))); d.add("attila_edge", Z, Q, np.stack(np.broadcast_arrays(np.array([0, .007, .011, .020, .023, .028])[:, None], L[None]), -1).reshape(-1, 2) / UVS, .5, .3, .6)
        q = along(V[l], .0064); g = np.array([i.find(a.tolist())[1] for a in q]); q = q - out[g] * .0066 + M[g] * (high + .0004); stitches(d, "attila_thread", q, q + (np.roll(q, -1, 0) - q) * .60, M[g], .0008)


# ---------- yaka, kemer
def collar(d, V, F, body):
    """Kaftanın dik yakası: önde sağ kanat solun üstüne biner."""
    loop = max((l for l in rims(F) if V[l][:, 2].mean() > 1.3), key=len); P = V[loop]; c = np.array([0, P[:, 1].mean()]); ang = np.arctan2(P[:, 1] - c[1], P[:, 0]); o = np.argsort(ang); a = np.linspace(-math.pi, math.pi, 181); r = np.interp(a, ang[o], np.hypot(P[:, 0], P[:, 1] - c[1])[o], period=2 * math.pi); z = np.interp(a, ang[o], P[o, 2], period=2 * math.pi)
    for q in (r, z):
        for _ in range(40): q[:-1] = .5 * q[:-1] + .25 * (np.roll(q[:-1], 1) + np.roll(q[:-1], -1)); q[-1] = q[0]
    skin = tree(body.av, body.af); near = np.array([skin.ray_cast((0, c[1], h), (math.cos(b), math.sin(b), 0), .3)[3] or .1 for h, b in zip(z + .026, a)]); lean = np.clip(r - near - .0085, .002, .030)
    for _ in range(60): lean[:-1] = .5 * lean[:-1] + .25 * (np.roll(lean[:-1], 1) + np.roll(lean[:-1], -1)); lean[-1] = lean[0]
    lap = .0042 * step(1.75, 1.50, a) * step(1.05, 1.30, a); tall = 1 + .10 * np.sin(a) - .22 * np.exp(-((a - 1.50) / .16) ** 2)          # önde küçük yarık: kapanış yeri
    prof = [(.0030, -.012), (.0038, .000), (.0024, .014), (.0004, .0290), (-.0010, .0312), (-.0030, .0292), (-.0018, .012), (-.0012, -.008)]; G = np.stack([np.stack([(r + dr + lap - lean * max(0, h) / .03 + .0007 * np.sin(a * 9 + h * 300)) * np.cos(a), c[1] + (r + dr + lap - lean * max(0, h) / .03) * np.sin(a), z + h * tall + .0010 * np.sin(a * 5)], -1) for dr, h in prof]); W = G.reshape(-1, 3); mid = np.stack([(r - .0005) * np.cos(a), c[1] + (r - .0005) * np.sin(a), z + .008], -1)
    run = np.concatenate([[0], np.cumsum([math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(prof[:-1], prof[1:])])]); d.add("attila_wool", W, outward(W, grid(G), np.tile(mid, (len(prof), 1))), np.stack(np.broadcast_arrays(run[:, None], a[None] * .085), -1).reshape(-1, 2) / UVS, .50, .20)
    for h in (.004, .0245):
        line = np.stack([(r + .0036 + lap - lean * h / .03) * np.cos(a), c[1] + (r + .0036 + lap - lean * h / .03) * np.sin(a), z + h * tall], -1); p = along(line[:-1], .0060); n = p - [0, c[1], 0]; n[:, 2] = 0; n /= np.linalg.norm(n, axis=1)[:, None]; stitches(d, "attila_thread", p, p + (np.roll(p, -1, 0) - p) * .6, n, .0007, .5)


def ring_buckle(d, at, ang, half):
    """Sade yuvarlak altın toka: halka, köprü, dil."""
    o = at(np.array([ang]), np.array([0.]), np.array([.0058]))[0]; n = at(np.array([ang]), np.array([0.]), np.array([.02]))[0] - o; n /= np.linalg.norm(n); up = np.array([0, 0, 1.]); up -= n * (up @ n); up /= np.linalg.norm(up); e = np.cross(up, n); s = np.linspace(0, 2 * math.pi, 81)[:-1]; R = half * 1.16; line = o + (np.cos(s) * R * .94)[:, None] * e + (np.sin(s) * R)[:, None] * up + n * .0040; rope(d, "attila_gold", line, np.repeat(n[None], 80, 0), .0050, 1, seg=14, lift=0, tone=.60)
    t = np.linspace(-1.04, 1.02, 26); line = o + (t * R * .94)[:, None] * e + (.0052 + .0036 * np.exp(-((t - .2) / .7) ** 2))[:, None] * n; rope(d, "attila_gold", line, np.repeat(n[None], 26, 0), .0028, 1, seg=10, close=False, lift=0, tone=.64); t = np.linspace(-.92, .92, 12); line = o - e * R * .80 + (t * R * .55)[:, None] * up + n * .0030; rope(d, "attila_gold", line, np.repeat(n[None], 12, 0), .0036, 1, seg=10, close=False, lift=0, tone=.55)


def belt(d, outer):
    """Enli deri kemer, altın toka, soldan sarkan iki kayış ucu."""
    half = .0330; at, _ = strap(d, outer, (0, CY, WAIST), ((1., 0, 0), (0, 1., 0), (0, 0, 1.)), half, .0004, .0050, "attila_belt", far=.36, bulge=.10, n=300, smooth_=16, stitch=False)
    A = np.linspace(0, 2 * math.pi, 420); up = np.array([0, 0, 1.])
    for w in (-.80, .80): p = along(at(A, np.full(420, w), np.full(420, .0056))[:-1], .0066); nr = p - np.array([0, CY, 0]); nr[:, 2] = 0; nr /= np.linalg.norm(nr, axis=1)[:, None]; stitches(d, "attila_thread", p, p + (np.roll(p, -1, 0) - p) * .6, nr, .0009, .5)
    ring_buckle(d, at, math.radians(103), half); q = [p for p in d.parts if p[0] in ("attila_belt", "attila_scale", "attila_bone", "attila_hide", "attila_edge") and p[1][:, 2].max() > .9]; n = 0; T = []
    for p in q: B = p[2] if p[2].shape[1] == 3 else np.concatenate([p[2][:, [0, 1, 2]], p[2][:, [0, 2, 3]]]); T.append(B + n); n += len(p[1])
    face = tree(np.concatenate([p[1] for p in q]), np.concatenate(T))
    for j, (x0, lean, long, wide) in enumerate(((.082, .014, .262, .0200), (.132, .012, .205, .0165))):
        u, v = np.linspace(0, 1, 100), np.array([-1, -.95, -.80, 0, .80, .95, 1.]); U, X = np.meshgrid(u, v, indexing="ij"); tip = np.sqrt(np.clip(1 - (np.clip(U - .90, 0, 1) / .10) ** 2, 0, 1)); x = x0 + lean * U + X * wide * np.maximum(tip, .04) + .003 * np.sin(U * 4 + j * 2); z = WAIST + .0375 - long * U; y = bd.drop(face, x, z); y = np.maximum(y, y.max(1, keepdims=True) - .004)
        for _ in range(26): y[1:-1] = np.maximum(y[1:-1], .5 * y[1:-1] + .25 * (y[:-2] + y[2:]))
        lift = np.array([.0006, .0034, .0042, .0044, .0042, .0034, .0006]) + .0026 * (1 - j); G = np.stack([x, y + lift, z], -1); W = G.reshape(-1, 3); d.add("attila_belt", W, outward(W, grid(G), W - [0, .1, 0]), np.stack([U * long + .3 * j, X * wide], -1).reshape(-1, 2) / UVS, .46, .22 + .2 * U.ravel() ** 2)
        for side in (2, 4): p = G[4:88, side] + [0, .0005, 0]; p = along(p, .0062, False); stitches(d, "attila_thread", p[:-1], p[:-1] + (p[1:] - p[:-1]) * .6, np.repeat([[0, 1., 0]], len(p) - 1, 0), .0008, .5)
        c = G[6, 3]; rope(d, "attila_gold", c + np.array([0, .0040, 0]) + np.stack([np.linspace(-1.15, 1.15, 12) * wide, 0 * np.linspace(0, 1, 12), 0 * np.linspace(0, 1, 12)], 1), np.repeat([[0, 1., 0]], 12, 0), .0022, 1, seg=8, close=False, lift=0, tone=.6)


# ---------- kolluk ve çizme
def bracers(d, body):
    """Ön kolu saran koyu deri: dirseğe doğru genişler, dışında üç uzun kemik plaka, iki ince kayış."""
    arm = Arm(body); skin = tree(body.v, body.f)
    for side in (1., -1.):
        m = np.array([side, 1., 1.]); up = arm.b * m; e1 = np.cross(up, [0, 0, 1.]); e1 /= np.linalg.norm(e1); e2 = np.cross(up, e1); o = arm.p[1] * m; n = 120; a = np.linspace(0, 2 * math.pi, n, endpoint=False); ts = np.linspace(.34, .93, 30); R = np.zeros((30, n))
        for i, t in enumerate(ts):
            for j in range(n): v = math.cos(a[j]) * e1 + math.sin(a[j]) * e2; got = skin.ray_cast((o + up * t * arm.lb + v * .16).tolist(), (-v).tolist(), .16)[3]; R[i, j] = .16 - got if got is not None else .04
        for _ in range(12): R = .5 * R + .25 * (np.roll(R, 1, 1) + np.roll(R, -1, 1)); R[1:-1] = .5 * R[1:-1] + .25 * (R[:-2] + R[2:])
        S = R + (.0085 + .0090 * step(.54, .34, ts) + .0025 * step(.86, .93, ts))[:, None]; A = np.append(a, 2 * math.pi); S = np.concatenate([S, S[:, :1]], 1)
        def at(i, e): return o + up * ts[i] * arm.lb + (S[i] + e)[:, None] * (np.cos(A)[:, None] * e1 + np.sin(A)[:, None] * e2)
        def on(t, ang, e): i = np.clip(np.interp(t, ts, np.arange(30)), 0, 28.999); k = i.astype(int); f = i - k; r = np.array([np.interp(g % (2 * math.pi), A, S[q]) * (1 - w) + np.interp(g % (2 * math.pi), A, S[q + 1]) * w for q, w, g in zip(k, f, ang)]); return o + (t * arm.lb)[:, None] * up + (r + e)[:, None] * (np.cos(ang)[:, None] * e1 + np.sin(ang)[:, None] * e2)
        rows = [at(0, -.0070), at(0, -.0010) - up * .0014] + [at(i, .0006 * math.sin(i * 1.9) + (.0018 if i in (1, 2, 27, 28) else 0)) for i in range(30)] + [at(29, -.0010) + up * .0014, at(29, -.0070)]; G = np.stack(rows); W = G.reshape(-1, 3); core = o + up * ((W - o) @ up)[:, None]; L = np.concatenate([[ts[0], ts[0]], ts, [ts[-1], ts[-1]]]) * arm.lb; d.add("attila_edge", W, outward(W, grid(G), core), np.stack(np.broadcast_arrays(A[None] * .045, L[:, None]), -1).reshape(-1, 2) / UVS, np.clip(.46 + .08 * np.sin(np.repeat(np.arange(len(G)), n + 1) * 2.3 + np.tile(A, len(G)) * 3), 0, 1), .30)
        for i in (2, 27): p = along(at(i, .0006)[:-1], .0060); q = p - o; nr = q - up * (q @ up)[:, None]; nr /= np.linalg.norm(nr, axis=1)[:, None]; stitches(d, "attila_thread", p, p + (np.roll(p, -1, 0) - p) * .6, nr, .0008, .5)
        look = np.array([.86 * side, .22, .46]); mid = math.atan2(look @ e2, look @ e1); solid_ = [(W, grid(G))]
        for k, off in enumerate((-.62, 0., .62)):                                          # kemik plakalar: uçları boğumlu
            s, b = np.linspace(0, 1, 34), np.linspace(0, math.pi, 11); ends = np.exp(-(s / .10) ** 2) + np.exp(-((1 - s) / .10) ** 2); cap = np.clip(np.minimum(s, 1 - s) / .035, 0, 1) ** .5; wide = (.0072 + .0034 * ends) * np.maximum(cap, .05); high = (.0062 + .0022 * ends) * np.maximum(cap, .05); t = .425 + (.465 + .02 * (k == 1)) * s; T, B = np.meshgrid(s, b, indexing="ij"); r = float(np.mean(S))
            ang = mid + off + np.cos(B) * wide[:, None] / r; P = on(np.repeat(t, 11), ang.ravel(), (np.sin(B) * high[:, None] - .0012 + .0005 * np.sin(T * 23 + k * 2)).ravel()); d.add("attila_bone", P, outward(P, grid(P.reshape(34, 11, 3)), np.repeat(on(t, np.full(34, mid + off), np.full(34, -.004)), 11, 0)), np.stack([T * .13 + .2 * k, B * .006], -1).reshape(-1, 2) / UVS, np.clip(.50 + .16 * np.sin(B) + .05 * np.sin(T * 40 + k), 0, 1).ravel(), np.clip(.40 - .30 * np.sin(B) + .25 * (ends[:, None] > .5) * (np.sin(B) < .6), 0, 1).ravel()); solid_.append((P, grid(P.reshape(34, 11, 3))))
        Q, n0 = [], 0
        for v, f in solid_: Q.append(np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]]) + n0); n0 += len(v)
        tr = tree(np.concatenate([v for v, _ in solid_]), np.concatenate(Q))
        for t in (.50, .80): C = o + up * t * arm.lb; reach, r = strap(d, tr, C, (e1, e2, up), .0052, .0004, .0024, "attila_belt", .16, n=140, smooth_=3, stitch=False); bd.buckle(d, reach, mid + math.pi * .72, .0052, .0028, 1.25)


def boots(d, body, SV, SF):
    """Yumuşak deri binici çizmesi: baldırda çapraz kayışlar, ağzında kürk şerit. Döner: şeridin kürk ekilecek yüzeyi."""
    first = len(d.parts); bd.boots(d, body, .410, ()); shells = [p for p in d.parts[first:] if p[0] == "battal_leather" and len(p[1]) > 4000][:2]; out = []; n = 0
    ball = body.bones["ball_l"]
    for p in shells:                                                                       # çizmenin burnu düzdür, parmaklar belli olmaz
        v = p[1]; p[1] = smooth(v, edges(p[2]), 60, .5, step(ball[1] - .01, ball[1] + .03, v[:, 1]) * step(.004, .016, v[:, 2]))
    for p in shells:
        W, G = p[1], p[2]; s = 1. if W[:, 0].mean() > 0 else -1.; tr = tree(W, G); c = np.array([W[(W[:, 2] > .2) & (W[:, 2] < .36), 0].mean(), .5 * (W[(W[:, 2] > .2) & (W[:, 2] < .36), 1].min() + W[(W[:, 2] > .2) & (W[:, 2] < .36), 1].max())])
        for k, (h, tilt) in enumerate(((.305, .40), (.305, -.40), (.215, .36), (.215, -.36))):
            up = np.array([-tilt * s, 0, 1.]); up /= np.linalg.norm(up); e2 = np.array([0, 1., 0]); e1 = np.cross(e2, up); C = np.array([c[0], c[1], h]); at, r = strap(d, tr, C, (e1, e2, up), .0088, .0008 + .0026 * (k % 2), .0026, "attila_belt", .15, n=160, smooth_=5, stitch=False)
            if k == 0: bd.buckle(d, at, math.radians(8), .0088, .0040, .95)
        legs = SV[(SV[:, 0] * s > 0) & (SV[:, 2] < .47)]; keep = (SV[SF].mean(1)[:, 0] * s > 0) & (SV[SF].mean(1)[:, 2] < .47); both = tree(np.concatenate([W, SV]), np.concatenate([np.concatenate([G[:, [0, 1, 2]], G[:, [0, 2, 3]]]), np.concatenate([SF[keep][:, [0, 1, 2]], SF[keep][:, [0, 2, 3]]]) + len(W)])); C = np.array([c[0], c[1], .418]); axes = ((1., 0, 0), (0, 1., 0), (0, 0, 1.)); at, r = strap(d, both, C, axes, .0230, .0010, .0100, "attila_fur", .17, n=160, smooth_=10, stitch=False)
        a = np.linspace(0, 2 * math.pi, 121)[:-1]; w = np.array([-1., -.7, -.35, 0, .35, .7, 1.]); P = np.stack([at(a, np.full(120, q), np.full(120, .0112 - .0020 * abs(q) ** 3)) for q in w]); I = np.arange(7 * 120).reshape(7, 120); J = np.roll(I, -1, 1); Q = np.stack([I[:-1], I[1:], J[1:], J[:-1]], -1).reshape(-1, 4); V = P.reshape(-1, 3); Q = outward(V, Q, np.repeat(C[None], len(V), 0) + (V - C) * [0, 0, 1]); out.append((V, Q + n, np.repeat((1 - np.abs(w)) * .023, 120))); n += len(V)
    return [np.concatenate([q[i] for q in out]) for i in range(3)]


def cuffed(EV, body):
    """Yeni kolluğun içine sokar: dirsekten aşağıda kumaş tene yaklaşır, kolluğun ağzında büzülür."""
    t, _ = Arm(body).along(mirror(EV)); rows = np.flatnonzero((t > 1.18) & (t < 1.75) & (np.abs(EV[:, 0]) > .30)); skin = tree(body.v, body.f); EV = EV.copy()
    for i in rows:
        q, n, _, far = skin.find_nearest(EV[i].tolist()); w = float(step(1.20, 1.37, t[i])); want = far * (1 - w) + min(far, .0048) * w; EV[i] = np.array(q) + (EV[i] - np.array(q)) * (want / max(far, 1e-6))
    return EV


def cape(d, V, F):
    """Kurt postu: koyu deri, iki yüzlü; kürk telleri bunun üstüne ekilir."""
    uv = np.stack([V[:, 0] + .4 * V[:, 1], V[:, 2] + .6 * V[:, 1]], 1) / UVS; N = normals(V, F); d.add("attila_fur", V, F, uv, .5, .1); d.add("attila_fur", V - N * .0050, F[:, ::-1], uv, .38, .3, .5)
    for l in rims(F): hem(d, "attila_fur", V, F, l, .0050, .006, .45, .2)


# ---------- kemik ağırlıkları
def weigh(body, ob, folder, links):
    """Battal'ınkiyle aynı yöntem: kumaş gövdeye ve kola uyar, belden aşağısı zincir kemiklerinindir; pul, perçin ve toka tek parça gider. Post omuzla kolun arasında yumuşak geçer."""
    start = time.time(); me = ob.data; n = len(me.vertices); P = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3).astype(float) * [1, -1, 1] * K; N = np.empty(n * 3, np.float32); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3).astype(float) * [1, -1, 1]
    m = len(me.polygons); mi, ls, lt = (np.empty(m, np.int32) for _ in range(3)); me.polygons.foreach_get("material_index", mi); me.polygons.foreach_get("loop_start", ls); me.polygons.foreach_get("loop_total", lt); lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv); mat = np.zeros(n, int); mat[lv] = np.repeat(mi, lt); names = [q.name for q in me.materials]; of = lambda *k: np.isin(mat, [names.index("attila_" + q) for q in k if "attila_" + q in names])
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.fbx_import(filepath=folder + "/body.fbx"); src = next(o for o in bpy.data.objects if o.type == "MESH"); bones = [g.name for g in src.vertex_groups]; W = np.zeros((len(body.v), len(bones)), np.float32)
    for v in src.data.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    W /= np.maximum(1e-6, W.sum(1))[:, None]; arm = Arm(body); q = body.v; t, _ = arm.along(mirror(q)); hand = (np.abs(q[:, 0]) > .35) & (t > 1.75); limb = (t > .05) & (np.abs(q[:, 0]) > .21); pick = np.random.default_rng(3).random(len(q)) < .30; count = len(bones)

    def tree_of(rows, at):
        tr = KDTree(len(rows)); [tr.insert(at[i].tolist(), int(i)) for i in rows]; tr.balance(); return tr
    trees = {k: tree_of(np.flatnonzero(pick & on), q) for k, on in {"govde": ~limb & (q[:, 2] > .87), "kol": limb & ~hand & (q[:, 2] > .95), "etek": (np.abs(q[:, 0]) < .31) & (q[:, 2] < 1.25) & ~hand, "ayak": (q[:, 2] < .56) & (np.abs(q[:, 0]) < .30), "omuz": ~hand & (q[:, 2] > 1.15)}.items()}

    def near(k, rows, L=48, soft=.60):
        ids, dist = np.empty((len(rows), L), np.int64), np.empty((len(rows), L)); find = trees[k].find_n; out = []
        for r, p in enumerate(P[rows].tolist()): got = find(p, L); ids[r] = [g[1] for g in got]; dist[r] = [g[2] for g in got]
        d0 = dist[:, :1]; g = np.exp(-((dist - d0) / np.maximum(.012, soft * d0)) ** 2); g /= g.sum(1)[:, None]
        for a in range(0, len(rows), 8000): w = np.einsum("ij,ijk->ik", g[a:a + 8000], W[ids[a:a + 8000]]); top = np.argpartition(-w, 8, 1)[:, :8]; v = np.take_along_axis(w, top, 1); out.append((top, v / v.sum(1)[:, None]))
        return np.concatenate([o[0] for o in out]), np.concatenate([o[1] for o in out])

    E = pairs(lv, ls, lt); x, z = np.abs(P[:, 0]), P[:, 2]; s, far = arm.along(mirror(P)); big = large(E, n); hide, wool = big & of("hide"), big & of("wool"); sleeve, grip = sleeves(P, N, E, arm, hide, wool); label = parts_of(E, n); size = np.bincount(label, minlength=n); mid = np.stack([np.bincount(label, P[:, k], n) for k in range(3)], 1) / np.maximum(1, size)[:, None]; mid = mid[label]
    shoe = (z < .50) & ~of("salvar") & (x < .33); cuff = of("edge", "belt", "iron", "bone", "thread") & (x > .37) & (z > .80); post = of("fur") & ~shoe; on_hide, on_wool = tree_of(np.flatnonzero(hide), P), tree_of(np.flatnonzero(wool), P); like = np.full(n, -1); found = {}
    for i in np.flatnonzero(of("scale", "rivet", "bone", "gold") & ~shoe & ~cuff):          # tek parça gidenler
        if label[i] not in found: found[label[i]] = on_hide.find(mid[i].tolist())[1]
        like[i] = found[label[i]]
    for i in np.flatnonzero(((of("hide") & ~big) | of("belt", "iron", "edge", "thread")) & ~shoe & ~cuff & (like < 0)):
        _, j, r = on_hide.find(P[i].tolist()); like[i] = j if r < .035 else on_wool.find(P[i].tolist())[1]
    for i in np.flatnonzero(of("wool") & ~big): like[i] = on_wool.find(P[i].tolist())[1]
    own = like < 0; use = np.where(sleeve | cuff, "kol", np.where(z > 1.12, "govde", "etek")); use = np.where(shoe, "ayak", use); use = np.where(post, "omuz", use); wi, ww = np.zeros((n, 8), np.uint16), np.zeros((n, 8), np.float32)
    for k in trees:
        rows = np.flatnonzero((use == k) & own)
        if len(rows): wi[rows], ww[rows] = near(k, rows, *((96, 1.2) if k == "omuz" else ()))
    rows = np.flatnonzero(sleeve & (grip < 1)); ti, tw = near("govde", rows); wi[rows], ww[rows] = blend(count, (wi[rows], ww[rows], grip[rows]), (ti, tw, 1 - grip[rows])); print("AGIRLIK %.0f sn" % (time.time() - start), flush=True)
    pit = np.array([.23, -.01, 1.40]); arm_far = np.linalg.norm(np.stack([x, P[:, 1], z], 1) - pit, axis=1); much = np.where(hide | wool, np.maximum(.80 * step(1.13, 1.05, z) * step(.90, .98, z) * (~sleeve), .85 * step(.22, .11, arm_far) * np.where(sleeve, 1, step(1.33, 1.41, z))), 0.); much = np.where(sleeve, np.maximum(much, .6 * step(1.05, .75, grip)), much); spread(P, E, wi, ww, much, count, 70); spread(P, E, wi, ww, np.where(of("salvar"), .95 * step(.160, .090, x) * step(.42, .55, z), 0.), count, 200); spread(P, E, wi, ww, np.where(post, .9, 0.), count, 60)
    chest = bones.index("spine_05" if "spine_05" in bones else "spine_04"); calm = [i for i, b in enumerate(bones) if b.startswith(("clavicle", "upperarm", "lowerarm"))]; rows = np.flatnonzero(own & (z > 1.40) & (x < .20) & (hide | wool | post)); share = np.isin(wi[rows], calm) * ww[rows]; take = share * (np.where(post[rows], .45, .25) * step(.18, .10, x[rows]) * step(1.42, 1.52, z[rows]))[:, None]; wi[rows], ww[rows] = blend(count, (wi[rows], ww[rows] - take, np.ones(len(rows))), (np.full((len(rows), 1), chest), take.sum(1)[:, None], np.ones(len(rows))))
    names_ = bones + [q[0] for q in links]; pelvis = bones.index("pelvis"); keep = 1 - (1 - step(.985, 1.12, z)) * (1 - grip); keep = np.where(shoe | cuff | post | of("salvar"), 1., keep)
    for ring, sel in (("etek", wool & (keep < 1)), ("cubbe", hide & (keep < 1))): rows = np.flatnonzero(sel); ci, cw = ride(P[rows], ring, names_.index(ring + "_00_0"), pelvis); wi[rows], ww[rows] = blend(len(names_), (wi[rows], ww[rows], keep[rows]), (ci, cw, 1 - keep[rows])); print("ZINCIR %s %d nokta" % (ring, len(rows)), flush=True)
    rows = np.flatnonzero(~own); wi[rows], ww[rows] = wi[like[rows]], ww[like[rows]]; bones = names_
    with open(folder + "/kostum_kemik.bin", "wb") as f: f.write(np.uint32(n).tobytes()); f.write((P / K * 100).astype(np.float32).tobytes()); f.write(wi.tobytes()); f.write(ww.tobytes())
    json.dump({"bones": bones, "chains": [[a, b, (c / K * 100).round(4).tolist()] for a, b, c in links]}, open(folder + "/kostum_kemik.json", "w")); C = body.v[body.f].mean(1); t, _ = arm.along(mirror(C)); gone = ~(((t > 1.80) & (np.abs(C[:, 0]) > .35)) | ((C[:, 2] > 1.56) & (np.abs(C[:, 0]) < .13)))          # eller ve boyun görünür
    with open(folder + "/ten.bin", "wb") as f: f.write(np.uint32(gone.sum()).tobytes()); f.write((C[gone] / K * 100).astype(np.float32).tobytes())
    print("KEMIK %d nokta, %d kemik; gizlenen ten %d / %d ucgen, %.0f sn" % (n, len(bones), gone.sum(), len(gone), time.time() - start), flush=True)


def reweigh(body, folder):
    """Dikilmiş kostümün (kostum.blend) yalnız kemik ağırlıklarını yeniler."""
    bpy.ops.wm.open_mainfile(filepath=folder + "/kostum.blend"); d = json.load(open(folder + "/kostum_dikis.json")); weigh(body, next(o for o in bpy.data.objects if o.type == "MESH"), folder, [(a, b, np.array(c)) for a, b, c in d["links"]])


def fur_ground(d, folder, body, V, F, boot):
    """Kürk betiğinin girdisi: pelerin ve çizme şeridi yüzeyleri, kenara uzaklık, tellerin giremeyeceği kabuk. Gerçek boyda yazılır."""
    rim = np.concatenate([V[l] for l in rims(F)]); near = KDTree(len(rim)); [near.insert(p.tolist(), i) for i, p in enumerate(rim)]; near.balance(); edge = np.array([near.find(p)[2] for p in V.tolist()]); A, T, n = [], [], 0
    for v, f in [(body.av, body.af)] + [(p[1], p[2]) for p in d.parts if p[0] in ("attila_wool", "attila_hide", "attila_scale", "attila_bone", "attila_fur", "attila_salvar", "attila_leather")]: A.append(v); T.append((f if f.shape[1] == 3 else np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])) + n); n += len(v)
    np.savez_compressed(folder + "/k_kurk.npz", pelerin_v=V / K, pelerin_f=F, pelerin_kenar=edge / K, bot_v=boot[0] / K, bot_f=boot[1], bot_kenar=boot[2] / K, duvar_v=np.concatenate(A) / K, duvar_f=np.concatenate(T))


COLOR = {"attila_wool": (.36, .07, .09), "attila_hide": (.20, .12, .08), "attila_scale": (.27, .24, .23), "attila_rivet": (.42, .36, .30), "attila_edge": (.22, .13, .08), "attila_belt": (.27, .16, .10), "attila_leather": (.40, .24, .15), "attila_sole": (.14, .09, .06), "attila_thread": (.46, .36, .24), "attila_iron": (.40, .40, .42), "attila_gold": (.80, .60, .22), "attila_salvar": (.42, .38, .32), "attila_bone": (.82, .74, .54), "attila_fur": (.44, .43, .42)}


def dress(body, folder, prev=None):
    start = time.time(); d = Dress(); e, c, s, p = (np.load(folder + "/k_%s.npz" % n) for n in ("kaftan", "zirh", "salvar", "post")); EV, EF, EU, V, F = e["v"], e["f"], e["u"], c["v"], c["f"]; V, EV = settle(neat(V, F), F), settle(neat(EV, EF), EF); EV, under = tuck(EV, V, F); EV = np.where((under > .012)[:, None], smooth(EV, edges(EF), 2), EV); EV = cuffed(EV, body); PV, PF = settle(neat(p["v"], p["f"]), p["f"]), p["f"]; print("ALTA %.0f sn" % (time.time() - start), flush=True)
    mid = EV[EF].mean(1); t, _ = Arm(body).along(mirror(mid)); arm = (t > .30) & (np.abs(mid[:, 0]) > .30); seen, share = shown(EV, EF, V, F); keep = whole(EV, EF, (under[EF].min(1) < .11) & (seen | arm)) & ~((t > 1.62) & (np.abs(mid[:, 0]) > .35)); print("KAFTAN %d ucgenden %d dikildi, gorunen %.2f, %.0f sn" % (len(EF), keep.sum(), share, time.time() - start), flush=True); W, Q, used = compact(EV, EF[keep]); d.add("attila_wool", W, Q, weave(EU, body)(EF)[keep], .5, .06 + .30 * step(.70, .56, W[:, 2]), .30)
    for l in rims(EF):
        if EV[l][:, 2].mean() < .7: hem(d, "attila_wool", EV, EF, l, .0032, .018, .5, .4)
    collar(d, EV, EF, body); uv = weave(V, body)(F); d.add("attila_hide", V, F, uv, .5, .25, .12); N = normals(V, F); at = V[F].mean(1); low = (at[:, 2] < 1.02) | ((np.abs(at[:, 0]) > .15) & (at[:, 2] > 1.24)); Q, G, _ = compact(V - N * .0045, F[low]); d.add("attila_hide", Q, G[:, ::-1], uv[low][:, ::-1], .42, .35, .14); edging(d, V, F); scales(d, V, F, (PV, PF)); T, n = [], 0
    outer = [q for q in d.parts if q[0] in ("attila_hide", "attila_scale", "attila_bone")]
    for q in outer: T.append(np.concatenate([q[2][:, [0, 1, 2]], q[2][:, [0, 2, 3]]]) + n); n += len(q[1])
    belt(d, tree(np.concatenate([q[1] for q in outer]), np.concatenate(T))); bracers(d, body); SV, SF = s["v"], s["f"]; d.add("attila_salvar", SV, SF, np.stack([np.arctan2(SV[:, 0] - np.sign(SV[:, 0]) * .125, SV[:, 1]) * .11, SV[:, 2]], 1) / UVS, .5, .15 + .25 * step(.55, .42, SV[:, 2]), .34); boot = boots(d, body, SV, SF); cape(d, PV, PF)
    for q in d.parts:
        if q[0].startswith("battal_"): q[0] = "attila_" + NAMES.get(q[0][7:], q[0][7:])
    fur_ground(d, folder, body, PV, PF, boot); print("DIKIS %.0f sn, %d nokta" % (time.time() - start, sum(len(q[1]) for q in d.parts)), flush=True); parts = [(body.av, body.af, (.75, .52, .40))] + [(q[1], q[2], COLOR.get(q[0], (.5, .5, .5))) for q in d.parts]
    if prev == "bak": return parts
    d.shade([(body.av, body.af)], rays=8); links = chains(EV, EF, V, F)
    for q in d.parts: q[1] = q[1] / K
    ob = d.export("AttilaKostum", folder); ob.name = "AttilaKostum"; json.dump(dict(links=[[a, b, c.tolist()] for a, b, c in links]), open(folder + "/kostum_dikis.json", "w")); bpy.ops.wm.save_as_mainfile(filepath=folder + "/kostum.blend", compress=False); weigh(body, ob, folder, links)
    if prev: show(parts, prev)


def show(parts, prev):
    preview(parts, prev + "/on_atam", ((0, 0), (180, 0), (90, 0), (-35, 8)), (0, .02, .95), 1.96, (640, 1180)); preview(parts, prev + "/on_ayakin", ((18, 4), (-25, 4)), (0, .05, 1.26), .80, (900, 900)); preview(parts, prev + "/on_aayak", ((35, 14), (-40, 10)), (0, .03, .30), .74, (900, 900))
