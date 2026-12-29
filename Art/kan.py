"""Gerçekçi 2048x2048 (4x4 hücreli) kan lekesi atlası üreticisi.
Kullanım: python kan.py cikti.png
Yalnızca numpy ve standart kütüphane (zlib, struct) kullanır."""
import math
import struct
import sys
import zlib
import numpy as np

ATLAS_SIZE = 2048
GRID = 4
CELL_SIZE = ATLAS_SIZE // GRID
PX = np.float32(2.0 / (CELL_SIZE - 1))
SAFE_LIMIT = 0.878  # > %6 boşluk (512 px hücrede ~31 px kenar boşluğu)


def _chunk(tag, data):
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def write_png_rgba(path, rgba):
    """8-bit RGBA (H, W, 4) numpy dizisini zlib ve struct ile PNG olarak yazar."""
    h, w, c = rgba.shape
    if c != 4 or rgba.dtype != np.uint8:
        raise ValueError("RGBA uint8 (H, W, 4) dizisi bekleniyor")
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    raw = np.empty((h, w * 4 + 1), dtype=np.uint8)
    raw[:, 0] = 0
    raw[:, 1:] = rgba.reshape(h, w * 4)
    compressed = zlib.compress(raw.tobytes(), level=6)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(_chunk(b"IHDR", ihdr))
        f.write(_chunk(b"IDAT", compressed))
        f.write(_chunk(b"IEND", b""))


def smoothstep(edge0, edge1, x):
    t = np.clip((x - np.float32(edge0)) / np.float32(edge1 - edge0), np.float32(0.0), np.float32(1.0))
    return t * t * (np.float32(3.0) - np.float32(2.0) * t)


def smin(a, b, k):
    kf = np.float32(k)
    h = np.maximum(kf - np.abs(a - b), np.float32(0.0)) / kf
    return np.minimum(a, b) - h * h * kf * np.float32(0.25)


def perlin_grid(lin, freq, rng):
    """Düzenli 1B eksen vektörü (lin) üzerinde hızlı 2B Perlin gradyan gürültüsü."""
    period = max(32, int(math.ceil(freq * 2.5)) + 8)
    ox = np.float32(period * 0.5 + rng.uniform(0.0, 12.0))
    oy = np.float32(period * 0.5 + rng.uniform(0.0, 12.0))
    u = lin * np.float32(freq) + ox
    v = lin * np.float32(freq) + oy

    xi = np.floor(u).astype(np.int32)
    yi = np.floor(v).astype(np.int32)
    xf = (u - xi).astype(np.float32)
    yf = (v - yi).astype(np.float32)

    ix0 = xi % period
    iy0 = yi % period
    ix1 = (ix0 + 1) % period
    iy1 = (iy0 + 1) % period

    angles = rng.uniform(0.0, 2.0 * np.pi, size=(period, period)).astype(np.float32)
    gx = np.cos(angles)
    gy = np.sin(angles)

    tx = xf * xf * xf * (xf * (xf * np.float32(6.0) - np.float32(15.0)) + np.float32(10.0))
    ty = yf * yf * yf * (yf * (yf * np.float32(6.0) - np.float32(15.0)) + np.float32(10.0))

    gx0 = gx[iy0]
    gy0 = gy[iy0]
    gx1 = gx[iy1]
    gy1 = gy[iy1]

    xf0 = xf[None, :]
    xf1 = xf0 - np.float32(1.0)
    yf0 = yf[:, None]
    yf1 = yf0 - np.float32(1.0)

    n00 = gx0[:, ix0] * xf0 + gy0[:, ix0] * yf0
    n10 = gx0[:, ix1] * xf1 + gy0[:, ix1] * yf0
    n01 = gx1[:, ix0] * xf0 + gy1[:, ix0] * yf1
    n11 = gx1[:, ix1] * xf1 + gy1[:, ix1] * yf1

    nx0 = n00 + tx[None, :] * (n10 - n00)
    nx1 = n01 + tx[None, :] * (n11 - n01)
    return nx0 + ty[:, None] * (nx1 - nx0)


