"""Kostümün son dikişi: yaka, kıvrık kol, yama, kordon, kuşak, dolak, çarık, kese, sapan. tailor.py 'hepsi' işiyle çağırır."""
import math
import numpy as np
from tailor import *

R7 = np.random.default_rng(29)


def bump(x, k=0.):
    return np.sin(x + k) * .6 + np.sin(x * 2.3 + 1.7 * k + 1.) * .3 + np.sin(x * 4.7 + k) * .15


def cuffs(d, V, F, body):
    """Dirseğe kıvrılmış kol: üst üste iki kat, buruşuk."""
    S, L = body.bones["upperarm_l"], body.bones["lowerarm_l"]
    for loop in rims(F):
        P = V[loop]
        if abs(P[:, 0].mean()) < .25: continue
        side = np.sign(P[:, 0].mean()); m = np.array([side, 1, 1]); axis = (L - S) / np.linalg.norm(L - S) * m; c = P.mean(0); q = P - c; q -= axis * (q @ axis)[:, None]; e1 = np.array([0, 1., 0]); e1 -= axis * (e1 @ axis); e1 /= np.linalg.norm(e1); e2 = np.cross(axis, e1); ang = np.arctan2(q @ e2, q @ e1); o = np.argsort(ang); a = np.linspace(-math.pi, math.pi, 121); r = np.interp(a, ang[o], np.linalg.norm(q, axis=1)[o], period=2 * math.pi)
        for _ in range(6): r[:-1] = .5 * r[:-1] + .25 * (np.roll(r[:-1], 1) + np.roll(r[:-1], -1)); r[-1] = r[0]
        for layer, prof in enumerate(([(-.004, -.001), (.006, .0005), (.0105, .0030), (.0085, .0058), (.001, .0070), (-.014, .0074)], [(-.010, .0040), (.000, .0062), (.0045, .0088), (.0020, .0118), (-.006, .0132), (-.018, .0140), (-.030, .0142), (-.041, .0136), (-.050, .0122), (-.0535, .0100), (-.0520, .0078), (-.046, .0070)])):
            rows = []
            for i, (up, out) in enumerate(prof):
                body_w = min(1, max(0, (out - .003) / .008)); wave = .0026 * body_w * bump(a * 4 + up * 70, layer + side) + .0017 * body_w * bump(a * 10 - up * 150, 2 * layer) + .0007 * body_w * bump(a * 23 + up * 60, layer); lift = .0024 * bump(a * 3, layer * 2 + side); rr = r + out + wave; rows.append(c + axis * (up + lift)[:, None] + rr[:, None] * (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2))
            G = np.stack(rows); K = grid(G); W = G.reshape(-1, 3); K = outward(W, K, np.repeat((c + axis * -.02)[None], len(W), 0)); uv = np.stack(np.broadcast_arrays(a[None] * .055, np.cumsum([0] + [math.hypot(p[0] - q0[0], p[1] - q0[1]) for q0, p in zip(prof[:-1], prof[1:])])[:, None]), -1) / UVS; d.add("linen", W, K, uv.reshape(-1, 2), .5 + .08 * layer, .25)


def patch(d, V, F, near, size, turn, mat, thread):
    """Elde dikilmiş yama: kumaşın üstünde ince ikinci kat, iri iplik dikişleri."""
    N = normals(V, F); k = np.linalg.norm(V - near, axis=1).argmin(); c, n = V[k], N[k]; t1 = np.cross([0, 0, 1.], n); t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1); w = math.radians(turn); u, v = math.cos(w) * t1 + math.sin(w) * t2, -math.sin(w) * t1 + math.cos(w) * t2; q = V - c; a, b = q @ u, q @ v; high = np.abs(q @ n) < .07
    edge = np.maximum(np.abs(a) / size[0], np.abs(b) / size[1]) + .035 * np.sin(a * 140) + .03 * np.sin(b * 120 + 1); on = (edge < 1) & high & (N @ n > .3); K = F[on[F].all(1)]; W, K, used = compact(V + N * (.0010 + .0013 * step(1.0, .8, edge))[:, None], K); W = even(W, K, rims(K), 8); uv = np.stack([a, b], 1)[used] / UVS
    d.add(mat, W, K, uv, .5, .15 + .5 * step(.75, 1., edge[used]), .6)
    for loop in rims(K)[:1]:
        hem(d, mat, W, K, loop, .0016, .003); M, out = border(W, K, loop); path = along(W[loop], .0085); tr = tree(W[loop], np.stack([np.arange(len(loop) - 2), np.arange(1, len(loop) - 1), np.arange(2, len(loop))], 1)); near_i = [np.linalg.norm(W[loop] - p, axis=1).argmin() for p in path]; o, m = out[near_i], M[near_i]; skew = np.cross(m, o) * R7.normal(0, .0011, (len(path), 1)); stitches(d, thread, path - o * R7.uniform(.0042, .0062, (len(path), 1)) + skew, path + o * R7.uniform(.0022, .0042, (len(path), 1)) - skew - m * .0010, m, .00085, .55)


