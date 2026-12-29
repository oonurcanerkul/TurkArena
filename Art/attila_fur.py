"""Attila'nın kurt kürkü pelerini ve çizme bantları için tel tel kürk üreteci."""
import os
import sys
import time
import numpy as np
import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import donkey_rig as K
from tailor import normals, step, tree

RNG = np.random.default_rng(17)
K.RNG = RNG

_CACHE = {}


def tri(F):
    """Dörtgen yüzleri üçgenlere böler."""
    return F if F.shape[1] == 3 else np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])


def noise3(P, scale, seed=0):
    """Verilen ölçekte [-1, 1] aralığında yumuşak 3B değer gürültüsü üretir."""
    Q = P / scale
    i = np.floor(Q).astype(np.int64)
    f = Q - i
    u = f * f * (3.0 - 2.0 * f)

    def h(ix, iy, iz):
        v = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1442695041) & 0xFFFFFFFF
        v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((v ^ (v >> 16)) / 2147483647.5) - 1.0

    x, y, z = i[:, 0], i[:, 1], i[:, 2]
    ux, uy, uz = u[:, 0], u[:, 1], u[:, 2]
    c00 = h(x, y, z) + (h(x + 1, y, z) - h(x, y, z)) * ux
    c10 = h(x, y + 1, z) + (h(x + 1, y + 1, z) - h(x, y + 1, z)) * ux
    c01 = h(x, y, z + 1) + (h(x + 1, y, z + 1) - h(x, y, z + 1)) * ux
    c11 = h(x, y + 1, z + 1) + (h(x + 1, y + 1, z + 1) - h(x, y + 1, z + 1)) * ux
    c0 = c00 + (c10 - c00) * uy
    c1 = c01 + (c11 - c01) * uy
    return c0 + (c1 - c0) * uz


def edge_dir(V, F, kenar):
    """Her köşede en yakın kenara doğru birim yüzey yönünü (-grad kenar) hesaplar."""
    T = tri(F)
    v0, v1, v2 = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    e1, e2 = v1 - v0, v2 - v0
    nf = np.cross(e1, e2)
    area2 = np.maximum(1e-12, (nf * nf).sum(1, keepdims=True))
    ds1 = (kenar[T[:, 1]] - kenar[T[:, 0]])[:, None]
    ds2 = (kenar[T[:, 2]] - kenar[T[:, 0]])[:, None]
    g = -(np.cross(e2, nf) * ds1 + np.cross(nf, e1) * ds2) / area2
    area = np.sqrt(area2)
    acc = np.zeros_like(V)
    for col in range(3):
        np.add.at(acc, T[:, col], g * area)
    return acc / np.maximum(1e-6, np.linalg.norm(acc, axis=1, keepdims=True))


def spread_leads(P, m):
    """Yüzey boyunca dengeli ve doğal dağılmış m tutam önderi seçer."""
    n = len(P)
    m = max(1, min(m, n))
    lead = np.empty(m, dtype=np.int64)
    lead[0] = RNG.integers(n)
    d2 = np.full(n, np.inf)
    jitter = RNG.uniform(0.70, 1.0, n)
    for i in range(1, m):
        diff = P - P[lead[i - 1]]
        d2 = np.minimum(d2, (diff * diff).sum(1))
        lead[i] = int(np.argmax(d2 * jitter))
    return lead


def clumps(P, lead):
    """Her teli en yakın tutam önderine bağlar: (tutam no, önder indeksi)."""
    from mathutils.kdtree import KDTree

    m = len(lead)
    kd = KDTree(m)
    for i, p in enumerate(P[lead].tolist()):
        kd.insert(p, i)
    kd.balance()
    cid = np.array([kd.find(p)[1] for p in P.tolist()], dtype=np.int64)
    return cid, lead[cid]


def grow(P, M, T, L, dip=0.0005):
    """Birim teğet dizisini toplayıp tam boyda eğri noktaları kurar."""
    T = T / np.maximum(1e-6, np.linalg.norm(T, axis=2, keepdims=True))
    d = T * (L / T.shape[1])[:, None, None]
    return np.concatenate([np.zeros((len(P), 1, 3)), np.cumsum(d, axis=1)], axis=1) + P[:, None] - M[:, None] * dip