def fbm_grid(lin, freqs, weights, rng):
    acc = np.zeros((lin.size, lin.size), dtype=np.float32)
    total = np.float32(0.0)
    for f, w in zip(freqs, weights):
        acc += perlin_grid(lin, f, rng) * np.float32(w)
        total += np.float32(w)
    return acc / total


def bbox_slices(min_x, max_x, min_y, max_y):
    scale = 0.5 * (CELL_SIZE - 1)
    x0 = max(0, int(math.floor((min_x + 1.0) * scale)))
    x1 = min(CELL_SIZE, int(math.ceil((max_x + 1.0) * scale)) + 1)
    y0 = max(0, int(math.floor((min_y + 1.0) * scale)))
    y1 = min(CELL_SIZE, int(math.ceil((max_y + 1.0) * scale)) + 1)
    if x0 >= x1 or y0 >= y1:
        return None
    return slice(y0, y1), slice(x0, x1)


def sd_capsule_tapered(x, y, ax, ay, bx, by, ra, rb, bend=0.0, taper_exp=1.0, tip_bulb=0.0):
    """Eğri ve incelen sıvı kapsülü / kuyruklu damla işaretli uzaklık alanı."""
    dx = bx - ax
    dy = by - ay
    seg_len = math.hypot(dx, dy)
    if seg_len < 1e-6:
        return np.hypot(x - np.float32(ax), y - np.float32(ay)) - np.float32(ra)

    tx = np.float32(dx / seg_len)
    ty = np.float32(dy / seg_len)
    nx = -ty
    ny = tx

    pax = x - np.float32(ax)
    pay = y - np.float32(ay)
    s = np.clip((pax * tx + pay * ty) / np.float32(seg_len), np.float32(0.0), np.float32(1.0))

    cx = np.float32(ax) + s * np.float32(dx)
    cy = np.float32(ay) + s * np.float32(dy)
    if bend != 0.0:
        lat = np.float32(4.0 * bend) * s * (np.float32(1.0) - s)
        cx = cx + lat * nx
        cy = cy + lat * ny

    dist = np.hypot(x - cx, y - cy)
    if taper_exp == 1.0:
        rad = np.float32(ra) + np.float32(rb - ra) * s
    else:
        rad = np.float32(rb) + np.float32(ra - rb) * np.power(np.float32(1.0) - s, np.float32(taper_exp))
    if tip_bulb > 0.0:
        u = (s - np.float32(0.90)) / np.float32(0.11)
        rad = rad + np.float32(tip_bulb) * np.exp(-(u * u))
    return dist - rad


def stamp_capsule(d, X, Y, ax, ay, bx, by, ra, rb, bend=0.0, taper_exp=1.0, tip_bulb=0.0,
                  smin_k=0.0, noise_hi=None, noise_amp=0.0):
    pad = max(ra, rb) + tip_bulb + abs(bend) + smin_k + abs(noise_amp) + 0.06
    sl = bbox_slices(min(ax, bx) - pad, max(ax, bx) + pad, min(ay, by) - pad, max(ay, by) + pad)
    if sl is None:
        return
    sy, sx = sl
    sd = sd_capsule_tapered(X[sy, sx], Y[sy, sx], ax, ay, bx, by, ra, rb, bend, taper_exp, tip_bulb)
    if noise_hi is not None and noise_amp > 0.0:
        sd = sd + noise_hi[sy, sx] * np.float32(noise_amp)
    if smin_k > 0.0:
        d[sy, sx] = smin(d[sy, sx], sd, smin_k)
    else:
        d[sy, sx] = np.minimum(d[sy, sx], sd)


def clamp_point(x, y, limit=0.81):
    return max(-limit, min(limit, x)), max(-limit, min(limit, y))


