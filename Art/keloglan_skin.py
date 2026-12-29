"""Keloğlan'ın pişmiş yüz dokularına Docs/KELOGLAN.md'deki izleri işler: burun ve elmacık kızarıklığı, birkaç çil,
sol kulağın üstünde 3 cm'lik eski yara. Dokuları ve kafa üçgenlerini Tools/keloglan.py skin_out() verir, sonucu skin_in() geri alır.
Çalıştırma: blender -b --factory-startup -P Art/keloglan_skin.py -- <klasör>
Birim santimetre; sol taraf +X, ön +Y, yukarı +Z."""
import math
import sys
import bpy
import numpy as np

FOLDER = sys.argv[sys.argv.index("--") + 1]
RED = np.array((1.06, .80, .76), np.float32)                                                # tam kızarıklıkta tenin çarpanı (doğrusal renk)
SPOT = np.array((.42, .66, .80), np.float32)                                                # çilin aldığı ışık


def load(name):
    image = bpy.data.images.load("%s/%s.png" % (FOLDER, name)); image.colorspace_settings.name = "Non-Color"; w, h = image.size
    px = np.empty(w * h * 4, np.float32); image.pixels.foreach_get(px); return px.reshape(h, w, 4)[::-1].copy()          # satır 0 üstte


def save(name, px):
    h, w, _ = px.shape; image = bpy.data.images.new(name, w, h, alpha=True, float_buffer=False); image.colorspace_settings.name = "Non-Color"; image.alpha_mode = "CHANNEL_PACKED"
    image.pixels.foreach_set(np.clip(px[::-1], 0, 1).astype(np.float32).ravel()); image.filepath_raw = "%s/%s.png" % (FOLDER, name); image.file_format = "PNG"; image.save(); bpy.data.images.remove(image)


to_linear = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
to_screen = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 0) ** (1 / 2.4) - .055)
ease = lambda x: (lambda t: t * t * (3 - 2 * t))(np.clip(x, 0, 1))


def triangles():
    raw = open(FOLDER + "/yuz.bin", "rb").read(); n = int.from_bytes(raw[:4], "little")
    return np.frombuffer(raw, np.float32, 9 * n, 4).reshape(n, 3, 3), np.frombuffer(raw, np.float32, 6 * n, 4 + 36 * n).reshape(n, 3, 2)


def spread(P, T, size, keep=None):
    """Her dokunun baş üzerindeki yeri. Üçgen kenarları iki piksel taşar ki dikişte boşluk kalmasın."""
    where = np.full((size, size, 3), np.nan, np.float32); uv = T * size - .5
    for k in range(len(P)) if keep is None else keep:
        a, b, c = uv[k]; lo = np.maximum(np.floor(uv[k].min(0)).astype(int) - 2, 0); hi = np.minimum(np.ceil(uv[k].max(0)).astype(int) + 3, size)
        if (hi <= lo).any():
            continue
        X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(area) < 1e-9:
            continue
        v = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / area; w = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / area; u = 1 - v - w
        pad = 2 / max(1., math.sqrt(abs(area))); inside = (u > -pad) & (v > -pad) & (w > -pad); core = (u >= 0) & (v >= 0) & (w >= 0)
        spot = where[lo[1]:hi[1], lo[0]:hi[0]]; put = core | (inside & np.isnan(spot[..., 0])); spot[put] = (u[..., None] * P[k][0] + v[..., None] * P[k][1] + w[..., None] * P[k][2])[put]
    return where


def noise(p, size, seed):
    """Yumuşak 3B gürültü, 0-1."""
    rng = np.random.default_rng(seed); total = np.zeros(p.shape[:-1], np.float32)
    for _ in range(9):
        k = rng.normal(size=3); k *= 2 * math.pi / size * rng.uniform(.6, 1.4) / np.linalg.norm(k); total += np.sin(p @ k.astype(np.float32) + rng.uniform(0, 6.28))
    return np.clip(.5 + total / 6., 0, 1)


P, T = triangles(); V = P.reshape(-1, 3); mid = V[np.abs(V[:, 0]) < 1.2]; tip = mid[mid[:, 1].argmax()]
left = V[(V[:, 2] > tip[2] - 3) & (V[:, 2] < tip[2] + 7)]; ear = left[left[:, 0] > left[:, 0].max() - 1.3]; top = ear[ear[:, 2].argmax()]
aim = np.array((top[0], top[1] + .2, top[2] + 2.3)); side = V[(V[:, 0] > 2) & (np.abs(V[:, 1] - aim[1]) < 1.2) & (np.abs(V[:, 2] - aim[2]) < 1.2)]; spot = side[side[:, 0].argmax()]
print("OLCU burun", tip.round(2), "kulak ustu", top.round(2), "yara", spot.round(2), "bas z", V[:, 2].min().round(1), V[:, 2].max().round(1))