def trims(d, V, F):
    """Yeleğin kenar kordonu, zincir dikişi ve zikzak nakışı; önde örme düğmeler."""
    tr = tree(V, F)
    for loop in rims(F):
        N, out = border(V, F, loop); hem(d, "wool", V, F, loop, .0042, .012, .5, .2); L = V[loop] - N * .0012 + out * .0012; path = along(L, .0038); near = np.array([np.linalg.norm(V[loop] - p, axis=1).argmin() for p in path]); n, o = N[near], out[near]; rope(d, "cord_mustard", path, n, .0019, 2, .0095)
        line = lambda deep, gap: (lambda p: (lambda i: inside(V, F, p - out[i] * deep, .0004, tr))(np.array([np.linalg.norm(V[loop] - q, axis=1).argmin() for q in p])))(along(V[loop], gap))
        for deep, mat, gap in ((.0075, "thread_claret", .0062), (.0185, "thread_claret", .0062)):
            p, n = line(deep, gap); stitches(d, mat, p, p + (np.roll(p, -1, 0) - p) * .86, n, .00075)
        p, n = line(.0098, .0105); q, m = line(.0162, .0105); k = min(len(p), len(q)); p, q, n = p[:k], q[:k], n[:k]; stitches(d, "thread_cream", p, .5 * (q + np.roll(q, -1, 0)), n, .0007); stitches(d, "thread_cream", .5 * (q + np.roll(q, -1, 0)), np.roll(p, -1, 0), n, .0007)
    big = max(rims(F), key=len); P = V[big]; N, out = border(V, F, big)
    for z in (1.125, 1.175, 1.225, 1.275):
        for side in (1, -1):
            hit = np.flatnonzero((np.sign(P[:, 0]) == side) & (P[:, 1] > .03) & (np.abs(P[:, 0]) < .075))
            if not len(hit): continue
            i = hit[np.abs(P[hit, 2] - z).argmin()]; c = P[i] - out[i] * .004 + N[i] * .0045; u = out[i]; v = np.cross(N[i], u)
            if side > 0:                                                                   # örme düğme
                a = np.linspace(0, 2 * math.pi, 17); b = np.linspace(0, math.pi, 11); A, B = np.meshgrid(a, b, indexing="ij"); r = .0058 * (1 + .07 * np.sin(A * 4 + B * 5)); G = c + u * .004 + (r * np.sin(B) * np.cos(A))[..., None] * u + (r * np.sin(B) * np.sin(A))[..., None] * v + (r * .85 * np.cos(B))[..., None] * N[i]; W = G.reshape(-1, 3); d.add("cord_mustard", W, outward(W, grid(G), c + u * .004), np.stack([A, B], -1).reshape(-1, 2) * .006 / UVS, .4)
            else:                                                                          # ilik kordonu
                g = np.linspace(0, 1, 26); loop_p = c + u[None] * (.013 * np.sin(math.pi * g) - .006 * (g < .06) - .006 * (g > .94))[:, None] + v[None] * (.0052 * np.cos(math.pi * g))[:, None]; rope(d, "cord_mustard", loop_p, np.repeat(N[i][None], 26, 0), .0013, 2, .006, close=False)