def sample_clustered_angles(count, rng, n_clusters=3):
    """Çiçek gibi eşit aralıklı olmayan, doğal kümelenmiş rastgele açılar üretir."""
    centers = rng.uniform(0.0, 2.0 * math.pi, size=n_clusters)
    angles = []
    for _ in range(count):
        if rng.random() < 0.65:
            c = centers[rng.integers(0, n_clusters)]
            a = c + rng.normal(0.0, 0.55)
        else:
            a = rng.uniform(0.0, 2.0 * math.pi)
        angles.append(a % (2.0 * math.pi))
    return angles


def make_impact_drop(variant, X, Y, lin, rng, noise_hi):
    """Hücre 0-5: Tek damlanın yüzeye düşüşü (tırtıklı düzensiz kenar + uydu damlalar)."""
    profiles = (
        # (r0, aspect, n_spines, spine_len_scale, n_sats, warp_amp, edge_amp)
        (0.30, 1.08, 18, 0.42, 24, 0.062, 0.017),
        (0.26, 1.12, 28, 0.62, 42, 0.070, 0.022),
        (0.31, 1.21, 20, 0.48, 28, 0.075, 0.019),
        (0.23, 1.05, 16, 0.36, 22, 0.055, 0.016),
        (0.32, 1.15, 26, 0.56, 36, 0.080, 0.021),
        (0.25, 1.18, 23, 0.52, 34, 0.085, 0.023),
    )
    r0, aspect, n_spines, spine_scale, n_sats, warp_amp, edge_amp = profiles[variant]
    cx = float(rng.uniform(-0.06, 0.06))
    cy = float(rng.uniform(-0.06, 0.06))
    rot = float(rng.uniform(0.0, 2.0 * math.pi))
    ca, sa = math.cos(rot), math.sin(rot)

    wx = fbm_grid(lin, (2.2, 5.1, 10.4), (1.0, 0.48, 0.22), rng) * np.float32(warp_amp)
    wy = fbm_grid(lin, (2.4, 5.5, 11.2), (1.0, 0.48, 0.22), rng) * np.float32(warp_amp)

    dx = (X - np.float32(cx)) + wx
    dy = (Y - np.float32(cy)) + wy
    lx = dx * np.float32(ca) + dy * np.float32(sa)
    ly = -dx * np.float32(sa) + dy * np.float32(ca)

    inv_a = np.float32(1.0 / math.sqrt(aspect))
    mul_a = np.float32(math.sqrt(aspect))
    d = np.hypot(lx * inv_a, ly * mul_a) - np.float32(r0)

    # Asimetrik iç loblar (yuvarlak balon görünümünü kırar)
    n_lobes = int(rng.integers(3, 6))
    for _ in range(n_lobes):
        ang = float(rng.uniform(0.0, 2.0 * math.pi))
        dist = r0 * float(rng.uniform(0.28, 0.58))
        lr = r0 * float(rng.uniform(0.34, 0.58))
        lx0, ly0 = clamp_point(cx + math.cos(ang) * dist, cy + math.sin(ang) * dist, 0.65)
        lobe_d = np.hypot((X + wx * np.float32(0.7)) - np.float32(lx0),
                          (Y + wy * np.float32(0.7)) - np.float32(ly0)) - np.float32(lr)
        d = smin(d, lobe_d, float(rng.uniform(0.055, 0.095)))

    # Düzensiz, kümelenmiş çarpma dikenleri / sıçrama kolları
    spine_angles = sample_clustered_angles(n_spines, rng, n_clusters=int(rng.integers(2, 5)))
    spine_tips = []
    for ang in spine_angles:
        c_dir, s_dir = math.cos(ang), math.sin(ang)
        start_r = r0 * float(rng.uniform(0.62, 0.85))
        # Çoğu kısa-orta tırtık, birkaçı uzun sıçrama kolu
        burst = float(rng.beta(1.3, 2.8))
        length = r0 * (0.20 + spine_scale * (0.25 + 1.35 * burst))
        end_r = min(0.79, start_r + length)
        ax = cx + c_dir * start_r
        ay = cy + s_dir * start_r
        bx, by = clamp_point(cx + c_dir * end_r, cy + s_dir * end_r, 0.80)
        ra = float(rng.uniform(0.015, 0.042))
        rb = float(rng.uniform(0.003, 0.011))
        bend = float(rng.uniform(-0.025, 0.025)) * (length / 0.25)
        bulb = float(rng.uniform(0.003, 0.009)) if rng.random() < 0.45 else 0.0
        stamp_capsule(d, X, Y, ax, ay, bx, by, ra, rb, bend=bend,
                      taper_exp=float(rng.uniform(1.1, 1.65)), tip_bulb=bulb,
                      smin_k=float(rng.uniform(0.016, 0.032)))
        spine_tips.append((ang, bx, by, end_r))

    # Ana gövde kenarlarına ince gürültü tırtığı ekle (uydu damlalardan önce)
    d = d + noise_hi * np.float32(edge_amp)

    # Uydu damlalar: çoğu diken uçlarının uzantısında, geri kalanı çevrede rastgele
    n_radial = int(n_sats * 0.62)
    for i in range(n_sats):
        if i < n_radial and spine_tips:
            ang, tx, ty, end_r = spine_tips[int(rng.integers(0, len(spine_tips)))]
            ang += float(rng.normal(0.0, 0.09))
            gap = float(rng.uniform(0.022, max(0.045, 0.78 - end_r)))
            px0 = tx + math.cos(ang) * gap
            py0 = ty + math.sin(ang) * gap
            if math.hypot(px0, py0) > 0.80:
                scale = 0.80 / math.hypot(px0, py0)
                px0, py0 = px0 * scale, py0 * scale
            r_drop = float(rng.uniform(0.0055, 0.023)) * (0.45 + 0.75 * rng.random())
            stretch = r_drop * float(rng.uniform(0.4, 2.2))
            # Dışa doğru uzanan hafif gözyaşı biçimi
            ax, ay = clamp_point(px0 + math.cos(ang) * stretch * 0.4, py0 + math.sin(ang) * stretch * 0.4, 0.82)
            bx, by = clamp_point(px0 - math.cos(ang) * stretch * 0.6, py0 - math.sin(ang) * stretch * 0.6, 0.82)
            rb = r_drop * float(rng.uniform(0.35, 0.75))
        else:
            ang = float(rng.uniform(0.0, 2.0 * math.pi))
            rad_dist = float(rng.uniform(r0 * 1.18, 0.80))
            px0 = cx + math.cos(ang) * rad_dist
            py0 = cy + math.sin(ang) * rad_dist
            px0, py0 = clamp_point(px0, py0, 0.81)
            r_drop = float(rng.uniform(0.0042, 0.016))
            stretch = r_drop * float(rng.uniform(0.15, 1.25))
            ax, ay = clamp_point(px0 + math.cos(ang) * stretch * 0.5, py0 + math.sin(ang) * stretch * 0.5, 0.82)
            bx, by = clamp_point(px0 - math.cos(ang) * stretch * 0.5, py0 - math.sin(ang) * stretch * 0.5, 0.82)
            rb = r_drop * float(rng.uniform(0.55, 0.95))

        stamp_capsule(d, X, Y, ax, ay, bx, by, r_drop, rb,
                      bend=float(rng.uniform(-0.006, 0.006)),
                      taper_exp=float(rng.uniform(1.0, 1.35)),
                      smin_k=0.005, noise_hi=noise_hi, noise_amp=r_drop * 0.24)

    return d, 0.065


