"""Battal kostümünün son dikişi: tek tek modellenen demir pullar, deri kenarlar, kum rengi atkı, kemer ve toka, perçinli kolluk, uzun çizme, kemik ağırlıkları.
battal_tailor.py 'hepsi' işiyle çağırır; BattalKostum.glb, kostum_kemik.bin/json ve ten.bin yazar."""
import math

import numpy as np
from mathutils.kdtree import KDTree

import hoca_dress as hd
from battal_tailor import ARM_HEM, CY, HEM, WAIST, Arm, mirror
from hoca_dress import blend, chains, large, pairs, ride, settle, shown, sleeves, spread, weave, whole
from tailor import *
from tailor_dress import neat

hd.CY, hd.HEM, hd.COAT_HEM = CY, HEM, ARM_HEM
hd.LEVEL = (1.045, .905, .765, .620, .475, .325)                                           # etek zincirinin yükseklikleri; sonuncusu uç işareti
hd.RINGS = {"etek": [90 + k * 360 / 14 for k in range(14)], "cubbe": [94 + k * 352 / 14 for k in range(15)]}; hd.SPAN = 352          # zırhın önü yırtmaçlıdır
RNG = np.random.default_rng(1071)
WIDE, ROW, LONG = .0285, .0225, .0385                                                      # pulun eni, sıra aralığı, boyu


# ---------- pullar
def solve(V, F, D):
    """Yüzeyde D yönünde metre metre artan alan (en küçük kareler): pul sıraları bu alanın eş çizgileridir, omuzdan kola kesintisiz döner."""
    E = edges(F); n = len(V); d = D[E].mean(1); d /= np.maximum(1e-9, np.linalg.norm(d, axis=1))[:, None]; want = ((V[E[:, 1]] - V[E[:, 0]]) * d).sum(1); w = 1.
    def L(x): g = (x[E[:, 1]] - x[E[:, 0]]) * w; return np.bincount(E[:, 1], g, n) - np.bincount(E[:, 0], g, n)
    b = np.bincount(E[:, 1], want, n) - np.bincount(E[:, 0], want, n); deg = np.maximum(1, np.bincount(E.ravel(), minlength=n)); x = -(V * D).sum(1) * 0 - V[:, 2]; r = b - L(x); z = r / deg; p = z.copy(); s = r @ z
    for k in range(900):
        q = L(p); a = s / (p @ q); x += a * p; r -= a * q; z = r / deg; new = r @ z; p = z + new / s * p; s = new
        if s < 1e-9: break
    print("ALAN %d adim, artik %.1e" % (k, s), flush=True); return x


def contour(V, F, h, level):
    """h = level çizgileri: sıralı noktalar listesi [(noktalar, kapalı mı)]."""
    T = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); up = h[T] > level; T = T[up.any(1) & ~up.all(1)]; spots, nxt = {}, {}
    for t in T:
        u = h[t] > level; cut = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if u[a] != u[b]:
                i, j = sorted((int(t[a]), int(t[b]))); key = (i, j)
                if key not in spots: k = (level - h[i]) / (h[j] - h[i]); spots[key] = V[i] + (V[j] - V[i]) * k
                cut.append(key)
        nxt.setdefault(cut[0], []).append(cut[1]); nxt.setdefault(cut[1], []).append(cut[0])
    out = []; left = set(nxt)
    while left:
        ends = [k for k in left if len(nxt[k]) == 1]; a = ends[0] if ends else next(iter(left)); line = [a]; left.discard(a)
        while True:
            go = [k for k in nxt[line[-1]] if k in left]
            if not go: break
            line.append(go[0]); left.discard(go[0])
        out.append((np.array([spots[k] for k in line]), not ends and len(line) > 3))
    return out


def scale_shape():
    """Tek pul: hafif bombeli, ortası sırtlı, altı yuvarlak, kenarı geri kıvrık. (en, boy, kabartı) ağı, ton ve kir."""
    u, v = np.linspace(-1, 1, 7), np.array([0, .22, .45, .64, .80, .92, 1.]); U, W = np.meshgrid(u, v, indexing="ij"); end = np.sqrt(np.clip(1 - .62 * U ** 2, 0, 1)); y = W * (.62 + .38 * end); half = np.where(W > .55, 1 - .10 * ((W - .55) / .45) ** 2, 1.); lift = .0040 * (1 - (U * half) ** 2) + .0013 * np.exp(-(U / .20) ** 2) - .0010 * step(.80, 1., W)
    P = np.stack([U * half * WIDE * .53, y * LONG, lift], -1); n = 7; I = np.arange(49).reshape(7, 7); F = grid(P); edge = np.concatenate([I[0, :-1], I[:-1, -1], I[-1, :0:-1]]); edge = np.append(edge, I[-1, 0]); low = P.reshape(-1, 3)[edge] - [0, 0, .0022]; low[:, :2] *= .985; k = 49 + np.arange(len(edge)); G = np.stack([edge[:-1], edge[1:], k[1:], k[:-1]], 1)
    V = np.concatenate([P.reshape(-1, 3), low]); F = np.concatenate([F, G]); nr = normals(V, F[:36]); F[:36] = F[:36] if nr[:49, 2].mean() > 0 else F[:36, ::-1]; c = np.cross(V[G[:, 1]] - V[G[:, 0]], V[G[:, 3]] - V[G[:, 0]]); mid = V[G].mean(1) - [0, LONG * .5, 0]; F[36:] = F[36:] if (c[:, :2] * mid[:, :2]).sum() > 0 else F[36:, ::-1]
    w = np.concatenate([W.ravel(), W.ravel()[edge]]); a = np.concatenate([np.abs(U).ravel(), np.ones(len(edge))]); tone = .40 + .22 * step(.55, .95, w) + .16 * (a > .9); dirt = .55 - .42 * step(.35, .8, w) + .12 * (a > .9); return V, F, tone, dirt