def clump_pull(S, P, M, n_clump, g_lo, g_hi, free_rate=0.10, zone=None):
    """Telleri uca doğru u^1.5 eğrisiyle tutam önderine toplar; serbest telleri ayırır."""
    n, n_pts, _ = S.shape
    lead = spread_leads(P, n_clump)
    cid, own = clumps(P, lead)
    clump_g = RNG.uniform(g_lo, g_hi, len(lead))
    gather = np.clip(clump_g[cid] + RNG.normal(0.0, 0.04, n), g_lo, g_hi)
    # Kıvrım veya yaka sınırından karşıya çekilmesini önle
    cohere = step(0.20, 0.75, (M * M[own]).sum(1))
    if zone is not None:
        cohere *= 1.0 - 0.65 * np.abs(zone - zone[own])
    free = RNG.random(n) < free_rate
    gather = np.where(free, 0.0, gather * cohere)
    u = np.linspace(0.0, 1.0, n_pts)
    w = (gather[:, None] * (u ** 1.5)[None, :])[..., None]
    return S + (S[own] - S) * w, cid


def push(S, wall, gap=0.0046, reach=0.08, smooth=True):
    """Kök hariç noktaları çarpışma kabuğunun en az 4 mm dışına iter ve yumuşatır."""
    S = S.copy()
    fn = wall.find_nearest
    n_strands, n_pts, _ = S.shape
    m = n_pts - 1
    pts = S[:, 1:].reshape(-1, 3).tolist()
    moved = set()
    for i, p in enumerate(pts):
        loc, n, _, d = fn(p, reach)
        if loc is None:
            continue
        h = (p[0] - loc[0]) * n[0] + (p[1] - loc[1]) * n[1] + (p[2] - loc[2]) * n[2]
        if d < gap:
            if h < gap:
                k = gap - h
                pts[i] = (p[0] + n[0] * k, p[1] + n[1] * k, p[2] + n[2] * k)
                moved.add(i // m)
        elif h < -0.35 * d:
            pts[i] = (loc[0] + n[0] * gap, loc[1] + n[1] * gap, loc[2] + n[2] * gap)
            moved.add(i // m)
    S[:, 1:] = np.asarray(pts, float).reshape(n_strands, m, 3)
    if smooth and n_pts > 2:
        S[:, 1:-1] = 0.60 * S[:, 1:-1] + 0.20 * (S[:, :-2] + S[:, 2:])
        if moved:
            idx = np.fromiter(moved, dtype=np.int64)
            S[idx] = push(S[idx], wall, gap=0.0042, reach=reach, smooth=False)
    return S


def clear_face(S, wall=None):
    """Yüz ve çene bölgesine (|x|<0.085, y>0.02, z>1.42) giren noktaları dışarı-aşağı alır."""
    S = S.copy()
    x, y, z = S[..., 0], S[..., 1], S[..., 2]
    root_sign = np.where(S[:, :1, 0] < 0.0, -1.0, 1.0)
    sx = np.where(np.abs(x) > 1e-4, np.sign(x), root_sign)
    soft = step(0.105, 0.080, np.abs(x)) * step(0.005, 0.030, y) * step(1.400, 1.425, z)
    if np.any(soft > 0.0):
        S[..., 0] += sx * 0.028 * soft
        S[..., 1] -= 0.014 * soft
        S[..., 2] -= 0.026 * soft
    bad = (np.abs(S[..., 0]) < 0.085) & (S[..., 1] > 0.02) & (S[..., 2] > 1.42)
    if np.any(bad):
        dz = S[bad, 2] - 1.415
        S[bad, 0] += sx[bad] * (0.020 + 0.60 * dz)
        S[bad, 1] -= 0.010 + 0.30 * dz
        S[bad, 2] = 1.415 - 0.25 * dz
    if wall is not None and (np.any(soft > 0.0) or np.any(bad)):
        idx = np.flatnonzero(np.any((soft > 0.0) | bad, axis=1))
        S[idx] = push(S[idx], wall, gap=0.0044, reach=0.08, smooth=False)
        bad2 = (np.abs(S[..., 0]) < 0.085) & (S[..., 1] > 0.02) & (S[..., 2] > 1.42)
        if np.any(bad2):
            S[bad2, 0] = np.where(sx[bad2] >= 0.0, 0.090, -0.090)
            S[bad2, 2] = np.minimum(S[bad2, 2], 1.414)
    return S


def dyed(C, spread=0.20, at=None):
    """Tel başına log-normal ton farkı ve 5-8 cm ölçekli bölgesel doku ekler."""
    m = np.exp(RNG.normal(0.0, spread, len(C)))
    if at is not None:
        m *= 1.0 + 0.14 * noise3(at, 0.065, 31) + 0.08 * noise3(at, 0.032, 33)
    return np.clip(C * m[:, None], 0.012, 0.85)


def wolf_color(P, M, edge, guard, cape=True):
    """Kır kurt postu doğrusal RGB kök rengi üretir (damarlar, sırt/omuz koyuluğu, açık kenar)."""
    n = len(P)
    vein = 0.65 * noise3(P, 0.068, 51) + 0.35 * noise3(P, 0.044, 53)
    pale_edge = step(0.045, 0.004, edge)
    if cape:
        spine = step(0.16, 0.02, np.abs(P[:, 0])) * step(0.0, -0.08, P[:, 1])
        sh_top = step(0.25, 0.75, M[:, 2]) * step(1.27, 1.35, P[:, 2])
    else:
        spine = np.zeros(n)
        sh_top = np.zeros(n)
    dark_zone = np.clip(0.55 * spine + 0.45 * sh_top - 0.42 * pale_edge + 0.60 * vein, -1.0, 1.0)
    if guard:
        p_dark = np.clip(0.30 + 0.16 * dark_zone, 0.10, 0.54)
        p_white = np.clip(0.08 - 0.03 * dark_zone + 0.04 * pale_edge, 0.03, 0.16)
        q = RNG.random(n)
        base = np.where(
            (q < p_dark)[:, None],
            np.array([0.050, 0.047, 0.045]),
            np.where(
                (q > 1.0 - p_white)[:, None],
                np.array([0.55, 0.53, 0.50]),
                np.array([0.17, 0.16, 0.15]),
            ),
        )
        base = base * (1.0 - 0.16 * dark_zone)[:, None]
        C = dyed(base, spread=0.20, at=P)
    else:
        base = np.broadcast_to(np.array([0.36, 0.33, 0.29]), (n, 3)).copy()
        base *= (1.0 - 0.18 * dark_zone)[:, None]
        C = dyed(base, spread=0.16, at=P)
    return np.clip(C * RNG.uniform(0.97, 1.03, (n, 3)), 0.012, 0.85)


def radial_neck(P):
    """Boyun ekseninden (0, -0.01) yatayda dışarı bakan birim yönü döndürür."""
    rad = np.stack([P[:, 0], P[:, 1] + 0.01, np.zeros(len(P))], axis=1)
    return rad / np.maximum(1e-4, np.linalg.norm(rad, axis=1, keepdims=True))


def cape_flow(P, M):
    """Pelerin akış alanı: yerçekimi izdüşümü, omuz tepesi dışa dönüş, sırt açılması ve gürültü."""
    n = len(P)
    g = np.array([0.0, 0.0, -1.0])
    g_tan = g[None] - M * (-M[:, 2:3])
    rad_xy = radial_neck(P)
    top = step(0.15, 0.75, M[:, 2]) * step(1.24, 1.33, P[:, 2])
    f = g_tan + (0.85 * top)[:, None] * rad_xy
    f[:, 0] += 0.24 * np.tanh(P[:, 0] / 0.08) * step(0.02, -0.06, P[:, 1])
    f = f - M * (f * M).sum(1, keepdims=True)
    fn = np.linalg.norm(f, axis=1, keepdims=True)
    bad = fn[:, 0] < 1e-5
    if np.any(bad):
        f[bad] = rad_xy[bad] - M[bad] * (rad_xy[bad] * M[bad]).sum(1, keepdims=True)
        fn = np.linalg.norm(f, axis=1, keepdims=True)
    f /= np.maximum(1e-6, fn)
    ang = np.radians(22.0 * np.tanh(1.8 * noise3(P, 0.08, 11)) + RNG.normal(0.0, 4.5, n))
    side = np.cross(M, f)
    f = f * np.cos(ang)[:, None] + side * np.sin(ang)[:, None]
    return f / np.maximum(1e-6, np.linalg.norm(f, axis=1, keepdims=True))


def boot_flow(P, M):
    """Çizme kürk bandı akış alanı: aşağı sarkan yüzey teğeti ve yumuşak gürültü."""
    n = len(P)
    g = np.array([0.0, 0.0, -1.0])
    f = g[None] - M * (-M[:, 2:3])
    fn = np.linalg.norm(f, axis=1, keepdims=True)
    f /= np.maximum(1e-6, fn)
    ang = np.radians(15.0 * np.tanh(1.8 * noise3(P, 0.05, 17)) + RNG.normal(0.0, 4.0, n))
    side = np.cross(M, f)
    f = f * np.cos(ang)[:, None] + side * np.sin(ang)[:, None]
    return f / np.maximum(1e-6, np.linalg.norm(f, axis=1, keepdims=True))


def pick_roots(V, F, kenar, count, mask=None):
    """Kenara 1.2 cm kala yoğunluğu 1.5 kata çıkararak kökleri ve kenar bilgisini seçer."""
    w = 1.0 + 0.5 * step(0.015, 0.002, kenar)
    if mask is not None:
        w = w * mask
    od = edge_dir(V, F, kenar)
    attr = np.column_stack([kenar, od])
    P, M, A = K.pick(V, F, attr, w, count)
    edge = np.maximum(0.0, A[:, 0])
    out_dir = A[:, 1:4]
    out_dir /= np.maximum(1e-6, np.linalg.norm(out_dir, axis=1, keepdims=True))
    return P, M, edge, out_dir


def make_cape(V, F, kenar, wall, guard, count):
    """Pelerin için alt tüy (5 nokta) veya üst kıl (8 nokta) üretir."""
    face_box = (np.abs(V[:, 0]) < 0.085) & (V[:, 1] > 0.02) & (V[:, 2] > 1.42)
    P, M, edge, out_dir = pick_roots(V, F, kenar, count, mask=(~face_box).astype(float))
    n = len(P)
    n_pts = 8 if guard else 5
    u = np.linspace(0.0, 1.0, n_pts)
    qm = 0.5 * (u[:-1] + u[1:])

    f = cape_flow(P, M)
    rad_xy = radial_neck(P)
    side = np.cross(M, f)
    collar = step(1.355, 1.385, P[:, 2]) * step(0.032, 0.006, edge)
    z_lo = float(np.percentile(V[:, 2], 12))
    below_edge = step(0.055, 0.008, edge) * step(-0.15, -0.55, out_dir[:, 2])
    low_edge = step(0.045, 0.008, edge) * step(z_lo + 0.12, z_lo + 0.02, P[:, 2])
    hem = np.maximum(below_edge, low_edge) * (1.0 - collar)

    n_len = np.tanh(1.5 * noise3(P, 0.058, 23))
    if guard:
        L = (0.055 + 0.011 * collar + 0.025 * hem) * (1.0 + 0.14 * n_len) * RNG.uniform(0.88, 1.13, n)
        lift = np.radians(RNG.uniform(35.0, 50.0, n))
        w_n = np.sin(lift)[:, None] * (1.0 - qm[None] ** 1.6)
        w_f = np.cos(lift)[:, None] + 0.35 * (qm[None] ** 1.3)
        w_g = 0.42 * (qm[None] ** 1.5)
    else:
        L = (0.029 + 0.004 * collar + 0.005 * hem) * (1.0 + 0.12 * n_len) * RNG.uniform(0.85, 1.15, n)
        lift = np.radians(RNG.uniform(38.0, 52.0, n))
        w_n = np.sin(lift)[:, None] * (1.0 - 0.85 * (qm[None] ** 1.6))
        w_f = np.cos(lift)[:, None] + 0.25 * (qm[None] ** 1.3)
        w_g = 0.24 * (qm[None] ** 1.5)

    # Uca doğru hafif S kıvrımı
    s_lat = (0.14 * noise3(P, 0.07, 41) + RNG.normal(0.0, 0.05, n))[:, None] * np.sin(np.pi * (1.7 * qm[None] - 0.25)) * (qm[None] ** 0.8)
    s_nrm = (0.09 * noise3(P, 0.07, 43) + RNG.normal(0.0, 0.03, n))[:, None] * np.sin(np.pi * (2.0 * qm[None] - 0.5)) * (qm[None] ** 0.9)

    grav = np.array([0.0, 0.0, -1.0])[None, None, :]
    T_base = f[:, None] * w_f[..., None] + M[:, None] * (w_n + s_nrm)[..., None] + side[:, None] * s_lat[..., None] + grav * w_g[..., None]

    # Boyun kenarı: önce dışa-yukarı kalkar, sonra dışarı-aşağı devrilir
    up = np.array([0.0, 0.0, 1.0])[None, None, :]
    c_rad = (0.55 + 0.55 * np.sin(np.pi * qm))[None, :, None]
    c_up = (0.85 * (1.0 - 2.05 * qm))[None, :, None]
    c_n = (0.25 * (1.0 - qm))[None, :, None]
    T_col = rad_xy[:, None] * c_rad + up * c_up + M[:, None] * c_n + side[:, None] * (0.6 * s_lat)[..., None]
    T = T_base * (1.0 - collar)[:, None, None] + T_col * collar[:, None, None]

    # Kenardan boşluğa sarkan kısım yerçekimiyle aşağı döner
    along_out = (f * out_dir).sum(1)
    d_cross = edge / np.maximum(0.25, along_out)
    overhang = step(0.0, 0.020, L[:, None] * qm[None] - d_cross[:, None]) * step(0.15, 0.45, along_out)[:, None] * (1.0 - collar)[:, None]
    T = T + grav * (1.65 * overhang)[..., None]

    S = grow(P, M, T, L, dip=0.0005)
    if guard:
        S, _ = clump_pull(S, P, M, n_clump=260, g_lo=0.55, g_hi=0.80, free_rate=0.10, zone=collar)
    else:
        S, _ = clump_pull(S, P, M, n_clump=500, g_lo=0.25, g_hi=0.45, free_rate=0.10, zone=collar)

    S = push(S, wall, gap=0.0046, reach=0.08)
    S = clear_face(S, wall)
    C = wolf_color(P, M, edge, guard=guard, cape=True)
    return S, C, edge


def make_boot(V, F, kenar, wall, guard, count):
    """İki çizmenin kürk bandı için alt tüy (5 nokta) veya üst kıl (8 nokta) üretir."""
    P, M, edge, out_dir = pick_roots(V, F, kenar, count)
    n = len(P)
    n_pts = 8 if guard else 5
    u = np.linspace(0.0, 1.0, n_pts)
    qm = 0.5 * (u[:-1] + u[1:])

    f = boot_flow(P, M)
    side = np.cross(M, f)
    n_len = np.tanh(1.5 * noise3(P, 0.042, 27))
    low_rim = step(0.025, 0.004, edge) * step(-0.2, -0.6, out_dir[:, 2])

    if guard:
        L = (0.034 + 0.005 * low_rim) * (1.0 + 0.12 * n_len) * RNG.uniform(0.86, 1.14, n)
        lift = np.radians(RNG.uniform(32.0, 44.0, n))
        w_n = np.sin(lift)[:, None] * (1.0 - qm[None] ** 1.5)
        w_f = np.cos(lift)[:, None] + 0.35 * (qm[None] ** 1.2)
        w_g = 0.50 * (qm[None] ** 1.4)
    else:
        L = 0.0175 * (1.0 + 0.10 * n_len) * RNG.uniform(0.85, 1.15, n)
        lift = np.radians(RNG.uniform(36.0, 48.0, n))
        w_n = np.sin(lift)[:, None] * (1.0 - 0.85 * (qm[None] ** 1.5))
        w_f = np.cos(lift)[:, None] + 0.25 * (qm[None] ** 1.2)
        w_g = 0.28 * (qm[None] ** 1.4)

    s_lat = (0.10 * noise3(P, 0.045, 47) + RNG.normal(0.0, 0.04, n))[:, None] * np.sin(np.pi * (1.7 * qm[None] - 0.25)) * (qm[None] ** 0.8)
    grav = np.array([0.0, 0.0, -1.0])[None, None, :]
    T = f[:, None] * w_f[..., None] + M[:, None] * w_n[..., None] + side[:, None] * s_lat[..., None] + grav * w_g[..., None]

    along_out = (f * out_dir).sum(1)
    d_cross = edge / np.maximum(0.25, along_out)
    overhang = step(0.0, 0.014, L[:, None] * qm[None] - d_cross[:, None]) * step(0.15, 0.45, along_out)[:, None]
    T = T + grav * (1.50 * overhang)[..., None]

    S = grow(P, M, T, L, dip=0.0004)
    if guard:
        S, _ = clump_pull(S, P, M, n_clump=65, g_lo=0.55, g_hi=0.80, free_rate=0.10)
    else:
        S, _ = clump_pull(S, P, M, n_clump=100, g_lo=0.25, g_hi=0.45, free_rate=0.10)

    S = push(S, wall, gap=0.0044, reach=0.06)
    C = wolf_color(P, M, edge, guard=guard, cape=False)
    return S, C, edge


def loft(S, surf, mask=None):
    """Tel uçlarının kaynak yüzeyden ortalama uzaklığını (metre) hesaplar."""
    tips = S[:, -1] if mask is None or not np.any(mask) else S[mask, -1]
    fn = surf.find_nearest
    ds = [q[3] for q in (fn(p, 0.25) for p in tips.tolist()) if q[3] is not None]
    return float(np.mean(ds)) if ds else 0.0


def load_data(folder):
    """k_kurk.npz dosyasından pelerin, bot ve duvar verilerini yükler."""
    z = np.load(os.path.join(folder, "k_kurk.npz"))
    return {
        "p_v": z["pelerin_v"].astype(float),
        "p_f": z["pelerin_f"].astype(np.int64),
        "p_k": np.maximum(0.0, np.nan_to_num(z["pelerin_kenar"].astype(float), nan=0.0)),
        "b_v": z["bot_v"].astype(float),
        "b_f": z["bot_f"].astype(np.int64),
        "b_k": np.maximum(0.0, np.nan_to_num(z["bot_kenar"].astype(float), nan=0.0)),
        "d_v": z["duvar_v"].astype(float),
        "d_f": z["duvar_f"].astype(np.int64),
    }


def generate(folder):
    """Pelerin ve çizme bantları için bütün kürk katmanlarını üretir."""
    d = load_data(folder)
    wall = tree(d["d_v"], tri(d["d_f"]))
    cape_tree = tree(d["p_v"], tri(d["p_f"]))
    boot_tree = tree(d["b_v"], tri(d["b_f"]))

    S_pu, C_pu, e_pu = make_cape(d["p_v"], d["p_f"], d["p_k"], wall, guard=False, count=15000)
    S_pg, C_pg, e_pg = make_cape(d["p_v"], d["p_f"], d["p_k"], wall, guard=True, count=9000)
    S_bu, C_bu, e_bu = make_boot(d["b_v"], d["b_f"], d["b_k"], wall, guard=False, count=3000)
    S_bg, C_bg, e_bg = make_boot(d["b_v"], d["b_f"], d["b_k"], wall, guard=True, count=2200)

    rows = [
        (S_pu, C_pu, 0),
        (S_bu, C_bu, 0),
        (S_pg, C_pg, 1),
        (S_bg, C_bg, 1),
    ]
    stats = [
        ("pelerin alt", S_pu, loft(S_pu, cape_tree, e_pu > 0.035), loft(S_pu, cape_tree)),
        ("pelerin ust", S_pg, loft(S_pg, cape_tree, e_pg > 0.035), loft(S_pg, cape_tree)),
        ("bot alt", S_bu, loft(S_bu, boot_tree, e_bu > 0.015), loft(S_bu, boot_tree)),
        ("bot ust", S_bg, loft(S_bg, boot_tree, e_bg > 0.015), loft(S_bg, boot_tree)),
    ]
    return rows, stats


def fur(folder):
    """Bütün kürkü üretir, attila_kurk.abc yazar ve özet ölçütleri yazdırır."""
    start = time.time()
    rows, stats = generate(folder)
    _CACHE[os.path.abspath(folder)] = rows
    K.write(rows, folder, "attila_kurk")

    face_hits = 0
    for S, _, _ in rows:
        face_hits += int(np.sum((np.abs(S[..., 0]) < 0.085) & (S[..., 1] > 0.02) & (S[..., 2] > 1.42)))

    total_strands = sum(len(S) for S, _, _ in rows)
    for name, S, d_in, d_all in stats:
        zmin, zmax = float(S[..., 2].min()), float(S[..., 2].max())
        print(
            "%-12s %5d tel (%d nkt) | z=[%.3f, %.3f] | kabariklik ic %.2f cm (tum %.2f cm)"
            % (name, len(S), S.shape[1], zmin, zmax, d_in * 100.0, d_all * 100.0),
            flush=True,
        )
    print(
        "TOPLAM %d tel | yuz ihlal=%d | sure %.1f sn" % (total_strands, face_hits, time.time() - start),
        flush=True,
    )
    return rows


def _make_mat(name, rgba):
    """Workbench önizlemesi için düz renkli malzeme oluşturur."""
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = rgba
    return mat


def _add_mesh(name, V, F, mat):
    """Numpy dizilerinden sahneye ağ nesnesi ekler."""
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], F.tolist())
    me.update()
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    ob.color = mat.diffuse_color
    bpy.context.collection.objects.link(ob)
    return ob