def sash(d, body, V1, F1, V2, F2, V3, F3):
    """Dokuma kuşak: üst üste sarılan, boyuna büzülen kumaş; düğüm ve iki saçaklı uç."""
    low = body.v[(np.abs(body.v[:, 2] - 1.02) < .02) & (np.abs(body.v[:, 0]) < .2)]; cy = (low[:, 1].max() + low[:, 1].min()) / 2; zs = np.linspace(.95, 1.10, 10); R, T = ring_table([tree(body.v, body.f), tree(V1, F1), tree(V2, F2), tree(V3, F3)], zs, lambda z: np.array([0, cy, z]), 90, .27)
    for _ in range(5): T[:] = np.maximum(T, .5 * T + .25 * (np.roll(T, 1, 1) + np.roll(T, -1, 1)))
    for _ in range(4): T[:] = .5 * T + .25 * (np.roll(T, 1, 1) + np.roll(T, -1, 1))
    turns = 3.45; s = np.linspace(0, turns * 2 * math.pi, int(turns * 190)); w = np.linspace(-1, 1, 29); A, W = np.meshgrid(s, w, indexing="ij"); k = A / (2 * math.pi); start = math.radians(62); ang = start + A
    mid = np.interp(k, [0, .8, 1.6, 2.4, 3.1, 3.5], [1.056, 1.002, 1.040, 1.004, 1.034, 1.022]) + .007 * np.sin(ang + 2.1 * k); half = np.interp(k, [0, 1, 2, 3, 3.5], [.036, .034, .037, .033, .027]) + .002 * np.sin(A * 1.7); z = mid + half * W
    fold = np.zeros_like(A)
    for n, amp, slow, ph in ((2.1, .0030, .55, .3), (3.4, .0021, .83, 1.9), (5.6, .0011, 1.31, 4.2)): fold += amp * np.abs(np.sin(math.pi * (W * n / 2 + .42 * np.sin(A * slow + ph) + .16 * np.sin(A * slow * 2.7 + 2 * ph)))) ** .65
    r = R(np.clip(z, .951, 1.099), ang) + .0045 + .0046 * k + fold + .0006 * np.sin(A * 31 + W * 7) - .0050 * np.abs(W) ** 7; r = np.where(k > turns - .12, r - .005 * step(turns - .12, turns, k), r); P = np.stack([r * np.cos(ang), cy + r * np.sin(ang), z], -1); Q = P.reshape(-1, 3); K = outward(Q, grid(P), np.stack([0 * z, 0 * z + cy, z], -1).reshape(-1, 3)); d.add("sash", Q, K, np.stack([A * .15 / .16, W * .5 + .5], -1).reshape(-1, 2), .5, .1)
    face = tree(V2, F2); at = math.radians(66); c = np.array([(R(np.array([1.02]), at)[0] + .022) * math.cos(at), cy + (R(np.array([1.02]), at)[0] + .022) * math.sin(at), 1.02]); n = np.array([math.cos(at), math.sin(at), 0]); t = np.array([-n[1], n[0], 0])
    g = np.linspace(-1.25, 1.25, 40); a = np.linspace(0, 2 * math.pi, 41); G, B = np.meshgrid(g, a, indexing="ij"); rad = .0165 * (1 + .10 * np.sin(B * 7 + G * 3) + .06 * np.sin(B * 13)) * (1 - .22 * np.abs(G) ** 3); path = c + n * (.004 * np.cos(G * 1.2) - .016 * np.abs(G) ** 2.4)[..., None] + np.array([0, 0, 1.]) * (.034 * G)[..., None] + t * (.004 * np.sin(G * 2))[..., None]
    P = path + (rad * np.cos(B))[..., None] * n * .75 + (rad * np.sin(B))[..., None] * t * 1.1; Q = P.reshape(-1, 3); d.add("sash", Q, outward(Q, grid(P), path.reshape(-1, 3)), np.stack([G * .2, B / (2 * math.pi)], -1).reshape(-1, 2), .55, .15)
    for j, (lean, long, wide) in enumerate(((.030, .265, .070), (-.022, .215, .066))):                                                                     # sarkan uçlar
        u, v = np.linspace(0, 1, 70), np.linspace(-1, 1, 23); U, X = np.meshgrid(u, v, indexing="ij"); spread = (.30 + .70 * step(0, .5, U)) * wide / 2; x = c[0] + lean * U + X * spread + .004 * np.sin(U * 5 + j); zz = .992 - long * U; y = np.zeros_like(x)
        for i in range(len(u)):
            for m in range(len(v)):
                h = face.ray_cast((x[i, m], .45, zz[i, m]), (0, -1, 0), .6); y[i, m] = h[0][1] if h[0] is not None else c[1] - .02
        for _ in range(14): y[1:-1] = np.maximum(y[1:-1], .5 * y[1:-1] + .25 * (y[:-2] + y[2:])); y[:, 1:-1] = .5 * y[:, 1:-1] + .25 * (y[:, :-2] + y[:, 2:])
        y = np.maximum(y + .006 + .006 * j, (c[1] - .004) * (1 - step(0, .22, U)) + (y + .006) * step(0, .22, U)) + (.0050 * np.cos(X * 7.5 + 1.2 * np.sin(U * 4 + j)) + .0020 * np.sin(X * 15 + U * 6)) * (1 - .55 * U) ; P = np.stack([x, y, zz], -1); Q = P.reshape(-1, 3); K = outward(Q, grid(P), Q - [0, .1, 0]); tone = .5
        d.add("sash", Q, K, np.stack([U * long / .16 + .3 * j, X * .5 + .5], -1).reshape(-1, 2), tone, .1 + .3 * U.ravel() ** 3); d.add("sash", Q - normals(Q, K) * .0018, K[:, ::-1], np.stack([U * long / .16 + .3 * j, X * .5 + .5], -1).reshape(-1, 2), tone, .3)
        for i, m in enumerate(np.linspace(0, 22, 15).astype(int)):                                                                                       # saçak
            top = P[-1, m]; q = np.linspace(0, 1, 9); L = .036 + R7.uniform(-.004, .004); line = top + np.stack([R7.normal(0, .0022) * q ** 2, .002 * np.sin(q * 3 + i) + .001, -L * q], -1); rope(d, ("cord_mustard", "thread_claret", "cord_turq")[(i // 2) % 3], line, np.repeat([[0, 1., 0]], 9, 0), .0021, 2, .012, 5, close=False)
    return R, cy


def lower(d, body, V2, F2):
    """Dolak, sırım ve çarık. Sol bacakta kurulur, sağa aynalanır."""
    K, A = body.bones["calf_l"], body.bones["foot_l"]; left = body.v[:, 0] > 0; LF = body.f[left[body.f].all(1)]; skin = tree(body.v, LF); top = V2[:, 0] > 0; SF = F2[top[F2].all(1) & (V2[F2].mean(1)[:, 2] < .42)]; cloth = tree(V2, SF); axis = lambda z: A + (K - A) * ((z - A[2]) / (K[2] - A[2])); zs = np.linspace(.05, .40, 26)
    R, T = ring_table([skin], zs, axis, 72, .135); R2, T2 = ring_table([cloth], zs, axis, 72, .16)
    for _ in range(3): T[:] = np.maximum(T, .5 * T + .25 * (np.roll(T, 1, 1) + np.roll(T, -1, 1))); T[1:-1] = .5 * T[1:-1] + .25 * (T[:-2] + T[2:])
    foot = (body.v[:, 2] < .20) & left; fv, ff, _ = compact(body.v, body.f[foot[body.f].all(1)]); f = Field((.03, -.13, -.04), (.27, .29, .19), .0035); base = f.of(fv, ff, .035); sock = f.skin(blur(base - .0032, 3)); Vs, Fs = carve(*sock, lambda c: c[:, 2] < .125, 200)
    ball, toe = body.bones["ball_l"], fv[fv[:, 2] < .05][:, 1].max(); Vc, Fc = f.skin(blur(base - .0080, 5)); heel = fv[:, 1].min(); rim = lambda y: ramp(y, (heel - .02, .078), (heel + .03, .070), (heel + .08, .046), (.075, .044), (.105, .052), (.130, .5))
    Vc, Fc = carve(Vc, Fc, lambda c: c[:, 2] < rim(c[:, 1]), 200); Vc = even(Vc, Fc, rims(Fc), 14); Vc = smooth(Vc, edges(Fc), 3)
    def bend(V, amount=1.):
        V = V.copy(); q = np.clip((V[:, 1] - ball[1]) / (toe - ball[1]), 0, 1.3); cx = ball[0] + .012; V[:, 0] = cx + (V[:, 0] - cx) * (1 - .40 * amount * q ** 2); V[:, 1] += .016 * amount * q ** 3; V[:, 2] = np.maximum(V[:, 2], -.0045) + .020 * amount * q ** 2.6; return V
    pleat_c = np.array([ball[0] - .006, .035]); q = Vc[:, :2] - pleat_c; pa = np.arctan2(q[:, 0], q[:, 1]); near_rim = np.zeros(len(Vc)); loops = rims(Fc); L0 = Vc[loops[0]]; near_rim = np.exp(-(np.array([np.linalg.norm(L0 - p, axis=1).min() for p in Vc]) / .016) ** 2); Vc = Vc + normals(Vc, Fc) * (near_rim * (.0016 * np.sin(pa * 34) + .0008 * np.sin(pa * 61 + 1)) + .0005 * np.sin(Vc[:, 1] * 160 + 3 * np.sin(Vc[:, 0] * 90)))[:, None]; Vc = bend(Vc); Vs = bend(Vs, .9)
    for m in (np.array([1., 1, 1]), np.array([-1., 1, 1])):
        flip = (lambda F: F) if m[0] > 0 else (lambda F: F[:, ::-1]); seed = 0 if m[0] > 0 else 5
        turns = 8.6; pitch = .0315; s = np.linspace(0, turns * 2 * math.pi, int(turns * 90)); w = np.linspace(-1, 1, 15); S, W = np.meshgrid(s, w, indexing="ij"); ang = S * m[0] * 1. + 1.; k = S / (2 * math.pi); z = .083 + k * pitch + W * .0275 + .0045 * np.sin(S + seed + 1.3 * k); edge = np.clip((1 - np.abs(W)) / .10, 0, 1) ** .5
        r = R(np.clip(z, .051, .399), ang) + .0028 + (.0010 + .0030 * np.clip((1 - W) * .5, 0, 1) ** 1.6) * edge + .0011 * np.sin(S * 3 + W * 4 + seed + 2 * np.sin(k * 5)) * np.sin(W * 3 + S) + .0006 * np.sin(S * 9 + W * 9); C = np.stack([axis(q) for q in z.ravel()]); P = C + np.stack([r.ravel() * np.cos(ang.ravel()), r.ravel() * np.sin(ang.ravel()), 0 * r.ravel()], -1); G = outward(P, grid(P.reshape(*z.shape, 3)), C); P = P * m; d.add("wrap", P, flip(G), np.stack([S * .055, W * .0275], -1).reshape(-1, 2) / UVS, .5 + .1 * np.sin(k * 7).ravel(), np.clip(.15 + 1.2 * (.20 - z), 0, .8).ravel())
        for way in (1, -1):                                                                                                                               # çapraz sırım
            q = np.linspace(0, 1, 330); a = 1.6 + way * q * 2 * math.pi * 2.6; zz = .070 + q * .292; rr = R(zz, a) + .0088; p = np.stack([axis(u) for u in zz]); o = np.stack([np.cos(a), np.sin(a), 0 * a], -1); rope(d, "leather_dark", (p + o * rr[:, None]) * m, o * m, .0023, 1, seg=6, close=False, lift=.2, tone=.45)
        d.add("wrap", Vs * m, flip(Fs), np.stack([Vs[:, 0] + Vs[:, 2], Vs[:, 1]], 1) / UVS, .5, np.clip(.3 + 4 * (.06 - Vs[:, 2]), 0, .9), .22); W2, G2 = Vc * m, flip(Fc); d.add("leather", W2, G2, np.stack([Vc[:, 0] + .8 * Vc[:, 2], Vc[:, 1]], 1) / UVS, .5, np.clip(.25 + 9 * (.03 - Vc[:, 2]), 0, 1), .6)
        for loop in rims(G2)[:1]:
            hem(d, "leather", W2, G2, loop, .0032, .010, .45, .4); N, out = border(W2, G2, loop); p = along(W2[loop], .0035); i = [np.linalg.norm(W2[loop] - u, axis=1).argmin() for u in p]; j = np.arange(len(p)); lace = p - out[i] * .0075 + N[i] * (.0016 + .0020 * np.sin(j * .9))[:, None]; rope(d, "leather_dark", lace, N[i], .0017, 1, seg=6, lift=0, tone=.4)
            tie = p[np.argmax(p[:, 1])] + np.array([0, -.004, .010]); 
            for g in (-1, 1): h = np.linspace(0, 1, 24); rope(d, "leather_dark", tie + np.stack([g * (.030 * h + .004 * np.sin(h * 6)), .012 * np.sin(h * 2.4), .006 * np.sin(h * 3.1) - .020 * h ** 2], -1), np.repeat([[0, .5, .85]], 24, 0), .0016, 1, seg=6, close=False, tone=.4)


def extras(d, body, V2, F2):
    """Belde taş kesesi ve sapan."""
    cloth = tree(V2, F2)
    def surface(ang, z):
        o = np.array([math.cos(ang), math.sin(ang), 0]); h = cloth.ray_cast((np.array([0, 0, z]) + o * .42).tolist(), (-o).tolist(), .5); return np.array(h[0]) if h[0] is not None else np.array([0, 0, z]) + o * .2, o
    p, o = surface(math.radians(141), .925); c = p + o * .034; t = np.array([-o[1], o[0], 0]); a = np.linspace(0, 2 * math.pi, 97); prof = [(.002, -.066), (.020, -.064), (.034, -.056), (.043, -.040), (.046, -.020), (.043, .002), (.034, .020), (.022, .033), (.0145, .040), (.0140, .044), (.020, .052), (.027, .060), (.030, .064), (.028, .0645), (.018, .055), (.010, .046)]
    fine = np.linspace(0, len(prof) - 1, 60); rr = np.interp(fine, range(len(prof)), [q[0] for q in prof]); zz = np.interp(fine, range(len(prof)), [q[1] for q in prof]); A, I = np.meshgrid(a, np.arange(60), indexing="ij"); up = step(-.01, .035, zz[I]); lump = .0045 * np.sin(A * 3 + zz[I] * 70 + 1) * (1 - up) + .0035 * np.sin(A * 2 - zz[I] * 95) * (1 - up); r = rr[I] * (1 + .13 * up * np.sin(A * 13 + 2 * np.sin(A * 2))) + lump * np.clip(rr[I] / .03, 0, 1); P = c + (r * np.cos(A))[..., None] * o * .82 + (r * np.sin(A))[..., None] * t + np.array([0, 0, 1.]) * zz[I][..., None]
    Q = P.reshape(-1, 3); d.add("leather", Q, outward(Q[:97 * 60], grid(P), np.repeat(c[None], len(Q), 0)), np.stack([A * .035, zz[I]], -1).reshape(-1, 2) / UVS, .62, (.2 + .5 * up).ravel()); b = np.linspace(0, 2 * math.pi, 60, endpoint=False); neck = c + np.array([0, 0, .042]) + .0165 * (np.cos(b)[:, None] * o * .82 + np.sin(b)[:, None] * t); rope(d, "leather_dark", neck, np.cos(b)[:, None] * o + np.sin(b)[:, None] * t, .0022, 2, .012); q = np.linspace(0, 1, 30); hang = c + o * .012 + np.array([0, 0, .042]) + np.stack([0 * q, 0 * q, .062 * q], -1) - o * (.022 * q ** 2)[:, None]; rope(d, "leather_dark", hang, np.repeat(o[None], 30, 0), .0024, 2, .012, close=False)
    for k in (-1, 1): h = np.linspace(0, 1, 26); rope(d, "leather_dark", c + o * .017 + np.array([0, 0, .040]) + t * k * .006 + np.stack([0 * h, 0 * h, -.058 * h], -1) + t * (k * .010 * np.sin(h * 2))[:, None] + o * (.020 * np.sin(h * 2.6))[:, None], np.repeat(o[None], 26, 0), .0017, 1, seg=6, close=False)
    g = np.linspace(0, 1, 90); ang = math.radians(192) + (g - .5) * .42; zz = .985 - .185 * np.sin(math.pi * g) ** .55; pts = np.array([surface(x, z)[0] + surface(x, z)[1] * .0075 for x, z in zip(ang, zz)])
    for _ in range(6): pts[1:-1] = .5 * pts[1:-1] + .25 * (pts[:-2] + pts[2:])
    ns = np.array([surface(x, z)[1] for x, z in zip(ang, zz)]); rope(d, "cord_linen", pts, ns, .0030, 3, .014, 6, close=False)
    m = pts[45]; n = ns[45]; u = np.array([-n[1], n[0], 0]); x, y = np.linspace(-1, 1, 31), np.linspace(-1, 1, 15); X, Y = np.meshgrid(x, y, indexing="ij"); wide = .021 * np.sqrt(np.clip(1 - X ** 2, 0, 1)) + .003; P = m + (X * .043)[..., None] * u + np.array([0, 0, 1.]) * (Y * wide - .004)[..., None] + n * (.006 + .008 * (1 - X ** 2) * (1 - .5 * Y ** 2) + .0006 * np.sin(X * 20))[..., None]; Q = P.reshape(-1, 3); K = outward(Q, grid(P), Q - n * .1); d.add("leather", Q, K, np.stack([X * .043, Y * .021], -1).reshape(-1, 2) / UVS, .4, .3); d.add("leather", Q - n * .0022, K[:, ::-1], np.stack([X * .043, Y * .021], -1).reshape(-1, 2) / UVS, .4, .5)


def unfold(V, F, body):
    """Fizik benzetiminde yeleğin yanında kendi üstüne katlanan kumaşı gerip düzler; gövdenin içine girmez."""
    E = edges(F); V = V.copy()
    for turn in range(3):
        g = V[F]; N = np.cross(g[:, 2] - g[:, 0], g[:, 3] - g[:, 1]); N /= np.maximum(1e-12, np.linalg.norm(N, axis=1))[:, None]; m = g.mean(1); out = (N[:, :2] * m[:, :2]).sum(1) / np.maximum(1e-6, np.linalg.norm(m[:, :2], axis=1)); bad = (np.abs(m[:, 0]) > .09) & (m[:, 2] < 1.27) & (out < .25)
        print("KAT %d: %d yuz ters" % (turn, bad.sum()), flush=True)
        if bad.sum() < 20: break
        hot = np.zeros(len(V)); hot[F[bad].ravel()] = 1
        for _ in range(9): new = hot.copy(); np.maximum.at(new, E[:, 0], hot[E[:, 1]]); np.maximum.at(new, E[:, 1], hot[E[:, 0]]); hot = new
        V = smooth(V, E, 500, .5, smooth(np.repeat(hot[:, None], 3, 1), E, 12)[:, 0]); tr = tree(body.v, body.f); BN = normals(body.v, body.f)
        for i in np.flatnonzero(hot > 0):
            q, _, k, _ = tr.find_nearest(V[i].tolist(), .05)
            if q is None: continue
            n = BN[body.f[k]].mean(0); n /= np.linalg.norm(n); h = (V[i] - np.array(q)) @ n
            if h < .009: V[i] += n * (.009 - h)
    return smooth(V, E, 3, .5, (hot > 0).astype(float)) if bad.sum() else V


def neat(V, F, times=45, depth=7):
    """Kesilen kenarın basamağını düz bir çizgiye oturtur, yanındaki sıraları da birlikte düzeltir: katlanan kare kalmaz."""
    E = edges(F); V = V.copy(); ring = np.full(len(V), 99)
    for loop in rims(F):
        P = V[loop]; n = len(loop); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(P, -1, 0) - P, axis=1))]); Q = P.copy(); drift = L[:-1] - np.arange(n) * L[-1] / n
        for _ in range(times):
            for k in (.5, -.53): Q += k * (.5 * (np.roll(Q, 1, 0) + np.roll(Q, -1, 0)) - Q)
            drift = .5 * drift + .25 * (np.roll(drift, 1) + np.roll(drift, -1))
        S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.roll(Q, -1, 0) - Q, axis=1))]); at = (np.arange(n) / n + drift / L[-1]) % 1 * S[-1]; V[loop] = np.stack([np.interp(at, S, np.append(Q[:, k], Q[0, k])) for k in range(3)], 1); ring[loop] = 0
    for k in range(depth): a = ring[E]; np.minimum.at(ring, E[:, 0], a[:, 1] + 1); np.minimum.at(ring, E[:, 1], a[:, 0] + 1)
    much = np.where(ring == 0, 0, np.clip(1.25 - ring / depth, 0, 1)); g = V[F]; before = np.cross(g[:, 2] - g[:, 0], g[:, 3] - g[:, 1]); V = smooth(V, E, 60, .5, much); print("KENAR %d nokta duzeldi" % (much > 0).sum(), flush=True); return V