def make_directional_spatter(variant, X, Y, lin, rng, noise_hi):
    """Hücre 6-11: +X yönünde uzanan, kuyruklu yönlü sıçrama."""
    d = np.full((CELL_SIZE, CELL_SIZE), np.float32(1.0), dtype=np.float32)

    # Hafif alan bükülmesi: büyük sıçrama gövdelerini organikleştirir
    wx = fbm_grid(lin, (2.8, 6.4), (1.0, 0.45), rng) * np.float32(0.042)
    wy = fbm_grid(lin, (3.0, 7.0), (1.0, 0.45), rng) * np.float32(0.042)
    Xw = X + wx
    Yw = Y + wy

    if variant == 0:
        # Büyük eğik çarpma + uzun +X kuyrukları + yelpaze uydu damlalar
        n_heads, head_r_range, fan_deg, n_streaks, n_sats = 1, (0.14, 0.19), 18.0, 5, 24
    elif variant == 1:
        # Kılıç savurma yayı: birkaç orta boy kuyruklu sıçrama + ince serpintiler
        n_heads, head_r_range, fan_deg, n_streaks, n_sats = 4, (0.055, 0.095), 14.0, 6, 26
    elif variant == 2:
        # Yüksek hızlı dar jet: uzun ince şeritler ve iğne gibi +X damlalar
        n_heads, head_r_range, fan_deg, n_streaks, n_sats = 2, (0.075, 0.115), 10.0, 6, 28
    elif variant == 3:
        # İki birleşen eğik çarpma + geniş ünlem işareti damla yelpazesi
        n_heads, head_r_range, fan_deg, n_streaks, n_sats = 2, (0.10, 0.145), 22.0, 5, 30
    elif variant == 4:
        # Islak kayma izi: sol tarafta geniş darbe + çoklu tırtıklı +X parmaklar
        n_heads, head_r_range, fan_deg, n_streaks, n_sats = 1, (0.16, 0.21), 20.0, 8, 22
    else:
        # İnce yönlü fışkırma: çok sayıda orta-küçük kuyruklu damla akışı
        n_heads, head_r_range, fan_deg, n_streaks, n_sats = 6, (0.032, 0.062), 16.0, 7, 34

    fan_rad = math.radians(fan_deg)
    head_centers = []

    # 1) Ana çarpma başları (-X tarafında kalın, +X yönünde uzayıp incelen)
    for k in range(n_heads):
        if n_heads == 1:
            hx = float(rng.uniform(-0.56, -0.34))
            hy = float(rng.uniform(-0.14, 0.14))
        else:
            hx = float(rng.uniform(-0.68, -0.08))
            hy = float(rng.uniform(-0.42, 0.42))
        hr = float(rng.uniform(*head_r_range))
        ang = float(rng.normal(0.0, fan_rad * 0.45))
        tail_len = hr * float(rng.uniform(2.6, 5.2))
        bx, by = clamp_point(hx + math.cos(ang) * tail_len, hy + math.sin(ang) * tail_len, 0.80)
        hx, hy = clamp_point(hx, hy, 0.72)
        rb = hr * float(rng.uniform(0.10, 0.24))
        bend = float(rng.uniform(-0.04, 0.04)) * min(1.0, tail_len / 0.45)

        stamp_capsule(d, Xw, Yw, hx, hy, bx, by, hr, rb, bend=bend,
                      taper_exp=float(rng.uniform(1.35, 2.0)),
                      smin_k=0.025 if n_heads <= 3 else 0.014)
        # Çarpma başının -X arkasında hafif tırtık / yan lob
        if hr > 0.08:
            for _ in range(int(rng.integers(2, 5))):
                la = ang + float(rng.uniform(-1.3, 1.3))
                lr = hr * float(rng.uniform(0.32, 0.62))
                lx, ly = clamp_point(hx + math.cos(la) * hr * 0.55, hy + math.sin(la) * hr * 0.55, 0.74)
                stamp_capsule(d, Xw, Yw, lx, ly, lx + math.cos(ang) * lr * 1.3, ly + math.sin(ang) * lr * 1.3,
                              lr * 0.65, lr * 0.22, smin_k=0.028)
        head_centers.append((hx, hy, hr, ang))

    # 2) Ana gövdelerden +X yönüne fırlayan uzun kamçı kuyruklar / ince sıçrama izleri
    for _ in range(n_streaks):
        hx, hy, hr, base_ang = head_centers[int(rng.integers(0, len(head_centers)))]
        ang = base_ang + float(rng.normal(0.0, fan_rad * 0.65))
        side_off = float(rng.uniform(-hr * 0.75, hr * 0.75))
        ax, ay = clamp_point(hx + hr * 0.3, hy + side_off, 0.75)
        slen = float(rng.uniform(0.22, 0.72))
        bx, by = clamp_point(ax + math.cos(ang) * slen, ay + math.sin(ang) * slen, 0.81)
        ra = min(hr * 0.42, float(rng.uniform(0.014, 0.036)))
        rb = float(rng.uniform(0.0028, 0.0085))
        bulb = float(rng.uniform(0.003, 0.007)) if rng.random() < 0.4 else 0.0
        stamp_capsule(d, X, Y, ax, ay, bx, by, ra, rb,
                      bend=float(rng.uniform(-0.03, 0.03)),
                      taper_exp=float(rng.uniform(1.25, 1.85)),
                      tip_bulb=bulb, smin_k=0.016,
                      noise_hi=noise_hi, noise_amp=0.008)

    # Ana sıçrama gövdelerine ince kenar tırtığı
    d = d + noise_hi * np.float32(0.011)

    # 3) +X yönünde uzanan kuyruklu uydu damlalar ("ünlem işareti" / gözyaşı izleri)
    for _ in range(n_sats):
        hx, hy, hr, base_ang = head_centers[int(rng.integers(0, len(head_centers)))]
        ang = base_ang + float(rng.normal(0.0, fan_rad * 0.85))
        dist = float(rng.uniform(hr * 1.1 + 0.06, 1.25))
        px0 = hx + math.cos(ang) * dist
        py0 = hy + math.sin(ang) * dist
        if px0 > 0.78 or px0 < -0.78 or abs(py0) > 0.76:
            px0 = float(rng.uniform(-0.45, 0.72))
            py0 = hy + (px0 - hx) * math.tan(max(-0.45, min(0.45, ang))) + float(rng.normal(0.0, 0.09))
            px0, py0 = clamp_point(px0, py0, 0.76)

        r_drop = float(rng.uniform(0.0055, 0.025)) * (0.4 + 0.8 * rng.random())
        # +X yönüne uzayan kuyruk
        elong = r_drop * float(rng.uniform(1.8, 6.2))
        ax, ay = clamp_point(px0, py0, 0.79)
        bx, by = clamp_point(ax + math.cos(ang) * elong, ay + math.sin(ang) * elong, 0.82)
        rb = r_drop * float(rng.uniform(0.16, 0.42))
        stamp_capsule(d, X, Y, ax, ay, bx, by, r_drop, rb,
                      bend=float(rng.uniform(-0.010, 0.010)),
                      taper_exp=float(rng.uniform(1.2, 1.7)),
                      smin_k=0.005, noise_hi=noise_hi, noise_amp=r_drop * 0.22)

    return d, 0.048