def scales(d, V, F, body):
    """Pul sıraları. Yön: gövdede aşağı, omuzda kol boyunca dışarı; ikisinin arası yumuşak döner."""
    arm = Arm(body); q = mirror(V); t, far = arm.along(q); side = np.where(V[:, 0] > 0, 1., -1.); w = step(.085, .175, q[:, 0]) * step(1.20, 1.36, V[:, 2]); w = np.maximum(w, step(.02, .22, t) * (q[:, 0] > .24) * (V[:, 2] > 1.0) * (far < .13)); D = np.stack([arm.a[0] * side * w, 0 * w, -(1 - w) + arm.a[2] * w], -1); N = normals(V, F); D -= N * (D * N).sum(1)[:, None]; D = smooth(D, edges(F), 30); D -= N * (D * N).sum(1)[:, None]; D /= np.maximum(1e-9, np.linalg.norm(D, axis=1))[:, None]
    h = solve(V, F, D); tr = tree(V, F); rim = np.concatenate([V[l] for l in rims(F)]); near = KDTree(len(rim)); [near.insert(p.tolist(), i) for i, p in enumerate(rim)]; near.balance(); S, SF, tone, dirt = scale_shape(); place = []
    for k, level in enumerate(np.arange(h.min() + .012, h.max() - .004, ROW)):
        for line, closed in contour(V, F, h, level):
            L = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
            if L < WIDE * 1.2: continue
            if closed: line = np.roll(line, -int(np.argmin(line[:, 1] + 3 * np.abs(line[:, 0]))), 0); line = np.concatenate([line, line[:1]])
            g = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]); m = max(1, round(L / WIDE)); at = (np.arange(m) + (.5 if k % 2 or not closed else 0)) * L / m; at = at if closed or k % 2 else np.concatenate([[L / m * .28], np.arange(1, m) * L / m, [L - L / m * .28]]); p = np.stack([np.interp(at, g, line[:, j]) for j in range(3)], 1); place += [(q, k, L / m / WIDE) for q in p]
    neck = rim[rim[:, 2] > 1.45]; place = [q for q in place if np.linalg.norm(neck - q[0], axis=1).min() > (.034 if abs(q[0][0]) > .075 else .016)]          # boyun kenarına pul dikilmez, atkı oturur
    P = np.array([q[0] for q in place]); C, n = inside(V, F, P, 0., tr); T = F[[tr.find_nearest(p)[2] for p in P.tolist()]]; down = D[T].mean(1); down -= n * (down * n).sum(1)[:, None]; down /= np.maximum(1e-9, np.linalg.norm(down, axis=1))[:, None]; right = np.cross(down, n); m = len(P); tilt = np.radians(5.5 + RNG.normal(0, .9, m)); turn = np.radians(RNG.normal(0, 1.7, m)); a = down * np.cos(turn)[:, None] + right * np.sin(turn)[:, None]; b = right * np.cos(turn)[:, None] - down * np.sin(turn)[:, None]; y = a * np.cos(tilt)[:, None] + n * np.sin(tilt)[:, None]; z = n * np.cos(tilt)[:, None] - a * np.sin(tilt)[:, None]
    size = np.array([q[2] for q in place]) * 1.02; base = C - a * .006 + n * (.0016 + RNG.uniform(0, .0006, m))[:, None]; W = base[:, None] + (S[:, 0][None] * size[:, None])[..., None] * b[:, None] + S[:, 1][None, :, None] * y[:, None] + S[:, 2][None, :, None] * z[:, None]; own = np.clip(RNG.normal(0, .085, m), -.2, .2); wear = np.clip(RNG.normal(0, .10, m), -.2, .25) + .25 * step(.75, .53, P[:, 2]); u = S[None, :, :2] / UVS + RNG.uniform(0, 1, (m, 1, 2)); K = (SF[None] + np.arange(m)[:, None, None] * len(S)).reshape(-1, 4)
    flip = (np.cross(b, y) * z).sum(1).mean() < 0; d.add("battal_scale", W.reshape(-1, 3), K[:, ::-1] if flip else K, u.reshape(-1, 2), np.clip(tone[None] + own[:, None], 0, 1).ravel(), np.clip(dirt[None] + wear[:, None], 0, 1).ravel())
    ring = np.linspace(0, 2 * math.pi, 9); dome = np.stack([np.concatenate([[[math.cos(q) * r, math.sin(q) * r, e] for q in ring[:-1]] for r, e in ((1., 0), (.78, .55))]).reshape(-1, 3)[k] for k in range(16)]); dome = np.concatenate([dome, [[0, 0, .85]]]); DF = [[i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i] for i in range(8)] + [[8 + i, 8 + (i + 1) % 8, 16, 16] for i in range(8)]; DF = np.array(DF); hub = base + y * (LONG * .50) + z * .0050; R = hub[:, None] + .0021 * (dome[None, :, :1] * b[:, None] + dome[None, :, 1:2] * y[:, None] + dome[None, :, 2:] * z[:, None]); DK = (DF[None] + np.arange(m)[:, None, None] * 17).reshape(-1, 4); d.add("battal_rivet", R.reshape(-1, 3), DK[:, ::-1] if flip else DK, np.tile(dome[:, :2] * .0021 / UVS, (m, 1)), .6, .2); print("PUL %d" % m, flush=True)


