"""Kılıç vuruşunda havada görünen gerçekçi kan sıçraması 4x4 atlas üreticisi — 2. sürüm (2048x2048 RGBA PNG).
Kullanım: python kan_sicrama2.py <cikti.png>
Satırlar 4 ayrı sıçrama, sütunlar t = 0.03, 0.08, 0.15, 0.24 s anlarıdır.
Kanallar: R kalınlık, G/B yüzey eğimi (0.5 düz), A örtücülük."""
import math
import struct
import sys
import zlib
import numpy as np

CELL = 512
GRID = 4
SIZE = CELL * GRID
TIMES = (0.03, 0.08, 0.15, 0.24)
DRAG_BASE = 3.2
DRAG_MIST = 4.6
GRAV = 2200.0
X0 = 0.16 * CELL
Y0 = 0.50 * CELL
MARGIN = 14.0
SAFE_PAD = MARGIN + 3.0  # 3x3 bulanıklaştırma + Sobel sonrası 14 px kenar boşluğunu güvenceye alır
THICK_MAX = 3.4

# Her satır için farklı, düzensiz 2 ya da 3 ana kol: (açı_derece, ağırlık, hız_çarpanı, yayılım_derece, tabaka_boyu_px)
ROW_BRANCHES = (
    ((-11.0, 0.58, 1.12, 6.0, 114.0), (13.0, 0.42, 0.86, 7.2, 86.0)),
    ((-18.0, 0.26, 0.90, 5.2, 84.0), (1.5, 0.48, 1.15, 6.4, 118.0), (19.5, 0.26, 0.78, 5.8, 78.0)),
    ((-15.5, 0.34, 0.94, 5.0, 90.0), (9.0, 0.66, 1.10, 7.0, 114.0)),
    ((-20.5, 0.22, 0.82, 5.0, 78.0), (-4.0, 0.40, 1.04, 6.2, 102.0), (15.5, 0.38, 1.14, 6.0, 115.0)),
)


def _chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def _write_png(path, rgba):
    """RGBA uint8 dizisini (H, W, 4) 8-bit PNG olarak elle yazar."""
    h, w, _ = rgba.shape
    raw = np.empty((h, w * 4 + 1), dtype=np.uint8)
    raw[:, 0] = 0
    raw[:, 1:] = rgba.reshape(h, w * 4)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    idat = zlib.compress(raw.tobytes(), level=6)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(_chunk(b"IHDR", ihdr))
        f.write(_chunk(b"IDAT", idat))
        f.write(_chunk(b"IEND", b""))


def _value_noise_2d(xs, ys, scale, rng):
    """Vektörel 2B değer gürültüsü (0..1); (1, W) ve (H, 1) koordinat ızgarasında çalışır."""
    inv_s = 1.0 / scale
    gx = xs * inv_s
    gy = ys * inv_s
    ix0 = np.floor(gx).astype(np.int32)
    iy0 = np.floor(gy).astype(np.int32)
    fx = gx - ix0
    fy = gy - iy0
    ux = fx * fx * (3.0 - 2.0 * fx)
    uy = fy * fy * (3.0 - 2.0 * fy)

    min_x = int(ix0.min())
    min_y = int(iy0.min())
    ix = ix0 - min_x
    iy = iy0 - min_y
    nx = int(ix.max()) + 2
    ny = int(iy.max()) + 2

    grid = rng.random((ny, nx)).astype(np.float32)
    v00 = grid[iy, ix]
    v10 = grid[iy, ix + 1]
    v01 = grid[iy + 1, ix]
    v11 = grid[iy + 1, ix + 1]
    vx0 = v00 + ux * (v10 - v00)
    vx1 = v01 + ux * (v11 - v01)
    return (vx0 + uy * (vx1 - vx0)).astype(np.float32)


def _fbm_2d(xs, ys, rng):
    """Üç katmanlı 2B gürültü (0..1)."""
    n1 = _value_noise_2d(xs, ys, 26.0, rng)
    n2 = _value_noise_2d(xs, ys, 12.0, rng)
    n3 = _value_noise_2d(xs, ys, 5.2, rng)
    return (0.55 * n1 + 0.30 * n2 + 0.15 * n3).astype(np.float32)