def soften(P, lv, ls, lt, cloth, out_i, out_w, pit, count, held, times=140):
    """Koltuk altında gömleğin ağırlığını kumaş boyunca yayar: kol kalkınca birkaç üçgen değil, bütün parça esner. held: yelekle giden, yerinden oynamayan noktalar."""
    far = np.linalg.norm(np.stack([np.abs(P[cloth, 0]), P[cloth, 1], P[cloth, 2]], 1) - pit, axis=1); cloth = cloth[far < .24]; far = far[far < .24]; back = np.full(len(P), -1); back[cloth] = np.arange(len(cloth))
    E = np.concatenate([np.stack([lv[ls[lt > k] + k], lv[ls[lt > k] + (k + 1) % lt[lt > k]]], 1) for k in range(lt.max())]); E = back[E]; E = E[(E >= 0).all(1)]; E = np.unique(np.sort(E, 1), axis=0); E = np.concatenate([E, E[:, ::-1]]); E = E[np.argsort(E[:, 0], kind="stable")]
    at = np.searchsorted(E[:, 0], np.arange(len(cloth))); order = np.arange(len(E)) - at[E[:, 0]]; most = order.max() + 1; near = np.tile(np.arange(len(cloth))[:, None], (1, most)); on = np.zeros((len(cloth), most), np.float32); near[E[:, 0], order] = E[:, 1]; on[E[:, 0], order] = 1; on /= np.maximum(1, on.sum(1))[:, None]
    full = np.zeros((len(cloth), count), np.float32); np.put_along_axis(full, out_i[cloth].astype(int), out_w[cloth], 1); used = np.flatnonzero(full.max(0) > 0); w = full[:, used]; much = (.85 * step(.22, .11, far) * (on.sum(1) > 0) * ~held[cloth])[:, None].astype(np.float32); start = w.copy()
    for _ in range(times): w += (np.einsum("ij,ijk->ik", on, w[near]) - w) * much
    top = np.argpartition(-w, 8, 1)[:, :8]; v = np.take_along_axis(w, top, 1); out_w[cloth] = v / v.sum(1)[:, None]; out_i[cloth] = used[top]
    slope = lambda q: np.abs(q[E[:, 0]] - q[E[:, 1]]).sum(1).max(); print("KOLTUK %d nokta, en sert gecis %.2f -> %.2f" % (len(cloth), slope(start), slope(w)), flush=True)


