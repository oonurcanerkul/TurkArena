"""Turk Arena Mobil - Blender Python ile sprite paketleyici (PIL/pip gerekmez; yalnizca bpy + numpy).
Calistirma:
  blender -b --python paketle.py
  blender -b --python paketle.py -- --girdi C:/dev/TurkArena/Saved/Deneme --cikti C:/dev/TurkArena/Mobil

Gorevler:
  1) cekim.json ve oyun_N.png karelerini okur.
  2) Anahtar rengi (macenta/yesil) ayiklar ve kenar renk tasmasini (despill) temizler.
  3) Durustaki (idle) dovuscu boyu ~300 px olacak sekilde orantili olcekler ve kirpar.
  4) Kahraman basina tek saydam WEBP atlas (kalite ~80) + bg.webp (1600 px) + sprites.js uretir.
  5) Tum img/*.webp gorsellerinin toplam boyutunun 7 MB altinda kalmasini garanti eder."""
import json
import math
import os
import re
import sys

import bpy
import numpy as np

HERO_ORDER = ("keloglan", "hoca", "battal", "attila")
ANIM_ORDER = (
    "idle",
    "walk",
    "light1",
    "light2",
    "light3",
    "heavy",
    "block",
    "dodge",
    "hit",
    "s1",
    "s2",
    "special",
    "fall",
    "win",
)

DEFAULT_OUT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX_TOTAL_BYTES = 7 * 1024 * 1024  # 7 MB tavan
SAFE_TARGET_BYTES = int(6.85 * 1024 * 1024)
DEFAULT_STANDING_H = 300.0
BG_TARGET_WIDTH = 1600
FRAME_PAD = 2
ATLAS_MAX_DIM = 4096


def parse_args():
    argv = sys.argv
    if "--" in argv:
        args = argv[argv.index("--") + 1 :]
    else:
        args = []
    in_dir = os.environ.get("DENEME_DIR", "")
    out_dir = os.environ.get("MOBIL_DIR", DEFAULT_OUT_DIR)
    i = 0
    while i < len(args):
        if args[i] in ("--girdi", "--in", "-i") and i + 1 < len(args):
            in_dir = args[i + 1]
            i += 2
        elif args[i] in ("--cikti", "--out", "-o") and i + 1 < len(args):
            out_dir = args[i + 1]
            i += 2
        else:
            i += 1
    if not in_dir:
        here = os.path.dirname(os.path.abspath(__file__))
        candidates = [
            os.path.join(here, "Saved", "Deneme"),
            os.path.join(here, "..", "Saved", "Deneme"),
            os.path.join(here, "..", "..", "Saved", "Deneme"),
            os.path.join(os.getcwd(), "Saved", "Deneme"),
            here,
        ]
        for c in candidates:
            if os.path.isfile(os.path.join(c, "cekim.json")):
                in_dir = os.path.abspath(c)
                break
        if not in_dir:
            in_dir = os.path.join(DEFAULT_OUT_DIR, "..", "Saved", "Deneme")
    return in_dir, out_dir


def configure_blender_color():
    """Blender renk yonetimini Standard/sRGB yapar (Filmic/AgX cift tonemap olmasin)."""
    scene = bpy.context.scene
    scene.display_settings.display_device = "sRGB"
    scene.view_settings.view_transform = "Standard"
    try:
        scene.view_settings.look = "None"
    except Exception:
        pass
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0


def load_image_rgba(path):
    """PNG dosyasini ustten-alta (H, W, 4) float32 [0..1] dizisi olarak yukler."""
    img = bpy.data.images.load(path, check_existing=False)
    try:
        img.colorspace_settings.name = "sRGB"
    except Exception:
        pass
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    arr = buf.reshape((h, w, 4))[::-1].copy()
    return arr