def make_droplet_cluster(variant, X, Y, lin, rng, noise_hi):
    """Hücre 12-15: Küçük damla kümesi (doğal kümelenme, farklı boyutlar, birleşik çiftler)."""
    d = np.full((CELL_SIZE, CELL_SIZE), np.float32(1.0), dtype=np.float32)

    configs = (
        # (n_subclusters, n_anchor, n_small, n_micro, spread, dir_bias)
        (3, 5, 14, 18, 0.34, 0.0),
        (2, 3, 16, 28, 0.42, 0.15),
        (4, 6, 15, 16, 0.28, 0.45),
        (3, 4, 10, 20, 0.46, 0.10),
    )
    n_sub, n_anchor, n_small, n_micro, spread, dir_bias = configs[variant]
    bias_ang = float(rng.uniform(0.0, 2.0 * math.pi))

    centers = []
    for _ in range(n_sub):
        cx = float(rng.uniform(-0.46, 0.46))
        cy = float(rng.uniform(-0.46, 0.46))
        centers.append((cx, cy))

    def place_point(local_spread):
        cx, cy = centers[int(rng.integers(0, len(centers)))]
        px = cx + float(rng.normal(0.0, local_spread))
        py = cy + float(rng.normal(0.0, local_spread))
        return clamp_point(px, py, 0.78)

    # Orta-küçük ana damlalar (bazıları hafif tırtıklı)
    for _ in range(n_anchor):
        px, py = place_point(spread * 0.65)
        r = float(rng.uniform(0.032, 0.068))
        ang = bias_ang + float(rng.normal(0.0, 0.4)) if rng.random() < dir_bias else float(rng.uniform(0.0, 2.0 * math.pi))
        elong = r * float(rng.uniform(0.2, 1.1))
        ax, ay = clamp_point(px - math.cos(ang) * elong * 0.4, py - math.sin(ang) * elong * 0.4, 0.79)
        bx, by = clamp_point(px + math.cos(ang) * elong * 0.6, py + math.sin(ang) * elong * 0.6, 0.79)
        rb = r * float(rng.uniform(0.55, 0.95))
        stamp_capsule(d, X, Y, ax, ay, bx, by, r, rb,
                      bend=float(rng.uniform(-0.01, 0.01)),
                      smin_k=0.015, noise_hi=noise_hi, noise_amp=r * 0.26)
        # Bazen 2-3 küçük kenar çıkıntısı
        if rng.random() < 0.65:
            for _ in range(int(rng.integers(2, 5))):
                sa = float(rng.uniform(0.0, 2.0 * math.pi))
                sl = r * float(rng.uniform(0.95, 1.65))
                tx, ty = clamp_point(px + math.cos(sa) * sl, py + math.sin(sa) * sl, 0.81)
                stamp_capsule(d, X, Y, px + math.cos(sa) * r * 0.5, py + math.sin(sa) * r * 0.5,
                              tx, ty, r * 0.28, r * 0.09, smin_k=0.010,
                              noise_hi=noise_hi, noise_amp=r * 0.14)

    # Küçük damlalar (bazıları yakın komşularla birleşir)
    for _ in range(n_small):
        px, py = place_point(spread * 0.85)
        r = float(rng.uniform(0.013, 0.033))
        ang = bias_ang + float(rng.normal(0.0, 0.45)) if rng.random() < dir_bias else float(rng.uniform(0.0, 2.0 * math.pi))
        elong = r * float(rng.uniform(0.15, 1.35))
        ax, ay = clamp_point(px - math.cos(ang) * elong * 0.45, py - math.sin(ang) * elong * 0.45, 0.80)
        bx, by = clamp_point(px + math.cos(ang) * elong * 0.55, py + math.sin(ang) * elong * 0.55, 0.80)
        rb = r * float(rng.uniform(0.45, 0.92))
        stamp_capsule(d, X, Y, ax, ay, bx, by, r, rb,
                      bend=float(rng.uniform(-0.006, 0.006)),
                      smin_k=0.009, noise_hi=noise_hi, noise_amp=r * 0.24)

    # Mikro serpintiler
    for _ in range(n_micro):
        px, py = place_point(spread * 1.1)
        r = float(rng.uniform(0.0045, 0.013))
        ang = float(rng.uniform(0.0, 2.0 * math.pi))
        elong = r * float(rng.uniform(0.0, 0.95))
        ax, ay = clamp_point(px - math.cos(ang) * elong * 0.5, py - math.sin(ang) * elong * 0.5, 0.82)
        bx, by = clamp_point(px + math.cos(ang) * elong * 0.5, py + math.sin(ang) * elong * 0.5, 0.82)
        stamp_capsule(d, X, Y, ax, ay, bx, by, r, r * float(rng.uniform(0.6, 1.0)),
                      smin_k=0.003, noise_hi=noise_hi, noise_amp=r * 0.20)

    return d, 0.034