def weigh(body, d, ob, folder):
    """Kemik ağırlıkları: gövdenin ağırlığını uzayda yumuşatarak taşır; üst üste katlar aynı yerde aynı ağırlığı alır. Örtülen ten de bulunur."""
    from mathutils.kdtree import KDTree
    start = time.time(); me = ob.data; n = len(me.vertices); P = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3).astype(float) * [1, -1, 1]; mi = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", mi); ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_start", ls); lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt); lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv); mat = np.zeros(n, int); mat[lv] = np.repeat(mi, lt); names = [m.name for m in me.materials]
    tri = np.concatenate([np.stack([lv[ls], lv[ls + 1], lv[ls + 2]], 1), np.stack([lv[ls], lv[ls + 2], lv[ls + 3]], 1)[lt == 4]]) if (lt == 4).any() else np.stack([lv[ls], lv[ls + 1], lv[ls + 2]], 1)
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.fbx_import(filepath=folder + "/body.fbx"); src = next(o for o in bpy.data.objects if o.type == "MESH"); bones = [g.name for g in src.vertex_groups]; W = np.zeros((len(body.v), len(bones)), np.float32)
    for v in src.data.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    W /= np.maximum(1e-6, W.sum(1))[:, None]; S, L = body.bones["upperarm_l"], body.bones["lowerarm_l"]; axis = (L - S) / np.linalg.norm(L - S); q = body.v * [1, 1, 1]; arm = (np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], 1) - S) @ axis; hand = np.abs(q[:, 0]) > .30; pick = np.random.default_rng(3).random(len(q)) < .27
    sets = {"govde": pick & ~((arm > .02) & (np.abs(q[:, 0]) > .16)) & (q[:, 2] > .80), "bacak": pick & ~hand & (q[:, 2] < 1.15), "hepsi": pick}; trees = {}
    for k, on in sets.items():
        idx = np.flatnonzero(on); t = KDTree(len(idx)); [t.insert(body.v[i].tolist(), int(i)) for i in idx]; t.balance(); trees[k] = t
    torso = {"wool", "cord_mustard", "thread_claret", "patch_mustard", "patch_claret", "thread_mustard"}; legs_ = {"salvar", "wrap", "leather", "leather_dark", "sash", "cord_turq"}; kind = [("govde" if m in torso else "bacak" if m in legs_ else "hepsi") for m in names]
    for i, m in enumerate(names):                                                          # belde kalan süs ve saçaklar bacak kümesinden
        pass
    out_i, out_w = np.zeros((n, 8), np.uint16), np.zeros((n, 8), np.float32); K = 56
    use = np.array([kind[m] for m in mat]); use = np.where((P[:, 2] < 1.0) & (use == "govde"), "bacak", use)
    k = np.load(folder + "/k_yelek.npz"); YV, YF = k["v"], k["f"]; vest = tree(YV, YF); rim = KDTree(sum(len(l) for l in rims(YF))); [rim.insert(YV[i].tolist(), int(i)) for l in rims(YF) for i in l]; rim.balance()
    for i in np.flatnonzero(np.isin(mat, [names.index(m) for m in ("linen", "thread_cream") if m in names]) & (P[:, 2] > 1.03)):       # yeleğin altındaki gömlek ve yeleğe işlenen iplik yelekle birlikte gider
        q, _, _, far = vest.find_nearest(P[i].tolist(), .035)
        if q is not None and (far < .005 if names[mat[i]] == "thread_cream" else rim.find(q)[2] > .010): use[i] = "govde"
    for k in ("govde", "bacak", "hepsi"):
        rows = np.flatnonzero(use == k)
        if not len(rows): continue
        ids, dist = np.empty((len(rows), K), np.int64), np.empty((len(rows), K)); find = trees[k].find_n
        for r, p in enumerate(P[rows].tolist()):
            got = find(p, K); ids[r] = [g[1] for g in got]; dist[r] = [g[2] for g in got]
        d0 = dist[:, :1]; sig = np.maximum(.011, .55 * d0); g = np.exp(-((dist - d0) / sig) ** 2); g /= g.sum(1)[:, None]
        for a in range(0, len(rows), 8000):
            w = np.einsum("ij,ijk->ik", g[a:a + 8000], W[ids[a:a + 8000]]); top = np.argpartition(-w, 8, 1)[:, :8]; v = np.take_along_axis(w, top, 1); v /= v.sum(1)[:, None]; out_i[rows[a:a + 8000]] = top; out_w[rows[a:a + 8000]] = v
    cloth = np.flatnonzero((mat == names.index("linen")) & (P[:, 2] > 1.0)); soften(P, lv, ls, lt, cloth, out_i, out_w, S + axis * .02 + np.array([0, 0, -.085]), len(bones), use == "govde")
    pouch = (np.isin(mat, [names.index(m) for m in ("leather", "leather_dark")])) & (P[:, 2] > .70) & (P[:, 1] > -.02)                                       # kese eğilmesin: tek parça döner
    if pouch.any(): c = out_i[pouch], out_w[pouch]; dense = np.zeros(len(bones)); np.add.at(dense, c[0].ravel(), c[1].ravel()); top = np.argsort(-dense)[:8]; out_i[pouch] = top; out_w[pouch] = dense[top] / dense[top].sum()
    with open(folder + "/kostum_kemik.bin", "wb") as f: f.write(np.uint32(n).tobytes()); f.write((P * 100).astype(np.float32).tobytes()); f.write(out_i.tobytes()); f.write(out_w.tobytes())
    json.dump(bones, open(folder + "/kostum_kemik.json", "w"))
    cover = tree(P, tri); C = body.v[body.f].mean(1); N = np.cross(body.v[body.f[:, 1]] - body.v[body.f[:, 0]], body.v[body.f[:, 2]] - body.v[body.f[:, 0]]); N /= np.maximum(1e-12, np.linalg.norm(N, axis=1))[:, None]; A = np.where(np.abs(N[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); X = np.cross(A, N); X /= np.linalg.norm(X, axis=1)[:, None]; Y = np.cross(N, X); hide = np.zeros(len(C), bool)
    fan = [N] + [N * .5 + .87 * (math.cos(u) * X + math.sin(u) * Y) for u in np.arange(6) * math.pi / 3]
    for i in range(len(C)):
        o = (C[i] - N[i] * .004).tolist(); hide[i] = all(cover.ray_cast(o, D[i].tolist(), .11)[3] is not None for D in fan)
    show = np.zeros(len(body.v)); show[body.f[~hide].ravel()] = 1; E = edges(body.f)
    for _ in range(4): new = show.copy(); np.maximum.at(new, E[:, 0], show[E[:, 1]]); np.maximum.at(new, E[:, 1], show[E[:, 0]]); show = new
    foot = body.v[body.f].mean(1)[:, 2] < .30; side = np.stack([np.abs(C[:, 0]), C[:, 1], C[:, 2]], 1); along = (side - S) @ axis / np.linalg.norm(L - S)
    deep = ((side[:, 0] > .115) & (C[:, 2] < 1.415) | (side[:, 0] > .140)) & (C[:, 2] > 1.07) & (along < .66); gone = ((show[body.f].min(1) < 1) & hide) | foot | deep;      # koltuk altındaki ten hiçbir açıdan görünmez, kol oynayınca kumaşı deler np.savez(folder + "/ten.npz", hide=gone)
    with open(folder + "/ten.bin", "wb") as f: f.write(np.uint32(gone.sum()).tobytes()); f.write((C[gone] * 100).astype(np.float32).tobytes())
    print("KEMIK %d nokta, %d kemik; gizlenen ten %d / %d ucgen, %.0f sn" % (n, len(bones), gone.sum(), len(gone), time.time() - start), flush=True)

def dress(body, folder, prev=None):
    start = time.time(); d = Dress(); g, s, y = (np.load(folder + "/k_%s.npz" % n) for n in ("gomlek", "salvar", "yelek")); GV, GF, GU, SV, SF, SU, YV, YF, YU = g["v"], g["f"], g["u"], s["v"], s["f"], s["u"], y["v"], y["f"], y["u"]
    YV = neat(unfold(YV, YF, body), YF); GV = neat(GV, GF)
    GV, under = tuck(GV, YV, YF); GV = np.where((under > .012)[:, None], smooth(GV, edges(GF), 2), GV); print("ALTA %.0f sn" % (time.time() - start), flush=True)
    mid = GV[GF].mean(1); keep = ~(under[GF].min(1) > np.where((np.abs(mid[:, 0]) > .085) & (mid[:, 2] > 1.07), .115, .035)) & (mid[:, 2] > 1.015); uv = panels(GU, body)(GF); V, F, used = compact(GV, GF[keep]); wet = np.clip(step(1.30, 1.44, V[:, 2]) * step(.14, .06, np.abs(V[:, 0])), 0, 1); d.add("linen", V, F, uv[keep], .5, .10 + .45 * wet + .3 * step(1.12, 1.03, V[:, 2]), .42)
    for loop in rims(GF):
        c = GV[loop]
        if np.abs(c[:, 0].mean()) < .2 and c[:, 2].mean() > 1.2:
            hem(d, "linen", GV, GF, loop, .0014, .010, .5, .5); N, out = border(GV, GF, loop); tr = tree(GV, GF); p = along(c, .0068); i = [np.linalg.norm(c - q, axis=1).argmin() for q in p]; q, n = inside(GV, GF, p - out[i] * .0085, .0002, tr); stitches(d, "thread_cream", q, q + (np.roll(q, -1, 0) - q) * .62, n, .0006, .45)
            for sgn in (1, -1):                                                            # yaka bağı
                k = np.flatnonzero((np.sign(c[:, 0]) == sgn) & (c[:, 1] > .03)); j = k[np.abs(c[k, 2] - 1.385).argmin()]; h = np.linspace(0, 1, 40); tie = c[j] - out[j] * .006 + N[j] * .003 + np.stack([sgn * (-.004 * h + .007 * np.sin(h * 3)), .004 * np.sin(h * 5) + .010 * h, -.115 * h], -1); low, n = inside(GV, GF, tie, 0., tr); deep = ((tie - low) * n).sum(1); tie = smooth(tie + n * np.maximum(0, .0022 - deep)[:, None], np.stack([np.arange(39), np.arange(1, 40)], 1), 6, .5, np.minimum(1, np.minimum(np.arange(40), 40 - np.arange(40)) / 2.)); rope(d, "cord_linen", tie, np.repeat(N[j][None], 40, 0), .0013, 2, .008, close=False)
    cuffs(d, GV, GF, body)
    near = lambda P: np.arctan2(P[..., 0], P[..., 1]); P = YU[YF]; a = near(P); a = a[:, :1] + (a - a[:, :1] + math.pi) % (2 * math.pi) - math.pi; hold = YV[YF].mean(1)[:, 2] > 1.064; d.add("wool", YV, YF[hold], (np.stack([a * .17, P[..., 2]], -1) / UVS)[hold], .5, .08 + .35 * step(1.10, 1.05, YV[:, 2]), .42); trims(d, YV, YF)
    patch(d, YV, YF, np.array([-.115, .055, 1.40]), (.040, .034), 14, "patch_mustard", "thread_cream"); patch(d, YV, YF, np.array([.075, -.14, 1.22]), (.052, .044), -9, "patch_claret", "thread_mustard")
    K, A = body.bones["calf_l"], body.bones["foot_l"]; side = np.where(SV[:, 0] > 0, 1, -1); c = np.stack([side * (A[0] + (K[0] - A[0]) * (SV[:, 2] - A[2]) / (K[2] - A[2])), A[1] + (K[1] - A[1]) * (SV[:, 2] - A[2]) / (K[2] - A[2])], 1); q = SV[:, :2] - c; r = np.linalg.norm(q, axis=1); shrink = step(.392, .366, SV[:, 2]); SV = SV.copy(); SV[:, :2] = c + q * (1 - shrink * np.clip(1 - .050 / np.maximum(r, .01), 0, 1))[:, None]
    keep = SV[SF].mean(1)[:, 2] < 1.01; V, F, used = compact(SV, SF[keep]); knee = np.exp(-((V[:, 2] - .47) / .05) ** 2) * (V[:, 1] > .04); d.add("salvar", V, F, legs(SU)(SF)[keep], .5 + .25 * knee, .10 + .45 * step(.46, .36, V[:, 2]) + .35 * knee, .34)
    sash(d, body, GV, GF, SV, SF, YV, YF); lower(d, body, SV, SF); extras(d, body, SV, SF); print("DIKIS %.0f sn" % (time.time() - start), flush=True)
    S, L = body.bones["upperarm_l"], body.bones["lowerarm_l"]; d.shade([(body.av, body.af)], pit=S + (L - S) / np.linalg.norm(L - S) * .03 + np.array([0, 0, -.085])); ob = d.export("KeloglanKostum", folder); weigh(body, d, ob, folder)
    if prev:
        color = {"linen": (.80, .72, .58), "wrap": (.72, .64, .50), "wool": (.04, .36, .38), "salvar": (.34, .04, .06), "sash": (.55, .16, .10), "leather": (.30, .17, .09), "leather_dark": (.16, .09, .05), "patch_mustard": (.70, .46, .08), "patch_claret": (.38, .05, .08), "cord_mustard": (.78, .55, .14), "thread_claret": (.5, .06, .10), "thread_cream": (.88, .82, .68), "thread_mustard": (.78, .55, .14), "cord_turq": (.05, .45, .45), "cord_linen": (.75, .66, .5)}
        parts = [(body.av, body.af, (.75, .52, .40))] + [(p[1], p[2], color.get(p[0], (.5, .5, .5))) for p in d.parts]; preview(parts, prev + "/on_tam", ((0, 0), (180, 0), (90, 0), (-35, 8)), (0, 0, .87), 1.85, (640, 1180)); preview(parts, prev + "/on_yakin", ((18, 4), (-25, 4)), (0, 0, 1.38), .62, (900, 900)); preview(parts, prev + "/on_ayak", ((35, 14), (-40, 10)), (0, .03, .20), .62, (900, 900))