# ---------- renk
color = load("T_Head_LOD1_BC"); size = color.shape[0]; p = spread(P, T, size); have = ~np.isnan(p[..., 0]); p = np.nan_to_num(p); lin = to_linear(color[..., :3])
blob = lambda c, r, flat=1.: np.exp(-(((p - np.asarray(c, np.float32)) / np.array((r, r, r * flat), np.float32)) ** 2).sum(-1))
cheek = [np.array((s * 4.6, tip[1] - 3.2, tip[2] + 1.0)) for s in (1, -1)]
red = np.maximum.reduce([.95 * blob(tip, 1.5), .55 * blob(tip + (0, -.6, 1.9), 1.3), 1.05 * blob(cheek[0], 2.7, .8), 1.05 * blob(cheek[1], 2.7, .8), .20 * blob(tip + (0, -.8, -5.2), 1.6)])
burn = .24 * ease((p[..., 2] - tip[2] - 4.5) / 6.) * (.4 + .6 * ease((p[..., 1] - spot[1]) / 5.)); patch = .45 + .75 * noise(p, 1.5, 3) * (.6 + .6 * noise(p, .45, 5))
much = np.clip((red + burn) * patch, 0, 1)[..., None] * have[..., None]; lin *= 1 + (RED - 1) * much

rng = np.random.default_rng(11); want = np.argwhere((red > .28) & have); drawn = 0
for row, col in want[rng.choice(len(want), 54, replace=False)]:
    r, s = rng.uniform(.045, .10), rng.uniform(.14, .34); y0, y1, x0, x1 = max(0, row - 14), row + 15, max(0, col - 14), col + 15; near = p[y0:y1, x0:x1]
    d = np.linalg.norm((near - p[row, col]) * (1, 1, rng.uniform(.8, 1.25)), axis=-1); lin[y0:y1, x0:x1] *= 1 - (s * np.exp(-(d / r) ** 2.4) * have[y0:y1, x0:x1])[..., None] * SPOT; drawn += 1


def scar(q):
    """Yaranın gövdesi, kızarık kenarı ve soluk dikiş izleri; q: noktaların yeri."""
    n = np.array((.97, .05, .22)); n /= np.linalg.norm(n); along = np.array((0, .93, -.36)); along -= n * along.dot(n); along /= np.linalg.norm(along); across = np.cross(n, along); d = q - spot.astype(np.float32)
    a, b, deep = d @ along, d @ across, np.abs(d @ n); b = b - .07 * np.sin(2.3 * a + .5) - .035 * np.sin(5.9 * a) - .05 * a * a / 2.25; near = (deep < 1.2) & (np.abs(a) < 2.4) & (np.abs(b) < 1.2); ends = ease((1.5 - np.abs(a)) / .35)
    wide = .075 + .03 * np.sin(3.1 * a + 1); core = np.exp(-(b / wide) ** 2) * ends; edge = np.exp(-(b / .20) ** 2) * ease((1.75 - np.abs(a)) / .5)
    stitch = sum(np.exp(-((a - k) / .035) ** 2) for k in (-1.05, -.55, 0., .5, 1.02)) * ease((.30 - np.abs(b)) / .12) * .5
    return core * near, edge * near, stitch * near


core, edge, stitch = scar(p); core, edge, stitch = (k * have for k in (core, edge, stitch))
lin *= 1 + (np.array((1.02, .84, .82)) - 1) * edge[..., None]; pale = lin * np.array((1.22, 1.30, 1.34)) + np.array((.045, .036, .032)); lin = lin + (pale - lin) * np.clip(core + stitch * .6, 0, 1)[..., None]
color[..., :3] = to_screen(lin); save("T_Keloglan_Face_BC", color)
print("RENK", size, "cil", drawn, "kizarik oran", float(much.mean().round(4)), "yara pikseli", int((core > .5).sum()))

# ---------- kabartı ve parlaklık: yalnız yaranın çevresi
near = [k for k in range(len(P)) if np.abs(P[k] - spot).max(-1).min() < 4.]
bump = load("T_Head_LOD1_N"); size = bump.shape[0]; q = spread(P, T, size, near); there = ~np.isnan(q[..., 0]); q = np.nan_to_num(q); core, edge, stitch = (k * there for k in scar(q)); high = .030 * core + .008 * stitch - .012 * edge
step = np.linalg.norm(np.diff(q, axis=1, append=q[:, -1:]), axis=-1); cm = float(np.median(step[there & (step < .1) & (step > 0)])); gy, gx = np.gradient(high); n = bump[..., :3] * 2 - 1; n[..., 0] -= gx / cm; n[..., 1] -= gy / cm
if np.abs(n[..., 2]).max() < 1e-3 or bump[..., 2].std() < 1e-4:
    n[..., 2] = np.sqrt(np.maximum(0, 1 - (bump[..., 0] * 2 - 1) ** 2 - (bump[..., 1] * 2 - 1) ** 2))
n /= np.maximum(1e-4, np.linalg.norm(n, axis=-1, keepdims=True)); touched = high != 0; bump[..., :3][touched] = (n * .5 + .5)[touched]; save("T_Keloglan_Face_N", bump)
shine = load("T_Head_LOD1_SRMF"); print("SRMF ortalama", shine.reshape(-1, 4).mean(0).round(3), "boy", shine.shape[0], "piksel cm", round(cm, 4))
shine[..., 1] *= 1 - .22 * np.clip(core, 0, 1) if shine.shape[0] == size else 1; save("T_Keloglan_Face_SRMF", shine)

# ---------- bakmak için küçük kesit
rows = np.argwhere(core > .3); r0, c0 = rows.mean(0).astype(int) if len(rows) else (0, 0); cut = color[max(0, r0 // 2 - 160):r0 // 2 + 160, max(0, c0 // 2 - 160):c0 // 2 + 160]; save("bak_yara", cut); save("bak_yuz", color[::2, ::2])
print("BITTI")
