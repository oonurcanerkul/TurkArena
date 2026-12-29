"""Aşkar'ın yelesi, perçemi, kuyruğu, bilek tüyü, taç kılı, kulak içi, kirpiği ve örtü saçağı.
Metre: +X hayvanın solu, +Y önü, +Z yukarı; ayaklar z = 0, cidago 1,59 m.
Kullanım: blender -b --factory-startup -P Art/horse_hair.py -- <çalışma klasörü>"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import horse as H; import donkey as D; import donkey_rig as K; import horse_rig as R; from horse import EYE, EYE_R, FACE, LID, LONG, NOSE, OUT, POLL, SLIT; from tailor import normals, step, tree

RNG = np.random.default_rng(41)
X = np.array([1., 0., 0.])
COPPER = np.array([.24, .075, .028])                                                       # al-bakır yele ve perçem
TAIL_COL = np.array([.052, .023, .014])                                                    # koyu kahve kuyruk, onaylı görseldeki gibi
NAVY, GOLD = np.array([.02, .04, .11]), np.array([.42, .29, .11])                          # örtü saçağı: lacivert ve soluk altın


def tri(F):
    return F if F.shape[1] == 3 else np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])


def area_sum(V, F, w):
    """Ağırlıklı yüzey alanı: iki parça arasında tel sayısı paylaştırmak için."""
    T = tri(F); a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1); return float((a * w[T].mean(1)).sum())


def dyed(C, spread=.22, bright=.04, at=None):
    """Tel tel log-normal ton farkı ve yüzde 4 açık tel."""
    m = np.exp(RNG.normal(0, spread, len(C))) * np.where(RNG.random(len(C)) < bright, 1.45, 1.)
    if at is not None: m *= 1. + .12 * D.noise(at, .035, 31)
    return np.clip(C * m[:, None], .004, .90)


def clumps(P, lead):
    """Her teli en yakın tutam önderine bağlar: (tutam no, önder indeksi)."""
    from mathutils.kdtree import KDTree
    m = len(lead); t = KDTree(m)
    for i, p in enumerate(P[lead].tolist()): t.insert(p, i)
    t.balance(); cid = np.array([t.find(p)[1] for p in P.tolist()]); return cid, lead[cid]


def spread_leads(order, m):
    """Sıra boyunca eşit aralıklı m tutam önderi seçer."""
    idx = np.argsort(order); m = max(1, min(m, len(idx)))
    return np.array([c[RNG.integers(len(c))] for c in np.array_split(idx, m)])


def grow(P, M, T, L, dip=.0006):
    """Birim teğet dizisini toplayıp tam boyda eğri kurar."""
    T = T / np.maximum(1e-6, np.linalg.norm(T, axis=2, keepdims=True))
    d = T * (L / T.shape[1])[:, None, None]
    return np.concatenate([np.zeros((len(P), 1, 3)), np.cumsum(d, axis=1)], axis=1) + P[:, None] - M[:, None] * dip


def push(S, wall, gap=.0035, reach=.08):
    """Kök hariç her noktayı çarpışma kabuğunun dışına (en az 3 mm) iter, sonra bir kez yumuşatır."""
    S = S.copy(); fn = wall.find_nearest; pts = S[:, 1:].reshape(-1, 3).tolist()
    for i, p in enumerate(pts):
        loc, n, _, d = fn(p, reach)
        if loc is None: continue
        h = (p[0] - loc[0]) * n[0] + (p[1] - loc[1]) * n[1] + (p[2] - loc[2]) * n[2]
        if d < gap:
            if h < gap:
                k = gap - h; pts[i] = (p[0] + n[0] * k, p[1] + n[1] * k, p[2] + n[2] * k)
        elif h < -.35 * d:
            pts[i] = (loc[0] + n[0] * gap, loc[1] + n[1] * gap, loc[2] + n[2] * gap)
    S[:, 1:] = np.asarray(pts, float).reshape(S.shape[0], S.shape[1] - 1, 3)
    if S.shape[1] > 2: S[:, 1:-1] = .5 * S[:, 1:-1] + .25 * (S[:, :-2] + S[:, 2:])
    return S


def mane(sets, wall):
    """Yele: ense-cidago tepe çizgisi, 6500 tel, 10 nokta, sağa (-X) ve geriye (-Y) taralı, %10 sola taşar."""
    cutp, way = np.array([0., .980, 1.620]), np.array([0., .86, .51])
    pool = []
    for name, sign in (("beden", -1), ("bas", 1)):
        V, F, C, N = sets[name]; side = (V - cutp) @ way
        w = step(.018, .007, np.abs(V[:, 0])) * step(.495, .525, V[:, 1]) * step(1.225, 1.195, V[:, 1]) * step(.20, .55, N[:, 2]) * (V[:, 2] > 1.45) * (side * sign >= 0)
        pool.append((V, F, C, w, area_sum(V, F, w)))
    tot = pool[0][4] + pool[1][4]; n0 = int(round(6500 * pool[0][4] / tot)); counts = (n0, 6500 - n0)
    Ps, Ms, Cs = [], [], []
    for (V, F, C, w, _), cnt in zip(pool, counts):
        if cnt > 0: p, m, c = K.pick(V, F, C, w, cnt); Ps.append(p); Ms.append(m); Cs.append(c)
    P, M, K0 = np.concatenate(Ps), np.concatenate(Ms), np.concatenate(Cs)
    n = len(P); left = RNG.random(n) < .10; u = np.linspace(0, 1, 10); qm = .5 * (u[:-1] + u[1:])
    S = np.empty((n, 10, 3))
    for mask, side, n_clump in ((~left, -1., 24), (left, 1., 10)):
        ids = np.flatnonzero(mask); k = len(ids)
        if not k: continue
        p, m = P[ids], M[ids]; lead = spread_leads(p[:, 1], n_clump); cid, own = clumps(p, lead); nc = len(lead)
        c_len = RNG.uniform(.86, 1.14, nc)[cid]; c_back = RNG.uniform(.42, .85, nc)[cid]; c_side = RNG.uniform(.35, .62, nc)[cid]
        c_lift = RNG.uniform(.78, 1.28, nc)[cid]; c_wave = RNG.uniform(0, 2 * math.pi, nc)[cid]
        base = np.interp(p[:, 1], (.50, .60, .78, 1.02, 1.22), (.070, .105, .145, .140, .112))
        L = np.clip(base * c_len * RNG.uniform(.88, 1.10, k), .062, .178)
        w_up = (1 - qm) ** 2.2; w_out = np.sin(math.pi * np.clip(qm * 1.4, 0, 1)); w_fall = qm ** .75
        jit = RNG.normal(0, .06, (k, 1, 3))
        tx = side * (w_out[None] * (.55 + .30 * c_side[:, None]) + w_fall[None] * .35 * c_side[:, None]) + m[:, :1] * .22 * w_up[None] + .07 * np.sin(qm[None] * 4.5 + c_wave[:, None]) * qm[None]
        ty = -(w_up[None] * .15 + w_fall[None] * (.52 + .46 * c_back[:, None])) + .05 * np.cos(qm[None] * 4.0 + c_wave[:, None]) * qm[None]
        tz = w_up[None] * (.95 * c_lift[:, None]) - w_fall[None] * (.64 + .26 * (1 - c_side[:, None]))
        s = grow(p, m, np.stack([tx, ty, tz], 2) + jit, L, .0008)
        g = np.where(RNG.random(k) < .10, .18, RNG.uniform(.55, .80, k))
        s += (s[own] - s) * (g[:, None] * (u ** 1.6)[None])[:, :, None]
        S[ids] = s
    S = push(S, wall)
    return S, dyed(.55 * COPPER + .45 * K0, .22, .04, P)


def forelock(sets, wall, alin):
    """Perçem: kulaklar arasından 1500 tel, 10 nokta, alınlığın üstünden öne-aşağı düşer, iki yana hafif açılır."""
    V, F, C, N = sets["bas"]; d = V - POLL; sv = (d @ NOSE) / LONG; vv = d @ FACE
    w = step(-.065, -.052, sv) * step(.045, .032, sv) * step(.040, .026, np.abs(V[:, 0])) * step(.12, .38, N @ FACE) * (vv > 0)
    if alin is not None:
        rc = alin.ray_cast; dn = (-FACE).tolist(); f_dir = FACE
        cand = np.flatnonzero(w > 0); cov = np.zeros(len(V), bool)
        for i in cand:
            hit = rc((V[i] + f_dir * .15).tolist(), dn, .30)[0]
            if hit is not None and ((hit[0] - V[i, 0]) * f_dir[0] + (hit[1] - V[i, 1]) * f_dir[1] + (hit[2] - V[i, 2]) * f_dir[2]) > .001:
                cov[i] = True
        if (w * (~cov)).sum() > .10 * w.sum(): w = w * (~cov)
    n = 1500; P, M, K0 = K.pick(V, F, C, w, n)
    u = np.linspace(0, 1, 10); qm = .5 * (u[:-1] + u[1:]); lead = spread_leads(P[:, 0], 16); cid, own = clumps(P, lead); nc = len(lead)
    c_len = RNG.uniform(.90, 1.10, nc)[cid]; c_lift = RNG.uniform(.82, 1.24, nc)[cid]; c_wave = RNG.uniform(0, 2 * math.pi, nc)[cid]
    part = np.clip(P[lead, 0] / .028, -1, 1)[cid] * .28 + RNG.uniform(-.10, .10, nc)[cid]
    L = np.clip((.182 - .022 * step(.015, .040, np.abs(P[:, 0]))) * c_len * RNG.uniform(.92, 1.08, n), .148, .202)
    w_up = (1 - qm) ** 2.0; w_go = qm ** .55
    T = (NOSE[None, None] * (.45 + .85 * w_go)[None, :, None]
         + FACE[None, None] * (.68 * c_lift[:, None] * w_up[None] - .08 * qm[None])[:, :, None]
         + X[None, None] * (part[:, None] * (.20 + .68 * qm[None]) + .05 * np.sin(qm[None] * 4.5 + c_wave[:, None]) * qm[None])[:, :, None]
         + RNG.normal(0, .055, (n, 1, 3)))
    S = grow(P, M, T, L, .0006)
    g = np.where(RNG.random(n) < .10, .20, RNG.uniform(.50, .74, n))
    S += (S[own] - S) * (g[:, None] * (u ** 1.5)[None])[:, :, None]
    if alin is not None:
        rc = alin.ray_cast; dn = (-FACE).tolist(); f0, f1, f2 = float(FACE[0]), float(FACE[1]), float(FACE[2])
        layer = (RNG.uniform(.0045, .0135, n)[:, None] * step(.0, .22, u[1:])[None]).ravel()
        pts = S[:, 1:].reshape(-1, 3).tolist()
        for i, p in enumerate(pts):
            hit = rc((p[0] + f0 * .15, p[1] + f1 * .15, p[2] + f2 * .15), dn, .30)[0]
            if hit is None: continue
            above = (p[0] - hit[0]) * f0 + (p[1] - hit[1]) * f1 + (p[2] - hit[2]) * f2
            want = float(layer[i])
            if above < want:
                k = want - above; pts[i] = (p[0] + f0 * k, p[1] + f1 * k, p[2] + f2 * k)
        S[:, 1:] = np.asarray(pts, float).reshape(n, 9, 3)
        S[:, 1:-1] = .5 * S[:, 1:-1] + .25 * (S[:, :-2] + S[:, 2:])
    S = push(S, wall)
    return S, dyed(.55 * COPPER + .45 * K0, .22, .04, P)


def tail(sets):
    """Kuyruk: 8000 tel, 12 nokta, kök z .50-1.46 boyunca yayılır, çekirdeğe yakın, uca doğru incelen tutamlar."""
    V, F, C, N = sets["kuyruk"]
    w = step(.49, .52, V[:, 2]) * step(1.47, 1.44, V[:, 2]) * step(-.79, -.84, V[:, 1]) * (1 + .55 * step(1.12, 1.42, V[:, 2]))
    n = 8000; P, M, K0 = K.pick(V, F, C, w, n)
    leads = []
    for band in np.array_split(np.argsort(P[:, 2]), 11):
        ang = np.arctan2(P[band, 0], P[band, 1] - P[band, 1].mean())
        for sec in np.array_split(band[np.argsort(ang)], 5): leads.append(sec[RNG.integers(len(sec))])
    lead = np.array(leads); cid, own = clumps(P, lead); nc = len(lead)
    c_len = RNG.uniform(.88, 1.12, nc)[cid]; c_back = RNG.uniform(.0, .14, nc)[cid]; c_sway = RNG.normal(0, .06, nc)[cid]; c_wave = RNG.uniform(0, 2 * math.pi, nc)[cid]
    tz = np.clip((1.46 - P[:, 2]) / (1.46 - .50), 0, 1)
    L = np.clip((.285 + .145 * tz) * c_len * RNG.uniform(.90, 1.08, n), .27, .46)
    u = np.linspace(0, 1, 12); qm = .5 * (u[:-1] + u[1:]); root_out = (1 - qm) ** 2.2
    dock = step(1.15, 1.45, P[:, 2])[:, None]
    tx = M[:, :1] * (.34 * root_out[None]) + c_sway[:, None] + .045 * np.sin(qm[None] * 4.5 + c_wave[:, None]) * qm[None]
    ty = M[:, 1:2] * (.30 * root_out[None]) - (.13 + .28 * dock * (1 - qm[None]) + c_back[:, None]) + .040 * np.cos(qm[None] * 4.0 + c_wave[:, None]) * qm[None]
    tz_v = -1. + M[:, 2:3] * (.14 * root_out[None])
    S = grow(P, M, np.stack([tx, ty, tz_v], 2) + RNG.normal(0, .045, (n, 1, 3)), L, .0006)
    core = np.array(H.TAIL[1:][::-1], float); cz, cy, cry, crx = core[:, 2], core[:, 1], .5 * (core[:, 3] + core[:, 4]), core[:, 5]
    yc = np.interp(S[..., 2], cz, cy) - .14 * np.maximum(0., .40 - S[..., 2])
    taper = 1. - (.24 * step(.80, .30, S[..., 2]) + .04) * (u ** 1.5)[None]
    S[..., 0] *= taper; S[..., 1] = yc + (S[..., 1] - yc) * taper
    g = np.where(RNG.random(n) < .08, .18, RNG.uniform(.50, .78, n))
    S += (S[own] - S) * (g[:, None] * (u ** 1.5)[None])[:, :, None]
    # Çekirdeğin içine batan noktaları radyal olarak dışarı al
    z1 = S[:, 1:, 2]; yc1 = np.interp(z1, cz, cy); rx1 = np.where(z1 > .40, np.interp(z1, cz, crx), 0.); ry1 = np.where(z1 > .40, np.interp(z1, cz, cry), 0.)
    dx, dy = S[:, 1:, 0], S[:, 1:, 1] - yc1; mask = rx1 > .005
    rho = np.sqrt((dx / np.maximum(.005, rx1)) ** 2 + (dy / np.maximum(.005, ry1)) ** 2)
    hit = mask & (rho < 1.08); scale = np.where(hit, 1.08 / np.maximum(1e-4, rho), 1.)
    S[:, 1:, 0] = dx * scale; S[:, 1:, 1] = yc1 + dy * scale
    S[..., 2] = np.maximum(S[..., 2], .08)
    S[:, 1:-1] = .5 * S[:, 1:-1] + .25 * (S[:, :-2] + S[:, 2:])
    top = step(.92, 1.44, P[:, 2])[:, None]; low = step(.88, .50, P[:, 2])[:, None]
    base = (TAIL_COL[None] * (1 - .30 * top) + (.5 * COPPER + .5 * K0) * (.30 * top)) * (1 - .46 * low)
    return S, dyed(base, .22, .04, P)


def fetlock_coronet(sets):
    """Bilek tüyü (2600 tel) ve taç kılı (2200 tel)."""
    V, F, C, N = sets["beden"]
    wb = step(.125, .145, V[:, 2]) * step(.275, .245, V[:, 2]) * step(-.15, -.48, N[:, 1])
    P, M, K0 = K.pick(V, F, C, wb, 2600)
    blen = .024 + .018 * step(-.15, -.85, M[:, 1]) * np.sin(math.pi * np.clip((P[:, 2] - .13) / .14, 0, 1)) ** .6
    Sb = K.comb(P, M, np.broadcast_to(np.array([0., -.45, -1.]), P.shape), blen, 30., points=6, fall=.35, jitter=10., gather=.42, clump=12)
    Cb = dyed(K0, .22, .04, P)
    wc = step(.083, .092, V[:, 2]) * step(.117, .108, V[:, 2])
    P, M, K0 = K.pick(V, F, C, wc, 2200)
    Sc = K.comb(P, M, np.broadcast_to(np.array([0., 0., -1.]), P.shape), np.full(len(P), .019), 16., points=5, fall=.35, jitter=9., gather=.30, clump=14)
    Cc = dyed(K0, .22, .04, P)
    return (Sb, Cb), (Sc, Cc)


def ears_lashes(sets):
    """Kulak içi (900'er tel) ve kirpik (göz başına 110 tel, EYE_R/.0222 ölçekli)."""
    ear_S, ear_C = [], []
    for m, name in ((1, "kulak_l"), (-1, "kulak_r")):
        V, F, C, N = sets[name]
        a = np.array([.150 * m, .230, .960]); a /= np.linalg.norm(a)
        o = np.array([.42 * m, .90, 0.]); o -= a * (o @ a); o /= np.linalg.norm(o)
        w = step(.10, .45, N @ o) * (.20 + .80 * step(2.01, 1.92, V[:, 2]))
        P, M, K0 = K.pick(V, F, C, w, 900)
        flow = a[None] * .65 + o[None] * .35 + M * .30 + RNG.normal(0, .18, P.shape)
        ear_S.append(K.comb(P, M, flow, np.full(len(P), .016), 34., points=5, fall=.35, jitter=14., gather=.45, clump=9))
        ear_C.append(dyed(K0 * 1.12, .22, .04, P))
    sc = EYE_R / .0222; lash_S, lash_C = [], []; n = 110; q = np.linspace(0, 1, 6)
    for m in (1, -1):
        u = RNG.uniform(-.0195, .0195, n) * sc; e = .0128 * sc * (1 - (u / EYE_R) ** 2)
        dep = np.sqrt(np.maximum(1e-8, (.0268 * sc) ** 2 - u * u - e * e))
        P = EYE + SLIT * u[:, None] + LID * e[:, None] + OUT * dep[:, None]
        L = (.0150 * sc * RNG.uniform(.6, 1.1, n))[:, None, None]
        way = OUT * .93 + LID * .05 + SLIT * (u / sc * 14)[:, None] + RNG.normal(0, .07, (n, 3))
        S = P[:, None] + L * (way[:, None] * q[None, :, None] + LID * (.42 * q ** 2 - .16 * q)[None, :, None])
        lash_S.append(S * [m, 1, 1]); lash_C.append(np.broadcast_to(np.array([.012, .010, .009]), (n, 3)).copy())
    return (np.concatenate(ear_S), np.concatenate(ear_C)), (np.concatenate(lash_S), np.concatenate(lash_C))


def fringe(ortu_vf, wall):
    """Örtü saçağı: horse_ortu alt ve arka kenarı boyunca 2600 tel, lacivert ve %25 soluk altın."""
    Vs, Ts, Ns, off = [], [], [], 0
    for v, f in ortu_vf:
        t = tri(f); Vs.append(v); Ts.append(t + off); Ns.append(normals(v, t)); off += len(v)
    V, T, N = np.concatenate(Vs), np.concatenate(Ts), np.concatenate(Ns)
    E = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), 1), axis=0)
    z0, y0 = V[:, 2].min(), V[:, 1].min(); rim = np.empty((0, 2), np.int64)
    for tol in (.012, .022, .035):
        edge = np.zeros(len(V), bool)
        for s_mask in (V[:, 0] >= 0, V[:, 0] < 0):
            idx = np.flatnonzero(s_mask)
            if not len(idx): continue
            bins = np.linspace(V[idx, 1].min(), V[idx, 1].max() + 1e-6, 21)
            for b in range(20):
                bi = idx[(V[idx, 1] >= bins[b]) & (V[idx, 1] < bins[b + 1])]
                if len(bi) and V[bi, 2].min() <= z0 + .22: edge[bi[V[bi, 2] <= V[bi, 2].min() + tol]] = True
        xb = np.linspace(V[:, 0].min(), V[:, 0].max() + 1e-6, 25)
        for b in range(24):
            bi = np.flatnonzero((V[:, 0] >= xb[b]) & (V[:, 0] < xb[b + 1]))
            if len(bi) and V[bi, 1].min() <= y0 + .22: edge[bi[V[bi, 1] <= V[bi, 1].min() + tol]] = True
        rim = E[edge[E[:, 0]] & edge[E[:, 1]]]
        if len(rim) >= 16: break
    n = 2600
    if len(rim):
        seg = np.linalg.norm(V[rim[:, 1]] - V[rim[:, 0]], axis=1)
        k = RNG.choice(len(rim), n, p=seg / np.maximum(1e-9, seg.sum())); t = RNG.random(n)[:, None]
        P = V[rim[k, 0]] * (1 - t) + V[rim[k, 1]] * t; M = N[rim[k, 0]] * (1 - t) + N[rim[k, 1]] * t
        M /= np.maximum(1e-6, np.linalg.norm(M, axis=1))[:, None]
    else:
        w = np.maximum(step(.04, .005, V[:, 2] - z0), step(.04, .005, V[:, 1] - y0))
        P, M, _ = K.pick(V, T, np.zeros_like(V), w, n)
    flip = (M[:, 0] * P[:, 0] + M[:, 2] * (P[:, 2] - 1.25)) < 0; M = np.where(flip[:, None], -M, M)
    top = step(.28, .08, np.abs(P[:, 0]))[:, None]
    base_dir = (1 - top) * np.array([0., -.08, -1.]) + top * np.array([0., -.85, -.52]) + M * .18
    L = .022 * RNG.uniform(.82, 1.18, n); u = np.linspace(0, 1, 5); qm = .5 * (u[:-1] + u[1:])
    T_dir = base_dir[:, None] + RNG.normal(0, .09, (n, 1, 3)) + np.array([0., 0., -.25])[None, None] * qm[None, :, None]
    S = grow(P, M, T_dir, L, .0004)
    lead = RNG.choice(n, max(1, n // 10), replace=False); _, own = clumps(P, lead)
    S += (S[own] - S) * (.28 * (u ** 1.5))[None, :, None]
    S = push(S, wall)
    C = np.where((RNG.random(n) < .25)[:, None], GOLD, NAVY)
    return S, dyed(C, .18, .03)


def hair(folder):
    """Aşkar'ın bütün kıllarını üretir, askar_tuy.abc olarak yazar ve [(S, C, grup)] listesini döner."""
    global RNG; RNG = np.random.default_rng(41); K.RNG = RNG; start = time.time()
    z = np.load(folder + "/a_hafif.npz"); names = [str(n) for n in z["names"]]
    mats = [str(m) for m in z["mat"]]; rigs = [str(r) for r in z["rig"]]
    body_vf = [(z[n + "_v"].astype(float), z[n + "_f"]) for n in names]
    gear = [(mats[i], rigs[i], z["k%d_v" % i].astype(float), z["k%d_f" % i]) for i in range(len(mats))]
    wall = K.shell(body_vf + [(v, f) for _, _, v, f in gear])
    alin_vf = [(v, f) for m, r, v, f in gear if m == "horse_steel" and r == "bas"]
    alin = K.shell(alin_vf) if alin_vf else None
    ortu_vf = [(v, f) for m, _, v, f in gear if m == "horse_ortu"]
    sets = {}
    for n in ("beden", "bas", "kuyruk", "kulak_l", "kulak_r"):
        v, f = z[n + "_v"].astype(float), z[n + "_f"]; sets[n] = (v, f, H.shade(folder, n, z), normals(v, f))
    rows, labels = [], []
    def add(label, S, C, grup):
        rows.append((S, C, grup)); labels.append((label, len(S), grup))
    add("yele", *mane(sets, wall), 1)
    add("percem", *forelock(sets, wall, alin), 1)
    add("kuyruk", *tail(sets), 1)
    (Sb, Cb), (Sc, Cc) = fetlock_coronet(sets)
    add("bilek_tuyu", Sb, Cb, 0); add("tac_kili", Sc, Cc, 0)
    (Se, Ce), (Sl, Cl) = ears_lashes(sets)
    add("kulak_ici", Se, Ce, 0); add("kirpik", Sl, Cl, 1)
    if ortu_vf: add("ortu_sacagi", *fringe(ortu_vf, wall), 0)
    for label, cnt, grp in labels: print("  %-12s %5d tel (grup %d)" % (label, cnt, grp), flush=True)
    print("TOPLAM %d tel (kisa %d, uzun %d) %.1f sn" % (sum(c for _, c, _ in labels), sum(c for _, c, g in labels if g == 0), sum(c for _, c, g in labels if g == 1), time.time() - start), flush=True)
    K.write(rows, folder, "askar_tuy")
    return rows


if __name__ == "__main__":
    hair(sys.argv[sys.argv.index("--") + 1])