def _capsule_sdf(sd, thick, ax, ay, ra, bx, by, rb, smooth_k=0.0):
    """Ucu incelen sıvı ip parçasını SDF ve kalınlık alanına yazar; 14 px kenara yaklaşanı atlar."""
    pad = max(ra, rb) + smooth_k + 1.5
    if (
        min(ax, bx) - pad < SAFE_PAD
        or max(ax, bx) + pad > CELL - SAFE_PAD
        or min(ay, by) - pad < SAFE_PAD
        or max(ay, by) + pad > CELL - SAFE_PAD
    ):
        return False
    x0 = int(math.floor(min(ax, bx) - pad))
    x1 = int(math.ceil(max(ax, bx) + pad)) + 1
    y0 = int(math.floor(min(ay, by) - pad))
    y1 = int(math.ceil(max(ay, by) + pad)) + 1
    if x1 <= x0 or y1 <= y0:
        return False

    xs = np.arange(x0, x1, dtype=np.float32)[None, :] + 0.5
    ys = np.arange(y0, y1, dtype=np.float32)[:, None] + 0.5
    dx = bx - ax
    dy = by - ay
    l2 = dx * dx + dy * dy
    if l2 < 1e-6:
        px = xs - ax
        py = ys - ay
        ru = ra
    else:
        u = np.clip(((xs - ax) * dx + (ys - ay) * dy) * (1.0 / l2), 0.0, 1.0)
        px = xs - (ax + u * dx)
        py = ys - (ay + u * dy)
        ru = ra + u * (rb - ra)

    dist = np.sqrt(px * px + py * py)
    d_prim = dist - ru
    sub_sd = sd[y0:y1, x0:x1]
    if smooth_k > 0.0:
        h = np.maximum(smooth_k - np.abs(sub_sd - d_prim), 0.0) * (1.0 / smooth_k)
        sd[y0:y1, x0:x1] = np.minimum(sub_sd, d_prim) - h * h * (0.25 * smooth_k)
    else:
        sd[y0:y1, x0:x1] = np.minimum(sub_sd, d_prim)
    q = np.clip(dist / (ru + 0.5), 0.0, 1.0)
    thick[y0:y1, x0:x1] = np.maximum(thick[y0:y1, x0:x1], ru * (1.0 - q * q))
    return True


def _draw_drop(alpha_buf, thick, cx, cy, r, vx, vy, stretch_factor, op=1.0):
    """Hız yönünde uzayan serbest damlayı 1 px yarı saydam kenarla doğrudan örtücülük/kalınlık alanına yazar."""
    spd = math.hypot(vx, vy)
    ux, uy = (vx / spd, vy / spd) if spd > 1e-3 else (1.0, 0.0)
    rb = r
    if stretch_factor <= 1.05:
        ra = r
        ax = bx = cx
        ay = by = cy
        th_scale = 1.0
    else:
        ra = max(0.42, r * 0.56)
        seg_len = max(0.0, 2.0 * r * stretch_factor - (ra + rb))
        ax = cx - ux * (0.65 * seg_len)
        ay = cy - uy * (0.65 * seg_len)
        bx = cx + ux * (0.35 * seg_len)
        by = cy + uy * (0.35 * seg_len)
        th_scale = 1.0 / (stretch_factor ** 0.25)

    pad = max(ra, rb) + 1.5
    if (
        min(ax, bx) - pad < SAFE_PAD
        or max(ax, bx) + pad > CELL - SAFE_PAD
        or min(ay, by) - pad < SAFE_PAD
        or max(ay, by) + pad > CELL - SAFE_PAD
    ):
        return False

    x0 = int(math.floor(min(ax, bx) - pad))
    x1 = int(math.ceil(max(ax, bx) + pad)) + 1
    y0 = int(math.floor(min(ay, by) - pad))
    y1 = int(math.ceil(max(ay, by) + pad)) + 1
    if x1 <= x0 or y1 <= y0:
        return False

    xs = np.arange(x0, x1, dtype=np.float32)[None, :] + 0.5
    ys = np.arange(y0, y1, dtype=np.float32)[:, None] + 0.5
    dx = bx - ax
    dy = by - ay
    l2 = dx * dx + dy * dy
    if l2 < 1e-6:
        px = xs - cx
        py = ys - cy
        ru = rb
    else:
        u = np.clip(((xs - ax) * dx + (ys - ay) * dy) * (1.0 / l2), 0.0, 1.0)
        px = xs - (ax + u * dx)
        py = ys - (ay + u * dy)
        ru = ra + u * (rb - ra)

    dist = np.sqrt(px * px + py * py)
    d_prim = dist - ru
    e = np.clip(0.5 - d_prim, 0.0, 1.0)
    a_prim = (e * e * (3.0 - 2.0 * e)) * op
    sub_a = alpha_buf[y0:y1, x0:x1]
    alpha_buf[y0:y1, x0:x1] = sub_a + a_prim * (1.0 - sub_a)

    q = np.clip(dist / (ru + 0.5), 0.0, 1.0)
    th_prim = ru * (1.0 - q * q) * (op * th_scale)
    thick[y0:y1, x0:x1] = np.maximum(thick[y0:y1, x0:x1], th_prim)
    return True


def _draw_mist_points(alpha_buf, thick, mx, my, mop):
    """Yarıçapı 0.6 px, örtücülüğü 0.3-0.5 olan çok ince pus noktalarını yazar."""
    lo = SAFE_PAD + 2.0
    hi = CELL - SAFE_PAD - 2.0
    pad = 1.9
    inv_2s2 = 1.0 / (2.0 * 0.6 * 0.6)  # sigma = 0.6 px
    for i in range(len(mx)):
        cx = float(mx[i])
        cy = float(my[i])
        if cx < lo or cx > hi or cy < lo or cy > hi:
            continue
        op = float(mop[i])
        x0 = int(math.floor(cx - pad))
        x1 = int(math.ceil(cx + pad)) + 1
        y0 = int(math.floor(cy - pad))
        y1 = int(math.ceil(cy + pad)) + 1
        dx = (np.arange(x0, x1, dtype=np.float32) + 0.5) - cx
        dy = (np.arange(y0, y1, dtype=np.float32) + 0.5) - cy
        d2 = dy[:, None] * dy[:, None] + dx[None, :] * dx[None, :]
        g = np.clip((np.exp(-d2 * inv_2s2) - 0.012) * (1.0 / 0.988), 0.0, 1.0)
        a_m = g * op
        sub_a = alpha_buf[y0:y1, x0:x1]
        alpha_buf[y0:y1, x0:x1] = sub_a + a_m * (1.0 - sub_a)
        thick[y0:y1, x0:x1] = np.maximum(thick[y0:y1, x0:x1], a_m * 0.45)