def _add_curves(name, strands, mat, bevel=0.0006):
    """Tel dizisinden ince bevel eğri nesnesi oluşturur."""
    if not strands:
        return None
    cu = bpy.data.curves.new(name, type="CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = bevel
    cu.bevel_resolution = 1
    cu.resolution_u = 1
    for pts in strands:
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        co = np.empty((len(pts), 4), dtype=np.float32)
        co[:, :3] = pts
        co[:, 3] = 1.0
        sp.points.foreach_set("co", co.ravel())
    ob = bpy.data.objects.new(name, cu)
    ob.data.materials.append(mat)
    ob.color = mat.diffuse_color
    bpy.context.collection.objects.link(ob)
    return ob


def look(folder, out, rows=None):
    """Her 4 telden birini ince eğri yapıp Workbench ile ön ve arka-yan 900x900 PNG kaydeder."""
    from mathutils import Vector

    if rows is None:
        rows = _CACHE.get(os.path.abspath(folder))
        if rows is None:
            rows, _ = generate(folder)

    d = load_data(folder)
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    mat_cape = _make_mat("pelerin_gri", (0.13, 0.13, 0.14, 1.0))
    mat_body = _make_mat("beden_gri", (0.21, 0.19, 0.18, 1.0))
    mat_under = _make_mat("alt_tuy", (0.62, 0.59, 0.54, 1.0))
    mat_mid = _make_mat("ust_orta", (0.42, 0.40, 0.38, 1.0))
    mat_dark = _make_mat("ust_koyu", (0.11, 0.105, 0.10, 1.0))
    mat_light = _make_mat("ust_ak", (0.76, 0.74, 0.71, 1.0))

    _add_mesh("pelerin", d["p_v"], d["p_f"], mat_cape)
    _add_mesh("bot", d["b_v"], d["b_f"], mat_cape)
    _add_mesh("duvar", d["d_v"], d["d_f"], mat_body)

    buckets = {"under": [], "dark": [], "mid": [], "light": []}
    for S, C, g in rows:
        S4, C4 = S[::4], C[::4]
        if g == 0:
            buckets["under"].extend(S4)
        else:
            lum = C4.mean(1)
            for pts, v in zip(S4, lum):
                if v < 0.09:
                    buckets["dark"].append(pts)
                elif v > 0.38:
                    buckets["light"].append(pts)
                else:
                    buckets["mid"].append(pts)

    _add_curves("tuy_alt", buckets["under"], mat_under)
    _add_curves("kil_koyu", buckets["dark"], mat_dark)
    _add_curves("kil_orta", buckets["mid"], mat_mid)
    _add_curves("kil_ak", buckets["light"], mat_light)

    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 900
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_cavity = True
    scene.display.shading.show_shadows = True

    world = bpy.data.worlds.new("OnizlemeDunya")
    world.color = (0.20, 0.21, 0.23)
    scene.world = world

    cam_data = bpy.data.cameras.new("Kamera")
    cam_data.lens = 52.0
    cam_data.clip_start = 0.05
    cam_data.clip_end = 50.0
    cam = bpy.data.objects.new("Kamera", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    views = (
        ("attila_kurk_on.png", (0.0, 2.25, 1.15), (0.0, 0.0, 0.96)),
        ("attila_kurk_arka_yan.png", (1.55, -1.65, 1.25), (0.0, -0.02, 0.98)),
    )
    for fname, loc, target in views:
        cam.location = loc
        cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        path = os.path.join(out, fname)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        print("ONIZLEME %s" % path, flush=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not argv:
        raise SystemExit("Kullanım: blender -b --factory-startup -P attila_fur.py -- <klasor> [onizleme]")
    folder = argv[0]
    rows = fur(folder)
    if len(argv) > 1:
        look(folder, argv[1], rows)