def shade_cell(d, thick_scale, X, Y, lin, rng):
    """SDF'den RGBA kanallarını hesaplar: R=kalınlık, G=kenar halkası, B=0, A=maske."""
    # %6 kenar boşluğu güvencesi: dış kenara taşma sıfırlanır
    edge_coord = np.maximum(np.abs(X), np.abs(Y))
    margin_push = smoothstep(0.848, SAFE_LIMIT, edge_coord)
    d = d + margin_push * np.float32(0.18)

    # Yüzey gerilimli keskin kenar maskesi
    alpha = smoothstep(PX * np.float32(0.95), -PX * np.float32(0.95), d)
    alpha = np.where(edge_coord >= np.float32(SAFE_LIMIT), np.float32(0.0), alpha)
    alpha = np.where(alpha < np.float32(1e-3), np.float32(0.0), alpha)

    depth = np.maximum(-d, np.float32(0.0))

    # İç kalınlık ve kenar halkası için organik gürültüler
    pool_noise = fbm_grid(lin, (4.2, 9.5), (1.0, 0.5), rng) * np.float32(0.5) + np.float32(0.5)
    rim_noise = fbm_grid(lin, (8.5, 19.0), (1.0, 0.55), rng) * np.float32(0.5) + np.float32(0.5)

    # G: Kenar halkası (kuruyan menisküs / kahve halkası etkisi)
    ring_width = np.float32(0.020) + np.float32(0.016) * rim_noise
    t_ring = depth / ring_width
    u_ring = (t_ring - np.float32(0.32)) / np.float32(0.44)
    ring = np.exp(-(u_ring * u_ring)) * (np.float32(0.62) + np.float32(0.38) * rim_noise) * alpha
    ring = np.clip(ring, np.float32(0.0), np.float32(1.0))

    # R: Kalınlık (ortası kalın, kenarı ince, kenarda hafif menisküs kabarıklığı)
    dome = np.float32(1.0) - np.exp(-depth / np.float32(thick_scale))
    interior = (np.float32(0.10) + np.float32(0.90) * dome) * (np.float32(0.84) + np.float32(0.26) * pool_noise)
    thickness = (interior + np.float32(0.10) * ring) * alpha
    thickness = np.clip(thickness, np.float32(0.0), np.float32(1.0))

    rgba = np.zeros((CELL_SIZE, CELL_SIZE, 4), dtype=np.uint8)
    rgba[..., 0] = np.round(thickness * np.float32(255.0)).astype(np.uint8)
    rgba[..., 1] = np.round(ring * np.float32(255.0)).astype(np.uint8)
    # rgba[..., 2] = 0
    rgba[..., 3] = np.round(alpha * np.float32(255.0)).astype(np.uint8)
    return rgba