def _sample_drop_radii(rng, n):
    """Damla yarıçapları: %70'i 0.8-1.5 px, %25'i 1.5-2.6 px, %5'i 2.6-4.2 px."""
    n_small = int(round(0.70 * n))
    n_med = int(round(0.25 * n))
    n_large = n - n_small - n_med
    r_small = 0.8 + 0.7 * (rng.random(n_small) ** 1.15)
    r_med = 1.5 + 1.1 * (rng.random(n_med) ** 1.25)
    r_large = 2.6 + 1.6 * (rng.random(n_large) ** 1.35)
    r = np.concatenate([r_small, r_med, r_large]).astype(np.float32)
    rng.shuffle(r)
    return r


def _sample_branch_angle(rng, b_ang, b_spr, max_abs_rad):
    """Ana kol çevresinde çoğu ±25 derece içinde kalacak açı üretir."""
    for _ in range(8):
        a = b_ang + float(rng.normal(0.0, b_spr))
        if abs(a) <= max_abs_rad:
            return a
    return float(np.clip(b_ang + float(rng.normal(0.0, b_spr * 0.5)), -max_abs_rad, max_abs_rad))


def _make_row(row_idx):
    """Bir satırın ana kollarını, tabaka deliklerini, iplerini, damlalarını ve pus noktalarını kurar."""
    rng = np.random.default_rng(7301 + row_idx * 389)

    raw_branches = ROW_BRANCHES[row_idx]
    branches = []
    for ang_deg, w, spd_m, spr_deg, sh_len in raw_branches:
        a_rad = math.radians(ang_deg + float(rng.uniform(-1.8, 1.8)))
        s_rad = math.radians(spr_deg * float(rng.uniform(0.92, 1.08)))
        branches.append((
            a_rad,
            w,
            spd_m * float(rng.uniform(0.96, 1.04)),
            s_rad,
            sh_len * float(rng.uniform(0.96, 1.04)),
        ))
    b_weights = np.array([b[1] for b in branches], dtype=np.float64)
    b_weights /= b_weights.sum()

    max_core_rad = math.radians(25.0)

    # 1) İpler (ligaments): 21-25 adet, çoğu ana kollarda, 2-3 kaçak ±52 dereceye kadar
    n_lig = int(rng.integers(21, 26))
    n_lig_stray = int(rng.integers(2, 4))
    n_lig_core = n_lig - n_lig_stray
    ligaments = []

    for k in range(n_lig):
        is_stray = k >= n_lig_core
        if not is_stray:
            bi = int(rng.choice(len(branches), p=b_weights))
            b_ang, _, b_spd, b_spr, b_sh_len = branches[bi]
            theta = _sample_branch_angle(rng, b_ang, b_spr * 1.05, max_core_rad)
            # Lognormal uç hızı (reddetme örneklemeli, yığılma yayını engeller)
            v_tip = float(rng.lognormal(math.log(1520.0 * b_spd), 0.32))
            while v_tip > 3150.0 or v_tip < 620.0:
                v_tip = float(rng.lognormal(math.log(1520.0 * b_spd), 0.32))
            f_amp = float(rng.uniform(14.0, 27.0)) * (0.75 + 0.25 * b_spd)
            f_w = float(rng.uniform(0.022, 0.040))
            sh_reach = b_sh_len
        else:
            sign = 1.0 if ((k + row_idx) % 2 == 0) else -1.0
            theta = sign * math.radians(float(rng.uniform(28.0, 52.0)))
            v_tip = float(rng.lognormal(math.log(920.0), 0.30))
            while v_tip > 1750.0 or v_tip < 420.0:
                v_tip = float(rng.lognormal(math.log(920.0), 0.30))
            f_amp = float(rng.uniform(8.0, 16.0))
            f_w = float(rng.uniform(0.020, 0.032))
            sh_reach = 56.0

        n_pts = int(rng.integers(38, 47))
        s = np.linspace(0.0, 1.0, n_pts, dtype=np.float32)
        v_base = float(rng.uniform(150.0, 420.0))
        gamma = float(rng.uniform(0.82, 1.18))
        v_along = (v_base + (v_tip - v_base) * (s ** gamma)) * rng.uniform(0.985, 1.015, n_pts)
        v_along = np.sort(v_along).astype(np.float32)

        amp1 = float(rng.uniform(0.045, 0.115)) * (1.0 if rng.random() < 0.5 else -1.0)
        freq1 = float(rng.uniform(2.6, 5.4))
        ph1 = float(rng.uniform(0.0, 2.0 * math.pi))
        amp2 = float(rng.uniform(0.018, 0.050)) * (1.0 if rng.random() < 0.5 else -1.0)
        freq2 = float(rng.uniform(6.2, 11.5))
        ph2 = float(rng.uniform(0.0, 2.0 * math.pi))
        v_perp = v_tip * (amp1 * np.sin(freq1 * s + ph1) + amp2 * np.sin(freq2 * s + ph2)) * (s ** 0.85)
        v_perp = (v_perp + rng.normal(0.0, 16.0, n_pts) * s).astype(np.float32)

        ct, st = math.cos(theta), math.sin(theta)
        vx = v_along * ct - v_perp * st
        vy = v_along * st + v_perp * ct
        x0 = (X0 + float(rng.uniform(-4.0, 5.0)) + s * (5.0 * ct)).astype(np.float32)
        y0 = (Y0 + float(rng.uniform(-8.0, 8.0)) + s * (5.0 * st)).astype(np.float32)

        # 1-2.5 px kalınlık -> 0.5-1.25 px yarıçap
        r_base = float(rng.uniform(0.92, 1.24))
        r_tip = float(rng.uniform(0.50, 0.80))
        r_nom = r_base + (r_tip - r_base) * (s ** 0.72)
        r_nom = np.clip(r_nom * (1.0 + 0.30 * np.exp(-((s - 1.0) / 0.06) ** 2)), 0.48, 1.35).astype(np.float32)

        n_beads = float(rng.uniform(6.5, 11.5))
        b_ph = float(rng.uniform(0.0, 2.0 * math.pi))
        s_warp = s + 0.055 * np.sin(4.1 * s + b_ph * 0.7)
        bead = (0.5 + 0.5 * np.cos(2.0 * math.pi * n_beads * s_warp + b_ph)).astype(np.float32)
        bead[-1] = max(float(bead[-1]), 0.90)
        jit = rng.uniform(-0.08, 0.08, n_pts).astype(np.float32)

        ligaments.append(dict(
            x0=x0, y0=y0, vx=vx, vy=vy, r=r_nom, s=s, bead=bead, jit=jit,
            theta=theta, is_stray=is_stray, f_amp=f_amp, f_w=f_w, sh_reach=sh_reach,
            drag=float(rng.uniform(3.0, 3.6)),
        ))

    # 2) 1. sütun sıvı tabakası için radyal yırtık delikler
    n_holes = int(rng.integers(18, 25))
    holes = []
    for _ in range(n_holes):
        bi = int(rng.choice(len(branches), p=b_weights))
        b_ang, _, _, b_spr, b_sh_len = branches[bi]
        h_ang = b_ang + float(rng.normal(0.0, b_spr * 1.15))
        h_r = b_sh_len * float(rng.uniform(0.24, 0.86))
        a_rad = float(rng.uniform(5.0, 15.0)) * (0.65 + 0.55 * (h_r / max(b_sh_len, 1.0)))
        b_tan = float(rng.uniform(2.2, 5.8)) * (0.75 + 0.40 * (h_r / max(b_sh_len, 1.0)))
        holes.append((h_r, h_ang, a_rad, b_tan))

    # 3) Serbest damlalar: 680 adet (3. ve 4. sütunda rahatça >450 görünür damla)
    n_drop = 680
    n_drop_stray = int(round(0.115 * n_drop))
    n_drop_core = n_drop - n_drop_stray

    r_drop = _sample_drop_radii(rng, n_drop)
    ang = np.empty(n_drop, dtype=np.float32)
    spd = np.empty(n_drop, dtype=np.float32)

    b_choices = rng.choice(len(branches), size=n_drop_core, p=b_weights)
    for j in range(n_drop_core):
        b_ang, _, b_spd, b_spr, _ = branches[int(b_choices[j])]
        ang[j] = _sample_branch_angle(rng, b_ang, b_spr, max_core_rad)
        # Saf lognormal hız: çıkışta yoğun, uzağa doğru seyrek, ön kenar yayı yok
        spd[j] = float(rng.lognormal(math.log(780.0 * b_spd), 0.58))

    for j in range(n_drop_core, n_drop):
        sign = 1.0 if rng.random() < 0.5 else -1.0
        # Kaçak damlalar ±25..±58 derece arasında, daha yavaş lognormal hızla
        ang[j] = sign * math.radians(float(rng.uniform(25.5, 58.0)))
        spd[j] = float(rng.lognormal(math.log(480.0), 0.46))

    # Küçük damlalar havada biraz daha fazla sürüklenir (doğal kütle ayrışması)
    drag_drop = (DRAG_BASE * ((1.8 / r_drop) ** 0.20) * rng.uniform(0.92, 1.08, n_drop)).astype(np.float32)
    vx_drop = (spd * np.cos(ang)).astype(np.float32)
    vy_drop = (spd * np.sin(ang)).astype(np.float32)
    x0_drop = (X0 + rng.uniform(-5.0, 9.0, n_drop)).astype(np.float32)
    y0_drop = (Y0 + rng.uniform(-9.0, 9.0, n_drop)).astype(np.float32)
    turb_x = rng.normal(0.0, 75.0, n_drop).astype(np.float32)
    turb_y = rng.normal(0.0, 95.0, n_drop).astype(np.float32)
    stretch_jit = rng.uniform(-0.35, 0.45, n_drop).astype(np.float32)

    # Sütun bazlı ayrılma sırası: 0. sütunda ~55 uç damla, 1. sütunda ~280, 2. sütunda ~605, 3. sütunda 680
    detach_u = rng.random(n_drop).astype(np.float32)
    # Hızlı damlalar daha erken kopar
    speed_rank = np.argsort(np.argsort(-spd)) / float(n_drop)
    col0_mask = (speed_rank < 0.085) & (np.abs(ang) < math.radians(32.0))
    col1_mask = (detach_u < 0.42) | col0_mask
    col2_mask = (detach_u < 0.89) | col1_mask

    drops = dict(
        x0=x0_drop, y0=y0_drop, vx=vx_drop, vy=vy_drop, r=r_drop,
        drag=drag_drop, turb_x=turb_x, turb_y=turb_y, stretch_jit=stretch_jit,
        col0_mask=col0_mask, col1_mask=col1_mask, col2_mask=col2_mask,
    )

    # 4) Çok ince pus (mist): ana kolların çevresinde 420 nokta (r=0.6 px, op=0.30-0.50)
    n_mist = 420
    m_b = rng.choice(len(branches), size=n_mist, p=b_weights)
    m_ang = np.empty(n_mist, dtype=np.float32)
    m_spd = np.empty(n_mist, dtype=np.float32)
    for i in range(n_mist):
        b_ang, _, b_spd, b_spr, _ = branches[int(m_b[i])]
        # Ana kolların çevresinde biraz daha geniş hale
        m_ang[i] = float(np.clip(b_ang + float(rng.normal(0.0, b_spr * 1.48)), -math.radians(38.0), math.radians(38.0)))
        m_spd[i] = float(rng.lognormal(math.log(690.0 * b_spd), 0.55))
    mist = dict(
        x0=(X0 + rng.uniform(-4.0, 12.0, n_mist)).astype(np.float32),
        y0=(Y0 + rng.uniform(-11.0, 11.0, n_mist)).astype(np.float32),
        vx=(m_spd * np.cos(m_ang)).astype(np.float32),
        vy=(m_spd * np.sin(m_ang)).astype(np.float32),
        op=rng.uniform(0.30, 0.50, n_mist).astype(np.float32),
        drag=(DRAG_MIST * rng.uniform(0.88, 1.15, n_mist)).astype(np.float32),
    )

    return dict(
        branches=branches,
        ligaments=ligaments,
        holes=holes,
        drops=drops,
        mist=mist,
        sheet_seed=int(rng.integers(1000, 999999)),
    )