# ---------- kayış ve toka
def strap(d, tr, C, axes, half, lift, thick, mat="battal_belt", far=.30, bulge=0., n=240, smooth_=10, stitch=True, dirt=.25):
    """Bir ekseni saran deri şerit. axes: (e1, e2, yukarı). Döner: (açıya göre dış yüzey noktası okuyan işlev, yarıçaplar)."""
    e1, e2, up = (np.asarray(q, float) for q in axes); a = np.linspace(0, 2 * math.pi, n, endpoint=False); hs = np.linspace(-half, half, 7); R = np.zeros((7, n))
    for i, h in enumerate(hs):
        c = np.asarray(C, float) + up * h
        for j in range(n):
            v = math.cos(a[j]) * e1 + math.sin(a[j]) * e2; got = tr.ray_cast((c + v * far).tolist(), (-v).tolist(), far)[3]; R[i, j] = far - got if got is not None else 0
        bad = R[i] < .01
        if bad.any() and not bad.all(): R[i, bad] = np.interp(np.flatnonzero(bad), np.flatnonzero(~bad), R[i, ~bad], period=n)
    r = R.max(0); r = np.maximum(r, np.maximum(np.roll(r, 1), np.roll(r, -1)))
    for _ in range(smooth_): r = np.maximum(r, .5 * r + .25 * (np.roll(r, 1) + np.roll(r, -1)))
    for _ in range(smooth_): r = .5 * r + .25 * (np.roll(r, 1) + np.roll(r, -1))
    lean = np.stack([.5 * (R[-1] - R[0])]).ravel()
    for _ in range(30): lean = .5 * lean + .25 * (np.roll(lean, 1) + np.roll(lean, -1))
    prof = [(-.93, -.004), (-1., .3), (-.96, .86), (-.86, 1.), (-.5, 1. + bulge), (0, 1. + bulge * 1.3), (.5, 1. + bulge), (.86, 1.), (.96, .86), (1., .3), (.93, -.004)]; at = lambda ang, w, e: np.asarray(C) + (up * half) * np.asarray(w)[..., None] + (np.interp(ang, a, r, period=2 * math.pi) + np.interp(ang, a, lean, period=2 * math.pi) * w * .9 + e)[..., None] * (np.cos(ang)[..., None] * e1 + np.sin(ang)[..., None] * e2)
    A = np.append(a, 2 * math.pi); G = np.stack([at(A, np.full(n + 1, w), np.full(n + 1, lift + thick * q)) for w, q in prof]); W = G.reshape(-1, 3); run = np.concatenate([[0], np.cumsum([math.hypot((q[0] - p[0]) * half, (q[1] - p[1]) * thick) for p, q in zip(prof[:-1], prof[1:])])]); L = A * r.mean(); mid = np.asarray(C) + up * ((W - C) @ up)[:, None]; d.add(mat, W, outward(W, grid(G), mid), np.stack(np.broadcast_arrays(run[:, None], L[None]), -1).reshape(-1, 2) / UVS, np.clip(.46 + .10 * np.sin(np.tile(L, len(prof)) * 60) + .12 * np.repeat([q[0] ** 6 for q in prof], n + 1), 0, 1), dirt)
    if stitch:
        for w in (-.80, .80):
            p = at(A, np.full(n + 1, w), np.full(n + 1, lift + thick * 1.02)); p = along(p[:-1], .0052); q = np.roll(p, -1, 0); nr = p - (np.asarray(C) + up * ((p - C) @ up)[:, None]); nr /= np.linalg.norm(nr, axis=1)[:, None]; stitches(d, "battal_thread", p, p + (q - p) * .62, nr, .00065, .5)
    return at, r


def buckle(d, at, ang, half, lift, scale=1., mat="battal_iron"):
    """Dört köşe demir toka: çerçeve, dil, ucu sarkan kayış."""
    o = at(np.array([ang]), np.array([0.]), np.array([lift]))[0]; n = at(np.array([ang]), np.array([0.]), np.array([lift + .01]))[0] - o; n /= np.linalg.norm(n); up = at(np.array([ang]), np.array([1.]), np.array([lift]))[0] - at(np.array([ang]), np.array([-1.]), np.array([lift]))[0]; up -= n * (up @ n); up /= np.linalg.norm(up); e = np.cross(up, n); h, w = half * 1.34, half * 1.05 * scale; s = np.linspace(0, 2 * math.pi, 65)[:-1]; sq = lambda q, k: np.sign(q) * np.abs(q) ** k; line = o + (sq(np.cos(s), .42) * w)[:, None] * e + (sq(np.sin(s), .42) * h)[:, None] * up + n * .0030; rope(d, mat, line, np.repeat(n[None], 64, 0), .0034 * scale, 1, seg=10, lift=0, tone=.62)
    t = np.linspace(-1.02, 1.10, 24); line = o + (t * w)[:, None] * e + (.0040 + .0030 * np.exp(-((t - .3) / .7) ** 2))[:, None] * n; rope(d, mat, line, np.repeat(n[None], 24, 0), .0022 * scale, 1, seg=8, close=False, lift=0, tone=.66)


# ---------- atkı
def drop(face, x, z, start=.60):
    """Önden kumaşa iner; boynun üstünde kalan sıralar altındakinin önünde durur."""
    y = np.full(x.shape, np.nan)
    for i in np.ndindex(x.shape):
        h = face.ray_cast((float(x[i]), start, float(z[i])), (0, -1, 0), start + .02)
        if h[0] is not None: y[i] = h[0][1]
    for r in range(len(y) - 2, -1, -1): y[r] = np.where(np.isnan(y[r]) | (y[r] < y[r + 1] - .02), y[r + 1] - .002, y[r])
    return y