def save_webp_bpy(rgba_top_down, out_path, quality=80, has_alpha=True):
    """(H, W, 4) float32 [0..1] goruntuyu bpy ile WEBP olarak kaydeder."""
    h, w = rgba_top_down.shape[:2]
    if rgba_top_down.shape[2] == 3:
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, :3] = rgba_top_down
    else:
        rgba = rgba_top_down
    bot_up = np.ascontiguousarray(np.clip(rgba[::-1], 0.0, 1.0), dtype=np.float32)
    img = bpy.data.images.new(
        name="_ta_pack_tmp", width=w, height=h, alpha=has_alpha, float_buffer=False
    )
    try:
        img.colorspace_settings.name = "sRGB"
    except Exception:
        pass
    img.pixels.foreach_set(bot_up.ravel())
    scene = bpy.context.scene
    rs = scene.render.image_settings
    rs.file_format = "WEBP"
    rs.color_mode = "RGBA" if has_alpha else "RGB"
    rs.quality = int(max(10, min(100, quality)))
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    img.save_render(out_path, scene=scene)
    bpy.data.images.remove(img)
    return os.path.getsize(out_path)


def resize_rgba(arr, new_w, new_h):
    """Yuksek kaliteli saf numpy olcekleme (kucultmede alan ortalamasi, buyutmede bilineer)."""
    h, w, c = arr.shape
    new_w = max(1, int(new_w))
    new_h = max(1, int(new_h))
    if w == new_w and h == new_h:
        return arr.copy()

    # Premultiply alpha ki kenar renkleri saydam piksellere bulasmasin
    work = arr.astype(np.float32, copy=True)
    if c == 4:
        work[:, :, :3] *= work[:, :, 3:4]

    # Kucultme orani >= 2 ise once kutu ortalamasiyla yumusak on-kucultme yap
    while work.shape[1] >= new_w * 2 and work.shape[0] >= new_h * 2:
        hh = (work.shape[0] // 2) * 2
        ww = (work.shape[1] // 2) * 2
        work = (
            work[:hh:2, :ww:2]
            + work[1:hh:2, :ww:2]
            + work[:hh:2, 1:ww:2]
            + work[1:hh:2, 1:ww:2]
        ) * 0.25

    sh, sw, _ = work.shape
    # Yatay bilineer
    xs = (np.arange(new_w, dtype=np.float32) + 0.5) * (sw / float(new_w)) - 0.5
    xs = np.clip(xs, 0.0, sw - 1.0)
    x0 = np.floor(xs).astype(np.int32)
    x1 = np.minimum(x0 + 1, sw - 1)
    wx = (xs - x0)[None, :, None]
    tmp = work[:, x0, :] * (1.0 - wx) + work[:, x1, :] * wx

    # Dikey bilineer
    ys = (np.arange(new_h, dtype=np.float32) + 0.5) * (sh / float(new_h)) - 0.5
    ys = np.clip(ys, 0.0, sh - 1.0)
    y0 = np.floor(ys).astype(np.int32)
    y1 = np.minimum(y0 + 1, sh - 1)
    wy = (ys - y0)[:, None, None]
    out = tmp[y0, :, :] * (1.0 - wy) + tmp[y1, :, :] * wy

    if c == 4:
        a = np.clip(out[:, :, 3:4], 0.0, 1.0)
        safe_a = np.where(a > 1e-4, a, 1.0)
        out[:, :, :3] = np.where(a > 1e-4, np.clip(out[:, :, :3] / safe_a, 0.0, 1.0), 0.0)
        out[:, :, 3:4] = a
    return np.clip(out, 0.0, 1.0)


def dilate_mask(mask, radius=2):
    out = mask.copy()
    for _ in range(radius):
        p = np.pad(out, 1, mode="constant", constant_values=False)
        out = (
            p[:-2, :-2] | p[:-2, 1:-1] | p[:-2, 2:]
            | p[1:-1, :-2] | p[1:-1, 1:-1] | p[1:-1, 2:]
            | p[2:, :-2] | p[2:, 1:-1] | p[2:, 2:]
        )
    return out


def erode_mask(mask, radius=1):
    out = mask.copy()
    for _ in range(radius):
        p = np.pad(out, 1, mode="constant", constant_values=False)
        out = (
            p[:-2, :-2] & p[:-2, 1:-1] & p[:-2, 2:]
            & p[1:-1, :-2] & p[1:-1, 1:-1] & p[1:-1, 2:]
            & p[2:, :-2] & p[2:, 1:-1] & p[2:, 2:]
        )
    return out


def keep_main_component(alpha, anchor_xy=None):
    """Kose gurultulerini temizler; yalnizca dovuscuye ait ana bilesenleri korur."""
    h, w = alpha.shape
    step = 4
    small = alpha[::step, ::step] > 0.15
    sh, sw = small.shape
    if not np.any(small):
        return alpha

    visited = np.zeros((sh, sw), dtype=np.bool_)
    comps = []
    ys, xs = np.nonzero(small)
    for y0, x0 in zip(ys.tolist(), xs.tolist()):
        if visited[y0, x0]:
            continue
        stack = [(y0, x0)]
        visited[y0, x0] = True
        pts = []
        while stack:
            cy, cx = stack.pop()
            pts.append((cy, cx))
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < sh and 0 <= nx < sw and not visited[ny, nx] and small[ny, nx]:
                    visited[ny, nx] = True
                    stack.append((ny, nx))
        comps.append(pts)

    if len(comps) <= 1:
        return alpha

    # En buyuk bileseni bul (veya ayak noktasina en yakin buyuk bileseni)
    max_sz = max(len(c) for c in comps)
    ax_s = (anchor_xy[0] / step) if anchor_xy else (sw * 0.5)
    ay_s = (anchor_xy[1] / step) if anchor_xy else (sh * 0.6)

    best = None
    best_score = -1e9
    for c in comps:
        if len(c) < max(8, max_sz * 0.12):
            continue
        arr_c = np.array(c, dtype=np.float32)
        cy, cx = arr_c[:, 0].mean(), arr_c[:, 1].mean()
        dist = math.hypot(cx - ax_s, cy - ay_s)
        score = len(c) * 2.0 - dist * 4.0
        if score > best_score:
            best_score = score
            best = c

    if best is None:
        best = max(comps, key=len)

    # Ana bilesenin genisletilmis kutusu icindeki parcalari (silah ucu, sac) koru
    best_arr = np.array(best, dtype=np.int32)
    by0, bx0 = best_arr[:, 0].min(), best_arr[:, 1].min()
    by1, bx1 = best_arr[:, 0].max(), best_arr[:, 1].max()
    margin = max(14, int(max(by1 - by0, bx1 - bx0) * 0.35))

    keep_small = np.zeros((sh, sw), dtype=np.bool_)
    for c in comps:
        if len(c) < 3:
            continue
        arr_c = np.array(c, dtype=np.int32)
        cy0, cx0 = arr_c[:, 0].min(), arr_c[:, 1].min()
        cy1, cx1 = arr_c[:, 0].max(), arr_c[:, 1].max()
        if (
            cx1 >= bx0 - margin
            and cx0 <= bx1 + margin
            and cy1 >= by0 - margin
            and cy0 <= by1 + margin
        ):
            keep_small[arr_c[:, 0], arr_c[:, 1]] = True

    keep_small = dilate_mask(keep_small, radius=2)
    keep_full = np.repeat(np.repeat(keep_small, step, axis=0), step, axis=1)[:h, :w]
    return np.where(keep_full, alpha, 0.0)


def chroma_key_and_despill(rgba, hint="magenta", anchor_xy=None):
    """Anahtar rengi koselerden ornekler, yumusak alpha uretir ve kenar renk tasmasini temizler."""
    h, w = rgba.shape[:2]
    rgb = rgba[:, :, :3].copy()

    # 4 koseden anahtar rengi ornekle
    b = max(8, min(28, min(h, w) // 20))
    corners = np.concatenate(
        [
            rgb[:b, :b].reshape(-1, 3),
            rgb[:b, -b:].reshape(-1, 3),
            rgb[-b:, :b].reshape(-1, 3),
            rgb[-b:, -b:].reshape(-1, 3),
        ],
        axis=0,
    )
    key = np.median(corners, axis=0)
    kr, kg, kb = float(key[0]), float(key[1]), float(key[2])

    # Anahtar tipini belirle (macenta mi yesil mi)
    is_green = (kg > max(kr, kb) + 0.12) or (hint == "green" and kg >= kr)
    is_magenta = (not is_green) and (min(kr, kb) > kg + 0.10 or hint == "magenta")

    # YCbCr renk uzayinda anahtar mesafesi (golge/parlaklik degisimine dayanikli)
    r, g, bch = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    Y = 0.299 * r + 0.587 * g + 0.114 * bch
    Cb = -0.168736 * r - 0.331264 * g + 0.5 * bch
    Cr = 0.5 * r - 0.418688 * g - 0.081312 * bch

    kY = 0.299 * kr + 0.587 * kg + 0.114 * kb
    kCb = -0.168736 * kr - 0.331264 * kg + 0.5 * kb
    kCr = 0.5 * kr - 0.418688 * kg - 0.081312 * kb

    dc = np.sqrt((Cb - kCb) ** 2 + (Cr - kCr) ** 2)
    dy = np.abs(Y - kY)
    k_sat = max(0.22, math.hypot(kCb, kCr))

    # Koyu veya cok parlak notr bolgeleri koruyarak mesafe hesapla
    dist = np.sqrt(dc ** 2 + (0.26 * dy) ** 2)
    t_low = max(0.085, k_sat * 0.24)
    t_high = max(0.20, k_sat * 0.52)
    alpha = np.clip((dist - t_low) / max(1e-4, t_high - t_low), 0.0, 1.0)

    # Kenar disi gurultuleri temizle
    alpha = keep_main_component(alpha, anchor_xy=anchor_xy)
    alpha[alpha < 0.03] = 0.0
    alpha[alpha > 0.985] = 1.0

    # Kenar renk tasmasini (spill) temizle:
    # 1) Yari saydam piksellerde anahtar renk katkisi geri cikarilir (unmix)
    semi = (alpha > 0.03) & (alpha < 0.98)
    if np.any(semi):
        a3 = alpha[semi, None]
        inv_a = 1.0 / np.maximum(a3, 0.14)
        unmixed = (rgb[semi] - (1.0 - a3) * key[None, :]) * inv_a
        # Yumusak karisimla asiri gurultuyu engelle
        blend = np.clip((alpha[semi, None] - 0.03) / 0.35, 0.25, 0.95)
        rgb[semi] = rgb[semi] * (1.0 - blend) + np.clip(unmixed, 0.0, 1.0) * blend

    # 2) Kenar bandinda (3 piksel iceri) macenta/yesil tasma bastirma
    fg_mask = alpha > 0.03
    inner = erode_mask(alpha > 0.96, radius=3)
    edge_band = fg_mask & (~inner)

    if is_magenta:
        # Macenta tasma: hem R hem B, G'den belirgin yuksekse kenarda bastir
        rb_min = np.minimum(rgb[:, :, 0], rgb[:, :, 2])
        spill = np.maximum(0.0, rb_min - rgb[:, :, 1])
        # Kenarda tam, govde icinde yalnizca cok guclu saf macenta kalintisi varsa hafif bastir
        strength = np.where(edge_band, 0.95, 0.0)
        rem = spill * strength
        rgb[:, :, 0] = np.clip(rgb[:, :, 0] - rem, 0.0, 1.0)
        rgb[:, :, 2] = np.clip(rgb[:, :, 2] - rem, 0.0, 1.0)
        # Parlaklik dengesi icin G'yi hafif toparla
        rgb[:, :, 1] = np.clip(rgb[:, :, 1] + rem * 0.18, 0.0, 1.0)
    elif is_green:
        rb_max = np.maximum(rgb[:, :, 0], rgb[:, :, 2])
        spill = np.maximum(0.0, rgb[:, :, 1] - rb_max)
        strength = np.where(edge_band, 0.95, 0.0)
        rem = spill * strength
        rgb[:, :, 1] = np.clip(rgb[:, :, 1] - rem, 0.0, 1.0)
        rgb[:, :, 0] = np.clip(rgb[:, :, 0] + rem * 0.12, 0.0, 1.0)
        rgb[:, :, 2] = np.clip(rgb[:, :, 2] + rem * 0.12, 0.0, 1.0)

    # Tam saydam piksellerin RGB'sini sifirla (WEBP sikistirmasini cok iyilestirir)
    rgb[alpha <= 0.0] = 0.0

    out = np.empty((h, w, 4), dtype=np.float32)
    out[:, :, :3] = rgb
    out[:, :, 3] = alpha
    return out


def crop_tight(rgba, pad=FRAME_PAD):
    h, w = rgba.shape[:2]
    mask = rgba[:, :, 3] > 0.04
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return rgba[:16, :16].copy(), 0, 0, 16, 16
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(w, int(xs.max()) + 1 + pad)
    y1 = min(h, int(ys.max()) + 1 + pad)
    return rgba[y0:y1, x0:x1].copy(), x0, y0, int(xs.max()) - int(xs.min()) + 1, int(ys.max()) - int(ys.min()) + 1


def resolve_png_files(in_dir, meta):
    """cekim.json kayitlarini diskteki oyun_N.png dosyalarina guvenle esler."""
    all_pngs = [f for f in os.listdir(in_dir) if f.lower().endswith(".png")]
    oyun_pngs = sorted(
        [f for f in all_pngs if "oyun" in f.lower()],
        key=lambda n: (int(re.search(r"(\d+)", n).group(1)) if re.search(r"(\d+)", n) else 999999, n),
    )
    if not oyun_pngs:
        oyun_pngs = sorted(
            all_pngs,
            key=lambda n: (int(re.search(r"(\d+)", n).group(1)) if re.search(r"(\d+)", n) else 999999, n),
        )

    def find_path(entry):
        if entry is None:
            return None
        idx = entry.get("shot_index")
        if idx is not None and 0 <= idx < len(oyun_pngs):
            return os.path.join(in_dir, oyun_pngs[idx])
        f = entry.get("file")
        if f:
            p = os.path.join(in_dir, f)
            if os.path.isfile(p):
                return p
        idx = entry.get("shot_index")
        if idx is not None and 0 <= idx < len(oyun_pngs):
            return os.path.join(in_dir, oyun_pngs[idx])
        return None

    return find_path


def pack_atlas_rects(sizes, pad=FRAME_PAD, max_dim=ATLAS_MAX_DIM):
    """Raf (shelf) paketleme ile en kucuk alanli 2B atlasi bulur."""
    if not sizes:
        return 64, 64, []
    order = sorted(range(len(sizes)), key=lambda i: (-sizes[i][1], -sizes[i][0]))
    max_w = max(w for w, _ in sizes) + pad * 2
    total_area = sum((w + pad) * (h + pad) for w, h in sizes)
    min_try = max(max_w, int(math.sqrt(total_area) * 0.75))

    best = None
    for cand_w in range(
        ((min_try + 63) // 64) * 64, max_dim + 1, 64
    ):
        x, y, row_h = pad, pad, 0
        placed = [None] * len(sizes)
        ok = True
        for idx in order:
            fw, fh = sizes[idx]
            if x + fw + pad > cand_w:
                x = pad
                y += row_h + pad
                row_h = 0
            if x + fw + pad > cand_w or y + fh + pad > max_dim:
                ok = False
                break
            placed[idx] = (x, y)
            x += fw + pad
            if fh > row_h:
                row_h = fh
        if not ok:
            continue
        atlas_h = y + row_h + pad
        # 4'un katina yuvarla (WEBP uyumlu)
        atlas_w = ((cand_w + 3) // 4) * 4
        atlas_h = ((atlas_h + 3) // 4) * 4
        area = atlas_w * atlas_h
        if best is None or area < best[0]:
            best = (area, atlas_w, atlas_h, placed)

    if best is None:
        raise RuntimeError("Atlas 4096x4096 sinirina sigmadi; boyutu kucultun.")
    _, aw, ah, placed = best
    return aw, ah, placed


def build_hero_atlas(hero_frames_raw, target_h):
    """Ham kirpilmis kahraman karelerinden hedef boyda atlas ve sprites.js verisi olusturur."""
    idle_heights = [f["tight_h"] for f in hero_frames_raw if f["anim"] == "idle" and f["tight_h"] > 10]
    if not idle_heights:
        idle_heights = [f["tight_h"] for f in hero_frames_raw if f["tight_h"] > 10]
    ref_h = float(np.median(idle_heights)) if idle_heights else target_h
    scale = float(target_h) / max(1.0, ref_h)

    # Idle karelerinde ayak tabani hizalamasi (havada kalma/gomulme olmasin)
    dy_diffs = []
    for f in hero_frames_raw:
        if f["anim"] == "idle":
            sole_y = f["y0"] + f["tight_h"] + FRAME_PAD
            dy_diffs.append(sole_y - f["fy_src"])
    dy_corr = float(np.median(dy_diffs)) if dy_diffs else 0.0
    dy_corr = max(-220.0, min(220.0, dy_corr))

    base_scale = scale
    spans = [f["span"] for f in hero_frames_raw if f["anim"] == "idle" and f["span"] > 10]
    ref_span = float(np.median(spans)) if spans else 0.0
    scaled_imgs = []
    scaled_meta = []
    for f in hero_frames_raw:
        scale = base_scale * (min(2.0, max(0.5, ref_span / f["span"])) if ref_span and f["span"] > 10 else 1.0)  # kamera yaklasinca boy degismesin
        src = f["crop"]
        sh, sw = src.shape[:2]
        nw = max(4, int(round(sw * scale)))
        nh = max(4, int(round(sh * scale)))
        rs = resize_rgba(src, nw, nh)
        ax = int(round((f["fx_src"] - f["x0"]) * scale))
        ay = int(round((f["fy_src"] + dy_corr * base_scale / scale - f["y0"]) * scale))
        scaled_imgs.append(rs)
        scaled_meta.append(
            {
                "anim": f["anim"],
                "frame": f["frame"],
                "w": nw,
                "h": nh,
                "ax": ax,
                "ay": ay,
            }
        )

    sizes = [(m["w"], m["h"]) for m in scaled_meta]
    aw, ah, placed = pack_atlas_rects(sizes)

    atlas = np.zeros((ah, aw, 4), dtype=np.float32)
    anims = {a: [] for a in ANIM_ORDER}
    for img, m, (px, py) in zip(scaled_imgs, scaled_meta, placed):
        atlas[py : py + m["h"], px : px + m["w"], :] = img
        anims.setdefault(m["anim"], []).append(
            (m["frame"], [int(px), int(py), int(m["w"]), int(m["h"]), int(m["ax"]), int(m["ay"])])
        )

    anims_clean = {}
    for a in ANIM_ORDER:
        items = sorted(anims.get(a, []), key=lambda t: t[0])
        anims_clean[a] = [rect for _, rect in items]

    # Bos kalan animasyon varsa idle ile doldur (render.js asla cokmesin)
    fallback = anims_clean.get("idle") or next((v for v in anims_clean.values() if v), [[0, 0, 16, 16, 8, 16]])
    for a in ANIM_ORDER:
        if not anims_clean[a]:
            anims_clean[a] = [fallback[0]]

    return atlas, int(round(target_h)), anims_clean


def write_fallback_portrait(hero_frames_raw, out_path, quality=80):
    """Portre (yuz_<hero>.webp) yoksa idle[0] ust kisimdan yedek portre uretir."""
    if os.path.isfile(out_path):
        return os.path.getsize(out_path)
    src = None
    for f in hero_frames_raw:
        if f["anim"] == "idle":
            src = f["crop"]
            break
    if src is None and hero_frames_raw:
        src = hero_frames_raw[0]["crop"]
    if src is None:
        return 0
    h, w = src.shape[:2]
    # Ust %42 bolgeyi kare portre olarak kirp
    head_h = max(32, int(h * 0.42))
    side = min(w, max(head_h, int(w * 0.65)))
    cx = w // 2
    x0 = max(0, cx - side // 2)
    x1 = min(w, x0 + side)
    y0 = 0
    y1 = min(h, side)
    patch = src[y0:y1, x0:x1]
    port = resize_rgba(patch, 256, 256)
    return save_webp_bpy(port, out_path, quality=quality, has_alpha=True)


def write_sprites_js(sprites_dict, out_path):
    lines = ["// paketle.py tarafindan otomatik uretildi", "export const SPRITES = {"]
    hero_keys = [k for k in HERO_ORDER if k in sprites_dict] + [
        k for k in sprites_dict if k not in HERO_ORDER
    ]
    for hi, hkey in enumerate(hero_keys):
        hd = sprites_dict[hkey]
        lines.append("  %s: {" % hkey)
        lines.append("    sheet: '%s'," % hd["sheet"])
        lines.append("    h: %d," % hd["h"])
        lines.append("    anims: {")
        anim_keys = [a for a in ANIM_ORDER if a in hd["anims"]]
        for ai, akey in enumerate(anim_keys):
            arr = hd["anims"][akey]
            arr_str = ",".join(
                "[%d,%d,%d,%d,%d,%d]" % tuple(r) for r in arr
            )
            comma = "," if ai + 1 < len(anim_keys) else ""
            lines.append("      %s: [%s]%s" % (akey, arr_str, comma))
        lines.append("    }")
        h_comma = "," if hi + 1 < len(hero_keys) else ""
        lines.append("  }%s" % h_comma)
    lines.append("};")
    lines.append("")
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))


def total_webp_size(img_dir):
    if not os.path.isdir(img_dir):
        return 0
    total = 0
    for fn in os.listdir(img_dir):
        if fn.lower().endswith(".webp"):
            total += os.path.getsize(os.path.join(img_dir, fn))
    return total


def main():
    in_dir, out_dir = parse_args()
    cekim_path = os.path.join(in_dir, "cekim.json")
    if not os.path.isfile(cekim_path):
        raise FileNotFoundError("cekim.json bulunamadi: %s" % cekim_path)

    with open(cekim_path, "r", encoding="utf-8") as f:
        meta = json.load(f)

    configure_blender_color()
    img_dir = os.path.join(out_dir, "img")
    os.makedirs(img_dir, exist_ok=True)

    find_path = resolve_png_files(in_dir, meta)
    chroma_hint = meta.get("chroma", "magenta")

    # 1) Arka plan (bg.webp, 1600 px genis)
    bg_arr = None
    bg_path = find_path(meta.get("bg"))
    if bg_path and os.path.isfile(bg_path):
        print("[paketle] Arka plan yukleniyor:", bg_path)
        raw_bg = load_image_rgba(bg_path)
        bh, bw = raw_bg.shape[:2]
        new_bw = BG_TARGET_WIDTH
        new_bh = max(16, int(round(bh * (new_bw / float(bw)))))
        bg_arr = resize_rgba(raw_bg[:, :, :3], new_bw, new_bh)
        bg_size = save_webp_bpy(bg_arr, os.path.join(img_dir, "bg.webp"), quality=82, has_alpha=False)
        print("[paketle] img/bg.webp -> %dx%d (%.1f KB)" % (new_bw, new_bh, bg_size / 1024.0))
    else:
        print("[paketle] UYARI: bg karesi bulunamadi.")

    # 2) Tum kahraman karelerini yukle, anahtar rengi ayikla ve kirp
    by_hero = {h: [] for h in HERO_ORDER}
    frames = meta.get("frames", [])
    print("[paketle] %d kare isleniyor..." % len(frames))

    for i, entry in enumerate(frames):
        hero = str(entry.get("hero", "")).lower()
        anim = str(entry.get("anim", "")).lower()
        fidx = int(entry.get("frame", 0))
        fpath = find_path(entry)
        if not fpath or not os.path.isfile(fpath):
            print("[paketle] ATLANDI (dosya yok):", hero, anim, fidx, entry.get("file"))
            continue

        rgba = load_image_rgba(fpath)
        ih, iw = rgba.shape[:2]

        # Ayak pikseli (viewport/cozunurluk farki varsa foot_uv kullan)
        if entry.get("foot_uv"):
            fx_src = float(entry["foot_uv"][0]) * iw
            fy_src = float(entry["foot_uv"][1]) * ih
        elif entry.get("foot_px"):
            fx_src = float(entry["foot_px"][0])
            fy_src = float(entry["foot_px"][1])
        else:
            fx_src, fy_src = iw * 0.5, ih * 0.78

        keyed = chroma_key_and_despill(rgba, hint=chroma_hint, anchor_xy=(fx_src, fy_src))
        rgb = keyed[:, :, :3]; grey = rgb @ np.array([0.3, 0.59, 0.11], dtype=rgb.dtype)
        keyed[:, :, :3] = np.clip(grey[:, :, None] + (rgb - grey[:, :, None]) * 0.72, 0.0, 1.0) ** 0.84  # ten turuncu, golge zifiri kalmasin
        crop, x0, y0, tight_w, tight_h = crop_tight(keyed, pad=FRAME_PAD)
        by_hero.setdefault(hero, []).append(
            {
                "anim": anim,
                "frame": fidx,
                "crop": crop,
                "x0": x0,
                "y0": y0,
                "tight_w": tight_w,
                "tight_h": tight_h,
                "fx_src": fx_src,
                "fy_src": fy_src,
                "span": (entry["foot_uv"][1] - entry["head_uv"][1]) * ih if entry.get("foot_uv") and entry.get("head_uv") else 0.0,
            }
        )
        if (i + 1) % 25 == 0 or i + 1 == len(frames):
            print("  -> %d / %d kare ayiklandi" % (i + 1, len(frames)))

    # 3) Atlaslari olustur ve 7 MB butcesine gore kaydet
    active_heroes = [h for h in HERO_ORDER if by_hero.get(h)]
    quality_plan = [
        (300.0, 80, 82),
        (300.0, 72, 76),
        (300.0, 64, 70),
        (276.0, 68, 72),
        (256.0, 64, 68),
        (236.0, 58, 62),
    ]

    sprites_out = {}
    for target_h, q_sheet, q_bg in quality_plan:
        sprites_out = {}
        if bg_arr is not None:
            save_webp_bpy(bg_arr, os.path.join(img_dir, "bg.webp"), quality=q_bg, has_alpha=False)

        for hero in active_heroes:
            atlas, stand_h, anims = build_hero_atlas(by_hero[hero], target_h=target_h)
            sheet_rel = "img/%s.webp" % hero
            sheet_abs = os.path.join(img_dir, "%s.webp" % hero)
            sz = save_webp_bpy(atlas, sheet_abs, quality=q_sheet, has_alpha=True)
            write_fallback_portrait(
                by_hero[hero], os.path.join(img_dir, "yuz_%s.webp" % hero), quality=q_sheet
            )
            sprites_out[hero] = {
                "sheet": sheet_rel,
                "h": stand_h,
                "anims": anims,
            }
            print(
                "[paketle] %s -> %dx%d (boy=%dpx, kalite=%d, %.1f KB)"
                % (sheet_rel, atlas.shape[1], atlas.shape[0], stand_h, q_sheet, sz / 1024.0)
            )

        tot = total_webp_size(img_dir)
        print(
            "[paketle] Toplam gorsel boyutu: %.2f MB (hedef <= 7.00 MB)"
            % (tot / (1024.0 * 1024.0))
        )
        if tot <= SAFE_TARGET_BYTES:
            break

    # 4) sprites.js yaz
    sprites_js_path = os.path.join(out_dir, "sprites.js")
    write_sprites_js(sprites_out, sprites_js_path)
    final_tot = total_webp_size(img_dir)
    print(
        "[paketle] TAMAM: %s ve %s (toplam %.2f MB)"
        % (sprites_js_path, img_dir, final_tot / (1024.0 * 1024.0))
    )
    if final_tot > MAX_TOTAL_BYTES:
        print("[paketle] UYARI: Toplam boyut 7 MB sinirini asti!")


if __name__ == "__main__":
    main()