def _render_sheet(sd, thick, row_data, remnant=False):
    """1. sütunda 90-150 px yırtık, delikli, parmaklı sıvı tabakası (2. sütunda parçalanan kök kalıntısı) üretir."""
    rng = np.random.default_rng(row_data["sheet_seed"] + (17 if remnant else 0))
    scale = 0.37 if remnant else 1.0
    shift_x = 10.0 if remnant else 0.0
    shift_y = 4.5 if remnant else 0.0

    x0 = 66
    x1 = 175 if remnant else 254
    y0 = 176 if remnant else 126
    y1 = 344 if remnant else 386

    xs = np.arange(x0, x1, dtype=np.float32)[None, :] + 0.5
    ys = np.arange(y0, y1, dtype=np.float32)[:, None] + 0.5

    ox = X0 - 3.0 + shift_x
    oy = Y0 + shift_y
    dx = xs - ox
    dy = ys - oy
    r_pol = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)

    # 2 ya da 3 ana koldan oluşan asimetrik zarf
    reach = np.zeros_like(ang)
    for b_ang, _, _, b_spr, b_len in row_data["branches"]:
        da = ang - b_ang
        lobe = (b_len * scale) * np.exp(-0.5 * (da / (b_spr * 1.42)) ** 2)
        reach = np.maximum(reach, lobe)

    # İp yönlerine hizalı çıkıntı parmaklar ("ucu parmak parmak")
    for lig in row_data["ligaments"]:
        if lig["is_stray"] and remnant:
            continue
        da = ang - lig["theta"]
        fw = lig["f_w"] * (1.15 if remnant else 1.0)
        fa = lig["f_amp"] * scale
        finger = fa * np.exp(-0.5 * (da / fw) ** 2)
        reach = reach + finger * (0.30 + 0.70 * np.clip(reach / (80.0 * scale), 0.0, 1.0))

    fbm = _fbm_2d(xs, ys, rng)
    warp = (fbm - 0.5) * (15.0 * scale) * np.clip(r_pol / (65.0 * scale), 0.15, 1.0)
    reach_warped = np.clip(reach + warp, 0.0, 149.0 * scale)
    sd_outer = r_pol - reach_warped

    # Çıkış noktası arkası sınırı
    sd_back = -(dx + 3.5) + 0.22 * np.abs(dy) - (fbm - 0.5) * 3.0
    k_sm = 3.5
    hm = np.maximum(k_sm - np.abs(sd_outer - sd_back), 0.0) * (1.0 / k_sm)
    sd_sheet = np.maximum(sd_outer, sd_back) + hm * hm * (0.25 * k_sm)

    # Radyal uzamış yırtık delikler ("yırtık, delikli")
    hole_grow = 1.38 if remnant else 1.0
    for h_r, h_ang, a_rad, b_tan in row_data["holes"]:
        hr_s = h_r * scale
        ar_s = max(2.2, a_rad * scale * hole_grow)
        bt_s = max(1.6, b_tan * scale * hole_grow)
        ux = math.cos(h_ang)
        uy = math.sin(h_ang)
        hx = ox + hr_s * ux
        hy = oy + hr_s * uy
        rx = (xs - hx) * ux + (ys - hy) * uy
        ry = -(xs - hx) * uy + (ys - hy) * ux
        e_norm = np.sqrt((rx * (1.0 / ar_s)) ** 2 + (ry * (1.0 / bt_s)) ** 2)
        d_hole = (e_norm - 1.0) * min(ar_s, bt_s) + (fbm - 0.5) * 2.2
        sd_sheet = np.maximum(sd_sheet, -d_hole)

    # Dış bölgede ince dantel yırtıkları
    rel_r = r_pol / np.maximum(reach_warped, 1.0)
    tear_thr = 0.53 if remnant else 0.63
    tear_zone = np.clip((rel_r - 0.44) * 2.6, 0.0, 1.0) * np.clip((0.96 - rel_r) * 5.0, 0.0, 1.0)
    tear_cut = (fbm - tear_thr) * 14.0 * tear_zone
    sd_sheet = np.maximum(sd_sheet, tear_cut)

    # Kalınlık: kökte ve kenar sırtlarında daha kalın, delik kenarlarında ince
    edge_depth = np.clip(0.5 - sd_sheet, 0.0, 14.0)
    core_w = np.exp(-r_pol / (82.0 * scale))
    rim_boost = 0.35 * np.exp(-((rel_r - 0.90) / 0.10) ** 2)
    h_sheet = np.minimum(edge_depth * 0.46, (0.75 + 1.75 * core_w + 0.50 * fbm + rim_boost) * (0.72 if remnant else 1.0))
    h_sheet = np.where(sd_sheet < 0.5, h_sheet, 0.0).astype(np.float32)

    sd[y0:y1, x0:x1] = np.minimum(sd[y0:y1, x0:x1], sd_sheet)
    thick[y0:y1, x0:x1] = np.maximum(thick[y0:y1, x0:x1], h_sheet)

    # 1. sütunda tabaka ucuna pürüzsüz bağlanan parmak uçları ve boncuklar
    if not remnant:
        for lig in row_data["ligaments"]:
            if lig["is_stray"]:
                continue
            th = lig["theta"]
            ct, st = math.cos(th), math.sin(th)
            base_l = min(136.0, lig["sh_reach"] * 0.72)
            tip_l = min(148.0, lig["sh_reach"] + lig["f_amp"] * 0.95)
            n_seg = 5
            pts_l = np.linspace(base_l, tip_l, n_seg + 1)
            wiggle = float(rng.uniform(-2.6, 2.6))
            for idx in range(n_seg):
                f0 = idx / float(n_seg)
                f1 = (idx + 1) / float(n_seg)
                l0, l1 = float(pts_l[idx]), float(pts_l[idx + 1])
                lat0 = wiggle * math.sin(f0 * math.pi)
                lat1 = wiggle * math.sin(f1 * math.pi)
                ax = ox + l0 * ct - lat0 * st
                ay = oy + l0 * st + lat0 * ct
                bx = ox + l1 * ct - lat1 * st
                by = oy + l1 * st + lat1 * ct
                ra = 1.25 - 0.55 * f0
                rb = 1.25 - 0.55 * f1 + (0.32 if idx == n_seg - 1 else 0.0)
                _capsule_sdf(sd, thick, ax, ay, ra, bx, by, rb, smooth_k=1.1)