def scarf(d, V, F, E, EF, body, face):
    """Kum rengi boyun örtüsü: iki kat gevşek sarılı, ucu göğse düşer."""
    c0 = np.array([0, .004]); tr = tree(np.concatenate([V, E, body.v, body.hv]), np.concatenate([q for q in (np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]), np.concatenate([EF[:, [0, 1, 2]], EF[:, [0, 2, 3]]]) + len(V), body.f + len(V) + len(E), body.hf + len(V) + len(E) + len(body.v))])); n = 120; a = np.linspace(0, 2 * math.pi, n, endpoint=False); zs = np.linspace(1.50, 1.68, 19); T = np.zeros((19, n))
    for i, z in enumerate(zs):
        for j in range(n):
            v = np.array([math.cos(a[j]), math.sin(a[j]), 0]); got = tr.ray_cast((c0[0], c0[1], z), v.tolist(), .3); got = got if got[0] is not None else (None, None, None, .13); T[i, j] = min(got[3], .150)
    skin = tree(body.v, body.f)
    for i, z in enumerate(zs):
        for j in range(n):
            v = np.array([math.cos(a[j]), math.sin(a[j]), 0]); got = skin.ray_cast((c0 + v[:2] * .30).tolist() + [z], (-v).tolist(), .3)[3]; T[i, j] = np.clip(.30 - got if got is not None else T[i, j], .060, .148)
    for _ in range(8): T = np.maximum(T, .5 * T + .25 * (np.roll(T, 1, 1) + np.roll(T, -1, 1)))
    for _ in range(10): T = .5 * T + .25 * (np.roll(T, 1, 1) + np.roll(T, -1, 1)); T[1:-1] = .5 * T[1:-1] + .25 * (T[:-2] + T[2:])
    def R(z, ang): u = np.clip((z - zs[0]) / (zs[1] - zs[0]), 0, 17.999); v = (ang / (2 * math.pi) * n) % n; i, j = u.astype(int), v.astype(int) % n; fu, fv = u - i, v - np.floor(v); k = (j + 1) % n; return (T[i, j] * (1 - fv) + T[i, k] * fv) * (1 - fu) + (T[i + 1, j] * (1 - fv) + T[i + 1, k] * fv) * fu
    turns = 2.45; s = np.linspace(0, turns * 2 * math.pi, int(turns * 220)); w = np.linspace(-1, 1, 45); A, W = np.meshgrid(s, w, indexing="ij"); k = A / (2 * math.pi); ang = math.radians(70) + A; high = .021 * np.cos(ang) ** 2 - .010 * np.sin(ang)      # yanlarda omza çıkar, önde göğse iner
    mid = np.interp(k, [0, .8, 1.6, 2.45], [1.592, 1.606, 1.584, 1.578]) + high + .006 * np.sin(ang * 2 + 1.7 * k); half = np.interp(k, [0, .8, 1.6, 2.2, 2.45], [.026, .030, .036, .038, .030]) + .004 * np.sin(A * 1.3 + 1); fold = np.zeros_like(A)
    for m, amp, slow, ph in ((1.6, .0080, .50, .4), (2.7, .0052, .90, 2.0), (4.6, .0024, 1.40, 4.0)): fold += amp * np.abs(np.sin(math.pi * (W * m / 2 + .44 * np.sin(A * slow + ph) + .18 * np.sin(A * slow * 2.6 + 2 * ph)))) ** .7
    round_ = .016 * np.sqrt(np.clip(1 - W ** 2, 0, 1)); z = mid + half * W; r = R(np.clip(z, zs[0], zs[-1]), ang) + .0050 + .0085 * k + fold + round_ - .006 * np.abs(W) ** 6; r = np.where(k > turns - .15, r - .010 * step(turns - .15, turns, k), r)
    for _ in range(2): r[1:-1] = .5 * r[1:-1] + .25 * (r[:-2] + r[2:])
    P = np.stack([c0[0] + r * np.cos(ang), c0[1] + r * np.sin(ang), z], -1); Q = P.reshape(-1, 3); K = outward(Q, grid(P), np.stack([0 * z + c0[0], 0 * z + c0[1], z], -1).reshape(-1, 3)); uv = np.stack([A * .13, W * .10], -1).reshape(-1, 2) / UVS; d.add("battal_scarf", Q, K, uv, .5, .12 + .2 * (fold / .012).ravel() * 0); d.add("battal_scarf", Q - normals(Q, K) * .0018, K[:, ::-1], uv, .42, .3, .5)
    for j, (x0, lean, long, wide) in enumerate(((.040, .030, .215, .115), (.012, -.018, .150, .100))):                        # sarkan uçlar
        u, v = np.linspace(0, 1, 90), np.linspace(-1, 1, 35); U, X = np.meshgrid(u, v, indexing="ij"); x = x0 + lean * U + X * (.42 + .58 * step(0, .75, U)) * wide / 2 + .005 * np.sin(U * 5 + j * 2); zz = 1.572 - .010 * j - long * U - .010 * X * U; y = drop(face, x, zz)
        for _ in range(16): y[1:-1] = np.maximum(y[1:-1], .5 * y[1:-1] + .25 * (y[:-2] + y[2:])); y[:, 1:-1] = np.maximum(y[:, 1:-1], .5 * y[:, 1:-1] + .25 * (y[:, :-2] + y[:, 2:]))
        top = c0[1] + float(R(np.array([1.57]), np.array([math.pi / 2]))[0]) + .034; y = np.maximum(y + .0095 + .006 * (1 - j), (top - .010 * j) * (1 - step(.02, .34, U)) + (y + .0095) * step(.02, .34, U)) + (.0075 * np.cos(X * 7.5 + 1.3 * np.sin(U * 4 + j)) + .0030 * np.sin(X * 15 + U * 6)) * (1 - .35 * U); P = np.stack([x, y, zz], -1); Q = P.reshape(-1, 3); K = outward(Q, grid(P), Q - [0, .1, 0]); uv = np.stack([U * long + .4 * j, X * wide / 2], -1).reshape(-1, 2) / UVS; d.add("battal_scarf", Q, K, uv, .5, .10 + .25 * U.ravel() ** 3); d.add("battal_scarf", Q - normals(Q, K) * .0018, K[:, ::-1], uv, .42, .3, .5)
        for i, m in enumerate(np.linspace(0, 34, 25).astype(int)):                          # saçak
            q = np.linspace(0, 1, 9); L = .030 + RNG.uniform(-.005, .005); line = P[-1, m] + np.stack([RNG.normal(0, .0028) * q ** 2, .002 * np.sin(q * 3 + i) + .001, -L * q], -1); rope(d, "battal_thread", line, np.repeat([[0, 1., 0]], 9, 0), .0016, 2, .011, 4, close=False)