def build_atlas(seed=42071):
    lin = np.linspace(-1.0, 1.0, CELL_SIZE, dtype=np.float32)
    X, Y = np.meshgrid(lin, lin)
    atlas = np.zeros((ATLAS_SIZE, ATLAS_SIZE, 4), dtype=np.uint8)

    for cell in range(GRID * GRID):
        rng = np.random.default_rng(seed + cell * 997)
        noise_hi = fbm_grid(lin, (15.0, 32.0), (1.0, 0.5), rng)
        if cell < 6:
            d, thick_scale = make_impact_drop(cell, X, Y, lin, rng, noise_hi)
        elif cell < 12:
            d, thick_scale = make_directional_spatter(cell - 6, X, Y, lin, rng, noise_hi)
        else:
            d, thick_scale = make_droplet_cluster(cell - 12, X, Y, lin, rng, noise_hi)

        row, col = divmod(cell, GRID)
        y0, x0 = row * CELL_SIZE, col * CELL_SIZE
        atlas[y0:y0 + CELL_SIZE, x0:x0 + CELL_SIZE] = shade_cell(d, thick_scale, X, Y, lin, rng)

    return atlas


def main():
    if len(sys.argv) < 2:
        print("Kullanim: python kan.py cikti.png")
        sys.exit(1)
    out_path = sys.argv[1]
    atlas = build_atlas()
    write_png_rgba(out_path, atlas)


if __name__ == "__main__":
    main()