def _render_cell(row_data, col):
    """Tek bir 512x512 hücreyi belirtilen zaman sütunu için R, G, B, A olarak üretir."""
    t = TIMES[col]
    sd = np.full((CELL, CELL), 50.0, dtype=np.float32)
    thick = np.zeros((CELL, CELL), dtype=np.float32)
    alpha_extra = np.zeros((CELL, CELL), dtype=np.float32)

    # 1. sütun: yırtık, delikli, parmaklı sıvı tabakası; 2. sütun: parçalanan kök kalıntısı
    if col == 0:
        _render_sheet(sd, thick, row_data, remnant=False)
    elif col == 1:
        _render_sheet(sd, thick, row_data, remnant=True)

    # İpler (2. sütun: dalgalanan boncuklu kopan ipler; 3. sütun: kopmuş kısa ipler; 4. sütun: boncuk damlalar)
    if col >= 1:
        for lig in row_data["ligaments"]:
            k_d = lig["drag"]
            e = math.exp(-k_d * t)
            disp = (1.0 - e) / k_d
            grav_y = (GRAV / k_d) * (t - disp)
            grav_vy = (GRAV / k_d) * (1.0 - e)

            x = lig["x0"] + lig["vx"] * disp
            y = lig["y0"] + lig["vy"] * disp + grav_y
            vx_t = lig["vx"] * e
            vy_t = lig["vy"] * e + grav_vy
            n = len(x)
            s = lig["s"]
            bead = lig["bead"]
            jit = lig["jit"]

            if col == 1:
                # 1-2.5 px kalınlık, dalgalanan çap ve dış kısımda boncuk boncuk kopma
                cut = np.clip((s - 0.30) * 0.68 + jit, 0.0, 0.54)
                r = np.zeros(n, dtype=np.float32)
                for i in range(n):
                    if s[i] < 0.30 or bead[i] > cut[i]:
                        ri = float(lig["r"][i]) * (0.55 + 0.80 * float(bead[i]))
                        r[i] = min(max(ri, 0.44), 1.50)

                drawn = [False] * n
                for i in range(n - 1):
                    if r[i] > 0.0 and r[i + 1] > 0.0:
                        _capsule_sdf(
                            sd, thick,
                            float(x[i]), float(y[i]), float(r[i]),
                            float(x[i + 1]), float(y[i + 1]), float(r[i + 1]),
                            smooth_k=0.55,
                        )
                        drawn[i] = drawn[i + 1] = True
                for i in range(n):
                    if r[i] > 0.0 and not drawn[i]:
                        ri = max(0.8, min(float(r[i]) * 1.15, 2.0))
                        _draw_drop(
                            alpha_extra, thick,
                            float(x[i]), float(y[i]), ri,
                            float(vx_t[i]), float(vy_t[i]),
                            stretch_factor=1.8, op=0.92,
                        )

            elif col == 2:
                # Kopmuş kısa ipler (2-5 noktalık kısa parçalar) + kopmuş uzayan boncuklar
                cut = np.clip(0.45 + 0.35 * s + jit, 0.38, 0.84)
                r = np.zeros(n, dtype=np.float32)
                for i in range(n):
                    if bead[i] > cut[i]:
                        w = (float(bead[i]) - float(cut[i])) / max(1.0 - float(cut[i]), 0.12)
                        ri = float(lig["r"][i]) * (0.52 + 0.62 * (w ** 0.55))
                        if ri >= 0.46:
                            r[i] = min(ri, 1.35)

                drawn = [False] * n
                run_len = 0
                for i in range(n - 1):
                    if r[i] > 0.0 and r[i + 1] > 0.0 and run_len < 4:
                        _capsule_sdf(
                            sd, thick,
                            float(x[i]), float(y[i]), float(r[i]),
                            float(x[i + 1]), float(y[i + 1]), float(r[i + 1]),
                            smooth_k=0.45,
                        )
                        drawn[i] = drawn[i + 1] = True
                        run_len += 1
                    else:
                        run_len = 0
                for i in range(n):
                    if r[i] > 0.0 and not drawn[i]:
                        spd_i = math.hypot(float(vx_t[i]), float(vy_t[i]))
                        st_f = min(4.6, max(2.1, 2.0 + spd_i * 0.0022))
                        ri = max(0.82, min(float(r[i]) * 1.18, 2.1))
                        _draw_drop(
                            alpha_extra, thick,
                            float(x[i]), float(y[i]), ri,
                            float(vx_t[i]), float(vy_t[i]),
                            stretch_factor=st_f, op=0.90,
                        )
            else:
                # 4. sütun: ipler tamamen ince dağınık damlalara bölünmüş
                cut = np.clip(0.76 + 0.12 * s + jit, 0.68, 0.90)
                for i in range(n):
                    if bead[i] > cut[i]:
                        ri = max(0.80, min(float(lig["r"][i]) * 1.12, 1.9))
                        op = 0.72 + 0.28 * min(1.0, (ri - 0.8) / 0.4)
                        _draw_drop(
                            alpha_extra, thick,
                            float(x[i]), float(y[i]), ri,
                            float(vx_t[i]), float(vy_t[i]),
                            stretch_factor=1.55, op=op,
                        )

    # Serbest damlalar
    drops = row_data["drops"]
    dx0, dy0 = drops["x0"], drops["y0"]
    dvx, dvy = drops["vx"], drops["vy"]
    dr, ddrag = drops["r"], drops["drag"]
    tx, ty, sjit = drops["turb_x"], drops["turb_y"], drops["stretch_jit"]

    if col == 0:
        mask = drops["col0_mask"]
    elif col == 1:
        mask = drops["col1_mask"]
    elif col == 2:
        mask = drops["col2_mask"]
    else:
        mask = None

    turb_scale = (t ** 1.6) if col >= 2 else (t ** 1.8) * 0.35
    n_drop = len(dr)
    for j in range(n_drop):
        if mask is not None and not mask[j]:
            continue
        k_d = float(ddrag[j])
        e = math.exp(-k_d * t)
        disp = (1.0 - e) / k_d
        grav_y = (GRAV / k_d) * (t - disp)
        grav_vy = (GRAV / k_d) * (1.0 - e)

        vx0 = float(dvx[j])
        vy0 = float(dvy[j])
        cx = float(dx0[j]) + vx0 * disp + float(tx[j]) * turb_scale
        cy = float(dy0[j]) + vy0 * disp + grav_y + float(ty[j]) * turb_scale

        # 1. sütunda sadece tabaka ucunun hemen önüne çıkan öncü damlaları çiz
        if col == 0:
            dist_o = math.hypot(cx - X0, cy - Y0)
            if dist_o < 68.0 or dist_o > 165.0:
                continue

        vx_t = vx0 * e
        vy_t = vy0 * e + grav_vy
        spd_t = math.hypot(vx_t, vy_t)
        r_j = float(dr[j])

        # Küçük damlalar (<1.15 px) biraz daha solgun kalabilir
        op = 1.0 if r_j >= 1.15 else (0.65 + 0.35 * ((r_j - 0.8) / 0.35))

        if col == 0:
            stretch = min(2.0, max(1.15, 1.15 + spd_t * 0.00035))
        elif col == 1:
            stretch = min(2.6, max(1.20, 1.25 + spd_t * 0.00085 + float(sjit[j]) * 0.4))
        elif col == 2:
            # 3. sütun: hız yönünde 2-5 kat uzamış damlalar
            s_norm = min(1.0, max(0.0, (spd_t - 180.0) / 1100.0))
            stretch = min(5.0, max(2.0, 2.05 + 2.55 * (s_norm ** 0.75) + float(sjit[j])))
        else:
            # 4. sütun: yavaşlamış, aşağı kavislenen ince dağınık damlalar
            s_norm = min(1.0, max(0.0, (spd_t - 120.0) / 900.0))
            stretch = min(2.3, max(1.12, 1.15 + 0.95 * s_norm + float(sjit[j]) * 0.35))

        _draw_drop(alpha_extra, thick, cx, cy, r_j, vx_t, vy_t, stretch, op=op)

    # Çok ince pus: 2. ve 3. sütunda en az 300 nokta (r=0.6 px, op=0.3-0.5), 4. sütunda solan kalıntı
    if col in (1, 2, 3):
        mist = row_data["mist"]
        m_drag = mist["drag"]
        m_e = np.exp(-m_drag * t)
        m_disp = (1.0 - m_e) / m_drag
        m_grav = (GRAV / m_drag) * (t - m_disp)
        mx = mist["x0"] + mist["vx"] * m_disp
        my = mist["y0"] + mist["vy"] * m_disp + m_grav
        mop = mist["op"]
        if col == 3:
            mx = mx[::2]
            my = my[::2]
            mop = mop[::2] * 0.42
        _draw_mist_points(alpha_extra, thick, mx, my, mop)

    # SDF (tabaka ve ipler) -> 1 px yarı saydam kenar, serbest damla ve pusla birleştirme
    neck = np.clip(0.5 - sd, 0.0, 2.0) * 0.45
    thick = np.maximum(thick, neck)
    u_sdf = np.clip(0.5 - sd, 0.0, 1.0)
    alpha_sdf = u_sdf * u_sdf * (3.0 - 2.0 * u_sdf)
    alpha = np.clip(alpha_sdf + alpha_extra * (1.0 - alpha_sdf), 0.0, 1.0)

    # Kalınlık kanalına hafif 3x3 geçiş ve Sobel yüzey eğimi (0.5 düz)
    tp = np.pad(thick, 1, mode="edge")
    t_blur = (
        tp[:-2, :-2] + 2.0 * tp[:-2, 1:-1] + tp[:-2, 2:]
        + 2.0 * tp[1:-1, :-2] + 4.0 * tp[1:-1, 1:-1] + 2.0 * tp[1:-1, 2:]
        + tp[2:, :-2] + 2.0 * tp[2:, 1:-1] + tp[2:, 2:]
    ) * (1.0 / 16.0)
    r_ch = np.clip((0.55 * thick + 0.45 * t_blur) * (1.0 / THICK_MAX), 0.0, 1.0)

    rp = np.pad(r_ch, 1, mode="edge")
    gx = ((rp[:-2, 2:] + 2.0 * rp[1:-1, 2:] + rp[2:, 2:]) - (rp[:-2, :-2] + 2.0 * rp[1:-1, :-2] + rp[2:, :-2])) * 0.125
    gy = ((rp[2:, :-2] + 2.0 * rp[2:, 1:-1] + rp[2:, 2:]) - (rp[:-2, :-2] + 2.0 * rp[:-2, 1:-1] + rp[:-2, 2:])) * 0.125
    g_ch = np.clip(0.5 + gx * 1.5, 0.0, 1.0)
    b_ch = np.clip(0.5 + gy * 1.5, 0.0, 1.0)

    out = np.empty((CELL, CELL, 4), dtype=np.uint8)
    out[..., 0] = np.rint(r_ch * 255.0).astype(np.uint8)
    out[..., 1] = np.rint(g_ch * 255.0).astype(np.uint8)
    out[..., 2] = np.rint(b_ch * 255.0).astype(np.uint8)
    out[..., 3] = np.rint(alpha * 255.0).astype(np.uint8)
    return out


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "T_KanSicrama.png"
    atlas = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    for row in range(GRID):
        row_data = _make_row(row)
        for col in range(GRID):
            y0, x0 = row * CELL, col * CELL
            atlas[y0 : y0 + CELL, x0 : x0 + CELL] = _render_cell(row_data, col)
    _write_png(out_path, atlas)


if __name__ == "__main__":
    main()