# ---------- kolluk ve çizme
def bracers(d, E, EF, body):
    """Ön kolu saran kalın deri: üç kayış, sıra sıra perçin, kabartma orta şerit."""
    arm = Arm(body); mid = E[EF].mean(1); s, far = arm.along(mirror(mid)); near = EF[(s > 1.1) & (np.abs(mid[:, 0]) > .3)]; skin = tree(body.v, body.f)
    for side in (1., -1.):
        m = np.array([side, 1., 1.]); up = arm.b * m; e1 = np.cross(up, [0, 0, 1.]); e1 /= np.linalg.norm(e1); e2 = np.cross(up, e1); o = arm.p[1] * m; n = 120; a = np.linspace(0, 2 * math.pi, n, endpoint=False); ts = np.linspace(.36, .93, 30); R = np.zeros((30, n))
        for i, t in enumerate(ts):
            for j in range(n): v = math.cos(a[j]) * e1 + math.sin(a[j]) * e2; got = skin.ray_cast((o + up * t * arm.lb + v * .16).tolist(), (-v).tolist(), .16)[3]; R[i, j] = .16 - got if got is not None else .04
        for _ in range(12): R = .5 * R + .25 * (np.roll(R, 1, 1) + np.roll(R, -1, 1)); R[1:-1] = .5 * R[1:-1] + .25 * (R[:-2] + R[2:])
        flare = .0075 + .0060 * step(.52, .36, ts) + .0025 * step(.86, .93, ts); S = R + flare[:, None]; edge = np.array([-.0060, -.0022, 0.]); A = np.append(a, 2 * math.pi); S = np.concatenate([S, S[:, :1]], 1); pts = lambda q, e, h=0.: o + up * (q * arm.lb + h) [..., None] * 1. if False else None
        def at(i, w, e): return o + up * ts[i] * arm.lb + (S[i] + e)[:, None] * (np.cos(A)[:, None] * e1 + np.sin(A)[:, None] * e2)
        rows = [at(0, 0, -.0070), at(0, 0, -.0010)] + [at(i, 0, .0006 * math.sin(i * 1.9) + (.0016 if i in (1, 2, 27, 28) else 0)) for i in range(30)] + [at(29, 0, -.0010), at(29, 0, -.0070)]; rows[1] = rows[1] - up * .0014; rows[-2] = rows[-2] + up * .0014; G = np.stack(rows); W = G.reshape(-1, 3); core = o + up * ((W - o) @ up)[:, None]; L = np.concatenate([[ts[0], ts[0]], ts, [ts[-1], ts[-1]]]) * arm.lb; d.add("battal_leather", W, outward(W, grid(G), core), np.stack(np.broadcast_arrays(A[None] * .045, L[:, None]), -1).reshape(-1, 2) / UVS, np.clip(.48 + .10 * np.sin(np.repeat(np.arange(len(G)), n + 1) * 2.3 + np.tile(A, len(G)) * 3), 0, 1), .30)
        tr = tree(W, grid(G))
        for t in (.44, .645, .86):
            C = o + up * t * arm.lb; reach, r = strap(d, tr, C, (e1, e2, up), .0088, .0006, .0026, "battal_belt", .16, n=120, smooth_=4, stitch=False); buckle(d, reach, math.atan2(e2[1], e1[1]) + .5 * side, .0088, .0030, .85)
            for q in np.linspace(0, 2 * math.pi, 10, endpoint=False): stud(d, reach(np.array([q]), np.array([0.]), np.array([.0032]))[0], C, up, .0030)
        for t in (.54, .75):
            for q in np.linspace(0, 2 * math.pi, 12, endpoint=False): c = o + up * t * arm.lb; i = int(np.abs(ts - t).argmin()); v = math.cos(q) * e1 + math.sin(q) * e2; stud(d, o + up * ts[i] * arm.lb + v * (np.interp(q, A, S[i]) + .0003), c, up, .0036, "battal_brass")


def stud(d, p, c, up, r=.0032, mat="battal_iron"):
    """Yuvarlak başlı perçin."""
    n = p - c; n -= up * (n @ up); n /= np.linalg.norm(n); u = np.cross(up, n); q, b = np.meshgrid(np.linspace(math.pi / 2, 0, 6), np.linspace(0, 2 * math.pi, 13), indexing="ij"); G = p + r * (.60 * np.cos(q)[..., None] * n + (np.sin(q) * np.cos(b))[..., None] * u + (np.sin(q) * np.sin(b))[..., None] * up); W = G.reshape(-1, 3); d.add(mat, W, outward(W, grid(G), p - n * r), np.stack([b, q], -1).reshape(-1, 2) * r / UVS, .64, .2)


def boots(d, body, top=.468, bands=((.115, .004, .24), (.405, .004, .0))):
    """Dize kadar deri çizme: bilekte kırışık, iki kayış, dikişli taban."""
    left = body.v[:, 0] > 0; low = (body.v[:, 2] < .60) & left & (body.v[:, 0] < .30); fv, ff, _ = compact(body.v, body.f[low[body.f].all(1)]); f = Field((.012, -.145, -.04), (.295, .31, .56), .0040); base = f.of(fv, ff, .04); z = np.broadcast_to(f.z, base.shape); Vc, Fc = f.skin(blur(base - ramp(z, (0, .0085), (.12, .0100), (.25, .0100), (.38, .0125), (.47, .0165)), 4)); Vc, Fc = carve(Vc, Fc, lambda c: c[:, 2] < top + .022 * np.sin(np.arctan2(c[:, 1] - .005, c[:, 0] - .12)), 200); Vc = smooth(even(Vc, Fc, rims(Fc), 14), edges(Fc), 5)
    ball, heel, toe = body.bones["ball_l"], fv[:, 1].min(), fv[fv[:, 2] < .05][:, 1].max(); cy = np.interp(Vc[:, 2], [.05, .20, .47], [.0, -.004, .006]); a = np.arctan2(Vc[:, 1] - cy, Vc[:, 0] - .128); crease = .0030 * np.exp(-((Vc[:, 2] - .125) / .040) ** 2) * np.sin(Vc[:, 2] * 260 + 1.6 * np.sin(a * 2) + a) + .0014 * step(.15, .22, Vc[:, 2]) * step(.44, .34, Vc[:, 2]) * np.sin(Vc[:, 2] * 95 + 2.2 * np.sin(a * 2 + 1)) + .0012 * np.exp(-((Vc[:, 1] - ball[1]) / .02) ** 2) * np.sin(Vc[:, 1] * 420) * step(.02, .045, Vc[:, 2])
    Vc = Vc + normals(Vc, Fc) * crease[:, None]; q = np.clip((Vc[:, 1] - ball[1]) / (toe - ball[1]), 0, 1.3); cx = ball[0] + .010; Vc[:, 0] = cx + (Vc[:, 0] - cx) * (1 - .34 * q ** 2); Vc[:, 1] += .014 * q ** 3; Vc[:, 2] = np.maximum(Vc[:, 2], -.0060) + .010 * q ** 2.6
    for m in (np.array([1., 1, 1]), np.array([-1., 1, 1])):
        W, G = Vc * m, Fc if m[0] > 0 else Fc[:, ::-1]; d.add("battal_leather", W, G, np.stack([a * .075, Vc[:, 2] + np.maximum(0, Vc[:, 1] - .06)], 1) / UVS if False else np.stack([Vc[:, 0] + .7 * Vc[:, 1], Vc[:, 2] + .5 * Vc[:, 1]], 1) / UVS, np.clip(.50 + 26 * crease, 0, 1), np.clip(.14 + 5 * (.07 - Vc[:, 2]), 0, .9), .45); tr = tree(W, G)
        for l in rims(G)[:1]:
            hem(d, "battal_leather", W, G, l, .0038, .014, .42, .3); M, out = border(W, G, l); p = along(W[l], .0050); g = [np.linalg.norm(W[l] - u, axis=1).argmin() for u in p]
            for deep in (.010, .016): s = p - out[g] * deep; s, nr = inside(W, G, s, .0006, tr); stitches(d, "battal_thread", s, s + (np.roll(s, -1, 0) - s) * .62, nr, .0008)
        for h, y, tilt in bands:
            up = np.array([0, -tilt, 1.]); up /= np.linalg.norm(up); e1 = np.array([1., 0, 0]); e2 = np.cross(up, e1); C = np.array([.128 * m[0], y, h]); reach, r = strap(d, tr, C, (e1, e2, up), .0105, .0010, .0030, "battal_belt", .14, n=140, smooth_=6, stitch=False); buckle(d, reach, 0. if m[0] > 0 else math.pi, .0105, .0036, .95)
        c = np.array([ball[0] - .008, .055]); T, _ = ring_table([tree(Vc, Fc)], np.array([.0045, .0065, .0085]), lambda z: np.array([c[0], c[1], z]), 120, .20); b = np.linspace(0, 2 * math.pi, 240, endpoint=False); r = T(np.full(240, .0065), b)
        for _ in range(5): r = .5 * r + .25 * (np.roll(r, 1) + np.roll(r, -1))
        q2 = np.clip((c[1] + r * np.sin(b) - ball[1]) / (toe - ball[1]), 0, 1.4)
        for lift, rad, more in ((.0050, .0036, .0022), (-.0010, .0046, .0026), (-.0060, .0046, .0020)): P = np.stack([c[0] + (r + more) * np.cos(b), c[1] + (r + more) * np.sin(b), lift + .010 * q2 ** 2.6], -1) * m; rope(d, "battal_sole", P, np.stack([np.cos(b), np.sin(b), 0 * b], -1) * m, rad, 1, seg=8, lift=0, tone=.45)


# ---------- kemik ağırlıkları
def parts_of(E, n):
    """Bağlı parçaların numarası (en küçük nokta numarası)."""
    top = np.arange(n)
    while True:
        a, b = top[E[:, 0]], top[E[:, 1]]
        if (a == b).all(): return top
        low = np.minimum(a, b); np.minimum.at(top, a, low); np.minimum.at(top, b, low); top = top[top[top]]


def weigh(body, ob, folder, links):
    """Cübbe ve zırh gövdeye, kolları kola uyar; belden aşağısı zincir kemiklerinindir. Pullar, perçinler, kayışlar tek parça gider: altındaki zırhın ağırlığını alır, eğilip bükülmez."""
    start = time.time(); me = ob.data; n = len(me.vertices); P = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3).astype(float) * [1, -1, 1]; N = np.empty(n * 3, np.float32); me.vertices.foreach_get("normal", N); N = N.reshape(-1, 3).astype(float) * [1, -1, 1]
    m = len(me.polygons); mi, ls, lt = (np.empty(m, np.int32) for _ in range(3)); me.polygons.foreach_get("material_index", mi); me.polygons.foreach_get("loop_start", ls); me.polygons.foreach_get("loop_total", lt); lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv); mat = np.zeros(n, int); mat[lv] = np.repeat(mi, lt); names = [q.name for q in me.materials]; of = lambda *k: np.isin(mat, [names.index(q) for q in k if q in names])
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.fbx_import(filepath=folder + "/body.fbx"); src = next(o for o in bpy.data.objects if o.type == "MESH"); bones = [g.name for g in src.vertex_groups]; W = np.zeros((len(body.v), len(bones)), np.float32)
    for v in src.data.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    W /= np.maximum(1e-6, W.sum(1))[:, None]; arm = Arm(body); q = body.v; t, _ = arm.along(mirror(q)); hand = (np.abs(q[:, 0]) > .33) & (t > 1.75); limb = (t > .05) & (np.abs(q[:, 0]) > .19); pick = np.random.default_rng(3).random(len(q)) < .30; count = len(bones)

    def tree_of(rows, at):
        tr = KDTree(len(rows)); [tr.insert(at[i].tolist(), int(i)) for i in rows]; tr.balance(); return tr
    trees = {k: tree_of(np.flatnonzero(pick & on), q) for k, on in {"govde": ~limb & (q[:, 2] > .87), "kol": limb & ~hand & (q[:, 2] > .95), "etek": (np.abs(q[:, 0]) < .30) & (q[:, 2] < 1.25) & ~hand, "ayak": (q[:, 2] < .56) & (np.abs(q[:, 0]) < .30)}.items()}

    def near(k, rows, K=48):
        ids, dist = np.empty((len(rows), K), np.int64), np.empty((len(rows), K)); find = trees[k].find_n; out = []
        for r, p in enumerate(P[rows].tolist()): got = find(p, K); ids[r] = [g[1] for g in got]; dist[r] = [g[2] for g in got]
        d0 = dist[:, :1]; g = np.exp(-((dist - d0) / np.maximum(.012, .60 * d0)) ** 2); g /= g.sum(1)[:, None]
        for a in range(0, len(rows), 8000): w = np.einsum("ij,ijk->ik", g[a:a + 8000], W[ids[a:a + 8000]]); top = np.argpartition(-w, 8, 1)[:, :8]; v = np.take_along_axis(w, top, 1); out.append((top, v / v.sum(1)[:, None]))
        return np.concatenate([o[0] for o in out]), np.concatenate([o[1] for o in out])

    E = pairs(lv, ls, lt); x, z = np.abs(P[:, 0]), P[:, 2]; s, far = arm.along(mirror(P)); big = large(E, n); hide, robe = big & of("battal_hide"), big & of("battal_robe"); sleeve, grip = sleeves(P, N, E, arm, hide, robe); label = parts_of(E, n); size = np.bincount(label, minlength=n); mid = np.stack([np.bincount(label, P[:, k], n) for k in range(3)], 1) / np.maximum(1, size)[:, None]; mid = mid[label]
    shoe = (z < .56) & of("battal_leather", "battal_sole", "battal_belt", "battal_iron", "battal_thread") & (x < .32); cuff = of("battal_leather", "battal_belt", "battal_iron", "battal_brass") & (x > .33) & (z > .80); on_hide, on_robe = tree_of(np.flatnonzero(hide), P), tree_of(np.flatnonzero(robe), P); like = np.full(n, -1); found = {}
    for i in np.flatnonzero(of("battal_scale", "battal_rivet")):                               # pul ve perçini tek parça
        if label[i] not in found: found[label[i]] = on_hide.find(mid[i].tolist())[1]
        like[i] = found[label[i]]
    for i in np.flatnonzero(((of("battal_hide") & ~big) | of("battal_belt", "battal_iron", "battal_edge", "battal_thread", "battal_brass")) & ~shoe & ~cuff): like[i] = on_hide.find(P[i].tolist())[1]
    for i in np.flatnonzero(of("battal_robe") & ~big): like[i] = on_robe.find(P[i].tolist())[1]
    tail = of("battal_scarf") & (z < 1.545)
    own = like < 0; use = np.where(sleeve | cuff, "kol", np.where(z > 1.12, "govde", "etek")); use = np.where(shoe, "ayak", use); use = np.where(of("battal_scarf"), "govde", use); wi, ww = np.zeros((n, 8), np.uint16), np.zeros((n, 8), np.float32)
    for k in trees:
        rows = np.flatnonzero((use == k) & own)
        if len(rows): wi[rows], ww[rows] = near(k, rows)
    rows = np.flatnonzero(sleeve & (grip < 1)); ti, tw = near("govde", rows); wi[rows], ww[rows] = blend(count, (wi[rows], ww[rows], grip[rows]), (ti, tw, 1 - grip[rows])); print("AGIRLIK %.0f sn" % (time.time() - start), flush=True)
    pit = np.array([.21, -.01, 1.42]); arm_far = np.linalg.norm(np.stack([x, P[:, 1], z], 1) - pit, axis=1); much = np.where(hide | robe, np.maximum(.80 * step(1.13, 1.05, z) * step(.90, .98, z) * (~sleeve), .85 * step(.22, .11, arm_far) * np.where(sleeve, 1, step(1.33, 1.41, z))), 0.); much = np.where(sleeve, np.maximum(much, .6 * step(1.05, .75, grip)), much); spread(P, E, wi, ww, much, count, 70); spread(P, E, wi, ww, np.where(of("battal_salvar"), .95 * step(.150, .085, x) * step(.42, .55, z), 0.), count, 200)
    calm = [i for i, b in enumerate(bones) if b.startswith(("clavicle", "upperarm", "lowerarm"))]; rows = np.flatnonzero(own & (z > 1.46) & (x < .20) & (hide | robe | of("battal_scarf"))); share = np.isin(wi[rows], calm) * ww[rows]; take = share * np.where(of("battal_scarf")[rows], 1., .25 * step(.17, .11, x[rows]) * step(1.46, 1.53, z[rows]))[:, None];          # zırhın boyun kenarı omuzla iner; omurgada kalsa kol sarkınca havada durur
    wi[rows], ww[rows] = blend(count, (wi[rows], ww[rows] - take, np.ones(len(rows))), (np.full((len(rows), 1), bones.index("spine_05" if "spine_05" in bones else "spine_04")), take.sum(1)[:, None], np.ones(len(rows))))
    chest = bones.index("spine_05" if "spine_05" in bones else "spine_04"); rows = np.flatnonzero(of("battal_scarf")); down = step(1.60, 1.53, z[rows]); wi[rows], ww[rows] = blend(count, (wi[rows], ww[rows], 1 - down), (np.full((len(rows), 1), chest), np.ones((len(rows), 1)), down))      # ucu göğüsle gider, boynu saran kısım boyunla
    names_ = bones + [q[0] for q in links]; pelvis = bones.index("pelvis"); keep = 1 - (1 - step(1.00, 1.16, z)) * (1 - grip); keep = np.where(shoe | cuff | of("battal_salvar", "battal_scarf"), 1., keep)
    for ring, sel in (("etek", robe & (keep < 1)), ("cubbe", hide & (keep < 1))): rows = np.flatnonzero(sel); ci, cw = ride(P[rows], ring, names_.index(ring + "_00_0"), pelvis); wi[rows], ww[rows] = blend(len(names_), (wi[rows], ww[rows], keep[rows]), (ci, cw, 1 - keep[rows])); print("ZINCIR %s %d nokta" % (ring, len(rows)), flush=True)
    rows = np.flatnonzero(~own); wi[rows], ww[rows] = wi[like[rows]], ww[like[rows]]; bones = names_
    with open(folder + "/kostum_kemik.bin", "wb") as f: f.write(np.uint32(n).tobytes()); f.write((P * 100).astype(np.float32).tobytes()); f.write(wi.tobytes()); f.write(ww.tobytes())
    json.dump({"bones": bones, "chains": [[a, b, (c * 100).round(4).tolist()] for a, b, c in links]}, open(folder + "/kostum_kemik.json", "w")); C = body.v[body.f].mean(1); t, _ = arm.along(mirror(C)); gone = ~(((t > 1.80) & (np.abs(C[:, 0]) > .33)) | ((C[:, 2] > 1.56) & (np.abs(C[:, 0]) < .12)))          # eller ve boyun görünür
    with open(folder + "/ten.bin", "wb") as f: f.write(np.uint32(gone.sum()).tobytes()); f.write((C[gone] * 100).astype(np.float32).tobytes())
    print("KEMIK %d nokta, %d kemik; gizlenen ten %d / %d ucgen, %.0f sn" % (n, len(bones), gone.sum(), len(gone), time.time() - start), flush=True)


def reweigh(body, folder):
    """Dikilmiş kostümün (kostum.blend) yalnız kemik ağırlıklarını yeniler."""
    bpy.ops.wm.open_mainfile(filepath=folder + "/kostum.blend"); d = json.load(open(folder + "/kostum_dikis.json")); weigh(body, next(o for o in bpy.data.objects if o.type == "MESH"), folder, [(a, b, np.array(c)) for a, b, c in d["links"]])


COLOR = {"battal_robe": (.13, .18, .32), "battal_hide": (.26, .16, .10), "battal_scale": (.46, .47, .50), "battal_rivet": (.70, .52, .24), "battal_edge": (.20, .12, .07), "battal_belt": (.24, .14, .08), "battal_leather": (.30, .18, .10), "battal_sole": (.12, .08, .06), "battal_scarf": (.70, .60, .42), "battal_thread": (.62, .52, .36), "battal_iron": (.40, .40, .42), "battal_brass": (.72, .52, .22), "battal_salvar": (.24, .20, .16)}


def dress(body, folder, prev=None):
    start = time.time(); d = Dress(); e, c, s = (np.load(folder + "/k_%s.npz" % n) for n in ("cubbe", "zirh", "salvar")); EV, EF, EU, V, F = e["v"], e["f"], e["u"], c["v"], c["f"]; V, EV = settle(neat(V, F), F), settle(neat(EV, EF), EF); EV, under = tuck(EV, V, F); EV = np.where((under > .012)[:, None], smooth(EV, edges(EF), 2), EV); print("ALTA %.0f sn" % (time.time() - start), flush=True)
    mid = EV[EF].mean(1); t, _ = Arm(body).along(mirror(mid)); arm = (t > .75) & (np.abs(mid[:, 0]) > .30); seen, share = shown(EV, EF, V, F); keep = whole(EV, EF, (under[EF].min(1) < .11) & (seen | arm)) & ~((t > 1.62) & (np.abs(mid[:, 0]) > .33)); print("CUBBE %d ucgenden %d dikildi, gorunen %.2f, %.0f sn" % (len(EF), keep.sum(), share, time.time() - start), flush=True); W, K, used = compact(EV, EF[keep]); d.add("battal_robe", W, K, weave(EU, body)(EF)[keep], .5, .06 + .55 * step(.60, .33, W[:, 2]), .28)
    for l in rims(EF):
        if EV[l][:, 2].mean() < .6: hem(d, "battal_robe", EV, EF, l, .0024, .016, .5, .5)
    uv = weave(V, body)(F); d.add("battal_hide", V, F, uv, .5, .25, .10); N = normals(V, F); at = V[F].mean(1); reach, _ = Arm(body).along(mirror(at)); low = (at[:, 2] < 1.02) | ((reach > .25) & (np.abs(at[:, 0]) > .27)); Q, G, _ = compact(V - N * .0045, F[low]); d.add("battal_hide", Q, G[:, ::-1], uv[low][:, ::-1], .42, .35, .12); tr = tree(V, F)
    for l in rims(F):                                                                       # deri kenar şeridi, iki sıra dikiş
        M, out = border(V, F, l); hem(d, "battal_hide", V, F, l, .0050, .014, .45, .3); i = KDTree(len(l)); [i.insert(q.tolist(), k) for k, q in enumerate(V[l])]; i.balance(); high = .0062; rows = []
        for deep, up in ((-.0012, -.002), (-.0012, high * .8), (.002, high), (.0125, high), (.0150, high * .75), (.0155, .0)): rows.append(V[l] - out * deep + M * up)
        G = np.stack(rows); G = np.concatenate([G, G[:, :1]], 1); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(G[2], axis=0), axis=1))]); Z = G.reshape(-1, 3); K = grid(G); ref = np.concatenate([V[l], V[l][:1]]); K = outward(Z, K, np.tile(ref - np.concatenate([M, M[:1]]) * .01, (6, 1))); d.add("battal_edge", Z, K, np.stack(np.broadcast_arrays(np.array([0, .008, .012, .022, .025, .031])[:, None], L[None]), -1).reshape(-1, 2) / UVS, .5, .3, .6)
        q = along(V[l], .0058); g = np.array([i.find(a.tolist())[1] for a in q]); q = q - out[g] * .0072 + M[g] * (high + .0004); stitches(d, "battal_thread", q, q + (np.roll(q, -1, 0) - q) * .62, M[g], .0008)
    scales(d, V, F, body); P = np.concatenate([p[1] for p in d.parts if p[0] in ("battal_hide", "battal_scale")]); n = 0; K = []
    for p in d.parts:
        if p[0] in ("battal_hide", "battal_scale"): K.append(np.concatenate([p[2][:, [0, 1, 2]], p[2][:, [0, 2, 3]]]) + n); n += len(p[1])
    outer = tree(P, np.concatenate(K)); at, r = strap(d, outer, (0, CY, WAIST), ((1., 0, 0), (0, 1., 0), (0, 0, 1.)), .0290, .0004, .0046, far=.33, bulge=.10, n=300, smooth_=14); buckle(d, at, math.radians(90), .0290, .0052, 1.)
    for q in np.linspace(0, 2 * math.pi, 22, endpoint=False):
        if abs(q - math.pi / 2) > .22: stud(d, at(np.array([q]), np.array([0.]), np.array([.0056]))[0], np.array([0, CY, WAIST]), np.array([0, 0, 1.]), .0048, "battal_brass")
    scarf(d, V, F, EV, EF, body, outer); bracers(d, EV, EF, body); boots(d, body); SV, SF = s["v"], s["f"]; d.add("battal_salvar", SV, SF, np.stack([np.arctan2(SV[:, 0] - np.sign(SV[:, 0]) * .115, SV[:, 1]) * .11, SV[:, 2]], 1) / UVS, .5, .2, .34); print("DIKIS %.0f sn" % (time.time() - start), flush=True)
    d.shade([(body.av, body.af)], rays=8); ob = d.export("BattalKostum", folder); links = chains(EV, EF, V, F); ob.name = "BattalKostum"; json.dump(dict(links=[[a, b, c.tolist()] for a, b, c in links]), open(folder + "/kostum_dikis.json", "w")); bpy.ops.wm.save_as_mainfile(filepath=folder + "/kostum.blend", compress=False); weigh(body, ob, folder, links)
    if prev:
        parts = [(body.av, body.af, (.75, .52, .40))] + [(p[1], p[2], COLOR.get(p[0], (.5, .5, .5))) for p in d.parts]; preview(parts, prev + "/on_btam", ((0, 0), (180, 0), (90, 0), (-35, 8)), (0, .02, .95), 1.96, (640, 1180)); preview(parts, prev + "/on_byakin", ((18, 4), (-25, 4)), (0, .05, 1.36), .72, (900, 900)); preview(parts, prev + "/on_bayak", ((35, 14), (-40, 10)), (0, .03, .28), .74, (900, 900))
